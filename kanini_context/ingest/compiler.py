"""The compiler (B6): the model drafts into an intermediate format that mirrors how the text is written (schema.py:
decision timeframes with explicit standard and expedited parts, each with its own quote; explicit exceptions with
their quotes; explicit applies_to_codes; tests with operator, value, unit and lookback as written). This module turns
it into the repo's rule format, and merges the computed metadata (metadata.py) into the entry.

Pure code, no model. Also the reverse (decompile), used to build the example bank from approved rules of OTHER
sources (examples.py).
"""
from __future__ import annotations

import re

from kanini_context.curation.checks import MANIFEST

SLUG = {"vs:all-drugs": "part-b-drug", "vs:all-items": "all-items"}


def doc_short(sid: str, authority: dict) -> str:
    c = authority.get("citation") or ""
    if (m := re.search(r"\b([LA]\d{5})\b", c)):
        return m.group(1)
    if (m := re.search(r"CFR (\d+\.\d+)", c)):
        return m.group(1)
    return sid


def subject_slug(subject: dict) -> str:
    if "code" in subject:
        return subject["code"].split("|", 1)[-1]
    if "concept" in subject:
        return subject["concept"]
    return SLUG.get(subject.get("value_set"), str(subject.get("value_set", "rule")).replace("vs:", ""))


def rule_scope(entry: dict) -> dict:
    """The rule's scope, from the entry's bindings and issuer: one program when the bindings name exactly one; the
    payer when the issuer is a payer other than CMS."""
    programs = {b.get("program") for b in entry.get("bindings") or [] if b.get("program")}
    out = {}
    if len(programs) == 1:
        out["program"] = programs.pop()
    issuer = (entry.get("authority") or {}).get("issuer")
    if issuer and issuer != "cms":
        out["payer"] = issuer
    return out


def _requirements(groups: list[dict]) -> list[dict]:
    out = []
    for gi, g in enumerate(groups, 1):
        for t in g.get("tests", []):
            rq = {"group": gi, "logic": g.get("logic", "all"), "element": t["element"], "test": {"op": t["op"]}}
            if t.get("value") is not None:
                rq["test"]["value"] = t["value"]
            if t.get("unit"):
                rq["test"]["unit"] = t["unit"]
            if t.get("lookback"):
                rq["lookback"] = t["lookback"]
            rq["when"] = t.get("when") or "both"
            out.append(rq)
    return out


def compile_rule(ir: dict, entry: dict, sid: str, n: int = 0) -> tuple[dict, list[str]]:
    """One intermediate rule to the repo's format. Returns (rule, notes for the approver)."""
    notes = []
    kind = ir["kind"]
    subject = ir.get("subject") or {}
    # "draft-" marks a drafted key, so it never equals or contains an approved key by naming convention
    key = f"kc:rule/{subject_slug(subject)}/draft-{doc_short(sid, entry.get('authority') or {})}-{n}"
    rule = {"rule_key": key, "rule_kind": kind, "subject": subject}
    sc = rule_scope(entry)
    if ir.get("program") and "program" not in sc and not entry.get("bindings"):
        sc["program"] = ir["program"]   # only when no computed bindings say which programs the document binds
    if ir.get("payer") and "payer" not in sc and ir["payer"] != "cms":
        sc["payer"] = ir["payer"]
    if sc:
        rule["scope"] = sc
    if ir.get("conditions"):
        rule["conditions"] = [{"fact": c["fact"], "op": c["op"], "value": c["value"]} for c in ir["conditions"]]
    quote, page = ir["quote"], ir["page"]
    payload: dict = {}
    if kind == "decision_timeframe":
        tf = ir.get("timeframe") or {}
        std, exp = tf.get("standard"), tf.get("expedited")
        if std:
            payload["standard_hours"] = std["hours"]
        if exp:
            payload["expedited_hours"] = exp["hours"]
        if tf.get("clock_starts"):
            payload["clock_starts"] = tf["clock_starts"]
        only = std if std and not exp else exp if exp and not std else None
        if only and only.get("quote"):   # the rule's quote is the words that state its one deadline
            quote, page = only["quote"], only.get("page") or page
    elif kind == "approval_required":
        ap = ir.get("approval") or {}
        payload["required"] = bool(ap.get("required", True))
        for k in ("applies_to", "submit_via"):
            if ap.get(k):
                payload[k] = ap[k]
    elif kind == "exemption":
        payload = {"exempt": True, "reason": (ir.get("exemption") or {}).get("reason", "emergency_or_urgent")}
    elif kind in ("coverage_criteria", "documentation_requirement"):
        cr = ir.get("criteria") or {"logic": "all", "groups": []}
        payload["logic"] = cr.get("logic", "all")
        if kind == "coverage_criteria":
            payload["indication"] = cr.get("indication") or ""
            nm = list(cr.get("not_modelled") or [])
            nm += [f"{x.get('note') or 'Exception'}: \"{x['quote']}\"" for x in ir.get("exceptions") or []
                   if x.get("handled_as") == "not_modelled"]
            if nm:
                payload["not_modelled"] = nm
            if cr.get("wording_note"):
                payload["wording_note"] = cr["wording_note"]
        elif cr.get("applies_when"):
            payload["applies_when"] = cr["applies_when"]
        reqs = _requirements(cr.get("groups") or [])
        if reqs:
            rule["requirements"] = reqs
    rule["payload"] = payload
    rule["basis"] = ir.get("basis") or "stated"
    if rule["basis"] == "interpreted":
        rule["mapping_confidence"] = ir.get("mapping_confidence") if ir.get("mapping_confidence") is not None else 0.5
        if ir.get("interpretation"):
            rule["interpretation"] = ir["interpretation"]
    if ir.get("not_stated"):
        rule["not_stated"] = ir["not_stated"]
    loc = {"page": page}
    for k in ("section", "item"):
        if ir.get(k):
            loc[k] = ir[k]
    ap = ir.get("approval") or {}
    for k in ("row_statement", "code_cell"):
        if ap.get(k):
            loc[k] = {"page": ap[k]["page"], "quote": ap[k]["quote"]}
    rule["locator"] = loc
    rule["quote"] = quote
    if ir.get("quote_continued"):
        qc = ir["quote_continued"]
        rule["quote_continued"] = {k: v for k, v in qc.items() if v is not None}
    for x in ir.get("exceptions") or []:
        notes.append(f"{key}: exception handled as {x.get('handled_as')}: \"{x['quote'][:120]}\"" +
                     (f" ({x['note']})" if x.get("note") else ""))
    if ir.get("applies_to_codes"):
        notes.append(f"{key}: applies to codes {', '.join(ir['applies_to_codes'])}")
    rule["extracted_by"] = "ingestion_agent"
    return rule, notes


def entry_from_metadata(sid: str, meta: dict, model_meta: dict | None = None) -> tuple[dict, list[dict]]:
    """The entry's authority, edition, bindings and endpoints: computed values first; a value the code could not
    compute is taken from the model's draft and flagged for the approver."""
    model_meta = model_meta or {}
    flags = []
    a = dict(meta.get("authority") or {})
    ma = model_meta.get("authority") or {}
    for k in ("key", "kind", "citation", "title", "issuer"):
        if not a.get(k) and ma.get(k):
            a[k] = ma[k]
            flags.append({"field": f"authority.{k}", "value": ma[k], "from": "model", "note": "not computed: drafted by the model"})
    entry = {"source_id": sid, "authority": a}
    ed = meta.get("edition")
    if not ed or not ed.get("quote"):
        med = model_meta.get("edition") or {}
        if med.get("valid_from") and med.get("quote"):
            ed = {"label": med.get("label") or MANIFEST[sid].get("edition"), "valid_from_basis": med.get("valid_from_basis", "stated"),
                  "valid_from": med["valid_from"], "locator": {"page": med.get("page", 1)}, "quote": med["quote"]}
            flags.append({"field": "edition.valid_from", "value": med["valid_from"], "from": "model",
                          "note": "not computed: drafted by the model"})
    entry["edition"] = ed or {}
    b = meta.get("bindings")
    if not b and model_meta.get("bindings"):
        b = model_meta["bindings"]
        flags.append({"field": "bindings", "value": b, "from": "model", "note": "not computed: drafted by the model"})
    entry["bindings"] = b or []
    if meta.get("endpoints"):
        entry["endpoints"] = meta["endpoints"]
    return entry, flags


def compile_file(sid: str, meta: dict, ir_file: dict) -> tuple[dict, list[str], list[dict]]:
    """A whole intermediate draft of one source to a rule file. Returns (file, notes, flags)."""
    entry, flags = entry_from_metadata(sid, meta, ir_file.get("metadata"))
    notes, rules, seen = [], [], {}
    for ir in ir_file.get("rules") or []:
        base = f"{subject_slug(ir.get('subject') or {})}"
        n = seen.get(base, 0)
        seen[base] = n + 1
        r, nt = compile_rule(ir, entry, sid, n)
        rules.append(r)
        notes += nt
    cl = ir_file.get("codes")
    if cl and cl.get("list"):
        entry["codes"] = [{"code": c["code"], "display": c.get("display") or "", "item_type": "drug"} for c in cl["list"]]
        entry["codes_valid_from"] = (entry.get("edition") or {}).get("valid_from")
        entry["codes_locator"] = {"page": cl["page"], **{k: cl[k] for k in ("section", "item") if cl.get(k)}}
        entry["codes_quote"] = cl["quote"]
        if cl.get("note"):
            entry["codes_note"] = cl["note"]
    entry["rules"] = rules
    nd = ir_file.get("not_drafted") or {}
    if nd.get("codes") or nd.get("rules"):
        entry_nd = {"reason": nd.get("reason") or "outside the scope list (ingest/scope.json)", "codes": sorted(set(nd.get("codes") or []))}
        if nd.get("rules"):
            entry_nd["rules"] = nd["rules"]
        entry["not_drafted"] = entry_nd
    return entry, notes, flags


# --- the reverse, for the example bank (other sources' approved rules only) ----------------------------------------

def decompile_rule(rule: dict) -> dict:
    """An approved rule in the intermediate format, as an example of the format."""
    ir = {"kind": rule["rule_kind"], "page": rule["locator"]["page"], "quote": rule["quote"],
          "section": rule["locator"].get("section"), "item": rule["locator"].get("item"), "subject": rule["subject"]}
    if rule.get("quote_continued"):
        ir["quote_continued"] = {k: rule["quote_continued"][k] for k in ("page", "quote")}
    if rule.get("conditions"):
        ir["conditions"] = [{"fact": c["fact"], "op": c["op"], "value": c["value"]} for c in rule["conditions"]]
    p = rule.get("payload", {})
    if rule["rule_kind"] == "decision_timeframe":
        ir["timeframe"] = {"standard": {"hours": p["standard_hours"], "quote": rule["quote"]} if "standard_hours" in p else None,
                           "expedited": {"hours": p["expedited_hours"], "quote": rule["quote"]} if "expedited_hours" in p else None,
                           "clock_starts": p.get("clock_starts")}
    elif rule["rule_kind"] == "approval_required":
        ir["approval"] = {"required": p["required"], "applies_to": p.get("applies_to"), "submit_via": p.get("submit_via")}
        for k in ("row_statement", "code_cell"):
            if k in rule["locator"]:
                ir["approval"][k] = {"page": rule["locator"][k]["page"], "quote": rule["locator"][k]["quote"]}
    elif rule["rule_kind"] == "exemption":
        ir["exemption"] = {"reason": p["reason"]}
    else:
        groups: dict = {}
        for rq in rule.get("requirements", []):
            g = groups.setdefault(rq["group"], {"logic": rq.get("logic", "all"), "tests": []})
            t = {"element": rq["element"], "op": rq["test"]["op"], "value": rq["test"].get("value"),
                 "unit": rq["test"].get("unit"), "lookback": rq.get("lookback"), "when": rq.get("when", "both"),
                 "as_written": "(the words of the quote for this test)"}
            g["tests"].append(t)
        ir["criteria"] = {"logic": p.get("logic", "all"), "groups": [groups[k] for k in sorted(groups)],
                          "indication": p.get("indication"), "applies_when": p.get("applies_when")}
    ir["basis"] = rule.get("basis", "stated")
    if rule.get("basis") == "interpreted":
        ir["mapping_confidence"] = rule.get("mapping_confidence")
    return ir
