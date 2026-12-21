"""Automated checks on drafted rule files (spec section 7.1, step 4, and the extraction safeguards).

Run before a rule file can be approved or loaded:

    python -m kanini_context.curation.checks            # all files in kanini_context/rules/
    python -m kanini_context.curation.checks FILE ...   # selected files

Checks, per file:
  quote      every quote appears, word for word after whitespace and dash normalisation, at the page
             (or the column band of the page) its locator names
  numbers    every threshold, hour count and code in a rule appears in that rule's quote, or in the
             located list it points to
  negation   a quote that says "not required" or "exempt" cannot produce required = true
  schema     every payload fits its rule kind's JSON Schema in the registry; every condition and test
             names a registered fact or data element
  codes      every HCPCS-shaped code on a cited page is drafted, or on the file's not_drafted list with a reason
  logic      the wording of the quote (and the two sentences after it on the page) agrees with the structured
             rule: comparators, "and" against "or", exceptions, units, lookback periods, and standard against
             expedited hours ("expedited" in a timeframe quote, or in its section title, means expedited_hours)
  operators  every test op and condition op is one the database's evaluator knows (db/api.sql, db/resolver.sql)
Drafts only (review.status "draft"): every in-scope code (ingest/scope.json) anywhere in the document is drafted or on
not_drafted with a reason, not only codes on the cited pages; and every drafted rule outside the scope list is a
warning for the approver (over-drafting).
A failed check exits non-zero and the file cannot be loaded. The logic check blocks drafts (review.status "draft",
the ingestion agent's output); on any other file it only warns, so the approved release still builds, and the
warning names the rule for its approver (approve.py shows it before asking).
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import jsonschema

from .pdftext import RAW, locate_text, normalise, pages, pdftotext_pages
from kanini_context.ingest import scope as scope_list   # the scope list and the whole-document scan (drafts only)

ROOT = Path(__file__).resolve().parents[1]
RULES = ROOT / "rules"
MANIFEST = {m["source_id"]: m for m in json.loads((ROOT / "sources" / "manifest.json").read_text(encoding="utf-8"))}
REGISTRY = (ROOT / "db" / "registry.sql").read_text(encoding="utf-8")

NEGATION_RE = re.compile(r"\b(not required|no prior authorization|is not required|exempt)\b", re.I)
HCPCS = re.compile(r"\b[A-V]\d{4}\b")


def _registry_kinds() -> dict[str, dict]:
    """Rule kind payload schemas, read from registry.sql so the checks need no database."""
    kinds = {}
    for m in re.finditer(r"\('([a-z_]+)',(?:NULL|'[a-z_]+'),'[a-z_]+','[a-z_]+','[a-z]+',(?:NULL|'\{[^']*\}'),\s*'(\{.*?\})',1\)",
                         REGISTRY, flags=re.S):
        kinds[m.group(1)] = json.loads(m.group(2))
    return kinds


def _registry_names(table: str) -> set[str]:
    if table == "fact":
        block = REGISTRY.split("INSERT INTO kc_meta.fact_type VALUES", 1)[1].split(";", 1)[0]
        return set(re.findall(r"^\s*\('([a-z_0-9]+)'", block, flags=re.M))
    block = REGISTRY.split("INSERT INTO kc_core.data_element", 1)[1].split(";\n", 1)[0]
    return set(re.findall(r"kc_core\.eid\('data_element','([^']+)'\)", block))


def _state_names() -> dict[str, str]:
    return dict(re.findall(r"\('([A-Z]{2})','([A-Z][a-z][A-Za-z ]*)'\)", REGISTRY))   # state names, not region pairs


def _sql_ops() -> tuple[list[str], list[str]]:
    """The test ops kc_api.evaluate_requirements knows (db/api.sql; any other is an 'unsupported test', unknown) and
    the condition ops kc_api.eval_conditions knows (db/resolver.sql)."""
    api = (ROOT / "db" / "api.sql").read_text(encoding="utf-8")
    body = api.split("FUNCTION kc_api.evaluate_requirements", 1)[1].split("$$;", 1)[0]
    tests = []
    for m in re.finditer(r"v_op\s+IN\s*\(([^)]*)\)|v_op\s*=\s*'([a-z_]+)'", body):
        tests += re.findall(r"'([a-z_]+)'", m.group(1)) if m.group(1) else [m.group(2)]
    res = (ROOT / "db" / "resolver.sql").read_text(encoding="utf-8")
    cbody = res.split("FUNCTION kc_api.eval_conditions", 1)[1].split("$$;", 1)[0]
    return list(dict.fromkeys(tests)), list(dict.fromkeys(re.findall(r"WHEN\s+'([a-z_]+)'\s+THEN", cbody)))


KINDS = _registry_kinds()
STATES = _state_names()
FACTS = _registry_names("fact")
ELEMENTS = _registry_names("element")
TEST_OPS, CONDITION_OPS = _sql_ops()
if not (len(TEST_OPS) >= 6 and {"in", "not_in"} <= set(CONDITION_OPS)):
    raise SystemExit(f"checks.py could not read the evaluator's operators: tests {TEST_OPS}, conditions {CONDITION_OPS}")
# The registry is read as text so the checks need no database; if its layout changes, stop rather than pass on nothing.
if not (len(KINDS) >= 7 and "coverage_criteria" in KINDS and len(FACTS) >= 7 and len(ELEMENTS) >= 5 and len(STATES) >= 10):
    raise SystemExit("checks.py could not read the registry from db/registry.sql (layout changed?): "
                     f"{len(KINDS)} rule kinds, {len(FACTS)} facts, {len(ELEMENTS)} data elements, {len(STATES)} states")


def concept_codes(concept: str) -> set[str]:
    """Every code a concept maps to, across the rule files (e.g. esa-ckd-nd: J0881, J0885, J0888, Q5106)."""
    out = set()
    for p in RULES.glob("*.json"):
        d = json.loads(p.read_text(encoding="utf-8"))
        for e in d.get("programs", [d]):
            for c in e.get("concepts", []):
                if c["key"] == concept:
                    out |= {m["code"].split("|", 1)[1] for m in c["maps"]}
    return out


QUOTE, NUMBERS, NEGATION, SCHEMA, CODES, LOGIC, SOURCE, REVIEW, SCOPE = (
    "quote", "numbers", "negation", "schema", "codes", "logic", "source", "review", "scope")


class Report:
    """errors block the file; warnings are shown but do not block (the logic check on an approved file);
    findings keeps (check, level, message) for every error and warning, so a caller can tell which check fired."""
    def __init__(self, name: str):
        self.name, self.errors, self.warnings, self.notes, self.findings = name, [], [], [], []

    def err(self, msg: str, check: str = "other"):
        self.errors.append(msg)
        self.findings.append((check, "error", msg))

    def warn(self, msg: str, check: str = "other"):
        self.warnings.append(msg)
        self.findings.append((check, "warning", msg))

    def note(self, msg: str):
        self.notes.append(msg)

    def checks_fired(self) -> set[str]:
        return {c for c, _, _ in self.findings}


def check_quote(rep: Report, file_name: str, locator: dict, quote: str, what: str) -> str:
    """The quote must be in the located text. Returns the located text (normalised)."""
    located = normalise(locate_text(file_name, locator))
    if normalise(quote) in located:
        return located
    # the second reader: a quote passes if it is on the located page as pdftotext reads it (pdfplumber can drop or
    # misplace a word, as on page 10 of the saved A58982 article)
    second = pdftotext_pages(file_name)
    pg = locator.get("page")
    if second and pg and 0 < pg <= len(second) and normalise(quote) in normalise(second[pg - 1]):
        return located
    elsewhere = [i + 1 for i, t in enumerate(pages(file_name)) if normalise(quote) in normalise(t)]
    hint = f" (found on page {elsewhere})" if elsewhere else " (not found anywhere in the document)"
    rep.err(f"{what}: quote not at page {locator.get('page')}{' band ' + str(locator['band']) if 'band' in locator else ''}{hint}: {quote[:90]!r}", QUOTE)
    return located


def _numbers(obj) -> list[str]:
    out = []
    if isinstance(obj, bool):
        return out
    if isinstance(obj, (int, float)):
        out.append(f"{obj:g}")
    elif isinstance(obj, dict):
        for k, v in obj.items():
            if k not in ("unit",):
                out += _numbers(v)
    elif isinstance(obj, list):
        for v in obj:
            out += _numbers(v)
    return out


def check_operators(rep: Report, rule: dict, blocking: bool):
    """Every test op and condition op must be one the database's evaluator knows; any other can never be met
    (the evaluator answers 'unsupported test', unknown). Blocks a draft; on any other file a warning for its approver."""
    key = rule["rule_key"]
    flag = (lambda m: rep.err(f"{key}: {m}", SCHEMA)) if blocking else (lambda m: rep.warn(f"{key}: {m}", SCHEMA))
    for rq in rule.get("requirements", []):
        op = (rq.get("test") or {}).get("op")
        if op not in TEST_OPS:
            flag(f"requirement {rq.get('element')} test op {op!r} is not one the database knows ({', '.join(TEST_OPS)})")
    for c in rule.get("conditions") or []:
        if c.get("op") not in CONDITION_OPS:
            flag(f"condition on {c.get('fact')} uses op {c.get('op')!r}, not one the database knows ({', '.join(CONDITION_OPS)})")


def check_rule(rep: Report, src: dict, rule: dict, located_codes: set[str], blocking: bool = False):
    f = src["file"]
    key = rule["rule_key"]
    check_operators(rep, rule, blocking)
    located = check_quote(rep, f, rule["locator"], rule["quote"], key)
    q = normalise(rule["quote"])
    for extra in ("row_statement", "code_cell"):
        if extra in rule["locator"]:
            loc = rule["locator"][extra]
            check_quote(rep, f, loc, loc["quote"], f"{key} {extra}")
            q += " " + normalise(loc["quote"])
    if "quote_continued" in rule:
        loc = rule["quote_continued"]
        check_quote(rep, f, loc, loc["quote"], f"{key} quote_continued")
        q += " " + normalise(loc["quote"])

    kind = rule["rule_kind"]
    if kind not in KINDS:
        rep.err(f"{key}: unknown rule kind {kind}", SCHEMA)
    else:
        try:
            jsonschema.validate(rule["payload"], KINDS[kind])
        except jsonschema.ValidationError as e:
            rep.err(f"{key}: payload does not fit {kind}: {e.message}", SCHEMA)

    for c in rule.get("conditions", []):
        if c["fact"] not in FACTS:
            rep.err(f"{key}: condition uses unregistered fact {c['fact']}", SCHEMA)

    # numbers in the payload and in requirement tests must be in the quote (or the located list)
    nums = _numbers({k: v for k, v in rule["payload"].items() if k in ("standard_hours", "expedited_hours")})
    for rq in rule.get("requirements", []):
        if rq["element"] not in ELEMENTS:
            rep.err(f"{key}: requirement uses unregistered data element {rq['element']}", SCHEMA)
        nums += _numbers(rq["test"].get("value"))
        if "by" in rq["test"] and rq["test"]["by"] not in FACTS:
            rep.err(f"{key}: a limit set per {rq['test']['by']} needs that fact registered")
    list_text = q
    for rq in rule.get("requirements", []):
        if "list_locator" in rq:
            ll = rq["list_locator"]
            list_text += " " + normalise(" ".join(pages(f)[ll["page"] - 1: ll["page"] + 1]))
    for rq in rule.get("requirements", []):
        v = rq["test"].get("value")
        for code in ([v] if isinstance(v, str) else v if isinstance(v, list) else []):
            if isinstance(code, str) and code not in list_text:
                rep.err(f"{key}: code {code} in a test is not in the quote or its located list", NUMBERS)
    for n in nums:
        if not re.search(rf"(?<![\d.]){re.escape(n)}(?![\d])", q):
            rep.err(f"{key}: number {n} is not in the quote", NUMBERS)

    if NEGATION_RE.search(q) and rule["payload"].get("required") is True:
        rep.err(f"{key}: the quote states a negation but the rule says required = true", NEGATION)

    if rule.get("basis") == "interpreted" and rule.get("mapping_confidence") is None:
        rep.err(f"{key}: an interpreted rule needs a mapping confidence", SCHEMA)

    located_codes.update(HCPCS.findall(located))


# --- logic: the wording of the quote against the structured rule ------------------------------------------------
# Comparator phrases, read backwards from the number they qualify (most specific first), and the two that follow it.
_COMPARATORS = [
    (r"(?:\bequal to or greater than|\bgreater than or equal to|\bat least|\bno less than|\bnot less than|>=)\s*$", "ge"),
    (r"(?:\bequal to or less than|\bless than or equal to|\bno more than|\bnot more than|\bup to|\bat most|<=)\s*$", "le"),
    (r"(?:\bless than|\blower than|\bbelow|\bunder|<)\s*$", "lt"),
    (r"(?:\bgreater than|\bhigher than|\babove|\bover|\bmore than|>)\s*$", "gt"),
]
_AFTER = [(r"^\s*(?:\S+\s+)?(?:or less|or lower|or below|or fewer)\b", "le"),
          (r"^\s*(?:\S+\s+)?(?:or more|or greater|or higher|or above)\b", "ge")]
OP_FAMILY = {"lt": "lt", "gt": "gt", "le": "le", "lte": "le", "ge": "ge", "gte": "ge"}
_UNIT = re.compile(r"^\s*-?\s*(mL/min/1\.73\s*m2|ml/min|g/dL|mg/dL|ng/mL|%|percent|days?|hours?|weeks?|months?|years?)\b|^\s*(%)",
                   re.I)
_OR, _AND = re.compile(r"\b(or|either|alternatively)\b", re.I), re.compile(r"\b(and|both)\b", re.I)
_EXCEPT = re.compile(r"\b(unless|except|however|provided that|other than|with the exception of)\b", re.I)
_LOOKBACK = re.compile(r"\b(?:within|in|during|over)\s+the\s+(?:past|last|previous|prior|preceding)\s+"
                       r"(?:(\d+|one|two|three|six|twelve)\s+)?(day|week|month|year)s?\b"
                       r"|\bwithin\s+(\d+)\s+(day|week|month|year)s?\b", re.I)
_WORDNUM = {"one": 1, "two": 2, "three": 3, "six": 6, "twelve": 12}
_DAYS = {"day": 1, "week": 7, "month": 30, "mon": 30, "year": 365}
# How a source names each data element, so a number can be tied to the element it belongs to.
ELEMENT_WORDS = {
    "LOINC|718-7": r"\b(?:hb|hgb|hemoglobin|haemoglobin)\b",
    "LOINC|4544-3": r"\b(?:hct|hematocrit|haematocrit)\b",
    "LOINC|98979-8": r"\b(?:e?gfr|glomerular filtration rate)\b",
    "LOINC|2164-2": r"\b(?:creatinine clearance|crcl)\b",
    "LOINC|2160-0": r"\b(?:serum creatinine|creatinine)\b(?! clearance)",
    "LOINC|2160-0|date": r"\b(?:serum creatinine|creatinine)\b(?! clearance)",
}
_STOP = {"that", "this", "with", "from", "have", "been", "were", "which", "their", "there", "these", "those", "such",
         "when", "where", "will", "shall", "must", "only", "also", "into", "under", "other", "than", "provided",
         "unless", "except", "however", "exception", "patient", "patients", "section", "paragraph", "following"}


def _element_units() -> dict[str, str]:
    block = REGISTRY.split("INSERT INTO kc_core.data_element", 1)[1].split(";\n", 1)[0]
    return {k: u for k, u in re.findall(
        r"kc_core\.eid\('data_element','([^']+)'\),'[^']*','[^']*',(?:NULL|'[^']*'),'[a-z]+',(?:NULL|'([^']*)')", block) if u}


ELEMENT_UNITS = _element_units()


def unit_key(u: str | None) -> str | None:
    if not u:
        return None
    u = re.sub(r"[\s{}_]", "", u.lower()).replace("percent", "%")
    return u[:-1] if u in ("days", "hours", "weeks", "months", "years") else u


def _days(n: int, unit: str) -> int:
    u = unit.lower()
    return n * (30 if u.startswith("mon") else _DAYS[u.rstrip("s")])


def lookback_days(text: str) -> int | None:
    m = re.match(r"\s*(\d+)\s*(day|week|mon|month|year)s?\b", text or "", re.I)
    return _days(int(m.group(1)), m.group(2)) if m else None


def _after_quote(file_name: str, locator: dict, quote: str) -> str:
    """The rest of the quote's sentence and the two sentences after it, on the cited page."""
    try:
        t = normalise(locate_text(file_name, locator))
    except Exception:   # the quote check reports an unreadable locator
        return ""
    i = t.find(normalise(quote))
    if i < 0:
        return ""
    parts = re.split(r"(?<=[.!?])\s+", t[i + len(normalise(quote)):], maxsplit=3)
    return " ".join(parts[:3])


def _anchors(q: str, rq: dict) -> list[tuple[int, int, int | None]]:
    """Where a requirement is stated in the quote: (start, end, number position) for each place found."""
    t = rq.get("test", {})
    v, el = t.get("value"), rq.get("element")
    out = []
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        num = re.compile(rf"(?<![\d.]){re.escape(f'{v:g}')}(?![\d])")
        words = ELEMENT_WORDS.get(el)
        for m in num.finditer(q):
            start = m.start()
            if words:
                kws = list(re.finditer(words, q[max(0, m.start() - 70):m.start()], re.I))
                if not kws:
                    continue
                start = max(0, m.start() - 70) + kws[-1].start()
            u = _UNIT.match(q[m.end():])
            out.append((start, m.end() + (u.end() if u else 0), m.start()))
    elif isinstance(v, str) and v in q:
        out.append((q.index(v), q.index(v) + len(v), None))
    elif isinstance(v, list):
        pos = [(q.index(c), q.index(c) + len(c)) for c in v if isinstance(c, str) and c in q]
        if pos:
            out.append((min(p[0] for p in pos), max(p[1] for p in pos), None))
    elif el in ELEMENT_WORDS:
        out += [(m.start(), m.end(), None) for m in re.finditer(ELEMENT_WORDS[el], q, re.I)][:1]
    return out


_EXPEDITED = re.compile(r"\bexpe-?\s?dited\b", re.I)   # not "expeditiously", which both kinds of deadline use
_STANDARD = re.compile(r"\bstandard\b", re.I)


def _speed(text: str) -> str | None:
    e, s = bool(_EXPEDITED.search(text or "")), bool(_STANDARD.search(text or ""))
    return "expedited" if e and not s else "standard" if s and not e else None


def check_logic(rep: Report, file_name: str, rule: dict, siblings: list[dict], blocking: bool):
    """Comparators, and/or, exceptions, units and lookbacks: the quote's wording against the structured rule."""
    key = rule["rule_key"]
    flag = (lambda m: rep.err(f"{key}: logic: {m}", LOGIC)) if blocking else (lambda m: rep.warn(f"{key}: logic: {m}", LOGIC))
    q = normalise(rule["quote"])
    for extra in (rule.get("quote_continued"),):
        if extra:
            q += " " + normalise(extra["quote"])
    after = _after_quote(file_name, rule["locator"], rule["quote"])
    reqs = rule.get("requirements", [])
    payload = rule.get("payload", {})

    # 1. comparators and 4. units, for every numeric test
    anchors = {}
    for i, rq in enumerate(reqs):
        anchors[i] = _anchors(q, rq)
        t = rq.get("test", {})
        fam = OP_FAMILY.get(t.get("op"))
        if fam is None or not isinstance(t.get("value"), (int, float)):
            continue
        said = set()
        units_said = set()
        for start, end, npos in anchors[i]:
            before = q[start:npos]
            num_end = npos + len(f"{t['value']:g}")
            for pat, op in _COMPARATORS:
                if re.search(pat, before, re.I):
                    said.add(op)
                    break
            for pat, op in _AFTER:
                if re.match(pat, q[num_end:num_end + 40], re.I):
                    said = (said - {"lt", "gt"}) | {op}
            u = _UNIT.match(q[num_end:])
            if u:
                units_said.add(unit_key(u.group(1) or u.group(2)))
        if said and fam not in said:
            flag(f"{rq['element']} test is {t['op']} {t['value']:g}, but the quote says {'/'.join(sorted(said))} "
                 f"({'less than' if 'lt' in said else 'at most' if 'le' in said else 'greater than' if 'gt' in said else 'at least'})")
        rule_unit = unit_key(t.get("unit")) or unit_key(ELEMENT_UNITS.get(rq["element"]))
        reg_unit = unit_key(ELEMENT_UNITS.get(rq["element"]))
        if t.get("unit") and reg_unit and unit_key(t["unit"]) != reg_unit:
            flag(f"{rq['element']} test unit {t['unit']} differs from the registered unit {ELEMENT_UNITS[rq['element']]}")
        if units_said and rule_unit and rule_unit not in units_said:
            flag(f"{rq['element']} unit {t.get('unit') or ELEMENT_UNITS.get(rq['element'])} differs from the quote's "
                 f"{'/'.join(sorted(units_said))}")
    for k, word in (("standard_hours", "hour"), ("expedited_hours", "hour"), ("days", "day")):
        v = payload.get(k)
        if isinstance(v, int):
            said = {unit_key(u.group(1)) for m in re.finditer(rf"(?<![\d.]){v}(?![\d])", q)
                    if (u := _UNIT.match(q[m.end():])) and u.group(1)}
            if said and word not in said:
                flag(f"{k} {v}: the quote gives {v} in {'/'.join(sorted(said))}")

    # 6. standard against expedited: "expedited" in a timeframe quote means expedited_hours, "standard" standard_hours.
    # When the quote names neither, the section's own title (the manifest title of a one-section source) decides.
    if rule.get("rule_kind") == "decision_timeframe":
        which = _speed(q)
        if which is None:
            which = _speed(next((m["title"] for m in MANIFEST.values() if m["file"] == file_name), ""))
        if which == "expedited" and "standard_hours" in payload and "expedited_hours" not in payload:
            flag(f"the quote (or its section) is about an expedited decision, but the rule sets standard_hours "
                 f"{payload['standard_hours']}: expected expedited_hours")
        if which == "standard" and "expedited_hours" in payload and "standard_hours" not in payload:
            flag(f"the quote (or its section) is about a standard decision, but the rule sets expedited_hours "
                 f"{payload['expedited_hours']}: expected standard_hours")

    # 2. and / or between consecutive criteria, and "any of" / "all of" for the whole list
    def joined(a: dict, b: dict) -> str:
        return a.get("logic", "all") if a.get("group") == b.get("group") else payload.get("logic", "all")
    placed = sorted(((a[0][0], a[0][1], i) for i, a in anchors.items() if a), key=lambda x: x[0])
    for (s1, e1, i1), (s2, e2, i2) in zip(placed, placed[1:]):
        if s2 < e1 or reqs[i1].get("element") == reqs[i2].get("element"):
            continue
        tail = " ".join(q[e1:s2].split()[-4:])
        o, a = _OR.search(tail), _AND.search(tail)
        word = (o if not a or (o and o.start() > a.start()) else a)
        if not word:
            continue
        lg = joined(reqs[i1], reqs[i2])
        if word is o and lg == "all":
            flag(f"the quote joins {reqs[i1]['element']} and {reqs[i2]['element']} with '{word.group(1)}', but the rule requires both")
        if word is a and lg == "any":
            flag(f"the quote joins {reqs[i1]['element']} and {reqs[i2]['element']} with '{word.group(1)}', but the rule accepts either")
    if reqs:
        overall = reqs[0].get("logic", "all") if len({r.get("group") for r in reqs}) == 1 else payload.get("logic", "all")
        if re.search(r"\b(?:any|one) of the (?:following|criteria|conditions|below)\b", q, re.I) and overall == "all":
            flag("the quote asks for any one of the criteria, but the rule requires all of them")
        if re.search(r"\ball of the (?:following|criteria|conditions|below)\b", q, re.I) and overall == "any":
            flag("the quote asks for all of the criteria, but the rule accepts any one")

    # 3. exceptions in the quote or the two sentences after it need a matching condition, exemption or note
    cover = json.dumps([rule.get("conditions", []), payload, rule.get("scope", {}),
                        [{"q": s.get("quote"), "c": s.get("conditions")} for s in siblings
                         if s is not rule and s.get("rule_kind") == "exemption"]]).lower()
    for m in _EXCEPT.finditer(q + " " + after):
        clause = re.split(r"(?<=[.!?;])\s", (q + " " + after)[m.end():], maxsplit=1)[0][:200]
        words = {w for w in re.findall(r"[a-z]{4,}", clause.lower()) if w not in _STOP}
        if words and not any(w[:6] in cover for w in words):
            flag(f"'{m.group(1)}' {clause[:80]!r} has no matching condition, exemption or not_modelled note")

    # 5. lookbacks: "within the past month" must be a lookback on the matching requirement
    for m in _LOOKBACK.finditer(q):
        n = m.group(1) or m.group(3)
        unit = m.group(2) or m.group(4)
        days = _days(int(n) if n and n.isdigit() else _WORDNUM.get((n or "one").lower(), 1), unit)
        near = [i for i, a in anchors.items() if a and any(0 <= m.start() - s <= 120 for s, _, _ in a)]
        cands = [reqs[i] for i in near] or reqs
        with_lb = [r for r in cands if r.get("lookback")]
        if not with_lb:
            flag(f"the quote says '{m.group(0)}' but no matching requirement has a lookback")
        elif all(abs((lookback_days(r["lookback"]) or 0) - days) > max(1, days // 30) for r in with_lb):
            flag(f"the quote says '{m.group(0)}' but the lookback is {', '.join(r['lookback'] for r in with_lb)}")


def is_draft(d: dict) -> bool:
    """A draft: review.status "draft" (the ingestion agent's output). The logic check blocks a draft. On any other
    file (approved, or curated and waiting for its approver) it warns, and approve.py shows the warning."""
    return d.get("review", {}).get("status") == "draft"


def check_file(path: Path) -> Report:
    d = json.loads(path.read_text(encoding="utf-8"))
    rep = Report(path.name)
    blocking = is_draft(d)   # the logic check blocks drafts and only warns on other files (shown to the approver)
    entries = d["programs"] if "programs" in d else [d]
    drafted: set[str] = set()
    located_codes: set[str] = set()
    doc_codes: dict[str, set] = {}
    for e in entries:
        src = MANIFEST[e["source_id"]]
        f = src["file"]
        ed = e["edition"]
        if not src.get("sha256"):
            rep.note(f"{e['authority']['key']}: source copy not saved yet; registered as unscreened until it is recorded")
            continue
        if not (RAW / f).exists():
            rep.err(f"{e['authority']['key']}: {f} is recorded but not in sources/raw; put it there with sources.place FOLDER", SOURCE)
            continue
        if e.get("codes_source_id"):
            # a closed-list screen is checked against the program's own code list: no code of a screened concept may be on it
            cl = MANIFEST[e["codes_source_id"]]
            if not cl.get("sha256"):
                rep.note(f"{e['authority']['key']}: code list {cl['file']} not saved yet; the program stays unscreened until it is recorded")
            elif not (RAW / cl["file"]).exists():
                rep.err(f"{e['authority']['key']}: code list {cl['file']} is recorded but not in sources/raw; put it there with sources.place FOLDER", SOURCE)
            else:
                listed = normalise(" ".join(pages(cl["file"])))
                for sc in d.get("screens", []):
                    for code in concept_codes(sc["concept"]):
                        if re.search(rf"\b{re.escape(code)}\b", listed):
                            rep.err(f"{e['authority']['key']}: {code} ({sc['concept']}) is on the program's code list {cl['file']}; the screen finding does not hold", CODES)
        if e["authority"]["kind"] == "pa_program":
            # a closed-list program's places must be stated in its quoted text, since "not required" rests on them
            text = " ".join(x for x in (ed["quote"], e.get("list_quote", {}).get("quote", ""),
                                        e.get("bindings_locator", {}).get("quote", "")) if x)
            for b in e["bindings"]:
                j = b.get("jurisdiction")
                if j and j != "US" and STATES.get(j, j) not in text:
                    rep.err(f"{e['authority']['key']}: binding to {j} ({STATES.get(j, j)}) is not in the program's quoted text", QUOTE)
        if blocking and not ed.get("quote"):   # a drafted edition with no quote: its date was not found in the document
            rep.warn(f"{e['authority']['key']} edition: no quote; the edition date was not found in the document, the approver checks it", QUOTE)
        else:
            check_quote(rep, f, ed["locator"], ed["quote"], f"{e['authority']['key']} edition")
        if "list_quote" in e:
            check_quote(rep, f, e["list_quote"]["locator"], e["list_quote"]["quote"], f"{e['authority']['key']} list")
        if "bindings_locator" in e:
            check_quote(rep, f, e["bindings_locator"], e["bindings_locator"]["quote"], f"{e['authority']['key']} bindings")
        if "codes" in e:
            cq = check_quote(rep, f, e["codes_locator"], e["codes_quote"], "codes") and normalise(e["codes_quote"])
            for c in e["codes"]:
                code = c["code"].split("|", 1)[1]
                drafted.add(code)
                if code not in cq:
                    rep.err(f"code {code} is not in the codes quote", CODES)
        for ep in e.get("endpoints", []):
            check_quote(rep, f, ep["locator"], ep["quote"], f"endpoint {ep['key']}")
        for r in e.get("rules", []):
            for v in r.get("subject", {}).values():
                if isinstance(v, str) and "|" in v:
                    drafted.add(v.split("|", 1)[1])
            check_rule(rep, src, r, located_codes, blocking)
            check_logic(rep, f, r, e.get("rules", []), blocking)
            if r.get("rule_kind") == "exemption" and not r.get("conditions"):
                # an exemption with no condition exempts every request for its subject
                (rep.err if blocking else rep.warn)(f"{r['rule_key']}: logic: an exemption with no condition exempts every "
                                                    f"request; the quote's condition (for example the encounter type) is missing", LOGIC)
            if blocking:   # a draft: every rule outside the scope list is shown to the approver (over-drafting)
                same = [x for x in e.get("rules", []) if x.get("rule_kind") == "coverage_criteria"
                        and x.get("subject") == r.get("subject") and x.get("conditions") == r.get("conditions")]
                if r.get("rule_kind") == "coverage_criteria" and len(same) > 1 and same[0] is not r:
                    rep.warn(f"{r['rule_key']}: scope: a second coverage rule for the same concept and conditions as "
                             f"{same[0]['rule_key']}; the scope list has one rule per indication", SCOPE)
                why = scope_list.rule_out_of_scope(r)
                if why:
                    rep.warn(f"{r['rule_key']}: scope: drafted rule is outside the scope list "
                             f"({scope_list.reason_text(why)}); the approver decides whether it belongs", SCOPE)
        if blocking:   # a draft: every in-scope code anywhere in the document, not only on the cited pages
            for code, pgs in scope_list.scan(f)["codes"].items():
                doc_codes.setdefault(code, set()).update(pgs)
    if "screens" in d:
        for s in d["screens"]:
            if not s.get("finding"):
                rep.err("a closed-list screen needs a reviewer finding", SCHEMA)
    # completeness (spec 7.1): a code on a cited page is drafted, or on the file's reviewed exclusion list with a reason
    nd = d.get("not_drafted", {})
    if nd.get("codes") and not nd.get("reason"):
        rep.err("not_drafted needs a reason", CODES)
    missing = sorted(located_codes - drafted - set(nd.get("codes", [])))
    if missing:
        rep.err(f"{len(missing)} codes on the cited pages are neither drafted nor in not_drafted: {', '.join(missing)}", CODES)
    whole = sorted(set(doc_codes) - drafted - set(nd.get("codes", [])) - set(missing))
    if whole:
        rep.err(f"{len(whole)} in-scope codes found in the document are neither drafted nor in not_drafted: "
                + ", ".join(f"{c} (page {', '.join(map(str, sorted(doc_codes[c])))})" for c in whole), CODES)
    if nd.get("codes"):
        rep.note(f"{len(nd['codes'])} codes on the cited pages are listed as not drafted ({nd['reason'][:60]}...)")
    rv = d["review"]
    n = len({x for x in rv.get("reviewed_by", []) if x})
    if n == 0:
        rep.note("not yet approved: reviewed_by is empty (curation/approve.py)")
    elif n == 1 and not rv.get("review_exception"):
        rep.err("one reviewer needs a recorded review_exception; two different reviewers are the rule", REVIEW)
    return rep


def main(argv: list[str]) -> int:
    files = [Path(a) for a in argv] or sorted(RULES.glob("*.json"))
    failed = 0
    for p in files:
        rep = check_file(p)
        status = "FAIL" if rep.errors else "ok"
        print(f"{status:4}  {rep.name}")
        for m in rep.errors:
            print(f"      error: {m}")
        for m in rep.warnings:
            print(f"      warn:  {m} (approved file: for its approver to review)")
        for m in rep.notes:
            print(f"      note:  {m}")
        failed += bool(rep.errors)
    print(f"\n{len(files) - failed} of {len(files)} files pass")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
