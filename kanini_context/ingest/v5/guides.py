"""The v5 field guides, worded by the project owner, each from an approval decision: lines 1 to 6 on 14 December 2026
(from the committed approved files), line 7 on 15 December 2026 (from the decision on A56462 sec_text/p_45). The
extractor and the checker get the same lines. Nothing else goes in the guide."""
from __future__ import annotations

GUIDES = [
    ("No stated request type means both phases; \"prior to the administration of [drug]\" alone does not make an item "
     "initial-only.",
     "A58982-record: all six items \"both\"; L39237-record and A56462-record items \"both\""),
    ("A patient group named in a section heading applies to every rule under that heading, unless the rule's own words "
     "say otherwise.",
     "A58982-record and A56462-record carry dialysis status \"none\" though their quotes do not mention dialysis"),
    ("Name the tool as the route; the portal that holds it and a menu choice inside it are not routes. Phone, fax, mail "
     "and electronic transactions remain separate routes.",
     "UHC PA list, J1439 and the cancer drugs rule: route \"Prior Authorization and Notification tool, phone\""),
    ("When a document gives one requirement for a lab value at the start of therapy and another at continuation, write "
     "two tests of the same element, one per phase.",
     "L39237-record: ferritin and TSAT on file at initial, limits at continuation"),
    ("A list of conditions to be considered, ruled out or documented is one documentation item, not a rule per "
     "condition.",
     "A58982-record: one item for other causes of anemia; L39237 and L34356: no rule for the list"),
    ("A rule's edition is the source document's own date; keys follow the approved key form for that document type.",
     "cms-pa-programs: edition 2025-09-16 for the statistics document's programs; keys CMS-PA-, CMS-RCD-, CMS-PPA-"),
    ("A sentence that says the record must justify or support exceeding a limit, or a dose change, is a documentation "
     "note. It is not a threshold the patient must meet.",
     "A56462 sec_text/p_45, decided 15 December 2026: \"Hgb above 12\" drafted as a patient threshold is wrong; the "
     "text says aiming above it must be justified in the record. Consistent with L39237-record, which holds \"delayed "
     "reductions or reductions of less than 25% must be justified\" as a note, not a test"),
]


def text() -> str:
    return "## Field guide (how the approver reads these fields)\n" + "\n".join(
        f"{i}. {g}" for i, (g, _) in enumerate(GUIDES, 1))
