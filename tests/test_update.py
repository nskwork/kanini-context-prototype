"""The update step (ingest/v3/update.py): carry over unchanged rules with no model call, send changed ones to the agent,
report what differs, and take an accepted draft in. No network and no model: the agent is replaced by a fake."""
from __future__ import annotations

import copy
import json
import shutil

import pytest

from kanini_context.curation import checks, pdftext
from kanini_context.ingest import metadata
from kanini_context.ingest.v3 import update as up

SID, FILE = "mcd-lcd-l39237", "LCD-L39237-v13.pdf"
pytestmark = pytest.mark.skipif(not (pdftext.RAW / FILE).exists(), reason="saved LCD copy not present")
OLD, NEW = "less than 45 mL/min/1.73 m2", "less than 40 mL/min/1.73 m2"


@pytest.fixture()
def drafts(tmp_path, monkeypatch):
    monkeypatch.setattr(up, "DRAFTS", tmp_path / "drafts")
    return tmp_path / "drafts"


@pytest.fixture()
def changed_copy(monkeypatch):
    """A new copy whose GFR limit is 40: the saved copy's text with one phrase changed (page text is patched, the
    file itself is a placeholder so the checks find it)."""
    name = "incoming/test-l39237-changed.pdf"
    (pdftext.RAW / "incoming").mkdir(parents=True, exist_ok=True)
    shutil.copy2(pdftext.RAW / FILE, pdftext.RAW / name)
    real = pdftext.pages
    assert any(OLD in pdftext.normalise(t) for t in real(FILE))

    def fake(f):
        return [pdftext.normalise(t).replace(OLD, NEW) for t in real(FILE)] if f == name else real(f)
    for mod in (pdftext, checks, metadata, up):
        monkeypatch.setattr(mod, "pages", fake)
    yield name
    (pdftext.RAW / name).unlink()


def approved():
    return json.loads(up.approved_file(SID).read_text(encoding="utf-8"))


def test_an_unchanged_copy_is_carried_over_with_no_model_call(drafts, tmp_path):
    copy_ = tmp_path / "new.pdf"
    shutil.copy2(pdftext.RAW / FILE, copy_)
    out = up.update(SID, str(copy_), no_model=False, extractor="opus", max_usd=0, log=lambda m: None)
    d = json.loads((out / up.approved_file(SID).name).read_text(encoding="utf-8"))
    assert {r["status"] for r in d["review"]["rules"]} == {"unchanged"}
    assert d["review"]["model_calls"] == 0 and d["review"]["check_failures"] == []
    assert [r["rule_key"] for r in d["rules"]] == [r["rule_key"] for r in approved()["rules"]]
    assert "can be dismissed" in (out / "report.md").read_text(encoding="utf-8")
    (pdftext.RAW / "incoming" / "new.pdf").unlink()


def test_a_changed_rule_goes_to_the_agent_and_the_report_shows_the_new_value(drafts, changed_copy, monkeypatch):
    a = approved()

    def fake_agent(sid, extractor, max_usd, log, checker_on="auto"):
        d = copy.deepcopy(a)
        r = d["rules"][0]
        r["rule_key"] = "kc:rule/esa-ckd-nd/agent-1"   # the agent names its own rules; the update keeps the approved key
        r["quote"] = r["quote"].replace(OLD, NEW)
        next(q for q in r["requirements"] if q["element"] == "LOINC|98979-8")["test"]["value"] = 40
        d["review"] = {"rule_reviews": {"kc:rule/esa-ckd-nd/agent-1": {"flags": [{"layer": "quiz", "message": "check the new limit"}]}}}
        return d, {"calls": 7, "cached": 0}
    monkeypatch.setattr(up, "draft_with_agent", fake_agent)
    out = up.update(SID, str(pdftext.RAW / changed_copy), no_model=False, extractor="opus", max_usd=0, log=lambda m: None)
    d = json.loads((out / up.approved_file(SID).name).read_text(encoding="utf-8"))
    st = {r["rule"]: r["status"] for r in d["review"]["rules"]}
    assert st["kc:rule/esa-ckd-nd/L39237"] == "changed" and st["kc:rule/esa-ckd-nd/L39237-record"] == "unchanged"
    gfr = next(q for q in d["rules"][0]["requirements"] if q["element"] == "LOINC|98979-8")
    assert d["rules"][0]["rule_key"] == "kc:rule/esa-ckd-nd/L39237" and gfr["test"]["value"] == 40
    assert d["review"]["model_calls"] == 7 and d["review"]["check_failures"] == []
    rep = (out / "report.md").read_text(encoding="utf-8")
    assert "| kc:rule/esa-ckd-nd/L39237 | requirement LOINC|98979-8 value | 45 | 40 |" in rep
    assert "quiz: check the new limit" in rep and "patients" in rep


def test_with_no_model_a_changed_rule_stays_and_its_check_fails(drafts, changed_copy):
    out = up.update(SID, str(pdftext.RAW / changed_copy), no_model=True, extractor="opus", max_usd=0, log=lambda m: None)
    d = json.loads((out / up.approved_file(SID).name).read_text(encoding="utf-8"))
    assert d["review"]["model_calls"] == 0 and any("quote not at page" in e for e in d["review"]["check_failures"])


def test_accept_takes_the_draft_in_without_approving_it(drafts, tmp_path, monkeypatch):
    rules, raw = tmp_path / "rules", tmp_path / "raw"
    rules.mkdir()
    (raw / "incoming").mkdir(parents=True)
    rp = up.approved_file(SID)
    shutil.copy2(rp, rules / rp.name)
    manifest = tmp_path / "manifest.json"
    m = json.loads(up.MANIFEST_PATH.read_text(encoding="utf-8"))
    for x in m:
        if x["source_id"] == SID:
            x["change_flags"] = [{"detected_at": "2026-12-07T02:00:00-06:00", "applies_from": "2026-12-01",
                                  "saved_as": "raw/incoming/new.pdf"}]
    manifest.write_text(json.dumps(m), encoding="utf-8")
    shutil.copy2(pdftext.RAW / FILE, raw / "incoming" / "new.pdf")
    d = approved()
    d["review"] = {"status": "draft", "pipeline": "update", "base_sha": d["review"]["reviewed_sha"], "new_copy": "incoming/new.pdf",
                   "model_calls": 0, "drafted_at": "2026-12-07T12:00:00-06:00", "check_failures": []}
    (drafts / f"update-{SID}-20261207").mkdir(parents=True)
    (drafts / f"update-{SID}-20261207" / rp.name).write_text(json.dumps(d), encoding="utf-8")
    monkeypatch.setattr(up, "RULES", rules)
    monkeypatch.setattr(up, "RAW", raw)
    monkeypatch.setattr(up, "MANIFEST_PATH", manifest)
    assert up.accept(SID, "Test Reviewer", log=lambda s: None) == 0
    x = next(e for e in json.loads(manifest.read_text(encoding="utf-8")) if e["source_id"] == SID)
    assert (raw / x["file"]).exists() and x["change_flags"][0]["state"] == "reviewed"
    assert x["checks"][-1]["by"] == "Test Reviewer"
    taken = json.loads((rules / rp.name).read_text(encoding="utf-8"))
    assert taken["review"]["reviewed_by"] == [] and "Test Reviewer" in taken["review"]["drafted_by"]


def test_accept_refuses_a_draft_that_fails_its_checks(drafts, tmp_path):
    rp = up.approved_file(SID)
    d = approved()
    d["review"] = {"status": "draft", "check_failures": ["quote not at page 7"], "base_sha": d["review"]["reviewed_sha"]}
    (drafts / f"update-{SID}-20261207").mkdir(parents=True)
    (drafts / f"update-{SID}-20261207" / rp.name).write_text(json.dumps(d), encoding="utf-8")
    assert up.accept(SID, "Test Reviewer", log=lambda s: None) == 1


def test_06_the_cap_counts_from_this_update(monkeypatch):
    """--max-usd is what this update may add, not a cap on the running total of all earlier runs."""
    from kanini_context.ingest.v3 import client as cl
    from kanini_context.ingest.v3 import run as v3
    seen = {}

    class FakeCaller:
        def __init__(self, run_id, max_calls, max_usd):
            seen["max_usd"] = max_usd
            self.calls = self.cached = 0
            self.used = {}

    monkeypatch.setattr(cl, "load_spend", lambda path=None: {"openrouter_usd": 25.5, "azure_usd": 0.0})
    monkeypatch.setattr(cl, "Caller", FakeCaller)
    monkeypatch.setattr(v3, "resolve_models", lambda e, **k: (cl.Model("openrouter", "x"), cl.Model("openrouter", "y"), {}))
    monkeypatch.setattr(v3, "run_target", lambda *a, **k: {"rules": []})
    up.draft_with_agent(SID, "opus", 10.0, lambda m: None)
    assert seen["max_usd"] == 35.5


def test_07_accept_waits_for_the_new_edition_to_take_effect(drafts, monkeypatch, capsys):
    """A rule file holds one edition: an edition that starts later is taken in on or after its date, so the edition in
    force until then stays in the release."""
    import datetime as dt
    rp = up.approved_file(SID)
    d = approved()
    d["edition"]["valid_from"] = "2027-01-01"
    d["review"] = {"status": "draft", "pipeline": "update", "base_sha": d["review"]["reviewed_sha"], "new_copy": "incoming/new.pdf",
                   "model_calls": 0, "drafted_at": "2026-12-07T12:00:00-06:00", "check_failures": []}
    (drafts / f"update-{SID}-20261207").mkdir(parents=True)
    (drafts / f"update-{SID}-20261207" / rp.name).write_text(json.dumps(d), encoding="utf-8")
    before = rp.read_bytes()
    monkeypatch.setattr(up, "today", lambda: dt.date(2026, 12, 7))
    assert up.accept(SID, "Test Reviewer", log=lambda s: None) == 1
    assert "takes effect on 2027-01-01" in capsys.readouterr().out
    assert rp.read_bytes() == before


def test_08_a_changed_rule_pairs_with_the_draft_by_its_quote():
    """The agent named the subject and key differently and the page moved: the rule pairs by its quote. The approved
    rule's key, kind, subject, scope and conditions stay; wording, page and requirements come from the draft."""
    a = approved()
    old = a["rules"][0]
    new_quote = old["quote"].replace("at initiation", "when therapy starts") + " (revised in the new edition)"
    drafted = {"rules": [
        {"rule_key": "kc:rule/part-b-drug/draft-0", "rule_kind": "documentation_requirement", "subject": {"code_list": "part-b"},
         "locator": {"page": 2}, "quote": "A member cannot be required under this policy to change a current drug/product."},
        {"rule_key": "kc:rule/iv-iron/draft-0", "rule_kind": "other_kind", "subject": {"code_list": "iv-iron"},
         "scope": old["scope"], "locator": {"page": 10}, "quote": new_quote,
         "requirements": [dict(r, lookback="365 days") for r in old["requirements"]]},
    ]}
    status = [{"rule": old["rule_key"], "status": "changed"}]
    d, notes = up.merge(a, a, status, drafted)
    r = d["rules"][0]
    assert r["rule_key"] == old["rule_key"] and r["subject"] == old["subject"] and r["rule_kind"] == old["rule_kind"]
    assert r["locator"]["page"] == 10 and r["quote"] == new_quote
    assert r["requirements"] and all(x.get("lookback") == "365 days" for x in r["requirements"])
    assert any("different subject" in n for n in notes) and any("different rule_kind" in n for n in notes)
    assert any("draft-0 (documentation_requirement, page 2)" in n for n in notes)   # the unrelated rule stays a suggestion


def test_09_an_unrelated_draft_is_not_paired():
    a = approved()
    old = a["rules"][0]
    drafted = {"rules": [{"rule_key": "kc:rule/x/draft-0", "rule_kind": old["rule_kind"], "subject": {"code": "HCPCS|J9999"},
                          "locator": {"page": 4}, "quote": "Bevacizumab may be covered when any of the criteria are satisfied."}]}
    d, notes = up.merge(a, a, [{"rule": old["rule_key"], "status": "changed"}], drafted)
    assert d["rules"][0] == old
    assert any("drafted no matching rule" in n for n in notes)


def test_10_a_new_policy_number_reaches_the_citation():
    d = {"authority": {"citation": "UHC MA Drug Policy IAP.001.30", "title": "Step Therapy Programs (IAP.001.30)"}}
    notes = []
    up.renumber(d, "Policy Number: IAP.001.30 Effective Date: July 1, 2026",
                "Policy Number: IAP.001.32 Effective Date: January 1, 2027", notes)
    assert d["authority"] == {"citation": "UHC MA Drug Policy IAP.001.32", "title": "Step Therapy Programs (IAP.001.32)"}
    assert notes == ["policy number IAP.001.30 -> IAP.001.32: authority citation and title updated"]
    d2 = {"authority": {"citation": "LCD L34356"}}
    up.renumber(d2, "version 35", "version 36", notes)
    assert d2["authority"]["citation"] == "LCD L34356"
