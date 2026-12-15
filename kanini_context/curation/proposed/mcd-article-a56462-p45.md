# Proposal for review: two documentation notes in A56462-record

Prepared for the project owner on 15 December 2026, from the project owner's decision on the A56462 passage
sec_text/p_45. Nothing in `kanini_context/rules/` has been changed. Only the project owner decides, with approve.py.

## The passage

A56462, page 6, "Article Text", section heading "Not Applicable" (sec_text/p_45):

"Literature describes a significant increase in risk associated with Hct greater than 36 %. Prompt and judicious dose
adjustments are anticipated in response to reaching the target Hgb or Hct (delayed reductions or reductions of less
than 25% must be justified in the medical record). The medical record must support the necessity of a target Hgb
greater than 12 g/dL or Hct greater than 36 %."

## The decision it follows

The project owner's decision: a draft that turns "Hgb above 12" into a threshold the patient must meet is wrong. The
text says that aiming above that target must be justified in the medical record. A56462-record is incomplete without
the two statements.

L39237-record already holds the same kind of statement as a note, not a test. Its payload `applies_when` reads, in
part: "Not modelled as tests: any delayed reductions or reductions of less than 25% must be justified within the
medical record; ...".

## The change

A56462-record (kc:rule/esa-ckd-nd/A56462-record), payload `applies_when` only. Two notes are added after the
existing text:

"Not modelled as tests: delayed reductions or reductions of less than 25% must be justified in the medical record;
the medical record must support the necessity of a target Hgb greater than 12 g/dL or Hct greater than 36%"

No test, group, condition, quote, locator or other rule changes. Patient answers are unchanged, because notes are
not evaluated.

## Ready file

`kanini_context/curation/proposed/files/mcd-article-a56462-p45.json` is a complete copy of the approved
`kanini_context/rules/mcd-article-a56462.json` with only the change above. Its review block is the approved file's,
unchanged; approve.py writes the new approval. The automated rule checks (curation/checks.py) give the same result on
it as on the approved file: no findings.

To use it, the project owner copies it over `kanini_context/rules/mcd-article-a56462.json` and runs approve.py.

The earlier proposal `files/mcd-article-a56462.json` (the p_41 group, already approved) is left as it was.
