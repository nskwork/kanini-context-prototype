"""No gold leakage (rule 3): the approved file of the source being extracted, and of its sibling (scope.json
"siblings": L39237 and L34356, A58982 and A56462), must never reach the model, in a prompt, an example or a tool
result.

This module is the only part of the ingestion agent that reads those approved files, and it reads them only to block
them: it builds fingerprints (the reviewed hash, the rule keys, and every text value of the file that does not occur
in any saved source document, the manifest or the registry, so a quote copied from the document is not a fingerprint)
and refuses any outgoing text that contains one.
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from kanini_context.curation.checks import MANIFEST, REGISTRY
from kanini_context.curation.pdftext import RAW, normalise, pages
from kanini_context.ingest.scope import SIBLINGS

ROOT = Path(__file__).resolve().parents[2]
RULES = ROOT / "kanini_context" / "rules"


class LeakError(RuntimeError):
    pass


def protected_sources(sids: list[str]) -> set[str]:
    """The sources whose approved files must not reach the model while these sources are extracted."""
    out = set(sids)
    for s in sids:
        out |= set(SIBLINGS.get(s, []))
    return out


def approved_files_for(sources: set[str]) -> list[Path]:
    out = []
    for p in sorted(RULES.glob("*.json")):
        d = json.loads(p.read_text(encoding="utf-8"))
        ids = {e.get("source_id") for e in d.get("programs", [d])} | {e.get("codes_source_id") for e in d.get("programs", [d])}
        if ids & sources:
            out.append(p)
    return out


@lru_cache(maxsize=1)
def _public_text() -> str:
    parts = [normalise(" ".join(pages(m["file"]))) for m in MANIFEST.values() if (RAW / m["file"]).exists()]
    parts.append(normalise(json.dumps(list(MANIFEST.values()))))
    parts.append(normalise(REGISTRY))
    return " ".join(parts).lower()


def _strings(obj, out: list):
    if isinstance(obj, str):
        out.append(obj)
    elif isinstance(obj, dict):
        for v in obj.values():
            _strings(v, out)
    elif isinstance(obj, list):
        for v in obj:
            _strings(v, out)


@lru_cache(maxsize=None)
def fingerprints(sources: frozenset) -> frozenset:
    fps = set()
    public = _public_text()
    for p in approved_files_for(set(sources)):
        d = json.loads(p.read_text(encoding="utf-8"))
        rv = d.get("review", {})
        if rv.get("reviewed_sha"):
            fps.add(rv["reviewed_sha"])
        for e in d.get("programs", [d]):
            for r in e.get("rules", []):
                fps.add(r["rule_key"])
        strs: list = []
        _strings({k: v for k, v in d.items() if k != "review"}, strs)
        for s in strs:
            n = normalise(s)
            if len(n) >= 24 and n.lower() not in public:
                fps.add(n)
    return frozenset(fps)


def check(text: str, sids: list[str], what: str = "prompt") -> None:
    """Raise LeakError if the text contains any fingerprint of the protected approved files."""
    t = normalise(text)
    hits = [f for f in fingerprints(frozenset(protected_sources(sids))) if f in t]
    if hits:
        raise LeakError(f"{what} for {', '.join(sids)} contains text of a protected approved file: {hits[0][:80]!r}")
