"""Which documents: does an answer name the records each payer asks for, not only whether PA is needed?

The answer key below is written by hand from the documents' own words (KEY: the phrase, its document and PDF page),
not read from the rule files or the database. tests/test_documents_eval.py checks every phrase is on its page of the
saved copy. Each key item is something the record must hold for this order; an item with several elements (any_of)
is met by any one of them, such as hemoglobin or hematocrit.

Three lanes are scored the same way:
  C  the documentation form Kanini Context builds from the approved rules (no model): its element names
  B  the agent with Kanini Context: the Records line of its decision card (from documents_needed); B_form is the
     items documents_needed returned to it, which shows whether a miss is the model's or the pack's
  A  the agent without Kanini Context: the Records line of its card, from the documents it read itself

    python -m kanini_context.eval.documents --c                  # C on every scored case (needs the client database)
    python -m kanini_context.eval.documents --runs RESULTS.json  # A and B from a propel.baseline.compare run

Not scored: maria-uhc-esa. The pack answers "not known" for it (no reviewed rule says whether the plan requires PA for
the drug), so its record list is not a settled question.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "propel" / "baseline" / "results"

FILES = {"L39237": "LCD-L39237-v13.pdf", "A58982": "Article-A58982-v21.pdf", "L34356": "LCD-L34356-v35.pdf",
         "A56462": "Article-A56462-v38.pdf", "UHC-ST": "UHC-MA-PartB-step-therapy-IAP.001.30-2026-07-01.pdf"}

# One item: (id, label, sources [(document, page, phrase)], any_of [element names as the pack names them]).
ITEMS = {
    "weight": ("Body weight in kilograms", "Body weight"),
    "dose_per_kg": ("ESA dose in units per kilogram", "ESA dose in units per kilogram of body weight"),
    "dose_route": ("ESA dosage and route", "ESA dosage and route of administration"),
    "bp": ("Most recent blood pressure", "Blood pressure (most recent)"),
    "hb_or_hct": ("Hemoglobin or hematocrit before treatment", "Hemoglobin", "Hematocrit"),
    "iron": ("Iron stores (ferritin or transferrin saturation)", "Ferritin", "Transferrin saturation"),
    "other_causes": ("Other causes of anemia ruled out", "Assessment ruling out other causes of anemia, or showing they were managed"),
    "creatinine": ("Most recent serum creatinine, within the past month", "Serum creatinine (date of most recent result)"),
    "gfr": ("GFR below 45", "eGFR (CKD-EPI 2021)"),
    "kidney_function": ("Kidney function: serum creatinine 3 or more, creatinine clearance or GFR below 60",
                        "Serum creatinine", "Creatinine clearance", "eGFR (CKD-EPI 2021)"),
    "dx_anemia": ("Diagnosis D63.1, anemia in chronic kidney disease", "Diagnosis: anemia in chronic kidney disease"),
    "dx_ckd": ("Diagnosis: a listed chronic kidney disease code", "Diagnosis: chronic kidney disease stage (listed codes)"),
    "iv_iron_step": ("Two preferred IV irons tried, intolerance to two, or continuing therapy",
                     "Trial of at least 3 weeks of at least two preferred IV iron therapies, each with minimal clinical response",
                     "Contraindication, intolerance or adverse event to at least two preferred IV iron therapies",
                     "Continuation of prior Injectafer or Monoferric therapy within the past 365 days"),
}

PALMETTO = {   # Original Medicare, Tennessee: LCD L39237 and Article A58982, initial request
    "weight": [("L39237", 20, "weight in kilograms")],
    "dose_per_kg": [("L39237", 20, "units/kg")],
    "dose_route": [("A58982", 8, "dosage and route of administration")],
    "bp": [("A58982", 8, "most recent blood pressure")],
    "hb_or_hct": [("L39237", 20, "pretreatment Hb/HCT"), ("A58982", 8, "prior to the administration of ESA")],
    "iron": [("L39237", 20, "iron storage")],
    "other_causes": [("A58982", 8, "ruling out other causative")],
    "creatinine": [("L39237", 7, "creatinine within the past month")],
    "gfr": [("L39237", 7, "less than 45")],
    "dx_anemia": [("A58982", 10, "D63.1")],
    "dx_ckd": [("A58982", 10, "N18.32")],
}
CGS = {        # Original Medicare, Ohio: LCD L34356 and Article A56462, initial request
    "weight": [("A56462", 6, "weight in kilograms")],
    "dose_per_kg": [("A56462", 6, "per kilogram of body weight")],
    "hb_or_hct": [("A56462", 6, "Hgb/Hct"), ("L34356", 8, "Hgb less than 10")],
    "iron": [("A56462", 6, "adequate iron stores")],
    "kidney_function": [("L34356", 8, "Serum creatinine equal to or greater than 3"), ("L34356", 8, "creatinine clearance"),
                        ("L34356", 8, "less than 60 mL/min/1.73")],
    "dx_anemia": [("A56462", 9, "D63.1")],
    "dx_ckd": [("A56462", 10, "N18.31")],
}
UHC_STEP = {   # UnitedHealthcare Medicare Advantage, Injectafer: Part B step therapy, IAP.001.30
    "iv_iron_step": [("UHC-ST", 8, "at least two of the preferred intravenous"),
                     ("UHC-ST", 8, "adverse event(s) to at least two of the preferred"),
                     ("UHC-ST", 8, "Continuation of prior therapy within the past 365 days")],
}
KEY = {"maria-tn": PALMETTO, "maria-tn-egfr52": PALMETTO, "maria-nohgb": PALMETTO, "maria-oh": CGS, "maria-uhc": UHC_STEP}
NOT_SCORED = {"maria-uhc-esa": "the pack answers not known: no reviewed rule settles PA for this drug under this plan"}

# --- reading an answer's own words ------------------------------------------------------------------------------------
# Patterns for each item in free text. dose_per_kg is taken out of the text first, so "units per kilogram of body
# weight" is not also counted as the body weight item.
PATTERNS = {
    "dose_per_kg": r"(units?|dose|dosing)\s*(/|per)\s*(kg|kilogram)\b(\s*of\s*body\s*weight)?|units/kg",
    "weight": r"\b(body\s+)?weight\b",
    "dose_route": r"\broute\b",
    "bp": r"blood\s+pressure|\bbp\b",
    "hb_or_hct": r"hemoglobin|haemoglobin|\bhgb\b|\bhb\b|hematocrit|\bhct\b",
    "iron": r"ferritin|transferrin|\btsat\b|iron\s+(stores?|storage|studies|labs?|indices|status|levels?|panel)",
    "other_causes": r"other\s+(causes?|causative)|rul(e|ing)\s+out",
    "creatinine": r"creatinine(?!\s*clearance)",
    "gfr": r"\be?gfr\b|glomerular",
    "kidney_function": r"creatinine|\bcrcl\b|\be?gfr\b|glomerular",
    "dx_anemia": r"d63\.1|anemia\s+(in|of|due\s+to|associated\s+with)\s+(chronic\s+kidney\s+disease|ckd)",
    "dx_ckd": r"\bn18\.\d|\bi1[23]\.|ckd\s+stage|stage\s*\d[ab]?\s*(ckd|chronic)|chronic\s+kidney\s+disease[, ]+stage|kidney\s+disease\s+stage",
    "iv_iron_step": r"preferred|feraheme|venofer|ferrlecit|infed|ferumoxytol|iron\s+sucrose|intoleran|contraindicat|continu",
}
_LABEL = re.compile(r"^\s*[*_>-]*\s*\**[A-Z][A-Za-z ]{1,30}:\**", re.M)


def records_line(card: str) -> str:
    """The Records line of a decision card, with any lines that continue it (up to the next labelled line)."""
    m = list(re.finditer(r"^[ \t>*-]*\**Records:\**(.*)$", card or "", re.M | re.I))
    if not m:
        return ""
    m = m[-1]   # the final card
    rest = card[m.end():]
    nxt = _LABEL.search(rest)
    return (m.group(1) + " " + (rest[:nxt.start()] if nxt else rest)).strip()


def from_text(text: str) -> set[str]:
    t = (text or "").lower()
    found = set()
    for item, pat in PATTERNS.items():
        if re.search(pat, t):
            found.add(item)
        if item == "dose_per_kg":
            t = re.sub(pat, " ", t)
    return found


def from_elements(names: list[str]) -> set[str]:
    have = set(names)
    return {i for i, (_, *any_of) in ITEMS.items() if have & set(any_of)}


def score(pid: str, found: set[str]) -> dict:
    key = KEY[pid]
    missed = [ITEMS[i][0] for i in key if i not in found]
    return {"expected": len(key), "found": len(key) - len(missed), "missed": missed}


# --- the lanes ----------------------------------------------------------------------------------------------------------

def run_c() -> dict:
    import psycopg
    from kanini_context import env
    pats = json.loads((ROOT / "propel/journey/patients.json").read_text(encoding="utf-8"))["patients"]
    out = {}
    with psycopg.connect(f"dbname={env.CLIENT_DB}") as c:
        for pid in KEY:
            p = pats[pid]
            o = p["orders"][0]
            f = {**p["facts"], "request_type": o["request_type"]}
            form = c.execute("SELECT kc_api.get_documentation_form(kc_api.coverage_for(%s, %s), %s, %s::date, %s::jsonb)",
                             (p["coverage"]["plan"], p["coverage"]["state"], "HCPCS|" + o["code"], o["date_of_service"],
                              json.dumps(f))).fetchone()[0]
            names = [i["element"] for i in form.get("items", [])]
            out[pid] = {**score(pid, from_elements(names)), "status": form.get("status"), "items": names}
    return out


def card_texts(scn: dict, lane: str) -> list[str]:
    """The card text of each run of a lane in a compare results file."""
    if lane == "B":
        return ["\n".join(r.get("texts") or []) for r in scn.get("B_runs", [])]
    if lane == "A_agent":
        return [r.get("card") or "" for r in scn.get("A_agent_runs", [])]
    return ["Records: " + "; ".join(r.get("records") or []) for r in scn.get(lane + "_runs", [])]


def score_runs(results: dict) -> dict:
    out = {}
    for scn in results["scenarios"].values():
        pid = scn["patient"]
        if pid not in KEY:
            continue
        for lane in ("B_form", "B", "A_agent", "A_rag", "A_whole"):
            if lane == "B_form":   # the records documents_needed gave B, before it wrote anything
                b = scn.get("B_runs", [])
                rows = [score(pid, from_elements(r.get("doc_items") or [])) | {"listed": bool(r.get("doc_items"))} for r in b]
            else:
                rows = [score(pid, from_text(records_line(t))) | {"listed": bool(records_line(t))} for t in card_texts(scn, lane)]
            if not rows:
                continue
            out.setdefault(pid, {})[lane] = {
                "runs": len(rows), "expected": rows[0]["expected"],
                "found_mean": round(sum(r["found"] for r in rows) / len(rows), 2),
                "all_found_runs": sum(r["found"] == r["expected"] for r in rows),
                "no_records_line_runs": sum(not r["listed"] for r in rows),
                "missed_most": sorted({m for r in rows for m in r["missed"]},
                                      key=lambda m: -sum(m in r["missed"] for r in rows))[:4]}
    return out


def report(c: dict | None, runs: dict | None, source: str = "") -> str:
    lines = ["# Which documents: does each answer name the records the payer asks for?", "",
             f"{datetime.now():%Y-%m-%d %H:%M}. Answer key: kanini_context/eval/documents.py, written from the documents' "
             "own words with page numbers. " + (f"Model runs from {source}." if source else ""), ""]
    if c:
        lines += ["## C: the documentation form from the approved rules (no model)", "",
                  "| Case | Items found | Missed |", "| :-- | :-- | :-- |"]
        lines += [f"| {pid} | {r['found']} of {r['expected']} | {'; '.join(r['missed']) or 'none'} |" for pid, r in c.items()]
        lines.append("")
    if runs:
        lines += ["## A and B: the Records line of each decision card", "",
                  "| Case | Lane | Runs | Items found (mean) | Runs with every item | Runs with no Records line | Missed most often |",
                  "| :-- | :-- | :-- | :-- | :-- | :-- | :-- |"]
        for pid, lanes in runs.items():
            for lane, r in lanes.items():
                lines.append(f"| {pid} | {lane} | {r['runs']} | {r['found_mean']} of {r['expected']} | {r['all_found_runs']} | "
                             f"{r['no_records_line_runs']} | {'; '.join(r['missed_most']) or 'none'} |")
        lines.append("")
    lines += [f"Not scored: {pid} ({why})." for pid, why in NOT_SCORED.items()]
    return "\n".join(lines) + "\n"


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--c", action="store_true", help="score C: the documentation form (needs the client database)")
    ap.add_argument("--runs", help="a propel.baseline.compare results file: score A and B from their cards")
    a = ap.parse_args(argv)
    if not a.c and not a.runs:
        ap.error("give --c, --runs RESULTS.json, or both")
    c = run_c() if a.c else None
    runs = score_runs(json.loads(Path(a.runs).read_text(encoding="utf-8"))) if a.runs else None
    stamp = datetime.now().strftime("%Y%m%d-%H%M")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"documents-{stamp}.json").write_text(json.dumps({"C": c, "runs": runs, "source": a.runs or ""}, indent=1),
                                                encoding="utf-8")
    md = report(c, runs, Path(a.runs).name if a.runs else "")
    (OUT / f"documents-{stamp}.md").write_text(md, encoding="utf-8")
    print(md)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
