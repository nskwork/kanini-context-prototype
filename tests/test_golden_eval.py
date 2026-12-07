"""Golden evaluation (kanini_context/eval/golden.py): the mutation test, the self comparison, and the Python copy of
kc_api.evaluate_requirements checked against the database function."""
from __future__ import annotations

import copy
import datetime as dt
import json

import pytest

from kanini_context.eval import golden
from kanini_context.eval.golden import MUTATIONS, RULES, compare, mutation_test

APPROVED = sorted(RULES.glob("*.json"))


@pytest.mark.parametrize("path", APPROVED, ids=lambda p: p.name)
def test_approved_file_against_itself_scores_100(path):
    d = json.loads(path.read_text(encoding="utf-8"))
    r = compare(d, copy.deepcopy(d))
    assert r["field_accuracy"] == 1.0 and r["errors"] == [] and r["meaning_errors"] == 0
    assert r["rules_found"] == r["rules_approved"] and r["rules_invented"] == 0
    assert r["codes_precision"] == 1.0 and r["codes_recall"] == 1.0


@pytest.fixture(scope="module")
def mutations():
    return {r["mutation"]: r for r in mutation_test()}


@pytest.mark.parametrize("name,expected", [(m[0], m[3]) for m in MUTATIONS])
def test_each_mutation_is_caught_by_its_layer(mutations, name, expected):
    r = mutations[name]
    assert expected <= set(r["caught_by"]), r


def test_lt_to_le_passes_the_numbers_check(mutations):
    """The number 45 still appears in the quote: only the logic and meaning layers see the change."""
    r = mutations["L39237 GFR test lt changed to le"]
    assert "numbers" not in r["caught_by"] and {"logic", "meaning"} <= set(r["caught_by"])


def test_wrong_jurisdiction_only_the_field_comparison(mutations):
    r = mutations["L39237 bound to J15 instead of JJ"]
    assert r["caught_by"] == ["field comparison"]


def test_removed_exemption_is_not_seen_by_logic(mutations):
    """No remaining quote mentions the emergency exception, so the logic check cannot see that it went."""
    r = mutations["UHC emergency exemption removed"]
    assert "logic" not in r["caught_by"] and "field comparison" in r["caught_by"]


def test_meaning_error_even_when_numbers_are_in_the_quote():
    d = json.loads((RULES / "mcd-lcd-l39237.json").read_text(encoding="utf-8"))
    c = golden.as_draft(d)
    golden._m_gfr_le(c)
    diffs = golden.meaning_check(d["rules"][0], c["rules"][0])
    assert diffs and all(x["facts"].get("egfr") == 45 for x in diffs)


def test_minus_interval_follows_calendar_months():
    assert golden.minus_interval(dt.date(2026, 3, 31), "1 month") == dt.date(2026, 2, 28)
    assert golden.minus_interval(dt.date(2026, 11, 15), "1 mon") == dt.date(2026, 10, 15)
    assert golden.minus_interval(dt.date(2026, 11, 15), "30 days") == dt.date(2026, 10, 16)


def test_candidates_folder(tmp_path):
    d = json.loads((RULES / "mcd-lcd-l39237.json").read_text(encoding="utf-8"))
    c = golden.as_draft(d)
    golden._m_45_54(c)
    (tmp_path / "mcd-lcd-l39237.json").write_text(json.dumps(c), encoding="utf-8")
    [r] = golden.score_candidates(tmp_path)
    assert r["approved"] == "mcd-lcd-l39237.json" and not r["checks_pass"]
    assert r["meaning_errors"] > 0 and r["field_accuracy"] < 1
    assert any(e["field"].endswith("value") and "numbers" in e["caught_by_checks"] for e in r["errors_checked"])


# --- the Python evaluator agrees with kc_api.evaluate_requirements ---------------------------------------------------

def _db_rules(db) -> dict[str, dict]:
    """Every loaded rule with requirements, in the form the resolver passes to evaluate_requirements."""
    rows = db.execute("""
        SELECT r.rule_key, coalesce(r.payload ->> 'logic', 'all'), rq.group_no, rq.group_logic, de.fact, rq.test,
               rq.lookback::text, rq.when_needed
          FROM kc_core.rule r JOIN kc_core.rule_requirement rq ON rq.rule_id = r.rule_id
          JOIN kc_core.data_element de ON de.entity_id = rq.data_element_id
         WHERE r.status = 'active' AND upper_inf(r.recorded)
         ORDER BY r.rule_key, rq.group_no""").fetchall()
    out: dict = {}
    for key, logic, g, glogic, fact, test, lookback, when in rows:
        r = out.setdefault(key, {"logic": logic, "groups": {}})
        grp = r["groups"].setdefault(g, {"group": g, "logic": glogic, "items": []})
        grp["items"].append({"fact": fact, "test": test, "lookback": lookback, "when": when})
    return {k: {"logic": v["logic"], "groups": [v["groups"][g] for g in sorted(v["groups"])]} for k, v in out.items()}


def test_python_evaluator_agrees_with_the_database(db):
    from conftest import DOS
    as_of = dt.date.fromisoformat(DOS)
    demo = json.loads((golden.ROOT / "propel/journey/patients.json").read_text(encoding="utf-8"))["patients"]
    db_rules = _db_rules(db)
    files = {r["rule_key"]: r for p in APPROVED for e in golden._entries(json.loads(p.read_text(encoding="utf-8")))
             for r in e.get("rules", []) if r.get("requirements")}
    assert set(files) <= set(db_rules)
    checked = 0
    for key, rule in files.items():
        people = [p["facts"] for p in demo.values()] + golden.patients([rule], as_of)
        for facts in people:
            sql = db.execute("SELECT kc_api.evaluate_requirements(%s::jsonb, %s::jsonb, %s::date) ->> 'status'",
                             (json.dumps(db_rules[key]), json.dumps(facts), as_of)).fetchone()[0]
            py_db = golden.evaluate_requirements(db_rules[key], facts, as_of)
            py_file = golden.evaluate_requirements(golden.db_form(rule), facts, as_of)
            assert sql == py_db == py_file, (key, facts, sql, py_db, py_file)
            checked += 1
    assert checked > 100
