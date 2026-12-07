"""Part D: fixed templates, filled by pointing at words; code turns the words into values.

Code groups the in-scope candidate pieces into rules (one coverage or documentation rule per kind and concept; one
approval, exemption or timeframe rule per chain of pieces joined by `continues`; one program per chain on the CMS
screen). For each group the model fills the template of the rule's kind. Every slot is a span: the id of a piece (or
of something attached to it) and the exact words, or null when the text does not say it. The model never types an
operator, a number, a unit or a code. Code finds each span's offsets, converts it with the phrase dictionary
(phrases.py), and compiles the rule with the existing compiler. A span that is not in the text, or that the dictionary
cannot convert, and a qualifier that no slot accounts for, become flags on the rule.
"""
from __future__ import annotations

import json
import re

from kanini_context.curation.checks import ELEMENT_UNITS, HCPCS, MANIFEST, unit_key
from kanini_context.curation.pdftext import normalise, pages
from kanini_context.ingest import compiler, metadata
from kanini_context.ingest import scope as scope_list
from kanini_context.ingest.v3 import label as lab
from kanini_context.ingest.v3 import phrases as ph
from kanini_context.ingest.v3 import segment as seg

CONCEPT_OF_CODE = {c: k for k, v in scope_list.CONCEPTS.items() for c in v["codes"]}
MAPPING_CONFIDENCE = 0.5   # an interpreted reading from the phrase dictionary; the approver confirms it


# --- groups -----------------------------------------------------------------------------------------------------------

def _root(pid: str, labels: dict, doc: seg.Doc) -> tuple[str, list[str]]:
    """Follow `continues` back to the first piece of the chain. Returns (root, the non-candidate pieces on the way:
    headings and lead-ins that give context)."""
    seen, ctx, cur = set(), [], pid
    while True:
        nxt = (labels.get(cur) or {}).get("continues") or doc.units.get(cur, {}).get("structural_continues")
        if not nxt or nxt in seen or nxt not in doc.units:
            return cur, ctx
        seen.add(cur)
        if not lab.in_scope(labels.get(nxt) or {}):
            ctx.append(nxt)
            return cur, ctx
        cur = nxt


def _heading_piece(doc: seg.Doc, pid: str) -> list[str]:
    """The heading piece a piece sits under (the last heading before it whose text is its nearest heading)."""
    p = doc.units[pid]
    hp = p.get("heading_path") or []
    if not hp:
        return []
    i = doc.pieces.index(p)
    for q in reversed(doc.pieces[:i]):
        if q["kind"] in ("heading", "paragraph") and q["text"].strip() == hp[-1].strip():
            return [q["id"]]
    return []


def kind_of(sid: str, label: dict) -> str:
    if lab.is_program_doc(sid) and lab.CMS_PROGRAM_ITEM in label["about"]:
        return "pa_program"
    return label["type"]


def groups(doc: seg.Doc, labels: dict) -> list[dict]:
    """The rule groups of a document: {id, kind, about, pieces, context}."""
    cands = lab.candidates(doc, labels)
    out: dict[tuple, dict] = {}
    for pid in cands:
        L = labels[pid]
        kind = kind_of(doc.sid, L)
        root, ctx = _root(pid, labels, doc)
        about = [a for a in L["about"] if a != "none" and a != lab.CMS_PROGRAM_ITEM] or \
            ([lab.CMS_PROGRAM_ITEM] if kind == "pa_program" else [])
        if kind in ("coverage_criteria", "documentation_requirement"):
            concepts = sorted({CONCEPT_OF_CODE.get(a, a) for a in about if a in scope_list.CONCEPTS or a in CONCEPT_OF_CODE}) \
                or sorted(about)
            keys = [(kind, c) for c in concepts]
        else:
            keys = [(kind, root)]
        for k in keys:
            g = out.setdefault(k, {"kind": kind, "about": set(), "pieces": [], "context": []})
            if kind in ("coverage_criteria", "documentation_requirement"):
                g["about"].add(k[1])
            else:
                g["about"].update(about)
            if pid not in g["pieces"]:
                g["pieces"].append(pid)
            for c in ctx + seg.heading_piece(doc, pid):
                if c not in g["context"] and c not in g["pieces"]:
                    g["context"].append(c)
    res = []
    for i, g in enumerate(sorted(out.values(), key=lambda g: g["pieces"][0]), 1):
        g["pieces"].sort()
        g["context"] = sorted(c for c in g["context"] if c not in g["pieces"])
        res.append({"id": f"g{i}", "kind": g["kind"], "about": sorted(g["about"]), "pieces": g["pieces"],
                    "context": g["context"]})
    return res


# --- templates ----------------------------------------------------------------------------------------------------------

SPAN = {"anyOf": [{"type": "null"},
                  {"type": "object", "additionalProperties": False, "required": ["piece", "words"],
                   "properties": {"piece": {"type": "string"}, "words": {"type": "string"}}}]}
SPANS = {"type": "array", "items": SPAN["anyOf"][1]}
NOTE = {"type": "object", "additionalProperties": False, "required": ["words", "what"],
        "properties": {"words": SPAN["anyOf"][1], "what": {"type": "string"}}}
TEST = {"type": "object", "additionalProperties": False,
        "required": ["element", "comparator", "value", "unit", "lookback", "when"],
        "properties": {k: SPAN for k in ("element", "comparator", "value", "unit", "lookback", "when")}}
CRITERIA = {"logic": SPAN, "groups": {"type": "array", "items": {
    "type": "object", "additionalProperties": False, "required": ["logic", "tests"],
    "properties": {"logic": SPAN, "tests": {"type": "array", "items": TEST}}}}}
COMMON = {"subject_words": SPANS, "conditions": SPANS, "not_modelled": {"type": "array", "items": NOTE}}

TEMPLATES = {
    "coverage_criteria": {"indication": SPAN, **CRITERIA},
    "documentation_requirement": {"applies_when": SPAN, **CRITERIA},
    "approval_required": {"required": SPAN, "applies_to": SPAN, "submit_via": SPAN, "codes": SPANS},
    "exemption": {"reason": SPAN},
    "decision_timeframe": {"amount": SPAN, "time_unit": SPAN, "speed": SPAN, "clock_starts": SPAN},
    "pa_program": {"name": SPAN, "places": SPAN, "start": SPAN, "end": SPAN, "covers": SPAN},
}
SLOT_MEANING = {
    "subject_words": "the words that name what the rule is about (the drug, code, class of items or program)",
    "conditions": "words that limit which patients or requests the rule applies to (dialysis, diagnosis, emergency, expedited, initial or continuation request)",
    "not_modelled": "words of a requirement or limit that is none of the other slots (for example a test of something "
                    "not in the list of registered data), each with a short plain note of what it is",
    "indication": "the words that name the indication the criteria are for",
    "logic": "the words that join the groups or the tests ('or', 'and', 'any of', 'all of'); null when the text lists them without a joining word",
    "groups": "the tests, in groups: tests joined by 'or' go in one group; separate criteria go in separate groups",
    "element": "the words that name what is tested (the lab value, the diagnosis code, the documented trial)",
    "comparator": "the words that compare ('less than', '<', 'at least', 'or more')",
    "value": "the number or the codes the test compares with, as written",
    "unit": "the unit as written (g/dL, %, mL/min)",
    "lookback": "the time window as written ('within the past month')",
    "when": "words that say the test applies at initiation or to continuation; null when the text does not say",
    "applies_when": "the words that say when the documentation is needed",
    "required": "the words that say prior authorization is, or is not, required",
    "applies_to": "words that limit the approval to initial requests or to continuation; null when not stated",
    "submit_via": "the words that name how or where the request is submitted",
    "codes": "the words (usually a code cell or code block) that list the rule's code",
    "reason": "the words that say why prior authorization is not needed (emergency, urgent care)",
    "amount": "the number of the deadline, as written ('72', 'no later than 24')",
    "time_unit": "the unit of the deadline ('hours', 'calendar days')",
    "speed": "the words that say whether this is the standard or the expedited (fast) deadline",
    "clock_starts": "the words that say when the clock starts ('after receiving the request')",
    "name": "the program's name",
    "places": "the words that say where the program runs (states, 'nationwide')",
    "start": "the words that give the date the program started or starts",
    "end": "the words that give the date the program ends or ended; null when none",
    "covers": "the words that say which items or services the program covers",
}


def template_schema(kind: str) -> dict:
    slots = {**TEMPLATES[kind], **COMMON}
    return {"type": "object", "additionalProperties": False, "required": ["group", *slots],
            "properties": {"group": {"type": "string"}, **slots}}


def fill_schema(kinds: list[str]) -> dict:
    return {"type": "object", "additionalProperties": False, "required": ["rules"],
            "properties": {"rules": {"type": "array", "items": {"anyOf": [template_schema(k) for k in sorted(set(kinds))]}}}}


def blank(kind: str) -> dict:
    """An empty template, as the model sees it."""
    def b(s):
        if s is SPAN:
            return None
        if s is SPANS or s.get("type") == "array":
            if s.get("items") is NOTE:
                return [{"words": {"piece": "...", "words": "..."}, "what": "..."}]
            if s.get("items", {}).get("type") == "object" and "tests" in s["items"].get("properties", {}):
                return [{"logic": None, "tests": [{k: None for k in TEST["properties"]}]}]
            return [{"piece": "...", "words": "..."}]
        return None
    return {k: b(v) for k, v in {**TEMPLATES[kind], **COMMON}.items()}


def registered_data() -> str:
    names = ph.ELEMENT_NAMES
    return "; ".join(f"{n}" + (f" ({ELEMENT_UNITS[e]})" if ELEMENT_UNITS.get(e) else "") for e, n in names.items())


SYSTEM = (
    "You fill fixed templates for KANINI Context, a prior authorization and coverage service. Each group below is a "
    "set of numbered pieces of one policy document that code picked out as one rule. For each group, fill the "
    "template of its kind by pointing at words.\n\n"
    "Every slot is either a span, {\"piece\": \"<id of a piece or of something attached to it>\", \"words\": \"<words "
    "copied exactly, character for character, from that piece>\"}, or null when the text does not say it. Never "
    "write a value of your own: no operators, numbers, units, codes, dates or summaries. Code turns your words into "
    "values. Copy the shortest words that carry the meaning. A slot whose words are not in the named piece is "
    "rejected. This holds for every slot, the element of a test too: point at the document's words for it, never "
    "write a name from the list of registered data (that list only tells you what can be tested).\n\n"
    "conditions are only facts about the patient or the request (dialysis, a diagnosis, emergency or urgent care, "
    "initial or continuation). Words that name what the rule is about (a drug, 'requests for a Part B drug', a "
    "program) go in subject_words.\n\n"
    "Every qualifier listed for a piece must end up in a slot: a condition, a test's 'when' or 'lookback', the "
    "subject words, the reason, or a not_modelled note. A requirement that is not one of the registered data goes to "
    "not_modelled, with its words. Text of another document (marked 'from') may be used only in not_modelled.\n\n"
    "Answer with one JSON object: {\"rules\": [ ... one filled template per group, with \"group\" set to its id ... ]}."
)


def _group_text(doc: seg.Doc, g: dict, labels: dict) -> str:
    lines, last = [], None
    for pid in g["context"]:
        lines.append("  (context) " + lab.piece_line(doc.units[pid], last).strip())
        last = doc.units[pid].get("heading_path")
    for pid in g["pieces"]:
        p = doc.units[pid]
        lines.append(lab.piece_line(p, last))
        last = p.get("heading_path")
        q = [x["text"] for x in labels[pid].get("qualifiers") or []]
        if q:
            lines.append(f"    qualifiers: {json.dumps(q, ensure_ascii=False)}")
        for a in p.get("attached") or []:
            if a["kind"] == "ref":
                lines.append(f"    + ref {a['id']} ({a['ref']}): {a.get('context', a['text'])[:1200]}")
        for r in p.get("refs") or []:
            if r.get("resolved_to_document") and r.get("context"):
                lines.append(f"    + from {r['resolved_to_document']} (pieces {', '.join(r.get('pieces', [])[:8])}; "
                             f"spans as \"{r['resolved_to_document']}:<piece id>\"): {r['context'][:1500]}")
    return "\n".join(lines)


def prompt(doc: seg.Doc, gs: list[dict], labels: dict) -> list[dict]:
    m = MANIFEST[doc.sid]
    kinds = sorted({g["kind"] for g in gs})
    tmpl = "\n".join(f"- {k}: {json.dumps(blank(k), ensure_ascii=False)}" for k in kinds)
    slots = sorted({s for k in kinds for s in {**TEMPLATES[k], **COMMON}})
    meaning = "\n".join(f"- {s}: {SLOT_MEANING[s]}" for s in slots)
    body = "\n\n".join(f"### Group {g['id']}: kind {g['kind']}, about {', '.join(g['about'])}\n{_group_text(doc, g, labels)}"
                       for g in gs)
    user = (f"Document: {doc.sid} ({m['title']}; {m['publisher']}).\n\n## Templates\n{tmpl}\n\n## Slots\n{meaning}\n\n"
            f"## Registered data (tests can only be about these)\n{registered_data()}\n\n## Groups\n{body}")
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}]


def fill_batches(gs: list[dict], doc: seg.Doc, max_chars: int = 12000) -> list[list[dict]]:
    out, cur, n = [], [], 0
    for g in gs:
        size = sum(len(doc.units[p]["text"]) for p in g["pieces"] + g["context"]) + 400
        if cur and (len(cur) >= 6 or n + size > max_chars):
            out.append(cur)
            cur, n = [], 0
        cur.append(g)
        n += size
    if cur:
        out.append(cur)
    return out


# --- spans ------------------------------------------------------------------------------------------------------------

class Flags(list):
    def add(self, layer: str, message: str):
        self.append({"layer": layer, "message": message})


def allowed_units(doc: seg.Doc, g: dict) -> dict[str, dict]:
    """The units a group's spans may point into: its pieces, their attachments, the context pieces, the pieces their
    references resolve to, and (for notes only) pieces of other documents named as 'doc:piece'."""
    out = {}
    for pid in g["pieces"] + g["context"]:
        p = doc.units[pid]
        out[pid] = p
        for a in p.get("attached") or []:
            out[a["id"]] = a
            for t in a.get("pieces") or []:
                if t in doc.units:
                    out[t] = doc.units[t]
        for r in p.get("refs") or []:
            for t in r.get("resolved_to") or []:
                if t in doc.units:
                    out[t] = doc.units[t]
            other = r.get("resolved_to_document")
            if other:
                od = seg._base(other)
                for t in r.get("pieces") or []:
                    if t in od.units:
                        out[f"{other}:{t}"] = {**od.units[t], "_other": other}
    return out


def locate(units: dict, span: dict | None, flags: Flags, slot: str, notes_only_ok: bool = False) -> dict | None:
    """A span's exact place: {unit, start, end, text, page, locator}; None (and a flag) when it is not there."""
    if not span:
        return None
    if not isinstance(span, dict) or not isinstance(span.get("words"), str):
        flags.add("span", f"{slot}: not a span; the model wrote {str(span)[:80]!r} instead of pointing at words in a piece")
        return None
    uid, words = span.get("piece"), normalise(span.get("words") or "").strip()
    u = units.get(uid)
    if u is None:
        flags.add("span", f"{slot}: piece {uid!r} is not one of the group's pieces")
        return None
    if u.get("_other") and not notes_only_ok:
        flags.add("span", f"{slot}: words from another document ({uid}) may only be a not_modelled note")
        return None
    t = u["text"]
    at = seg.find_words(t, words)
    if not at:
        flags.add("span", f"{slot}: the words {words[:80]!r} are not in {uid}")
        return None
    i, j = at
    return {"unit": uid, "start": i, "end": j, "text": t[i:j], "page": u.get("page") or u["locator"]["page"],
            "locator": u.get("locator"), "other": u.get("_other")}


def _conv(fn, flags: Flags, slot: str, *a, **kw):
    try:
        return fn(*a, **kw)
    except ph.NoConversion as ex:
        flags.add("phrase", f"{slot}: cannot convert ({ex})")
        return None


# --- conversion per kind ----------------------------------------------------------------------------------------------

def _tests(t: dict, units: dict, flags: Flags, gi: int, ti: int) -> tuple[dict | None, list[dict]]:
    slot = f"group {gi} test {ti}"
    sp = {k: locate(units, t.get(k), flags, f"{slot} {k}") for k in TEST["properties"]}
    used = [s for s in sp.values() if s]
    if not sp["element"]:
        flags.add("fill", f"{slot}: no words name what is tested")
        return None, used
    val_text = sp["value"]["text"] if sp["value"] else None
    has_num = bool(val_text and ph.NUMBER.search(val_text) and not ph.icd_codes(val_text))
    el = _conv(ph.element, flags, f"{slot} element", sp["element"]["text"], val_text, bool(sp["lookback"]), has_num)
    if not el:
        return None, used
    out = {"element": el}
    codes = ph.icd_codes(val_text) if val_text else []
    if codes:
        out.update(op="includes", value=codes[0]) if len(codes) == 1 else out.update(op="includes_any", value=codes)
    elif has_num:
        words = " ".join(s["text"] for s in (sp["comparator"], sp["value"]) if s)
        op = _conv(ph.comparator, flags, f"{slot} comparator", words)
        n = _conv(ph.number, flags, f"{slot} value", val_text)
        if op is None or n is None:
            return None, used
        out.update(op=op, value=n)
        u_text = (sp["unit"] or sp["value"])["text"]
        u = _conv(ph.unit, flags, f"{slot} unit", u_text)
        reg = ELEMENT_UNITS.get(el)
        if u and reg and unit_key(u) != unit_key(reg):
            flags.add("phrase", f"{slot}: unit {u} is not the registered unit {reg} of {el}; no conversion is made")
            return None, used
        if u:
            out["unit"] = reg or u
    else:
        out["op"] = "present"
    if sp["lookback"]:
        lb = _conv(ph.lookback, flags, f"{slot} lookback", sp["lookback"]["text"])
        if lb is None:
            return None, used
        out["lookback"] = lb
    w = _conv(ph.when, flags, f"{slot} when", sp["when"]["text"]) if sp["when"] else "both"
    out["when"] = w or "both"
    return out, used


def _criteria(f: dict, units: dict, flags: Flags) -> tuple[dict, list[dict]]:
    used, groups = [], []
    lg = locate(units, f.get("logic"), flags, "logic")
    used += [lg] if lg else []
    top = _conv(ph.logic, flags, "logic", lg["text"]) if lg else "all"
    for gi, g in enumerate(f.get("groups") or [], 1):
        gl = locate(units, g.get("logic"), flags, f"group {gi} logic")
        used += [gl] if gl else []
        tests = []
        for ti, t in enumerate(g.get("tests") or [], 1):
            x, u = _tests(t, units, flags, gi, ti)
            used += u
            if x:
                tests.append(x)
        if tests:
            logic = _conv(ph.logic, flags, f"group {gi} logic", gl["text"]) if gl else ("all" if len(tests) == 1 else None)
            if logic is None and not gl:
                flags.add("fill", f"group {gi}: {len(tests)} tests in one group with no joining word")
                logic = "all"
            groups.append({"logic": logic or "all", "tests": tests})
    return {"logic": top or "all", "groups": groups}, used


def convert(doc: seg.Doc, g: dict, f: dict, labels: dict) -> tuple[dict | None, Flags, dict]:
    """One filled template to the compiler's intermediate format. Returns (ir or None, flags, the spans used)."""
    flags = Flags()
    units = allowed_units(doc, g)
    kind = g["kind"]
    used: list[dict] = []
    ir: dict = {"kind": kind}
    subj = [s for s in (locate(units, x, flags, "subject_words") for x in f.get("subject_words") or []) if s]
    used += subj
    conds, interp = [], []
    for x in f.get("conditions") or []:
        s = locate(units, x, flags, "condition")
        if not s:
            continue
        used.append(s)
        if kind == "decision_timeframe" and ph.speed(s["text"]):
            continue   # standard or expedited is the deadline's own part (standard_hours, expedited_hours)
        r = _conv(ph.condition, flags, "condition", s["text"])
        if r:
            c, basis = r
            if c not in conds:
                conds.append(c)
            if basis == "interpreted":
                interp.append(f"{s['text']!r} read as {c['fact']} {c['op']} {c['value']}")
    notes = []
    for n in f.get("not_modelled") or []:
        s = locate(units, n.get("words"), flags, "not_modelled", notes_only_ok=True)
        if s:
            used.append(s)
            notes.append({"what": (n.get("what") or "").strip()[:200], "span": s})
    payload_spans: dict = {}
    if kind in ("coverage_criteria", "documentation_requirement"):
        cr, u = _criteria(f, units, flags)
        used += u
        ind = locate(units, f.get("indication") or f.get("applies_when"), flags, "indication")
        if ind:
            used.append(ind)
            cr["indication" if kind == "coverage_criteria" else "applies_when"] = ind["text"]
        cr["not_modelled"] = [f"{n['what'] or 'Not modelled'}: \"{n['span']['text']}\"" for n in notes] if kind == "coverage_criteria" else []
        if not cr["groups"] and not notes:
            flags.add("fill", "no test and no not_modelled note: the criteria are empty")
        ir["criteria"] = cr
    elif kind == "approval_required":
        rq = locate(units, f.get("required"), flags, "required")
        if not rq:
            flags.add("fill", "no words say whether prior authorization is required")
            return None, flags, {}
        used.append(rq)
        req = _conv(ph.required, flags, "required", rq["text"])
        if req is None:
            return None, flags, {}
        ap = {"required": req}
        at = locate(units, f.get("applies_to"), flags, "applies_to")
        if at:
            used.append(at)
            w = _conv(ph.when, flags, "applies_to", at["text"])
            if w:
                ap["applies_to"] = w
        sv = locate(units, f.get("submit_via"), flags, "submit_via")
        if sv:
            used.append(sv)
            ap["submit_via"] = sv["text"]
        cs = [s for s in (locate(units, x, flags, "codes") for x in f.get("codes") or []) if s]
        used += cs
        payload_spans.update(required=rq, codes=cs)
        ir["approval"] = ap
    elif kind == "exemption":
        rs = locate(units, f.get("reason"), flags, "reason")
        if not rs:
            flags.add("fill", "no words give the exemption's reason")
            return None, flags, {}
        used.append(rs)
        reason = _conv(ph.exemption_reason, flags, "reason", rs["text"])
        if reason is None:
            return None, flags, {}
        ir["exemption"] = {"reason": reason}
        if not conds:   # the reason's words are the exemption's condition (emergency or urgent care)
            r = _conv(ph.condition, flags, "reason as condition", rs["text"])
            if r:
                conds.append(r[0])
    elif kind == "decision_timeframe":
        am = locate(units, f.get("amount"), flags, "amount")
        tu = locate(units, f.get("time_unit"), flags, "time_unit")
        spd = locate(units, f.get("speed"), flags, "speed")
        ck = locate(units, f.get("clock_starts"), flags, "clock_starts")
        used += [s for s in (am, tu, spd, ck) if s]
        if not am:
            flags.add("fill", "no words give the deadline")
            return None, flags, {}
        h = _conv(ph.hours, flags, "amount", am["text"], tu["text"] if tu else None)
        speed_text = spd["text"] if spd else " ".join(doc.units[g["pieces"][0]].get("heading_path") or [])
        speed = ph.speed(speed_text)
        if speed is None and not spd:   # the section's own title (for a CFR section, from the manifest), in code
            title = MANIFEST[doc.sid]["title"]
            if ph.speed(title):
                speed, speed_text = ph.speed(title), title
        if speed is None:
            flags.add("phrase", f"speed: cannot tell standard from expedited in {speed_text[:80]!r}")
        if h is None or speed is None:
            return None, flags, {}
        tf = {"standard": None, "expedited": None}
        tf[speed] = {"hours": h, "quote": doc.units[am["unit"]]["text"] if am["unit"] in doc.units else None}
        if ck:
            c = _conv(ph.clock_starts, flags, "clock_starts", ck["text"])
            if c:
                tf["clock_starts"] = c
        ir["timeframe"] = tf
        payload_spans["amount"] = am
    elif kind == "pa_program":
        return convert_program(doc, g, f, units, flags)
    ir["conditions"] = conds
    if interp:
        ir["basis"] = "interpreted"
        ir["mapping_confidence"] = MAPPING_CONFIDENCE
        ir["interpretation"] = "; ".join(interp) + ". " + " ".join(
            v for k, v in ph.CONDITION_NOTE.items() if any(k.startswith(c["fact"]) for c in conds))
    # every qualifier of the group's pieces must be accounted for by a slot
    for pid in g["pieces"]:
        for q in labels[pid].get("qualifiers") or []:
            if not _covered(q, used):
                flags.add("qualifier", f"qualifier {q['text']!r} of {pid} is in no slot (not a condition, test, subject or note)")
    return ir, flags, {"used": used, "notes": notes, "payload": payload_spans}


def _covered(q: dict, used: list[dict]) -> bool:
    for s in used:
        if s["unit"] == q["unit"] and s["start"] < q["end"] and q["start"] < s["end"]:
            return True
    return False


# --- the CMS program screen -----------------------------------------------------------------------------------------------

STOP = {"of", "for", "and", "the", "a", "an", "in", "on", "to", "certain", "with"}


def program_key(name: str) -> str:
    words = [w for w in re.findall(r"[A-Za-z]+", name) if w.lower() not in STOP]
    acr = "".join(w[0].upper() for w in words)[:8]
    paren = re.findall(r"\(([A-Z]{2,8})\)", name)
    return "CMS-" + "-".join(paren) if paren else f"CMS-{acr}"


def _unit_loc(doc: seg.Doc, s: dict) -> dict:
    loc = dict(s.get("locator") or {"page": s["page"]})
    return loc


def convert_program(doc: seg.Doc, g: dict, f: dict, units: dict, flags: Flags):
    nm = locate(units, f.get("name"), flags, "name")
    cv = locate(units, f.get("covers"), flags, "covers")
    if not nm:
        flags.add("fill", "no words name the program")
        return None, flags, {}
    if not cv:
        flags.add("fill", "no words say what the program covers")
    pl = locate(units, f.get("places"), flags, "places")
    st = locate(units, f.get("start"), flags, "start")
    en = locate(units, f.get("end"), flags, "end")
    places = _conv(ph.places, flags, "places", pl["text"]) if pl else None
    if not pl:
        flags.add("fill", "no words say where the program runs; bound nationwide by default")
    meta = metadata.compute(doc.sid)
    doc_ed = meta.get("edition") or {}
    sd = _conv(ph.date, flags, "start", st["text"]) if st else None
    if sd:
        edition = {"label": nm["text"], "valid_from_basis": "stated", "valid_from": sd[0],
                   "locator": {"page": st["page"]}, "quote": units[st["unit"]]["text"]}
        if sd[1] != "stated":
            flags.add("phrase", f"start: only the {sd[1]} is stated ({st['text']!r})")
    elif doc_ed.get("quote"):
        edition = {"label": f"As reported in {MANIFEST[doc.sid]['title']}", "valid_from_basis": "document_date",
                   "valid_from": doc_ed.get("valid_from"), "locator": doc_ed.get("locator") or {"page": 1}, "quote": doc_ed["quote"]}
        flags.add("fill", "no start date stated for the program; the document's own date is used")
    else:
        flags.add("fill", "no start date for the program and no document date")
        return None, flags, {}
    if en:
        ed2 = _conv(ph.date, flags, "end", en["text"])
        if ed2:
            edition["valid_to"] = ed2[0]
    e = {"source_id": doc.sid, "authority": {"key": program_key(nm["text"]), "kind": "pa_program", "issuer": "cms",
                                             "layer": "T1", "closed_list": True, "citation": nm["text"], "title": nm["text"]},
         "edition": edition,
         "bindings": [{"program": "medicare_ffs", "jurisdiction": j, "item_scope": "all"} for j in (places or ["US"])]}
    if cv:
        e["list_quote"] = {"locator": {"page": cv["page"]}, "quote": units[cv["unit"]]["text"]}
    if pl:
        e["bindings_locator"] = {"page": pl["page"], "quote": units[pl["unit"]]["text"]}
    code_list = next((r["source_id"] for r in MANIFEST[doc.sid].get("related") or [] if (r.get("source_id") or "").endswith("-codes")), None)
    if code_list:
        e["codes_source_id"] = code_list
    used = [s for s in (nm, cv, pl, st, en) if s]
    return {"program": e}, flags, {"used": used, "notes": [], "payload": {}}


# --- one rule's quote and locator, from its pieces --------------------------------------------------------------------

def quote_of(doc: seg.Doc, pids: list[str], flags: Flags) -> dict:
    """The rule's quote: the run of text on one page from its first to its last piece, and the rest (one other page)
    as quote_continued. Table rows keep their band."""
    ps = [doc.units[p] for p in pids]
    by_page: dict[int, list] = {}
    for p in ps:
        by_page.setdefault(p["page"], []).append(p)
    pgs = sorted(by_page)
    def run(pg):
        xs = by_page[pg]
        if len(xs) == 1 or any("band" in (x.get("locator") or {}) for x in xs):
            x = max(xs, key=lambda x: len(x["text"]))
            return {"page": pg, **({"band": x["locator"]["band"]} if "band" in x["locator"] else {})}, x["text"]
        norm = normalise(pages(doc.file)[pg - 1])
        a, b = min(x["start"] for x in xs), max(x["end"] for x in xs)
        txt = norm[a:b].strip()
        if len(txt) > 3000:
            flags.add("quote", f"the rule's pieces on page {pg} are far apart; the quote is cut to the first piece")
            txt = xs[0]["text"]
        return {"page": pg}, txt
    main = max(pgs, key=lambda pg: sum(len(x["text"]) for x in by_page[pg]))
    loc, q = run(main)
    out = {"locator": loc, "quote": q}
    rest = [pg for pg in pgs if pg != main]
    if rest:
        loc2, q2 = run(rest[0])
        out["quote_continued"] = {**loc2, "quote": q2}
        if len(rest) > 1:
            flags.add("quote", f"the rule's pieces are on {len(pgs)} pages; only two can be quoted ({main}, {rest[0]})")
    return out


def _section(doc: seg.Doc, p: dict) -> tuple[str | None, str | None]:
    hp = p.get("heading_path") or []
    if doc.kind == "cfr":
        sec = re.search(r"CFR (\d+\.\d+)", MANIFEST[doc.sid]["title"]).group(1)
        return f"{sec}{p.get('marker') or ''}", (hp[-1] if hp else None)
    return (hp[0] if hp else None), (hp[-1] if len(hp) > 1 else (p["text"][:80] if p["kind"] == "heading" else None))


# --- subjects, and the rule(s) of one group ------------------------------------------------------------------------------

def subjects(doc: seg.Doc, g: dict, spans: dict, flags: Flags) -> list[dict]:
    kind, about = g["kind"], g["about"]
    if kind == "approval_required":
        codes = []
        for s in spans.get("payload", {}).get("codes") or []:
            codes += [c for c in ph.hcpcs_codes(s["text"]) if c in scope_list.CODES]
        codes += [a.split("|")[1] for a in about if a.startswith("HCPCS|")]
        if not codes:   # a concept: its codes that the group's pieces show
            for pid in g["pieces"]:
                for a in doc.units[pid].get("attached") or []:
                    codes += a.get("in_scope_codes") or []
        codes = list(dict.fromkeys(codes))
        if codes:
            return [{"code": f"HCPCS|{c}"} for c in codes]
    if kind in ("coverage_criteria", "documentation_requirement"):
        cs = [a for a in about if a in scope_list.CONCEPTS]
        if cs:
            return [{"concept": cs[0]}]
    vs = [a for a in about if a.startswith("vs:")]
    if vs:
        return [{"value_set": vs[0]}]
    cs = [a for a in about if a in scope_list.CONCEPTS] or [CONCEPT_OF_CODE[a] for a in about if a in CONCEPT_OF_CODE]
    if cs:
        return [{"concept": cs[0]}]
    flags.add("fill", f"no subject: about {about}")
    return []


def build_rules(doc: seg.Doc, g: dict, f: dict, labels: dict, entry: dict, start_n: dict) -> list[dict]:
    """The drafted rules of one group, each with its review record (flags, spans, pieces)."""
    try:
        ir, flags, spans = convert(doc, g, f if isinstance(f, dict) else {}, labels)
    except Exception as ex:   # a malformed template is a flag on the group, never a stopped run
        fl = Flags()
        fl.add("fill", f"the template could not be read ({type(ex).__name__}: {str(ex)[:160]})")
        return [{"rule": None, "group": g, "flags": fl, "spans": {}}]
    out = []
    if ir is None:
        return [{"rule": None, "group": g, "flags": flags, "spans": spans}]
    if "program" in ir:
        return [{"program": ir["program"], "group": g, "flags": flags, "spans": spans}]
    q = quote_of(doc, g["pieces"], flags)
    first = doc.units[g["pieces"][0]]
    sec, item = _section(doc, first)
    for subj in subjects(doc, g, spans, flags) or [None]:
        if subj is None:
            out.append({"rule": None, "group": g, "flags": flags, "spans": spans})
            continue
        x = dict(ir, subject=subj, page=q["locator"]["page"], quote=q["quote"])
        if sec:
            x["section"] = sec
        if item:
            x["item"] = item
        if "quote_continued" in q:
            x["quote_continued"] = q["quote_continued"]
        slug = compiler.subject_slug(subj)
        n = start_n.get(slug, 0)
        start_n[slug] = n + 1
        rule, notes = compiler.compile_rule(x, entry, doc.sid, n)
        rule["locator"] = {**q["locator"], **{k: v for k, v in rule["locator"].items() if k not in ("page",)}}
        if g["kind"] == "approval_required":
            rule = _approval_locator(doc, rule, spans, subj)
        if g["kind"] == "documentation_requirement" and not rule["payload"].get("applies_when"):
            rule["payload"].pop("applies_when", None)
        out.append({"rule": rule, "group": g, "flags": Flags(flags), "spans": spans, "notes": notes})
    return out


def _approval_locator(doc: seg.Doc, rule: dict, spans: dict, subj: dict) -> dict:
    """A table row's approval rule: the quote is the code cell that lists the code; the row's statement is kept as
    row_statement, so both are checked against the page."""
    if "code" not in subj:   # a concept or value set: there is no code cell to point at
        return rule
    code = subj["code"].split("|")[1]
    cell = next((s for s in spans.get("payload", {}).get("codes") or [] if code in s["text"]), None)
    rq = spans.get("payload", {}).get("required")
    if cell and rq and cell["unit"] != rq["unit"]:
        cu = doc.units.get(cell["unit"])
        ru = doc.units.get(rq["unit"])
        if cu and ru:
            rule["locator"] = {**(cu.get("locator") or {"page": cell["page"]}),
                               **{k: v for k, v in rule["locator"].items() if k in ("section", "item")},
                               "row_statement": {**(ru.get("locator") or {"page": rq["page"]}), "quote": ru["text"]}}
            rule["quote"] = cu["text"]
    return rule


# --- the code list of a billing article (code, no model) -------------------------------------------------------------

CODE_LINE = re.compile(r"(?<![A-Z0-9])([A-V]\d{4})(?![0-9])\s+(.*?)(?=(?<![A-Z0-9])[A-V]\d{4}(?![0-9])|$)")


def code_list(doc: seg.Doc) -> dict | None:
    """The in-scope codes of the document's code-list tables, matched by code: {list, page, quote}."""
    best = None
    for p in doc.pieces:
        if p["kind"] == "code_table" and p.get("in_scope_codes"):
            if best is None or len(p["in_scope_codes"]) > len(best["in_scope_codes"]):
                best = p
    if not best:
        return None
    disp = {m.group(1): m.group(2).strip() for m in CODE_LINE.finditer(best["text"])}
    return {"list": [{"code": f"HCPCS|{c}", "display": disp.get(c, "")} for c in best["in_scope_codes"]],
            "page": best["page"], "quote": best["text"], "piece": best["id"],
            **({"section": best["heading_path"][0]} if best.get("heading_path") else {}),
            **({"item": best["heading_path"][-1]} if len(best.get("heading_path") or []) > 1 else {})}


def other_codes(doc: seg.Doc, rules: list[dict], drafted: set[str]) -> list[str]:
    """Codes on the pages the rules cite that are outside the scope list (for not_drafted)."""
    found = set()
    for r in rules:
        loc = r["locator"]
        for pg in {loc["page"], (loc.get("row_statement") or {}).get("page"), (r.get("quote_continued") or {}).get("page")} - {None}:
            found |= set(HCPCS.findall(normalise(pages(doc.file)[pg - 1])))
    return sorted(c for c in found - drafted if c not in scope_list.CODES)
