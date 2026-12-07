"""Build data/research.js from the two research documents, so the dashboard shows
the documents' own words, tables and source numbers.

Usage: python tools/build_data.py <PA_DECISION_MAP.md> <PAYER_DOCUMENTATION.md>
"""
import json
import re
import sys
from pathlib import Path

DM = Path(sys.argv[1]).read_text(encoding="utf-8")
PD = Path(sys.argv[2]).read_text(encoding="utf-8")
OUT = Path(__file__).resolve().parent.parent / "data" / "research.js"


def section(text, start, end=None):
    i = text.index(start)
    j = text.index(end, i + len(start)) if end else len(text)
    return text[i + len(start):j]


def tables(block):
    """All markdown tables in a block, as lists of rows (first row = header)."""
    out, cur = [], []
    for line in block.splitlines():
        if line.startswith("|"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if all(re.fullmatch(r":?-+:?", c) for c in cells if c):
                continue
            cur.append(cells)
        elif cur:
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    return out


def sources(text):
    res = {}
    for line in section(text, "## Sources").splitlines():
        m = re.match(r"^(\d+)\. (.+)$", line)
        if not m:
            continue
        n, rest = int(m.group(1)), m.group(2).strip()
        url = ""
        um = re.search(r"(https?://\S+)$", rest)
        if um:
            url, rest = um.group(1), rest[: um.start()].strip()
        res[n] = {"title": rest.rstrip("."), "url": url, "notVerified": "not verified" in rest.lower()}
    return res


def mermaid(block):
    m = re.search(r"```mermaid\n(.*?)```", block, re.S)
    if not m:
        return None
    lanes, edges, lane = [], [], None
    clean = lambda t: re.sub(r"<br/>", " ", t).strip()
    for line in m.group(1).splitlines():
        t = line.strip()
        sg = re.match(r"subgraph (\w+)\[(.+)\]", t)
        if sg:
            lane = {"id": sg.group(1), "label": sg.group(2), "nodes": []}
            lanes.append(lane)
            continue
        if t == "end":
            lane = None
            continue
        if lane is not None:
            nd = re.match(r"(\w+)\[(.+)\]$", t)
            if nd:
                lane["nodes"].append({"id": nd.group(1), "label": clean(nd.group(2))})
            continue
        if "-->" in t:
            parts = re.split(r"(\s--\s[^>\-][^-]*?\s-->\s|\s-->\s)", " " + t + " ")
            ids = [x.strip() for x in parts[0::2]]
            labels = parts[1::2]
            for a, lab, b in zip(ids, labels, ids[1:]):
                lm = re.match(r"\s--\s(.+?)\s-->", lab)
                edges.append([a, b, lm.group(1) if lm else ""])
    return {"lanes": lanes, "edges": edges}


def numbered(block):
    return [re.sub(r"^\d+\.\s*", "", l).strip() for l in block.splitlines() if re.match(r"^\d+\.\s", l)]


def bullets(block):
    return [l[2:].strip() for l in block.splitlines() if l.startswith("- ")]


# ---------- decision map ----------
paths = []
heads = list(re.finditer(r"^### 2\.(\d) Path (\d): (.+)$", DM, re.M))
for k, h in enumerate(heads):
    end = heads[k + 1].start() if k + 1 < len(heads) else DM.index("## 3. Who does the work today")
    body = DM[h.end():end]
    when = re.search(r"\*\*When PA happens\.\*\*\s*(.+)", body)
    rows = [r for t in tables(body) for r in t[1:] if t[0][0] == "Step"]
    pm = re.search(r"\*\*Pain points\.\*\*\s*\n((?:\d+\..+\n?)+)", body)
    after = body[pm.end():] if pm else ""
    before = body[: body.index("**When PA happens.**")] if "**When PA happens.**" in body else ""
    pre_mermaid = body[: body.index("```mermaid")] if "```mermaid" in body else body
    extra = re.sub(r"```mermaid.*?```", "", body[body.index("```", body.index("```mermaid") + 3) + 3:] if "```mermaid" in body else "", flags=re.S)
    # paragraphs between the table and the pain points ("What sits in this path")
    mid = extra[: extra.index("**Pain points.**")] if "**Pain points.**" in extra else ""
    mid = "\n".join(l for l in mid.splitlines() if not l.startswith("|"))
    paths.append({
        "n": int(h.group(2)), "title": h.group(3).strip(),
        "intro": " ".join(l.strip() for l in before.strip().splitlines() if l.strip()),
        "when": when.group(1).strip() if when else "",
        "rows": [r[:3] for r in rows],
        "pains": numbered(pm.group(1)) if pm else [],
        "notes": [l.rstrip() for l in (mid + "\n" + after).splitlines() if l.strip()],
        "flow": mermaid(body),
    })

six = tables(section(DM, "### 1.4 The six paths in plain words", "### 1.5"))[0]
summary = [dict(zip(["path", "examples", "when", "pains", "who", "channel"], r)) for r in six[1:]]

who_block = section(DM, "## 3. Who does the work today", "## 4. Lookup")
who = []
for m in re.finditer(r"^### (3\.\d) (.+?)\n(.*?)(?=^### |\Z)", who_block, re.M | re.S):
    title = re.sub(r"\s*\(SME questions?[^)]*\)", "", m.group(2).strip())
    t = tables(m.group(3))
    who.append({"title": title, "items": bullets(m.group(3)), "table": t[0] if t else None})

lookup = tables(section(DM, "## 4. Lookup: setting and service to path", "## 5."))[0]
sec5 = section(DM, "## 5. Payer route and channel today", "### 5.1")
routes, channels = tables(sec5)[:2]
moreinfo = re.search(r"\*\*When the payer needs more information\.\*\*\s*(.+)", sec5).group(1).strip()
sec51 = section(DM, "### 5.1 Electronic PA today and from 2027", "## 6.")
epa = tables(sec51)[0]
sec6 = section(DM, "## 6. Service types", "## 7.")
service_intro = re.search(r"\*\*How regulators group services\.\*\*\s*(.+)", sec6).group(1).strip()
service_types = tables(sec6)[0]
benefit_note = re.search(r"\*\*Medical benefit or pharmacy benefit\.\*\*\s*(.+)", sec6)
sme = numbered(section(DM, "## 8. Questions for the subject-matter expert", "## 9."))
not_verified = bullets(section(DM, "## 10. Not verified", "## Sources"))
numbers = [l[4:].strip() for l in section(DM, "> **Today in numbers**", "## Contents").splitlines() if l.startswith("> - ")]
common = section(DM, "### 1.3 The decision flow: the common steps", "### 1.4")
common_table = tables(common)[0]
common_flow = re.search(r"```mermaid\n(.*?)```", common, re.S).group(1)
gather_note = re.search(r"\*\*Gather is where most of the pain sits\.\*\*\s*(.+)", common).group(1).strip()
why = section(DM, "### 1.1 Why six paths, not hundreds", "### 1.2")
tests = bullets(section(DM, "### 1.5 Testing the proposed six paths", "## 2."))

# ---------- payer documentation ----------
examples = []
ex = section(PD, "## 4. Worked examples, side by side", "### 4.5")
for m in re.finditer(r"^### (4\.\d) (.+?)\n(.*?)(?=^### |\Z)", ex, re.M | re.S):
    t = tables(m.group(3))
    shows = re.search(r"\*\*What it shows\.\*\*\s*(.+)", m.group(3))
    examples.append({"id": m.group(1), "title": m.group(2).strip(), "table": t[0] if t else None,
                     "shows": shows.group(1).strip() if shows else ""})
structured = tables(section(PD, "### 4.5 Structured data and free text", "## 5."))[0]
# row i of the 4.5 table belongs to worked example 4.(i+1); check the names agree
for ex, row in zip(examples, structured[1:]):
    key = row[0].lower().split()[-1]
    assert key in ex["title"].lower(), (row[0], ex["title"])
    ex["structured"] = row[1:3]
pattern = re.search(r"\*\*The pattern\.\*\*\s*(.+)", PD).group(1).strip()

data = {
    "status": "4 December 2026",
    "numbers": numbers,
    "why": why.strip(),
    "tests": tests,
    "gatherNote": gather_note,
    "commonTable": common_table,
    "commonFlow": common_flow,
    "summary": summary,
    "paths": paths,
    "who": who,
    "lookup": lookup,
    "routes": routes,
    "channels": channels,
    "moreInfo": moreinfo,
    "epa": epa,
    "serviceIntro": service_intro,
    "serviceTypes": service_types,
    "benefitNote": benefit_note.group(1).strip() if benefit_note else "",
    "sme": sme,
    "notVerified": not_verified,
    "sources": sources(DM),
    "payerdoc": {"examples": examples, "structured": structured, "pattern": pattern, "sources": sources(PD)},
}
text = ("/* Generated by tools/build_data.py from PA_DECISION_MAP.md and PAYER_DOCUMENTATION.md. Do not edit by hand. */\n"
        "window.PA_RESEARCH = " + json.dumps(data, ensure_ascii=False, indent=1) + ";\n")
OUT.write_text(text, encoding="utf-8")
print(f"{len(paths)} paths, {len(data['sources'])} sources, {len(examples)} worked examples, "
      f"{len(lookup) - 1} lookup rows, {len(sme)} SME questions -> {OUT}")
