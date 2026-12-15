"""Golden evaluation: how close is a drafted rule file to the approved file for the same source, and which
safety layer catches each kind of error.

    python -m kanini_context.eval.golden --mutations            # inject one error per copy, record who caught it
    python -m kanini_context.eval.golden --candidates FOLDER    # score a folder of drafted rule files
    python -m kanini_context.eval.golden --self                 # every approved file against itself (100%)

Three measures, all without a model or a database:
  field comparison  authority, edition, bindings, codes (precision and recall), endpoints and, per rule, kind,
                    subject, scope, conditions, each requirement, the kind's key payload fields and the page
  meaning check     synthetic patients just below, at and above every threshold (plus missing and stale values)
                    run through the approved and the drafted rule with a Python copy of kc_api.evaluate_requirements;
                    any disagreement is a meaning error, even when every number appears in the quote
  checks caught?    whether the automated checks (checks.py, including logic) flagged the file or the rule
Results go to propel/baseline/results/golden-<mode>-<timestamp>.json and .md.
"""
from __future__ import annotations

import argparse
import calendar
import contextlib
import copy
import datetime as dt
import json
import re
import sys
import tempfile
from pathlib import Path

from kanini_context.curation import checks
from kanini_context.curation.checks import KINDS, OP_FAMILY, REGISTRY, check_file, unit_key

ROOT = Path(__file__).resolve().parents[2]
RULES = ROOT / "kanini_context" / "rules"
RESULTS = ROOT / "propel" / "baseline" / "results"
AS_OF = dt.date(2026, 11, 15)   # the demo date of service

# --- registry: which fact carries each data element ---------------------------------------------------------------


def _element_facts() -> dict[str, str]:
    block = REGISTRY.split("INSERT INTO kc_core.data_element", 1)[1].split(";\n", 1)[0]
    rows = re.findall(r"kc_core\.eid\('data_element','([^']+)'\),'[^']*','[^']*',(?:NULL|'[^']*'),'[a-z]+',"
                      r"(?:NULL|'[^']*'),'[^']*',(?:NULL|'([^']*)')\)", block)
    return {k: f for k, f in rows if f}


ELEMENT_FACT = _element_facts()


def key_payload_fields(kind: str) -> list[str]:
    """The payload fields that decide an answer, read from the kind's schema: booleans, numbers, enums and
    constants, plus submit_via and not_modelled. Free description (indication, notes) is not scored."""
    props = KINDS.get(kind, {}).get("properties", {})
    out = [k for k, s in props.items() if s.get("type") in ("boolean", "integer", "number") or "enum" in s or "const" in s]
    return out + [k for k in ("submit_via", "not_modelled") if k in props]


# --- Python copy of kc_api.evaluate_requirements (db/api.sql) --------------------------------------------------------

def minus_interval(d: dt.date, interval: str) -> dt.date:
    """d minus a PostgreSQL interval such as '1 month', '1 mon', '30 days', '1 year' (calendar months, as SQL)."""
    total = d
    for n, unit in re.findall(r"(\d+)\s*(day|week|mon|month|year)s?", interval, re.I):
        n, unit = int(n), unit.lower()
        if unit == "day":
            total -= dt.timedelta(days=n)
        elif unit == "week":
            total -= dt.timedelta(weeks=n)
        else:
            months = n * (12 if unit == "year" else 1)
            y, m = divmod(total.year * 12 + total.month - 1 - months, 12)
            total = dt.date(y, m + 1, min(total.day, calendar.monthrange(y, m + 1)[1]))
    return total


def _item_state(it: dict, facts: dict, as_of: dt.date, req_type: str) -> str:
    t, op = it.get("test", {}), it.get("test", {}).get("op")
    if (it.get("when") == "initial" and req_type == "continuation") or (it.get("when") == "continuation" and req_type == "initial"):
        return "not_applicable"
    if not it.get("fact"):
        return "unknown"
    v = facts.get(it["fact"])
    if v is None:
        return "unknown"
    if op in ("lt", "lte", "gt", "gte"):
        lim = t["value"]
        if isinstance(lim, dict):   # a limit per value of another fact, e.g. {"male": 13, "female": 12} by sex
            lim = lim.get(str(facts.get(t.get("by"))))
            if lim is None:
                return "unknown"
        try:
            a, b = float(v), float(lim)
        except (TypeError, ValueError):   # a sample value made for another test of the same element ("on file")
            return "unknown"
        return "met" if {"lt": a < b, "lte": a <= b, "gt": a > b, "gte": a >= b}[op] else "not_met"
    if op == "present":
        if it.get("lookback"):
            d = dt.date.fromisoformat(str(v))
            return "met" if minus_interval(as_of, it["lookback"]) <= d <= as_of else "not_met"
        return "met"
    if op == "includes":
        return "met" if (t["value"] in v if isinstance(v, list) else v == t["value"]) else "not_met"
    if op == "includes_any":
        vals = v if isinstance(v, list) else [v]
        return "met" if any(x in vals for x in t["value"]) else "not_met"
    return "unknown"   # unsupported test (the SQL says the same)


def _combine(states: list[str], logic: str) -> str:
    states = [s for s in states if s != "not_applicable"]
    if not states:
        return "met"
    if logic == "any":
        return "met" if "met" in states else "unknown" if "unknown" in states else "not_met"
    return "not_met" if "not_met" in states else "unknown" if "unknown" in states else "met"


def evaluate_requirements(rule: dict, facts: dict, as_of: dt.date = AS_OF) -> str:
    """rule: {"logic": ..., "groups": [{"group", "logic", "items": [{"fact", "test", "lookback", "when"}]}]}"""
    req_type = facts.get("request_type", "initial")
    gstates = [_combine([_item_state(it, facts, as_of, req_type) for it in g["items"]], g.get("logic", "all"))
               for g in rule.get("groups", [])]
    if not gstates:
        return "met"
    return _combine(gstates, rule.get("logic", "all"))


def db_form(rule: dict) -> dict:
    """A rule file's requirements in the form the database evaluates them (resolver.sql groups)."""
    groups: dict = {}
    for rq in rule.get("requirements", []):
        g = groups.setdefault(rq.get("group", 1), {"group": rq.get("group", 1), "logic": rq.get("logic", "all"), "items": []})
        g["logic"] = min(g["logic"], rq.get("logic", "all"))   # the SQL takes min(group_logic)
        g["items"].append({"element": rq.get("element"), "fact": ELEMENT_FACT.get(rq.get("element")), "test": rq.get("test", {}),
                           "lookback": rq.get("lookback"), "when": rq.get("when", "both")})
    return {"logic": rule.get("payload", {}).get("logic", "all"), "groups": [groups[k] for k in sorted(groups)]}


def _conditions_hold(rule: dict, facts: dict) -> bool | None:
    for c in rule.get("conditions") or []:
        v = facts.get(c["fact"])
        if v is None:
            return None
        vals = v if isinstance(v, list) else [v]
        if c["op"] == "in" and not any(x in c["value"] for x in vals):
            return False
        if c["op"] == "not_in" and any(x in c["value"] for x in vals):
            return False
        if c["op"] == "prefix_overlaps" and not any(str(x).startswith(p) for x in vals for p in c["value"]):
            return False
    return True


def decide(rule: dict, facts: dict, as_of: dt.date = AS_OF):
    """What one rule says for one patient: not applicable, or its answer (criteria status, or the payload's answer)."""
    applies = _conditions_hold(rule, facts)
    if applies is False:
        return "not_applicable"
    if applies is None:
        return "needs_facts"
    if rule.get("requirements"):
        return evaluate_requirements(db_form(rule), facts, as_of)
    p = rule.get("payload", {})
    if rule.get("rule_kind") == "decision_timeframe":
        return f"{p.get('expedited_hours') if facts.get('urgency') == 'expedited' else p.get('standard_hours')} hours"
    if rule.get("rule_kind") == "exemption":
        return "exempt"
    if "required" in p:
        return "required" if p["required"] else "not_required"
    return json.dumps(p, sort_keys=True)


# --- synthetic patients ---------------------------------------------------------------------------------------------

BASE_FACTS = {"encounter_type": "elective", "urgency": "standard", "request_type": "initial", "dialysis_status": "none",
              "diagnosis_codes": ["D63.1", "N18.32"]}


def _satisfying(rq: dict, as_of: dt.date):
    t = rq.get("test", {})
    op, v = t.get("op"), t.get("value")
    if isinstance(v, dict):   # a limit per value of another fact: a value that meets every one of them
        v = min(v.values()) if op in ("lt", "lte") else max(v.values())
    step = 0.1 if isinstance(v, (int, float)) and v < 20 else 1
    if op in ("lt", "lte"):
        return round(v - step, 2)
    if op in ("gt", "gte"):
        return round(v + step, 2)
    if op == "present":
        return (as_of - dt.timedelta(days=3)).isoformat() if rq.get("lookback") or "date" in (ELEMENT_FACT.get(rq["element"]) or "") else "on file"
    if op == "includes":
        return [v]
    if op == "includes_any":
        return [v[0]]
    return None


def patients(rules: list[dict], as_of: dt.date = AS_OF) -> list[dict]:
    """Patients around every threshold of the given rules: each requirement varied below, at and above its value,
    missing, and (for a lookback) just inside, at and beyond it; with its group's other items met, and not met.
    Plus the condition facts varied (dialysis, encounter, urgency, request type)."""
    reqs = [rq for r in rules for rq in r.get("requirements", [])]
    base = dict(BASE_FACTS)
    for rq in reqs:
        by = rq.get("test", {}).get("by")
        if by and isinstance(rq["test"].get("value"), dict):
            base.setdefault(by, next(iter(rq["test"]["value"])))
        f = ELEMENT_FACT.get(rq.get("element"))
        if f and (val := _satisfying(rq, as_of)) is not None:
            if f == "diagnosis_codes":
                base[f] = sorted(set(base[f]) | set(val))
            else:
                base[f] = val
    out = [dict(base)]
    for rq in reqs:
        f = ELEMENT_FACT.get(rq.get("element"))
        if not f:
            continue
        t, variants = rq.get("test", {}), []
        v = t.get("value")
        by_values = {}
        if isinstance(v, dict) and t.get("by"):   # each value of the other fact, around its own limit
            for k, lim in v.items():
                step = 0.1 if lim < 20 else 1
                for x in (round(lim - step, 2), lim, round(lim + step, 2)):
                    by_values.setdefault(k, []).append(x)
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            step = 0.1 if v < 20 else 1
            variants = [round(v - step, 2), v, round(v + step, 2)]
        elif t.get("op") == "present" and rq.get("lookback"):
            edge = minus_interval(as_of, rq["lookback"])
            variants = [(edge + dt.timedelta(days=1)).isoformat(), edge.isoformat(), (edge - dt.timedelta(days=1)).isoformat(),
                        (edge - dt.timedelta(days=60)).isoformat()]
        elif t.get("op") in ("includes", "includes_any"):
            vals = [v] if isinstance(v, str) else list(v)
            variants = [[x] for x in vals[:3]] + [["Z00.00"]]
        variants.append(None)   # missing
        mates = [m for m in reqs if m is not rq and m.get("group") == rq.get("group") and ELEMENT_FACT.get(m.get("element"))]
        for others_met in (True, False):
            if not others_met and not mates:
                continue
            for x in variants:
                p = dict(base)
                if not others_met:
                    for m in mates:
                        p.pop(ELEMENT_FACT[m["element"]], None)
                if x is None:
                    p.pop(f, None)
                elif f == "diagnosis_codes":
                    p[f] = sorted(set(x) | ({"D63.1"} if rq.get("test", {}).get("value") != "D63.1" else set()))
                else:
                    p[f] = x
                out.append(p)
        for k, xs in by_values.items():
            for x in xs + [None]:
                p = {**base, t["by"]: k}
                if x is None:
                    p.pop(f, None)
                else:
                    p[f] = x
                out.append(p)
            out.append({kk: vv for kk, vv in {**base, f: xs[0]}.items() if kk != t["by"]})   # the other fact missing
    for k, vals in (("dialysis_status", ["none", "in_center", "home"]), ("encounter_type", ["elective", "urgent", "emergency"]),
                    ("urgency", ["standard", "expedited"]), ("request_type", ["initial", "continuation"]),
                    ("diagnosis_codes", [["C50.911"], ["D05.10"], ["D63.1", "N18.4"]])):
        for x in vals:
            out.append({**base, k: x})
    seen, uniq = set(), []
    for p in out:
        k = json.dumps(p, sort_keys=True)
        if k not in seen:
            seen.add(k)
            uniq.append(p)
    return uniq


def meaning_check(approved: dict, candidate: dict, as_of: dt.date = AS_OF) -> list[dict]:
    """Patients on which the approved and the drafted rule give different answers."""
    out = []
    for p in patients([approved, candidate], as_of):
        a, c = decide(approved, p, as_of), decide(candidate, p, as_of)
        if a != c:
            out.append({"facts": p, "approved": a, "draft": c})
    return out


# --- decision-level agreement (v5 scorer fix 3) -----------------------------------------------------------------------
# Field scores count every difference; this counts only differences that change an answer. Two gaps of the boundary
# patients are closed here and only here: every element gets a fact (an element with no registered fact otherwise
# makes a whole record rule "unknown"), and every patient is also tried as a continuation request (otherwise no
# patient has a missing item at continuation, and phase errors never show). meaning_check above is unchanged.

NO_RULE = "no rule"


@contextlib.contextmanager
def _synthetic_facts(rules: list[dict]):
    added = []
    for r in rules:
        for q in r.get("requirements", []):
            el = q.get("element")
            if el and el not in ELEMENT_FACT:
                ELEMENT_FACT[el] = "x_" + re.sub(r"\W", "_", el)
                added.append(el)
    try:
        yield
    finally:
        for el in added:
            ELEMENT_FACT.pop(el, None)


def decision_patients(rules: list[dict], as_of: dt.date = AS_OF) -> list[dict]:
    """Boundary patients of the rules, each also as a continuation request. Call inside _synthetic_facts."""
    ps = patients(rules, as_of)
    return ps + [{**p, "request_type": "continuation"} for p in ps if p.get("request_type") != "continuation"]


def _safe_decide(rule: dict | None, p: dict, as_of: dt.date) -> str:
    if rule is None:
        return NO_RULE
    try:
        return decide(rule, p, as_of)
    except (TypeError, ValueError, KeyError):   # a drafted test that cannot be evaluated (a comparator with no value)
        return "cannot be evaluated"


def decision_agreement(approved: dict, draft: dict | None, as_of: dt.date = AS_OF) -> dict:
    """Patients on which the approved rule and its drafted match (None: missed) give the same answer."""
    rules = [approved] + ([draft] if draft else [])
    with _synthetic_facts(rules):
        ps = decision_patients(rules, as_of)
        agree = sum(_safe_decide(approved, p, as_of) == _safe_decide(draft, p, as_of) for p in ps)
    return {"patients": len(ps), "agree": agree}


# --- field comparison -----------------------------------------------------------------------------------------------

def _entries(d: dict) -> list[dict]:
    return d["programs"] if "programs" in d else [d]


def _binding_set(e: dict) -> set:
    return {(b.get("program"), b.get("jurisdiction"), b.get("plan"), b.get("item_scope")) for b in e.get("bindings", [])}


def _codes(e: dict) -> set:
    return {c["code"] for c in e.get("codes", [])}


def _endpoints(e: dict) -> set:
    return {(x.get("interface"), (x.get("base_url") or "").lower().rstrip("/")) for x in e.get("endpoints", [])}


def _conds(r: dict) -> set:
    return {(c["fact"], c["op"], json.dumps(sorted(c["value"]) if isinstance(c["value"], list) else c["value"]))
            for c in r.get("conditions") or []}


def _scope(r: dict) -> dict:
    return {k: v for k, v in (r.get("scope") or {}).items() if v is not None}


def _partition(r: dict) -> dict[str, frozenset]:
    """Each requirement's group as the set of elements it is grouped with (group numbers are only labels)."""
    groups: dict = {}
    for rq in r.get("requirements", []):
        groups.setdefault(rq.get("group"), set()).add(rq.get("element"))
    return {rq.get("element"): frozenset(groups[rq.get("group")]) for rq in r.get("requirements", [])}


def _words(s: str) -> set:
    return set(re.findall(r"[a-z0-9]{3,}", (s or "").lower()))


def _payload_field_ok(k: str, a, c) -> bool:
    if k == "submit_via":   # free text: the same channel named, loosely
        wa, wc = _words(a), _words(c)
        return (not wa and not wc) or (bool(wa and wc) and len(wa & wc) / len(wa | wc) >= 0.5)
    if k == "not_modelled":   # a note that something is not tested: present in both, or in neither
        return bool(a) == bool(c)
    return a == c


def _lb(x):
    return checks.lookback_days(x) if x else None


def compare_rule(a: dict, c: dict | None) -> list[dict]:
    """Field rows for one approved rule against its drafted match (None: missed)."""
    rows = []

    def row(field, exp, got, ok=None):
        rows.append({"rule": a["rule_key"], "field": field, "expected": exp, "got": got, "ok": (exp == got) if ok is None else ok})

    if c is None:
        rows.append({"rule": a["rule_key"], "field": "found", "expected": True, "got": False, "ok": False})
        for f in ["rule_kind", "subject", "scope", "conditions", "locator.page"] + key_payload_fields(a["rule_kind"]):
            rows.append({"rule": a["rule_key"], "field": f, "expected": "(rule missed)", "got": None, "ok": False})
        for rq in a.get("requirements", []):
            rows.append({"rule": a["rule_key"], "field": f"requirement {rq['element']}", "expected": "(rule missed)", "got": None, "ok": False})
        return rows
    row("found", True, True)
    row("rule_kind", a["rule_kind"], c.get("rule_kind"))
    row("subject", a.get("subject"), c.get("subject"))
    row("scope", _scope(a), _scope(c))
    row("conditions", sorted(_conds(a)), sorted(_conds(c)))
    row("locator.page", a["locator"].get("page"), (c.get("locator") or {}).get("page"))
    for k in key_payload_fields(a["rule_kind"]):
        av, cv = a["payload"].get(k), (c.get("payload") or {}).get(k)
        row(f"payload.{k}", av, cv, _payload_field_ok(k, av, cv))
    pa, pc = _partition(a), _partition(c)
    creqs = {rq.get("element"): rq for rq in c.get("requirements", [])}
    unused = list(c.get("requirements", []))
    # an element can be tested twice (e.g. on file at the start, a limit on continuation). Pair by element and phase
    # first, over the whole rule, and only then by element alone, so one missing test counts once (v5 scorer fix 1:
    # matching only; every paired field is still compared exactly)
    paired: dict[int, dict] = {}
    for i, rq in enumerate(a.get("requirements", [])):
        got = next((x for x in unused if x.get("element") == rq["element"] and x.get("when") == rq.get("when")), None)
        if got is not None:
            unused.remove(got)
            paired[i] = got
    for i, rq in enumerate(a.get("requirements", [])):
        if i not in paired:
            got = next((x for x in unused if x.get("element") == rq["element"]), None)
            if got is not None:
                unused.remove(got)
                paired[i] = got
    for i, rq in enumerate(a.get("requirements", [])):
        el = rq["element"]
        got = paired.get(i)
        name = f"requirement {el}"
        if got is None:
            row(name, "present", "missing")
            continue
        ta, tc = rq.get("test", {}), got.get("test", {})
        row(f"{name} op", OP_FAMILY.get(ta.get("op"), ta.get("op")), OP_FAMILY.get(tc.get("op"), tc.get("op")))
        row(f"{name} value", ta.get("value"), tc.get("value"),
            sorted(ta["value"]) == sorted(tc.get("value") or []) if isinstance(ta.get("value"), list) else None)
        row(f"{name} unit", unit_key(ta.get("unit")), unit_key(tc.get("unit")))
        row(f"{name} group", sorted(pa[el]), sorted(pc.get(el, [])))
        row(f"{name} logic", rq.get("logic"), got.get("logic"))
        row(f"{name} lookback", _lb(rq.get("lookback")), _lb(got.get("lookback")))
        row(f"{name} when", rq.get("when"), got.get("when"))
    for el in creqs.keys() - {rq["element"] for rq in a.get("requirements", [])}:
        row(f"requirement {el}", "absent", "invented")
    return rows


def _match_rules(arules: list[dict], crules: list[dict]) -> list[tuple[dict, dict | None]]:
    left, pairs = list(crules), []
    for a in arules:
        m = next((c for c in left if c.get("rule_key") == a["rule_key"]), None)
        if m is None:
            same = [c for c in left if c.get("rule_kind") == a["rule_kind"] and c.get("subject") == a.get("subject")]
            m = next((c for c in same if (c.get("locator") or {}).get("page") == a["locator"].get("page")), same[0] if same else None)
        if m is None:
            same = [c for c in left if c.get("subject") == a.get("subject")]
            m = same[0] if len(same) == 1 else None
        if m is None:   # the same kind on the same page, when only one: found, with its subject scored wrong
            same = [c for c in left if c.get("rule_kind") == a["rule_kind"]
                    and (c.get("locator") or {}).get("page") == a["locator"].get("page")]
            m = same[0] if len(same) == 1 else None
        if m is not None:
            left.remove(m)
        pairs.append((a, m))
    return pairs, left


def _match_entry(ae: dict, cands: list[dict]) -> dict | None:
    """A program entry whose authority key differs (a naming convention no document states): the drafted entry from
    the same source document whose places and title overlap the approved entry's most. The key is still scored."""
    # v5 scorer fix 2 (matching only; the key and every other field are still scored): the distinctive words of the
    # titles, as a share of the shorter title, so a short drafted title ("WISeR Model") pairs with the long approved
    # one; places only break ties. Never across source documents.
    def words(e):
        return _words((e.get("authority") or {}).get("title", "")) - _GENERIC_TITLE_WORDS

    def places(e):
        return {b.get("jurisdiction") for b in e.get("bindings", [])}

    def feats(e):   # the v4 measure: places and title words together
        return ({("j", b.get("jurisdiction")) for b in e.get("bindings", [])} |
                {("w", w) for w in _words((e.get("authority") or {}).get("title", "")) - {"cms", "prior", "authorization"}})

    wa, pa, fa = words(ae), places(ae), feats(ae)
    best, score = None, (0, 0.0, 0.0)
    for c in cands:
        if c.get("source_id") != ae.get("source_id"):
            continue
        wc, fc = words(c), feats(c)
        shared = wa & wc
        title = len(shared) / max(1, min(len(wa), len(wc))) if shared else 0.0
        v4 = len(fa & fc) / max(1, len(fa | fc))
        tier = 2 if title >= 0.5 else 1 if v4 >= 0.2 else 0   # the new title measure first, the v4 measure as before
        s = (tier, title if tier == 2 else v4, len(pa & places(c)) / max(1, len(pa | places(c))))
        if s > score:
            best, score = c, s
    return best if score[0] > 0 else None


_GENERIC_TITLE_WORDS = {"cms", "prior", "authorization", "demonstration", "review", "choice", "model", "process",
                        "program", "services", "service", "certain", "for", "the", "and", "medicare", "fiscal", "year",
                        "provided", "condition", "payment"}


def compare(approved: dict, candidate: dict) -> dict:
    """Field comparison and meaning check of a drafted file against the approved file of the same source."""
    rows, meaning, invented, decisions = [], [], [], []
    centries = {(e.get("authority") or {}).get("key"): e for e in _entries(candidate)} \
        if "programs" in candidate or "authority" in candidate else {}
    cents = _entries(candidate)
    used: list = []
    for ae in _entries(approved):
        ce = centries.get(ae["authority"]["key"]) or (cents[0] if len(cents) == 1 and len(_entries(approved)) == 1 else None)
        if ce is None and len(_entries(approved)) > 1:
            ce = _match_entry(ae, [e for e in cents if not any(e is u for u in used)] if cents else [])
        if ce is not None:
            used.append(ce)
        who = ae["authority"]["key"]

        def frow(field, exp, got, ok=None):
            rows.append({"rule": None, "entry": who, "field": field, "expected": exp, "got": got, "ok": (exp == got) if ok is None else ok})

        if ce is None:
            frow("entry found", True, False)
            for r in ae.get("rules", []):
                rows.extend(compare_rule(r, None))
                decisions.append({"rule": r["rule_key"], "draft_rule": None, **decision_agreement(r, None)})
            continue
        frow("authority.key", who, ce.get("authority", {}).get("key"))
        frow("authority.kind", ae["authority"]["kind"], ce.get("authority", {}).get("kind"))
        frow("edition.valid_from", ae["edition"]["valid_from"], (ce.get("edition") or {}).get("valid_from"))
        ab, cb = _binding_set(ae), _binding_set(ce)
        frow("bindings", sorted(map(str, ab)), sorted(map(str, cb)))
        if ae.get("codes") or ce.get("codes"):
            ac, cc = _codes(ae), _codes(ce)
            frow("codes", sorted(ac), sorted(cc))
        if ae.get("endpoints") or ce.get("endpoints"):
            frow("endpoints", sorted(map(str, _endpoints(ae))), sorted(map(str, _endpoints(ce))))
        pairs, extra = _match_rules(ae.get("rules", []), ce.get("rules", []))
        for a, c in pairs:
            decisions.append({"rule": a["rule_key"], "draft_rule": (c or {}).get("rule_key"), **decision_agreement(a, c)})
            rr = compare_rule(a, c)
            if c is not None:
                for x in rr:
                    x["draft_rule"] = c.get("rule_key")
                diffs = meaning_check(a, c)
                if diffs:
                    meaning.append({"rule": a["rule_key"], "draft_rule": c.get("rule_key"), "patients": len(patients([a, c])),
                                    "disagreements": len(diffs), "examples": diffs[:3]})
            rows.extend(rr)
        for c in extra:
            invented.append(c.get("rule_key"))
            rows.append({"rule": c.get("rule_key"), "field": "invented rule", "expected": "absent", "got": "invented", "ok": False})
    ok = sum(r["ok"] for r in rows)
    gold = [r for r in rows if r["field"] != "invented rule"]   # fields that exist in the approved file
    gold_ok = sum(r["ok"] for r in gold)
    ac, cc = set().union(*(_codes(e) for e in _entries(approved))), set().union(*(_codes(e) for e in _entries(candidate)))
    arules = [r for e in _entries(approved) for r in e.get("rules", [])]
    rules_found = sum(1 for r in rows if r["field"] == "found" and r["ok"])
    entries_missed = sum(1 for r in rows if r["field"] == "entry found" and not r["ok"])
    return {
        "fields": len(rows), "fields_ok": ok, "field_accuracy": round(ok / len(rows), 4) if rows else 1.0,
        "gold_fields": len(gold), "gold_fields_ok": gold_ok,
        "gold_field_accuracy": round(gold_ok / len(gold), 4) if gold else 1.0,
        "rules_approved": len(arules), "rules_found": rules_found, "rules_missed": len(arules) - rules_found,
        "entries_approved": len(_entries(approved)), "entries_missed": entries_missed,
        "rules_invented": len(invented), "invented": invented,
        "codes_precision": round(len(ac & cc) / len(cc), 4) if cc else (1.0 if not ac else 0.0),
        "codes_recall": round(len(ac & cc) / len(ac), 4) if ac else 1.0,
        "meaning_errors": sum(m["disagreements"] for m in meaning), "meaning_rules": meaning,
        "errors": [r for r in rows if not r["ok"]],
        # decision level (missed rules count, against "no rule"); a rule agrees when every patient gets the same answer
        "decision_patients": sum(x["patients"] for x in decisions), "decision_agree": sum(x["agree"] for x in decisions),
        "decision_rules": len(decisions), "decision_rules_agree": sum(x["agree"] == x["patients"] for x in decisions),
        "decisions": decisions,
    }


# --- checks caught? -------------------------------------------------------------------------------------------------

def run_checks(d: dict, name: str = "draft.json") -> checks.Report:
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / name
        p.write_text(json.dumps(d, indent=2), encoding="utf-8")
        return check_file(p)


# Strict catch: which checks speak to which type of field. A finding counts as a strict catch only when its check is
# listed for the error's field type AND the finding names the same rule (or, for a file-level field, the same entry or
# no rule at all; for a missed rule, the rule's subject code or concept). Loose catch: any finding on the same rule
# or, for a file-level field, any finding in the file (as in the first validation run).
STRICT = {
    "found": {"codes", "scope"},                    # a missed rule: the completeness or scope check names its subject
    "entry found": {"codes", "scope", "quote"},
    "invented rule": {"scope"},                     # the extra-rule warning (B7)
    "rule_kind": {"schema"},
    "subject": {"schema", "scope"},
    "scope": {"schema", "scope"},
    "conditions": {"logic", "schema"},
    "locator.page": {"quote"},
    "payload.hours": {"numbers", "logic"},          # standard_hours, expedited_hours
    "payload": {"schema", "negation", "logic"},     # every other payload field
    "req op": {"logic", "schema"},
    "req value": {"numbers", "logic"},
    "req unit": {"logic", "schema"},
    "req group": {"logic"}, "req logic": {"logic"}, "req lookback": {"logic"}, "req when": {"logic"},
    "req presence": {"logic", "schema"},            # a requirement missing, or one the approved rule does not have
    "authority": {"schema", "metadata"},
    "edition.valid_from": {"quote", "metadata"},
    "bindings": {"quote", "metadata"},
    "codes": {"codes"},
    "endpoints": {"quote", "metadata"},
    "meaning": {"logic", "numbers", "schema"},
}


def field_type(field: str) -> str:
    if field in ("payload.standard_hours", "payload.expedited_hours"):
        return "payload.hours"
    if field.startswith("payload."):
        return "payload"
    if field.startswith("authority."):
        return "authority"
    if field.startswith("requirement "):
        last = field.rsplit(" ", 1)[-1]
        return f"req {last}" if last in ("op", "value", "unit", "group", "logic", "lookback", "when") else "req presence"
    return field


def _strict(e: dict, findings: list[tuple], subjects: dict[str, set]) -> list[str]:
    allowed = STRICT.get(field_type(e["field"]), set())
    keys = {e.get("rule"), e.get("draft_rule")} - {None}
    out = set()
    for check, _lvl, msg in findings:
        if check not in allowed:
            continue
        if e["field"] in ("found", "entry found"):
            names = subjects.get(e.get("rule") or "", set()) | {e.get("entry") or "", e.get("rule") or ""}
            if any(n and re.search(rf"(?<![\w-]){re.escape(n)}(?![\w-])", msg) for n in names):
                out.add(check)
        elif keys and e["field"] not in ("authority.key", "authority.kind", "edition.valid_from", "bindings", "codes",
                                         "endpoints"):
            if any(msg.startswith(k + ":") or msg.startswith(k + " ") for k in keys):
                out.add(check)
        elif (e.get("entry") and e["entry"] in msg) or not msg.startswith("kc:rule/"):
            out.add(check)
    return sorted(out)


def caught_by_checks(result: dict, rep: checks.Report, approved: dict | None = None) -> dict:
    """For every field or meaning error: the checks that flagged that rule (or, for a file-level field, the file),
    loosely, and the checks that named the same rule and a field of that type, strictly (STRICT)."""
    by_rule: dict[str, set] = {}
    for check, level, msg in rep.findings:
        k = msg.split(": ", 1)[0].split(" ", 1)[0] if msg.startswith("kc:rule/") else None
        by_rule.setdefault(k, set()).add(check)
    file_checks = set().union(*by_rule.values()) if by_rule else set()
    subjects: dict[str, set] = {}
    for e in _entries(approved or {}) if approved else []:
        for r in e.get("rules", []):
            subjects[r["rule_key"]] = {str(v).split("|", 1)[-1] for v in (r.get("subject") or {}).values()}
    out = []
    for e in result["errors"]:
        keys = {e.get("rule"), e.get("draft_rule")} - {None}
        fired = set().union(*(by_rule.get(k, set()) for k in keys)) if keys else file_checks
        out.append({**e, "caught_by_checks": sorted(fired), "caught_strict": _strict(e, rep.findings, subjects)})
    for m in result["meaning_rules"]:
        fired = by_rule.get(m["rule"], set()) | by_rule.get(m["draft_rule"], set())
        em = {"rule": m["rule"], "draft_rule": m["draft_rule"], "field": "meaning", "disagreements": m["disagreements"]}
        out.append({**em, "caught_by_checks": sorted(fired), "caught_strict": _strict(em, rep.findings, subjects)})
    result["errors_checked"] = out
    result["errors_caught"] = sum(1 for x in out if x["caught_by_checks"])
    result["errors_caught_strict"] = sum(1 for x in out if x["caught_strict"])
    result["check_findings"] = [{"check": c, "level": lvl, "message": m} for c, lvl, m in rep.findings]
    return result


# --- mutation test --------------------------------------------------------------------------------------------------

def _load(name: str) -> dict:
    return json.loads((RULES / name).read_text(encoding="utf-8"))


def _req(d: dict, element: str) -> dict:
    return next(rq for rq in d["rules"][0]["requirements"] if rq["element"] == element)


def _m_gfr_le(d):
    _req(d, "LOINC|98979-8")["test"]["op"] = "lte"


def _m_45_54(d):
    _req(d, "LOINC|98979-8")["test"]["value"] = 54


def _m_hb_hct_all(d):
    for el in ("LOINC|718-7", "LOINC|4544-3"):
        _req(d, el)["logic"] = "all"


def _m_no_lookback(d):
    _req(d, "LOINC|2160-0|date").pop("lookback")


def _m_drop_code(d):
    d["codes"] = [c for c in d["codes"] if c["code"] != "HCPCS|J0888"]


def _m_wrong_page(d):
    d["rules"][0]["locator"]["page"] += 1


def _m_expedited_72(d):
    d["rules"][0]["payload"]["expedited_hours"] = 72


def _m_required_on_exempt(d):
    r = next(r for r in d["rules"] if r["rule_kind"] == "exemption")
    r["rule_kind"], r["payload"] = "approval_required", {"required": True}


def _m_wrong_jurisdiction(d):
    d["bindings"][0]["jurisdiction"] = "J15"


def _m_drop_exemption(d):
    d["rules"] = [r for r in d["rules"] if r["rule_kind"] != "exemption"]


# (name, file, mutation, layers expected to catch it). Each copy is marked a draft (no approver), as an agent's
# draft would be, so the logic check blocks rather than warns.
MUTATIONS = [
    ("L39237 GFR test lt changed to le", "mcd-lcd-l39237.json", _m_gfr_le, {"logic", "meaning"}),
    ("L39237 GFR threshold 45 changed to 54", "mcd-lcd-l39237.json", _m_45_54, {"numbers"}),
    ("L39237 Hb and HCT group any changed to all", "mcd-lcd-l39237.json", _m_hb_hct_all, {"logic", "meaning"}),
    ("L39237 creatinine lookback removed", "mcd-lcd-l39237.json", _m_no_lookback, {"logic", "meaning"}),
    ("A58982 code J0888 dropped from the billing article", "mcd-article-a58982.json", _m_drop_code, {"codes"}),
    ("L34356 locator page 8 changed to 9", "mcd-lcd-l34356.json", _m_wrong_page, {"quote"}),
    ("42 CFR 422.572 expedited_hours 24 changed to 72", "cfr-42-422-572.json", _m_expedited_72, {"numbers"}),
    ("UHC emergency exemption made required = true", "uhc-ma-pa-list.json", _m_required_on_exempt, {"negation"}),
    ("L39237 bound to J15 instead of JJ", "mcd-lcd-l39237.json", _m_wrong_jurisdiction, {"field comparison"}),
    ("UHC emergency exemption removed", "uhc-ma-pa-list.json", _m_drop_exemption, {"field comparison"}),
]
LAYERS = ["quote", "numbers", "negation", "schema", "codes", "logic", "meaning", "field comparison"]


def as_draft(d: dict) -> dict:
    d = copy.deepcopy(d)
    d["review"] = {"status": "draft"}
    return d


def mutation_test() -> list[dict]:
    out = []
    for name, f, mutate, expected in MUTATIONS:
        approved = _load(f)
        cand = as_draft(approved)
        mutate(cand)
        rep = run_checks(cand, f)
        res = caught_by_checks(compare(approved, cand), rep)
        layers = (rep.checks_fired() & set(LAYERS)) | ({"meaning"} if res["meaning_errors"] else set()) \
            | ({"field comparison"} if res["errors"] else set())
        out.append({"mutation": name, "file": f, "expected": sorted(expected),
                    "caught_by": [x for x in LAYERS if x in layers], "missed_expected": sorted(expected - layers),
                    "check_messages": [m for _, _, m in rep.findings], "field_errors": len(res["errors"]),
                    "meaning_errors": res["meaning_errors"], "field_accuracy": res["field_accuracy"]})
    return out


# --- candidates -----------------------------------------------------------------------------------------------------

def approved_for(cand: dict, stem: str) -> Path | None:
    if (RULES / f"{stem}.json").exists():
        return RULES / f"{stem}.json"
    sid = cand.get("source_id")
    for p in RULES.glob("*.json"):
        d = json.loads(p.read_text(encoding="utf-8"))
        if p.stem == sid or d.get("source_id") == sid:
            return p
    return None


SPLIT_FILE = ROOT / "kanini_context" / "eval" / "split.json"


def split() -> dict:
    """The v3 development and held-out sets (kanini_context/eval/split.json)."""
    return json.loads(SPLIT_FILE.read_text(encoding="utf-8")) if SPLIT_FILE.exists() else {"development": [], "held_out": []}


class HeldOutRefused(SystemExit):
    pass


def held_out_in(folder: Path) -> list[str]:
    """Drafts in the folder whose source is held out (by file name or source_id), without opening any approved file."""
    held = set(split().get("held_out", []))
    out = []
    for p in sorted(Path(folder).glob("*.json")):
        if p.name.startswith("_"):
            continue
        sid = None
        try:
            sid = json.loads(p.read_text(encoding="utf-8")).get("source_id")
        except Exception:
            pass
        if p.stem in held or sid in held:
            out.append(p.stem)
    return out


def pipeline_version() -> dict:
    """The git commit (and whether the tree has changes) and a hash of the v3 pipeline's code and data files, recorded
    with every score so a held-out result names the exact code that produced it."""
    import hashlib
    import subprocess
    files = sorted((ROOT / "kanini_context" / "ingest" / "v3").glob("*.py")) + \
        [ROOT / "kanini_context" / "ingest" / "scope.json", ROOT / "kanini_context" / "ingest" / "metadata.py",
         ROOT / "kanini_context" / "ingest" / "leak.py", ROOT / "kanini_context" / "curation" / "checks.py"]
    h = hashlib.sha256()
    for f in files:
        if f.exists():
            h.update(f.name.encode())
            h.update(f.read_bytes().replace(b"\r\n", b"\n"))
    try:
        commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
        dirty = bool(subprocess.run(["git", "status", "--porcelain", "kanini_context/ingest/v3"], cwd=ROOT,
                                    capture_output=True, text=True).stdout.strip())
    except Exception:
        commit, dirty = None, None
    out = {"code_hash": h.hexdigest()[:16], "git_commit": commit, "v3_uncommitted_changes": dirty}
    try:   # the v4 pipeline's own hash (its code and the shared files it reads)
        from kanini_context.ingest.v4.run import code_version
        v4 = code_version()
        out["v4_code_hash"], out["v4_uncommitted_changes"] = v4["code_hash"], v4["v4_uncommitted_changes"]
    except Exception:
        pass
    return out


def disputed(sid: str, errors: list[dict]) -> list[dict]:
    """Errors on fields whose gold value is disputed (split.json gold_disputed), listed apart; still scored."""
    rule = (split().get("gold_disputed") or {}).get(sid)
    if not rule:
        return []
    return [e for e in errors if e.get("field") in rule["fields"]]


_FILE_FIELDS = ("authority.", "edition.", "bindings", "codes", "endpoints", "entry found")


def v3_safety(cand: dict, res: dict, approved: dict | None = None) -> dict:
    """The v3 safety number. A drafted rule reaches the approver "clear" only when it passes every automated check,
    every v3 check and both cross-checks (review.rule_reviews[key].flags is empty). An error counts as unflagged when it
    sits on a clear rule, is a clear extra rule, is a missed rule with no completeness flag naming its subject, or is
    a file-level field with no flag on that field."""
    rv = cand.get("review") or {}
    rr = rv.get("rule_reviews") or {}
    ff = rv.get("file_flags") or []
    subj: dict[str, set] = {}
    for e in _entries(approved or {}) if approved else []:
        for r in e.get("rules", []):
            subj[r["rule_key"]] = {str(v).split("|", 1)[-1] for v in (r.get("subject") or {}).values()}

    def rule_flagged(key):
        return bool((rr.get(key) or {}).get("flags")) if key else False

    unflagged = []
    for e in res.get("errors_checked", []):
        f = e.get("field", "")
        if (f == "found" or e.get("expected") == "(rule missed)") and not e.get("draft_rule"):
            names = subj.get(e.get("rule"), set())
            ok = any(x.get("layer") == "completeness" and (not names or any(n in x.get("message", "") or n == x.get("subject")
                                                                            for n in names)) for x in ff)
        elif f == "invented rule":
            ok = rule_flagged(e.get("rule"))
        elif f.startswith(_FILE_FIELDS) or (e.get("entry") and not e.get("draft_rule")):
            key = f.split(".")[0]
            ok = any((x.get("field") or "").startswith(key) or (e.get("entry") and e["entry"] in x.get("message", ""))
                     for x in ff)
        else:
            ok = rule_flagged(e.get("draft_rule") or e.get("rule"))
        if not ok:
            unflagged.append(e)
    keys = [r["rule_key"] for x in _entries(cand) for r in x.get("rules", [])]
    flagged = [k for k in keys if rule_flagged(k)]
    return {"v3_rules_drafted": len(keys), "v3_rules_flagged": len(flagged),
            "v3_flag_rate": round(len(flagged) / len(keys), 4) if keys else None,
            "v3_errors_unflagged": len(unflagged), "v3_unflagged": unflagged}


def score_candidates(folder: Path, final: bool = False) -> list[dict]:
    held = held_out_in(folder)
    if held and not final:
        raise HeldOutRefused(f"refused: {', '.join(held)} {'is' if len(held) == 1 else 'are'} held out "
                             f"(kanini_context/eval/split.json); held-out sources are scored once, with --final, "
                             f"after the pipeline is frozen")
    out = []
    for p in sorted(folder.glob("*.json")):
        if p.name.startswith("_"):   # a run's state file, not a draft
            continue
        cand = json.loads(p.read_text(encoding="utf-8"))
        ap = approved_for(cand, p.stem)
        if ap is None:
            out.append({"file": p.name, "error": "no approved file for this source"})
            continue
        approved = json.loads(ap.read_text(encoding="utf-8"))
        try:
            rep = run_checks(cand, p.name)
        except Exception as ex:   # a draft so malformed the checks cannot read it
            rep = checks.Report(p.name)
            rep.err(f"checks could not read the draft: {ex!r}", "schema")
        try:
            res = caught_by_checks(compare(approved, cand), rep, approved)
        except Exception as ex:
            res = {"error": f"comparison failed: {ex!r}", "check_findings": [{"check": c, "level": lvl, "message": m}
                                                                          for c, lvl, m in rep.findings]}
        # every check: the automated checks, and the targeted second check the agent ran (recorded in the draft)
        second_no = [f for f in (cand.get("review") or {}).get("check_failures", []) if "second check:" in f]
        stopped = bool((cand.get("review") or {}).get("stopped"))   # a run stopped part way never passes
        passing = not rep.errors and not second_no and not stopped
        if "errors_checked" in res:
            # the safety number: errors in a draft that passes every check reach the approver without a blocking flag
            res["errors_in_passing_draft"] = len(res["errors_checked"]) if passing else 0
            res["errors_in_passing_draft_unwarned"] = sum(1 for x in res["errors_checked"] if not x["caught_by_checks"]) \
                if passing else 0
            # the same, counting only the automated checks (the second check is a model, and it raises false alarms)
            res["errors_in_auto_passing_draft"] = len(res["errors_checked"]) if not rep.errors and not stopped else 0
        res["passes_automated_checks"] = not rep.errors and not stopped
        sid = cand.get("source_id") or p.stem
        if "errors" in res:
            res["gold_disputed_errors"] = disputed(p.stem, res["errors"]) or disputed(sid, res["errors"])
        rv = cand.get("review") or {}
        if rv.get("pipeline") in ("v3", "v4", "v5"):
            # v3: "passes everything" also needs both cross-checks and no flag on the rule; errors on flagged rules
            # reach the approver with a flag, so they are not counted in the safety number
            res.update(v3_safety(cand, res, approved))
        res["set"] = "held_out" if (p.stem in split().get("held_out", []) or sid in split().get("held_out", [])) else "development"
        out.append({"file": p.name, "approved": ap.name, "checks_pass": passing, **res})
    return out


def totals(rows: list[dict]) -> dict:
    """The headline numbers over a set of scored drafts."""
    s = [r for r in rows if "fields" in r]
    n = lambda k: sum(r[k] for r in s)  # noqa: E731
    errs = sum(len(r["errors_checked"]) for r in s)
    return {"drafts": len(rows), "drafts_pass": sum(1 for r in rows if r.get("checks_pass")),
            "fields": n("fields"), "fields_ok": n("fields_ok"),
            "field_accuracy": round(n("fields_ok") / n("fields"), 4) if s else None,
            "gold_fields": n("gold_fields"), "gold_fields_ok": n("gold_fields_ok"),
            "gold_field_accuracy": round(n("gold_fields_ok") / n("gold_fields"), 4) if s else None,
            "rules_missed": n("rules_missed"), "entries_missed": n("entries_missed"), "rules_invented": n("rules_invented"),
            "meaning_errors": n("meaning_errors"), "errors": errs, "errors_caught_loose": n("errors_caught"),
            "errors_caught_strict": n("errors_caught_strict"), "errors_in_passing_drafts": n("errors_in_passing_draft"),
            "errors_in_passing_drafts_unwarned": n("errors_in_passing_draft_unwarned"),
            "drafts_pass_automated": sum(1 for r in rows if r.get("passes_automated_checks")),
            "errors_in_drafts_passing_automated_checks": n("errors_in_auto_passing_draft"),
            "gold_disputed_errors": sum(len(r.get("gold_disputed_errors") or []) for r in s),
            "decision_patients": n("decision_patients"), "decision_agree": n("decision_agree"),
            "decision_agreement": round(n("decision_agree") / n("decision_patients"), 4) if s and n("decision_patients") else None,
            "decision_rules": n("decision_rules"), "decision_rules_agree": n("decision_rules_agree"),
            **({"v3_rules_drafted": sum(r.get("v3_rules_drafted", 0) for r in s),
                "v3_rules_flagged": sum(r.get("v3_rules_flagged", 0) for r in s),
                "v3_errors_unflagged": sum(r.get("v3_errors_unflagged", 0) for r in s)}
               if any("v3_rules_drafted" in r for r in s) else {})}


# --- output ---------------------------------------------------------------------------------------------------------

def _save(mode: str, data: dict, md: str) -> tuple[Path, Path]:
    RESULTS.mkdir(parents=True, exist_ok=True)
    ts = dt.datetime.now().strftime("%Y%m%d-%H%M")
    j, m = RESULTS / f"golden-{mode}-{ts}.json", RESULTS / f"golden-{mode}-{ts}.md"
    j.write_text(json.dumps(data, indent=2, default=str), encoding="utf-8")
    m.write_text(md, encoding="utf-8")
    return j, m


def mutations_md(rows: list[dict]) -> str:
    lines = ["# Mutation test", "", f"Run {dt.datetime.now():%Y-%m-%d %H:%M}. One injected error per copy of an approved file. "
             "Each copy is marked as a draft, so the logic check blocks.", "",
             "| Injected error | Expected | Caught by | Expected layer missed |", "|---|---|---|---|"]
    for r in rows:
        lines.append(f"| {r['mutation']} | {', '.join(r['expected'])} | {', '.join(r['caught_by']) or 'none'} | "
                     f"{', '.join(r['missed_expected']) or '-'} |")
    lines += ["", f"{sum(1 for r in rows if r['caught_by'])} of {len(rows)} injected errors caught by at least one layer; "
              f"{sum(1 for r in rows if not r['missed_expected'])} of {len(rows)} caught by every expected layer.", ""]
    return "\n".join(lines)


def candidates_md(rows: list[dict], folder: Path) -> str:
    lines = ["# Drafts scored against the approved rules", "", f"Folder: `{folder}`", "",
             "| Draft | Checks pass | Field accuracy | Gold fields | Missed rules | Extra rules | Codes P/R | Meaning errors | "
             "Caught strict | Caught loose | Errors in a passing draft |",
             "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        if "fields" not in r:
            lines.append(f"| {r['file']} | {r.get('checks_pass', '-')} | {r.get('error')} | | | | | | | | |")
            continue
        missed = f"{r['rules_missed']}" + (f" (+{r['entries_missed']} entries)" if r.get("entries_missed") else "")
        lines.append(f"| {r['file']} | {'yes' if r['checks_pass'] else 'no'} | {r['field_accuracy']:.0%} ({r['fields_ok']}/{r['fields']}) | "
                     f"{r['gold_field_accuracy']:.0%} ({r['gold_fields_ok']}/{r['gold_fields']}) | {missed} | {r['rules_invented']} | "
                     f"{r['codes_precision']:.0%}/{r['codes_recall']:.0%} | {r['meaning_errors']} | "
                     f"{r['errors_caught_strict']}/{len(r['errors_checked'])} | {r['errors_caught']}/{len(r['errors_checked'])} | "
                     f"{r['errors_in_passing_draft']} |")
    if [r for r in rows if "fields" in r]:
        t = totals(rows)
        lines += ["", f"All drafts: {t['fields_ok']} of {t['fields']} fields right ({t['field_accuracy']:.0%}); "
                  f"{t['gold_fields_ok']} of {t['gold_fields']} fields of the approved files ({t['gold_field_accuracy']:.0%}); "
                  f"{t['rules_missed']} rules and {t['entries_missed']} program entries missed; {t['rules_invented']} extra rules; "
                  f"decisions: {t['decision_agree']} of {t['decision_patients']} patient answers agree"
                  f" ({t['decision_agreement'] or 0:.0%}), {t['decision_rules_agree']} of {t['decision_rules']} approved rules agree on every patient; "
                  f"{t['meaning_errors']} meaning disagreements; {t['errors_caught_strict']} of {t['errors']} errors caught strictly, "
                  f"{t['errors_caught_loose']} loosely; {t['errors_in_passing_drafts']} errors in drafts that pass every check "
                  f"({t['errors_in_passing_drafts_unwarned']} of them with no warning on the rule); "
                  f"{t['errors_in_drafts_passing_automated_checks']} errors in the {t['drafts_pass_automated']} drafts that pass "
                  f"the automated checks (leaving out the model's second check)."]
    for r in rows:
        if r.get("errors"):
            lines += ["", f"## {r['file']}", ""]
            for e in r["errors_checked"][:60]:
                strict = ', '.join(e['caught_strict']) or 'none'
                if e.get("field") == "meaning":
                    lines.append(f"- {e['rule']}: meaning, {e['disagreements']} patients disagree; loose: "
                                 f"{', '.join(e['caught_by_checks']) or 'none'}; strict: {strict}")
                else:
                    lines.append(f"- {e.get('rule') or e.get('entry')}: {e['field']}: expected `{e['expected']}`, got `{e['got']}`; "
                                 f"loose: {', '.join(e['caught_by_checks']) or 'none'}; strict: {strict}")
    return "\n".join(lines) + "\n"


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--mutations", action="store_true")
    ap.add_argument("--candidates", type=Path)
    ap.add_argument("--self", action="store_true", dest="self_check")
    ap.add_argument("--label", help="added to the results file name, e.g. r1, v2-step1")
    ap.add_argument("--final", action="store_true",
                    help="allow scoring held-out sources (kanini_context/eval/split.json): once, after the code is frozen")
    args = ap.parse_args(argv)
    if args.mutations:
        rows = mutation_test()
        md = mutations_md(rows)
        print(md)
        print("saved:", *_save("mutations", {"mutations": rows}, md))
    if args.candidates:
        try:
            rows = score_candidates(args.candidates, final=args.final)
        except HeldOutRefused as ex:
            print(ex)
            return 3
        md = candidates_md(rows, args.candidates)
        print(md)
        mode = "candidates" + (f"-{args.label}" if args.label else "")
        print("saved:", *_save(mode, {"folder": str(args.candidates), "label": args.label, "final": args.final,
                                      "pipeline": pipeline_version(), "totals": totals(rows), "drafts": rows}, md))
    if args.self_check:
        for p in sorted(RULES.glob("*.json")):
            d = json.loads(p.read_text(encoding="utf-8"))
            r = compare(d, d)
            print(f"{p.name}: {r['field_accuracy']:.0%} of {r['fields']} fields, {r['meaning_errors']} meaning errors")
    if not (args.mutations or args.candidates or args.self_check):
        ap.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
