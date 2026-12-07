"""Part C: one label per piece, against a fixed enum. The model chooses; it writes nothing else.

Each piece gets: about (scope items, or none), statement_type (one of ten), qualifiers (words copied exactly from the
piece or its attached notes) and continues (the earlier piece it completes). Pieces are sent in batches, but the answer
is one line per piece. Code checks every label against the enum and every qualifier against the piece's own text; a
piece with no valid label is asked again once, and then reported as unlabelled.

A second labeller (the cross-check model) labels the in-scope candidates again (about and statement_type only). A
disagreement is a flag on every rule drawn from that piece.

Only pieces of the five rule types about an in-scope item become rule candidates. Everything else goes to not_drafted
with its label, so the approver can see what was set aside.
"""
from __future__ import annotations

import json
import re

import jsonschema

from kanini_context.curation.checks import MANIFEST
from kanini_context.curation.pdftext import normalise
from kanini_context.ingest import scope as scope_list
from kanini_context.ingest.v3 import segment as seg

STATEMENT_TYPES = ["coverage_criteria", "approval_required", "exemption", "decision_timeframe",
                   "documentation_requirement", "billing_instruction", "definition", "procedure", "notice", "other"]
RULE_TYPES = ["coverage_criteria", "approval_required", "exemption", "decision_timeframe", "documentation_requirement"]
TYPE_MEANING = {
    "coverage_criteria": "the clinical conditions a patient must meet for the item to be covered (tests, values, diagnoses)",
    "approval_required": "whether prior authorization (prior approval, precertification) is or is not required",
    "exemption": "a case in which prior authorization is not needed for any item (for example emergency or urgent care)",
    "decision_timeframe": "how fast a plan must decide a request (hours or days)",
    "documentation_requirement": "what must be documented or tried first (for example step therapy) before the item is covered",
    "billing_instruction": "how to bill or code a claim (modifiers, diagnosis codes that must be billed, units)",
    "definition": "what a term means",
    "procedure": "how to submit, file, appeal or process a request",
    "notice": "what a notice must say or when and how it is sent",
    "other": "anything else (headings, background, history, contact details, lists of other items)",
}
CMS_PROGRAM_ITEM = "cms-program"
BATCH_PIECES = 45
BATCH_CHARS = 9000


def is_program_doc(sid: str) -> bool:
    return sid.startswith("cms-") and sid != "cms-pa-initiatives-index" and not sid.endswith("-codes")


def about_items(sid: str) -> dict[str, str]:
    """The scope items a piece can be about, with what each means (scope.json and the registry's value sets)."""
    out = {}
    for k, c in scope_list.CONCEPTS.items():
        out[k] = f"{c['label']}: {c['definition']}"
        for code in c["codes"]:
            out[code] = f"the code {code.split('|')[1]} ({c['label']})"
    for vs, what in scope_list.SCOPE["value_sets"].items():
        out[vs] = what
    if is_program_doc(sid):
        out[CMS_PROGRAM_ITEM] = ("a named Original Medicare prior authorization or pre-claim review program (its name, "
                                 "places, dates, or the items it covers)")
    out["none"] = "none of the above: the piece is about other drugs, services or topics, or about nothing in particular"
    return out


def label_schema(sid: str, ids: list[str] | None = None) -> dict:
    item = {"type": "object", "additionalProperties": False,
            "required": ["id", "about", "type", "qualifiers", "continues"],
            "properties": {"id": {"type": "string", **({"enum": ids} if ids else {})},
                           "about": {"type": "array", "minItems": 1, "items": {"type": "string", "enum": list(about_items(sid))}},
                           "type": {"type": "string", "enum": STATEMENT_TYPES},
                           "qualifiers": {"type": "array", "items": {"type": "string"}},
                           "continues": {"type": ["string", "null"]}}}
    return {"type": "object", "additionalProperties": False, "required": ["labels"],
            "properties": {"labels": {"type": "array", "items": item}}}


def response_format(sid: str) -> dict:
    return {"type": "json_schema", "json_schema": {"name": "labels", "strict": True, "schema": label_schema(sid)}}


SYSTEM = (
    "You label the numbered pieces of one policy document for KANINI Context, a prior authorization and coverage "
    "service. Code has already split the document into pieces; you only choose a label for each piece. Do not "
    "interpret, summarise or add anything.\n\n"
    "For every piece listed, give one line with:\n"
    "- id: the piece id as given.\n"
    "- about: the scope items the piece states something about, from the list given. A piece about a heading's "
    "subject counts (an item under 'For CKD patients not on dialysis' is about the ESA concept). A table row is also "
    "about the codes in its attached code blocks. A statement about the same drugs for another indication (for "
    "example dialysis, cancer, HIV or surgery) is not about the concept; it is about none. Use [\"none\"] when "
    "the piece is about other drugs, services or topics.\n"
    "- type: what kind of statement the piece is, from the list given.\n"
    "- qualifiers: words copied exactly, character for character, from the piece or from its attached notes, that limit "
    "when the statement applies: a patient group, a diagnosis, a request type (initial or continuation), a time "
    "window, a setting, an exception. Copy the shortest words that carry the limit. Empty when there is none.\n"
    "- continues: the id of an earlier piece that this piece completes (an item under a criteria heading, the second "
    "half of a sentence cut by a page break, a row continued from the previous page). Null otherwise.\n\n"
    "Answer with one JSON object: {\"labels\": [ ... one object per piece ... ]}. Label every piece given."
)


def _scope_block(sid: str) -> str:
    items = "\n".join(f"- {k}: {v}" for k, v in about_items(sid).items())
    types = "\n".join(f"- {k}: {v}" for k, v in TYPE_MEANING.items())
    return f"## Scope items (about)\n{items}\n\n## Statement types (type)\n{types}"


def piece_line(p: dict, last_heading: list[str] | None = None) -> str:
    """One piece as the model sees it: id, kind, the heading it sits under (when it changes), its text, and the text
    of what is attached to it (notes, footnotes, table cells, code blocks)."""
    out = []
    hp = p.get("heading_path") or []
    if hp and hp != last_heading:
        out.append(f"  (under: {' > '.join(h[:90] for h in hp)})")
    marker = f" {p['marker']}" if p.get("marker") else ""
    out.append(f"{p['id']} [{p['kind']}{marker}, page {p['page']}] {p['text']}")
    for a in p.get("attached") or []:
        if a["kind"] == "ref":
            continue
        t = a["text"]
        if a["kind"] == "codes":
            ins = a.get("in_scope_codes") or []
            t = f"{t[:300]}{' ...' if len(t) > 300 else ''}" + (f"  (in-scope codes: {', '.join(ins)})" if ins else "")
        out.append(f"    + {a['kind']} {a['id']}: {t}")
    if p.get("unresolved_refs"):
        out.append(f"    + refers to (not saved): {', '.join(r['ref'] for r in p['unresolved_refs'][:4])}")
    return "\n".join(out)


def to_label(doc: seg.Doc) -> list[dict]:
    return [p for p in doc.pieces if p.get("labelled_by") == "model"]


def batches(pieces: list[dict]) -> list[list[dict]]:
    out, cur, n = [], [], 0
    for p in pieces:
        size = len(p["text"]) + sum(len(a["text"]) for a in p.get("attached") or [] if a["kind"] != "ref")
        if cur and (len(cur) >= BATCH_PIECES or n + size > BATCH_CHARS):
            out.append(cur)
            cur, n = [], 0
        cur.append(p)
        n += size
    if cur:
        out.append(cur)
    return out


def prompt(doc: seg.Doc, batch: list[dict], what: str = "label") -> list[dict]:
    m = MANIFEST[doc.sid]
    lines, last = [], None
    for p in batch:
        lines.append(piece_line(p, last))
        last = p.get("heading_path")
    head = (f"Document: {doc.sid} ({m['title']}; {m['publisher']}). Pieces {batch[0]['id']} to {batch[-1]['id']} "
            f"of {len(doc.pieces)}.")
    if what == "second":
        head += (" These pieces were picked out as possibly in scope. Label each on its own reading; your label is "
                 "compared with another reader's.")
    user = f"{head}\n\n{_scope_block(doc.sid)}\n\n## Pieces\n" + "\n".join(lines)
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}]


# --- reading the answer -------------------------------------------------------------------------------------------------

def parse_json(text: str) -> dict | None:
    t = (text or "").strip()
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", t)
    try:
        return json.loads(t)
    except Exception:
        m = re.search(r"\{.*\}", t, re.S)
        if m:
            try:
                return json.loads(m.group(0))
            except Exception:
                return None
    return None


def find_span(doc: seg.Doc, piece: dict, words: str) -> dict | None:
    """Where exactly copied words sit: in the piece, or in one of its attachments. {unit, start, end, text} with offsets
    into that unit's text; None when the words are not there."""
    if not normalise(words or "").strip():
        return None
    units = [piece] + [a for a in piece.get("attached") or [] if a["kind"] != "ref"] +         [doc.units[h] for h in seg.heading_piece(doc, piece["id"])]   # a qualifier the heading states
    for u in units:
        at = seg.find_words(u["text"], words)
        if at:
            return {"unit": u["id"], "start": at[0], "end": at[1], "text": u["text"][at[0]:at[1]]}
    return None


def check_labels(doc: seg.Doc, batch: list[dict], out: dict | None) -> tuple[dict[str, dict], list[dict]]:
    """The valid labels of a batch by piece id, and the problems found (each with the piece id)."""
    ids = {p["id"]: p for p in batch}
    allowed = set(about_items(doc.sid))
    labels, problems = {}, []
    if out is None:
        return {}, [{"piece": None, "problem": "the answer was not a JSON object"}]
    for x in out.get("labels") or []:
        pid = x.get("id")
        if pid not in ids:
            problems.append({"piece": pid, "problem": "a label for a piece that was not in the batch"})
            continue
        p = ids[pid]
        about = x.get("about") or []
        bad = [a for a in about if a not in allowed]
        if bad or not about or x.get("type") not in STATEMENT_TYPES:
            problems.append({"piece": pid, "problem": f"label outside the enum (about {bad or about}, type {x.get('type')})"})
            continue
        if "none" in about and len(about) > 1:
            about = [a for a in about if a != "none"]
        quals, qprob = [], []
        for q in x.get("qualifiers") or []:
            sp = find_span(doc, p, q)
            if sp:
                quals.append(sp)
            else:
                qprob.append(q)
        for q in qprob:
            problems.append({"piece": pid, "problem": f"qualifier not found word for word in the piece: {q!r}", "soft": True})
        cont = x.get("continues")
        if cont and (cont not in doc.units or cont >= pid or cont == pid):
            problems.append({"piece": pid, "problem": f"continues names {cont!r}, not an earlier piece", "soft": True})
            cont = None
        by_code = sorted({f"HCPCS|{c}" for a in p.get("attached") or [] for c in a.get("in_scope_codes") or []}
                         - set(about))
        if by_code and x["type"] in RULE_TYPES:   # a row about its own code blocks: matched by code, not chosen
            about = [a for a in about if a != "none"] + by_code
        labels[pid] = {"about": about, "type": x["type"], "qualifiers": quals, "continues": cont,
                       "qualifiers_not_found": qprob, **({"about_by_code": by_code} if by_code and x["type"] in RULE_TYPES else {})}
    return labels, problems


def label_doc(doc: seg.Doc, call, model, part: str = "label") -> dict:
    """All labels of one document: model labels for its pieces, code labels for the rest, and the coverage report."""
    pieces = to_label(doc)
    labels: dict[str, dict] = {}
    problems: list[dict] = []
    for b in batches(pieces):
        out = parse_json(call.chat(model, prompt(doc, b), response_format(doc.sid) if model.provider == "azure" else None, part))
        got, prob = check_labels(doc, b, out)
        labels.update(got)
        problems += prob
        missing = [p for p in b if p["id"] not in got]
        if missing:   # asked again once, for those pieces only
            out = parse_json(call.chat(model, prompt(doc, missing), response_format(doc.sid) if model.provider == "azure" else None,
                                       part + "-again"))
            got, prob = check_labels(doc, missing, out)
            labels.update(got)
            problems += [dict(x, again=True) for x in prob]
    for p in doc.pieces:
        if p.get("labelled_by") == "code":
            cl = p.get("code_label") or {"about": ["none"], "statement_type": "other", "reason": p.get("code_reason", "")}
            labels[p["id"]] = {"about": cl["about"], "type": cl["statement_type"], "qualifiers": [], "continues": None,
                               "by": "code", "reason": cl.get("reason") or p.get("code_reason")}
    return {"labels": labels, "problems": problems, "coverage": coverage(doc, labels)}


def coverage(doc: seg.Doc, labels: dict) -> dict:
    by_model = [p["id"] for p in doc.pieces if p.get("labelled_by") == "model"]
    by_code = [p["id"] for p in doc.pieces if p.get("labelled_by") == "code"]
    unlabelled = [i for i in by_model if i not in labels]
    types: dict[str, int] = {}
    for v in labels.values():
        types[v["type"]] = types.get(v["type"], 0) + 1
    return {"pieces": len(doc.pieces), "labelled_by_model": len(by_model) - len(unlabelled), "labelled_by_code": len(by_code),
            "unlabelled": unlabelled, "by_type": dict(sorted(types.items())),
            "in_scope_candidates": len(candidates(doc, labels))}


# --- candidates and the second labeller --------------------------------------------------------------------------------

def in_scope(lab: dict) -> bool:
    return lab.get("type") in RULE_TYPES and any(a != "none" for a in lab.get("about") or [])


def candidates(doc: seg.Doc, labels: dict) -> list[str]:
    return [p["id"] for p in doc.pieces if p["id"] in labels and labels[p["id"]].get("by") != "code"
            and in_scope(labels[p["id"]])]


def _concepts(about: list[str]) -> set[str]:
    """Scope items at the level of concepts: a code counts as its concept (J0885 is the ESA concept)."""
    return {scope_list.CODES.get(a.split("|", 1)[1], a) if a.startswith("HCPCS|") else a for a in about} - {"none"}


def second_label(doc: seg.Doc, labels: dict, call, model, part: str = "second-label") -> dict[str, dict]:
    """The cross-check model labels the in-scope candidates again. Returns {piece: {"second": label, "agree": bool,
    "why": text}}."""
    cand = [doc.units[i] for i in candidates(doc, labels)]
    out: dict[str, dict] = {}
    for b in batches(cand):
        ans = parse_json(call.chat(model, prompt(doc, b, "second"), response_format(doc.sid) if model.provider == "azure" else None, part))
        got, _ = check_labels(doc, b, ans)
        for p in b:
            first, second = labels[p["id"]], got.get(p["id"])
            if second is None:
                out[p["id"]] = {"second": None, "agree": False, "why": "the second labeller gave no valid label"}
                continue
            fa, sa = _concepts(first["about"]), _concepts(second["about"])
            same_type = first["type"] == second["type"]
            agree = same_type and fa == sa
            why = [] if agree else ([f"type {first['type']} against {second['type']}"] if not same_type else []) + \
                ([f"about {sorted(fa) or ['none']} against {sorted(sa) or ['none']}"] if fa != sa else [])
            out[p["id"]] = {"second": {"about": second["about"], "type": second["type"]}, "agree": agree, "why": "; ".join(why)}
    return out


def not_drafted(doc: seg.Doc, labels: dict) -> list[dict]:
    """Pieces about an in-scope item that are not of a rule type, and rule-type pieces about nothing in scope: set
    aside with the label as the reason, so the approver sees them."""
    out = []
    for p in doc.pieces:
        lab = labels.get(p["id"])
        if not lab or in_scope(lab):
            continue
        about = [a for a in lab["about"] if a != "none"]
        if about:
            reason = f"about {', '.join(about)}, but a {lab['type']} statement, not one of the five rule kinds"
        elif lab["type"] in RULE_TYPES:
            why = scope_list.out_of_scope_reason(p["text"])
            reason = f"a {lab['type']} statement about nothing in the scope list" + \
                (f" ({scope_list.reason_text(why)})" if why else "")
        else:
            continue
        if lab.get("by") == "code":
            reason = lab.get("reason") or reason
        out.append({"piece": p["id"], "page": p["page"], "type": lab["type"], "about": lab["about"],
                    "text": p["text"][:300], "reason": reason, "labelled_by": lab.get("by", "model")})
    return out
