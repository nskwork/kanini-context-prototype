"""Unit tests for the v4 ingestion agent: fake models, no network."""
from __future__ import annotations

import json

import pytest

from kanini_context.eval import plant
from kanini_context.ingest.v4 import breaker, checks as c4, client as cl, draft as dr, mark as mk, tree as tr


# --- trees ----------------------------------------------------------------------------------------------------------------

def test_cfr_tree_markers_and_lead_ins():
    t = tr.build("ecfr-42-422-568")
    ids = [n["id"] for n in t.nodes]
    assert "p(b)(3)" in ids              # (3) after (B) is a level-2 paragraph, not italic level 5
    assert "p(b)(2)(ii)(A)(1)" in ids    # an italic (1) is level 5
    assert "p(i)" in ids                 # (i) after (h), with its own heading, is the letter
    assert "p(b)(1)(i)" in ids           # (i) after (b)(1) is the roman
    assert t.by_id["p(b)(1)(i)"]["lead_in"] == "p(b)(1)"
    assert "Requests for a Part B drug" in t.by_id["p(b)(3)"]["headings"]


def test_cfr_tree_placed_on_pages_despite_lost_spaces():
    t = tr.build("cfr-42-422-572")
    n = t.by_id["p(a)(2)"]
    assert n["page"] == 1 and "24 hours" in n["quote"]
    assert not [u for u in t.unplaced if u.startswith("p(")]


def _mcd_tree(html: str) -> tr.Tree:
    t = tr.Tree.__new__(tr.Tree)
    t.sid, t.source, t.file, t.title = "x", "test", "x.pdf", "X"
    t.nodes, t.by_id, t.code_lists, t.unplaced = [], {}, {}, []
    t.add({"id": "sec_ind", "kind": "heading", "text": "Coverage"})
    tr._add_blocks(t, "sec_ind", "Coverage", tr.html_blocks(html))
    tr._footnotes(t)
    tr._strip_marks(t)
    return t


def test_list_grouping_keeps_lead_in_and_nested_items():
    t = _mcd_tree("<p>Coverage Criteria:</p><ul><li>For CKD patients NOT on dialysis<ul><li>Hb &lt; 10 g/dL</li>"
                  "<li>GFR less than 45 mL/min/1.73 m<sup>2</sup></li></ul></li><li>Other group</li></ul>")
    outer = t.by_id["sec_ind/list_1"]
    inner = t.by_id["sec_ind/list_2"]
    assert outer["lead_in"] == "sec_ind/p_1"
    assert inner["lead_in"] == "sec_ind/list_1/li_1"        # a nested list's lead-in is its parent item
    assert inner["items"] == ["sec_ind/list_2/li_1", "sec_ind/list_2/li_2"]
    assert t.by_id["sec_ind/list_2/li_2"]["text"].endswith("m2")   # a superscript with no footnote is kept


def test_footnote_attachment():
    t = _mcd_tree("<p>Prior authorization is required<sup>1</sup>.</p><p><sup>1</sup> Except for emergency care.</p>")
    para = t.by_id["sec_ind/p_1"]
    assert para["footnotes"] == ["sec_ind/p_2"]
    assert t.by_id["sec_ind/p_2"]["kind"] == "footnote"


def test_table_rows_keep_cells():
    t = _mcd_tree("<table><tr><td>J1439</td><td>Prior authorization required</td></tr></table>")
    row = t.by_id["sec_ind/tbl/r_1"]
    assert row["kind"] == "row" and row["cells"] == ["J1439", "Prior authorization required"]


def test_code_tables_become_code_lists():
    t = tr.build("mcd-article-a58982")
    assert t.code_lists
    hc = [c for c in t.code_lists.values() if c["system"] == "HCPCS"]
    assert any(r["code"] == "J0881" for c in hc for r in c["rows"])
    node = t.by_id[hc[0]["id"]]
    assert node["kind"] == "code_list" and "held in code" in tr.render(t)


def test_references_resolved_or_recorded():
    t = tr.build("ecfr-42-422-568")
    refs = [r for n in t.nodes for r in n["refs"]]
    assert any(r["kind"] == "para" and r.get("resolved_to") == "p(a)(2)" for r in refs)
    assert any(r["kind"] == "cfr" and not r["resolved"] for r in refs)   # 422.122 has no saved copy


# --- cue scan, list and table checks ---------------------------------------------------------------------------------------

def test_cue_scan_lists_rule_signs_in_non_rule_nodes():
    t = _mcd_tree("<p>Background on anemia.</p><p>Hb must be less than 10 g/dL for ESA coverage.</p>")
    M = {"marks": {"sec_ind/p_1": {"mark": "N"}, "sec_ind/p_2": {"mark": "N"}}}
    hits = mk.cue_scan(t, M)
    assert [h["node"] for h in hits] == ["sec_ind/p_2"]
    assert {"must", "comparator", "lab value"} <= {c["cue"] for c in hits[0]["cues"]}


def test_list_check_flags_missing_items_and_logic():
    t = _mcd_tree("<p>All of the following must be met:</p><ul><li>A</li><li>B</li><li>C</li></ul>")
    rule = {"rule_kind": "coverage_criteria", "payload": {"logic": "any"}}
    rec = {"criteria": {"list": "sec_ind/list_1", "items_in": ["sec_ind/list_1/li_1"],
                        "excluded": [{"item": "sec_ind/list_1/li_2", "reason": "not a test"}]}, "source_nodes": []}
    msgs = [f["message"] for f in c4.list_check(t, rule, rec)]
    assert any("li_3" in m and "neither" in m for m in msgs)
    assert any("reads as all" in m for m in msgs)


def test_table_check_flags_undrafted_in_scope_row():
    t = _mcd_tree("<table><tr><td>J1439 Injectafer</td><td>Prior authorization required</td></tr></table>")
    t.by_id["sec_ind/tbl/r_1"]["codes"] = ["J1439"]
    flags = c4.table_check(t, [], {"codes": []}, [])
    assert flags and flags[0]["subject"] == "J1439"
    assert not c4.table_check(t, [{"rule": {"subject": {"code": "HCPCS|J1439"}}}], {"codes": []}, [])


def test_route_check_flags_a_dropped_route():
    t = _mcd_tree("<table><tr><td>J1439</td><td>Submit through the Prior Authorization and Notification tool or "
                  "through Specialty Pharmacy.</td></tr></table>")
    routes = dr.route_list(t)
    names = [r["name"] for r in routes]
    assert "Specialty Pharmacy" in names and any("Notification tool" in n for n in names)
    rule = {"rule_kind": "approval_required"}
    rec = {"source_nodes": ["sec_ind/tbl/r_1"], "routes": [n for n in names if "Notification tool" in n]}
    assert any("Specialty Pharmacy" in f["message"] for f in c4.route_check(t, rule, rec, routes))


# --- proof gate -------------------------------------------------------------------------------------------------------------

RULE = {"rule_key": "k", "rule_kind": "coverage_criteria", "subject": {"concept": "esa-ckd-nd"},
        "payload": {"logic": "all", "indication": "CKD"}, "quote": "Hb < 10 g/dL",
        "requirements": [{"group": 1, "logic": "all", "element": "LOINC|718-7", "test": {"op": "lt", "value": 11, "unit": "g/dL"},
                          "when": "both"}]}


def _gate(findings):
    t = _mcd_tree("<ul><li>Anemia of CKD with a Hb &lt; 10 g/dL at initiation of therapy</li></ul>")
    return breaker.gate(t, RULE, {"used": []}, {"findings": findings})


def test_proof_gate_keeps_a_proven_counterexample():
    pat = {k: None for k in breaker.FACTS} | {"hgb_g_dl": 10.5}
    res = _gate([{"kind": "counterexample", "patient": pat, "document_answer": "not_met",
                  "node": "sec_ind/list_1/li_1", "words": "Hb < 10 g/dL", "why": "10.5 is not below 10"}])
    assert len(res["flags"]) == 1 and "proven counterexample" in res["flags"][0]["message"]


def test_proof_gate_discards_unproven_and_misquoted_claims():
    pat = {k: None for k in breaker.FACTS} | {"hgb_g_dl": 9}
    res = _gate([{"kind": "counterexample", "patient": pat, "document_answer": "met", "node": "sec_ind/list_1/li_1",
                  "words": "Hb < 10 g/dL", "why": "same answer"},
                 {"kind": "omission", "patient": None, "document_answer": None, "node": "sec_ind/list_1/li_1",
                  "words": "Hb below 9 g/dL", "why": "not in the text"}])
    assert not res["flags"] and len(res["discarded"]) == 2


def test_proof_gate_omission_needs_words_not_in_the_rule():
    res = _gate([{"kind": "omission", "patient": None, "document_answer": None, "node": "sec_ind/list_1/li_1",
                  "words": "at initiation of therapy", "why": "the initial limit is missing"}])
    assert len(res["flags"]) == 1


def test_sentence_has_no_json():
    s = breaker.sentence(RULE)
    assert "hemoglobin less than 11 g/dL" in s and "{" not in s


# --- planted errors ----------------------------------------------------------------------------------------------------------

def test_planted_copies_carry_one_mistake_each():
    items = plant.planted()
    assert {x["kind"] for x in items} <= set(plant.KINDS)
    assert len({x["rule"]["rule_key"] for x in items}) == len(items)
    base = {r["rule_key"]: r for _, r in plant.approved_rules()}
    for x in items:
        b = base[x["base_key"]]
        diff = [k for k in set(b) | set(x["rule"]) if k != "rule_key" and b.get(k) != x["rule"].get(k)]
        assert diff, x["kind"]
        allowed = {"quote", "locator", "quote_continued"} if x["kind"] in ("wrong_passage", "background_source") else None
        assert (set(diff) <= allowed) if allowed else len(diff) <= 2, (x["kind"], diff)   # one field (or the quote)


def test_planted_kinds_change_answers_or_text():
    items = {x["kind"]: x for x in plant.planted()}
    assert "threshold_changed" in items and "any_all_flipped" in items and "wrong_passage" in items


# --- the client -------------------------------------------------------------------------------------------------------------

def test_request_body_zdr_and_settings():
    b = cl.body_for("anthropic/claude-opus-5.5", [{"role": "user", "content": "x"}], None, 100, None)
    assert b["provider"]["zdr"] is True and b["provider"]["data_collection"] == "deny"
    assert b["provider"]["only"] == ["amazon-bedrock", "google-vertex"]
    assert b["temperature"] == 0 and "reasoning" not in b
    g = cl.body_for("openai/gpt-6.2-sol", [{"role": "user", "content": "x"}], {"type": "json_object"}, 100, None)
    assert g["reasoning"] == {"effort": cl.GPT_EFFORT} and "temperature" not in g
    assert g["provider"]["only"] == ["openai", "azure"] and g["provider"]["zdr"] is True


def test_document_block_is_cached_and_shared(tmp_path):
    t = tr.build("cfr-42-422-572")
    a = mk.doc_messages(t, "task one")
    b = dr.draft_messages(t, {"id": "g1", "nodes": ["p(a)(2)"], "about": "vs:all-drugs"}, dr.route_list(t))
    assert a[0] == b[0] and a[1]["content"][0] == b[1]["content"][0]
    assert a[1]["content"][0]["cache_control"] == {"type": "ephemeral"}


def test_caller_never_writes_the_key(tmp_path, monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-test-SECRET-000")
    seen = {}

    def fake(model, messages, rf, effort, max_tokens):
        seen["m"] = model
        return {"content": "{\"ok\": true}"}, {"in": 10, "out": 2, "cost": 0.001}

    c = cl.Caller("t", max_usd=1.0, cache=tmp_path / "c", spend_path=tmp_path / "s.json", chat_fns={"openrouter": fake},
                  pause=0)
    m = cl.Model("anthropic/claude-opus-5.5")
    assert json.loads(c.chat(m, [{"role": "user", "content": "hi"}]))["ok"]
    assert c.chat(m, [{"role": "user", "content": "hi"}]) and c.calls == 1   # second answer from the cache
    for f in tmp_path.rglob("*"):
        if f.is_file():
            assert "SECRET" not in f.read_text(encoding="utf-8")


def test_caller_stops_at_the_cap(tmp_path):
    (tmp_path / "s.json").write_text(json.dumps({"openrouter_usd": 5.0, "azure_usd": 0, "by_model": {}, "by_part": {},
                                                 "by_run": {}, "calls": 0}), encoding="utf-8")
    c = cl.Caller("t", max_usd=5.0, cache=tmp_path / "c", spend_path=tmp_path / "s.json",
                  chat_fns={"openrouter": lambda *a: ({"content": "{}"}, {"in": 1, "out": 1, "cost": 0})}, pause=0)
    with pytest.raises(cl.SpendStopped):
        c.chat(cl.Model("anthropic/claude-opus-5.5"), [{"role": "user", "content": "x"}])


# --- one document end to end, with fake models -----------------------------------------------------------------------------

def _fake_models(t):
    def fake(model, messages, rf, effort, max_tokens):
        text = cl._text_of(messages[-1]["content"])
        if model.startswith("openai/"):
            return {"content": json.dumps({"findings": [{"kind": "none", "patient": None, "document_answer": None,
                                                          "node": None, "words": None, "why": "none"}]})}, {"in": 1, "out": 1, "cost": 0}
        if "## Task: mark every leaf node" in text:
            marks = [[n["id"], "R" if n["id"] == "p(a)(2)" else "N", "g1" if n["id"] == "p(a)(2)" else ""] for n in t.leaves()]
            return {"content": json.dumps({"marks": marks, "groups": {"g1": {"about": "vs:all-drugs", "kind": "decision_timeframe",
                                                                              "in_scope": True, "out_of_scope": ""}}})}, {"in": 1, "out": 1, "cost": 0}
        rule = {"kind": "decision_timeframe", "source_nodes": ["p(a)(2)"], "subject_words": [{"node": "p(a)(2)", "words": "Requests for a Part B drug"}],
                "amount": {"node": "p(a)(2)", "words": "no later than 24"}, "time_unit": {"node": "p(a)(2)", "words": "hours"},
                "speed": {"node": "p(a)(2)", "words": "expedited determination"},
                "clock_starts": {"node": "p(a)(2)", "words": "after receiving the request"}}
        return {"content": json.dumps({"rules": [rule]})}, {"in": 1, "out": 1, "cost": 0}
    return fake


def test_one_document_end_to_end_with_fake_models(tmp_path):
    from kanini_context.ingest.v4 import run
    t = tr.build("cfr-42-422-572")
    c = cl.Caller("test", max_usd=1.0, cache=tmp_path / "c", spend_path=tmp_path / "s.json",
                  chat_fns={"openrouter": _fake_models(t)}, pause=0)
    ext, chk = cl.Model(cl.EXTRACTOR), cl.Model(cl.CHECKERS["sol"])
    d = run.run_target("cfr-42-422-572", c, ext, chk, lambda m: None, {}, "pdftext")
    assert d["review"]["status"] == "draft" and d["review"]["pipeline"] == "v4"
    r = d["rules"][0]
    assert r["rule_kind"] == "decision_timeframe" and r["payload"]["expedited_hours"] == 24
    assert r["subject"] == {"value_set": "vs:all-drugs"}
    assert "24 hours" in r["quote"]
    from kanini_context.ingest.v4 import review
    assert "Not drafted" in review.render(d)


# --- round 2: a missed in-scope item is never unflagged, whatever the marking did -------------------------------------------

def test_set_aside_is_kept_only_with_its_own_words():
    t = _mcd_tree("<p>Injectafer (J1439) requires prior authorization.</p><p>For patients on dialysis, the ESA must "
                  "be given in the facility.</p><p>The plan must decide within 14 days.</p>")
    g = lambda n, key, kind="": {"id": n, "nodes": [n], "out_of_scope": key, "kind": kind}
    assert not c4.verify_set_aside(t, g("sec_ind/p_1", "other_codes"))[0]      # names an in-scope code
    assert c4.verify_set_aside(t, g("sec_ind/p_2", "esa_dialysis"))[0]         # its own words are there
    assert not c4.verify_set_aside(t, g("sec_ind/p_3", "notice"))[0]           # no words of "notice"
    assert not c4.verify_set_aside(t, g("sec_ind/p_3", ""))[0]                 # no reason key
    assert not c4.verify_set_aside(t, g("sec_ind/p_3", "other_codes", "pa_program"))[0]   # a program


def test_program_passage_is_never_set_aside_on_the_program_screen():
    t = _mcd_tree("<p>The WISeR Model requires prior authorization for selected items in six states.</p>")
    ok, why = c4.verify_set_aside(t, {"id": "g1", "nodes": ["sec_ind/p_1"], "out_of_scope": "other_codes"},
                                  program_screen=True)
    assert not ok and "program" in why


def test_reopened_set_aside_is_drafted():
    from kanini_context.ingest.v4 import run
    t = _mcd_tree("<p>Injectafer (J1439) requires prior authorization.</p>")
    groups = [{"id": "g1", "nodes": ["sec_ind/p_1"], "in_scope": False, "out_of_scope": "other_codes", "kind": ""}]
    assert run.reopen_set_asides(t, groups) == ["g1"] and groups[0]["in_scope"]


def test_residue_scan_flags_an_uncited_in_scope_passage_whatever_its_mark():
    t = _mcd_tree("<p>Injectafer requires prior authorization.</p><p>Background on anemia.</p>")
    flags = c4.residue_scan(t, cited=set(), aside=set())
    assert [f["subject"] for f in flags] == ["iv-iron"] and flags[0]["layer"] == "completeness"
    assert not c4.residue_scan(t, cited={"sec_ind/p_1"}, aside=set())
    assert not c4.residue_scan(t, cited=set(), aside={"sec_ind/p_1"})


def test_residue_scan_flags_an_uncited_program_on_the_program_screen():
    t = _mcd_tree("<p>The WISeR Model requires prior authorization for selected items.</p>")
    flags = c4.residue_scan(t, cited=set(), aside=set(), program_screen=True)
    assert any(f["field"] == "entry found" for f in flags)
    assert not c4.residue_scan(t, cited={"sec_ind/p_1"}, aside=set(), program_screen=True)


def test_residue_scan_sees_value_set_rules():
    t = _mcd_tree("<p>For a Part B drug, the plan must decide within 72 hours.</p>")
    assert [f["subject"] for f in c4.residue_scan(t, set(), set())] == ["vs:all-drugs"]


# --- round 2: rule checks ----------------------------------------------------------------------------------------------------

def test_restates_text():
    cov = {"rule_kind": "coverage_criteria", "subject": {"concept": "esa-ckd-nd"}, "payload": {}}
    assert c4.restates_text(cov)
    assert not c4.restates_text({**cov, "requirements": RULE["requirements"]})
    appr = {"rule_kind": "approval_required", "subject": {"concept": "iv-iron"}, "payload": {"required": True}}
    assert c4.restates_text(appr)
    assert not c4.restates_text({**appr, "subject": {"code": "HCPCS|J1439"}})
    assert c4.restates_text({"rule_kind": "exemption", "subject": {"value_set": "vs:all-items"}})


def test_contradictory_conditions_and_tests():
    r = {"conditions": [{"fact": "dialysis_status", "op": "in", "value": ["none"]},
                        {"fact": "dialysis_status", "op": "in", "value": ["in_center", "home"]}]}
    assert c4.contradictions(r)
    assert not c4.contradictions({"conditions": r["conditions"][:1]})
    rq = lambda op, v, logic="all": {"group": 1, "logic": logic, "element": "LOINC|718-7", "test": {"op": op, "value": v}}
    assert c4.contradictions({"requirements": [rq("gt", 12), rq("lt", 10)]})
    assert not c4.contradictions({"requirements": [rq("gt", 12, "any"), rq("lt", 10, "any")]})
    assert not c4.contradictions({"requirements": [rq("gt", 8), rq("lt", 10)]})


NESTED = ("<p>All of the following must be met:</p><ul><li>Anemia of CKD</li><li>One of the following:<ul>"
          "<li>Hb &lt; 10 g/dL</li><li>Hct &lt; 30%</li></ul></li></ul>")


def _hb_test(node, el, val, unit):
    return {"element": {"node": node, "words": el}, "comparator": {"node": node, "words": "<"},
            "value": {"node": node, "words": val}, "unit": {"node": node, "words": unit}}


def test_nested_list_keeps_its_own_logic():
    t = _mcd_tree(NESTED)
    inner = [n["id"] for n in t.nodes if n["kind"] == "list" and n.get("lead_in") == "sec_ind/list_1/li_2"][0]
    a, b = t.by_id[inner]["items"]
    r = {"list": "sec_ind/list_1", "items": [{"item": a, "tests": [_hb_test(a, "Hb", "10", "g/dL")]},
                                             {"item": b, "tests": [_hb_test(b, "Hct", "30", "%")]}]}
    flags, used, notes = dr.Flags(), [], []
    cr = dr._criteria(r, t, dr.units_of(t), flags, used, notes)
    assert cr["logic"] == "all"                                   # the outer lead-in
    assert len(cr["groups"]) == 1 and cr["groups"][0]["logic"] == "any"   # the inner list stays "or"
    assert len(cr["groups"][0]["tests"]) == 2 and cr["sublists"][inner]["group"] == 1
    rule = {"rule_kind": "coverage_criteria", "payload": {"logic": "all"},
            "requirements": [{"group": 1, "logic": "all", "element": "LOINC|718-7", "test": {}}]}
    assert c4.nested_list_check(t, rule, {"criteria": {"sublists": cr["sublists"]}})   # an inner "all" is flagged


def test_treatment_phase_is_inherited_from_the_lead_in():
    t = _mcd_tree("<p>At initiation of therapy:</p><ul><li>Hb &lt; 10 g/dL</li><li>Hct &lt; 30%</li></ul>")
    a, b = t.by_id["sec_ind/list_1"]["items"]
    r = {"list": "sec_ind/list_1", "items": [{"item": a, "tests": [_hb_test(a, "Hb", "10", "g/dL")]}]}
    cr = dr._criteria(r, t, dr.units_of(t), dr.Flags(), [], [])
    assert cr["groups"][0]["tests"][0]["when"] == "initial"


def test_diagnosis_tests_from_code_list_rows():
    t = _mcd_tree("<p>Dual diagnoses are expected.</p>")
    t.add({"id": "cl", "kind": "code_list", "text": "ICD-10-CM codes", "rows": 2, "in_scope_codes": []})
    t.code_lists["cl"] = {"id": "cl", "system": "ICD10CM", "heading": "ICD", "rows": [
        {"row_id": "cl/r_1", "code": "D63.1", "description": "Anemia in CKD"},
        {"row_id": "cl/r_2", "code": "N18.4", "description": "CKD stage 4"}]}
    tests, used = dr.code_list_tests(t, {"value": {"code_list": "cl", "rows": "all"}}, dr.units_of(t), dr.Flags(), "x")
    els = {x["element"]: x["value"] for x in tests}
    assert els == {"ICD10CM|D63.1": "D63.1", "ICD10CM|ckd-not-on-dialysis": "N18.4"}


def test_in_scope_table_row_gets_its_own_group():
    from kanini_context.ingest.v4 import run
    t = _mcd_tree("<table><tr><td>J1439 Injectafer</td><td>Prior authorization required</td></tr>"
                  "<tr><td>J9999 Other</td><td>Prior authorization required</td></tr></table>")
    t.by_id["sec_ind/tbl/r_1"]["codes"] = ["J1439"]
    groups = [{"id": "g1", "nodes": ["sec_ind/tbl/r_1", "sec_ind/tbl/r_2"], "in_scope": False, "out_of_scope": "other_codes"}]
    assert run.row_groups(t, groups) == ["sec_ind/tbl/r_1"]
    row = [g for g in groups if g.get("by_row")][0]
    assert row["nodes"] == ["sec_ind/tbl/r_1"] and row["about"] == "iv-iron" and row["in_scope"]
    assert groups[0]["nodes"] == ["sec_ind/tbl/r_2"]


def test_plant_reads_only_development_files():
    from kanini_context.eval.golden import split
    names = {p.stem for p in plant.development_files()}
    assert names <= set(split()["development"]) and not names & set(split()["held_out"])


def test_new_planted_kinds_are_caught_by_code():
    for x in plant.planted():
        if x["kind"] == "restates_text":
            assert c4.restates_text(x["rule"]), x["base_key"]
        if x["kind"] == "contradictory_condition":
            assert c4.contradictions(x["rule"]), x["base_key"]


# --- round 3 -------------------------------------------------------------------------------------------------------------

def _deadline(**extra):
    S = lambda w: {"node": "p(a)(2)", "words": w}
    return {"kind": "decision_timeframe", "source_nodes": ["p(a)(2)"], "amount": S("no later than 24"),
            "time_unit": S("hours"), "speed": S("expedited determination"), **extra}


@pytest.mark.parametrize("path", ["conditions", "inherited_conditions"])
def test_a_deadlines_own_speed_cannot_become_a_condition_by_any_path(path):
    t = tr.build("cfr-42-422-572")
    r = _deadline(**{path: [{"node": "p(a)(2)", "words": "expedited determination"}]})
    ir, flags, rec = dr.convert(t, {"id": "g", "nodes": ["p(a)(2)"], "about": "vs:all-drugs"}, r, dr.route_list(t))
    assert ir["timeframe"]["expedited"]["hours"] == 24
    assert not [c for c in ir["conditions"] if c["fact"] == "urgency"]
    assert rec["refused_conditions"]


def test_the_final_screen_refuses_a_speed_condition_from_any_source():
    refused = []
    conds = [{"fact": "urgency", "op": "in", "value": ["standard"]}, {"fact": "dialysis_status", "op": "in", "value": ["none"]}]
    assert dr.screen_conditions("decision_timeframe", conds, refused) == conds[1:] and refused
    assert dr.screen_conditions("coverage_criteria", conds, []) == conds   # only a deadline owns its speed


def _item_tree():
    t = _mcd_tree("<p>All of the following must be met:</p><ul><li>Anemia of CKD with a Hb &lt; 10 g/dL or a HCT &lt; "
                  "30% at initiation of therapy</li><li>Use of an approved ESA</li></ul>")
    a = t.by_id["sec_ind/list_1"]["items"][0]
    return t, a, [_hb_test(a, "Hb", "10", "g/dL"), _hb_test(a, "HCT", "30", "%")]


def test_or_inside_one_item_reads_as_any():
    t, a, tests = _item_tree()
    flags = dr.Flags()
    cr = dr._criteria({"list": "sec_ind/list_1", "items": [{"item": a, "tests": tests}]}, t, dr.units_of(t), flags, [], [])
    assert cr["logic"] == "all" and cr["groups"][0]["logic"] == "any"
    assert {x["when"] for x in cr["groups"][0]["tests"]} == {"initial"}


def test_or_inside_one_item_flags_a_model_that_says_and():
    t, a, tests = _item_tree()
    flags = dr.Flags()
    cr = dr._criteria({"list": "sec_ind/list_1", "items": [{"item": a, "join": "and", "tests": tests}]}, t,
                      dr.units_of(t), flags, [], [])
    assert cr["groups"][0]["logic"] == "any"
    assert any("join its tests as any" in f["message"] for f in flags)


def test_registered_element_name_in_the_element_slot():
    t, a, _ = _item_tree()
    tt = {"element": "Hemoglobin (g/dL)", "comparator": {"node": a, "words": "<"}, "value": {"node": a, "words": "10"},
          "unit": {"node": a, "words": "g/dL"}}
    x, used = dr.test_of(tt, dr.units_of(t), dr.Flags(), 1, 1)
    assert x == {"element": "LOINC|718-7", "op": "lt", "value": 10, "unit": "g/dL", "when": "both"}
    assert dr.test_of({**tt, "element": "Hemoglobin please"}, dr.units_of(t), dr.Flags(), 1, 1)[0] is None


def test_one_rule_drafted_twice_is_merged():
    a = {"kind": "coverage_criteria", "patient_group": {"key": "esa-ckd-nd"}, "items": [{"item": "x"}], "source_nodes": ["n1"]}
    b = {"kind": "coverage_criteria", "patient_group": {"key": "esa-ckd-nd"}, "items": [{"item": "y"}], "source_nodes": ["n2"]}
    c = {"kind": "coverage_criteria", "patient_group": {"key": "esa_dialysis"}, "items": [{"item": "z"}]}
    out = dr.merge_same([a, b, c])
    assert len(out) == 2 and out[0]["_merged"] == 2
    assert [i["item"] for i in out[0]["items"]] == ["x", "y"] and out[0]["source_nodes"] == ["n1", "n2"]


def test_duplicate_tests_are_kept_once():
    x = {"element": "ICD10CM|D63.1", "op": "includes", "value": "D63.1", "when": "both"}
    assert dr.dedupe_tests([x, dict(x)]) == [x]


# --- re-freeze: duplicate tests and the calibration guard ----------------------------------------------------------------

def test_duplicate_tests_are_flagged():
    q = lambda g, v=10: {"group": g, "logic": "all", "element": "LOINC|718-7", "test": {"op": "lt", "value": v, "unit": "g/dL"}}
    assert c4.duplicate_tests({"requirements": [q(1), q(2)]})
    assert not c4.duplicate_tests({"requirements": [q(1), q(2, 11)]})
    present = lambda g: {"group": g, "element": "KCDE|anemia-other-causes-assessed", "test": {"op": "present"}}
    assert c4.duplicate_tests({"requirements": [present(g) for g in range(1, 10)]})


def test_planted_duplicate_tests_are_caught_by_code():
    xs = [x for x in plant.planted() if x["kind"] == "duplicate_tests"]
    assert xs and all(c4.duplicate_tests(x["rule"]) for x in xs)
    assert not any(c4.duplicate_tests(x["rule"]) for x in plant.clean())


def test_calibration_guard_allows_only_the_rule_under_check():
    from kanini_context.ingest import leak
    from kanini_context.ingest.v4 import leakguard
    rules = plant.approved_rules()
    sid = rules[0][0]
    same = [r for s, r in rules if s == sid]
    fps = leak.fingerprints(frozenset(leak.protected_sources([sid])))
    a, b = same[0], same[1]
    own = sorted(leakguard.rule_prints(a) & fps - leakguard.rule_prints(b))
    other = sorted(leakguard.rule_prints(b) & fps - leakguard.rule_prints(a))
    assert own and other
    leakguard.check(own[0], [sid], allow=leakguard.rule_prints(a))           # the rule under check: allowed
    with pytest.raises(leak.LeakError):
        leakguard.check(other[0], [sid], allow=leakguard.rule_prints(a))     # another approved rule: still blocked
    with pytest.raises(leak.LeakError):
        leakguard.check(own[0], [sid])                                       # no allow list: blocked as before


# --- calibration tool: the passage shown to the checker -----------------------------------------------------------------

def test_calibration_passage_is_the_whole_list_or_a_recorded_fallback():
    rules = {r["rule_key"]: (s, r) for s, r in plant.approved_rules()}
    sid, r = rules["kc:rule/esa-ckd-nd/A58982-record"]
    t = tr.build(sid)
    nids, how = plant.passage(t, r)
    L = t.by_id[t.by_id[plant.cited_nodes(t, r)[0]]["list"]]
    assert how == "matched" and set(L["items"]) <= set(nids) and L["lead_in"] in nids
    x = dict(r, quote="words that are in no node of this document at all", quote_continued=None)
    nids, how = plant.passage(t, x)
    assert how.startswith("fallback") and nids
    assert all(t.by_id[n].get("page") == r["locator"]["page"] or any(
        r["locator"]["section"].lower() in h.lower() for h in t.by_id[n].get("headings") or []) for n in nids)


# --- a table that runs over several pages; pages with no node -----------------------------------------------------------

def test_a_table_over_several_pages_keeps_its_later_pages():
    t = tr.build("uhc-ma-pa-list")
    row = t.by_id["p015.01"]
    cells = [t.by_id[c["id"]] for c in row["cells_detail"]]
    assert {c["kind"] for c in cells} == {"cell"} and all(c["of"] == "p015.01" for c in cells)
    pages = {c["page"] for c in cells if c.get("quote")}
    assert {16, 17, 18} <= pages                                  # the pages after the row's own page are kept
    j1439 = next(c for c in cells if "J1439" in c["text"])
    assert j1439["page"] == 17 and "J1439" in dr.row_codes(row)
    assert "[p015.01.c18] cell of p015.01 p.17" in tr.render(t)   # shown to the model, so a span can point at it


def test_every_page_with_text_has_a_node_or_a_flag():
    t = tr.build("uhc-ma-pa-list")
    assert tr.empty_pages(t) == [] and c4.page_check(t) == []
    for n in [n for n in t.nodes if n.get("page") == 17 or (n.get("quote_continued") or {}).get("page") == 17]:
        n.pop("quote", None)
        n.pop("quote_continued", None)
    assert tr.empty_pages(t) == [17]
    f = c4.page_check(t)
    assert len(f) == 1 and f[0]["field"] == "pages" and "page 17" in f[0]["message"]
    assert tr.empty_pages(tr.build("mcd-lcd-l39237")) == []      # a tree read from the download, not the PDF


# --- two PDF readers ---------------------------------------------------------------------------------------------------

A58982_LINE = "a diagnosis code of D63.1 and a diagnosis of I12.0"


def test_second_reader_restores_the_word_pdfplumber_misplaces():
    from kanini_context.curation.pdftext import normalise, pages, pdftotext_pages
    from kanini_context.ingest.v4 import readers
    f = "Article-A58982-v21.pdf"
    assert A58982_LINE not in normalise(pages(f)[9])                 # pdfplumber: "D63.1 a diagnosis"
    assert A58982_LINE in normalise(pdftotext_pages(f)[9])           # pdftotext: "D63.1 and a diagnosis"
    t = tr.build("mcd-article-a58982")
    n = next(n for n in t.nodes if "a diagnosis code of D63.1" in (n.get("quote") or ""))
    assert A58982_LINE in n["quote"]                                 # the tree takes the second reader's words
    assert any(c["page"] == 10 for c in t.reader_changes)
    f10 = [x for x in c4.reader_check(t) if x["subject"] == "page 10"]
    assert f10 and "D63.1 and a diagnosis" in f10[0]["message"]      # and the document is flagged, naming the words


def test_second_reader_does_not_patch_numbers_or_moved_words():
    from kanini_context.ingest.v4 import readers
    page = "Total Paid in Millions $91 $80 $78 The prior authorization process. Fiscal Year 2024"
    assert readers.patch("The prior authorization process. Fiscal Year 2024", page)[1] == []
    assert readers.patch("Services Fiscal Year 2024 The prior authorization", "Services The prior authorization "
                         "and more words here. Fiscal Year 2024")[1] == []          # moved, not misread
    assert readers.patch("code 82960, 93650", "code 892093650")[1] == []           # digits: flagged, never patched
    assert readers.patch("the result is 1.73 m2 here", "the result is 1.73 m 2 here")[1] == []   # spacing only


def test_quote_check_accepts_the_second_readers_page():
    from kanini_context.curation import checks as cc
    rep = cc.Report("x")
    cc.check_quote(rep, "Article-A58982-v21.pdf", {"page": 10, "section": "Article Text"},
                   "For patients with CKD who are not on dialysis, " + A58982_LINE, "q")
    assert not rep.findings
    cc.check_quote(rep, "Article-A58982-v21.pdf", {"page": 10, "section": "Article Text"},
                   "a diagnosis code of D63.1 and also a diagnosis of", "q")
    assert rep.findings                                                # words neither reader has still fail


# --- table cell boundaries ----------------------------------------------------------------------------------------------

def test_how_to_obtain_paragraph_is_a_cell_of_its_own():
    t = tr.build("uhc-ma-pa-list")
    codes, para, nxt = t.by_id["p015.01.c29"], t.by_id["p015.01.c29p"], t.by_id["p015.01.c30"]
    assert codes["text"].endswith("Q5101 - Zarxio") and "call" not in codes["text"]      # the drug name stays
    assert para["of"] == codes["of"] == "p015.01" and para["page"] == 19                 # same row, same page
    assert para["text"].startswith("For all applicable plans") and para["text"].endswith("888-397-8129")
    assert nxt["text"].startswith("Unclassified and temporary codes*")                   # the heading goes on
    ids = [c["id"] for c in t.by_id["p015.01"]["cells_detail"]]
    assert ids.index("p015.01.c29p") == ids.index("p015.01.c29") + 1
    j0885 = t.by_id["p007.01.c5"]
    assert j0885["text"] == "Erythropoiesis Stimulating Agents J0885"
    assert t.by_id["p007.01.c5p"]["text"].startswith("For prior authorization, please submit")


def test_a_cell_does_not_begin_with_the_end_of_another_cells_paragraph():
    t = tr.build("uhc-ma-pa-list")
    assert t.by_id["p025.01.c4p"]["text"].endswith("Or, you can call 877-842-3210.")
    assert t.by_id["p026.01.c2"]["text"].startswith("Health care professionals ordering an advanced")
    assert "p010.03.c2" not in t.by_id and t.removed_cells[0]["id"] == "p010.03.c2"      # a copy: taken out
    assert t.by_id["p021.01.c2"]["text"].endswith("for the type of specialty services needed.")   # given back


def test_prose_start_only_in_cells_that_begin_with_codes():
    assert tr._prose_start("J1437 - Monoferric J1439 - Injectafer") is None
    assert tr._prose_start("Q5125 - Releuko Q5101 - Zarxio For all applicable plans including Erickson Advantage, "
                           "use the tool") == len("Q5125 - Releuko Q5101 - Zarxio ")
    assert tr._prose_start("Injectable chemotherapy drugs that require notification: J9000 For notification, please "
                           "submit requests online using the tool") is None                  # begins with prose


# --- rules drawn only from background or evidence ----------------------------------------------------------------------

def test_a_rule_drawn_from_a_background_paragraph_is_flagged():
    t = tr.build("mcd-article-a58982")
    f = c4.background_check(t, {"source_nodes": ["sec_text/p_32"]})            # the NKF-K/DOQI paragraph (stab5)
    assert f and f[0]["layer"] == "background" and "sec_text/p_32" in f[0]["message"] and "guidelines rely" in f[0]["message"]
    dx = next(n["id"] for n in t.nodes if "a diagnosis code of D63.1" in (n.get("quote") or ""))
    assert c4.background_check(t, {"source_nodes": ["sec_text/p_32", dx]}) == []   # one rule source among them: no flag


def test_evidence_headings_and_marks_count_as_background():
    t = tr.build("mcd-lcd-l39237")
    soe = next(n["id"] for n in t.leaves() if any("Summary of Evidence" in h for h in n.get("headings") or []))
    assert "Summary of Evidence" in c4.background_check(t, {"source_nodes": [soe]})[0]["message"]
    rule_src = next(n["id"] for n in t.leaves() if not c4.background_reason(t, n["id"]))
    assert c4.background_check(t, {"source_nodes": [rule_src]}) == []
    t2 = tr.build("mcd-lcd-l39237")
    try:
        t2.marks = {rule_src: {"mark": "B", "group": ""}}                       # marked billing or coding, not a rule
        assert "billing or coding" in c4.background_check(t2, {"source_nodes": [rule_src]})[0]["message"]
        t2.marks = {rule_src: {"mark": "R", "group": "g1"}}
        assert c4.background_check(t2, {"source_nodes": [rule_src]}) == []
    finally:
        del t2.marks


def test_planted_background_source_is_caught():
    from kanini_context.eval import plant
    ps = [x for x in plant.planted() if x["kind"] == "background_source"]
    assert len(ps) == 6, [(x["base_key"], x["what"]) for x in ps]   # nine development targets (v5 split); v4 had 4
    for x in ps:
        t = tr.build(x["source_id"])
        assert c4.background_check(t, {"source_nodes": plant.cited_nodes(t, x["rule"])}, use_marks=False)
    for x in plant.clean():
        t = tr.build(x["source_id"])
        assert c4.background_check(t, {"source_nodes": plant.cited_nodes(t, x["rule"])}, use_marks=False) == []


def test_approve_refuses_without_the_second_reader(monkeypatch, capsys):
    import shutil
    from kanini_context.curation import approve
    real = shutil.which
    monkeypatch.setattr(shutil, "which", lambda name, *a, **k: None if name == "pdftotext" else real(name, *a, **k))
    assert approve.main(["--by", "NANDHU S K", "kanini_context/rules/mcd-article-a58982.json"]) == 2
    out = capsys.readouterr().out
    assert "second reader not available" in out and "Nothing was approved" in out
