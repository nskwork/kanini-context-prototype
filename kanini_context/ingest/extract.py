"""Ingestion agent: drafts a rule file from a saved source document, checks it, and saves it as a draft for review.

    python -m kanini_context.ingest.extract SOURCE [--runs N] [--example SOURCE] [--dry-run] [--max-calls 40] [--pause 20]

SOURCE is an approved file's name without .json (e.g. mcd-lcd-l39237, cms-pa-programs) or a manifest source_id.

Steps, per run:
  1. inputs   the manifest entry; the relevant pages only (with page numbers and table footnotes attached); the
              document's header facts pinned; the registry (rule kinds and payload schemas, facts, data elements,
              programs, plans, places); and one approved file from a DIFFERENT source as a format example
  2. draft    the whole rule file as JSON (JSON output mode)
  3. checks   all six automated checks (checks.py); failures go back for a corrected file, at most 2 repair rounds
  4. second   one small call per rule: the quote, the two sentences after it and the drafted rule; and/or,
     check    comparators, a left-out exception. A "no" counts as a check failure for the repair loop
  5. save     kanini_context/ingest/drafts/<run-id>/<SOURCE>.json, review.status "draft", no approver. Never rules/.
Pacing: a pause between model calls (default 20 s), exponential backoff on rate limits (Retry-After honoured), a
budget of calls per run (default 40; stops cleanly and saves progress), and every response cached on disk by the
hash of its prompt, so a rerun or a resumed run never repeats a call. --dry-run prints the plan and makes no calls.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import re
import sys
import tempfile
import time
from pathlib import Path
from typing import Callable

from kanini_context.curation import checks
from kanini_context.curation.checks import KINDS, MANIFEST, REGISTRY, check_file
from kanini_context.curation.pdftext import RAW, normalise, page_with_footnotes, pages

ROOT = Path(__file__).resolve().parents[2]
RULES = ROOT / "kanini_context" / "rules"
HERE = Path(__file__).resolve().parent
DRAFTS = HERE / "drafts"
CACHE = HERE / "cache"
MAX_REPAIRS = 2
DOC_TOKEN_BUDGET = 30000   # document pages per prompt, about (4 characters a token)

# A format example from a different source of the same kind, where there is one.
EXAMPLE = {"mcd-lcd-l39237": "mcd-lcd-l34356", "mcd-lcd-l34356": "mcd-lcd-l39237",
           "mcd-article-a58982": "mcd-article-a56462", "mcd-article-a56462": "mcd-article-a58982",
           "ecfr-42-422-568": "cfr-42-422-572", "cfr-42-422-572": "ecfr-42-422-568",
           "uhc-ma-pa-list": "uhc-ma-partb-step-therapy", "uhc-ma-partb-step-therapy": "uhc-ma-pa-list",
           "cms-pa-programs": "uhc-ma-pa-list"}
CONCEPTS = {"esa-ckd-nd": "Erythropoiesis stimulating agent (ESA) therapy for anemia of chronic kidney disease, patient not on dialysis"}
CONCEPT_WORDS = r"erythropoie|\bESAs?\b|epoetin|darbepoetin|chronic kidney disease|\bCKD\b|dialysis|injectafer|ferric carboxymaltose|\biron\b|J0881|J0885|J0888|Q5106|J1439|D63\.1"
TOPIC_WORDS = r"prior authorization|coverage|\bhours?\b|step therapy|\bwithin\b"

SYSTEM = """You turn a health policy document into a structured rule file for Kanini Context.
Rules you must follow:
- Choose every rule_kind only from the registry's rule kinds, and make every payload fit that kind's JSON Schema.
- Use only registered facts in conditions and only registered data elements in requirements; codes as SYSTEM|CODE.
- Copy every quote word for word from the page it is on, and give that page number (the "=== page N ===" header)
  in the locator. Do not join text from different pages in one quote.
- Every number in a rule (thresholds, hours) must appear in that rule's quote.
- Write "not required" (required: false) or an exemption only when the source says so in the quoted words.
- Every HCPCS code on a page you cite must be drafted, or listed in "not_drafted" with a reason.
- Leave out anything the source does not say. Do not guess dates, places or plans.
- Comparators: "less than" or "<" is lt; "or less", "no more than", "at most" is lte; "greater than" is gt;
  "at least", "or more", "equal to or greater than" is gte. Criteria joined by "or" go in one group with logic
  "any"; criteria joined by "and" are separate groups (rule payload logic "all"). A time limit such as
  "within the past month" is a "lookback" on that requirement. An exception ("unless", "except") needs a
  condition, an exemption rule or a not_modelled note.
- Set "review": {"status": "draft"}. Never add an approver.
Answer with the whole rule file as one JSON object, in the format of the example."""

REPAIR = """The automated checks found these problems in your rule file:
{failures}

Return the whole corrected rule file as one JSON object. Fix each problem from the document's own words; do not
remove a correct rule to make a check pass."""

SECOND = """Check one drafted rule against its source text. Answer in JSON:
{{"connector": "and" | "or" | "none" | "mixed", "and_or_right": true | false, "comparators_right": true | false,
  "missed_exception": true | false, "explanation": "one sentence"}}
- connector: the word the quote uses between its criteria.
- and_or_right: does the rule combine the criteria the way the quote does ("or": one group with logic "any";
  "and": all required)? true when there is only one criterion.
- comparators_right: does each test's op match the quote (lt "less than", lte "or less", gt "greater than",
  gte "at least" / "or more")? true when there are no numeric tests.
- missed_exception: does the quote or the text after it state an exception or condition ("unless", "except",
  "however", "provided that", "only for") that the rule leaves out?

Quote (page {page}): {quote}
Text after the quote on the page: {after}
Drafted rule: {rule}"""


def prompt_version() -> str:
    return hashlib.sha256((SYSTEM + REPAIR + SECOND).encode("utf-8")).hexdigest()[:12]


# --- sources and inputs ---------------------------------------------------------------------------------------------

def _approved_sources() -> dict[str, list[str]]:
    out = {}
    for p in sorted(RULES.glob("*.json")):
        d = json.loads(p.read_text(encoding="utf-8"))
        ids = []
        for e in d.get("programs", [d]):
            ids += [e["source_id"]] + ([e["codes_source_id"]] if e.get("codes_source_id") else [])
        out[p.stem] = list(dict.fromkeys(ids))
    return out


def resolve(source: str) -> tuple[str, list[str]]:
    """(target name, its manifest source ids). The target name is the approved file's stem it is scored against."""
    srcs = _approved_sources()
    if source in srcs:
        return source, srcs[source]
    owner = [k for k, ids in srcs.items() if source in ids]
    if source in MANIFEST:
        return (owner[0] if len(owner) == 1 and len(srcs[owner[0]]) == 1 else source), [source]
    raise SystemExit(f"unknown source {source}: give an approved file name ({', '.join(srcs)}) or a manifest source_id")


def relevant_pages(file_name: str, budget_chars: int) -> list[int]:
    """Pages that mention the services, their codes, prior authorization, coverage, hours, step therapy or
    "within", best first until the budget; page 1 (the header) always; returned in page order."""
    ps = pages(file_name)
    scored = []
    for i, t in enumerate(ps, 1):
        s = 5 * len(re.findall(CONCEPT_WORDS, t, re.I)) + len(re.findall(TOPIC_WORDS, t, re.I))
        if s or i == 1:
            scored.append((i == 1, s, -i, i))
    chosen, used = [], 0
    for _, _, _, i in sorted(scored, reverse=True):
        n = len(ps[i - 1])
        if used + n > budget_chars and chosen:
            continue
        chosen.append(i)
        used += n
    return sorted(chosen)


def header_facts(sid: str) -> str:
    m = MANIFEST[sid]
    first = normalise(pages(m["file"])[0])[:700] if m.get("sha256") and (RAW / m["file"]).exists() else ""
    return (f"source_id: {sid}\nfile: {m['file']}\ntitle: {m['title']}\npublisher: {m['publisher']}\n"
            f"edition (as recorded when saved): {m.get('edition')}\nurl: {m['url']}\nsource class: {m['source_class']}\n"
            f"start of page 1: {first}")


def registry_text() -> str:
    facts = REGISTRY.split("INSERT INTO kc_meta.fact_type VALUES", 1)[1].split(";", 1)[0]
    elements = REGISTRY.split("INSERT INTO kc_core.data_element", 1)[1].split(";\n", 1)[0]
    places = REGISTRY.split("-- Places:", 1)[1].split("-- Plans.", 1)[0]
    plans = REGISTRY.split("-- Plans.", 1)[1].split("-- Data elements", 1)[0]
    vsets = re.findall(r"kc_core\.eid\('value_set','([^']+)'\),'[^']*','1','([^']*)'", REGISTRY)
    kinds = "\n".join(f"- {k}: {json.dumps(s)}" for k, s in KINDS.items())
    return ("Rule kinds and payload schemas:\n" + kinds +
            "\n\nFacts (name, type, allowed values, meaning):\n" + facts.strip() +
            "\n\nData elements (key, name, system, code, value type, unit, profile, fact):\n" + elements.strip() +
            "\n\nPrograms: medicare_ffs (Original Medicare), medicare_advantage. Payers: cms, uhc.\n"
            "Places (jurisdiction codes, and which state sits in which Medicare A/B region):\n" + places.strip() +
            "\n\nPlans:\n" + plans.strip() +
            "\n\nValue sets: " + "; ".join(f"{k} ({n})" for k, n in vsets) +
            "\nService concepts: " + "; ".join(f"{k}: {v}" for k, v in CONCEPTS.items()))


def example_file(target: str, example: str | None) -> tuple[str, dict]:
    ex = example or EXAMPLE.get(target) or next(k for k in _approved_sources() if k != target)
    srcs = _approved_sources()
    if ex == target or set(srcs.get(ex, [ex])) & set(srcs.get(target, [target])):
        raise SystemExit(f"the format example must come from a different source than {target}")
    d = json.loads((RULES / f"{ex}.json").read_text(encoding="utf-8"))
    d["review"] = {"status": "draft"}
    return ex, d


def build_prompt(target: str, sids: list[str], example: str | None = None) -> tuple[list[dict], dict]:
    ex, ex_doc = example_file(target, example)
    docs, meta = [], {"example": ex, "pages": {}}
    budget = DOC_TOKEN_BUDGET * 4 // max(1, len([s for s in sids if MANIFEST[s].get("sha256")]))
    for sid in sids:
        m = MANIFEST[sid]
        if not m.get("sha256") or not (RAW / m["file"]).exists():
            docs.append(f"### Document {sid}: not saved on this machine; draft nothing from it.")
            continue
        chosen = relevant_pages(m["file"], budget)
        meta["pages"][sid] = chosen
        body = "\n".join(f"=== {m['file']} page {n} ===\n{page_with_footnotes(m['file'], n)}" for n in chosen)
        docs.append(f"### Document {sid}\nHeader facts (pinned):\n{header_facts(sid)}\n\n"
                    f"Relevant pages ({len(chosen)} of {len(pages(m['file']))}):\n{body}")
    shape = ("one source: the example's shape" if len(sids) == 1 else
             'several programs: {"description": ..., "programs": [one entry per program, each in the example\'s '
             'shape with its own source_id], "screens": [...], "review": {"status": "draft"}}')
    user = (f"Draft the rule file for: {target} (source ids: {', '.join(sids)}). Shape: {shape}.\n\n"
            f"## Registry\n{registry_text()}\n\n"
            f"## Format example (an approved file from a different source: {ex})\n{json.dumps(ex_doc, indent=1)}\n\n"
            f"## Source documents\n" + "\n\n".join(docs))
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}], meta


# --- model calls: cache, pacing, backoff, budget ---------------------------------------------------------------------

class BudgetReached(RuntimeError):
    pass


class QuotaStopped(RuntimeError):
    pass


def _tokens(messages: list[dict]) -> int:
    try:
        import litellm
        from propel.llm import TOKEN_MODEL
        return litellm.token_counter(model=TOKEN_MODEL, messages=messages)
    except Exception:
        return sum(len(m["content"]) for m in messages) // 4


def live_model(messages: list[dict], effort: str | None) -> tuple[str, dict]:
    """One call to the configured deployment (propel/llm.py), JSON output mode."""
    import litellm
    from propel import llm  # noqa: F401  (sets the Azure variables)
    kw = {"model": llm.MODEL, "messages": messages, "response_format": {"type": "json_object"}, "num_retries": 0}
    if effort:
        kw["reasoning_effort"] = effort
    r = litellm.completion(**kw)
    u = r.usage
    return r.choices[0].message.content, {"in": u.prompt_tokens, "out": u.completion_tokens}


class Caller:
    """Model calls through an on-disk cache keyed by the prompt hash, paced, retried on rate limits, and budgeted."""

    def __init__(self, model_fn: Callable = live_model, model_name: str = "", cache: Path = CACHE, pause: float = 20,
                 max_calls: int = 40, backoff: tuple = (20, 40, 80, 160, 320), sleep: Callable = time.sleep):
        self.model_fn, self.model_name, self.cache, self.pause = model_fn, model_name, cache, pause
        self.max_calls, self.backoff, self.sleep = max_calls, backoff, sleep
        self.calls = self.cached = self.tokens_in = self.tokens_out = 0
        self._last = None

    def key(self, messages: list[dict], effort: str | None) -> str:
        return hashlib.sha256(json.dumps([self.model_name, effort, messages], sort_keys=True).encode("utf-8")).hexdigest()

    def __call__(self, messages: list[dict], effort: str | None = None) -> str:
        k = self.key(messages, effort)
        f = self.cache / f"{k}.json"
        if f.exists():
            self.cached += 1
            return json.loads(f.read_text(encoding="utf-8"))["text"]
        if self.calls >= self.max_calls:
            raise BudgetReached(f"call budget of {self.max_calls} reached")
        if self._last is not None and self.pause:
            self.sleep(max(0.0, self.pause - (time.monotonic() - self._last)))
        from propel.llm import is_rate_limit
        for attempt in range(len(self.backoff) + 1):
            try:
                text, usage = self.model_fn(messages, effort)
                break
            except Exception as ex:
                if not is_rate_limit(ex):
                    raise
                if attempt == len(self.backoff):
                    raise QuotaStopped(f"rate limit or quota still refused after {attempt} retries: {str(ex)[:200]}")
                resp = getattr(ex, "response", None)
                try:
                    ra = float(resp.headers.get("retry-after")) if resp is not None and resp.headers.get("retry-after") else 0
                except (TypeError, ValueError, AttributeError):
                    ra = 0
                wait = max(ra, self.backoff[attempt])
                print(f"    rate limit: waiting {wait:.0f} s (retry {attempt + 1} of {len(self.backoff)})", flush=True)
                self.sleep(wait)
        self._last = time.monotonic()
        self.calls += 1
        self.tokens_in += usage.get("in", 0)
        self.tokens_out += usage.get("out", 0)
        self.cache.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps({"text": text, "usage": usage, "at": dt.datetime.now().isoformat(timespec="seconds")}),
                     encoding="utf-8")
        return text


# --- checks and the second check -------------------------------------------------------------------------------------

def _rules(d: dict) -> list[tuple[dict, dict]]:
    return [(e, r) for e in d.get("programs", [d]) for r in e.get("rules", []) if isinstance(r, dict)]


def run_checks(d: dict, name: str) -> list[str]:
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / f"{name}.json"
        p.write_text(json.dumps(d, indent=1), encoding="utf-8")
        try:
            rep = check_file(p)
        except Exception as ex:   # a file the checks cannot even read
            return [f"the file could not be read by the checks ({type(ex).__name__}: {ex}); keep the example's structure"]
    return list(rep.errors)


def second_check(call: Caller, d: dict) -> list[dict]:
    out = []
    for e, r in _rules(d):
        f = MANIFEST.get(e.get("source_id"), {}).get("file")
        loc = r.get("locator") or {}
        after = checks._after_quote(f, loc, r.get("quote", "")) if f and loc.get("page") else ""
        rule = {k: v for k, v in r.items() if k in ("rule_kind", "conditions", "payload", "requirements")}
        msg = SECOND.format(page=loc.get("page"), quote=r.get("quote", ""), after=after or "(none)", rule=json.dumps(rule))
        try:
            ans = json.loads(call([{"role": "user", "content": msg}], effort="low"))
        except json.JSONDecodeError:
            ans = {"explanation": "the answer was not JSON"}
        fails = [k for k, bad in (("and_or_right", ans.get("and_or_right") is False),
                                  ("comparators_right", ans.get("comparators_right") is False),
                                  ("missed_exception", ans.get("missed_exception") is True)) if bad]
        out.append({"rule_key": r.get("rule_key"), "answer": ans, "fails": fails})
    return out


def second_check_failures(sc: list[dict]) -> list[str]:
    words = {"and_or_right": "the rule does not combine the criteria with the quote's and/or",
             "comparators_right": "a comparator does not match the quote",
             "missed_exception": "the quote states an exception or condition the rule leaves out"}
    return [f"{x['rule_key']}: second check: {words[k]} ({x['answer'].get('explanation', '')})" for x in sc for k in x["fails"]]


def _parse(text: str) -> dict | None:
    try:
        d = json.loads(text)
        return d if isinstance(d, dict) else None
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", text or "", re.S)
        try:
            return json.loads(m.group(0)) if m else None
        except json.JSONDecodeError:
            return None


def _as_draft(d: dict) -> dict:
    d["review"] = {"status": "draft"}   # whatever the model wrote: no approver, ever
    return d


# --- one run ----------------------------------------------------------------------------------------------------------

def extract(target: str, sids: list[str], call: Caller, out_dir: Path, example: str | None = None) -> dict:
    """Draft, check, repair (at most twice), second-check, and save. Returns a summary. Never writes to rules/."""
    out_dir = Path(out_dir)
    if out_dir.resolve() == RULES.resolve() or RULES.resolve() in out_dir.resolve().parents:
        raise SystemExit("drafts are never written to kanini_context/rules/")
    messages, meta = build_prompt(target, sids, example)
    state = {"rounds": 0, "failures": [], "second": [], "draft": None, "stopped": None, "check_history": []}
    try:
        text = call(messages)
        for rnd in range(MAX_REPAIRS + 1):
            d = _parse(text)
            if d is None:
                fails, sc = ["the answer was not a JSON object"], []
            else:
                d = _as_draft(d)
                state["draft"] = d
                fails = run_checks(d, target)
                sc = second_check(call, d) if not any("could not be read" in f for f in fails) else []
                fails = fails + second_check_failures(sc)
            state["failures"], state["second"] = fails, sc
            state["check_history"].append({"round": rnd, "failures": fails})
            if not fails or rnd == MAX_REPAIRS:
                break
            state["rounds"] = rnd + 1
            messages = messages + [{"role": "assistant", "content": text},
                                   {"role": "user", "content": REPAIR.format(failures="\n".join(f"- {f}" for f in fails))}]
            text = call(messages)
    except (BudgetReached, QuotaStopped) as ex:
        state["stopped"] = str(ex)
    d = state["draft"] or {"source_id": sids[0], "rules": []}
    d = _as_draft(d)
    d["extracted_by"] = "ingestion_agent"
    d["review"] = {
        "status": "draft", "model": call.model_name, "prompt_version": prompt_version(), "example": meta["example"],
        "pages_read": meta["pages"], "repair_rounds": state["rounds"], "checks_pass": not state["failures"] and not state["stopped"],
        "check_failures": state["failures"], "check_history": state["check_history"], "second_check": state["second"],
        "calls": call.calls, "cached_calls": call.cached, "tokens_in": call.tokens_in, "tokens_out": call.tokens_out,
        "stopped": state["stopped"], "drafted_at": dt.datetime.now().isoformat(timespec="seconds")}
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / f"{target}.json").write_text(json.dumps(d, indent=2), encoding="utf-8")
    return {"target": target, "file": str(out_dir / f"{target}.json"), **{k: d["review"][k] for k in (
        "checks_pass", "repair_rounds", "calls", "cached_calls", "tokens_in", "tokens_out", "stopped")},
        "failures": len(state["failures"])}


# --- command line -----------------------------------------------------------------------------------------------------

def plan(target: str, sids: list[str], example: str | None) -> dict:
    """The calls a run will make at most, and a token estimate, without calling the model."""
    messages, meta = build_prompt(target, sids, example)
    tin = _tokens(messages)
    n_rules = sum(len(e.get("rules", [])) for e in json.loads((RULES / f"{target}.json").read_text(encoding="utf-8")).get(
        "programs", [json.loads((RULES / f"{target}.json").read_text(encoding="utf-8"))])) if (RULES / f"{target}.json").exists() else 3
    # draft + second checks, then at most 2 repairs each followed by second checks again
    best, worst = 1 + n_rules, (1 + n_rules) * (1 + MAX_REPAIRS)
    out_est = 4000
    return {"target": target, "sources": sids, "example": meta["example"], "pages": meta["pages"], "prompt_tokens": tin,
            "calls_min": best, "calls_max": worst, "second_check_calls_per_round": n_rules,
            "tokens_min": tin + out_est + n_rules * 1500, "tokens_max": (tin + out_est) * (1 + MAX_REPAIRS) +
            MAX_REPAIRS * (tin // 2) + worst * 1500}


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("source", nargs="+", help="approved file name or manifest source_id; 'all' for the 9 approved files")
    ap.add_argument("--runs", type=int, default=1)
    ap.add_argument("--example")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--max-calls", type=int, default=40, help="model calls per run (cached answers do not count)")
    ap.add_argument("--pause", type=float, default=20, help="seconds between model calls")
    ap.add_argument("--run-id", help="drafts/<run-id>/ (default: date and prompt version, plus the run number)")
    args = ap.parse_args(argv)
    targets = list(_approved_sources()) if args.source == ["all"] else args.source
    if args.dry_run:
        total_min = total_max = tok_min = tok_max = 0
        for s in targets:
            t, sids = resolve(s)
            p = plan(t, sids, args.example)
            total_min += p["calls_min"]; total_max += p["calls_max"]; tok_min += p["tokens_min"]; tok_max += p["tokens_max"]
            print(f"{t}: {', '.join(sids)}; example {p['example']}; pages "
                  + "; ".join(f"{k} {v}" for k, v in p["pages"].items())
                  + f"\n    prompt about {p['prompt_tokens']:,} tokens; calls {p['calls_min']} (no repair) to {p['calls_max']} "
                    f"(two repairs); tokens about {p['tokens_min']:,} to {p['tokens_max']:,}")
        print(f"\n{len(targets)} source(s) x {args.runs} run(s): {total_min * args.runs} to {total_max * args.runs} calls, "
              f"about {tok_min * args.runs:,} to {tok_max * args.runs:,} tokens; pause {args.pause:g} s between calls; "
              f"budget {args.max_calls} calls per run. Dry run: no calls made.")
        return 0
    from propel import llm
    for run in range(1, args.runs + 1):
        run_id = args.run_id or f"{dt.date.today():%Y%m%d}-p{prompt_version()[:6]}-r{run}"
        for s in targets:
            t, sids = resolve(s)
            call = Caller(live_model, llm.MODEL, pause=args.pause, max_calls=args.max_calls)
            print(f"run {run}: {t} ...", flush=True)
            r = extract(t, sids, call, DRAFTS / run_id, args.example)
            print(f"  {'checks pass' if r['checks_pass'] else str(r['failures']) + ' check failure(s)'}; "
                  f"{r['repair_rounds']} repair round(s); {r['calls']} calls ({r['cached_calls']} from cache); "
                  f"tokens {r['tokens_in']:,} in, {r['tokens_out']:,} out" + (f"; STOPPED: {r['stopped']}" if r["stopped"] else ""))
            print(f"  saved {r['file']}", flush=True)
            if r["stopped"] and "rate limit" in r["stopped"]:
                print("Stopped on the model's quota. Progress is saved and every answer is cached: run the same command "
                      "again later to resume.")
                return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
