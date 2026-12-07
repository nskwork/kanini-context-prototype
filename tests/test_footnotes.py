"""Table footnotes attached to the rows that reference them (pdftext.page_with_footnotes), for the ingestion agent's
input only. Synthetic words for the logic; the saved UHC copy where it is present."""
from __future__ import annotations

import pytest

from kanini_context.curation import pdftext
from kanini_context.curation.pdftext import attach_footnotes, footnote_definitions


def w(text, x0, top, width=None):
    return {"text": text, "x0": x0, "x1": x0 + (width or 6 * len(text)), "top": top}


# Two columns: a table row on the right references "J0897*"; the footnote sits in the left column, beside other text.
WORDS = [
    w("Cancer", 20, 100), w("supportive", 70, 100), w("J0897*", 400, 100), w("J1442", 450, 100),
    w("*Codes", 224, 225), w("J0897", 270, 225), w("also", 306, 225), w("J1456", 354, 225),
    w("require", 224, 238), w("prior", 270, 238), w("J2468", 354, 238),
    w("authorization.", 224, 251), w("Colony", 354, 251),
    w("Unrelated", 224, 300), w("text", 290, 300),   # after a wide line gap: not part of the footnote
]


def test_definition_is_read_in_its_own_column():
    [d] = footnote_definitions(WORDS)
    assert d["marker"] == "*" and d["text"] == "Codes J0897 also require prior authorization."


def test_reference_gets_the_footnote_and_others_do_not():
    text = "Cancer supportive J0897* J1442\nOther row J1442"
    out = attach_footnotes(text, footnote_definitions(WORDS)).split("\n")
    assert out[0].endswith("[footnote: Codes J0897 also require prior authorization.]")
    assert out[1] == "Other row J1442"


def test_shared_marker_goes_to_the_footnote_naming_the_code():
    defs = [{"marker": "*", "text": "Code 38232 will only require prior authorization for an oncology diagnosis.", "top": 176},
            {"marker": "*", "text": "For unclassified code C9301 and J3490, prior authorization is required for Amtagvi", "top": 241}]
    out = attach_footnotes("38215 38232* 44137\nC9301* J3490*", defs).split("\n")
    assert "38232 will only" in out[0] and "C9301" not in out[0]
    assert "unclassified code C9301" in out[1] and out[1].count("[footnote:") == 1


def test_marker_without_a_definition_is_left_alone():
    assert attach_footnotes("I12.9* I13.0*", []) == "I12.9* I13.0*"


def test_the_quote_check_text_is_unchanged():
    """pages() stays as extracted, so quotes are still checked against the document's own text."""
    f = "UHC-MA-PA-requirements-2026-10-01.pdf"
    if not (pdftext.RAW / f).exists():
        pytest.skip("saved UHC copy not present")
    before = pdftext.pages(f)[6]
    with_notes = pdftext.page_with_footnotes(f, 7)
    assert pdftext.pages(f)[6] == before and "[footnote:" not in before
    assert "J0897* J1442* J1447* [footnote: Codes J0897, J1442, J1447, J9332, Q5108, Q5110, Q5111, Q5122 and Q5125 also " \
           "require prior authorization for non-oncology diagnosis (DX)." in with_notes
