"""The v4 ingestion run.

    python -m kanini_context.ingest.v4.run --run-id dev-r1 [--checker sol] [TARGET ...]
    python -m kanini_context.ingest.v4.run --dry-run            # prompt sizes and cost estimate, no model call

For each target (a source, or the CMS program screen of five documents): build the tree, mark every passage (one
call), scan the cues, draft every in-scope group straight after the marking (the document is still cached), run the
code checks, ask the checker to break each rule, keep only proven findings, and write the draft and its review page
to kanini_context/ingest/drafts/v4-<run id>/. Drafts are review.status "draft" and are never loaded.

The run stops before the next call when this week's OpenRouter usage would pass the weekly stop ($45 by default). Every
response is cached, so a stopped run resumes with --resume at no cost for what was done.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import random
import re
import subprocess
import sys
from pathlib import Path

from kanini_context.curation.checks import MANIFEST
from kanini_context.eval import golden
from kanini_context.ingest import leak
from kanini_context.ingest import scope as scope_list
from kanini_context.ingest.v3 import run as v3run
from kanini_context.ingest.v4 import breaker, checks as c4, client as cl, draft as dr, mark as mk, review, tree as tr

ROOT = Path(__file__).resolve().parents[3]
DRAFTS = ROOT / "kanini_context" / "ingest" / "drafts"
CMS_PROGRAM_DOCS = v3run.CMS_PROGRAM_DOCS
CMS_FILE = v3run.CMS_FILE
SAMPLE_SHARE = 0.10


def code_version() -> dict:
    """A hash of the v4 code and the data files it reads, recorded with every draft and score."""
    files = sorted((ROOT / "kanini_context" / "ingest" / "v4").glob("*.py")) + \
        [ROOT / "kanini_context" / "ingest" / "scope.json", ROOT / "kanini_context" / "ingest" / "compiler.py",
         ROOT / "kanini_context" / "ingest" / "metadata.py", ROOT / "kanini_context" / "ingest" / "leak.py",
         ROOT / "kanini_context" / "ingest" / "v3" / "phrases.py", ROOT / "kanini_context" / "ingest" / "v3" / "fill.py",
         ROOT / "kanini_context" / "ingest" / "v3" / "segment.py", ROOT / "kanini_context" / "curation" / "checks.py",
         ROOT / "kanini_context" / "curation" / "pdftext.py"]
    h = hashlib.sha256()
    for f in files:
        if f.exists():
            h.update(f.name.encode())
            h.update(f.read_bytes().replace(b"\r\n", b"\n"))
    try:
        commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
        dirty = bool(subprocess.run(["git", "status", "--porcelain", "kanini_context/ingest/v4"], cwd=ROOT,
                                    capture_output=True, text=True).stdout.strip())
    except Exception:
        commit, dirty = None, None
    return {"code_hash": h.hexdigest()[:16], "git_commit": commit, "v4_uncommitted_changes": dirty}


FREEZE = ROOT / "kanini_context" / "eval" / "v4-freeze.json"


def frozen_files() -> list[Path]:
    return sorted((ROOT / "kanini_context" / "ingest" / "v4").glob("*.py")) + [
        ROOT / "kanini_context" / "ingest" / f for f in ("scope.json", "compiler.py", "metadata.py", "leak.py")] + [
        ROOT / "kanini_context" / "ingest" / "v3" / f for f in ("phrases.py", "fill.py", "segment.py", "checks.py")] + [
        ROOT / "kanini_context" / "curation" / "checks.py", ROOT / "kanini_context" / "curation" / "pdftext.py",
        ROOT / "kanini_context" / "eval" / "golden.py",
        ROOT / "kanini_context" / "eval" / "plant.py"]


def freeze(after_round: str, note: str = "") -> dict:
    """Write kanini_context/eval/v4-freeze.json: the hash of every file the pipeline and its scoring read, the models,
    routes and settings. A run after the freeze checks its code against this file."""
    import hashlib
    old = json.loads(FREEZE.read_text(encoding="utf-8")) if FREEZE.exists() else None
    files = {}
    for f in frozen_files():
        if f.exists():
            files[str(f.relative_to(ROOT)).replace("\\", "/")] = hashlib.sha256(f.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
    d = {"frozen_at": dt.datetime.now().isoformat(timespec="seconds"), "after_round": after_round,
         "code": code_version(), "files": files, "tree_version": tr.TREE_VERSION,
         "models": {"extractor": {"id": cl.EXTRACTOR, "routes": cl.routes(cl.EXTRACTOR), "temperature": 0, "thinking": False},
                    "checker": {"id": cl.CHECKERS["sonnet"], "routes": cl.routes(cl.CHECKERS["sonnet"]), "temperature": 0,
                                "thinking": False,
                                "why": "every GPT-6.2 route failed the zero data retention filter on this key (10 December 2026)"},
                    "provider_preferences": cl.provider_prefs(cl.EXTRACTOR)},
         "parser": "pdftext", "week_stop_usd": cl.WEEK_STOP_USD, "note": note}
    if old:
        d["previous_code_hash"] = old["code"]["code_hash"]
        d["previous_frozen_at"] = old["frozen_at"]
        d["refrozen"] = [*old.get("refrozen", []), {"from": old["code"]["code_hash"], "to": d["code"]["code_hash"],
                                                    "at": d["frozen_at"], "note": note}]
    FREEZE.write_text(json.dumps(d, indent=1), encoding="utf-8")
    return d


def frozen_check() -> list[str]:
    """The frozen files that changed since the freeze (empty when the code is as frozen)."""
    import hashlib
    if not FREEZE.exists():
        return ["no freeze file"]
    want = json.loads(FREEZE.read_text(encoding="utf-8"))["files"]
    out = []
    for rel, h in want.items():
        f = ROOT / rel
        if not f.exists() or hashlib.sha256(f.read_bytes().replace(b"\r\n", b"\n")).hexdigest() != h:
            out.append(rel)
    return out


def targets(set_name: str) -> list[str]:
    return golden.split()[{"dev": "development", "held_out": "held_out"}[set_name]]


def docs_of(target: str) -> list[str]:
    return CMS_PROGRAM_DOCS if target == CMS_FILE else [target]


# --- one document -------------------------------------------------------------------------------------------------------

def run_doc(sid: str, call, ext, chk, log, parser: str, program_screen: bool = False) -> dict:
    call.protected = [sid]
    t = tr.build(sid, parser)
    log(f"  {sid}: {len(t.nodes)} nodes, {len(t.leaves())} leaves, {len(t.code_lists)} code lists, "
        f"{len(t.unplaced)} not placed on a PDF page ({t.source})")
    M = mk.mark_doc(t, call, ext)
    t.marks = M["marks"]   # the background check reads which cited passages are rule sources
    log(f"    marks: {M['counts']}; asked again {len(M['asked_again'])}; unmarked {len(M['unmarked'])}")
    groups = mk.rule_groups(t, M)
    reopened = reopen_set_asides(t, groups, program_screen)
    rows = row_groups(t, groups)
    if reopened or rows:
        log(f"    {len(reopened)} set-aside groups reopened (no support in their words); {len(rows)} table rows "
            f"with in-scope codes drafted row by row")
    cues = mk.cue_scan(t, M)
    routes = dr.route_list(t)
    drafted: dict[str, dict] = {}
    for g in groups:   # straight after the marking, so the cached document is read, not written again
        if not g.get("in_scope"):
            continue
        drafted[g["id"]] = dr.draft_group(t, g, routes, call, ext)
    log(f"    {len(groups)} rule groups ({sum(1 for g in groups if g.get('in_scope'))} in scope), "
        f"{sum(len(v['rules']) for v in drafted.values())} rules drafted; {len(cues)} cue hits")
    return {"tree": t, "marks": M, "groups": groups, "cues": cues, "routes": routes, "drafted": drafted,
            "reopened": reopened, "row_groups": rows}


def reopen_set_asides(t: tr.Tree, groups: list[dict], program_screen: bool = False) -> list[str]:
    """A set-aside is kept only when code finds support for its reason in the group's words; any other is reopened
    (drafted as in scope), so a wrong set-aside by the marking cannot hide an in-scope rule."""
    out = []
    for g in groups:
        if g.get("in_scope"):
            continue
        ok, why = c4.verify_set_aside(t, g, program_screen)
        g["aside_check"] = why
        if not ok:
            g["in_scope"], g["reopened"] = True, why
            out.append(g["id"])
    return out


def row_groups(t: tr.Tree, groups: list[dict]) -> list[str]:
    """Every table row that names an in-scope code is drafted as its own group, bound to the row's code."""
    out = []
    for n in t.nodes:
        if n["kind"] != "row":
            continue
        codes = dr.row_codes(n)
        if not codes:
            continue
        nid = n["id"]
        home = next((g for g in groups if nid in g["nodes"]), None)
        if home and home.get("in_scope") and home["nodes"] == [nid]:
            home["by_row"] = True
            out.append(nid)
            continue
        if home:
            home["nodes"].remove(nid)
            if not home["nodes"]:
                groups.remove(home)
        groups.append({"id": f"row:{nid}", "nodes": [nid], "about": scope_list.CODES[codes[0]], "kind": "approval_required",
                       "in_scope": True, "out_of_scope": "", "by_row": True})
        out.append(nid)
    return out


def kept_nodes(built: list[dict]) -> set[str]:
    out = set()
    for b in built:
        if b.get("rule") or b.get("program"):
            out |= set((b.get("rec") or {}).get("source_nodes") or [])
            out |= {x.get("unit") for x in (b.get("rec") or {}).get("used") or [] if x.get("unit")}
    return out


def aside_nodes(groups: list[dict], built: list[dict]) -> set[str]:
    """Nodes set aside with a reason code accepted: groups still out of scope after the check, and rules set aside by
    code (an out-of-scope patient group whose words are in the cited nodes, a deadline that is not for a Part B drug)."""
    out = {n for g in groups if not g.get("in_scope") for n in g["nodes"]}
    for b in built:
        if b.get("set_aside"):
            out |= set((b.get("rec") or {}).get("source_nodes") or [])
    return out


def _span_rec(s: dict) -> dict:
    return {k: s[k] for k in ("unit", "start", "end", "text", "page") if k in s}


def review_record(t: tr.Tree, b: dict, routes: list[dict], answer: dict | None, proof: dict | None) -> dict:
    r, rec = b["rule"], b.get("rec") or {}
    flags = list(b["flags"]) + c4.rule_checks(t, r, rec, routes) + list((proof or {}).get("flags") or [])
    nodes = [{"id": n, "text": t.by_id[n]["text"], "page": t.by_id[n].get("page"), "headings": t.by_id[n].get("headings")}
             for n in rec.get("source_nodes") or [] if n in t.by_id]
    return {"flags": [f for f in flags if not f.get("soft")], "group": b["group"]["id"], "nodes": nodes,
            "source_nodes": rec.get("source_nodes"), "spans": [_span_rec(s) for s in rec.get("used") or []],
            "required_fields": rec.get("required_fields"), "patient_group": rec.get("patient_group"),
            "routes": rec.get("routes"), "criteria": rec.get("criteria"),
            "sentence": breaker.sentence(r), "checker": {"findings": (answer or {}).get("findings"),
                                                         "error": (answer or {}).get("error"),
                                                         "kept": len((proof or {}).get("kept") or []),
                                                         "discarded": (proof or {}).get("discarded") or []},
            "compiler_notes": b.get("notes") or []}


def as_draft(d: dict, review_: dict) -> dict:
    d["extracted_by"] = "ingestion_agent"
    d["review"] = {"status": "draft", "pipeline": "v4", **review_}
    return d


def assemble(sid: str, part: dict, call, chk, models: dict, log) -> dict:
    t, M, groups, cues, routes = part["tree"], part["marks"], part["groups"], part["cues"], part["routes"]
    file_flags: list[dict] = []
    entry = dr.entry_for(sid, file_flags)
    built, start_n = [], {}
    nd = [dict(c) for c in cues]
    for g in groups:
        if not g.get("in_scope"):
            nd.append({"group": g["id"], "node": g["nodes"][0], "page": t.by_id[g["nodes"][0]].get("page"),
                       "reason": "set aside as out of scope: " + scope_list.reason_text(g.get("out_of_scope") or None)
                       if g.get("out_of_scope") else "set aside as out of scope (no reason key given)",
                       "text": " ".join(t.by_id[n]["text"] for n in g["nodes"])[:400]})
            continue
        dg = part["drafted"].get(g["id"]) or {"rules": [], "none_because": "no answer"}
        if not dg["rules"]:
            nd.append({"group": g["id"], "node": g["nodes"][0], "page": t.by_id[g["nodes"][0]].get("page"),
                       "reason": "no rule drafted: " + (dg.get("none_because") or "no reason given"),
                       "text": " ".join(t.by_id[n]["text"] for n in g["nodes"])[:400]})
            continue
        built += dr.build_rules(t, g, dg["rules"], routes, entry, start_n)
    for b in built:   # a criteria rule that only restates its words is not a rule; it goes to "not drafted"
        r = b.get("rule")
        if r and r["rule_kind"] in ("coverage_criteria", "documentation_requirement") and c4.restates_text(r):
            b["rejected"] = c4.restates_text(r)
            b["rule"] = None
            g = b["group"]
            nd.append({"group": g["id"], "node": g["nodes"][0], "page": t.by_id[g["nodes"][0]].get("page"),
                       "reason": f"drafted, then rejected: {b['rejected']}",
                       "text": " ".join(t.by_id[n]["text"] for n in (b.get("rec") or {}).get("source_nodes") or g["nodes"]
                                        if n in t.by_id)[:400]})
    for b in built:
        if b.get("rejected"):
            continue
        if b.get("set_aside"):
            g = b["group"]
            nd.append({"group": g["id"], "node": g["nodes"][0], "page": t.by_id[g["nodes"][0]].get("page"),
                       "reason": f"drafted, then set aside: {b['set_aside']}",
                       "text": " ".join(t.by_id[n]["text"] for n in (b.get("rec") or {}).get("source_nodes") or g["nodes"])[:400]})
        elif not b.get("rule") and not b.get("program"):
            g = b["group"]
            file_flags.append({"layer": "completeness", "subject": str(g.get("about") or ""), "field": "found",
                               "message": f"group {g['id']} (about {g.get('about')}; nodes {', '.join(g['nodes'][:6])}) "
                                          f"could not be drafted: " + "; ".join(f["message"] for f in b["flags"])[:600]})
    rules = [b["rule"] for b in built if b.get("rule")]
    entry["rules"] = rules
    fc = dr.file_codes(t)
    if fc and fc["quote"]:
        entry["codes"] = [{"code": c["code"], "display": c["display"], "item_type": "drug"} for c in fc["list"]]
        entry["codes_valid_from"] = (entry.get("edition") or {}).get("valid_from")
        entry["codes_locator"] = {"page": fc["page"], **({"section": fc["heading"]} if fc.get("heading") else {})}
        entry["codes_quote"] = fc["quote"]
        entry["codes_note"] = f"In-scope codes of the code list {fc['code_list']}, matched by code (not by the model)."
    d = as_draft(dict(entry), {})
    keys = [r["rule_key"] for r in rules]
    by_rule, ff = v3run.v3checks.existing(d, f"{sid}.json", keys)
    file_flags += ff
    file_flags += c4.coverage_check(t, M, groups, built)
    file_flags += c4.residue_scan(t, kept_nodes(built), aside_nodes(groups, built))
    file_flags += c4.page_check(t) + c4.reader_check(t)
    file_flags += c4.table_check(t, built, entry, [])
    rr = {}
    for b in built:
        r = b.get("rule")
        if not r:
            continue
        ans = breaker.ask(t, r, (b.get("rec") or {}).get("source_nodes") or b["group"]["nodes"], call, chk)
        proof = breaker.gate(t, r, b.get("rec") or {}, ans)
        rv = review_record(t, b, routes, ans, proof)
        rv["flags"] += by_rule.get(r["rule_key"], [])
        rr[r["rule_key"]] = rv
    clear = sorted(k for k, v in rr.items() if not v["flags"])
    rnd = random.Random(f"{call.run_id}:{sid}")
    n_sample = max(1, round(len(clear) * SAMPLE_SHARE)) if clear else 0
    for k in rnd.sample(clear, n_sample) if n_sample else []:
        rr[k]["sample"] = True
    log(f"    checker: {sum(v['checker']['kept'] for v in rr.values())} proven findings, "
        f"{sum(len(v['checker']['discarded']) for v in rr.values())} claims discarded")
    review_ = {"run_id": call.run_id, "models": models, "code": code_version(), "tree": {
        "version": tr.TREE_VERSION, "source": t.source, "hash": t.hash(), "nodes": len(t.nodes), "leaves": len(t.leaves()),
        "code_lists": len(t.code_lists), "unplaced": t.unplaced},
        "marks": {"counts": M["counts"], "asked_again": M["asked_again"], "unmarked": M["unmarked"], "problems": M["problems"][:40],
                  "groups": groups, "reopened": part.get("reopened"), "row_groups": part.get("row_groups")},
        "routes": routes, "rule_reviews": rr, "file_flags": file_flags, "not_drafted": nd, "rules_clear": clear,
        "sampled": sorted(k for k, v in rr.items() if v.get("sample")),
        "drafted_at": dt.datetime.now().isoformat(timespec="seconds")}
    return as_draft(d, review_)


def run_programs(call, ext, chk, log, models: dict, parser: str) -> dict:
    entries, file_flags, nd, per_doc, prog_reviews = [], [], [], [], {}
    for sid in CMS_PROGRAM_DOCS:
        part = run_doc(sid, call, ext, chk, log, parser, program_screen=True)
        t = part["tree"]
        seen = set()
        built_doc = []
        for g in part["groups"]:
            if not g.get("in_scope"):
                continue
            dg = part["drafted"].get(g["id"]) or {"rules": []}
            progs = [r for r in dg["rules"] if r.get("kind") == "pa_program"]
            for r in dg["rules"]:
                if r.get("kind") != "pa_program":
                    nd.append({"source_id": sid, "group": g["id"], "node": g["nodes"][0],
                               "reason": f"a {r.get('kind')} statement on the program screen; only programs are drafted here"})
            for b in dr.build_rules(t, g, progs, part["routes"], {}, {}):
                built_doc.append(b)
                e = b.get("program")
                key = e["authority"]["key"] if e else f"{sid}:{g['id']}"
                for x in b["flags"]:
                    slot = x["message"].split(":")[0].strip()
                    file_flags.append({"layer": x["layer"], "field": v3run.PROGRAM_FIELD.get(slot, "authority"),
                                       "message": f"{key} ({sid} {g['id']}): {x['message']}"})
                if not e:
                    file_flags.append({"layer": "completeness", "field": "entry found",
                                       "message": f"{sid} {g['id']} (nodes {', '.join(g['nodes'][:6])}): a program could not "
                                                  f"be drafted; an entry may be missing from this file"})
                    continue
                if key in seen:
                    file_flags.append({"layer": "fill", "field": "authority",
                                       "message": f"{key} ({sid} {g['id']}): a second rule names the same program; kept once"})
                    continue
                seen.add(key)
                prog_reviews[key] = {"nodes": (b.get("rec") or {}).get("source_nodes"), "flags": list(b["flags"]),
                                     "spans": [_span_rec(s) for s in (b.get("rec") or {}).get("used") or []]}
                entries.append(e)
        cov = c4.coverage_check(t, part["marks"], part["groups"], built_doc)
        cov += c4.residue_scan(t, kept_nodes(built_doc), aside_nodes(part["groups"], built_doc), program_screen=True)
        for f in cov:   # on the program screen a missed group or passage is a possibly missing program entry
            f["field"] = "entry found"
            f["message"] = f"{sid}: {f['message']}" if not f["message"].startswith(sid) else f["message"]
        file_flags += cov + c4.page_check(t) + c4.reader_check(t)
        nd += [dict(x, source_id=sid) for x in part["cues"]]
        nd += [{"source_id": sid, "group": g["id"], "node": g["nodes"][0], "reason": "set aside as out of scope: "
                + (g.get("out_of_scope") or "no reason key")} for g in part["groups"] if not g.get("in_scope")]
        per_doc.append({"source_id": sid, "marks": part["marks"]["counts"], "groups": len(part["groups"]),
                        "reopened": part["reopened"],
                        "tree": {"source": t.source, "hash": t.hash(), "unplaced": len(t.unplaced)}})
    d = {"description": "Original Medicare prior authorization programs, each a closed list, drafted one CMS document at "
                        "a time by the v4 pipeline; each in-scope concept is screened against the saved code lists.",
         "programs": entries, "screens": v3run.screens(entries)}
    as_draft(d, {})
    _, ff = v3run.v3checks.existing(d, f"{CMS_FILE}.json", [])
    file_flags += ff
    return as_draft(d, {"run_id": call.run_id, "models": models, "code": code_version(), "documents": CMS_PROGRAM_DOCS,
                        "per_document": per_doc, "program_reviews": prog_reviews, "rule_reviews": {},
                        "file_flags": file_flags, "not_drafted": nd, "rules_clear": [],
                        "drafted_at": dt.datetime.now().isoformat(timespec="seconds")})


def run_target(target: str, call, ext, chk, log, models: dict, parser: str) -> dict:
    if target == CMS_FILE:
        return run_programs(call, ext, chk, log, models, parser)
    part = run_doc(target, call, ext, chk, log, parser)
    return assemble(target, part, call, chk, models, log)


# --- the dry run: prompt sizes from the real prompts --------------------------------------------------------------------------

def _tokens(messages: list[dict]) -> int:
    text = "\n".join(cl._text_of(m.get("content")) for m in messages)
    try:
        import litellm
        from propel.llm import TOKEN_MODEL
        n = litellm.token_counter(model=TOKEN_MODEL, messages=[{"role": "user", "content": text}])
    except Exception:
        n = len(text) // 4
    return int(n * 1.15)   # Claude's tokenizer counts about 15% more than the GPT one


def dry_run(set_name: str, parser: str, groups_per_doc: dict | None = None) -> dict:
    out = {}
    for tgt in targets(set_name):
        for sid in docs_of(tgt):
            t = tr.build(sid, parser)
            ids = mk.leaf_ids(t)
            doc_tok = _tokens(mk.doc_messages(t, ""))
            task_tok = _tokens([{"content": mk.MARK_TASK.replace("{n}", str(len(ids))).replace("{ids}", ", ".join(ids))}])
            g_example = {"id": "g1", "nodes": ids[:6], "about": "esa-ckd-nd"}
            draft_task_tok = _tokens([{"content": dr.draft_task(t, g_example, dr.route_list(t))}])
            out[sid] = {"leaves": len(ids), "doc_tokens": doc_tok, "mark_task_tokens": task_tok,
                        "mark_out_tokens": len(ids) * 18, "draft_task_tokens": draft_task_tok}
    return out


def estimate(rows: dict, n_groups: dict, rules_per_group: float = 1.3, chk: str = "sol") -> dict:
    P = cl.PRICES
    o, c = P[cl.EXTRACTOR], P[cl.CHECKERS[chk]]
    tot = {"mark": 0.0, "draft": 0.0, "check": 0.0}
    for sid, r in rows.items():
        g = n_groups.get(sid, 3)
        tot["mark"] += r["doc_tokens"] * o["cache_write"] + r["mark_task_tokens"] * o["in"] + r["mark_out_tokens"] * o["out"]
        tot["draft"] += g * (r["doc_tokens"] * o["cache_read"] + r["draft_task_tokens"] * o["in"] + 2500 * o["out"])
        tot["check"] += g * rules_per_group * (3500 * c["in"] + 900 * c["out"])
    tot["total"] = sum(tot.values())
    return {k: round(v, 2) for k, v in tot.items()}


# --- main -----------------------------------------------------------------------------------------------------------------------

def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description="v4 ingestion run")
    ap.add_argument("targets", nargs="*")
    ap.add_argument("--set", default="dev", choices=["dev", "held_out"])
    ap.add_argument("--final", action="store_true", help="needed to run the held-out set (after the code is frozen)")
    ap.add_argument("--checker", default="sol", choices=sorted(cl.CHECKERS))
    ap.add_argument("--parser", default="pdftext", choices=["pdftext", "docling"])
    ap.add_argument("--run-id")
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--offline", action="store_true", help="only the response cache; no model call")
    ap.add_argument("--max-calls", type=int, default=400)
    ap.add_argument("--week-stop", type=float, default=cl.WEEK_STOP_USD)
    ap.add_argument("--nonce", default="", help="a different nonce bypasses the response cache (stability runs)")
    ap.add_argument("--freeze", metavar="ROUND", help="write kanini_context/eval/v4-freeze.json and stop")
    ap.add_argument("--freeze-note", help="why the code is frozen again")
    ap.add_argument("--frozen", action="store_true", help="refuse to run unless the code matches the freeze file")
    a = ap.parse_args(argv)
    if a.set == "held_out" and not a.final:
        print("The held-out set runs only with --final, once the code is frozen.")
        return 3
    if a.freeze:
        d = freeze(a.freeze, a.freeze_note or "")
        print(f"frozen after {a.freeze}: {len(d['files'])} files, code {d['code']['code_hash']}")
        return 0
    if a.frozen or a.final:
        changed = frozen_check()
        if changed:
            print("refused: the code differs from kanini_context/eval/v4-freeze.json: " + ", ".join(changed))
            return 3
    if a.dry_run:
        rows = dry_run(a.set, a.parser)
        print(json.dumps(rows, indent=1))
        for chk in ("sol", "astra"):
            print(chk, estimate(rows, {}, chk=chk))
        return 0
    run_id = a.run_id or dt.datetime.now().strftime("%Y%m%d-%H%M")
    out_dir = DRAFTS / f"v4-{run_id}"
    out_dir.mkdir(parents=True, exist_ok=True)
    state_f = out_dir / "_state.json"
    state = json.loads(state_f.read_text(encoding="utf-8")) if (a.resume and state_f.exists()) else {"done": [], "stopped": None}
    logf = (out_dir / "run.log").open("a", encoding="utf-8")

    def log(msg: str):
        print(msg, flush=True)
        logf.write(msg + "\n")
        logf.flush()

    ext = cl.Model(cl.EXTRACTOR, max_tokens=16000)
    chk = cl.Model(cl.CHECKERS[a.checker], max_tokens=6000)
    models = {"extractor": ext.describe(), "checker": chk.describe(), "parser": a.parser,
              "checker_choice": a.checker}
    if a.offline:
        cap = {"max_usd": 0.0, "note": "offline: cache only"}
    else:
        cap = cl.week_cap(a.week_stop)
        log(f"OpenRouter this week: ${cap['week_used']:.2f} used of the ${cap['week_stop']:.2f} stop; this run may add "
            f"${cap['room']:.2f} (v4 total so far ${cap['v4_total']:.2f})")
    log(f"run {run_id}: extractor {ext.id} via {', '.join(cl.routes(ext.id))}; checker {chk.id} via "
        f"{', '.join(cl.routes(chk.id))}" + (f" (reasoning {cl.GPT_EFFORT})" if chk.id.startswith("openai/") else " (temperature 0, no thinking)") + f"; parser {a.parser}; zdr on, data collection denied")
    call = cl.Caller(run_id, max_usd=cap["max_usd"], max_calls=a.max_calls, nonce=a.nonce, offline=a.offline)
    todo = [t for t in (a.targets or targets(a.set)) if t not in state["done"]]
    resume = (f"python -m kanini_context.ingest.v4.run --run-id {run_id} --resume --set {a.set} --checker {a.checker} "
              f"--parser {a.parser}" + (" --final" if a.final else "") + (" " + " ".join(a.targets) if a.targets else ""))
    try:
        for tgt in todo:
            log(f"{tgt}:")
            d = run_target(tgt, call, ext, chk, log, models, a.parser)
            (out_dir / f"{tgt}.json").write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf-8")
            (out_dir / f"{tgt}.review.html").write_text(review.render(d), encoding="utf-8")
            rr = d["review"].get("rule_reviews") or {}
            log(f"  wrote {tgt}.json: {len(rr)} rules, {sum(1 for v in rr.values() if not v['flags'])} clear, "
                f"{len(d['review']['file_flags'])} file flags")
            state["done"].append(tgt)
            state_f.write_text(json.dumps(state, indent=1), encoding="utf-8")
    except (cl.BudgetReached, cl.SpendStopped, leak.LeakError, cl.ModelError) as ex:
        state["stopped"] = f"{type(ex).__name__}: {ex}"
        state_f.write_text(json.dumps(state, indent=1), encoding="utf-8")
        log(f"stopped: {state['stopped']}")
        log(f"state saved. Resume with:\n  {resume}")
        _summary(call, log, out_dir)
        return 2
    state["stopped"] = None
    state_f.write_text(json.dumps(state, indent=1), encoding="utf-8")
    _summary(call, log, out_dir)
    return 0


def _summary(call, log, out_dir: Path) -> None:
    s = call.summary()
    (out_dir / "_calls.json").write_text(json.dumps(s, indent=1), encoding="utf-8")
    new = sum(v["new"] for v in s.values())
    log(f"calls: {sum(v['calls'] for v in s.values())} ({new} new); cost of the new calls "
        f"${sum(v['usd'] for v in s.values() if v['new']):.2f}")
    sp = cl.load_spend(cl.SPEND)
    log(f"v4 spend total: OpenRouter ${sp.get('openrouter_usd', 0):.2f}")


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
