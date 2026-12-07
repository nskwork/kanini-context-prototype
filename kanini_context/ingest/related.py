"""Related documents (C3): read from each saved document's own "Related Local Coverage Documents" section (MCD LCDs
and articles) or its "Downloads" list (CMS pages), with the page it came from, and resolved to manifest entries.
A related document that is not in the manifest is kept with source_id null: the agent's tools record it as an
unresolved reference and never fetch it.

    python -m kanini_context.ingest.related            # print what would be recorded
    python -m kanini_context.ingest.related --write    # record it as "related" on each manifest entry
"""
from __future__ import annotations

import argparse
import json
import re
import sys

from kanini_context.curation.checks import MANIFEST, ROOT
from kanini_context.curation.pdftext import RAW, normalise, pages

MANIFEST_FILE = ROOT / "sources" / "manifest.json"


def _words(s: str) -> set:
    return {w for w in re.findall(r"[a-z0-9]{3,}", s.lower()) if w not in {"pdf", "the", "and", "for", "cms", "list"}}


def _resolve_id(doc_id: str) -> str | None:
    """The manifest entry that IS this document (its title starts "LCD L39237" or names "Article A58982"), not one
    that only mentions it (an article "for L39237")."""
    hits = [sid for sid, m in MANIFEST.items() if re.search(rf"(?:^LCD|\bArticle) {doc_id}\b", m["title"])]
    return hits[0] if len(hits) == 1 else None


def _resolve_title(title: str, own: str) -> str | None:
    best, score = None, 0.0
    tw = _words(title)
    for sid, m in MANIFEST.items():
        if sid == own:
            continue
        mw = _words(m["title"])
        if any(num not in m["title"] for num in re.findall(r"\b\d{2,4}\b", title)):
            continue   # "FY 23" is not the fiscal year 2024 document
        s = len(tw & mw) / max(1, len(tw))
        if s > score:
            best, score = sid, s
    return best if score >= 0.6 else None


def related_of(sid: str) -> list[dict]:
    m = MANIFEST[sid]
    if not (RAW / m["file"]).exists():
        return []
    out = []
    for i, t in enumerate(pages(m["file"]), 1):
        n = normalise(t)
        j = n.find("Related Local Coverage Documents")
        if j >= 0:
            sec = n[j:j + 700]
            sec = sec.split("Public Versions", 1)[0]
            for x in re.finditer(r"\b([AL]\d{5}) - (.+?)(?= [AL]\d{5} - | Related National| https?://| Statutory|$)", sec):
                out.append({"id": x.group(1), "title": x.group(2).strip()[:120], "source_id": _resolve_id(x.group(1)),
                            "page": i, "found_in": "Related Local Coverage Documents"})
            for x in re.finditer(r"NCDs (\d{2,3}\.\d+) - (.+?)(?= Statutory| https?://|$)", sec):
                out.append({"id": f"NCD {x.group(1)}", "title": x.group(2).strip()[:120], "source_id": None, "page": i,
                            "found_in": "Related National Coverage Documents"})
        k = n.find("Return to Top Downloads ")
        if k >= 0:
            sec = n[k + len("Return to Top Downloads "):].split("Return to Top", 1)[0]
            for title in [s.strip() for s in sec.split("(PDF)") if s.strip()][:12]:
                rid = _resolve_title(title, sid)
                if rid:   # downloads not in the manifest are many (reports, guides): only resolved ones are recorded
                    out.append({"id": title[:80], "title": title[:120], "source_id": rid, "page": i, "found_in": "Downloads"})
    seen, uniq = set(), []
    for r in out:
        if r["id"] not in seen:
            seen.add(r["id"])
            uniq.append(r)
    return uniq


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args(argv)
    found = {sid: related_of(sid) for sid in MANIFEST}
    for sid, rel in found.items():
        for r in rel:
            print(f"{sid}: page {r['page']}: {r['id']} -> {r['source_id'] or 'not in the manifest (unresolved)'}")
    if a.write:
        data = json.loads(MANIFEST_FILE.read_text(encoding="utf-8"))
        for m in data:
            if found.get(m["source_id"]):
                m["related"] = found[m["source_id"]]
        MANIFEST_FILE.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"recorded in {MANIFEST_FILE}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
