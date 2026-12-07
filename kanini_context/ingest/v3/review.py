"""Part G: the approver's review sheet for one v3 draft, as one HTML file.

    python -m kanini_context.ingest.v3.review kanini_context/ingest/drafts/v3-<run>/<source>.json [--out sheet.html]

Flagged rules first. Each rule shows its read-back sentence, the source pieces with the spans the model pointed at
highlighted, each field with the words it came from, both cross-checks, and its flags. Then the file flags, and the
pieces set aside (not_drafted) with their labels. The sheet only shows; approval stays with curation/approve.py.
"""
from __future__ import annotations

import argparse
import html
import json
import sys
from pathlib import Path

from kanini_context.ingest.v3 import readback
from kanini_context.ingest.v3 import segment as seg

CSS = """
:root{--bg:#fff;--fg:#1d1d1f;--mute:#6b6b70;--line:#d9d9de;--flag:#b3261e;--flagbg:#fdecea;--ok:#1b6e3a;--okbg:#e8f5ec;--hl:#fff3b0}
@media (prefers-color-scheme:dark){:root{--bg:#18181a;--fg:#ececf0;--mute:#a0a0a8;--line:#36363c;--flag:#ff8a80;--flagbg:#3a1f1f;--ok:#8fd9a8;--okbg:#1d3326;--hl:#5a4b00}}
body{background:var(--bg);color:var(--fg);font:15px/1.5 system-ui,sans-serif;margin:0 auto;max-width:980px;padding:16px}
h1{font-size:22px}h2{font-size:18px;margin-top:32px;border-bottom:1px solid var(--line)}h3{font-size:16px;margin:0}
.rule{border:1px solid var(--line);border-radius:8px;padding:12px 14px;margin:14px 0}
.flagged{border-left:5px solid var(--flag)}.clear{border-left:5px solid var(--ok)}
.tag{display:inline-block;font-size:12px;padding:1px 7px;border-radius:10px;margin-right:6px}
.tag.f{background:var(--flagbg);color:var(--flag)}.tag.ok{background:var(--okbg);color:var(--ok)}
.src{background:rgba(127,127,127,.08);padding:8px 10px;border-radius:6px;font-size:14px;white-space:pre-wrap;overflow-wrap:anywhere}
mark{background:var(--hl);color:inherit;padding:0 1px}
table{border-collapse:collapse;width:100%;font-size:14px}td,th{border-bottom:1px solid var(--line);padding:4px 6px;text-align:left;vertical-align:top}
.mute{color:var(--mute);font-size:13px}ul.flags{margin:6px 0;padding-left:20px;color:var(--flag)}
"""


def _e(x) -> str:
    return html.escape(str(x))


def highlighted(text: str, spans: list[dict]) -> str:
    """The unit's text with every span the model pointed at marked."""
    marks = sorted({(s["start"], s["end"]) for s in spans}, key=lambda x: x[0])
    out, pos = [], 0
    for a, b in marks:
        if a < pos:
            a = pos
        if a >= b:
            continue
        out.append(_e(text[pos:a]))
        out.append(f"<mark>{_e(text[a:b])}</mark>")
        pos = b
    out.append(_e(text[pos:]))
    return "".join(out)


def source_block(doc: seg.Doc | None, rv: dict) -> str:
    if doc is None:
        return "<p class=mute>(source pieces not available)</p>"
    spans = rv.get("spans") or []
    parts = []
    for pid in (rv.get("context") or []) + (rv.get("pieces") or []):
        p = doc.units.get(pid)
        if not p:
            continue
        units = [p] + [a for a in p.get("attached") or [] if a["kind"] != "ref"]
        body = []
        for u in units:
            us = [s for s in spans if s.get("unit") == u["id"]]
            if u is p or us:
                prefix = "" if u is p else f"\n   + {u['kind']} {u['id']}: "
                body.append(prefix + highlighted(u["text"], us))
        ctx = " (context)" if pid in (rv.get("context") or []) else ""
        parts.append(f"<b>{_e(pid)}</b> <span class=mute>page {p['page']}{ctx}</span> {''.join(body)}")
    other = [s for s in spans if s.get("other")]
    for s in other:
        parts.append(f"<b>{_e(s['unit'])}</b> <span class=mute>another document</span> <mark>{_e(s['text'])}</mark>")
    return "<div class=src>" + "\n\n".join(parts) + "</div>"


def fields_table(rule: dict, rv: dict) -> str:
    rows = [("kind", rule["rule_kind"]), ("subject", json.dumps(rule["subject"])),
            ("conditions", json.dumps(rule.get("conditions") or [])), ("payload", json.dumps(rule["payload"], ensure_ascii=False))]
    for rq in rule.get("requirements") or []:
        rows.append((f"requirement (group {rq['group']}, {rq.get('logic')})", readback.test_words(rq)))
    rows.append(("locator", json.dumps(rule["locator"], ensure_ascii=False)))
    if rule.get("interpretation"):
        rows.append(("interpretation", rule["interpretation"]))
    words = "; ".join(f"“{s['text']}”" for s in rv.get("spans") or [])
    rows.append(("words pointed at", words))
    return "<table>" + "".join(f"<tr><th>{_e(k)}</th><td>{_e(v)}</td></tr>" for k, v in rows) + "</table>"


def cross_checks(rv: dict) -> str:
    out = []
    rb = rv.get("readback") or {}
    if rb:
        ok = rb.get("same_meaning") == "yes"
        out.append(f"<p><span class='tag {'ok' if ok else 'f'}'>read-back {_e(rb.get('same_meaning'))}</span>"
                   f"{_e(rb.get('differs') or '')}</p>")
    qz = rv.get("quiz") or {}
    if qz:
        dis = qz.get("disagree") or []
        out.append(f"<p><span class='tag {'f' if dis else 'ok'}'>quiz {qz.get('patients', 0) - len(dis)} of "
                   f"{qz.get('patients', 0)} agree</span></p>")
        if dis:
            out.append("<table><tr><th>patient</th><th>rule</th><th>text read alone</th></tr>" + "".join(
                f"<tr><td>{_e(json.dumps(d['facts']))}</td><td>{_e(d['rule_answer'])}</td><td>{_e(d['checker_answer'])}</td></tr>"
                for d in dis[:8]) + "</table>")
    sl = {k: v for k, v in (rv.get("second_label") or {}).items() if v and not v.get("agree")}
    if sl:
        out.append("<p class=mute>Second labeller disagrees: " + "; ".join(f"{_e(k)}: {_e(v['why'])}" for k, v in sl.items()) + "</p>")
    return "".join(out)


def rule_card(rule: dict, rv: dict, doc) -> str:
    flagged = bool(rv.get("flags"))
    head = (f"<h3>{_e(rule['rule_key'])}</h3><span class='tag {'f' if flagged else 'ok'}'>"
            f"{len(rv['flags']) if flagged else 'no'} flag{'s' if len(rv.get('flags') or []) != 1 else ''}</span>")
    flags = ("<ul class=flags>" + "".join(f"<li><b>{_e(f['layer'])}</b>: {_e(f['message'])}</li>" for f in rv["flags"]) + "</ul>") if flagged else ""
    notes = ("<p class=mute>" + "<br>".join(_e(n["message"]) for n in rv.get("notes") or []) + "</p>") if rv.get("notes") else ""
    return (f"<div class='rule {'flagged' if flagged else 'clear'}'>{head}<p><b>Read back:</b> {_e(readback.sentence(rule))}</p>"
            f"{flags}{source_block(doc, rv)}{fields_table(rule, rv)}{cross_checks(rv)}{notes}</div>")


def render(d: dict) -> str:
    rv = d.get("review") or {}
    entries = d.get("programs") or [d]
    sid = d.get("source_id") or (entries[0].get("source_id") if entries else "")
    try:
        doc = seg.segment(sid) if sid and "programs" not in d else None
    except Exception:
        doc = None
    rules = [r for e in entries for r in e.get("rules") or []]
    rr = rv.get("rule_reviews") or {}
    rules.sort(key=lambda r: (not (rr.get(r["rule_key"]) or {}).get("flags"), r["rule_key"]))
    title = sid if "programs" not in d else "CMS program screen"
    m = rv.get("models") or {}
    head = (f"<h1>Draft review: {_e(title)}</h1><p class=mute>Status {_e(rv.get('status'))}. Pipeline v3, run {_e(rv.get('run_id'))}. "
            f"Extractor {_e((m.get('extractor') or {}).get('model'))}; checker {_e((m.get('checker') or {}).get('model'))}. "
            f"Nothing here is approved: a person approves every rule with curation/approve.py.</p>")
    n_flag = sum(1 for r in rules if (rr.get(r["rule_key"]) or {}).get("flags"))
    summary = (f"<p>{len(rules)} rules drafted, {n_flag} flagged, {len(rules) - n_flag} clear. "
               f"{len(rv.get('file_flags') or [])} file flags. {len(rv.get('not_drafted') or [])} pieces set aside.</p>")
    body = [head, summary, "<h2>Rules (flagged first)</h2>"]
    body += [rule_card(r, rr.get(r["rule_key"]) or {"flags": [], "spans": []}, doc) for r in rules]
    if "programs" in d:
        body.append("<h2>Programs</h2><table><tr><th>key</th><th>title</th><th>places</th><th>from</th><th>list</th></tr>" + "".join(
            f"<tr><td>{_e(e['authority']['key'])}</td><td>{_e(e['authority']['title'])}</td>"
            f"<td>{_e(', '.join(b['jurisdiction'] for b in e['bindings']))}</td><td>{_e(e['edition'].get('valid_from'))}</td>"
            f"<td>{_e((e.get('list_quote') or {}).get('quote', '')[:200])}</td></tr>" for e in entries) + "</table>")
    ff = rv.get("file_flags") or []
    body.append("<h2>File flags</h2>" + ("<ul class=flags>" + "".join(
        f"<li><b>{_e(f['layer'])}</b>{(' (' + _e(f['field']) + ')') if f.get('field') else ''}: {_e(f['message'])}</li>" for f in ff)
        + "</ul>" if ff else "<p>None.</p>"))
    cov = rv.get("coverage")
    if cov:
        body.append(f"<h2>Label coverage</h2><p>{cov['pieces']} pieces: {cov['labelled_by_model']} labelled by the model, "
                    f"{cov['labelled_by_code']} by code, {len(cov['unlabelled'])} unlabelled. By type: "
                    f"{_e(', '.join(f'{k} {v}' for k, v in cov['by_type'].items()))}.</p>")
    nd = rv.get("not_drafted") or []
    body.append("<h2>Set aside (not drafted)</h2>" + ("<table><tr><th>piece</th><th>label</th><th>reason</th><th>text</th></tr>" + "".join(
        f"<tr><td>{_e(x.get('piece') or ', '.join(x.get('pieces') or []))}</td><td>{_e(x.get('type', ''))} / "
        f"{_e(', '.join(x.get('about') or []))}</td><td>{_e(x['reason'])}</td><td>{_e((x.get('text') or '')[:200])}</td></tr>"
        for x in nd) + "</table>" if nd else "<p>None.</p>"))
    return (f"<!doctype html><html lang=en><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
            f"<title>Draft review {_e(title)}</title><style>{CSS}</style></head><body>{''.join(body)}</body></html>")


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description="the v3 draft review sheet")
    ap.add_argument("draft")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    p = Path(a.draft)
    d = json.loads(p.read_text(encoding="utf-8"))
    if (d.get("review") or {}).get("pipeline") != "v3":
        print("not a v3 draft")
        return 1
    out = Path(a.out) if a.out else p.with_suffix(".review.html")
    out.write_text(render(d), encoding="utf-8")
    print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
