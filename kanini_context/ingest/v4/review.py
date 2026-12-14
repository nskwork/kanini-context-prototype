"""Step 7 of v4: one HTML review page per drafted document.

    python -m kanini_context.ingest.v4.review DRAFT.json [--out FILE.html]

  top        the "not drafted" list: cue hits and set-aside groups and items, with their words
  per rule   left: the source nodes with their heading chain, the cited words highlighted
             middle: the rule as one plain sentence, and 3 or 4 boundary patients with the rule's answers
             right: only what is flagged and why (a failed check, or a proven counterexample)
A random 10% of the clear rules is marked "sample: check anyway", so the share of errors on clear rules is measured.
Drafts stay review.status "draft" with no approver; approval stays with curation/approve.py.
"""
from __future__ import annotations

import argparse
import html
import json
import sys
from pathlib import Path

from kanini_context.eval import golden
from kanini_context.ingest.v4 import breaker

CSS = """
:root{--bg:#fbfbf9;--fg:#1d1d1b;--mute:#6b6b66;--line:#deded8;--card:#fff;--hl:#fff1a8;--flag:#b3261e;--flagbg:#fdecea;
--ok:#1e6b3a;--okbg:#e8f4ec;--samp:#7a4b00;--sampbg:#fff4e0}
@media (prefers-color-scheme:dark){:root{--bg:#161615;--fg:#ecece7;--mute:#a3a39c;--line:#34342f;--card:#1f1f1d;--hl:#5c4f00;
--flag:#ff8a80;--flagbg:#3a1714;--ok:#8fd6a6;--okbg:#132a1b;--samp:#ffcc80;--sampbg:#3a2a0d}}
body{font:14px/1.5 system-ui,Segoe UI,sans-serif;background:var(--bg);color:var(--fg);margin:0;padding:16px}
h1{font-size:20px;margin:0 0 4px} h2{font-size:16px;margin:24px 0 8px} .mute{color:var(--mute)}
.card{background:var(--card);border:1px solid var(--line);border-radius:8px;margin:12px 0;padding:12px}
.grid{display:grid;grid-template-columns:1.2fr 1fr 1fr;gap:12px}
@media (max-width:900px){.grid{grid-template-columns:1fr}}
mark{background:var(--hl);color:inherit} .node{margin:4px 0;padding:4px 6px;border-left:3px solid var(--line)}
.flag{background:var(--flagbg);color:var(--flag);border-radius:6px;padding:6px 8px;margin:4px 0}
.clear{background:var(--okbg);color:var(--ok);border-radius:6px;padding:6px 8px}
.sample{background:var(--sampbg);color:var(--samp);border-radius:6px;padding:4px 8px;display:inline-block;margin:4px 0}
table{border-collapse:collapse;width:100%} td,th{border-bottom:1px solid var(--line);padding:4px;text-align:left;vertical-align:top}
code{font-size:12px} .key{font-weight:600}
"""


def _e(x) -> str:
    return html.escape(str(x if x is not None else ""))


def highlighted(text: str, spans: list[dict]) -> str:
    marks = sorted({(s["start"], s["end"]) for s in spans if s.get("end", 0) > s.get("start", 0)})
    out, at = [], 0
    for a, b in marks:
        if a < at:
            continue
        out.append(_e(text[at:a]))
        out.append(f"<mark>{_e(text[a:b])}</mark>")
        at = b
    out.append(_e(text[at:]))
    return "".join(out)


def boundary_patients(rule: dict, k: int = 4) -> list[tuple[dict, str]]:
    """Up to k patients around the rule's thresholds with different answers (golden.patients, golden.decide)."""
    out, seen = [], set()
    try:
        ps = golden.patients([rule])
    except Exception:
        ps = [dict(golden.BASE_FACTS)]
    for p in ps:
        try:
            a = golden.decide(rule, p)
        except Exception as ex:
            a = f"error: {ex!r}"
        diff = {kk: v for kk, v in p.items() if golden.BASE_FACTS.get(kk) != v}
        key = (a, json.dumps(sorted(diff)))
        if a in {x[1] for x in out} and len(out) >= 2:
            continue
        if key in seen:
            continue
        seen.add(key)
        out.append((diff, a))
        if len(out) >= k:
            break
    return out


def rule_card(rule: dict, rv: dict) -> str:
    flags = rv.get("flags") or []
    src = []
    for n in rv.get("nodes") or []:
        spans = [s for s in rv.get("spans") or [] if s.get("unit") == n["id"]]
        src.append(f"<div class='node'><div class='mute'>{_e(' > '.join(n.get('headings') or []))} "
                   f"<code>[{_e(n['id'])}] p.{_e(n.get('page'))}</code></div>{highlighted(n['text'], spans)}</div>")
    pts = "".join(f"<tr><td><code>{_e(json.dumps(d) if d else 'defaults')}</code></td><td>{_e(a)}</td></tr>"
                  for d, a in boundary_patients(rule))
    right = "".join(f"<div class='flag'><span class='key'>{_e(f.get('layer'))}</span>: {_e(f.get('message'))}</div>"
                    for f in flags) or "<div class='clear'>No flag: every check passed and no counterexample was proven.</div>"
    sample = "<div class='sample'>sample: check anyway</div>" if rv.get("sample") else ""
    return (f"<div class='card'><div><span class='key'>{_e(rule['rule_key'])}</span> "
            f"<span class='mute'>{_e(rule['rule_kind'])}, subject {_e(json.dumps(rule.get('subject')))}</span> {sample}</div>"
            f"<div class='grid'><div><h3 class='mute'>Source</h3>{''.join(src)}</div>"
            f"<div><h3 class='mute'>The rule</h3><p>{_e(breaker.sentence(rule))}</p>"
            f"<table><tr><th>Patient (changes from defaults)</th><th>Rule answers</th></tr>{pts}</table></div>"
            f"<div><h3 class='mute'>Flagged</h3>{right}</div></div></div>")


def render(d: dict) -> str:
    rv = d.get("review") or {}
    title = d.get("source_id") or "CMS program screen"
    nd = rv.get("not_drafted") or []
    nd_rows = "".join(f"<tr><td><code>{_e(x.get('node') or x.get('group') or x.get('code'))}</code></td>"
                      f"<td>{_e(x.get('page'))}</td><td>{_e(x.get('reason'))}</td><td>{_e((x.get('text') or '')[:300])}</td></tr>"
                      for x in nd)
    ff = "".join(f"<div class='flag'><span class='key'>{_e(f.get('layer'))}</span>"
                 f"{(' (' + _e(f.get('field')) + ')') if f.get('field') else ''}: {_e(f.get('message'))}</div>"
                 for f in rv.get("file_flags") or [])
    cards = []
    for e in d.get("programs", [d]):
        for r in e.get("rules") or []:
            cards.append(rule_card(r, (rv.get("rule_reviews") or {}).get(r["rule_key"], {})))
    progs = ""
    for e in d.get("programs") or []:
        pr = (rv.get("program_reviews") or {}).get(e["authority"]["key"], {})
        progs += (f"<div class='card'><span class='key'>{_e(e['authority']['key'])}</span> {_e(e['authority'].get('title'))}"
                  f"<div class='mute'>{_e(json.dumps(e.get('bindings')))}; from {_e(e.get('edition', {}).get('valid_from'))}</div>"
                  + "".join(f"<div class='flag'>{_e(f['message'])}</div>" for f in pr.get("flags") or []) + "</div>")
    n_rules = len(cards)
    clear = len(rv.get("rules_clear") or [])
    return (f"<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
            f"<title>Review {_e(title)}</title><style>{CSS}</style></head><body>"
            f"<h1>Draft review: {_e(title)}</h1><div class='mute'>Pipeline v4, run {_e(rv.get('run_id'))}; status draft, no "
            f"approver. {n_rules} rules, {clear} clear, {n_rules - clear} flagged.</div>"
            f"<h2>Not drafted ({len(nd)})</h2><table><tr><th>Node</th><th>Page</th><th>Why</th><th>Words</th></tr>{nd_rows}</table>"
            f"<h2>File flags ({len(rv.get('file_flags') or [])})</h2>{ff or '<div class=mute>None</div>'}"
            + (f"<h2>Programs</h2>{progs}" if progs else "")
            + f"<h2>Rules</h2>{''.join(cards) or '<div class=mute>No rule drafted</div>'}</body></html>")


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("draft")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    d = json.loads(Path(a.draft).read_text(encoding="utf-8"))
    out = Path(a.out) if a.out else Path(a.draft).with_suffix(".review.html")
    out.write_text(render(d), encoding="utf-8")
    print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
