"""The scope list (scope.json) in code: which drafted rules are in scope, and where in-scope codes and concepts
appear in a whole document.

Used by the ingestion agent (to choose pages and to route out-of-scope items to not_drafted) and by the automated
checks (completeness over the whole document, and the extra-rule warning). Reads scope.json and the saved source
copies only; never the approved rule files.
"""
from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

from kanini_context.curation.pdftext import RAW, normalise, pages

SCOPE = json.loads((Path(__file__).resolve().parent / "scope.json").read_text(encoding="utf-8"))
CONCEPTS = {c["key"]: c for c in SCOPE["concepts"]}
CODES = {code.split("|", 1)[1]: c["key"] for c in SCOPE["concepts"] for code in c["codes"]}   # J0881 -> esa-ckd-nd
KINDS = set(SCOPE["rule_kinds"])
OUT = {o["key"]: o for o in SCOPE["out_of_scope"]}
SIBLINGS = SCOPE["siblings"]
_ESA_OUT = [k for k in OUT if k.startswith("esa_")]
_PROC_OUT = [k for k in OUT if not k.startswith("esa_") and k != "other_codes"]


def _hit(key: str, text: str) -> bool:
    o = OUT[key]
    if not any(re.search(w, text, re.I) for w in o["words"]):
        return False
    # a statement that says it is about patients NOT on dialysis is in scope, even where it also says "ESRD"
    # (L34356 labels its CKD criterion "Anemia of ESRD" under that heading)
    return not any(re.search(re.escape(u), text, re.I) for u in o.get("unless_words", []))


def out_of_scope_reason(text: str, kind: str | None = None, subject: dict | None = None) -> str | None:
    """None when a rule of this kind, about this subject, stating this text, is in scope; else the out-of-scope key."""
    subject = subject or {}
    code = (subject.get("code") or "").split("|", 1)[-1]
    if kind is not None and kind not in KINDS:
        return "kind"
    if kind in ("approval_required", "documentation_requirement"):
        if code and code not in CODES:
            return "other_codes"
        if subject.get("concept") and subject["concept"] not in CONCEPTS:
            return "other_codes"
        if not code and not subject.get("concept"):
            return "other_codes"
        return None
    if kind == "exemption":
        return None if subject.get("value_set") == "vs:all-items" or code in CODES else "other_codes"
    if kind == "decision_timeframe":
        if subject and subject.get("value_set") not in ("vs:all-drugs",) and code not in CODES:
            return "items_services_timeframe"
        return next((k for k in _PROC_OUT if _hit(k, text)), None)
    if kind == "coverage_criteria":
        if subject.get("concept") and subject["concept"] not in CONCEPTS:
            return "other_codes"
        if code and code not in CODES:
            return "other_codes"
        return next((k for k in _ESA_OUT if _hit(k, text)), None)
    # no kind given (a candidate before it is classified): both lists
    return next((k for k in _PROC_OUT + _ESA_OUT if _hit(k, text)), None)


def rule_out_of_scope(rule: dict) -> str | None:
    """For a drafted rule in the repo's format."""
    text = " ".join([rule.get("quote", ""), (rule.get("quote_continued") or {}).get("quote", ""),
                     json.dumps((rule.get("payload") or {}).get("indication", ""))])
    return out_of_scope_reason(text, rule.get("rule_kind"), rule.get("subject"))


def reason_text(key: str | None) -> str:
    return {"kind": "a rule kind outside the scope list"}.get(key, OUT.get(key, {}).get("reason", key or ""))


# --- the whole-document scan (B4) -------------------------------------------------------------------------------

@lru_cache(maxsize=None)
def scan(file_name: str) -> dict:
    """Every page of a saved document scanned for in-scope codes and concept words.
    {"codes": {"J0881": [pages]}, "concept_pages": {"esa-ckd-nd": [pages]}, "pages": n}"""
    if not (RAW / file_name).exists():
        return {"codes": {}, "concept_pages": {}, "pages": 0}
    ps = pages(file_name)
    # running headers and footers (a line on at least half the pages, such as "LCD - Erythropoiesis Stimulating
    # Agents (L39237)") say nothing about a page: concept words are matched without them
    freq: dict[str, int] = {}
    for t in ps:
        for line in {normalise(x) for x in t.split("\n") if len(x.strip()) > 8}:
            freq[line] = freq.get(line, 0) + 1
    running = {x for x, n in freq.items() if len(ps) >= 4 and n >= len(ps) / 2}
    codes: dict[str, list[int]] = {}
    concept_pages: dict[str, list[int]] = {}
    for i, t in enumerate(ps, 1):
        n = normalise(t)
        body = " ".join(normalise(x) for x in t.split("\n") if normalise(x) not in running)
        for code in CODES:
            if re.search(rf"(?<![A-Z0-9]){code}(?![0-9])", n):
                codes.setdefault(code, []).append(i)
        for key, c in CONCEPTS.items():
            if any(re.search(w, body, re.I) for w in c["words"]):
                concept_pages.setdefault(key, []).append(i)
    return {"codes": codes, "concept_pages": concept_pages, "pages": len(ps)}


def page_set(file_name: str, extra: tuple = (), budget_chars: int | None = None) -> list[int]:
    """The pages to read: every page with an in-scope code or concept word, page 1 (the header), and the given
    extra pages; then, if a budget is given, pages with codes first, then concept pages, until it is spent."""
    s = scan(file_name)
    ps = pages(file_name)
    code_pages = sorted({p for v in s["codes"].values() for p in v})
    # a table row's requirement can be stated pages before the code, and its instructions pages after it
    near = sorted({q for p in code_pages for q in range(p - 2, p + 3)} - set(code_pages))
    # a concept page and the page after it (criteria often run onto the next page)
    concept = sorted({q for v in s["concept_pages"].values() for p in v for q in (p, p + 1)} - set(code_pages) - set(near))
    order = [1] + list(extra) + code_pages + near + concept
    chosen, used = [], 0
    for p in dict.fromkeys(order):
        if not 1 <= p <= len(ps):
            continue
        n = len(ps[p - 1])
        if budget_chars and used + n > budget_chars and chosen:
            continue
        chosen.append(p)
        used += n
    return sorted(chosen)
