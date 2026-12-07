"""Kanini Context dashboard: the demo in a browser.

Runs the same authorization agent and the same Kanini Context tools as `adk web`, and streams what happens to one
page: each model turn and its tokens, each tool call and its full result, the decision card, the staff approval, the
decision log. The knowledge graph and the ontology are read from the release; the comparison numbers from the latest
`propel/baseline/compare.py` report. Nothing on the page is staged: every animation follows an event from the run.

    python -m kanini_context.server.mcp_server --http 8765      # terminal 1: Kanini Context tools
    python -m propel.dashboard.server                      # terminal 2: http://127.0.0.1:8090

Options: --port N; --scripted runs the scripted stand-in model (tests/scripted_model.py) instead of GPT-5 mini,
for a rehearsal with no API key (the page says so).
"""
from __future__ import annotations

import argparse
import asyncio
import datetime
import json
import os
import re
import sys
import time
import uuid
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from kanini_context import env  # noqa: E402  (loads .env)
from propel import llm  # noqa: E402  (OpenAI or Azure OpenAI)

import psycopg  # noqa: E402
from fastapi import FastAPI, HTTPException, Request  # noqa: E402
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse  # noqa: E402
from fastapi.staticfiles import StaticFiles  # noqa: E402

HERE = Path(__file__).resolve().parent
STATIC = HERE / "static"
PATIENTS = json.loads((ROOT / "propel/journey/patients.json").read_text(encoding="utf-8"))["patients"]
MANIFEST = {m["source_id"]: m for m in json.loads((ROOT / "kanini_context/sources/manifest.json").read_text(encoding="utf-8"))}
RESULTS = ROOT / "propel/baseline/results"
TTL = ROOT / "kanini_context/release/kanini-context.ttl"
LOG = Path(os.environ.get("PROPEL_DECISION_LOG", ROOT / "propel/journey/decisions.jsonl"))
SCRIPTED = False

app = FastAPI(title="Kanini Context dashboard")
app.mount("/static", StaticFiles(directory=STATIC), name="static")


def db() -> psycopg.Connection:
    return psycopg.connect(f"dbname={env.CLIENT_DB}", autocommit=True)


# --- What the page shows before any run ---------------------------------------------------------------------------

@app.get("/")
def index():
    """The page, with the stylesheet and script stamped by content, so a browser never keeps an old copy after an
    update."""
    import hashlib
    from fastapi.responses import HTMLResponse
    html = (STATIC / "index.html").read_text(encoding="utf-8")
    for name in ("app.css", "app.js"):
        stamp = hashlib.sha256((STATIC / name).read_bytes()).hexdigest()[:10]
        html = html.replace(f"/static/{name}\"", f"/static/{name}?v={stamp}\"")
    return HTMLResponse(html, headers={"Cache-Control": "no-cache"})


@app.get("/api/status")
def status():
    with db() as c:
        rel = c.execute("SELECT release_id, built_at, covers_through FROM kc_gov.release ORDER BY built_at DESC LIMIT 1").fetchone()
        rules = c.execute("SELECT count(*) FROM kc_core.rule WHERE upper_inf(recorded) AND status = 'active'").fetchone()[0]
    return {"release": rel[0] if rel else None, "covers_through": str(rel[2]) if rel else None, "rules": rules, "sources": len(MANIFEST),
            "model": "scripted stand-in (no API key)" if SCRIPTED else llm.describe(),
            "scripted": SCRIPTED, "ai_key": llm.has_key()}


@app.get("/api/orders")
def orders():
    """The synthetic orders, with readable names from the pack: the plan, the state and each fact (name and unit)."""
    with db() as c:
        plans = {k: t.split(" (")[0] for k, t in c.execute(
            "SELECT e.natural_key, p.plan_type FROM kc_core.plan p JOIN kc_core.entity e ON e.entity_id = p.entity_id").fetchall()}
        payers = dict(c.execute("""SELECT e.natural_key, coalesce(py.short_name, py.legal_name) FROM kc_core.plan p
                                    JOIN kc_core.entity e ON e.entity_id = p.entity_id JOIN kc_core.payer py ON py.entity_id = p.payer_id""").fetchall())
        states = dict(c.execute("SELECT e.natural_key, j.name FROM kc_core.jurisdiction j JOIN kc_core.entity e ON e.entity_id = j.entity_id").fetchall())
        facts = {f: {"name": n, "unit": (u or "").replace("{1.73_m2}", "1.73 m²")} for f, n, u in c.execute(
            "SELECT DISTINCT ON (fact) fact, name, unit FROM kc_core.data_element WHERE fact IS NOT NULL ORDER BY fact, name").fetchall()}
    out = []
    for pid, p in PATIENTS.items():
        for o in p["orders"]:
            cov = p["coverage"]
            out.append({"patient": pid, "display_name": p["display_name"], "order_id": o["order_id"], "code": o["code"],
                        "description": o["description"], "date_of_service": o["date_of_service"],
                        "plan": cov["plan"], "plan_name": plans.get(cov["plan"], cov["plan"]), "payer": payers.get(cov["plan"], ""),
                        "state": cov["state"], "state_name": states.get(cov["state"], cov["state"]),
                        "facts": p["facts"], "fact_names": {k: facts.get(k, {"name": k, "unit": ""}) for k in p["facts"]}})
    return out


def _graph_name(c) -> str | None:
    row = c.execute("SELECT name FROM ag_catalog.ag_graph WHERE name LIKE 'ref_%' ORDER BY name DESC LIMIT 1").fetchone()
    return row[0] if row else None


# "Everything stored": every view over the stored knowledge, and every node and link of the graph. The names are a fixed
# list; each query is fixed and read-only, with a time limit. Nothing the browser sends becomes SQL.
STORED_VIEWS = ["documents", "rules", "policy_scopes", "medicare_programs", "codes", "medicare_regions", "releases"]


@app.get("/api/stored")
def stored():
    out = []
    with db() as c, c.transaction():
        c.execute("SET TRANSACTION READ ONLY")
        c.execute("SET LOCAL statement_timeout = '5000ms'")
        desc = dict(c.execute("""SELECT c.relname, obj_description(c.oid, 'pg_class') FROM pg_class c
                                  JOIN pg_namespace n ON n.oid = c.relnamespace WHERE n.nspname = 'kc_views'""").fetchall())
        for v in STORED_VIEWS:
            sql = f"SELECT * FROM kc_views.{v}"
            try:
                with c.transaction():
                    cur = c.execute(sql)
                    cols = [d.name for d in cur.description]
                    rows = [[_plain(x) for x in r] for r in cur.fetchall()]
                    notes = dict(c.execute("""SELECT a.attname, col_description(a.attrelid, a.attnum) FROM pg_attribute a
                                               WHERE a.attrelid = %s::regclass AND a.attnum > 0 AND NOT a.attisdropped""",
                                           (f"kc_views.{v}",)).fetchall())
                out.append({"name": v, "about": desc.get(v) or "", "sql": sql + ";", "cols": cols, "notes": notes, "rows": rows})
            except psycopg.Error:
                out.append({"name": v, "about": desc.get(v) or "", "sql": sql + ";", "cols": [], "notes": {}, "rows": [],
                            "error": REBUILD})
    g = graph()
    if not g["graph"]:
        return {"views": out}
    byid = {n["gid"]: n for n in g["nodes"]}
    label = lambda n: str(n.get("name") or n.get("citation") or n.get("id") or n["gid"])  # noqa: E731
    props = lambda n: "; ".join(f"{k.replace('_', ' ')}: {v}" for k, v in n.items()  # noqa: E731  every stored property
                                if k not in ("gid", "kind", "name") and v not in (None, "", [], {}))
    out.append({"name": "graph_nodes", "about": "Every node of the knowledge graph (Apache AGE): its kind, its name, how many links it has and every property stored on it.",
                "sql": f"SELECT * FROM cypher('{g['graph']}', $$ MATCH (n) RETURN id(n), label(n), properties(n) $$) AS (i agtype, l agtype, p agtype);",
                "cols": ["kind", "name", "links", "stored_properties"], "notes": {},
                "rows": sorted([[n["kind"], label(n), sum(1 for e in g["edges"] if n["gid"] in (e["s"], e["t"])), props(n)] for n in g["nodes"]])})
    out.append({"name": "graph_links", "about": "Every link of the knowledge graph: what it joins, and how.",
                "sql": f"SELECT * FROM cypher('{g['graph']}', $$ MATCH (a)-[e]->(b) RETURN id(a), id(b), label(e) $$) AS (a agtype, b agtype, l agtype);",
                "cols": ["from_kind", "from", "link", "to_kind", "to"], "notes": {},
                "rows": sorted([[byid[e["s"]]["kind"], label(byid[e["s"]]), e["rel"].lower().replace("_", " "), byid[e["t"]]["kind"], label(byid[e["t"]])]
                                for e in g["edges"] if e["s"] in byid and e["t"] in byid])})
    return {"views": out}


@app.get("/api/graph")
def graph():
    """Every vertex and edge of the release's knowledge graph (Apache AGE), as built by release/build.py."""
    with db() as c:
        c.execute("LOAD 'age'")
        c.execute('SET search_path = ag_catalog, "$user", public')
        g = _graph_name(c)
        if not g:   # a release built without the graph (--no-graph): the page still loads, with an empty sky
            return {"graph": None, "nodes": [], "edges": []}
        nodes = [{**{("rule_kind" if k == "kind" else k): v for k, v in json.loads(str(p)).items() if k != "quote"},
                  "gid": str(i), "kind": json.loads(str(lbl))}
                 for i, lbl, p in c.execute(f"SELECT * FROM cypher('{g}', $$ MATCH (n) RETURN id(n), label(n), properties(n) $$)"
                                            " AS (i agtype, l agtype, p agtype)").fetchall()]
        edges = [{"s": str(a), "t": str(b), "rel": json.loads(str(lbl))}
                 for a, b, lbl in c.execute(f"SELECT * FROM cypher('{g}', $$ MATCH (a)-[e]->(b) RETURN id(a), id(b), label(e) $$)"
                                            " AS (a agtype, b agtype, l agtype)").fetchall()]
        c.execute('SET search_path = "$user", public')
        names = dict(c.execute("SELECT e.natural_key, d.name FROM kc_core.data_element d JOIN kc_core.entity e ON e.entity_id = d.entity_id").fetchall())
        names.update({k: t.split(" (")[0] for k, t in c.execute(
            "SELECT e.natural_key, p.plan_type FROM kc_core.plan p JOIN kc_core.entity e ON e.entity_id = p.entity_id").fetchall()})
        names.update(c.execute("SELECT e.natural_key, coalesce(p.short_name, p.legal_name) FROM kc_core.payer p JOIN kc_core.entity e ON e.entity_id = p.entity_id").fetchall())
        names.update({k: n.split(" (")[0] for k, n in c.execute("SELECT e.natural_key, p.name FROM kc_core.program p JOIN kc_core.entity e ON e.entity_id = p.entity_id").fetchall()})
        names.update(c.execute("SELECT e.natural_key, v.name FROM kc_core.value_set v JOIN kc_core.entity e ON e.entity_id = v.entity_id").fetchall())
        names.update(c.execute("SELECT e.natural_key, j.name FROM kc_core.jurisdiction j JOIN kc_core.entity e ON e.entity_id = j.entity_id").fetchall())
        names.update(c.execute("""SELECT e.natural_key, coalesce(py.short_name, '') || ' ' || en.interface FROM kc_core.endpoint en
                                   JOIN kc_core.entity e ON e.entity_id = en.entity_id JOIN kc_core.payer py ON py.entity_id = en.payer_id""").fetchall())
        akind = {}
        for key, cit, kind in c.execute("SELECT e.natural_key, a.citation, a.kind FROM kc_core.authority a JOIN kc_core.entity e ON e.entity_id = a.entity_id").fetchall():
            names[key], akind[key] = cit, kind
    for n in nodes:   # readable names from the pack: data elements by name, authorities by citation and kind
        if n["kind"] in ("DataElement", "Authority", "Plan", "Payer", "Program", "Jurisdiction", "ValueSet", "Endpoint") and n.get("id") in names:
            n["name"] = names[n["id"]]
        if n["kind"] == "Authority" and n.get("id") in akind:
            n["authority_kind"] = akind[n["id"]]
    return {"graph": g, "nodes": nodes, "edges": edges}


@app.get("/api/ontology")
def ontology():
    """Classes, subclass links and relations from the release's OWL file (release/owl.py)."""
    from rdflib import OWL, RDF, RDFS, Graph
    g = Graph()
    g.parse(TTL)
    name = lambda u: str(u).split("#")[-1]  # noqa: E731
    classes = sorted({name(c) for c in g.subjects(RDF.type, OWL.Class)})
    edges = [{"s": name(a), "t": name(b), "rel": "subClassOf"} for a, b in g.subject_objects(RDFS.subClassOf)
             if name(b) in classes and name(a) in classes]
    for p in g.subjects(RDF.type, OWL.ObjectProperty):
        for d in g.objects(p, RDFS.domain):
            for r in g.objects(p, RDFS.range):
                edges.append({"s": name(d), "t": name(r), "rel": name(p)})
    props = sum(1 for _ in g.subjects(RDF.type, OWL.DatatypeProperty))
    # the schema diagram: each class that holds fields or relations, its fields, and its kinds (subclasses)
    parent = {name(a): name(b) for a, b in g.subject_objects(RDFS.subClassOf) if name(b) in classes}
    comment = {name(s): str(o) for s, o in g.subject_objects(RDFS.comment)}
    fields: dict[str, list[dict]] = {}
    for p in sorted(g.subjects(RDF.type, OWL.DatatypeProperty), key=name):
        rng = next((name(r) for r in g.objects(p, RDFS.range)), "")
        for d in g.objects(p, RDFS.domain):
            fields.setdefault(name(d), []).append({"name": name(p), "type": rng})
    kinds: dict[str, list[str]] = {}
    for c, b in parent.items():
        kinds.setdefault(b, []).append(c)
    rels = [{"s": e["s"], "t": e["t"], "rel": e["rel"]} for e in edges if e["rel"] != "subClassOf"]
    used = {r["s"] for r in rels} | {r["t"] for r in rels} | set(fields)
    entities = [{"name": c, "fields": fields.get(c, []), "kinds": sorted(kinds.get(c, [])), "about": comment.get(c, ""),
                 "parent": parent.get(c)} for c in classes if c in used]
    return {"nodes": [{"gid": c, "kind": "Class", "id": c} for c in classes], "edges": edges,
            "schema": {"entities": entities, "relations": rels},
            "counts": {"classes": len(classes), "relations": len(set(g.subjects(RDF.type, OWL.ObjectProperty))), "attributes": props}}


@app.get("/api/compare")
def compare():
    """The latest comparison, lane by lane: each lane (A, B, C) from the newest report in which it ran, since a
    report can hold one lane only (--only A). A is the same agent without Kanini Context (A_agent); the one-call
    baselines (A_rag, A_whole) are kept under their own names; reports from before these lanes existed gave A the
    pack's pages and are not used for A. Nothing found: the page shows only live numbers."""
    files = sorted(RESULTS.glob("compare-*.json"), reverse=True) if RESULTS.exists() else []
    out: dict = {"files": {}, "scenarios": {}}
    hist: dict = {}   # every run of the one-call baselines and of lane A, so the Testing tab can show them all
    for f in files:
        rep = json.loads(f.read_text(encoding="utf-8"))
        for lane, key in (("A", "A_agent"), ("A_rag", "A_rag"), ("A_whole", "A_whole"), ("B", "B"), ("B_raw", "B_raw")):
            sc = [e[key] for e in rep.get("scenarios", {}).values() if e.get(key)]
            if sc:
                hist.setdefault(lane, []).append({"file": f.name, "at": rep.get("at"), "model": rep.get("model"),
                                                  "right": sum(x["matches_rules"] for x in sc),
                                                  "runs": sum(x["runs"] for x in sc)})
        for sc, e in rep.get("scenarios", {}).items():
            tgt = out["scenarios"].setdefault(sc, {"patient": e["patient"], "reference_outcome": e.get("reference_outcome")})
            if tgt["patient"] != e["patient"]:
                continue
            lanes = {"A": e.get("A_agent"), "A_rag": e.get("A_rag"), "A_whole": e.get("A_whole"), "B": e.get("B"), "B_raw": e.get("B_raw"), "C": e.get("C"),
                     "A_sent": e.get("A_rag_sent"), "A_whole_tokens": e.get("A_whole_prompt_tokens"), "A_runs": e.get("A_agent_runs"),
                     "A_rag_runs": e.get("A_rag_runs"), "A_whole_runs": e.get("A_whole_runs")}
            for lane, v in lanes.items():
                if v and lane not in tgt:
                    tgt[lane] = v
                    out["files"].setdefault(lane, f.name)
                    out.setdefault("models", {}).setdefault(lane, rep.get("model"))
                    if lane in ("A", "A_rag", "A_whole"):
                        out.setdefault("at", {})[lane] = rep.get("at")
    if not out["scenarios"]:
        return {}
    out["history"] = hist
    out["file"] = out["files"].get("A") or next(iter(out["files"].values()), "")
    try:   # what broke, order by order, for the Testing tab (same text as the README section)
        from propel.baseline import failures
        at = out.get("at") or {}
        out["explain"] = failures.explain({"at": at.get("A") or at.get("A_rag"), "scenarios": out["scenarios"]})
        names = {"A": "A · AI alone", "A_rag": "AI with search (one call)", "A_whole": "AI with every document (one call)"}
        out["explain"]["when"] = "; ".join(f"{names[k]} {failures._when(v)}" for k, v in at.items() if k in names)
    except Exception as ex:
        print(f"[dashboard] testing explanation not available: {ex}", flush=True)
    return out


@app.get("/api/experiments")
def experiments():
    """The newest E1 (search with other chunking) and E2 (tests built to make B fail) reports, without the run detail.
    Missing: the Testing page says the test has not been run yet."""
    out = {}
    for key in ("e1", "e2"):
        files = sorted(RESULTS.glob(f"{key}-*.json")) if RESULTS.exists() else []
        if files:
            rep = json.loads(files[-1].read_text(encoding="utf-8"))
            rep.pop("detail", None)
            for c in (rep.get("cases") or {}).values():
                c.pop("detail", None)
            out[key] = {**rep, "file": files[-1].name}
    return out


@app.get("/api/documents")
def documents_score():
    """Which documents: the answer key (each item with its document and page), the newest C score, and the newest
    A and B scores from a comparison run that listed records."""
    from kanini_context.eval import documents as dm
    files = sorted(RESULTS.glob("documents-*.json")) if RESULTS.exists() else []
    c = json.loads(files[-1].read_text(encoding="utf-8")).get("C") if files else None
    runs, rfile = None, ""
    for f in sorted(RESULTS.glob("compare-*.json"), reverse=True) if RESULTS.exists() else []:
        rep = json.loads(f.read_text(encoding="utf-8"))
        if rep.get("documents"):
            runs, rfile = rep["documents"], f.name
            break
    key = {pid: [{"id": i, "label": dm.ITEMS[i][0], "sources": [{"doc": d, "page": pg} for d, pg, _ in srcs]}
                 for i, srcs in k.items()] for pid, k in dm.KEY.items()}
    return {"key": key, "C": c, "c_file": files[-1].name if files else "", "runs": runs, "runs_file": rfile,
            "not_scored": dm.NOT_SCORED}


@app.get("/api/log")
def log():
    if not LOG.exists():
        return []
    return [json.loads(x) for x in LOG.read_text(encoding="utf-8").splitlines() if x.strip()][-50:]


@app.get("/api/rule")
def rule(ref: str):
    """Page, quote, edition and source of one rule (rule_key, with or without @edition)."""
    with db() as c:
        if "@" not in ref:
            row = c.execute("SELECT rule_key || '@' || lower(valid)::text FROM kc_core.rule WHERE rule_key = %s AND upper_inf(recorded)"
                            " ORDER BY lower(valid) DESC LIMIT 1", (ref,)).fetchone()
            if not row:
                raise HTTPException(404, "no such rule")
            ref = row[0]
        return c.execute("SELECT kc_api.policy_cite(%s)", (ref,)).fetchone()[0]


@app.get("/api/source/{source_id}")
def source(source_id: str):
    m = MANIFEST.get(source_id)
    if not m:
        raise HTTPException(404, "no such source")
    return {k: m.get(k) for k in ("source_id", "title", "publisher", "edition", "url", "sha256", "retrieved_at", "checks")}


# --- The Sources, Knowledge and Ask pages: read-only views (kanini_context/db/views.sql) ------------------------------
# Each answer carries the exact SQL it ran, so anyone can rerun it in psql. A release built before views.sql existed
# has none of these views: the routes then say how to rebuild, and the rest of the page works as before.

VIEW_SQL = {
    "documents": "SELECT * FROM kc_views.documents ORDER BY document_group, rule_count DESC, title",
    "rules": "SELECT * FROM kc_views.rules ORDER BY rule_type, subject, citation",
    "policy_scopes": "SELECT * FROM kc_views.policy_scopes ORDER BY citation, program, place_name",
    "medicare_programs": "SELECT * FROM kc_views.medicare_programs ORDER BY program",
    "codes": "SELECT * FROM kc_views.codes ORDER BY code_group, code",
    "regions": """SELECT m.code, m.name, m.contractor, string_agg(s.code, ', ' ORDER BY s.code) AS states
  FROM kc_core.edge e JOIN kc_core.jurisdiction s ON s.entity_id = e.from_id
  JOIN kc_core.jurisdiction m ON m.entity_id = e.to_id
 WHERE e.relation_type = 'within' AND m.kind = 'mac_ab' AND upper_inf(e.recorded)
 GROUP BY m.code, m.name, m.contractor ORDER BY m.code""",
    "releases": "SELECT * FROM kc_views.releases ORDER BY built_at DESC",
    "source_rules": "SELECT source_id, rule_ref, rule_type, subject, summary, citation, page FROM kc_views.rules ORDER BY rule_type, subject",
    "plans": """SELECT e.natural_key AS plan, p.plan_type AS name FROM kc_core.plan p
  JOIN kc_core.entity e ON e.entity_id = p.entity_id ORDER BY 1""",
}
REBUILD = "This release was built before the read-only views existed. Rebuild it: python -m kanini_context.release.build"


def _rows(c, sql: str, args: tuple = ()) -> list[dict]:
    cur = c.execute(sql, args)
    cols = [d.name for d in cur.description]
    return [{k: (v.isoformat() if hasattr(v, "isoformat") else str(v) if hasattr(v, "total_seconds") else v)
             for k, v in zip(cols, r)} for r in cur.fetchall()]


def _views(*names: str) -> dict:
    try:
        with db() as c:
            return {n: _rows(c, VIEW_SQL[n]) for n in names} | {"sql": {n: VIEW_SQL[n] for n in names}}
    except (psycopg.errors.UndefinedTable, psycopg.errors.InvalidSchemaName):
        raise HTTPException(503, REBUILD)


@app.get("/api/sources")
def sources():
    """The documents, with the rules each one gives, and what the pack covers (plans and contractor regions)."""
    out = _views("documents", "regions", "plans", "releases", "source_rules")   # one connection, one rebuild check
    rules = out.pop("source_rules")
    out["sql"].pop("source_rules")
    for d in out["documents"]:
        d["rules"] = [r for r in rules if r["source_id"] == d["source_id"]]
    # when each source is checked (kanini_context/sources/schedule.json), and its last automatic check
    sched = json.loads((ROOT / "kanini_context/sources/schedule.json").read_text(encoding="utf-8"))
    manifest = {m["source_id"]: m for m in json.loads((ROOT / "kanini_context/sources/manifest.json").read_text(encoding="utf-8"))}
    out["schedule"] = {"run_at": sched.get("run_at"), "sources": {
        sid: {**cfg, "last_auto_check": max((c["at"] for c in manifest.get(sid, {}).get("checks", []) if c.get("by") == "check_sources"), default=None)}
        for sid, cfg in sched["sources"].items()}}
    return out


@app.get("/api/knowledge")
def knowledge():
    """What is stored, as plain tables: rules, where each policy applies, the Medicare PA programs, the codes."""
    return _views("rules", "policy_scopes", "medicare_programs", "codes")


# --- Ask about a rule: questions answered from the stored source text, never from a model --------------------------

_STOP = set("""a an and are as at be by can do does for from has have how i if in is it its me my need needs of on or
should so than that the their them then there these this those to under was what when where which who why will with
would you your rule rules about tell say says said order patient required require requires requirement needed level
levels value values much many any get""".split())
_SAME = {"hemoglobin": ["hgb", "hemoglobin"], "hgb": ["hgb", "hemoglobin"], "kidney": ["kidney", "ckd"], "ckd": ["ckd", "kidney"],
         "egfr": ["egfr", "gfr"], "approval": ["approval", "authorization"], "authorization": ["authorization", "approval"],
         "pa": ["prior authorization", "pa"], "iron": ["iron", "ferric"], "epoetin": ["epoetin", "esa"]}


def _terms(q: str) -> list[list[str]]:
    """Each meaningful word of the question, with its plain variants (a plural's singular, a common synonym)."""
    out = []
    for w in re.findall(r"[a-z0-9][a-z0-9.\-]*", q.lower()):
        if w in _STOP or len(w) < 2:
            continue
        forms = set(_SAME.get(w, [w]))
        if len(w) > 4 and w.endswith("s"):
            forms.add(w[:-1])
        out.append([w] + sorted(forms - {w}))   # the word as asked first: it is what the page highlights
    return out


@app.get("/api/ask")
def ask(q: str, refs: str = ""):
    """A question about the rules, answered from the stored rules and their source quotes: the rules whose text has
    every word of the question (kc_api.policy_search's test), or else the ones with the most of them. refs (comma
    separated rule_refs) limits it to one case's rules, or one rule. No model writes anything here."""
    terms = _terms(q)
    if not terms:
        raise HTTPException(400, "ask with a few words, for example: hemoglobin limit, eGFR, dialysis")
    want = [r for r in refs.split(",") if r.strip()]
    sql = ("SELECT r.rule_ref, r.summary, r.citation, r.page, r.quote, r.subject, r.rule_type, "
           "lower(concat_ws(' ', r.summary, r.quote, r.citation, r.subject, r.rule_type, r.applies_in)) AS body "
           "FROM kc_views.rules r" + (" WHERE r.rule_ref = ANY(%s)" if want else ""))
    try:
        with db() as c:
            rows = _rows(c, sql, (want,) if want else ())
    except (psycopg.errors.UndefinedTable, psycopg.errors.InvalidSchemaName):
        raise HTTPException(503, REBUILD)
    # a word few rules use says more than one most rules use: weight each by its rarity across the rules in scope
    import math
    df = {t[0]: sum(1 for r in rows if any(f in r["body"] for f in t)) for t in terms}
    idf = {w: math.log(1 + len(rows) / n) for w, n in df.items() if n}
    scored = []
    for r in rows:
        hit = [t[0] for t in terms if any(f in r["body"] for f in t)]
        if hit:
            scored.append((sum(idf[w] for w in hit), r, hit))
    every = [x for x in scored if len(x[2]) == len(terms)]
    pick = every or sorted(scored, key=lambda x: -x[0])[:5]
    found = [{**{k: r[k] for k in ("rule_ref", "summary", "citation", "page", "quote", "subject", "rule_type")}, "matched": hit}
             for _, r, hit in sorted(pick, key=lambda x: (-x[0], x[1]["citation"] or ""))]
    return {"query": q, "words": [t[0] for t in terms], "scope": len(rows), "mode": "every word" if every else "most words",
            "results": found, "sql": sql.replace("%s", "ARRAY[" + ", ".join("'" + x.replace("'", "''") + "'" for x in want) + "]")}


def _order_args(pid: str) -> tuple:
    p, o = _order(pid)
    f = {**p["facts"], "encounter_type": o["encounter_type"], "urgency": o["urgency"], "request_type": o["request_type"]}
    return p["coverage"]["plan"], p["coverage"]["state"], "HCPCS|" + o["code"], o["date_of_service"], json.dumps(f)


# The stored rows behind each of the five steps of "Why is this right?", one list of tables per step. Every query reads
# the views (kc_views) or calls the same functions lane C calls, inside one read-only transaction with a time limit.
STEP_SQL: list[list[tuple[str, str]]] = [
    [("The state's Medicare contractor region", """SELECT state_code, state_name, region_code, contractor
  FROM kc_views.medicare_regions
 WHERE state_code = %(state)s""")],
    [("Approved rules in force for this drug, plan and place on the date (the next step checks which ones the patient meets)",
      """SELECT r.citation, r.rule_type, r.summary, r.applies_in, r.effective_from
  FROM kc_views.rules r
 WHERE r.rule_ref IN (SELECT a ->> 'rule_ref'
                        FROM jsonb_array_elements(kc_api.applicable_rules(%(plan)s, %(state)s, %(code)s, %(as_of)s::date) -> 'rules') a)
   AND r.rule_type <> 'Medicare program list checked'
 ORDER BY r.citation, r.rule_type""")],
    [("The patient's values against each policy's criteria (an option not supplied is left out when another option in its group is met)", """SELECT p ->> 'citation' AS policy, i ->> 'detail' AS what_was_checked, i ->> 'status' AS result
  FROM kc_api.evaluate_order(%(plan)s, %(state)s, %(code)s, %(as_of)s::date, %(facts)s::jsonb) x,
       jsonb_array_elements(x -> 'coverage_criteria' -> 'policies') p,
       jsonb_array_elements(p -> 'groups') g,
       jsonb_array_elements(g -> 'items') i
 WHERE NOT (g ->> 'status' = 'met' AND i ->> 'status' = 'unknown')""")],
    [("CMS prior authorization programs for this place and date, and what each list says", """SELECT mp.program, mp.is_checked, mp.finding, mp.page
  FROM kc_views.medicare_programs mp
 WHERE %(plan)s = 'original-medicare'
   AND EXISTS (SELECT 1 FROM kc_views.policy_scopes ps
                WHERE ps.citation = mp.program AND ps.place_code IN ('US', %(state)s)
                  AND ps.effective_from <= %(as_of)s::date
                  AND (ps.effective_to IS NULL OR ps.effective_to >= %(as_of)s::date))
 ORDER BY mp.program""")],
    [("The answer, as lane C gets it", """SELECT x ->> 'outcome' AS outcome, x ->> 'safe_to_act' AS ready_to_act_on, x ->> 'next_step' AS next_step,
       CASE WHEN x ->> 'outcome' = 'unknown' THEN 'none: no rule settles it, so it goes to staff'
            ELSE x -> 'primary_rule' ->> 'citation' END AS deciding_policy, x ->> 'pack_release' AS release
  FROM kc_api.evaluate_order(%(plan)s, %(state)s, %(code)s, %(as_of)s::date, %(facts)s::jsonb) x"""),
     ("The stored row behind it: the deciding rule, its quote, its approval and its source document", """SELECT r.citation, r.page, r.summary, r.quote, r.edition, r.approved_by, r.approved_at::date AS approved_at,
       d.last_checked_at::date AS source_last_checked, d.freshness
  FROM kc_views.rules r
  JOIN kc_views.documents d ON d.source_id = r.source_id
 WHERE r.rule_ref = %(rule)s""")]]
STEP_MA = ("Policies stored for this plan", """SELECT DISTINCT plan, citation, document_type
  FROM kc_views.policy_scopes
 WHERE plan_code = %(plan)s
 ORDER BY citation""")


def _plain(v):
    if isinstance(v, datetime.timedelta):   # a stored interval reads as days, not seconds
        return f"{v.days} days" if not v.seconds else str(v)
    return v.isoformat() if hasattr(v, "isoformat") else v


def _step_rows(params: dict) -> list[list[dict]]:
    lit = lambda v: "'" + str(v).replace("'", "''") + "'"  # noqa: E731  (shown to the reader, never executed)
    out = []
    with db() as c, c.transaction():
        c.execute("SET TRANSACTION READ ONLY")
        c.execute("SET LOCAL statement_timeout = '3000ms'")
        for i, step in enumerate(STEP_SQL):
            if i == 0 and params["plan"] != "original-medicare":
                step = [STEP_MA]   # a Medicare Advantage plan's own policies decide, not the state's contractor region
            tables = []
            for title, sql in step:
                if "%(rule)s" in sql and not params.get("rule"):
                    continue   # no deciding rule: the row would suggest one
                shown = sql
                for k, v in params.items():
                    shown = shown.replace(f"%({k})s", lit(v))
                try:
                    with c.transaction():   # a savepoint: one failing query leaves the others
                        cur = c.execute(sql, params)
                        cols = [d.name for d in cur.description]
                        rows = [[_plain(v) for v in r] for r in cur.fetchall()]
                    tables.append({"title": title, "sql": shown + ";", "cols": cols, "rows": rows})
                except psycopg.Error as ex:
                    tables.append({"title": title, "sql": shown + ";", "cols": [], "rows": [],
                                   "error": REBUILD if isinstance(ex, psycopg.errors.UndefinedTable) else str(ex).splitlines()[0]})
            out.append(tables)
    return out


@app.get("/api/explain")
def explain(patient: str):
    """Why the rules' answer is right, step by step, from kc_api.explain_order: it calls kc_api.evaluate_order (the
    same function lane C calls), so the trace and the answer cannot disagree."""
    if patient not in PATIENTS:
        raise HTTPException(404, "no such patient")
    args = _order_args(patient)
    lit = lambda v: "'" + str(v).replace("'", "''") + "'"  # noqa: E731  (shown to the reader, never executed)
    shown = f"{lit(args[0])}, {lit(args[1])}, {lit(args[2])}, {lit(args[3])}::date, {lit(args[4])}::jsonb"
    try:
        with db() as c:
            r = c.execute("SELECT kc_api.explain_order(%s, %s, %s, %s::date, %s::jsonb)", args).fetchone()[0]
    except psycopg.errors.UndefinedFunction:
        raise HTTPException(503, REBUILD)
    ans = r.get("answer") or {}   # a Send-to-staff answer was settled by no rule: no "deciding rule" row for it
    rule = "" if ans.get("outcome") == "unknown" else ((ans.get("primary_rule") or {}).get("rule_ref") or "")
    rows = _step_rows({"plan": args[0], "state": args[1], "code": args[2], "as_of": args[3], "facts": args[4], "rule": rule})
    return {**r, "rows": rows, "sql": {"answer": f"SELECT kc_api.evaluate_order({shown});", "trace": f"SELECT kc_api.explain_order({shown});"}}


# --- Runs: the agent (B) or the workflow (C), streamed as events ----------------------------------------------------

class Run:
    def __init__(self, patient: str, mode: str, raw: bool = False):
        self.id = uuid.uuid4().hex[:12]
        self.patient, self.mode, self.raw = patient, mode, raw
        self.events: list[dict] = []
        self.cond = asyncio.Condition()
        self.confirm: asyncio.Future | None = None
        self.task: asyncio.Task | None = None
        self.stale = False   # replaced by a newer run: stops at its next model turn, without calling the model
        self.done = False
        self.t0 = time.perf_counter()

    def push(self, kind: str, **data):
        """Events are appended in the order they happen, synchronously, so the stream never reorders them."""
        self.events.append({"seq": len(self.events), "kind": kind, "ms": round((time.perf_counter() - self.t0) * 1000), **data})

    async def wake(self):
        async with self.cond:
            self.cond.notify_all()

    async def emit(self, kind: str, **data):
        self.push(kind, **data)
        await self.wake()


RUNS: dict[str, Run] = {}


def _order(pid: str) -> tuple[dict, dict]:
    p = PATIENTS[pid]
    return p, p["orders"][0]


async def run_workflow(run: Run):
    """Mode C: the order's rules_evaluate call made by plain code, with no model."""
    p, o = _order(run.patient)
    f = {**p["facts"], "encounter_type": o["encounter_type"], "urgency": o["urgency"], "request_type": o["request_type"]}
    args = {"plan": p["coverage"]["plan"], "state": p["coverage"]["state"], "code": o["code"], "date_of_service": o["date_of_service"]}
    try:
        await run.emit("tool_call", name="rules_evaluate", args={**args, "facts": f}, turn=0)
        t = time.perf_counter()
        r = await asyncio.to_thread(_evaluate, args["plan"], args["state"], o["code"], args["date_of_service"], f)
        await run.emit("tool_result", name="rules_evaluate", payload=r, call_ms=round((time.perf_counter() - t) * 1000, 1))
        # the records this order needs, from the same approved rules (the documentation form)
        await run.emit("tool_call", name="documents_needed", args={**args, "facts": f}, turn=0)
        t = time.perf_counter()
        d = await asyncio.to_thread(_documents, args["plan"], args["state"], o["code"], args["date_of_service"], f)
        await run.emit("tool_result", name="documents_needed", payload=d, call_ms=round((time.perf_counter() - t) * 1000, 1))
        await run.emit("done", llm_calls=0, tokens_in=0, tokens_out=0)
    except Exception as ex:   # the lane always ends: a database error is reported, never a lane left waiting
        await run.emit("error", message="the rules database did not answer: " + str(ex)[:300])
    finally:
        run.done = True


def _evaluate(plan: str, state: str, code: str, dos: str, facts: dict) -> dict:
    with db() as c:
        return c.execute("SELECT kc_api.evaluate_order(%s,%s,%s,%s::date,%s::jsonb)",
                         (plan, state, "HCPCS|" + code, dos, json.dumps(facts))).fetchone()[0]


def _documents(plan: str, state: str, code: str, dos: str, facts: dict) -> dict:
    with db() as c:
        cov = c.execute("SELECT kc_api.coverage_for(%s, %s)", (plan, state)).fetchone()[0]
        if cov is None:
            return {"status": "plan_or_state_not_in_pack", "items": []}
        return c.execute("SELECT kc_api.get_documentation_form(%s::jsonb, %s, %s::date, %s::jsonb)",
                         (json.dumps(cov), "HCPCS|" + code, dos, json.dumps(facts))).fetchone()[0]


async def run_documents(run: Run):
    """Mode A, live: a plain LLM application with no Kanini Context. The order's best-matching passages from the whole
    policy library (RAG, propel/baseline/library.py) and the patient facts go to the model in one prompt, as in
    propel/baseline/compare.py, and its answer is compared with the rules' answer for the same order."""
    import litellm
    from propel.baseline import compare as cmp
    p, o = _order(run.patient)
    try:
        if not llm.has_key():
            await run.emit("unavailable", message="needs OPENAI_API_KEY or the Azure OpenAI settings in .env: the AI is not called")
            await run.emit("done", llm_calls=0, tokens_in=0, tokens_out=0)
            return
        prompt, sent = await asyncio.to_thread(cmp.prompt_for, run.patient, "rag")
        n = litellm.token_counter(model=llm.TOKEN_MODEL, text=prompt)
        await run.emit("doc_start", prompt_tokens=n, whole_tokens=await asyncio.to_thread(library_tokens),
                       method=sent["method"], documents=[f"{x['title']}, p. {x['page']}" for x in sent["passages"]])
        effort = os.environ.get("PROPEL_REASONING_EFFORT", "low").strip()
        resp = await litellm.acompletion(model=cmp.MODEL, messages=[{"role": "user", "content": prompt}],
                                         response_format={"type": "json_object"}, **({"reasoning_effort": effort} if effort else {}))
        try:
            ans = json.loads(resp.choices[0].message.content)
        except (ValueError, TypeError):
            ans = {"outcome": "unparseable"}
        u = resp.usage
        await run.emit("model", turn=1, tokens_in=u.prompt_tokens, tokens_out=u.completion_tokens, answer=ans.get("outcome"),
                       reasons=ans.get("reasons") or [], citation=ans.get("citation"))
        f = {**p["facts"], "encounter_type": o["encounter_type"], "urgency": o["urgency"], "request_type": o["request_type"]}
        # the rules' answer for the same order, to mark the AI's answer right or wrong
        ref = await asyncio.to_thread(_evaluate, p["coverage"]["plan"], p["coverage"]["state"], o["code"], o["date_of_service"], f)
        await run.emit("reference", outcome=ref["outcome"], matches=ans.get("outcome") == ref["outcome"])
        await run.emit("done", llm_calls=1, tokens_in=u.prompt_tokens, tokens_out=u.completion_tokens)
    except Exception as ex:
        await run.emit("error", message=str(ex)[:400])
    finally:
        run.done = True


# --- Mode B: one agent for the whole server -------------------------------------------------------------------------
# The agent and its MCP connections (the journey server and Kanini Context) are made once and kept open, so a run
# starts at its first model call. Each run has its own ADK session; the callbacks find the run by its session id.

AGENT: dict = {"agent": None, "agent_raw": None, "own": None, "nocontext": None}   # one agent per mode
SESSIONS: dict[str, Run] = {}


def _run_of(ctx) -> Run | None:
    return SESSIONS.get(ctx.session.id)


def _lap(run: Run, kind: str, label: str):
    c, now = run.clock, time.perf_counter()
    if c["setup"] is None and kind == "ai_start":   # until the first model call: session and connections
        c["setup"] = now - c["t"]
    if kind in ("ai_end", "tool_end"):
        d = now - c["t"]
        c["ai" if kind == "ai_end" else "tools"] += d
        c["steps"].append((label, round(d, 2)))
    c["t"] = now


def _timing(run: Run) -> dict:
    c = run.clock
    total = time.perf_counter() - c["t0"]
    rep = {"setup_s": round(c["setup"] or 0, 2), "ai_s": round(c["ai"], 2), "tools_s": round(c["tools"], 2),
           "total_s": round(total, 2), "steps": c["steps"]}
    rep["between_s"] = round(total - rep["setup_s"] - rep["ai_s"] - rep["tools_s"], 2)
    print(f"[dashboard] B timing for {run.patient}: total {rep['total_s']} s = start-up {rep['setup_s']} + AI {rep['ai_s']} "
          f"+ tools {rep['tools_s']} + between steps {rep['between_s']}; " + ", ".join(f"{k} {v} s" for k, v in c["steps"]), flush=True)
    return rep


def _fire(run: Run, kind: str, **data):   # called from the agent's synchronous callbacks
    run.push(kind, **data)
    run.loop.create_task(run.wake())


def _install(agent):
    """Wrap the agent's own callbacks (journey_record overwrite, card guard, trimming) with the page's event stream."""
    from google.adk.models.llm_response import LlmResponse
    from google.genai import types
    from propel.agent.authorization_agent import agent as A
    own_before, own_after, own_model, own_before_model = (agent.before_tool_callback, agent.after_tool_callback,
                                                          agent.after_model_callback, agent.before_model_callback)

    def before_tool(tool, args, tool_context):
        run = _run_of(tool_context)
        if run:
            _lap(run, "tool_start", tool.name)
            _fire(run, "tool_call", name=tool.name, args=dict(args), turn=run.usage["turn"])
        return own_before(tool, args, tool_context) if own_before else None

    def after_tool(tool, args, tool_context, tool_response):
        run = _run_of(tool_context)
        if run:
            _lap(run, "tool_end", tool.name)
            _fire(run, "tool_result", name=tool.name, payload=A._payload(tool_response))   # the full result, before trimming
        return own_after(tool, args, tool_context, tool_response) if own_after else None

    def before_model(callback_context, llm_request):
        run = _run_of(callback_context)
        if run and run.stale:   # replaced by a newer run: no model call, the run ends here
            return LlmResponse(content=types.Content(role="model", parts=[types.Part(text="Stopped: a newer run replaced this one.")]))
        if run:
            _lap(run, "ai_start", "")
        return own_before_model(callback_context, llm_request) if own_before_model else None

    def after_model(callback_context, llm_response):
        out = own_model(callback_context, llm_response) if own_model else None   # the card guard first (B), so the page shows the corrected card
        run = _run_of(callback_context)
        if not run or run.stale:
            return out
        um = llm_response.usage_metadata
        u = run.usage
        u["turn"] += 1
        _lap(run, "ai_end", f"AI step {u['turn']}")
        tin, tout = (um.prompt_token_count or 0, um.candidates_token_count or 0) if um else (0, 0)
        u["in"] += tin
        u["out"] += tout
        parts = (llm_response.content.parts if llm_response.content else None) or []
        _fire(run, "model", turn=u["turn"], tokens_in=tin, tokens_out=tout,
              calls=[p.function_call.name for p in parts if p.function_call],
              text="\n".join(p.text for p in parts if getattr(p, "text", None)))
        return out

    agent.before_tool_callback, agent.after_tool_callback = before_tool, after_tool
    agent.after_model_callback, agent.before_model_callback = after_model, before_model
    return agent


async def shared_agent(kind: str = "agent"):
    """The server's agent (real model) for lane B, or for lane A the same agent without Kanini Context, with its
    connections opened ahead of the first run."""
    if kind == "nocontext":
        if AGENT["nocontext"] is None:
            from propel.agent.no_context_agent import agent as N
            agent = _install(N.build_agent())
            for ts in [t for t in agent.tools or [] if hasattr(t, "get_tools")]:
                try:
                    await ts.get_tools()
                except Exception as ex:
                    print(f"[dashboard] tool connection not ready yet ({ex}); it opens on the first run", flush=True)
            AGENT["nocontext"] = agent
        return AGENT["nocontext"]
    key = "agent_raw" if kind == "agent_raw" else "agent"   # raw chart mode has its own agent and connections
    if AGENT[key] is None:
        from propel.agent.authorization_agent import agent as A
        agent = _install(A.build_agent(model=A.make_model(), raw=key == "agent_raw"))
        for ts in agent.tools or []:
            try:
                await ts.get_tools()   # opens the connection now, not in the first run
            except Exception as ex:
                print(f"[dashboard] tool connection not ready yet ({ex}); it opens on the first run", flush=True)
        AGENT[key] = agent
    return AGENT[key]


_LIB_TOKENS: list[int] = []


def library_tokens() -> int:
    """Tokens of the whole policy library, read whole (counted once)."""
    if not _LIB_TOKENS:
        import litellm
        from propel.baseline import compare as cmp, library
        _LIB_TOKENS.append(litellm.token_counter(model=llm.TOKEN_MODEL, text=library.whole_text()))
    return _LIB_TOKENS[0]


@app.on_event("startup")
async def _warm():
    if not SCRIPTED and llm.has_key():
        await shared_agent()
        await shared_agent("nocontext")
        from propel.baseline import library   # embed the library once, so lane A's first run does not wait for it
        await asyncio.to_thread(library.retrieve, "prior authorization")
        await asyncio.to_thread(library_tokens)


@app.on_event("shutdown")
async def _close():
    for ts in [t for a in AGENT.values() if a for t in (getattr(a, "tools", None) or []) if hasattr(t, "close")]:
        try:
            await ts.close()
        except Exception:
            pass


async def run_agent(run: Run, kind: str = "agent"):
    """Mode B: the authorization agent, or mode A (kind "nocontext"): the same agent without Kanini Context, which
    reads the policy documents itself. The page sees each step as it happens. Lane A is marked against the rules'
    answer for the same order when it finishes."""
    from google.adk.runners import Runner
    from google.adk.sessions import InMemorySessionService
    from google.genai import types

    run.loop = asyncio.get_running_loop()
    run.usage = {"turn": 0, "in": 0, "out": 0}
    run.clock = {"t": time.perf_counter(), "t0": time.perf_counter(), "ai": 0.0, "tools": 0.0, "setup": None, "steps": []}
    if SCRIPTED:   # a fresh agent per run: the scripted stand-in follows one patient
        sys.path.insert(0, str(ROOT / "tests"))
        from scripted_model import ScriptedModel
        from propel.agent.authorization_agent import agent as A
        if kind == "nocontext":
            from scripted_nocontext import ScriptedNoContextModel
            from propel.agent.no_context_agent import agent as N
            agent = _install(N.build_agent(model=ScriptedNoContextModel(patient_id=run.patient)))
        else:
            agent = _install(A.build_agent(model=ScriptedModel(patient_id=run.patient, raw=run.raw), raw=run.raw))
    else:
        agent = await shared_agent("agent_raw" if kind == "agent" and run.raw else kind)
    svc = InMemorySessionService()
    runner = Runner(app_name="dashboard", agent=agent, session_service=svc)
    s = await svc.create_session(app_name="dashboard", user_id="staff")
    SESSIONS[s.id] = run
    msg = types.Content(role="user", parts=[types.Part(text=f"Check prior authorization for the open order for patient {run.patient}.")])
    from google.adk.agents.run_config import RunConfig
    from propel.agent.no_context_agent import agent as N
    cfg = RunConfig(max_llm_calls=N.MAX_CALLS) if kind == "nocontext" else RunConfig()
    texts: list[str] = []
    try:
        for _ in range(3):
            confirm_id = None
            async for ev in runner.run_async(user_id="staff", session_id=s.id, new_message=msg, run_config=cfg):
                texts.extend(p.text for p in (ev.content.parts if ev.content else []) or [] if getattr(p, "text", None))
                for part in (ev.content.parts if ev.content else []) or []:
                    if part.function_call and part.function_call.name == "adk_request_confirmation":
                        confirm_id = part.function_call.id
            if not confirm_id or run.stale:   # a replaced run never waits for approval
                break
            run.confirm = run.loop.create_future()
            await run.emit("timing", **_timing(run))
            await run.emit("confirm_request", llm_calls=run.usage["turn"], tokens_in=run.usage["in"], tokens_out=run.usage["out"])
            try:
                approved = await asyncio.wait_for(run.confirm, timeout=600)
            except (asyncio.TimeoutError, asyncio.CancelledError):   # left waiting, or a new run started: nothing is recorded
                await run.emit("abandoned")
                break
            await run.emit("confirm", approved=approved)
            msg = types.Content(role="user", parts=[types.Part(function_response=types.FunctionResponse(
                id=confirm_id, name="adk_request_confirmation", response={"confirmed": approved}))])
        if not any(e["kind"] == "timing" for e in run.events):
            await run.emit("timing", **_timing(run))
        if kind == "nocontext" and not run.stale:   # lane A: its card's outcome against the rules' answer for the order
            ans = N.card_outcome("\n".join(texts))
            ref = await asyncio.to_thread(_rules_answer, run.patient)
            await run.emit("answer", answer=ans or "no card")
            await run.emit("reference", outcome=ref["outcome"], matches=ans == ref["outcome"])
        if run.stale:
            await run.emit("abandoned")
        await asyncio.sleep(0)
        await run.emit("done", llm_calls=run.usage["turn"], tokens_in=run.usage["in"], tokens_out=run.usage["out"])
    except Exception as ex:   # shown on the page; the run stops
        await run.emit("error", message=str(ex)[:400])
    finally:
        SESSIONS.pop(s.id, None)
        if SCRIPTED:   # the shared agent keeps its connections; a per-run agent closes its own
            for t in agent.tools or []:
                close = getattr(t, "close", None)
                if close:
                    try:
                        await close()
                    except Exception:
                        pass
        run.done = True


def _rules_answer(pid: str) -> dict:
    """The rules' answer for a patient's open order: what lane A is marked against."""
    p, o = _order(pid)
    f = {**p["facts"], "encounter_type": o["encounter_type"], "urgency": o["urgency"], "request_type": o["request_type"]}
    with db() as c:
        return c.execute("SELECT kc_api.evaluate_order(%s,%s,%s,%s::date,%s::jsonb)", (p["coverage"]["plan"], p["coverage"]["state"],
                         "HCPCS|" + o["code"], o["date_of_service"], json.dumps(f))).fetchone()[0]


@app.post("/api/run")
async def start(body: dict):
    pid, mode, raw = body.get("patient"), body.get("mode", "agent"), bool(body.get("raw")) and body.get("mode", "agent") == "agent"
    if not isinstance(pid, str) or not isinstance(mode, str) or pid not in PATIENTS or mode not in ("agent", "nocontext", "workflow", "documents"):
        raise HTTPException(400, "patient must be a known patient id and mode agent, workflow or documents")
    for old in [x for x in RUNS.values() if x.mode == mode]:   # a new run of a mode replaces the last one of that mode
        if old.confirm and not old.confirm.done():
            old.confirm.cancel()
        elif old.task and not old.task.done():   # still mid-run: it stops at its next model turn and closes its sessions
            old.stale = True
    for rid in [r for r, x in RUNS.items() if x.done][:-20]:   # keep the last runs only
        RUNS.pop(rid, None)
    run = Run(pid, mode, raw)
    RUNS[run.id] = run
    await run.emit("start", patient=pid, mode=mode, raw=raw, order=PATIENTS[pid]["orders"][0]["order_id"])
    run.task = asyncio.create_task({"agent": run_agent, "nocontext": lambda r: run_agent(r, "nocontext"), "workflow": run_workflow,
                                    "documents": run_documents}[mode](run))
    return {"run": run.id}


@app.post("/api/run/{rid}/confirm")
async def confirm(rid: str, body: dict):
    run = RUNS.get(rid)
    if not run or not run.confirm or run.confirm.done():
        raise HTTPException(409, "nothing waiting for approval")
    run.confirm.set_result(bool(body.get("approved")))
    return {"ok": True}


@app.get("/api/run/{rid}/events")
async def events(rid: str, request: Request):
    run = RUNS.get(rid)
    if not run:
        raise HTTPException(404, "no such run")
    last = request.headers.get("last-event-id")   # a reconnecting browser resumes after the last event it saw

    async def stream():
        i = int(last) + 1 if last and last.isdigit() else 0
        while True:
            async with run.cond:
                while i >= len(run.events):
                    if run.done:   # a browser resuming after the last event: nothing more will come
                        yield "retry: 86400000\n\n"
                        return
                    try:
                        await asyncio.wait_for(run.cond.wait(), timeout=15)
                    except asyncio.TimeoutError:
                        break
                batch = run.events[i:]
            if not batch:
                yield ": keep-alive\n\n"
                continue
            for ev in batch:
                i += 1
                yield f"id: {ev['seq']}\ndata: {json.dumps(ev, default=str)}\n\n"
                if ev["kind"] in ("done", "error"):
                    yield "retry: 86400000\n\n"   # the run is over: the browser should not reconnect
                    return

    return StreamingResponse(stream(), media_type="text/event-stream", headers={"Cache-Control": "no-cache"})


def main(argv: list[str]) -> int:
    global SCRIPTED
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--port", type=int, default=8090)
    ap.add_argument("--scripted", action="store_true", help="scripted stand-in model, for a rehearsal with no API key")
    args = ap.parse_args(argv)
    SCRIPTED = args.scripted
    import uvicorn
    print(f"Kanini Context dashboard: http://127.0.0.1:{args.port}")
    uvicorn.run(app, host="127.0.0.1", port=args.port, log_level="warning")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
