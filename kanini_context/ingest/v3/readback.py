"""Part E, cross-check 1: read-back.

Code writes each drafted rule back as one plain sentence (no model). The cross-check model, a different model from
the extractor, reads the source pieces and the sentence and answers: does the sentence say the same as the text,
yes or no, and if no, which part differs. A "no" is a flag on the rule.
"""
from __future__ import annotations

import json

from kanini_context.ingest import scope as scope_list
from kanini_context.ingest.v3 import phrases as ph
from kanini_context.ingest.v3 import segment as seg

OP_WORDS = {"lt": "below", "lte": "at or below", "gt": "above", "gte": "at or above", "present": "on file",
            "includes": "includes the diagnosis code", "includes_any": "includes any of the diagnosis codes"}
FACT_WORDS = {"dialysis_status": "dialysis status", "encounter_type": "the encounter", "urgency": "the request's urgency",
              "request_type": "the request", "diagnosis_codes": "the diagnosis codes", "place_of_service": "the place of service"}


def subject_words(s: dict) -> str:
    if "code" in s:
        return f"code {s['code'].split('|')[1]}"
    if "concept" in s:
        return scope_list.CONCEPTS[s["concept"]]["label"]
    return {"vs:all-drugs": "a Part B drug", "vs:all-items": "any request (the rule names no particular item)"}.get(s.get("value_set"), str(s))


def condition_words(c: dict) -> str:
    v = c["value"]
    if c["op"] == "prefix_overlaps":
        return f"{FACT_WORDS.get(c['fact'], c['fact'])} include a code starting with {' or '.join(v)}"
    vals = " or ".join(str(x).replace("_", " ") for x in (v if isinstance(v, list) else [v]))
    neg = "not " if c["op"] in ("not_in", "neq") else ""
    return f"{FACT_WORDS.get(c['fact'], c['fact'])} is {neg}{vals}"


def test_words(rq: dict) -> str:
    name = ph.ELEMENT_NAMES.get(rq["element"], rq["element"])
    t = rq["test"]
    if t["op"] in ("lt", "lte", "gt", "gte"):
        s = f"{name} {OP_WORDS[t['op']]} {t['value']:g}{(' ' + t['unit']) if t.get('unit') else ''}"
    elif t["op"] in ("includes", "includes_any"):
        v = t["value"] if isinstance(t["value"], str) else ", ".join(t["value"])
        s = f"the claim {OP_WORDS[t['op']]} {v}"
    else:
        s = f"{name} {OP_WORDS.get(t['op'], t['op'])}"
    if rq.get("lookback"):
        s += f" within the past {rq['lookback']}"
    if rq.get("when") in ("initial", "continuation"):
        s += f" ({'at initiation' if rq['when'] == 'initial' else 'for continuation'})"
    return s


def sentence(rule: dict) -> str:
    """One deterministic sentence for a rule."""
    subj = subject_words(rule["subject"])
    conds = [condition_words(c) for c in rule.get("conditions") or []]
    when = f" when {' and '.join(conds)}" if conds else ""
    p, k = rule["payload"], rule["rule_kind"]
    if k == "approval_required":
        s = f"For {subj}{when}, prior authorization is {'required' if p.get('required') else 'not required'}"
        if p.get("applies_to") in ("initial", "continuation"):
            s += f" for {p['applies_to']} requests"
        if p.get("submit_via"):
            s += f"; it is submitted through {p['submit_via']}"
        return s + "."
    if k == "exemption":
        return f"For {subj}{when}, prior authorization is not needed (reason: {p.get('reason', '').replace('_', ' ')})."
    if k == "decision_timeframe":
        parts = []
        if "standard_hours" in p:
            parts.append(f"a standard request must be decided within {p['standard_hours']} hours")
        if "expedited_hours" in p:
            parts.append(f"an expedited request must be decided within {p['expedited_hours']} hours")
        clock = {"receipt": " of receiving the request", "complete_request": " of receiving a complete request"}.get(p.get("clock_starts"), "")
        return f"For {subj}{when}, {' and '.join(parts)}{clock}."
    groups: dict = {}
    for rq in rule.get("requirements") or []:
        groups.setdefault(rq["group"], {"logic": rq.get("logic", "all"), "tests": []})["tests"].append(test_words(rq))
    gs = []
    for g in groups.values():
        j = " or " if g["logic"] == "any" else " and "
        gs.append(g["tests"][0] if len(g["tests"]) == 1 else "(" + j.join(g["tests"]) + ")")
    top = " or " if p.get("logic") == "any" else " and "
    crit = top.join(gs) if gs else "no tested criteria"
    head = "is covered" if k == "coverage_criteria" else "needs documentation"
    s = f"{subj[0].upper() + subj[1:]}{when} {head} only when {crit}"
    if p.get("not_modelled"):
        s += f"; also required but not tested: {'; '.join(n.split(':')[0] for n in p['not_modelled'])}"
    return s + "."


SYSTEM = ("You check a rule drafted from a policy document for KANINI Context. You get the document's own words and one "
          "sentence that says what the drafted rule does. Answer only from the document's words. Say whether the "
          "sentence says the same as the words, in every part: who and what it applies to, the conditions, every "
          "number, unit and comparison, the timing, and whether something is required. The sentence records only what "
          "decides an answer; the document may say more (who must notify whom, how, background), and that is not a "
          "difference. If a part the sentence states differs from the words, or the sentence leaves out a condition "
          "or a requirement that would change the answer for some patient or request, answer no and name the part. Answer with one JSON "
          "object: {\"same_meaning\": \"yes\" or \"no\", \"differs\": \"the part that differs, or empty\"}.")


def source_text(doc: seg.Doc, pieces: list[str]) -> str:
    out = []
    for pid in pieces:
        p = doc.units[pid]
        hp = " > ".join(p.get("heading_path") or [])
        out.append(f"[{pid}, page {p['page']}{', under: ' + hp if hp else ''}] {p['text']}")
        for a in p.get("attached") or []:
            if a["kind"] in ("note", "footnote", "cell", "codes"):
                out.append(f"   ({a['kind']}) {a['text'][:600]}")
    return "\n".join(out)


def prompt(doc: seg.Doc, rule: dict, pieces: list[str]) -> list[dict]:
    user = f"## The document's words\n{source_text(doc, pieces)}\n\n## The sentence\n{sentence(rule)}"
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}]


RF = {"type": "json_schema", "json_schema": {"name": "readback", "strict": True, "schema": {
    "type": "object", "additionalProperties": False, "required": ["same_meaning", "differs"],
    "properties": {"same_meaning": {"type": "string", "enum": ["yes", "no"]}, "differs": {"type": "string"}}}}}


def check(doc: seg.Doc, rule: dict, pieces: list[str], call, model) -> dict:
    from kanini_context.ingest.v3.label import parse_json
    msgs = prompt(doc, rule, pieces)
    out = parse_json(call.chat(model, msgs, RF if model.provider == "azure" else None, "readback")) or {}
    same = out.get("same_meaning")
    return {"sentence": sentence(rule), "same_meaning": same if same in ("yes", "no") else None,
            "differs": (out.get("differs") or "").strip()}


def flag(res: dict) -> dict | None:
    if res["same_meaning"] == "yes":
        return None
    if res["same_meaning"] is None:
        return {"layer": "readback", "message": "the read-back check gave no valid answer"}
    return {"layer": "readback", "message": f"read-back: the sentence does not say the same as the text: {res['differs'][:300]}"}


def to_json(x) -> str:
    return json.dumps(x, ensure_ascii=False)
