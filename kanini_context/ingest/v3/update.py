"""Update a source's rules after it changes: carry over what did not change, draft what did, for a person to approve.

    python -m kanini_context.ingest.v3.update mcd-lcd-l39237                    # the saved copy of its open change flag
    python -m kanini_context.ingest.v3.update mcd-lcd-l39237 --file new.pdf     # a copy saved by hand (a blocked site)
    python -m kanini_context.ingest.v3.update mcd-lcd-l39237 --no-model         # carry-over only; list what changed
    python -m kanini_context.ingest.v3.update mcd-lcd-l39237 --accept --by "NANDHU S K"   # after review: take it in
    python -m kanini_context.ingest.v3.update --stats                           # how often an update needed no model

Where this sits. check_sources finds the change, records a change flag (answers resting on the source go to staff from
the date it applies) and saves the new copy in sources/raw/incoming/. This step drafts the rule file for the new copy.
A person reads the draft and its report, then --accept takes it in and approve.py records the approval, as for any
rule file. Nothing here approves a rule or loads one.

How a draft is made. First, code only: every approved rule's quote (and its continued quote) is looked for in the new
copy. Found on the same page: unchanged. Found on one other page: moved, and its page is updated. Not found: changed.
The edition is read again from the new copy's header (ingest/metadata.py, code only). When no rule changed, that is
the draft, and no model is called. When a rule changed, the v3 ingestion agent drafts the whole new copy (run.py: the
model labels and points at words, code writes each rule, the checks and cross-checks flag every doubt), and the
changed rules are taken from its draft; unchanged rules stay as approved. golden.compare then lists, field by field,
what differs from the approved file, and the meaning check runs synthetic patients through both.

What the approver gets, in kanini_context/ingest/drafts/update-<source>-<date>/: the draft rule file (status "draft",
no approver: load.py refuses it), report.md with each rule's status and every field that changed, and the check
results. --accept refuses a draft whose checks fail.
"""
from __future__ import annotations

import argparse
import contextlib
import copy
import datetime as dt
import hashlib
import json
import re
import shutil
import sys
from pathlib import Path

from kanini_context.curation import checks
from kanini_context.curation.checks import MANIFEST
from kanini_context.curation.pdftext import RAW, locate_text, normalise, pages
from kanini_context.eval import golden
from kanini_context.ingest import metadata

ROOT = Path(__file__).resolve().parents[3]
RULES = ROOT / "kanini_context" / "rules"
DRAFTS = ROOT / "kanini_context" / "ingest" / "drafts"
MANIFEST_PATH = ROOT / "kanini_context" / "sources" / "manifest.json"


# --- where things are ---------------------------------------------------------------------------------------------------

def rel(p: Path) -> str:
    """A path as the repository names it (or in full, outside it)."""
    return (p.relative_to(ROOT) if p.is_relative_to(ROOT) else p).as_posix()


def approved_file(sid: str) -> Path:
    for p in sorted(RULES.glob("*.json")):
        d = json.loads(p.read_text(encoding="utf-8"))
        if d.get("source_id") == sid:
            return p
        if any(e.get("source_id") == sid for e in d.get("programs", [])):
            raise SystemExit(f"{sid} is one program in {p.name}; program screens are updated by hand for now")
    raise SystemExit(f"no rule file rests on {sid}")


def open_flag(m: dict) -> dict | None:
    """The newest open change flag (one not yet reviewed or dismissed)."""
    flags = [f for f in m.get("change_flags", []) if f.get("state", "open") == "open"]
    return flags[-1] if flags else None


def new_copy(sid: str, file: str | None) -> str:
    """The new copy, as a path under sources/raw (where pages() reads)."""
    if file:
        p = Path(file).absolute()
        for base in (RAW, RAW.resolve()):   # sources/raw may be a link to the folder the copies are kept in
            for q in (p, p.resolve()):
                if q.is_relative_to(base):
                    return q.relative_to(base).as_posix()
        dest = RAW / "incoming" / p.name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, dest)
        return dest.relative_to(RAW).as_posix()
    f = open_flag(MANIFEST[sid])
    if not f:
        raise SystemExit(f"{sid} has no open change flag; run check_sources first, or give the new copy with --file")
    if not f.get("saved_as"):
        raise SystemExit(f"{sid}'s change flag has no saved copy (the site's content was not downloaded); save the new "
                         "edition from a browser and give it with --file")
    p = (ROOT / "kanini_context" / "sources" / f["saved_as"]).resolve()
    if not p.exists():
        raise SystemExit(f"the saved copy {f['saved_as']} is not on this machine; give it with --file")
    return p.relative_to(RAW).as_posix()


@contextlib.contextmanager
def reading(sid: str, file: str):
    """Every reader (checks, metadata, segment) reads the new copy while inside; the manifest file is not touched."""
    old = MANIFEST[sid]["file"]
    MANIFEST[sid]["file"] = file
    try:
        yield
    finally:
        MANIFEST[sid]["file"] = old


# --- carry-over: code only ----------------------------------------------------------------------------------------------

def _pages_with(file: str, quote: str) -> list[int]:
    q = normalise(quote)
    return [i + 1 for i, t in enumerate(pages(file)) if q in normalise(t)]


def place(file: str, locator: dict, quote: str) -> tuple[str, dict]:
    """unchanged | moved | changed, and the locator in the new copy."""
    if "band" in locator:   # a column band: checked where it was
        with contextlib.suppress(Exception):
            if normalise(quote) in normalise(locate_text(file, locator)):
                return "unchanged", locator
        return "changed", locator
    found = _pages_with(file, quote)
    if locator.get("page") in found:
        return "unchanged", locator
    if len(found) == 1:
        return "moved", {**locator, "page": found[0]}
    return "changed", locator


def carry_over(approved: dict, file: str) -> tuple[dict, list[dict]]:
    """The approved file with each rule placed in the new copy. Returns the file and one status per rule."""
    d = copy.deepcopy(approved)
    out = []
    for r in d.get("rules", []):
        st, r["locator"] = place(file, r["locator"], r["quote"])
        parts = [st]
        if "quote_continued" in r:
            s2, loc = place(file, r["quote_continued"], r["quote_continued"]["quote"])
            r["quote_continued"] = {**loc, "quote": r["quote_continued"]["quote"]}
            parts.append(s2)
        for extra in ("row_statement", "code_cell"):
            if extra in r["locator"]:
                s3, loc = place(file, r["locator"][extra], r["locator"][extra]["quote"])
                r["locator"][extra] = {**loc, "quote": r["locator"][extra]["quote"]}
                parts.append(s3)
        status = "changed" if "changed" in parts else "moved" if "moved" in parts else "unchanged"
        out.append({"rule": r["rule_key"], "status": status})
    if d.get("codes_quote"):
        st, d["codes_locator"] = place(file, d["codes_locator"], d["codes_quote"])
        out.append({"rule": "(code list)", "status": st})
    return d, out


def new_edition(sid: str, d: dict) -> list[str]:
    """Read the edition again from the new copy's header (code only). Returns notes for the report."""
    ed, flags = metadata.edition(sid)
    notes = [f"edition read from {('page ' + str(f['page'])) if f.get('page') else f.get('from', 'the manifest')}: "
             f"{f.get('text') or f.get('note') or f.get('value')!r}" for f in flags]
    if ed and ed.get("quote"):
        old = d["edition"]
        d["edition"] = {**old, **{k: v for k, v in ed.items() if k in ("valid_from", "valid_from_basis", "locator", "quote")}}
        if d["edition"].get("valid_from") != old.get("valid_from"):
            # the manifest's label names the old edition: the new one is labelled by its own words, for the approver to tidy
            d["edition"]["label"] = ed["quote"]
            notes.append(f"edition: {old.get('valid_from')} -> {d['edition']['valid_from']} (label set from the new copy: "
                         f"{ed['quote']!r})")
        renumber(d, old.get("quote", ""), ed["quote"] + " " + first_page(sid), notes)
    else:
        notes.append("edition: not found in the new copy's header; the approver sets it")
    return notes


def first_page(sid: str) -> str:
    """The new copy's first page, where a payer's header names the policy number."""
    from kanini_context.curation import pdftext
    try:
        return (pdftext.pages(MANIFEST[sid]["file"]) or [""])[0]
    except Exception:
        return ""


POLICY_NO = re.compile(r"\b[A-Z]{2,}[A-Z0-9-]*\.\d+(?:\.\d+)*\b")


def renumber(d: dict, old_quote: str, new_quote: str, notes: list[str]) -> None:
    """A policy number in the header that changed (IAP.001.30 to IAP.001.32): carried into the authority's citation,
    title and the edition label, so the file names the edition it quotes."""
    a, b = sorted(set(POLICY_NO.findall(old_quote))), sorted(set(POLICY_NO.findall(new_quote)))
    if len(a) != 1 or len(b) != 1 or a == b:
        return
    for k in ("citation", "title"):
        if a[0] in (d.get("authority") or {}).get(k, ""):
            d["authority"][k] = d["authority"][k].replace(a[0], b[0])
    notes.append(f"policy number {a[0]} -> {b[0]}: authority citation and title updated")


# --- the model path: v3 drafts the new copy -----------------------------------------------------------------------------

def draft_with_agent(sid: str, extractor: str, max_usd: float, log, checker_on: str = "auto") -> tuple[dict, dict]:
    from kanini_context.ingest.v3 import client as cl
    from kanini_context.ingest.v3 import run as v3
    ext, chk, info = v3.resolve_models(extractor, checker=checker_on)
    log(f"{sid}: extractor {ext.provider}/{ext.id}; checker {chk.provider}/{chk.id}")
    run_id = f"update-{sid}-{dt.date.today():%Y%m%d}"
    before = cl.load_spend(cl.SPEND)["openrouter_usd"]   # the ledger keeps a running total across all runs
    log(f"{sid}: OpenRouter spend so far ${before:.2f}; this update may add up to ${max_usd:.2f}")
    call = cl.Caller(run_id, max_calls=150, max_usd=before + max_usd)
    d = v3.run_target(sid, call, ext, chk, log, {"extractor": ext.describe(), "checker": chk.describe(), **info})
    return d, {"calls": call.calls, "cached": getattr(call, "cached", 0)}


IDENTITY = ("rule_key", "rule_kind", "subject", "scope", "conditions")   # set by a person at approval; kept on update


def _words(t: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", (t or "").lower()))


def pair_by_quote(pairs: list, extra: list, changed: set, least: float = 0.5) -> tuple[list, list]:
    """A changed rule the scoring match left unpaired (the agent named its subject or key differently, and the page
    moved): the drafted rule whose quote shares most words with the approved quote, if they share at least half."""
    extra = list(extra)
    out = []
    for a, c in pairs:
        if c is None and a["rule_key"] in changed and extra:
            aw = _words(a.get("quote", "") + " " + (a.get("quote_continued") or {}).get("quote", ""))

            def score(x):
                xw = _words(x.get("quote", "") + " " + (x.get("quote_continued") or {}).get("quote", ""))
                return len(aw & xw) / max(1, len(aw | xw)) + (0.05 if x.get("rule_kind") == a.get("rule_kind") else 0)
            best = max(extra, key=score)
            if score(best) >= least:
                extra.remove(best)
                c = best
        out.append((a, c))
    return out, extra


def merge(approved: dict, carried: dict, status: list[dict], agent: dict | None) -> tuple[dict, list[dict]]:
    """Unchanged and moved rules as approved; each changed rule from the agent's draft (matched as golden.py matches)."""
    d = copy.deepcopy(carried)
    notes = []
    if agent is None:
        return d, notes
    changed = {s["rule"] for s in status if s["status"] == "changed"}
    pairs, extra = golden._match_rules(approved.get("rules", []), agent.get("rules", []))
    pairs, extra = pair_by_quote(pairs, extra, changed)
    rr = (agent.get("review") or {}).get("rule_reviews") or {}
    new_rules = []
    for (a, c), r in zip(pairs, d.get("rules", [])):
        if a["rule_key"] not in changed:
            new_rules.append(r)
        elif c is None:
            new_rules.append(r)
            notes.append(f"{a['rule_key']}: its quote is not in the new copy and the agent drafted no matching rule; "
                         "kept as approved, for the approver to remove or rewrite")
        else:
            for f in (rr.get(c.get("rule_key")) or {}).get("flags", []):   # the agent's flags on its own rule key
                notes.append(f"{a['rule_key']}: {f.get('layer')}: {f.get('message')}")
            r2 = {**c, **{k: a[k] for k in IDENTITY if k in a}}
            for k in IDENTITY:
                if k != "rule_key" and k in c and c.get(k) != a.get(k):
                    notes.append(f"{a['rule_key']}: the draft has a different {k} ({json.dumps(c.get(k))}); kept as approved "
                                 f"({json.dumps(a.get(k))}), for the approver to change if the new copy calls for it")
            new_rules.append(r2)
    for c in extra:
        notes.append(f"new rule drafted by the agent, not added: {c.get('rule_key')} ({c.get('rule_kind')}, page "
                     f"{(c.get('locator') or {}).get('page')}); the approver decides whether to add it")
    d["rules"] = new_rules
    return d, notes


# --- report -------------------------------------------------------------------------------------------------------------

def changes(approved: dict, draft: dict) -> dict:
    res = golden.compare(approved, draft)
    rows = res["errors"]
    return {"fields": rows, "meaning": [m for m in res.get("meaning_rules", []) if m.get("disagreements")]}


def write_report(out: Path, sid: str, file: str, status: list[dict], diff: dict, notes: list[str], rep, calls: dict) -> None:
    lines = [f"# Update of {sid}", "", f"New copy: `sources/raw/{file}`. Drafted {dt.datetime.now():%Y-%m-%d %H:%M}.", "",
             f"Model calls: {calls.get('calls', 0)} (cached {calls.get('cached', 0)}).", "", "## Rules", "",
             "| Rule | In the new copy |", "| :-- | :-- |"]
    lines += [f"| {s['rule']} | {s['status']} |" for s in status]
    if all(x["status"] != "changed" for x in status) and not diff["fields"]:
        lines += ["", "No rule changed and the edition is the same: the change can be dismissed instead "
                  f"(`python -m kanini_context.sources.check_sources --resolve {sid} dismissed --by \"NAME\" --note \"...\"`)."]
    lines += ["", "## What differs from the approved file", ""]
    if diff["fields"]:
        lines += ["| Rule | Field | Approved | Draft |", "| :-- | :-- | :-- | :-- |"]
        lines += [f"| {r.get('rule') or r.get('entry')} | {r['field']} | {json.dumps(r['expected'])} | {json.dumps(r['got'])} |"
                  for r in diff["fields"]]
    else:
        lines.append("Nothing but page numbers and the edition.")
    if diff["meaning"]:
        lines += ["", "Synthetic patients answered differently by the approved rule and the draft:", ""]
        lines += [f"- {m['rule']}: {m['disagreements']} of {m['patients']} patients" for m in diff["meaning"]]
    lines += ["", "## Checks", ""]
    lines += [f"- error: {e}" for e in rep.errors] or ["- all checks pass"]
    lines += [f"- warn: {w}" for w in getattr(rep, "warnings", [])]
    if notes:
        lines += ["", "## Notes for the approver", ""] + [f"- {n}" for n in notes]
    lines += ["", "Next: read the draft and this report. If it is right:",
              f"`python -m kanini_context.ingest.v3.update {sid} --accept --by \"NAME\"`, then "
              "`python -m kanini_context.curation.approve --by \"NAME\" <rule file>` and `python -m kanini_context.release.build`."]
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")


# --- commands -----------------------------------------------------------------------------------------------------------

def update(sid: str, file: str | None, no_model: bool, extractor: str, max_usd: float, log=print,
           checker_on: str = "auto") -> Path:
    if sid not in MANIFEST:
        raise SystemExit(f"unknown source {sid}")
    rp = approved_file(sid)
    approved = json.loads(rp.read_text(encoding="utf-8"))
    f = new_copy(sid, file)
    with reading(sid, f):
        carried, status = carry_over(approved, f)
        notes = new_edition(sid, carried)
        calls = {"calls": 0, "cached": 0}
        agent = None
        if any(s["status"] == "changed" for s in status):
            if no_model:
                notes.append("rules marked changed were kept as approved (--no-model); their quotes are not in the new copy")
            else:
                log(f"{sid}: {sum(s['status'] == 'changed' for s in status)} rule(s) changed; drafting the new copy")
                agent, calls = draft_with_agent(sid, extractor, max_usd, log, checker_on)
        draft, more = merge(approved, carried, status, agent)
        notes += more
        draft["review"] = {"status": "draft", "pipeline": "update", "base_sha": approved["review"].get("reviewed_sha"),
                           "new_copy": f, "rules": status, "model_calls": calls["calls"], "cached_calls": calls["cached"],
                           "drafted_at": dt.datetime.now().astimezone().isoformat(timespec="seconds")}
        rep = golden.run_checks(draft, rp.name)
        draft["review"]["check_failures"] = rep.errors
        diff = changes(approved, draft)
    out = DRAFTS / f"update-{sid}-{dt.date.today():%Y%m%d}"
    out.mkdir(parents=True, exist_ok=True)
    (out / rp.name).write_text(json.dumps(draft, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    write_report(out / "report.md", sid, f, status, diff, notes, rep, calls)
    fl = open_flag(MANIFEST[sid])
    if fl is not None and fl.get("saved_as") and Path(fl["saved_as"]).name == Path(f).name:
        m = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        for x in m:
            if x["source_id"] == sid:
                ofl = open_flag(x)
                ofl.update(draft=rel(out / rp.name), model_calls=calls["calls"],
                           drafted_at=draft["review"]["drafted_at"])
        MANIFEST_PATH.write_text(json.dumps(m, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    said = ", ".join(s["rule"] + " " + s["status"] for s in status)
    log(f"{sid}: {said}; model calls {calls['calls']}; "
        f"checks {'pass' if not rep.errors else 'FAIL'}; draft and report in {rel(out)}")
    return out


def today() -> dt.date:
    return dt.date.today()


def accept(sid: str, by: str, log=print) -> int:
    """Take the newest update draft in: the new copy becomes the saved copy, the draft becomes the rule file (with no
    approval yet), and the change flag is marked reviewed."""
    if not by.strip():
        raise SystemExit("--accept needs --by with the name of the person who read the draft")
    outs = sorted(DRAFTS.glob(f"update-{sid}-*"))
    if not outs:
        raise SystemExit(f"no update draft for {sid}; run the update first")
    rp = approved_file(sid)
    draft = json.loads((outs[-1] / rp.name).read_text(encoding="utf-8"))
    rv = draft.pop("review")
    if rv.get("check_failures"):
        print("The draft fails its checks; fix it (or rerun the update) before taking it in:\n  " + "\n  ".join(rv["check_failures"]))
        return 1
    starts = (draft.get("edition") or {}).get("valid_from") or ""
    if starts > f"{today():%Y-%m-%d}":
        # A rule file holds one edition: taking the new one in now would drop the edition in force until then.
        print(f"The new edition takes effect on {starts}. The current edition stays in force until then, so take the "
              f"draft in on or after {starts}. Until then the change flag sends answers from {starts} to staff.")
        return 1
    approved = json.loads(rp.read_text(encoding="utf-8"))
    if approved["review"].get("reviewed_sha") != rv.get("base_sha"):
        print("The rule file changed since the draft was made; rerun the update")
        return 1
    src = RAW / rv["new_copy"]
    m = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    x = next(e for e in m if e["source_id"] == sid)
    stem = Path(x["file"]).stem
    ed = (draft.get("edition") or {}).get("valid_from") or f"{dt.date.today():%Y-%m-%d}"
    name = f"{stem.split('-v')[0] if '-v' in stem else stem}-{ed}{src.suffix}"
    shutil.copy2(src, RAW / name)
    now = dt.datetime.now().astimezone().isoformat(timespec="seconds")
    body = (RAW / name).read_bytes()
    fl = open_flag(x)
    x.update(file=name, sha256=hashlib.sha256(body).hexdigest(), bytes=len(body), retrieved_at=now,
             edition=(draft.get("edition") or {}).get("label") or x.get("edition"))
    if fl and fl.get("url"):
        x["url"] = fl["url"]
    x.setdefault("checks", []).append({"at": now, "ok": True, "by": by.strip(), "note": f"new edition taken in from {rv['new_copy']}"})
    if fl:
        fl.update(state="reviewed", resolved_at=now, resolved_by=by.strip(),
                  resolution=f"rules redrafted ({rv.get('model_calls', 0)} model calls) and read; approval follows")
    MANIFEST_PATH.write_text(json.dumps(m, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    draft["review"] = {"drafted_by": f"update step from {rv['new_copy']}, {rv['drafted_at'][:10]}; read by {by.strip()}",
                       "reviewed_by": []}
    rp.write_text(json.dumps(draft, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    log(f"{sid}: saved copy is now {name}; {rp.name} replaced with the draft (not approved yet). Next:\n"
        f"  python -m kanini_context.curation.approve --by \"{by.strip()}\" {rel(rp)}\n"
        f"  python -m kanini_context.release.build")
    return 0


def stats() -> dict:
    """Every change taken through this step: how many needed a model call."""
    rows = [{"source": m["source_id"], "detected": f.get("detected_at", "")[:10], "model_calls": f["model_calls"]}
            for m in MANIFEST.values() for f in m.get("change_flags", []) if "model_calls" in f]
    return {"updates": len(rows), "with_no_model_call": sum(r["model_calls"] == 0 for r in rows), "rows": rows}


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("source", nargs="?")
    ap.add_argument("--file", help="the new copy, when it was saved by hand")
    ap.add_argument("--no-model", action="store_true", help="carry-over only; no model call")
    ap.add_argument("--extractor", default="opus", choices=["opus", "sonnet", "gpt5mini"])
    ap.add_argument("--checker-on", default="auto", choices=["auto", "azure", "openrouter"],
                    help="where the GPT-5 mini checker runs: Azure if set up, else OpenRouter (auto)")
    ap.add_argument("--max-usd", type=float, default=10.0)
    ap.add_argument("--check-key", action="store_true",
                    help="check the OpenRouter key and the models a run would use; no model call, no cost")
    ap.add_argument("--accept", action="store_true")
    ap.add_argument("--by", default="")
    ap.add_argument("--stats", action="store_true")
    a = ap.parse_args(argv)
    if a.check_key:
        return check_key(a.extractor, a.checker_on)
    if a.stats:
        s = stats()
        print(f"{s['updates']} update(s), {s['with_no_model_call']} with no model call")
        for r in s["rows"]:
            print(f"  {r['detected']}  {r['source']}: {r['model_calls']} model call(s)")
        return 0
    if not a.source:
        ap.error("give a source id")
    if a.accept:
        return accept(a.source, a.by)
    update(a.source, a.file, a.no_model, a.extractor, a.max_usd, checker_on=a.checker_on)
    return 0


def check_key(extractor: str, checker_on: str) -> int:
    """The key's limit and usage, and the extractor and checker a run would use. Reads only; never prints the key."""
    from kanini_context.ingest.v3 import client as cl
    from kanini_context.ingest.v3 import run as v3
    try:
        st = cl.OpenRouter().key_status()
        ext, chk, _ = v3.resolve_models(extractor, checker=checker_on)
    except (cl.ModelError, SystemExit) as ex:
        print(f"not ready: {ex}")
        return 1
    print("OpenRouter key: works")
    for k in ("limit", "usage", "limit_remaining", "is_free_tier"):
        if k in st:
            print(f"  {k}: {st[k]}")
    for name, m in (("extractor", ext), ("checker", chk)):
        pm = m.describe()["price_per_million"]
        print(f"  {name}: {m.provider}/{m.id}  (${pm['in']}/M in, ${pm['out']}/M out)")
    sp = cl.load_spend(cl.SPEND)
    print(f"  spend so far across runs: ${sp['openrouter_usd']:.2f} OpenRouter, ${sp['azure_usd']:.2f} Azure")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
