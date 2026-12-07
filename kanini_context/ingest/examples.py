"""The example bank (C2): 2 or 3 single rules per rule kind, in the intermediate format, taken from approved files.
Each example records its source. When a source is extracted, examples from that source and from its sibling are
never chosen (rule 3); a kind with no other source has no example, and the model works from the format alone.

    python -m kanini_context.ingest.examples --build     # writes kanini_context/ingest/examples/<rule_kind>/*.json
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from kanini_context.ingest.compiler import decompile_rule
from kanini_context.ingest.leak import RULES, protected_sources

BANK = Path(__file__).resolve().parent / "examples"
PER_KIND = 3


def build() -> list[Path]:
    """One example per approved rule, at most PER_KIND per kind, each from a different source where possible."""
    written = []
    by_kind: dict[str, list] = {}
    for p in sorted(RULES.glob("*.json")):
        d = json.loads(p.read_text(encoding="utf-8"))
        for e in d.get("programs", [d]):
            for r in e.get("rules", []):
                by_kind.setdefault(r["rule_kind"], []).append((e["source_id"], r))
    for kind, items in by_kind.items():
        folder = BANK / kind
        folder.mkdir(parents=True, exist_ok=True)
        for old in folder.glob("*.json"):
            old.unlink()
        for sid, r in items[:max(PER_KIND, len({s for s, _ in items}))]:
            ex = {"source_id": sid, "rule_kind": kind, "example": decompile_rule(r)}
            f = folder / f"{sid}.json" if not (folder / f"{sid}.json").exists() else folder / f"{sid}-{len(written)}.json"
            f.write_text(json.dumps(ex, indent=1), encoding="utf-8")
            written.append(f)
    return written


def choose(kind: str, sids: list[str], n: int = 2) -> list[dict]:
    """Examples of one rule kind for extracting these sources: never from them or their siblings."""
    banned = protected_sources(sids)
    out = []
    for f in sorted((BANK / kind).glob("*.json")) if (BANK / kind).exists() else []:
        ex = json.loads(f.read_text(encoding="utf-8"))
        if ex["source_id"] in banned:
            continue
        out.append(ex)
        if len(out) >= n:
            break
    return out


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--build", action="store_true")
    a = ap.parse_args(argv)
    if a.build:
        for f in build():
            print(f)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
