"""Phase 0 diagnosis of the saved v4 drafts (read-only, no model calls): every wrong field by type, cause, decision
effect and the v4 signal that pointed at it. python -m kanini_context.eval.v5_diag0 OUT.json [--extended]"""
import copy
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

from kanini_context.eval import golden

V4 = Path(r"C:\Users\NandhuKumar\Desktop\kanini-context-prototype-v4\kanini_context\ingest\drafts")
RUNS = ["v4-dev-stab6", "v4-dev-stab7", "v4-held-1", "v4-held-2", "v4-held-3"]
OUT = Path(sys.argv[1])


# ---- field type (the task's list) -------------------------------------------------------------------------------
def ftype(e, missed: bool) -> str:
    f = e["field"]
    if f == "invented rule":
        return "extra rule"
    if f in ("found", "entry found"):
        return "missed rule or entry"
    if missed:
        return "field of a missed rule"
    if f == "rule_kind":
        return "kind"
    if f in ("subject", "scope", "codes"):
        return "subject or code"
    if f == "conditions":
        return "condition"
    if f == "bindings":
        return "patient group (places and plans)"
    if f == "locator.page":
        return "page"
    if f == "payload.submit_via":
        return "route"
    if f in ("payload.logic",):
        return "any/all"
    if f.startswith("payload."):
        return "notes (not modelled)" if f == "payload.not_modelled" else "payload value"
    if f.startswith("authority.") or f.startswith("edition."):
        return "program key or edition"
    if f.startswith("requirement "):
        el = f.split(" ")[1]
        last = f.rsplit(" ", 1)[-1]
        if last == "when":
            return "phase"
        if last == "op":
            return "comparator"
        if last == "value":
            return "value"
        if last == "unit":
            return "unit"
        if last == "lookback":
            return "lookback"
        if last in ("group", "logic"):
            return "any/all and grouping"
        if el.startswith("ICD10CM"):
            return "subject or code"
        if el.startswith("KCDE"):
            return "list items"
        return "test element"
    return f


# ---- cause, by error site (decided from the drafts, the approved files and the scorer's pairing; see the log) ----
def cause(run, doc, e) -> str:
    who = (e.get("rule") or e.get("entry") or "")
    k = who.split("/")[-1]
    f = e["field"]
    if f == "invented rule":
        if doc in ("mcd-lcd-l39237", "mcd-lcd-l34356"):
            return "modelling choice made differently"        # the 'other causes of anemia' list as its own rule
        return "misplaced onto another rule or record"         # the extra rule holds another rule's items
    if doc == "cms-pa-programs":
        if f in ("authority.key", "entry found"):
            return "modelling choice made differently"        # key naming no document states; entry drafted under another key
        if f == "edition.valid_from" and k != "CMS-RCD-IRF-EXP":
            return "modelling choice made differently"        # program start date against the statistics document's date
        if f == "bindings" and k == "CMS-PA-ASC":
            return "missing"                                    # one state of the list left out
        return "misread"
    if f == "authority.key":
        return "modelling choice made differently"
    if k in ("A56462-record", "uhc-ma-pa-cancer"):
        return "missing"                                        # the whole rule missed
    if k == "A56462-dx":
        return "wrong passage"                                  # drafted from the page 6 documentation text, not the page 9 code list
    if k == "uhc-step-therapy":
        if "preferred-trials" in f:
            return "missing"
        if "intolerance" in f or "continuation-365d" in f or f == "payload.logic":
            return "misplaced onto another rule or record"
        if f == "conditions":
            return "missing"
        return "wrong passage"                                  # kind and page: the general page 2 passage
    if k == "A58982-dx":
        if run == "v4-dev-stab6" and (f.endswith("D63.1") or f.endswith("ckd-not-on-dialysis") or f == "locator.page"):
            return "misplaced onto another rule or record"     # the codes are on the extra rule at page 11
        if "LOINC" in f:
            return "wrong passage"                              # kidney tests from the coverage passage added to the code rule
        return "misplaced onto another rule or record"         # D63.1 tested twice, in the wrong groups
    if k in ("A58982-record", "L39237-record"):
        if f == "conditions":
            return "missing"                                    # the patient group stated in a heading, not in the passage
        if f.endswith(" when") and e.get("expected") == "both":
            return "modelling choice made differently"         # no phase stated: the approved file says both
        if f.endswith(" group") or f.endswith(" logic"):
            return "misplaced onto another rule or record"     # right items, merged into one 'all' group
        if k == "L39237-record" and re.search(r"(2276-4|2502-3) (op|value|unit|when)$", f):
            return "scorer pairing after a missing item"       # the continuation limit paired with the missing initial item
        if f.endswith("ckd-not-on-dialysis"):
            return "misplaced onto another rule or record"     # the patient group written as a test
        return "missing"
    if k == "L39237":
        return "misread"                                        # both 'none' and 'on dialysis'
    if k == "L34356":
        return "modelling choice made differently" if f == "payload.not_modelled" else "misread"
    if k == "uhc-ma-pa":
        if f == "locator.page":
            return "reader or table error"                      # a table row that runs over pages 17 to 19
        return "modelling choice made differently"             # route: the portal and the tool counted as two
    return "not determined"


# ---- decision effect ---------------------------------------------------------------------------------------------
def draft_req(c, el, when):
    rs = [q for q in c.get("requirements", []) if q.get("element") == el]
    return next((q for q in rs if q.get("when") == when), rs[0] if rs else None)


def patched(a, c, e):
    """The approved rule with only this field set as drafted; None when golden.decide cannot see the field."""
    f, a2 = e["field"], copy.deepcopy(a)
    if f == "rule_kind":
        a2["rule_kind"] = c.get("rule_kind")
    elif f == "conditions":
        a2["conditions"] = copy.deepcopy(c.get("conditions") or [])
    elif f.startswith("payload."):
        a2.setdefault("payload", {})[f.split(".", 1)[1]] = (c.get("payload") or {}).get(f.split(".", 1)[1])
    elif f.startswith("requirement "):
        parts = f.split(" ")
        el, last = parts[1], (parts[2] if len(parts) > 2 else None)
        rows = [q for q in a2.get("requirements", []) if q.get("element") == el]
        if last is None:
            if e["got"] == "missing":
                a2["requirements"].remove(rows[-1])
            else:   # invented: add the drafted test in a group of its own
                q = copy.deepcopy(draft_req(c, el, None))
                q["group"] = 99
                a2["requirements"].append(q)
            return a2
        q = rows[0]
        d = draft_req(c, el, q.get("when"))
        if d is None:
            return None
        if last in ("op", "value", "unit"):
            q.setdefault("test", {})[last] = (d.get("test") or {}).get(last)
        elif last in ("lookback", "when"):
            q[last] = d.get(last)
        elif last == "logic":
            q["logic"] = d.get("logic")
        elif last == "group":
            mates = {x.get("element") for x in c.get("requirements", []) if x.get("group") == d.get("group")}
            for x in a2["requirements"]:
                if x.get("element") in mates:
                    x["group"], x["logic"] = 98, d.get("logic", "all")
    else:
        return None
    return a2


EXTENDED = "--extended" in sys.argv


def boundary(rules):
    if not EXTENDED:
        return golden.patients(rules)
    for r in rules:   # every element gets a fact (in memory only), so items with no registered fact are tested too
        for q in r.get("requirements", []):
            golden.ELEMENT_FACT.setdefault(q.get("element"), "x_" + re.sub(r"\W", "_", q.get("element") or ""))
    ps = golden.patients(rules)
    return ps + [{**p, "request_type": "continuation"} for p in ps if p.get("request_type") != "continuation"]


def changes_decision(a, b):
    try:
        return any(golden.decide(a, p) != golden.decide(b, p) for p in boundary([a, b]))
    except (TypeError, ValueError, KeyError):
        return True   # the patched rule cannot be evaluated (for example a comparator with no value)


def rule_bites(r):
    """A rule on its own: does it give any answer other than 'met' or 'not applicable' on its boundary patients?"""
    return any(golden.decide(r, p) not in ("met", "not_applicable") for p in boundary([r]))


# ---- signals -----------------------------------------------------------------------------------------------------
SPEAKS = {   # flag layer -> field types it checks (a strict pointer: this layer, on the same rule)
    "kind": {"kind"}, "quote": {"page"}, "checks:quote": {"page"},
    "span": {"test element", "list items", "value", "comparator", "unit", "phase"},
    "fill": {"test element", "list items"},
    "phrase": {"value", "comparator", "unit", "phase", "lookback", "condition"},
    "list": {"list items", "test element", "any/all and grouping", "subject or code"},
    "merge": {"any/all and grouping", "phase", "extra rule"},
    "duplicate": {"list items", "test element"},
    "checks:logic": {"condition", "any/all and grouping", "comparator", "value", "lookback", "any/all"},
    "contradiction": {"condition"},
    "checks:numbers": {"value", "unit", "comparator", "subject or code", "test element"},
    "checks:scope": {"subject or code", "extra rule"},
    "route": {"route"},
    "checker": None,   # reads the whole rule: strict only when its message names the item (below)
}


def signals(e, ft, d, page_by_rule):
    rr = d["review"].get("rule_reviews", {})
    ff = d["review"].get("file_flags", [])
    key = e.get("draft_rule") or (e.get("rule") if e["field"] == "invented rule" else None)
    flags = rr.get(key, {}).get("flags", []) if key else []
    out = {"code checks": False, "checker": False, "two readers": False, "completeness": False}
    strict = {"code checks": False, "checker": False, "two readers": False, "completeness": False}
    for f in flags:
        fam = "checker" if f["layer"] == "checker" else "code checks"
        out[fam] = True
        sp = SPEAKS.get(f["layer"], set())
        if sp is None:
            el = e["field"].split(" ")[1] if e["field"].startswith("requirement ") else None
            words = {"rule_kind": ["kind", "prior authorization", "criteria"], "conditions": ["dialysis", "condition"],
                     "locator.page": ["page"], "payload.logic": [" or ", "any", "either"]}.get(e["field"], [])
            msg = f["message"].lower()
            if (el and el.split("|")[-1].lower() in msg) or any(w in msg for w in words) or ft in ("any/all and grouping", "any/all") and "counterexample" in msg:
                strict["checker"] = True
        elif ft in sp:
            strict["code checks"] = True
    pages = {page_by_rule.get(key)} | {e.get("expected") if e["field"] == "locator.page" else None}
    for f in ff:
        if f.get("layer") == "reader":
            m = re.match(r"page (\d+) ", f["message"])
            if m and int(m.group(1)) in pages:
                out["two readers"] = strict["two readers"] = True
        if f.get("layer") == "completeness" and ft in ("missed rule or entry", "field of a missed rule"):
            out["completeness"] = True
            subj = e.get("subject_names") or set()
            if any(s and s in f.get("message", "") or s == f.get("subject") for s in subj):
                strict["completeness"] = True
        if f.get("layer") in ("checks:codes", "metadata") and not e.get("rule"):
            out["code checks"] = True
            strict["code checks"] = True
    return out, strict


# ---- main --------------------------------------------------------------------------------------------------------
rows = []
for run in RUNS:
    for p in sorted((V4 / run).glob("*.json")):
        if p.name.startswith("_"):
            continue
        d = json.loads(p.read_text(encoding="utf-8"))
        ap = golden.approved_for(d, p.stem)
        if ap is None:
            continue
        a_doc = json.loads(ap.read_text(encoding="utf-8"))
        res = golden.compare(a_doc, d)
        arules = {r["rule_key"]: r for e in golden._entries(a_doc) for r in e.get("rules", [])}
        crules = {r["rule_key"]: r for e in golden._entries(d) for r in e.get("rules", [])}
        page_by_rule = {k: (r.get("locator") or {}).get("page") for k, r in crules.items()}
        missed = {e["rule"] for e in res["errors"] if e["field"] == "found"}
        for e in res["errors"]:
            m = e.get("rule") in missed and e["field"] != "found"
            ft = ftype(e, m)
            a = arules.get(e.get("rule"))
            if a is not None:
                e["subject_names"] = {str(v) for v in (a.get("subject") or {}).values()}
            # decision effect
            if e["field"] == "found":
                dec = "changes" if rule_bites(a) else "no change"
            elif m:
                dec = "(counted with the missed rule)"
            elif e["field"] == "invented rule":
                c = crules.get(e["rule"])
                dec = "changes" if c and rule_bites(c) else "no change"
            elif a is not None and e.get("draft_rule") in crules:
                a2 = patched(a, crules[e["draft_rule"]], e)
                dec = "outside decide" if a2 is None else ("changes" if changes_decision(a, a2) else "no change")
            else:
                dec = "outside decide"
            sig, strict = signals(e, ft, d, page_by_rule)
            e.pop("subject_names", None)
            rows.append({"run": run, "doc": p.stem, **{k: e.get(k) for k in ("rule", "draft_rule", "entry", "field", "expected", "got")},
                         "ftype": ft, "cause": cause(run, p.stem, e), "decision": dec, "signals": sig, "strict": strict})
OUT.write_text(json.dumps(rows, ensure_ascii=False, default=str, indent=0), encoding="utf-8")

n = len(rows)
print(f"{n} wrong fields in {len(RUNS)} runs")


def table(key, title):
    c = Counter(r[key] for r in rows)
    print(f"\n## {title}")
    for k, v in c.most_common():
        print(f"{v:4d}  {v / n:5.1%}  {k}")


table("ftype", "by field type")
table("cause", "by cause")
print("\n## field type x cause")
x = Counter((r["ftype"], r["cause"]) for r in rows)
for (a, b), v in sorted(x.items(), key=lambda t: -t[1]):
    print(f"{v:4d}  {a} | {b}")
print("\n## decision effect")
for k, v in Counter(r["decision"] for r in rows).most_common():
    print(f"{v:4d}  {k}")
print("\n## decision effect by field type (changes / no change / outside / with missed rule)")
for ft in sorted({r["ftype"] for r in rows}):
    rs = [r for r in rows if r["ftype"] == ft]
    c = Counter(r["decision"] for r in rs)
    print(f"{ft}: {c['changes']} / {c['no change']} / {c['outside decide']} / {c['(counted with the missed rule)']}")
print("\n## signals (loose: any flag of the family on the same rule; strict: a layer that checks this kind of field)")
for fam in ("code checks", "checker", "two readers", "completeness"):
    print(f"{fam}: loose {sum(r['signals'][fam] for r in rows)}, strict {sum(r['strict'][fam] for r in rows)}")
print("no signal at all (loose):", sum(not any(r["signals"].values()) for r in rows),
      "| no strict pointer:", sum(not any(r["strict"].values()) for r in rows))
print("\n## strict pointer by field type (code checks / checker / readers / completeness / none, of n)")
for ft in sorted({r["ftype"] for r in rows}):
    rs = [r for r in rows if r["ftype"] == ft]
    print(f"{ft}: " + " / ".join(str(sum(r['strict'][f] for r in rs)) for f in ("code checks", "checker", "two readers", "completeness"))
          + f" / {sum(not any(r['strict'].values()) for r in rs)} of {len(rs)}")
print("\n## by run: wrong fields, of which outside the set of fields v3 was scored on is not separated here")
for run in RUNS:
    print(run, sum(r["run"] == run for r in rows))
