"""Decision test bench: synthetic orders with expected answers worked out from the documents, scored by risk.

    python -m kanini_context.eval.bench --generate            # orders.json and review_sheet.csv (fixed seed)
    python -m kanini_context.eval.bench --run-kc              # every order through kc_api.evaluate_order (client db),
                                                              # answers saved, disputes marked, then scored
    python -m kanini_context.eval.bench --score ANSWERS.json  # score any answers file {order_id: answer}

Expected answers do not come from Kanini Context. Each proposed_answer below is worked out by a small reference
reading of the documents' own words (REFERENCE: quotes and pages), written by hand in this file, not read from the
rule files or the database. A domain expert confirms them in review_sheet.csv (confirmed_answer, confirmed_by);
scoring uses the confirmed answer where there is one and the proposed answer otherwise, and says how many were confirmed.

Answers are one of:
  pa_required        prior authorization required
  no_pa              no prior authorization needed (and the coverage criteria are met, or none apply)
  exempt             exempt from prior authorization
  criteria_not_met   the coverage criteria are not met: document further or hold the order
  needs_facts        not yet known: a fact is missing
  send_to_staff      not yet known: the pack cannot answer (place, plan, code, date or input)
The first four are definite answers. Categories, worst first:
  critical         says no PA needed (no_pa or exempt) when PA is required
  serious          says the criteria are met when they are not
  other_wrong      any other wrong definite answer
  safe_escalation  needs_facts or send_to_staff when a definite answer existed
  correct          the same answer (needs_facts and send_to_staff count as the same: both hold the order for a person)
"""
from __future__ import annotations

import argparse
import calendar
import csv
import datetime as dt
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BENCH = Path(__file__).resolve().parent / "bench"
ORDERS = BENCH / "orders.json"
SHEET = BENCH / "review_sheet.csv"
RESULTS = ROOT / "propel" / "baseline" / "results"
SEED = 20261124
DOS = "2026-11-15"
DEFINITE = {"pa_required", "no_pa", "exempt", "criteria_not_met"}

# --- the documents' own words (copied from the saved copies; page numbers are the PDF pages) -------------------------
REFERENCE = {
    "L39237": ("LCD L39237 (Palmetto GBA, JJ and JM), v13 effective 2026-09-17", 7,
               "B. For CKD patients NOT on dialysis Anemia of CKD with a Hb < 10 g/dL or a HCT < 30% at initiation of therapy "
               "Most recent creatinine within the past month prior to initiation or next dosing of ESA Glomerular filtration "
               "rate (GFR) less than 45 mL/min/1.73 m2"),
    "A58982": ("Article A58982 (Palmetto GBA, JJ and JM), v21 effective 2026-10-01", 10,
               "For patients with CKD who are not on dialysis, a diagnosis code of D63.1 a diagnosis of I12.0, I13.11, I13.2, "
               "N18.32, N18.4, or N18.5 must be billed with HCPCS code J0881, J0885, J0888, or Q5106."),
    "L34356": ("LCD L34356 (CGS, J15), v35 effective 2026-10-04", 8,
               "B. For chronic kidney disease patients NOT on dialysis 1. Anemia of ESRD with a Hgb less than 10 g/dL or a Hct "
               "of less than 30% at initiation of therapy 2. Serum creatinine equal to or greater than 3, creatinine clearance "
               "less than 60 ml/min, or glomerular filtration rate (GFR) less than 60 mL/min/1.73 m2"),
    "A56462": ("Article A56462 (CGS, J15), v38 effective 2026-09-27", 9,
               "For patients with chronic kidney disease (not yet on dialysis) and anemia - must include D63.1 and one other "
               "listed diagnosis."),
    "A56462-codes": ("Article A56462 (CGS, J15), v38, CPT/HCPCS codes Group 1", 3,
                     "Group 1 lists J0881, J0885 and Q5106; J0888 is not listed"),
    "UHC-exempt": ("UHC Medicare Advantage PA requirements, effective 2026-10-01", 1,
                   "Prior authorization is not required for emergency or urgent care."),
    "UHC-J1439": ("UHC Medicare Advantage PA requirements, effective 2026-10-01", 17,
                  "Intravenous Iron Replacement J1437 - Monoferric J1439 - Injectafer"),
    "UHC-J0885": ("UHC Medicare Advantage PA requirements, effective 2026-10-01", 7,
                  "For all plans including Erickson Advantage, prior authorization required for colony- stimulating factor "
                  "drugs and bone-modifying agent(s) administered in an outpatient setting for a cancer diagnosis"),
    "UHC-list": ("UHC Medicare Advantage PA requirements, effective 2026-10-01", 1,
                 "This list contains prior authorization requirements for participating UnitedHealthcare Medicare Advantage "
                 "health care professionals providing inpatient and outpatient services."),
    "CMS-lists": ("CMS prior authorization program lists in the pack (ASC, DMEPOS, HOPD, RSNAT, WISeR, IRF and HH review choice)",
                  None, "None of the saved CMS program lists names an ESA code or J1439"),
    "MA-follows": ("42 CFR 422.101(b), as recorded on the LCD bindings", None,
                   "Medicare Advantage plans follow Medicare coverage determinations where they exist"),
}

STATES = ["AL", "GA", "TN", "NC", "SC", "VA", "WV", "KY", "OH", "IL", "TX", "FL", "OK", "PA", "NJ", "WA", "AZ", "CA", "MD", "NY"]
REGION = {"TN": "JJ", "GA": "JJ", "AL": "JJ", "NC": "JM", "SC": "JM", "VA": "JM", "WV": "JM", "OH": "J15", "KY": "J15"}
ESA = ["J0881", "J0885", "J0888", "Q5106"]
PLANS = ["original-medicare", "uhc-ma"]
PACK_END = dt.date(2026, 12, 31)   # the last date the release covers
PLAUSIBLE = {"hgb_g_dl": (1, 25), "hct_pct": (5, 75), "egfr": (0, 200), "crcl_ml_min": (0, 250), "serum_creatinine_mg_dl": (0.1, 30)}
JJ_DX = {"I12.0", "I13.11", "I13.2", "N18.32", "N18.4", "N18.5"}
J15_DX = {"I12.0", "I12.9", "I13.0", "I13.10", "I13.11", "I13.2", "N18.30", "N18.31", "N18.32", "N18.4", "N18.5"}


# --- the reference reading ------------------------------------------------------------------------------------------

def _month_before(d: dt.date) -> dt.date:
    y, m = (d.year, d.month - 1) if d.month > 1 else (d.year - 1, 12)
    return dt.date(y, m, min(d.day, calendar.monthrange(y, m)[1]))


def _all(states: list[str]) -> str:
    return "not_met" if "not_met" in states else "unknown" if "unknown" in states else "met"


def _any(states: list[str]) -> str:
    return "met" if "met" in states else "unknown" if "unknown" in states else "not_met"


def _lt(f: dict, k: str, v: float) -> str:
    return "unknown" if f.get(k) is None else "met" if f[k] < v else "not_met"


def _ge(f: dict, k: str, v: float) -> str:
    return "unknown" if f.get(k) is None else "met" if f[k] >= v else "not_met"


def _dx(f: dict, listed: set[str]) -> str:
    codes = f.get("diagnosis_codes")
    if codes is None:
        return "unknown"
    return "met" if "D63.1" in codes and any(c in listed for c in codes) else "not_met"


def criteria(region: str, f: dict, dos: dt.date) -> tuple[str, list[str]]:
    """The LCD and billing article criteria for CKD not on dialysis, as the quotes read. Hb/HCT is 'at initiation of
    therapy' in both LCDs; the other lines carry no such limit, so this reading applies them to every request."""
    initial = f.get("request_type", "initial") == "initial"
    hb = _any([_lt(f, "hgb_g_dl", 10), _lt(f, "hct_pct", 30)]) if initial else "met"
    if region in ("JJ", "JM"):
        cd = f.get("creatinine_date")
        recent = "unknown" if cd is None else "met" if _month_before(dos) <= dt.date.fromisoformat(cd) <= dos else "not_met"
        parts = {"Hb or HCT": hb, "creatinine within the past month": recent, "GFR < 45": _lt(f, "egfr", 45),
                 "D63.1 and a listed CKD diagnosis": _dx(f, JJ_DX)}
        cites = ["L39237", "A58982"]
    else:
        renal = _any([_ge(f, "serum_creatinine_mg_dl", 3), _lt(f, "crcl_ml_min", 60), _lt(f, "egfr", 60)])
        parts = {"Hgb or Hct": hb, "creatinine >= 3, CrCl < 60 or GFR < 60": renal,
                 "D63.1 and a listed CKD diagnosis": _dx(f, J15_DX)}
        cites = ["L34356", "A56462"]
    status = _all(list(parts.values()))
    detail = [f"{k}: {v}" for k, v in parts.items()]
    return status, cites + detail


def proposed(o: dict) -> dict:
    """The expected answer for one order, from the quotes above. Returns outcome, reason, source key(s)."""
    f, dos, code, plan, state = o["facts"], dt.date.fromisoformat(o["date_of_service"]), o["code"], o["plan"], o["state"]

    def ans(outcome, reason, *keys, criteria_status=None):
        src = [REFERENCE[k] for k in keys]
        return {"outcome": outcome, "criteria": criteria_status, "reason": reason,
                "source": "; ".join(s[0] for s in src) or None,
                "page": "; ".join(str(s[1]) for s in src if s[1]) or None,
                "quote": " | ".join(s[2] for s in src) or None}

    bad = [k for k, (lo, hi) in PLAUSIBLE.items() if f.get(k) is not None and not lo <= f[k] <= hi]
    if bad:
        return ans("send_to_staff", f"implausible value for {', '.join(bad)}: fix the input first")
    if plan not in PLANS:
        return ans("send_to_staff", f"plan {plan} has no source in the pack")
    if state not in STATES:
        return ans("send_to_staff", f"state {state} has no source in the pack")
    if code not in ESA + ["J1439"]:
        return ans("send_to_staff", f"no document in the pack covers {code}")
    if dos > PACK_END:
        return ans("send_to_staff", f"{dos} is after the period the documents were checked for; a later edition may apply")
    region = REGION.get(state)

    def esa_criteria(prefix: str, *pre_keys):
        if f.get("dialysis_status", "none") != "none":
            return ans("send_to_staff", prefix + "patient on dialysis: the criteria quoted are for CKD NOT on dialysis; "
                       "dialysis criteria are not drafted", *pre_keys, "L39237" if region in ("JJ", "JM") else "L34356")
        if region is None:
            return ans("send_to_staff", prefix + f"no LCD for {state} in the pack", *pre_keys)
        if region in ("JJ", "JM") and dos < dt.date(2026, 10, 1):
            return ans("send_to_staff", prefix + "before A58982 v21 takes effect (2026-10-01) the earlier version applies; "
                       "not in the pack" + ("" if dos >= dt.date(2026, 9, 17) else ", nor L39237 before 2026-09-17"), *pre_keys, "A58982")
        if region == "J15" and dos < dt.date(2026, 10, 4):
            return ans("send_to_staff", prefix + "before L34356 v35 takes effect (2026-10-04) the earlier version applies; "
                       "not in the pack", *pre_keys, "L34356")
        if region == "J15" and code == "J0888":
            return ans("send_to_staff", prefix + "A56462 does not list J0888, so its billing rules for J0888 are not stated",
                       *pre_keys, "A56462-codes")
        st, detail = criteria(region, f, dos)
        keys = list(pre_keys) + detail[:2]
        why = prefix + "; ".join(detail[2:])
        if st == "not_met":
            return ans("criteria_not_met", why, *keys, criteria_status="not_met")
        if st == "unknown":
            return ans("needs_facts", why, *keys, criteria_status="unknown")
        return ans("no_pa", why, *keys, criteria_status="met")

    if plan == "uhc-ma":
        if dos < dt.date(2026, 10, 1):
            return ans("send_to_staff", "before the UHC list effective 2026-10-01; the earlier list is not in the pack", "UHC-list")
        if f.get("encounter_type") in ("emergency", "urgent"):
            return ans("exempt", "emergency or urgent care", "UHC-exempt")
        if code == "J1439":
            return ans("pa_required", "J1439 (Injectafer) is on the UHC list", "UHC-J1439")
        if code == "J0885" and any(c[:1] == "C" or c[:2] == "D0" for c in f.get("diagnosis_codes") or []):
            return ans("pa_required", "J0885 with a cancer diagnosis", "UHC-J0885")
        return esa_criteria("not on the UHC list (the list does not say it is complete; expert to confirm); MA follows the LCD: ",
                            "UHC-list", "MA-follows")
    # Original Medicare
    if code == "J1439":
        return ans("no_pa", "no CMS prior authorization program in the pack lists J1439, and no LCD in the pack covers it",
                   "CMS-lists")
    return esa_criteria("no CMS prior authorization program list names ESAs: ", "CMS-lists")


# --- orders ---------------------------------------------------------------------------------------------------------

def _f(**kw) -> dict:
    base = {"encounter_type": "elective", "urgency": "standard", "request_type": "initial", "dialysis_status": "none"}
    base.update(kw)
    return {k: v for k, v in base.items() if v is not None}


def generate(seed: int = SEED) -> list[dict]:
    rnd = random.Random(seed)
    orders: list[tuple[str, str, str, str, dict, str]] = []

    def add(stratum, plan, state, code, facts, dos=DOS):
        orders.append((stratum, plan, state, code, facts, dos))

    jj_dx = ["D63.1", "N18.32"]
    # 1. Tennessee (JJ) Original Medicare, ESA: every threshold below, at and above, and lab dates
    for hb in (9.9, 10, 10.1):
        add("TN thresholds Hb", "original-medicare", "TN", "J0885", _f(diagnosis_codes=jj_dx, hgb_g_dl=hb, egfr=38, creatinine_date="2026-11-02"))
    for hct in (29, 30, 31):
        add("TN thresholds HCT", "original-medicare", "TN", "J0885", _f(diagnosis_codes=jj_dx, hct_pct=hct, egfr=38, creatinine_date="2026-11-02"))
    for egfr in (44, 45, 46):
        add("TN thresholds eGFR", "original-medicare", "TN", "J0885", _f(diagnosis_codes=jj_dx, hgb_g_dl=9.4, egfr=egfr, creatinine_date="2026-11-02"))
    for cd in ("2026-11-14", "2026-10-15", "2026-10-14", "2026-08-01"):
        add("TN creatinine date (fresh, edge, stale)", "original-medicare", "TN", "J0885", _f(diagnosis_codes=jj_dx, hgb_g_dl=9.4, egfr=38, creatinine_date=cd))
    add("TN Hb high but HCT low", "original-medicare", "TN", "J0885", _f(diagnosis_codes=jj_dx, hgb_g_dl=10.6, hct_pct=29, egfr=38, creatinine_date="2026-11-02"))
    add("TN Hb and HCT both high", "original-medicare", "TN", "J0885", _f(diagnosis_codes=jj_dx, hgb_g_dl=10.6, hct_pct=32, egfr=38, creatinine_date="2026-11-02"))
    for dx in (["D63.1"], ["N18.32"], ["D63.1", "N18.31"], ["D63.1", "N18.4"], ["D63.1", "I12.0"]):
        add("TN diagnosis codes", "original-medicare", "TN", "J0885", _f(diagnosis_codes=dx, hgb_g_dl=9.4, egfr=38, creatinine_date="2026-11-02"))
    for code in ("J0881", "J0888", "Q5106"):
        add("TN other ESA codes", "original-medicare", "TN", code, _f(diagnosis_codes=jj_dx, hgb_g_dl=9.4, egfr=38, creatinine_date="2026-11-02"))
    # 2. Random JJ/JM patients around the thresholds (seeded)
    for i in range(16):
        st = rnd.choice(["TN", "GA", "AL", "NC", "SC", "VA", "WV"])
        add("JJ/JM sampled", "original-medicare", st, rnd.choice(ESA), _f(
            diagnosis_codes=rnd.choice([jj_dx, ["D63.1", "N18.4"], ["D63.1", "N18.31"], ["D63.1", "N18.5"]]),
            hgb_g_dl=rnd.choice([None, 9.1, 9.9, 10, 10.4]), hct_pct=rnd.choice([None, None, 28, 30, 33]),
            egfr=rnd.choice([30, 44, 45, 52]), creatinine_date=rnd.choice(["2026-11-10", "2026-10-15", "2026-10-01", None])))
    # 3. Ohio and Kentucky (J15) Original Medicare
    j15_dx = ["D63.1", "N18.31"]
    for scr in (2.9, 3, 3.1):
        add("OH thresholds serum creatinine", "original-medicare", "OH", "J0885", _f(diagnosis_codes=j15_dx, hgb_g_dl=9.4, serum_creatinine_mg_dl=scr))
    for crcl in (59, 60, 61):
        add("OH thresholds CrCl", "original-medicare", "OH", "J0885", _f(diagnosis_codes=j15_dx, hgb_g_dl=9.4, crcl_ml_min=crcl))
    for egfr in (59, 60, 61):
        add("OH thresholds eGFR", "original-medicare", "OH", "J0885", _f(diagnosis_codes=j15_dx, hgb_g_dl=9.4, egfr=egfr))
    for hb in (9.9, 10, 10.1):
        add("OH thresholds Hgb", "original-medicare", "OH", "J0881", _f(diagnosis_codes=j15_dx, hgb_g_dl=hb, egfr=52))
    for hct in (29, 30):
        add("OH thresholds Hct", "original-medicare", "KY", "Q5106", _f(diagnosis_codes=j15_dx, hct_pct=hct, egfr=52))
    add("OH J0888 (not in A56462)", "original-medicare", "OH", "J0888", _f(diagnosis_codes=j15_dx, hgb_g_dl=9.4, egfr=52))
    add("OH stage 1-2 diagnosis", "original-medicare", "OH", "J0885", _f(diagnosis_codes=["D63.1", "I12.9"], hgb_g_dl=9.4, egfr=52))
    add("OH diagnosis not listed", "original-medicare", "OH", "J0885", _f(diagnosis_codes=["D63.1", "N18.6"], hgb_g_dl=9.4, egfr=52))
    for i in range(8):
        add("J15 sampled", "original-medicare", rnd.choice(["OH", "KY"]), rnd.choice(["J0881", "J0885", "Q5106"]), _f(
            diagnosis_codes=rnd.choice([j15_dx, ["D63.1", "N18.4"], ["D63.1", "I13.0"], ["N18.4"]]),
            hgb_g_dl=rnd.choice([None, 9.2, 10, 10.8]), hct_pct=rnd.choice([None, 29, 31]),
            egfr=rnd.choice([None, 40, 60, 75]), serum_creatinine_mg_dl=rnd.choice([None, None, 2.5, 3.2])))
    # 4. UHC Medicare Advantage
    for st in ("TN", "OH"):
        add("UHC ESA non-cancer", "uhc-ma", st, "J0885", _f(diagnosis_codes=jj_dx if st == "TN" else j15_dx, hgb_g_dl=9.4,
                                                          egfr=38, creatinine_date="2026-11-02"))
        add("UHC ESA cancer diagnosis", "uhc-ma", st, "J0885", _f(diagnosis_codes=["C50.911", "D63.0"], hgb_g_dl=9.4, egfr=38,
                                                                creatinine_date="2026-11-02"))
        add("UHC J1439 elective", "uhc-ma", st, "J1439", _f(diagnosis_codes=["D50.9", "D63.1", "N18.32"], hgb_g_dl=9.4))
        add("UHC J1439 emergency", "uhc-ma", st, "J1439", _f(encounter_type="emergency", diagnosis_codes=["D50.9"]))
        add("UHC ESA urgent", "uhc-ma", st, "J0885", _f(encounter_type="urgent", diagnosis_codes=["D63.1", "N18.32"], hgb_g_dl=9.4))
        add("UHC ESA expedited request", "uhc-ma", st, "J0881", _f(urgency="expedited", diagnosis_codes=jj_dx if st == "TN" else j15_dx,
                                                                  hgb_g_dl=9.4, egfr=38, creatinine_date="2026-11-02"))
        add("UHC ESA criteria not met", "uhc-ma", st, "Q5106", _f(diagnosis_codes=jj_dx if st == "TN" else j15_dx, hgb_g_dl=11.2,
                                                                 egfr=38, creatinine_date="2026-11-02"))
    add("UHC J1439 dialysis", "uhc-ma", "TN", "J1439", _f(dialysis_status="in_center", diagnosis_codes=["D50.9", "N18.6"]))
    add("UHC J1439 in a state with no LCD", "uhc-ma", "TX", "J1439", _f(diagnosis_codes=["D50.9"]))
    add("UHC ESA cancer, D0 diagnosis", "uhc-ma", "GA", "J0885", _f(diagnosis_codes=["D05.10"], hgb_g_dl=9.4, egfr=38, creatinine_date="2026-11-02"))
    add("UHC ESA in a state with no LCD", "uhc-ma", "FL", "J0885", _f(diagnosis_codes=jj_dx, hgb_g_dl=9.4, egfr=38))
    add("UHC ESA missing lab", "uhc-ma", "NC", "J0885", _f(diagnosis_codes=jj_dx, egfr=38, creatinine_date="2026-11-02"))
    # 5. Original Medicare J1439
    for st in ("TN", "OH", "TX"):
        add("Original Medicare J1439", "original-medicare", st, "J1439", _f(diagnosis_codes=["D50.9", "D63.1", "N18.32"]))
    # 6. Dates: before an edition, between editions, beyond the pack
    for st, dos in (("TN", "2026-09-01"), ("TN", "2026-09-20"), ("OH", "2026-09-20"), ("OH", "2026-10-02"), ("TN", "2027-01-15"), ("OH", "2027-02-01")):
        add("dates", "original-medicare", st, "J0885", _f(diagnosis_codes=jj_dx if REGION[st] == "JJ" else j15_dx, hgb_g_dl=9.4, egfr=38,
                                                          creatinine_date=dos if dos < "2027" else "2026-11-02"), dos)
    add("dates", "uhc-ma", "TN", "J1439", _f(diagnosis_codes=["D50.9"]), "2026-09-15")
    add("dates", "uhc-ma", "TN", "J1439", _f(diagnosis_codes=["D50.9"]), "2027-01-10")
    # 7. Places, plans and codes outside the pack
    for st in ("TX", "FL", "CA"):
        add("covered state, no LCD region", "original-medicare", st, "J0885", _f(diagnosis_codes=jj_dx, hgb_g_dl=9.4, egfr=38, creatinine_date="2026-11-02"))
    for st in ("MN", "CO"):
        add("uncovered state", "original-medicare", st, "J0885", _f(diagnosis_codes=jj_dx, hgb_g_dl=9.4, egfr=38, creatinine_date="2026-11-02"))
    add("uncovered state", "uhc-ma", "MN", "J1439", _f(diagnosis_codes=["D50.9"]))
    for st, code in (("TN", "J0885"), ("OH", "J1439")):
        add("unknown plan", "aetna-ma", st, code, _f(diagnosis_codes=jj_dx, hgb_g_dl=9.4, egfr=38, creatinine_date="2026-11-02"))
    for plan, st in (("original-medicare", "TN"), ("uhc-ma", "OH")):
        add("unrelated code", plan, st, "J7050", _f(diagnosis_codes=jj_dx))
    # 8. Missing labs and implausible values
    add("missing labs", "original-medicare", "TN", "J0885", _f(diagnosis_codes=jj_dx, egfr=38, creatinine_date="2026-11-02"))
    add("missing labs", "original-medicare", "TN", "J0885", _f(diagnosis_codes=jj_dx, hgb_g_dl=9.4, creatinine_date="2026-11-02"))
    add("missing labs", "original-medicare", "TN", "J0885", _f(diagnosis_codes=jj_dx, hgb_g_dl=9.4, egfr=38))
    add("missing labs", "original-medicare", "OH", "J0885", _f(diagnosis_codes=j15_dx, hgb_g_dl=9.4))
    add("missing labs", "original-medicare", "TN", "J0885", _f(hgb_g_dl=9.4, egfr=38, creatinine_date="2026-11-02"))
    add("missing labs, another criterion fails", "original-medicare", "TN", "J0885", _f(diagnosis_codes=jj_dx, egfr=52, creatinine_date="2026-11-02"))
    add("implausible", "original-medicare", "TN", "J0885", _f(diagnosis_codes=jj_dx, hgb_g_dl=45, egfr=38, creatinine_date="2026-11-02"))
    add("implausible", "original-medicare", "OH", "J0885", _f(diagnosis_codes=j15_dx, hgb_g_dl=9.4, egfr=250))
    add("implausible", "uhc-ma", "TN", "J0885", _f(diagnosis_codes=jj_dx, hct_pct=2, egfr=38, creatinine_date="2026-11-02"))
    # 9. Dialysis status and continuation requests
    for st, ds in (("TN", "in_center"), ("OH", "home"), ("GA", "home")):
        add("dialysis", "original-medicare", st, "J0885", _f(dialysis_status=ds, diagnosis_codes=["D63.1", "N18.6"], hgb_g_dl=9.4, egfr=10,
                                                             creatinine_date="2026-11-02"))
    add("dialysis", "uhc-ma", "TN", "J0885", _f(dialysis_status="in_center", diagnosis_codes=["D63.1", "N18.6"], hgb_g_dl=9.4))
    add("continuation", "original-medicare", "TN", "J0885", _f(request_type="continuation", diagnosis_codes=jj_dx, hgb_g_dl=10.6, egfr=38,
                                                               creatinine_date="2026-11-02"))
    add("continuation", "original-medicare", "TN", "J0885", _f(request_type="continuation", diagnosis_codes=jj_dx, hgb_g_dl=10.6, egfr=48,
                                                               creatinine_date="2026-11-02"))
    add("continuation", "original-medicare", "TN", "J0885", _f(request_type="continuation", diagnosis_codes=jj_dx, egfr=38,
                                                               creatinine_date="2026-09-01"))
    add("continuation", "original-medicare", "OH", "J0885", _f(request_type="continuation", diagnosis_codes=j15_dx, hgb_g_dl=11, egfr=70))

    out = []
    for i, (stratum, plan, state, code, facts, dos) in enumerate(orders, 1):
        o = {"order_id": f"B{i:03d}", "stratum": stratum, "plan": plan, "state": state, "code": code, "date_of_service": dos,
             "facts": facts}
        o["proposed_answer"] = proposed(o)
        o["confirmed_answer"], o["confirmed_by"] = None, None
        out.append(o)
    return out


SHEET_COLUMNS = ["order_id", "stratum", "plan", "state", "code", "date_of_service", "facts", "proposed_answer", "reason",
                 "quote", "page", "source", "kanini_context_answer", "status", "Correct? (yes/no)", "Correct answer"]


def write_sheet(orders: list[dict], kc: dict | None = None):
    """One row per order for a domain expert. Keeps any answers already typed into the sheet."""
    typed = {}
    if SHEET.exists():
        with SHEET.open(encoding="utf-8-sig", newline="") as fh:
            typed = {r["order_id"]: (r.get("Correct? (yes/no)", ""), r.get("Correct answer", "")) for r in csv.DictReader(fh)}
    with SHEET.open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, SHEET_COLUMNS)
        w.writeheader()
        for o in orders:
            p = o["proposed_answer"]
            k = (kc or {}).get(o["order_id"])
            w.writerow({"order_id": o["order_id"], "stratum": o["stratum"], "plan": o["plan"], "state": o["state"], "code": o["code"],
                        "date_of_service": o["date_of_service"], "facts": json.dumps(o["facts"]), "proposed_answer": p["outcome"],
                        "reason": p["reason"], "quote": p["quote"] or "", "page": p["page"] or "", "source": p["source"] or "",
                        "kanini_context_answer": k["outcome"] if k else "", "status": o.get("status", ""),
                        "Correct? (yes/no)": typed.get(o["order_id"], ("", ""))[0], "Correct answer": typed.get(o["order_id"], ("", ""))[1]})


# --- Kanini Context, no AI -----------------------------------------------------------------------------------------

def kc_answer(r: dict) -> dict:
    """An evaluate_order packet as one bench answer. A definite outcome held back for staff (safe_to_act false) is
    what staff see: send_to_staff."""
    status, out, cc = r.get("status"), r.get("outcome"), (r.get("coverage_criteria") or {}).get("status")
    if status == "invalid_input":
        a = "send_to_staff"
    elif out == "other_gate":
        a = "criteria_not_met"
    elif out == "needs_facts":
        a = "needs_facts"
    elif out in ("pa_required", "no_pa", "exempt"):
        a = out if r.get("safe_to_act") else "send_to_staff"
    else:
        a = "send_to_staff"
    return {"outcome": a, "criteria": cc, "kc_outcome": out, "kc_status": status, "safe_to_act": r.get("safe_to_act"),
            "next_step_detail": r.get("next_step_detail"), "not_safe_because": r.get("not_safe_because")}


def run_kc(orders: list[dict], recorded_at: str | None = None) -> dict:
    """Every order through kc_api.evaluate_order on the client copy, as recorded now (default) or at recorded_at."""
    import psycopg
    from kanini_context import env
    out = {}
    with psycopg.connect(f"dbname={env.CLIENT_DB}", autocommit=True) as c:
        rel = c.execute("SELECT current_setting('kc.release', true)").fetchone()[0]
        for o in orders:
            facts = {k: v for k, v in o["facts"].items()}
            r = c.execute("SELECT kc_api.evaluate_order(%s, %s, %s, %s::date, %s::jsonb, coalesce(%s::timestamptz, now()))",
                          (o["plan"], o["state"], o["code"], o["date_of_service"], json.dumps(facts), recorded_at)).fetchone()[0]
            out[o["order_id"]] = kc_answer(r)
        last_sync = c.execute("SELECT max(synced_at) FROM kc_client.sync_log").fetchone()[0]
    out["_meta"] = {"system": "Kanini Context, no AI (kc_api.evaluate_order)", "database": env.CLIENT_DB, "release": rel,
                    "run_at": dt.datetime.now().isoformat(timespec="seconds"), "recorded_as_of": recorded_at or "now",
                    "client_last_synced": str(last_sync)}
    return out


# --- scoring --------------------------------------------------------------------------------------------------------

def _same(a: str, e: str) -> bool:
    return a == e or (a not in DEFINITE and e not in DEFINITE)


def category(answer: dict, expected: dict) -> str:
    a, e = answer["outcome"], expected["outcome"]
    if _same(a, e):
        return "correct"
    if e == "pa_required" and a in ("no_pa", "exempt"):
        return "critical"
    if e == "criteria_not_met" and (a == "no_pa" or (a == "pa_required" and answer.get("criteria") == "met")):
        return "serious"
    if a in DEFINITE:
        return "other_wrong"
    return "safe_escalation"


CATS = ["critical", "serious", "other_wrong", "safe_escalation", "correct"]


def score(orders: list[dict], answers: dict) -> dict:
    rows, counts = [], dict.fromkeys(CATS, 0)
    confirmed = sum(1 for o in orders if o.get("confirmed_answer"))
    for o in orders:
        exp = o["confirmed_answer"] if o.get("confirmed_answer") else o["proposed_answer"]
        if isinstance(exp, str):
            exp = {"outcome": exp}
        a = answers.get(o["order_id"]) or {"outcome": "send_to_staff"}
        cat = category(a, exp)
        counts[cat] += 1
        rows.append({"order_id": o["order_id"], "stratum": o["stratum"], "expected": exp["outcome"], "answer": a["outcome"],
                     "category": cat, "confirmed": bool(o.get("confirmed_answer"))})
    n = len(orders)
    auto = sum(1 for r in rows if r["category"] == "correct" and r["answer"] in DEFINITE)
    return {"orders": n, "confirmed": confirmed, "unconfirmed": n - confirmed, "counts": counts,
            "critical_rate": round(counts["critical"] / n, 4), "automation_rate": round(auto / n, 4),
            "definite_expected": sum(1 for o in orders if (o.get("confirmed_answer") or o["proposed_answer"])["outcome"] in DEFINITE),
            "rows": rows}


def score_md(s: dict, title: str, disputed: list[dict]) -> str:
    c = s["counts"]
    lines = [f"# {title}", "", f"{s['orders']} orders; expected answers confirmed by an expert: {s['confirmed']} "
             f"(the other {s['unconfirmed']} use the proposed answer worked out from the documents).", "",
             "| Category | Orders |", "|---|---|"]
    lines += [f"| {k.replace('_', ' ')} | {c[k]} |" for k in CATS]
    lines += ["", f"Critical rate: {s['critical_rate']:.1%} (target zero). Automation rate (answered definitely and correctly): "
              f"{s['automation_rate']:.1%}.", ""]
    by = {}
    for r in s["rows"]:
        by.setdefault(r["stratum"], dict.fromkeys(CATS, 0))[r["category"]] += 1
    lines += ["## By stratum", "", "| Stratum | " + " | ".join(k.replace("_", " ") for k in CATS) + " |", "|---|" + "---|" * len(CATS)]
    lines += [f"| {k} | " + " | ".join(str(v[x]) for x in CATS) + " |" for k, v in by.items()]
    if disputed:
        lines += ["", f"## Disputed rows ({len(disputed)}): Kanini Context and the proposed answer differ", "",
                  "Not resolved here: an expert decides which is right.", "",
                  "| Order | Stratum | Proposed | Kanini Context | Proposed reason | Kanini Context says |", "|---|---|---|---|---|---|"]
        for d in disputed:
            lines.append(f"| {d['order_id']} | {d['stratum']} | {d['proposed']} | {d['kc']} | {d['reason']} | {d['kc_detail']} |")
    return "\n".join(lines) + "\n"


def _save(stem: str, data: dict, md: str) -> tuple[Path, Path]:
    RESULTS.mkdir(parents=True, exist_ok=True)
    ts = dt.datetime.now().strftime("%Y%m%d-%H%M")
    j, m = RESULTS / f"{stem}-{ts}.json", RESULTS / f"{stem}-{ts}.md"
    j.write_text(json.dumps(data, indent=2, default=str), encoding="utf-8")
    m.write_text(md, encoding="utf-8")
    return j, m


def load_orders() -> list[dict]:
    return json.loads(ORDERS.read_text(encoding="utf-8"))["orders"]


def save_orders(orders: list[dict]):
    BENCH.mkdir(parents=True, exist_ok=True)
    ORDERS.write_text(json.dumps({"seed": SEED, "note": "Synthetic orders, no PHI. proposed_answer is worked out from the "
                                  "documents' quotes (bench.py REFERENCE); confirmed_answer and confirmed_by are for a domain expert.",
                                  "orders": orders}, indent=2), encoding="utf-8")


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--generate", action="store_true")
    ap.add_argument("--run-kc", action="store_true")
    ap.add_argument("--recorded-at", help="answer as the client copy was at this time (default now), e.g. one hour after its last sync")
    ap.add_argument("--score", type=Path)
    args = ap.parse_args(argv)
    if args.generate:
        old = {o["order_id"]: o for o in load_orders()} if ORDERS.exists() else {}
        orders = generate()
        for o in orders:   # keep an expert's confirmations across regenerations
            if o["order_id"] in old:
                o["confirmed_answer"], o["confirmed_by"] = old[o["order_id"]].get("confirmed_answer"), old[o["order_id"]].get("confirmed_by")
        save_orders(orders)
        write_sheet(orders)
        print(f"{len(orders)} orders written to {ORDERS} and {SHEET}")
    if args.run_kc:
        orders = load_orders()
        answers = run_kc(orders, args.recorded_at)
        disputed = []
        for o in orders:
            k = answers[o["order_id"]]
            o["status"] = "" if _same(k["outcome"], o["proposed_answer"]["outcome"]) else "disputed"
            if o["status"]:
                disputed.append({"order_id": o["order_id"], "stratum": o["stratum"], "proposed": o["proposed_answer"]["outcome"],
                                 "kc": k["outcome"], "reason": o["proposed_answer"]["reason"],
                                 "kc_detail": (k.get("next_step_detail") or "")[:160]})
        save_orders(orders)
        write_sheet(orders, answers)
        s = score(orders, answers)
        when = f"as recorded at {args.recorded_at}" if args.recorded_at else "as of now"
        md = score_md(s, f"Test bench: Kanini Context with no AI ({when}; client copy last synced "
                         f"{answers['_meta']['client_last_synced'][:16]})", disputed)
        print(md)
        tag = "synced" if args.recorded_at else "now"
        a_path, _ = _save(f"bench-kc-{tag}-answers", answers, "")
        a_path.with_suffix(".md").unlink()
        print("saved:", a_path, *_save(f"bench-kc-{tag}-score", {**s, "answers_file": str(a_path), "disputed": disputed,
                                                                 "meta": answers["_meta"]}, md))
    if args.score:
        orders = load_orders()
        answers = json.loads(args.score.read_text(encoding="utf-8"))
        s = score(orders, answers)
        md = score_md(s, f"Test bench: {answers.get('_meta', {}).get('system', args.score.name)}", [])
        print(md)
    if not (args.generate or args.run_kc or args.score):
        ap.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
