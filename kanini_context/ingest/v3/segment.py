"""Part B: break a saved document into numbered pieces, in code, before any model call.

    python -m kanini_context.ingest.v3.segment SOURCE [--show N]

A piece is a short stretch of the document with a stable id, its page, its exact text (a substring of the normalised
page text, or of a table column's text, so the quote check can find it), and its place in the heading tree:
  - CFR sections: one piece per paragraph, (a), (a)(1), (b)(2)(i), ... with its marker path
  - LCDs, articles and web pages: section headings, paragraphs and numbered or listed criteria lines; a "Note:" line
    is attached to the list it precedes; a footnote is attached to the lines that reference it
  - tables with a header row (a payer's list): one piece per row, with its column headers; the row's other cells and
    the footnotes that its codes reference are attached to it
  - code-list tables (rows that are only a code and its description) become one piece per table, labelled by code
    against scope.json; the model never labels them row by row
References are resolved in code and attached to the piece: paragraph references inside a CFR section ("paragraph (b)",
"(a)(2)"), other saved CFR sections, the paired billing article of an LCD and the reverse (manifest "related"), and
section names. A reference that cannot be resolved goes to the piece's unresolved_refs; nothing is fetched.

Reads the saved copies in kanini_context/sources/ only; never the approved rule files.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from functools import lru_cache
from pathlib import Path

from kanini_context.curation.checks import MANIFEST
from kanini_context.curation.pdftext import RAW, band_text, footnote_definitions, normalise, pages
from kanini_context.ingest import scope as scope_list

HERE = Path(__file__).resolve().parent
GEOM = HERE / "cache" / "geometry"
SEGMENTER_VERSION = "v3-seg-4"

HCPCS = r"[A-V]\d{4}"
ICD = r"[A-TV-Z]\d[0-9A-Z](?:\.[0-9A-Z]{1,4})?"
CPT = r"\d{4}[0-9A-Z]"
CODE_ROW = re.compile(rf"^(?:{HCPCS}|{ICD}|{CPT})\*?(?:\s|$)")
CODE_ONLY_LINE = re.compile(rf"^(?:(?:{HCPCS}|{CPT})\*?\s*)+$")       # "J0185 J0897* J1442* J1447*"
CODE_DASH_LINE = re.compile(rf"^{HCPCS}\*?\s*[-–]\s*\S")               # "J1439 – Injectafer"
TERMINAL = re.compile(r"[.;:?!]\)?[\"']?$")

# Section headings of the Medicare Coverage Database's LCD and article format (the public page layout).
MCD_HEADINGS = [
    "Contractor Information", "LCD Information", "Document Information", "Article Information", "General Information",
    "Issue", "Issue Description", "CMS National Coverage Policy", "Coverage Guidance",
    "Coverage Indications, Limitations, and/or Medical Necessity", "Summary of Evidence",
    "Analysis of Evidence (Rationale for Determination)", "Documentation Requirements", "Utilization Guidelines",
    "Sources of Information", "Bibliography", "Revision History Information", "Associated Documents",
    "Related Local Coverage Documents", "Related National Coverage Documents", "Public Versions", "Keywords",
    "Article Guidance", "Article Text", "Coding Information", "Bill Type Codes", "Revenue Codes", "CPT/HCPCS Codes",
    "CPT/HCPCS Modifiers", "ICD-10-CM Codes that Support Medical Necessity",
    "ICD-10-CM Codes that DO NOT Support Medical Necessity", "ICD-10-PCS Codes", "Additional ICD-10 Information",
    "Other Coding Information", "Documents Included", "Response to Comments", "Limitations Specified by CMS and/or This A/B MAC",
]
_MCD_H = {h.lower(): h for h in MCD_HEADINGS}


# --- line geometry (x positions), cached; used to tell a deliberate line break from a wrapped line ----------------

def _geom_file(file_name: str) -> Path:
    return GEOM / f"{file_name}.lines.json"


def page_geometry(file_name: str) -> list[list[dict]]:
    """Every page's text lines with x0 and x1 (pdfplumber), cached on disk next to the v3 code."""
    f = _geom_file(file_name)
    src = RAW / file_name
    if f.exists() and f.stat().st_mtime >= src.stat().st_mtime:
        return json.loads(f.read_text(encoding="utf-8"))
    import pdfplumber
    out = []
    with pdfplumber.open(src) as pdf:
        for p in pdf.pages:
            out.append([{"text": l["text"], "x0": round(l["x0"], 1), "x1": round(l["x1"], 1), "top": round(l["top"], 1)}
                        for l in p.extract_text_lines()])
    f.parent.mkdir(parents=True, exist_ok=True)   # a new copy sits in sources/raw/incoming/
    f.write_text(json.dumps(out), encoding="utf-8")
    return out


# --- tables with a header row (a payer's list): column bands and row boundaries from the page's cell rectangles ----

def _table_file(file_name: str) -> Path:
    return GEOM / f"{file_name}.tables.json"


def page_tables(file_name: str) -> list[dict | None]:
    """Per page: None, or {"bands": [[x0, x1], ...], "headers": [...], "top": y, "rows": [[top, bottom], ...],
    "cells": [[{"text", "band"} per column] per row], "bottom": y}. A table is a row of filled header cells across at
    least 60% of the page; rows are the tall cell rectangles below it and the gaps between them."""
    f = _table_file(file_name)
    src = RAW / file_name
    if f.exists() and f.stat().st_mtime >= src.stat().st_mtime:
        return json.loads(f.read_text(encoding="utf-8"))
    import pdfplumber
    out: list = []
    with pdfplumber.open(src) as pdf:
        for p in pdf.pages:
            out.append(_one_table(p))
    f.parent.mkdir(parents=True, exist_ok=True)   # a new copy sits in sources/raw/incoming/
    f.write_text(json.dumps(out), encoding="utf-8")
    return out


def _one_table(p) -> dict | None:
    rects = [r for r in p.rects if r["width"] > 40]
    heads = [r for r in rects if 20 <= r["height"] <= 60 and r["top"] < p.height * 0.3]
    by_top: dict = {}
    for r in heads:
        by_top.setdefault(round(r["top"]), []).append(r)
    header = None
    for top, rs in sorted(by_top.items()):
        cols = sorted({(round(r["x0"]), round(r["x1"])) for r in rs})
        cols = [c for c in cols if not any(o != c and o[0] <= c[0] and c[1] <= o[1] for o in cols)]
        if len(cols) >= 2 and sum(c[1] - c[0] for c in cols) >= 0.6 * p.width:
            header = (top, max(r["bottom"] for r in rs), cols)
            break
    if not header:
        return None
    htop, hbot, cols = header
    words = p.extract_words()
    headers = [" ".join(w["text"] for w in sorted((w for w in words if c[0] <= w["x0"] < c[1] and htop - 2 <= w["top"] < hbot),
                                                  key=lambda w: (round(w["top"]), w["x0"]))) for c in cols]
    tall = sorted({(round(r["top"]), round(r["bottom"])) for r in rects if r["height"] > 25 and r["top"] >= hbot - 1
                   and abs(r["x0"] - cols[0][0]) < 4})
    body = [w for w in words if w["top"] >= hbot and cols[0][0] <= w["x0"] <= cols[-1][1]]
    if not body:
        return None
    # the table ends where its cells end: the last word inside a column band before the page footer
    bottom = max([b for _, b in tall] + [max(w["bottom"] for w in body if w["top"] < p.height * 0.9)])
    cuts = sorted({hbot} | {t for t, _ in tall} | {b for _, b in tall} | {bottom})
    rows = [[a, b] for a, b in zip(cuts, cuts[1:]) if b - a > 6]
    cells = []
    for a, b in rows:
        row = []
        for c in cols:
            crop = p.crop((c[0], a - 0.5, c[1], b + 0.5))
            row.append({"text": crop.extract_text() or "", "band": [c[0], c[1]]})
        cells.append(row)
    return {"bands": [list(c) for c in cols], "headers": headers, "top": htop, "header_bottom": hbot, "rows": rows,
            "cells": cells, "bottom": bottom}


# --- the pieces ------------------------------------------------------------------------------------------------------

class Doc:
    """A segmented document: pieces in order, every text unit (pieces and attachments) by id, and what was removed."""

    def __init__(self, sid: str):
        self.sid = sid
        self.file = MANIFEST[sid]["file"]
        self.pieces: list[dict] = []
        self.units: dict[str, dict] = {}
        self.removed: list[dict] = []   # running headers, footers and print furniture: {page, text, why}
        self.kind = doc_kind(sid)

    def add(self, piece: dict) -> dict:
        n = sum(1 for p in self.pieces if p["page"] == piece["page"]) + 1
        piece["id"] = piece.get("id") or f"p{piece['page']:03d}.{n:02d}"
        piece.setdefault("attached", [])
        piece.setdefault("refs", [])
        piece.setdefault("unresolved_refs", [])
        piece.setdefault("heading_path", [])
        piece.setdefault("labelled_by", "model")
        self.pieces.append(piece)
        self.units[piece["id"]] = piece
        return piece

    def attach(self, piece: dict, unit: dict) -> dict:
        unit["id"] = unit.get("id") or f"{piece['id']}.{unit['kind'][0]}{len(piece['attached']) + 1}"
        if unit["id"] in self.units and self.units[unit["id"]] is not unit:
            unit["id"] = f"{unit['id']}x{len(self.units)}"
        piece["attached"].append(unit)
        self.units[unit["id"]] = unit
        return unit

    def to_json(self) -> dict:
        return {"source_id": self.sid, "file": self.file, "kind": self.kind, "segmenter": SEGMENTER_VERSION,
                "pieces": self.pieces, "removed": self.removed}


def doc_kind(sid: str) -> str:
    m = MANIFEST[sid]
    if m["source_class"] == "federal" and re.search(r"\bCFR \d+\.\d+", m["title"]):
        return "cfr"
    if m["source_class"] == "medicare_policy":
        return "mcd"
    return "web"


def _running_lines(ps: list[str]) -> set[str]:
    """Lines (digits ignored) on at least half the pages of a document of 4 pages or more: running heads and feet."""
    if len(ps) < 3:
        return set()
    freq: dict[str, int] = {}
    for t in ps:
        for line in {re.sub(r"\d+", "#", normalise(x)) for x in t.split("\n") if normalise(x)}:
            freq[line] = freq.get(line, 0) + 1
    return {x for x, n in freq.items() if n >= max(2, len(ps) / 2)}


FURNITURE = [re.compile(p) for p in (
    r"^https?://\S+(?:\s+\d+/\d+)?$",                         # a printed web page's URL and page count
    r"^\d{1,2}/\d{1,2}/\d{2}, \d{1,2}:\d{2} [AP]M\b",          # a printed web page's date and time head
    r"^VerDate\b", r"^Sfmt\b", r"^Jkt\b", r"^Frm\b", r"\bY:\\SGML\\",   # printed Federal Register furniture
    r"^\d{1,3}$",                                              # a bare page number
    r"^[§�]\s?\d+\.\d+$",                                         # a printed CFR running head
    r"^\d+ CFR Ch\. [IVX]+ \(", r"^ces, HHS [§�]", r"^Centers for Medicare & Medicaid Servi",
    r"^42 CFR \d+\.\d+(?:\([^)]*\))*(?: \(enhanced display\) page \d+ of \d+)?$",   # eCFR running heads
)]


def _furniture(line: str, running: set[str], cfr_printed: bool) -> str | None:
    n = normalise(line)
    if not n:
        return "blank"
    if re.sub(r"\d+", "#", n) in running:
        return "running head or foot"
    if any(p.search(n) for p in FURNITURE):
        return "page furniture"
    if cfr_printed and len(n) <= 16 and " " not in n and not re.match(r"^[(§\[]", n) and not TERMINAL.search(n):
        return "print furniture (rotated margin text)"
    return None


def _locate_lines(norm_page: str, lines: list[str]) -> list[tuple[int, int] | None]:
    """Offsets of each raw line in the normalised page text, in order."""
    out, at = [], 0
    for ln in lines:
        n = normalise(ln)
        if not n:
            out.append(None)
            continue
        i = norm_page.find(n, at)
        if i < 0:
            out.append(None)
            continue
        out.append((i, i + len(n)))
        at = i + len(n)
    return out


# --- generic line documents (LCDs, articles, web pages) -------------------------------------------------------------

def _is_heading(text: str, short: bool, kind: str) -> tuple[int, str] | None:
    t = text.strip()
    if t.lower().rstrip(":") in _MCD_H or t.lower() in _MCD_H:
        return 1, t
    if len(t) > 90:
        return None
    if re.match(r"^[A-H]\.\s+\S", t) and short and len(t) < 90:
        return 3, t                                  # "B. For CKD patients NOT on dialysis"
    if re.match(r"^Group \d+(?: \(\d+ Codes?\)| Paragraph| Codes)?:?$", t):
        return 3, t
    if t.endswith(":") and short and len(t) < 80 and not re.match(r"^(?:Note|NOTE)\b", t):
        return 2, t
    if t.isupper() and 3 < len(t) < 60 and short and re.search(r"[A-Z]{3}", t):
        return 2, t
    return None


def _line_breaks(geo: list[dict], texts: list[str]) -> list[bool]:
    """For each line: does the text break deliberately after it (a short line, not a wrap)? The line is short when
    the next line's first word would have fitted in the space left before the right margin."""
    xs = [g["x1"] for g in geo if g]
    page_right = sorted(xs)[int(len(xs) * 0.95) - 1] if xs else 0
    out = []
    for i, g in enumerate(geo):
        if not g or i + 1 >= len(texts):
            out.append(True)
            continue
        # the right margin of the line's own column (lines that start near the same x), so a two-column page does
        # not make every line of its narrower column look short
        # (its neighbours above and below in the same column; a table in the same column does not count)
        near = [h["x1"] for h in (geo[i - 1] if i else None, geo[i + 1]) if h and abs(h["x0"] - g["x0"]) < 20]
        right = max([g["x1"]] + near) if near else page_right
        nxt = (texts[i + 1].split() or [""])[0]
        width = max(1.0, (g["x1"] - g["x0"]) / max(1, len(g["text"])))
        room = (len(nxt) + 1.5) * width
        # short against its neighbours; or short against the page when the next line starts a new sentence or item
        # (a list of short items, each starting with a capital, is not one wrapped paragraph)
        out.append(right - g["x1"] > room or (page_right - g["x1"] > room and bool(re.match(r"^[A-Z0-9•▪●◦]", nxt))))
    return out


def _geo_for_page(file_name: str, page: int, raw_lines: list[str]) -> list[dict | None]:
    """Geometry for each raw line of pages() (matched by text, in order); None where it does not match."""
    try:
        geo = page_geometry(file_name)[page - 1]
    except Exception:
        return [None] * len(raw_lines)
    out, j = [], 0
    for ln in raw_lines:
        n = normalise(ln)
        hit = None
        for k in range(j, min(j + 4, len(geo))):
            if normalise(geo[k]["text"]) == n:
                hit, j = geo[k], k + 1
                break
        out.append(hit)
    return out


def segment_lines(doc: Doc, pages_to_skip: dict[int, tuple[float, float]] | None = None) -> None:
    """LCDs, articles and web pages: headings, paragraphs, criteria lines, notes, footnotes and code-list tables."""
    ps = pages(doc.file)
    running = _running_lines(ps)
    path: list[tuple[int, str]] = []
    for pno, raw in enumerate(ps, 1):
        norm = normalise(raw)
        lines = raw.split("\n")
        offs = _locate_lines(norm, lines)
        geo = _geo_for_page(doc.file, pno, lines)
        breaks = _line_breaks(geo, lines)
        skip = (pages_to_skip or {}).get(pno)
        # 1. kept lines, each with its offsets; furniture removed (it breaks a run)
        kept: list[dict | None] = []
        for i, ln in enumerate(lines):
            why = _furniture(ln, running, False)
            if why == "blank":
                continue
            if why or offs[i] is None or (skip and geo[i] and skip[0] - 1 <= geo[i]["top"] <= skip[1] + 1):
                if why and why != "blank":
                    doc.removed.append({"page": pno, "text": normalise(ln), "why": why})
                kept.append(None)
                continue
            kept.append({"text": normalise(ln), "start": offs[i][0], "end": offs[i][1], "brk": breaks[i]})
        # 2. group into pieces
        runs: list[list[dict]] = []
        cur: list[dict] = []
        for k in kept:
            if k is None:
                if cur:
                    runs.append(cur)
                cur = []
                continue
            starts_new = (not cur or cur[-1]["brk"] or TERMINAL.search(cur[-1]["text"])
                          or re.match(r"^(?:[•▪●◦]|o\s|-\s|\d+\.\s|[A-H]\.\s|Note:|NOTE:|\*)", k["text"])
                          or bool(CODE_ROW.match(k["text"])) != bool(CODE_ROW.match(cur[-1]["text"]) if cur else False))
            if starts_new and cur:
                runs.append(cur)
                cur = []
            cur.append(k)
        if cur:
            runs.append(cur)
        # 3. code-list tables: consecutive code rows (and their wrapped descriptions), one piece per table
        merged: list[tuple[str, list[dict]]] = []
        for r in runs:
            first = r[0]["text"]
            is_code = bool(CODE_ROW.match(first)) or first in ("Code Description", "Code Description:")
            cont = (merged and merged[-1][0] == "code" and not is_code and len(r) == 1 and len(first) < 60
                    and (first.isupper() or re.match(r"^[A-Z0-9 ,()\-/&]+$", first)))
            if is_code and merged and merged[-1][0] == "code":
                merged[-1][1].extend(r)
            elif cont:
                merged[-1][1].extend(r)
            else:
                merged.append(("code" if is_code else "text", list(r)))
        first_on_page = True
        for kind, r in merged:
            start, end = r[0]["start"], r[-1]["end"]
            text = norm[start:end]
            codes = re.findall(rf"(?<![A-Z0-9.])({HCPCS}|{ICD}|{CPT})(?![0-9])", text)
            if kind == "code" and sum(1 for x in r if CODE_ROW.match(x["text"])) >= 2:
                p = doc.add({"page": pno, "kind": "code_table", "text": text, "locator": {"page": pno}, "start": start,
                             "end": end, "heading_path": [h for _, h in path], "codes": list(dict.fromkeys(codes)),
                             "labelled_by": "code"})
                continue
            h = _is_heading(text, r[-1]["brk"], doc.kind) if len(r) <= 2 else None
            pkind = "heading" if h else ("note" if re.match(r"^(?:Note|NOTE)\s*:", text) else
                                         "footnote" if re.match(r"^\*\s?\S", text) else
                                         "item" if (len(r) == 1 and len(text) < 140) or re.match(r"^(?:[•▪●◦]|o\s|-\s|\d+\.\s)", text)
                                         else "paragraph")
            if h:
                lvl, title = h
                path = [x for x in path if x[0] < lvl] + [(lvl, title)]
            prev = doc.pieces[-1] if doc.pieces else None
            p = doc.add({"page": pno, "kind": pkind, "text": text, "locator": {"page": pno}, "start": start, "end": end,
                         "heading_path": [t for _, t in path][:-1] if h else [t for _, t in path]})
            if first_on_page and prev is not None and prev["page"] == pno - 1 and re.match(r"^[a-z(<]", text)                     and prev["kind"] in ("paragraph", "item") and not TERMINAL.search(prev["text"]):
                p["structural_continues"] = prev["id"]   # a sentence that runs on from the previous page
            first_on_page = False
            if codes:
                p["codes"] = list(dict.fromkeys(codes))


# --- CFR sections ------------------------------------------------------------------------------------------------------

ROMAN = ["i", "ii", "iii", "iv", "v", "vi", "vii", "viii", "ix", "x", "xi", "xii", "xiii", "xiv", "xv"]


def _mtype(m: str) -> list[int]:
    """Possible levels of a paragraph marker: a=1, 1=2, i=3, A=4, (1) again=5 (italic), (i) again=6."""
    out = []
    if m.isdigit():
        out += [2, 5]
    elif m in ROMAN:
        out += [3, 6]
    if re.fullmatch(r"[a-z]{1,2}", m):
        out.append(1)
    if re.fullmatch(r"[A-Z]", m):
        out.append(4)
    return out


def _first(level: int) -> str:
    return {1: "a", 2: "1", 3: "i", 4: "A", 5: "1", 6: "i"}[level]


def _next(m: str, level: int) -> str | None:
    if level in (2, 5):
        return str(int(m) + 1)
    if level in (3, 6):
        return ROMAN[ROMAN.index(m) + 1] if m in ROMAN[:-1] else None
    return chr(ord(m) + 1) if len(m) == 1 else None


def _accept(m: str, path: list[tuple[int, str]], nxt: str | None = None) -> int | None:
    """The level at which marker m continues the current path, or None (an inline reference, not a paragraph).
    (i), (v) and (x) can be a letter or a roman numeral: the next marker in the text decides ((ii) after it: roman;
    (j) after it: a letter)."""
    levels = _mtype(m)
    deepest = path[-1][0] if path else 0
    if 1 in levels and any(lv in levels for lv in (3, 6)) and nxt:
        letter_ok = any(lv0 == 1 and _next(m0, 1) == m for lv0, m0 in path)
        if letter_ok and nxt == _next(m, 1):
            return 1
    # a first child one level down
    for lv in levels:
        if lv == deepest + 1 and m == _first(lv) and (lv != 5 or deepest == 4) and (lv != 6 or deepest == 5):
            return lv
    # the next sibling at this level or an ancestor level
    for lv0, m0 in reversed(path):
        if lv0 in levels and _next(m0, lv0) == m:
            return lv0
    if not path and 1 in levels and m == "a":
        return 1
    return None


REF_BEFORE = re.compile(r"(?:para-?\s?graphs?|under|in|and|or|to|through|of|[§�]+\s?[\d.]*)\s*(?:\([a-zA-Z0-9]{1,4}\))*$", re.I)


def segment_cfr(doc: Doc) -> None:
    ps = pages(doc.file)
    printed = MANIFEST[doc.sid].get("columns", 1) == 2
    running = _running_lines(ps)
    own = re.search(r"\bCFR (\d+\.\d+)", MANIFEST[doc.sid]["title"]).group(1)
    in_own = False
    after_own = False
    path: list[tuple[int, str]] = []
    titles: dict[str, str] = {}
    # every marker at a line start, in reading order: the look-ahead for (i), (v) and (x)
    seq = [m.group(1) for raw in ps for ln in raw.split("\n")
           if not _furniture(ln, running, printed) and (m := re.match(r"^\(([a-z]{1,4}|\d{1,2}|[A-Z])\)", normalise(ln)))]
    seq_i = [0]
    for pno, raw in enumerate(ps, 1):
        norm = normalise(raw)
        lines = raw.split("\n")
        offs = _locate_lines(norm, lines)
        # paragraph starts: a marker at a line start, or after a paragraph heading's period or dash on the same line
        segs: list[dict] = []   # {start, end, marker or None, section}
        cur = None
        for i, ln in enumerate(lines):
            why = _furniture(ln, running, printed)
            if why == "blank":
                continue
            if not why and offs[i] is not None and re.match(r"^\(", normalise(ln)):
                seq_i[0] += 1
            if why or offs[i] is None:
                if why:
                    doc.removed.append({"page": pno, "text": normalise(ln), "why": why})
                cur = None
                continue
            s, e = offs[i]
            t = norm[s:e]
            sec = re.match(r"^[§�]\s?(\d+\.\d+)\s+[A-Z]", t)
            if sec:
                if sec.group(1) == own:
                    in_own, path = True, []
                elif in_own:
                    in_own, after_own = False, True
                cur = {"start": s, "end": e, "marker": None, "heading": True, "own": in_own}
                segs.append(cur)
                continue
            # markers on this line
            cuts = []
            for x in re.finditer(r"\(([a-z]{1,4}|\d{1,2}|[A-Z])\)", t):
                before = norm[max(0, s + x.start() - 40): s + x.start()]
                at_line_start = x.start() == 0 or (cuts and cuts[-1][1] == x.start())
                after_heading = re.search(r"(?:[.—-]\s?)$", t[:x.start()]) is not None and not re.search(r"\w-\s$", t[:x.start()])
                chained = bool(cuts) and cuts[-1][1] == x.start()
                if not (at_line_start or after_heading or chained) or (REF_BEFORE.search(before) and not at_line_start):
                    continue
                if not in_own:
                    cuts.append((x.start(), x.end(), x.group(1)))
                    continue
                nxt = seq[seq_i[0]] if x.start() == 0 and seq_i[0] < len(seq) else None
                lv = _accept(x.group(1), path, nxt)
                if lv is None:
                    continue
                path = [p for p in path if p[0] < lv] + [(lv, x.group(1))]
                cuts.append((x.start(), x.end(), "".join(f"({m})" for _, m in path)))
            if not cuts:
                if cur is not None and cur.get("own") == in_own:
                    cur["end"] = e
                else:
                    cur = {"start": s, "end": e, "marker": None, "own": in_own}
                    segs.append(cur)
                continue
            if cuts[0][0] > 0:
                if cur is not None and cur.get("own") == in_own:
                    cur["end"] = s + cuts[0][0]
                else:
                    segs.append({"start": s, "end": s + cuts[0][0], "marker": None, "own": in_own})
            for j, (a, b, mk) in enumerate(cuts):
                end = s + (cuts[j + 1][0] if j + 1 < len(cuts) else len(t))
                cur = {"start": s + a, "end": end, "marker": mk if in_own else None, "own": in_own}
                segs.append(cur)
        for sg in segs:
            text = norm[sg["start"]:sg["end"]].strip()
            if not text:
                continue
            start = norm.find(text, sg["start"])
            if not sg["own"]:
                doc.add({"page": pno, "kind": "other_section", "text": text, "locator": {"page": pno}, "start": start,
                         "end": start + len(text), "labelled_by": "code",
                         "code_label": {"about": ["none"], "statement_type": "other",
                                        "reason": ("text of another CFR section printed on the same page" if after_own or printed
                                                   else "the page's title and source notes, before the section heading")}})
                continue
            mk = sg.get("marker")
            if mk:
                h = re.match(r"^\([^)]+\)\s*(.{2,90}?)(?:\.|-(?=\s*$|\s*\())", text)
                titles[mk] = h.group(1).strip() if h else ""
            parents = []
            if mk:
                parts = re.findall(r"\([^)]+\)", mk)
                for k in range(1, len(parts)):
                    pm = "".join(parts[:k])
                    parents.append(f"{pm} {titles.get(pm, '')}".strip())
            prev = doc.pieces[-1] if doc.pieces else None
            kind = "heading" if sg.get("heading") else "paragraph"
            p = doc.add({"page": pno, "kind": kind, "text": text, "locator": {"page": pno}, "start": start,
                         "end": start + len(text), "marker": mk,
                         "heading_path": [f"§ {own}"] + parents})
            if not mk and prev is not None and prev.get("marker") and kind == "paragraph" and prev["page"] != pno:
                # the rest of a paragraph after a page break or print furniture: the same paragraph continued
                p["marker"] = prev["marker"]
                p["structural_continues"] = prev["id"]
                p["heading_path"] = prev["heading_path"]
            elif not mk and prev is not None and prev.get("marker") and kind == "paragraph":
                p["marker"] = prev["marker"]
                p["structural_continues"] = prev["id"]
                p["heading_path"] = prev["heading_path"]


# --- tables with a header row ---------------------------------------------------------------------------------------

def _cell_text(doc: Doc, page: int, band: list, raw: str) -> tuple[str, int] | None:
    """The cell's text as it appears in the column's text (normalised), and its offset; None if it is not there."""
    n = normalise(raw)
    if not n:
        return None
    col = normalise(band_text(doc.file, page, band[0], band[1]))
    i = col.find(n)
    if i >= 0:
        return n, i
    # pdfplumber may read a cropped cell's first or last line slightly differently: try the longest matching run
    lines = [normalise(x) for x in raw.split("\n") if normalise(x)]
    for a in range(len(lines)):
        for b in range(len(lines), a, -1):
            t = " ".join(lines[a:b])
            if len(t) > 3 and (i := col.find(t)) >= 0:
                return t, i
    return None


def _code_blocks(text: str) -> list[dict]:
    """A code column cell split into blocks: a group heading, its code lines, and prose lines (instructions)."""
    blocks: list[dict] = []
    cur = None
    for ln in [x for x in text.split("\n") if normalise(x)]:
        n = normalise(ln)
        is_code = bool(CODE_ONLY_LINE.match(n) or CODE_DASH_LINE.match(n))
        if is_code:
            if cur is None or cur["prose"]:
                cur = {"heading": "", "codes": [], "prose": [], "lines": []}
                blocks.append(cur)
            cur["codes"] += re.findall(rf"(?<![A-Z0-9])({HCPCS}|{CPT})\*?", n)
            cur["lines"].append(n)
        elif cur is not None and cur["codes"] and not cur["prose"] and not re.match(r"^[A-Z][a-z]", n) is None and len(n) < 50 \
                and not TERMINAL.search(n) and not re.match(r"^(?:For|To|Or|Then|Use|Please|Call|submit)\b", n):
            cur = {"heading": n, "codes": [], "prose": [], "lines": [n]}
            blocks.append(cur)
        else:
            if cur is None:
                cur = {"heading": "", "codes": [], "prose": [], "lines": []}
                blocks.append(cur)
            if not cur["codes"] and not cur["prose"] and len(n) < 50 and not TERMINAL.search(n) and not cur["heading"]:
                cur["heading"] = n
            else:
                cur["prose"].append(n)
            cur["lines"].append(n)
    return blocks


def segment_tables(doc: Doc) -> dict[int, tuple[float, float]]:
    """Rows of tables with a header row. Returns the vertical range of each page's table, so the line segmenter
    leaves it out."""
    tabs = page_tables(doc.file)
    used: dict[int, tuple[float, float]] = {}
    last_row = None
    scope_codes = set(scope_list.CODES)
    for pno, t in enumerate(tabs, 1):
        if not t:
            continue
        used[pno] = (t["top"], t["bottom"])
        for ri, (cells, (top, bot)) in enumerate(zip(t["cells"], t["rows"])):
            texts = [c["text"] for c in cells]
            if not any(normalise(x) for x in texts):
                continue
            first, stmt, rest = texts[0], texts[1] if len(texts) > 1 else "", texts[2:]
            continued = not normalise(first) and not normalise(stmt) and last_row is not None
            # the statement cell (the second column), or the first column for a two-column table
            sc = 1 if len(cells) > 1 else 0
            main = _cell_text(doc, pno, cells[sc]["band"], texts[sc]) if normalise(texts[sc]) else None
            heads = t["headers"]
            if continued:
                row = last_row
            else:
                ct = _cell_text(doc, pno, cells[0]["band"], first) if normalise(first) else None
                text, off = main if main else (ct if ct else ("", 0))
                row = doc.add({"page": pno, "kind": "table_row", "text": text,
                               "locator": {"page": pno, "band": cells[sc if main else 0]["band"]}, "start": off,
                               "end": off + len(text), "column": heads[sc if main else 0],
                               "heading_path": [normalise(first)] if normalise(first) else [],
                               "row_top": top, "columns": heads})
                if ct and main:
                    doc.attach(row, {"kind": "cell", "column": heads[0], "text": ct[0], "start": ct[1],
                                     "end": ct[1] + len(ct[0]), "locator": {"page": pno, "band": cells[0]["band"]}})
                last_row = row
            # the code column(s): blocks of codes (code-handled) and prose (instructions), attached to the row
            for ci in range(2, len(cells)):
                for b in _code_blocks(texts[ci]):
                    body = " ".join(b["lines"])
                    located = _cell_text(doc, pno, cells[ci]["band"], "\n".join(b["lines"]))
                    if not located:
                        continue
                    btxt, off = located
                    in_scope = [c for c in dict.fromkeys(b["codes"]) if c in scope_codes]
                    unit = {"kind": "codes" if b["codes"] and not b["prose"] else "cell", "column": heads[ci],
                            "text": btxt, "start": off, "end": off + len(btxt),
                            "locator": {"page": pno, "band": cells[ci]["band"]}, "codes": list(dict.fromkeys(b["codes"])),
                            "in_scope_codes": in_scope, "group": b["heading"]}
                    if body and not b["codes"] and not b["prose"] and not b["heading"]:
                        continue
                    doc.attach(row, unit)
            # a statement cell on a continued row (rare): its own piece, continuing the row
            if continued and main:
                p = doc.add({"page": pno, "kind": "table_row", "text": main[0], "start": main[1], "end": main[1] + len(main[0]),
                             "locator": {"page": pno, "band": cells[sc]["band"]}, "column": heads[sc],
                             "heading_path": row["heading_path"], "structural_continues": row["id"]})
                last_row = p
        # footnotes printed inside the table: attached to the row whose code references them
    return used


def attach_table_footnotes(doc: Doc) -> None:
    """A table footnote ("*Codes J0897, ... also require ...") is attached to every row with a code that carries
    its marker, as pdftext.page_with_footnotes does for the page text."""
    import pdfplumber
    rows = [p for p in doc.pieces if p["kind"] == "table_row"]
    if not rows:
        return
    pages_with = sorted({u["locator"]["page"] for r in rows for u in [r] + r["attached"]})
    with pdfplumber.open(RAW / doc.file) as pdf:
        for pno in pages_with:
            p = pdf.pages[pno - 1]
            defs = footnote_definitions(p.extract_words(), p.width)
            for d in defs:
                for r in rows:
                    units = [u for u in [r] + r["attached"] if u["locator"]["page"] == pno]
                    marked = [c for u in units for c in re.findall(rf"\b({HCPCS})\{d['marker']}(?!\*)", u["text"])]
                    if not marked or any(a.get("kind") == "footnote" and a.get("text_raw") == d["text"] for a in r["attached"]):
                        continue
                    # the footnote's words as they appear in the page or a column (for its locator)
                    loc = _find_unit_text(doc, pno, d["text"], [u["locator"] for u in units])
                    if loc:
                        doc.attach(r, {"kind": "footnote", "marker": d["marker"], "text": loc[0], "start": loc[1],
                                       "end": loc[1] + len(loc[0]), "locator": loc[2], "text_raw": d["text"],
                                       "codes_marked": marked})


def _find_unit_text(doc: Doc, page: int, text: str, locs: list[dict]) -> tuple[str, int, dict] | None:
    n = normalise(text)
    for loc in locs + [{"page": page}]:
        src = normalise(band_text(doc.file, page, *loc["band"])) if "band" in loc else normalise(pages(doc.file)[page - 1])
        words = n.split()
        for k in range(len(words), 3, -1):
            t = " ".join(words[:k])
            i = src.find(t)
            if i >= 0:
                return t, i, {k2: v for k2, v in loc.items() if k2 in ("page", "band")}
    return None


# --- notes and footnotes attached; references resolved ------------------------------------------------------------

def attach_notes_and_footnotes(doc: Doc) -> None:
    ps = doc.pieces
    for i, p in enumerate(ps):
        if p["kind"] == "note":
            # a "Note:" is attached to the list it precedes: the items, code tables and paragraphs that follow it
            # under the same heading, up to the next heading or the next note (at most 12 pieces)
            for q in ps[i + 1:i + 13]:
                if q["kind"] not in ("item", "code_table") or q["heading_path"] != p["heading_path"]:
                    break
                doc.attach(q, {"kind": "note", "text": p["text"], "start": p["start"], "end": p["end"],
                               "locator": dict(p["locator"]), "from_piece": p["id"]})
        if p["kind"] == "footnote":
            marker = re.match(r"^(\*+|†|‡)", p["text"]).group(1)
            for q in ps:
                if q is p or q["page"] != p["page"]:
                    continue
                if re.search(rf"\w{re.escape(marker)}(?![*\w])", q["text"]):
                    doc.attach(q, {"kind": "footnote", "marker": marker, "text": p["text"], "start": p["start"],
                                   "end": p["end"], "locator": dict(p["locator"]), "from_piece": p["id"]})


PARA_REF = re.compile(r"para-?\s?graphs?\s+((?:\([a-zA-Z0-9]{1,4}\))+)(?:\s+(?:of|in)\s+this\s+section)?", re.I)
SECTION_REF = re.compile(r"[§�]{1,2}\s?(\d+\.\d+)((?:\([a-zA-Z0-9]{1,4}\))*)")
DOC_REF = re.compile(r"\b(?:LCD|Article|article)?\s?([AL]\d{5})\b")
RELATED_WORDS = re.compile(r"related (?:billing and coding )?article|billing and coding article|related LCD|associated LCD", re.I)
OTHER_REF = re.compile(r"\bNCD\s?\d{2,3}\.\d+|\bPub(?:\.|lication)\s?100-\d+|Internet-Only Manual|\bCR\s?\d{4,5}\b", re.I)


def _cfr_paragraph(doc: Doc, mk: str) -> list[dict]:
    """The pieces of a paragraph and its sub-paragraphs (marker path starts with mk)."""
    return [p for p in doc.pieces if (p.get("marker") or "").startswith(mk) and p["kind"] == "paragraph"]


def resolve_refs(doc: Doc) -> None:
    own = None
    if doc.kind == "cfr":
        own = re.search(r"\bCFR (\d+\.\d+)", MANIFEST[doc.sid]["title"]).group(1)
    related = MANIFEST[doc.sid].get("related") or []
    cfr_docs = {re.search(r"\bCFR (\d+\.\d+)", m["title"]).group(1): s for s, m in MANIFEST.items()
                if re.search(r"\bCFR (\d+\.\d+)", m["title"])}
    headings = {normalise(p["text"]).lower().rstrip(":"): p for p in doc.pieces if p["kind"] in ("heading",)} | \
        {p["heading_path"][0].lower(): p for p in doc.pieces if p["kind"] == "table_row" and p["heading_path"]}
    for p in doc.pieces:
        if p["labelled_by"] == "code" and p["kind"] != "code_table":
            continue
        t = p["text"]
        seen = set()
        # paragraph references inside this CFR section
        for x in PARA_REF.finditer(t):
            mk = x.group(1)
            if mk in seen:
                continue
            seen.add(mk)
            target = _cfr_paragraph(doc, mk) if own else []
            if target:
                text = " ".join(q["text"] for q in target)[:2500]
                doc.attach(p, {"kind": "ref", "ref": x.group(0), "text": target[0]["text"], "start": target[0]["start"],
                               "end": target[0]["end"], "locator": dict(target[0]["locator"]), "resolved_to": target[0]["id"],
                               "context": text, "pieces": [q["id"] for q in target]})
                p["refs"].append({"ref": x.group(0), "resolved_to": [q["id"] for q in target]})
            else:
                p["unresolved_refs"].append({"ref": x.group(0), "reason": "no such paragraph in this document"})
        # other CFR sections
        for x in SECTION_REF.finditer(t):
            sec, sub = x.group(1), x.group(2)
            if sec == own:
                continue
            key = (sec, sub)
            if key in seen:
                continue
            seen.add(key)
            other = cfr_docs.get(sec)
            if other and (RAW / MANIFEST[other]["file"]).exists():
                p["refs"].append({"ref": x.group(0), "resolved_to_document": other,
                                  "note": "a saved CFR section (another document in the manifest)"})
                d2 = _base(other)
                target = [q for q in d2.pieces if sub and (q.get("marker") or "").startswith(sub)][:3]
                if target:
                    p["refs"][-1]["context"] = " ".join(q["text"] for q in target)[:1500]
                    p["refs"][-1]["pieces"] = [q["id"] for q in target]
            else:
                p["unresolved_refs"].append({"ref": x.group(0), "reason": f"§ {sec} is not a saved document; not fetched"})
        # the paired LCD or billing article (manifest "related")
        ids = [x.group(1) for x in DOC_REF.finditer(t)]
        if RELATED_WORDS.search(t) or ids:
            want_article = re.search(r"billing", t, re.I) is not None
            want_lcd = re.search(r"LCD", t) is not None and not want_article
            for r in related:
                named = r["id"] in ids
                fits = (want_article and "billing" in (r.get("title") or "").lower()) or                        (want_lcd and str(r["id"]).startswith("L"))
                if not (named or (RELATED_WORDS.search(t) and fits)):
                    continue
                if r["id"] in seen:
                    continue
                seen.add(r["id"])
                if r.get("source_id") and r["source_id"] in MANIFEST and (RAW / MANIFEST[r["source_id"]]["file"]).exists():
                    ctx = related_context(r["source_id"])
                    p["refs"].append({"ref": r["id"], "resolved_to_document": r["source_id"], "title": r.get("title"),
                                      "context": ctx["text"], "pieces": ctx["pieces"]})
                elif RELATED_WORDS.search(t) or r["id"] in ids:
                    p["unresolved_refs"].append({"ref": f"{r['id']} {r.get('title', '')}".strip(),
                                                 "reason": "a related document that is not saved; not fetched"})
            for i in ids:
                if i not in seen and i not in doc.sid.upper() and not any(i == r["id"] for r in related):
                    seen.add(i)
                    p["unresolved_refs"].append({"ref": i, "reason": "not a related document in the manifest; not fetched"})
        # section names ("see injectable medications section")
        for x in re.finditer(r"\b(?:see|See|in the|under)\s+(?:the\s+)?([A-Z]?[a-z][\w ,/-]{3,60}?)\s+section\b", t):
            name = x.group(1).strip().lower()
            hit = headings.get(name) or next((v for k, v in headings.items() if k.startswith(name)), None)
            if hit and hit is not p:
                p["refs"].append({"ref": x.group(0), "resolved_to": [hit["id"]], "context": hit["text"][:800]})
            elif not hit:
                p["unresolved_refs"].append({"ref": x.group(0), "reason": "no section of that name in this document"})
        for x in OTHER_REF.finditer(t):
            if x.group(0) not in seen:
                seen.add(x.group(0))
                p["unresolved_refs"].append({"ref": x.group(0), "reason": "a document that is not saved; not fetched"})


@lru_cache(maxsize=None)
def related_context(sid: str) -> dict:
    """The part of a related document a reader would turn to: the pieces that name an in-scope concept's indication
    (for example 'CKD NOT on dialysis'), at most about 1500 characters, with their ids."""
    d = _base(sid)
    words = [w for c in scope_list.CONCEPTS.values() for w in c.get("indication_words", [])]
    hits = [p for p in d.pieces if p["kind"] in ("heading", "paragraph", "item", "note")
            and any(re.search(w, p["text"], re.I) for w in words)]
    out, n = [], 0
    for p in hits:
        if n + len(p["text"]) > 1500:
            break
        out.append(p)
        n += len(p["text"])
    return {"text": " | ".join(f"[{sid} {p['id']}, page {p['page']}] {p['text']}" for p in out), "pieces": [p["id"] for p in out]}


# --- entry point ------------------------------------------------------------------------------------------------------

@lru_cache(maxsize=None)
def segment(sid: str) -> Doc:
    """The document's pieces, with notes, footnotes and references attached."""
    doc = _base(sid)
    resolve_refs(doc)
    return doc


@lru_cache(maxsize=None)
def _base(sid: str) -> Doc:
    """Pieces, notes and footnotes, and the code labels, without references (a related document's context is read
    from here, so two documents that name each other do not recurse)."""
    doc = Doc(sid)
    if not (RAW / doc.file).exists():
        return doc
    if doc.kind == "cfr":
        segment_cfr(doc)
    else:
        skip = segment_tables(doc) if doc.kind == "web" else {}
        segment_lines(doc, skip)
        doc.pieces.sort(key=lambda p: (p["page"], p.get("row_top", 0) if p["kind"] == "table_row" else -1, p["start"]))
        _renumber(doc)
        attach_table_footnotes(doc)
    attach_notes_and_footnotes(doc)
    code_label(doc)
    return doc


def _renumber(doc: Doc) -> None:
    """Stable ids in reading order after tables and lines are merged: p<page>.<n>."""
    counts: dict[int, int] = {}
    old_to_new = {}
    for p in doc.pieces:
        counts[p["page"]] = counts.get(p["page"], 0) + 1
        new = f"p{p['page']:03d}.{counts[p['page']]:02d}"
        old_to_new[p["id"]] = new
    doc.units = {}
    for p in doc.pieces:
        old = p["id"]
        p["id"] = old_to_new[old]
        if p.get("structural_continues"):
            p["structural_continues"] = old_to_new.get(p["structural_continues"], p["structural_continues"])
        doc.units[p["id"]] = p
        for k, a in enumerate(p["attached"], 1):
            a["id"] = f"{p['id']}.{a['kind'][0]}{k}"
            doc.units[a["id"]] = a


def code_label(doc: Doc) -> None:
    """Labels given by code, not by the model: code-list tables (matched against scope.json by code) and text of
    another CFR section. Every other piece is labelled by the model."""
    for p in doc.pieces:
        if p["kind"] == "code_table":
            ins = [c for c in p.get("codes", []) if c in scope_list.CODES]
            p["in_scope_codes"] = ins
            p["code_label"] = {"about": [f"HCPCS|{c}" for c in ins] or ["none"], "statement_type": "other",
                               "reason": ("a code list: " + (f"in-scope codes {', '.join(ins)} matched by code" if ins
                                                             else f"{len(p.get('codes', []))} codes, none in scope"))}


def find_words(text: str, words: str) -> tuple[int, int] | None:
    """Where words copied from a text sit in it: exactly, then ignoring letter case, then allowing the printed
    line-break hyphen inside a word ("expe- dited"). The words themselves must be the same."""
    w = normalise(words or "").strip()
    if not w:
        return None
    i = text.find(w)
    if i < 0:
        i = text.lower().find(w.lower())
    if i >= 0:
        return i, i + len(w)
    parts = []
    for k, c in enumerate(w):
        if c.isspace():
            parts.append(r"\s+")
            continue
        parts.append(re.escape(c))
        if c.isalnum() and k + 1 < len(w) and w[k + 1].isalnum():
            parts.append(r"(?:-\s)?")
    m = re.search("".join(parts), text, re.I)
    return (m.start(), m.end()) if m else None


def heading_piece(doc: Doc, pid: str) -> list[str]:
    """The heading piece a piece sits under (the last heading before it whose text is its nearest heading)."""
    p = doc.units[pid]
    hp = p.get("heading_path") or []
    if not hp or p not in doc.pieces:
        return []
    i = doc.pieces.index(p)
    for q in reversed(doc.pieces[:i]):
        if q["kind"] in ("heading", "paragraph") and q["text"].strip() == hp[-1].strip():
            return [q["id"]]
    return []


def piece_hash(doc: Doc) -> str:
    return hashlib.sha256(json.dumps([[p["id"], p["text"]] for p in doc.pieces]).encode()).hexdigest()[:12]


def unit_text(doc: Doc, uid: str) -> str:
    return doc.units[uid]["text"]


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("source")
    ap.add_argument("--show", type=int, default=40)
    ap.add_argument("--json", type=Path)
    a = ap.parse_args(argv)
    d = segment(a.source)
    kinds: dict[str, int] = {}
    for p in d.pieces:
        kinds[p["kind"]] = kinds.get(p["kind"], 0) + 1
    print(f"{a.source}: {len(d.pieces)} pieces {kinds}; {len(d.removed)} furniture lines removed")
    for p in d.pieces[:a.show]:
        att = f" +{len(p['attached'])} attached" if p["attached"] else ""
        print(f"{p['id']} [{p['kind']}{' ' + p['marker'] if p.get('marker') else ''}] {' > '.join(p['heading_path'])[-60:]} :: "
              f"{p['text'][:110]}{att}{' refs ' + str(len(p['refs'])) if p['refs'] else ''}"
              f"{' unresolved ' + str(len(p['unresolved_refs'])) if p['unresolved_refs'] else ''}")
    if a.json:
        a.json.write_text(json.dumps(d.to_json(), indent=1, ensure_ascii=False), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
