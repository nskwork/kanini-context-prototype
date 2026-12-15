# Proposal for review: L34356 kidney-function tests apply to both phases

Prepared for the project owner on 15 December 2026, from the project owner's decision. Nothing in
`kanini_context/rules/` has been changed. Only the project owner decides, with approve.py.

## The passage

L34356, page 8, "Coverage Indications, Limitations, and/or Medical Necessity", under "ESAs are covered for the
following indications:".

- sec_ind/p_16: "B. For chronic kidney disease patients NOT on dialysis"
- sec_ind/list_5/li_1: "Anemia of ESRD with a Hgb less than 10 g/dL or a Hct of less than 30% at initiation of
  therapy"
- sec_ind/list_5/li_2: "Serum creatinine equal to or greater than 3, creatinine clearance less than 60 ml/min, or
  glomerular filtration rate (GFR) less than 60 mL/min/1.73 m2"

## The decision

The three kidney-function tests of item 2 become phase "both". The Hb and Hct tests of item 1 stay "initial" ("at
initiation of therapy").

The reason: item 2 states no phase, and section B has no continuation wording, so guide line 1 applies. This is the
same reading as the project owner's L39237 decision, where the GFR test was set to "both".

## The change

L34356 (kc:rule/esa-ckd-nd/L34356), requirement group 2, field `when` only:

| Element | Test | Before | After |
|---|---|---|---|
| LOINC|2160-0 serum creatinine | at least 3 mg/dL | initial | both |
| LOINC|2164-2 creatinine clearance | less than 60 mL/min | initial | both |
| LOINC|98979-8 eGFR | less than 60 mL/min/1.73 m2 | initial | both |

Nothing else changes: group 1 (Hb, Hct) stays "initial", and the logic, conditions, quote and locator are as they
were. Continuation requests now need one of the kidney tests to pass, so patient answers on continuation change.

## Ready file

`kanini_context/curation/proposed/files/mcd-lcd-l34356.json` is a complete copy of the approved
`kanini_context/rules/mcd-lcd-l34356.json` with only the change above. Its review block is the approved file's,
unchanged; approve.py writes the new approval. The automated rule checks (curation/checks.py) give the same result on
it as on the approved file: no findings.

To use it, the project owner copies it over `kanini_context/rules/mcd-lcd-l34356.json` and runs approve.py.

## split.json

The gold_disputed entry for L34356 is marked resolved with this reason, on the project owner's instruction. Its field
list is emptied, so the scorer no longer lists those fields as disputed, and the old list is kept as `fields_were`.
