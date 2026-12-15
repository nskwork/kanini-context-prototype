"""v5 scorer fixes: pairing by phase, program entry matching, decision-level agreement. No network, no model."""
import copy
import json
from pathlib import Path

from kanini_context.eval import golden

RULES = Path(__file__).resolve().parents[1] / "kanini_context" / "rules"


def _load(name):
    return json.loads((RULES / name).read_text(encoding="utf-8"))


def _record(d, suffix):
    return next(r for r in d["rules"] if r["rule_key"].endswith(suffix))


def test_one_missing_phase_test_counts_once():
    a = _load("mcd-lcd-l39237.json")
    c = copy.deepcopy(a)
    rec = _record(c, "L39237-record")
    # drop the ferritin test made at the initial request; the continuation limit stays
    rec["requirements"] = [q for q in rec["requirements"] if not (q["element"] == "LOINC|2276-4" and q.get("when") == "initial")]
    errs = [e for e in golden.compare(a, c)["errors"] if "2276-4" in e["field"]]
    assert [(e["field"], e["got"]) for e in errs] == [("requirement LOINC|2276-4", "missing")]


def test_a_wrong_phase_is_still_scored():
    a = _load("mcd-lcd-l39237.json")
    c = copy.deepcopy(a)
    q = next(q for q in _record(c, "L39237-record")["requirements"] if q["element"] == "LOINC|718-7")
    q["when"] = "initial"
    errs = [e for e in golden.compare(a, c)["errors"] if "718-7" in e["field"]]
    assert [(e["field"], e["expected"], e["got"]) for e in errs] == [("requirement LOINC|718-7 when", "both", "initial")]


def test_a_short_program_title_pairs_but_its_key_is_still_scored():
    a = _load("cms-pa-programs.json")
    c = copy.deepcopy(a)
    e = next(x for x in c["programs"] if x["authority"]["key"] == "CMS-WISER")
    e["authority"]["key"], e["authority"]["title"] = "CMS-WM", "WISeR Model"
    errs = golden.compare(a, c)["errors"]
    assert not [x for x in errs if x["field"] == "entry found"]
    assert [(x["entry"], x["got"]) for x in errs if x["field"] == "authority.key"] == [("CMS-WISER", "CMS-WM")]


def test_a_program_never_pairs_across_source_documents():
    a = _load("cms-pa-programs.json")
    c = copy.deepcopy(a)
    e = next(x for x in c["programs"] if x["authority"]["key"] == "CMS-WISER")
    e["authority"]["key"], e["source_id"] = "CMS-WM", "cms-asc-pa-demo"
    errs = golden.compare(a, c)["errors"]
    assert ("CMS-WISER", "entry found") in [(x.get("entry"), x["field"]) for x in errs]


def test_decisions_agree_on_an_identical_draft_and_facts_are_restored():
    a = _load("mcd-article-a58982.json")
    before = dict(golden.ELEMENT_FACT)
    r = golden.compare(a, copy.deepcopy(a))
    assert r["decision_agree"] == r["decision_patients"] > 0
    assert r["decision_rules_agree"] == r["decision_rules"]
    assert golden.ELEMENT_FACT == before


def test_merging_alternatives_into_one_all_group_changes_decisions():
    a = _load("mcd-article-a58982.json")
    c = copy.deepcopy(a)
    for q in _record(c, "A58982-record")["requirements"]:   # every item in one 'all' group
        q["group"], q["logic"] = 1, "all"
    r = golden.compare(a, c)
    assert r["decision_agree"] < r["decision_patients"]
    # the old boundary patients cannot see it: an element with no fact makes the record rule 'unknown'
    ra, rc = _record(a, "A58982-record"), _record(c, "A58982-record")
    assert not golden.meaning_check(ra, rc)


def test_a_phase_error_changes_decisions():
    a = _load("mcd-article-a58982.json")
    c = copy.deepcopy(a)
    for q in _record(c, "A58982-record")["requirements"]:
        q["when"] = "initial"
    r = golden.compare(a, c)
    assert r["decision_agree"] < r["decision_patients"]


def test_a_missed_rule_counts_against_no_rule():
    a = _load("mcd-article-a58982.json")
    c = copy.deepcopy(a)
    c["rules"] = [r for r in c["rules"] if not r["rule_key"].endswith("A58982-record")]
    r = golden.compare(a, c)
    rec = next(x for x in r["decisions"] if x["rule"].endswith("A58982-record"))
    assert rec["draft_rule"] is None and rec["agree"] == 0
    assert r["decision_rules_agree"] == r["decision_rules"] - 1
