"""Cost estimate of one v5 development round (nine targets), all switches on and each switch off. No model call.

The counts come from v4's last development drafts (stability 7 for six targets, the first held-out run for the three
that joined development): groups drafted, rules checked, rules with findings the repair loop would send back, and the
completeness flags that would trigger a targeted draft. The prompt sizes are v5's real prompts on those groups. The
prices are the listed OpenRouter prices; v4's measured cost per call is shown next to it as a check.
"""
from __future__ import annotations

import json
from pathlib import Path

from kanini_context.ingest.v3 import run as v3run
from kanini_context.ingest.v4 import draft as dr, mark as mk, tree as tr
from kanini_context.ingest.v4 import run as v4run
from kanini_context.ingest.v5 import client as cl, config, draft as d5, repair as rp

ROOT = Path(__file__).resolve().parents[3]
V4_DRAFTS = ROOT.parent / "kanini-context-prototype-v4" / "kanini_context" / "ingest" / "drafts"
DRAFT_OUT, REPAIR_OUT, CHECK_IN, CHECK_OUT = 1300, 2000, 3500, 900   # tokens; v4's measured draft output is 1,270
ROUNDS = 1.4   # repair rounds per repaired rule (a second round only when the first is not kept)
V4_ROUND_USD = 4.24   # v4 stability 7 plus held-out 1: the same nine targets, measured


def _tok(text: str) -> int:
    return int(len(text) / 4 * 1.15)


def _source(target: str) -> Path:
    for run in ("v4-dev-stab7", "v4-held-1"):
        p = V4_DRAFTS / run / f"{target}.json"
        if p.exists():
            return p
    raise FileNotFoundError(target)


def counts() -> dict:
    """Per target: documents, groups, rules, rules with repairable findings, targeted drafts."""
    out = {}
    for tgt in v4run.targets("dev") if False else json.loads((ROOT / "kanini_context" / "eval" / "split.json").read_text(encoding="utf-8"))["development"]:
        d = json.loads(_source(tgt).read_text(encoding="utf-8"))
        rv = d["review"]
        if tgt == v3run.CMS_FILE:
            docs = []
            for pd in rv["per_document"]:
                t = tr.build(pd["source_id"], "pdftext")
                docs.append({"sid": pd["source_id"], "tree": t, "groups": [], "n_groups": pd["groups"],
                             "targeted": min(config.MAX_TARGETED_PER_DOC,
                                             sum(1 for f in rv["file_flags"] if f.get("layer") == "completeness"
                                                 and f["message"].startswith(pd["source_id"])))})
            out[tgt] = {"docs": docs, "rules": 0, "repair": 0}
            continue
        t = tr.build(tgt, "pdftext")
        groups = [g for g in rv["marks"]["groups"]]
        rr = rv["rule_reviews"]
        cited = set()
        for v in rr.values():
            cited |= set(v.get("source_nodes") or []) | {s.get("unit") for s in v.get("spans") or []}
        aside = {n for g in groups if not g.get("in_scope") for n in g["nodes"]}
        rejected = [{"group": {"id": x["group"]}, "rejected": True} for x in rv["not_drafted"]
                    if str(x.get("reason", "")).startswith("drafted, then")]
        tg = rp.targets(t, groups, rejected, cited, aside, config.MAX_TARGETED_PER_DOC)
        out[tgt] = {"docs": [{"sid": tgt, "tree": t, "groups": [g for g in groups if g.get("in_scope")],
                              "n_groups": sum(1 for g in groups if g.get("in_scope")), "targeted": len(tg)}],
                    "rules": len(rr), "repair": sum(1 for v in rr.values() if rp.findings(v["flags"]))}
    return out


def one(cfg: dict, C: dict) -> dict:
    P = cl.PRICES
    o, s = P[cl.EXTRACTOR], P[cl.CHECKER]
    tot = {"mark": 0.0, "draft": 0.0, "check": 0.0, "repair": 0.0, "targeted": 0.0}
    calls = {k: 0 for k in tot}
    for tgt, c in C.items():
        for doc in c["docs"]:
            t = doc["tree"]
            doc_tok = _tok(tr.render(t))
            ids = mk.leaf_ids(t)
            tot["mark"] += doc_tok * o["cache_write"] + _tok(mk.MARK_TASK + ", ".join(ids)) * o["in"] + len(ids) * 18 * o["out"]
            calls["mark"] += 1
            routes = dr.route_list(t)
            gs = doc["groups"] or [{"id": "g", "nodes": ids[:5], "kind": "pa_program", "about": "x"}] * doc["n_groups"]
            for g in gs:
                tk, _ = d5.task(t, g, routes, cfg, tgt)
                tot["draft"] += doc_tok * o["cache_read"] + _tok(tk) * o["in"] + DRAFT_OUT * o["out"]
                calls["draft"] += 1
            avg_task = (sum(_tok(d5.task(t, g, routes, cfg, tgt)[0]) for g in gs) / len(gs)) if gs else 6000
            if cfg["completeness"] and doc["targeted"]:
                n = doc["targeted"]
                tot["targeted"] += n * (doc_tok * o["cache_read"] + avg_task * o["in"] + DRAFT_OUT * o["out"])
                tot["targeted"] += n * 1.3 * (CHECK_IN * s["in"] + CHECK_OUT * s["out"])
                calls["targeted"] += n
        tot["check"] += c["rules"] * (CHECK_IN * s["in"] + CHECK_OUT * s["out"])
        calls["check"] += c["rules"]
        if cfg["repair"] and c["repair"]:
            doc_tok = _tok(tr.render(c["docs"][0]["tree"]))
            per = (doc_tok * o["cache_read"] + 4500 * o["in"] + REPAIR_OUT * o["out"]
                   + CHECK_IN * s["in"] + CHECK_OUT * s["out"])
            tot["repair"] += doc_tok * o["cache_write"] + c["repair"] * ROUNDS * per   # the document cache written again
            calls["repair"] += round(c["repair"] * ROUNDS)
    tot["total"] = sum(tot.values())
    return {"usd": {k: round(v, 2) for k, v in tot.items()}, "calls": calls}


def report() -> str:
    C = counts()
    lines = ["Counts from v4's last development drafts (per round): "
             + f"{sum(len(c['docs']) for c in C.values())} documents, "
             + f"{sum(d['n_groups'] for c in C.values() for d in c['docs'])} groups drafted, "
             + f"{sum(c['rules'] for c in C.values())} rules checked, "
             + f"{sum(c['repair'] for c in C.values())} rules with findings the repair loop sends back, "
             + f"{sum(d['targeted'] for c in C.values() for d in c['docs'])} targeted drafts.", ""]
    allon = one(config.make(), C)
    v4like = one(config.make(list(config.SWITCHES)), C)["usd"]["total"]
    f = V4_ROUND_USD / v4like
    lines.append("| Switches | Mark | Draft | Check | Repair | Targeted | Total, run on its own | New cost after an all-on run |")
    lines.append("|---|---|---|---|---|---|---|---|")
    rows = [("all on", allon, allon["usd"]["total"])]
    for k in config.SWITCHES:
        e = one(config.make([k]), C)
        # what a switch-off run adds when the all-on run is cached: marking is the same prompt; with repair or
        # completeness off, every call is one the all-on run already made
        if k in ("repair", "completeness"):
            new = 0.0
        else:
            new = e["usd"]["total"] - e["usd"]["mark"]
        rows.append((f"{k} off", e, new))
    for name, e, new in rows:
        u = e["usd"]
        lines.append(f"| {name} | ${u['mark']:.2f} | ${u['draft']:.2f} | ${u['check']:.2f} | ${u['repair']:.2f} | "
                     f"${u['targeted']:.2f} | ${u['total']:.2f} | ${new:.2f} |")
    ablate = allon["usd"]["total"] + sum(r[2] for r in rows[1:])
    lines += ["", f"One round with all five ablations, sharing the cache: about ${ablate:.2f}.",
              f"Check: the same formula with every switch off (v4's calls) gives ${v4like:.2f}; v4 measured "
              f"${V4_ROUND_USD:.2f} on the same nine targets (factor {f:.2f}). Scaled by that factor: all on "
              f"${allon['usd']['total'] * f:.2f}, a round with all ablations ${ablate * f:.2f}.",
              "Not built: " + "; ".join(f"{k} ({v})" for k, v in config.NOT_BUILT.items())]
    return "\n".join(lines)


if __name__ == "__main__":
    print(report())
