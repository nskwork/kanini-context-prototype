"""Two PDF readers, compared page by page. pdfplumber (pdftext.py) is the first reader; pdftotext is the second.
They are compared on letters and digits only, so spacing and punctuation ("m2" against "m 2") do not count. Where
the letters differ inside a passage the tree holds, the tree takes pdftotext's words (a word pdfplumber drops or puts
in the wrong place), except where the difference involves digits (codes and values are flagged, never patched) or
where pdftotext has the words elsewhere on the page (moved, not misread). Every page where the readers disagree
gets a flag naming the page and the words."""
from __future__ import annotations

import re
from collections import Counter
from difflib import SequenceMatcher
from functools import lru_cache

from kanini_context.curation.pdftext import normalise, pages, pdftotext_pages

MAX_CHANGE = 40      # a single difference longer than this (in letters and digits) is not patched, only flagged
MIN_MATCH = 0.85     # the share of a passage's letters that must align with the second reader's page


def alnum(text: str) -> tuple[str, list[int]]:
    """The letters and digits of a text, lower case, with each one's index in the text."""
    idx = [i for i, ch in enumerate(text) if ch.isalnum()]
    return "".join(text[i].lower() for i in idx), idx


def _words_at(text: str, idx: list[int], a: int, b: int) -> str:
    """The words of the text that hold the letters a..b (b exclusive)."""
    if not idx:
        return ""
    lo = idx[min(a, len(idx) - 1)] if a < len(idx) else len(text)
    hi = idx[b - 1] + 1 if b > 0 else 0
    if b <= a:   # nothing on this side: the words around the gap
        lo, hi = (idx[a - 1] if a > 0 else 0), (idx[a] + 1 if a < len(idx) else len(text))
    while lo > 0 and not text[lo - 1].isspace():
        lo -= 1
    while hi < len(text) and not text[hi].isspace():
        hi += 1
    return normalise(text[lo:hi])


TOKEN = re.compile(r"[^\W\d_]+|\d+")


def tokens(text: str) -> list[str]:
    """The runs of letters and the runs of digits of a text, lower case, in order ("1.73m2" gives 1, 73, m, 2)."""
    return [t.lower() for t in TOKEN.findall(text)]


def _split(t: str, pool: Counter, depth: int = 0) -> list[str] | None:
    """t as 2 to 4 tokens of the pool run together (a lost space or a word hyphenated over a line break)."""
    if depth and pool[t] > 0:
        return [t]
    if depth >= 3:
        return None
    for i in range(1, len(t)):
        head = t[:i]
        if pool[head] > 0:
            pool[head] -= 1
            rest = _split(t[i:], pool, depth + 1)
            pool[head] += 1
            if rest:
                return [head] + rest
    return None


def _cancel_merges(only_a: Counter, only_b: Counter) -> None:
    """Take out of both sides a token of one reader that is several tokens of the other run together: the letters
    agree, only the spacing differs."""
    for t in sorted(only_a, key=len, reverse=True):
        while only_a[t] > 0 and len(t) >= 4:
            parts = _split(t, only_b)
            if not parts:
                break
            only_a[t] -= 1
            for x in parts:
                only_b[x] -= 1
    for c in (only_a, only_b):
        for k in [k for k, v in c.items() if v <= 0]:
            del c[k]


@lru_cache(maxsize=64)
def compare(file_name: str) -> dict:
    """{available, pages: {page: {"pdftotext": [words only it reads], "pdfplumber": [words only it reads]}}}: the
    pages where the two readers' letters and digits differ, word order and spacing aside."""
    a, b = pages(file_name), pdftotext_pages(file_name)
    if not b:
        return {"available": False, "pages": {}}
    out = {}
    for i, pa in enumerate(a):
        pb = b[i] if i < len(b) else ""
        ta, tb = tokens(pa), tokens(pb)
        only_a, only_b = Counter(ta) - Counter(tb), Counter(tb) - Counter(ta)
        if not (only_a or only_b):
            continue
        _cancel_merges(only_a, only_b)
        _cancel_merges(only_b, only_a)
        if only_a or only_b:
            out[i + 1] = {"pdftotext": sorted(only_b.elements())[:12], "pdfplumber": sorted(only_a.elements())[:12],
                          "count": sum(only_a.values()) + sum(only_b.values())}
    return {"available": True, "pages": out}


def patch(text: str, page_text: str) -> tuple[str, list[dict]]:
    """The text with the second reader's letters where the two readers differ inside it. The text is aligned with
    the page as pdftotext reads it; each difference of at most MAX_CHANGE letters is replaced by pdftotext's
    characters. Returns the text unchanged (and no changes) when it does not align well enough."""
    sa, ia = alnum(text)
    sb, ib = alnum(page_text)
    if not sa or not sb or sa in sb:
        return text, []
    sm = SequenceMatcher(None, sb, sa, autojunk=False)
    blocks = [m for m in sm.get_matching_blocks() if m.size]
    if not blocks or sum(m.size for m in blocks) < MIN_MATCH * len(sa):
        return text, []
    # the page region that the text aligns with
    lo, hi = blocks[0].a, blocks[-1].a + blocks[-1].size
    if hi - lo > 1.3 * len(sa) + 20:
        return text, []
    sub = SequenceMatcher(None, sa, sb[lo:hi], autojunk=False)
    out, changes, last = [], [], 0
    for op, i1, i2, j1, j2 in sub.get_opcodes():
        if op == "equal":
            continue
        if max(i2 - i1, j2 - j1) > MAX_CHANGE:
            return text, []
        mine, theirs = sa[i1:i2], sb[lo + j1:lo + j2]
        if any(ch.isdigit() for ch in mine + theirs):
            continue      # numbers and codes are not patched (the page is flagged): a wrong patch would change a value
        if mine and (mine in sb[:lo + j1] or mine in sb[lo + j2:]):
            continue      # the second reader has these words elsewhere on the page: moved, not misread
        new = page_text[ib[lo + j1]: ib[lo + j2 - 1] + 1] if j2 > j1 else ""
        if i2 > i1:                      # replace or delete the text's own characters
            a0, a1 = ia[i1], ia[i2 - 1] + 1
        else:                            # insert after the letter before the gap, with a space before the new word
            a0 = a1 = (ia[i1 - 1] + 1) if i1 > 0 else 0
            new = (" " + new) if new and a0 > 0 and not text[a0 - 1].isspace() else (new + " " if new else "")
            if a0 < len(text) and text[a0].isspace() and new.endswith(" "):
                new = new.rstrip()
        out.append(text[last:a0] + new)
        last = a1
        changes.append({"pdfplumber": normalise(text[max(0, a0 - 12):a1 + 12]),
                        "pdftotext": normalise((text[max(0, a0 - 12):a0] + new + text[a1:a1 + 12]))})
    out.append(text[last:])
    return normalise("".join(out)), changes


def second_page(file_name: str, page: int | None) -> str:
    b = pdftotext_pages(file_name)
    return b[page - 1] if page and 0 < page <= len(b) else ""
