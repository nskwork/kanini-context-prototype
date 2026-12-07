"""Part E, cross-check 2: the patient quiz.

Code makes synthetic patients around each drafted rule's thresholds and qualifiers (eval/golden.py patients), and
works out the rule's answer for each with the evaluator's Python copy (golden.decide). The cross-check model reads
only the source pieces and answers the same question for each patient. Any patient on which the two answers differ
is a flag on the rule. Synthetic data only.
"""
from __future__ import annotations

import datetime as dt
import json

from kanini_context.eval import golden
from kanini_context.ingest.v3 import readback
from kanini_context.ingest.v3 import segment as seg

MAX_PATIENTS = 12
FACT_NAMES = {"request_type": "Request type", "dialysis_status": "Dialysis", "encounter_type": "Encounter",
              "urgency": "Urgency of the request", "diagnosis_codes": "Diagnosis codes on the claim",
              "place_of_service": "Place of service", "hgb_g_dl": "Hemoglobin (g/dL)", "hct_pct": "Hematocrit (%)",
              "egfr": "eGFR (mL/min/1.73 m2)", "crcl_ml_min": "Creatinine clearance (mL/min)",
              "serum_creatinine_mg_dl": "Serum creatinine (mg/dL)", "creatinine_date": "Date of the latest creatinine result"}
ANSWERS = {
    "coverage_criteria": ["meets", "does_not_meet", "not_applicable", "cannot_tell"],
    "documentation_requirement": ["meets", "does_not_meet", "not_applicable", "cannot_tell"],
    "approval_required": ["required", "not_required", "not_applicable"],
    "exemption": ["exempt", "not_applicable"],
    "decision_timeframe": ["24", "72", "other", "not_stated", "not_applicable"],
}
QUESTION = {
    "coverage_criteria": "Does this patient meet the coverage criteria the text states for {subject}? 'not_applicable' "
                         "when the text's criteria are not for this patient (for example another dialysis status); "
                         "'cannot_tell' when a fact the criteria need is not known.",
    "documentation_requirement": "Does this patient meet the documentation requirement the text states for {subject}? "
                                 "'not_applicable' when the requirement is not for this patient; 'cannot_tell' when a "
                                 "needed fact is not known.",
    "approval_required": "Does the text require prior authorization for {subject} for this request? 'not_applicable' "
                         "when the text's statement does not cover this patient or request.",
    "exemption": "Does the text exempt this request from prior authorization? 'not_applicable' when it does not.",
    "decision_timeframe": "Within how many hours must the plan decide this request for {subject}, by the text? Answer "
                          "the number if it is 24 or 72, 'other' for another number, 'not_stated' if the text gives no "
                          "deadline for this kind of request, 'not_applicable' if the text is not about this request.",
}


def expected(rule: dict, facts: dict) -> str:
    d = golden.decide(rule, facts)
    k = rule["rule_kind"]
    if d == "not_applicable":
        return "not_applicable"
    if d == "needs_facts":
        return "cannot_tell" if k in ("coverage_criteria", "documentation_requirement") else "not_applicable"
    if k in ("coverage_criteria", "documentation_requirement"):
        return {"met": "meets", "not_met": "does_not_meet", "unknown": "cannot_tell"}.get(d, "cannot_tell")
    if k == "decision_timeframe":
        h = d.split()[0]
        return "not_stated" if h == "None" else h if h in ("24", "72") else "other"
    if k == "exemption":
        return "exempt"
    return d


def pick(ps: list[dict], n: int = MAX_PATIENTS) -> list[dict]:
    if len(ps) <= n:
        return ps
    step = (len(ps) - 1) / (n - 1)
    return [ps[round(i * step)] for i in range(n)]


def describe(facts: dict, as_of: dt.date = golden.AS_OF) -> str:
    out = [f"Date of service: {as_of.isoformat()}"]
    for k, name in FACT_NAMES.items():
        if k in facts:
            v = facts[k]
            out.append(f"{name}: {', '.join(v) if isinstance(v, list) else str(v).replace('_', ' ')}")
        elif k in ("hgb_g_dl", "hct_pct", "egfr", "creatinine_date", "diagnosis_codes"):
            out.append(f"{name}: not known")
    return "; ".join(out)


def patients_for(rule: dict) -> list[dict]:
    ps = golden.patients([rule])
    if rule["rule_kind"] == "decision_timeframe":   # the other speed is another rule's question
        p = rule["payload"]
        speeds = ({"standard"} if "standard_hours" in p else set()) | ({"expedited"} if "expedited_hours" in p else set())
        ps = [x for x in ps if x.get("urgency") in speeds]
    return pick(ps)


SYSTEM = ("You answer questions about synthetic patients for KANINI Context, using only a policy document's words. "
          "Read the words, then answer the question for each patient from the words alone, not from what you know "
          "elsewhere. Answer with one JSON object: {\"answers\": [{\"patient\": <number>, \"answer\": \"<one of the "
          "allowed answers>\"}]}, one per patient.")


def prompt(doc: seg.Doc, rule: dict, pieces: list[str], ps: list[dict]) -> list[dict]:
    k = rule["rule_kind"]
    q = QUESTION[k].format(subject=readback.subject_words(rule["subject"]))
    lines = "\n".join(f"{i}. {describe(p)}" for i, p in enumerate(ps, 1))
    user = (f"## The document's words\n{readback.source_text(doc, pieces)}\n\n## Question\n{q}\nAllowed answers: "
            f"{', '.join(ANSWERS[k])}\n\n## Patients\n{lines}")
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}]


def rf(kind: str) -> dict:
    return {"type": "json_schema", "json_schema": {"name": "quiz", "strict": True, "schema": {
        "type": "object", "additionalProperties": False, "required": ["answers"],
        "properties": {"answers": {"type": "array", "items": {
            "type": "object", "additionalProperties": False, "required": ["patient", "answer"],
            "properties": {"patient": {"type": "integer"}, "answer": {"type": "string", "enum": ANSWERS[kind]}}}}}}}}


def check(doc: seg.Doc, rule: dict, pieces: list[str], call, model) -> dict:
    from kanini_context.ingest.v3.label import parse_json
    ps = patients_for(rule)
    if not ps:
        return {"patients": 0, "disagree": []}
    out = parse_json(call.chat(model, prompt(doc, rule, pieces, ps), rf(rule["rule_kind"]) if model.provider == "azure" else None,
                               "quiz")) or {}
    got = {a.get("patient"): a.get("answer") for a in out.get("answers") or [] if isinstance(a, dict)}
    rows, dis = [], []
    for i, p in enumerate(ps, 1):
        e, c = expected(rule, p), got.get(i)
        rows.append({"patient": i, "facts": p, "rule_answer": e, "checker_answer": c})
        if c != e:
            dis.append(rows[-1])
    return {"patients": len(ps), "rows": rows, "disagree": dis}


def flag(res: dict) -> dict | None:
    if not res.get("disagree"):
        return None
    d = res["disagree"][0]
    return {"layer": "quiz", "message": f"quiz: {len(res['disagree'])} of {res['patients']} synthetic patients answered "
                                        f"differently; for example patient {d['patient']} ({describe(d['facts'])[:200]}): "
                                        f"the rule says {d['rule_answer']}, the text read alone says {d['checker_answer']}"}


def to_json(x) -> str:
    return json.dumps(x, ensure_ascii=False)
