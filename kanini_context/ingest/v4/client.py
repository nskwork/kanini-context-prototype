"""Model calls for v4: one key (OpenRouter), zero data retention on every call, prompt caching for the document.

Reuses v3's Caller (disk cache of every response, pacing, retries, spend ledger, call budget) with v4's own cache
folder and spend file, and v4's own OpenRouter request:
  - provider preferences on every call: data_collection "deny", zdr true, and only the zero-data-retention providers
    checked on 2026-12-10 (Claude: Amazon Bedrock, then Google Vertex; GPT: OpenAI, then Azure);
  - the document is sent as its own content block marked for caching ("cache_control": ephemeral), after a system
    text that is the same for every call on the document, so the marking call writes the cache and the drafting calls
    of the same document read it;
  - Claude runs at temperature 0 with no extended thinking; the GPT checker runs with the lowest reasoning effort;
  - spend uses the cost OpenRouter reports (usage.cost). The weekly stop is set from the key's own weekly usage at the
    start of a run: the run may add only what keeps this week's OpenRouter usage under the stop (default $45).
The key is read from .env, sent only in the Authorization header, and never printed, logged, cached or written.
"""
from __future__ import annotations

import json

import httpx
import re
from pathlib import Path

from kanini_context.ingest.v3 import client as v3c
from kanini_context.ingest.v3.client import (BudgetReached, ModelError, RateLimited, ServerError, SpendStopped,  # noqa: F401
                                             _key, _redact, load_spend, save_spend)

HERE = Path(__file__).resolve().parent
CACHE = HERE / "cache" / "responses"
SPEND = HERE / "spend.json"
WEEK_STOP_USD = 45.0

EXTRACTOR = "anthropic/claude-opus-5.5"
CHECKERS = {"sol": "openai/gpt-6.2-sol", "astra": "openai/gpt-6.2-astra", "sonnet": "anthropic/claude-sonnet-5.5"}
ZDR_ROUTES = {"anthropic/": ["amazon-bedrock", "google-vertex"], "openai/": ["openai", "azure"]}
# listed prices per token (checked 2026-12-10), used only when OpenRouter reports no cost
PRICES = {"anthropic/claude-opus-5.5": {"in": 4e-6, "out": 20e-6, "cache_read": 0.2e-6, "cache_write": 5e-6},
          "anthropic/claude-sonnet-5.5": {"in": 2e-6, "out": 10e-6, "cache_read": 0.1e-6, "cache_write": 2.5e-6},
          "openai/gpt-6.2-sol": {"in": 2e-6, "out": 10e-6, "cache_read": 0.1e-6, "cache_write": 2.5e-6},
          "openai/gpt-6.2-astra": {"in": 8e-6, "out": 40e-6, "cache_read": 0.4e-6, "cache_write": 10e-6}}
GPT_EFFORT = "minimal"


def routes(model: str) -> list[str]:
    return next(v for k, v in ZDR_ROUTES.items() if model.startswith(k))


def provider_prefs(model: str) -> dict:
    return {"data_collection": "deny", "zdr": True, "only": routes(model), "order": routes(model),
            "allow_fallbacks": True}


def body_for(model: str, messages: list[dict], rf: dict | None, max_tokens: int, effort: str | None) -> dict:
    body = {"model": model, "messages": messages, "max_tokens": max_tokens, "usage": {"include": True},
            "provider": provider_prefs(model)}
    if model.startswith("openai/"):
        body["reasoning"] = {"effort": effort or GPT_EFFORT}
        if rf:
            body["response_format"] = rf
    else:
        body["temperature"] = 0   # no reasoning or extended thinking for Claude: it is billed as output
    return body


class OpenRouterV4(v3c.OpenRouter):
    def _headers(self) -> dict:
        return {"Authorization": f"Bearer {_key()}", "Content-Type": "application/json", "X-Title": "kc-ingest-v4"}

    def key_week(self) -> dict:
        r = self.client.get("/key", headers=self._headers())
        if r.status_code != 200:
            raise ModelError(f"OpenRouter /key answered {r.status_code}: {_redact(r.text[:200])}")
        d = r.json().get("data", {})
        return {k: d.get(k) for k in ("limit", "limit_remaining", "limit_reset", "usage_weekly", "usage")}

    def chat4(self, model: str, messages: list[dict], rf: dict | None, max_tokens: int, effort: str | None):
        body = body_for(model, messages, rf, max_tokens, effort)
        try:
            r = self.client.post("/chat/completions", headers=self._headers(), json=body)
        except httpx.TransportError as ex:   # a dropped connection is retried like a server error
            raise ServerError(f"network error: {type(ex).__name__}: {_redact(str(ex)[:160])}")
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
            if re.search(r"\b402\b|credits|key limit", msg, re.I):
                raise SpendStopped(f"OpenRouter error: {_redact(msg)}")
            if re.search(r"\b5\d\d\b|overloaded|timeout", msg, re.I):
                raise ServerError(f"OpenRouter error: {_redact(msg)}")
            raise ModelError(f"OpenRouter error: {_redact(msg)}")
        ch = d["choices"][0]
        u = d.get("usage") or {}
        det = u.get("prompt_tokens_details") or {}
        usage = {"in": u.get("prompt_tokens", 0), "out": u.get("completion_tokens", 0), "cost": u.get("cost"),
                 "cached_in": det.get("cached_tokens", 0), "cache_write_in": det.get("cache_write_tokens", 0),
                 "reasoning_out": (u.get("completion_tokens_details") or {}).get("reasoning_tokens", 0),
                 "finish": ch.get("finish_reason"), "provider": d.get("provider")}
        return {"content": ch["message"].get("content") or ""}, usage


class Model(v3c.Model):
    def __init__(self, model_id: str, max_tokens: int = 16000, effort: str | None = None):
        super().__init__("openrouter", model_id, PRICES.get(model_id), effort, max_tokens)

    def describe(self) -> dict:
        p = PRICES.get(self.id, {})
        return {"provider": "openrouter", "model": self.id, "routes": routes(self.id),
                "provider_preferences": provider_prefs(self.id),
                "settings": {"temperature": None if self.id.startswith("openai/") else 0,
                             "reasoning_effort": (self.effort or GPT_EFFORT) if self.id.startswith("openai/") else None,
                             "extended_thinking": False, "max_tokens": self.max_tokens},
                "price_per_million": {k: round(v * 1e6, 4) for k, v in p.items()}}


class Caller(v3c.Caller):
    """v3's Caller with v4's cache, spend file, request and leak guard. The cache key includes the provider
    preferences, so a cached answer is always one that was made under them."""

    def __init__(self, run_id: str, max_usd: float, **kw):
        kw.setdefault("cache", CACHE)
        kw.setdefault("spend_path", SPEND)
        super().__init__(run_id, max_usd=max_usd, **kw)
        if "chat_fns" not in kw or kw["chat_fns"] is None:
            self.chat_fns = {"openrouter": self._v4_chat}
        self._or4 = None

    def _v4_chat(self, model, messages, rf, effort, max_tokens):
        if self._or4 is None:
            self._or4 = OpenRouterV4()
        return self._or4.chat4(model, messages, rf, max_tokens, effort)

    def key(self, m, messages, rf) -> str:
        import hashlib
        return hashlib.sha256(json.dumps(["v4", m.id, m.effort, m.max_tokens, provider_prefs(m.id), messages, rf,
                                          self.nonce], sort_keys=True).encode("utf-8")).hexdigest()

    def chat(self, m, messages, rf=None, part="other") -> str:
        if self.protected:
            from kanini_context.ingest.v4 import leakguard
            leakguard.check("\n".join(_text_of(x.get("content")) for x in messages), self.protected, f"prompt ({part})",
                            getattr(self, "allow", frozenset()))
        prev, self.protected = self.protected, []
        try:
            return super().chat(m, messages, rf, part)
        finally:
            self.protected = prev

    def _book(self, m, part, usage):
        super()._book(m, part, usage)
        s = load_spend(self.spend_path)
        b = s.setdefault("cache_tokens", {}).setdefault(f"{m.id}:{part}", {"cached_in": 0, "cache_write_in": 0})
        b["cached_in"] += usage.get("cached_in") or 0
        b["cache_write_in"] += usage.get("cache_write_in") or 0
        s["about"] = ("Running spend of the v4 ingestion runs (OpenRouter only), across runs: the cost OpenRouter "
                      "reports per response (usage.cost), else the listed price.")
        save_spend(s, self.spend_path)


def _text_of(content) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(c.get("text", "") for c in content if isinstance(c, dict))
    return str(content or "")


def week_cap(stop: float = WEEK_STOP_USD) -> dict:
    """The run's spend cap: the v4 total so far plus what keeps this week's OpenRouter usage under the stop. Reads the
    key's own weekly usage (a free call)."""
    k = OpenRouterV4().key_week()
    used = float(k.get("usage_weekly") or 0)
    total = float(load_spend(SPEND).get("openrouter_usd", 0.0))
    room = max(0.0, stop - used)
    return {"week_used": round(used, 4), "week_stop": stop, "room": round(room, 4), "v4_total": round(total, 4),
            "max_usd": round(total + room, 4), "key_limit": k.get("limit"), "key_reset": k.get("limit_reset")}


def parse_json(text: str):
    """The JSON object of an answer; a fenced block or text around it is ignored."""
    t = text.strip()
    m = re.search(r"```(?:json)?\s*(.*?)```", t, re.S)
    if m:
        t = m.group(1).strip()
    i = t.find("{")
    j = t.rfind("}")
    if i < 0 or j < i:
        raise ValueError("no JSON object in the answer")
    return json.loads(t[i:j + 1])
