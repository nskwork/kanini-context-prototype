"""The GPT-5 mini checker runs on Azure when Azure is set up, otherwise through OpenRouter. No network: the tests
pass a mock transport and a fake model list."""
import json

import httpx
import pytest

from kanini_context.ingest.v3 import client as cl
from kanini_context.ingest.v3 import run as v3

LISTED = [
    {"id": "anthropic/claude-opus-4.5", "pricing": {"prompt": "0.000005", "completion": "0.000025"}},
    {"id": "anthropic/claude-sonnet-4.5", "pricing": {"prompt": "0.000003", "completion": "0.000015"}},
    {"id": "openai/gpt-5-mini", "pricing": {"prompt": "0.00000025", "completion": "0.000002"}},
]


@pytest.fixture
def listed(monkeypatch):
    monkeypatch.setattr(cl.OpenRouter, "models", lambda self: LISTED)


def test_01_no_azure_checker_on_openrouter(listed, monkeypatch):
    monkeypatch.setattr(v3, "_azure_ready", lambda: False)
    ext, chk, _ = v3.resolve_models("opus")
    assert (ext.provider, ext.id) == ("openrouter", "anthropic/claude-opus-4.5")
    assert (chk.provider, chk.id) == ("openrouter", "openai/gpt-5-mini")
    assert chk.effort == v3.CHECKER_EFFORT
    assert chk.price == {"in": 0.00000025, "out": 0.000002}
    assert chk.describe()["settings"]["temperature"] is None


def test_02_azure_set_up_checker_on_azure(listed, monkeypatch):
    monkeypatch.setattr(v3, "_azure_ready", lambda: True)
    monkeypatch.setattr(v3, "_azure_id", lambda: "azure/gpt-5-mini")
    _, chk, _ = v3.resolve_models("sonnet")
    assert chk.provider == "azure"
    _, chk, _ = v3.resolve_models("sonnet", checker="openrouter")
    assert (chk.provider, chk.id) == ("openrouter", "openai/gpt-5-mini")


def test_03_gpt5mini_extractor_follows_the_checker(listed, monkeypatch):
    monkeypatch.setattr(v3, "_azure_ready", lambda: False)
    ext, chk, _ = v3.resolve_models("gpt5mini")
    assert ext.provider == chk.provider == "openrouter"


def test_04_no_checker_listed_stops(monkeypatch):
    monkeypatch.setattr(cl.OpenRouter, "models", lambda self: LISTED[:2])
    monkeypatch.setattr(v3, "_azure_ready", lambda: False)
    with pytest.raises(SystemExit):
        v3.resolve_models("opus")


def test_05_reasoning_effort_sent_without_temperature(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-test-not-real")
    seen = []

    def handler(req):
        seen.append(json.loads(req.content))
        return httpx.Response(200, json={"choices": [{"message": {"content": "{}"}, "finish_reason": "stop"}],
                                         "usage": {"prompt_tokens": 1, "completion_tokens": 1, "cost": 0.0}})
    o = cl.OpenRouter(transport=httpx.MockTransport(handler))
    o.chat("openai/gpt-5-mini", [{"role": "user", "content": "x"}], None, 100, "high")
    o.chat("anthropic/claude-opus-4.5", [{"role": "user", "content": "x"}], None, 100)
    assert seen[0]["reasoning"] == {"effort": "high"} and "temperature" not in seen[0]
    assert seen[1]["temperature"] == 0 and "reasoning" not in seen[1]
