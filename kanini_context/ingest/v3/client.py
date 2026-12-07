"""Model calls for v3, in one module: the extractor through OpenRouter (OpenAI-compatible chat completions, a small HTTP
client) and the cross-checker through the repo's Azure setup (propel/llm.py, LiteLLM).

  - The OpenRouter key is read from OPENROUTER_API_KEY (.env) and sent only as "Authorization: Bearer". It is never
    printed, logged, cached or written to a file; error messages carry the status and the start of the body only.
  - Every response is cached on disk, keyed by provider, model, settings, messages and response format (and a run
    nonce for the stability runs), so a rerun or a resumed run never repeats a call.
  - Calls are paced, retried with backoff on 429 and server errors, and stop cleanly at --max-calls.
  - Spend is kept across runs in kanini_context/ingest/v3/spend.json, per provider, model and part. OpenRouter calls
    use the cost OpenRouter reports (usage.cost); the listed price only when it is missing. Azure calls use list
    price (GPT-5 mini: $0.25 per million input tokens, $2.00 per million output).
  - At the OpenRouter cap (default $40) the run stops before the next call; a 402 or "limit reached" answer stops it
    at once, without a retry. State is saved by the caller, which prints the resume command.
  - No extended thinking or reasoning is requested for the Claude models (it would be billed as output). The Azure
    cross-checker runs with reasoning_effort "high".
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import re
import time
from pathlib import Path
from typing import Callable

HERE = Path(__file__).resolve().parent
CACHE = HERE / "cache" / "responses"
SPEND = HERE / "spend.json"
OPENROUTER = "https://openrouter.ai/api/v1"
AZURE_PRICE = {"in": 0.25 / 1e6, "out": 2.00 / 1e6}   # GPT-5 mini list price, per token
DEFAULT_CAP_USD = 40.0


class BudgetReached(RuntimeError):
    """--max-calls new calls made in this run."""


class SpendStopped(RuntimeError):
    """The spending cap was reached, or OpenRouter answered 402 / limit reached. No retry."""


class ModelError(RuntimeError):
    pass


def _key() -> str:
    from kanini_context import env  # noqa: F401  (loads .env)
    k = (os.environ.get("OPENROUTER_API_KEY") or "").strip()
    if not k:
        raise ModelError("OPENROUTER_API_KEY is not set in .env")
    return k


def _redact(text: str) -> str:
    """Error text with anything that looks like a key removed."""
    k = (os.environ.get("OPENROUTER_API_KEY") or "").strip()
    if k:
        text = text.replace(k, "[key]")
    return re.sub(r"sk-or-[A-Za-z0-9_-]{8,}|Bearer\s+\S+", "[key]", text)


# --- OpenRouter ----------------------------------------------------------------------------------------------------

class OpenRouter:
    """A small HTTP client. transport: an httpx transport (the tests pass a mock; no network in tests)."""

    def __init__(self, transport=None, timeout: float = 300):
        import httpx
        self._httpx = httpx
        self.client = httpx.Client(base_url=OPENROUTER, timeout=timeout, transport=transport)

    def _headers(self) -> dict:
        return {"Authorization": f"Bearer {_key()}", "Content-Type": "application/json",
                "X-Title": "kc-ingest-v3"}

    def key_status(self) -> dict:
        """GET /key: the key's limit, usage and remaining limit (never the key itself)."""
        r = self.client.get("/key", headers=self._headers())
        if r.status_code != 200:
            raise ModelError(f"OpenRouter /key answered {r.status_code}: {_redact(r.text[:200])}")
        d = r.json().get("data", {})
        return {k: d.get(k) for k in ("label", "limit", "usage", "limit_remaining", "is_free_tier", "rate_limit")
                if k in d and k != "label"} | ({"label": "(set)"} if d.get("label") else {})

    def models(self) -> list[dict]:
        r = self.client.get("/models", headers=self._headers())
        if r.status_code != 200:
            raise ModelError(f"OpenRouter /models answered {r.status_code}: {_redact(r.text[:200])}")
        return r.json().get("data", [])

    def chat(self, model: str, messages: list[dict], rf: dict | None, max_tokens: int,
             effort: str | None = None) -> tuple[dict, dict]:
        body = {"model": model, "messages": messages, "max_tokens": max_tokens, "usage": {"include": True}}
        if effort:
            body["reasoning"] = {"effort": effort}   # reasoning models take no temperature
        else:
            body["temperature"] = 0
        if rf:
            body["response_format"] = rf
        r = self.client.post("/chat/completions", headers=self._headers(), json=body)
        txt = r.text[:400]
        if r.status_code == 402 or re.search(r"limit (?:has been )?reached|insufficient credits|key limit", txt, re.I):
            raise SpendStopped(f"OpenRouter answered {r.status_code}: {_redact(txt[:200])}")
        if r.status_code == 429:
            raise RateLimited(f"OpenRouter rate limit (429): {_redact(txt[:160])}", r.headers.get("retry-after"))
        if r.status_code >= 500:
            raise ServerError(f"OpenRouter server error {r.status_code}: {_redact(txt[:160])}")
        if r.status_code != 200:
            raise ModelError(f"OpenRouter answered {r.status_code}: {_redact(txt[:300])}")
        d = r.json()
        if d.get("error"):
            msg = json.dumps(d["error"])[:300]
            if re.search(r"402|limit|credits", msg, re.I):
                raise SpendStopped(f"OpenRouter error: {_redact(msg)}")
            raise ModelError(f"OpenRouter error: {_redact(msg)}")
        ch = d["choices"][0]
        u = d.get("usage") or {}
        usage = {"in": u.get("prompt_tokens", 0), "out": u.get("completion_tokens", 0),
                 "cost": u.get("cost"), "finish": ch.get("finish_reason"), "provider": d.get("provider")}
        return {"content": ch["message"].get("content") or ""}, usage


class RateLimited(RuntimeError):
    def __init__(self, msg: str, retry_after: str | None = None):
        super().__init__(msg)
        self.retry_after = retry_after


class ServerError(RuntimeError):
    pass


def pick_model(models: list[dict], family: str) -> dict | None:
    """The Claude model id the key offers for a family ('opus' or 'sonnet'): the 4.5 id if present, else the newest."""
    want = {"opus": "anthropic/claude-opus-4.5", "sonnet": "anthropic/claude-sonnet-4.5"}[family]
    ids = {m["id"]: m for m in models}
    if want in ids:
        return ids[want]
    cands = sorted((m for m in models if m["id"].startswith("anthropic/") and family in m["id"]),
                   key=lambda m: m.get("created", 0), reverse=True)
    return cands[0] if cands else None


CHECKER_OR = "openai/gpt-5-mini"   # the checker on OpenRouter, when Azure is not set up


def pick_checker(models: list[dict]) -> dict | None:
    """GPT-5 mini as OpenRouter lists it, so the checker is the same model whichever provider serves it."""
    return next((m for m in models if m["id"] == CHECKER_OR), None)


def price_of(model: dict) -> dict:
    p = model.get("pricing") or {}
    return {"in": float(p.get("prompt") or 0), "out": float(p.get("completion") or 0)}


# --- Azure (the repo's existing setup) -------------------------------------------------------------------------------

def azure_chat(messages: list[dict], rf: dict | None, effort: str | None, max_tokens: int) -> tuple[dict, dict]:
    import litellm
    from propel import llm
    kw = {"model": llm.MODEL, "messages": messages, "num_retries": 0, "max_completion_tokens": max_tokens}
    if rf:
        kw["response_format"] = rf
    if effort:
        kw["reasoning_effort"] = effort
    try:
        r = litellm.completion(**kw)
    except Exception as ex:
        from propel.llm import is_rate_limit
        if is_rate_limit(ex):
            raise RateLimited(f"Azure rate limit: {str(ex)[:160]}")
        if re.search(r"\b50[0234]\b|InternalServerError|ServiceUnavailable|Timeout", f"{type(ex).__name__} {ex}"[:400]):
            raise ServerError(f"Azure server error: {str(ex)[:160]}")
        raise ModelError(f"Azure call failed: {type(ex).__name__}: {str(ex)[:200]}")
    m = r.choices[0].message
    return {"content": m.content or ""}, {"in": r.usage.prompt_tokens, "out": r.usage.completion_tokens,
                                          "finish": r.choices[0].finish_reason}


# --- spend ------------------------------------------------------------------------------------------------------------

def load_spend(path: Path = SPEND) -> dict:
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return {"about": "Running spend of the v3 ingestion runs, across runs. OpenRouter: the cost OpenRouter reports per "
                     "response (usage.cost), else the listed price. Azure: list price.",
            "openrouter_usd": 0.0, "azure_usd": 0.0, "by_model": {}, "by_part": {}, "by_run": {}, "calls": 0}


def save_spend(d: dict, path: Path = SPEND) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(d, indent=2), encoding="utf-8")
    tmp.replace(path)


# --- the leak guard ----------------------------------------------------------------------------------------------------

def _own_text(sids: frozenset) -> str:
    """The saved documents' own segmented text (every piece and attachment), lower case, one unit per line."""
    from kanini_context.ingest.v3 import segment as seg
    from kanini_context.curation.pdftext import normalise
    out = []
    for sid in sids:
        try:
            d = seg._base(sid)
        except Exception:
            continue
        out += [normalise(u["text"]).lower() for u in d.units.values()]
    return chr(10).join(out)


_OWN: dict = {}


def guard(text: str, sids: list[str], what: str = "prompt") -> None:
    """leak.py's fingerprints of the protected approved files, unchanged. A fingerprint that is, word for word, text
    of the document's own pieces (a table cell, which the plain page text does not hold in one run) is the document's
    words, not the approved file's; every other hit stops the call. Rule keys and the reviewed hash are never in a
    document, so they always stop it."""
    from kanini_context.curation.pdftext import normalise
    from kanini_context.ingest import leak
    prot = frozenset(leak.protected_sources(sids))
    t = normalise(text)
    hits = [f for f in leak.fingerprints(prot) if f in t]
    if not hits:
        return
    if prot not in _OWN:
        _OWN[prot] = _own_text(prot)
    own = _OWN[prot]
    real = [f for f in hits if f.lower() not in own]
    if real:
        raise leak.LeakError(f"{what} for {', '.join(sids)} contains text of a protected approved file: {real[0][:80]!r}")


# --- the caller ---------------------------------------------------------------------------------------------------------

class Model:
    """One configured model: provider 'openrouter' or 'azure', its id, settings, and price per token."""

    def __init__(self, provider: str, model_id: str, price: dict | None = None, effort: str | None = None,
                 max_tokens: int = 8000):
        self.provider, self.id, self.effort, self.max_tokens = provider, model_id, effort, max_tokens
        self.price = price or (AZURE_PRICE if provider == "azure" else {"in": 0.0, "out": 0.0})

    def describe(self) -> dict:
        return {"provider": self.provider, "model": self.id, "settings": {"temperature": 0 if self.provider == "openrouter" and not self.effort else None,
                                                                           "reasoning_effort": self.effort,
                                                                           "max_tokens": self.max_tokens,
                                                                           "extended_thinking": False if self.provider == "openrouter" else None},
                "price_per_million": {"in": round(self.price["in"] * 1e6, 4), "out": round(self.price["out"] * 1e6, 4)}}


class Caller:
    """Cached, paced, budgeted model calls with a spend ledger. chat_fns maps provider to a function
    (model, messages, rf, effort, max_tokens) -> (message, usage); the tests pass fakes."""

    def __init__(self, run_id: str, max_calls: int = 150, max_usd: float = DEFAULT_CAP_USD, pause: float = 2.0,
                 cache: Path = CACHE, spend_path: Path = SPEND, chat_fns: dict | None = None,
                 sleep: Callable = time.sleep, backoff: tuple = (15, 30, 60, 120, 240), nonce: str = "",
                 protected: list[str] | None = None, offline: bool = False):
        self.run_id, self.max_calls, self.max_usd, self.pause = run_id, max_calls, max_usd, pause
        self.cache, self.spend_path, self.sleep, self.backoff, self.nonce = cache, spend_path, sleep, backoff, nonce
        self.protected = protected or []
        self.offline = offline   # only the cache: a dry run or a test never calls a model
        self.calls = self.cached = 0
        self.used: dict[str, dict] = {}
        self._last = None
        self._or = None
        self.chat_fns = chat_fns or {"openrouter": self._openrouter_chat, "azure": self._azure_chat}

    def _openrouter_chat(self, model, messages, rf, effort, max_tokens):
        if self._or is None:
            self._or = OpenRouter()
        return self._or.chat(model, messages, rf, max_tokens, effort)

    @staticmethod
    def _azure_chat(model, messages, rf, effort, max_tokens):
        return azure_chat(messages, rf, effort, max_tokens)

    def key(self, m: Model, messages: list[dict], rf: dict | None) -> str:
        return hashlib.sha256(json.dumps(["v3", m.provider, m.id, m.effort, m.max_tokens, messages, rf, self.nonce],
                                         sort_keys=True).encode("utf-8")).hexdigest()

    def chat(self, m: Model, messages: list[dict], rf: dict | None = None, part: str = "other") -> str:
        if self.protected:
            guard(chr(10).join(str(x.get("content") or "") for x in messages), self.protected, f"prompt ({part})")
        k = self.key(m, messages, rf)
        f = self.cache / f"{k}.json"
        if f.exists():
            rec = json.loads(f.read_text(encoding="utf-8"))
            self.cached += 1
            self.used[k] = rec.get("usage", {}) | {"part": part, "provider": m.provider, "model": m.id, "cached": True}
            return rec["message"]["content"]
        if self.offline:
            raise BudgetReached("offline: not in the cache")
        if self.calls >= self.max_calls:
            raise BudgetReached(f"call budget of {self.max_calls} new calls reached")
        spend = load_spend(self.spend_path)
        if m.provider == "openrouter" and spend["openrouter_usd"] >= self.max_usd:
            raise SpendStopped(f"the OpenRouter spend total ${spend['openrouter_usd']:.2f} has reached the cap of "
                               f"${self.max_usd:.2f}; ask before any further call")
        if self._last is not None and self.pause:
            self.sleep(max(0.0, self.pause - (time.monotonic() - self._last)))
        msg = usage = None
        for attempt in range(len(self.backoff) + 1):
            try:
                msg, usage = self.chat_fns[m.provider](m.id, messages, rf, m.effort, m.max_tokens)
                break
            except SpendStopped:
                raise
            except (RateLimited, ServerError) as ex:
                if attempt == len(self.backoff):
                    raise ModelError(f"still refused after {attempt} retries: {ex}")
                ra = getattr(ex, "retry_after", None)
                wait = max(self.backoff[attempt], float(ra) if ra and str(ra).replace(".", "").isdigit() else 0)
                print(f"    {type(ex).__name__}: waiting {wait:.0f} s (retry {attempt + 1} of {len(self.backoff)})", flush=True)
                self.sleep(wait)
        self._last = time.monotonic()
        self.calls += 1
        cost = usage.get("cost")
        listed = usage.get("in", 0) * m.price["in"] + usage.get("out", 0) * m.price["out"]
        usd = float(cost) if (m.provider == "openrouter" and cost is not None) else listed
        usage = {**usage, "usd": round(usd, 6), "cost_source": "reported" if (m.provider == "openrouter" and cost is not None)
                 else "list price"}
        self._book(m, part, usage)
        self.cache.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps({"message": msg, "usage": usage, "model": m.id, "provider": m.provider, "part": part,
                                 "at": dt.datetime.now().isoformat(timespec="seconds")}), encoding="utf-8")
        self.used[k] = usage | {"part": part, "provider": m.provider, "model": m.id, "cached": False}
        return msg["content"]

    def _book(self, m: Model, part: str, usage: dict) -> None:
        s = load_spend(self.spend_path)
        usd = usage["usd"]
        s["openrouter_usd" if m.provider == "openrouter" else "azure_usd"] = round(
            s["openrouter_usd" if m.provider == "openrouter" else "azure_usd"] + usd, 6)
        for bucket, key in (("by_model", f"{m.provider}:{m.id}"), ("by_part", f"{m.provider}:{m.id}:{part}"),
                            ("by_run", self.run_id)):
            b = s[bucket].setdefault(key, {"calls": 0, "in": 0, "out": 0, "usd": 0.0})
            b["calls"] += 1
            b["in"] += usage.get("in", 0)
            b["out"] += usage.get("out", 0)
            b["usd"] = round(b["usd"] + usd, 6)
        s["calls"] += 1
        s["updated"] = dt.datetime.now().isoformat(timespec="seconds")
        save_spend(s, self.spend_path)

    def summary(self) -> dict:
        out: dict = {}
        for u in self.used.values():
            b = out.setdefault(f"{u['provider']}:{u['model']}:{u['part']}", {"calls": 0, "new": 0, "in": 0, "out": 0, "usd": 0.0})
            b["calls"] += 1
            b["new"] += 0 if u.get("cached") else 1
            b["in"] += u.get("in", 0)
            b["out"] += u.get("out", 0)
            b["usd"] = round(b["usd"] + (u.get("usd") or 0), 6)
        return out
