"""Drafting for v5: v4's drafting call (the whole document in view and cached, the group highlighted, every value a
span of the document) with three switches.

- template: only the template of the group's marked kind is shown (v4 showed all six).
- flat_items: list items and table rows are drafted one flat entry each, in document order, keyed by their path (rule
  number, list, item). Code assembles each rule's items from the entries. The group context lists the items in
  document order.
- examples: two or three approved rules of other documents (examples.pick, with its guard) and the field guides (seven from 15 December 2026).

A targeted draft (from a completeness flag) is the same call with the flag's words added to the group context.
"""
from __future__ import annotations

import hashlib

import json
from collections import Counter

from kanini_context.ingest.v3 import fill as v3fill
from kanini_context.ingest.v4 import draft as dr
from kanini_context.ingest.v4 import mark as mk
from kanini_context.ingest.v4 import tree as tr
from kanini_context.ingest.v4.client import parse_json
from kanini_context.ingest.v5 import examples as ex
from kanini_context.ingest.v5 import guides

CRITERIA = ("coverage_criteria", "documentation_requirement")

NESTED_START = "A criteria list is drafted by item id:"
NESTED_END = "inside one item (\"or\").\n\n"

FLAT_TEXT = (
    "List items and table rows are drafted one entry each, in document order (the order under \"Items in document "
    "order\" below), in \"entries\", never inside a rule. An entry's path is its rule (the number of the rule in "
    "\"rules\", counting from 1), its list (the list node id, or null for a table row) and its item (the item or row "
    "node id). Give every item of every list in the group, and every row, one entry for each rule it belongs to; an "
    "item that belongs to no rule gets one entry with \"rule\": null and the reason in \"excluded\". An item that is "
    "not a test of registered data gets tests [] and its words go to its rule's not_modelled. Code assembles each rule "
    "from its entries. A criteria rule names its list in \"list\" and the lead-in words that join the items (\"all "
    "of\", \"any of\", \"at least two of\", \"and\", \"or\") in \"logic\". An entry's \"join\" is the word that joins "
    "two tests inside one item (\"or\").\n\n")
ENTRY = {"rule": 1, "list": "<list node id or null>", "item": "<item or row node id>", "join": None,
         "tests": [dr.TEST], "excluded": None}


def _templates(kind: str | None, cfg: dict) -> tuple[dict, bool]:
    one = cfg.get("template") and kind in dr.TEMPLATES
    tm = {kind: dr.TEMPLATES[kind]} if one else dict(dr.TEMPLATES)
    if cfg.get("flat_items"):
        tm = {k: {f: v for f, v in x.items() if f not in ("items", "excluded")} for k, x in tm.items()}
    return tm, bool(one)


def items_in_order(t: tr.Tree, g: dict) -> list[str]:
    """The group's list items and table rows, in document order."""
    order = {n["id"]: i for i, n in enumerate(t.nodes)}
    ids: list[str] = []
    for nid in g["nodes"]:
        n = t.by_id.get(nid) or {}
        if n.get("kind") == "list":
            ids += [i for i in n.get("items") or [] if i in t.by_id]
        elif n.get("kind") in ("li", "row"):
            ids.append(nid)
        if n.get("list") and n["list"] in t.by_id:
            ids += [i for i in t.by_id[n["list"]].get("items") or [] if i in t.by_id]
    return sorted(dict.fromkeys(ids), key=lambda i: order.get(i, 0))


def task(t: tr.Tree, g: dict, routes: list[dict], cfg: dict, target: str, note: str | None = None) -> tuple[str, list[dict]]:
    """The drafting task and the examples it shows."""
    kind = g.get("kind")
    tm, one = _templates(kind, cfg)
    text = dr.DRAFT_RULES
    if cfg.get("flat_items"):
        a, b = text.index(NESTED_START), text.index(NESTED_END) + len(NESTED_END)
        text = text[:a] + FLAT_TEXT + text[b:]
        text = text.replace('Answer: {{"rules": [ ... ], ',
                            'Answer: {{"rules": [ ... ], "entries": [ ... ], ')
    if one:
        text = text.replace("Templates (one object per rule, the common fields plus the fields of its kind):",
                            f"Template (this group was marked {kind}; one object per rule, the common fields plus the "
                            f"fields of this kind. If the group also states a rule of another kind, give it with its "
                            f"kind and the common fields; code flags it for the approver):")
    tmt = "\n".join(f"{k}: {json.dumps(v)}" for k, v in tm.items())
    if cfg.get("flat_items"):
        tmt += f"\nentry: {json.dumps(ENTRY)}"
    ctx = dr.group_context(t, g)
    if cfg.get("flat_items"):
        ids = items_in_order(t, g)
        if ids:
            ctx += "\nItems in document order (one entry each, per rule it belongs to):\n" + "\n".join(
                f"{k}. {i}: {t.by_id[i]['text'][:110]}" for k, i in enumerate(ids, 1))
    if note:
        ctx += f"\nWhy this group is drafted again: {note}"
    out = (text.replace("{routes}", "\n".join(f"- {r['key']}: {r['name']}" for r in routes))
           .replace("{registered}", v3fill.registered_data()).replace("{common}", json.dumps(dr.COMMON))
           .replace("{templates}", tmt).replace("{group}", ctx).replace("{{", "{").replace("}}", "}"))
    shown: list[dict] = []
    if cfg.get("examples"):
        shown = ex.pick(t, g, target)
        out += "\n\n" + guides.text()
        if shown:
            out += "\n\n" + ex.render(shown, target)
    return out, shown


def messages(t: tr.Tree, g: dict, routes: list[dict], cfg: dict, target: str, note: str | None = None):
    tk, shown = task(t, g, routes, cfg, target, note)
    return mk.doc_messages(t, tk), shown


def assemble(t: tr.Tree, ans: dict) -> tuple[list[dict], list[dict]]:
    """Rules from the rules and their flat entries: each criteria rule's items in document order, items that belong
    to no rule as excluded on the rule whose list holds them. Returns (rules, flags)."""
    rules = [r for r in ans.get("rules") or [] if isinstance(r, dict)]
    entries = [e for e in ans.get("entries") or [] if isinstance(e, dict) and e.get("item")]
    order = {n["id"]: i for i, n in enumerate(t.nodes)}
    flags: list[dict] = []
    for e in entries:
        if e.get("rule") is not None and not (isinstance(e["rule"], int) and 1 <= e["rule"] <= len(rules)):
            flags.append({"layer": "list", "message": f"entry for {e['item']} names rule {e['rule']!r}, which is not "
                                                      f"one of the {len(rules)} drafted rules"})
    for i, r in enumerate(rules, 1):
        mine = sorted((e for e in entries if e.get("rule") == i), key=lambda e: order.get(e["item"], 10 ** 9))
        if r.get("kind") not in CRITERIA:
            continue
        r["items"] = [{"item": e["item"], "join": e.get("join"), "tests": e.get("tests") or []}
                      for e in mine if not e.get("excluded")]
        r["excluded"] = [{"item": e["item"], "reason": e["excluded"]} for e in mine if e.get("excluded")]
        if not r.get("list"):
            ls = Counter(e.get("list") for e in mine if e.get("list"))
            r["list"] = ls.most_common(1)[0][0] if ls else None
    for e in entries:
        if e.get("rule") is not None:
            continue
        lid = e.get("list") or (t.by_id.get(e["item"]) or {}).get("list")
        homes = [r for r in rules if r.get("kind") in CRITERIA and r.get("list") == lid]
        for r in homes:
            r.setdefault("excluded", []).append({"item": e["item"], "reason": e.get("excluded") or "no rule given"})
        if not homes:
            flags.append({"layer": "list", "soft": True, "message": f"entry for {e['item']} belongs to no rule: "
                                                                    f"{(e.get('excluded') or 'no reason')[:120]}"})
    return rules, flags


def other_tests_as_items(r: dict) -> dict:
    """v4 converts "other_tests" with v3's routine, which reads an element only from the document's words and drops a
    test named by its registered name (the name the task asks for). Each other test becomes an item of its own, so
    v4's item path reads it (a registered name or words). An item that is not a list item of the document keeps the
    id "other_tests:<n>". The rule's meaning is the same: v4 gives each other test a group of its own, joined by all."""
    if r.get("kind") not in CRITERIA or not r.get("other_tests"):
        return r
    extra = [{"item": f"other_tests:{k}", "join": None, "tests": [tt]}
             for k, tt in enumerate(r["other_tests"], 1) if isinstance(tt, dict) and any(tt.values())]
    return dict(r, items=list(r.get("items") or []) + extra, other_tests=[])


def shown_record(shown: list[dict], target: str, msgs) -> dict:
    """What one drafting call showed, so a swing between runs can be traced to its examples: each example's rule key,
    document and a hash of the text the call saw (it changes when the approved rule changes, even under the same key),
    and a hash of the whole prompt. Recording only; the prompt is not changed."""
    def h(x) -> str:
        return hashlib.sha256(json.dumps(x, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()[:12]
    return {"prompt_sha": h(msgs),
            "examples": [{"rule_key": x["rule_key"], "source_id": x["source_id"], "text_sha": h(ex.render([x], target))}
                         for x in shown]}


def draft_group(t: tr.Tree, g: dict, routes: list[dict], call, model, cfg: dict, target: str,
                note: str | None = None) -> dict:
    msgs, shown = messages(t, g, routes, cfg, target, note)
    record = shown_record(shown, target, msgs)
    ans = parse_json(call.chat(model, msgs, None, "draft" if not note else "targeted"))
    if cfg.get("flat_items"):
        rules, flags = assemble(t, ans)
    else:
        rules, flags = [r for r in ans.get("rules") or [] if isinstance(r, dict)], []
    if cfg.get("template") and g.get("kind") in dr.TEMPLATES:
        for r in rules:
            if r.get("kind") != g["kind"]:
                flags.append({"layer": "template", "soft": True,
                              "message": f"a {r.get('kind')} rule from a group marked {g['kind']}"})
    return {"rules": rules, "none_because": ans.get("none_because") or "", "examples": [x["rule_key"] for x in shown],
            "examples_shown": record, "entries": len(ans.get("entries") or []), "assembly_flags": flags}
