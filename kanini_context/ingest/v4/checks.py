"""Step 4 of v4: code checks, no model. The v3 compiler and the curation checks run on the file (run_existing); these
run on each drafted rule and on the document:

  set-asides   a group the marking set aside is kept aside only when code finds the reason's own words in it (or, for
               "other codes", no in-scope code or concept word); a program passage is never set aside on the program
               screen. Any other set-aside is reopened and drafted.
  residue      every leaf that no kept rule or program entry cites, whatever its mark, and that is not in a set-aside
               code accepted, is read for an in-scope sign (an in-scope code or concept word, or on the program screen
               a program name) together with a sign of a rule. Each hit is a completeness flag naming the subject. A
               missed in-scope item therefore cannot go unflagged, whatever the marking did.
  list         every item of a cited list is in the rule or excluded with a reason; each list's logic (from its own
               lead-in) matches the rule's logic for that list, nested lists included
  restates     a coverage, approval or exemption rule with no test, no condition and no code beyond its quote
  contradicts  conditions on one fact that no patient can meet together; tests on one element that cannot all hold
  phase        a test whose stated phase conflicts with the phase its own item, lead-in or headings state
  table        every in-scope row of a code table belongs to a rule (or the file's codes) or is set aside with a reason
  references   every reference inside a rule-source node is resolved or flagged
  routes       every route named in a rule's cited nodes is on the rule (closed list), or flagged
"""
from __future__ import annotations

import json

import re

from kanini_context.curation.pdftext import normalise
from kanini_context.ingest import scope as scope_list
from kanini_context.ingest.v3 import phrases as ph
from kanini_context.ingest.v4 import mark as mk
from kanini_context.ingest.v4 import tree as tr

lead_in_logic = tr.lead_in_logic

PROGRAM_RX = re.compile(r"\bprior authori[sz]ation (?:program|process|demonstration|model)\b|\breview choice\b|"
                        r"\bdemonstration\b|\bprogram\b|\bmodel\b|\bWISeR\b|\bprior authori[sz]ation\b", re.I)
HCPCS = re.compile(r"(?<![A-Z0-9])([A-V]\d{4})(?![0-9])")
# the value-set rules of the scope list, by their own words: a deadline for a Part B drug, an exemption for every item
VALUE_SET_SIGNS = {"vs:all-drugs": [r"\bPart B drugs?\b", r"\b\d+\s*(?:hours?|days?)\b"],
                   "vs:all-items": [r"\b(?:emergenc\w*|urgent\w*)\b", r"\bprior authori[sz]ation\b|\bnot required\b"]}


# --- in-scope signs (code) ----------------------------------------------------------------------------------------------

def node_text(t: tr.Tree, nid: str, with_headings: bool = False) -> str:
    n = t.by_id.get(nid) or {}
    parts = [n.get("text", "")] + [c["text"] for c in n.get("cells_detail") or []]
    if with_headings:
        parts += n.get("headings") or []
    return normalise(" ".join(parts))


def node_codes(t: tr.Tree, nid: str) -> list[str]:
    n = t.by_id.get(nid) or {}
    codes = list(n.get("codes") or [])
    for c in n.get("cells_detail") or []:
        codes += c.get("codes") or []
    codes += HCPCS.findall(node_text(t, nid))
    return [c for c in dict.fromkeys(codes) if c in scope_list.CODES]


def in_scope_signs(t: tr.Tree, nid: str) -> list[str]:
    """The in-scope codes a node names, and the in-scope concepts whose words it uses."""
    txt = node_text(t, nid)
    out = node_codes(t, nid)
    for k, c in scope_list.CONCEPTS.items():
        if any(re.search(w, txt, re.I) for w in c.get("words", [])):
            out.append(k)
    for k, rx in VALUE_SET_SIGNS.items():
        if all(re.search(x, txt, re.I) for x in rx):
            out.append(k)
    return out


def rule_cues(text: str) -> list[str]:
    return [name for name, rx in mk.CUE_RX if rx.search(text)]


# --- set-asides checked by code -----------------------------------------------------------------------------------------

def verify_set_aside(t: tr.Tree, g: dict, program_screen: bool = False) -> tuple[bool, str]:
    """(kept aside, why). A set-aside is kept only when code finds the support for its reason in the group's words."""
    text = " ".join(node_text(t, n, with_headings=True) for n in g["nodes"])
    key = (g.get("out_of_scope") or "").strip()
    if g.get("kind") == "pa_program" or (program_screen and PROGRAM_RX.search(text)):
        return False, "a program passage is in scope on the program screen (its codes are screened separately)"
    if not key:
        return False, "the marking gave no reason key"
    if key not in scope_list.OUT:
        return False, f"{key!r} is not a reason of the scope list"
    if scope_list.OUT[key]["words"]:
        if scope_list._hit(key, text):
            return True, f"the words of {key} are in the group"
        return False, f"none of the words of {key} is in the group"
    signs = sorted({s for n in g["nodes"] for s in in_scope_signs(t, n)})
    if signs:
        return False, f"set aside as other codes, but the group names {', '.join(signs)}"
    return True, "no in-scope code or concept word in the group"


def residue_scan(t: tr.Tree, cited: set[str], aside: set[str], program_screen: bool = False) -> list[dict]:
    """Completeness flags for in-scope signs that no kept rule cites, whatever the marking said."""
    by_subject: dict[str, list[str]] = {}
    programs: list[str] = []
    for n in t.leaves():
        nid = n["id"]
        if nid in cited or nid in aside or n["kind"] == "code_list":
            continue
        txt = node_text(t, nid)
        if not rule_cues(txt):
            continue
        for s in in_scope_signs(t, nid):
            by_subject.setdefault(s, []).append(nid)
        if program_screen and PROGRAM_RX.search(txt):
            programs.append(nid)
    out = []
    for s, ids in by_subject.items():
        out.append({"layer": "completeness", "subject": s, "field": "found", "nodes": ids,
                    "message": f"{len(ids)} passage(s) name {s} with signs of a rule, and no drafted rule cites them "
                               f"(whatever their mark): {', '.join(ids[:12])}{' ...' if len(ids) > 12 else ''}"})
    if programs:
        out.append({"layer": "completeness", "field": "entry found", "nodes": programs,
                    "message": f"{t.sid}: {len(programs)} passage(s) name a program or prior authorization, and no "
                               f"program entry cites them: {', '.join(programs[:12])}{' ...' if len(programs) > 12 else ''}"})
    return out


# --- rule checks --------------------------------------------------------------------------------------------------------

def list_check(t: tr.Tree, rule: dict, rec: dict) -> list[dict]:
    out = []
    if rule.get("rule_kind") not in ("coverage_criteria", "documentation_requirement"):
        return out
    cr = rec.get("criteria") or {}
    lists = set()
    if cr.get("list"):
        lists.add(cr["list"])
    for nid in rec.get("source_nodes") or []:
        n = t.by_id.get(nid) or {}
        if n.get("kind") == "li" and n.get("list"):
            lists.add(n["list"])
        if n.get("kind") == "list":
            lists.add(nid)
    sub = cr.get("sublists") or {}
    accounted = set(cr.get("items_in") or []) | {x.get("item") for x in cr.get("excluded") or []}
    accounted |= {s.get("unit") for s in rec.get("used") or []}
    for lid in sorted(lists):
        L = t.by_id.get(lid)
        if not L or L.get("kind") != "list":
            out.append({"layer": "list", "message": f"{lid} is not a list of the document"})
            continue
        # an item that only leads in a nested list counts as accounted when the nested list is in the rule
        miss = [i for i in L["items"] if i not in accounted and not any(
            t.by_id.get(x, {}).get("lead_in") == i for x in sub)]
        if miss:
            out.append({"layer": "list", "message": f"list {lid}: items {', '.join(miss)} are neither in the rule nor "
                                                    f"excluded with a reason"})
        for x in cr.get("excluded") or []:
            if not (x.get("reason") or "").strip():
                out.append({"layer": "list", "message": f"list {lid}: item {x.get('item')} is excluded with no reason"})
        if lid in sub:
            continue
        want, words = tr.list_logic(t, lid)
        got = (rule.get("payload") or {}).get("logic")
        if want == "at_least":
            out.append({"layer": "list", "message": f"list {lid}: the lead-in says \"at least\" ({words[:80]!r}); the rule "
                                                    f"format has no count, so the approver checks the logic"})
        elif want and got and want != got and len(L["items"]) > 1:
            out.append({"layer": "list", "message": f"list {lid}: its lead-in reads as {want} ({words[:80]!r}) but the "
                                                    f"rule's logic is {got}"})
    return out + nested_list_check(t, rule, rec)


def nested_list_check(t: tr.Tree, rule: dict, rec: dict) -> list[dict]:
    """Each nested list keeps its own any/all: the rule's group for a nested list has the logic of that list's own
    lead-in (or item endings), never the outer list's."""
    out = []
    groups = {}
    for rq in rule.get("requirements") or []:
        groups.setdefault(rq.get("group", 1), rq.get("logic", "all"))
    for lid, info in ((rec.get("criteria") or {}).get("sublists") or {}).items():
        want, words = tr.list_logic(t, lid)
        got = groups.get(info.get("group"))
        if want in ("any", "all") and got and want != got:
            out.append({"layer": "list", "message": f"nested list {lid}: its own lead-in reads as {want} ({words[:80]!r}) "
                                                    f"but the rule's group {info.get('group')} is {got}"})
    return out


def restates_text(rule: dict) -> str | None:
    """A rule that adds nothing to its quote: no test, no condition and no code. None when it adds something."""
    k = rule.get("rule_kind")
    subj = rule.get("subject") or {}
    has_tests = bool(rule.get("requirements"))
    has_conds = bool(rule.get("conditions"))
    if k in ("coverage_criteria", "documentation_requirement") and not has_tests and not has_conds:
        return "restates the text: a criteria rule with no test and no condition"
    if k == "approval_required" and "code" not in subj and not has_conds:
        return "restates the text: an approval rule with no code and no condition"
    if k == "exemption" and not has_conds:
        return "restates the text: an exemption with no condition saying when it applies"
    return None


def contradictions(rule: dict) -> list[str]:
    """Conditions on one fact that no patient meets together, and tests on one element of an "all" group that cannot
    all hold."""
    out = []
    by_fact: dict[str, list[dict]] = {}
    for c in rule.get("conditions") or []:
        by_fact.setdefault(c.get("fact"), []).append(c)
    for fact, cs in by_fact.items():
        allowed = None
        banned: set = set()
        for c in cs:
            vals = set(map(str, c.get("value") if isinstance(c.get("value"), list) else [c.get("value")]))
            if c.get("op") == "in":
                allowed = vals if allowed is None else allowed & vals
            elif c.get("op") == "not_in":
                banned |= vals
        if allowed is not None and not (allowed - banned):
            out.append(f"the conditions on {fact} cannot all hold: " + "; ".join(f"{c['op']} {c['value']}" for c in cs))
    groups: dict = {}
    for rq in rule.get("requirements") or []:
        groups.setdefault(rq.get("group", 1), []).append(rq)
    for g, rqs in groups.items():
        if any(r.get("logic") == "any" for r in rqs):
            continue
        by_el: dict = {}
        for r in rqs:
            tt = r.get("test") or {}
            if tt.get("op") in ("lt", "lte", "gt", "gte") and isinstance(tt.get("value"), (int, float)):
                by_el.setdefault((r.get("element"), r.get("when", "both")), []).append(tt)
        for (el, _w), ts in by_el.items():
            hi = min((x["value"] for x in ts if x["op"] in ("lt", "lte")), default=None)
            lo = max((x["value"] for x in ts if x["op"] in ("gt", "gte")), default=None)
            if hi is not None and lo is not None and lo >= hi:
                out.append(f"group {g}: the tests on {el} cannot all hold (more than {lo} and less than {hi})")
    return out


def phase_check(t: tr.Tree, rec: dict) -> list[dict]:
    """A test whose stated phase conflicts with the phase its item, lead-in or headings state."""
    out = []
    for x in (rec.get("criteria") or {}).get("phases") or []:
        if x.get("stated") and x.get("tree") and x["stated"] != x["tree"] and "both" not in (x["stated"], x["tree"]):
            out.append({"layer": "phase", "message": f"item {x['item']}: the test says {x['stated']} but "
                                                     f"{(x.get('tree_words') or '')[:80]!r} says {x['tree']}"})
    return out


def route_check(t: tr.Tree, rule: dict, rec: dict, routes: list[dict]) -> list[dict]:
    from kanini_context.ingest.v4 import draft as dr
    if rule.get("rule_kind") != "approval_required":
        return []
    text = " ".join(t.by_id[n]["text"] for n in rec.get("source_nodes") or [] if n in t.by_id)
    for n in rec.get("source_nodes") or []:
        for c in (t.by_id.get(n) or {}).get("cells_detail") or []:
            text += " " + c["text"]
        for f in (t.by_id.get(n) or {}).get("footnotes") or []:
            text += " " + t.by_id.get(f, {}).get("text", "")
    named = []
    for r in routes:
        if r["key"] == "other":
            continue
        rx = dict(dr.GENERIC_ROUTES).get(r["name"])
        if (rx and re.search(rx, text, re.I)) or (not rx and r["name"].lower() in text.lower()):
            named.append(r["name"])
    have = set(rec.get("routes") or [])
    miss = [x for x in named if x not in have]
    return [{"layer": "route", "message": f"the cited words name the route {x!r}, which the rule does not list"} for x in miss]


def required_fields_check(rule: dict, rec: dict) -> list[dict]:
    from kanini_context.ingest.v4 import draft as dr
    out = []
    rf = rec.get("required_fields") or {}
    if rule.get("rule_kind") in dr.KINDS_WITH_REQUIRED:
        for f in dr.REQUIRED_FIELDS:
            if rf.get(f) is None:
                out.append({"layer": "required", "message": f"{f} is not given (words or \"not stated\")"})
    return out


def reference_check(t: tr.Tree, rec: dict) -> list[dict]:
    out = []
    for nid in rec.get("source_nodes") or []:
        for r in (t.by_id.get(nid) or {}).get("refs") or []:
            if not r.get("resolved") and r["kind"] != "ncd":
                out.append({"layer": "reference", "message": f"{nid}: the reference {r['text']!r} is not resolved to a "
                                                             f"saved copy; the approver reads it"})
    return out


def table_check(t: tr.Tree, built: list[dict], entry: dict, set_aside: list[dict]) -> list[dict]:
    """Every in-scope row of a code table belongs to a rule or to the file's codes, or is set aside with a reason."""
    from kanini_context.ingest.v4 import draft as dr
    out = []
    drafted = {c["code"].split("|", 1)[1] for c in entry.get("codes") or []}
    for b in built:
        r = b.get("rule")
        if r:
            drafted |= {str(v).split("|", 1)[1] for v in r["subject"].values() if "|" in str(v)}
            for rq in r.get("requirements") or []:
                v = (rq.get("test") or {}).get("value")
                for x in (v if isinstance(v, list) else [v]):
                    if isinstance(x, str):
                        drafted.add(x)
    aside = {x.get("code") for x in set_aside if x.get("code")}
    for cl in t.code_lists.values():
        if cl["system"] != "HCPCS":
            continue
        for row in cl["rows"]:
            if row["code"] in scope_list.CODES and row["code"] not in drafted and row["code"] not in aside:
                out.append({"layer": "completeness", "subject": row["code"], "field": "codes",
                            "message": f"code list {cl['id']} row {row['row_id']}: in-scope code {row['code']} belongs to "
                                       f"no rule and is not set aside"})
    for n in t.nodes:
        if n["kind"] != "row":
            continue
        for c in dr.row_codes(n):
            if c not in drafted and c not in aside:
                out.append({"layer": "completeness", "subject": c, "field": "found",
                            "message": f"table row {n['id']} (p.{n.get('page')}): in-scope code {c} belongs to no rule "
                                       f"and is not set aside"})
    return out


def page_check(t: tr.Tree) -> list[dict]:
    """A page of the saved PDF that has text but holds no node: its words may have been lost in parsing."""
    pp = tr.empty_pages(t)
    if not pp:
        return []
    return [{"layer": "pages", "field": "pages", "subject": f"page {x}",
             "message": f"page {x} of {t.file} has text but no node of the tree; its words may be missing from the "
                        f"draft"} for x in pp]


def reader_check(t: tr.Tree) -> list[dict]:
    """The pages where the two PDF readers disagree: words one reads and the other does not, and passages of the tree
    whose words the second reader reads differently (the tree took the second reader's words). One flag per page."""
    from kanini_context.ingest.v4 import readers
    try:
        cmp = readers.compare(t.file)
    except Exception as ex:
        return [{"layer": "reader", "field": "reader", "message": f"the second PDF reader could not read {t.file}: {ex}"}]
    if not cmp["available"]:
        return [{"layer": "reader", "field": "reader",
                 "message": f"pdftotext is not installed: {t.file} was read by one PDF reader only"}]
    out, pages_ = [], sorted(set(cmp["pages"]) | {c["page"] for c in t.reader_changes})
    for pg in pages_:
        bits = []
        w = cmp["pages"].get(pg)
        if w:
            bits.append(f"only pdftotext reads {', '.join(w['pdftotext'][:6]) or 'nothing'}; only pdfplumber reads "
                        f"{', '.join(w['pdfplumber'][:6]) or 'nothing'}")
        ch = [c for c in t.reader_changes if c["page"] == pg]
        if ch:
            bits.append("the tree takes pdftotext's words: " + "; ".join(
                f"{c['node']}: {c['pdfplumber']!r} read as {c['pdftotext']!r}" for c in ch[:4]))
        out.append({"layer": "reader", "field": "reader", "subject": f"page {pg}",
                    "message": f"page {pg} of {t.file}: the two PDF readers disagree: " + "; ".join(bits)})
    return out


def coverage_check(t: tr.Tree, M: dict, groups: list[dict], built: list[dict], cues: list[dict] | None = None) -> list[dict]:
    """Groups in scope that no kept rule cites, and leaves left unmarked. (The residue scan covers everything else.)"""
    out = []
    cited = set()
    for b in built:
        if b.get("rule") or b.get("program"):
            cited |= set((b.get("rec") or {}).get("source_nodes") or [])
            cited |= {s.get("unit") for s in (b.get("rec") or {}).get("used") or []}
    for g in groups:
        if not g.get("in_scope"):
            continue
        if not any(n in cited for n in g["nodes"]):
            out.append({"layer": "completeness", "subject": str(g.get("about") or ""), "field": "found",
                        "message": f"group {g['id']} (about {g.get('about')}; nodes {', '.join(g['nodes'][:8])}) is in "
                                   f"scope but no kept rule cites it"})
    for u in M.get("unmarked") or []:
        out.append({"layer": "mark", "field": "found", "message": f"{u} was left unmarked after two asks"})
    return out


def duplicate_tests(rule: dict) -> list[str]:
    """Tests of one rule that repeat each other: the same element, comparator, value and unit."""
    seen: dict[str, list] = {}
    for q in rule.get("requirements") or []:
        tt = q.get("test") or {}
        key = [q.get("element"), tt.get("op"), tt.get("value"), tt.get("unit")]
        seen.setdefault(json.dumps(key, sort_keys=True, default=str), [key, 0])[1] += 1
    return [f"{n} tests are the same test: " + " ".join(str(x) for x in key if x is not None)
            for key, n in seen.values() if n > 1]


EVIDENCE_HEADING = re.compile(r"summary of evidence|analysis of evidence|bibliograph|\breferences?\b|\bbackground\b", re.I)
EVIDENCE_WORDS = re.compile(
    r"\bguidelines? (?:rely|relies|recommend|suggest)|\bNHANES\b|\bdata analys[ie]s\b|\bstud(?:y|ies) (?:show|showed|"
    r"shown|found|demonstrated|suggest)|\bet al\b|\bmeta-analys[ie]s\b|\brandomi[sz]ed (?:controlled )?trials?\b|"
    r"\bthe (?:medical |published )?literature\b|\bevidence (?:shows|suggests|review)|"
    r"\b(?:prospective|retrospective|cohort|observational) (?:study|studies|analys[ie]s|trials?)\b", re.I)


def background_reason(t: tr.Tree, nid: str, use_marks: bool = True) -> str | None:
    """Why a cited passage is background or evidence, not a rule source; None if it may be a rule source."""
    n = t.by_id.get(nid) or {}
    marks = getattr(t, "marks", None) if use_marks else None
    if marks is not None and nid in marks and marks[nid].get("mark") != "R":
        from kanini_context.ingest.v4.mark import MARKS
        return f"marked {MARKS.get(marks[nid]['mark'], marks[nid]['mark'])!r} by the marking step"
    h = next((x for x in n.get("headings") or [] if EVIDENCE_HEADING.search(x)), None)
    if h:
        return f"under the heading {h!r}"
    m = EVIDENCE_WORDS.search(n.get("text") or "")
    if m:
        return f"evidence or background wording ({m.group(0)!r})"
    return None


def background_check(t: tr.Tree, rec: dict, use_marks: bool = True) -> list[dict]:
    """A rule whose cited passages are all background or evidence (not marked as a rule source, under an evidence or
    bibliography heading, or worded as a study or guideline summary) is flagged, naming each passage."""
    nodes = [n for n in rec.get("source_nodes") or [] if n in t.by_id]
    if not nodes:
        return []
    why = {n: background_reason(t, n, use_marks) for n in nodes}
    if not all(why.values()):
        return []
    return [{"layer": "background", "message": "every cited passage is background or evidence, not a rule source: "
             + "; ".join(f"{n} (page {t.by_id[n].get('page')}): {w}: \"{t.by_id[n]['text'][:90]}\"" for n, w in why.items())}]


def rule_checks(t: tr.Tree, rule: dict, rec: dict, routes: list[dict]) -> list[dict]:
    out = (list_check(t, rule, rec) + route_check(t, rule, rec, routes) + required_fields_check(rule, rec)
           + reference_check(t, rec) + kind_words(t, rule, rec) + phase_check(t, rec) + background_check(t, rec))
    rs = restates_text(rule)
    if rs:
        out.append({"layer": "restates", "message": rs})
    out += [{"layer": "contradiction", "message": m} for m in contradictions(rule)]
    out += [{"layer": "duplicate", "message": m} for m in duplicate_tests(rule)]
    return out


def kind_words(t: tr.Tree, rule: dict, rec: dict) -> list[dict]:
    """The wording of the cited nodes against the rule's kind (v3's phrase check)."""
    txt = " ".join(t.by_id[n]["text"] for n in rec.get("source_nodes") or [] if n in t.by_id)
    req = (rule.get("payload") or {}).get("required") if rule.get("rule_kind") == "approval_required" else None
    return [{"layer": "kind", "message": m} for m in ph.kind_conflicts(txt, rule["rule_kind"], req)]
