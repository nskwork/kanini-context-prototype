"""The v5 example library: approved rules indexed by document type, rule kind and the fields they cover.

    python -m kanini_context.ingest.v5.examples            # build kanini_context/ingest/v5/example_library.json
    python -m kanini_context.ingest.v5.examples --report   # print what the library covers and what it does not

Only the approved files named in LIBRARY_FILES are read. The rules folder is never listed, so an approved file of a
held-out document (written later, by the project owner) cannot enter the library by being saved next to the others.
Drafting calls choose examples from this file; the leak guard also refuses an example from the source being drafted
or from a held-out source (split.json).
"""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RULES = ROOT / "rules"
OUT = Path(__file__).resolve().parent / "example_library.json"

# The development approved files (nine targets) and the other approved file the release loads (CareSource).
LIBRARY_FILES = [
    "mcd-lcd-l39237.json", "mcd-article-a58982.json", "mcd-lcd-l34356.json", "mcd-article-a56462.json",
    "ecfr-42-422-568.json", "cfr-42-422-572.json", "uhc-ma-pa-list.json", "uhc-ma-partb-step-therapy.json",
    "cms-pa-programs.json", "caresource-oh-iv-iron.json",
]

DOC_TYPE = {   # by source id prefix
    "mcd-lcd-": "LCD", "mcd-article-": "billing article", "ecfr-": "CFR section", "cfr-": "CFR section",
    "uhc-": "payer PDF", "caresource-": "payer PDF", "cms-": "CMS program page",
}

# words that, when absent from a rule's quote, show its condition came from elsewhere (a section heading, a title)
CONDITION_WORDS = {
    "dialysis_status": ["dialysis", "esrd", "end stage", "end-stage"],
    "encounter_type": ["emergen", "urgent"],
    "urgency": ["expedit", "urgent"],
    "request_type": ["initial", "continu", "renewal", "reauthori"],
}


def doc_type(source_id: str) -> str:
    return next((t for p, t in DOC_TYPE.items() if source_id.startswith(p)), "other")


def _entries(d: dict) -> list[dict]:
    return d["programs"] if "programs" in d else [d]


def covers(rule: dict) -> dict:
    """The fields an approved rule shows an example of."""
    reqs = rule.get("requirements") or []
    quote = (rule.get("quote") or "").lower()
    conds = rule.get("conditions") or []
    groups = Counter(q.get("group") for q in reqs)
    heading = [c["fact"] for c in conds
               if c.get("fact") in CONDITION_WORDS and not any(w in quote for w in CONDITION_WORDS[c["fact"]])]
    return {
        "conditions": sorted({c.get("fact") for c in conds}),
        "condition_from_heading": sorted(set(heading)),
        "element_systems": sorted({(q.get("element") or "").split("|")[0] for q in reqs}),
        "comparators": sorted({(q.get("test") or {}).get("op") for q in reqs} - {None}),
        "limit_by_other_fact": any(isinstance((q.get("test") or {}).get("value"), dict) for q in reqs),
        "units": sorted({(q.get("test") or {}).get("unit") for q in reqs} - {None}),
        "lookback": any(q.get("lookback") for q in reqs),
        "phases": sorted({q.get("when", "both") for q in reqs}),
        "same_element_in_two_phases": any(n > 1 for n in Counter(q.get("element") for q in reqs).values()),
        "groups": len(groups),
        "alternatives_group": any(q.get("logic") == "any" for q in reqs),
        "rule_any": (rule.get("payload") or {}).get("logic") == "any",
        "payload_fields": sorted(k for k, v in (rule.get("payload") or {}).items() if v not in (None, [], "")),
        "notes_not_modelled": bool((rule.get("payload") or {}).get("not_modelled")),
        "route": bool((rule.get("payload") or {}).get("submit_via")),
        "page": (rule.get("locator") or {}).get("page"),
    }


def build() -> dict:
    lib = []
    for name in LIBRARY_FILES:
        d = json.loads((RULES / name).read_text(encoding="utf-8"))
        for e in _entries(d):
            sid = e.get("source_id") or d.get("source_id") or name[:-5]
            for r in e.get("rules", []):
                lib.append({"rule_key": r["rule_key"], "file": name, "source_id": sid, "doc_type": doc_type(sid),
                            "rule_kind": r["rule_kind"], "covers": covers(r)})
            if "programs" in d:   # a program entry is an example of the file-level fields
                lib.append({"rule_key": None, "entry": e["authority"]["key"], "file": name, "source_id": sid,
                            "doc_type": doc_type(sid), "rule_kind": "program entry",
                            "covers": {"program_fields": sorted(k for k in ("authority", "edition", "bindings", "codes", "endpoints") if e.get(k))}})
    return {"about": __doc__.splitlines()[0], "files": LIBRARY_FILES, "examples": lib}


KINDS_ALL = ["coverage_criteria", "documentation_requirement", "approval_required", "exemption", "decision_timeframe"]
TYPES_ALL = ["LCD", "billing article", "CFR section", "payer PDF", "CMS program page"]


def report(lib: dict) -> str:
    ex = [x for x in lib["examples"] if x["rule_key"]]
    lines = [f"{len(ex)} approved rules and {len(lib['examples']) - len(ex)} program entries from {len(lib['files'])} files", "",
             "Rules by document type and kind:"]
    for t in TYPES_ALL:
        c = Counter(x["rule_kind"] for x in ex if x["doc_type"] == t)
        lines.append(f"  {t}: " + (", ".join(f"{k} {c[k]}" for k in KINDS_ALL if c[k]) or "none"))
    lines += ["", "Field examples (number of rules showing each):"]
    feat = Counter()
    for x in ex:
        c = x["covers"]
        for k in ("lookback", "limit_by_other_fact", "same_element_in_two_phases", "alternatives_group", "rule_any",
                  "notes_not_modelled", "route"):
            feat[k] += bool(c[k])
        feat["more than one group"] += c["groups"] > 1
        feat["condition from a heading"] += bool(c["condition_from_heading"])
        for p in c["phases"]:
            feat[f"phase {p}"] += 1
        for o in c["comparators"]:
            feat[f"comparator {o}"] += 1
        for s in c["element_systems"]:
            feat[f"element {s}"] += 1
        for f in c["conditions"]:
            feat[f"condition on {f}"] += 1
    lines += [f"  {k}: {v}" for k, v in sorted(feat.items())]
    lines += ["", "Gaps (document type and kind with no example):"]
    for t in TYPES_ALL:
        for k in KINDS_ALL:
            if not any(x["doc_type"] == t and x["rule_kind"] == k for x in ex):
                lines.append(f"  {t} / {k}")
    lines += ["", "Rules with a condition from a heading: " +
              ", ".join(f"{x['rule_key'].split('/')[-1]} ({', '.join(x['covers']['condition_from_heading'])})"
                        for x in ex if x["covers"]["condition_from_heading"])]
    return "\n".join(lines)


# --- choosing examples for a drafting call ------------------------------------------------------------------------

# The project owner's pairs (an LCD and its billing article): never an example for each other (14 December 2026).
PAIRS = [{"mcd-lcd-l39237", "mcd-article-a58982"}, {"mcd-lcd-l34356", "mcd-article-a56462"},
         {"mcd-lcd-l40334", "mcd-article-a60381"}]
# Words of the held-out identifiers. Their approved files are never in LIBRARY_FILES; this list makes the guard refuse
# them by name too, whatever source id they are saved under. The v5 held-out set (15 December 2026): L40334, CHPW
# PM136, Excellus 116. The earlier candidates' words stay, which only makes the guard stricter.
HELD_OUT_WORDS = ["l40334", "chpw", "pm136", "excellus", "a60381", "422-570", "422.570", "connecticare", "amerihealth"]


class ExampleRefused(RuntimeError):
    """An example the leak guard does not allow (the same document, its pair or guarded sibling, or a held-out one)."""


def _held_out() -> set[str]:
    sp = json.loads((ROOT / "eval" / "split.json").read_text(encoding="utf-8"))
    return set(sp.get("held_out") or [])


def refused_sources(target: str) -> set[str]:
    """Sources no example may come from while `target` is drafted: itself, its pair, the sibling the v2 leak guard
    protects, and every held-out source."""
    from kanini_context.ingest import leak
    out = set(leak.protected_sources([target])) | _held_out()
    for p in PAIRS:
        if target in p:
            out |= p
    return out


def check_allowed(example: dict, target: str) -> None:
    sid = example["source_id"]
    if sid in refused_sources(target):
        raise ExampleRefused(f"an example from {sid} may not be shown while {target} is drafted")
    if example["file"] not in LIBRARY_FILES:
        raise ExampleRefused(f"{example['file']} is not a library file")
    if any(w in (sid + " " + example["file"]).lower() for w in HELD_OUT_WORDS):
        raise ExampleRefused(f"{sid} is a held-out candidate")


_RULES: dict = {}


def approved_rule(x: dict) -> dict:
    if x["file"] not in _RULES:
        d = json.loads((RULES / x["file"]).read_text(encoding="utf-8"))
        _RULES[x["file"]] = {r["rule_key"]: r for e in _entries(d) for r in e.get("rules", [])}
    return _RULES[x["file"]][x["rule_key"]]


_LIB: dict = {}


def library() -> dict:
    if "lib" not in _LIB:
        _LIB["lib"] = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else build()
    return _LIB["lib"]


def in_play(t, g: dict) -> dict:
    """What the group's passages hold: lists, heading words naming a patient group, phase words, routes."""
    text = " ".join(t.by_id[n]["text"] for n in g["nodes"] if n in t.by_id).lower()
    heads = " ".join(h for n in g["nodes"] if n in t.by_id for h in t.by_id[n].get("headings") or []).lower()
    return {"list": any(t.by_id.get(n, {}).get("list") or t.by_id.get(n, {}).get("kind") == "list" for n in g["nodes"]),
            "heading_condition": any(w in heads and w not in text for ws in CONDITION_WORDS.values() for w in ws),
            "phase_words": bool(re.search(r"initial|continu|renew|reauthori|prior to (?:the )?(?:administration|start)", text)),
            "route": bool(re.search(r"portal|tool|fax|phone|submit", text)),
            "row": any(t.by_id.get(n, {}).get("kind") == "row" for n in g["nodes"])}


def pick(t, g: dict, target: str, k: int = 3) -> list[dict]:
    """Two or three approved rules for one drafting call, by rule kind, document type and the fields in play. For a
    criteria or record group, one of them is a rule whose condition comes from a section heading when the library has
    an allowed one."""
    refused = refused_sources(target)
    kind, dtype, feat = g.get("kind"), doc_type(target), in_play(t, g)
    cands = [x for x in library()["examples"] if x["rule_key"] and x["source_id"] not in refused
             and not any(w in x["source_id"].lower() for w in HELD_OUT_WORDS)]

    def score(x):
        c = x["covers"]
        s = 4 * (x["rule_kind"] == kind) + 2 * (x["doc_type"] == dtype)
        s += feat["list"] * (c["groups"] > 1) + feat["phase_words"] * (len(c["phases"]) > 1 or c["same_element_in_two_phases"])
        s += feat["route"] * c["route"] + feat["heading_condition"] * 2 * bool(c["condition_from_heading"])
        return (s, x["rule_key"])

    ranked = sorted(cands, key=score, reverse=True)
    out: list[dict] = []
    if kind in ("coverage_criteria", "documentation_requirement"):
        h = next((x for x in ranked if x["covers"]["condition_from_heading"]), None)
        if h:
            out.append(h)
    for x in ranked:
        if len(out) >= k:
            break
        if x not in out and sum(1 for y in out if y["source_id"] == x["source_id"]) < 2:
            out.append(x)
    out = [x for x in out if score(x)[0] > 0][:k]
    for x in out:
        check_allowed(x, target)
    return out


def render(examples: list[dict], target: str) -> str:
    """The examples as the drafting call sees them: the passage, the approved reading and its fields."""
    from kanini_context.ingest.v4 import breaker
    if not examples:
        return ""
    lines = ["## Worked examples (approved rules of other documents; how the approver read a passage)",
             "Your answer still uses the span format above. Read the examples for how fields are decided, never copy "
             "their words."]
    for i, x in enumerate(examples, 1):
        check_allowed(x, target)
        r = approved_rule(x)
        reqs = [{k: v for k, v in {"group": q.get("group"), "logic": q.get("logic"), "element": q.get("element"),
                                   **(q.get("test") or {}), "lookback": q.get("lookback"), "when": q.get("when", "both")}.items()
                 if v is not None} for q in r.get("requirements") or []]
        pl = r.get("payload") or {}
        fields = {"kind": r["rule_kind"], "conditions": r.get("conditions") or [], "requirements": reqs,
                  **{k: pl[k] for k in ("logic", "required", "submit_via", "amount", "unit", "speed") if pl.get(k)}}
        if pl.get("not_modelled"):
            fields["not_modelled"] = [n.get("what") for n in pl["not_modelled"] if isinstance(n, dict)]
        heading = (r.get("locator") or {}).get("section") or r.get("section")
        lines += [f"### Example {i}: {x['doc_type']}, {r['rule_kind']}"
                  + (f", section \"{heading}\"" if heading else "")
                  + (f" (condition {', '.join(x['covers']['condition_from_heading'])} from the section heading, not the passage)"
                     if x["covers"]["condition_from_heading"] else ""),
                  f"Passage: \"{(r.get('quote') or '')[:700]}\"",
                  f"Approved reading: {breaker.sentence(r)}",
                  "Approved fields: " + json.dumps(fields, ensure_ascii=False)]
    return "\n".join(lines)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--report", action="store_true")
    a = ap.parse_args(argv)
    lib = build()
    OUT.write_text(json.dumps(lib, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT.parent)}: {len(lib['examples'])} entries")
    if a.report:
        print(report(lib))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
