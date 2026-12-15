"""v5 checks added on top of v4's (v4 is not changed).

- route_check: v4's route check, following guide line 3. A portal that holds a named tool, a menu choice inside the
  tool ("select X from the dropdown menu"), and a longer name that holds a shorter route name ("Use the X tool") are not
  counted as separate routes.
- consider_list_check: guide line 5. A standalone rule built from a list of conditions to be considered, ruled out or
  documented is flagged: the list is one documentation item, not a rule. From 15 December 2026 the rule is flagged
  whether or not it cites the list items: its cited passage is the lead-in of such a list.
- threshold_check: a test with no value ("present") on a lab element, where the cited passage states a number with a
  unit for the same element, is flagged: the number was likely dropped.
- split_check: two drafted rules from the same passage group with the same kind, subject and phase are flagged as a
  possible split of one rule.
"""
from __future__ import annotations

import re

from kanini_context.curation.pdftext import normalise
from kanini_context.ingest.v4 import draft as dr

PORTAL = re.compile(r"\b(portal|website|hub|app)\b", re.I)
TOOL = re.compile(r"\btool\b", re.I)
CONSIDER = re.compile(r"\b(?:be|been|are|is)\s+(?:\w+,?\s+){0,3}?(?:considered|ruled out|excluded)\b|\brule[sd]? out\b",
                      re.I)
GUIDE5 = ("guide line 5: this rule is built from a list of conditions to be considered, ruled out or documented; such a "
          "list is one documentation item of the record rule, not a rule of its own")


def _cited_text(t, rec: dict) -> str:
    text = " ".join(t.by_id[n]["text"] for n in rec.get("source_nodes") or [] if n in t.by_id)
    for n in rec.get("source_nodes") or []:
        for c in (t.by_id.get(n) or {}).get("cells_detail") or []:
            text += " " + c["text"]
        for f in (t.by_id.get(n) or {}).get("footnotes") or []:
            text += " " + t.by_id.get(f, {}).get("text", "")
    return normalise(text)


def menu_choice(name: str, text: str) -> bool:
    n = re.escape(name)
    return bool(re.search(rf"\b(?:select|choose|click)\s+(?:the\s+)?{n}\b|{n}\s+(?:from|in)\s+the\s+(?:drop-?down\s+)?"
                          rf"(?:menu|list|tab)\b|{n}\s+(?:tab|link|button)\b", text, re.I))


LEAD_VERB = re.compile(r"^(?:use|go to|visit|access|log in to|sign in to|submit (?:through|via|on))\s+(?:the\s+)?", re.I)


def same_route(names: list[str]) -> dict[str, str]:
    """Each route name and the route it counts as: a leading verb ("Use the") is not part of the name, and a name that
    holds a shorter route name counts as that route."""
    bare = {a: LEAD_VERB.sub("", a).strip() or a for a in names}
    out = {}
    for a in names:
        inner = [bare[b] for b in names if b != a and bare[b].lower() in bare[a].lower() and bare[b] != bare[a]]
        out[a] = min(inner, key=len) if inner else bare[a]
    return out


def route_check(t, rule: dict, rec: dict, routes: list[dict]) -> list[dict]:
    if rule.get("rule_kind") != "approval_required":
        return []
    text = _cited_text(t, rec)
    names = {r["key"]: r["name"] for r in routes if r["key"] != "other"}
    canon = same_route(list(names.values()))
    named = []
    for k, nm in names.items():
        rx = dict(dr.GENERIC_ROUTES).get(nm)
        if not ((rx and re.search(rx, text, re.I)) or (not rx and nm.lower() in text.lower())):
            continue
        if menu_choice(nm, text):
            continue   # a menu choice inside the tool (guide line 3)
        if PORTAL.search(nm) and any(TOOL.search(o) and o.lower() in text.lower() for o in names.values() if o != nm):
            continue   # the portal that holds a named tool (guide line 3)
        named.append(canon[nm])
    have = {canon.get(x, x) for x in rec.get("routes") or []}
    miss = list(dict.fromkeys(x for x in named if x not in have))
    return [{"layer": "route", "message": f"the cited words name the route {x!r}, which the rule does not list"}
            for x in miss]


def _introduces_list(t, nid: str) -> bool:
    """The node is the lead-in of a list: a list item names it as its lead-in, or it ends with a colon."""
    n = t.by_id.get(nid) or {}
    return n.get("kind") not in ("li", "list_item") and (
        n.get("text", "").rstrip().endswith(":") or any(x.get("lead_in") == nid for x in t.by_id.values()))


def consider_list_check(t, rule: dict, rec: dict) -> list[dict]:
    """A rule built from a list of conditions to consider or rule out: its cited passage, apart from list items, is one
    node that introduces a list and says the list is to be considered, ruled out or excluded. Flagged whether or not
    the list items are cited. A rule that cites other passages too (a record rule holding the list as one item) is not
    flagged."""
    if rule.get("rule_kind") not in ("documentation_requirement", "coverage_criteria"):
        return []
    src = [n for n in rec.get("source_nodes") or [] if n in t.by_id]
    items = [n for n in src if "/li_" in n or t.by_id[n].get("kind") in ("li", "list_item")]
    intro = [n for n in src if n not in items]
    if len(intro) > 1:
        return []
    if intro:
        if not (_introduces_list(t, intro[0]) and CONSIDER.search(normalise(t.by_id[intro[0]]["text"]))):
            return []
        return [{"layer": "guide", "message": GUIDE5}]
    if len(items) < 2:
        return []
    leads = {t.by_id[n].get("lead_in") for n in items} - {None}
    words = " ".join(t.by_id[x]["text"] for x in leads if x in t.by_id) or \
        " ".join(t.by_id[n].get("lead") or "" for n in items)
    return [{"layer": "guide", "message": GUIDE5}] if CONSIDER.search(normalise(words)) else []


# --- the threshold check ------------------------------------------------------------------------------------------------
# How a document names each lab element, and the units its numbers are stated in. The element words for Hb, Hct, eGFR,
# creatinine clearance and serum creatinine are v3's (phrases.ELEMENT_WORDS); ferritin and TSAT are added here.
LAB_WORDS = {
    "LOINC|718-7": r"\b(?:Hb|Hgb|hemoglobin|haemoglobin)\b",
    "LOINC|4544-3": r"\b(?:HCT|Hct|hematocrit|haematocrit)\b",
    "LOINC|98979-8": r"\b(?:e?GFR|glomerular filtration rate)\b",
    "LOINC|2164-2": r"\bcreatinine clearance\b|\bCrCl\b",
    "LOINC|2160-0": r"\b(?:serum )?creatinine\b(?! clearance)",
    "LOINC|2276-4": r"\b(?:serum )?ferritin\b",
    "LOINC|2502-3": r"\bTSAT\b|\btransferrin saturation\b",
}
LAB_UNITS = {
    "LOINC|718-7": r"g\s*/\s*d[lL]", "LOINC|4544-3": r"%|percent", "LOINC|98979-8": r"m[lL]\s*/\s*min",
    "LOINC|2164-2": r"m[lL]\s*/\s*min", "LOINC|2160-0": r"mg\s*/\s*d[lL]", "LOINC|2276-4": r"ng\s*/\s*m[lL]|mcg\s*/\s*L",
    "LOINC|2502-3": r"%|percent",
}
NUM = r"\d+(?:\.\d+)?"
# a sentence that reports risk or evidence states a number as background, not as a limit
BACKGROUND = re.compile(r"\b(?:literature|studies|study|trials? (?:showed|found)|evidence|risks?|associated with)\b", re.I)


def stated_number(text: str, el: str) -> str | None:
    """The words of the text that give the element a number with its unit ("Hb less than 10 g/dL"), or None. The
    element's name and the number sit in one sentence, the name first, at most 60 characters apart. A sentence that
    reports risk, literature or evidence is background and is skipped."""
    w, u = LAB_WORDS.get(el), LAB_UNITS.get(el)
    if not w:
        return None
    for sent in re.split(r"(?<=[.;])\s+", text):
        if BACKGROUND.search(sent):
            continue
        m = re.search(rf"({w})[^.;]{{0,60}}?{NUM}\s*(?:{u})", sent, re.I)
        if m:
            return m.group(0)
    return None


def threshold_check(t, rule: dict, rec: dict) -> list[dict]:
    """A "present" test (no value) on a lab element, where the cited passage states a number with a unit for that
    element and the rule has no test of that element with a value."""
    reqs = rule.get("requirements") or []
    valued = {q.get("element") for q in reqs if (q.get("test") or {}).get("value") is not None}
    text = _cited_text(t, rec) or normalise(rule.get("quote") or "")
    out, seen = [], set()
    for q in reqs:
        el, tt = q.get("element"), q.get("test") or {}
        if el in seen or el in valued or el not in LAB_WORDS or tt.get("value") is not None:
            continue
        words = stated_number(text, el)
        if words:
            seen.add(el)
            out.append({"layer": "threshold", "message": f"the test of {el} has no value, but the cited words state "
                                                         f"one: {words!r}"})
    return out


def _phase(b: dict) -> str:
    p = (b.get("drafted") or {}).get("treatment_phase")
    if isinstance(p, dict):
        p = p.get("words") or p.get("key")
    whens = sorted({q.get("when") or "both" for q in (b["rule"].get("requirements") or [])})
    return f"{p or 'not stated'}|{','.join(whens)}"


def split_check(built: list[dict]) -> dict[str, list[dict]]:
    """Flags by rule key for drafted rules that share a group, kind, subject and phase."""
    seen: dict[tuple, list[str]] = {}
    for b in built:
        r = b.get("rule")
        if not r or b.get("rejected") or b.get("set_aside"):
            continue
        key = (b["group"]["id"], r["rule_kind"], repr(sorted((r.get("subject") or {}).items())), _phase(b))
        seen.setdefault(key, []).append(r["rule_key"])
    out: dict[str, list[dict]] = {}
    for (gid, kind, _, _), keys in seen.items():
        if len(keys) < 2:
            continue
        for k in keys:
            others = ", ".join(x for x in keys if x != k)
            out.setdefault(k, []).append({"layer": "split", "message": f"possible split: {k} and {others} come from "
                                          f"group {gid} with the same kind ({kind}), subject and phase; the approver "
                                          f"checks whether they are one rule"})
    return out


def clean_routes(names: list[str], text: str) -> list[str]:
    """A rule's routes under guide line 3: the tool, not the portal that holds it or a menu choice inside it; a name
    that holds a shorter route name is that route. Phone, fax, mail and electronic transactions stay."""
    canon = same_route(list(names))
    has_tool = any(TOOL.search(n) for n in names)
    out = []
    for n in names:
        if has_tool and PORTAL.search(n) and not TOOL.search(n):
            continue
        if menu_choice(n, text):
            continue
        c = canon.get(n, n)
        if c not in out:
            out.append(c)
    return out


def apply_route_guide(t, b: dict) -> None:
    """In place: the built approval rule's routes and submit_via, cleaned by guide line 3, with a note."""
    r, rec = b.get("rule") or {}, b.get("rec") or {}
    if r.get("rule_kind") != "approval_required" or not rec.get("routes"):
        return
    new = clean_routes(rec["routes"], _cited_text(t, rec))
    if new and new != rec["routes"]:
        b.setdefault("notes", []).append(f"guide line 3: routes {rec['routes']} read as {new}")
        rec["routes"] = new
        if isinstance(r.get("payload"), dict) and "submit_via" in r["payload"]:
            r["payload"]["submit_via"] = ", ".join(new)


# --- a diagnosis requirement held with its code list (marked as billing) -------------------------------------------------

# the patient group of each in-scope concept, in a document's words (from the scope labels: "anemia of CKD, patient not
# on dialysis"; "IV iron")
GROUP_WORDS = {"esa-ckd-nd": [r"\bCKD\b", r"\bchronic kidney disease\b"], "iv-iron": [r"\biron deficiency\b"]}
DX_RULE = re.compile(r"\bmust (?:include|be (?:on the claim|billed|reported|present|coded))\b|\bmust be accompanied\b", re.I)


def doc_concepts(t) -> list[str]:
    """The in-scope concepts of the document's own procedure code lists (its in-scope HCPCS codes)."""
    from kanini_context.ingest import scope as scope_list
    out = []
    for cl in (t.code_lists or {}).values():
        for r in cl.get("rows") or []:
            k = scope_list.CODES.get(r.get("code"))
            if k and k not in out:
                out.append(k)
    return out


def dx_groups(t, groups: list[dict]) -> list[dict]:
    """New groups for a diagnosis requirement ("must include D63.1 and one other listed diagnosis") stated in the
    section of an ICD-10 code list, when no group holds it. The marking task lists code lists under billing, so such a
    statement is marked B with its list; whether it is a rule is code's decision. Kept to statements for the
    document's in-scope concept: one the scope list sets aside (dialysis, chemotherapy ...) is left out."""
    from kanini_context.ingest import scope as scope_list
    concepts = doc_concepts(t)
    if len(concepts) != 1:
        return []
    held = {n for g in groups for n in g["nodes"]}
    lists = {}
    for n in t.nodes:
        if n.get("kind") == "code_list" and (t.code_lists.get(n.get("code_list") or n["id"]) or {}).get("system",
                                                                                                    "").startswith("ICD"):
            lists[tuple(n.get("headings") or [])] = n["id"]
    out = []
    for n in t.nodes:
        if n["id"] in held or n.get("kind") == "code_list" or not DX_RULE.search(n.get("text") or ""):
            continue
        heads = tuple(n.get("headings") or [])
        cl = next((v for k, v in lists.items() if heads and (heads == k or ", ".join(k) == heads[-1]
                                                             or heads[-1] == ", ".join(k))), None)
        if not cl:
            continue
        if not any(re.search(w, n["text"], re.I) for w in GROUP_WORDS.get(concepts[0], [])):
            continue   # another patient group (for example anemia of chronic disease)
        if any(scope_list._hit(k, n["text"]) for k in scope_list.OUT if k.startswith("esa_") or k == "other_codes"
               if scope_list.OUT[k]["words"]):
            continue
        out.append({"id": f"dx:{n['id']}", "nodes": [n["id"], cl], "about": concepts[0], "kind": "coverage_criteria",
                    "in_scope": True, "out_of_scope": "",
                    "reopened": "a diagnosis requirement in the section of an ICD-10 code list (marked as billing)"})
    return out


ICD = re.compile(r"\b[A-TV-Z]\d{2}\.\d{1,4}\b")


def dx_split(t, groups: list[dict]) -> list[dict]:
    """In place: a diagnosis requirement ("a diagnosis code of D63.1 and a diagnosis of ... must be billed") that the
    marking grouped with passages of another kind (a documentation list) is taken out into a coverage_criteria group of
    its own. Returns the new groups. Same conditions as dx_groups: the concept's patient group is named, the scope list
    sets nothing aside, and the statement names ICD-10 codes."""
    from kanini_context.ingest import scope as scope_list
    out = []
    for g in list(groups):
        if not g.get("in_scope") or g.get("kind") == "coverage_criteria" or len(g["nodes"]) < 2:
            continue
        concept = g.get("about") if g.get("about") in GROUP_WORDS else (doc_concepts(t) or [None])[0]
        for nid in list(g["nodes"]):
            tx = (t.by_id.get(nid) or {}).get("text") or ""
            if not (DX_RULE.search(tx) and ICD.search(tx)) or concept not in GROUP_WORDS:
                continue
            if not any(re.search(w, tx, re.I) for w in GROUP_WORDS[concept]):
                continue
            if any(scope_list._hit(k, tx) for k in scope_list.OUT if scope_list.OUT[k]["words"]):
                continue
            if len(g["nodes"]) < 2:
                break
            g["nodes"].remove(nid)
            new = {"id": f"dx:{nid}", "nodes": [nid], "about": concept, "kind": "coverage_criteria", "in_scope": True,
                   "out_of_scope": "", "reopened": f"a diagnosis requirement taken out of group {g['id']} ({g.get('kind')})"}
            groups.append(new)
            out.append(new)
    return out
