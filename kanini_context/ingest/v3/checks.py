"""Part E: the checks every v3 draft goes through, besides the two cross-checks.

1. The existing checks (curation/checks.py), on the whole draft file. A finding that names a rule is a flag on that
   rule; any other finding is a flag on the file.
2. Completeness by indication: every piece that names an in-scope concept's indication and reads as criteria (or was
   labelled a rule kind) is in a rule, or set aside in not_drafted with its label. Every criteria item under the same
   heading as a coverage rule's pieces is in that rule. Every in-scope code in the document is drafted or set aside.
3. Kind from wording: phrases that rule out the rule's kind (phrases.KIND_WORDING), read on the rule's own pieces.
Flags from the fill step (spans, phrase conversion, qualifiers) and from the second labeller are added by run.py.
"""
from __future__ import annotations

import re

from kanini_context.eval import golden
from kanini_context.ingest import scope as scope_list
from kanini_context.ingest.v3 import label as lab
from kanini_context.ingest.v3 import phrases as ph
from kanini_context.ingest.v3 import segment as seg

CRITERIA_WORDS = re.compile(r"\b(?:criteria|covered|coverage|must|required?|indicat\w*|eligible|reasonable and necessary|"
                            r"<|>|less than|greater than|at least|within)\b", re.I)


def existing(d: dict, name: str, keys: list[str]) -> tuple[dict[str, list], list[dict]]:
    """Run curation/checks.py on the draft. Returns (flags by rule key, file flags)."""
    rep = golden.run_checks(d, name)
    by_rule: dict[str, list] = {k: [] for k in keys}
    file_flags = []
    for check, level, msg in rep.findings:
        hit = next((k for k in sorted(keys, key=len, reverse=True) if k in msg), None)
        f = {"layer": f"checks:{check}", "message": msg, "level": level}
        if hit:
            by_rule[hit].append(f)
        else:
            file_flags.append({**f, "field": _field_of(check, msg)})
    return by_rule, file_flags


def _field_of(check: str, msg: str) -> str:
    m = msg.lower()
    if check == "codes" or "codes" in m:
        return "codes"
    if "binding" in m:
        return "bindings"
    if "edition" in m:
        return "edition.valid_from"
    if "endpoint" in m:
        return "endpoints"
    return check


def completeness(doc: seg.Doc, labels: dict, rules: list[dict], not_drafted: list[dict]) -> list[dict]:
    """File flags for indication pieces and criteria items that no rule covers and nothing set aside."""
    out = []
    in_rules = {pid for r in rules for pid in r["group"]["pieces"] + r["group"]["context"]}
    set_aside = {x["piece"] for x in not_drafted}
    for key, c in scope_list.CONCEPTS.items():
        words = c.get("indication_words") or []
        for p in doc.pieces:
            if p["id"] in in_rules or p.get("labelled_by") == "code" or p["kind"] in ("heading",):
                continue
            t = p["text"]
            if not any(re.search(w, t, re.I) for w in words):
                continue
            names_concept = any(re.search(w, t + " " + " ".join(p.get("heading_path") or []), re.I) for w in c["words"]) \
                or doc.kind == "mcd"
            L = labels.get(p["id"]) or {}
            if not names_concept:
                continue
            if scope_list.out_of_scope_reason(t):
                continue
            criteria_like = L.get("type") in lab.RULE_TYPES or CRITERIA_WORDS.search(t)
            if criteria_like and p["id"] not in set_aside:
                out.append({"layer": "completeness", "subject": key, "field": "found",
                            "message": f"{p['id']} (page {p['page']}) names the indication of {key} and reads as criteria, "
                                       f"but is in no rule and not set aside: {t[:140]!r}"})
            elif criteria_like and L.get("type") not in lab.RULE_TYPES and CRITERIA_WORDS.search(t) and "<" in t:
                out.append({"layer": "completeness", "subject": key, "field": "found",
                            "message": f"{p['id']} (page {p['page']}) names the indication of {key} and has a test, but was "
                                       f"labelled {L.get('type')} and set aside: {t[:140]!r}"})
    # criteria items under the heading of a coverage rule's pieces
    for r in rules:
        g = r["group"]
        if g["kind"] not in ("coverage_criteria", "documentation_requirement") or not r.get("rule"):
            continue
        heads = {tuple(doc.units[pid].get("heading_path") or []) for pid in g["pieces"]}
        for p in doc.pieces:
            if p["id"] in g["pieces"] or p["id"] in g["context"] or p["kind"] not in ("item", "paragraph"):
                continue
            if tuple(p.get("heading_path") or []) in heads and (heads - {()}):
                out.append({"layer": "completeness", "subject": next(iter(g["about"]), ""), "field": "requirement",
                            "rule": r["rule"]["rule_key"],
                            "message": f"{r['rule']['rule_key']}: {p['id']} sits under the same heading as the rule's "
                                       f"criteria but is not in the rule: {p['text'][:140]!r}"})
    # in-scope codes anywhere in the document
    drafted = set()
    for r in rules:
        if r.get("rule"):
            drafted |= {v.split("|", 1)[1] for v in r["rule"]["subject"].values() if isinstance(v, str) and "|" in v}
    for p in doc.pieces:
        for a in [p] + list(p.get("attached") or []):
            for code in a.get("in_scope_codes") or []:
                if code in drafted:
                    continue
                if p["kind"] == "code_table":
                    continue   # the code list of a billing article is drafted by code (fill.code_list)
                out.append({"layer": "completeness", "subject": code, "field": "found",
                            "message": f"in-scope code {code} in {a['id']} (page {p['page']}) is in no rule and not set aside"})
                drafted.add(code)
    return out


def kind_from_wording(doc: seg.Doc, rule: dict, pieces: list[str]) -> list[dict]:
    text = " ".join(doc.units[p]["text"] for p in pieces)
    return [{"layer": "kind", "message": m}
            for m in ph.kind_conflicts(text, rule["rule_kind"], rule["payload"].get("required"))]


def related_rule_flags(rule: dict, doc: seg.Doc, pieces: list[str]) -> list[dict]:
    """A rule built from a piece that refers to a document that is not saved: the approver sees the reference."""
    out = []
    for pid in pieces:
        for r in doc.units[pid].get("unresolved_refs") or []:
            out.append({"layer": "reference", "message": f"{pid} refers to {r['ref']!r}, which is not read ({r['reason']})",
                        "soft": True})
    return out
