"""Part D: code turns words into values. The model points at words; this module converts them, or says it cannot.

Written from the registry (db/registry.sql: data elements and their units, facts and their allowed values, the
evaluator's operators) and plain English. Not from any approved rule file. A span the dictionary cannot convert is
returned as a failure, and the caller flags it; nothing is guessed.

Also the kind-from-wording list (Part E): phrases that rule out a rule kind.
"""
from __future__ import annotations

import re

from kanini_context.curation.checks import ELEMENT_UNITS, ELEMENTS, REGISTRY, STATES
from kanini_context.ingest.schema import FACT_VALUES


class NoConversion(ValueError):
    """The words cannot be turned into a value by the dictionary: a flag for the approver, never a guess."""


def _n(s: str | None) -> str:
    return re.sub(r"\s+", " ", (s or "").replace("≤", "<=").replace("≥", ">=")).strip()


# --- comparators ---------------------------------------------------------------------------------------------------
# Most specific first. The evaluator's ops: lt, lte, gt, gte (db/api.sql).
COMPARATORS = [
    (r"(?:equal to or greater than|greater than or equal to|at least|no less than|not less than|or more|or greater|"
     r"or higher|or above|minimum of|>=|=>)", "gte"),
    (r"(?:equal to or less than|less than or equal to|no more than|not more than|not to exceed|at most|or less|"
     r"or lower|or below|or fewer|up to|maximum of|<=|=<)", "lte"),
    (r"(?:less than|lower than|below|under|fewer than|<)", "lt"),
    (r"(?:greater than|higher than|more than|above|over|exceeds?|>)", "gt"),
]


def comparator(span: str | None) -> str:
    t = _n(span).lower()
    if not t:
        raise NoConversion("no comparator words")
    hits = [op for pat, op in COMPARATORS if re.search(pat, t)]
    if not hits:
        raise NoConversion(f"no comparator in {span!r}")
    return hits[0]


# --- numbers, units, codes -------------------------------------------------------------------------------------------
NUMBER = re.compile(r"(?<![\w.])(\d+(?:\.\d+)?)(?![\d])")
WORD_NUM = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
            "ten": 10, "twelve": 12, "fourteen": 14, "thirty": 30}


def number(span: str | None) -> float | int:
    t = _n(span)
    m = NUMBER.findall(t)
    if len(m) != 1:
        w = [WORD_NUM[x] for x in re.findall(r"[a-z]+", t.lower()) if x in WORD_NUM]
        if len(m) == 0 and len(w) == 1:
            return w[0]
        raise NoConversion(f"{'no number' if not m else 'more than one number'} in {span!r}")
    v = float(m[0])
    return int(v) if v.is_integer() else v


# Units by pattern, to the registry's unit codes (UCUM, as db/registry.sql writes them).
UNITS = [
    (r"m[lL]\s*/\s*min\s*/\s*1\.73\s*m(?:2|²|\^2)?", "mL/min/{1.73_m2}"),
    (r"m[lL]\s*/\s*min", "mL/min"),
    (r"g(?:m)?\s*/\s*d[lL]", "g/dL"),
    (r"mg\s*/\s*d[lL]", "mg/dL"),
    (r"%|percent", "%"),
]


def unit(span: str | None) -> str:
    t = _n(span)
    for pat, u in UNITS:
        if re.search(pat, t):
            return u
    raise NoConversion(f"no unit pattern matches {span!r}")


ICD10 = re.compile(r"(?<![A-Z0-9.])([A-TV-Z]\d[0-9A-Z](?:\.[0-9A-Z]{1,4})?)(?![0-9A-Z])")
HCPCS = re.compile(r"(?<![A-Z0-9])([A-V]\d{4})(?![0-9])")


def icd_codes(span: str | None) -> list[str]:
    return list(dict.fromkeys(ICD10.findall(_n(span))))


def hcpcs_codes(span: str | None) -> list[str]:
    return list(dict.fromkeys(HCPCS.findall(_n(span))))


# --- data elements -----------------------------------------------------------------------------------------------------
# How a document names each registered lab element (plain English and common abbreviations).
ELEMENT_WORDS = [
    (r"\bcreatinine clearance\b|\bCrCl\b", "LOINC|2164-2"),
    (r"\b(?:e?GFR|glomerular filtration rate)\b", "LOINC|98979-8"),
    (r"\b(?:Hb|Hgb|hemoglobin|haemoglobin)\b", "LOINC|718-7"),
    (r"\b(?:HCT|Hct|hematocrit|haematocrit)\b", "LOINC|4544-3"),
    (r"\b(?:serum )?creatinine\b", "LOINC|2160-0"),
]
CKD_ICD = re.compile(r"^(?:N18\.|I12\.|I13\.)")   # ICD-10-CM chronic kidney disease, hypertensive CKD (chapter N18, I12, I13)


def _registry_names() -> dict[str, str]:
    block = REGISTRY.split("INSERT INTO kc_core.data_element", 1)[1].split(";\n", 1)[0]
    return dict(re.findall(r"kc_core\.eid\('data_element','([^']+)'\),'([^']*)'", block))


ELEMENT_NAMES = _registry_names()


def _words(s: str) -> set[str]:
    stop = {"the", "of", "a", "an", "at", "to", "or", "and", "with", "each", "for", "least", "most", "in", "on"}
    return {w for w in re.findall(r"[a-z0-9]+", s.lower()) if w not in stop and len(w) > 1}


def element(element_span: str | None, value_span: str | None = None, has_lookback: bool = False,
            has_number: bool = False) -> str:
    """The registered data element a test is about, from the words that name it (and the value it is tested against:
    diagnosis codes name a diagnosis element)."""
    t = _n(element_span)
    codes = icd_codes(value_span) or icd_codes(t)
    if codes and not re.search(r"\b(?:Hb|HCT|GFR|creatinine)\b", t, re.I):
        if len(codes) == 1 and f"ICD10CM|{codes[0]}" in ELEMENTS:
            return f"ICD10CM|{codes[0]}"
        if all(CKD_ICD.match(c) for c in codes) and "ICD10CM|ckd-not-on-dialysis" in ELEMENTS:
            return "ICD10CM|ckd-not-on-dialysis"
        raise NoConversion(f"no registered data element for the diagnosis codes {', '.join(codes)}")
    for pat, el in ELEMENT_WORDS:
        if re.search(pat, t, re.I):
            if el == "LOINC|2160-0" and has_lookback and not has_number:
                return "LOINC|2160-0|date"   # "most recent creatinine within the past month": the result's date
            return el
    # any other registered element (for example a documented trial of other drugs): by its registered name
    best, score = None, 0.0
    tw = _words(t)
    for el, name in ELEMENT_NAMES.items():
        nw = _words(name)
        s = len(tw & nw) / max(1, len(nw))
        if s > score:
            best, score = el, s
    if best and score >= 0.5:
        return best
    raise NoConversion(f"no registered data element is named by {element_span!r}")


# --- lookbacks and when a test applies --------------------------------------------------------------------------------
_PERIOD = r"(day|week|month|year)s?"


def lookback(span: str | None) -> str:
    t = _n(span).lower()
    m = re.search(rf"(?:within|in|during|over)?\s*(?:the\s+)?(?:past|last|previous|prior|preceding)\s+(?:(\d+|{'|'.join(WORD_NUM)})\s+)?{_PERIOD}", t) \
        or re.search(rf"within\s+(\d+|{'|'.join(WORD_NUM)})\s+{_PERIOD}", t)
    if not m:
        raise NoConversion(f"no lookback period in {span!r}")
    n = m.group(1)
    k = int(n) if n and n.isdigit() else WORD_NUM.get(n or "one", 1)
    return f"{k} {m.group(2)}{'s' if k != 1 else ''}"


INITIAL = r"\b(?:at initiation|prior to initiation|before initiation|initiat\w*|initial\w*|before starting|pre-?treatment|starting)\b"
CONTINUATION = r"\b(?:continu\w*|maintenance|next dos\w*|subsequent|renewal|reinstitut\w*|ongoing)\b"


def when(span: str | None) -> str:
    t = _n(span).lower()
    if not t:
        return "both"
    i, c = bool(re.search(INITIAL, t)), bool(re.search(CONTINUATION, t))
    if i and c:
        return "both"
    if i:
        return "initial"
    if c:
        return "continuation"
    raise NoConversion(f"no request type (initial or continuation) in {span!r}")


def logic(span: str | None, default: str = "all") -> str:
    t = _n(span).lower()
    if not t:
        return default
    if re.search(r"\b(?:or|either|any(?: one)? of|one of|at least one)\b", t):
        return "any"
    if re.search(r"\b(?:and|both|all of|each of)\b", t):
        return "all"
    raise NoConversion(f"no grouping word (and, or, any of, all of) in {span!r}")


# --- conditions (facts and their values, from the registry) ------------------------------------------------------------
# (pattern, fact, op, value, basis). "interpreted" means a reading of the words that the approver must confirm.
CONDITIONS = [
    (r"\b(?:not (?:yet )?on dialysis|non-?dialysis|without dialysis|not (?:yet )?(?:receiving|requiring) dialysis|"
     r"non-?ESRD|dialysis is not)\b", "dialysis_status", "in", ["none"], "stated"),
    (r"\bhome dialysis\b", "dialysis_status", "in", ["home"], "stated"),
    (r"\b(?:on dialysis|receiving dialysis|dialysis patients?|ESRD)\b", "dialysis_status", "in", ["in_center", "home"], "stated"),
    (r"\bemergency or urgent\b|\burgent or emergency\b|\bemergent or urgent\b", "encounter_type", "in", ["emergency", "urgent"], "stated"),
    (r"\bemergen(?:cy|t)\b", "encounter_type", "in", ["emergency"], "stated"),
    (r"\burgent(?:ly)? care\b|\burgent\b", "encounter_type", "in", ["urgent"], "stated"),
    (r"\bexpedited\b", "urgency", "in", ["expedited"], "stated"),
    (r"\bstandard (?:request|decision|determination|timeframe)", "urgency", "in", ["standard"], "stated"),
    (r"\bnon-?oncology\b|\bnon-?cancer\b", None, None, None, "no_op"),   # a negated diagnosis class: no operator for it
    (r"\b(?:cancer|oncology|malignan\w*|neoplas\w*) (?:diagnos\w*|patients?)\b|\bdiagnosis of cancer\b|\bfor cancer\b",
     "diagnosis_codes", "prefix_overlaps", ["C", "D0"], "interpreted"),
    (r"\bcontinuation|renewal|continued therapy\b", "request_type", "in", ["continuation"], "stated"),
    (r"\binitial (?:request|authorization|therapy)\b|\bat initiation\b", "request_type", "in", ["initial"], "stated"),
]
CONDITION_NOTE = {
    "diagnosis_codes/prefix_overlaps/C,D0": "A cancer diagnosis read as ICD-10-CM C00-C96 (malignant neoplasms) and "
                                            "D00-D09 (in situ neoplasms); the approver confirms the reading.",
}


def condition(span: str | None) -> tuple[dict, str]:
    """A qualifier's words to one condition (fact, op, value) and its basis ("stated" or "interpreted")."""
    t = _n(span)
    for pat, fact, op, val, basis in CONDITIONS:
        if re.search(pat, t, re.I):
            if basis == "no_op":
                raise NoConversion(f"{span!r} names a negated class of diagnoses; the evaluator has no operator for it")
            if fact not in FACT_VALUES:
                raise NoConversion(f"fact {fact} is not registered")
            allowed = FACT_VALUES.get(fact)
            if allowed and not set(val) <= set(allowed):
                raise NoConversion(f"{val} is not an allowed value of {fact}")
            return {"fact": fact, "op": op, "value": list(val)}, basis
    raise NoConversion(f"no registered fact matches the qualifier {span!r}")


EXEMPTION_REASON = [
    (r"\bemergen\w* or urgent\b|\burgent or emergen\w*\b", "emergency_or_urgent"),
    (r"\bpost-?stabili[sz]ation\b", "post_stabilization"),
    (r"\bemergen\w*\b", "emergency"),
    (r"\bbundled\b|\bincluded in the payment\b", "bundled"),
]


def exemption_reason(span: str | None) -> str:
    t = _n(span)
    for pat, r in EXEMPTION_REASON:
        if re.search(pat, t, re.I):
            return r
    raise NoConversion(f"no registered exemption reason matches {span!r}")


NEGATED = re.compile(r"\b(?:not required|is not required|are not required|no prior authorization|does not require|"
                     r"do not require|not needed|without prior authorization|exempt)\b", re.I)
REQUIRED = re.compile(r"\b(?:required|requires?|must (?:obtain|request|submit)|need(?:s|ed)? prior authorization|"
                      r"prior authorization)\b", re.I)


def required(span: str | None) -> bool:
    t = _n(span)
    if NEGATED.search(t):
        return False
    if REQUIRED.search(t):
        return True
    raise NoConversion(f"{span!r} does not say whether prior authorization is required")


# --- timeframes ----------------------------------------------------------------------------------------------------------
EXPEDITED = re.compile(r"\bexpe-?\s?dited\b|\burgent\b|\bfast[- ]track\b", re.I)
STANDARD = re.compile(r"\bstandard\b|\bnon-?urgent\b|\broutine\b", re.I)


def hours(amount_span: str | None, unit_span: str | None = None) -> int:
    n = number(amount_span)
    t = (_n(unit_span) + " " + _n(amount_span)).lower()
    if re.search(r"\bhours?\b|-hour\b", t):
        return int(n)
    if re.search(r"\b(?:calendar |business )?days?\b|-day\b", t):
        if "business" in t:
            raise NoConversion("business days cannot be turned into hours without a calendar")
        return int(n * 24)
    raise NoConversion(f"no time unit (hours or days) in {amount_span!r} {unit_span or ''}")


def clock_starts(span: str | None) -> str:
    t = _n(span).lower()
    if re.search(r"\b(?:receipt|receiv\w*|is received|date of the request)\b", t):
        return "receipt"
    if re.search(r"\bcomplete (?:request|information)|all (?:necessary|required) information\b", t):
        return "complete_request"
    raise NoConversion(f"no clock start (receipt, complete request) in {span!r}")


def speed(text: str) -> str | None:
    e, s = bool(EXPEDITED.search(text or "")), bool(STANDARD.search(text or ""))
    return "expedited" if e and not s else "standard" if s and not e else None


# --- dates and places (the CMS program screen) ---------------------------------------------------------------------------
MONTHS = ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
          "november", "december"]


def date(span: str | None) -> tuple[str, str]:
    """A date in the words: (YYYY-MM-DD, "stated" or "year only")."""
    t = _n(span)
    m = re.search(r"\b(" + "|".join(MONTHS) + r")\.?\s+(\d{1,2}),?\s+(\d{4})", t, re.I)
    if m:
        return f"{int(m.group(3)):04d}-{MONTHS.index(m.group(1).lower()) + 1:02d}-{int(m.group(2)):02d}", "stated"
    m = re.search(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b", t)
    if m:
        return f"{int(m.group(3)):04d}-{int(m.group(1)):02d}-{int(m.group(2)):02d}", "stated"
    m = re.search(r"\b(" + "|".join(MONTHS) + r")\s+(\d{4})\b", t, re.I)
    if m:
        return f"{int(m.group(2)):04d}-{MONTHS.index(m.group(1).lower()) + 1:02d}-01", "month only"
    m = re.findall(r"\b(20\d\d)\b", t)
    if len(set(m)) == 1:
        return f"{m[0]}-01-01", "year only"
    raise NoConversion(f"no date in {span!r}")


STATE_CODES = {name.lower(): code for code, name in STATES.items()}


def places(span: str | None) -> list[str]:
    t = _n(span)
    if re.search(r"\bnationwide\b|\ball (?:50 )?states\b|\bnational(?:ly)?\b|\bacross the (?:country|nation)\b", t, re.I):
        return ["US"]
    found = []
    for name, code in sorted(STATE_CODES.items(), key=lambda x: -len(x[0])):
        if re.search(rf"\b{re.escape(name)}\b", t, re.I) and code not in found:
            found.append(code)
    if not found:
        raise NoConversion(f"no state or 'nationwide' in {span!r}")
    return found


# --- kind from wording (Part E, new check 3) ------------------------------------------------------------------------------
# (phrase, the rule kinds it rules out, why). Matched on the rule's own source text (its pieces), case-insensitive.
KIND_WORDING = [
    (r"\bmay be covered when\b|\bis covered when\b|\bare covered (?:when|for)\b|\bcoverage criteria\b|\bcriteria\b|"
     r"\bmust meet\b|\breasonable and necessary\b|\bmedical(?:ly)? necess", {"approval_required"},
     "criteria wording describes coverage criteria or documentation, not whether prior authorization is required"),
    (r"\bprior authori[sz]ation (?:is |are )?required\b|\brequires? prior authori[sz]ation\b|\bprior authori[sz]ation required\b",
     {"coverage_criteria"}, "the words say prior authorization is required: an approval rule, not coverage criteria"),
    (r"\bnot required for emergen|\bprior authori[sz]ation is not required\b", {"approval_required_true"},
     "the words say prior authorization is not required"),
    (r"\bno later than \d+ (?:hours|calendar days)\b|\bwithin \d+ (?:hours|calendar days) (?:after|of) (?:receiv|receipt)",
     {"coverage_criteria", "documentation_requirement"}, "a deadline for a decision is a decision timeframe"),
    (r"\bmodifier\b|\bmust be billed\b|\bclaim form\b|\bitem 19\b|\bvalue code\b|\bunits? of service\b",
     set(), "billing wording: shown to the approver as a note"),
]


def kind_conflicts(text: str, kind: str, required_value: bool | None = None) -> list[str]:
    out = []
    for pat, banned, why in KIND_WORDING:
        if not re.search(pat, text or "", re.I):
            continue
        if kind in banned or ("approval_required_true" in banned and kind == "approval_required" and required_value):
            out.append(f"kind {kind} conflicts with the words '{re.search(pat, text, re.I).group(0)}': {why}")
    return out


def billing_words(text: str) -> bool:
    return bool(re.search(KIND_WORDING[-1][0], text or "", re.I))


def registered_unit(el: str) -> str | None:
    return ELEMENT_UNITS.get(el)
