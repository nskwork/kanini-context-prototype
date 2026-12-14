"""Page text for source documents, used by the quote checks and the approval view.

Each PDF in sources/raw/ is read page by page with pdfplumber. The text is kept as extracted
(for reading) and in a normalised form (for quote matching): whitespace collapsed, dashes and
quotes unified, so a quote copied from the PDF matches regardless of line breaks.
"""
from __future__ import annotations

import json
import re
import sys
from functools import lru_cache
from pathlib import Path

import logging

import pdfplumber

logging.getLogger("pdfminer").setLevel(logging.ERROR)

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "sources" / "raw"
CACHE = ROOT / "sources" / "text"

_DASHES = dict.fromkeys(map(ord, "‐‑‒–—−"), "-")
_QUOTES = {ord("‘"): "'", ord("’"): "'", ord("“"): '"', ord("”"): '"', ord(" "): " "}


def pdftotext_pages(file_name: str) -> list[str]:
    """Every page as a second reader, pdftotext (Poppler or Xpdf, its default reading-order mode), reads it. Used to
    catch words the first reader (pdfplumber) loses. An empty list when pdftotext is not installed. Cached on disk."""
    import shutil
    import subprocess
    exe = shutil.which("pdftotext")
    src = RAW / file_name
    if not exe or not src.exists():
        return []
    CACHE.mkdir(parents=True, exist_ok=True)
    cache = CACHE / f"{file_name}.pdftotext.pages.json"
    cache.parent.mkdir(parents=True, exist_ok=True)
    if cache.exists() and cache.stat().st_mtime >= src.stat().st_mtime:
        return json.loads(cache.read_text(encoding="utf-8"))
    out = subprocess.run([exe, "-enc", "UTF-8", str(src), "-"], capture_output=True).stdout.decode("utf-8", "replace")
    pp = out.split("\f")
    if pp and not pp[-1].strip():
        pp = pp[:-1]
    cache.write_text(json.dumps(pp, ensure_ascii=False), encoding="utf-8")
    return pp


def normalise(text: str) -> str:
    text = text.translate(_DASHES).translate(_QUOTES)
    text = text.replace("≤", "<=").replace("≥", ">=")
    return re.sub(r"\s+", " ", text).strip()


def _columns(file_name: str) -> int:
    """Two-column printed pages (such as a printed CFR page) are read left column first, then right."""
    manifest = json.loads((ROOT / "sources" / "manifest.json").read_text(encoding="utf-8"))
    # a new copy saved by check_sources (raw/incoming/) is printed like its source's saved copy
    return next((m.get("columns", 1) for m in manifest
                 if m["file"] == file_name or any((f.get("saved_as") or "").endswith(file_name) for f in m.get("change_flags", []))), 1)


@lru_cache(maxsize=None)
def pages(file_name: str) -> list[str]:
    """Raw text of every page (1-based page n is pages(f)[n-1]). Cached on disk."""
    CACHE.mkdir(parents=True, exist_ok=True)
    cols = _columns(file_name)
    cache = CACHE / f"{file_name}.c{cols}.pages.json"
    cache.parent.mkdir(parents=True, exist_ok=True)   # a new copy under raw/incoming/ caches under text/incoming/
    src = RAW / file_name
    if cache.exists() and cache.stat().st_mtime >= src.stat().st_mtime:
        return json.loads(cache.read_text(encoding="utf-8"))
    with pdfplumber.open(src) as pdf:
        if cols == 2:
            out = [((p.crop((0, 0, p.width / 2, p.height)).extract_text() or "") + "\n" +
                    (p.crop((p.width / 2, 0, p.width, p.height)).extract_text() or "")) for p in pdf.pages]
        else:
            out = [(p.extract_text() or "") for p in pdf.pages]
    cache.write_text(json.dumps(out), encoding="utf-8")
    return out


@lru_cache(maxsize=None)
def band_text(file_name: str, page: int, x0: float, x1: float) -> str:
    """Text of one column band of a page (tables printed as columns, such as an insurer list)."""
    with pdfplumber.open(RAW / file_name) as pdf:
        p = pdf.pages[page - 1]
        return p.crop((x0, 0, x1, p.height)).extract_text() or ""


def locate_text(file_name: str, locator: dict) -> str:
    """The text a locator points at: one page, or one column band of a page."""
    page = int(locator["page"])
    if "band" in locator:
        x0, x1 = locator["band"]
        return band_text(file_name, page, x0, x1)
    return pages(file_name)[page - 1]


# --- table footnotes (for the ingestion agent's input only; the quote check reads pages() unchanged) ---------------
MARKERS = ("**", "*", "†", "‡")


def _marker_of(text: str, at_end: bool) -> str | None:
    for m in MARKERS:
        if (text.endswith(m) if at_end else text.startswith(m)) and len(text) > len(m):
            return m
    return None


def _lines(words: list[dict], tol: float = 3) -> list[list[dict]]:
    out: list[list[dict]] = []
    for w in sorted(words, key=lambda w: (w["top"], w["x0"])):
        if out and abs(out[-1][0]["top"] - w["top"]) <= tol:
            out[-1].append(w)
        else:
            out.append([w])
    return [sorted(l, key=lambda w: w["x0"]) for l in out]


def footnote_definitions(words: list[dict], page_width: float = 612, max_words: int = 400) -> list[dict]:
    """Footnote texts on a page, from pdfplumber words: a word that starts with a marker ("*Codes") begins one; the
    footnote is read in its own column (left edge at the marker, right edge at the first wide gap on its first line)
    down to the first wide line gap. Returns [{marker, text, top}]."""
    defs = []
    for s in words:
        m = _marker_of(s["text"], at_end=False)
        if not m:
            continue
        line0 = sorted((w for w in words if abs(w["top"] - s["top"]) <= 3 and w["x0"] >= s["x0"]), key=lambda w: w["x0"])
        right = page_width
        for a, b in zip(line0, line0[1:]):
            if b["x0"] - a["x1"] > 15:
                right = (a["x1"] + b["x0"]) / 2
                break
        band = [w for w in words if w["top"] >= s["top"] - 3 and w["x0"] >= s["x0"] - 3 and w["x1"] <= right + 2]
        text, last_top, gap = [], None, None
        for line in _lines(band):
            if last_top is not None:
                step = line[0]["top"] - last_top
                if gap is None:
                    gap = step
                if step > 1.6 * gap or (line[0] is not s and _marker_of(line[0]["text"], at_end=False)):
                    break
            text += [w["text"] for w in line]
            last_top = line[0]["top"]
            if len(text) >= max_words:
                break
        defs.append({"marker": m, "text": " ".join(text)[len(m):].strip(), "top": s["top"]})
    return defs


def attach_footnotes(text: str, defs: list[dict], ref_tops: dict[str, float] | None = None) -> str:
    """Page text with each footnote attached to the lines that reference it ("J0897*" gets the "*" footnote). Where
    several footnotes share a marker, the one that names the referencing token wins, then the nearest one below it."""
    if not defs:
        return text
    out = []
    for line in text.split("\n"):
        notes = []
        for tok in line.split():
            m = _marker_of(tok, at_end=True)
            if not m or _marker_of(tok, at_end=False):
                continue
            bare = tok[: -len(m)].rstrip(",.;")
            cands = [d for d in defs if d["marker"] == m]
            if not cands:
                continue
            named = [d for d in cands if re.search(rf"(?<![\w.]){re.escape(bare)}(?![\w])", d["text"])]
            top = (ref_tops or {}).get(tok)
            below = sorted((d for d in cands if top is None or d["top"] >= top), key=lambda d: d["top"] - (top or 0))
            d = (named or below or cands)[0]
            if d["text"] not in notes:
                notes.append(d["text"])
        out.append(line + "".join(f" [footnote: {n}]" for n in notes))
    return "\n".join(out)


def page_with_footnotes(file_name: str, page: int) -> str:
    """One page's text (as pages() reads it) with table footnotes attached to the rows that reference them.
    For the ingestion agent's input only: the quote check keeps reading pages() unchanged."""
    text = pages(file_name)[page - 1]
    with pdfplumber.open(RAW / file_name) as pdf:
        p = pdf.pages[page - 1]
        words = p.extract_words()
        width = p.width
    defs = footnote_definitions(words, width)
    tops = {w["text"]: w["top"] for w in words if _marker_of(w["text"], at_end=True)}
    return attach_footnotes(text, defs, tops)


def find(file_name: str, quote: str) -> list[int]:
    """Pages (1-based) whose normalised text contains the normalised quote."""
    q = normalise(quote)
    return [i + 1 for i, t in enumerate(pages(file_name)) if q in normalise(t)]


if __name__ == "__main__":
    # usage: python pdftext.py <file> <regex>   prints matching normalised snippets with page numbers
    f, pat = sys.argv[1], sys.argv[2]
    for i, t in enumerate(pages(f)):
        n = normalise(t)
        for m in re.finditer(pat, n, flags=re.I):
            print(f"p{i + 1}: ...{n[max(0, m.start() - 150): m.end() + 250]}...")
