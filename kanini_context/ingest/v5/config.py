"""The v5 switches. Each Phase 2 change can be turned off on its own (run.py --off NAME), so each can be measured.

Order of the changes (approved 14 December 2026): repair loop (with completeness redrafts), one record per item for
lists and tables, worked examples with the field guides, one template per passage. Page images and split passes are
not built (the Phase 0 diagnosis gave them 2 and 0 wrong fields); their switches exist only so a run records that they
were off.
"""
from __future__ import annotations

SWITCHES = {
    "repair": False,       # off from 15 December 2026 (ablation: no effect, about 31 calls a run). Proven findings and code-check findings go back to the extractor; at most two rounds
    "completeness": True,  # a completeness flag naming a passage with signs of a rule triggers a targeted draft
    "flat_items": True,    # list items and table rows: one flat entry per item, in document order; code assembles
    "examples": True,      # two or three approved rules from the example library, plus the six field guides
    "template": True,      # only the template of the group's marked kind
}
NOT_BUILT = {"page_images": "2 wrong fields at 1 site in the Phase 0 diagnosis",
             "split_passes": "0 wrong fields: errors cluster by structure, not by field group"}

MAX_REPAIR_ROUNDS = 2
MAX_TARGETED_PER_DOC = 6    # targeted drafts from completeness flags, per document
MAX_EXAMPLES = 3


def make(off: list[str] | None = None) -> dict:
    off = list(off or [])
    bad = [x for x in off if x not in SWITCHES]
    if bad:
        raise ValueError(f"unknown switch: {', '.join(bad)} (known: {', '.join(SWITCHES)})")
    return {k: (v and k not in off) for k, v in SWITCHES.items()}
