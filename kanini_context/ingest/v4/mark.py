"""Step 2 of v4: mark every passage (extractor, one call per document, the document cached), and the cue scan (code).

The extractor sees the whole document tree. For every leaf node it returns one mark:
  R  rule source        a passage that states a requirement, a limit, a deadline or an exemption
  S  scope note         a definition, an applicability statement, or a footnote that limits a rule
  F  reference          a pointer to another document or section, with no rule of its own
  B  billing or coding  claim coding, modifiers, billing instructions, code lists
  N  not a rule         background, evidence, history, contact details, furniture
Rule-source nodes also get a group (nodes that together state one rule or one set of criteria share a group) and,
per group, the in-scope concept or the out-of-scope reason (scope.json). Code rejects an answer that leaves any leaf
unmarked: the missing leaves are asked once more; any still missing are flagged and treated as rule sources.

The cue scan then reads every node marked B or N for signs of a rule ("must", "shall", "only if", "except",
"excluding", "prior authorization", "within N days", comparators, numbers with lab units, codes); each hit goes on
the "not drafted" list with its words, so the approver sees it.
"""
from __future__ import annotations

import json
import re

from kanini_context.ingest import scope as scope_list
from kanini_context.ingest.v4 import tree as tr
from kanini_context.ingest.v4.client import parse_json

MARKS = {"R": "rule source", "S": "scope note", "F": "reference", "B": "billing or coding", "N": "not a rule"}


def patient_groups() -> list[dict]:
    """The patient groups a rule may be for, from scope.json: the in-scope concepts and the out-of-scope indications."""
    out = [{"key": c["key"], "label": c["label"]} for c in scope_list.SCOPE["concepts"]]
    out += [{"key": o["key"], "label": o["reason"]} for o in scope_list.SCOPE["out_of_scope"] if o["key"].startswith("esa_")]
    out.append({"key": "all", "label": "Every patient or request the document covers (no narrower group stated)"})
    return out


def scope_text() -> str:
    s = scope_list.SCOPE
    lines = [f"Use case: {s['use_case']}", "", "In-scope concepts:"]
    for c in s["concepts"]:
        lines.append(f"- {c['key']}: {c['definition']} (codes {', '.join(x.split('|')[1] for x in c['codes'])})")
    lines += ["", "Rule kinds:"] + [f"- {k}: {v}" for k, v in s["rule_kinds"].items()]
    lines += ["", "Out of scope (a rule about these is set aside, with the key as its reason):"]
    lines += [f"- {o['key']}: {o['reason']}" for o in s["out_of_scope"]]
    lines += ["", "Patient groups (a rule names one):"] + [f"- {g['key']}: {g['label']}" for g in patient_groups()]
    return "\n".join(lines)


SYSTEM = (
    "You read one policy document for KANINI Context, a prior authorization and coverage service. The document is "
    "given as a tree: one line per node, \"[id] kind p.N | text\". Headings give the context of the nodes under "
    "them; a list line names its lead-in node; footnotes and references are listed after the node that points at "
    "them. A code list is held in code: you see its summary and its in-scope codes, never every code.\n\n"
    "Work only from the document's own words. Never invent a node id; never write a value that is not in the text. "
    "Answer with one JSON object and nothing else.\n\n" + scope_text()
)

MARK_TASK = (
    "## Task: mark every leaf node\n"
    "Give every leaf node listed below exactly one mark:\n"
    "- R: rule source (states a requirement, criterion, limit, deadline, exemption or that prior authorization is or is "
    "not required)\n- S: scope note (a definition, an applicability statement, or a footnote that limits a rule)\n"
    "- F: reference (points to another document or section, with no rule of its own)\n- B: billing or coding "
    "(claim coding, modifiers, billing instructions, code lists)\n- N: not a rule (background, evidence summaries, "
    "history, contacts)\n\n"
    "Every R node also gets a group name (\"g1\", \"g2\", ...): nodes that together state one rule or one set of "
    "criteria share a group (a list's lead-in and all its items go in one group). For each group give: the concept key "
    "it is about (from the in-scope concepts) or \"none\"; whether it is in scope; and if not, the out-of-scope key "
    "that says why. A rule that applies to every drug request or every item (a Part B drug deadline, an emergency "
    "exemption) is about \"vs:all-drugs\" or \"vs:all-items\" and is in scope when its rule kind is.\n\n"
    "Answer: {\"marks\": [[\"<node id>\", \"<R|S|F|B|N>\", \"<group or empty>\"], ...], \"groups\": {\"g1\": "
    "{\"about\": \"<concept key, value set or none>\", \"kind\": \"<rule kind>\", \"in_scope\": true, \"out_of_scope\": "
    "\"<key or empty>\"}, ...}}\n"
    "Leaf nodes to mark ({n} of them): {ids}"
)


def doc_messages(t: tr.Tree, task: str) -> list[dict]:
    """The messages for any call about this document: the same system text and document block first (cached), then
    the task."""
    return [{"role": "system", "content": [{"type": "text", "text": SYSTEM}]},
            {"role": "user", "content": [{"type": "text", "text": tr.render(t), "cache_control": {"type": "ephemeral"}},
                                         {"type": "text", "text": task}]}]


def leaf_ids(t: tr.Tree) -> list[str]:
    return [n["id"] for n in t.leaves()]


def _read(ans: dict, valid: set[str]) -> tuple[dict, dict, list[str]]:
    marks, problems = {}, []
    for row in ans.get("marks") or []:
        if not isinstance(row, (list, tuple)) or len(row) < 2:
            problems.append(f"not a mark: {str(row)[:60]}")
            continue
        nid, m = str(row[0]), str(row[1]).strip().upper()[:1]
        g = str(row[2]).strip() if len(row) > 2 and row[2] else ""
        if nid not in valid:
            problems.append(f"unknown node {nid!r}")
            continue
        if m not in MARKS:
            problems.append(f"{nid}: unknown mark {row[1]!r}")
            continue
        marks[nid] = {"mark": m, "group": g if m == "R" else ""}
    groups = {k: v for k, v in (ans.get("groups") or {}).items() if isinstance(v, dict)}
    return marks, groups, problems


def mark_doc(t: tr.Tree, call, model) -> dict:
    ids = leaf_ids(t)
    valid = set(ids)
    ans = parse_json(call.chat(model, doc_messages(t, MARK_TASK.replace("{n}", str(len(ids))).replace("{ids}", ", ".join(ids))),
                               None, "mark"))
    marks, groups, problems = _read(ans, valid)
    missing = [i for i in ids if i not in marks]
    asked_again = list(missing)
    if missing:   # an incomplete answer is rejected: the missing leaves are asked once more
        task = MARK_TASK.replace("{n}", str(len(missing))).replace("{ids}", ", ".join(missing)) + \
            ("\nThese leaves were left unmarked in your first answer. Groups already used: "
             + json.dumps(groups, ensure_ascii=False) + ". Reuse a group name when a node belongs to it.")
        ans2 = parse_json(call.chat(model, doc_messages(t, task), None, "mark-again"))
        m2, g2, p2 = _read(ans2, set(missing))
        marks.update(m2)
        for k, v in g2.items():
            groups.setdefault(k, v)
        problems += p2
    still = [i for i in ids if i not in marks]
    for i in still:   # never dropped: an unmarked leaf is treated as a rule source of its own group, and flagged
        marks[i] = {"mark": "R", "group": f"unmarked:{i}", "unmarked": True}
        groups[f"unmarked:{i}"] = {"about": "none", "kind": "", "in_scope": True, "out_of_scope": ""}
    for k in {v["group"] for v in marks.values() if v["mark"] == "R"} - set(groups):
        groups[k] = {"about": "none", "kind": "", "in_scope": True, "out_of_scope": "", "no_group_record": True}
    return {"marks": marks, "groups": groups, "problems": problems, "asked_again": asked_again, "unmarked": still,
            "counts": {m: sum(1 for v in marks.values() if v["mark"] == m) for m in MARKS}}


def rule_groups(t: tr.Tree, M: dict) -> list[dict]:
    """The rule-source groups in document order: {id, nodes, about, kind, in_scope, out_of_scope}."""
    out: dict[str, dict] = {}
    for n in t.nodes:
        mk = M["marks"].get(n["id"])
        if not mk or mk["mark"] != "R":
            continue
        g = mk["group"] or f"single:{n['id']}"
        rec = out.setdefault(g, {"id": g, "nodes": [], **(M["groups"].get(g) or {"about": "none", "kind": "",
                                                                                  "in_scope": True, "out_of_scope": ""})})
        rec["nodes"].append(n["id"])
    return list(out.values())


# --- the cue scan (code) -----------------------------------------------------------------------------------------------

CUES = [
    ("must", r"\bmust\b"), ("shall", r"\bshall\b"), ("only if", r"\bonly (?:if|when)\b"), ("except", r"\bexcept\b"),
    ("excluding", r"\bexclud\w*\b"), ("prior authorization", r"\bprior auth\w*\b|\bpre-?authori[sz]\w*\b"),
    ("required", r"\brequire[sd]?\b|\brequirement\b"), ("not covered", r"\bnot (?:covered|reasonable and necessary)\b"),
    ("within N days", r"\bwithin \d+\s*(?:calendar |business )?(?:days?|hours?|weeks?|months?)\b"),
    ("comparator", r"(?:<=|>=|[<>≤≥])\s*\d|\b(?:less|greater|more|fewer) than\b|\bat least\b|\bno (?:more|less) than\b"),
    ("lab value", r"\b\d+(?:\.\d+)?\s*(?:g/dL|gm/dL|mg/dL|%|mL/min|ng/mL|mcg/L|mU/mL)\b"),
    ("code", r"(?<![A-Z0-9])[A-V]\d{4}(?![0-9])|\b[A-TV-Z]\d{2}\.\d{1,4}\b"),
]
CUE_RX = [(name, re.compile(rx, re.I)) for name, rx in CUES]


def cue_scan(t: tr.Tree, M: dict) -> list[dict]:
    out = []
    for n in t.leaves():
        mk = M["marks"].get(n["id"], {}).get("mark")
        if mk not in ("B", "N"):
            continue
        hits = []
        for name, rx in CUE_RX:
            m = rx.search(n["text"])
            if m:
                hits.append({"cue": name, "words": m.group(0)})
        if hits:
            out.append({"node": n["id"], "page": n.get("page"), "mark": MARKS[mk], "cues": hits,
                        "text": n["text"][:400], "reason": "marked " + MARKS[mk] + " but has signs of a rule: "
                        + ", ".join(sorted({h["cue"] for h in hits}))})
    return out
