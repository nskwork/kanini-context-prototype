"""Steps 5 and 6 of v4: try to break each rule (checker), and the proof gate (code).

The checker never sees the rule's JSON. Code writes the rule as one plain sentence; the checker gets that sentence,
the cited nodes and their surroundings (heading chain, the other items of their list, the nodes before and after,
footnotes, resolved references). Its only job: give a concrete test patient on whom the document and the rule give
different answers (with the document's answer and the node id and words it relies on), or name a condition,
exception or route the rule left out (node id and words), or say it found none.

The proof gate runs each counterexample patient through the rule with golden.decide. A claim becomes a flag only when
the rule's answer differs from the checker's document-based answer, or when the quoted words exist and are not in the
rule. A claim whose quoted words are not in the named node is discarded and counted.
"""
from __future__ import annotations

import json
import re

from kanini_context.curation.pdftext import normalise
from kanini_context.eval import golden
from kanini_context.ingest.v3.segment import find_words
from kanini_context.ingest.v4 import tree as tr

FACTS = {"hgb_g_dl": "hemoglobin, g/dL", "hct_pct": "hematocrit, %", "egfr": "eGFR, mL/min/1.73 m2",
         "crcl_ml_min": "creatinine clearance, mL/min", "serum_creatinine_mg_dl": "serum creatinine, mg/dL",
         "creatinine_date": "date of the most recent creatinine (YYYY-MM-DD)", "tsat_pct": "transferrin saturation, %",
         "ferritin_ng_ml": "ferritin, ng/mL", "diagnosis_codes": "ICD-10-CM codes (list)",
         "dialysis_status": "none, in_center or home", "encounter_type": "elective, urgent or emergency",
         "urgency": "standard or expedited", "request_type": "initial or continuation", "sex": "female or male"}
ANSWERS = ["met", "not_met", "not_applicable", "required", "not_required", "exempt", "hours"]
OPS = {"lt": "less than", "lte": "at most", "gt": "more than", "gte": "at least", "present": "on file",
       "includes": "includes", "includes_any": "includes any of"}
EL_NAME = {"LOINC|718-7": "hemoglobin", "LOINC|4544-3": "hematocrit", "LOINC|98979-8": "eGFR",
           "LOINC|2164-2": "creatinine clearance", "LOINC|2160-0": "serum creatinine",
           "LOINC|2160-0|date": "a creatinine result", "ICD10CM|D63.1": "diagnosis code", "LOINC|2502-3": "TSAT",
           "LOINC|2276-4": "ferritin", "ICD10CM|ckd-not-on-dialysis": "a CKD-not-on-dialysis diagnosis"}


# --- the rule as one plain sentence (code) ------------------------------------------------------------------------------

def _subject(r: dict) -> str:
    s = r.get("subject") or {}
    if "code" in s:
        return f"code {s['code'].split('|')[1]}"
    if "concept" in s:
        return {"esa-ckd-nd": "an ESA for anemia of CKD in a patient not on dialysis",
                "iv-iron": "IV iron (ferric carboxymaltose)"}.get(s["concept"], s["concept"])
    return {"vs:all-drugs": "any Part B drug request", "vs:all-items": "any item or service"}.get(s.get("value_set"), str(s))


def _cond(c: dict) -> str:
    v = c["value"]
    if c["op"] == "prefix_overlaps":
        return f"{c['fact']} starts with {' or '.join(v)}"
    return f"{c['fact']} is {' or '.join(map(str, v))}" if c["op"] == "in" else f"{c['fact']} is not {' or '.join(map(str, v))}"


def _test(rq: dict) -> str:
    t = rq.get("test") or {}
    el = EL_NAME.get(rq.get("element"), rq.get("element"))
    v = t.get("value")
    v = ", ".join(v) if isinstance(v, list) else v
    s = f"{el} {OPS.get(t.get('op'), t.get('op'))}" + (f" {v}" if v is not None else "") + (f" {t['unit']}" if t.get("unit") else "")
    if rq.get("lookback"):
        s += f" within the past {rq['lookback']}"
    if rq.get("when") in ("initial", "continuation"):
        s += f" (for {'an initial request' if rq['when'] == 'initial' else 'a continuation request'} only)"
    return s


def sentence(r: dict) -> str:
    kind, p = r["rule_kind"], r.get("payload") or {}
    who = _subject(r)
    conds = r.get("conditions") or []
    when = (" when " + " and ".join(_cond(c) for c in conds)) if conds else ""
    if kind == "decision_timeframe":
        parts = []
        if p.get("standard_hours") is not None:
            parts.append(f"for a standard request the plan must decide within {p['standard_hours']} hours")
        if p.get("expedited_hours") is not None:
            parts.append(f"for an expedited request the plan must decide within {p['expedited_hours']} hours")
        return f"For {who}{when}, " + " and ".join(parts) + (f", counted from {p['clock_starts']}" if p.get("clock_starts") else "") + "."
    if kind == "exemption":
        return f"For {who}, prior authorization is not needed{when or ''} (reason: {p.get('reason')})."
    if kind == "approval_required":
        s = f"For {who}{when}, prior authorization is {'required' if p.get('required') else 'not required'}"
        if p.get("applies_to") in ("initial", "continuation"):
            s += f" for {p['applies_to']} requests"
        if p.get("submit_via"):
            s += f"; submit through {p['submit_via']}"
        return s + "."
    groups: dict = {}
    for rq in r.get("requirements") or []:
        groups.setdefault(rq.get("group", 1), {"logic": rq.get("logic", "all"), "tests": []})["tests"].append(_test(rq))
    joined = []
    for g in groups.values():
        joined.append(f" {'or' if g['logic'] == 'any' else 'and'} ".join(g["tests"]) if len(g["tests"]) > 1 else g["tests"][0])
    top = "any one" if p.get("logic") == "any" else "all"
    head = (f"For {who}{when}" + (f" ({p['indication']})" if p.get("indication") else "")
            + (f" (applies when: {p['applies_when']})" if p.get("applies_when") else ""))
    body = (f", the request meets the criteria when {top} of these hold: " + "; ".join(f"({i}) {x}" for i, x in enumerate(joined, 1))) \
        if joined else ", no measurable test is recorded"
    nm = p.get("not_modelled") or []
    tail = (". Also required, but not tested by the rule: " + "; ".join(x[:160] for x in nm)) if nm else ""
    return head + body + tail + "."


# --- the checker's input: cited nodes and their surroundings ------------------------------------------------------------

def surroundings(t: tr.Tree, nids: list[str], limit: int = 14000) -> tuple[str, set[str]]:
    order = [n["id"] for n in t.nodes]
    want: list[str] = []

    def add(x):
        if x and x in t.by_id and x not in want:
            want.append(x)

    for nid in nids:
        if nid not in t.by_id:
            continue
        n = t.by_id[nid]
        i = order.index(nid)
        for j in range(max(0, i - 2), min(len(order), i + 3)):
            if t.by_id[order[j]]["kind"] != "list":
                add(order[j])
        if n.get("list"):
            L = t.by_id[n["list"]]
            add(L.get("lead_in"))
            for it in L["items"]:
                add(it)
        add(n.get("lead_in"))
        for f in n.get("footnotes") or []:
            add(f)
        for r in n.get("refs") or []:
            add(r.get("resolved_to"))
    want.sort(key=order.index)
    lines, size = [], 0
    for x in want:
        n = t.by_id[x]
        hs = " > ".join(n.get("headings") or [])
        line = f"[{x}] {n['kind']}{' (cited)' if x in nids else ''}{' under: ' + hs if hs else ''}\n    {n['text']}"
        for c in n.get("cells_detail") or []:
            line += f"\n    cell {c['id']}: {c['text'][:400]}"
        if size + len(line) > limit:
            break
        lines.append(line)
        size += len(line)
    return "\n".join(lines), set(want)


SYSTEM = (
    "You check one drafted prior authorization or coverage rule against the policy document it came from. Your only "
    "job is to break the rule: find where the rule and the document give different answers. You see the rule as one "
    "plain sentence and the document's nodes it cites, with their surroundings. Work only from the document's words."
)

TASK = (
    "## Rule\n{sentence}\n\n## Document nodes (source: {title})\n{nodes}\n\n"
    "## Task\nGive up to two findings, each one of:\n"
    "- \"counterexample\": a concrete synthetic test patient on whom the document and the rule give different answers. "
    "Give the patient's facts (only these facts; leave others null): {facts}. Defaults for facts you leave null: "
    "{defaults}. Give the document's answer for that patient (one of: met, not_met, not_applicable, required, "
    "not_required, exempt, or a number of hours as \"<N> hours\"), and the node id and the exact words the document's "
    "answer relies on.\n"
    "- \"omission\": a condition, exception, limit or submission route the document states for this rule that the rule "
    "left out, with the node id and the exact words.\n"
    "If you find neither, give one finding of kind \"none\". Copy words exactly from the named node; a finding whose "
    "words are not in that node is discarded. Extra detail the rule does not need (who must notify whom, background) "
    "is not a finding.\n\n"
    "Answer with JSON: {{\"findings\": [{{\"kind\": \"counterexample|omission|none\", \"patient\": {{...}}, "
    "\"document_answer\": \"...\", \"node\": \"...\", \"words\": \"...\", \"why\": \"one short sentence\"}}]}}"
)


def schema() -> dict:
    fact_props = {}
    for f in FACTS:
        if f == "diagnosis_codes":
            fact_props[f] = {"type": ["array", "null"], "items": {"type": "string"}}
        elif f in ("hgb_g_dl", "hct_pct", "egfr", "crcl_ml_min", "serum_creatinine_mg_dl", "tsat_pct", "ferritin_ng_ml"):
            fact_props[f] = {"type": ["number", "null"]}
        else:
            fact_props[f] = {"type": ["string", "null"]}
    finding = {"type": "object", "additionalProperties": False,
               "required": ["kind", "patient", "document_answer", "node", "words", "why"],
               "properties": {"kind": {"type": "string", "enum": ["counterexample", "omission", "none"]},
                              "patient": {"type": ["object", "null"], "additionalProperties": False,
                                          "required": list(fact_props), "properties": fact_props},
                              "document_answer": {"type": ["string", "null"]}, "node": {"type": ["string", "null"]},
                              "words": {"type": ["string", "null"]}, "why": {"type": "string"}}}
    return {"type": "json_schema", "json_schema": {"name": "findings", "strict": True, "schema": {
        "type": "object", "additionalProperties": False, "required": ["findings"],
        "properties": {"findings": {"type": "array", "items": finding}}}}}


def messages(t: tr.Tree, rule: dict, nids: list[str]) -> tuple[list[dict], set[str]]:
    nodes, shown = surroundings(t, nids)
    defaults = json.dumps({k: v for k, v in golden.BASE_FACTS.items()})
    task = TASK.format(sentence=sentence(rule), title=t.title, nodes=nodes,
                       facts=", ".join(f"{k} ({v})" for k, v in FACTS.items()), defaults=defaults)
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": task}], shown


def ask(t: tr.Tree, rule: dict, nids: list[str], call, model) -> dict:
    from kanini_context.ingest.v4.client import parse_json
    msgs, shown = messages(t, rule, nids)
    raw = call.chat(model, msgs, schema() if model.id.startswith("openai/") else None, "break")
    try:
        ans = parse_json(raw)
    except Exception as ex:
        return {"findings": [], "error": f"unreadable answer: {ex}", "shown": sorted(shown), "sentence": sentence(rule)}
    return {"findings": [f for f in ans.get("findings") or [] if isinstance(f, dict)], "shown": sorted(shown),
            "sentence": sentence(rule)}


# --- the proof gate (code) ------------------------------------------------------------------------------------------------

def _norm_answer(a) -> str | None:
    if a is None:
        return None
    s = str(a).strip().lower().replace(" ", "_")
    m = re.match(r"^(\d+(?:\.\d+)?)_?hours?$", s)
    if m:
        return f"{int(float(m.group(1)))} hours"
    s = {"not met": "not_met", "notmet": "not_met", "covered": "met", "not_covered": "not_met",
         "pa_required": "required", "not_needed": "not_required"}.get(s.replace("_", " "), s)
    return s


def rule_words(rule: dict, rec: dict) -> str:
    parts = [rule.get("quote") or "", (rule.get("quote_continued") or {}).get("quote") or "",
             json.dumps(rule.get("payload") or {}), json.dumps(rule.get("conditions") or [])]
    parts += [s.get("text", "") for s in rec.get("used") or []]
    return normalise(" ".join(parts)).lower()


def gate(t: tr.Tree, rule: dict, rec: dict, answer: dict) -> dict:
    """The proven flags of one checker answer, and the claims discarded (with why)."""
    flags, discarded, kept = [], [], []
    shown = set(answer.get("shown") or [])
    for f in answer.get("findings") or []:
        kind = f.get("kind")
        if kind == "none":
            continue
        nid, words = f.get("node"), normalise(f.get("words") or "")
        n = t.by_id.get(nid or "")
        if not n or not words or not find_words(n["text"], words):
            discarded.append({**f, "discarded": "the quoted words are not in the named node"})
            continue
        if kind == "counterexample":
            pat = {k: v for k, v in (f.get("patient") or {}).items() if v is not None and k in FACTS}
            facts = {**golden.BASE_FACTS, **pat}
            doc_ans = _norm_answer(f.get("document_answer"))
            try:
                got = golden.decide(rule, facts)
            except Exception as ex:
                discarded.append({**f, "discarded": f"the patient could not be run through the rule ({ex!r})"})
                continue
            got_n = _norm_answer(got)
            if doc_ans is None or doc_ans not in set(ANSWERS) | {got_n} and not doc_ans.endswith("hours"):
                discarded.append({**f, "discarded": f"the document's answer {f.get('document_answer')!r} is not one of the answers"})
                continue
            if got_n == doc_ans or got_n == "needs_facts":
                discarded.append({**f, "discarded": f"not proven: the rule also answers {got} for this patient"})
                continue
            kept.append(f)
            flags.append({"layer": "checker", "proof": "counterexample",
                          "message": f"proven counterexample: for the patient {json.dumps(pat)}, the rule answers {got} but "
                                     f"the document answers {f.get('document_answer')} ({nid}: \"{words[:160]}\"). {f.get('why', '')[:200]}"})
        elif kind == "omission":
            if words.lower() in rule_words(rule, rec):
                discarded.append({**f, "discarded": "not proven: the quoted words are in the rule"})
                continue
            kept.append(f)
            flags.append({"layer": "checker", "proof": "omission",
                          "message": f"left out: {nid}: \"{words[:200]}\" is not in the rule. {f.get('why', '')[:200]}"})
        else:
            discarded.append({**f, "discarded": f"unknown finding kind {kind!r}"})
    return {"flags": flags, "kept": kept, "discarded": discarded}
