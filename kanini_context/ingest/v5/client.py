"""Model calls for v5: v4's request (one OpenRouter key, zero data retention routes only, data collection denied,
the document cached), with v5's own cache folder, spend file and cache key. Extractor Opus 5.5, checker Sonnet 5.5,
both through Amazon Bedrock or Google Vertex. The key is read from .env and never printed, logged or written."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from kanini_context.ingest.v4 import client as c4
from kanini_context.ingest.v4.client import (BudgetReached, ModelError, SpendStopped, Model, OpenRouterV4,  # noqa: F401
                                             load_spend, parse_json, routes, provider_prefs, _text_of)

HERE = Path(__file__).resolve().parent
CACHE = HERE / "cache" / "responses"
SPEND = HERE / "spend.json"
WEEK_STOP_USD = 45.0
EXTRACTOR = "anthropic/claude-opus-5.5"
CHECKER = "anthropic/claude-sonnet-5.5"
PRICES = c4.PRICES


class Caller(c4.Caller):
    """v4's Caller with v5's cache and spend file. The cache key starts with "v5", so no v4 answer is reused."""

    def __init__(self, run_id: str, max_usd: float, **kw):
        kw.setdefault("cache", CACHE)
        kw.setdefault("spend_path", SPEND)
        super().__init__(run_id, max_usd=max_usd, **kw)

    def key(self, m, messages, rf) -> str:
        return hashlib.sha256(json.dumps(["v5", m.id, m.effort, m.max_tokens, provider_prefs(m.id), messages, rf,
                                          self.nonce], sort_keys=True).encode("utf-8")).hexdigest()

    def _book(self, m, part, usage):
        super()._book(m, part, usage)
        s = load_spend(self.spend_path)
        s["about"] = ("Running spend of the v5 ingestion runs (OpenRouter only), across runs: the cost OpenRouter "
                      "reports per response (usage.cost), else the listed price.")
        c4.save_spend(s, self.spend_path)


def week_cap(stop: float = WEEK_STOP_USD) -> dict:
    """What this run may add: this week's OpenRouter usage (all keys' spend this week, from the key itself) kept under
    the stop. A free call."""
    k = OpenRouterV4().key_week()
    used = float(k.get("usage_weekly") or 0)
    total = float(load_spend(SPEND).get("openrouter_usd", 0.0))
    room = max(0.0, stop - used)
    return {"week_used": round(used, 4), "week_stop": stop, "room": round(room, 4), "v5_total": round(total, 4),
            "max_usd": round(total + room, 4), "key_reset": k.get("limit_reset")}
