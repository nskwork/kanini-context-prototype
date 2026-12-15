# Proposal for review: kidney function documentation in A56462-record (and A58982-record)

Prepared for the project owner. Nothing in `kanini_context/rules/` has been changed. Only the project owner decides,
with approve.py.

## A56462: one new item in A56462-record

**The passage.** A56462, page 6, "Article Text", under "Non-dialysis Patients" (sec_text/p_41):
"For chronic kidney disease (CKD) patients: documentation must include serum creatinine, creatinine clearance, or GFR."

**Today.** A56462-record has three requirement groups: (1) weight and ESA units per kilogram, all of; (2) Hb or HCT,
any of; (3) TSAT or ferritin, any of. No rule tests serum creatinine, creatinine clearance or GFR.

**The proposal.** A fourth group in A56462-record, not a separate rule:

- group 4, any of, both phases, each a "present" test: serum creatinine (LOINC|2160-0), creatinine clearance
  (LOINC|2164-2), eGFR (LOINC|98979-8);
- `quote_continued`: page 6, section "Non-dialysis Patients", the passage word for word.

The rule key, kind, conditions (dialysis status none), payload, locator and quote are unchanged.

## A58982: the same wording is not in A58982-record

A58982-record does not hold the matching wording today. A58982 page 10, "For CKD NOT on Dialysis with Modifier EC ESA
Claims:", item 1 (sec_text/list_12/li_1) reads "Serum creatinine and/or GFR". Neither A58982-dx nor A58982-record
holds it, and neither lists it as not modelled. So there is no existing pattern to copy. For the two files to be
consistent, a companion change is proposed:

- A58982-record, group 4, any of, both phases, "present": serum creatinine (LOINC|2160-0), eGFR (LOINC|98979-8);
- `quote_continued`: page 10, that section, "Serum creatinine and/or GFR".

The A58982 item sits in a list of claim requirements next to the billing items that A58982-dx leaves out as billing.
If the project owner reads that list as billing only, the A58982 change should be dropped and A56462 approved alone.

## Ready files

Both proposed files are complete copies of the approved files with only the change above:

- `kanini_context/curation/proposed/files/mcd-article-a56462.json`
- `kanini_context/curation/proposed/files/mcd-article-a58982.json`

The automated rule checks (curation/checks.py) give the same result on both as on the approved files: no errors, no
warnings. To use one, the project owner copies it over the file in `kanini_context/rules/` and runs approve.py.

## Scoring

After approval, v4 (dev-stab7, dev-stab6, held-1, held-2) and v5 (round 1 and round 2) are rescored on the nine
targets.
