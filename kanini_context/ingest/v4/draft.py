"""Step 3 of v4: draft each rule (extractor, the whole document in view, cached, the group highlighted).

For each group of rule-source nodes the extractor drafts the rules the group states. It decides how many rules the
group holds and may cite any node of the document. Every value points at exact words by node id; code converts the
words with the v3 phrase dictionary and compiles the rule with the existing compiler. Words that do not convert
become a flag, never a guess.

Required on every coverage, approval, documentation and exemption rule: treatment phase, patient group, exceptions
and inherited conditions (from headings or footnotes), each the exact words or "not stated". A criteria list is
drafted by item id: every item of the list is in the rule or excluded with a reason. Submission routes come from a
closed list built in code from the document. A rule from a table row is bound to that row's code, never to a concept.
"""
from __future__ import annotations

import json
import re
from types import SimpleNamespace

from kanini_context.curation.checks import MANIFEST
from kanini_context.curation.pdftext import normalise, pages
from kanini_context.ingest import compiler, metadata
from kanini_context.ingest import scope as scope_list
from kanini_context.ingest.v3 import fill as v3fill
from kanini_context.ingest.v3 import phrases as ph
from kanini_context.ingest.v4 import mark as mk
from kanini_context.ingest.v4 import tree as tr
from kanini_context.ingest.v4.client import parse_json

Flags = v3fill.Flags
NOT_STATED = "not stated"
REQUIRED_FIELDS = ("treatment_phase", "patient_group", "exceptions", "inherited_conditions")
KINDS_WITH_REQUIRED = ("coverage_criteria", "approval_required", "documentation_requirement", "exemption")

# --- the closed list of submission routes (code, from the document) -------------------------------------------------

GENERIC_ROUTES = [
    ("phone", r"\b(?:call|phone|telephone)\b|\b\d{3}[-.)\s]\d{3}[-.\s]\d{4}\b"),
    ("fax", r"\bfax\w*\b"),
    ("mail", r"\bmail(?:ing)? (?:address|to)\b|\bby mail\b"),
    ("electronic prior authorization (ePA)", r"\bePA\b|\belectronic prior authori[sz]ation\b|\bCoverMyMeds\b"),
    ("Specialty Pharmacy", r"\bspecialty pharmac\w*\b"),
]
NAMED_ROUTE = re.compile(r"\b((?:[A-Z][\w&®]*\s)(?:(?:and|of|for|&|the)\s|[A-Z][\w&®]*\s){0,7}(?:tool|portal|Portal|Tool|website|app|App|line|Line|Hub|hub))\b")


def route_list(t: tr.Tree) -> list[dict]:
    """The routes a request can be submitted through, as named in the document, plus the generic channels it names."""
    names: dict[str, str] = {}
    for n in t.nodes:
        for m in NAMED_ROUTE.finditer(n["text"]):
            nm = normalise(m.group(1)).strip()
            if 2 <= len(nm.split()) <= 9 and nm.lower() not in {k.lower() for k in names.values()}:
                names[f"r{len(names) + 1}"] = nm
    out = [{"key": k, "name": v} for k, v in names.items()]
    text = " ".join(n["text"] for n in t.nodes)
    for name, rx in GENERIC_ROUTES:
        if re.search(rx, text, re.I):
            out.append({"key": f"r{len(out) + 1}", "name": name})
    out.append({"key": "other", "name": "another route (its words are flagged for the approver)"})
    return out


# --- the task ---------------------------------------------------------------------------------------------------------

TEST = {"element": None, "comparator": None, "value": None, "unit": None, "lookback": None, "when": None}
TEMPLATES = {
    "coverage_criteria": {"indication": None, "list": None, "logic": None,
                          "items": [{"item": "<list item id>", "join": None, "tests": [TEST]}],
                          "excluded": [{"item": "<list item id>", "reason": "..."}], "other_tests": [TEST]},
    "documentation_requirement": {"applies_when": None, "list": None, "logic": None,
                                  "items": [{"item": "<list item id>", "join": None, "tests": [TEST]}],
                                  "excluded": [{"item": "<list item id>", "reason": "..."}], "other_tests": [TEST]},
    "approval_required": {"required": None, "applies_to": None, "routes": [{"route": "<route key>", "words": None}],
                          "codes": [None]},
    "exemption": {"reason": None},
    "decision_timeframe": {"amount": None, "time_unit": None, "speed": None, "clock_starts": None},
    "pa_program": {"name": None, "places": None, "start": None, "end": None, "covers": None},
}
COMMON = {"kind": "<rule kind>", "source_nodes": ["<node id>"], "subject_words": [None], "table_row": None,
          "conditions": [None], "not_modelled": [{"words": None, "what": "..."}],
          "treatment_phase": "not stated", "patient_group": {"key": "<patient group key>", "words": None},
          "exceptions": "not stated", "inherited_conditions": "not stated"}

DRAFT_RULES = (
    "## Task: draft the rules of one group\n"
    "Draft every rule that the highlighted group states (lines marked \">>\" in the document above). You decide how "
    "many rules the group holds; you may cite any node of the document. Rule kinds and what each is for are listed in "
    "the scope above.\n\n"
    "Every value is a span: {\"node\": \"<node id>\", \"words\": \"<words copied exactly from that node>\"}, or null "
    "when the text does not say it. Never write a value of your own: no operators, numbers, units, codes, dates or "
    "summaries. Code turns your words into values; words that are not in the named node are rejected.\n\n"
    "Required on every coverage_criteria, approval_required, documentation_requirement and exemption rule:\n"
    "- treatment_phase: the words that say initial request, continuation, or both; or \"not stated\".\n"
    "- patient_group: the key of the patient group the rule is for (from the scope) and the words that say so; "
    "words null when the document does not narrow the group.\n"
    "- exceptions: a list of spans for every exception, exclusion or \"except\" that limits the rule; or \"not stated\".\n"
    "- inherited_conditions: a list of spans from the headings above the rule or from footnotes its nodes point to, "
    "that limit who or what the rule applies to; or \"not stated\".\n\n"
    "conditions are facts about the patient or the request (dialysis, a diagnosis, emergency or urgent care, initial "
    "or continuation). Words that name what the rule is about go in subject_words.\n\n"
    "A criteria list is drafted by item id: name the list node in \"list\", the lead-in words that join the items "
    "(\"all of\", \"any of\", \"at least two of\", \"and\", \"or\") in \"logic\", and give every item of the list "
    "either in \"items\" (with its tests; an item that is not a test of registered data gets tests [] and goes to "
    "not_modelled with its words) or in \"excluded\" with a reason. A test's \"join\" is the word that joins two tests "
    "inside one item (\"or\").\n\n"
    "A test about diagnosis codes held in a code list gives as its value {\"code_list\": \"<code list id>\", \"rows\": "
    "[\"<row id>\", ...]} (or \"rows\": \"all\"); code reads the codes.\n\n"
    "Draft only rules that add something to their words: a test, a condition, or a code. A statement with nothing to "
    "test (for example \"during therapy\" with no limit) is not a rule: give it in none_because.\n\n"
    "A rule from a table row names the row in \"table_row\": its subject is the row's code, set by code. The routes "
    "of an approval rule come from this closed list (give every route the words name, each with its words):\n{routes}\n\n"
    "Registered data (a test can only be about these): {registered}\n"
    "A test's element is either words of the document that name it, or one of these names copied exactly; every other "
    "slot of a test (comparator, value, unit, lookback, when) is words of the document.\n\n"
    "Templates (one object per rule, the common fields plus the fields of its kind):\n"
    "common: {common}\n{templates}\n\n"
    "{group}\n\n"
    "Answer: {{\"rules\": [ ... ], \"none_because\": \"<only when the group states no rule: why>\"}}"
)


def group_context(t: tr.Tree, g: dict) -> str:
    """The highlighted group, with its heading chain, footnotes and resolved references attached."""
    lines = [f"### Group {g['id']}: marked about {g.get('about') or 'none'}"
             + (f", kind {g['kind']}" if g.get("kind") else "")]
    lines.append("Nodes: " + ", ".join(g["nodes"]))
    heads = []
    for nid in g["nodes"]:
        for h in t.by_id[nid].get("headings") or []:
            if h not in heads:
                heads.append(h)
    if heads:
        lines.append("Heading chain: " + " > ".join(heads))
    lists = sorted({t.by_id[nid].get("list") for nid in g["nodes"] if t.by_id[nid].get("list")})
    for lid in lists:
        L = t.by_id[lid]
        lines.append(f"List {lid}: lead-in {L.get('lead_in') or 'none'}; items {', '.join(L['items'])}")
    for nid in g["nodes"]:
        n = t.by_id[nid]
        for f in n.get("footnotes") or []:
            if f in t.by_id:
                lines.append(f"Footnote {f} (of {nid}): {t.by_id[f]['text'][:600]}")
        for r in n.get("refs") or []:
            if r.get("resolved_to") and r["resolved_to"] in t.by_id:
                lines.append(f"Reference in {nid}: \"{r['text']}\" -> {r['resolved_to']}: {t.by_id[r['resolved_to']]['text'][:600]}")
            elif r.get("resolved_to_document"):
                lines.append(f"Reference in {nid}: \"{r['text']}\" -> saved document {r['resolved_to_document']} "
                             f"({MANIFEST[r['resolved_to_document']]['title']}); its words may only be a not_modelled note")
            else:
                lines.append(f"Reference in {nid}: \"{r['text']}\" -> not resolved (no saved copy)")
        if n["kind"] == "row":
            codes = row_codes(n)
            lines.append(f"Row {nid}: codes in the row: {', '.join(codes) or 'none'}")
    if g.get("by_row"):
        lines.append(f"This group is one table row that names an in-scope code. Draft what the row says about that code "
                     f"(whether prior authorization is required, its conditions and routes) with table_row "
                     f"\"{g['nodes'][0]}\".")
    return "\n".join(lines)


def draft_task(t: tr.Tree, g: dict, routes: list[dict]) -> str:
    tm = "\n".join(f"{k}: {json.dumps(v)}" for k, v in TEMPLATES.items())
    return (DRAFT_RULES.replace("{routes}", "\n".join(f"- {r['key']}: {r['name']}" for r in routes))
            .replace("{registered}", v3fill.registered_data())
            .replace("{common}", json.dumps(COMMON)).replace("{templates}", tm)
            .replace("{group}", group_context(t, g)).replace("{{", "{").replace("}}", "}"))


def draft_messages(t: tr.Tree, g: dict, routes: list[dict]) -> list[dict]:
    """The same system text and document block as the marking call (so the cache is read), the group highlighted in
    the task, not in the document block."""
    msgs = mk.doc_messages(t, draft_task(t, g, routes))
    return msgs


def draft_group(t: tr.Tree, g: dict, routes: list[dict], call, model) -> dict:
    ans = parse_json(call.chat(model, draft_messages(t, g, routes), None, "draft"))
    rules = [r for r in ans.get("rules") or [] if isinstance(r, dict)]
    return {"rules": rules, "none_because": ans.get("none_because") or ""}


# --- spans -------------------------------------------------------------------------------------------------------------

def units_of(t: tr.Tree) -> dict:
    """Every node as a unit v3's locate() can point into: {id: {text, page, locator}}."""
    out = {}
    for n in t.nodes:
        if n["kind"] in ("list",):
            continue
        out[n["id"]] = {"text": n["text"], "page": n.get("page") or 1, "locator": {"page": n.get("page") or 1}}
    return out


def v3span(s):
    """A v4 span {node, words} as v3's {piece, words}."""
    if isinstance(s, dict) and ("node" in s or "piece" in s):
        return {"piece": s.get("node") or s.get("piece"), "words": s.get("words")}
    return s


def spans_list(x) -> list:
    if x is None or (isinstance(x, str) and x.strip().lower() == NOT_STATED):
        return []
    if isinstance(x, dict):
        return [x]
    if isinstance(x, list):
        return [s for s in x if isinstance(s, dict)]
    return []


def locate(units, span, flags, slot):
    return v3fill.locate(units, v3span(span), flags, slot)


def _conv(fn, flags, slot, *a, **kw):
    return v3fill._conv(fn, flags, slot, *a, **kw)


# --- subjects ----------------------------------------------------------------------------------------------------------

HCPCS = re.compile(r"(?<![A-Z0-9])([A-V]\d{4})(?![0-9])")


def row_codes(n: dict) -> list[str]:
    codes = list(n.get("codes") or [])
    for c in n.get("cells_detail") or []:
        codes += c.get("codes") or []
    codes += HCPCS.findall(" ".join([n["text"]] + [c["text"] for c in n.get("cells_detail") or []]))
    return [c for c in dict.fromkeys(codes) if c in scope_list.CODES]


def subjects(t: tr.Tree, r: dict, kind: str, g: dict, spans: dict, flags: Flags) -> list[dict]:
    row = r.get("table_row")
    if row:
        if row not in t.by_id:
            flags.add("fill", f"table_row {row!r} is not a node")
        else:
            codes = row_codes(t.by_id[row])
            if codes:
                return [{"code": f"HCPCS|{c}"} for c in codes]
            flags.add("fill", f"table_row {row}: no in-scope code in the row")
    if kind == "approval_required":
        codes = []
        for s in spans.get("codes") or []:
            codes += [c for c in ph.hcpcs_codes(s["text"]) if c in scope_list.CODES]
        if codes:
            return [{"code": f"HCPCS|{c}"} for c in dict.fromkeys(codes)]
    pg = r.get("patient_group") or {}
    key = pg.get("key") if isinstance(pg, dict) else None
    about = str(g.get("about") or "")
    if kind in ("decision_timeframe",) or about == "vs:all-drugs":
        if kind in ("decision_timeframe",):
            return [{"value_set": "vs:all-drugs"}]
    if kind == "exemption" or about == "vs:all-items":
        return [{"value_set": "vs:all-items"}]
    for k in (key, about):
        if k in scope_list.CONCEPTS:
            if kind == "approval_required":
                flags.add("subject", f"an approval rule bound to the concept {k}, not to a code: no table row or code "
                                     f"words name the code")
            return [{"concept": k}]
    if about.startswith("vs:"):
        return [{"value_set": about}]
    flags.add("fill", f"no subject: patient group {key!r}, group about {about!r}")
    return []


# --- conversion of one drafted rule --------------------------------------------------------------------------------------

# facts a rule kind carries as its own part, never as a condition: a deadline's speed (standard or expedited)
OWN_PARTS = {"decision_timeframe": {"urgency"}}


def refuse_condition(kind: str, c: dict, words: str | None = None) -> str | None:
    """Why a condition may not go on a rule of this kind (None when it may). Every path into a rule's conditions goes
    through this one check, and the conditions are screened again where they are written onto the rule."""
    if c.get("fact") in OWN_PARTS.get(kind, set()):
        return f"{c['fact']} is the {kind}'s own part, not a condition"
    if kind == "decision_timeframe" and words and ph.speed(words):
        return f"{words[:60]!r} names the deadline's speed, which is its own part, not a condition"
    return None


def screen_conditions(kind: str, conds: list[dict], refused: list[dict]) -> list[dict]:
    out = []
    for c in conds:
        why = refuse_condition(kind, c)
        if why:
            refused.append({"condition": c, "path": "final screen", "why": why})
        elif c not in out:
            out.append(c)
    return out


def phase_of(t: tr.Tree, nid: str) -> tuple[str | None, str]:
    """The treatment phase a node states or inherits: its own words, then the lead-ins above it (nested lists
    included), then its headings. Only an explicit initial or continuation counts."""
    seen, chain = set(), []
    x = nid
    while x and x in t.by_id and x not in seen:
        seen.add(x)
        n = t.by_id[x]
        chain.append(n["text"])
        L = t.by_id.get(n.get("list") or "")
        x = (L or {}).get("lead_in") or n.get("lead_in")
    chain += list(reversed(t.by_id.get(nid, {}).get("headings") or []))
    for words in chain:
        try:
            w = ph.when(words)
        except ph.NoConversion:
            continue
        if w in ("initial", "continuation"):
            return w, words
        if w == "both":
            return None, words
    return None, ""


def code_list_tests(t: tr.Tree, tt: dict, units: dict, flags: Flags, slot: str) -> tuple[list[dict], list[dict]]:
    """Tests whose value points at code-list rows ({"code_list": id, "rows": [row ids] or "all"}): the codes are read
    by code, then each registered diagnosis element gets one test (a code registered alone, for example D63.1, is its
    own test; a set of CKD codes is the CKD-not-on-dialysis element)."""
    v = tt.get("value") or {}
    cl = t.code_lists.get(v.get("code_list") or "")
    if not cl:
        flags.add("span", f"{slot}: code list {v.get('code_list')!r} is not a code list of the document")
        return [], []
    want = v.get("rows")
    rows = cl["rows"] if want in (None, "all") else [r for r in cl["rows"] if r["row_id"] in set(want or [])]
    if not rows:
        flags.add("span", f"{slot}: no row of {cl['id']} matches {want!r}")
        return [], []
    codes = [r["code"] for r in rows]
    used = [{"unit": cl["id"], "start": 0, "end": 0, "text": ", ".join(codes), "page": t.by_id[cl["id"]].get("page")}]
    w = "both"
    ws = locate(units, tt.get("when"), flags, f"{slot} when") if tt.get("when") else None
    if ws:
        used.append(ws)
        w = _conv(ph.when, flags, f"{slot} when", ws["text"]) or "both"
    tests, rest = [], []
    for c in codes:
        if f"ICD10CM|{c}" in ph.ELEMENTS:
            tests.append({"element": f"ICD10CM|{c}", "op": "includes", "value": c, "when": w})
        else:
            rest.append(c)
    if rest:
        try:
            el = ph.element("diagnosis", " ".join(rest))
            tests.append({"element": el, "op": "includes_any" if len(rest) > 1 else "includes",
                          "value": rest if len(rest) > 1 else rest[0], "when": w})
        except ph.NoConversion as ex:
            flags.add("phrase", f"{slot}: {ex}")
    return tests, used


# --- tests: the element slot is a closed list; the value must still be the document's words ---------------------------

def _registered_by_name() -> dict[str, str]:
    """Every registered element by its listed name (with and without its unit), lower case."""
    out = {}
    for e, n in ph.ELEMENT_NAMES.items():
        out[normalise(n).lower()] = e
        u = v3fill.ELEMENT_UNITS.get(e)
        if u:
            out[normalise(f"{n} ({u})").lower()] = e
        out[e.lower()] = e
    return out


REGISTERED = _registered_by_name()


def test_of(tt: dict, units: dict, flags: Flags, k: int, ti: int) -> tuple[dict | None, list[dict]]:
    """One test. The element slot is either words of the document or a registered element named exactly as the
    closed list names it; every other slot is converted from the document's words, as v3 does."""
    el = tt.get("element")
    if not (isinstance(el, str) and normalise(el).lower() in REGISTERED):
        return v3fill._tests({kk: v3span(vv) for kk, vv in tt.items()}, units, flags, k, ti)
    eid = REGISTERED[normalise(el).lower()]
    slot = f"group {k} test {ti}"
    sp = {kk: locate(units, v3span(tt.get(kk)), flags, f"{slot} {kk}") for kk in ("comparator", "value", "unit", "lookback", "when")
          if isinstance(tt.get(kk), dict)}
    used = [x for x in sp.values() if x]
    out = {"element": eid}
    val = (sp.get("value") or {}).get("text")
    codes = ph.icd_codes(val) if val else []
    if codes:
        out.update(op="includes", value=codes[0]) if len(codes) == 1 else out.update(op="includes_any", value=codes)
    elif val and ph.NUMBER.search(val):
        words = " ".join(x["text"] for x in (sp.get("comparator"), sp.get("value")) if x)
        op = _conv(ph.comparator, flags, f"{slot} comparator", words)
        n = _conv(ph.number, flags, f"{slot} value", val)
        if op is None or n is None:
            return None, used
        out.update(op=op, value=n)
        u = _conv(ph.unit, flags, f"{slot} unit", (sp.get("unit") or sp["value"])["text"])
        reg = v3fill.ELEMENT_UNITS.get(eid)
        if u and reg and v3fill.unit_key(u) != v3fill.unit_key(reg):
            flags.add("phrase", f"{slot}: unit {u} is not the registered unit {reg} of {eid}; no conversion is made")
            return None, used
        if u or reg:
            out["unit"] = reg or u
    else:
        out["op"] = "present"
    if sp.get("lookback"):
        lb = _conv(ph.lookback, flags, f"{slot} lookback", sp["lookback"]["text"])
        if lb is None:
            return None, used
        out["lookback"] = lb
    out["when"] = (_conv(ph.when, flags, f"{slot} when", sp["when"]["text"]) if sp.get("when") else None) or "both"
    return out, used


def logic_word(x, units: dict, flags: Flags, slot: str, used: list) -> str | None:
    """The model's own logic word: a span of the document, or one of the closed words "and", "or", "all of",
    "any of", "either"."""
    if isinstance(x, str):
        try:
            return ph.logic(x)
        except ph.NoConversion:
            flags.add("fill", f"{slot}: {x!r} is not a logic word")
            return None
    s = locate(units, x, flags, slot)
    if not s:
        return None
    used.append(s)
    return _conv(ph.logic, flags, slot, s["text"])


ITEM_OR = re.compile(r"\b(?:or|either)\b", re.I)
ITEM_AND = re.compile(r"\b(?:and|both)\b", re.I)


def item_logic(t: tr.Tree, iid: str, spans: list[dict]) -> tuple[str | None, str]:
    """How one item joins its own tests, from the item's words between the first and the last test: "or" or
    "either" reads as any, "and" or "both" as all; both or neither gives None."""
    n = t.by_id.get(iid)
    sp = [x for x in spans if x.get("unit") == iid and "start" in x and x.get("end", 0) > x.get("start", 0)]
    if not n or len(sp) < 2:
        return None, ""
    a, b = min(x["start"] for x in sp), max(x["end"] for x in sp)
    seg = n["text"][a:b]
    has_or, has_and = bool(ITEM_OR.search(seg)), bool(ITEM_AND.search(seg))
    if has_or and not has_and:
        return "any", seg
    if has_and and not has_or:
        return "all", seg
    return None, seg


def dedupe_tests(tests: list[dict]) -> list[dict]:
    out, seen = [], set()
    for x in tests:
        k = json.dumps(x, sort_keys=True)
        if k not in seen:
            seen.add(k)
            out.append(x)
    return out


def _criteria(r: dict, t: tr.Tree, units: dict, flags: Flags, used: list, notes: list) -> dict:
    lid = r.get("list")
    model_top = logic_word(r.get("logic"), units, flags, "logic", used) if r.get("logic") else None
    code_top = tr.list_logic(t, lid)[0] if lid in t.by_id else None
    top = code_top if code_top in ("any", "all") else (model_top or "all")
    items = [x for x in r.get("items") or [] if isinstance(x, dict)]
    leads = {L.get("lead_in") for L in t.nodes if L["kind"] == "list"}
    groups, phases = [], []
    for k, it in enumerate(items, 1):
        iid = it.get("item")
        tests, n_t, item_spans = [], 0, []
        for ti, tt in enumerate(it.get("tests") or [], 1):
            if not isinstance(tt, dict):
                continue
            n_t += 1
            if isinstance(tt.get("value"), dict) and tt["value"].get("code_list"):
                xs, u = code_list_tests(t, tt, units, flags, f"item {iid} test {ti}")
                used.extend(u)
                if len(xs) > 1 and not it.get("join"):
                    flags.add("fill", f"item {iid}: the code list gives {len(xs)} diagnosis tests and no word joins "
                                      f"them; read as all, the approver checks")
                tests += [dict(x, _stated=x["when"] if tt.get("when") else None) for x in xs]
                continue
            x, u = test_of(tt, units, flags, k, ti)
            used.extend(u)
            item_spans.extend(u)
            if x:
                tests.append(dict(x, _stated=x.get("when") if tt.get("when") else None))
        tests = dedupe_tests(tests)
        if tests:
            # the treatment phase this item states or inherits (its words, its lead-ins, its headings)
            tp, tw = phase_of(t, iid) if iid in t.by_id else (None, "")
            for x in tests:
                stated = x.pop("_stated")
                phases.append({"item": iid, "stated": stated, "tree": tp, "tree_words": tw})
                if tp and x.get("when") in (None, "both") and not stated:
                    x["when"] = tp
            model_join = logic_word(it.get("join"), units, flags, f"item {iid} join", used) if it.get("join") else None
            code_join, join_words = item_logic(t, iid, item_spans) if len(tests) > 1 else (None, "")
            if code_join and model_join and code_join != model_join:
                flags.add("list", f"item {iid}: its own words join its tests as {code_join} ({join_words[:60]!r}) but "
                                  f"the model joined them as {model_join}")
            logic = code_join or model_join or ("all" if len(tests) == 1 else None)
            if logic is None:
                logic = "all"
                if not any(isinstance(tt, dict) and isinstance(tt.get("value"), dict) for tt in it.get("tests") or []):
                    flags.add("fill", f"item {iid}: {len(tests)} tests with no joining word")
            groups.append({"logic": logic, "tests": tests, "item": iid,
                           "list": t.by_id.get(iid, {}).get("list") if iid in t.by_id else None})
        elif iid in t.by_id and n_t == 0 and iid not in leads:   # not a test: kept as a not_modelled requirement
            notes.append({"what": "Requirement", "span": {"unit": iid, "start": 0, "end": len(t.by_id[iid]["text"]),
                                                          "text": t.by_id[iid]["text"], "page": t.by_id[iid].get("page")}})
    # a nested list (a list other than the rule's own list) is one group, with the logic of its own lead-in
    merged, sublists = [], {}
    for gg in groups:
        L = gg.get("list")
        if L and L != lid and lid and len([x for x in groups if x.get("list") == L]) > 1:
            if L not in sublists:
                want, words = tr.list_logic(t, L)
                sublists[L] = {"index": len(merged), "logic": want or "all", "words": words}
                merged.append({"logic": want or "all", "tests": []})
            merged[sublists[L]["index"]]["tests"] += gg["tests"]
        else:
            merged.append(gg)
    for ti, tt in enumerate(r.get("other_tests") or [], 1):
        if isinstance(tt, dict) and any(tt.values()):
            x, u = v3fill._tests({kk: v3span(vv) for kk, vv in tt.items()}, units, flags, 0, ti)
            used.extend(u)
            if x:
                merged.append({"logic": "all", "tests": [x]})
    return {"logic": top, "groups": [{k: v for k, v in gg.items() if k in ("logic", "tests")} for gg in merged],
            "list": lid, "items_in": [it.get("item") for it in items],
            "excluded": [x for x in r.get("excluded") or [] if isinstance(x, dict)],
            "sublists": {L: {"group": v["index"] + 1, "logic": v["logic"], "words": v["words"]} for L, v in sublists.items()},
            "phases": phases, "logic_model": model_top, "logic_code": code_top}


def _speed(t: tr.Tree, r: dict, spd, nodes: list[str]) -> tuple[str | None, str]:
    if spd:
        return ph.speed(spd["text"]), spd["text"]
    for nid in nodes:
        hs = " ".join(t.by_id[nid].get("headings") or []) if nid in t.by_id else ""
        if ph.speed(hs):
            return ph.speed(hs), hs
    title = MANIFEST[t.sid]["title"]
    return ph.speed(title), title


def convert(t: tr.Tree, g: dict, r: dict, routes: list[dict]) -> tuple[dict | None, Flags, dict]:
    """One drafted rule to the compiler's intermediate format. Returns (ir or None, flags, record of spans)."""
    flags = Flags()
    units = units_of(t)
    kind = r.get("kind")
    if kind not in TEMPLATES:
        flags.add("fill", f"unknown rule kind {kind!r}")
        return None, flags, {}
    used: list = []
    notes: list = []
    ir: dict = {"kind": kind}
    rec: dict = {"required_fields": {}}
    src = [x for x in r.get("source_nodes") or [] if isinstance(x, str)]
    bad = [x for x in src if x not in t.by_id]
    if bad:
        flags.add("span", f"source_nodes {bad} are not nodes of the document")
    src = [x for x in src if x in t.by_id] or list(g["nodes"])
    rec["source_nodes"] = src
    subj = [s for s in (locate(units, x, flags, "subject_words") for x in spans_list(r.get("subject_words"))) if s]
    used += subj
    conds, interp, refused = [], [], []

    def admit(c, basis, words, path):
        """The one way into the rule's conditions."""
        why = refuse_condition(kind, c, words)
        if why:
            refused.append({"condition": c, "path": path, "why": why})
            return
        if c not in conds:
            conds.append(c)
        if basis == "interpreted":
            interp.append(f"{words!r} read as {c['fact']} {c['op']} {c['value']}")

    def add_condition(s, slot):
        if refuse_condition(kind, {}, s["text"]):
            refused.append({"words": s["text"], "path": slot, "why": refuse_condition(kind, {}, s["text"])})
            return
        res = _conv(ph.condition, flags, slot, s["text"])
        if res:
            admit(res[0], res[1], s["text"], slot)

    for x in spans_list(r.get("conditions")):
        s = locate(units, x, flags, "condition")
        if s:
            used.append(s)
            add_condition(s, "condition")
    # the required fields
    if kind in KINDS_WITH_REQUIRED:
        for f in REQUIRED_FIELDS:
            v = r.get(f, None)
            if v is None or (isinstance(v, (list, dict)) and not v and f != "patient_group"):
                flags.add("required", f"{f}: missing (must be words or \"not stated\")")
                rec["required_fields"][f] = None
                continue
            rec["required_fields"][f] = v
    for x in spans_list(r.get("inherited_conditions")):
        s = locate(units, x, flags, "inherited_conditions")
        if s:
            used.append(s)
            if refuse_condition(kind, {}, s["text"]):
                refused.append({"words": s["text"], "path": "inherited_conditions",
                                "why": refuse_condition(kind, {}, s["text"])})
                continue
            try:
                c, basis = ph.condition(s["text"])
                admit(c, basis, s["text"], "inherited_conditions")
            except ph.NoConversion:
                notes.append({"what": "Inherited condition", "span": s})
    phase_words = None
    tp = r.get("treatment_phase")
    for x in spans_list(tp):
        s = locate(units, x, flags, "treatment_phase")
        if s:
            used.append(s)
            phase_words = s
    phase = _conv(ph.when, flags, "treatment_phase", phase_words["text"]) if phase_words else None
    exc = []
    for x in spans_list(r.get("exceptions")):
        s = locate(units, x, flags, "exceptions")
        if s:
            used.append(s)
            exc.append({"quote": s["text"], "handled_as": "not_modelled", "note": "Exception"})
    if exc:
        ir["exceptions"] = exc
    pg = r.get("patient_group") if isinstance(r.get("patient_group"), dict) else {}
    pgk = pg.get("key")
    if kind in KINDS_WITH_REQUIRED and pgk and pgk not in {p["key"] for p in mk.patient_groups()}:
        flags.add("required", f"patient_group: {pgk!r} is not a patient group of the scope")
    if pg.get("words"):
        s = locate(units, pg["words"], flags, "patient_group")
        if s:
            used.append(s)
            if kind in ("coverage_criteria", "documentation_requirement", "approval_required"):
                try:
                    c, basis = ph.condition(s["text"])
                    if c["fact"] != "dialysis_status":
                        admit(c, basis, s["text"], "patient_group")
                except ph.NoConversion:
                    pass
    rec["patient_group"] = pgk
    for n in r.get("not_modelled") or []:
        if isinstance(n, dict):
            s = locate(units, n.get("words"), flags, "not_modelled")
            if s:
                used.append(s)
                notes.append({"what": (n.get("what") or "").strip()[:200], "span": s})
    payload_spans: dict = {}
    if kind in ("coverage_criteria", "documentation_requirement"):
        cr = _criteria(r, t, units, flags, used, notes)
        rec["criteria"] = {"list": cr.pop("list"), "items_in": cr.pop("items_in"), "excluded": cr.pop("excluded"),
                           "sublists": cr.pop("sublists"), "phases": cr.pop("phases"),
                           "logic_model": cr.pop("logic_model"), "logic_code": cr.pop("logic_code"),
                           "logic_words": (locate(units, r.get("logic"), Flags(), "logic") or {}).get("text")}
        if phase in ("initial", "continuation"):
            for gg in cr["groups"]:
                for tt in gg["tests"]:
                    if tt.get("when") in (None, "both"):
                        tt["when"] = phase
        ind = locate(units, r.get("indication") or r.get("applies_when"), flags, "indication")
        if ind:
            used.append(ind)
            cr["indication" if kind == "coverage_criteria" else "applies_when"] = ind["text"]
        cr["not_modelled"] = [f"{n['what'] or 'Not modelled'}: \"{n['span']['text']}\"" for n in notes] \
            if kind == "coverage_criteria" else []
        if not cr["groups"] and not notes:
            flags.add("fill", "no test and no not_modelled note: the criteria are empty")
        ir["criteria"] = cr
    elif kind == "approval_required":
        rq = locate(units, r.get("required"), flags, "required")
        if not rq:
            flags.add("fill", "no words say whether prior authorization is required")
            return None, flags, rec
        used.append(rq)
        req = _conv(ph.required, flags, "required", rq["text"])
        if req is None:
            return None, flags, rec
        ap = {"required": req}
        at = locate(units, r.get("applies_to"), flags, "applies_to")
        if at:
            used.append(at)
            w = _conv(ph.when, flags, "applies_to", at["text"])
            if w:
                ap["applies_to"] = w
        elif phase in ("initial", "continuation"):
            ap["applies_to"] = phase
        names = {x["key"]: x["name"] for x in routes}
        chosen = []
        for x in r.get("routes") or []:
            if not isinstance(x, dict):
                continue
            key = x.get("route")
            s = locate(units, x.get("words"), flags, f"route {key}")
            if key not in names:
                flags.add("route", f"route {key!r} is not on the closed list")
                continue
            if key == "other":
                flags.add("route", f"a route that is not on the closed list: {(s or {}).get('text', '')[:80]!r}")
                continue
            if s:
                used.append(s)
            chosen.append(names[key])
        rec["routes"] = chosen
        if chosen:
            ap["submit_via"] = ", ".join(dict.fromkeys(chosen))
        cs = [s for s in (locate(units, x, flags, "codes") for x in spans_list(r.get("codes"))) if s]
        used += cs
        payload_spans.update(required=rq, codes=cs)
        ir["approval"] = ap
    elif kind == "exemption":
        rs = locate(units, r.get("reason"), flags, "reason")
        if not rs:
            flags.add("fill", "no words give the exemption's reason")
            return None, flags, rec
        used.append(rs)
        reason = _conv(ph.exemption_reason, flags, "reason", rs["text"])
        if reason is None:
            return None, flags, rec
        ir["exemption"] = {"reason": reason}
        if not conds:
            res = _conv(ph.condition, flags, "reason as condition", rs["text"])
            if res:
                admit(res[0], res[1], rs["text"], "exemption reason")
    elif kind == "decision_timeframe":
        am = locate(units, r.get("amount"), flags, "amount")
        tu = locate(units, r.get("time_unit"), flags, "time_unit")
        spd = locate(units, r.get("speed"), flags, "speed")
        ck = locate(units, r.get("clock_starts"), flags, "clock_starts")
        used += [s for s in (am, tu, spd, ck) if s]
        if not am:
            flags.add("fill", "no words give the deadline")
            return None, flags, rec
        h = _conv(ph.hours, flags, "amount", am["text"], tu["text"] if tu else None)
        speed, speed_text = _speed(t, r, spd, src)
        if speed is None:
            flags.add("phrase", f"speed: cannot tell standard from expedited in {speed_text[:80]!r}")
        if h is None or speed is None:
            return None, flags, rec
        tf = {"standard": None, "expedited": None}
        tf[speed] = {"hours": h, "quote": (t.by_id[am["unit"]].get("quote") if am["unit"] in t.by_id else None),
                     "page": t.by_id[am["unit"]].get("page") if am["unit"] in t.by_id else None}
        if ck:
            c = _conv(ph.clock_starts, flags, "clock_starts", ck["text"])
            if c:
                tf["clock_starts"] = c
        ir["timeframe"] = tf
        payload_spans["amount"] = am
    elif kind == "pa_program":
        f = {k: v3span(r.get(k)) for k in ("name", "places", "start", "end", "covers")}
        res = v3fill.convert_program(SimpleNamespace(sid=t.sid), {"pieces": src}, f, units, flags)
        return res[0], flags, {**rec, "used": res[2].get("used", []) if res[2] else []}
    conds[:] = screen_conditions(kind, conds, refused)
    ir["conditions"] = conds
    rec["refused_conditions"] = refused
    if interp:
        ir["basis"] = "interpreted"
        ir["mapping_confidence"] = v3fill.MAPPING_CONFIDENCE
        ir["interpretation"] = "; ".join(interp) + ". " + " ".join(
            v for k, v in ph.CONDITION_NOTE.items() if any(k.startswith(c["fact"]) for c in conds))
    rec.update(used=used, notes=notes, payload=payload_spans, subject_spans=subj)
    return ir, flags, rec


# --- quote and locator from the cited nodes ---------------------------------------------------------------------------------

def quote_of(t: tr.Tree, nids: list[str], flags: Flags) -> dict | None:
    """The rule's quote: the run of the saved PDF's page text from its first to its last cited node on the page that
    holds most of them, and one other page as quote_continued. Nodes the PDF does not hold in reading order have no
    quote; they are flagged."""
    ps = None
    nodes = [t.by_id[n] for n in nids if n in t.by_id and t.by_id[n]["kind"] not in ("heading", "list")]
    noq = [n["id"] for n in nodes if not n.get("quote")]
    if noq:
        flags.add("quote", f"{', '.join(noq[:5])}: not found in the saved PDF's text; the approver checks the page")
    nodes = [n for n in nodes if n.get("quote")]
    if not nodes:
        return None
    by_page: dict[int, list] = {}
    for n in nodes:
        by_page.setdefault(n["page"], []).append(n)
    main = max(by_page, key=lambda p: sum(len(x["quote"]) for x in by_page[p]))

    def run(pg):
        nonlocal ps
        xs = by_page[pg]
        if len(xs) == 1 or any(x.get("band") for x in xs):
            x = max(xs, key=lambda x: len(x["quote"]))
            return ({"page": pg, **({"band": x["band"]} if x.get("band") else {})}, x["quote"])
        if ps is None:
            ps = [normalise(p) for p in pages(t.file)]
        page = ps[pg - 1]
        starts = [page.find(x["quote"]) for x in xs]
        if min(starts) < 0:
            x = max(xs, key=lambda x: len(x["quote"]))
            return {"page": pg}, x["quote"]
        a = min(starts)
        b = max(s + len(x["quote"]) for s, x in zip(starts, xs))
        txt = page[a:b].strip()
        if len(txt) > 3000:
            flags.add("quote", f"the rule's nodes on page {pg} are far apart; the quote is cut to the longest node")
            txt = max(xs, key=lambda x: len(x["quote"]))["quote"]
        return {"page": pg}, txt

    loc, q = run(main)
    out = {"locator": loc, "quote": q}
    rest = sorted(p for p in by_page if p != main)
    if rest:
        loc2, q2 = run(rest[0])
        out["quote_continued"] = {**loc2, "quote": q2}
        if len(rest) > 1:
            flags.add("quote", f"the rule's nodes are on {len(by_page)} pages; only two can be quoted")
    elif any(n.get("quote_continued") for n in nodes):
        qc = next(n["quote_continued"] for n in nodes if n.get("quote_continued"))
        out["quote_continued"] = dict(qc)
    return out


def section_item(t: tr.Tree, nid: str) -> tuple[str | None, str | None]:
    n = t.by_id[nid]
    hs = n.get("headings") or []
    if tr.kind_of(t.sid) == "cfr":
        sec = re.search(r"(\d{3}\.\d+)", t.title).group(1)
        return f"{sec}{n.get('marker') or ''}", (hs[-1] if len(hs) > 1 else None)
    return (hs[0] if hs else None), (hs[-1] if len(hs) > 1 else None)


MERGE_KINDS = ("coverage_criteria", "documentation_requirement")


def merge_same(drafted: list[dict]) -> list[dict]:
    """Criteria rules of one group with the same kind and patient group are one rule drafted in pieces: their items,
    tests and words are merged into one, and the merged rule is flagged for the approver."""
    out, by_key = [], {}
    for r in drafted:
        if not isinstance(r, dict) or r.get("kind") not in MERGE_KINDS:
            out.append(r)
            continue
        pg = r.get("patient_group") if isinstance(r.get("patient_group"), dict) else {}
        key = (r["kind"], pg.get("key"))
        if key not in by_key:
            by_key[key] = dict(r, _merged=1)
            out.append(by_key[key])
            continue
        m = by_key[key]
        m["_merged"] += 1
        for f in ("items", "excluded", "other_tests", "not_modelled", "source_nodes"):
            m[f] = list(m.get(f) or []) + [x for x in r.get(f) or [] if x not in (m.get(f) or [])]
        for f in ("conditions", "inherited_conditions", "exceptions", "subject_words"):
            a, b = spans_list(m.get(f)), spans_list(r.get(f))
            if a or b:
                m[f] = a + [x for x in b if x not in a]
        for f in ("indication", "applies_when", "list", "logic", "treatment_phase"):
            if not m.get(f) or m.get(f) == NOT_STATED:
                m[f] = r.get(f, m.get(f))
    return out


def build_rules(t: tr.Tree, g: dict, drafted: list[dict], routes: list[dict], entry: dict, start_n: dict) -> list[dict]:
    """Every drafted rule of a group, converted and compiled, with its review record."""
    out = []
    drafted = merge_same(drafted)
    for i, r in enumerate(drafted):
        try:
            ir, flags, rec = convert(t, g, r, routes)
            if r.get("_merged", 1) > 1:
                flags.add("merge", f"{r['_merged']} drafted {r['kind']} rules for one patient group were merged into "
                                   f"one; the approver checks that they are one rule")
        except Exception as ex:   # a malformed draft is a flag on the group, never a stopped run
            fl = Flags()
            fl.add("fill", f"the drafted rule could not be read ({type(ex).__name__}: {str(ex)[:160]})")
            out.append({"rule": None, "group": g, "flags": fl, "rec": {}, "drafted": r})
            continue
        if ir is None:
            out.append({"rule": None, "group": g, "flags": flags, "rec": rec, "drafted": r})
            continue
        if "program" in ir:
            out.append({"program": ir["program"], "group": g, "flags": flags, "rec": rec, "drafted": r})
            continue
        pgk = rec.get("patient_group")
        why = None
        if pgk and pgk.startswith("esa_"):
            # set aside only when code finds the group's own words in the cited nodes or their headings
            txt = " ".join(normalise(" ".join([t.by_id[n]["text"]] + (t.by_id[n].get("headings") or [])))
                           for n in rec["source_nodes"] if n in t.by_id)
            if pgk in scope_list.OUT and scope_list._hit(pgk, txt):
                why = scope_list.reason_text(pgk)
            else:
                flags.add("scope", f"patient group {pgk} is not supported by the cited words; the rule is kept")
        if r.get("kind") == "decision_timeframe" and str(g.get("about")) not in ("vs:all-drugs",):
            # a deadline that is not for a Part B drug is out of scope
            txt = " ".join(t.by_id[n]["text"] for n in rec["source_nodes"] if n in t.by_id)
            if not re.search(r"Part B drug", txt, re.I):
                why = scope_list.reason_text("items_services_timeframe")
        if why:
            out.append({"rule": None, "set_aside": why, "group": g, "flags": flags, "rec": rec, "drafted": r})
            continue
        q = quote_of(t, rec["source_nodes"], flags)
        if q is None:
            flags.add("quote", "no cited node is in the saved PDF's text: the rule has no quote")
            out.append({"rule": None, "group": g, "flags": flags, "rec": rec, "drafted": r})
            continue
        sec, item = section_item(t, rec["source_nodes"][0])
        subs = subjects(t, r, r["kind"], g, rec.get("payload") or {}, flags)
        if not subs:
            out.append({"rule": None, "group": g, "flags": flags, "rec": rec, "drafted": r})
            continue
        for subj in subs:
            x = dict(ir, subject=subj, page=q["locator"]["page"], quote=q["quote"])
            if sec:
                x["section"] = sec
            if item:
                x["item"] = item
            if q.get("quote_continued"):
                x["quote_continued"] = q["quote_continued"]
            slug = compiler.subject_slug(subj)
            n = start_n.get(slug, 0)
            start_n[slug] = n + 1
            rule, notes = compiler.compile_rule(x, entry, t.sid, n)
            rule["locator"] = {**q["locator"], **{k: v for k, v in rule["locator"].items() if k != "page"}}
            if r["kind"] == "documentation_requirement" and not rule["payload"].get("applies_when"):
                rule["payload"].pop("applies_when", None)
            out.append({"rule": rule, "group": g, "flags": Flags(flags), "rec": rec, "notes": notes, "drafted": r})
    return out


# --- the file's entry and codes ---------------------------------------------------------------------------------------------

def entry_for(sid: str, flags_out: list) -> dict:
    entry, mflags = compiler.entry_from_metadata(sid, metadata.compute(sid))
    a = entry["authority"]
    if not a.get("key"):
        a["key"] = f"{(a.get('issuer') or 'src').upper()}-{sid.upper()}"
        flags_out.append({"layer": "metadata", "field": "authority.key",
                          "message": f"authority.key {a['key']} is not stated in the document; set from the manifest id, the approver checks it"})
    if not a.get("kind") and sid.startswith("mcd-lcd-"):   # no "LCD ID" line in the header: an LCD by its manifest id
        a["kind"] = "lcd"
        flags_out.append({"layer": "metadata", "field": "authority.kind",
                          "message": "authority.kind lcd is not stated in the document header; set from the manifest id, the approver checks it"})
    if not a.get("citation"):
        a["citation"] = a.get("title") or MANIFEST[sid]["title"]
        flags_out.append({"layer": "metadata", "field": "authority.citation",
                          "message": "authority.citation is not stated as a citation; the document title is used"})
    for f in mflags:
        flags_out.append({"layer": "metadata", "field": f["field"], "message": f"{f['field']}: {f['note']}"})
    if not (entry.get("edition") or {}).get("quote"):
        flags_out.append({"layer": "metadata", "field": "edition.valid_from", "message": "the edition date could not be computed"})
    return entry


def file_codes(t: tr.Tree) -> dict | None:
    """The in-scope HCPCS codes of the document's code lists (code, not the model), with a quote from the saved PDF."""
    rows = [r for c in t.code_lists.values() if c["system"] == "HCPCS" for r in c["rows"] if r["code"] in scope_list.CODES]
    if not rows:
        return None
    seen, lst = set(), []
    for r in rows:
        if r["code"] not in seen:
            seen.add(r["code"])
            lst.append({"code": f"HCPCS|{r['code']}", "display": r["description"], "row_id": r["row_id"]})
    ps = [normalise(p) for p in pages(t.file)]
    first = lst[0]["code"].split("|")[1]
    for i, p in enumerate(ps):
        k = p.find(first)
        if k >= 0:
            end = min(len(p), k + 120)
            sp = p.rfind(" ", k, end)
            q = p[k:sp if sp > k + 5 else end].strip()
            cl = next(c for c in t.code_lists.values() if any(r["code"] == first for r in c["rows"]))
            return {"list": lst, "page": i + 1, "quote": q, "code_list": cl["id"], "heading": cl["heading"]}
    return {"list": lst, "page": None, "quote": None, "code_list": None, "heading": None}
