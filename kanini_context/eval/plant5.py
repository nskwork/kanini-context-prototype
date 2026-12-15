"""Planted-error calibration for v5: the planted copies and clean approved rules of plant.py, through v5's checks,
the Sonnet checker and the proof gate, with v5's client (its own cache, spend file and week stop).

    python -m kanini_context.eval.plant5 --list
    python -m kanini_context.eval.plant5 --run [--run-id ID] [--offline]

The copies are regenerated from the development approved files (split.json, nine targets) by plant.planted() and
plant.clean(); this file adds no kind of mistake. Each rule goes through plant.check_one, with v5's two changes to the
checks, exactly as run.check_rule applies them: the route check follows guide line 3 (checks5.route_check in place of
v4's), the guide line 5 check and the threshold check (checks5) are added, and the checker gets the six field guide
lines (checker.ask in place of breaker.ask). The leak guard is set as in plant.calibrate:
every development and held-out source protected, and only the one rule under check allowed (the calibration exception
approved on 10 December 2026). This file is measurement code, outside the frozen pipeline files.
"""
from __future__ import annotations

import argparse
import contextlib
import datetime as dt
import json
import sys
from collections import Counter, defaultdict

from kanini_context.eval import plant
from kanini_context.eval.plant import ROOT

CHECKER_MAX_TOKENS = 6000   # as run.py's checker


@contextlib.contextmanager
def v5_checks():
    """plant.check_one calls v4's route check and v4's checker; for the length of one check they are v5's: the route
    check of guide line 3 and the checker call that carries the six field guide lines."""
    from kanini_context.ingest.v4 import breaker, checks as c4
    from kanini_context.ingest.v5 import checker, checks5 as c5
    old_route, old_ask = c4.route_check, breaker.ask
    c4.route_check, breaker.ask = c5.route_check, checker.ask
    try:
        yield
    finally:
        c4.route_check, breaker.ask = old_route, old_ask


def check_one5(item: dict, call, chk) -> dict:
    from kanini_context.ingest.v4 import tree as tr
    from kanini_context.ingest.v5 import checks5 as c5
    with v5_checks():
        row = plant.check_one(item, call, chk)
    t = tr.build(item["source_id"])
    r = dict(item["rule"], rule_key=item["base_key"])
    rec = {"source_nodes": row["cited"]}
    g5 = (c5.consider_list_check(t, r, rec) + c5.threshold_check(t, r, rec)) if row["passage"] == "matched" else []
    row["code_flags"] = row["code_flags"] + g5
    row["flagged"] = bool(row["code_flags"] or row["proven"])
    return row


def calibrate(run_id: str | None, offline: bool = False) -> int:
    from kanini_context.eval.golden import split
    from kanini_context.ingest.v4 import leakguard
    from kanini_context.ingest.v5 import client as cl
    from kanini_context.ingest.v5.run import code_version
    run_id = run_id or f"plant5-sonnet-{dt.datetime.now():%Y%m%d-%H%M}"
    cap = cl.week_cap()
    print(f"OpenRouter this week: ${cap['week_used']:.2f} used; this run may add ${cap['room']:.2f}")
    call = cl.Caller(run_id, max_usd=cap["max_usd"], max_calls=400, offline=offline)
    chk = cl.Model(cl.CHECKER, max_tokens=CHECKER_MAX_TOKENS)
    sp = split()
    guarded = sorted(set(sp["development"]) | set(sp["held_out"]))
    approved = {r["rule_key"]: r for _, r in plant.approved_rules()}
    rows = []
    for item in plant.clean() + plant.planted():
        call.protected = list(guarded)
        call.allow = leakguard.rule_prints(approved[item["base_key"]])
        rows.append(check_one5(item, call, chk))
    by = defaultdict(lambda: {"n": 0, "flagged": 0, "by_code": 0, "by_checker": 0})
    for r in rows:
        b = by[r["kind"]]
        b["n"] += 1
        b["flagged"] += r["flagged"]
        b["by_code"] += bool(r["code_flags"])
        b["by_checker"] += bool(r["proven"])
    spent = sum(v["usd"] for v in call.summary().values() if v["new"])
    layers = Counter(f.get("layer") for r in rows if r["kind"] == "clean" for f in r["code_flags"])
    out = {"run_id": run_id, "checker": chk.describe(), "code": code_version(), "kinds": dict(by), "rows": rows,
           "clean_code_flag_layers": dict(layers), "cost_usd": round(spent, 4),
           "at": dt.datetime.now().isoformat(timespec="seconds")}
    lines = [f"# Planted-error calibration, v5 ({run_id})", "", f"Checker {chk.id}. Code {out['code']['code_hash']}.", "",
             "| Kind | Rules | Flagged | Rate | By code checks | By the checker (proven) |", "|---|---|---|---|---|---|"]
    for k in ["clean"] + plant.KINDS:
        if k in by:
            b = by[k]
            lines.append(f"| {k} | {b['n']} | {b['flagged']} | {b['flagged'] / b['n']:.0%} | {b['by_code']} | {b['by_checker']} |")
    pl = [r for r in rows if r["kind"] != "clean"]
    fb = [r["rule_key"] for r in rows if r.get("passage", "matched") != "matched"]
    lines += ["", f"Passage fallback (quote matched no node; page and section used): {len(fb)} rules: {', '.join(fb) or 'none'}.",
              f"Checker findings: {sum(len(r['proven']) for r in rows)} kept by the proof gate, "
              f"{sum(r['discarded'] for r in rows)} thrown out.",
              "", f"Planted caught: {sum(r['flagged'] for r in pl)} of {len(pl)}. "
                  f"Clean rules flagged (false flags): {by['clean']['flagged']} of {by['clean']['n']}. Cost ${spent:.2f}."]
    res = ROOT / "propel" / "baseline" / "results"
    res.mkdir(parents=True, exist_ok=True)
    (res / f"{run_id}.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    (res / f"{run_id}.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return 0


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--run-id")
    ap.add_argument("--offline", action="store_true")
    a = ap.parse_args(argv)
    if a.list:
        items = plant.planted()
        print(f"{len(items)} planted copies and {len(plant.clean())} clean rules")
        for k, n in Counter(x["kind"] for x in items).items():
            print(f"  {k}: {n}")
        return 0
    if a.run:
        return calibrate(a.run_id, a.offline)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
