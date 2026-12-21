"""v5 ingestion: switches, example guard, drafting task, flat entries, repair loop, targeted drafts, caller. Fake
models only; no network."""
from __future__ import annotations

import json
from types import SimpleNamespace

import pytest

from kanini_context.ingest.v4 import draft as dr
from kanini_context.ingest.v4 import tree as tr
from kanini_context.ingest.v5 import client as cl
from kanini_context.ingest.v5 import config, guides
from kanini_context.ingest.v5 import draft as d5
from kanini_context.ingest.v5 import examples as ex
from kanini_context.ingest.v5 import repair as rp
from kanini_context.ingest.v5 import run as r5

DEV = json.loads((r5.ROOT / "kanini_context" / "eval" / "split.json").read_text(encoding="utf-8"))["development"]


@pytest.fixture(scope="module")
def l39237():
    return tr.build("mcd-lcd-l39237", "pdftext")


def _list_group(t):
    L = next(n for n in t.nodes if n["kind"] == "list" and len(n.get("items") or []) >= 3)
    return {"id": "g1", "nodes": [L["id"]] + L["items"], "kind": "documentation_requirement", "about": "esa-ckd-nd",
            "in_scope": True}, L


# --- switches ------------------------------------------------------------------------------------------------------

def test_switches_default_on_except_repair_and_each_can_be_turned_off():
    c0 = config.make()
    assert c0["repair"] is False and all(v for k, v in c0.items() if k != "repair")   # repair off from 15 December
    for k in config.SWITCHES:
        c = config.make([k])
        assert c[k] is False and all(v for j, v in c.items() if j not in (k, "repair"))
    with pytest.raises(ValueError):
        config.make(["page_images"])


# --- the example guard ---------------------------------------------------------------------------------------------------

def test_refused_sources_are_the_document_its_pair_and_its_guarded_sibling():
    assert ex.refused_sources("mcd-lcd-l39237") >= {"mcd-lcd-l39237", "mcd-article-a58982", "mcd-lcd-l34356"}
    assert ex.refused_sources("mcd-article-a56462") >= {"mcd-article-a56462", "mcd-lcd-l34356", "mcd-article-a58982"}
    assert "mcd-article-a60381" in ex.refused_sources("mcd-lcd-l40334")


def test_guard_refuses_same_document_pair_and_held_out_names():
    lib = ex.library()["examples"]
    own = next(x for x in lib if x["source_id"] == "mcd-lcd-l39237" and x["rule_key"])
    pair = next(x for x in lib if x["source_id"] == "mcd-article-a58982" and x["rule_key"])
    for x in (own, pair):
        with pytest.raises(ex.ExampleRefused):
            ex.check_allowed(x, "mcd-lcd-l39237")
    fake = dict(own, source_id="mcd-lcd-l40334", file="mcd-lcd-l40334.json")
    with pytest.raises(ex.ExampleRefused):
        ex.check_allowed(fake, "uhc-ma-pa-list")
    with pytest.raises(ex.ExampleRefused):
        ex.check_allowed(dict(own, file="other.json"), "uhc-ma-pa-list")


def test_library_files_are_fixed_and_hold_no_held_out_candidate():
    assert not any(w in f for f in ex.LIBRARY_FILES for w in ex.HELD_OUT_WORDS)
    assert {x["file"] for x in ex.library()["examples"]} <= set(ex.LIBRARY_FILES)


def test_pick_never_returns_a_refused_example_and_adds_a_heading_example(l39237):
    g, _ = _list_group(l39237)
    got = ex.pick(l39237, g, "mcd-lcd-l39237")
    assert 1 <= len(got) <= 3
    assert not {x["source_id"] for x in got} & ex.refused_sources("mcd-lcd-l39237")
    assert any(x["covers"]["condition_from_heading"] for x in got)


# --- the drafting task ---------------------------------------------------------------------------------------------------

def test_template_switch_shows_only_the_group_kind(l39237):
    g, _ = _list_group(l39237)
    on, _ = d5.task(l39237, g, dr.route_list(l39237), config.make(["examples"]), "mcd-lcd-l39237")
    off, _ = d5.task(l39237, g, dr.route_list(l39237), config.make(["examples", "template"]), "mcd-lcd-l39237")
    assert "documentation_requirement: {" in on and "decision_timeframe: {" not in on and "pa_program: {" not in on
    assert "decision_timeframe: {" in off and "pa_program: {" in off


def test_flat_switch_asks_for_entries_in_document_order(l39237):
    g, L = _list_group(l39237)
    on, _ = d5.task(l39237, g, dr.route_list(l39237), config.make(["examples"]), "mcd-lcd-l39237")
    off, _ = d5.task(l39237, g, dr.route_list(l39237), config.make(["examples", "flat_items"]), "mcd-lcd-l39237")
    assert '"entries": [ ... ]' in on and "Items in document order" in on and d5.NESTED_START not in on
    pos = [on.index(f"{k}. {i}:") for k, i in enumerate(L["items"], 1)]
    assert pos == sorted(pos)
    assert d5.NESTED_START in off and '"entries"' not in off


def test_examples_switch_adds_the_seven_guides_and_the_examples(l39237):
    g, _ = _list_group(l39237)
    on, shown = d5.task(l39237, g, dr.route_list(l39237), config.make(), "mcd-lcd-l39237")
    off, none = d5.task(l39237, g, dr.route_list(l39237), config.make(["examples"]), "mcd-lcd-l39237")
    assert len(guides.GUIDES) == 7 and all(line in on for line, _ in guides.GUIDES)
    assert "Worked examples" in on and shown and not none and "Field guide" not in off


def test_targeted_note_is_in_the_task(l39237):
    g, _ = _list_group(l39237)
    tk, _ = d5.task(l39237, g, [], config.make(), "mcd-lcd-l39237", note="a completeness check found: X")
    assert "Why this group is drafted again: a completeness check found: X" in tk


# --- flat entries -------------------------------------------------------------------------------------------------------

def test_assemble_puts_entries_on_their_rules_in_document_order(l39237):
    g, L = _list_group(l39237)
    a, b, c = L["items"][:3]
    ans = {"rules": [{"kind": "documentation_requirement"}, {"kind": "coverage_criteria", "list": L["id"]}],
           "entries": [{"rule": 1, "list": L["id"], "item": c, "tests": []},
                       {"rule": 1, "list": L["id"], "item": a, "tests": [], "join": "or"},
                       {"rule": None, "list": L["id"], "item": b, "excluded": "background"},
                       {"rule": 7, "item": a}]}
    rules, flags = d5.assemble(l39237, ans)
    assert [i["item"] for i in rules[0]["items"]] == [a, c]
    assert rules[0]["list"] == L["id"] and rules[0]["items"][0]["join"] == "or"
    assert rules[1]["excluded"] == [{"item": b, "reason": "background"}]
    assert any("rule 7" in f["message"] for f in flags)


# --- the repair loop -----------------------------------------------------------------------------------------------------

def test_kind_of_maps_layers_to_the_fixed_list():
    assert rp.kind_of({"layer": "route", "message": "x"}) == "route_removed"
    assert rp.kind_of({"layer": "checker", "proof": "counterexample", "message": "x"}) == "counterexample"
    assert rp.kind_of({"layer": "checker", "proof": "omission", "message": "x"}) == "dropped_condition"
    assert rp.kind_of({"layer": "list", "message": "items n1 are neither in the rule nor excluded"}) == "list_item_dropped"
    assert rp.kind_of({"layer": "reference", "message": "x"}) is None
    assert rp.kind_of({"layer": "list", "soft": True, "message": "x"}) is None
    assert set(rp.WHAT) == set(rp.KINDS)


def _fake_loop(monkeypatch, after_counts: list[int]):
    """check_rule answers with n route findings: first the draft's, then one count per repair round."""
    asked = []
    seq = iter(after_counts)

    def check_rule(t, b, routes, x):
        return {"flags": [{"layer": "route", "message": f"route {i}"} for i in range(b["n"])]}

    def build_rules(t, g, rules, routes, entry, start_n):
        return [{"rule": {"rule_key": "new", "rule_kind": "approval_required"}, "group": g, "drafted": rules[0],
                 "n": next(seq), "flags": []}]

    def ask_repair(t, g, drafted, fs, call, model, previous=None):
        asked.append({"n": len(fs), "previous": previous})
        return {"patches": [{"finding": 1, "op": "set", "field": "routes", "value": [{"route": "r1", "words": None}]}],
                "answers": [{"finding": 1, "fixed": True}]}

    monkeypatch.setattr(r5, "check_rule", check_rule)
    monkeypatch.setattr(r5.dr, "build_rules", build_rules)
    monkeypatch.setattr(r5.rp, "ask_repair", ask_repair)
    x = r5.Ctx(SimpleNamespace(), None, None, print, config.make(), "t")
    b = {"rule": {"rule_key": "k1", "rule_kind": "approval_required"}, "group": {"id": "g1"},
         "drafted": {"kind": "approval_required", "routes": []}, "n": 2}
    return x, b, asked


def test_repair_keeps_a_patch_whose_findings_are_gone(monkeypatch):
    x, b, asked = _fake_loop(monkeypatch, [0])
    rv = r5.check_rule(None, b, [], x)
    nb, nrv, _ = r5.repair_rule(None, b, rv, [], {}, {}, x)
    assert nb["rule"]["rule_key"] == "k1" and nrv["flags"] == [] and nrv["repaired"]["findings_before"] == 2
    assert len(asked) == 1 and x.repairs[0]["accepted"]


def test_repair_refuses_a_new_finding_and_stops_after_two_rounds(monkeypatch):
    x, b, asked = _fake_loop(monkeypatch, [3, 3])   # "route 2" is new
    rv = r5.check_rule(None, b, [], x)
    nb, nrv, _ = r5.repair_rule(None, b, rv, [], {}, {}, x)
    assert len(asked) == 2 and asked[1]["previous"] and nb is b and nrv["repair_left"] == 2
    assert [r["accepted"] for r in x.repairs] == [False, False]
    assert any("new finding" in w for w in x.repairs[0]["why_not_kept"])


def test_repair_off_sends_nothing_back(monkeypatch):
    x, b, asked = _fake_loop(monkeypatch, [0])
    x.cfg = config.make(["repair"])
    rr = r5.check_all(None, [b], [], {}, {}, x)
    assert asked == [] and len(rr["k1"]["flags"]) == 2


def _f(mistake, message="m", **kw):
    return {"mistake": mistake, "layer": kw.pop("layer", "list"), "message": message, **kw}


DRAFT = {"kind": "documentation_requirement", "logic": {"node": "n0", "words": "all of"}, "routes": [],
         "treatment_phase": "not stated",
         "items": [{"item": "li_1", "join": None, "tests": [{"element": "hemoglobin"}]},
                   {"item": "li_2", "join": None, "tests": [{"element": "hematocrit"}, {"element": "ferritin"}]}],
         "other_tests": [], "excluded": []}


def test_patches_touch_only_fields_their_finding_allows():
    fs = [_f("phase_swapped", "item li_2 says initial", layer="phase")]
    out, applied, refused = rp.apply_patches(DRAFT, [
        {"finding": 1, "op": "set", "field": "treatment_phase", "value": {"node": "n1", "words": "initial"}},
        {"finding": 1, "op": "set", "field": "routes", "value": [{"route": "r1"}]},
        {"finding": 1, "op": "set", "field": "items", "value": []},
        {"finding": 2, "op": "set", "field": "logic", "value": "any of"}], fs)
    assert len(applied) == 1 and len(refused) == 3
    assert out["treatment_phase"] == {"node": "n1", "words": "initial"}
    assert out["routes"] == [] and out["items"] == DRAFT["items"] and out["logic"] == DRAFT["logic"]
    assert DRAFT["treatment_phase"] == "not stated"   # the draft itself is never changed


def test_an_item_is_removed_only_when_its_finding_names_it():
    fs = [_f("counterexample", "for the patient ... (li_2: words)", layer="checker")]
    _, applied, refused = rp.apply_patches(DRAFT, [{"finding": 1, "op": "remove_item", "item": "li_1"}], fs)
    assert not applied and refused
    out, applied, _ = rp.apply_patches(DRAFT, [{"finding": 1, "op": "remove_item", "item": "li_2", "reason": "x"}], fs)
    assert applied and [i["item"] for i in out["items"]] == ["li_1"] and out["excluded"][0]["item"] == "li_2"


def test_a_stripped_rule_is_refused():
    fs = [_f("counterexample", "the rule answers met but the document answers not_met", layer="checker")]
    stripped, applied, _ = rp.apply_patches(DRAFT, [
        {"finding": 1, "op": "item", "item": "li_1", "tests": []},
        {"finding": 1, "op": "item", "item": "li_2", "tests": []}], fs)
    ok, why = rp.keep(fs, applied, [{"layer": "checker", "message": "m"}], [], DRAFT, stripped, {}, {})
    assert not ok and sum("removed without a finding naming it" in w for w in why) == 2


def test_keep_needs_the_proving_patient_to_get_the_document_answer():
    from kanini_context.eval import golden
    rule = next(r for r in json.loads((r5.ROOT / "kanini_context" / "rules" / "mcd-lcd-l39237.json").read_text(
        encoding="utf-8"))["rules"] if r["rule_kind"] == "coverage_criteria")
    patient = {"hgb_g_dl": 9.0, "dialysis_status": "none"}
    answer = golden.decide(rule, {**golden.BASE_FACTS, **patient})
    other = "met" if answer != "met" else "not_met"
    for doc, want in ((answer, True), (other, False)):
        f = _f("counterexample", "proven counterexample", layer="checker", proof="counterexample",
               proof_data={"patient": patient, "document_answer": doc})
        ok, why = rp.keep([f], [{"finding": 1}], [f], [], DRAFT, DRAFT, rule, {})
        assert ok is want, why


def test_keep_needs_the_left_out_words_in_the_rule():
    rule = {"quote": "Hemoglobin must be less than 10 g/dL", "payload": {}, "conditions": []}
    for words, want in (("less than 10 g/dL", True), ("unless on dialysis", False)):
        f = _f("dropped_condition", "left out", layer="checker", proof="omission", proof_data={"words": words})
        assert rp.keep([f], [{"finding": 1}], [f], [], DRAFT, DRAFT, rule, {})[0] is want


def test_keep_refuses_a_code_finding_still_raised_and_any_new_finding():
    f = _f("list_item_dropped", "items li_3 are neither in the rule nor excluded")
    assert rp.keep([f], [{"finding": 1}], [f], [dict(f)], DRAFT, DRAFT, {}, {})[0] is False
    assert rp.keep([f], [{"finding": 1}], [f], [], DRAFT, DRAFT, {}, {})[0] is True
    new = {"layer": "reference", "message": "a reference not resolved"}
    ok, why = rp.keep([f], [{"finding": 1}], [f], [new], DRAFT, DRAFT, {}, {})
    assert not ok and "new finding" in why[0]


def test_an_unreadable_answer_is_asked_once_more_with_the_error(l39237):
    answers = iter(["not json", '{"patches": [], "answers": []}', "still not", "nope"])
    seen = []

    class Call:
        def chat(self, model, messages, rf, part):
            seen.append(messages[-1]["content"][-1]["text"])
            return next(answers)
    g = {"id": "g1", "nodes": []}
    ans = rp.ask_repair(l39237, g, DRAFT, [_f("route_removed")], Call(), None)
    assert ans["retried"] and "could not be read as JSON" in seen[1] and "could not be read" not in seen[0]
    ans = rp.ask_repair(l39237, g, DRAFT, [_f("route_removed")], Call(), None)
    assert ans["error"].startswith("unreadable answer, twice") and ans["patches"] == []


# --- targeted drafts -----------------------------------------------------------------------------------------------------

def test_targets_take_uncited_groups_with_rule_cues_and_residue_passages(monkeypatch):
    nodes = [{"id": "n1", "kind": "para", "text": "Prior authorization is required for J1439."},
             {"id": "n2", "kind": "para", "text": "History of the policy."},
             {"id": "n3", "kind": "para", "text": "Coverage requires hemoglobin less than 10 g/dL."},
             {"id": "n4", "kind": "para", "text": "Coverage requires hemoglobin less than 10 g/dL for ESA therapy."},
             {"id": "n9", "kind": "para", "text": "J1439 requires a trial of oral iron."}]
    t = SimpleNamespace(nodes=nodes, by_id={n["id"]: n for n in nodes}, sid="x")
    groups = [{"id": "g1", "nodes": ["n1"], "in_scope": True, "kind": "approval_required"},
              {"id": "g2", "nodes": ["n2"], "in_scope": True},
              {"id": "g3", "nodes": ["n3"], "in_scope": True},
              {"id": "g4", "nodes": ["n4"], "in_scope": True}]   # rule cues, no code: not drafted again
    monkeypatch.setattr(rp.c4, "residue_scan", lambda *a, **k: [
        {"layer": "completeness", "subject": "iv-iron", "nodes": ["n9"], "message": "1 passage(s) name iv-iron: n9"}])
    got = rp.targets(t, groups, [], cited={"n3"}, aside=set(), limit=6)
    assert [g["id"] for g in got] == ["t-g1", "t2"]   # g4 names no in-scope code
    assert got[0]["targeted"] and got[1]["nodes"] == ["n9"]
    assert len(rp.targets(t, groups, [], {"n3"}, set(), limit=1)) == 1


# --- the caller ----------------------------------------------------------------------------------------------------------

def test_caller_uses_v5_cache_and_never_reuses_a_v4_answer(tmp_path):
    seen = []

    def fake(model, messages, rf, effort, max_tokens):
        seen.append(model)
        return {"content": '{"ok": true}'}, {"in": 10, "out": 5, "cost": 0.001}

    c = cl.Caller("t", max_usd=1.0, cache=tmp_path, spend_path=tmp_path / "spend.json",
                  chat_fns={"openrouter": fake}, sleep=lambda s: None, pause=0)
    m = cl.Model(cl.EXTRACTOR)
    msgs = [{"role": "user", "content": "hello"}]
    assert c.chat(m, msgs) == '{"ok": true}' and c.chat(m, msgs) == '{"ok": true}'
    assert len(seen) == 1 and (tmp_path / f"{c.key(m, msgs, None)}.json").exists()
    from kanini_context.ingest.v4 import client as c4
    v4 = c4.Caller("t", max_usd=1.0, cache=tmp_path, spend_path=tmp_path / "s4.json", chat_fns={"openrouter": fake})
    assert v4.key(m, msgs, None) != c.key(m, msgs, None)
    assert cl.CACHE.parents[1].name == "v5" and cl.SPEND.parent.name == "v5"


def test_models_are_opus_and_sonnet_on_zero_retention_routes():
    assert cl.EXTRACTOR == "anthropic/claude-opus-5.5" and cl.CHECKER == "anthropic/claude-sonnet-5.5"
    p = cl.provider_prefs(cl.CHECKER)
    assert p["zdr"] is True and p["data_collection"] == "deny" and set(p["only"]) == {"amazon-bedrock", "google-vertex"}


def test_every_development_target_is_known():
    assert len(DEV) == 9


def test_checker_prompt_may_carry_the_drafted_rule_but_no_other_approved_text():
    from kanini_context.ingest import leak
    from kanini_context.ingest.v4 import leakguard
    route = "Prior Authorization and Notification tool, phone"
    b = {"rule": None, "drafted": {"routes": [route]}}
    leakguard.check(f"The rule: submit via {route}.", ["uhc-ma-pa-list"], "test", r5.own_prints(b, ["uhc-ma-pa-list"]))
    with pytest.raises(leak.LeakError):
        leakguard.check(f"The rule: submit via {route}.", ["uhc-ma-pa-list"], "test", frozenset())
    other = sorted(f for f in leak.fingerprints(frozenset(leak.protected_sources(["uhc-ma-pa-list"]))) if f.startswith("kc:rule/"))
    with pytest.raises(leak.LeakError):
        leakguard.check(f"submit via {route}; {other[0]}", ["uhc-ma-pa-list"], "test", r5.own_prints(b, ["uhc-ma-pa-list"]))


# --- scope is code's decision ----------------------------------------------------------------------------------------------

def _scope_tree():
    nodes = [{"id": "r1", "kind": "row", "text": "Erythropoiesis Stimulating Agents J0885", "headings": ["Cancer supportive Care"]},
             {"id": "p1", "kind": "para", "text": "ESA J0885 for anemia caused by chemotherapy is covered when ...", "headings": []}]
    return SimpleNamespace(nodes=nodes, by_id={n["id"]: n for n in nodes}, sid="x")


def test_approval_statements_for_an_in_scope_code_are_never_set_aside_but_criteria_can_be():
    t = _scope_tree()
    assert r5.approval_for_code(t, {"id": "row:r1", "nodes": ["r1"], "kind": "approval_required", "by_row": True}) == ["J0885"]
    assert r5.approval_for_code(t, {"id": "g1", "nodes": ["p1"], "kind": "coverage_criteria"}) == []


def test_a_code_set_aside_of_an_approval_rule_for_an_in_scope_code_is_refused_and_flagged(monkeypatch):
    t = _scope_tree()
    g = {"id": "row:r1", "nodes": ["r1"], "kind": "approval_required", "by_row": True}
    calls = []

    def build_rules(t_, g_, drafted, routes, entry, start_n):
        calls.append(drafted[0])
        if len(calls) == 1:
            return [{"rule": None, "set_aside": "ESA for anemia caused by cancer chemotherapy", "group": g_, "flags": [],
                     "drafted": drafted[0]}]
        return [{"rule": {"rule_key": "k", "rule_kind": "approval_required"}, "group": g_, "flags": [], "drafted": drafted[0]}]
    monkeypatch.setattr(r5.dr, "build_rules", build_rules)
    dg = {"rules": [{"kind": "approval_required", "patient_group": {"key": "esa_chemotherapy", "words": {"node": "r1", "words": "Cancer"}}}]}
    built = r5.build_group(t, g, dg, [], {}, {})
    assert calls[1]["patient_group"]["key"] == "all" and built[0]["rule"]["rule_key"] == "k"
    assert any(f["layer"] == "scope_kept" for f in built[0]["flags"])
    assert rp.kind_of({"layer": "scope_kept", "message": "x"}) is None


def test_other_tests_become_items_so_registered_names_are_read(l39237):
    r = {"kind": "documentation_requirement", "items": [], "other_tests": [
        {"element": "Body weight (kg)", "comparator": None, "value": None, "unit": None, "lookback": None, "when": None},
        {"element": None, "comparator": None, "value": None, "unit": None, "lookback": None, "when": None}]}
    out = d5.other_tests_as_items(r)
    assert out["other_tests"] == [] and [i["item"] for i in out["items"]] == ["other_tests:1"]
    assert d5.other_tests_as_items({"kind": "approval_required", "other_tests": [{"element": "x"}]})["other_tests"]


def test_targeted_drafts_only_for_in_scope_codes_no_kept_rule_cites():
    t = SimpleNamespace(by_id={"n1": {"id": "n1", "kind": "para", "text": "J0885 requires prior authorization."}},
                        nodes=[{"id": "n1", "kind": "para", "text": "J0885 requires prior authorization."}], sid="x")
    t.leaves = lambda: []
    g = [{"id": "g1", "nodes": ["n1"], "in_scope": True}]
    concept = [{"rule": {"subject": {"concept": "esa-ckd-nd"}}, "group": {"id": "g0"}}]
    other = [{"rule": {"subject": {"code": "HCPCS|J1439"}}, "group": {"id": "g0"}}]
    assert "J0885" in rp.covered_codes(concept) and rp.covered_codes(other) == {"J1439"}
    assert rp.targets(t, g, concept, set(), set(), 6) == []
    assert [x["id"] for x in rp.targets(t, g, other, set(), set(), 6)] == ["t-g1"]


# --- v5 checks: split, guide line 3 (routes), guide line 5 (lists to consider) ------------------------------------------

from kanini_context.ingest.v5 import checks5 as c5


def _tree(nodes):
    return SimpleNamespace(nodes=nodes, by_id={n["id"]: n for n in nodes}, sid="x")


def _b(key, gid, kind="documentation_requirement", subject=None, when="both", phase="not stated"):
    return {"rule": {"rule_key": key, "rule_kind": kind, "subject": subject or {"concept": "esa-ckd-nd"},
                     "requirements": [{"element": "LOINC|718-7", "when": when}]},
            "group": {"id": gid}, "drafted": {"treatment_phase": phase}}


def test_two_rules_from_one_group_with_same_kind_subject_and_phase_are_flagged_as_a_split():
    got = c5.split_check([_b("k1", "g3"), _b("k2", "g3"), _b("k3", "g4")])
    assert set(got) == {"k1", "k2"} and got["k1"][0]["layer"] == "split" and "k2" in got["k1"][0]["message"]
    assert c5.split_check([_b("k1", "g3"), _b("k2", "g3", when="initial")]) == {}
    assert c5.split_check([_b("k1", "g3"), _b("k2", "g3", kind="coverage_criteria")]) == {}
    assert c5.split_check([_b("k1", "g3"), _b("k2", "g3", subject={"code": "HCPCS|J0885"})]) == {}
    assert rp.kind_of({"layer": "split", "message": "x"}) is None


def test_guide_5_flags_a_rule_built_from_a_list_of_conditions_to_consider():
    t = _tree([{"id": "s/p_8", "kind": "para", "text": "The following causes of anemia should be considered, documented, "
                                                       "and corrected before starting ESA therapy:"},
               {"id": "s/list_2/li_1", "kind": "li", "text": "Iron deficiency"},
               {"id": "s/list_2/li_2", "kind": "li", "text": "Vitamin B12 deficiency"},
               {"id": "s/p_9", "kind": "para", "text": "The medical record must document the following:"}])
    rule = {"rule_kind": "documentation_requirement"}
    assert c5.consider_list_check(t, rule, {"source_nodes": ["s/p_8", "s/list_2/li_1", "s/list_2/li_2"]})[0]["layer"] == "guide"
    assert c5.consider_list_check(t, rule, {"source_nodes": ["s/p_9", "s/list_2/li_1", "s/list_2/li_2"]}) == []
    assert c5.consider_list_check(t, rule, {"source_nodes": ["s/p_8", "s/p_9", "s/list_2/li_1", "s/list_2/li_2"]}) == []
    assert c5.consider_list_check(t, {"rule_kind": "approval_required"}, {"source_nodes": ["s/p_8", "s/list_2/li_1",
                                                                                           "s/list_2/li_2"]}) == []


UHC_TEXT = ("For a prior authorization, use the Prior Authorization and Notification tool on the UnitedHealthcare Provider "
            "Portal. After you sign in, select Specialty Pharmacy from the dropdown menu. Or, you can call 888-397-8129.")
UHC_ROUTES = [{"key": "r1", "name": "Use the Prior Authorization and Notification tool"},
              {"key": "r2", "name": "UnitedHealthcare Provider Portal"},
              {"key": "r3", "name": "Prior Authorization and Notification tool"},
              {"key": "r4", "name": "phone"}, {"key": "r5", "name": "Specialty Pharmacy"},
              {"key": "other", "name": "another route"}]


def test_guide_3_route_check_counts_neither_the_portal_nor_a_menu_choice():
    t = _tree([{"id": "n1", "kind": "para", "text": UHC_TEXT}])
    rule = {"rule_kind": "approval_required"}
    assert c5.route_check(t, rule, {"source_nodes": ["n1"],
                                    "routes": ["Prior Authorization and Notification tool", "phone"]}, UHC_ROUTES) == []
    miss = c5.route_check(t, rule, {"source_nodes": ["n1"], "routes": ["Prior Authorization and Notification tool"]},
                          UHC_ROUTES)
    assert [f["message"] for f in miss] == ["the cited words name the route 'phone', which the rule does not list"]
    t2 = _tree([{"id": "n1", "kind": "para", "text": "Submit on the Availity Provider Portal or by fax."}])
    routes = [{"key": "r1", "name": "Availity Provider Portal"}, {"key": "r2", "name": "fax"}]
    assert len(c5.route_check(t2, rule, {"source_nodes": ["n1"], "routes": ["fax"]}, routes)) == 1   # no tool: a route


def test_guide_3_cleans_a_rule_s_routes_to_the_tool_and_the_phone():
    t = _tree([{"id": "n1", "kind": "para", "text": UHC_TEXT}])
    b = {"rule": {"rule_kind": "approval_required", "payload": {"required": True, "submit_via": "x"}},
         "rec": {"source_nodes": ["n1"], "routes": ["Use the Prior Authorization and Notification tool",
                                                     "UnitedHealthcare Provider Portal", "Specialty Pharmacy", "phone"]}}
    c5.apply_route_guide(t, b)
    assert b["rec"]["routes"] == ["Prior Authorization and Notification tool", "phone"]
    assert b["rule"]["payload"]["submit_via"] == "Prior Authorization and Notification tool, phone" and b["notes"]


def test_a_diagnosis_requirement_held_with_its_code_list_gets_a_group_of_its_own():
    head = ["ICD-10-CM Codes that Support Medical Necessity", "Group 2"]
    nodes = [{"id": "icd/g2/p_1", "kind": "para", "headings": ["ICD-10-CM Codes that Support Medical Necessity, Group 2"],
              "text": "For patients with chronic kidney disease (not yet on dialysis) and anemia - must include D63.1 and "
                      "one other listed diagnosis."},
             {"id": "icd/g2/codes", "kind": "code_list", "headings": head, "code_list": "icd/g2/codes", "text": "..."},
             {"id": "icd/g1/p_1", "kind": "para", "headings": ["ICD-10-CM Codes that Support Medical Necessity, Group 1"],
              "text": "For PATIENTS WITH ESRD ON DIALYSIS both ICD-10 diagnoses must be on the claim."},
             {"id": "icd/g1/codes", "kind": "code_list", "headings": ["ICD-10-CM Codes that Support Medical Necessity",
                                                                       "Group 1"], "code_list": "icd/g1/codes", "text": "..."},
             {"id": "icd/g7/p_1", "kind": "para", "headings": ["ICD-10-CM Codes that Support Medical Necessity, Group 7"],
              "text": "For patients with anemia of chronic disease, claims must include D63.8 and one other diagnosis."},
             {"id": "icd/g7/codes", "kind": "code_list", "headings": ["ICD-10-CM Codes that Support Medical Necessity",
                                                                       "Group 7"], "code_list": "icd/g7/codes", "text": "..."}]
    t = _tree(nodes)
    t.code_lists = {"hcpcs": {"system": "HCPCS", "rows": [{"code": "J0881"}]},
                    **{f"icd/g{i}/codes": {"system": "ICD10CM", "rows": []} for i in (1, 2, 7)}}
    got = c5.dx_groups(t, [])
    assert [(g["id"], g["nodes"], g["about"], g["kind"]) for g in got] == [
        ("dx:icd/g2/p_1", ["icd/g2/p_1", "icd/g2/codes"], "esa-ckd-nd", "coverage_criteria")]
    assert c5.dx_groups(t, [{"id": "g1", "nodes": ["icd/g2/p_1"]}]) == []   # already held by a group


def test_a_diagnosis_requirement_grouped_with_a_documentation_list_gets_its_own_group():
    nodes = [{"id": "s/p_33", "kind": "para", "text": "Required Documentation Elements:"},
             {"id": "s/list_12/li_1", "kind": "li", "text": "Serum creatinine and/or GFR"},
             {"id": "s/list_12/li_4", "kind": "li", "text": "For patients with CKD who are not on dialysis, a diagnosis "
                                                            "code of D63.1 and a diagnosis of N18.4 must be billed with "
                                                            "HCPCS code J0881."},
             {"id": "s/list_12/li_5", "kind": "li", "text": "For ESRD on dialysis, a diagnosis code of D63.1 and N18.6 "
                                                            "must be billed."}]
    t = _tree(nodes)
    t.code_lists = {}
    g = {"id": "g9", "nodes": ["s/p_33", "s/list_12/li_1", "s/list_12/li_4", "s/list_12/li_5"], "about": "esa-ckd-nd",
         "kind": "documentation_requirement", "in_scope": True}
    groups = [g]
    new = c5.dx_split(t, groups)
    assert [x["id"] for x in new] == ["dx:s/list_12/li_4"] and new[0]["kind"] == "coverage_criteria"
    assert g["nodes"] == ["s/p_33", "s/list_12/li_1", "s/list_12/li_5"] and len(groups) == 2
    assert c5.dx_split(t, [dict(g, kind="coverage_criteria", nodes=list(g["nodes"]))]) == []


# --- the record of examples shown -----------------------------------------------------------------------------------------

def test_shown_record_hashes_each_example_text_and_the_prompt(monkeypatch):
    a = {"rule_key": "kc:rule/x/A", "source_id": "doc-a"}
    b = {"rule_key": "kc:rule/x/B", "source_id": "doc-b"}
    texts = {"kc:rule/x/A": "text one", "kc:rule/x/B": "text two"}
    monkeypatch.setattr(d5.ex, "render", lambda xs, target: "|".join(texts[x["rule_key"]] for x in xs))
    r1 = d5.shown_record([a, b], "t", [{"role": "user", "content": "p"}])
    assert [e["rule_key"] for e in r1["examples"]] == ["kc:rule/x/A", "kc:rule/x/B"]
    assert r1["examples"][0]["source_id"] == "doc-a" and len(r1["prompt_sha"]) == 12
    texts["kc:rule/x/A"] = "text one, approved again"          # same key, new approved text: the hash changes
    r2 = d5.shown_record([a, b], "t", [{"role": "user", "content": "p"}])
    assert r2["examples"][0]["text_sha"] != r1["examples"][0]["text_sha"]
    assert r2["examples"][1]["text_sha"] == r1["examples"][1]["text_sha"]
    assert d5.shown_record([], "t", [])["examples"] == []


# --- 15 December 2026: guide line 5 without the items, the threshold check, the checker's guide lines ---------------

def _consider_tree():
    return _tree([{"id": "s/p_8", "kind": "para", "text": "The following causes of anemia should be considered, "
                                                          "documented, and corrected before starting ESA therapy:"},
                  {"id": "s/list_2/li_1", "kind": "li", "text": "Iron deficiency", "lead_in": "s/p_8"},
                  {"id": "s/list_2/li_2", "kind": "li", "text": "Vitamin B12 deficiency", "lead_in": "s/p_8"},
                  {"id": "s/p_10", "kind": "para", "text": "Other causes of anemia should be considered by the prescriber."},
                  {"id": "s/p_11", "kind": "para", "text": "The medical record must include the patient's weight."}])


def test_guide_5_flags_the_lead_in_of_a_consider_list_even_when_no_item_is_cited():
    t, rule = _consider_tree(), {"rule_kind": "documentation_requirement"}
    assert c5.consider_list_check(t, rule, {"source_nodes": ["s/p_8"]})[0]["layer"] == "guide"
    assert c5.consider_list_check(t, rule, {"source_nodes": ["s/list_2/li_1", "s/list_2/li_2"]})[0]["layer"] == "guide"
    # a sentence with the consider wording that introduces no list; a record rule citing other passages too
    assert c5.consider_list_check(t, rule, {"source_nodes": ["s/p_10"]}) == []
    assert c5.consider_list_check(t, rule, {"source_nodes": ["s/p_8", "s/p_11"]}) == []
    assert c5.consider_list_check(t, {"rule_kind": "approval_required"}, {"source_nodes": ["s/p_8"]}) == []


def _lab_tree():
    return _tree([{"id": "s/p_1", "kind": "para", "text": "The patient must have Hb < 10 g/dL or HCT < 30% and a "
                                                          "glomerular filtration rate (GFR) less than 45 mL/min."},
                  {"id": "s/p_2", "kind": "para", "text": "Literature describes a significant increase in risk "
                                                          "associated with hematocrit levels > 36%."},
                  {"id": "s/p_3", "kind": "para", "text": "The record must include the most recent Hb and HCT."}])


def _rq(el, op="present", value=None, when="both"):
    return {"element": el, "test": {"op": op, **({"value": value} if value is not None else {})}, "when": when}


def test_threshold_check_flags_a_present_test_where_the_cited_words_state_a_number():
    t = _lab_tree()
    rule = {"rule_kind": "coverage_criteria", "requirements": [_rq("LOINC|718-7"), _rq("LOINC|4544-3"),
                                                               _rq("LOINC|98979-8"), _rq("LOINC|2160-0|date")]}
    got = c5.threshold_check(t, rule, {"source_nodes": ["s/p_1"]})
    assert [f["layer"] for f in got] == ["threshold"] * 3
    assert "Hb < 10 g/dL" in got[0]["message"] and "HCT < 30%" in got[1]["message"] and "45 mL/min" in got[2]["message"]


def test_threshold_check_passes_a_valued_test_background_words_and_text_with_no_number():
    t = _lab_tree()
    valued = {"requirements": [_rq("LOINC|718-7", "lt", 10), _rq("LOINC|718-7", when="initial")]}
    assert c5.threshold_check(t, valued, {"source_nodes": ["s/p_1"]}) == []      # a value for Hb is drafted
    hct = {"requirements": [_rq("LOINC|4544-3")]}
    assert c5.threshold_check(t, hct, {"source_nodes": ["s/p_2"]}) == []          # risk and literature: background
    assert c5.threshold_check(t, hct, {"source_nodes": ["s/p_3"]}) == []          # no number in the cited words
    assert c5.threshold_check(t, {"requirements": [_rq("KCDE|esa-dose-and-route")]}, {"source_nodes": ["s/p_1"]}) == []


def test_the_checker_gets_the_same_field_guide_lines_as_the_extractor(monkeypatch):
    from kanini_context.ingest.v4 import breaker
    from kanini_context.ingest.v5 import checker
    monkeypatch.setattr(breaker, "messages", lambda t, r, n: ([{"role": "system", "content": "S"},
                                                               {"role": "user", "content": "TASK"}], {"n1"}))
    msgs, shown = checker.messages(None, {}, ["n1"])
    assert msgs[0]["content"] == "S" and msgs[1]["content"].startswith("TASK") and shown == {"n1"}
    assert guides.text() in msgs[1]["content"] and "not a finding" in msgs[1]["content"]
    assert all(g in msgs[1]["content"] for g, _ in guides.GUIDES) and len(guides.GUIDES) == 7


def test_check_rule_uses_the_v5_checker_and_the_new_checks():
    import inspect
    src = inspect.getsource(r5.check_rule)
    assert "ck.ask" in src and "breaker.ask" not in src
    assert "c5.threshold_check" in src and "c5.consider_list_check" in src


def test_guide_line_7_reaches_the_extractor_and_the_checker(monkeypatch):
    from kanini_context.ingest.v4 import breaker
    from kanini_context.ingest.v5 import checker
    g7 = guides.GUIDES[6][0]
    assert g7.startswith("A sentence that says the record must justify or support exceeding a limit")
    assert "7. " + g7 in guides.text() and "A56462 sec_text/p_45" in guides.GUIDES[6][1]
    monkeypatch.setattr(breaker, "messages", lambda t, r, n: ([{"role": "user", "content": "TASK"}], set()))
    assert g7 in checker.messages(None, {}, [])[0][0]["content"]


# --- 15 December 2026: the v5 held-out set and L40334 as a guarded sibling -------------------------------------------

def test_l40334_is_a_guarded_sibling_of_l39237_and_l34356_in_both_guards(monkeypatch):
    monkeypatch.setattr(ex, "in_play", lambda t, g: {"list": 0, "phase_words": 0, "route": 0, "heading_condition": 0})
    from kanini_context.ingest import leak
    for a in ("mcd-lcd-l39237", "mcd-lcd-l34356"):
        assert "mcd-lcd-l40334" in leak.protected_sources([a]) and a in leak.protected_sources(["mcd-lcd-l40334"])
        assert "mcd-lcd-l40334" in ex.refused_sources(a) and a in ex.refused_sources("mcd-lcd-l40334")
    lib = ex.library()["examples"]
    # nor from the siblings' billing articles (21 December 2026)
    for a in ("mcd-article-a58982", "mcd-article-a56462"):
        assert a in leak.protected_sources(["mcd-lcd-l40334"]) and a in ex.refused_sources("mcd-lcd-l40334")
    for sib in ("mcd-lcd-l39237", "mcd-lcd-l34356", "mcd-article-a58982", "mcd-article-a56462"):
        # no example from a sibling or a sibling's article while L40334 is drafted
        x = next(y for y in lib if y["source_id"] == sib and y["rule_key"])
        with pytest.raises(ex.ExampleRefused):
            ex.check_allowed(x, "mcd-lcd-l40334")
        assert all(y["source_id"] != sib for y in ex.pick(None, {"kind": x["rule_kind"], "nodes": []}, "mcd-lcd-l40334"))


def test_the_held_out_set_is_refused_as_examples_and_never_in_the_library():
    held = {"mcd-lcd-l40334", "chpw-epoetin-pm136", "excellus-iv-iron-116"}
    from kanini_context.eval import golden
    assert set(golden.split()["held_out"]) == held and not held & set(golden.split()["development"])
    assert not any(f.replace(".json", "") in held for f in ex.LIBRARY_FILES)
    own = next(x for x in ex.library()["examples"] if x["rule_key"])
    for sid in held:
        assert sid in ex.refused_sources("uhc-ma-pa-list")
        with pytest.raises(ex.ExampleRefused):
            ex.check_allowed(dict(own, source_id=sid, file=sid + ".json"), "uhc-ma-pa-list")
