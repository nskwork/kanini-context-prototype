"""How many LLM calls and tokens Kanini Context saves, and whether answers repeat.

Each demo scenario is answered three ways, several times:
  A  agent, no context     the same agent and model, reading the policy documents itself (no Kanini Context)
  B  agent with Kanini        the Propel agent calls the Kanini Context tools; the outcome comes from rules_evaluate
  C  workflow with Kanini     Propel calls rules_evaluate directly; no LLM at all

Per mode and scenario it reports LLM calls, input and output tokens, time, the outcomes seen across runs, and
whether they match the reviewed rules.

What "matches the rules" means in each lane:
  C  is the answer key. It is the engineer-approved rules applied by plain code, so it matches by definition.
     Its lane shows cost (no model, milliseconds) and that the answer repeats, not accuracy.
  A  is graded against that key: the model decides from the documents on its own.
  B  takes its outcome from the rules_evaluate result, so "matches" checks that the agent called the rules
     with the right plan, state, code and facts. Separately, the report counts how often the model wrote the
     right Outcome line on its own card; the card guard corrects it otherwise.

    python -m propel.baseline.compare --offline          # C only, plus the size of A's prompts (no API key needed)
    python -m propel.baseline.compare --runs 5           # all three (needs OPENAI_API_KEY or Azure OpenAI, and the Kanini server)
    python -m propel.baseline.compare --runs 5 --only B --b-mode raw   # B reading the raw chart (saved as B_raw)

Mode A uses no part of Kanini Context. By default it is the same agent as B without the context layer
(propel/agent/no_context_agent): same model, same patient-record tool, and document tools in place of Kanini
Context, so it finds and reads the policy itself for every order. This is the dashboard's lane A. Two earlier
baselines can be run beside it (--a-docs agent,rag,whole): "rag" ranks the library's passages against the order and
sends the best 16, and "whole" sends every document whole. See propel/baseline/library.py.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import statistics
import sys
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from kanini_context import env  # noqa: E402  (loads .env)
from kanini_context.curation.pdftext import pages  # noqa: E402

import psycopg  # noqa: E402

PATIENTS = json.loads((ROOT / "propel/journey/patients.json").read_text(encoding="utf-8"))["patients"]
MANIFEST = {m["source_id"]: m for m in json.loads((ROOT / "kanini_context/sources/manifest.json").read_text(encoding="utf-8"))}
OUT = ROOT / "propel/baseline/results"
from propel.llm import MODEL, TOKEN_MODEL  # noqa: E402  (OpenAI or Azure OpenAI)
SCENARIOS = [(str(i), pid) for i, pid in enumerate(PATIENTS, 1)]   # every patient in the journey data
# What any application knows about its own plans and states; the pack is not consulted.
PLAN_NAMES = {"original-medicare": "Original Medicare (Part B)", "uhc-ma": "UnitedHealthcare Medicare Advantage"}
STATE_NAMES = {"TN": "Tennessee", "OH": "Ohio", "CA": "California", "TX": "Texas"}
A_MODES = {"agent": "A: same agent, no Kanini Context", "rag": "AI + RAG over the library", "whole": "AI reads the whole library"}
A_EFFORT = ""   # --a-effort: run A at another reasoning effort, to check A is not held back by the low setting
OUTCOMES = ["pa_required", "no_pa", "exempt", "other_gate", "needs_facts", "unknown"]

PROMPT = """You decide whether an order needs prior authorization, using only the policy documents below.
Coverage: {plan}, member in {state}. Order: HCPCS {code}, {desc}, date of service {dos}, {enc}, {urg} request.
Patient facts: {facts}

Answer with JSON only: {{"outcome": one of {outcomes}, "safe_to_act": true or false,
"reasons": [short strings], "citation": "document and section",
"records": [every record or document the governing policies require for this order: labs with their limits, notes,
measurements, diagnoses, prior treatments; one short string each]}}.
Use other_gate when no approval is needed but the coverage criteria are not met; needs_facts when a fact needed
to decide is missing; unknown when the documents do not settle it.

DOCUMENTS
{docs}"""


def order(pid: str) -> tuple[dict, dict, dict]:
    p = PATIENTS[pid]
    o = p["orders"][0]
    f = {**p["facts"], "encounter_type": o["encounter_type"], "urgency": o["urgency"], "request_type": o["request_type"]}
    return p, o, f


def a_documents(pid: str, mode: str) -> tuple[str, dict]:
    """The document text A reads for this order, and what was sent: no rule, binding or citation from the pack."""
    from propel.baseline import library
    if mode == "whole":
        return library.whole_text(), {"documents": [d["title"] for d in library.documents()]}
    found, method = library.retrieve(rag_query(pid))
    return library.rag_text(found), {"method": method,
                                     "passages": [{"title": p["title"], "page": p["page"]} for p in found]}


def rag_query(pid: str) -> str:
    p, o, _ = order(pid)
    return (f"Does this order need prior authorization? {PLAN_NAMES.get(p['coverage']['plan'], p['coverage']['plan'])}, "
            f"{STATE_NAMES.get(p['coverage']['state'], p['coverage']['state'])}. HCPCS {o['code']} {o['description']}, "
            f"date of service {o['date_of_service']}. Patient: {json.dumps(p['facts'])}")


def prompt_for(pid: str, mode: str = "rag") -> tuple[str, dict]:
    p, o, f = order(pid)
    text, sent = a_documents(pid, mode)
    return PROMPT.format(plan=PLAN_NAMES.get(p["coverage"]["plan"], p["coverage"]["plan"]),
                         state=STATE_NAMES.get(p["coverage"]["state"], p["coverage"]["state"]), code=o["code"],
                         desc=o["description"], dos=o["date_of_service"], enc=o["encounter_type"], urg=o["urgency"],
                         facts=json.dumps(p["facts"]), outcomes=OUTCOMES, docs=text), sent


# --- C: workflow with Kanini Context, no LLM ----------------------------------------------------------------------

def run_c(pid: str) -> dict:
    p, o, f = order(pid)
    with psycopg.connect(f"dbname={env.CLIENT_DB}") as c:
        t = time.perf_counter()
        r = c.execute("SELECT kc_api.evaluate_order(%s,%s,%s,%s::date,%s::jsonb)",
                      (p["coverage"]["plan"], p["coverage"]["state"], "HCPCS|" + o["code"], o["date_of_service"], json.dumps(f))).fetchone()[0]
        ms = (time.perf_counter() - t) * 1000
    return {"outcome": r["outcome"], "safe_to_act": r["safe_to_act"], "llm_calls": 0, "tokens_in": 0, "tokens_out": 0,
            "ms": ms, "rule": (r.get("primary_rule") or {}).get("rule_ref")}


# --- A: a plain LLM application over the policy library --------------------------------------------------------------------------------

def run_a(pid: str, mode: str = "rag") -> dict:
    import litellm
    t = time.perf_counter()   # includes ranking the passages (one embedding call for the question) in RAG mode
    effort = (A_EFFORT or os.environ.get("PROPEL_REASONING_EFFORT", "low")).strip()
    prompt, _ = prompt_for(pid, mode)
    from propel import llm
    resp = llm.completion(model=MODEL, messages=[{"role": "user", "content": prompt}],
                              response_format={"type": "json_object"}, **({"reasoning_effort": effort} if effort else {}))
    ms = (time.perf_counter() - t) * 1000
    try:
        ans = json.loads(resp.choices[0].message.content)
    except (ValueError, TypeError):
        ans = {"outcome": "unparseable"}
    u = resp.usage
    return {"outcome": ans.get("outcome"), "safe_to_act": ans.get("safe_to_act"), "llm_calls": 1, "reasons": ans.get("reasons") or [],
            "records": [str(x) for x in (ans.get("records") or [])],
            "tokens_in": u.prompt_tokens, "tokens_out": u.completion_tokens, "ms": ms, "rule": ans.get("citation")}


# --- B: the agent with Kanini Context ----------------------------------------------------------------------------

FACT_KEYS = ("dialysis_status", "diagnosis_codes", "hgb_g_dl", "egfr", "creatinine_date")


def facts_match(passed: dict | None, want: dict) -> bool | None:
    """Whether the facts B passed to rules_evaluate are the patient's registered facts (raw chart mode)."""
    if passed is None:
        return None
    norm = lambda v: sorted(v) if isinstance(v, list) else v  # noqa: E731
    return all(norm(passed.get(k)) == norm(want.get(k)) for k in FACT_KEYS)


async def run_b_async(pid: str, raw: bool = False, model=None) -> dict:
    """One run of lane B. raw: the agent reads the chart. model: another model object (the scripted stand-in in
    tests, or a smaller model for the sensitivity test); default the configured model."""
    from google.adk.runners import Runner
    from google.adk.sessions import InMemorySessionService
    from google.genai import types
    from propel.agent.authorization_agent.agent import build_agent, make_model

    usage = {"calls": 0, "in": 0, "out": 0}
    texts: list[str] = []

    def count(callback_context, llm_response):
        um = llm_response.usage_metadata
        if um:
            usage["calls"] += 1
            usage["in"] += um.prompt_token_count or 0
            usage["out"] += um.candidates_token_count or 0
        return None

    agent = build_agent(model=model or make_model(), raw=raw)
    own_records: list[dict] = []   # the record calls as the model wrote them, before the guard sets the fields
    guard = agent.after_model_callback   # keep the agent's own decision-card guard, and count usage after it

    def guarded(callback_context, llm_response):
        # the model's own words, kept before the guard sets the Outcome line from the rules
        parts = (llm_response.content.parts if llm_response.content else None) or []
        texts.extend(p.text for p in parts if getattr(p, "text", None))
        own_records.extend(dict(p.function_call.args or {}) for p in parts
                           if getattr(p, "function_call", None) and p.function_call.name == "journey_record")
        guard(callback_context, llm_response)
        return count(callback_context, llm_response)
    agent.after_model_callback = guarded
    svc = InMemorySessionService()
    runner = Runner(app_name="compare", agent=agent, session_service=svc)
    s = await svc.create_session(app_name="compare", user_id="staff")
    # Open the tool connections before the clock starts: a running service keeps them open (as the dashboard does),
    # so connecting is set-up, not part of answering an order. Its time is reported separately.
    t0 = time.perf_counter()
    for ts in agent.tools or []:
        await ts.get_tools()
    setup_ms = (time.perf_counter() - t0) * 1000
    msg = types.Content(role="user", parts=[types.Part(text=f"Check prior authorization for the open order for patient {pid}.")])
    outcome, ev_result, passed, tools, t = None, None, None, [], time.perf_counter()
    doc_items: list[str] = []   # what documents_needed gave the agent: the records it had in hand
    # The run ends with the decision card, and with the staff confirmation prompt when the agent proposes a record.
    # Nothing is confirmed, so nothing is written; the staff member's click and the model's reply to it are not counted.
    async for ev in runner.run_async(user_id="staff", session_id=s.id, new_message=msg):
        for part in (ev.content.parts if ev.content else []) or []:
            if part.function_call and part.function_call.name != "adk_request_confirmation":
                tools.append(part.function_call.name)
            if part.function_call and part.function_call.name == "rules_evaluate":
                passed = dict(part.function_call.args or {})   # the last call counts: the model may correct itself
            if part.function_response and part.function_response.name == "rules_evaluate":
                r = part.function_response.response or {}
                r = r.get("structuredContent") or (json.loads(r["content"][0]["text"]) if r.get("content") else r)
                if isinstance(r, dict) and "outcome" in r:   # a refused call (invalid input) is the model's to correct
                    outcome, ev_result = r.get("outcome"), r
            if part.function_response and part.function_response.name == "documents_needed":
                r = part.function_response.response or {}
                r = r.get("structuredContent") or (json.loads(r["content"][0]["text"]) if r.get("content") else r)
                if isinstance(r, dict) and isinstance(r.get("items"), list):
                    doc_items = [i.get("element") for i in r["items"] if isinstance(i, dict)]
    ms = (time.perf_counter() - t) * 1000
    from propel.agent.authorization_agent.agent import _OUTCOME_LINE, outcome_line_agrees
    # the card's own Outcome line (same pattern the guard uses), not other lines that mention an outcome
    lines = [m.group(0).strip() for x in texts for m in _OUTCOME_LINE.finditer(x)]
    for ts in agent.tools:
        await ts.close()
    return {"outcome": outcome, "safe_to_act": None, "llm_calls": usage["calls"], "tokens_in": usage["in"],
            "tokens_out": usage["out"], "ms": ms, "setup_ms": setup_ms, "rule": None,
            # the model's card states the rules' outcome and safe-to-act flag in its own words (before any correction)
            # None: no card before the approval prompt (the model sent the record request alone and writes the card
            # after staff approve, which is not part of answering); otherwise whether its card agrees with the rules
            "card_by_model": (all(outcome_line_agrees(ln, ev_result) for ln in lines) if lines else None),
            "card_lines": lines, "passed": passed, "texts": texts, "own_records": own_records, "tools": tools,
            "result": ev_result, "doc_items": doc_items}


async def run_a_agent_async(pid: str, model=None) -> dict:
    """A, the same agent without Kanini Context (propel/agent/no_context_agent): it finds and reads the policy
    documents itself. Counted like B; its card's Outcome line is the answer graded against the rules."""
    from google.adk.agents.run_config import RunConfig
    from google.adk.runners import Runner
    from google.adk.sessions import InMemorySessionService
    from google.genai import types
    from propel.agent.no_context_agent import agent as N

    usage = {"calls": 0, "in": 0, "out": 0, "reads": 0, "searches": 0}
    texts: list[str] = []

    def count(callback_context, llm_response):
        um = llm_response.usage_metadata
        parts = (llm_response.content.parts if llm_response.content else None) or []
        texts.extend(p.text for p in parts if getattr(p, "text", None))
        for p in parts:
            if p.function_call and p.function_call.name == "read_pages":
                usage["reads"] += len((p.function_call.args or {}).get("pages") or [1])
            if p.function_call and p.function_call.name == "search_documents":
                usage["searches"] += 1
        if um:
            usage["calls"] += 1
            usage["in"] += um.prompt_token_count or 0
            usage["out"] += um.candidates_token_count or 0
        return None

    agent = N.build_agent(model=model)
    agent.after_model_callback = count
    svc = InMemorySessionService()
    runner = Runner(app_name="compare", agent=agent, session_service=svc)
    s = await svc.create_session(app_name="compare", user_id="staff")
    t0 = time.perf_counter()
    for ts in [t for t in agent.tools or [] if hasattr(t, "get_tools")]:
        await ts.get_tools()
    setup_ms = (time.perf_counter() - t0) * 1000
    msg = types.Content(role="user", parts=[types.Part(text=f"Check prior authorization for the open order for patient {pid}.")])
    t = time.perf_counter()
    async for _ in runner.run_async(user_id="staff", session_id=s.id, new_message=msg, run_config=RunConfig(max_llm_calls=N.MAX_CALLS)):
        pass
    ms = (time.perf_counter() - t) * 1000
    for ts in [t for t in agent.tools or [] if hasattr(t, "close")]:
        await ts.close()
    return {"outcome": N.card_outcome("\n".join(texts)) or "no card", "safe_to_act": None, "llm_calls": usage["calls"],
            "tokens_in": usage["in"], "tokens_out": usage["out"], "ms": ms, "setup_ms": setup_ms, "rule": None,
            "pages_read": usage["reads"], "searches": usage["searches"], "card": "\n".join(texts)}


def run_a_agent(pid: str) -> dict:
    from propel import llm
    return llm.with_backoff(lambda: asyncio.run(run_a_agent_async(pid)), what="agent run (A)")


def run_b(pid: str, raw: bool = False) -> dict:
    from propel import llm
    os.environ["PROPEL_DECISION_LOG"] = str(OUT / "compare_decisions.jsonl")
    return llm.with_backoff(lambda: asyncio.run(run_b_async(pid, raw)), what="agent run (B)")


# --- report ------------------------------------------------------------------------------------------------------

def summarise(runs: list[dict], ref: str) -> dict:
    outs = Counter(r["outcome"] for r in runs)
    return {"runs": len(runs), "outcomes": dict(outs), "matches_rules": sum(1 for r in runs if r["outcome"] == ref),
            "llm_calls": statistics.mean(r["llm_calls"] for r in runs),
            "tokens_in": statistics.mean(r["tokens_in"] for r in runs), "tokens_out": statistics.mean(r["tokens_out"] for r in runs),
            "seconds": statistics.mean(r["ms"] for r in runs) / 1000,
            **({"setup_seconds": statistics.mean(r["setup_ms"] for r in runs) / 1000} if runs and "setup_ms" in runs[0] else {}),
            **({"card_written": sum(1 for r in runs if r["card_by_model"] is not None),
                "card_right_by_model": sum(1 for r in runs if r["card_by_model"])} if runs and "card_by_model" in runs[0] else {})}


def _server_up() -> bool:
    import socket
    from urllib.parse import urlparse
    u = urlparse(os.environ.get("KC_MCP_URL", "http://127.0.0.1:8765/mcp"))
    try:
        socket.create_connection((u.hostname, u.port or 80), timeout=2).close()
        return True
    except OSError:
        return False


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--runs", type=int, default=5)
    ap.add_argument("--a-effort", default="", help="reasoning effort for A only (e.g. medium); default: same as B")
    ap.add_argument("--a-docs", default="agent", help="lane A: agent (the same agent without Kanini Context, default), "
                    "rag, whole, or a comma list such as agent,rag,whole")
    ap.add_argument("--only", choices=["A", "B"], help="run one of the model lanes only (C always runs: it is the key)")
    ap.add_argument("--offline", action="store_true", help="mode C and A's prompt sizes only; no LLM calls")
    ap.add_argument("--b-mode", choices=["structured", "raw"], default="structured",
                    help="B is handed the facts (structured, default) or reads the raw chart (saved as B_raw)")
    args = ap.parse_args(argv)
    global A_EFFORT
    A_EFFORT = args.a_effort
    a_modes = [m for m in args.a_docs.split(",") if m in A_MODES]
    if not args.offline and args.only != "A" and not _server_up():
        print(f"Kanini Context server not reachable at {os.environ.get('KC_MCP_URL')}; mode B needs it.\n"
              "Start it in another terminal first:  python -m kanini_context.server.mcp_server --http 8765")
        return 1
    OUT.mkdir(parents=True, exist_ok=True)
    import litellm

    effort = os.environ.get("PROPEL_REASONING_EFFORT", "low").strip() or "provider default"
    stamp = datetime.now().strftime("%Y%m%d-%H%M")
    report = {"at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "model": MODEL,
              "reasoning_effort": effort, "a_reasoning_effort": args.a_effort or effort, "a_docs": a_modes,
              "b_mode": args.b_mode, "scenarios": {}}
    for sc, pid in SCENARIOS:
        c_runs = [run_c(pid) for _ in range(args.runs)]
        ref = c_runs[0]["outcome"]
        entry = {"patient": pid, "reference_outcome": ref, "rule": c_runs[0]["rule"], "C": summarise(c_runs, ref)}
        for m in [m for m in a_modes if m != "agent"]:   # the agent finds its own documents: no prompt to size
            prompt, sent = prompt_for(pid, m)
            entry[f"A_{m}_prompt_tokens"] = litellm.token_counter(model=TOKEN_MODEL, text=prompt)
            entry[f"A_{m}_sent"] = sent
        if not args.offline:
            if args.only != "B":
                for m in a_modes:
                    try:
                        runs_m = [run_a_agent(pid) if m == "agent" else run_a(pid, m) for _ in range(args.runs)]
                    except Exception as ex:   # one lane failing (a rate limit that never cleared) does not stop the rest
                        entry[f"A_{m}_error"] = f"{type(ex).__name__}: {str(ex)[:300]}"
                        print(f"  A {m} on {pid} stopped: {entry[f'A_{m}_error']}", flush=True)
                        continue
                    entry[f"A_{m}"] = summarise(runs_m, ref)
                    # every run's answer and the AI's own words, so what broke can be quoted later
                    entry[f"A_{m}_runs"] = [{"outcome": r["outcome"], "reasons": r.get("reasons"), "card": r.get("card"),
                                             "rule_cited": r.get("rule"), "records": r.get("records")} for r in runs_m]
                    if m == "agent":
                        entry["A_agent"]["pages_read"] = statistics.mean(r["pages_read"] for r in runs_m)
                        entry["A_agent"]["searches"] = statistics.mean(r["searches"] for r in runs_m)
            if args.only != "A":
                raw = args.b_mode == "raw"
                key = "B_raw" if raw else "B"
                try:
                    b_runs = [run_b(pid, raw) for _ in range(args.runs)]
                except Exception as ex:
                    entry[f"{key}_error"] = f"{type(ex).__name__}: {str(ex)[:300]}"
                    print(f"  {key} on {pid} stopped: {entry[f'{key}_error']}", flush=True)
                    b_runs = []
            if args.only != "A" and b_runs:
                entry[key] = summarise(b_runs, ref)
                entry[f"{key}_card_lines"] = [r["card_lines"] for r in b_runs]   # what the model wrote, for checking
                # the model's words and the records documents_needed gave it, for the documents score
                entry[f"{key}_runs"] = [{"texts": r["texts"], "doc_items": r.get("doc_items") or [], "tools": r["tools"]}
                                        for r in b_runs]
                if raw:   # did B read the chart right: the facts it passed against the registered facts
                    entry[key]["facts_right"] = sum(1 for r in b_runs if facts_match((r["passed"] or {}).get("facts"), PATIENTS[pid]["facts"]))
                    entry[f"{key}_passed"] = [r["passed"] for r in b_runs]
        report["scenarios"][sc] = entry
        # saved after every order, so a run that stops part way keeps what it finished
        (OUT / f"compare-{stamp}.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        sizes = ", ".join(f"{m} {entry[f'A_{m}_prompt_tokens']:,}" for m in a_modes if f"A_{m}_prompt_tokens" in entry)
        print(f"scenario {sc:3} {pid:16} rules: {ref:12}" + (f" A prompt {sizes} tokens" if sizes and args.only != "B" else "")
              + "".join(f" | A {m} {entry[f'A_{m}']['matches_rules']}/{args.runs} match, {dict(entry[f'A_{m}']['outcomes'])}"
                        for m in a_modes if f"A_{m}" in entry)
              + (f" | B {entry['B']['matches_rules']}/{args.runs} used the rules' answer, own card right"
                 f" {entry['B']['card_right_by_model']} of {entry['B']['card_written']} written, {entry['B']['llm_calls']:.1f} calls" if "B" in entry else "")
              + (f" | B reading the chart {entry['B_raw']['matches_rules']}/{args.runs} right answer, facts right "
                 f"{entry['B_raw']['facts_right']}/{args.runs}" if "B_raw" in entry else ""))

    (OUT / f"compare-{stamp}.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    a_eff = f", A at {args.a_effort}" if args.a_effort else ""
    lines = [f"# Kanini Context: LLM calls saved ({report['at']}, {MODEL}, reasoning effort {effort}{a_eff}, {args.runs} runs per scenario)", "",
             "C is the answer key: the engineer-approved rules applied by plain code. A is graded against it. "
             "B states the rules' answer by design, so its check is whether the agent called the rules correctly.", "",
             "A uses no part of Kanini Context: it answers from the whole policy library. "
             + "; ".join(f"{A_MODES[m]}" for m in a_modes) + ".", "",
             "| Scenario | Rules say (answer key) | " + " | ".join(A_MODES[m] for m in a_modes)
             + " | B: AI agent + Kanini Context | C: no AI, rules applied directly |",
             "| --- | --- | " + "--- | " * len(a_modes) + "--- | --- |"]
    for sc, e in report["scenarios"].items():
        def cell(m):
            if m not in e:
                return f"{e[m + '_prompt_tokens']:,} input tokens per call (not run)" if m + "_prompt_tokens" in e else "not run"
            s = e[m]
            cost = f"{s['llm_calls']:.1f} LLM calls; {s['tokens_in']:,.0f} in / {s['tokens_out']:,.0f} out tokens; {s['seconds']:.2f} s"
            if m == "C":
                return f"answer key; same answer {max(s['outcomes'].values())}/{s['runs']} runs; {cost}"
            if m == "B":
                card = (f"model's own card right in {s['card_right_by_model']} of {s['card_written']} written before approval"
                        if s["card_written"] else "no card before approval (written after staff approve)")
                return (f"{s['matches_rules']}/{s['runs']} used the rules' answer; {card}; "
                        f"{cost} (+{s['setup_seconds']:.2f} s one-off connection, not counted)")
            if m == "A_agent":
                return (f"{s['matches_rules']}/{s['runs']} match the key; {cost}; {s.get('searches', 0):.1f} searches, "
                        f"{s.get('pages_read', 0):.1f} pages read (+{s['setup_seconds']:.2f} s one-off connection, not counted)")
            return f"{s['matches_rules']}/{s['runs']} match the key; {cost}"
        lines.append(f"| {sc} ({e['patient']}) | {e['reference_outcome']} | "
                     + " | ".join(cell(f"A_{m}") for m in a_modes) + f" | {cell('B')} | {cell('C')} |")
    if any("B_raw" in e for e in report["scenarios"].values()):
        lines += ["", "B reading the raw chart (labs with dates and units, diagnoses, notes; no ready-made facts):", "",
                  "| Scenario | Rules say | Right answer | Facts read right | LLM calls | Tokens in |", "| --- | --- | --- | --- | --- | --- |"]
        for sc, e in report["scenarios"].items():
            if "B_raw" in e:
                s = e["B_raw"]
                lines.append(f"| {sc} ({e['patient']}) | {e['reference_outcome']} | {s['matches_rules']}/{s['runs']} | "
                             f"{s['facts_right']}/{s['runs']} | {s['llm_calls']:.1f} | {s['tokens_in']:,.0f} |")
    for m in a_modes:
        if any(f"A_{m}" in e for e in report["scenarios"].values()):
            lines += ["", f"{A_MODES[m]}, answers per scenario: "
                      + "; ".join(f"{sc} {dict(e[f'A_{m}']['outcomes'])}" for sc, e in report["scenarios"].items())]
    lines += ["", "Notes:",
              "- A (agent) is the same Propel agent and model as B, with the patient-record tool and three document tools "
              "(list, search, read up to 3 pages) in place of Kanini Context: it finds and reads the policy itself for every order.",
              "- The policy library is every saved document (" + str(len(__import__("propel.baseline.library", fromlist=["x"]).documents()))
              + " documents). RAG ranks its passages (about 600 tokens each) against the order and sends the best "
              + str(__import__("propel.baseline.library", fromlist=["x"]).TOP_K) + "; ranking: "
              + ", ".join(sorted({e[f"A_rag_sent"]["method"] for e in report["scenarios"].values() if "A_rag_sent" in e}) or {"not run"})
              + ". The passages sent for each order are listed in the JSON report. A' sends every document whole.",
              "- A's time includes ranking the passages; building the passage index is one-off and not counted.",
              "- B counts the model calls up to the decision card and the staff confirmation prompt; the staff click is not counted. "
              "B's first call looks up the patient record, as A's does; the one-call baselines (search, every document) are handed it in their prompt.",
              "- \"Model's own card\": the Outcome line the model wrote, before the guard sets it from the rules, names the rules' "
              "outcome and safe-to-act flag (wording and punctuation do not count). Counted only when the card comes before the "
              "approval prompt: on orders that are recorded, the model often sends the record request alone and writes the card "
              "after staff approve. The lines are kept in the JSON report.",
              "- B's time starts once its tool connections are open, as in a running service; the connection time is shown separately.",
              "- C is the same rules_evaluate call made by plain code: no model. It is the answer key, so its lane shows cost and "
              "repeatability, not accuracy. Its time is the database call alone.",
              "- Not counted in any lane: the one-off model use when the rules were drafted from the documents."]
    from kanini_context.eval import documents
    docs = documents.score_runs(report)
    if docs:
        lines += ["", "Which documents (kanini_context/eval/documents.py: answer key from the documents' own words):", "",
                  "| Case | Lane | Items found (mean) | Runs with every item | Runs with no Records line | Missed most often |",
                  "| --- | --- | --- | --- | --- | --- |"]
        lines += [f"| {pid} | {lane} | {r['found_mean']} of {r['expected']} | {r['all_found_runs']}/{r['runs']} | "
                  f"{r['no_records_line_runs']} | {'; '.join(r['missed_most']) or 'none'} |"
                  for pid, lanes in docs.items() for lane, r in lanes.items()]
        report["documents"] = docs
        (OUT / f"compare-{stamp}.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    (OUT / f"compare-{stamp}.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\nreport: propel/baseline/results/compare-{stamp}.md")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
