"""Kanini Context MCP server: the agent's read-only window onto the client copy (kc_client).

Tools (names use underscores, as LLM function names must):
  context_applicable_rules  which reviewed rules apply to an order, and the facts and documents they need
  rules_evaluate            the decision packet for an order, given the patient's registered facts
  policy_search             the source text behind a rule reference, or rule references matching a phrase

Every answer comes from SQL over the reviewed pack, so the same question gives the same answer, with
rule references (rule_key@edition), page, quote and file hash. Each call writes one audit row: tool,
release, status, rule ids and duration; never the question's content.

    python -m kanini_context.server.mcp_server                 # stdio (how the agent starts it)
    python -m kanini_context.server.mcp_server --http 8765     # streamable HTTP, for inspection

Connection: the client copy named by KC_CLIENT_DB (default kc_client), with the usual PG* variables.
"""
from __future__ import annotations

import json
import re
import sys
import threading
import time
from datetime import date, datetime
from typing import Any

import psycopg
from fastmcp import FastMCP
from fastmcp.server.middleware import Middleware, MiddlewareContext
from fastmcp.tools import ToolResult

from kanini_context import env  # noqa: F401,E402  (loads .env)
DSN = f"dbname={env.CLIENT_DB}"



def _registry() -> tuple[str, str, str]:
    """Plans, services and facts the tools accept, read from the pack when the server starts, so the tool
    descriptions follow the loaded release instead of a hand-written list."""
    try:
        with psycopg.connect(DSN, connect_timeout=5) as c:
            plans = c.execute("""SELECT string_agg(e.natural_key || ' (' || coalesce(p.plan_type, e.natural_key) || ')', ', ' ORDER BY e.natural_key)
                                   FROM kc_core.plan p JOIN kc_core.entity e ON e.entity_id = p.entity_id""").fetchone()[0]
            services = c.execute("""SELECT string_agg(e.natural_key || ' (' || cc.label || ')', ', ' ORDER BY e.natural_key)
                                      FROM kc_core.concept cc JOIN kc_core.entity e ON e.entity_id = cc.entity_id""").fetchone()[0]
            facts = c.execute("""SELECT string_agg(fact || ' (' || CASE value_type
                                         WHEN 'enum' THEN (SELECT string_agg(x, '|') FROM jsonb_array_elements_text(allowed) x)
                                         WHEN 'code_list' THEN 'list of codes' WHEN 'date' THEN 'YYYY-MM-DD'
                                         ELSE value_type END || ')', '; ' ORDER BY fact)
                                    FROM kc_meta.fact_type""").fetchone()[0]
            return plans or "", services or "", facts or ""
    except psycopg.Error:
        return "(pack not reachable at start)", "(pack not reachable at start)", "(pack not reachable at start)"


PLANS, SERVICES, FACTS_HELP = _registry()

_lock = threading.Lock()
_conn: psycopg.Connection | None = None


def conn() -> psycopg.Connection:
    global _conn
    if _conn is None or _conn.closed:
        _conn = psycopg.connect(DSN, autocommit=True)
        _conn.execute("SET ROLE kc_agent")   # read-only to the pack; may only add audit rows (spec 5.5, 7.2)
    return _conn


def invalid(error: str) -> dict:
    return {"status": "invalid_input", "error": error, "safe_to_act": False, "next_step": "fix_input"}


CODE_SYSTEMS = {"HCPCS", "ICD10CM", "LOINC", "KCDE", "CPT", "NDC"}   # a system Kanini Context knows, or may hold


def norm_code(code: str) -> str | None:
    """'SYSTEM|code' as given (a known code system), or a bare HCPCS code (one letter and four digits) with its system
    added. Anything else, such as a service key passed as a code ('SYSTEM|esa-ckd-nd'), is refused."""
    c = code.strip()
    if "|" in c:
        system, _, value = c.partition("|")
        if system == "HCPCS":
            return c if re.fullmatch(r"[A-Z]\d{4}", value) else None
        return c if system in CODE_SYSTEMS and re.fullmatch(r"[A-Za-z0-9.\-]+", value) else None
    c = c.upper()
    return "HCPCS|" + c if re.fullmatch(r"[A-Z]\d{4}", c) else None


def norm_item(service: str, code: str) -> tuple[str | None, str | None]:
    """An order item: a code, or a service key from the pack. Returns (item, error)."""
    if code.strip():
        c = norm_code(code)
        return (c, None) if c else (None, CODE_ERROR)
    sv = service.strip()
    if not sv:
        return None, "missing field: service (or code)"
    if norm_code(sv):
        return norm_code(sv), None
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{1,60}", sv):
        return None, "service must be a service key from the pack, or a code"
    return sv, None


CODE_ERROR = ("code must be a HCPCS code (one letter and four digits, e.g. J0885) or SYSTEM|code; if the order has no "
              "code, call codes_lookup with the order's description")


def norm_date(d: str) -> str | None:
    try:
        return date.fromisoformat(d.strip()).isoformat()
    except (ValueError, AttributeError):
        return None


def norm_recorded(t: str) -> tuple[str | None, str | None]:
    """The optional 'as recorded' moment (spec 7.2): what the pack knew then. Empty means now."""
    if not t.strip():
        return "now", None
    try:
        return datetime.fromisoformat(t.strip().replace("Z", "+00:00")).isoformat(), None
    except ValueError:
        return None, "as_recorded must be an ISO date-time such as 2026-11-15T10:42:00Z"


COVERAGE_FIELDS = {"program", "payer", "plan", "state", "payer_position", "dsnp_integration"}


def norm_coverage(cov: dict) -> str | None:
    """A coverage object may hold only coverage fields (spec 7.2), so nothing about the patient can ride along."""
    extra = sorted(set(cov) - COVERAGE_FIELDS)
    return f"unexpected field: coverage.{extra[0]}" if extra else None


def _rule_keys(out) -> list[str]:
    refs = []
    if isinstance(out, dict):
        refs += out.get("rule_refs") or []
        refs += [r["rule_ref"] for r in (out.get("rules") or []) + (out.get("results") or []) if isinstance(r, dict) and "rule_ref" in r]
        refs += [w["rule_key"] for w in (out.get("winning_rules") or []) if isinstance(w, dict) and w.get("rule_key")]
        if isinstance(out.get("rule_ref"), str):
            refs.append(out["rule_ref"])
    return [r.split("@", 1)[0] for r in refs if r]


def call(tool: str, sql: str, args: tuple) -> dict:
    t0 = time.perf_counter()
    with _lock:
        c = conn()
        out = c.execute(sql, args).fetchone()[0]
        ms = (time.perf_counter() - t0) * 1000
        if isinstance(out, list) or out is None:
            out = {"status": "resolved", "results": out or []}
        if out.get("status") == "invalid_input":   # refused input is not logged
            return out
        keys = _rule_keys(out)
        c.execute("""INSERT INTO kc_client.tool_audit (tool, release_id, status, rule_ids, duration_ms)
                     SELECT %s, coalesce(current_setting('kc.release', true), 'none'), %s,
                            coalesce((SELECT array_agg(DISTINCT rule_id) FROM kc_core.rule WHERE rule_key = ANY (%s)), '{}'), %s""",
                  (tool, out.get("status") or out.get("outcome") or "resolved", keys, round(ms, 2)))
    return out


mcp = FastMCP(
    "kanini-context",
    instructions=("Answers about prior authorization, coverage criteria, deadlines and submission routes come from "
                  "Kanini Context, a reviewed rule pack. Use these tools instead of reasoning about payer policy yourself. "
                  "Act only when safe_to_act is true; otherwise follow next_step. Quote rule_refs when explaining a decision."))


@mcp.tool(description="""Which reviewed rules apply to an order before any patient facts, each with its rule_ref (rule@edition), source,
    and the facts and documents it needs. Call this first, then rules_evaluate with the facts it lists.

    plan: one of """ + PLANS + """. state: two-letter US state of the patient. date_of_service: YYYY-MM-DD.
    service: a service key, one of """ + SERVICES + """; or code: a HCPCS code (one letter and four digits) or SYSTEM|code.
    as_recorded (optional): an ISO date-time, to replay what the pack knew at that moment.
    """)
def context_applicable_rules(plan: str, state: str, date_of_service: str, service: str = "", code: str = "",
                             as_recorded: str = "") -> dict:
    item, err = norm_item(service, code)
    if err:
        return invalid(err)
    d = norm_date(date_of_service)
    if not d:
        return invalid("date_of_service must be YYYY-MM-DD")
    rec, err = norm_recorded(as_recorded)
    if err:
        return invalid(err)
    return call("context_applicable_rules", "SELECT kc_api.applicable_rules(%s, %s, %s, %s::date, %s::timestamptz)",
                (plan.strip().lower(), state.strip().upper(), item, d, rec))


@mcp.tool(description="""The decision for one order. outcome: pa_required, no_pa, exempt, other_gate (coverage criteria not met),
    needs_facts or unknown; with reasons, safe_to_act, next_step and next_step_detail, missing_facts, the coverage
    criteria checked against the facts, evidence to send, decision_clock, route, primary_rule, rule_refs and sources.
    The outcome always comes from this tool; never state one it did not return.

    plan: one of """ + PLANS + """. state: two-letter US state. code: HCPCS code. date_of_service: YYYY-MM-DD.
    facts: """ + FACTS_HELP + """
    as_recorded (optional): an ISO date-time, to replay what the pack answered at that moment.""")
def rules_evaluate(plan: str, state: str, code: str, date_of_service: str, facts: dict[str, Any] | None = None,
                   as_recorded: str = "") -> dict:
    c, d = norm_code(code), norm_date(date_of_service)
    if not c:
        return invalid(CODE_ERROR)
    if not d:
        return invalid("date_of_service must be YYYY-MM-DD")
    rec, err = norm_recorded(as_recorded)
    if err:
        return invalid(err)
    return call("rules_evaluate", "SELECT kc_api.evaluate_order(%s, %s, %s, %s::date, %s::jsonb, %s::timestamptz)",
                (plan.strip().lower(), state.strip().upper(), c, d, json.dumps(facts or {}), rec))


@mcp.tool(description="""The records and documents this order needs: the coverage criteria items and the payer's medical
    record items, each with its test (such as hemoglobin below 10 g/dL) and source, and how to send them. Takes the
    same arguments as rules_evaluate. items: element (what to keep or send), test, group and group_logic (any: one of
    the group is enough), rule_citation. status no_rule_found: no reviewed documentation rule for this order.

    plan: one of """ + PLANS + """. state: two-letter US state. code: HCPCS code. date_of_service: YYYY-MM-DD.
    facts: """ + FACTS_HELP + """
    as_recorded (optional): an ISO date-time, to replay what the pack answered at that moment.""")
def documents_needed(plan: str, state: str, code: str, date_of_service: str, facts: dict[str, Any] | None = None,
                     as_recorded: str = "") -> dict:
    c, d = norm_code(code), norm_date(date_of_service)
    if not c:
        return invalid(CODE_ERROR)
    if not d:
        return invalid("date_of_service must be YYYY-MM-DD")
    rec, err = norm_recorded(as_recorded)
    if err:
        return invalid(err)
    return call("documents_needed",
                "SELECT CASE WHEN cov IS NULL THEN jsonb_build_object('status', 'plan_or_state_not_in_pack', 'items', '[]'::jsonb, "
                "'next_step', 'human_review') ELSE kc_api.get_documentation_form(cov, %s, %s::date, %s::jsonb, NULL, "
                "%s::timestamptz) END FROM (SELECT kc_api.coverage_for(%s, %s) AS cov) x",
                (c, d, json.dumps(facts or {}), rec, plan.strip().lower(), state.strip().upper()))


@mcp.tool
def policy_search(query: str = "", rule_ref: str = "") -> dict:
    """The source text behind a rule reference (rule_ref: rule_key@edition, as rules_evaluate returns in rule_refs), with page, quote,
    edition, URL and file hash; or, given query, up to 10 rule references whose source text matches every word."""
    if rule_ref.strip():
        return call("policy_search", "SELECT kc_api.policy_cite(%s)", (rule_ref.strip(),))
    if not query.strip():
        return invalid("give rule_ref or query")
    return call("policy_search", "SELECT kc_api.policy_search(%s)", (query.strip(),))


@mcp.tool
def codes_lookup(text: str, date_of_service: str = "") -> dict:
    """For an order that names a drug but has no HCPCS code: the codes in the pack whose description names that drug
    (text: the order's description; date_of_service: YYYY-MM-DD). status one_match: that code may be used if its
    description fits the order; several_matches or no_match: ask staff for the code, do not choose one."""
    if not text.strip():
        return invalid("give the order's description as text")
    d = norm_date(date_of_service) if date_of_service.strip() else None
    if date_of_service.strip() and not d:
        return invalid("date_of_service must be YYYY-MM-DD")
    return call("codes_lookup", "SELECT kc_api.codes_lookup(%s, coalesce(%s::date, current_date))", (text.strip()[:400], d))


# --- The seven tools of spec section 7.2, over the same SQL functions -------------------------------------------
# The authorization agent uses the three tools above; these serve any other agent or workflow (spec 7.6).

COVERAGE_HELP = ('coverage: {"program": "medicare_ffs" or "medicare_advantage", "payer": payer key, "plan": plan key, '
                 '"state": two-letter state, "payer_position": 1}. Plans: ' + PLANS + ". ")


def _spec(tool: str, sql: str, args: tuple, coverage: dict | None = None, d: str | None = "", rec: str = "") -> dict:
    if coverage is not None and (err := norm_coverage(coverage)):
        return invalid(err)
    if d is not None and not norm_date(d):
        return invalid("date must be YYYY-MM-DD")
    r, err = norm_recorded(rec)
    if err:
        return invalid(err)
    return call(tool, sql, tuple(r if a is _REC else a for a in args))


_REC = object()   # placeholder for the as-recorded moment


@mcp.tool(description="Spec 7.2. Are these codes valid on this date? codes: list of SYSTEM|code. date: YYYY-MM-DD.")
def validate_codes(codes: list[str], date: str, as_recorded: str = "") -> dict:
    cs = [norm_code(c) for c in codes]
    if None in cs:
        return invalid(CODE_ERROR)
    return _spec("validate_codes", "SELECT kc_api.validate_codes(%s, %s::date, %s::timestamptz)", (cs, date, _REC), d=date, rec=as_recorded)


@mcp.tool(description="Spec 7.2. Which coverage pays first? coverages: list of coverage objects. facts: registered facts.")
def resolve_coverage_stack(coverages: list[dict[str, Any]], facts: dict[str, Any] | None = None) -> dict:
    for cov in coverages:
        if err := norm_coverage(cov):
            return invalid(err)
    return _spec("resolve_coverage_stack", "SELECT kc_api.resolve_coverage_stack(%s::jsonb, %s::jsonb)",
                 (json.dumps(coverages), json.dumps(facts or {})), d=None)


@mcp.tool(description="Spec 7.2. What does this coverage say about this code on this date? " + COVERAGE_HELP
          + "rule_kind: approval_required, coverage_criteria, documentation_requirement, decision_timeframe, appeal_window, ... "
          "code: SYSTEM|code. date: YYYY-MM-DD. facts: registered facts. as_recorded (optional): ISO date-time.")
def resolve_rules(coverage: dict[str, Any], rule_kind: str, code: str, date: str, facts: dict[str, Any] | None = None,
                  as_recorded: str = "") -> dict:
    if not norm_code(code):
        return invalid(CODE_ERROR)
    return _spec("resolve_rules", "SELECT kc_api.resolve_rules(%s::jsonb, %s, %s, %s::jsonb, %s::date, %s::timestamptz)",
                 (json.dumps(coverage), rule_kind, norm_code(code), json.dumps(facts or {}), date, _REC),
                 coverage=coverage, d=date, rec=as_recorded)


@mcp.tool(description="Spec 7.2. How fast must the insurer decide, or how long is there to appeal? " + COVERAGE_HELP
          + "rule_kind: decision_timeframe (default) or appeal_window.")
def get_obligations(coverage: dict[str, Any], code: str, date: str, facts: dict[str, Any] | None = None,
                    rule_kind: str = "decision_timeframe", as_recorded: str = "") -> dict:
    if not norm_code(code):
        return invalid(CODE_ERROR)
    return _spec("get_obligations", "SELECT kc_api.get_obligations(%s::jsonb, %s, %s::date, %s::jsonb, %s::timestamptz, %s)",
                 (json.dumps(coverage), norm_code(code), date, json.dumps(facts or {}), _REC, rule_kind),
                 coverage=coverage, d=date, rec=as_recorded)


@mcp.tool(description="Spec 7.2. How can a request reach this insurer today? payer: payer key. date: YYYY-MM-DD. "
                      "item_type (optional): drug, service, supply, lab or diagnosis.")
def get_payer_capabilities(payer: str, date: str, item_type: str = "") -> dict:
    return _spec("get_payer_capabilities", "SELECT kc_api.get_payer_capabilities(%s, %s::date, %s)",
                 (payer, date, item_type or None), d=date)


@mcp.tool(description="Spec 7.2. What does this denial code mean? code_set: CARC or RARC. code. date: YYYY-MM-DD.")
def map_reason_code(code_set: str, code: str, date: str) -> dict:
    return _spec("map_reason_code", "SELECT kc_api.map_reason_code(%s, %s, %s::date)", (code_set, code, date), d=date)


@mcp.tool(description="Spec 7.2. What must be sent, now or because the insurer asked for more? " + COVERAGE_HELP
          + "code: SYSTEM|code. date: YYYY-MM-DD. facts: registered facts. requested: codes the insurer asked for (optional).")
def get_documentation_form(coverage: dict[str, Any], code: str, date: str, facts: dict[str, Any] | None = None,
                           requested: list[str] | None = None, as_recorded: str = "") -> dict:
    if not norm_code(code):
        return invalid(CODE_ERROR)
    return _spec("get_documentation_form",
                 "SELECT kc_api.get_documentation_form(%s::jsonb, %s, %s::date, %s::jsonb, %s, %s::timestamptz)",
                 (json.dumps(coverage), norm_code(code), date, json.dumps(facts or {}), requested, _REC),
                 coverage=coverage, d=date, rec=as_recorded)


class InvalidInputAsAnswer(Middleware):
    """A malformed call (missing or unexpected argument, wrong type) gets the same answer shape as any other
    refusal, so the agent can read status and next_step instead of a framework error."""

    async def on_call_tool(self, context: MiddlewareContext, call_next):
        try:
            return await call_next(context)
        except Exception as ex:   # validation errors raised before the tool runs
            errs = getattr(ex.__cause__ or ex, "errors", None)
            if callable(errs):
                words = {"missing_argument": "missing field", "missing": "missing field",
                         "unexpected_keyword_argument": "unexpected field"}
                msg = "; ".join(f"{words.get(e['type'], 'invalid field')}: {e['loc'][-1]}" for e in errs())
            else:
                msg = str(ex).splitlines()[0][:300]
            body = invalid(msg)   # refused input is not logged
            return ToolResult(content=json.dumps(body), structured_content=body)


mcp.add_middleware(InvalidInputAsAnswer())


if __name__ == "__main__":
    if "--http" in sys.argv:
        port = int(sys.argv[sys.argv.index("--http") + 1])
        mcp.run(transport="http", host="127.0.0.1", port=port, show_banner=False)
    else:
        mcp.run(show_banner=False)
