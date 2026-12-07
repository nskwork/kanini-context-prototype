"""Read-only tools for the ingestion agent (C3), offered to the model through function calling.

    get_page(n)                        a page of the current document (with table footnotes attached)
    search_document(text)              the pages of the current document that contain the text, with a snippet
    get_section(ref)                   a reference inside the document: "paragraph (b)", "(a)(2)", or a heading
    get_related_document(id, query)    text from a related document in the manifest ("related", from the
                                       document's own related-documents section), e.g. an LCD's billing article
    lookup_code(code)                  what the registry, the scope list and the saved code lists say about a code
    run_checks(rule)                   the automated checks on one drafted rule (intermediate format)

Every tool reads the saved copies in kanini_context/sources/ (and the registry and scope list) only: no network, and
nothing under kanini_context/rules/. A reference a tool cannot resolve (a section that is not in the document, a
document that is not in the manifest) is recorded as unresolved, for the approver; nothing is ever fetched.
Every tool result passes the gold-leakage guard (leak.py) before it reaches the model.
"""
from __future__ import annotations

import json
import re
import tempfile
from pathlib import Path

from kanini_context.curation import checks
from kanini_context.curation.checks import ELEMENTS, MANIFEST, REGISTRY
from kanini_context.curation.pdftext import RAW, normalise, page_with_footnotes, pages
from kanini_context.ingest import compiler, leak
from kanini_context.ingest import scope as scope_list
from kanini_context.ingest import schema

MAX_TOOL_CALLS = 8
RESULT_CHARS = 6000

SPECS = [
    {"type": "function", "function": {"name": "get_page", "description": "Text of one page of the current document.",
                                      "parameters": {"type": "object", "properties": {"n": {"type": "integer"}}, "required": ["n"]}}},
    {"type": "function", "function": {"name": "search_document", "description": "Pages of the current document that contain the text, with a snippet.",
                                      "parameters": {"type": "object", "properties": {"text": {"type": "string"}}, "required": ["text"]}}},
    {"type": "function", "function": {"name": "get_section", "description": "Resolve a reference inside the current document, such as 'paragraph (b)', '(a)(2)' or a section heading. Returns its text and page.",
                                      "parameters": {"type": "object", "properties": {"ref": {"type": "string"}}, "required": ["ref"]}}},
    {"type": "function", "function": {"name": "get_related_document", "description": "Text from a related document listed in the manifest (for example the billing and coding article paired with an LCD), around the query.",
                                      "parameters": {"type": "object", "properties": {"id": {"type": "string"}, "query": {"type": "string"}}, "required": ["id", "query"]}}},
    {"type": "function", "function": {"name": "lookup_code", "description": "What the registry, the scope list and the saved code lists say about a code (HCPCS, ICD-10-CM or LOINC).",
                                      "parameters": {"type": "object", "properties": {"code": {"type": "string"}}, "required": ["code"]}}},
    {"type": "function", "function": {"name": "run_checks", "description": "Run the automated checks on one drafted rule in the intermediate format, before you submit it.",
                                      "parameters": {"type": "object", "properties": {"rule": {"type": "object"}}, "required": ["rule"]}}},
]


class Tools:
    """The tools for one document. calls: every call and its result (for the draft's review block);
    unresolved: references the tools could not resolve."""

    def __init__(self, sid: str, entry: dict | None = None, protected: list[str] | None = None):
        self.sid, self.entry = sid, entry or {"source_id": sid, "authority": {}, "edition": {}, "bindings": []}
        self.file = MANIFEST[sid]["file"]
        self.protected = protected or [sid]
        self.calls: list[dict] = []
        self.unresolved: list[dict] = []

    # --- the tools --------------------------------------------------------------------------------------------
    def get_page(self, n: int) -> dict:
        ps = pages(self.file)
        if not 1 <= int(n) <= len(ps):
            return {"error": f"the document has pages 1 to {len(ps)}"}
        return {"page": int(n), "text": page_with_footnotes(self.file, int(n))}

    def search_document(self, text: str) -> dict:
        q = normalise(text).lower()
        hits = []
        for i, t in enumerate(pages(self.file), 1):
            n = normalise(t)
            j = n.lower().find(q)
            if j >= 0:
                hits.append({"page": i, "snippet": n[max(0, j - 200): j + len(q) + 300]})
        return {"hits": hits[:8], "pages": [h["page"] for h in hits]}

    def get_section(self, ref: str) -> dict:
        full = [(i, normalise(t)) for i, t in enumerate(pages(self.file), 1)]
        text = " ".join(t for _, t in full)
        starts = []
        pos = 0
        for i, t in full:
            starts.append((pos, i))
            pos += len(t) + 1
        page_at = lambda k: max(p for s, p in starts if s <= k)  # noqa: E731
        marks = re.findall(r"\(([a-z]{1,3}|\d{1,2}|[A-Z])\)", ref or "")
        if marks:
            # paragraph markers in order: "(b)" then "(2)" inside it; each found where a paragraph starts
            at, end = 0, len(text)
            sec = re.search(r"\b\d+ CFR (\d+\.\d+)", MANIFEST[self.sid]["title"])
            if sec:   # a CFR section: start at its own heading, not in the section printed before it
                h = re.search(rf"§\s?{re.escape(sec.group(1))}\s+[A-Z]", text)
                at = h.start() if h else 0
            for mk in marks:
                m = re.compile(rf"(?:^|[.;:\-—]\s|\s)\({re.escape(mk)}\)\s+(?=[A-Z(])")
                x = m.search(text, at, end)
                if not x:
                    self.unresolved.append({"ref": ref, "reason": f"paragraph ({mk}) not found in {self.sid}"})
                    return {"error": f"paragraph ({mk}) of {ref!r} is not in this document", "unresolved": True}
                at = x.start()
                nxt = _next_marker(mk)
                y = re.compile(rf"(?:[.;]\s|\s)\({re.escape(nxt)}\)\s+(?=[A-Z(])").search(text, x.end(), end) if nxt else None
                end = y.start() if y else min(end, x.end() + 2500)
            return {"ref": ref, "page": page_at(at), "text": text[at:min(end, at + 2500)].strip()}
        # a heading: the first place the words appear, and what follows
        k = text.lower().find(normalise(ref).lower())
        if k < 0:
            self.unresolved.append({"ref": ref, "reason": f"heading not found in {self.sid}"})
            return {"error": f"{ref!r} is not in this document", "unresolved": True}
        return {"ref": ref, "page": page_at(k), "text": text[k:k + 2000]}

    def get_related_document(self, id: str, query: str) -> dict:   # noqa: A002 (the tool's argument name)
        rel = MANIFEST[self.sid].get("related") or []
        want = (id or "").strip()
        r = next((x for x in rel if want and (want == x.get("source_id") or want.upper() == str(x["id"]).upper()
                                               or want.upper() in str(x["id"]).upper())), None)
        if r is None:
            self.unresolved.append({"ref": f"{id}: {query}", "reason": "not listed as a related document of " + self.sid})
            return {"error": f"{id!r} is not a related document of this one", "related": [x["id"] for x in rel], "unresolved": True}
        if not r.get("source_id") or r["source_id"] not in MANIFEST or not (RAW / MANIFEST[r["source_id"]]["file"]).exists():
            self.unresolved.append({"ref": f"{r['id']}: {query}", "reason": "related document not saved in the manifest; not fetched"})
            return {"error": f"{r['id']} is not saved on this machine; it is recorded as unresolved", "unresolved": True}
        f = MANIFEST[r["source_id"]]["file"]
        words = [w for w in re.findall(r"[A-Za-z0-9.]{3,}", query or "")]
        scored = []
        for i, t in enumerate(pages(f), 1):
            n = normalise(t)
            s = sum(n.lower().count(w.lower()) for w in words)
            if s:
                scored.append((s, i, n))
        scored.sort(reverse=True)
        return {"document": r["source_id"], "found_in": f"{MANIFEST[self.sid]['file']} page {r['page']}",
                "pages": [{"page": i, "text": n[:1500]} for _, i, n in scored[:2]]}

    def lookup_code(self, code: str) -> dict:
        bare = (code or "").split("|", 1)[-1].strip().upper()
        out = {"code": bare}
        if bare in scope_list.CODES:
            c = scope_list.CONCEPTS[scope_list.CODES[bare]]
            out.update(in_scope=True, concept=c["key"], concept_label=c["label"], code_source=c["code_source"])
        else:
            out["in_scope"] = False
        els = [e for e in ELEMENTS if e.split("|")[1:2] == [bare] or e.endswith("|" + bare)]
        if els:
            out["data_elements"] = els
        lists = []
        for sid, m in MANIFEST.items():
            if sid.endswith("-codes") and (RAW / m["file"]).exists():
                on = any(re.search(rf"(?<![A-Z0-9]){re.escape(bare)}(?![0-9])", normalise(t)) for t in pages(m["file"]))
                lists.append({"code_list": sid, "listed": on})
        out["saved_code_lists"] = lists
        if bare in REGISTRY:
            out["registry"] = "named in the registry"
        return out

    def run_checks(self, rule: dict) -> dict:
        errs = schema.validate(rule, "rule")
        if errs:
            return {"pass": False, "failures": errs}
        r, _ = compiler.compile_rule(rule, self.entry, self.sid)
        return {"pass": not (f := rule_failures(self.entry, r)), "failures": f}

    # --- dispatch ---------------------------------------------------------------------------------------------
    def call(self, name: str, args: dict) -> str:
        fn = {"get_page": self.get_page, "search_document": self.search_document, "get_section": self.get_section,
              "get_related_document": self.get_related_document, "lookup_code": self.lookup_code,
              "run_checks": self.run_checks}.get(name)
        try:
            res = fn(**args) if fn else {"error": f"no tool {name}"}
        except TypeError as ex:
            res = {"error": f"bad arguments: {ex}"}
        text = _fit(res, RESULT_CHARS)
        leak.check(text, self.protected, what=f"tool result {name}")
        self.calls.append({"tool": name, "args": args, "result": text[:600]})
        return text


def _fit(res, limit: int) -> str:
    """The result as JSON of at most about `limit` characters: the longest text is shortened, so it stays valid JSON."""
    res = json.loads(json.dumps(res, ensure_ascii=False))
    for _ in range(20):
        s = json.dumps(res, ensure_ascii=False)
        if len(s) <= limit:
            return s
        best = None

        def walk(o, parent=None, key=None):
            nonlocal best
            if isinstance(o, str) and (best is None or len(o) > len(best[0])):
                best = (o, parent, key)
            elif isinstance(o, dict):
                for k, v in o.items():
                    walk(v, o, k)
            elif isinstance(o, list):
                for i, v in enumerate(o):
                    walk(v, o, i)
        walk(res)
        if best is None or best[1] is None:
            break
        o, parent, key = best
        parent[key] = o[:max(0, len(o) - (len(s) - limit) - 20)] + " [cut]"
    return json.dumps(res, ensure_ascii=False)


def _next_marker(mk: str) -> str | None:
    if mk.isdigit():
        return str(int(mk) + 1)
    if len(mk) == 1 and mk.isalpha():
        return chr(ord(mk) + 1)
    roman = ["i", "ii", "iii", "iv", "v", "vi", "vii", "viii", "ix", "x"]
    return roman[roman.index(mk) + 1] if mk in roman[:-1] else None


def rule_failures(entry: dict, rule: dict) -> list[str]:
    """The automated checks on one rule, inside a copy of its entry marked as a draft: the failures that name the
    rule (file-level findings such as completeness are left to the whole file)."""
    d = {k: v for k, v in entry.items() if k not in ("rules", "not_drafted", "codes", "codes_locator", "codes_quote")}
    d["rules"] = [rule]
    d["review"] = {"status": "draft"}
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / "one-rule.json"
        p.write_text(json.dumps(d), encoding="utf-8")
        try:
            rep = checks.check_file(p)
        except Exception as ex:
            return [f"{rule['rule_key']}: the checks could not read the rule ({type(ex).__name__}: {ex})"]
    key = rule["rule_key"]
    return [m for m in rep.errors if m.startswith(key)]
