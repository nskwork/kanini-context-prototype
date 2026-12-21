"""The ingestion agent v2 (kanini_context/ingest/agent_v2.py and its parts) with a fake model and fake tool results:
no network, no quota, no database."""
from __future__ import annotations

import builtins
import copy
import json
import socket
from pathlib import Path

import pytest

from kanini_context.curation import checks, load
from kanini_context.curation.pdftext import RAW
from kanini_context.ingest import agent_v2 as av
from kanini_context.ingest import compiler, examples, leak, metadata, schema
from kanini_context.ingest import scope as scope_list
from kanini_context.ingest import tools as toolbox

RULES = leak.RULES
pytestmark = pytest.mark.skipif(not (RAW / "LCD-L39237-v13.pdf").exists(), reason="saved source copies not present")


def approved(stem: str) -> dict:
    return json.loads((RULES / f"{stem}.json").read_text(encoding="utf-8"))


def check(d: dict, tmp_path: Path, name: str = "d.json") -> checks.Report:
    p = tmp_path / name
    p.write_text(json.dumps(d), encoding="utf-8")
    return checks.check_file(p)


def as_draft(d: dict) -> dict:
    d = copy.deepcopy(d)
    d["review"] = {"status": "draft"}
    return d


GOOD_SECOND = {"connector": "or", "and_or_right": True, "comparators_right": True, "missed_exception": False,
               "explanation": "matches"}


def l39237_ir() -> dict:
    ir = compiler.decompile_rule(approved("mcd-lcd-l39237")["rules"][0])
    ir["criteria"]["indication"] = "CKD, patient not on dialysis"
    for g in ir["criteria"]["groups"]:
        for t in g["tests"]:
            t["as_written"] = "as written"
    return ir


# --- B2: enums and the operator check ----------------------------------------------------------------------------

def test_enums_come_from_the_registry_and_the_evaluator():
    assert schema.TEST_OPS == ["lt", "lte", "gt", "gte", "present", "includes", "includes_any"]
    assert {"in", "not_in", "prefix_overlaps"} <= set(schema.CONDITION_OPS)
    assert "presence" not in schema.TEST_OPS and "J15" in schema.JURISDICTIONS and "medicare_ffs" in schema.PROGRAMS


def test_enums_reject_an_unknown_operator():
    ir = l39237_ir()
    assert schema.validate(ir, "rule") == []
    ir["criteria"]["groups"][1]["tests"][0]["op"] = "presence"
    errs = schema.validate(ir, "rule")
    assert errs and "presence" in errs[0]


def test_operator_check_blocks_a_draft_and_only_warns_on_an_approved_file(tmp_path):
    d = approved("mcd-lcd-l39237")
    d["rules"][0]["requirements"][2]["test"]["op"] = "presence"
    rep = check(d, tmp_path)                       # approved (review not a draft): a warning for the approver
    assert not rep.errors and any("presence" in w and "database" in w for w in rep.warnings)
    rep = check(as_draft(d), tmp_path)             # a draft: blocked
    assert any("presence" in e for e in rep.errors) and ("schema", "error") in {(c, lv) for c, lv, _ in rep.findings}


def test_every_approved_file_passes_the_new_checks():
    for p in sorted(RULES.glob("*.json")):
        rep = checks.check_file(p)
        assert not rep.errors, (p.name, rep.errors)
        assert not [w for w in rep.warnings if "database knows" in w], p.name   # no approved file uses an unknown op


# --- B3: metadata computed, with its source ------------------------------------------------------------------------

def test_metadata_is_computed_with_its_source_recorded():
    m = metadata.compute("mcd-lcd-l39237")
    assert m["authority"]["key"] == "LCD-L39237" and m["authority"]["kind"] == "lcd"
    assert m["edition"]["valid_from"] == "2026-09-17" and m["edition"]["locator"]["page"] == 2
    assert {(b["program"], b["jurisdiction"]) for b in m["bindings"]} == {
        ("medicare_ffs", "JJ"), ("medicare_ffs", "JM"), ("medicare_advantage", "JJ"), ("medicare_advantage", "JM")}
    by = {p["field"]: p for p in m["computed"]}
    assert by["authority.key"]["from"] == "document" and by["authority.key"]["page"] in (1, 2)
    assert by["edition.valid_from"]["page"] == 2 and "09/17/2026" in by["edition.valid_from"]["text"]
    assert by["bindings.jurisdiction"]["from"] == "document" and "J - " in by["bindings.jurisdiction"]["text"]
    assert all(p.get("from") for p in m["computed"])


def test_a_value_that_cannot_be_computed_is_left_to_the_model_and_flagged():
    m = metadata.compute("uhc-ma-pa-list")
    assert "key" not in m["authority"]
    assert any(p["field"] == "authority.key" and p["from"] == "model" for p in m["computed"])
    entry, flags = compiler.entry_from_metadata("uhc-ma-pa-list", m, {"authority": {"key": "UHC-X"}})
    assert entry["authority"]["key"] == "UHC-X" and flags[0]["from"] == "model"
    # a computed value is never replaced by the model's
    entry, _ = compiler.entry_from_metadata("mcd-lcd-l39237", metadata.compute("mcd-lcd-l39237"),
                                            {"authority": {"key": "WRONG"}, "bindings": [{"program": "x"}]})
    assert entry["authority"]["key"] == "LCD-L39237" and entry["bindings"][0]["program"] == "medicare_ffs"


def test_a_document_date_falls_back_to_the_saved_date_with_that_source():
    m = metadata.compute("cfr-42-422-572")
    assert m["edition"]["valid_from"] == "2026-11-12" and m["edition"]["valid_from_basis"] == "document_date"
    assert any(p["field"] == "edition.valid_from" and p["from"] == "manifest" for p in m["computed"])


# --- B4: whole-document completeness ------------------------------------------------------------------------------

def test_completeness_finds_an_in_scope_code_on_an_uncited_page(tmp_path):
    d = as_draft(approved("uhc-ma-pa-list"))
    d["rules"] = [r for r in d["rules"] if r["subject"].get("code") != "HCPCS|J1439"]
    assert all(r["locator"]["page"] != 17 for r in d["rules"])     # J1439's page is no longer cited
    rep = check(d, tmp_path)
    msgs = [m for c, _, m in rep.findings if c == "codes"]
    assert any("J1439 (page 17)" in m and "found in the document" in m for m in msgs), msgs
    # the same file, not a draft: the whole-document rule applies to drafts only
    d["review"] = approved("uhc-ma-pa-list")["review"]
    assert not any("found in the document" in m for m in check(d, tmp_path).errors)


def test_the_scan_reads_every_page_and_ignores_running_headers():
    s = scope_list.scan("UHC-MA-PA-requirements-2026-10-01.pdf")
    assert s["codes"] == {"J0885": [7], "J1439": [17]}
    lcd = scope_list.scan("LCD-L39237-v13.pdf")
    assert len(lcd["concept_pages"]["esa-ckd-nd"]) < lcd["pages"]    # not every page: the header line is not content
    chosen = scope_list.page_set("UHC-MA-PA-requirements-2026-10-01.pdf")
    assert {1, 7, 15, 17, 19} <= set(chosen)                         # the row's requirement and instructions pages


# --- B5: the CMS program screen, merged in code ------------------------------------------------------------------

def test_the_cms_merge_produces_the_screen_format(tmp_path):
    p = {"name": "ASC demonstration", "short_key": "PA-ASC",
         "edition": {"page": 2, "quote": "for dates of service on or after January 19, 2026", "valid_from": "2026-01-19",
                     "valid_from_basis": "stated"},
         "places": [{"jurisdiction": "CA"}, {"jurisdiction": "FL", "valid_from": "2026-01-19"}],
         "places_quote": {"page": 3, "quote": "California, Florida, Texas, Arizona, Ohio, Tennessee, Pennsylvania, Maryland, Georgia, and New York"},
         "list_quote": {"page": 3, "quote": "blepharoplasty, botulinum toxin injections, panniculectomy, rhinoplasty, and vein ablation"}}
    assert schema.validate({"programs": [p]}, "programs") == []
    e = av._program_entry("cms-asc-pa-demo", p, metadata.compute("cms-asc-pa-demo"))
    d = av.screen_file([e])
    assert set(d) == {"description", "programs", "screens"}
    assert e["authority"]["kind"] == "pa_program" and e["authority"]["closed_list"] is True
    assert e["codes_source_id"] == "cms-asc-pa-demo-codes"                    # from the manifest's related documents
    assert {b["jurisdiction"] for b in e["bindings"]} == {"CA", "FL"} and all(b["program"] == "medicare_ffs" for b in e["bindings"])
    assert {s["concept"] for s in d["screens"]} == set(scope_list.CONCEPTS) and all(s["finding"] for s in d["screens"])
    rep = check(as_draft(d), tmp_path, "cms-pa-programs.json")
    assert not rep.errors, rep.errors
    from kanini_context.eval import golden
    r = golden.compare(approved("cms-pa-programs"), as_draft(d))
    assert r["entries_missed"] == 8 and r["entries_approved"] == 9          # the scorer reads the merged file


def test_cms_programs_one_document_per_call(tmp_path):
    seen = []

    def fake(messages, tools, rf, effort):
        seen.append(messages[1]["content"].split("\n", 1)[0])
        return {"content": json.dumps({"programs": []}), "tool_calls": []}, {"in": 10, "out": 5}

    call = av.Caller2(fake, "fake", cache=tmp_path / "c", pause=0, sleep=lambda s: None, max_calls=50)
    av.cms_programs(call, tmp_path / "out", 1)
    first = [s for s in seen]
    assert len({s for s in first}) == len(av.CMS_PROGRAM_DOCS)                  # one prompt per document (plus repairs)
    assert all(sum(sid in s for sid in av.CMS_PROGRAM_DOCS) == 1 for s in first)


# --- B6: the compiler, and the logic rule for standard against expedited ------------------------------------------

def test_the_compiler_maps_standard_and_expedited():
    meta = metadata.compute("cfr-42-422-572")
    entry, _ = compiler.entry_from_metadata("cfr-42-422-572", meta)
    q = "but no later than 24 hours after receiving the request. This 24-hour period may not be extended"
    ir = {"kind": "decision_timeframe", "page": 1, "quote": q, "subject": {"value_set": "vs:all-drugs"},
          "timeframe": {"standard": None, "expedited": {"hours": 24, "quote": q, "page": 1}, "clock_starts": "receipt"}}
    assert schema.validate(ir, "rule") == []
    r, _ = compiler.compile_rule(ir, entry, "cfr-42-422-572")
    assert r["payload"] == {"expedited_hours": 24, "clock_starts": "receipt"} and r["scope"] == {"program": "medicare_advantage"}
    ir["timeframe"] = {"standard": {"hours": 72, "quote": "no later than 72 hours"}, "expedited": None}
    r, _ = compiler.compile_rule(ir, entry, "cfr-42-422-572")
    assert r["payload"] == {"standard_hours": 72} and r["quote"] == "no later than 72 hours"


@pytest.mark.parametrize("stem,swap", [("cfr-42-422-572", ("expedited_hours", "standard_hours")),
                                       ("ecfr-42-422-568", ("standard_hours", "expedited_hours"))])
def test_the_logic_rule_catches_a_swap(tmp_path, stem, swap):
    d = approved(stem)
    assert not check(as_draft(d), tmp_path).errors
    p = d["rules"][0]["payload"]
    p[swap[1]] = p.pop(swap[0])
    rep = check(as_draft(d), tmp_path)
    assert any("logic" in e and "expected " + swap[0] in e for e in rep.errors), rep.errors


# --- B7: over-drafting is shown to the approver -------------------------------------------------------------------

def test_an_extra_rule_is_listed_and_warned(tmp_path):
    d = as_draft(approved("ecfr-42-422-568"))
    extra = copy.deepcopy(d["rules"][0])
    extra.update(rule_key="kc:rule/items/422.568-b2", subject={"value_set": "vs:all-items"},
                 quote="The MA organization may extend the timeframe by up to 14 calendar days",
                 locator={"page": 1}, payload={"standard_hours": 336})
    d["rules"].append(extra)
    assert [x["rule_key"] for x in av.extra_rules(d)] == ["kc:rule/items/422.568-b2"]
    rep = check(d, tmp_path)
    assert any(c == "scope" and lv == "warning" and m.startswith("kc:rule/items/422.568-b2") for c, lv, m in rep.findings)
    assert not any(c == "scope" and m.startswith(d["rules"][0]["rule_key"]) for c, _, m in rep.findings)


# --- C3: the tools -------------------------------------------------------------------------------------------------

@pytest.fixture
def no_network(monkeypatch):
    def refuse(*a, **k):
        raise AssertionError("a tool tried to open a network connection")
    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.setattr(socket, "create_connection", refuse)


@pytest.fixture
def no_rules_reads(monkeypatch):
    """Fail on any read of a file under kanini_context/rules/ (the guard's own fingerprints are built first)."""
    for sids in (["mcd-lcd-l39237"], ["cfr-42-422-572"], ["ecfr-42-422-568"]):
        leak.fingerprints(frozenset(leak.protected_sources(sids)))
    root = str(RULES.resolve()).lower()
    real_open, real_read = builtins.open, Path.read_text

    def guard(path):
        if str(Path(path).resolve()).lower().startswith(root):
            raise AssertionError(f"a tool read {path}")

    monkeypatch.setattr(builtins, "open", lambda f, *a, **k: (guard(f), real_open(f, *a, **k))[1])
    monkeypatch.setattr(Path, "read_text", lambda self, *a, **k: (guard(self), real_read(self, *a, **k))[1])
    real_popen = Path.open
    monkeypatch.setattr(Path, "open", lambda self, *a, **k: (guard(self), real_popen(self, *a, **k))[1])


def test_tools_make_no_network_call_and_never_read_the_rules(no_network, no_rules_reads):
    m = metadata.compute("cfr-42-422-572")
    entry, _ = compiler.entry_from_metadata("cfr-42-422-572", m)
    t = toolbox.Tools("cfr-42-422-572", entry)
    out = {n: json.loads(t.call(n, a)) for n, a in [
        ("get_page", {"n": 1}), ("search_document", {"text": "Part B drug"}), ("get_section", {"ref": "paragraph (b)"}),
        ("lookup_code", {"code": "J1439"}), ("get_related_document", {"id": "A58982", "query": "x"})]}
    assert "Part B drug" in out["get_page"]["text"] and out["search_document"]["pages"] == [1]
    assert out["get_section"]["text"].startswith(". (b) Extensions") or "Extensions" in out["get_section"]["text"][:40]
    assert out["lookup_code"]["in_scope"] is True and out["lookup_code"]["concept"] == "iv-iron"
    assert out["get_related_document"].get("unresolved") is True
    q = "but no later than 24 hours after receiving the request. This 24-hour period may not be extended"
    rule = {"kind": "decision_timeframe", "page": 1, "quote": q, "subject": {"value_set": "vs:all-drugs"},
            "timeframe": {"standard": {"hours": 24, "quote": q}, "expedited": None}}
    rc = json.loads(t.call("run_checks", {"rule": rule}))
    assert rc["pass"] is False and any("expected expedited_hours" in f for f in rc["failures"])
    rule["timeframe"] = {"standard": None, "expedited": {"hours": 24, "quote": q}}
    assert json.loads(t.call("run_checks", {"rule": rule}))["pass"] is True
    assert len(t.calls) == 7 and all(c["result"] for c in t.calls)


def test_tools_record_unresolved_references_and_follow_related_documents(no_network):
    t = toolbox.Tools("mcd-lcd-l39237")
    r = json.loads(t.call("get_related_document", {"id": "A58982", "query": "D63.1 N18.4"}))
    assert r["document"] == "mcd-article-a58982" and r["pages"] and "page 23" in r["found_in"]
    r = json.loads(t.call("get_related_document", {"id": "A59114", "query": "comments"}))     # listed, not in the manifest
    assert r["unresolved"] is True
    r = json.loads(t.call("get_section", {"ref": "paragraph (q)"}))
    assert r["unresolved"] is True
    assert [u["ref"].split(":")[0] for u in t.unresolved] == ["A59114", "paragraph (q)"]
    assert "not fetched" in t.unresolved[0]["reason"]


def test_the_manifest_records_related_documents_with_their_page():
    rel = {r["id"]: r for r in checks.MANIFEST["mcd-lcd-l39237"]["related"]}
    assert rel["A58982"]["source_id"] == "mcd-article-a58982" and rel["A58982"]["page"] == 23
    assert rel["A59114"]["source_id"] is None
    assert any(r["source_id"] == "cms-dmepos-ppa-codes" for r in checks.MANIFEST["cms-dmepos-ppa"]["related"])


# --- rule 3: no gold leakage -------------------------------------------------------------------------------------

def test_siblings_and_protected_sources():
    # L40334 (v5 held out, 15 December 2026) is a guarded sibling of L39237 and L34356
    assert leak.protected_sources(["mcd-lcd-l39237"]) == {"mcd-lcd-l39237", "mcd-lcd-l34356", "mcd-lcd-l40334"}
    assert leak.protected_sources(["mcd-lcd-l34356"]) == {"mcd-lcd-l34356", "mcd-lcd-l39237", "mcd-lcd-l40334"}
    assert leak.protected_sources(["mcd-lcd-l40334"]) == {"mcd-lcd-l40334", "mcd-lcd-l39237", "mcd-lcd-l34356",
                                                         "mcd-article-a58982", "mcd-article-a56462"}
    assert leak.protected_sources(["mcd-article-a56462"]) == {"mcd-article-a56462", "mcd-article-a58982"}
    assert leak.protected_sources(["uhc-ma-pa-list"]) == {"uhc-ma-pa-list"}


@pytest.mark.parametrize("sid", av.SINGLE)
def test_examples_never_come_from_the_source_or_its_sibling(sid):
    banned = leak.protected_sources([sid])
    for kind in schema.RULE_KINDS:
        for ex in examples.choose(kind, [sid], 3):
            assert ex["source_id"] not in banned, (sid, kind, ex["source_id"])


@pytest.mark.parametrize("sid", av.SINGLE)
def test_no_prompt_example_or_tool_result_carries_the_approved_file_of_the_source_or_its_sibling(sid):
    fps = leak.fingerprints(frozenset(leak.protected_sources([sid])))
    assert fps   # the guard has something to look for: the reviewed hashes, rule keys and the files' own words
    meta = metadata.compute(sid)
    entry, _ = compiler.entry_from_metadata(sid, meta)
    texts = [json.dumps(av.build_prompt1(sid, meta)[0]), json.dumps(av.build_prompt_a(sid, meta)[0])]
    for kind in ("coverage_criteria", "approval_required", "decision_timeframe", "documentation_requirement", "exemption"):
        cand = {"page": 1, "quote": "x", "kind": kind, "subject": None, "in_scope": True}
        texts.append(json.dumps(av.build_prompt_b(sid, cand, {}, entry)))
    t = toolbox.Tools(sid, entry, [sid])
    for name, args in [("get_page", {"n": 1}), ("search_document", {"text": "the"}), ("get_section", {"ref": "(a)"}),
                       ("lookup_code", {"code": "J0885"})] + [("get_related_document", {"id": r["id"], "query": "criteria"})
                                                          for r in checks.MANIFEST[sid].get("related", [])]:
        texts.append(t.call(name, args))
    for text in texts:
        leak.check(text, [sid])                     # raises on any fingerprint
        for own in leak.approved_files_for(leak.protected_sources([sid])):
            d = json.loads(own.read_text(encoding="utf-8"))
            assert d["review"].get("reviewed_sha", "#") not in text
            for e in d.get("programs", [d]):
                for r in e.get("rules", []):
                    assert r["rule_key"] not in text, (sid, r["rule_key"])


def test_the_guard_refuses_a_prompt_with_the_siblings_words(tmp_path):
    sib = approved("mcd-lcd-l34356")
    words = sib["rules"][0]["payload"]["wording_note"]
    with pytest.raises(leak.LeakError):
        leak.check(f"an example: {words}", ["mcd-lcd-l39237"])
    call = av.Caller2(lambda *a: ({"content": "{}", "tool_calls": []}, {}), "fake", cache=tmp_path, pause=0, sleep=lambda s: None)
    call.protected = ["mcd-lcd-l39237"]
    with pytest.raises(leak.LeakError):
        call.chat([{"role": "user", "content": "here is a rule: " + sib["rules"][0]["rule_key"]}])
    # the model's own earlier answer is not ours to block
    call.chat([{"role": "user", "content": "draft"}, {"role": "assistant", "content": sib["rules"][0]["rule_key"]},
               {"role": "user", "content": "again"}])


# --- C1, C2, C5: step 2 with a fake model --------------------------------------------------------------------------

class Script:
    """A fake model: Stage A, Stage B (a tool call, then a rule; then the scripted repairs) and second checks."""

    def __init__(self, rules: list[dict], cands: list[dict] | None = None):
        self.rules, self.n, self.prompts = list(rules), 0, []
        self.cands = cands or [{"page": 7, "quote": "B. For CKD patients NOT on dialysis", "kind": "coverage_criteria",
                                "subject": "esa-ckd-nd", "in_scope": True},
                               {"page": 7, "quote": "A. For ESRD patients on dialysis", "kind": "coverage_criteria",
                                "subject": "esa-ckd-nd", "in_scope": True}]

    def __call__(self, messages, tools, rf, effort):
        self.prompts.append(messages)
        s = messages[0]["content"]
        if s.startswith("Check one drafted rule"):
            return {"content": json.dumps(GOOD_SECOND), "tool_calls": []}, {"in": 10, "out": 5}
        if s.startswith("You read one health"):
            return {"content": json.dumps({"candidates": self.cands, "ledger": {"cross_references": []}}),
                    "tool_calls": []}, {"in": 100, "out": 50}
        if tools and messages[-1]["role"] == "user" and not any(m["role"] == "tool" for m in messages):
            return {"content": None, "tool_calls": [{"id": "t1", "name": "get_page", "arguments": "{\"n\": 7}"}]}, {"in": 50, "out": 5}
        r = self.rules[min(self.n, len(self.rules) - 1)]
        self.n += 1
        return {"content": json.dumps(r), "tool_calls": []}, {"in": 100, "out": 50}


def model_prompts(call):
    return call.chat_fn.prompts


def run2(tmp_path, model):
    call = av.Caller2(model, "fake", cache=tmp_path / "cache", pause=0, sleep=lambda s: None, max_calls=60)
    r = av.step2_source("mcd-lcd-l39237", call, tmp_path / "out")
    return r, json.loads(Path(r["file"]).read_text(encoding="utf-8")), call


def test_step2_lists_first_drafts_each_rule_alone_and_routes_out_of_scope(tmp_path):
    r, d, call = run2(tmp_path, Script([l39237_ir()]))
    assert r["checks_pass"], d["review"]["check_failures"]
    assert len(d["rules"]) == 1 and d["rules"][0]["subject"] == {"concept": "esa-ckd-nd"}
    nd = d["not_drafted"]["rules"]
    assert len(nd) == 1 and "dialysis" in nd[0]["reason"]                     # the ESRD criteria: listed with a reason
    rv = d["review"]
    assert rv["status"] == "draft" and "reviewed_by" not in rv and rv["step"] == 2
    assert rv["rules"][0]["tool_calls"][0]["tool"] == "get_page"              # the tool call and its result are kept
    assert [c["drafted"] for c in rv["candidates"]].count(True) == 1
    # one rule per Stage B prompt: the out-of-scope candidate never got a drafting call
    drafting = [p for p in model_prompts(call) if p[0]["content"].startswith("You draft ONE")]
    assert drafting and all('"quote": "A. For ESRD patients on dialysis"' not in p[1]["content"] for p in drafting)


def test_the_repair_guard_rejects_a_repair_that_breaks_a_passing_check(tmp_path):
    wrong_op = l39237_ir()
    wrong_op["criteria"]["groups"][2]["tests"][0]["op"] = "lte"                # GFR "less than 45" drafted as lte: logic
    broken = copy.deepcopy(l39237_ir())
    broken["quote"] = "B. For CKD patients NOT on dialysis with a GFR below 45"  # fixes the op, breaks the quote
    r, d, _ = run2(tmp_path, Script([wrong_op, broken]))
    rec = d["review"]["rules"][0]
    assert rec["rounds"][1]["rejected"] is True and "quote" in rec["rounds"][1]["reason"]
    assert d["rules"][0]["requirements"][3]["test"]["op"] == "lte"           # the earlier version is kept
    assert any("logic" in f for f in rec["failures"]) and not r["checks_pass"]


def test_a_repair_that_fixes_the_rule_is_kept(tmp_path):
    wrong_op = l39237_ir()
    wrong_op["criteria"]["groups"][2]["tests"][0]["op"] = "lte"
    r, d, _ = run2(tmp_path, Script([wrong_op, l39237_ir()]))
    rec = d["review"]["rules"][0]
    assert len(rec["rounds"]) == 2 and not rec["rounds"][1].get("rejected") and rec["failures"] == []
    assert d["rules"][0]["requirements"][3]["test"]["op"] == "lt" and r["checks_pass"]


def test_step1_validates_against_the_schema_and_repairs(tmp_path):
    bad = l39237_ir()
    bad["criteria"]["groups"][1]["tests"][0]["op"] = "presence"
    seq = [{"rules": [bad], "not_drafted": {}}, {"rules": [l39237_ir()], "not_drafted": {}}]
    n = {"i": 0}

    def fake(messages, tools, rf, effort):
        if messages[0]["content"].startswith("Check one drafted rule"):
            return {"content": json.dumps(GOOD_SECOND), "tool_calls": []}, {"in": 1, "out": 1}
        assert rf and rf["type"] == "json_schema"                                # JSON output against the schema
        out = seq[min(n["i"], 1)]
        n["i"] += 1
        return {"content": json.dumps(out), "tool_calls": []}, {"in": 10, "out": 5}

    call = av.Caller2(fake, "fake", cache=tmp_path / "c", pause=0, sleep=lambda s: None, max_calls=20)
    r = av.step1_source("mcd-lcd-l39237", call, tmp_path / "out")
    d = json.loads(Path(r["file"]).read_text(encoding="utf-8"))
    first = d["review"]["check_history"][0]["failures"]
    assert any(f.startswith("schema:") and "presence" in f for f in first)
    assert r["checks_pass"] and d["review"]["repair_rounds"] == 1
    assert d["review"]["computed"] and d["authority"]["key"] == "LCD-L39237"   # computed metadata, with provenance


def test_the_budget_stops_cleanly_and_the_cache_resumes(tmp_path):
    model = Script([l39237_ir()])
    call = av.Caller2(model, "fake", cache=tmp_path / "cache", pause=0, sleep=lambda s: None, max_calls=2)
    r = av.step2_source("mcd-lcd-l39237", call, tmp_path / "out")
    assert r["stopped"] and "budget" in r["stopped"] and call.calls == 2
    r2, d2, call2 = run2(tmp_path, model)                     # resumed: the first two answers come from the cache
    assert call2.cached >= 2 and r2["checks_pass"]


# --- drafts are never loaded --------------------------------------------------------------------------------------

def test_the_loader_refuses_a_v2_draft(tmp_path):
    r, d, _ = run2(tmp_path, Script([l39237_ir()]))
    with pytest.raises(load.LoadError, match="draft"):
        load.review_of(d, test_review=True)
    with pytest.raises(SystemExit):
        av._save(d, "x", RULES)                               # and never written to rules/


def test_an_exemption_with_no_condition_is_blocked_in_a_draft(tmp_path):
    d = as_draft(approved("uhc-ma-pa-list"))
    d["rules"][0].pop("conditions")
    rep = check(d, tmp_path)
    assert any("exemption with no condition" in e for e in rep.errors)


def test_a_second_coverage_rule_for_one_indication_is_warned(tmp_path):
    d = as_draft(approved("mcd-lcd-l39237"))
    second = copy.deepcopy(d["rules"][0])
    second["rule_key"] = "kc:rule/esa-ckd-nd/draft-L39237-1"
    d["rules"].append(second)
    rep = check(d, tmp_path)
    assert any(c == "scope" and m.startswith("kc:rule/esa-ckd-nd/draft-L39237-1") and "second coverage rule" in m
               for c, _, m in rep.findings)
    assert not any("second coverage rule" in m and m.startswith(d["rules"][0]["rule_key"]) for _, _, m in rep.findings)


def test_the_compiler_never_narrows_a_rule_to_one_program_of_two_bound():
    meta = metadata.compute("mcd-article-a58982")
    entry, _ = compiler.entry_from_metadata("mcd-article-a58982", meta)
    ir = l39237_ir()
    ir["program"] = "medicare_ffs"
    r, _ = compiler.compile_rule(ir, entry, "mcd-article-a58982")
    assert "scope" not in r


def test_stage_a_statements_become_one_coverage_rule_per_indication():
    cands = [{"page": 7, "quote": "Anemia of CKD with a Hb < 10 g/dL or a HCT < 30% at initiation of therapy",
              "kind": "coverage_criteria", "subject": "esa-ckd-nd", "in_scope": True},
             {"page": 7, "quote": "Glomerular filtration rate (GFR) less than 45 mL/min/1.73 m2",
              "kind": "coverage_criteria", "subject": "esa-ckd-nd", "in_scope": True},
             {"page": 6, "quote": "Iron deficiency;", "kind": "documentation_requirement", "subject": "esa-ckd-nd", "in_scope": True},
             {"page": 7, "quote": "ESAs are covered for the following indications:", "kind": "coverage_criteria",
              "subject": None, "in_scope": True},
             {"page": 8, "quote": "B. For chronic kidney disease patients NOT on dialysis 1. Anemia of ESRD with a Hgb less than 10",
              "kind": "coverage_criteria", "subject": "esa-ckd-nd", "in_scope": True}]
    ok = [c for c in cands if av.classify(c)[0]]
    assert [c["page"] for c in ok] == [7, 7, 8]        # documentation for a concept, and no subject: not drafted
    todo, merged = av.merge_coverage(ok)
    assert len(todo) == 1 and len(merged) == 2 and len(todo[0]["related_statements"]) == 2
    assert "Hb < 10" in todo[0]["quote"]               # led by the statement with the most thresholds
