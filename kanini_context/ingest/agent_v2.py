"""Ingestion agent v2: drafts rule files in two measured steps, each saved as drafts for review.

    python -m kanini_context.ingest.agent_v2 --step 1 all --dry-run      # planned calls and tokens, no model call
    python -m kanini_context.ingest.agent_v2 --step 1 all                # into drafts/v2-step1/
    python -m kanini_context.ingest.agent_v2 --step 2 all                # into drafts/v2-step2/

Step 1 (deterministic fixes; still one whole-file call per source, then repair and the targeted second check):
  scope list (scope.json) in the prompt; enums from the registry and the evaluator (schema.py), JSON output against
  that schema and validated; metadata computed by code with its source (metadata.py); pages chosen by a scan of the
  whole document for in-scope codes and concepts (scope.py); the CMS program screen extracted one document at a
  time and merged in code (B5); the model drafts into a prose-aligned intermediate format that compiler.py turns
  into the rule format (B6).
Step 2 (how the model works): Stage A lists every candidate rule with page, quote, kind and in scope or not, and
  builds the document's working ledger (defined terms, exceptions, cross-references, resolved by code with the
  tools); Stage B drafts each in-scope rule on its own, with that rule's text, the ledger, examples of its kind from
  other sources (examples.py), and read-only tools (tools.py, at most 8 calls per rule); a failing rule is repaired
  alone, at most twice, and a repair that breaks a check that passed before is rejected (C5).

Both steps: every prompt and tool result passes the gold-leakage guard (leak.py); drafts go to drafts/<run-id>/ with
review.status "draft" and no approver; 20 s between calls, backoff on rate limits, a response cache keyed by the
prompt, and a call budget per step across all sources (default 120). A stop on the budget or the quota saves state;
running the same command again resumes from the cache.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import re
import sys
import time
from pathlib import Path
from typing import Callable

from kanini_context.curation import checks
from kanini_context.curation.checks import HCPCS, MANIFEST
from kanini_context.curation.pdftext import RAW, normalise, page_with_footnotes, pages
from kanini_context.ingest import compiler, examples, leak, metadata, schema
from kanini_context.ingest import scope as scope_list
from kanini_context.ingest import tools as toolbox
from kanini_context.ingest.extract import (CACHE, DRAFTS, RULES, BudgetReached, Caller, QuotaStopped, _parse, _tokens,
                                           run_checks, second_check, second_check_failures)

MAX_REPAIRS = 2
MAX_RULES_PER_SOURCE = 12
DOC_BUDGET_CHARS = 110_000
SINGLE = ["mcd-lcd-l39237", "mcd-lcd-l34356", "mcd-article-a58982", "mcd-article-a56462", "uhc-ma-pa-list",
          "uhc-ma-partb-step-therapy", "ecfr-42-422-568", "cfr-42-422-572"]
CMS_PROGRAM_DOCS = ["cms-pa-program-stats", "cms-wiser-factsheet", "cms-asc-pa-demo", "cms-dmepos-ppa", "cms-irf-rcd"]
CMS_INDEX = "cms-pa-initiatives-index"
TARGETS = {**{s: [s] for s in SINGLE}, "cms-pa-programs": CMS_PROGRAM_DOCS}

RULES_TEXT = """Rules you must follow:
- Draft only what the scope list puts in scope. Everything else the document states as a rule goes to not_drafted
  with its page, its quote and the out-of-scope reason, so the approver still sees it. Do not drop anything silently.
- Choose every enum value only from the enums given (rule kinds, test ops, condition ops, facts, data elements,
  units, programs, jurisdictions). A test op the database does not know can never be met.
- Copy every quote word for word from the page it is on, and give that page number (the "=== page N ===" header).
  Do not join text from different pages in one quote; use quote_continued for the next page.
- Every number in a rule (thresholds, hours) must appear in that rule's own quote.
- Decision timeframes: put the deadline for an expedited decision under "expedited" and the deadline for a standard
  decision under "standard", each with the words that state it. A section about expedited determinations states
  expedited deadlines, even where the sentence itself does not repeat the word.
- Tests as written: op, value, unit and lookback exactly as the words say. "less than" or "<" is lt; "or less",
  "no more than", "at most" is lte; "greater than" is gt; "at least", "or more", "equal to or greater than" is gte.
  A required document or result is op "present". "within the past month" is lookback "1 month" on that test.
  Criteria joined by "or" are one group with logic "any"; criteria joined by "and" are separate groups.
  A criterion stated "at initiation of therapy" is when "initial"; otherwise "both".
- Exceptions ("unless", "except", "however", "provided that", "Note:"): list each in "exceptions" with its quote and
  how it is handled (a condition, an exemption rule, not_modelled, a reference to another paragraph, or out of scope).
- Write "required": false or an exemption only when the quoted words say so.
- Completeness: every in-scope code the scan found anywhere in the document must be a rule's subject, or in the codes
  list, or in not_drafted.codes with a reason (for example, named only in passing).
- The metadata marked "computed" is filled by code from the manifest and the document. Do not repeat it. Give a value
  under "metadata" only where it is marked "model"."""

SYSTEM1 = ("You turn one health policy document into draft rules for KANINI Context, in the intermediate format "
           "described below (it mirrors how the text is written; code compiles it).\n" + RULES_TEXT +
           "\nAnswer with one JSON object in the intermediate file format: {\"rules\": [...], \"codes\": ..., "
           "\"not_drafted\": {...}, \"metadata\": {...}, \"unresolved_refs\": [...]}.")

REPAIR1 = """The automated checks found these problems in your draft:
{failures}

Return the whole corrected draft as one JSON object in the same intermediate format. Fix each problem from the
document's own words; do not remove a correct rule to make a check pass."""

SYSTEM_P = ("You read one CMS web page or report about Original Medicare prior authorization programs and list each "
            "named prior authorization or pre-claim review program it describes, for KANINI Context's program "
            "screen. For each program: its name; a short key in capitals with hyphens; the edition date the text "
            "states for it with the exact words (valid_from as YYYY-MM-DD, basis 'stated' or 'document_date'); the "
            "places it applies to as registry jurisdiction codes ('US' when nationwide), each with its start date if "
            "the text gives one, and the exact words that name the places; the exact words that state what the "
            "program covers (list_quote). Copy every quote word for word from one page, with that page number. List "
            "only programs this document itself describes. Answer with one JSON object: {\"programs\": [...]}.")

SYSTEM_A = ("You read one health policy document and list every statement in it that could become a rule (Stage A of "
            "KANINI Context's ingestion). For each candidate: the page, the exact sentence or table row that states "
            "it (word for word), the rule kind (from the enums, or 'other'), its subject (an HCPCS code, a concept "
            "key or a value set), whether it is in the scope list (in_scope) and why not if it is not, and the "
            "section. List each statement once. Also build the document's working ledger: defined terms (what a word "
            "such as 'expedited' means here, where it is defined, with the quote), exceptions and carve-outs (quote, "
            "page, what they apply to, what they refer to), and cross-references ('paragraph (b)', '(a)(2)', a note, "
            "a related document) with the quote that makes them. If the document has a list of billing codes that "
            "includes in-scope codes, give it as code_list (page and the exact words of the list). Give metadata "
            "only for values marked 'model'. Answer with one JSON object: {\"candidates\": [...], \"ledger\": {...}, "
            "\"code_list\": ..., \"metadata\": {...}}.")

SYSTEM_B = ("You draft ONE rule for KANINI Context from one candidate statement, in the intermediate rule format "
            "(it mirrors how the text is written; code compiles it).\n" + RULES_TEXT +
            "\nYou have read-only tools: get_page, search_document, get_section (follow 'paragraph (b)', '(a)(2)', a "
            "heading), get_related_document (for example the billing article paired with an LCD, where criteria "
            "codes live), lookup_code, and run_checks (check your rule before you answer). At most 8 tool calls. "
            "Follow every reference the quote or the ledger makes before you decide how an exception is handled. "
            "When you are done, answer with one JSON object: the rule in the intermediate rule format.")

REPAIR_B = """The checks found these problems in this rule:
{failures}

Return the corrected rule as one JSON object in the intermediate rule format. Fix each problem from the document's own
words; keep everything that was right."""


def prompt_version() -> str:
    return hashlib.sha256((SYSTEM1 + REPAIR1 + SYSTEM_P + SYSTEM_A + SYSTEM_B + REPAIR_B +
                           json.dumps(schema.intermediate_file_schema())).encode("utf-8")).hexdigest()[:12]


# --- model calls with tools, through the cache ------------------------------------------------------------------

def live_chat(messages: list[dict], tools: list | None, rf: dict | None, effort: str | None) -> tuple[dict, dict]:
    """One call to the configured deployment (propel/llm.py, LiteLLM), with tools and a response format."""
    import litellm
    from propel import llm
    from propel.llm import is_rate_limit
    kw = {"model": llm.MODEL, "messages": messages, "num_retries": 0}
    if tools:
        kw["tools"] = tools
    if rf:
        kw["response_format"] = rf
    if effort:
        kw["reasoning_effort"] = effort
    r = None
    for attempt in range(4):
        try:
            r = litellm.completion(**kw)
            break
        except Exception as ex:
            if is_rate_limit(ex):
                raise
            server = re.search(r"\b50[0234]\b|InternalServerError|ServiceUnavailable|Timeout", f"{type(ex).__name__} {ex}"[:400])
            schema_refused = rf and re.search(r"response_format|json_schema", str(ex))
            if (schema_refused or (server and attempt >= 2)) and kw.get("response_format", {}).get("type") == "json_schema":
                kw["response_format"] = {"type": "json_object"}   # JSON mode instead of the schema; still validated after
                continue
            if server and attempt < 3:
                print(f"    server error ({str(ex)[:60]}): waiting {30 * (attempt + 1)} s, then trying again", flush=True)
                time.sleep(30 * (attempt + 1))
                continue
            raise
    if r is None:
        raise RuntimeError("the model call failed after retries")
    m = r.choices[0].message
    tcs = [{"id": tc.id, "name": tc.function.name, "arguments": tc.function.arguments} for tc in (m.tool_calls or [])]
    return {"content": m.content, "tool_calls": tcs}, {"in": r.usage.prompt_tokens, "out": r.usage.completion_tokens}


class Caller2(Caller):
    """Caller with tools and response formats; every outgoing prompt passes the gold-leakage guard; usage is kept per
    distinct prompt (used), so the cost of a step is the same whether it ran at once or was resumed from the cache."""

    def __init__(self, chat_fn: Callable = live_chat, *a, **kw):
        super().__init__(lambda m, e: ("", {}), *a, **kw)
        self.chat_fn = chat_fn
        self.protected: list[str] = []
        self.used: dict[str, dict] = {}

    def chat(self, messages: list[dict], tools: list | None = None, rf: dict | None = None, effort: str | None = None) -> dict:
        # the guard reads what we send (system, user and tool messages), not the model's own earlier answers
        leak.check(json.dumps([m for m in messages if m.get("role") != "assistant"], ensure_ascii=False), self.protected, "prompt")
        k = hashlib.sha256(json.dumps(["v2", self.model_name, effort, messages, tools, rf], sort_keys=True).encode()).hexdigest()
        f = self.cache / f"{k}.json"
        if f.exists():
            rec = json.loads(f.read_text(encoding="utf-8"))
            self.cached += 1
            self.used[k] = rec.get("usage", {})
            return rec["message"]
        if self.calls >= self.max_calls:
            raise BudgetReached(f"call budget of {self.max_calls} reached")
        if self._last is not None and self.pause:
            self.sleep(max(0.0, self.pause - (time.monotonic() - self._last)))
        from propel.llm import is_rate_limit
        for attempt in range(len(self.backoff) + 1):
            try:
                msg, usage = self.chat_fn(messages, tools, rf, effort)
                break
            except Exception as ex:
                if not is_rate_limit(ex):
                    raise
                if attempt == len(self.backoff):
                    raise QuotaStopped(f"rate limit or quota still refused after {attempt} retries: {str(ex)[:200]}")
                wait = self.backoff[attempt]
                print(f"    rate limit: waiting {wait:.0f} s (retry {attempt + 1} of {len(self.backoff)})", flush=True)
                self.sleep(wait)
        self._last = time.monotonic()
        self.calls += 1
        self.tokens_in += usage.get("in", 0)
        self.tokens_out += usage.get("out", 0)
        self.used[k] = usage
        self.cache.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps({"message": msg, "usage": usage, "at": dt.datetime.now().isoformat(timespec="seconds")}),
                     encoding="utf-8")
        return msg

    def __call__(self, messages: list[dict], effort: str | None = None) -> str:   # the second check's interface
        return self.chat(messages, rf={"type": "json_object"}, effort=effort).get("content") or ""

    def cost(self) -> dict:
        return {"model_calls": len(self.used), "tokens_in": sum(u.get("in", 0) for u in self.used.values()),
                "tokens_out": sum(u.get("out", 0) for u in self.used.values())}


# --- shared inputs ----------------------------------------------------------------------------------------------

def _registry_brief() -> str:
    from kanini_context.ingest.extract import registry_text
    return registry_text()


def _scope_brief(sids: list[str]) -> str:
    s = {k: v for k, v in scope_list.SCOPE.items() if k not in ("siblings",)}
    return json.dumps(s, indent=1)


def _pinned(sid: str, meta: dict) -> str:
    rows = []
    for p in meta["computed"]:
        if p.get("from") == "model":
            rows.append(f"- {p['field']}: model (not computable; draft it under metadata)")
        else:
            rows.append(f"- {p['field']}: computed = {json.dumps(p['value'])} (from {p.get('from')}"
                        + (f", page {p['page']}" if p.get("page") else "") + ")")
    return "\n".join(rows)


def _pages_text(file_name: str, chosen: list[int]) -> str:
    return "\n".join(f"=== {file_name} page {n} ===\n{page_with_footnotes(file_name, n)}" for n in chosen)


def _page_list(file_name: str) -> list[int]:
    n = len(pages(file_name))
    return list(range(1, n + 1)) if n <= 8 else scope_list.page_set(file_name, budget_chars=DOC_BUDGET_CHARS)


def _scan_brief(file_name: str) -> str:
    s = scope_list.scan(file_name)
    codes = "; ".join(f"{c} on pages {', '.join(map(str, p[:12]))}" for c, p in sorted(s["codes"].items())) or "none"
    return f"In-scope codes found by scanning every page: {codes}."


def _examples_text(kinds: list[str], sids: list[str], n: int) -> str:
    out = []
    for k in kinds:
        for ex in examples.choose(k, sids, n):
            out.append(f"Example ({k}, from a different source):\n{json.dumps(ex['example'], indent=1)}")
    return "\n\n".join(out) or "(no example of this kind from another source; follow the format)"


def _subject_of(s) -> dict:
    s = (s or "").strip()
    if (m := re.search(r"\b([A-V]\d{4})\b", s)):
        return {"code": f"HCPCS|{m.group(1)}"}
    if s in scope_list.CONCEPTS:
        return {"concept": s}
    if s.startswith("vs:"):
        return {"value_set": s}
    return {}


def _cited_pages(d: dict) -> set[int]:
    out = set()
    for e in d.get("programs", [d]):
        if e.get("codes_locator"):
            out.add(e["codes_locator"]["page"])
        for r in e.get("rules", []):
            loc = r.get("locator") or {}
            if loc.get("page"):
                out.add(loc["page"])
    return out


def fill_not_drafted(d: dict, sid: str) -> None:
    """Codes on the cited pages that are outside the scope list go to not_drafted with that reason (code, not model).
    In-scope codes that were not drafted are left for the completeness check to report."""
    f = MANIFEST[sid]["file"]
    drafted = {c["code"].split("|", 1)[1] for c in d.get("codes", [])} | \
              {v.split("|", 1)[1] for r in d.get("rules", []) for v in (r.get("subject") or {}).values() if isinstance(v, str) and "|" in v}
    found = set()
    for p in _cited_pages(d):
        if 1 <= p <= len(pages(f)):
            found |= set(HCPCS.findall(normalise(pages(f)[p - 1])))
            for r in d.get("rules", []):
                for k in ("row_statement", "code_cell"):
                    if (r.get("locator") or {}).get(k):
                        found |= set(HCPCS.findall(normalise(pages(f)[r["locator"][k]["page"] - 1])))
    other = sorted(c for c in found - drafted if c not in scope_list.CODES)
    nd = d.setdefault("not_drafted", {})
    nd["codes"] = sorted(set(nd.get("codes", [])) | set(other))
    if nd["codes"] and not nd.get("reason"):
        nd["reason"] = "On the cited pages but outside the scope list (ingest/scope.json): other drugs and services."
    if not nd.get("codes") and not nd.get("rules"):
        d.pop("not_drafted", None)


def extra_rules(d: dict) -> list[dict]:
    """B7: every drafted rule outside the scope list, for the review block (the checks warn on each)."""
    return [{"rule_key": r["rule_key"], "reason": scope_list.reason_text(w)} for e in d.get("programs", [d])
            for r in e.get("rules", []) if (w := scope_list.rule_out_of_scope(r))]


def _as_draft(d: dict, review: dict) -> dict:
    d["extracted_by"] = "ingestion_agent"
    d["review"] = {"status": "draft", **{k: v for k, v in review.items() if k not in ("reviewed_by", "approvals")}}
    return d


# --- step 1: one whole-file call per source ---------------------------------------------------------------------

def build_prompt1(sid: str, meta: dict) -> tuple[list[dict], list[int]]:
    f = MANIFEST[sid]["file"]
    chosen = _page_list(f)
    kinds = [k for k in scope_list.SCOPE["rule_kinds"] if k != "pa_program"]
    user = (f"Document: {sid} ({MANIFEST[sid]['title']}; publisher {MANIFEST[sid]['publisher']}).\n\n"
            f"## Scope list\n{_scope_brief([sid])}\n\n## Enums\n{json.dumps(schema.enums())}\n\n"
            f"## Registry\n{_registry_brief()}\n\n## Metadata (pinned)\n{_pinned(sid, meta)}\n\n"
            f"## Intermediate format (JSON Schema)\n{json.dumps(schema.intermediate_file_schema())}\n\n"
            f"## Examples of single rules\n{_examples_text(kinds, [sid], 1)}\n\n"
            f"## Scan\n{_scan_brief(f)}\n\n## Pages ({len(chosen)} of {len(pages(f))})\n{_pages_text(f, chosen)}")
    return [{"role": "system", "content": SYSTEM1}, {"role": "user", "content": user}], chosen


def compile_draft(sid: str, meta: dict, ir: dict | None) -> tuple[dict, list[str], list[dict]]:
    try:
        d, notes, flags = compiler.compile_file(sid, meta, ir or {"rules": [], "not_drafted": {}})
    except Exception as ex:   # an intermediate draft the compiler cannot read: an empty draft, and the reason
        d, notes, flags = compiler.compile_file(sid, meta, {"rules": [], "not_drafted": {}})
        notes = [f"the compiler could not read the draft ({type(ex).__name__}: {ex})"]
    fill_not_drafted(d, sid)
    return d, notes, flags


def step1_source(sid: str, call: Caller2, out_dir: Path) -> dict:
    call.protected = [sid]
    meta = metadata.compute(sid)
    messages, chosen = build_prompt1(sid, meta)
    st = {"rounds": 0, "history": [], "draft": None, "fails": [], "second": [], "stopped": None, "notes": [], "flags": [],
          "ir": None}
    try:
        for rnd in range(MAX_REPAIRS + 1):
            text = call.chat(messages, rf=schema.response_format("file")).get("content") or ""
            ir = _parse(text)
            errs = schema.validate(ir, "file") if ir is not None else ["the answer was not a JSON object"]
            d, notes, flags = compile_draft(sid, meta, ir)
            _as_draft(d, {})
            fails = errs + [f for f in run_checks(d, sid) if not f.startswith("not yet approved")]
            sc = second_check(call, d) if d.get("rules") else []
            fails += second_check_failures(sc)
            st.update(draft=d, fails=fails, second=sc, notes=notes, flags=flags, ir=ir)
            st["history"].append({"round": rnd, "failures": fails})
            if not fails or rnd == MAX_REPAIRS:
                break
            st["rounds"] = rnd + 1
            messages = messages + [{"role": "assistant", "content": text},
                                   {"role": "user", "content": REPAIR1.format(failures="\n".join(f"- {f}" for f in fails))}]
    except (BudgetReached, QuotaStopped, leak.LeakError) as ex:
        st["stopped"] = str(ex)
    d = st["draft"] or compile_draft(sid, meta, None)[0]
    review = {"step": 1, "model": call.model_name, "prompt_version": prompt_version(), "pages_read": {sid: chosen},
              "scan": scope_list.scan(MANIFEST[sid]["file"]), "computed": meta["computed"], "model_drafted": st["flags"],
              "extra_rules": extra_rules(d), "repair_rounds": st["rounds"],
              "checks_pass": not st["fails"] and not st["stopped"], "check_failures": st["fails"],
              "check_history": st["history"], "second_check": st["second"], "compiler_notes": st["notes"],
              "unresolved_refs": (st["ir"] or {}).get("unresolved_refs", []) if isinstance(st["ir"], dict) else [],
              "stopped": st["stopped"], "drafted_at": dt.datetime.now().isoformat(timespec="seconds")}
    return _save(_as_draft(d, review), sid, out_dir)


# --- the CMS program screen, one document at a time (B5) ----------------------------------------------------------

def _program_entry(sid: str, p: dict, meta: dict) -> dict:
    key = p.get("short_key") or re.sub(r"[^A-Z0-9]+", "-", p["name"].upper())[:24].strip("-")
    key = key if key.startswith("CMS-") else f"CMS-{key}"
    ed = p["edition"]
    doc_ed = meta.get("edition") or {}
    edition = {"label": ed.get("label") or p["name"], "valid_from_basis": ed.get("valid_from_basis", "stated"),
               "valid_from": ed.get("valid_from"), "locator": {"page": ed["page"]}, "quote": ed["quote"]}
    if ed.get("valid_to"):
        edition["valid_to"] = ed["valid_to"]
    if doc_ed.get("valid_from_basis") == "document_date" and doc_ed.get("quote") and MANIFEST[sid]["source_class"] == "federal" \
            and re.search(r"Fiscal Year|Program Stats|Statistics", MANIFEST[sid]["title"]):
        # a statistics report: each program as reported on the report's own date
        edition.update(valid_from=doc_ed["valid_from"], valid_from_basis="document_date",
                       label=f"As reported in {MANIFEST[sid]['title']} ({doc_ed['quote'][-20:].strip()})")
    places = p.get("places") or [{"jurisdiction": "US"}]
    bindings = [{"program": "medicare_ffs", "jurisdiction": x["jurisdiction"], "item_scope": "all",
                 **({"valid_from": x["valid_from"]} if x.get("valid_from") else {})} for x in places]
    e = {"source_id": sid, "authority": {"key": key, "kind": "pa_program", "issuer": "cms", "layer": "T1", "closed_list": True,
                                         "citation": p.get("citation") or p["name"], "title": p["name"]},
         "edition": edition, "bindings": bindings,
         "list_quote": {"locator": {"page": p["list_quote"]["page"]}, "quote": p["list_quote"]["quote"]}}
    if p.get("list_note"):
        e["list_note"] = p["list_note"]
    if p.get("places_quote"):
        e["bindings_locator"] = {"page": p["places_quote"]["page"], "quote": p["places_quote"]["quote"]}
    code_list = next((r["source_id"] for r in MANIFEST[sid].get("related") or [] if (r.get("source_id") or "").endswith("-codes")), None)
    if code_list:
        e["codes_source_id"] = code_list
    return e


def screen_file(entries: list[dict]) -> dict:
    screens = []
    for key, c in scope_list.CONCEPTS.items():
        codes = [x.split("|", 1)[1] for x in c["codes"]]
        lists = sorted({e["codes_source_id"] for e in entries if e.get("codes_source_id")})
        on = [(code, cl) for cl in lists for code in codes
              if any(re.search(rf"(?<![A-Z0-9]){code}(?![0-9])", normalise(t)) for t in pages(MANIFEST[cl]["file"]))]
        finding = (f"Draft finding for the approver: none of the codes of {c['label']} ({', '.join(codes)}) is on the saved "
                   f"code lists ({', '.join(lists) or 'none'}); the programs without a code list are screened by their "
                   f"list quote." if not on else f"Draft finding: {', '.join(f'{a} on {b}' for a, b in on)}; not screened out.")
        screens.append({"concept": key, "finding": finding, "rule_key_prefix": f"kc:rule/{key}/no-pa"})
    return {"description": "Original Medicare prior authorization programs, each a closed list, drafted one CMS document "
                           "at a time and merged in code; each in-scope concept is screened against the saved code lists.",
            "programs": entries, "screens": screens}


def _program_prompt(sid: str, meta: dict) -> list[dict]:
    f = MANIFEST[sid]["file"]
    user = (f"Document: {sid} ({MANIFEST[sid]['title']}).\nJurisdiction codes: {', '.join(schema.JURISDICTIONS)} "
            f"(states by their two-letter code; 'US' for nationwide).\nComputed edition of the document itself: "
            f"{json.dumps(meta.get('edition'))}\n\n## Format (JSON Schema)\n{json.dumps(schema.program_entry_schema())}\n\n"
            f"## Pages ({len(pages(f))})\n{_pages_text(f, list(range(1, len(pages(f)) + 1)))}")
    return [{"role": "system", "content": SYSTEM_P}, {"role": "user", "content": user}]


def _program_doc(sid: str, call: Caller2) -> tuple[list[dict], dict]:
    meta = metadata.compute(sid)
    messages = _program_prompt(sid, meta)
    st = {"entries": [], "fails": [], "history": [], "rounds": 0}
    for rnd in range(MAX_REPAIRS + 1):
        text = call.chat(messages, rf=schema.response_format("programs")).get("content") or ""
        out = _parse(text)
        errs = schema.validate(out, "programs") if out is not None else ["the answer was not a JSON object"]
        entries = []
        for p in (out or {}).get("programs", []) if not errs else []:
            try:
                entries.append(_program_entry(sid, p, meta))
            except Exception as ex:
                errs.append(f"a program could not be read ({type(ex).__name__}: {ex})")
        fails = errs + ([f for f in run_checks(_as_draft(screen_file(entries), {}), "cms-pa-programs")
                         if not f.startswith("not yet approved")] if entries else ["no program found"])
        st.update(entries=entries, fails=fails)
        st["history"].append({"round": rnd, "failures": fails})
        if not fails or rnd == MAX_REPAIRS:
            break
        st["rounds"] = rnd + 1
        messages = messages + [{"role": "assistant", "content": text},
                               {"role": "user", "content": REPAIR1.format(failures="\n".join(f"- {f}" for f in fails))}]
    return st["entries"], {"source_id": sid, "repair_rounds": st["rounds"], "check_failures": st["fails"],
                           "check_history": st["history"], "computed": meta["computed"]}


def cms_programs(call: Caller2, out_dir: Path, step: int) -> dict:
    call.protected = CMS_PROGRAM_DOCS
    entries, per_doc, stopped = [], [], None
    try:
        for sid in CMS_PROGRAM_DOCS:
            call.protected = [sid]
            e, info = _program_doc(sid, call)
            entries += e
            per_doc.append(info)
    except (BudgetReached, QuotaStopped, leak.LeakError) as ex:
        stopped = str(ex)
    d = screen_file(entries)
    index = normalise(" ".join(pages(MANIFEST[CMS_INDEX]["file"]))).lower()
    not_in_index = [e["authority"]["title"] for e in entries
                    if not any(w in index for w in re.findall(r"[a-z]{5,}", e["authority"]["title"].lower())[:3])]
    _as_draft(d, {})
    fails = [f for f in run_checks(d, "cms-pa-programs") if not f.startswith("not yet approved")]
    review = {"step": step, "model": call.model_name, "prompt_version": prompt_version(),
              "documents": CMS_PROGRAM_DOCS + [e for e in ("cms-asc-pa-demo-codes", "cms-dmepos-ppa-codes")] + [CMS_INDEX],
              "per_document": per_doc, "index_check": {"source_id": CMS_INDEX, "entries_not_named_in_index": not_in_index},
              "checks_pass": not fails and not stopped, "check_failures": fails, "stopped": stopped,
              "drafted_at": dt.datetime.now().isoformat(timespec="seconds")}
    return _save(_as_draft(d, review), "cms-pa-programs", out_dir)


# --- step 2: list the rules first, then draft each on its own ------------------------------------------------------

def build_prompt_a(sid: str, meta: dict) -> tuple[list[dict], list[int]]:
    f = MANIFEST[sid]["file"]
    chosen = _page_list(f)
    user = (f"Document: {sid} ({MANIFEST[sid]['title']}; publisher {MANIFEST[sid]['publisher']}).\n\n"
            f"## Scope list\n{_scope_brief([sid])}\n\n## Rule kinds\n{', '.join(schema.RULE_KINDS)}\n\n"
            f"## Metadata (pinned)\n{_pinned(sid, meta)}\n\n## Format (JSON Schema)\n{json.dumps(schema.candidate_list_schema())}\n\n"
            f"## Scan\n{_scan_brief(f)}\n\n## Pages ({len(chosen)} of {len(pages(f))})\n{_pages_text(f, chosen)}")
    return [{"role": "system", "content": SYSTEM_A}, {"role": "user", "content": user}], chosen


def dedupe(cands: list[dict]) -> list[dict]:
    out = []
    for c in sorted(cands, key=lambda c: -len(c.get("quote", ""))):
        q = normalise(c.get("quote", "")).lower()
        if any(o["page"] == c["page"] and q and q in normalise(o["quote"]).lower() and o.get("kind") == c.get("kind") for o in out):
            continue
        out.append(c)
    return sorted(out, key=lambda c: (c["page"], c.get("quote", "")))


def classify(c: dict) -> tuple[bool, str | None]:
    """In scope or not: the model's answer, checked against the scope list in code."""
    kind = c.get("kind")
    subj = _subject_of(c.get("subject"))
    if kind not in scope_list.KINDS:
        return False, "a rule kind outside the scope list" if kind != "other" else "not a rule of a kind in the scope list"
    why = scope_list.out_of_scope_reason(c.get("quote", ""), kind, subj)
    forced = kind in ("approval_required", "documentation_requirement") and subj.get("code", "").split("|")[-1] in scope_list.CODES
    if why:
        return False, scope_list.reason_text(why)
    # the scope list: documentation and step therapy are in scope for an in-scope CODE; coverage criteria need an
    # in-scope concept or code as their subject (one rule per indication: see merge_coverage)
    if kind == "documentation_requirement" and not forced:
        return False, "documentation not tied to an in-scope code (the scope list drafts documentation for in-scope codes)"
    if kind == "coverage_criteria" and not (subj.get("concept") in scope_list.CONCEPTS
                                            or subj.get("code", "").split("|")[-1] in scope_list.CODES):
        return False, "coverage statement with no in-scope subject"
    if forced:
        return True, None
    return bool(c.get("in_scope")), (None if c.get("in_scope") else (c.get("reason") or "the model judged it out of scope"))


THRESHOLD = re.compile(r"(?:<|>|≤|≥|less than|greater than|at least|or more|or less|equal to or)\s*\d"
                       r"|\d+(?:\.\d+)?\s*(?:g/dL|%|mL/min|mg/dL|ng/mL)", re.I)


def merge_coverage(todo: list[dict]) -> tuple[list[dict], list[dict]]:
    """One coverage rule per indication (the scope list): the in-scope coverage statements about one concept become one
    candidate, led by the statement with the most numbers (the criteria), with the others as related statements for
    the drafting call. Returns (candidates to draft, statements merged into another)."""
    out, merged, by = [], [], {}
    for c in todo:
        if c.get("kind") != "coverage_criteria":
            out.append(c)
            continue
        by.setdefault(json.dumps(_subject_of(c.get("subject")), sort_keys=True), []).append(c)
    for group in by.values():
        lead = max(group, key=lambda c: (len(THRESHOLD.findall(c["quote"])), -c["page"]))
        rest = [c for c in group if c is not lead]
        if rest:
            lead = {**lead, "related_statements": [{"page": c["page"], "quote": c["quote"]} for c in rest]}
        out.append(lead)
        for c in rest:
            merged.append({**c, "drafted": False, "out_of_scope_reason": "merged into the one coverage rule for this indication"})
    return sorted(out, key=lambda c: (c["page"], c.get("quote", ""))), merged


def resolve_ledger(ledger: dict, tl: toolbox.Tools) -> dict:
    """Cross-references in the ledger, resolved by code with the read-only tools (no model call)."""
    for x in ledger.get("cross_references", []) or []:
        # the reference itself: under whichever name the model used, else read from the quote
        ref = x.get("ref") or x.get("reference") or x.get("target") or x.get("quote") or ""
        own = re.search(r"\bCFR (\d+\.\d+)", MANIFEST[tl.sid]["title"])
        other = re.search(r"§\s?(\d+\.\d+)", ref)
        if other and (not own or other.group(1) != own.group(1)):   # another CFR section: not saved, never fetched
            tl.unresolved.append({"ref": ref, "reason": f"section {other.group(1)} is not a saved document in the manifest"})
            x["resolution"] = {"unresolved": f"§ {other.group(1)} is not saved; not fetched"}
            continue
        if re.search(r"\(([a-z]|\d{1,2}|[ivx]+)\)", ref):
            r = tl.get_section(re.sub(r"^.*?(?=\()", "", ref))
            x["resolution"] = {"page": r.get("page"), "text": (r.get("text") or "")[:300]} if not r.get("error") else {"unresolved": r["error"]}
        elif re.search(r"\b[AL]\d{5}\b|article|billing", ref, re.I):
            m = re.search(r"\b[AL]\d{5}\b", ref)
            rid = m.group(0) if m else next((r["id"] for r in MANIFEST[tl.sid].get("related") or [] if r.get("source_id")), "")
            r = tl.get_related_document(rid, x.get("quote") or ref)
            x["resolution"] = {"document": r.get("document"), "pages": [p["page"] for p in r.get("pages", [])]} \
                if not r.get("error") else {"unresolved": r["error"]}
        else:
            x["resolution"] = {"note": "not a paragraph or document reference; left for the drafting call"}
    return ledger


def build_prompt_b(sid: str, cand: dict, ledger: dict, entry: dict) -> list[dict]:
    f = MANIFEST[sid]["file"]
    n = len(pages(f))
    pgs = [cand["page"]] + ([cand["page"] + 1] if cand["page"] < n else [])
    scope_note = compiler.rule_scope(entry)
    user = (f"Document: {sid} ({MANIFEST[sid]['title']}).\nCandidate: {json.dumps(cand)}\n"
            f"Rule scope (computed): {json.dumps(scope_note)}\n\n## Ledger\n{json.dumps(ledger)}\n\n"
            f"## Enums\n{json.dumps(schema.enums())}\n\n## Data elements and facts\n{_registry_brief().split('Programs:', 1)[0]}\n\n"
            f"## Intermediate rule format (JSON Schema)\n{json.dumps(schema.intermediate_rule_schema())}\n\n"
            f"## Examples of this kind\n{_examples_text([cand['kind']], [sid], 2)}\n\n"
            f"## The candidate's page(s)\n{_pages_text(f, pgs)}")
    return [{"role": "system", "content": SYSTEM_B}, {"role": "user", "content": user}]


def _tool_loop(call: Caller2, messages: list[dict], tl: toolbox.Tools, budget: dict) -> tuple[dict | None, str, list[dict]]:
    """Model turns until it answers without a tool call; at most budget['left'] tool calls for the rule."""
    while True:
        use_tools = budget["left"] > 0
        msg = call.chat(messages, tools=toolbox.SPECS if use_tools else None,
                        rf=None if use_tools else schema.response_format("rule"))
        if msg.get("tool_calls") and use_tools:
            messages = messages + [{"role": "assistant", "content": msg.get("content"),
                                    "tool_calls": [{"id": t["id"], "type": "function",
                                                    "function": {"name": t["name"], "arguments": t["arguments"]}}
                                                   for t in msg["tool_calls"]]}]
            for t in msg["tool_calls"]:
                if budget["left"] <= 0:
                    res = json.dumps({"error": "tool budget for this rule reached; answer now with the rule"})
                else:
                    budget["left"] -= 1
                    try:
                        args = json.loads(t["arguments"] or "{}")
                    except json.JSONDecodeError:
                        args = {}
                    res = tl.call(t["name"], args)
                messages = messages + [{"role": "tool", "tool_call_id": t["id"], "content": res}]
            continue
        text = msg.get("content") or ""
        return _parse(text), text, messages


def _categories(fails: list[str]) -> set[str]:
    out = set()
    for f in fails:
        m = re.search(r"\b(logic|second check|schema|scope)\b", f)
        if f.startswith("schema:"):
            out.add("format")
        elif "quote not at page" in f:
            out.add("quote")
        elif re.search(r"is not in the quote", f):
            out.add("numbers")
        elif "negation" in f:
            out.add("negation")
        elif m:
            out.add(m.group(1))
        else:
            out.add("other")
    return out


def draft_rule(sid: str, cand: dict, ledger: dict, entry: dict, call: Caller2, n: int) -> dict:
    """Stage B for one candidate: draft, check, repair alone with the guard (C5). Returns the rule's record."""
    tl = toolbox.Tools(sid, entry, call.protected)
    budget = {"left": toolbox.MAX_TOOL_CALLS}
    messages = build_prompt_b(sid, cand, ledger, entry)
    rec = {"candidate": cand, "rounds": [], "rule": None, "failures": [], "second_check": None}

    def evaluate(ir):
        errs = schema.validate(ir, "rule") if ir is not None else ["the answer was not a JSON object"]
        if ir is None or (errs and not isinstance(ir, dict)):
            return None, errs, []
        try:
            r, notes = compiler.compile_rule(ir, entry, sid, n)
        except Exception as ex:
            return None, errs + [f"the rule could not be compiled ({type(ex).__name__}: {ex})"], []
        fails = errs + toolbox.rule_failures(entry, r)
        sc = second_check(call, {**entry, "rules": [r]})
        return r, fails + second_check_failures(sc), sc

    ir, text, messages = _tool_loop(call, messages, tl, budget)
    rule, fails, sc = evaluate(ir)
    rec["rounds"].append({"round": 0, "failures": fails})
    for rnd in range(1, MAX_REPAIRS + 1):
        if not fails:
            break
        msgs = messages + [{"role": "assistant", "content": text},
                           {"role": "user", "content": REPAIR_B.format(failures="\n".join(f"- {f}" for f in fails))}]
        ir2, text2, msgs2 = _tool_loop(call, msgs, tl, budget)
        rule2, fails2, sc2 = evaluate(ir2)
        broke = _categories(fails2) - _categories(fails)
        if rule2 is None or broke:
            rec["rounds"].append({"round": rnd, "rejected": True, "failures": fails2,
                                  "reason": "the repair broke a check that passed before: " + ", ".join(sorted(broke))
                                  if broke else "the repair could not be compiled"})
            break   # keep the earlier version with its failures
        rec["rounds"].append({"round": rnd, "failures": fails2})
        rule, fails, sc, ir, text, messages = rule2, fails2, sc2, ir2, text2, msgs2
    rec.update(rule=rule, failures=fails, second_check=sc, intermediate=ir, tool_calls=tl.calls, unresolved_refs=tl.unresolved)
    return rec


def step2_source(sid: str, call: Caller2, out_dir: Path) -> dict:
    call.protected = [sid]
    meta = metadata.compute(sid)
    st = {"stopped": None, "records": [], "cands": [], "not_drafted": [], "ledger": {}, "code_list": None, "flags": []}
    entry, flags = compiler.entry_from_metadata(sid, meta)
    messages, chosen = build_prompt_a(sid, meta)
    try:
        out, errs = None, []
        for attempt in range(2):
            text = call.chat(messages, rf=schema.response_format("candidates")).get("content") or ""
            out = _parse(text)
            errs = schema.validate(out, "candidates") if out is not None else ["the answer was not a JSON object"]
            if not errs:
                break
            messages = messages + [{"role": "assistant", "content": text},
                                   {"role": "user", "content": "Fix these problems and answer again:\n" + "\n".join(errs)}]
        out = out if isinstance(out, dict) else {}
        entry, flags = compiler.entry_from_metadata(sid, meta, out.get("metadata"))
        st["flags"] = flags
        cands = dedupe([c for c in out.get("candidates", []) if isinstance(c, dict) and c.get("quote") and c.get("page")])
        tl = toolbox.Tools(sid, entry, call.protected)
        st["ledger"] = resolve_ledger(out.get("ledger") or {}, tl)
        st["ledger_tool_calls"], st["ledger_unresolved"] = tl.calls, tl.unresolved
        st["code_list"] = out.get("code_list")
        todo = []
        for c in cands:
            ok, why = classify(c)
            c["drafted"], c["out_of_scope_reason"] = ok, why
            (todo if ok else st["not_drafted"]).append(c)
        todo, merged = merge_coverage(todo)
        for m in merged:
            next(c for c in cands if c["quote"] == m["quote"] and c["page"] == m["page"]).update(
                drafted=False, out_of_scope_reason=m["out_of_scope_reason"])
        st["cands"] = cands
        seen: dict = {}
        for c in todo[:MAX_RULES_PER_SOURCE]:
            slug = compiler.subject_slug(_subject_of(c.get("subject")) or {"value_set": "rule"})
            k = seen.get(slug, 0)
            seen[slug] = k + 1
            st["records"].append(draft_rule(sid, c, st["ledger"], entry, call, k))
        for c in todo[MAX_RULES_PER_SOURCE:]:
            st["not_drafted"].append({**c, "out_of_scope_reason": f"over the limit of {MAX_RULES_PER_SOURCE} rules per source"})
    except (BudgetReached, QuotaStopped, leak.LeakError) as ex:
        st["stopped"] = str(ex)
    # assemble
    d = dict(entry)
    rules, keys = [], set()
    for rec in st["records"]:
        r = rec.get("rule")
        if r:
            while r["rule_key"] in keys:
                r["rule_key"] += "-b"
            keys.add(r["rule_key"])
            rules.append(r)
    cl = st["code_list"]
    if cl and cl.get("quote"):
        q = normalise(cl["quote"])
        codes = [c for c in dict.fromkeys(re.findall(r"(?<![A-Z0-9])([A-V]\d{4})(?![0-9])", q)) if c in scope_list.CODES]
        if codes:
            def display(c):
                m = re.search(rf"{c}\s+(.+?)(?=\s+[A-V]\d{{4}}\b|$)", q)
                return (m.group(1)[:120] if m else "").strip()
            d["codes"] = [{"code": f"HCPCS|{c}", "display": display(c), "item_type": "drug"} for c in codes]
            d["codes_valid_from"] = (d.get("edition") or {}).get("valid_from")
            d["codes_locator"] = {"page": cl["page"], **{k: cl[k] for k in ("section", "item") if cl.get(k)}}
            d["codes_quote"] = cl["quote"]
    d["rules"] = rules
    if st["not_drafted"]:
        d["not_drafted"] = {"reason": "Statements outside the scope list (ingest/scope.json); each with its reason.",
                            "codes": [], "rules": [{"page": c["page"], "quote": c["quote"][:300], "reason": c["out_of_scope_reason"]}
                                                   for c in st["not_drafted"]]}
    fill_not_drafted(d, sid)
    _as_draft(d, {})
    fails = [f for f in run_checks(d, sid) if not f.startswith("not yet approved")]
    review = {"step": 2, "model": call.model_name, "prompt_version": prompt_version(), "pages_read": {sid: chosen},
              "scan": scope_list.scan(MANIFEST[sid]["file"]), "computed": meta["computed"], "model_drafted": st["flags"],
              "candidates": st["cands"], "ledger": st["ledger"], "ledger_tool_calls": st.get("ledger_tool_calls", []),
              "rules": [{k: v for k, v in rec.items() if k != "rule"} | {"rule_key": (rec.get("rule") or {}).get("rule_key")}
                        for rec in st["records"]],
              "unresolved_refs": st.get("ledger_unresolved", []) + [u for rec in st["records"] for u in rec.get("unresolved_refs", [])],
              "extra_rules": extra_rules(d), "checks_pass": not fails and not st["stopped"], "check_failures": fails,
              "stopped": st["stopped"], "drafted_at": dt.datetime.now().isoformat(timespec="seconds")}
    return _save(_as_draft(d, review), sid, out_dir)


# --- saving, state, command line ----------------------------------------------------------------------------------

def _save(d: dict, name: str, out_dir: Path) -> dict:
    out_dir = Path(out_dir)
    if out_dir.resolve() == RULES.resolve() or RULES.resolve() in out_dir.resolve().parents:
        raise SystemExit("drafts are never written to kanini_context/rules/")
    out_dir.mkdir(parents=True, exist_ok=True)
    d["review"]["status"] = "draft"
    for k in ("reviewed_by", "approvals", "reviewed_at", "reviewed_sha"):
        d["review"].pop(k, None)
    (out_dir / f"{name}.json").write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf-8")
    return {"target": name, "file": str(out_dir / f"{name}.json"), "checks_pass": d["review"]["checks_pass"],
            "failures": len(d["review"].get("check_failures", [])), "stopped": d["review"].get("stopped")}


def run_step(step: int, targets: list[str], call: Caller2, out_dir: Path) -> list[dict]:
    out = []
    for t in targets:
        print(f"step {step}: {t} ...", flush=True)
        before = call.calls
        if t == "cms-pa-programs":
            r = cms_programs(call, out_dir, step)
        else:
            r = (step1_source if step == 1 else step2_source)(t, call, out_dir)
        print(f"  {'checks pass' if r['checks_pass'] else str(r['failures']) + ' check failure(s)'}; "
              f"{call.calls - before} new model calls" + (f"; STOPPED: {r['stopped']}" if r["stopped"] else ""), flush=True)
        out.append(r)
        if r["stopped"]:
            break
    return out


def plan(step: int, t: str) -> dict:
    """Planned calls and a token estimate for one target, without calling the model."""
    if t == "cms-pa-programs":
        toks = [_tokens(_program_prompt(s, metadata.compute(s))) for s in CMS_PROGRAM_DOCS]
        return {"target": t, "documents": len(CMS_PROGRAM_DOCS), "prompt_tokens": sum(toks),
                "calls_min": len(toks), "calls_max": len(toks) * (1 + MAX_REPAIRS),
                "tokens_min": sum(toks) + 1500 * len(toks), "tokens_max": sum(toks) * 4 + 1500 * len(toks) * 3}
    meta = metadata.compute(t)
    s = scope_list.scan(MANIFEST[t]["file"])
    n = max(1, len(s["codes"]) or 1)   # expected in-scope rules: one per in-scope code found, or one
    if step == 1:
        msgs, chosen = build_prompt1(t, meta)
        tin = _tokens(msgs)
        return {"target": t, "pages": chosen, "prompt_tokens": tin, "expected_rules": n,
                "calls_min": 1 + n, "calls_max": (1 + n) * (1 + MAX_REPAIRS),
                "tokens_min": tin + 4000 + n * 1500, "tokens_max": (tin + 4000) * (1 + MAX_REPAIRS) * 2 + n * 4500}
    msgs, chosen = build_prompt_a(t, meta)
    tin = _tokens(msgs)
    rule_prompt = 9000
    return {"target": t, "pages": chosen, "prompt_tokens": tin, "expected_rules": n,
            "calls_min": 1 + 2 * n, "calls_max": 2 + n * (1 + toolbox.MAX_TOOL_CALLS + 1 + MAX_REPAIRS * 2),
            "tokens_min": tin + 3000 + n * (rule_prompt + 3000), "tokens_max": tin * 2 + 6000 + n * (rule_prompt * 8 + 12000)}


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("source", nargs="+", help="target name(s) or 'all' (the 9 sources)")
    ap.add_argument("--step", type=int, choices=(1, 2), required=True)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--max-calls", type=int, default=120, help="new model calls per step, across all sources and resumes")
    ap.add_argument("--pause", type=float, default=20, help="seconds between model calls")
    ap.add_argument("--run-id", help="drafts/<run-id>/ (default v2-step1 or v2-step2)")
    args = ap.parse_args(argv)
    targets = list(TARGETS) if args.source == ["all"] else args.source
    for t in targets:
        if t not in TARGETS:
            raise SystemExit(f"unknown target {t}: one of {', '.join(TARGETS)}")
    run_id = args.run_id or f"v2-step{args.step}"
    out_dir = DRAFTS / run_id
    if args.dry_run:
        tot = {"calls_min": 0, "calls_max": 0, "tokens_min": 0, "tokens_max": 0}
        for t in targets:
            p = plan(args.step, t)
            for k in tot:
                tot[k] += p[k]
            print(f"{t}: prompt about {p['prompt_tokens']:,} tokens; calls {p['calls_min']} to {p['calls_max']}; "
                  f"tokens about {p['tokens_min']:,} to {p['tokens_max']:,}"
                  + (f"; pages {p['pages']}" if p.get("pages") else f"; {p.get('documents')} documents, one call each"))
        print(f"\nStep {args.step}, {len(targets)} source(s): {tot['calls_min']} to {tot['calls_max']} calls planned, about "
              f"{tot['tokens_min']:,} to {tot['tokens_max']:,} tokens; budget {args.max_calls} new calls for the step "
              f"(it stops cleanly there); {args.pause:g} s between calls. Dry run: no calls made.")
        return 0
    from propel import llm
    out_dir.mkdir(parents=True, exist_ok=True)
    state_f = out_dir / "_state.json"
    state = json.loads(state_f.read_text(encoding="utf-8")) if state_f.exists() else {"new_calls": 0, "runs": []}
    left = max(0, args.max_calls - state["new_calls"])
    call = Caller2(live_chat, llm.MODEL, pause=args.pause, max_calls=left)
    t0 = time.time()
    results = run_step(args.step, targets, call, out_dir)
    state["new_calls"] += call.calls
    state["runs"].append({"at": dt.datetime.now().isoformat(timespec="seconds"), "new_calls": call.calls,
                          "cached_calls": call.cached, "seconds": round(time.time() - t0)})
    state.update(step=args.step, prompt_version=prompt_version(), cost=call.cost(), results=results,
                 stopped=next((r["stopped"] for r in results if r["stopped"]), None))
    state_f.write_text(json.dumps(state, indent=2), encoding="utf-8")
    print(f"\n{call.calls} new model calls this time ({state['new_calls']} in this step so far), {call.cached} from the cache. "
          f"Step cost (distinct calls): {call.cost()}")
    if state["stopped"]:
        print("Stopped (" + state["stopped"] + "). Progress and every answer are saved. To resume, run the same command "
              "again later" + (" with a larger --max-calls" if "budget" in state["stopped"] else "") + ".")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
