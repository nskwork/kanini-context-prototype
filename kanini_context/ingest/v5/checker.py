"""The v5 checker call: v4's checker prompt (breaker.messages) with the field guide lines the extractor gets (seven from 15 December 2026)
(guides.text), so the checker applies the same approval policy. The proof gate and the answer format are v4's.
Added 15 December 2026."""
from __future__ import annotations

from kanini_context.ingest.v4 import breaker
from kanini_context.ingest.v4 import tree as tr
from kanini_context.ingest.v5 import guides

POLICY = ("## Approval policy\nThe approver reads rules by the field guide below; the drafter follows the same guide. "
          "A difference between the rule and the document that the guide settles is not a finding.\n")


def messages(t: tr.Tree, rule: dict, nids: list[str]) -> tuple[list[dict], set[str]]:
    msgs, shown = breaker.messages(t, rule, nids)
    msgs = [dict(m) for m in msgs]
    msgs[-1]["content"] = msgs[-1]["content"] + "\n\n" + POLICY + guides.text()
    return msgs, shown


def ask(t: tr.Tree, rule: dict, nids: list[str], call, model) -> dict:
    from kanini_context.ingest.v4.client import parse_json
    msgs, shown = messages(t, rule, nids)
    raw = call.chat(model, msgs, breaker.schema() if model.id.startswith("openai/") else None, "break")
    try:
        ans = parse_json(raw)
    except Exception as ex:
        return {"findings": [], "error": f"unreadable answer: {ex}", "shown": sorted(shown), "sentence": breaker.sentence(rule)}
    return {"findings": [f for f in ans.get("findings") or [] if isinstance(f, dict)], "shown": sorted(shown),
            "sentence": breaker.sentence(rule)}
