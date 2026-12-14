"""Step 1 of v4: one document tree per source, in code only.

    python -m kanini_context.ingest.v4.tree SOURCE [--show N] [--parser pdftext|docling]

Builders:
  - CFR sections: the saved eCFR XML. One node per paragraph, with its marker path as id: "p(b)(2)(i)". A paragraph's
    own italic heading and its ancestors' headings form the heading chain; a paragraph with children is their lead-in.
  - LCDs and billing articles: the saved Medicare Coverage Database rows. Each text field is a section ("sec_ind",
    "sec_doc", ...); its HTML gives headings, paragraphs, lists (lead-in sentence plus every item, together) and
    table rows. The code tables of an article become code lists in code (code, description, group, row id); the model
    sees each list as one node with its group paragraph and the count of codes, never the codes one by one.
  - Payer and CMS PDFs: the pieces of the PDF reader (pdftext.py through the v3 segmenter, or Docling), turned into
    the same nodes. A code table becomes a code list.

Every node has a stable id, its kind, its exact text, its page in the saved PDF and the quote there (the words as the
quote check will find them), its chain of headings, its list and lead-in (for list items), and the footnotes its
markers point to. References are found by pattern and resolved to a node or a saved source, or recorded as unresolved.

Reads the saved copies in kanini_context/sources/ only; never the approved rule files; never the internet.
"""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import re
import sys
import xml.etree.ElementTree as ET
from functools import lru_cache
from html.parser import HTMLParser
from pathlib import Path

from kanini_context.curation.checks import MANIFEST
from kanini_context.curation.pdftext import normalise, pages
from kanini_context.ingest import scope as scope_list
from kanini_context.ingest.v4 import sources

TREE_VERSION = "v4-tree-5"
SHOW_ROWS = 25   # a diagnosis code list of at most this many rows is shown row by row
LEAF_KINDS = {"para", "li", "row", "footnote", "note", "code_list"}

HCPCS = re.compile(r"(?<![A-Z0-9])([A-V]\d{4})(?![0-9])")


class Tree:
    """One document: nodes in reading order, by id; code lists; references; what could not be placed on a page."""

    def __init__(self, sid: str, source: str):
        self.sid, self.source = sid, source
        self.file = MANIFEST[sid]["file"]
        self.title = MANIFEST[sid]["title"]
        self.nodes: list[dict] = []
        self.by_id: dict[str, dict] = {}
        self.code_lists: dict[str, dict] = {}
        self.unplaced: list[str] = []
        self.reader_changes: list[dict] = []
        self.removed_cells: list[dict] = []    # table cells fix_cells took out (copies of words already kept)   # where the tree took the second PDF reader's words (readers.py)

    def add(self, node: dict) -> dict:
        nid = node["id"]
        if nid in self.by_id:   # keep ids unique and stable: a second node of the same id gets a suffix
            k = 2
            while f"{nid}~{k}" in self.by_id:
                k += 1
            node["id"] = nid = f"{nid}~{k}"
        node.setdefault("headings", [])
        node.setdefault("footnotes", [])
        node.setdefault("refs", [])
        node["text"] = normalise(node.get("text") or "")
        self.nodes.append(node)
        self.by_id[nid] = node
        return node

    def leaves(self) -> list[dict]:
        return [n for n in self.nodes if n["kind"] in LEAF_KINDS and (n["text"] or n["kind"] == "code_list")]

    def to_json(self) -> dict:
        return {"source_id": self.sid, "source": self.source, "file": self.file, "version": TREE_VERSION,
                "nodes": self.nodes, "code_lists": self.code_lists, "unplaced": self.unplaced}

    def hash(self) -> str:
        return hashlib.sha256(json.dumps([[n["id"], n["text"]] for n in self.nodes]).encode()).hexdigest()[:12]


# --- pages: where each node's words are in the saved PDF ------------------------------------------------------------

@lru_cache(maxsize=256)
def _squeezed(page: str) -> tuple[str, tuple[int, ...]]:
    """The page with every space and printed line-break hyphen removed, lower case, and where each kept character was."""
    keep, where = [], []
    for i, c in enumerate(page):
        if c.isspace():
            continue
        if c == "-" and i + 1 < len(page) and page[i + 1] == " " and i > 0 and page[i - 1].isalpha():
            continue
        keep.append(c.lower())
        where.append(i)
    return "".join(keep), tuple(where)


def _anchor(page: str, words: str, start: int = 0) -> tuple[int, int] | None:
    """Where words sit in a page: as v3 finds them (exact, case, line-break hyphen), else ignoring spaces altogether
    (a printed page often loses the space between two words: "inparagraph (a)(2)of")."""
    from kanini_context.ingest.v3.segment import find_words
    at = find_words(page[start:], words)
    if at:
        return at[0] + start, at[1] + start
    sq, where = _squeezed(page)
    w = re.sub(r"\s+", "", normalise(words)).lower()
    if not w:
        return None
    k0 = next((k for k, i in enumerate(where) if i >= start), len(where))
    k = sq.find(w, k0)
    if k < 0:
        return None
    return where[k], where[k + len(w) - 1] + 1


def place(tree: Tree) -> None:
    """Give every node its page and quote in the saved PDF. Search goes forward from the last placed node, so a
    repeated phrase is found in reading order; a node whose words are not found whole is placed by its first and last
    words on one page. A node that cannot be placed keeps page None and is listed in tree.unplaced."""
    ps = [normalise(p) for p in pages(tree.file)]
    cur_pg, cur_at = 0, 0
    for n in tree.nodes:
        t = " ".join(n["cells"]) if n.get("cells") and n["kind"] == "row" else n["text"]
        if n["kind"] == "code_list" or not t:
            n.setdefault("page", None)
            continue
        hit = None
        for pg in list(range(cur_pg, len(ps))) + list(range(0, cur_pg)):
            st = cur_at if pg == cur_pg else 0
            at = _anchor(ps[pg], t, st) or (_anchor(ps[pg], t) if st else None)
            if at:
                hit = (pg, at)
                break
        cont = None
        if not hit:
            w = t.split()
            if len(w) >= 8:
                head, tail = " ".join(w[:6]), " ".join(w[-6:])
                for pg in list(range(cur_pg, len(ps))) + list(range(0, cur_pg)):
                    a = _anchor(ps[pg], head, cur_at if pg == cur_pg else 0) or _anchor(ps[pg], head)
                    if not a:
                        continue
                    b = _anchor(ps[pg], tail, a[1])
                    if b and b[1] - a[0] < len(t) * 1.6 + 200:
                        hit = (pg, (a[0], b[1]))
                        break
                    if pg + 1 < len(ps):   # the node runs on to the next page
                        b2 = _anchor(ps[pg + 1], tail)
                        if b2 and (len(ps[pg]) - a[0]) + b2[1] < len(t) * 1.6 + 400:
                            hit = (pg, (a[0], len(ps[pg])))
                            cont = {"page": pg + 2, "quote": ps[pg + 1][:b2[1]].strip()}
                            break
        if hit:
            pg, (i, j) = hit
            n["page"], n["quote"] = pg + 1, ps[pg][i:j].strip()
            if cont:
                n["quote_continued"] = cont
            second_reader(tree, n, ("quote",))
            cur_pg, cur_at = pg, i
        else:
            n["page"] = n.get("page")
            tree.unplaced.append(n["id"])
    # a node the PDF prints out of order keeps the page of its neighbours, marked as such; it has no quote
    placed = [(i, n["page"]) for i, n in enumerate(tree.nodes) if n.get("quote")]
    for i, n in enumerate(tree.nodes):
        if n["id"] in tree.unplaced or (n["kind"] in ("code_list", "list", "heading") and not n.get("page")):
            before = [pg for k, pg in placed if k < i]
            after = [pg for k, pg in placed if k > i]
            if before or after:
                n["page"] = before[-1] if before else after[0]
                n["page_basis"] = "nearby"


def empty_pages(t: Tree) -> list[int]:
    """Pages of the saved PDF that have text but on which no node of the tree was placed. Only for a tree read from
    the PDF: an MCD or eCFR tree is read from the downloaded text, whose print-only parts (contractor table, revision
    history, keywords) and code-list pages are left out of the tree by design, so a PDF page cannot lose its text."""
    if not getattr(t, "read_from_pdf", False):
        return []
    try:
        ps = pages(t.file)
    except Exception:
        return []
    have = set()
    for n in t.nodes:
        if n.get("page") and n.get("quote"):
            have.add(n["page"])
        if (n.get("quote_continued") or {}).get("page"):
            have.add(n["quote_continued"]["page"])
    return [i + 1 for i, pg in enumerate(ps) if normalise(pg).strip() and (i + 1) not in have]


# --- CFR sections from eCFR XML --------------------------------------------------------------------------------------

ROMAN = {"i", "ii", "iii", "iv", "v", "vi", "vii", "viii", "ix", "x", "xi", "xii", "xiii", "xiv", "xv"}
MARK = re.compile(r"^\s*\(([a-zA-Z0-9]{1,4})\)")
EMBEDDED = re.compile(r"—\s*\(([a-zA-Z0-9]{1,4})\)")


def _level(m: str, path: list[tuple[int, str]], italic: bool = False, headed: bool = False) -> int:
    """The paragraph level of a marker: (a) 1, (1) 2, (i) 3, (A) 4, italic (1) 5, italic (i) 6. A roman-looking letter
    is the next letter of level 1 when it follows that letter and opens a headed paragraph, or when no level-3 roman
    is expected."""
    if m.isdigit():
        return 5 if italic else 2
    if m.isupper():
        return 4
    if italic:
        return 6
    if m in ROMAN:
        last1 = next((x for lv, x in reversed(path) if lv == 1), None)
        last3 = next((x for lv, x in reversed(path) if lv == 3), None)
        next_letter = last1 and len(m) == 1 and ord(m) == ord(last1) + 1
        expected_roman = (m == "i" and path and path[-1][0] >= 2) or \
            (last3 in ROMAN and ROMAN_ORDER.index(m) == ROMAN_ORDER.index(last3) + 1 if last3 in ROMAN_ORDER and m in ROMAN_ORDER else False)
        if next_letter and (headed or not expected_roman):
            return 1
        if expected_roman or any(lv >= 2 for lv, _ in path):
            return 3
        return 1 if len(m) == 1 else 3
    return 1


ROMAN_ORDER = ["i", "ii", "iii", "iv", "v", "vi", "vii", "viii", "ix", "x", "xi", "xii", "xiii", "xiv", "xv"]


def _italic(p: ET.Element) -> str | None:
    i = p.find("I")
    return normalise("".join(i.itertext())).rstrip(".") if i is not None and (i.text or "").strip() else None


def _markers(el: ET.Element, text: str) -> list[str]:
    """The paragraph markers a <P> opens: "(4)(i)" in a row, and a marker after an italic heading
    ("(b) <I>Timeframes</I>—(1) <I>Requests ...</I>" opens (b) and (1))."""
    marks, pos = [], 0
    while True:
        m = MARK.match(text[pos:])
        if not m:
            break
        marks.append(m.group(1))
        pos += m.end()
    if not marks:
        return marks
    italics = [normalise("".join(i.itertext())) for i in el.findall("I")]
    for it in italics:
        rest = text[pos:].lstrip()
        if not it or not rest.startswith(it):
            break
        pos = len(text) - len(rest) + len(it)
        m = re.match(r"\s*[-.]?\s*\(([a-zA-Z0-9]{1,4})\)\s", text[pos:])
        if not m:
            break
        marks.append(m.group(1))
        pos += m.end() - 1
    return marks


def build_cfr(sid: str) -> Tree:
    f = sources.structured_path(sid)
    if not f or not f.exists():
        raise FileNotFoundError(f"{sid}: no saved eCFR XML (run kanini_context.ingest.v4.sources --fetch-ecfr)")
    root = ET.fromstring(f.read_bytes())
    t = Tree(sid, f"eCFR XML ({f.name})")
    head = normalise("".join(root.find("HEAD").itertext()))
    sec = root.get("N")
    t.add({"id": f"s{sec}", "kind": "heading", "text": head, "level": 0})
    path: list[tuple[int, str]] = []
    heads: dict[int, str] = {}
    for el in root:
        if el.tag not in ("P", "FP", "CITA", "NOTE", "EXTRACT"):
            continue
        text = normalise("".join(el.itertext()))
        if not text:
            continue
        if el.tag == "CITA":
            t.add({"id": "citation", "kind": "note", "text": text, "headings": [head]})
            continue
        marks = _markers(el, text)
        own_head = _italic(el)
        raw = ET.tostring(el, encoding="unicode")
        italic_first = bool(re.match(r"<P[^>]*>\s*\(<I>\w{1,4}</I>\)", raw))
        if marks:
            for k, mk in enumerate(marks):
                lv = _level(mk, path, italic=italic_first and k == 0, headed=bool(own_head) and k == len(marks) - 1)
                path = [x for x in path if x[0] < lv] + [(lv, mk)]
                for k in [k for k in heads if k >= lv]:
                    heads.pop(k)
            if own_head:
                heads[path[-1][0]] = own_head
        nid = "p" + "".join(f"({x})" for _, x in path) if path else f"p_{len(t.nodes)}"
        parent = "p" + "".join(f"({x})" for _, x in path[:-1]) if len(path) > 1 else None
        node = t.add({"id": nid, "kind": "para", "text": text, "marker": "".join(f"({x})" for _, x in path),
                      "headings": [head] + [heads[k] for k in sorted(heads) if k <= (path[-1][0] if path else 0)],
                      "parent": parent if parent in t.by_id else None})
        if node["parent"]:
            node["lead_in"] = node["parent"]
            t.by_id[node["parent"]].setdefault("children", []).append(node["id"])
    place(t)
    return t


# --- LCDs and articles from the Coverage Database rows ----------------------------------------------------------------

LCD_FIELDS = [("cms_cov_policy", "sec_ncp", "CMS National Coverage Policy"),
              ("indication", "sec_ind", "Coverage Indications, Limitations, and/or Medical Necessity"),
              ("summary_of_evidence", "sec_soe", "Summary of Evidence"),
              ("analysis_of_evidence", "sec_aoe", "Analysis of Evidence (Rationale for Determination)"),
              ("doc_reqs", "sec_doc", "Documentation Requirements"),
              ("util_guide", "sec_util", "Utilization Guidelines"),
              ("coding_guidelines", "sec_coding", "Coding Guidelines"),
              ("source_info", "sec_src", "Sources of Information"),
              ("bibliography", "sec_bib", "Bibliography"),
              ("associated_info", "sec_assoc", "Associated Information")]
ART_FIELDS = [("description", "sec_text", "Article Text"),
              ("cms_cov_policy", "sec_ncp", "CMS National Coverage Policy"),
              ("other_comments", "sec_other", "Other Comments"),
              ("add_icd10_info", "sec_icd_add", "Additional ICD-10 Information")]


class _Blocks(HTMLParser):
    """HTML to blocks: ('h', text), ('p', text, bold_only), ('li', text, depth, list_no, item_no), ('tr', cells),
    ('sup', marker) inside text as [^n]."""

    BLOCK = {"p", "div", "h1", "h2", "h3", "h4", "h5", "h6", "li", "tr", "br", "td", "th", "table"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out: list[tuple] = []
        self.buf: list[str] = []
        self.bold_chars = 0
        self.all_chars = 0
        self.bold = 0
        self.stack: list[str] = []
        self.lists: list[list[int]] = []   # [list number, items so far]
        self.n_lists = 0
        self.cells: list[str] | None = None
        self.in_cell = False
        self.sup = False

    def _flush(self, tag: str | None = None):
        txt = normalise("".join(self.buf))
        bold_only = self.all_chars > 0 and self.bold_chars >= self.all_chars * 0.9
        self.buf, self.bold_chars, self.all_chars = [], 0, 0
        if not txt:
            return
        if self.in_cell and self.cells is not None:
            self.cells.append(txt)
            return
        if tag and tag[0] == "h" and tag[1:].isdigit():
            self.out.append(("h", txt))
        elif self.lists and "li" in self.stack:
            ln, k = self.lists[-1]
            parent = tuple(self.lists[-2]) if len(self.lists) > 1 else None
            self.out.append(("li", txt, len(self.lists), ln, k, parent))
        else:
            self.out.append(("p", txt, bold_only))

    def handle_starttag(self, tag, attrs):
        if tag in ("strong", "b"):
            self.bold += 1
        if tag == "sup":
            self.sup = True
        if tag in ("ul", "ol"):
            self._flush()
            self.n_lists += 1
            self.lists.append([self.n_lists, 0])
        elif tag == "li":
            self._flush()
            if self.lists:
                self.lists[-1][1] += 1
            self.stack.append("li")
        elif tag == "tr":
            self._flush()
            self.cells = []
        elif tag in ("td", "th"):
            self._flush()
            self.in_cell = True
        elif tag in self.BLOCK:
            self._flush()
            self.stack.append(tag)

    def handle_endtag(self, tag):
        if tag in ("strong", "b"):
            self.bold = max(0, self.bold - 1)
        if tag == "sup":
            self.sup = False
        if tag in ("ul", "ol"):
            self._flush()
            if self.lists:
                self.lists.pop()
        elif tag == "li":
            self._flush()
            if "li" in self.stack:
                self.stack.reverse()
                self.stack.remove("li")
                self.stack.reverse()
        elif tag in ("td", "th"):
            self._flush()
            self.in_cell = False
        elif tag == "tr":
            if self.cells:
                self.out.append(("tr", self.cells))
            self.cells = None
        elif tag in self.BLOCK:
            self._flush(tag)
            if tag in self.stack:
                self.stack.remove(tag)

    def handle_data(self, data):
        if self.sup and data.strip():
            data = f"[^{data.strip()}]"
        self.buf.append(data)
        n = len(data.strip())
        self.all_chars += n
        if self.bold:
            self.bold_chars += n

    def close(self):
        super().close()
        self._flush()


def html_blocks(s: str) -> list[tuple]:
    p = _Blocks()
    p.feed(html.unescape(s or "") if "&lt;" in (s or "") else (s or ""))
    p.close()
    return p.out


FOOTMARK = re.compile(r"\[\^(\w{1,3})\]")


def _add_blocks(t: Tree, sec_id: str, sec_title: str, blocks: list[tuple]) -> None:
    sub: str | None = None
    sub_id: str | None = None
    np = nl = nr = 0
    last_para: str | None = None
    list_ids: dict[int, str] = {}
    item_ids: dict[tuple, str] = {}
    for b in blocks:
        heads = [sec_title] + ([sub] if sub else [])
        if b[0] == "h" or (b[0] == "p" and b[2] and len(b[1]) < 140 and not re.search(r"[.;]$", b[1])):
            sub = b[1].rstrip(":") if not b[1].endswith(":") else b[1]
            np += 1
            sub_id = f"{sec_id}/h_{np}"
            t.add({"id": sub_id, "kind": "heading", "text": b[1], "headings": [sec_title]})
            last_para = sub_id if b[1].endswith(":") else None
            continue
        if b[0] == "p":
            np += 1
            n = t.add({"id": f"{sec_id}/p_{np}", "kind": "para", "text": b[1], "headings": heads})
            last_para = n["id"]
            if re.match(r"^\s*\*?\s*(?:Note|NOTE)\b", b[1]) or FOOTMARK.match(b[1]) or re.match(r"^\s*\d\s+\S", b[1]) and len(b[1]) < 400:
                if FOOTMARK.match(b[1]) or re.match(r"^\s*\*\s", b[1]):
                    n["kind"] = "footnote"
            continue
        if b[0] == "li":
            _, txt, depth, ln, k, parent = b
            if (ln, k) in item_ids:   # a second paragraph inside the same list item
                n = t.by_id[item_ids[(ln, k)]]
                n["text"] = normalise(n["text"] + " " + txt)
                continue
            if ln not in list_ids:
                nl += 1
                lid = f"{sec_id}/list_{nl}"
                list_ids[ln] = lid
                parent_item = item_ids.get(parent) if parent else None
                t.add({"id": lid, "kind": "list", "text": "", "headings": heads,
                       "lead_in": parent_item or last_para, "items": [],
                       **({"parent_item": parent_item} if parent_item else {})})
            lid = list_ids[ln]
            n = t.add({"id": f"{lid}/li_{k}", "kind": "li", "text": txt, "headings": heads, "list": lid,
                       "lead_in": t.by_id[lid].get("lead_in"), "depth": depth})
            item_ids[(ln, k)] = n["id"]
            t.by_id[lid]["items"].append(n["id"])
            continue
        if b[0] == "tr":
            nr += 1
            t.add({"id": f"{sec_id}/tbl/r_{nr}", "kind": "row", "text": " | ".join(b[1]), "cells": b[1], "headings": heads})


def _footnotes(t: Tree) -> None:
    """A node whose text carries a footnote marker [^n] points at the footnote node that starts with that marker."""
    notes = {}
    for n in t.nodes:
        if n["kind"] == "footnote":
            m = FOOTMARK.match(n["text"]) or re.match(r"^\s*(\*+)\s", n["text"])
            if m:
                notes[m.group(1)] = n["id"]
    for n in t.nodes:
        if n["kind"] == "footnote":
            continue
        for m in FOOTMARK.finditer(n["text"]):
            if m.group(1) in notes:
                n["footnotes"].append(notes[m.group(1)])


def _strip_marks(t: Tree) -> None:
    """Superscripts that point at no footnote are kept as plain characters (m[^2] is "m2" as printed)."""
    used = {f for n in t.nodes for f in n["footnotes"]}
    marks = {(FOOTMARK.match(t.by_id[f]["text"]) or [None, None])[1] for f in used if f in t.by_id}
    for n in t.nodes:
        n["text"] = FOOTMARK.sub(lambda m: "" if m.group(1) in marks else m.group(1), n["text"]).strip()


def build_mcd(sid: str) -> Tree:
    f = sources.structured_path(sid)
    if not f or not f.exists():
        raise FileNotFoundError(f"{sid}: no saved Coverage Database rows (run kanini_context.ingest.v4.sources --mcd)")
    d = json.loads(f.read_text(encoding="utf-8"))
    doc, tables = d["document"], d["tables"]
    is_lcd = "lcd_id" in doc
    t = Tree(sid, f"Medicare Coverage Database download rows ({f.name})")
    t.add({"id": "title", "kind": "heading", "text": doc["title"], "level": 0})
    for field, sec_id, sec_title in (LCD_FIELDS if is_lcd else ART_FIELDS):
        if not (doc.get(field) or "").strip():
            continue
        t.add({"id": sec_id, "kind": "heading", "text": sec_title, "level": 1, "field": field})
        _add_blocks(t, sec_id, sec_title, html_blocks(doc[field]))
    if not is_lcd:
        _article_code_lists(t, tables)
    _footnotes(t)
    _strip_marks(t)
    place(t)
    return t


def _article_code_lists(t: Tree, tables: dict) -> None:
    """The article's code tables: one section per table kind, one code list per group, with the group's paragraph as
    nodes before it. Rows are kept in code (tree.code_lists), with a row id each."""
    specs = [("article_x_hcpc_code", "article_x_hcpc_code_group", "hcpc_code_group", "hcpc_code_id",
              lambda r: r.get("long_description") or r.get("short_description"), "HCPCS", "sec_hcpcs", "CPT/HCPCS Codes"),
             ("article_x_icd10_covered", "article_x_icd10_covered_group", "icd10_covered_group", "icd10_code_id",
              lambda r: r.get("description"), "ICD10CM", "sec_icd_cov", "ICD-10-CM Codes that Support Medical Necessity"),
             ("article_x_icd10_noncovered", "article_x_icd10_noncovered_group", "icd10_noncovered_group", "icd10_code_id",
              lambda r: r.get("description"), "ICD10CM", "sec_icd_non", "ICD-10-CM Codes that DO NOT Support Medical Necessity"),
             ("article_x_hcpc_modifier", None, "hcpc_modifier_group", "hcpc_modifier_code_id",
              lambda r: r.get("description"), "MOD", "sec_mod", "CPT/HCPCS Modifiers"),
             ("article_x_bill_code", None, None, "bill_code_id", lambda r: r.get("description"), "BILL", "sec_bill", "Bill Type Codes"),
             ("article_x_revenue_code", None, None, "revenue_code_id", lambda r: r.get("description"), "REV", "sec_rev", "Revenue Codes")]
    for rows_t, groups_t, gcol, ccol, desc, system, sec_id, sec_title in specs:
        rows = tables.get(rows_t) or []
        groups = {g[gcol]: g for g in (tables.get(groups_t) or [])} if groups_t else {}
        if not rows and not groups:
            continue
        t.add({"id": sec_id, "kind": "heading", "text": sec_title, "level": 1})
        gids = sorted({r.get(gcol) or "1" for r in rows} | set(groups), key=lambda x: int(x) if str(x).isdigit() else 0)
        for g in gids:
            gsec = f"{sec_id}/g{g}"
            heads = [sec_title, f"Group {g}"]
            t.add({"id": gsec, "kind": "heading", "text": f"Group {g} Paragraph:", "headings": [sec_title]})
            if g in groups:
                _add_blocks(t, gsec, f"{sec_title}, Group {g}", html_blocks(groups[g].get("paragraph") or ""))
            mine = sorted([r for r in rows if (r.get(gcol) or "1") == g], key=lambda r: int(r.get("sort_order") or 0))
            if not mine:
                continue
            cl_id = f"{gsec}/codes"
            lst = [{"code": r[ccol], "system": system, "description": normalise(desc(r) or ""), "group": g,
                    "row_id": f"{cl_id}/r_{i}"} for i, r in enumerate(mine, 1)]
            t.code_lists[cl_id] = {"id": cl_id, "system": system, "group": g, "heading": sec_title, "rows": lst}
            inscope = [x["code"] for x in lst if x["system"] == "HCPCS" and x["code"] in scope_list.CODES]
            summary = (f"{sec_title}, group {g}: {len(lst)} codes ({lst[0]['code']} {lst[0]['description'][:60]}"
                       + (f" ... {lst[-1]['code']} {lst[-1]['description'][:60]}" if len(lst) > 1 else "") + ")")
            if system in ("HCPCS", "MOD") and len(lst) <= 25:
                summary = f"{sec_title}, group {g}: " + "; ".join(f"{x['code']} {x['description']}" for x in lst)
            t.add({"id": cl_id, "kind": "code_list", "text": summary, "headings": heads, "code_list": cl_id,
                   "in_scope_codes": inscope, "rows": len(lst)})


# --- PDFs ----------------------------------------------------------------------------------------------------------------

def build_pdf(sid: str, parser: str = "pdftext") -> Tree:
    if parser == "docling":
        from kanini_context.ingest.v4 import docling_tree
        return docling_tree.build(sid)
    from kanini_context.ingest.v3 import segment as seg
    d = seg.segment(sid)
    t = Tree(sid, f"PDF read by pdftext.py and the v3 segmenter ({d.file})")
    heading_ids: dict[str, str] = {}
    last_para = None
    cur_list = None
    nl = 0
    for p in d.pieces:
        heads = list(p.get("heading_path") or [])
        kind = p["kind"]
        base = {"page": p["page"], "quote": p["text"], "headings": heads, "v3_piece": p["id"]}
        if p.get("locator", {}).get("band"):
            base["band"] = p["locator"]["band"]
        if kind == "heading":
            n = t.add({"id": p["id"], "kind": "heading", "text": p["text"], **base})
            heading_ids[p["text"]] = n["id"]
            last_para, cur_list = n["id"], None
            continue
        if kind == "code_table":
            cl_id = p["id"]
            rows = [{"code": c, "system": "HCPCS", "description": "", "group": None, "row_id": f"{cl_id}/r_{i}"}
                    for i, c in enumerate(HCPCS.findall(p["text"]), 1)]
            t.code_lists[cl_id] = {"id": cl_id, "system": "HCPCS", "group": None, "heading": heads[-1] if heads else "", "rows": rows}
            t.add({"id": cl_id, "kind": "code_list", "text": p["text"][:400] + (" ..." if len(p["text"]) > 400 else ""),
                   "code_list": cl_id, "in_scope_codes": p.get("in_scope_codes") or [], "rows": len(rows), **base})
            continue
        if kind == "item":
            if cur_list is None:
                nl += 1
                cur_list = f"list_{nl}"
                t.add({"id": cur_list, "kind": "list", "text": "", "headings": heads, "lead_in": last_para, "items": [],
                       "page": p["page"]})
            n = t.add({"id": p["id"], "kind": "li", "text": p["text"], "list": cur_list,
                       "lead_in": t.by_id[cur_list]["lead_in"], **base})
            t.by_id[cur_list]["items"].append(n["id"])
            continue
        cur_list = None
        nk = {"table_row": "row", "note": "note", "paragraph": "para"}.get(kind, "para")
        extra = {}
        if kind == "table_row":
            extra["cells"] = [a["text"] for a in p.get("attached") or [] if a["kind"] in ("cell", "column")]
            extra["codes"] = [c for a in p.get("attached") or [] for c in (a.get("in_scope_codes") or [])]
        n = t.add({"id": p["id"], "kind": nk, "text": p["text"], **base, **extra})
        for a in p.get("attached") or []:
            if a["kind"] in ("footnote", "note"):
                fid = a["id"]
                if fid not in t.by_id:
                    t.add({"id": fid, "kind": "footnote", "text": a["text"], "page": a.get("page") or p["page"],
                           "quote": a["text"], "headings": heads, "of": p["id"]})
                n["footnotes"].append(fid)
            else:
                # every other attachment (a cell, a column, a block of codes) is kept: in the row's cells, and as a
                # node of its own, placed on its own page, which a span can point at. A table that runs over several
                # pages keeps its later pages this way.
                c = t.add({"id": a["id"], "kind": "cell", "text": a["text"], "headings": heads, "of": n["id"],
                           "attached_kind": a["kind"], "codes": a.get("in_scope_codes") or []})
                n.setdefault("cells_detail", []).append({"id": c["id"], "text": a["text"], "kind": a["kind"],
                                                         "codes": a.get("in_scope_codes") or []})
        if p["text"].rstrip().endswith(":"):
            last_para = n["id"]
        elif nk == "para":
            last_para = n["id"]
    fix_cells(t)
    place_cells(t)
    t.read_from_pdf = True
    for n in t.nodes:   # the PDF's words as the second reader reads them, where the two readers differ
        if n["kind"] not in ("list", "code_list"):
            second_reader(t, n, ("text", "quote"))
        for c in n.get("cells_detail") or []:
            c["text"] = t.by_id[c["id"]]["text"] if c["id"] in t.by_id else c["text"]
    return t


PATCHED_KINDS = {"para", "li", "note", "footnote", "heading"}   # running text only


def second_reader(t: Tree, n: dict, fields: tuple[str, ...]) -> None:
    """Where the second PDF reader (pdftotext) reads the node's words differently from the first (pdfplumber), take
    the second reader's words and record the change."""
    from kanini_context.ingest.v4 import readers
    if n["kind"] not in PATCHED_KINDS:   # in a table the readers order the columns differently: flagged, not patched
        return
    page = readers.second_page(t.file, n.get("page"))
    if not page:
        return
    for f in fields:
        if not n.get(f):
            continue
        new, ch = readers.patch(n[f], page)
        if ch:
            n[f] = new
            t.reader_changes += [{"page": n["page"], "node": n["id"], "field": f, **c} for c in ch]


CELL_CODE = re.compile(r"\b(?:[A-Z]\d{4}|\d{4}[A-Z]|\d{5})\b|\b[A-Z]\d{2}\.[0-9A-Z]{1,4}\b")
PROSE_WORDS = {"the", "a", "an", "and", "or", "to", "for", "of", "on", "in", "at", "you", "your", "use", "please",
               "select", "all", "including", "with", "by", "from", "can", "is", "are", "be", "after", "then", "sign",
               "submit", "call", "go", "get", "contact", "who", "that", "this", "these"}
OPENERS = PROSE_WORDS | {"if", "when", "prior", "note", "except", "notification", "for"}
SENTENCE_END = re.compile(r"(?:[.!?]|\b\d{3}-\d{3}-\s?\d{4}\.?)(?=\s|$)")


def _prose_start(text: str) -> int | None:
    """Where a paragraph that is not part of a code list starts in a cell that begins with codes: the first word,
    after at least one code, that opens eight words with no code and at least three ordinary prose words."""
    words = [(m.start(), m.group()) for m in re.finditer(r"\S+", text)]
    if not any(CELL_CODE.search(w) for _, w in words[:6]):
        return None   # the cell does not begin with codes
    seen_code = False
    for i, (at, w) in enumerate(words):
        if CELL_CODE.search(w):
            seen_code = True
            continue
        if not seen_code or not (w[:1].isupper() or w.startswith("*")):
            continue
        if w.lower().strip("*.,:") not in OPENERS or (i and words[i - 1][1] in ("-", "–")):
            continue   # a drug or group name in the list ("Q5101 - Zarxio"), not the start of a paragraph
        window = [x for _, x in words[i:i + 8]]
        if len(window) < 6 or any(CELL_CODE.search(x) for x in window):
            continue
        if sum(x.lower().strip(".,;:*") in PROSE_WORDS for x in window) >= 3:
            return at
    return None


def _insert_after(t: Tree, prev: dict, node: dict) -> dict:
    nid, k = node["id"], 2
    while node["id"] in t.by_id:
        node["id"] = f"{nid}~{k}"
        k += 1
    for key in ("headings", "footnotes", "refs"):
        node.setdefault(key, [])
    t.nodes.insert(t.nodes.index(prev) + 1, node)
    t.by_id[node["id"]] = node
    return node


def _sync_row(t: Tree, row: dict) -> None:
    cells = [n for n in t.nodes if n["kind"] == "cell" and n.get("of") == row["id"]]
    old = {c["id"]: c for c in row.get("cells_detail") or []}
    row["cells_detail"] = [{"id": c["id"], "text": c["text"], "kind": old.get(c["id"], {}).get("kind", c.get("attached_kind")),
                            "codes": c.get("codes") or []} for c in cells]
    row["cells"] = [c["text"] for c in cells if c.get("attached_kind") in ("cell", "column")]


def fix_cells(t: Tree) -> None:
    """Cell boundaries in PDF tables. (1) A cell that begins with a list of codes ends where a paragraph that is not
    part of the list starts (such as how to obtain prior authorization): the paragraph becomes a cell of its own in the
    same row, and a short heading left after the paragraph's last sentence goes to the row's next cell. (2) A cell that
    begins with the end of a sentence from the cell before it (a lower-case start) loses those words when the cell
    before already ends with them, and otherwise gives them back to that cell."""
    touched: set[str] = set()
    recent: list[dict] = []
    for n in list(t.nodes):
        if n["kind"] != "cell":
            continue
        txt = n["text"]
        if recent and txt[:1].islower():
            # (2a) words that one of the last three cells already ends with: a copy, taken out
            cut = next((k for k in range(len(txt), 11, -1) if (k == len(txt) or txt[k] == " ") and any(
                c["text"].rstrip(" .").endswith(txt[:k].strip().rstrip(" .")) for c in recent[-3:])), None)
            m = SENTENCE_END.search(txt)
            prev = recent[-1]
            first_in_row = next((c for c in t.nodes if c["kind"] == "cell" and c.get("of") == prev.get("of")), None) is prev
            if cut and not txt[cut:].strip():   # the whole cell is a copy of the end of a recent cell
                t.nodes.remove(n)
                del t.by_id[n["id"]]
                t.removed_cells.append({"id": n["id"], "text": txt, "why": "a copy of the end of a cell before it"})
                touched.add(n["of"])
                continue
            if cut:
                n["text"] = txt[cut:].strip()
                n.setdefault("boundary_fix", []).append("began with words a cell before it already ends with")
                touched.add(n["of"])
            # (2b) the end of a sentence the cell before (same row, left open) began: given back to it
            elif (m and prev.get("of") == n.get("of") and not first_in_row and not prev["text"].rstrip().endswith((".", ":", "?", "!"))
                  and len(txt[:m.end()].split()) <= 25 and txt[m.end():].strip()):
                prev["text"] = (prev["text"] + " " + txt[:m.end()].strip()).strip()
                n["text"] = txt[m.end():].strip()
                n.setdefault("boundary_fix", []).append("began with the end of the sentence in the cell before")
                touched.add(n["of"])
            txt = n["text"]
        at = _prose_start(txt)
        if at:
            codes_part, para = txt[:at].strip(), txt[at:].strip()
            n["text"] = codes_part
            n.setdefault("boundary_fix", []).append("a paragraph after the codes made a cell of its own")
            new = _insert_after(t, n, {"id": n["id"] + "p", "kind": "cell", "text": para, "headings": n["headings"],
                                       "of": n["of"], "attached_kind": n.get("attached_kind"), "codes": [],
                                       "boundary_fix": ["split from " + n["id"]], "split_from": n["id"]})
            ends = list(SENTENCE_END.finditer(para))
            nxt = next((x for x in t.nodes[t.nodes.index(new) + 1:] if x["kind"] == "cell"), None)
            if ends and nxt is not None and nxt.get("of") == n["of"]:
                tail = para[ends[-1].end():].strip()
                if tail and len(tail.split()) <= 6 and not any(w.lower() in PROSE_WORDS for w in tail.split()[:1]):
                    new["text"] = para[:ends[-1].end()].strip()
                    nxt["text"] = (tail + " " + nxt["text"]).strip()
            touched.add(n["of"])
            recent += [n, new]
            continue
        recent.append(n)
    for rid in touched:
        if rid in t.by_id:
            _sync_row(t, t.by_id[rid])


def place_cells(t: Tree) -> None:
    """Give every cell node its page and quote in the saved PDF, searching forward from the node before it; a cell
    that runs on to the next page gets a quote_continued. Other nodes keep the page the segmenter gave them."""
    ps = [normalise(p) for p in pages(t.file)]
    cur = 0
    for n in t.nodes:
        if n["kind"] != "cell":
            if n.get("page"):
                cur = max(0, n["page"] - 1)
            continue
        txt = n["text"]
        hit = None
        last = min(cur + 2, len(ps)) if n.get("split_from") else len(ps)   # a split cell is next to its parent
        for pg in range(cur, last):
            at = _anchor(ps[pg], txt)
            if at:
                hit = (pg, at, None)
                break
            w = txt.split()
            if len(w) >= 8:
                a = _anchor(ps[pg], " ".join(w[:6]))
                if a and pg + 1 < len(ps):
                    b = _anchor(ps[pg + 1], " ".join(w[-6:]))
                    if b and (len(ps[pg]) - a[0]) + b[1] < len(txt) * 1.6 + 400:
                        hit = (pg, (a[0], len(ps[pg])), {"page": pg + 2, "quote": ps[pg + 1][:b[1]].strip()})
                        break
        if hit:
            pg, (i, j), cont = hit
            n["page"], n["quote"] = pg + 1, ps[pg][i:j].strip()
            if cont:
                n["quote_continued"] = cont
            cur = pg
        else:   # the cell's words interleave with other columns in the page text: it keeps its row's page
            n["page"] = (t.by_id.get(n.get("of")) or {}).get("page")
            n["page_basis"] = "row"
            t.unplaced.append(n["id"])


# --- references --------------------------------------------------------------------------------------------------------

REF_PATTERNS = [
    ("cfr", re.compile(r"\b42\s*CFR\s*(?:§+\s*)?(\d{3}\.\d+)((?:\([a-zA-Z0-9]{1,4}\))*)", re.I)),
    ("cfr", re.compile(r"§+\s?(\d{3}\.\d+)((?:\([a-zA-Z0-9]{1,4}\))*)")),
    ("para", re.compile(r"\bpara-?\s?graphs?\s+((?:\([a-zA-Z0-9]{1,4}\))+)(?:\s+(?:of|in)\s+this\s+section)?", re.I)),
    ("doc", re.compile(r"\b(?:LCD|Article|article)\s?([AL]\d{5})\b")),
    ("section", re.compile(r"\bsee (?:the )?(?:section )?[\"“']?([A-Z][A-Za-z/,\- ]{3,60}?)[\"”']? section\b")),
    ("ncd", re.compile(r"\bNCD\s?\d{2,3}\.\d+|\bPub(?:\.|lication)\s?100-\d+|Internet-Only Manual", re.I)),
]


def _source_for_section(sec: str) -> str | None:
    for sid, m in MANIFEST.items():
        if re.search(rf"\bCFR {re.escape(sec)}\b", m["title"]):
            return sid
    return None


def _source_for_doc(did: str) -> str | None:
    k = did.lower()
    for sid in MANIFEST:
        if sid.endswith(k):
            return sid
    return None


def _para_node(t: Tree, tgt: str) -> str | None:
    """A paragraph reference's node: the paragraph itself, or the first node it opens ("(b)(2)" opens p(b)(2)(i))."""
    if tgt in t.by_id:
        return tgt
    return next((n["id"] for n in t.nodes if n["id"].startswith(tgt + "(")), None)


def resolve_refs(t: Tree) -> None:
    sec = re.search(r"(\d{3}\.\d+)", t.title)
    own_sec = sec.group(1) if sec else None
    headings = {n["text"].lower().rstrip(":"): n["id"] for n in t.nodes if n["kind"] == "heading"}
    for n in t.nodes:
        if n["kind"] not in LEAF_KINDS:
            continue
        for kind, rx in REF_PATTERNS:
            for m in rx.finditer(n["text"]):
                ref = {"kind": kind, "text": m.group(0)}
                if kind == "cfr":
                    s, paras = m.group(1), m.group(2)
                    if s == own_sec and paras:
                        ref.update(resolved_to=_para_node(t, "p" + paras))
                    else:
                        other = _source_for_section(s)
                        ref.update(resolved_to_document=other) if other else None
                elif kind == "para":
                    ref.update(resolved_to=_para_node(t, "p" + m.group(1)))
                elif kind == "doc":
                    other = _source_for_doc(m.group(1))
                    if other == t.sid:
                        continue
                    if other:
                        ref["resolved_to_document"] = other
                elif kind == "section":
                    h = headings.get(m.group(1).lower().strip())
                    if h:
                        ref["resolved_to"] = h
                ref["resolved"] = bool(ref.get("resolved_to") or ref.get("resolved_to_document"))
                n["refs"].append(ref)


# --- entry point ---------------------------------------------------------------------------------------------------------

def kind_of(sid: str) -> str:
    st = (MANIFEST[sid].get("structured") or {}).get("format")
    if st == "ecfr_xml":
        return "cfr"
    if st == "mcd_csv_rows":
        return "mcd"
    return "pdf"


@lru_cache(maxsize=None)
def _build(sid: str, parser: str) -> Tree:
    k = kind_of(sid)
    t = build_cfr(sid) if k == "cfr" else build_mcd(sid) if k == "mcd" else build_pdf(sid, parser)
    resolve_refs(t)
    return t


def build(sid: str, parser: str = "pdftext") -> Tree:
    return _build(sid, parser)


def render(t: Tree, highlight: set[str] | None = None, leaves_only_marks: bool = False) -> str:
    """The tree as the model sees it: one line per node, "[id] kind p.N | text", indented under headings; footnotes
    and references after the node; a table row's cells on their own lines under the row. Code lists show their summary and the count of codes; a short diagnosis list also shows its rows by row id."""
    out = [f"Document {t.sid}: {t.title}", f"Read from: {t.source}", ""]
    for n in t.nodes:
        if n["kind"] == "list":
            lead = n.get("lead_in")
            out.append(f"  [{n['id']}] list of {len(n['items'])} items" + (f", lead-in {lead}" if lead else ""))
            continue
        mark = ">>" if highlight and n["id"] in highlight else "  "
        pg = f" p.{n['page']}" if n.get("page") else ""
        if n["kind"] == "heading":
            out.append(f"{mark}[{n['id']}] HEADING{pg} | {n['text']}")
            continue
        if n["kind"] == "cell":   # a cell of the row above: shown so its words can be pointed at; not marked
            out.append(f"{mark}    [{n['id']}] cell of {n.get('of')}{pg} | {n['text']}")
            continue
        extra = ""
        if n.get("footnotes"):
            extra += f" (footnotes: {', '.join(n['footnotes'])})"
        if n.get("refs"):
            extra += " (refs: " + "; ".join(f"{r['text']} -> {r.get('resolved_to') or r.get('resolved_to_document') or 'unresolved'}"
                                             for r in n["refs"]) + ")"
        if n["kind"] == "code_list":
            extra += f" (code list of {n['rows']} rows, held in code; in-scope codes: {', '.join(n['in_scope_codes']) or 'none'})"
        out.append(f"{mark}[{n['id']}] {n['kind']}{pg} | {n['text']}{extra}")
        cl = t.code_lists.get(n["id"]) if n["kind"] == "code_list" else None
        if cl and cl["system"] == "ICD10CM" and len(cl["rows"]) <= SHOW_ROWS:
            # a short diagnosis list is shown row by row, so a test can point at its rows by row id
            for r in cl["rows"]:
                out.append(f"      row {r['row_id']}: {r['code']} {r['description']}")
    return "\n".join(out)


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("source")
    ap.add_argument("--show", type=int, default=40)
    ap.add_argument("--parser", default="pdftext")
    a = ap.parse_args(argv)
    t = build(a.source, a.parser)
    lv = t.leaves()
    print(f"{t.sid}: {len(t.nodes)} nodes, {len(lv)} leaves, {len(t.code_lists)} code lists "
          f"({sum(len(c['rows']) for c in t.code_lists.values())} rows), unplaced {len(t.unplaced)}")
    print("\n".join(render(t).splitlines()[:a.show]))
    if t.unplaced:
        print("unplaced:", ", ".join(t.unplaced[:20]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))


# --- the logic of a list, from its own lead-in and item endings (code) ------------------------------------------------

LEAD_LOGIC = [(r"\bat least (?:two|2|three|3)\b", "at_least"),
              (r"\b(?:any|either|at least one|one or more)(?: one)? of (?:the following|these|this list)\b|\bone of the following\b"
               r"|\beither\b[^.]*:\s*$", "any"),
              (r"\b(?:all|each|both)(?: of)?\b(?: the following)?|\bthe following\b.*\bmust\b.*\bmet\b", "all"),
              (r"\bor\s*:?\s*$", "any"), (r"\band\s*:?\s*$", "all")]


def lead_in_logic(text: str) -> str | None:
    """"any", "all" or "at_least" from a lead-in's own words; None when it names none. "any ESA" names no logic."""
    t = normalise(text or "").lower()
    for rx, v in LEAD_LOGIC:
        if v == "all" and rx.startswith(r"\b(?:all"):
            if re.search(r"\b(?:all|each|both) of\b|\ball the following\b|\beach of the following\b", t):
                return v
            continue
        if re.search(rx, t):
            return v
    return None


def list_logic(t: "Tree", lid: str) -> tuple[str | None, str]:
    """The logic of a list and the words it comes from: the lead-in's words first, then the items' endings
    ("...; or" on every item but the last)."""
    L = t.by_id.get(lid) or {}
    lead = t.by_id.get(L.get("lead_in") or "", {}).get("text", "")
    v = lead_in_logic(lead) if lead else None
    if v:
        return v, lead
    items = [t.by_id[i]["text"] for i in L.get("items") or [] if i in t.by_id]
    if len(items) > 1:
        ends = [re.search(r"\b(or|and)\s*[;,.]?\s*$", normalise(x), re.I) for x in items[:-1]]
        if all(e and e.group(1).lower() == "or" for e in ends):
            return "any", "items end with \"or\""
        if all(e and e.group(1).lower() == "and" for e in ends):
            return "all", "items end with \"and\""
    return None, lead
