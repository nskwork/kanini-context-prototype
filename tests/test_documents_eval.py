"""Which documents: the answer key, the reading of an answer's Records line, and the rules lane (C)."""
from __future__ import annotations

import pytest

from kanini_context.curation import pdftext
from kanini_context.eval import documents as dm

DOS = "2026-11-15"


@pytest.mark.parametrize("pid", sorted(dm.KEY))
def test_01_every_key_phrase_is_on_its_page(pid):
    """The key is written from the documents: each phrase is on the cited page of the saved copy."""
    for item, srcs in dm.KEY[pid].items():
        assert item in dm.ITEMS
        for doc, page, phrase in srcs:
            f = dm.FILES[doc]
            if not (pdftext.RAW / f).exists():
                pytest.skip(f"saved copy {f} not present")
            text = pdftext.normalise(pdftext.pages(f)[page - 1]).lower()
            assert pdftext.normalise(phrase).lower() in text, f"{pid} {item}: {phrase!r} not on {doc} page {page}"


def test_02_records_line_with_continuation():
    card = ("Decision card · ord-001\nOutcome: No PA · safe to act\nRecords: Body weight; Hemoglobin below 10 g/dL;\n"
            "  ferritin or transferrin saturation\nRule: kc:rule/x (LCD L39237)")
    line = dm.records_line(card)
    assert line.startswith("Body weight") and "transferrin saturation" in line and "kc:rule" not in line
    found = dm.from_text(dm.records_line(card))
    assert {"weight", "hb_or_hct", "iron"} <= found and "dx_anemia" not in found


def test_03_dose_per_kilogram_is_not_also_body_weight():
    assert dm.from_text("ESA dose in units per kilogram of body weight") == {"dose_per_kg"}
    assert dm.from_text("weight in kg; dose in units/kg") == {"weight", "dose_per_kg"}


def test_04_the_pack_names_cover_the_key():
    """B's Records line carries the pack's element names: every key item is read from them."""
    names = [n for _, *any_of in dm.ITEMS.values() for n in any_of]
    assert dm.from_elements(names) == set(dm.ITEMS)
    for pid in dm.KEY:
        assert dm.score(pid, dm.from_text("; ".join(names)))["missed"] == []


def test_05_a_short_list_misses_items():
    r = dm.score("maria-tn", dm.from_text("Hemoglobin; eGFR"))
    assert r["expected"] == 11 and r["found"] == 2
    assert "Most recent blood pressure" in r["missed"] and "Other causes of anemia ruled out" in r["missed"]


def test_06_score_runs_reads_each_lane():
    results = {"scenarios": {"1": {
        "patient": "maria-oh",
        "B_runs": [{"texts": ["Outcome: No PA\nRecords: Body weight; Hemoglobin"], "doc_items": ["Body weight", "Ferritin"]}],
        "A_agent_runs": [{"card": "Outcome: No PA\nWhy: x"}],
        "A_rag_runs": [{"records": ["hemoglobin", "weight", "ferritin", "creatinine", "D63.1", "N18.31", "units/kg"]}]}}}
    out = dm.score_runs(results)["maria-oh"]
    assert out["B"]["found_mean"] == 2 and out["B_form"]["found_mean"] == 2
    assert out["A_agent"]["no_records_line_runs"] == 1 and out["A_agent"]["found_mean"] == 0
    assert out["A_rag"]["found_mean"] == 7 and out["A_rag"]["all_found_runs"] == 1


@pytest.mark.parametrize("pid", sorted(dm.KEY))
def test_07_the_rules_lane_names_every_key_item(kc, pid):
    """C: documents_needed (the documentation form from the approved rules) names every item the documents ask for."""
    import json
    from pathlib import Path
    p = json.loads((Path(dm.ROOT) / "propel/journey/patients.json").read_text(encoding="utf-8"))["patients"][pid]
    o = p["orders"][0]
    out = kc("documents_needed", plan=p["coverage"]["plan"], state=p["coverage"]["state"], code=o["code"],
             date_of_service=DOS, facts={**p["facts"], "request_type": o["request_type"]})
    names = [i["element"] for i in out["items"]]
    assert dm.score(pid, dm.from_elements(names))["missed"] == []


def test_08_one_line_per_record(kc):
    """Body weight is asked for by both L39237 and A58982; the form lists it once."""
    out = kc("documents_needed", plan="original-medicare", state="TN", code="J0885", date_of_service=DOS,
             facts={"dialysis_status": "none", "request_type": "initial"})
    names = [i["element"] for i in out["items"]]
    assert names.count("Body weight") == 1 and len(names) == len(set(names))


def test_09_plan_not_in_pack(kc):
    out = kc("documents_needed", plan="no-such-plan", state="TN", code="J0885", date_of_service=DOS, facts={})
    assert out["status"] in ("plan_or_state_not_in_pack", "invalid_input") and not out.get("items")
