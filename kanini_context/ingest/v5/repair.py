"""The v5 repair loop and the targeted drafts.

Repair: after the code checks and the proof gate, every finding of a kind the extractor can fix goes back to it with
its kind of mistake (a fixed list: the planted kinds plus the kinds the Phase 0 diagnosis found) and the words it
rests on. The extractor gives a corrected rule; code rebuilds it and reruns every check and the checker. The corrected
rule replaces the draft only when it has fewer findings. At most two rounds; a rule that still fails stays flagged.
Every attempt is logged in the draft's review record (before, after, accepted or not).

Targeted drafts: a completeness flag that names a passage with signs of a rule (the residue scan, or an in-scope group
no kept rule cites whose words have rule cues) is drafted again on its own, with the flag's words. The rules it gives
go through every check, the checker and the repair loop like any other.
"""
from __future__ import annotations

import copy
import json
import re

from kanini_context.eval import plant
from kanini_context.ingest.v4 import checks as c4
from kanini_context.ingest.v4 import mark as mk
from kanini_context.ingest.v4.client import parse_json

# the planted kinds, plus the kinds the Phase 0 diagnosis found
NEW_KINDS = ["wrong_kind", "required_field_missing", "misread_value", "wrong_patient_group", "counterexample",
             "misplaced_item"]
KINDS = list(plant.KINDS) + NEW_KINDS
WHAT = {
    "dropped_condition": "a condition, exception, limit or route the document states is missing from the rule",
    "any_all_flipped": "the rule joins items or tests with the wrong logic (any against all)",
    "list_item_dropped": "an item of the list is neither in the rule nor excluded with a reason",
    "route_removed": "a submission route the cited words name is missing",
    "threshold_changed": "a limit, comparator or unit differs from the document",
    "phase_swapped": "the request type (initial, continuation, both) differs from what the words say",
    "concept_for_code": "the subject is a concept where the words name a code",
    "wrong_passage": "the rule cites a passage that does not state it",
    "restates_text": "the rule only restates its words: no test, condition or code",
    "contradictory_condition": "two conditions or tests of the rule contradict each other",
    "duplicate_tests": "two tests of the rule are the same test",
    "background_source": "the rule cites background or evidence text, not a rule",
    "wrong_kind": "the cited words read as a different rule kind",
    "required_field_missing": "a required field is missing (words or \"not stated\")",
    "misread_value": "words given for a value are not in the named node, or do not convert",
    "wrong_patient_group": "the patient group is not supported by the cited words",
    "counterexample": "a synthetic patient on whom the rule and the document give different answers",
    "misplaced_item": "an item is given to a rule it does not belong to",
}
NOT_REPAIRED = {"split", "guide", "scope_kept", "reference", "merge", "quote", "template", "metadata", "pages", "reader", "mark"}


def kind_of(f: dict) -> str | None:
    """The kind of mistake of one finding, or None when the extractor cannot fix it (the approver reads it)."""
    layer, m = f.get("layer") or "", f.get("message") or ""
    if f.get("soft") or layer in NOT_REPAIRED or layer.startswith("checks:"):
        return None
    if layer == "checker":
        return "counterexample" if f.get("proof") == "counterexample" else "dropped_condition"
    if layer == "list":
        if "neither in the rule nor excluded" in m or "excluded with no reason" in m:
            return "list_item_dropped"
        if "is not a list" in m:
            return "wrong_passage"
        if "not one of the" in m:
            return "misplaced_item"
        return "any_all_flipped"
    return {"route": "route_removed", "phase": "phase_swapped", "restates": "restates_text",
            "contradiction": "contradictory_condition", "duplicate": "duplicate_tests", "kind": "wrong_kind",
            "background": "background_source", "required": "required_field_missing", "fill": "misread_value",
            "scope": "wrong_patient_group"}.get(layer)


def findings(flags: list[dict]) -> list[dict]:
    return [dict(f, mistake=kind_of(f)) for f in flags if kind_of(f)]


# --- the patch: what a finding may change ---------------------------------------------------------------------------

# The draft fields each kind of mistake may change. Every other field and item is locked: code copies it from the draft.
ALLOWED = {
    "route_removed": {"routes"},
    "phase_swapped": {"treatment_phase", "items", "other_tests"},
    "any_all_flipped": {"logic", "items"},
    "list_item_dropped": {"items", "excluded"},
    "threshold_changed": {"items", "other_tests"},
    "counterexample": {"items", "other_tests", "conditions", "logic", "treatment_phase", "exceptions",
                       "inherited_conditions"},
    "dropped_condition": {"conditions", "exceptions", "inherited_conditions", "items", "other_tests", "routes",
                          "not_modelled"},
    "misread_value": {"items", "other_tests", "logic", "conditions", "subject_words", "indication", "applies_when",
                      "amount", "time_unit", "speed", "clock_starts", "required", "applies_to"},
    "required_field_missing": {"treatment_phase", "patient_group", "exceptions", "inherited_conditions"},
    "wrong_kind": {"kind"},
    "background_source": {"source_nodes"},
    "wrong_passage": {"source_nodes", "list"},
    "restates_text": {"items", "other_tests", "conditions"},
    "contradictory_condition": {"conditions", "items", "other_tests"},
    "duplicate_tests": {"items", "other_tests"},
    "wrong_patient_group": {"patient_group"},
    "concept_for_code": {"subject_words", "table_row"},
    "misplaced_item": {"items", "excluded"},
}
ITEM_FIELDS = {"items", "excluded"}

TASK = (
    "## Task: patch one drafted rule\n"
    "You drafted the rule below from group {gid}. Checks found these mistakes. Each has its number, its kind, the words "
    "it rests on and the fields it lets you change. A checker's finding is proven by code: its words are in the "
    "document, and the rule gives a different answer from the document, or leaves the words out.\n{findings}\n\n"
    "Your draft (every value a span of the document):\n{draft}\n\n"
    "Give patches, not a new rule. Every field and item you do not patch is kept as it is. A patch changes only a "
    "field its finding allows:\n"
    "- {{\"finding\": <n>, \"op\": \"set\", \"field\": \"<field>\", \"value\": <the new value, in the draft's format>}}\n"
    "- {{\"finding\": <n>, \"op\": \"item\", \"item\": \"<item node id>\", \"join\": null, \"tests\": [ ... ]}} sets or "
    "adds one list item with its tests\n"
    "- {{\"finding\": <n>, \"op\": \"remove_item\", \"item\": \"<item node id>\", \"reason\": \"...\"}} only for an item "
    "the finding names as wrong\n"
    "Copy words exactly from the named node; never write a value of your own. If a finding is not a mistake, give no "
    "patch for it and say why.\n\n"
    "Answer: {{\"patches\": [ ... ], \"answers\": [{{\"finding\": 1, \"fixed\": true, \"why\": \"...\"}}]}}"
)


def repair_task(g: dict, drafted: dict, fs: list[dict], previous: list[dict] | None = None, parse_error: str | None = None) -> str:
    lines = [f"{i}. [{f['mistake']}: {WHAT[f['mistake']]}; may change: {', '.join(sorted(ALLOWED[f['mistake']]))}] "
             f"{f['message'][:500]}" for i, f in enumerate(fs, 1)]
    if previous is not None:
        lines.append("A first patch was tried and not kept: " + ("; ".join(previous) or "it changed nothing"))
    clean = {k: v for k, v in drafted.items() if not k.startswith("_")}
    out = (TASK.replace("{gid}", g["id"]).replace("{findings}", "\n".join(lines))
           .replace("{draft}", json.dumps(clean, ensure_ascii=False)).replace("{{", "{").replace("}}", "}"))
    if parse_error:
        out += f"\n\nYour last answer could not be read as JSON ({parse_error}). Answer with one JSON object only."
    return out


def ask_repair(t, g: dict, drafted: dict, fs: list[dict], call, model, previous: list[str] | None = None) -> dict:
    """The extractor's patches. An unreadable answer is asked once more, with the parse error."""
    err = None
    for _ in range(2):
        raw = call.chat(model, mk.doc_messages(t, repair_task(g, drafted, fs, previous, err)), None, "repair")
        try:
            ans = parse_json(raw)
        except Exception as e:
            err = str(e)[:160]
            continue
        return {"patches": [x for x in ans.get("patches") or [] if isinstance(x, dict)],
                "answers": [x for x in ans.get("answers") or [] if isinstance(x, dict)], "retried": err is not None}
    return {"patches": [], "answers": [], "error": f"unreadable answer, twice: {err}"}


def apply_patches(drafted: dict, patches: list[dict], fs: list[dict]) -> tuple[dict, list[dict], list[str]]:
    """The patched draft: a copy of the draft with only the allowed patches applied. Returns (draft, applied, refused)."""
    out = copy.deepcopy({k: v for k, v in drafted.items() if not k.startswith("_")})
    applied, refused = [], []
    for x in patches:
        n = x.get("finding")
        if not isinstance(n, int) or not 1 <= n <= len(fs):
            refused.append(f"patch {x!r:.80} names no finding")
            continue
        f = fs[n - 1]
        allowed = ALLOWED[f["mistake"]]
        op = x.get("op")
        if op == "set":
            fld = x.get("field")
            if fld not in allowed or fld in ITEM_FIELDS:
                refused.append(f"finding {n} ({f['mistake']}) may not change {fld!r}")
                continue
            out[fld] = x.get("value")
        elif op == "item":
            if "items" not in allowed or not x.get("item"):
                refused.append(f"finding {n} ({f['mistake']}) may not change items")
                continue
            items = list(out.get("items") or [])
            new = {"item": x["item"], "join": x.get("join"), "tests": x.get("tests") or []}
            k = next((i for i, it in enumerate(items) if it.get("item") == x["item"]), None)
            if k is None:
                items.append(new)
            else:
                items[k] = new
            out["items"] = items
            out["excluded"] = [e for e in out.get("excluded") or [] if e.get("item") != x["item"]]
        elif op == "remove_item":
            iid = x.get("item")
            if "items" not in allowed or not iid or iid not in f["message"]:
                refused.append(f"finding {n} ({f['mistake']}) does not name item {iid!r} as wrong")
                continue
            out["items"] = [it for it in out.get("items") or [] if it.get("item") != iid]
            out["excluded"] = list(out.get("excluded") or []) + [{"item": iid, "reason": x.get("reason") or "removed by repair"}]
        else:
            refused.append(f"unknown patch op {op!r}")
            continue
        applied.append(dict(x, mistake=f["mistake"]))
    return out, applied, refused


# --- keeping a repair ------------------------------------------------------------------------------------------------

def _tests_of(drafted: dict) -> dict:
    """Each item's number of tests, and the number of other tests."""
    out = {it.get("item"): len(it.get("tests") or []) for it in drafted.get("items") or [] if isinstance(it, dict)}
    out["(other tests)"] = len([x for x in drafted.get("other_tests") or [] if isinstance(x, dict) and any(x.values())])
    return out


def removed(before: dict, after: dict, fs: list[dict]) -> list[str]:
    """Items or tests the patch removed that no finding names as wrong."""
    b, a = _tests_of(before), _tests_of(after)
    named = " ".join(f["message"] for f in fs)
    dup = any(f["mistake"] == "duplicate_tests" for f in fs)
    out = []
    for k, n in b.items():
        if a.get(k, 0) < n and not (k in named or (dup and k == "(other tests)")):
            out.append(f"{k}: {n} test(s) before, {a.get(k, 0)} after")
    return out


def proof_holds(f: dict, rule: dict, rec: dict, after_flags: list[dict]) -> tuple[bool, str]:
    """Whether the patched rule now gives the document's answer on what proved the finding: the checker's patient, the
    checker's quoted words, or (a code check) the same finding no longer raised."""
    from kanini_context.eval import golden
    from kanini_context.ingest.v4 import breaker
    from kanini_context.curation.pdftext import normalise
    p = f.get("proof_data") or {}
    if f.get("layer") == "checker" and f.get("proof") == "counterexample" and p:
        pat = {k: v for k, v in (p.get("patient") or {}).items() if v is not None and k in breaker.FACTS}
        try:
            got = breaker._norm_answer(golden.decide(rule, {**golden.BASE_FACTS, **pat}))
        except Exception as e:
            return False, f"the patient could not be run ({e!r:.80})"
        want = breaker._norm_answer(p.get("document_answer"))
        return got == want, f"the proving patient now gets {got}, the document says {want}"
    if f.get("layer") == "checker" and f.get("proof") == "omission" and p:
        w = normalise(p.get("words") or "").lower()
        ok = bool(w) and w in breaker.rule_words(rule, rec)
        return ok, "the left-out words are now in the rule" if ok else "the left-out words are still not in the rule"
    same = any(g.get("layer") == f.get("layer") and g.get("message") == f.get("message") for g in after_flags)
    return not same, "the check no longer raises it" if not same else "the check still raises it"


def keep(fs: list[dict], applied: list[dict], before_flags: list[dict], after_flags: list[dict], before_draft: dict,
         after_draft: dict, rule: dict, rec: dict) -> tuple[bool, list[str]]:
    """Keep a repair only if every patched finding's proof now gets the document's answer, no new finding of any kind
    appears, and no item or test is removed unless a finding names it as wrong."""
    why = []
    if not applied:
        return False, ["no patch was applied"]
    for n in sorted({x["finding"] for x in applied}):
        ok, w = proof_holds(fs[n - 1], rule, rec, after_flags)
        if not ok:
            why.append(f"finding {n}: {w}")
    old = {(g.get("layer"), g.get("message")) for g in before_flags}
    new = [g for g in after_flags if not g.get("soft") and (g.get("layer"), g.get("message")) not in old]
    why += [f"new finding: [{g.get('layer')}] {g.get('message', '')[:160]}" for g in new]
    why += [f"removed without a finding naming it: {x}" for x in removed(before_draft, after_draft, fs)]
    return not why, why


# --- targeted drafts ----------------------------------------------------------------------------------------------------

def covered_codes(built: list[dict]) -> set[str]:
    """The in-scope codes kept rules already cite: a code subject, or every code of a concept subject."""
    from kanini_context.ingest import scope as scope_list
    out = set()
    for b in built:
        r = b.get("rule") or {}
        if not r or b.get("rejected") or b.get("set_aside"):
            continue
        sub = r.get("subject") or {}
        if sub.get("code"):
            out.add(sub["code"].split("|", 1)[-1])
        if sub.get("concept"):
            out |= {c for c, k in scope_list.CODES.items() if k == sub["concept"]}
    return out


def targets(t, groups: list[dict], built: list[dict], cited: set[str], aside: set[str], limit: int,
            program_screen: bool = False) -> list[dict]:
    """Groups to draft again: in-scope groups no kept rule cites whose words have rule cues, then the residue scan's
    passages (in-scope signs and rule cues, cited by no rule and set aside by none). Outside the program screen, only
    passages that name an in-scope code that no kept rule cites count: in round 1, the rule-level targeted drafts
    recovered no missed rule and made 2 extra rules. At most `limit`."""
    out, seen = [], set()
    rejected = {b["group"]["id"] for b in built if b.get("rejected") or b.get("set_aside")}
    covered = covered_codes(built)

    def names_code(n):
        return program_screen or (n in t.by_id and bool(set(c4.node_codes(t, n)) - covered))
    for g in groups:
        if not g.get("in_scope") or g["id"] in rejected or any(n in cited for n in g["nodes"]):
            continue
        if not any(c4.rule_cues(c4.node_text(t, n)) for n in g["nodes"] if n in t.by_id):
            continue
        if not any(names_code(n) for n in g["nodes"]):
            continue
        note = (f"a completeness check found that group {g['id']} is in scope and has signs of a rule, but no kept "
                f"rule cites it")
        out.append(dict(g, id=f"t-{g['id']}", targeted=note))
        seen |= set(g["nodes"])
    for f in c4.residue_scan(t, cited, aside, program_screen):
        nodes = [n for n in f.get("nodes") or [] if n not in seen and names_code(n)]
        if not nodes:
            continue
        home = next((g for g in groups if nodes[0] in g["nodes"]), {})
        out.append({"id": f"t{len(out) + 1}", "nodes": nodes[:8], "about": f.get("subject") or home.get("about"),
                    "kind": "pa_program" if program_screen else home.get("kind"), "in_scope": True,
                    "targeted": "a completeness check found: " + re.sub(r"\s+", " ", f["message"])[:400]})
        seen |= set(nodes)
    return out[:limit]
