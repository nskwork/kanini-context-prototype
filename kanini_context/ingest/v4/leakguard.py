"""The leak guard for v4: leak.py's fingerprints of the protected approved files, unchanged. A fingerprint that is,
word for word, the text of the document's own tree (a cell or a code list's description, which the printed page may
not hold in one run) is the document's words, not the approved file's; every other hit stops the call. Rule keys and
the reviewed hash are never in a document, so they always stop it."""
from __future__ import annotations

from kanini_context.curation.pdftext import normalise
from kanini_context.ingest import leak

_OWN: dict = {}


def _own_text(sids: frozenset) -> str:
    from kanini_context.ingest.v4 import tree
    out = []
    for sid in sids:
        try:
            t = tree.build(sid)
        except Exception:
            continue
        out += [normalise(n["text"]).lower() for n in t.nodes]
        out += [normalise(r["description"]).lower() for c in t.code_lists.values() for r in c["rows"]]
    return "\n".join(out)


def rule_prints(rule: dict) -> frozenset:
    """The fingerprints of one approved rule's own text (its key and every string of 24 characters or more), the
    same way leak.py makes them for a whole file."""
    strs: list = []
    leak._strings(rule, strs)
    out = {normalise(s) for s in strs if len(normalise(s)) >= 24}
    out.add(rule["rule_key"])
    return frozenset(out)


def check(text: str, sids: list[str], what: str = "prompt", allow: frozenset = frozenset()) -> None:
    """allow: fingerprints that may appear (calibration only: the one development rule under check). Every other
    fingerprint of every protected file still stops the call."""
    prot = frozenset(leak.protected_sources(sids))
    t = normalise(text)
    hits = [f for f in leak.fingerprints(prot) if f in t and f not in allow]
    if not hits:
        return
    if prot not in _OWN:
        _OWN[prot] = _own_text(frozenset(sids))
    real = [f for f in hits if f.lower() not in _OWN[prot] and f not in allow]
    if real:
        raise leak.LeakError(f"{what} for {', '.join(sids)} contains text of a protected approved file: {real[0][:80]!r}")
