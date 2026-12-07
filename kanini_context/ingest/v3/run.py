"""The v3 ingestion run: segment, label, fill, check, cross-check, and write draft rule files.

    python -m kanini_context.ingest.v3.run --dry-run                       # planned calls, tokens and cost; no model call
    python -m kanini_context.ingest.v3.run --run-id dev-r1                  # the development set, Opus as extractor
    python -m kanini_context.ingest.v3.run --run-id dev-r1 --resume         # carry on after a stop (cached calls are free)
    python -m kanini_context.ingest.v3.run --extractor sonnet --run-id dev-sonnet
    python -m kanini_context.ingest.v3.run --set held_out --final --run-id final-opus-1

Drafts go to kanini_context/ingest/drafts/v3-<run-id>/, status "draft", no approver; load.py refuses them. The spend
ledger is kanini_context/ingest/v3/spend.json. A run stops cleanly at --max-calls new calls, when the OpenRouter total
reaches --max-usd (default $40), or when OpenRouter answers 402; state is saved and the resume command printed.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path

from kanini_context.curation.checks import MANIFEST, RAW
from kanini_context.curation.pdftext import normalise, pages
from kanini_context.eval import golden
from kanini_context.ingest import compiler, leak, metadata
from kanini_context.ingest import scope as scope_list
from kanini_context.ingest.v3 import checks as v3checks
from kanini_context.ingest.v3 import client as cl
from kanini_context.ingest.v3 import fill, label as lab, quiz, readback
from kanini_context.ingest.v3 import segment as seg

ROOT = Path(__file__).resolve().parents[3]
DRAFTS = ROOT / "kanini_context" / "ingest" / "drafts"
CMS_PROGRAM_DOCS = ["cms-pa-program-stats", "cms-wiser-factsheet", "cms-asc-pa-demo", "cms-dmepos-ppa", "cms-irf-rcd"]
CMS_FILE = "cms-pa-programs"
CHECKER_EFFORT = "high"


def targets(set_name: str) -> list[str]:
    """Output files of a set: one per source, and the CMS program screen as one file."""
    return golden.split()[{"dev": "development", "held_out": "held_out"}[set_name]]


def docs_of(target: str) -> list[str]:
    return CMS_PROGRAM_DOCS if target == CMS_FILE else [target]


# --- models -------------------------------------------------------------------------------------------------------------

def resolve_models(extractor: str, offline_prices: bool = False, checker: str = "auto") -> tuple[cl.Model, cl.Model, dict]:
    """The extractor and the checker. Claude ids and prices come from OpenRouter's model list. GPT-5 mini runs on
    Azure when Azure is set up in .env, otherwise through OpenRouter (checker "auto"); "azure" or "openrouter"
    forces one."""
    info = {}
    ms = None

    def listed():
        nonlocal ms
        if ms is None:
            ms = cl.OpenRouter().models()
        return ms

    def gpt5mini() -> cl.Model:
        where = checker if checker != "auto" else ("azure" if _azure_ready() else "openrouter")
        if where == "azure":
            return cl.Model("azure", _azure_id(), cl.AZURE_PRICE, CHECKER_EFFORT, max_tokens=16000)
        m = cl.pick_checker(listed())
        if m is None:
            raise SystemExit(f"OpenRouter lists no {cl.CHECKER_OR} for this key, and Azure is not set up")
        return cl.Model("openrouter", m["id"], cl.price_of(m), CHECKER_EFFORT, max_tokens=16000)

    if extractor in ("opus", "sonnet"):
        m = cl.pick_model(listed(), extractor)
        if m is None:
            raise SystemExit(f"OpenRouter lists no {extractor} model for this key")
        ext = cl.Model("openrouter", m["id"], cl.price_of(m), None, max_tokens=8000)
        info["listed"] = {"id": m["id"], "price_per_million": {k: round(v * 1e6, 4) for k, v in cl.price_of(m).items()}}
    elif extractor == "gpt5mini":
        ext = gpt5mini()
    else:
        raise SystemExit(f"unknown extractor {extractor}")
    chk = gpt5mini()
    return ext, chk, info


def _azure_ready() -> bool:
    try:
        from propel import llm
    except Exception:
        return False
    return bool(getattr(llm, "AZURE", False))


def _azure_id() -> str:
    from propel import llm
    return llm.MODEL


# --- one document -------------------------------------------------------------------------------------------------------

def run_doc(sid: str, call: cl.Caller, ext: cl.Model, chk: cl.Model, log) -> dict:
    """Segment, label, second label, fill, build. Returns the document's parts for the file."""
    call.protected = [sid]
    doc = seg.segment(sid)
    log(f"  {sid}: {len(doc.pieces)} pieces")
    L = lab.label_doc(doc, call, ext)
    labels = L["labels"]
    log(f"    labelled: {L['coverage']['labelled_by_model']} by the model, {L['coverage']['labelled_by_code']} by code, "
        f"{len(L['coverage']['unlabelled'])} unlabelled, {L['coverage']['in_scope_candidates']} in-scope candidates")
    second = lab.second_label(doc, labels, call, chk)
    gs = fill.groups(doc, labels)
    filled: dict[str, dict] = {}
    for b in fill.fill_batches(gs, doc):
        out = lab.parse_json(call.chat(ext, fill.prompt(doc, b, labels),
                                       {"type": "json_schema", "json_schema": {"name": "fill", "strict": False,
                                                                                "schema": fill.fill_schema([g["kind"] for g in b])}}
                                       if ext.provider == "azure" else None, "fill")) or {}
        for r in out.get("rules") or []:
            if isinstance(r, dict) and r.get("group"):
                filled[r["group"]] = r
    log(f"    {len(gs)} rule groups, {len(filled)} filled")
    return {"doc": doc, "labels": L, "second": second, "groups": gs, "filled": filled}


def build_entry(sid: str, part: dict, flags_out: list) -> tuple[dict, list[dict]]:
    """The entry (metadata, rules, codes, not_drafted) and the per-rule build records."""
    doc, labels, gs, filled = part["doc"], part["labels"]["labels"], part["groups"], part["filled"]
    entry, mflags = compiler.entry_from_metadata(sid, metadata.compute(sid))
    a = entry["authority"]
    if not a.get("key"):   # not in the header: from the manifest id, in code, and flagged (no model writes it)
        a["key"] = f"{(a.get('issuer') or 'src').upper()}-{sid.upper()}"
        flags_out.append({"layer": "metadata", "field": "authority.key",
                          "message": f"authority.key {a['key']} is not stated in the document; set from the manifest id, the approver checks it"})
    if not a.get("citation"):
        a["citation"] = a.get("title") or MANIFEST[sid]["title"]
        flags_out.append({"layer": "metadata", "field": "authority.citation",
                          "message": "authority.citation is not stated as a citation; the document title is used"})
    for f in mflags:
        flags_out.append({"layer": "metadata", "field": f["field"], "message": f"{f['field']}: {f['note']}"})
    if not (entry.get("edition") or {}).get("quote"):
        flags_out.append({"layer": "metadata", "field": "edition.valid_from", "message": "the edition date could not be computed"})
    built, n = [], {}
    for g in gs:
        f = filled.get(g["id"])
        if f is None:
            built.append({"rule": None, "group": g, "flags": fill.Flags([{"layer": "fill", "message": "the model gave no template for this group"}]),
                          "spans": {}})
            continue
        built += fill.build_rules(doc, g, f, labels, entry, n)
    for b in built:   # a timeframe the scope list rules out (not for a Part B drug) is set aside, not drafted
        r = b.get("rule")
        if r and r["rule_kind"] == "decision_timeframe" and r["subject"] != {"value_set": "vs:all-drugs"}:
            why = scope_list.rule_out_of_scope(r)
            b["set_aside"] = scope_list.reason_text(why) if why else "a decision timeframe that is not for a Part B drug"
            b["rule"] = None
    rules = [b["rule"] for b in built if b.get("rule")]
    entry["rules"] = rules
    cl_ = fill.code_list(doc)
    if cl_:
        entry["codes"] = [{"code": c["code"], "display": c.get("display") or "", "item_type": "drug"} for c in cl_["list"]]
        entry["codes_valid_from"] = (entry.get("edition") or {}).get("valid_from")
        entry["codes_locator"] = {"page": cl_["page"], **{k: cl_[k] for k in ("section", "item") if cl_.get(k)}}
        entry["codes_quote"] = cl_["quote"]
        entry["codes_note"] = f"In-scope codes of the code-list table {cl_['piece']}, matched by code (not by the model)."
    drafted = {c["code"].split("|", 1)[1] for c in entry.get("codes", [])} | \
        {v.split("|", 1)[1] for r in rules for v in r["subject"].values() if isinstance(v, str) and "|" in v}
    other = fill.other_codes(doc, rules, drafted)
    if other:
        entry["not_drafted"] = {"reason": "On the cited pages but outside the scope list (ingest/scope.json): other drugs "
                                          "and services.", "codes": other}
    return entry, built


def cross_check(doc: seg.Doc, built: list[dict], call: cl.Caller, chk: cl.Model) -> None:
    for b in built:
        r = b.get("rule")
        if not r:
            continue
        pcs = b["group"]["context"] + b["group"]["pieces"]
        b["readback"] = readback.check(doc, r, pcs, call, chk)
        b["quiz"] = quiz.check(doc, r, pcs, call, chk)


def review_record(doc: seg.Doc, b: dict, labels: dict, second: dict, by_rule: dict) -> dict:
    r = b["rule"]
    g = b["group"]
    flags = list(b["flags"])
    flags += by_rule.get(r["rule_key"], [])
    flags += v3checks.kind_from_wording(doc, r, g["pieces"])
    for pid in g["pieces"]:
        s = second.get(pid)
        if s and not s["agree"]:
            flags.append({"layer": "second_label", "message": f"{pid}: the second labeller disagrees ({s['why']})"})
        for q in labels[pid].get("qualifiers_not_found") or []:
            flags.append({"layer": "qualifier", "message": f"{pid}: a qualifier the labeller named is not in the text: {q!r}"})
    for x in (readback.flag(b["readback"]) if b.get("readback") else None, quiz.flag(b["quiz"]) if b.get("quiz") else None):
        if x:
            flags.append(x)
    spans = [{k: s[k] for k in ("unit", "start", "end", "text", "page") if k in s} | ({"other": s["other"]} if s.get("other") else {})
             for s in (b.get("spans") or {}).get("used", [])]
    return {"flags": [f for f in flags if not f.get("soft")],
            "notes": [f for f in flags if f.get("soft")] + v3checks.related_rule_flags(r, doc, g["pieces"]),
            "group": g["id"], "kind": g["kind"], "about": g["about"], "pieces": g["pieces"], "context": g["context"],
            "spans": spans, "labels": {pid: {k: labels[pid].get(k) for k in ("about", "type", "continues")} |
                                       {"qualifiers": [q["text"] for q in labels[pid].get("qualifiers") or []]} for pid in g["pieces"]},
            "second_label": {pid: second.get(pid) for pid in g["pieces"]},
            "readback": b.get("readback"), "quiz": b.get("quiz"), "compiler_notes": b.get("notes") or []}


def as_draft(d: dict, review: dict) -> dict:
    d["extracted_by"] = "ingestion_agent"
    d["review"] = {"status": "draft", "pipeline": "v3", **review}
    return d


def run_target(target: str, call: cl.Caller, ext: cl.Model, chk: cl.Model, log, models: dict) -> dict:
    if target == CMS_FILE:
        return run_programs(call, ext, chk, log, models)
    sid = target
    part = run_doc(sid, call, ext, chk, log)
    doc, labels, second = part["doc"], part["labels"]["labels"], part["second"]
    file_flags: list[dict] = []
    entry, built = build_entry(sid, part, file_flags)
    cross_check(doc, built, call, chk)
    keys = [b["rule"]["rule_key"] for b in built if b.get("rule")]
    nd = lab.not_drafted(doc, labels)
    d = as_draft(dict(entry), {})
    by_rule, ff = v3checks.existing(d, f"{sid}.json", keys)
    file_flags += ff
    file_flags += v3checks.completeness(doc, labels, built, nd)
    for b in built:
        if b.get("set_aside"):
            g = b["group"]
            nd.append({"piece": g["pieces"][0], "pieces": g["pieces"], "page": doc.units[g["pieces"][0]]["page"],
                       "type": g["kind"], "about": g["about"], "text": doc.units[g["pieces"][0]]["text"][:300],
                       "reason": f"drafted, then set aside by the scope list: {b['set_aside']}", "labelled_by": "model"})
            continue
        if not b.get("rule"):
            g = b["group"]
            file_flags.append({"layer": "completeness", "subject": ", ".join(g["about"]), "field": "found",
                               "message": f"group {g['id']} ({g['kind']} about {', '.join(g['about'])}; pieces "
                                          f"{', '.join(g['pieces'])}) could not be drafted: "
                                          + "; ".join(f["message"] for f in b["flags"])[:600]})
    rr = {b["rule"]["rule_key"]: review_record(doc, b, labels, second, by_rule) for b in built if b.get("rule")}
    for pid in part["labels"]["coverage"]["unlabelled"]:
        file_flags.append({"layer": "label", "field": "found", "message": f"{pid} has no valid label after two asks"})
    review = {"run_id": call.run_id, "models": models, "code": golden.pipeline_version(),
              "segmenter": seg.SEGMENTER_VERSION, "pieces_hash": seg.piece_hash(doc),
              "coverage": part["labels"]["coverage"], "label_problems": part["labels"]["problems"],
              "rule_reviews": rr, "file_flags": file_flags, "not_drafted": nd,
              "rules_clear": sorted(k for k, v in rr.items() if not v["flags"]),
              "drafted_at": dt.datetime.now().isoformat(timespec="seconds")}
    return as_draft(d, review)


# --- the CMS program screen -----------------------------------------------------------------------------------------------

def screens(entries: list[dict]) -> list[dict]:
    out = []
    lists = sorted({e["codes_source_id"] for e in entries if e.get("codes_source_id")})
    for key, c in scope_list.CONCEPTS.items():
        codes = [x.split("|", 1)[1] for x in c["codes"]]
        on = [(code, x) for x in lists for code in codes
              if any(re.search(rf"(?<![A-Z0-9]){code}(?![0-9])", normalise(t)) for t in pages(MANIFEST[x]["file"]))]
        finding = (f"Draft finding for the approver: none of the codes of {c['label']} ({', '.join(codes)}) is on the saved "
                   f"code lists ({', '.join(lists) or 'none'}); the programs without a code list are screened by their "
                   f"list quote." if not on else f"Draft finding: {', '.join(f'{a} on {b}' for a, b in on)}; not screened out.")
        out.append({"concept": key, "finding": finding, "rule_key_prefix": f"kc:rule/{key}/no-pa"})
    return out


PROGRAM_FIELD = {"name": "authority", "places": "bindings", "start": "edition.valid_from", "end": "edition.valid_from",
                 "covers": "authority"}


def run_programs(call: cl.Caller, ext: cl.Model, chk: cl.Model, log, models: dict) -> dict:
    entries, file_flags, per_doc, nd = [], [], [], []
    for sid in CMS_PROGRAM_DOCS:
        part = run_doc(sid, call, ext, chk, log)
        doc, labels, second = part["doc"], part["labels"]["labels"], part["second"]
        seen = set()
        for g in part["groups"]:
            f = part["filled"].get(g["id"])
            if f is None or g["kind"] != "pa_program":
                if g["kind"] != "pa_program":
                    nd.append({"source_id": sid, "group": g["id"], "pieces": g["pieces"], "reason":
                               f"a {g['kind']} statement on the program screen; only programs are drafted here"})
                else:
                    file_flags.append({"layer": "fill", "field": "entry found", "message": f"{sid} {g['id']}: no template"})
                continue
            res = fill.build_rules(doc, g, f, labels, {}, {})[0]
            e = res.get("program")
            key = e["authority"]["key"] if e else f"{sid}:{g['id']}"
            for x in res["flags"]:
                slot = x["message"].split(":")[0].strip()
                file_flags.append({"layer": x["layer"], "field": PROGRAM_FIELD.get(slot, "authority"),
                                   "message": f"{key} ({sid} {g['id']}): {x['message']}"})
            for pid in g["pieces"]:
                s = second.get(pid)
                if s and not s["agree"]:
                    file_flags.append({"layer": "second_label", "field": "authority",
                                       "message": f"{key} ({sid} {pid}): the second labeller disagrees ({s['why']})"})
            if not e:   # a program the document describes that could not be drafted: the approver must see it
                file_flags.append({"layer": "completeness", "field": "entry found",
                                   "message": f"{sid} {g['id']} (pieces {', '.join(g['pieces'])}): a program could not be "
                                              f"drafted; an entry may be missing from this file"})
                continue
            if key in seen:
                file_flags.append({"layer": "fill", "field": "authority",
                                   "message": f"{key} ({sid} {g['id']}): a second group names the same program; kept once"})
                continue
            seen.add(key)
            e["_review"] = {"pieces": g["pieces"], "spans": [{k: s[k] for k in ("unit", "start", "end", "text", "page")}
                                                            for s in res["spans"].get("used", [])]}
            entries.append(e)
        per_doc.append({"source_id": sid, "coverage": part["labels"]["coverage"], "groups": len(part["groups"]),
                        "label_problems": part["labels"]["problems"]})
        nd += [dict(x, source_id=sid) for x in lab.not_drafted(doc, labels) if x.get("about") != ["none"]]
    prog_reviews = {e["authority"]["key"]: e.pop("_review") for e in entries}
    d = {"description": "Original Medicare prior authorization programs, each a closed list, drafted one CMS document at "
                        "a time by the v3 pipeline; each in-scope concept is screened against the saved code lists.",
         "programs": entries, "screens": screens(entries)}
    as_draft(d, {})
    _, ff = v3checks.existing(d, f"{CMS_FILE}.json", [])
    file_flags += ff
    review = {"run_id": call.run_id, "models": models, "code": golden.pipeline_version(), "segmenter": seg.SEGMENTER_VERSION,
              "documents": CMS_PROGRAM_DOCS, "per_document": per_doc, "program_reviews": prog_reviews,
              "rule_reviews": {}, "file_flags": file_flags, "not_drafted": nd,
              "drafted_at": dt.datetime.now().isoformat(timespec="seconds")}
    return as_draft(d, review)


# --- the dry run --------------------------------------------------------------------------------------------------------

def _tokens(messages: list[dict], claude: bool) -> int:
    try:
        import litellm
        from propel.llm import TOKEN_MODEL
        n = litellm.token_counter(model=TOKEN_MODEL, messages=messages)
    except Exception:
        n = sum(len(m["content"]) for m in messages) // 4
    return int(n * 1.15) if claude else n   # Claude's tokenizer counts about 15% more than the GPT one


def guess_labels(doc: seg.Doc) -> dict:
    """For the dry run only: a code guess at which pieces the model will pick, so the fill and cross-check prompts can
    be built and counted. Never used in a live run."""
    words = [w for c in scope_list.CONCEPTS.values() for w in c["words"] + c["indication_words"]] + \
        [c for c in scope_list.CODES] + [r"Part B drug", r"emergen\w+ or urgent", r"prior authori[sz]ation program",
                                         r"pre-claim review", r"expedited"]
    out = {}
    for p in doc.pieces:
        t = p["text"] + " " + " ".join(a["text"] for a in p.get("attached") or [] if a["kind"] == "codes")
        hit = any(re.search(w, t, re.I) for w in words)
        if p.get("labelled_by") == "code" or not hit:
            out[p["id"]] = {"about": ["none"], "type": "other", "qualifiers": [], "continues": None}
            continue
        if lab.is_program_doc(doc.sid):
            about, typ = [lab.CMS_PROGRAM_ITEM], "approval_required"
        elif re.search(r"\b\d+ hours\b|calendar days", t):
            about, typ = ["vs:all-drugs"], "decision_timeframe"
        elif re.search(r"emergen", t, re.I):
            about, typ = ["vs:all-items"], "exemption"
        elif re.search(r"prior authori", t, re.I):
            about, typ = ["HCPCS|J1439"], "approval_required"
        else:
            about, typ = ["esa-ckd-nd"], "coverage_criteria"
        out[p["id"]] = {"about": about, "type": typ, "qualifiers": [], "continues": None}
    return out


OUT_PER = {"label": 40, "second-label": 30, "fill": 450, "readback": 80, "quiz": 220}   # output tokens per piece / group / rule
REASONING_FACTOR = 4   # GPT-5 mini with reasoning effort high: reasoning tokens are billed as output


def plan_doc(sid: str, claude_ext: bool) -> dict:
    doc = seg.segment(sid)
    rows = {}

    def add(part, who, msgs, out_tokens):
        r = rows.setdefault((part, who), {"calls": 0, "in": 0, "out": 0})
        r["calls"] += 1
        r["in"] += _tokens(msgs, claude_ext and who == "extractor")
        r["out"] += out_tokens

    for b in lab.batches(lab.to_label(doc)):
        add("label", "extractor", lab.prompt(doc, b), OUT_PER["label"] * len(b))
    g_labels = guess_labels(doc)
    cand = [doc.units[i] for i in lab.candidates(doc, g_labels)]
    for b in lab.batches(cand):
        add("second-label", "checker", lab.prompt(doc, b, "second"), OUT_PER["second-label"] * len(b))
    gs = fill.groups(doc, g_labels)
    for b in fill.fill_batches(gs, doc):
        add("fill", "extractor", fill.prompt(doc, b, g_labels), OUT_PER["fill"] * len(b))
    if not lab.is_program_doc(sid):
        for g in gs:
            src = readback.source_text(doc, g["context"] + g["pieces"])
            add("readback", "checker", [{"role": "system", "content": readback.SYSTEM}, {"role": "user", "content": src + " " * 300}],
                OUT_PER["readback"])
            add("quiz", "checker", [{"role": "system", "content": quiz.SYSTEM}, {"role": "user", "content": src + " " * 2400}],
                OUT_PER["quiz"])
    return {"pieces": len(doc.pieces), "candidates_guess": len(cand), "groups_guess": len(gs), "rows": rows}


def cost(rows: dict, ext: dict, chk: dict) -> dict:
    out = {"extractor": 0.0, "checker": 0.0}
    for (part, who), r in rows.items():
        p = ext if who == "extractor" else chk
        o = r["out"] * (REASONING_FACTOR if p.get("reasoning") else 1)
        out[who] += r["in"] * p["in"] + o * p["out"]
    return out


def dry_run(set_name: str, extractors: list[str]) -> dict:
    orr = cl.OpenRouter()
    listed = orr.models()
    prices = {}
    for fam in ("opus", "sonnet"):
        m = cl.pick_model(listed, fam)
        prices[fam] = {"id": m["id"], **cl.price_of(m)} if m else None
    prices["gpt5mini"] = {"id": _azure_id(), **cl.AZURE_PRICE, "reasoning": True}
    chk = prices["gpt5mini"]
    per_source = {}
    for t in targets(set_name):
        rows: dict = {}
        info = {"pieces": 0, "candidates_guess": 0, "groups_guess": 0}
        for sid in docs_of(t):
            p = plan_doc(sid, True)
            for k in info:
                info[k] += p[k]
            for key, r in p["rows"].items():
                x = rows.setdefault(key, {"calls": 0, "in": 0, "out": 0})
                for k in x:
                    x[k] += r[k]
        per_source[t] = {**info, "rows": {f"{a}/{b}": v for (a, b), v in rows.items()},
                         "usd": {e: cost(rows, prices[e], chk) for e in extractors if prices.get(e)}}
    return {"set": set_name, "models": prices, "per_source": per_source}


def held_out_pages() -> dict:
    """Page counts of the held-out documents, for scaling the estimate (the page text is not read)."""
    import pdfplumber
    out = {}
    for sid in golden.split()["held_out"]:
        f = RAW / MANIFEST[sid]["file"]
        with pdfplumber.open(f) as pdf:
            out[sid] = len(pdf.pages)
    return out


# --- command line -------------------------------------------------------------------------------------------------------

def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description="v3 ingestion run")
    ap.add_argument("targets", nargs="*", help="output files (source ids, or cms-pa-programs); default: the whole set")
    ap.add_argument("--set", default="dev", choices=["dev", "held_out"])
    ap.add_argument("--final", action="store_true", help="needed to run the held-out set (after the code is frozen)")
    ap.add_argument("--extractor", default="opus", choices=["opus", "sonnet", "gpt5mini"])
    ap.add_argument("--checker", default="gpt5mini", choices=["gpt5mini"])
    ap.add_argument("--checker-on", default="auto", choices=["auto", "azure", "openrouter"],
                    help="where GPT-5 mini runs: Azure if set up, else OpenRouter (auto)")
    ap.add_argument("--run-id")
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--max-calls", type=int, default=150)
    ap.add_argument("--max-usd", type=float, default=cl.DEFAULT_CAP_USD)
    ap.add_argument("--nonce", default="", help="a different nonce bypasses the response cache (stability runs)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)

    if a.set == "held_out" and not a.final:
        print("The held-out set runs only with --final, once the code is frozen.")
        return 3
    if a.dry_run:
        res = dry_run(a.set, ["opus", "sonnet", "gpt5mini"])
        if a.json:
            print(json.dumps(res, indent=1))
        else:
            print_dry(res)
        return 0

    run_id = a.run_id or dt.datetime.now().strftime("%Y%m%d-%H%M")
    out_dir = DRAFTS / f"v3-{run_id}"
    out_dir.mkdir(parents=True, exist_ok=True)
    state_f = out_dir / "_state.json"
    state = json.loads(state_f.read_text(encoding="utf-8")) if (a.resume and state_f.exists()) else {"done": [], "stopped": None}
    logf = (out_dir / "run.log").open("a", encoding="utf-8")

    def log(msg: str):
        print(msg, flush=True)
        logf.write(msg + "\n")
        logf.flush()

    o = cl.OpenRouter()
    if a.extractor in ("opus", "sonnet"):
        ks = o.key_status()
        log(f"OpenRouter key: limit {ks.get('limit')}, used {ks.get('usage')}, remaining {ks.get('limit_remaining')}")
    ext, chk, info = resolve_models(a.extractor, checker=a.checker_on)
    models = {"extractor": ext.describe(), "checker": chk.describe(), **info}
    log(f"run {run_id}: extractor {ext.provider}:{ext.id}, checker {chk.provider}:{chk.id} (effort {chk.effort})")
    spend = cl.load_spend()
    log(f"spend so far: OpenRouter ${spend['openrouter_usd']:.2f} of the ${a.max_usd:.2f} cap, Azure ${spend['azure_usd']:.2f}")
    call = cl.Caller(run_id, max_calls=a.max_calls, max_usd=a.max_usd, nonce=a.nonce)
    todo = [t for t in (a.targets or targets(a.set)) if t not in state["done"]]
    resume = (f"python -m kanini_context.ingest.v3.run --run-id {run_id} --resume --extractor {a.extractor} --set {a.set}"
              + (" --final" if a.final else "") + (f" --nonce {a.nonce}" if a.nonce else "") + (" " + " ".join(a.targets) if a.targets else ""))
    try:
        for t in todo:
            log(f"{t}:")
            d = run_target(t, call, ext, chk, log, models)
            (out_dir / f"{t}.json").write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf-8")
            rr = d["review"].get("rule_reviews") or {}
            log(f"  wrote {t}.json: {len(rr)} rules, {sum(1 for v in rr.values() if not v['flags'])} clear, "
                f"{len(d['review']['file_flags'])} file flags")
            state["done"].append(t)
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


def _summary(call: cl.Caller, log, out_dir: Path) -> None:
    s = call.summary()
    (out_dir / "_calls.json").write_text(json.dumps(s, indent=1), encoding="utf-8")
    tot = sum(v["usd"] for v in s.values() if True)
    new = sum(v["new"] for v in s.values())
    log(f"calls: {sum(v['calls'] for v in s.values())} ({new} new); cost of the new calls ${sum(v['usd'] for v in s.values() if v['new']):.2f}"
        f" (all, cached included: ${tot:.2f})")
    sp = cl.load_spend()
    log(f"spend total: OpenRouter ${sp['openrouter_usd']:.2f}, Azure ${sp['azure_usd']:.2f}")


def print_dry(res: dict) -> None:
    m = res["models"]
    print(f"Dry run, {res['set']} set. No model was called.")
    for k in ("opus", "sonnet"):
        if m.get(k):
            print(f"  {k}: {m[k]['id']}, ${m[k]['in'] * 1e6:.2f} per million input tokens, ${m[k]['out'] * 1e6:.2f} per million output")
    print(f"  checker: GPT-5 mini (Azure), $0.25 / $2.00 per million, reasoning effort high")
    tot = {}
    for t, v in res["per_source"].items():
        print(f"\n{t}: {v['pieces']} pieces, about {v['candidates_guess']} candidates, {v['groups_guess']} rule groups (guessed by code)")
        for part, r in v["rows"].items():
            print(f"    {part:<26} {r['calls']:>3} calls  {r['in']:>8,} in  {r['out']:>7,} out (estimated)")
        for e, u in v["usd"].items():
            print(f"    with {e:<8} extractor ${u['extractor']:.2f} + checker ${u['checker']:.2f}")
            x = tot.setdefault(e, {"extractor": 0.0, "checker": 0.0})
            x["extractor"] += u["extractor"]
            x["checker"] += u["checker"]
    print("\nTotal per run of the set:")
    for e, u in tot.items():
        print(f"  {e:<8} extractor ${u['extractor']:.2f} + checker ${u['checker']:.2f} = ${u['extractor'] + u['checker']:.2f}")


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
