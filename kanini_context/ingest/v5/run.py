"""The v5 ingestion run.

    python -m kanini_context.ingest.v5.run --run-id dev-r1 [--off repair ...] [TARGET ...]
    python -m kanini_context.ingest.v5.run --estimate            # cost of one development round, all on and each off

v4's run (tree, marking, drafting with the document cached, code checks, the checker and its proof gate), with the v5
switches (config.py): the repair loop, targeted drafts from completeness flags, one flat entry per list item or table
row in document order, worked examples with the field guides, and one template per passage. Drafts go to
kanini_context/ingest/drafts/v5-<run id>/, are review.status "draft" and are never loaded.

The run stops before the next call when this week's OpenRouter usage would pass the weekly stop ($45). Every response
is cached in kanini_context/ingest/v5/cache, so a stopped run resumes with --resume at no cost for what was done.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import random
import subprocess
import sys
from pathlib import Path

from kanini_context.ingest import leak
from kanini_context.ingest import scope as scope_list
from kanini_context.ingest.v3 import run as v3run
from kanini_context.ingest.v4 import breaker, checks as c4, draft as dr, mark as mk, review, tree as tr
from kanini_context.ingest.v4 import run as v4run
from kanini_context.ingest.v5 import checker as ck, checks5 as c5, client as cl, config, draft as d5, examples as ex, repair as rp

ROOT = Path(__file__).resolve().parents[3]
DRAFTS = ROOT / "kanini_context" / "ingest" / "drafts"
FREEZE = ROOT / "kanini_context" / "eval" / "v5-freeze.json"
CMS_FILE = v3run.CMS_FILE
CMS_PROGRAM_DOCS = v3run.CMS_PROGRAM_DOCS
SAMPLE_SHARE = 0.10


def frozen_files() -> list[Path]:
    i = ROOT / "kanini_context" / "ingest"
    return (sorted((i / "v5").glob("*.py")) + [i / "v5" / "example_library.json"] + sorted((i / "v4").glob("*.py"))
            + [i / f for f in ("scope.json", "compiler.py", "metadata.py", "leak.py")]
            + [i / "v3" / f for f in ("phrases.py", "fill.py", "segment.py", "checks.py", "client.py", "run.py")]
            + [ROOT / "kanini_context" / "curation" / f for f in ("checks.py", "pdftext.py")]
            + [ROOT / "kanini_context" / "eval" / f for f in ("golden.py", "plant.py")])


def _hash(f: Path) -> str:
    return hashlib.sha256(f.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def code_version() -> dict:
    h = hashlib.sha256()
    for f in frozen_files():
        if f.exists():
            h.update(f.name.encode())
            h.update(f.read_bytes().replace(b"\r\n", b"\n"))
    try:
        commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
        dirty = bool(subprocess.run(["git", "status", "--porcelain", "kanini_context/ingest/v5"], cwd=ROOT,
                                    capture_output=True, text=True).stdout.strip())
    except Exception:
        commit, dirty = None, None
    return {"code_hash": h.hexdigest()[:16], "git_commit": commit, "v5_uncommitted_changes": dirty}


def freeze(after_round: str, note: str = "") -> dict:
    old = json.loads(FREEZE.read_text(encoding="utf-8")) if FREEZE.exists() else None
    d = {"frozen_at": dt.datetime.now().isoformat(timespec="seconds"), "after_round": after_round,
         "code": code_version(), "switches": config.SWITCHES, "not_built": config.NOT_BUILT,
         "files": {str(f.relative_to(ROOT)).replace("\\", "/"): _hash(f) for f in frozen_files() if f.exists()},
         "tree_version": tr.TREE_VERSION,
         "models": {"extractor": {"id": cl.EXTRACTOR, "routes": cl.routes(cl.EXTRACTOR), "temperature": 0},
                    "checker": {"id": cl.CHECKER, "routes": cl.routes(cl.CHECKER), "temperature": 0},
                    "provider_preferences": cl.provider_prefs(cl.EXTRACTOR)},
         "parser": "pdftext", "week_stop_usd": cl.WEEK_STOP_USD, "note": note}
    if old:
        d["refrozen"] = [*old.get("refrozen", []), {"from": old["code"]["code_hash"], "to": d["code"]["code_hash"],
                                                    "at": d["frozen_at"], "note": note}]
    FREEZE.write_text(json.dumps(d, indent=1), encoding="utf-8")
    return d


def frozen_check() -> list[str]:
    if not FREEZE.exists():
        return ["no freeze file"]
    fz = json.loads(FREEZE.read_text(encoding="utf-8"))
    now = {str(f.relative_to(ROOT)).replace("\\", "/"): _hash(f) for f in frozen_files() if f.exists()}
    return sorted(k for k in set(now) | set(fz["files"]) if now.get(k) != fz["files"].get(k))


def targets(set_name: str) -> list[str]:
    sp = json.loads((ROOT / "kanini_context" / "eval" / "split.json").read_text(encoding="utf-8"))
    return list(sp["development" if set_name == "dev" else "held_out"])


def docs_of(target: str) -> list[str]:
    return CMS_PROGRAM_DOCS if target == CMS_FILE else [target]


# --- one document -------------------------------------------------------------------------------------------------------

class Ctx:
    """What every step of one target needs."""

    def __init__(self, call, ext, chk, log, cfg: dict, target: str):
        self.call, self.ext, self.chk, self.log, self.cfg, self.target = call, ext, chk, log, cfg, target
        self.repairs: list[dict] = []
        self.targeted: list[dict] = []


def scope_codes(t, g: dict) -> list[str]:
    """The in-scope codes (scope.json) a group's nodes name."""
    out = set()
    for n in g["nodes"]:
        if n in t.by_id:
            out |= set(dr.row_codes(t.by_id[n])) | set(c4.node_codes(t, n))
    return sorted(c for c in out if c in scope_list.CODES)


def approval_for_code(t, g: dict) -> list[str]:
    """Scope is code's decision. Whether an in-scope code needs approval is in scope whatever the indication: the
    indication is a condition of the rule (the approved UHC J0885 rule: approval for a cancer diagnosis). So a group
    marked approval_required, or a table row, that names an in-scope code is never set aside. Criteria for an
    out-of-scope indication stay set aside by the scope list's words, as before."""
    codes = scope_codes(t, g)
    rowish = g.get("by_row") or any((t.by_id.get(n) or {}).get("kind") == "row" for n in g["nodes"])
    return codes if codes and (g.get("kind") == "approval_required" or rowish) else []


SCOPE_NOTE = ("This passage names the in-scope code(s) {codes}. Scope is decided by code from the scope list: whether "
              "an in-scope code needs prior authorization is in scope whatever the indication. Draft what the passage "
              "states about those codes; an indication such as a diagnosis is a condition of the rule, not a reason "
              "to set it aside.")


def run_doc(sid: str, x: Ctx, parser: str, program_screen: bool = False) -> dict:
    x.call.protected = [sid]
    t = tr.build(sid, parser)
    x.log(f"  {sid}: {len(t.nodes)} nodes, {len(t.leaves())} leaves, {len(t.code_lists)} code lists ({t.source})")
    M = mk.mark_doc(t, x.call, x.ext)
    t.marks = M["marks"]
    groups = mk.rule_groups(t, M)
    reopened = v4run.reopen_set_asides(t, groups, program_screen)
    rows = v4run.row_groups(t, groups)
    if not program_screen:
        for g in groups:   # the marking may not set aside a passage that names an in-scope code
            codes = approval_for_code(t, g)
            if not g.get("in_scope") and codes:
                g["in_scope"], g["reopened"] = True, f"names in-scope code(s) {', '.join(codes)}"
                reopened.append(g["id"])
        for g in c5.dx_groups(t, groups):   # a diagnosis requirement held with its ICD-10 code list, marked as billing
            groups.append(g)
            reopened.append(g["id"])
        for g in c5.dx_split(t, groups):   # a diagnosis requirement grouped with passages of another kind
            reopened.append(g["id"])
    cues = mk.cue_scan(t, M)
    routes = dr.route_list(t)
    drafted = {g["id"]: d5.draft_group(t, g, routes, x.call, x.ext, x.cfg, x.target)
               for g in groups if g.get("in_scope")}
    if not program_screen:
        for g in groups:   # no rule for a passage that names an in-scope code: refused, drafted again with the scope note
            codes = approval_for_code(t, g) if g.get("in_scope") else []
            if codes and not drafted[g["id"]]["rules"]:
                first = drafted[g["id"]].get("none_because")
                drafted[g["id"]] = d5.draft_group(t, g, routes, x.call, x.ext, x.cfg, x.target,
                                                  note=SCOPE_NOTE.replace("{codes}", ", ".join(codes)))
                drafted[g["id"]]["scope_refused"] = {"codes": codes, "first_answer": first}
    x.log(f"    marks {M['counts']}; {len(groups)} groups ({len(drafted)} in scope), "
          f"{sum(len(v['rules']) for v in drafted.values())} rules drafted; {len(reopened)} reopened, {len(rows)} rows")
    return {"tree": t, "marks": M, "groups": groups, "cues": cues, "routes": routes, "drafted": drafted,
            "reopened": reopened, "row_groups": rows}


def build_group(t, g: dict, dg: dict, routes, entry, start_n) -> list[dict]:
    built = dr.build_rules(t, g, [d5.other_tests_as_items(r) for r in dg["rules"]], routes, entry, start_n)
    for b in built:
        c5.apply_route_guide(t, b)
    codes = approval_for_code(t, g)
    if codes:
        kept = []
        for b in built:
            if not b.get("set_aside") or (b.get("drafted") or {}).get("kind") != "approval_required":
                kept.append(b)
                continue
            pg = b["drafted"].get("patient_group") if isinstance(b["drafted"].get("patient_group"), dict) else {}
            again = dr.build_rules(t, g, [dict(b["drafted"], patient_group={"key": "all", "words": pg.get("words")})],
                                   routes, entry, start_n)
            for y in again:
                y["flags"].append({"layer": "scope_kept", "message": f"the draft named the out-of-scope patient group "
                                   f"{pg.get('key')} for in-scope code(s) {', '.join(codes)} ({b['set_aside']}); scope "
                                   f"is code's decision, so the rule is kept; the approver checks its conditions"})
            kept += again
        built = kept
    for b in built:
        b["assembly"] = [dict(f) for f in dg.get("assembly_flags") or []]
        for f in b["assembly"]:
            b["flags"].append(dict(f))
        b["examples"] = dg.get("examples") or []
    return built


def screen_restates(t, built: list[dict], nd: list[dict]) -> None:
    """A criteria rule that only restates its words is not a rule; it goes to "not drafted" (as in v4)."""
    for b in built:
        r = b.get("rule")
        if r and r["rule_kind"] in ("coverage_criteria", "documentation_requirement") and c4.restates_text(r):
            b["rejected"], b["rule"] = c4.restates_text(r), None
            g = b["group"]
            nd.append({"group": g["id"], "node": g["nodes"][0], "page": t.by_id[g["nodes"][0]].get("page"),
                       "reason": f"drafted, then rejected: {b['rejected']}",
                       "text": " ".join(t.by_id[n]["text"] for n in (b.get("rec") or {}).get("source_nodes") or g["nodes"]
                                        if n in t.by_id)[:400]})


def own_prints(b: dict, sids: list[str]) -> frozenset:
    """The fingerprints a prompt that carries a drafted rule back may hold: the protected fingerprints found in what
    code renders from that drafted rule (its sentence, its fields, the extractor's draft it was built from). The rule
    comes from the document and from answers to prompts that passed the leak guard, so a match with the approved file
    is the draft being right, not a leak (v4 calibration allowed the rule under check the same way). Every other
    fingerprint of the protected files still stops the call."""
    from kanini_context.ingest import leak as lk
    from kanini_context.ingest.v4 import leakguard
    parts = [json.dumps(b.get("drafted") or {}, ensure_ascii=False)]
    if b.get("rule"):
        parts += [breaker.sentence(b["rule"]), json.dumps(b["rule"], ensure_ascii=False)]
    text = leakguard.normalise(" ".join(parts))
    prot = frozenset(lk.protected_sources(sids))
    return frozenset(f for f in lk.fingerprints(prot) if f in text and not f.startswith("kc:rule/"))


def _ask_with(x: Ctx, b: dict, fn, *a):
    x.call.allow = own_prints(b, list(getattr(x.call, 'protected', None) or [x.target]))
    try:
        return fn(*a)
    finally:
        x.call.allow = frozenset()


def check_rule(t, b: dict, routes, x: Ctx) -> dict:
    r = b["rule"]
    # v5: the checker gets the six field guide lines (checker.ask), as the extractor does
    ans = _ask_with(x, b, ck.ask, t, r, (b.get("rec") or {}).get("source_nodes") or b["group"]["nodes"], x.call, x.chk)
    proof = breaker.gate(t, r, b.get("rec") or {}, ans)
    for f, k in zip(proof["flags"], proof["kept"]):   # what proved it: the repair replays it
        f["proof_data"] = {"patient": k.get("patient"), "document_answer": k.get("document_answer"),
                           "node": k.get("node"), "words": k.get("words")}
    rv = v4run.review_record(t, b, routes, ans, proof)
    rec = b.get("rec") or {}   # v5: the route check follows guide line 3; guide line 5 and dropped thresholds are checked
    rv["flags"] = ([f for f in rv["flags"] if f.get("layer") != "route"] + c5.route_check(t, r, rec, routes)
                   + c5.consider_list_check(t, r, rec) + c5.threshold_check(t, r, rec))
    return rv


def _brief(fs: list[dict]) -> list[dict]:
    return [{"mistake": f["mistake"], "layer": f.get("layer"), "message": f["message"][:300]} for f in fs]


def repair_rule(t, b: dict, rv: dict, routes, entry, start_n, x: Ctx) -> tuple[dict, dict, list[dict]]:
    """At most two rounds of patches. A patch changes only the fields its finding allows; code copies every other field
    and item from the draft, rebuilds the rule and reruns every check and the checker. The repair is kept only if the
    proof of each patched finding now gets the document's answer, no new finding appears, and nothing is removed that
    no finding names (repair.keep)."""
    previous = None
    for rnd in range(1, config.MAX_REPAIR_ROUNDS + 1):
        fs = rp.findings(rv["flags"])
        if not fs:
            break
        ans = _ask_with(x, b, rp.ask_repair, t, b["group"], b["drafted"], fs, x.call, x.ext, previous)
        rec = {"rule_key": b["rule"]["rule_key"], "round": rnd, "findings": _brief(fs), "answers": ans.get("answers"),
               "retried": ans.get("retried"), "error": ans.get("error"), "rule_before": b["rule"], "accepted": False}
        x.repairs.append(rec)
        if ans.get("error"):
            rec["why_not_kept"] = [ans["error"]]
            previous = [ans["error"]]
            continue
        patched, applied, refused = rp.apply_patches(b["drafted"], ans["patches"], fs)
        rec.update(patches=applied, refused_patches=refused)
        if not applied:
            rec["why_not_kept"] = ["no allowed patch"] + refused
            previous = rec["why_not_kept"]
            continue
        nb = [y for y in dr.build_rules(t, b["group"], [d5.other_tests_as_items(patched)], routes, entry, dict(start_n))
              if y.get("rule")]
        first = next((y for y in nb if y["rule"].get("subject") == b["rule"].get("subject")), nb[0] if nb else None)
        if first is None:
            rec["why_not_kept"] = ["no rule could be built from the patched draft"]
            previous = rec["why_not_kept"]
            continue
        first["rule"]["rule_key"] = b["rule"]["rule_key"]
        c5.apply_route_guide(t, first)
        first["examples"], first["assembly"] = b.get("examples") or [], b.get("assembly") or []
        for f in first["assembly"]:
            first["flags"].append(dict(f))
        nrv = check_rule(t, first, routes, x)
        ok, why = rp.keep(fs, applied, rv["flags"], nrv["flags"], b["drafted"], patched, first["rule"], first.get("rec") or {})
        rec.update(findings_after=_brief(rp.findings(nrv["flags"])), rule_after=first["rule"], accepted=ok, why_not_kept=why)
        if ok:
            nrv["repaired"] = {"round": rnd, "findings_before": len(fs), "findings_after": len(rp.findings(nrv["flags"]))}
            b, rv, previous = first, nrv, None
        else:
            previous = why
    if rp.findings(rv["flags"]):
        rv["repair_left"] = len(rp.findings(rv["flags"]))
    return b, rv, []


def check_all(t, built: list[dict], routes, entry, start_n, x: Ctx) -> dict:
    """Checks, checker and (switch) repair for every kept rule of `built`, in place. Returns the review records."""
    rr = {}
    i = 0
    while i < len(built):   # extra rules a repair gives are appended and checked here, not repaired again
        b = built[i]
        if b.get("rule"):
            rv = check_rule(t, b, routes, x)
            if x.cfg["repair"] and not b.get("from_repair") and rp.findings(rv["flags"]):
                nb, rv, extras = repair_rule(t, b, rv, routes, entry, start_n, x)
                built[i] = nb
                built += [dict(y, from_repair=True) for y in extras]
            rr[built[i]["rule"]["rule_key"]] = rv
        i += 1
    for k, fs in c5.split_check(built).items():
        if k in rr:
            rr[k]["flags"] += fs
    return rr


def assemble(sid: str, part: dict, x: Ctx, models: dict) -> dict:
    t, M, groups, cues, routes = part["tree"], part["marks"], part["groups"], part["cues"], part["routes"]
    file_flags: list[dict] = []
    entry = dr.entry_for(sid, file_flags)
    built, start_n = [], {}
    nd = [dict(c) for c in cues]
    for g in groups:
        if not g.get("in_scope"):
            nd.append({"group": g["id"], "node": g["nodes"][0], "page": t.by_id[g["nodes"][0]].get("page"),
                       "reason": "set aside as out of scope: " + (scope_list.reason_text(g.get("out_of_scope") or None)
                                                                   if g.get("out_of_scope") else "no reason key given"),
                       "text": " ".join(t.by_id[n]["text"] for n in g["nodes"])[:400]})
            continue
        dg = part["drafted"].get(g["id"]) or {"rules": [], "none_because": "no answer"}
        if not dg["rules"]:
            nd.append({"group": g["id"], "node": g["nodes"][0], "page": t.by_id[g["nodes"][0]].get("page"),
                       "reason": "no rule drafted: " + (dg.get("none_because") or "no reason given"),
                       "text": " ".join(t.by_id[n]["text"] for n in g["nodes"])[:400]})
            if dg.get("scope_refused"):
                file_flags.append({"layer": "scope", "subject": dg["scope_refused"]["codes"][0], "field": "found",
                                   "message": f"group {g['id']} names in-scope code(s) "
                                              f"{', '.join(dg['scope_refused']['codes'])}; the extractor set it aside "
                                              f"and gave no rule when asked again ({(dg.get('none_because') or '')[:200]}); "
                                              f"the approver drafts it"})
            continue
        built += build_group(t, g, dg, routes, entry, start_n)
    screen_restates(t, built, nd)
    rr = check_all(t, built, routes, entry, start_n, x)
    if x.cfg["completeness"]:
        cited, aside = v4run.kept_nodes(built), v4run.aside_nodes(groups, built)
        for tg in rp.targets(t, groups, built, cited, aside, config.MAX_TARGETED_PER_DOC):
            dg = d5.draft_group(t, tg, routes, x.call, x.ext, x.cfg, x.target, note=tg["targeted"])
            nb = build_group(t, tg, dg, routes, entry, start_n)
            screen_restates(t, nb, nd)
            rr.update(check_all(t, nb, routes, entry, start_n, x))
            kept = [b["rule"]["rule_key"] for b in nb if b.get("rule")]
            x.targeted.append({"group": tg["id"], "nodes": tg["nodes"], "why": tg["targeted"], "rules": kept,
                               "none_because": dg.get("none_because"), "examples_shown": dg.get("examples_shown")})
            if not kept:
                nd.append({"group": tg["id"], "node": tg["nodes"][0], "page": t.by_id[tg["nodes"][0]].get("page"),
                           "reason": "targeted draft gave no rule: " + (dg.get("none_because") or "no reason given"),
                           "text": " ".join(t.by_id[n]["text"] for n in tg["nodes"] if n in t.by_id)[:400]})
            built += nb
        x.log(f"    targeted drafts: {len(x.targeted)}, rules from them: {sum(len(z['rules']) for z in x.targeted)}")
    for b in built:
        if b.get("rejected") or b.get("rule") or b.get("program"):
            continue
        g = b["group"]
        if b.get("set_aside"):
            nd.append({"group": g["id"], "node": g["nodes"][0], "page": t.by_id[g["nodes"][0]].get("page"),
                       "reason": f"drafted, then set aside: {b['set_aside']}",
                       "text": " ".join(t.by_id[n]["text"] for n in (b.get("rec") or {}).get("source_nodes") or g["nodes"])[:400]})
        else:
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
    by_rule, ff = v3run.v3checks.existing(d, f"{sid}.json", [r["rule_key"] for r in rules])
    file_flags += ff
    file_flags += c4.coverage_check(t, M, groups, built)
    file_flags += c4.residue_scan(t, v4run.kept_nodes(built), v4run.aside_nodes(groups, built))
    file_flags += c4.page_check(t) + c4.reader_check(t)
    file_flags += c4.table_check(t, built, entry, [])
    for k, v in by_rule.items():
        if k in rr:
            rr[k]["flags"] += v
    clear = sorted(k for k, v in rr.items() if not v["flags"])
    rnd = random.Random(f"{x.call.run_id}:{sid}")
    n_sample = max(1, round(len(clear) * SAMPLE_SHARE)) if clear else 0
    for k in rnd.sample(clear, n_sample) if n_sample else []:
        rr[k]["sample"] = True
    review_ = {"run_id": x.call.run_id, "models": models, "code": code_version(), "switches": x.cfg,
               "tree": {"version": tr.TREE_VERSION, "source": t.source, "hash": t.hash(), "nodes": len(t.nodes),
                        "leaves": len(t.leaves()), "code_lists": len(t.code_lists), "unplaced": t.unplaced},
               "marks": {"counts": M["counts"], "asked_again": M["asked_again"], "unmarked": M["unmarked"],
                         "problems": M["problems"][:40], "groups": groups, "reopened": part.get("reopened"),
                         "row_groups": part.get("row_groups")},
               "examples": {gid: v.get("examples") for gid, v in part["drafted"].items()},
               "examples_shown": {gid: v.get("examples_shown") for gid, v in part["drafted"].items()},
               "routes": routes, "rule_reviews": rr, "file_flags": file_flags, "not_drafted": nd, "rules_clear": clear,
               "sampled": sorted(k for k, v in rr.items() if v.get("sample")),
               "repairs": x.repairs, "targeted": x.targeted,
               "drafted_at": dt.datetime.now().isoformat(timespec="seconds")}
    return as_draft(d, review_)


def as_draft(d: dict, review_: dict) -> dict:
    d["extracted_by"] = "ingestion_agent"
    d["review"] = {"status": "draft", "pipeline": "v5", **review_}
    return d


def run_programs(x: Ctx, models: dict, parser: str) -> dict:
    entries, file_flags, nd, per_doc, prog_reviews = [], [], [], [], {}
    seen = set()
    for sid in CMS_PROGRAM_DOCS:
        part = run_doc(sid, x, parser, program_screen=True)
        t = part["tree"]
        work = [(g, part["drafted"].get(g["id"]) or {"rules": []}) for g in part["groups"] if g.get("in_scope")]
        built_doc: list[dict] = []

        def take(g, dg):
            progs = [r for r in dg["rules"] if r.get("kind") == "pa_program"]
            for r in dg["rules"]:
                if r.get("kind") != "pa_program":
                    nd.append({"source_id": sid, "group": g["id"], "node": g["nodes"][0],
                               "reason": f"a {r.get('kind')} statement on the program screen; only programs are drafted here"})
            for b in dr.build_rules(t, g, progs, part["routes"], {}, {}):
                built_doc.append(b)
                e = b.get("program")
                key = e["authority"]["key"] if e else f"{sid}:{g['id']}"
                for f in b["flags"]:
                    slot = f["message"].split(":")[0].strip()
                    file_flags.append({"layer": f["layer"], "field": v3run.PROGRAM_FIELD.get(slot, "authority"),
                                       "message": f"{key} ({sid} {g['id']}): {f['message']}"})
                if not e:
                    file_flags.append({"layer": "completeness", "field": "entry found",
                                       "message": f"{sid} {g['id']} (nodes {', '.join(g['nodes'][:6])}): a program could "
                                                  f"not be drafted; an entry may be missing from this file"})
                    continue
                if key in seen:
                    file_flags.append({"layer": "fill", "field": "authority",
                                       "message": f"{key} ({sid} {g['id']}): a second rule names the same program; kept once"})
                    continue
                seen.add(key)
                prog_reviews[key] = {"nodes": (b.get("rec") or {}).get("source_nodes"), "flags": list(b["flags"]),
                                     "spans": [v4run._span_rec(s) for s in (b.get("rec") or {}).get("used") or []]}
                entries.append(e)

        for g, dg in work:
            take(g, dg)
        if x.cfg["completeness"]:
            cited, aside = v4run.kept_nodes(built_doc), v4run.aside_nodes(part["groups"], built_doc)
            for tg in rp.targets(t, part["groups"], built_doc, cited, aside, config.MAX_TARGETED_PER_DOC, program_screen=True):
                tg["kind"] = "pa_program"
                dg = d5.draft_group(t, tg, part["routes"], x.call, x.ext, x.cfg, x.target, note=tg["targeted"])
                n0 = len(entries)
                take(tg, dg)
                x.targeted.append({"source_id": sid, "group": tg["id"], "nodes": tg["nodes"], "why": tg["targeted"],
                                   "programs": [e["authority"]["key"] for e in entries[n0:]],
                                   "none_because": dg.get("none_because"), "examples_shown": dg.get("examples_shown")})
        cov = c4.coverage_check(t, part["marks"], part["groups"], built_doc)
        cov += c4.residue_scan(t, v4run.kept_nodes(built_doc), v4run.aside_nodes(part["groups"], built_doc), program_screen=True)
        for f in cov:
            f["field"] = "entry found"
            f["message"] = f["message"] if f["message"].startswith(sid) else f"{sid}: {f['message']}"
        file_flags += cov + c4.page_check(t) + c4.reader_check(t)
        nd += [dict(c, source_id=sid) for c in part["cues"]]
        nd += [{"source_id": sid, "group": g["id"], "node": g["nodes"][0], "reason": "set aside as out of scope: "
                + (g.get("out_of_scope") or "no reason key")} for g in part["groups"] if not g.get("in_scope")]
        per_doc.append({"source_id": sid, "marks": part["marks"]["counts"], "groups": len(part["groups"]),
                        "reopened": part["reopened"], "tree": {"source": t.source, "hash": t.hash(), "unplaced": len(t.unplaced)},
                        "examples": {gid: v.get("examples") for gid, v in part["drafted"].items()},
                        "examples_shown": {gid: v.get("examples_shown") for gid, v in part["drafted"].items()}})
    d = {"description": "Original Medicare prior authorization programs, each a closed list, drafted one CMS document at "
                        "a time by the v5 pipeline; each in-scope concept is screened against the saved code lists.",
         "programs": entries, "screens": v3run.screens(entries)}
    as_draft(d, {})
    _, ff = v3run.v3checks.existing(d, f"{CMS_FILE}.json", [])
    file_flags += ff
    return as_draft(d, {"run_id": x.call.run_id, "models": models, "code": code_version(), "switches": x.cfg,
                        "documents": CMS_PROGRAM_DOCS, "per_document": per_doc, "program_reviews": prog_reviews,
                        "rule_reviews": {}, "file_flags": file_flags, "not_drafted": nd, "rules_clear": [],
                        "repairs": [], "targeted": x.targeted, "drafted_at": dt.datetime.now().isoformat(timespec="seconds")})


def run_target(target: str, x: Ctx, models: dict, parser: str) -> dict:
    if target == CMS_FILE:
        return run_programs(x, models, parser)
    return assemble(target, run_doc(target, x, parser), x, models)


# --- main ----------------------------------------------------------------------------------------------------------------

def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description="v5 ingestion run")
    ap.add_argument("targets", nargs="*")
    ap.add_argument("--set", default="dev", choices=["dev", "held_out"])
    ap.add_argument("--final", action="store_true", help="needed to run the held-out set (after the code is frozen)")
    ap.add_argument("--off", action="append", default=[], choices=sorted(config.SWITCHES), help="turn one switch off")
    ap.add_argument("--parser", default="pdftext", choices=["pdftext", "docling"])
    ap.add_argument("--run-id")
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--offline", action="store_true", help="only the response cache; no model call")
    ap.add_argument("--max-calls", type=int, default=800)
    ap.add_argument("--week-stop", type=float, default=cl.WEEK_STOP_USD)
    ap.add_argument("--nonce", default="")
    ap.add_argument("--freeze", metavar="ROUND")
    ap.add_argument("--freeze-note")
    ap.add_argument("--frozen", action="store_true")
    ap.add_argument("--estimate", action="store_true", help="cost of one development round, all on and each off")
    a = ap.parse_args(argv)
    if a.estimate:
        from kanini_context.ingest.v5 import estimate
        print(estimate.report())
        return 0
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
            print("refused: the code differs from kanini_context/eval/v5-freeze.json: " + ", ".join(changed))
            return 3
    cfg = config.make(a.off)
    run_id = a.run_id or dt.datetime.now().strftime("%Y%m%d-%H%M")
    out_dir = DRAFTS / f"v5-{run_id}"
    out_dir.mkdir(parents=True, exist_ok=True)
    state_f = out_dir / "_state.json"
    state = json.loads(state_f.read_text(encoding="utf-8")) if (a.resume and state_f.exists()) else {"done": [], "stopped": None}
    logf = (out_dir / "run.log").open("a", encoding="utf-8")

    def log(msg: str):
        print(msg, flush=True)
        logf.write(msg + "\n")
        logf.flush()

    ext = cl.Model(cl.EXTRACTOR, max_tokens=16000)
    chk = cl.Model(cl.CHECKER, max_tokens=6000)
    models = {"extractor": ext.describe(), "checker": chk.describe(), "parser": a.parser}
    if a.offline:
        cap = {"max_usd": 0.0}
    else:
        cap = cl.week_cap(a.week_stop)
        log(f"OpenRouter this week: ${cap['week_used']:.2f} used of the ${cap['week_stop']:.2f} stop; this run may add "
            f"${cap['room']:.2f} (v5 total so far ${cap['v5_total']:.2f})")
    log(f"run {run_id}: switches {cfg}; extractor {ext.id}, checker {chk.id} via {', '.join(cl.routes(ext.id))}; "
        f"zdr on, data collection denied")
    call = cl.Caller(run_id, max_usd=cap["max_usd"], max_calls=a.max_calls, nonce=a.nonce, offline=a.offline)
    todo = [t for t in (a.targets or targets(a.set)) if t not in state["done"]]
    try:
        for tgt in todo:
            log(f"{tgt}:")
            x = Ctx(call, ext, chk, log, cfg, tgt)
            d = run_target(tgt, x, models, a.parser)
            (out_dir / f"{tgt}.json").write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf-8")
            (out_dir / f"{tgt}.review.html").write_text(review.render(d), encoding="utf-8")
            rr = d["review"].get("rule_reviews") or {}
            log(f"  wrote {tgt}.json: {len(rr)} rules, {sum(1 for v in rr.values() if not v['flags'])} clear, "
                f"{len(d['review']['file_flags'])} file flags, {sum(1 for r in x.repairs if r['accepted'])} of "
                f"{len(x.repairs)} repairs kept")
            state["done"].append(tgt)
            state_f.write_text(json.dumps(state, indent=1), encoding="utf-8")
    except (cl.BudgetReached, cl.SpendStopped, leak.LeakError, ex.ExampleRefused, cl.ModelError) as e:
        state["stopped"] = f"{type(e).__name__}: {e}"
        state_f.write_text(json.dumps(state, indent=1), encoding="utf-8")
        log(f"stopped: {state['stopped']}")
        _summary(call, log, out_dir)
        return 2
    state["stopped"] = None
    state_f.write_text(json.dumps(state, indent=1), encoding="utf-8")
    _summary(call, log, out_dir)
    return 0


def _summary(call, log, out_dir: Path) -> None:
    s = call.summary()
    (out_dir / "_calls.json").write_text(json.dumps(s, indent=1), encoding="utf-8")
    log(f"calls: {sum(v['calls'] for v in s.values())} ({sum(v['new'] for v in s.values())} new); cost of the new calls "
        f"${sum(v['usd'] for v in s.values() if v['new']):.2f}")
    log(f"v5 spend total: OpenRouter ${cl.load_spend(cl.SPEND).get('openrouter_usd', 0):.2f}")


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
