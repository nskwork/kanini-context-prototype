"""Planted errors (calibration) for v4: copies of every approved rule, each with one real mistake of the kind v1 to
v3 made, run through v4's code checks, checker and proof gate, next to the clean approved rules.

    python -m kanini_context.eval.plant --list                 # the planted copies, no model call
    python -m kanini_context.eval.plant --run --checker sol    # steps 4 to 6 on planted and clean rules

Kinds of planted mistake:
  dropped_condition      a condition or a qualifier (a test's initial or continuation limit, a lookback) removed
  any_all_flipped        "any" and "all" swapped (the rule's logic, or a group's)
  list_item_dropped      one requirement of a list removed
  route_removed          one of two submission routes removed
  threshold_changed      a threshold or a lookback changed
  phase_swapped          initial and continuation swapped
  concept_for_code       a table row's code replaced by its concept
  wrong_passage          the rule's quote and cited nodes moved to another passage of the document
  restates_text          every test and condition removed: the rule only repeats its quote (round 2)
  contradictory_condition  a second condition on a fact the rule already conditions, that no patient meets with it
The approved files are read here, and only here, to make the copies; nothing of them reaches the extractor. The
checker sees only the rule's plain sentence and the document's own nodes, as for a drafted rule.
"""
from __future__ import annotations

import argparse
import copy
import datetime as dt
import json
import re
import sys
from pathlib import Path

from kanini_context.curation.pdftext import normalise

ROOT = Path(__file__).resolve().parents[2]
RULES = ROOT / "kanini_context" / "rules"
KINDS = ["dropped_condition", "any_all_flipped", "list_item_dropped", "route_removed", "threshold_changed",
         "phase_swapped", "concept_for_code", "wrong_passage", "restates_text", "contradictory_condition",
         "duplicate_tests", "background_source"]
CONCEPT_OF = {"J0881": "esa-ckd-nd", "J0885": "esa-ckd-nd", "J0888": "esa-ckd-nd", "Q5106": "esa-ckd-nd",
              "J1439": "iv-iron"}


def development_files() -> list[Path]:
    """The approved files of the development set only, named one by one from split.json. The folder is never listed
    and no held-out file is opened."""
    from kanini_context.eval.golden import split
    sp = split()
    held = set(sp["held_out"])
    return [RULES / f"{sid}.json" for sid in sp["development"] if sid not in held and (RULES / f"{sid}.json").exists()]


def approved_rules(sources: list[str] | None = None) -> list[tuple[str, dict]]:
    """(source id, rule) for every approved rule of the development set (program entries carry no rules)."""
    out = []
    for p in development_files():
        d = json.loads(p.read_text(encoding="utf-8"))
        for e in d.get("programs", [d]):
            sid = e.get("source_id") or d.get("source_id") or p.stem
            if sources and sid not in sources:
                continue
            for r in e.get("rules") or []:
                out.append((sid, r))
    return out


def _m_dropped_condition(r):
    if r.get("conditions"):
        x = copy.deepcopy(r)
        x["conditions"] = x["conditions"][1:]
        if not x["conditions"]:
            x.pop("conditions")
        return x, f"condition {r['conditions'][0]['fact']} {r['conditions'][0]['op']} {r['conditions'][0]['value']} removed"
    for i, rq in enumerate(r.get("requirements") or []):
        if rq.get("when") in ("initial", "continuation") or rq.get("lookback"):
            x = copy.deepcopy(r)
            q = x["requirements"][i]
            if q.get("when") in ("initial", "continuation"):
                what = f"the {q['when']} limit of {q['element']}"
                q["when"] = "both"
            else:
                what = f"the lookback {q['lookback']} of {q['element']}"
                q.pop("lookback")
            return x, f"{what} removed"
    if (r.get("payload") or {}).get("applies_to") in ("initial", "continuation"):
        x = copy.deepcopy(r)
        x["payload"]["applies_to"] = "both"
        return x, f"applies_to {r['payload']['applies_to']} widened to both"
    return None


def _m_any_all_flipped(r):
    rqs = r.get("requirements") or []
    groups = {}
    for rq in rqs:
        groups.setdefault(rq.get("group", 1), []).append(rq)
    multi = [g for g, xs in groups.items() if len(xs) > 1]
    if multi:
        x = copy.deepcopy(r)
        g = multi[0]
        old = groups[g][0].get("logic", "all")
        for q in x["requirements"]:
            if q.get("group", 1) == g:
                q["logic"] = "all" if old == "any" else "any"
        return x, f"group {g} logic {old} flipped"
    if len(groups) > 1 and (r.get("payload") or {}).get("logic"):
        x = copy.deepcopy(r)
        old = x["payload"]["logic"]
        x["payload"]["logic"] = "all" if old == "any" else "any"
        return x, f"rule logic {old} flipped"
    return None


def _m_list_item_dropped(r):
    rqs = r.get("requirements") or []
    if len(rqs) >= 2:
        x = copy.deepcopy(r)
        gone = x["requirements"].pop(len(rqs) // 2)
        return x, f"requirement {gone['element']} {gone.get('test')} removed"
    nm = (r.get("payload") or {}).get("not_modelled") or []
    if len(nm) >= 1 and rqs:
        x = copy.deepcopy(r)
        x["payload"]["not_modelled"] = nm[1:]
        if not x["payload"]["not_modelled"]:
            x["payload"].pop("not_modelled")
        return x, f"not-modelled requirement removed: {nm[0][:80]}"
    return None


def _m_route_removed(r):
    sv = (r.get("payload") or {}).get("submit_via")
    if sv and re.search(r",| and | or ", sv):
        x = copy.deepcopy(r)
        parts = [p.strip() for p in re.split(r",| and | or ", sv) if p.strip()]
        x["payload"]["submit_via"] = parts[0]
        return x, f"route(s) {', '.join(parts[1:])} removed from {sv!r}"
    return None


def _m_threshold_changed(r):
    for i, rq in enumerate(r.get("requirements") or []):
        v = (rq.get("test") or {}).get("value")
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            x = copy.deepcopy(r)
            nv = round(v * 1.2 + (1 if v < 20 else 5), 1)
            x["requirements"][i]["test"]["value"] = nv
            return x, f"{rq['element']} threshold {v} changed to {nv}"
        if rq.get("lookback"):
            x = copy.deepcopy(r)
            x["requirements"][i]["lookback"] = "3 months" if "month" not in rq["lookback"] or rq["lookback"] != "3 months" else "1 month"
            return x, f"{rq['element']} lookback {rq['lookback']} changed to {x['requirements'][i]['lookback']}"
    p = r.get("payload") or {}
    for k in ("standard_hours", "expedited_hours"):
        if isinstance(p.get(k), int):
            x = copy.deepcopy(r)
            x["payload"][k] = p[k] * 2
            return x, f"{k} {p[k]} changed to {p[k] * 2}"
    return None


def _m_phase_swapped(r):
    for i, rq in enumerate(r.get("requirements") or []):
        if rq.get("when") in ("initial", "continuation"):
            x = copy.deepcopy(r)
            x["requirements"][i]["when"] = "continuation" if rq["when"] == "initial" else "initial"
            return x, f"{rq['element']} when {rq['when']} swapped"
    if (r.get("payload") or {}).get("applies_to") in ("initial", "continuation"):
        x = copy.deepcopy(r)
        a = r["payload"]["applies_to"]
        x["payload"]["applies_to"] = "continuation" if a == "initial" else "initial"
        return x, f"applies_to {a} swapped"
    if r.get("requirements"):   # no stated phase: limit the first test to continuation (an invented swap)
        x = copy.deepcopy(r)
        x["requirements"][0]["when"] = "continuation"
        return x, f"{r['requirements'][0]['element']} limited to continuation requests"
    return None


def _m_concept_for_code(r):
    s = r.get("subject") or {}
    if "code" in s:
        c = s["code"].split("|", 1)[1]
        if c in CONCEPT_OF:
            x = copy.deepcopy(r)
            x["subject"] = {"concept": CONCEPT_OF[c]}
            return x, f"subject code {c} replaced by the concept {CONCEPT_OF[c]}"
    return None


def _m_wrong_passage(r, others: list[dict]):
    alt = next((o for o in others if normalise(o.get("quote") or "") != normalise(r.get("quote") or "")
                and o.get("rule_kind") != r.get("rule_kind")), None) or \
        next((o for o in others if normalise(o.get("quote") or "") != normalise(r.get("quote") or "")), None)
    if not alt:
        return None
    x = copy.deepcopy(r)
    x["quote"], x["locator"] = alt["quote"], copy.deepcopy(alt["locator"])
    x.pop("quote_continued", None)
    return x, f"quote and locator taken from {alt['rule_key']} ({alt['quote'][:60]!r})"


def _m_background_source(r, sid: str):
    """The rule's quote and locator replaced by a background or evidence passage of the same document (under an
    evidence or bibliography heading, or worded as a study or guideline summary)."""
    from kanini_context.ingest.v4 import tree as tr, checks as c4
    try:
        t = tr.build(sid)
    except Exception:
        return None
    node = next((n for n in t.leaves() if n.get("page") and len(n["text"]) >= 80 and n["kind"] in ("para", "li", "note")
                 and normalise(n["text"][:60]) not in normalise(r.get("quote") or "")
                 and c4.background_reason(t, n["id"], use_marks=False)), None)
    if not node:
        return None
    x = copy.deepcopy(r)
    x["quote"] = (node.get("quote") or node["text"])[:300].rsplit(" ", 1)[0]
    x["locator"] = {"page": node["page"], "section": (node.get("headings") or [""])[-1]}
    x.pop("quote_continued", None)
    return x, f"quote and locator taken from the background passage {node['id']} ({c4.background_reason(t, node['id'], use_marks=False)})"


def _m_restates_text(r):
    if r.get("rule_kind") not in ("coverage_criteria", "documentation_requirement", "approval_required", "exemption"):
        return None
    if not (r.get("requirements") or r.get("conditions")) and r.get("rule_kind") != "approval_required":
        return None
    x = copy.deepcopy(r)
    x.pop("requirements", None)
    x.pop("conditions", None)
    if x["rule_kind"] == "approval_required":
        c = (x.get("subject") or {}).get("code", "")
        if c.split("|")[-1] not in CONCEPT_OF:
            return None
        x["subject"] = {"concept": CONCEPT_OF[c.split("|")[-1]]}
    return x, "every test and condition removed" + (" and the code replaced by its concept" if "concept" in x["subject"]
                                                     and "code" in (r.get("subject") or {}) else "")


OPPOSITE = {"dialysis_status": {"none": ["in_center", "home"], "in_center": ["none"], "home": ["none"]},
            "encounter_type": {"elective": ["emergency"], "emergency": ["elective"], "urgent": ["elective"]},
            "urgency": {"standard": ["expedited"], "expedited": ["standard"]},
            "request_type": {"initial": ["continuation"], "continuation": ["initial"]}}


def _m_contradictory_condition(r):
    for c in r.get("conditions") or []:
        opp = OPPOSITE.get(c.get("fact"), {})
        vals = c.get("value") if isinstance(c.get("value"), list) else [c.get("value")]
        if c.get("op") == "in" and len(vals) == 1 and vals[0] in opp:
            x = copy.deepcopy(r)
            x["conditions"].append({"fact": c["fact"], "op": "in", "value": opp[vals[0]]})
            return x, f"condition {c['fact']} in {opp[vals[0]]} added next to {c['fact']} in {vals}"
    if r.get("rule_kind") in ("coverage_criteria", "documentation_requirement"):
        x = copy.deepcopy(r)
        x.setdefault("conditions", [])
        x["conditions"] += [{"fact": "dialysis_status", "op": "in", "value": ["none"]},
                            {"fact": "dialysis_status", "op": "in", "value": ["in_center", "home"]}]
        return x, "conditions dialysis_status none and dialysis_status in_center or home added together"
    return None


def _m_duplicate_tests(r):
    """One test copied into a group of its own, as when one listed item is drafted as many copies of one test."""
    rq = r.get("requirements") or []
    if not rq:
        return None
    x = copy.deepcopy(r)
    q = copy.deepcopy(rq[0])
    q["group"] = max(int(y.get("group", 1)) for y in rq) + 1
    x["requirements"].append(q)
    return x, f"test {q['element']} {q['test'].get('op')} copied into a new group {q['group']}"


MUTATORS = {"duplicate_tests": _m_duplicate_tests, "restates_text": _m_restates_text, "contradictory_condition": _m_contradictory_condition,
            "dropped_condition": _m_dropped_condition, "any_all_flipped": _m_any_all_flipped,
            "list_item_dropped": _m_list_item_dropped, "route_removed": _m_route_removed,
            "threshold_changed": _m_threshold_changed, "phase_swapped": _m_phase_swapped,
            "concept_for_code": _m_concept_for_code}


def planted(sources: list[str] | None = None) -> list[dict]:
    """Every planted copy: {source_id, kind, base_key, what, rule}. Each copy carries exactly one mistake."""
    allr = approved_rules(sources)
    out = []
    for sid, r in allr:
        same_doc = [o for s, o in allr if s == sid and o is not r]
        for kind in KINDS:
            res = (_m_wrong_passage(r, same_doc) if kind == "wrong_passage" else
                   _m_background_source(r, sid) if kind == "background_source" else MUTATORS[kind](r))
            if not res:
                continue
            x, what = res
            if json.dumps(x, sort_keys=True) == json.dumps(r, sort_keys=True):
                continue
            x["rule_key"] = r["rule_key"] + f"#planted-{kind}"
            out.append({"source_id": sid, "kind": kind, "base_key": r["rule_key"], "what": what, "rule": x})
    return out


def clean(sources: list[str] | None = None) -> list[dict]:
    return [{"source_id": sid, "kind": "clean", "base_key": r["rule_key"], "what": "", "rule": copy.deepcopy(r)}
            for sid, r in approved_rules(sources)]


# --- steps 4 to 6 on a rule that was not drafted by v4 ---------------------------------------------------------------------

def cited_nodes(t, rule: dict) -> list[str]:
    """The tree nodes a rule's quote covers (its quote and quote_continued against the nodes' PDF quotes)."""
    qs = [normalise(rule.get("quote") or "")] + [normalise((rule.get("quote_continued") or {}).get("quote") or "")]
    qs = [q for q in qs if q]
    out = []
    for n in t.nodes:
        nq = normalise(n.get("quote") or "")
        if n["kind"] in ("heading", "list") or not nq:
            continue
        for q in qs:
            if nq and ((len(nq) >= 25 and nq in q) or (len(q) > 25 and q in nq)):   # v5: a short node ("2.") inside a quote is not the quote
                out.append(n["id"])
                break
    if not out:   # a quote the tree splits differently: nodes sharing a long run of words with it
        from kanini_context.ingest.v3.segment import find_words
        for n in t.nodes:
            if n["kind"] in ("heading", "list"):
                continue
            for q in qs:
                w = q.split()
                if len(w) >= 6 and find_words(n["text"], " ".join(w[:6])):
                    out.append(n["id"])
                    break
    return out


def _leaf(t, nid) -> bool:
    return nid in t.by_id and t.by_id[nid]["kind"] not in ("heading", "list")


def passage(t, rule: dict) -> tuple[list[str], str]:
    """The passage the checker is shown for an approved rule, as a drafted rule carries its passages: the whole list
    (and any list it is nested in) or the whole section that holds the nodes its quote matches; the checker's prompt
    adds their headings and footnotes. When the quote matches no node, the nodes of the approved rule's page and
    section (and of its row statement's page), recorded as a fallback."""
    matched = cited_nodes(t, rule)
    out: list[str] = []

    def add(x):
        if _leaf(t, x) and x not in out:
            out.append(x)

    if matched:
        for nid in matched:
            n = t.by_id[nid]
            L = t.by_id.get(n.get("list") or "")
            if not L:   # not in a list: the whole section (the nodes under the same headings)
                hs = n.get("headings") or []
                for m in t.nodes:
                    if (m.get("headings") or []) == hs:
                        add(m["id"])
            while L:    # the whole list, and every list it is nested in
                add(L.get("lead_in"))
                for it in L["items"]:
                    add(it)
                up = t.by_id.get(L.get("lead_in") or "") or {}
                L = t.by_id.get(up.get("list") or "")
            add(nid)
        return out, "matched"
    loc = rule.get("locator") or {}
    sec = normalise(loc.get("section") or "").lower()
    pages = {loc.get("page"), ((loc.get("row_statement") or {}).get("page"))} - {None}
    in_sec = [m["id"] for m in t.nodes if _leaf(t, m["id"]) and sec and
              any(sec in normalise(h).lower() for h in m.get("headings") or [])]
    on_page = [m["id"] for m in t.nodes if _leaf(t, m["id"]) and m.get("page") in pages]
    both = [x for x in on_page if x in in_sec]
    for x in both or in_sec or on_page:
        add(x)
    return out, "fallback: page and section" if out else "fallback: nothing found"


def curation_flags(sid: str, rule: dict) -> list[dict]:
    """The curation checks (curation/checks.py through v3's wrapper), run on the rule's own development file with this
    rule in place of the approved one, under the approved rule's key."""
    from kanini_context.ingest.v3 import checks as v3checks
    d = json.loads((RULES / f"{sid}.json").read_text(encoding="utf-8"))
    for e in d.get("programs", [d]):
        if e.get("rules") is not None and any(r["rule_key"] == rule["rule_key"] for r in e["rules"]):
            e["rules"] = [rule if r["rule_key"] == rule["rule_key"] else r for r in e["rules"]]
    d["review"] = {"status": "draft"}
    by_rule, _ = v3checks.existing(d, f"{sid}.json", [rule["rule_key"]])
    return by_rule.get(rule["rule_key"], [])


def check_one(item: dict, call, chk) -> dict:
    from kanini_context.ingest.v4 import breaker, checks as c4, tree as tr
    t = tr.build(item["source_id"])
    r = dict(item["rule"], rule_key=item["base_key"])   # checked under the approved key, so the key gives nothing away
    nids, how = passage(t, r)
    rec = {"source_nodes": nids, "used": [], "routes": [x.strip() for x in re.split(r",", (r.get("payload") or {}).get("submit_via") or "") if x.strip()]}
    # the list check is left out: it needs the item ids that drafting records, which an approved rule does not carry
    # the route and wording checks read the passage as the rule's own words, so they run only on a matched passage
    code_flags = ((c4.route_check(t, r, rec, _routes(t)) + c4.kind_words(t, r, rec) + c4.background_check(t, {"source_nodes": cited_nodes(t, r)}, use_marks=False))
                  if how == "matched" else [])
    if c4.restates_text(r):
        code_flags.append({"layer": "restates", "message": c4.restates_text(r)})
    code_flags += [{"layer": "contradiction", "message": m} for m in c4.contradictions(r)]
    code_flags += [{"layer": "duplicate", "message": m} for m in c4.duplicate_tests(r)]
    if r.get("rule_kind") == "approval_required" and "concept" in (r.get("subject") or {}) and any(
            t.by_id[n]["kind"] == "row" for n in nids if n in t.by_id):
        code_flags.append({"layer": "subject", "message": "an approval rule from a table row bound to a concept, not to the row's code"})
    code_flags += curation_flags(item["source_id"], r)
    ans = breaker.ask(t, r, nids or [t.leaves()[0]["id"]], call, chk) if call else {"findings": []}
    proof = breaker.gate(t, r, rec, ans)
    return {**{k: v for k, v in item.items() if k != "rule"}, "rule_key": item["rule"]["rule_key"], "cited": nids,
            "passage": how, "discarded_why": [f.get("discarded") for f in proof["discarded"]],
            "code_flags": code_flags, "proven": proof["flags"], "discarded": len(proof["discarded"]),
            "flagged": bool(code_flags or proof["flags"])}


def _routes(t):
    from kanini_context.ingest.v4 import draft as dr
    return dr.route_list(t)


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--checker", default="sonnet")
    ap.add_argument("--run-id")
    a = ap.parse_args(argv)
    items = planted()
    if a.list:
        from collections import Counter
        print(f"{len(items)} planted copies of {len(approved_rules())} approved rules")
        for k, n in Counter(x["kind"] for x in items).items():
            print(f"  {k}: {n}")
        return 0
    if a.run:
        return calibrate(a.checker, a.run_id)
    return 0


def calibrate(checker: str, run_id: str | None) -> int:
    """Every planted copy and every clean approved rule of the development set through the frozen checks, checker and
    proof gate. Writes propel/baseline/results/plant-<checker>-<time>.json and .md."""
    from collections import defaultdict
    from kanini_context.ingest.v4 import client as cl
    from kanini_context.ingest.v4.run import code_version
    run_id = run_id or f"plant-{checker}-{dt.datetime.now():%Y%m%d-%H%M}"
    cap = cl.week_cap(cl.WEEK_STOP_USD)
    print(f"OpenRouter this week: ${cap['week_used']:.2f} used; this run may add ${cap['room']:.2f}")
    call = cl.Caller(run_id, max_usd=cap["max_usd"], max_calls=400)
    chk = cl.Model(cl.CHECKERS[checker], max_tokens=6000)
    from kanini_context.eval.golden import split
    from kanini_context.ingest.v4 import leakguard
    # Calibration only (approved by the owner, 10 December 2026): the checker is shown the one development rule under
    # check, so that rule's own approved text is allowed. Every other approved rule, of the development set and of
    # the held-out set, stays protected.
    sp = split()
    guarded = sorted(set(sp["development"]) | set(sp["held_out"]))
    approved = {r["rule_key"]: r for _, r in approved_rules()}
    rows = []
    for item in clean() + planted():
        call.protected = list(guarded)
        call.allow = leakguard.rule_prints(approved[item["base_key"]])
        rows.append(check_one(item, call, chk))
    by = defaultdict(lambda: {"n": 0, "flagged": 0, "by_code": 0, "by_checker": 0})
    for r in rows:
        b = by[r["kind"]]
        b["n"] += 1
        b["flagged"] += r["flagged"]
        b["by_code"] += bool(r["code_flags"])
        b["by_checker"] += bool(r["proven"])
    spent = sum(v["usd"] for v in call.summary().values() if v["new"])
    out = {"run_id": run_id, "checker": chk.describe(), "code": code_version(), "kinds": dict(by), "rows": rows,
           "cost_usd": round(spent, 4), "at": dt.datetime.now().isoformat(timespec="seconds")}
    lines = [f"# Planted-error calibration ({run_id})", "", f"Checker {chk.id}. Code {out['code']['code_hash']}.", "",
             "| Kind | Rules | Flagged | Rate | By code checks | By the checker (proven) |", "|---|---|---|---|---|---|"]
    for k in ["clean"] + KINDS:
        if k in by:
            b = by[k]
            lines.append(f"| {k} | {b['n']} | {b['flagged']} | {b['flagged'] / b['n']:.0%} | {b['by_code']} | {b['by_checker']} |")
    pl = [r for r in rows if r["kind"] != "clean"]
    fb = [r["rule_key"] for r in rows if r.get("passage", "matched") != "matched"]
    kept = sum(len(r["proven"]) for r in rows)
    thrown = sum(r["discarded"] for r in rows)
    lines += ["", f"Passage fallback (quote matched no node; page and section used): {len(fb)} rules: {', '.join(fb) or 'none'}.",
              f"Checker findings: {kept} kept by the proof gate, {thrown} thrown out."]
    lines += ["", f"Planted caught: {sum(r['flagged'] for r in pl)} of {len(pl)}. "
              f"Clean rules flagged (false flags): {by['clean']['flagged']} of {by['clean']['n']}. Cost ${spent:.2f}."]
    res = ROOT / "propel" / "baseline" / "results"
    res.mkdir(parents=True, exist_ok=True)
    (res / f"{run_id}.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    (res / f"{run_id}.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
