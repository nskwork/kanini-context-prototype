"""The ingestion agent (kanini_context/ingest/extract.py) with a fake model: no network, no quota."""
from __future__ import annotations

import copy
import json

import pytest

from kanini_context.curation import load
from kanini_context.curation.pdftext import RAW
from kanini_context.ingest import extract as ex
from kanini_context.ingest.extract import Caller, build_prompt, extract

TARGET = "mcd-lcd-l39237"
APPROVED = json.loads((ex.RULES / f"{TARGET}.json").read_text(encoding="utf-8"))
pytestmark = pytest.mark.skipif(not (RAW / "LCD-L39237-v13.pdf").exists(), reason="saved LCD copy not present")

GOOD_SECOND = {"connector": "or", "and_or_right": True, "comparators_right": True, "missed_exception": False,
               "explanation": "matches"}


def good_draft() -> dict:
    d = copy.deepcopy(APPROVED)
    d.pop("review")
    d["rules"] = d["rules"][:1]   # the coverage criteria only: the call counts below assume one rule (one second check)
    return d


def bad_quote_draft() -> dict:
    d = good_draft()
    d["rules"][0]["quote"] = "B. For CKD patients on dialysis with a Hb below 11"
    return d


class FakeModel:
    """Answers drafts from a script (one entry per draft or repair call) and second checks from another."""

    def __init__(self, drafts: list[dict], seconds: list[dict] | None = None):
        self.drafts, self.seconds = list(drafts), list(seconds or [GOOD_SECOND])
        self.prompts: list[list[dict]] = []

    def __call__(self, messages, effort):
        self.prompts.append(messages)
        if messages[0]["content"].startswith("Check one drafted rule"):
            ans = self.seconds.pop(0) if len(self.seconds) > 1 else self.seconds[0]
        else:
            ans = self.drafts.pop(0) if len(self.drafts) > 1 else self.drafts[0]
        return json.dumps(ans), {"in": 1000, "out": 200}


def run(tmp_path, model, **kw):
    call = Caller(model, "fake-model", cache=tmp_path / "cache", pause=0, sleep=lambda s: None, **kw)
    summary = extract(TARGET, ["mcd-lcd-l39237"], call, tmp_path / "drafts" / "run1")
    saved = json.loads((tmp_path / "drafts" / "run1" / f"{TARGET}.json").read_text(encoding="utf-8"))
    return summary, saved, call


def test_good_draft_passes(tmp_path):
    s, d, call = run(tmp_path, FakeModel([good_draft()]))
    assert s["checks_pass"] and s["repair_rounds"] == 0
    assert d["extracted_by"] == "ingestion_agent"
    rv = d["review"]
    assert rv["status"] == "draft" and "reviewed_by" not in rv and "approvals" not in rv
    assert rv["model"] == "fake-model" and len(rv["prompt_version"]) == 12
    assert rv["second_check"][0]["fails"] == [] and rv["calls"] == 2 and rv["tokens_in"] == 2000 and rv["tokens_out"] == 400


def test_bad_quote_triggers_a_repair(tmp_path):
    model = FakeModel([bad_quote_draft(), good_draft()])
    s, d, _ = run(tmp_path, model)
    assert s["checks_pass"] and s["repair_rounds"] == 1
    repair = [p for p in model.prompts if p[-1]["content"].startswith("The automated checks found")]
    assert len(repair) == 1 and "quote not at page" in repair[0][-1]["content"]
    assert d["review"]["check_history"][0]["failures"] and not d["review"]["check_history"][1]["failures"]


def test_a_draft_that_stays_wrong_is_saved_with_its_failures(tmp_path):
    s, d, _ = run(tmp_path, FakeModel([bad_quote_draft()]))
    assert not s["checks_pass"] and s["repair_rounds"] == ex.MAX_REPAIRS
    assert any("quote not at page" in f for f in d["review"]["check_failures"])
    assert d["review"]["status"] == "draft" and len(d["review"]["check_history"]) == ex.MAX_REPAIRS + 1


def test_second_check_no_triggers_a_repair(tmp_path):
    fixed = good_draft()
    fixed["rules"][0]["payload"]["indication"] += " (checked)"   # a corrected rule: a new second-check prompt
    no = {**GOOD_SECOND, "comparators_right": False, "explanation": "GFR is less than, not at most"}
    model = FakeModel([good_draft(), fixed], seconds=[no, GOOD_SECOND])
    s, d, _ = run(tmp_path, model)
    assert s["repair_rounds"] == 1 and s["checks_pass"]
    first = d["review"]["check_history"][0]["failures"]
    assert any("second check: a comparator does not match the quote" in f for f in first)


def test_the_approved_file_of_the_same_source_is_never_in_the_prompt():
    for target in ex._approved_sources():
        sids = ex._approved_sources()[target]
        if not all((RAW / ex.MANIFEST[s]["file"]).exists() for s in sids if ex.MANIFEST[s].get("sha256")):
            continue
        messages, meta = build_prompt(target, sids)
        text = json.dumps(messages)
        own = json.loads((ex.RULES / f"{target}.json").read_text(encoding="utf-8"))
        assert meta["example"] != target
        assert own["review"]["reviewed_sha"] not in text, target
        example = json.loads((ex.RULES / f"{meta['example']}.json").read_text(encoding="utf-8"))
        own_keys = {r["rule_key"] for e in own.get("programs", [own]) for r in e.get("rules", [])}
        ex_keys = {r["rule_key"] for e in example.get("programs", [example]) for r in e.get("rules", [])}
        for k in own_keys - ex_keys:
            assert k not in text, (target, k)
    with pytest.raises(SystemExit):
        build_prompt(TARGET, ["mcd-lcd-l39237"], example=TARGET)


def test_the_cache_prevents_repeat_calls(tmp_path):
    model = FakeModel([bad_quote_draft(), good_draft()])
    s1, _, c1 = run(tmp_path, model)
    n = len(model.prompts)
    s2, d2, c2 = run(tmp_path, model)
    assert c1.calls == n and c2.calls == 0 and c2.cached == n and len(model.prompts) == n
    assert s2["checks_pass"] == s1["checks_pass"] and d2["review"]["cached_calls"] == n


def test_budget_stops_cleanly_and_saves_progress(tmp_path):
    s, d, call = run(tmp_path, FakeModel([bad_quote_draft(), good_draft()]), max_calls=2)
    assert call.calls == 2 and "budget" in s["stopped"] and not s["checks_pass"]
    assert d["review"]["status"] == "draft" and d["rules"]           # the first draft is kept
    # a resumed run with a larger budget repeats none of the two calls already made
    m2 = FakeModel([good_draft()])
    s2, _, c2 = run(tmp_path, m2, max_calls=40)
    assert c2.cached == 2 and s2["checks_pass"]
    assert not any(p[-1]["content"].startswith("Draft the rule file") for p in m2.prompts)


def test_rate_limit_backoff_honours_retry_after(tmp_path):
    class Resp:
        headers = {"retry-after": "7"}

    class RateLimitError(Exception):
        response = Resp()

    waits, fails = [], [RateLimitError("429 Too Many Requests")]

    def flaky(messages, effort):
        if fails:
            raise fails.pop()
        return json.dumps(good_draft() if messages[0]["role"] == "system" else GOOD_SECOND), {"in": 1, "out": 1}
    call = Caller(flaky, "fake", cache=tmp_path / "c", pause=0, backoff=(1, 2), sleep=waits.append)
    call([{"role": "system", "content": "x"}])
    assert waits == [7]


def test_persistent_quota_error_stops_and_saves(tmp_path):
    class RateLimitError(Exception):
        pass

    def refused(messages, effort):
        raise RateLimitError("429 quota exceeded")
    call = Caller(refused, "fake", cache=tmp_path / "c", pause=0, backoff=(1, 2), sleep=lambda s: None)
    s = extract(TARGET, ["mcd-lcd-l39237"], call, tmp_path / "d")
    assert "rate limit" in s["stopped"] and (tmp_path / "d" / f"{TARGET}.json").exists()


def test_dry_run_makes_no_calls(monkeypatch, capsys):
    monkeypatch.setattr(ex, "live_model", lambda *a, **k: pytest.fail("a model call in a dry run"))
    assert ex.main([TARGET, "--dry-run"]) == 0
    out = capsys.readouterr().out
    assert "Dry run: no calls made" in out and "prompt about" in out


def test_drafts_never_go_to_the_rules_folder(tmp_path):
    call = Caller(FakeModel([good_draft()]), "fake", cache=tmp_path / "c", pause=0)
    with pytest.raises(SystemExit):
        extract(TARGET, ["mcd-lcd-l39237"], call, ex.RULES)


def test_the_loader_refuses_a_draft(tmp_path):
    s, d, _ = run(tmp_path, FakeModel([good_draft()]))
    with pytest.raises(load.LoadError, match="draft"):
        load.review_of(d, test_review=True)     # not even a TEST build takes it
    approved_looking = {**d, "review": {**APPROVED["review"], "status": "draft"}}
    with pytest.raises(load.LoadError, match="draft"):
        load.review_of(approved_looking, test_review=False)
