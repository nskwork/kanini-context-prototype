"""Metadata computed, not guessed (B3): authority key and kind, edition date, bindings and endpoints, from the manifest
and the document's own text (the header of an LCD or article, the title of a CFR section, a payer list's own
submission instructions). Every value records where it came from: a manifest field, or a page and the words on it.

A value that cannot be computed is left to the model and marked "model" in review.computed, so the approver sees it.
Never reads an approved rule file.
"""
from __future__ import annotations

import datetime as dt
import re

from kanini_context.curation.checks import MANIFEST
from kanini_context.curation.pdftext import RAW, normalise, pages
from kanini_context.ingest import scope as scope_list
from kanini_context.ingest.schema import JURISDICTIONS, PAYERS, PLANS, REGISTRY

MONTHS = {m: i for i, m in enumerate(["january", "february", "march", "april", "may", "june", "july", "august",
                                      "september", "october", "november", "december"], 1)}
# Layers and kinds by the manifest's source class (KANINI's authority tiers: T0 law, T1 Medicare policy, T3 payer).
CLASS = {"federal": ("T1", None), "medicare_policy": ("T1", None), "payer_list": ("T3", "payer_list"),
         "payer_policy": ("T3", "payer_policy")}
MA_NOTE = "Medicare Advantage follows Original Medicare coverage determinations where one exists: 42 CFR 422.101(b)"


def _date(text: str) -> str | None:
    text = text.strip()
    m = re.match(r"(\d{1,2})/(\d{1,2})/(\d{4})", text)
    if m:
        return dt.date(int(m.group(3)), int(m.group(1)), int(m.group(2))).isoformat()
    m = re.match(r"([A-Za-z]+)\.?\s+(\d{1,2}),\s*(\d{4})", text)
    if m and m.group(1).lower() in MONTHS:
        return dt.date(int(m.group(3)), MONTHS[m.group(1).lower()], int(m.group(2))).isoformat()
    return None


def _src(page: int, words: str) -> dict:
    return {"from": "document", "page": page, "text": words[:200]}


def _man(field: str, value) -> dict:
    return {"from": "manifest", "manifest_field": field, "text": str(value)[:200]}


def _first(file_name: str, patterns: list[tuple[str, str]], max_page: int = 3):
    """The first match of the patterns, in order, on the first pages: (label, match, page)."""
    ps = [normalise(t) for t in pages(file_name)[:max_page]]
    for label, pat in patterns:
        for i, t in enumerate(ps, 1):
            m = re.search(pat, t, re.I)
            if m:
                return label, m, i
    return None


# --- authority --------------------------------------------------------------------------------------------------

def authority(sid: str) -> tuple[dict, list[dict]]:
    m = MANIFEST[sid]
    head = normalise(" ".join(pages(m["file"])[:2]))
    out, prov = {}, []
    layer, kind = CLASS.get(m["source_class"], ("T1", None))
    if (x := re.search(r"\bLCD ID (L\d{5})\b", head)):
        out.update(key=f"LCD-{x.group(1)}", kind="lcd", citation=f"LCD {x.group(1)}")
        prov.append({"field": "authority.key", "value": out["key"], **_src(1 if x.group(0) in normalise(pages(m['file'])[0]) else 2, x.group(0))})
    elif (x := re.search(r"\bArticle ID (A\d{5})\b", head)):
        out.update(key=f"ART-{x.group(1)}", kind="billing_article" if "Billing and Coding" in head else "article",
                   citation=f"Article {x.group(1)}")
        prov.append({"field": "authority.key", "value": out["key"], **_src(1, x.group(0))})
    elif (x := re.search(r"\b(\d+) CFR (\d+\.\d+)\b", m["title"])):
        out.update(key=f"{x.group(1)}CFR{x.group(2)}", kind="regulation", citation=f"{x.group(1)} CFR {x.group(2)}")
        layer = "T0"
        prov.append({"field": "authority.key", "value": out["key"], **_man("title", m["title"])})
    elif kind:
        out["kind"] = kind
    if "kind" in out:
        basis = _man("source_class", m["source_class"]) if kind and out["kind"] == kind else \
            {k: v for k, v in prov[-1].items() if k not in ("field", "value")}
        prov.append({"field": "authority.kind", "value": out["kind"], **basis})
    issuer = next((p for p in PAYERS if p == "uhc" and "unitedhealthcare" in m["publisher"].lower()), None) or \
        ("cms" if re.search(r"\bCMS\b|Medicare Coverage Database|Federal Register|eCFR", m["publisher"]) else None)
    if issuer:
        out["issuer"] = issuer
        prov.append({"field": "authority.issuer", "value": issuer, **_man("publisher", m["publisher"])})
    out["layer"] = layer
    out["title"] = re.sub(r"^(LCD L\d{5}|Billing and Coding Article A\d{5},?|\d+ CFR \d+\.\d+,)\s*", "", m["title"]).strip()
    for f in ("key", "kind"):
        if f not in out:
            prov.append({"field": f"authority.{f}", "value": None, "from": "model",
                         "note": "not computable from the manifest or the header; the model drafts it and the approver checks it"})
    return out, prov


# --- edition ----------------------------------------------------------------------------------------------------

EDITION_PATTERNS = [
    ("stated", r"Revision Effective Date (?:For services performed on or after )?(\d{1,2}/\d{1,2}/\d{4})"),
    ("stated", r"Effective Date:?\s+([A-Z][a-z]+ \d{1,2}, \d{4})"),
    ("stated", r"\bEffective ([A-Z][a-z]+ \d{1,2}, \d{4})"),
    ("document_date", r"up to date as of (\d{1,2}/\d{1,2}/\d{4})"),
    ("stated", r"\bStarting ([A-Z][a-z]+ \d{1,2}, \d{4})"),
    ("stated", r"for dates of service on or after ([A-Z][a-z]+ \d{1,2}, \d{4})"),
    ("stated", r"\beffective ([A-Z][a-z]+ \d{1,2}, \d{4})"),
    ("document_date", r"^[^.]{0,120}?\b((?:January|February|March|April|May|June|July|August|September|October|November|December) \d{1,2}, \d{4})"),
]


def edition(sid: str) -> tuple[dict | None, list[dict]]:
    m = MANIFEST[sid]
    hit = _first(m["file"], EDITION_PATTERNS)
    if hit:
        basis, x, page = hit
        d = _date(x.group(1))
        if d:
            quote = x.group(0).strip()
            return ({"label": m.get("edition") or quote, "valid_from_basis": basis, "valid_from": d,
                     "locator": {"page": page}, "quote": quote},
                    [{"field": "edition.valid_from", "value": d, "basis": basis, **_src(page, quote)}])
    if m.get("retrieved_at"):
        # no date on the document: the date the copy was saved, as a document date (for the approver to confirm)
        d = m["retrieved_at"][:10]
        title = normalise(pages(m["file"])[0])
        sec = re.search(r"\bCFR (\d+\.\d+)", m["title"])
        # the section sign may come out of the PDF as a replacement character
        tq = re.search(rf"[§�]\s?{re.escape(sec.group(1))}\s+([A-Z][^.]{{10,160}}\.)", title) if sec else None
        q = tq.group(1).strip() if tq else None   # the section's own heading on the page
        ed = {"label": f"{m.get('edition')} (saved {d})", "valid_from_basis": "document_date", "valid_from": d}
        if q:
            ed.update(locator={"page": 1}, quote=q)
        return ed, [{"field": "edition.valid_from", "value": d, "basis": "document_date",
                     **_man("retrieved_at", m["retrieved_at"]),
                     "note": "the document shows no edition date; the date the copy was saved"}]
    return None, [{"field": "edition.valid_from", "value": None, "from": "model", "note": "no date found"}]


# --- bindings ---------------------------------------------------------------------------------------------------

def _regions(file_name: str) -> tuple[list[str], int, str]:
    """Medicare A/B regions from an MCD document's Contractor Information table ("J - J", "J - M", "J - 15")."""
    for i, t in enumerate(pages(file_name)[:3], 1):
        n = normalise(t)
        if "Contractor Information" in n or "Contract Type" in n:
            found = list(dict.fromkeys(f"J{x}" for x in re.findall(r"\bJ - ([A-Z0-9]{1,2})\b", n)))
            ok = [j for j in found if j in JURISDICTIONS]
            if ok:
                ex = re.search(r"J - [A-Z0-9]{1,2}\b[^J]{0,40}", n)
                return ok, i, ex.group(0) if ex else ""
    return [], 0, ""


def item_scope(sid: str) -> tuple[str, dict]:
    m = MANIFEST[sid]
    if m["source_class"] in ("payer_list",):
        return "all", _man("source_class", "a payer's prior authorization list covers every item and service")
    if re.search(r"Drug Policy|Part B drug|Drug", m["title"]):
        return "drugs", _man("title", m["title"])
    found = scope_list.scan(m["file"])
    concepts = set(found["concept_pages"]) | {scope_list.CODES[c] for c in found["codes"]}
    if concepts and all(scope_list.CONCEPTS[c]["item_type"] == "drug" for c in concepts):
        return "drugs", {"from": "scope", "text": f"the in-scope concepts in the document are drugs: {', '.join(sorted(concepts))}"}
    if m["source_class"] == "federal" and re.search(r"\bCFR\b", m["title"]):
        return "drugs", {"from": "scope", "text": "scope.json: decision timeframes are in scope only for Part B drug requests"}
    return "all", {"from": "default", "text": "no narrower item scope found"}


def bindings(sid: str) -> tuple[list[dict] | None, list[dict]]:
    m = MANIFEST[sid]
    scope_val, scope_src = item_scope(sid)
    if m["source_class"] == "medicare_policy":
        regions, page, words = _regions(m["file"])
        if regions:
            out = [{"program": "medicare_ffs", "jurisdiction": j, "item_scope": scope_val} for j in regions] + \
                  [{"program": "medicare_advantage", "jurisdiction": j, "item_scope": scope_val, "note": MA_NOTE} for j in regions]
            return out, [{"field": "bindings.jurisdiction", "value": regions, **_src(page, words)},
                         {"field": "bindings.program", "value": ["medicare_ffs", "medicare_advantage"],
                          "from": "rule", "text": "a Medicare coverage determination binds Original Medicare; " + MA_NOTE},
                         {"field": "bindings.item_scope", "value": scope_val, **scope_src}]
    if m["source_class"] == "federal" and (x := re.search(r"\b42 CFR 4(\d\d)\.", m["title"])):
        part = f"4{x.group(1)}"
        program = {"422": "medicare_advantage"}.get(part)
        if program:
            return [{"program": program, "jurisdiction": "US", "item_scope": scope_val}], [
                {"field": "bindings.program", "value": program, **_man("title", f"42 CFR Part {part} is the Medicare Advantage program")},
                {"field": "bindings.jurisdiction", "value": "US", **_man("source_class", "federal regulation: nationwide")},
                {"field": "bindings.item_scope", "value": scope_val, **scope_src}]
    if m["source_class"] in ("payer_list", "payer_policy"):
        payer = "uhc" if "unitedhealthcare" in m["publisher"].lower() else None
        program = "medicare_advantage" if "Medicare Advantage" in m["title"] else None
        plan = {("uhc", "medicare_advantage"): "uhc-ma"}.get((payer, program))
        if plan and plan in PLANS and re.search(rf"kc_core\.eid\('plan','{plan}'\), kc_core\.eid\('payer','{payer}'\)", REGISTRY):
            return [{"plan": plan, "program": program, "item_scope": scope_val}], [
                {"field": "bindings.plan", "value": plan, **_man("publisher and title", f"{m['publisher']}; {m['title']}"),
                 "note": f"the registry's plan for payer {payer} under {program}"},
                {"field": "bindings.item_scope", "value": scope_val, **scope_src}]
    return None, [{"field": "bindings", "value": None, "from": "model", "note": "not computable; the model drafts it"}]


# --- endpoints (payer lists) -------------------------------------------------------------------------------------

PHONE = re.compile(r"(?:call|Phone:\s*Call)\s+(\d{3}-\d{3}-\d{4})", re.I)
PORTAL = re.compile(r"go to ([A-Za-z]+provider\.com)\b|at ([A-Za-z]+provider\.com)\b", re.I)


def endpoints(sid: str) -> tuple[list[dict] | None, list[dict]]:
    """For a payer list: the portal named in its general submission instructions, and the phone number given after
    each in-scope code (on its page or the next pages of its section)."""
    m = MANIFEST[sid]
    if m["source_class"] != "payer_list":
        return None, []
    ps = [normalise(t) for t in pages(m["file"])]
    out, prov = [], []
    for i, t in enumerate(ps, 1):
        x = PORTAL.search(t)
        if x:
            host = (x.group(1) or x.group(2)).lower()
            out.append({"key": f"{sid}-portal", "interface": "portal", "preference": 1, "base_url": f"https://www.{host}",
                        "locator": {"page": i}, "quote": x.group(0)})
            prov.append({"field": "endpoints.portal", "value": f"https://www.{host}", **_src(i, x.group(0))})
            break
    phones = []
    for code, pgs in sorted(scope_list.scan(m["file"])["codes"].items()):
        p = min(pgs)
        start = re.search(rf"(?<![A-Z0-9]){code}(?![0-9])", ps[p - 1]).end()
        for j in range(p, min(p + 3, len(ps)) + 1):
            x = PHONE.search(ps[j - 1], start if j == p else 0)
            if x:
                phones.append((x.group(1), j, re.search(rf"[^.]{{0,40}}{re.escape(x.group(1))}", ps[j - 1]).group(0).strip(), code))
                break
    for num, j, words, code in phones:
        if any(e["base_url"] == f"tel:{num}" for e in out):
            continue
        out.append({"key": f"{sid}-phone-{len(out)}", "interface": "phone", "preference": 2, "base_url": f"tel:{num}",
                    "locator": {"page": j}, "quote": words})
        prov.append({"field": "endpoints.phone", "value": f"tel:{num}", **_src(j, words), "note": f"the first number after {code}"})
    payer = "uhc" if "unitedhealthcare" in m["publisher"].lower() else None
    ed, _ = edition(sid)
    for e in out:
        e.update(payer=payer, live=True, excludes_drugs=False, valid_from=(ed or {}).get("valid_from"),
                 verified_at=m.get("retrieved_at"))
    return (out or None), prov


def compute(sid: str) -> dict:
    """All computed metadata of one source, with provenance: {"authority", "edition", "bindings", "endpoints", "computed"}."""
    if not (RAW / MANIFEST[sid]["file"]).exists():
        return {"authority": {}, "edition": None, "bindings": None, "endpoints": None, "computed": []}
    a, pa = authority(sid)
    e, pe = edition(sid)
    b, pb = bindings(sid)
    ep, pep = endpoints(sid)
    return {"authority": a, "edition": e, "bindings": b, "endpoints": ep, "computed": pa + pe + pb + pep}
