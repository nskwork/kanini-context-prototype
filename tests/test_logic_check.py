"""The logic check (curation/checks.py): small hand-made quotes and rules, one test per trigger.
No database and no source PDFs: the page text is supplied by the test."""
from __future__ import annotations

import copy
import json

import pytest

from kanini_context.curation import checks
from kanini_context.curation.checks import Report, check_logic

HB = "LOINC|718-7"
HCT = "LOINC|4544-3"
GFR = "LOINC|98979-8"
CR_DATE = "LOINC|2160-0|date"


def rq(element, op=None, value=None, unit=None, group=1, logic="all", **kw):
    test = {"op": op or "present"}
    if value is not None:
        test["value"] = value
    if unit:
        test["unit"] = unit
    return {"group": group, "logic": logic, "element": element, "test": test, "when": "both", **kw}


def rule(quote, reqs=(), payload=None, kind="coverage_criteria", conditions=None):
    return {"rule_key": "kc:rule/test", "rule_kind": kind, "quote": quote, "locator": {"page": 1},
            "payload": payload or {"logic": "all", "indication": "test"}, "conditions": conditions or [],
            "requirements": list(reqs)}


@pytest.fixture()
def page(monkeypatch):
    """Set the cited page's text (for the two sentences after a quote)."""
    text = {"t": ""}
    monkeypatch.setattr(checks, "locate_text", lambda f, loc: text["t"])
    return text


def flags(r, siblings=None, blocking=True):
    rep = Report("t")
    check_logic(rep, "test.pdf", r, siblings or [r], blocking)
    return rep


# --- comparators ---------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("phrase,op,ok", [
    ("less than 45", "lt", True), ("below 45", "lt", True), ("under 45", "lt", True), ("< 45", "lt", True),
    ("less than 45", "le", False), ("less than 45", "lte", False),
    ("45 or less", "le", True), ("no more than 45", "le", True), ("up to 45", "lte", True), ("at most 45", "le", True),
    ("<= 45", "le", True), ("≤ 45", "le", True), ("no more than 45", "lt", False),
    ("greater than 45", "gt", True), ("above 45", "gt", True), ("over 45", "gt", True), ("> 45", "gt", True),
    ("greater than 45", "ge", False),
    ("at least 45", "ge", True), ("45 or more", "gte", True), ("no less than 45", "ge", True), ("≥ 45", "ge", True),
    ("equal to or greater than 45", "gte", True), ("at least 45", "gt", False),
], ids=lambda x: str(x))
def test_comparator(page, phrase, op, ok):
    r = rule(f"Glomerular filtration rate (GFR) {phrase} mL/min/1.73 m2", [rq(GFR, op, 45, "mL/min/{1.73_m2}")])
    rep = flags(r)
    assert (not rep.errors) == ok, rep.errors


def test_comparator_ties_the_number_to_its_element(page):
    # two tests share the value 60: each comparator is read from the words after its own element's name
    q = "creatinine clearance less than 60 ml/min, or glomerular filtration rate (GFR) at least 60 mL/min/1.73 m2"
    good = rule(q, [rq("LOINC|2164-2", "lt", 60, "mL/min", logic="any"), rq(GFR, "gte", 60, "mL/min/{1.73_m2}", logic="any")])
    assert not flags(good).errors
    bad = copy.deepcopy(good)
    bad["requirements"][1]["test"]["op"] = "lt"
    assert any("98979-8 test is lt 60" in e for e in flags(bad).errors)


# --- and / or ------------------------------------------------------------------------------------------------------

def test_or_with_all_is_flagged(page):
    q = "Anemia of CKD with a Hb < 10 g/dL or a HCT < 30% at initiation of therapy"
    ok = rule(q, [rq(HB, "lt", 10, "g/dL", logic="any"), rq(HCT, "lt", 30, "%", logic="any")])
    assert not flags(ok).errors
    bad = rule(q, [rq(HB, "lt", 10, "g/dL", logic="all"), rq(HCT, "lt", 30, "%", logic="all")])
    assert any("with 'or', but the rule requires both" in e for e in flags(bad).errors)


def test_or_across_groups_with_all_is_flagged(page):
    q = "Hb < 10 g/dL or HCT < 30%"
    bad = rule(q, [rq(HB, "lt", 10, "g/dL", group=1), rq(HCT, "lt", 30, "%", group=2)], payload={"logic": "all", "indication": "x"})
    assert any("requires both" in e for e in flags(bad).errors)
    ok = rule(q, [rq(HB, "lt", 10, "g/dL", group=1), rq(HCT, "lt", 30, "%", group=2)], payload={"logic": "any", "indication": "x"})
    assert not flags(ok).errors


def test_and_with_any_is_flagged(page):
    q = "Hb < 10 g/dL and HCT < 30% are both required"
    bad = rule(q, [rq(HB, "lt", 10, "g/dL", logic="any"), rq(HCT, "lt", 30, "%", logic="any")])
    assert any("with 'and', but the rule accepts either" in e for e in flags(bad).errors)
    ok = rule(q, [rq(HB, "lt", 10, "g/dL"), rq(HCT, "lt", 30, "%")])
    assert not flags(ok).errors


def test_either_and_alternatively(page):
    for q in ("Hb < 10 g/dL, alternatively HCT < 30%", "either Hb < 10 g/dL either HCT < 30%"):
        bad = rule(q, [rq(HB, "lt", 10, "g/dL"), rq(HCT, "lt", 30, "%")])
        assert any("requires both" in e for e in flags(bad).errors), q


def test_any_of_the_criteria(page):
    q = "covered when any of the criteria listed below are satisfied"
    docs = [rq("KCDE|a", group=1, logic="all"), rq("KCDE|b", group=1, logic="all")]
    assert any("any one of the criteria" in e for e in flags(rule(q, docs)).errors)
    docs_any = [dict(d, logic="any") for d in docs]
    assert not flags(rule(q, docs_any)).errors


# --- exceptions ----------------------------------------------------------------------------------------------------

def test_exception_in_the_quote_needs_a_condition(page):
    q = "Prior authorization is required for J1439 unless the member is on dialysis."
    bare = rule(q, kind="approval_required", payload={"required": True})
    assert any("'unless'" in e for e in flags(bare).errors)
    with_cond = rule(q, kind="approval_required", payload={"required": True},
                     conditions=[{"fact": "dialysis_status", "op": "in", "value": ["none"]}])
    assert not flags(with_cond).errors


def test_exception_in_the_next_two_sentences(page):
    q = "Prior authorization is required for J1439."
    page["t"] = q + " This applies to all plans. However, emergency care is exempt. A third sentence."
    bare = rule(q, kind="approval_required", payload={"required": True})
    assert any("'However'" in e for e in flags(bare).errors)
    exemption = {"rule_key": "kc:rule/e", "rule_kind": "exemption", "quote": "not required for emergency care",
                 "conditions": [{"fact": "encounter_type", "op": "in", "value": ["emergency"]}]}
    assert not flags(bare, siblings=[bare, exemption]).errors
    noted = rule(q, payload={"logic": "all", "indication": "x", "not_modelled": ["Emergency care exempt (page 1)"]})
    assert not flags(noted).errors


def test_exception_beyond_two_sentences_is_not_read(page):
    q = "Prior authorization is required for J1439."
    page["t"] = q + " One. Two. Three. However, emergency care is exempt."
    assert not flags(rule(q, kind="approval_required", payload={"required": True})).errors


@pytest.mark.parametrize("word", ["except", "provided that", "other than", "with the exception of"])
def test_exception_words(page, word):
    q = f"Required for all members {word} hospice enrollees."
    assert any(word in e.lower() for e in flags(rule(q, kind="approval_required", payload={"required": True})).errors)


# --- units ---------------------------------------------------------------------------------------------------------

def test_unit_mismatch(page):
    q = "Hb < 10 g/dL"
    assert not flags(rule(q, [rq(HB, "lt", 10, "g/dL")])).errors
    errs = flags(rule("Hb < 10 mg/dL", [rq(HB, "lt", 10, "g/dL")])).errors
    assert any("differs from the quote's mg/dl" in e for e in errs)
    errs = flags(rule(q, [rq(HB, "lt", 10, "mg/dL")])).errors
    assert any("registered unit g/dL" in e for e in errs)


def test_unit_case_and_spacing_do_not_matter(page):
    q = "creatinine clearance less than 60 ml/min"
    assert not flags(rule(q, [rq("LOINC|2164-2", "lt", 60, "mL/min")])).errors


def test_hours_against_days(page):
    ok = rule("no later than 72 hours after receipt", kind="decision_timeframe", payload={"standard_hours": 72})
    assert not flags(ok).errors
    bad = rule("no later than 14 days after receipt", kind="decision_timeframe", payload={"standard_hours": 14})
    assert any("standard_hours 14: the quote gives 14 in day" in e for e in flags(bad).errors)


# --- lookback ------------------------------------------------------------------------------------------------------

def test_lookback_must_be_recorded(page):
    q = "Most recent creatinine within the past month prior to initiation"
    assert not flags(rule(q, [rq(CR_DATE, lookback="1 month")])).errors
    assert any("no matching requirement has a lookback" in e for e in flags(rule(q, [rq(CR_DATE)])).errors)
    assert any("but the lookback is 3 months" in e for e in flags(rule(q, [rq(CR_DATE, lookback="3 months")])).errors)


@pytest.mark.parametrize("phrase,lb", [("in the last 30 days", "30 days"), ("within 90 days", "90 days"),
                                       ("within the past 365 days", "365 days"), ("in the past year", "1 year")])
def test_lookback_phrases(page, phrase, lb):
    q = f"Serum creatinine {phrase}"
    assert not flags(rule(q, [rq(CR_DATE, lookback=lb)])).errors
    assert flags(rule(q, [rq(CR_DATE)])).errors


# --- blocking -------------------------------------------------------------------------------------------------------

def test_blocks_drafts_and_warns_on_approved(page):
    bad = rule("Hb < 10 g/dL", [rq(HB, "le", 10, "g/dL")])
    draft = flags(bad, blocking=True)
    assert draft.errors and not draft.warnings and draft.checks_fired() == {"logic"}
    approved = flags(bad, blocking=False)
    assert approved.warnings and not approved.errors


def test_is_draft():
    assert checks.is_draft({"review": {"status": "draft"}})
    assert not checks.is_draft({"review": {"reviewed_by": ["A"]}})
    assert not checks.is_draft({"review": {"reviewed_by": []}})   # curated, waiting for its approver: warned, not blocked


def test_check_file_blocks_a_draft_and_warns_otherwise(tmp_path):
    """The step therapy file's lookback finding: a warning on the approved file, an error on the same file as a draft."""
    d = json.loads((checks.RULES / "uhc-ma-partb-step-therapy.json").read_text(encoding="utf-8"))
    p = tmp_path / "f.json"
    for review, blocked in (({"reviewed_by": []}, False), ({"status": "draft"}, True)):
        p.write_text(json.dumps({**d, "review": review}), encoding="utf-8")
        rep = checks.check_file(p)
        assert bool(rep.errors) == blocked and bool(rep.warnings) != blocked
        assert all(c == "logic" for c, _, _ in rep.findings)


def test_approved_files_pass_with_logic_warnings_only():
    """The approved rule files still pass (the release builds); any logic finding on them is a warning."""
    for p in sorted(checks.RULES.glob("*.json")):
        rep = checks.check_file(p)
        assert not rep.errors, (p.name, rep.errors)
        assert all(c == "logic" for c, lvl, _ in rep.findings if lvl == "warning")
