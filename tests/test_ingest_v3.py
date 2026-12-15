"""Ingestion agent v3, with fake models only: no network, no key, no spend.

Segmenter, labels, templates and phrases, the v3 checks, the two cross-checks, the review sheet, the runner's state
and stop handling, the OpenRouter client (Bearer only, key never logged, 402 stops without retry, cap stops the run),
and the safety rules (drafts never load, held-out refused without --final, no gold leakage).
"""
from __future__ import annotations

import json
import re

import httpx
import pytest

from kanini_context.eval import golden
from kanini_context.ingest import leak
from kanini_context.ingest.v3 import checks as v3checks
from kanini_context.ingest.v3 import client as cl
from kanini_context.ingest.v3 import fill, label as lab, phrases as ph, quiz, readback, review, run
from kanini_context.ingest.v3 import segment as seg

FAKE_KEY = "sk-or-v1-TESTKEY-0123456789abcdef"


# --- fakes -------------------------------------------------------------------------------------------------------------

def _sid(text: str) -> str:
    return re.search(r"Document: (\S+) \(", text).group(1)


class FakeModel:
    """Answers each kind of prompt from scripted labels and templates; everything else is 'none / other'."""

    def __init__(self, labels: dict | None = None, fills: dict | None = None, readback_answer="yes", quiz_fn=None):
        self.labels, self.fills = labels or {}, fills or {}
        self.readback_answer, self.quiz_fn = readback_answer, quiz_fn
        self.calls = []

    def __call__(self, model, messages, rf, effort, max_tokens):
        sysm, user = messages[0]["content"], messages[-1]["content"]
        self.calls.append((model, sysm[:40]))
        if sysm == lab.SYSTEM:
            ids = re.findall(r"^(p\d{3}\.\d{2}) \[", user, re.M)
            out = [dict({"id": i, "about": ["none"], "type": "other", "qualifiers": [], "continues": None},
                        **self.labels.get(i, {})) for i in ids]
            return {"content": json.dumps({"labels": out})}, {"in": len(user) // 4, "out": 20 * len(ids), "cost": 0.001}
        if sysm == fill.SYSTEM:
            rules = []
            for block in user.split("### Group ")[1:]:
                gid = block.split(":", 1)[0]
                first = re.search(r"^(p\d{3}\.\d{2}) \[", block, re.M)
                first = first and first.group(1)
                if first in self.fills:
                    rules.append({"group": gid, **self.fills[first]})
            return {"content": json.dumps({"rules": rules})}, {"in": len(user) // 4, "out": 300, "cost": 0.002}
        if sysm == readback.SYSTEM:
            return {"content": json.dumps({"same_meaning": self.readback_answer, "differs": "" if self.readback_answer == "yes" else "the hours"})}, \
                {"in": 100, "out": 20}
        if sysm == quiz.SYSTEM:
            n = len(re.findall(r"^\d+\. Date of service", user, re.M))
            ans = [{"patient": i, "answer": self.quiz_fn(i) if self.quiz_fn else "not_applicable"} for i in range(1, n + 1)]
            return {"content": json.dumps({"answers": ans})}, {"in": 100, "out": 50}
        raise AssertionError("unexpected prompt")


def caller(tmp_path, fake, **kw):
    return cl.Caller("test", cache=tmp_path / "cache", spend_path=tmp_path / "spend.json", pause=0,
                     chat_fns={"openrouter": fake, "azure": fake}, sleep=lambda s: None, **kw)


EXT = cl.Model("openrouter", "anthropic/claude-opus-4.5", {"in": 5e-6, "out": 25e-6})
CHK = cl.Model("azure", "azure/gpt-5-mini", cl.AZURE_PRICE, "high")

S572 = {"p001.18": {"about": ["vs:all-drugs"], "type": "decision_timeframe", "qualifiers": ["Part B drug"]}}
F572 = {"p001.18": {"amount": {"piece": "p001.18", "words": "no later than 24"}, "time_unit": {"piece": "p001.18", "words": "hours"},
                    "speed": {"piece": "p001.18", "words": "expedited determination"},
                    "clock_starts": {"piece": "p001.18", "words": "after receiving the request"},
                    "subject_words": [{"piece": "p001.18", "words": "Requests for a Part B drug"}], "conditions": [],
                    "not_modelled": []}}


# --- Part A: the split and the held-out guard ----------------------------------------------------------------------------

def test_split_is_disjoint_and_pairs_siblings():
    s = golden.split()
    assert not set(s["development"]) & set(s["held_out"])
    # v5 moved v4's held-out set to development and lists it as used up (split.json "used_up_held_out")
    assert {"mcd-lcd-l34356", "mcd-article-a56462"} <= set(s["held_out"]) | set(s.get("used_up_held_out", {}).get("v4", []))
    assert "mcd-lcd-l34356" in s["gold_disputed"]


def test_golden_refuses_held_out_without_final(tmp_path, monkeypatch):
    # v5's split has no held-out document until the new set is approved; the refusal is tested on a held-out list
    monkeypatch.setattr(golden, "split", lambda: {"development": [], "held_out": ["mcd-lcd-l34356"]})
    (tmp_path / "mcd-lcd-l34356.json").write_text(json.dumps({"source_id": "mcd-lcd-l34356", "rules": [], "review": {"status": "draft"}}), encoding="utf-8")
    with pytest.raises(golden.HeldOutRefused):
        golden.score_candidates(tmp_path)


def test_runner_refuses_held_out_without_final(capsys):
    assert run.main(["--set", "held_out", "--dry-run"]) == 3


# --- Part B: the segmenter ------------------------------------------------------------------------------------------------

def test_cfr_paragraphs_have_marker_paths_and_resolved_refs():
    d = seg.segment("cfr-42-422-572")
    p = d.units["p001.18"]
    assert p["marker"] == "(a)(2)" and "no later than 24 hours" in p["text"]
    assert any(a["kind"] == "ref" for a in p["attached"])   # "paragraph (b) of this section" resolved in code


def test_lcd_criteria_are_separate_items_under_their_heading():
    d = seg.segment("mcd-lcd-l39237")
    assert d.units["p007.13"]["kind"] == "heading"
    items = [d.units[f"p007.{n}"] for n in (14, 15, 16)]
    assert all(i["kind"] == "item" and i["heading_path"][-1].startswith("B. For CKD") for i in items)


def test_table_row_keeps_cells_and_code_blocks():
    d = seg.segment("uhc-ma-pa-list")
    p = d.units["p015.01"]
    block = next(a for a in p["attached"] if "J1439" in a["text"])
    assert block["kind"] == "codes" and block["in_scope_codes"] == ["J1439"]
    assert "band" in p["locator"] and "band" in block["locator"]


def test_code_tables_are_labelled_by_code():
    d = seg.segment("mcd-article-a58982")
    tables = [p for p in d.pieces if p["kind"] == "code_table"]
    assert tables and all(p["labelled_by"] == "code" for p in tables)
    assert any(set(p["in_scope_codes"]) == {"J0881", "J0885", "J0888", "Q5106"} for p in tables)


def test_unsaved_references_are_recorded_not_fetched():
    d = seg.segment("mcd-article-a58982")
    assert any(r for p in d.pieces for r in p["unresolved_refs"])


def test_piece_text_is_in_the_page_text():
    from kanini_context.curation.pdftext import normalise, pages
    d = seg.segment("ecfr-42-422-568")
    ps = [normalise(t) for t in pages(d.file)]
    assert all(p["text"] in ps[p["page"] - 1] for p in d.pieces)


# --- Part C: labels -------------------------------------------------------------------------------------------------------

def test_labels_outside_the_enum_are_rejected_and_qualifiers_must_be_exact():
    d = seg.segment("cfr-42-422-572")
    b = [d.units["p001.18"]]
    got, probs = lab.check_labels(d, b, {"labels": [{"id": "p001.18", "about": ["vs:all-drugs"], "type": "decision_timeframe",
                                                     "qualifiers": ["Part B drug", "a drug for cancer"], "continues": None}]})
    assert got["p001.18"]["qualifiers"][0]["text"] == "Part B drug"
    assert got["p001.18"]["qualifiers_not_found"] == ["a drug for cancer"]
    got, probs = lab.check_labels(d, b, {"labels": [{"id": "p001.18", "about": ["esa-dialysis"], "type": "decision_timeframe",
                                                     "qualifiers": [], "continues": None}]})
    assert not got and "enum" in probs[0]["problem"]


def test_label_schema_is_an_enum():
    s = lab.label_schema("uhc-ma-pa-list")["properties"]["labels"]["items"]["properties"]
    assert s["type"]["enum"] == lab.STATEMENT_TYPES
    assert "esa-ckd-nd" in s["about"]["items"]["enum"] and "none" in s["about"]["items"]["enum"]


def test_missing_labels_are_asked_again_once_then_reported(tmp_path):
    class Lazy(FakeModel):
        def __call__(self, model, messages, rf, effort, max_tokens):
            return {"content": json.dumps({"labels": []})}, {"in": 10, "out": 1}
    d = seg.segment("cfr-42-422-572")
    fake = Lazy()
    res = lab.label_doc(d, caller(tmp_path, fake), EXT)
    assert res["coverage"]["unlabelled"] and len(res["coverage"]["unlabelled"]) == res["coverage"]["pieces"] - res["coverage"]["labelled_by_code"]


def test_second_labeller_disagreement_is_reported(tmp_path):
    d = seg.segment("cfr-42-422-572")
    labels = {"p001.18": {"about": ["vs:all-drugs"], "type": "decision_timeframe", "qualifiers": [], "continues": None}}
    fake = FakeModel(labels={"p001.18": {"about": ["vs:all-drugs"], "type": "procedure"}})
    out = lab.second_label(d, labels, caller(tmp_path, fake), CHK)
    assert out["p001.18"]["agree"] is False and "procedure" in out["p001.18"]["why"]


# --- Part D: phrases and templates ----------------------------------------------------------------------------------------

def test_phrases_convert_words_and_refuse_to_guess():
    assert ph.comparator("less than") == "lt" and ph.comparator("at least") == "gte" and ph.comparator("<") == "lt"
    assert ph.number("10 g/dL") == 10 and ph.unit("45 mL/min/1.73 m2") == "mL/min/{1.73_m2}"
    assert ph.lookback("within the past month") == "1 month"
    assert ph.condition("NOT on dialysis")[0] == {"fact": "dialysis_status", "op": "in", "value": ["none"]}
    assert ph.condition("for a cancer diagnosis")[1] == "interpreted"
    assert ph.hours("no later than 24", "hours") == 24 and ph.hours("14 calendar days") == 336
    for fn, arg in ((ph.comparator, "equals"), (ph.number, "10 or 11"), (ph.condition, "in an outpatient setting"),
                    (ph.hours, "3 business days")):
        with pytest.raises(ph.NoConversion):
            fn(arg)


def test_template_slots_are_spans_only():
    s = json.dumps(fill.template_schema("coverage_criteria"))
    assert '"op"' not in s and '"value": {"anyOf"' in s   # a value is a span, never typed
    for k in fill.TEMPLATES:
        props = fill.template_schema(k)["properties"]
        assert all(v in (fill.SPAN, fill.SPANS) or k2 in ("group", "groups", "not_modelled") for k2, v in props.items())


def test_a_span_not_in_the_piece_is_flagged():
    d = seg.segment("cfr-42-422-572")
    g = {"id": "g1", "kind": "decision_timeframe", "about": ["vs:all-drugs"], "pieces": ["p001.18"], "context": []}
    f = dict(F572["p001.18"], amount={"piece": "p001.18", "words": "no later than 72"})
    labels = {"p001.18": {"about": ["vs:all-drugs"], "type": "decision_timeframe", "qualifiers": [], "continues": None}}
    ir, flags, _ = fill.convert(d, g, f, labels)
    assert ir is None and any(x["layer"] == "span" for x in flags)


def test_an_unaccounted_qualifier_is_flagged():
    d = seg.segment("cfr-42-422-572")
    p = d.units["p001.18"]
    q = lab.find_span(d, p, "health condition requires")
    labels = {"p001.18": {"about": ["vs:all-drugs"], "type": "decision_timeframe", "qualifiers": [q], "continues": None}}
    g = {"id": "g1", "kind": "decision_timeframe", "about": ["vs:all-drugs"], "pieces": ["p001.18"], "context": []}
    ir, flags, _ = fill.convert(d, g, F572["p001.18"], labels)
    assert ir and any(x["layer"] == "qualifier" for x in flags)


def test_coverage_template_converts_to_requirements():
    d = seg.segment("mcd-lcd-l39237")
    P = lambda pid, w: {"piece": pid, "words": w}
    f = {"indication": P("p007.13", "For CKD patients NOT on dialysis"), "logic": None,
         "groups": [{"logic": P("p007.14", "or"), "tests": [
             {"element": P("p007.14", "Hb"), "comparator": P("p007.14", "<"), "value": P("p007.14", "10"), "unit": P("p007.14", "g/dL"),
              "lookback": None, "when": P("p007.14", "at initiation of therapy")},
             {"element": P("p007.14", "HCT"), "comparator": P("p007.14", "<"), "value": P("p007.14", "30"), "unit": P("p007.14", "%"),
              "lookback": None, "when": P("p007.14", "at initiation of therapy")}]},
             {"logic": None, "tests": [{"element": P("p007.16", "Glomerular filtration rate"), "comparator": P("p007.16", "less than"),
                                        "value": P("p007.16", "45"), "unit": P("p007.16", "mL/min/1.73 m2"), "lookback": None, "when": None}]}],
         "subject_words": [], "conditions": [P("p007.13", "NOT on dialysis")], "not_modelled": []}
    labels = {p: {"about": ["esa-ckd-nd"], "type": "coverage_criteria", "qualifiers": [], "continues": "p007.13"} for p in ("p007.14", "p007.16")}
    labels["p007.13"] = {"about": ["esa-ckd-nd"], "type": "coverage_criteria", "qualifiers": [], "continues": None}
    g = {"id": "g1", "kind": "coverage_criteria", "about": ["esa-ckd-nd"], "pieces": ["p007.13", "p007.14", "p007.16"], "context": []}
    entry, _ = run.compiler.entry_from_metadata("mcd-lcd-l39237", run.metadata.compute("mcd-lcd-l39237"))
    out = fill.build_rules(d, g, f, labels, entry, {})
    r = out[0]["rule"]
    assert r["conditions"] == [{"fact": "dialysis_status", "op": "in", "value": ["none"]}]
    els = {rq["element"]: rq for rq in r["requirements"]}
    assert els["LOINC|718-7"]["test"] == {"op": "lt", "value": 10, "unit": "g/dL"} and els["LOINC|718-7"]["logic"] == "any"
    assert els["LOINC|718-7"]["when"] == "initial" and els["LOINC|98979-8"]["test"]["op"] == "lt"
    assert r["locator"]["page"] == 7 and "Hb < 10 g/dL" in r["quote"]


# --- Part E: checks and cross-checks --------------------------------------------------------------------------------------

def test_kind_from_wording():
    assert ph.kind_conflicts("prior authorization required for these drugs", "coverage_criteria")
    assert not ph.kind_conflicts("prior authorization required for these drugs", "approval_required", True)
    assert ph.kind_conflicts("Prior authorization is not required for emergency care", "approval_required", True)


def test_readback_sentence_is_deterministic():
    r = {"rule_kind": "decision_timeframe", "subject": {"value_set": "vs:all-drugs"}, "payload": {"expedited_hours": 24, "clock_starts": "receipt"}}
    assert readback.sentence(r) == readback.sentence(r)
    assert "24 hours" in readback.sentence(r) and "expedited" in readback.sentence(r)


def test_quiz_expected_answers_come_from_the_evaluator():
    r = {"rule_kind": "coverage_criteria", "subject": {"concept": "esa-ckd-nd"}, "payload": {"logic": "all"},
         "conditions": [{"fact": "dialysis_status", "op": "in", "value": ["none"]}],
         "requirements": [{"group": 1, "logic": "all", "element": "LOINC|718-7", "test": {"op": "lt", "value": 10, "unit": "g/dL"}, "when": "both"}]}
    assert quiz.expected(r, {"dialysis_status": "none", "hgb_g_dl": 9.9}) == "meets"
    assert quiz.expected(r, {"dialysis_status": "none", "hgb_g_dl": 10}) == "does_not_meet"
    assert quiz.expected(r, {"dialysis_status": "home", "hgb_g_dl": 9}) == "not_applicable"
    assert quiz.flag({"patients": 2, "disagree": [{"patient": 1, "facts": {}, "rule_answer": "meets", "checker_answer": "does_not_meet"}]})


# --- the whole pipeline, with fakes --------------------------------------------------------------------------------------

def test_end_to_end_572_with_fakes(tmp_path):
    fake = FakeModel(labels=S572, fills=F572, quiz_fn=lambda i: None)
    call = caller(tmp_path, fake)
    models = {"extractor": EXT.describe(), "checker": CHK.describe()}

    def qfn(i):
        return None
    d = run.run_target("cfr-42-422-572", call, EXT, CHK, lambda m: None, models)
    r = d["rules"][0]
    assert r["rule_kind"] == "decision_timeframe" and r["payload"] == {"expedited_hours": 24, "clock_starts": "receipt"}
    assert r["subject"] == {"value_set": "vs:all-drugs"} and r["locator"]["page"] == 1
    rv = d["review"]
    assert rv["status"] == "draft" and rv["pipeline"] == "v3" and "reviewed_by" not in rv
    assert rv["models"]["extractor"]["model"] == "anthropic/claude-opus-4.5"
    rr = rv["rule_reviews"][r["rule_key"]]
    assert rr["readback"]["same_meaning"] == "yes"
    assert any(f["layer"] == "quiz" for f in rr["flags"])   # the fake checker answers nothing: a disagreement
    assert not [f for f in rr["flags"] if f["layer"].startswith("checks:")]   # the existing checks pass
    html = review.render(d)
    assert "Read back" in html and "<mark>" in html


def test_a_draft_is_never_loaded(tmp_path):
    from kanini_context.curation import load
    fake = FakeModel(labels=S572, fills=F572)
    d = run.run_target("cfr-42-422-572", caller(tmp_path, fake), EXT, CHK, lambda m: None, {})
    with pytest.raises(load.LoadError):
        load.review_of(d, test_review=True)


def test_prompts_never_carry_the_approved_file(tmp_path):
    fake = FakeModel(labels=S572, fills=F572)
    call = caller(tmp_path, fake)
    call.protected = ["cfr-42-422-572"]
    approved = json.loads((golden.RULES / "cfr-42-422-572.json").read_text(encoding="utf-8"))
    with pytest.raises(leak.LeakError):
        call.chat(EXT, [{"role": "user", "content": json.dumps(approved)}], None, "label")
    assert not fake.calls


# --- the client: cache, budget, spend, OpenRouter -----------------------------------------------------------------------

def test_cache_hit_makes_no_call_and_max_calls_stops(tmp_path):
    fake = FakeModel(labels=S572)
    call = caller(tmp_path, fake, max_calls=1)
    m = [{"role": "system", "content": lab.SYSTEM}, {"role": "user", "content": "Document: x (y).\n## Pieces\n"}]
    call.chat(EXT, m, None, "label")
    call.chat(EXT, m, None, "label")
    assert len(fake.calls) == 1 and call.cached == 1
    with pytest.raises(cl.BudgetReached):
        call.chat(EXT, m + [{"role": "user", "content": "other"}], None, "label")


def test_spend_uses_reported_cost_and_the_cap_stops(tmp_path):
    fake = FakeModel()
    call = caller(tmp_path, fake, max_usd=0.0015)
    m = lambda s: [{"role": "system", "content": lab.SYSTEM}, {"role": "user", "content": f"Document: x (y). {s}\n## Pieces\n"}]
    call.chat(EXT, m("a"), None, "label")
    s = cl.load_spend(tmp_path / "spend.json")
    assert s["openrouter_usd"] == pytest.approx(0.001) and s["by_model"]["openrouter:anthropic/claude-opus-4.5"]["calls"] == 1
    call.chat(EXT, m("b"), None, "label")
    with pytest.raises(cl.SpendStopped):
        call.chat(EXT, m("c"), None, "label")
    assert len(fake.calls) == 2


def test_azure_spend_uses_list_price(tmp_path):
    fake = FakeModel(readback_answer="yes")
    call = caller(tmp_path, fake)
    call.chat(CHK, [{"role": "system", "content": readback.SYSTEM}, {"role": "user", "content": "x"}], None, "readback")
    s = cl.load_spend(tmp_path / "spend.json")
    assert s["azure_usd"] == pytest.approx(100 * 0.25e-6 + 20 * 2e-6)


def _openrouter(handler, monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", FAKE_KEY)
    return cl.OpenRouter(transport=httpx.MockTransport(handler))


def test_openrouter_sends_the_key_only_as_bearer(monkeypatch):
    seen = {}

    def handler(req: httpx.Request):
        seen["headers"] = dict(req.headers)
        seen["body"] = req.content.decode()
        seen["url"] = str(req.url)
        return httpx.Response(200, json={"choices": [{"message": {"content": "{}"}, "finish_reason": "stop"}],
                                         "usage": {"prompt_tokens": 5, "completion_tokens": 2, "cost": 0.0001}})
    o = _openrouter(handler, monkeypatch)
    msg, usage = o.chat("anthropic/claude-opus-4.5", [{"role": "user", "content": "hi"}], None, 100)
    assert seen["headers"]["authorization"] == f"Bearer {FAKE_KEY}"
    assert FAKE_KEY not in seen["body"] and FAKE_KEY not in seen["url"]
    assert sum(FAKE_KEY in v for v in seen["headers"].values()) == 1
    body = json.loads(seen["body"])
    assert body["usage"] == {"include": True} and "reasoning" not in body and "thinking" not in body
    assert usage["cost"] == 0.0001


def test_402_stops_without_retry_and_never_shows_the_key(monkeypatch, tmp_path, capsys):
    n = {"calls": 0}

    def handler(req):
        n["calls"] += 1
        return httpx.Response(402, text=f"Key limit reached for {FAKE_KEY}")
    o = _openrouter(handler, monkeypatch)
    call = cl.Caller("t", cache=tmp_path / "c", spend_path=tmp_path / "s.json", pause=0, sleep=lambda s: None,
                     chat_fns={"openrouter": lambda m, ms, rf, e, mt: o.chat(m, ms, rf, mt)})
    with pytest.raises(cl.SpendStopped) as ex:
        call.chat(EXT, [{"role": "user", "content": "x"}], None, "label")
    assert n["calls"] == 1 and FAKE_KEY not in str(ex.value)
    assert FAKE_KEY not in capsys.readouterr().out


def test_429_is_retried_with_backoff(monkeypatch, tmp_path):
    n = {"calls": 0}

    def handler(req):
        n["calls"] += 1
        if n["calls"] < 3:
            return httpx.Response(429, text="slow down")
        return httpx.Response(200, json={"choices": [{"message": {"content": "{}"}, "finish_reason": "stop"}],
                                         "usage": {"prompt_tokens": 5, "completion_tokens": 2}})
    o = _openrouter(handler, monkeypatch)
    waits = []
    call = cl.Caller("t", cache=tmp_path / "c", spend_path=tmp_path / "s.json", pause=0, sleep=waits.append,
                     chat_fns={"openrouter": lambda m, ms, rf, e, mt: o.chat(m, ms, rf, mt)})
    call.chat(EXT, [{"role": "user", "content": "x"}], None, "label")
    assert n["calls"] == 3 and waits[:2] == [15, 30]
    s = cl.load_spend(tmp_path / "s.json")
    assert s["openrouter_usd"] == pytest.approx(5 * 5e-6 + 2 * 25e-6)   # no reported cost: the listed price


def test_key_status_never_returns_the_key(monkeypatch):
    def handler(req):
        return httpx.Response(200, json={"data": {"label": FAKE_KEY[:12], "limit": 50, "usage": 3.2, "limit_remaining": 46.8}})
    st = _openrouter(handler, monkeypatch).key_status()
    assert st["limit_remaining"] == 46.8 and FAKE_KEY[:12] not in json.dumps(st)


def test_cache_files_never_hold_the_key(monkeypatch, tmp_path):
    def handler(req):
        return httpx.Response(200, json={"choices": [{"message": {"content": "{}"}, "finish_reason": "stop"}],
                                         "usage": {"prompt_tokens": 5, "completion_tokens": 2, "cost": 0.0}})
    o = _openrouter(handler, monkeypatch)
    call = cl.Caller("t", cache=tmp_path / "c", spend_path=tmp_path / "s.json", pause=0, sleep=lambda s: None,
                     chat_fns={"openrouter": lambda m, ms, rf, e, mt: o.chat(m, ms, rf, mt)})
    call.chat(EXT, [{"role": "user", "content": "x"}], None, "label")
    for f in list((tmp_path / "c").glob("*")) + [tmp_path / "s.json"]:
        assert FAKE_KEY not in f.read_text(encoding="utf-8")


def test_pick_model_prefers_the_4_5_ids():
    ms = [{"id": "anthropic/claude-opus-4.1", "created": 2}, {"id": "anthropic/claude-opus-4.5", "created": 1,
                                                                "pricing": {"prompt": "0.000005", "completion": "0.000025"}}]
    m = cl.pick_model(ms, "opus")
    assert m["id"] == "anthropic/claude-opus-4.5" and cl.price_of(m) == {"in": 5e-6, "out": 25e-6}


def test_runner_stops_cleanly_and_prints_the_resume_command(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(run, "DRAFTS", tmp_path)
    monkeypatch.setattr(cl, "SPEND", tmp_path / "spend.json")
    monkeypatch.setattr(run, "resolve_models", lambda e, **k: (EXT, CHK, {}))

    class O:
        def key_status(self):
            return {"limit": 50, "usage": 0, "limit_remaining": 50}
    monkeypatch.setattr(cl, "OpenRouter", O)

    def stop(*a, **k):
        raise cl.SpendStopped("OpenRouter answered 402")
    monkeypatch.setattr(run, "run_target", stop)
    rc = run.main(["--run-id", "t1", "cfr-42-422-572"])
    out = capsys.readouterr().out
    assert rc == 2 and "--resume" in out and "t1" in out
    st = json.loads((tmp_path / "v3-t1" / "_state.json").read_text(encoding="utf-8"))
    assert st["stopped"].startswith("SpendStopped") and st["done"] == []


def test_dry_run_counts_real_prompts_without_calling(monkeypatch):
    p = run.plan_doc("cfr-42-422-572", True)
    assert p["rows"][("label", "extractor")]["in"] > 1000
