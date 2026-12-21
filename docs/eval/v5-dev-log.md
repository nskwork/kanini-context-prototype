# Ingestion agent v5: development log

Prepared by NANDHU S K.

v5 is built on branch ingest-v5 (from ingest-v4 at a2ee73b) in `kanini_context/ingest/v5/`. v4 is not changed and can
be rerun as frozen (`93149fd29d5c2a80`).

## Phase 0: diagnosis of the v4 drafts (14 December 2026, no model calls)

**What was read.** The saved v4 drafts of five runs on the frozen code: development stability runs 6 and 7, and the
three held-out runs. Each was compared again with `golden.compare` against the approved files as committed at
a2ee73b. The three v4 held-out documents are used up as tests and join the development set (task, Phase 1.1), so
their drafts and approved files are read here. Script: `kanini_context/eval/v5_diag0.py`. Output:
`propel/baseline/results/v5-diag0.json` and `v5-diag0-extended.json`.

**Size.** 215 wrong fields: 62 and 64 in the two development runs, 28, 29 and 32 in the held-out runs. They fall on
113 distinct error sites (document, rule, field). Most sites repeat in every run of a set.

### 1. Wrong fields by field type and cause

Field type follows the task's list. Three types were added for errors that are not one field of a drafted rule: a
missed rule or program entry, a field of a missed rule (every field of an approved rule that was not drafted counts
as wrong), and an extra rule.

| Field type | Wrong fields | Share |
|---|---|---|
| Field of a missed rule | 44 | 20% |
| Any/all and grouping (which items are alternatives) | 30 | 14% |
| Program key or edition date | 27 | 13% |
| Phase (initial, continuation or both) | 15 | 7% |
| Test element | 12 | 6% |
| List items | 10 | 5% |
| Page | 9 | 4% |
| Subject or code | 9 | 4% |
| Missed rule or program entry | 8 | 4% |
| Extra rule | 8 | 4% |
| Condition | 7 | 3% |
| Patient group (places and plans) | 6 | 3% |
| Kind | 6 | 3% |
| Comparator, value, any/all of the whole rule | 5 each | 2% each |
| Unit | 4 | 2% |
| Notes (not modelled) | 3 | 1% |
| Route | 2 | 1% |
| Lookback, quote | 0 | 0% |

| Cause | Wrong fields | Sites | Development | Held-out |
|---|---|---|---|---|
| Missing | 66 | 25 | 21 | 45 |
| Misplaced onto another rule or record | 50 | 31 | 38 | 12 |
| Modelling choice the approved file made differently | 48 | 24 | 40 | 8 |
| Wrong passage | 26 | 12 | 3 | 23 |
| Scorer pairing after a missing item | 15 | 8 | 15 | 0 |
| Misread | 8 | 7 | 7 | 1 |
| Reader or table error | 2 | 1 | 2 | 0 |

How each cause was decided, site by site, from the draft, the approved file and the scorer's pairing:

- **Missing.** A whole rule not drafted: A56462's medical record rule (13 fields, every held-out run) and the UHC
  PA list's cancer row in stability run 6. Also single items left out: the dialysis condition of the record rules
  (stated in a section heading, not in the passage), the UHC step therapy trial item, one Hb, ferritin or TSAT item,
  one state of the ASC demonstration.
- **Misplaced** ("right values, wrong places"). The values are in the draft but on the wrong record. The record
  rules of A58982 and L39237 put every item in one "all" group, so the Hb or HCT alternative becomes "both" (30
  grouping fields). A58982's diagnosis codes sit on an extra rule at page 11 (stability run 6). The UHC J1439 step
  therapy items sit on a separate IV iron rule, which the scorer counts as extra. The dialysis patient group of
  L39237's record rule is written as a test.
- **Modelling choice.** The draft is a reading of the words, but the approved file chose otherwise: program keys
  (CMS-PA-HOPD against CMS-PAPHOS), the edition date of the programs listed in the statistics document (the
  document's date, not the program's start), phase "both" where no phase is stated, the portal and the tool counted
  as one route, the "other causes of anemia" list not kept as its own rule, and notes on what is not modelled. The
  two "missed" program entries (WISeR, IRF review choice) were drafted, under keys the scorer could not pair.
- **Wrong passage.** A56462's diagnosis rule was drafted from the page 6 documentation text instead of the page 9
  code list (kind, page, any/all, both codes, three extra kidney tests). The UHC J1439 rule cites the general page 2
  statement instead of the page 8 criteria (kind and page).
- **Scorer pairing.** L39237's record rule tests ferritin and TSAT twice: on file at the initial request, and against
  a limit at continuation. The draft has only the continuation limits. The scorer pairs the continuation limit with
  the initial item and scores its comparator, value, unit and phase as wrong (15 fields), on top of the missing
  initial item. These 15 are not drafting errors of their own.
- **Misread.** L39237's coverage rule with both "not on dialysis" and "on dialysis" (run 7), a creatinine unit
  (L34356, held-out run 3), the IRF demonstration expansion's places and date, the home health states.
- **Reader or table.** The UHC PA list's J1439 row runs from page 17 to 19; the draft cites page 19.

The same documents drive most of it. On the development runs the largest causes are modelling choices (mostly the
CMS program keys and dates) and misplaced items in the record rules. On the held-out runs they are the one missed
record rule (42 of 89 fields) and wrong passages.

### 2. Decision-level agreement

Each drafted rule was paired with its approved rule. For each wrong field, the approved rule was copied with only
that one field set as drafted, and both were run through `golden.decide` on boundary patients. A field "changes a
decision" when at least one patient gets a different answer.

With the scorer's current boundary patients (`golden.patients`), 39 wrong fields change a decision and 86 do not. That
undercounts. Two gaps hide real changes:

- An element with no registered fact (body weight, ESA dose, every KCDE item) always evaluates as unknown, so a
  record rule answers "unknown" whatever its grouping or phase.
- No boundary patient has a missing item and a continuation request at once, so phase errors never show.

With both gaps closed for the diagnosis only (each element given a synthetic fact, and each patient also tried as a
continuation request), the result is:

| Decision effect | Wrong fields |
|---|---|
| Changes at least one decision | 86 |
| Changes no decision | 39 |
| Outside what `decide` reads (page, program key, edition, places, an unpaired program entry) | 46 |
| Field of a missed rule (all four missed rules change decisions) | 44 |

So 86 of the 125 field errors that `decide` can test (69%) change an answer. Those that change none: units (4; the
limits compare numbers), kind (6; `decide` answers from the requirements, not the kind), notes (3), route (2), 6 of
10 list items (two of the three UHC step therapy alternatives, in each held-out run) and 4 of 9 subject or code
errors (a missing D63.1 test). Why these four D63.1 errors change no answer on the boundary patients was not traced.

By type, with the extended patients (changes / no change): grouping 27 / 3, phase 15 / 0, test element 12 / 0,
condition 7 / 0, extra rule 5 / 3, comparator 4 / 1, any/all of the whole rule 2 / 3, value 1 / 4.

Finding for the scorer (Phase 2): decision-level scoring needs both extensions, or it will report most grouping and
phase errors as harmless.

### 3. What the v4 signals pointed at

A signal points at a wrong field loosely when any flag of its family sits on the same drafted rule (or on the file,
for file-level fields). It points strictly when the flag's layer checks that kind of field (the table of layers is in
`v5_diag0.py`, `SPEAKS`), or, for the checker, when its finding names the item, the kind, the condition or the
page, or is a counterexample on a grouping error. Completeness points strictly at a missed rule when it names the
rule's subject. Two-reader flags point at fields on a page where the readers disagree.

| Signal | Loose | Strict |
|---|---|---|
| Code checks | 135 | 76 |
| Checker findings | 87 | 26 |
| Two-reader page flags | 13 | 13 |
| Completeness flags | 52 | 39 |
| Any signal | 187 | 134 |
| None | 28 | 81 |

Strict pointers by field type (code checks / checker / two readers / completeness / none):

| Field type | Pointers | Of |
|---|---|---|
| Any/all and grouping | 16 / 22 / 2 / 0 / 0 | 30 |
| Phase | 15 / 0 / 0 / 0 / 0 | 15 |
| Field of a missed rule | 0 / 0 / 0 / 36 / 8 | 44 |
| Program key or edition | 5 / 0 / 0 / 0 / 22 | 27 |
| Test element | 6 / 0 / 2 / 0 / 6 | 12 |
| List items | 0 / 0 / 0 / 0 / 10 | 10 |
| Page | 4 / 0 / 4 / 0 / 3 | 9 |
| Subject or code | 2 / 0 / 0 / 0 / 7 | 9 |
| Missed rule or entry | 0 / 0 / 0 / 3 / 5 | 8 |
| Extra rule | 2 / 0 / 3 / 0 / 3 | 8 |
| Condition | 7 / 3 / 0 / 0 / 0 | 7 |
| Patient group | 0 / 0 / 0 / 0 / 6 | 6 |
| Kind | 3 / 1 / 0 / 0 / 3 | 6 |
| Comparator, value, unit | 14 / 0 / 2 / 0 / 0 | 14 |
| Any/all of the whole rule | 0 / 0 / 0 / 0 / 5 | 5 |
| Notes, route | 2 / 0 / 0 / 0 / 3 | 5 |

The checker's strict findings are almost all on grouping (22 of 26): its counterexamples catch "both" where the
document says "or". Code checks cover phase, condition and numbers. Nothing points at the program keys and places,
the UHC step therapy items (they sit on another rule, which is flagged instead), or the whole-rule any/all. The
two-reader flags point at 13 fields: 6 on the UHC step therapy policy (page and the extra IV iron rule) and 7 on
A58982.

### 4. The Phase 2 levers, ranked

Each wrong field was given the one lever that would fix it at its cause: misplaced to "one record per item", modelling
choices to "examples and guides", wrong passages to "one template per passage", reader or table errors to "page
images", missing and misread to the repair loop, scorer pairing to the scorer. Counts do not overlap.

| Rank | Lever | Wrong fields | Sites | Change a decision or on a missed rule | With a strict pointer |
|---|---|---|---|---|---|
| 1 | Repair loop, including completeness findings | 74 | 37 | 62 | 50 |
| 2 | One record per item in document order, for lists and tables | 50 | 31 | 35 | 39 |
| 3 | Worked examples and field guides | 48 | 24 | 14 | 19 |
| 4 | One template per passage | 26 | 12 | 11 | 9 |
| (scorer) | Decision-level scoring, pairing by phase | 15 | 8 | 8 | 15 |
| 5 | Page images for hard pages | 2 | 1 | 0 | 2 |
| 6 | Split passes | 0 | 0 | 0 | 0 |

Reading the table:

- **The repair loop ranks first only if it takes completeness findings as well as proven findings.** 44 of its 74
  fields are the fields of missed rules, and only a completeness finding points at those. Over all causes, 100 wrong
  fields of a drafting cause have a strict pointer a repair could act on.
- **"One record per item" should cover lists, not only tables.** The misplaced items are mostly in bulleted record
  lists (A58982, L39237) and the UHC criteria list. The fix the task names, one flat entry per item keyed by its full
  path in document order, fits them as well.
- **Examples and guides mostly fix fields that change no decision** (program keys and dates, phase "both" where the
  answer is the same, routes). They still count as errors for the approver.
- **Page images would fix 2 fields** in this sample. The MCD documents come from structured rows, so there are no
  hard pages there.
- **Split passes have no case.** Errors cluster by structure (grouping, misplaced items, a missed rule), not by field
  group.

**Proposed order** (changed from the task's default, with the reasons):

1. **Scorer first**, before any paid run. Add decision-level agreement with the two extensions above, and pair
   repeated items by phase. Rescore v4 with it. This costs no model calls, and every later comparison depends on it.
2. **Repair loop, extended to completeness findings.** It reaches the most errors, and the signals it needs are
   already there.
3. **One record per item in document order, for lists and tables.**
4. **Worked examples and field guides.**
5. **One template per passage.**
6. **Page images:** build behind its switch only to report its cost. Expected value is low.
7. **Split passes:** not built unless the development rounds show errors clustering by field group.

**Guide lines the approved files support** (for Phase 2.2; each comes from an approval decision in the committed
approved files, to be listed with its decision when the guides are written):

- No phase stated: the requirement applies to both phases (A58982 and L39237 record rules).
- A patient group in a section heading applies to every rule under it (dialysis status on the record rules).
- The portal and a tool inside it are one route (UHC PA list, J1439 and J0885).
- A limit checked at continuation and an item on file at the start are two tests (L39237 ferritin and TSAT).
- The "other causes of anemia" list is not its own rule (L39237, L34356).
- Program keys and edition dates follow the approved program file's convention (CMS program list).

### Limits of this diagnosis

- Causes were assigned by one person, site by site, from the drafts and the approved files. Where two causes fit,
  the one closer to drafting was chosen (for example "misplaced" over "missing" when the value is on another rule).
- One missed rule (A56462's record rule, 13 fields in each of three runs) is 18% of all wrong fields. Counts by
  site are given next to counts by field for that reason.
- Five runs on nine documents. The held-out runs repeat the same errors three times.
- The decision test changes one field at a time. Two errors that only matter together are counted on their own.
- The extended patients are used for the diagnosis only. The committed scorer is not changed yet.

**Stopped here for review (stop point 1).**

The project owner approved the order on 14 December 2026, with these conditions: the scorer first, and each scorer
fix may change only how drafts and approved rules are matched, never accept a different meaning; then Phase 1; in
Phase 2 the repair loop also takes completeness findings (a targeted draft of the passage a completeness flag names,
then every check), then one record per item for lists and tables, then worked examples with the confirmed guide
lines (at least one example whose condition comes from a section heading), then one template per passage. Page
images and split passes are not built; the report lists them as not built, with the diagnosis numbers as the reason.

## Scorer fixes (14 December 2026)

All in `kanini_context/eval/golden.py`. Tests: `tests/test_golden_v5.py` (8 tests). The v3, v4, approval, update and
scorer evaluation tests still pass. Every approved file scored against itself gives 100% of fields and 100% of
decisions.

**Fix 1: repeated items paired by phase.** An element tested twice (on file at the initial request, a limit at
continuation) was paired with the first drafted test of that element, whatever its phase. One missing test then
showed as four or five wrong fields. Now every same-element, same-phase pair is made first, over the whole rule, and
only the rows left over are paired by element. Each paired field is still compared exactly: a phase written wrongly
is still wrong (test: `test_a_wrong_phase_is_still_scored`), and ">100" against "at least 100" is still wrong.

**Fix 2: program entries matched by their distinctive title words.** A drafted program whose key differs from the
approved key was paired by places and title words together, and a short title ("WISeR Model") fell below the bar.
Now the distinctive words two titles share, as a share of the shorter title, pair them first; the v4 measure stays
as the fallback; places only break ties; never across source documents. The key itself is still scored. Every new
pair was checked by title: each is the same program. The IRF review choice entry from the statistics document stays
missed: no draft has an IRF entry from that document.

**Fix 3: decision-level agreement.** A new measure next to the field scores. Each approved rule and its drafted match
are run through `golden.decide` on boundary patients, with two changes: every element gets a fact for the run, and
every patient is also tried as a continuation request (the two gaps the diagnosis found). A missed rule is scored
against "no rule". Reported: patient answers that agree, and approved rules that agree on every patient. The
existing meaning check, and so the unflagged count, is unchanged.

v4 drafts before and after (the v4 scorer is the published baseline):

| Run | Fields, v4 scorer | After fix 1 | After fix 2 | Entries missed before / after | Unflagged before / after | Decisions agreeing | Approved rules agreeing on every patient |
|---|---|---|---|---|---|---|---|
| Round 1 | 158 of 224 (71%) | 163 of 224 (73%) | 165 of 227 (73%) | 9 / 8 | 10 / 10 | 162 of 307 (53%) | 3 of 9 |
| Round 2 | 141 of 202 (70%) | 141 of 202 (70%) | 143 of 205 (70%) | 2 / 1 | 2 / 2 | 151 of 277 (55%) | 3 of 9 |
| Round 3 | 184 of 256 (72%) | 191 of 256 (75%) | 193 of 259 (75%) | 2 / 1 | 0 / 0 | 188 of 359 (52%) | 4 of 9 |
| Stability 1 | 175 of 237 (74%) | 182 of 237 (77%) | 182 of 237 (77%) | 3 / 3 | 0 / 0 | 219 of 291 (75%) | 5 of 9 |
| Stability 2 | 181 of 246 (74%) | 188 of 246 (76%) | 190 of 249 (76%) | 2 / 1 | 1 / 1 | 164 of 289 (57%) | 4 of 9 |
| Stability 3 | 184 of 253 (73%) | 191 of 253 (75%) | 193 of 256 (75%) | 3 / 2 | 0 / 0 | 260 of 307 (85%) | 6 of 9 |
| Stability 4 | 192 of 261 (74%) | 192 of 261 (74%) | 192 of 261 (74%) | 2 / 2 | 0 / 0 | 243 of 317 (77%) | 6 of 9 |
| Stability 5 | 187 of 259 (72%) | 194 of 259 (75%) | 194 of 259 (75%) | 0 / 0 | 4 / 4 | 221 of 325 (68%) | 5 of 9 |
| Stability 6 | 171 of 233 (73%) | 176 of 233 (76%) | 178 of 236 (75%) | 2 / 1 | 0 / 0 | 236 of 305 (77%) | 5 of 9 |
| Stability 7 | 202 of 266 (76%) | 209 of 266 (79%) | 211 of 269 (78%) | 2 / 1 | 0 / 0 | 217 of 301 (72%) | 6 of 9 |
| Held-out 1 | 63 of 91 (69%) | 63 of 91 (69%) | 63 of 91 (69%) | 0 / 0 | 0 / 0 | 83 of 176 (47%) | 1 of 4 |
| Held-out 2 | 63 of 92 (68%) | 63 of 92 (68%) | 63 of 92 (68%) | 0 / 0 | 0 / 0 | 83 of 176 (47%) | 1 of 4 |
| Held-out 3 | 63 of 95 (66%) | 63 of 95 (66%) | 63 of 95 (66%) | 0 / 0 | 0 / 0 | 104 of 198 (53%) | 1 of 4 |

Field totals grow under fix 2 because a paired entry has its fields scored instead of one "not found" row.

**The new v4 baseline** (what v5 is measured against):

- Development, final code (stability 6 and 7): fields 389 of 505 (77%), was 373 of 499 (75%); decisions 453 of
  606 patient answers agree (75%); 11 of 18 approved rules agree on every patient; unflagged errors 0.
- Former held-out set (3 runs): fields 189 of 278 (68%), unchanged; decisions 270 of 550 (49%); 3 of 12 approved
  rules agree on every patient (L34356, each run); unflagged errors 0.

Decision agreement varies more between runs than field accuracy (52% to 85% on development), because one wrong
grouping or condition changes many patients' answers at once. Results files (`propel/baseline/results/`):
`golden-candidates-v4-*-v5scorer-*`.

## Phase 1: data (14 December 2026)

**Development set: nine targets.** `kanini_context/eval/split.json`: L34356, A56462 and the UHC step therapy policy
moved from held-out to development and are listed under `used_up_held_out`. The held-out list is empty until the
project owner picks and approves the new set. The disputed note on L34356 is unchanged.

**Example library.** `kanini_context/ingest/v5/examples.py` builds `example_library.json` from a fixed list of the ten
approved files the release loads: the nine development files and CareSource Ohio IV iron. The rules folder is never
listed, so an approved file of a new held-out document cannot enter by being saved there.

Coverage: 16 approved rules and 9 program entries.

| Document type | Rules by kind |
|---|---|
| LCD | coverage criteria 2, documentation 1 |
| Billing article | coverage criteria 2, documentation 2 |
| CFR section | decision timeframe 2 |
| Payer PDF | coverage criteria 1, documentation 2, approval required 3, exemption 1 |
| CMS program page | program entries only (9) |

Fields shown by at least one example: conditions on dialysis status (8), encounter type (1) and diagnosis codes (1);
a condition from a section heading (2: A58982 and A56462 record rules); alternatives groups (8); more than one group
(9); phases initial (6), continuation (2), both (7); one element tested in two phases (1: L39237 record); comparators
lt, gt, gte, present, includes, includes any; a limit per value of another fact (1); a lookback (1); notes on what is
not modelled (3); a route (2); LOINC (6), KCDE (5) and ICD-10 (2) elements.

Not covered: approval required or exemption from an LCD or billing article; any CFR rule other than a decision
timeframe; a decision timeframe from a payer; only one lookback example and one limit per value of another fact.

**New held-out candidates** (title, identifier and URL only; not opened). Found by web search; the search tool's
result list carried a one-line summary of some results, which was not used.

| # | Type | Title | Identifier | URL |
|---|---|---|---|---|
| 1 | LCD | Erythropoiesis Stimulating Agents | L40334 | https://www.cms.gov/medicare-coverage-database/view/lcd.aspx?lcdid=40334 |
| 2 | Billing article | Billing and Coding article paired with L40334 | A60381 | https://www.cms.gov/medicare-coverage-database/view/article.aspx?articleid=60381 (built from the MCD address pattern, not checked) |
| 3 | CFR section | 42 CFR 422.570, Expediting certain organization determinations | 42 CFR 422.570 | https://www.ecfr.gov/current/title-42/chapter-IV/subchapter-B/part-422/subpart-M/section-422.570 |
| 4 | CFR section | 42 CFR 422.138, Prior authorization | 42 CFR 422.138 | https://www.ecfr.gov/current/title-42/chapter-IV/subchapter-B/part-422/subpart-C/section-422.138 |
| 5 | Payer PDF | ConnectiCare Medicare policy, epoetin alfa products | epoetin-alfa-products-mcr | https://www.connecticare.com/content/dam/global/pdfs/provider/enterprise-policies/epoetin-alfa-products-mcr.pdf |
| 6 | Payer PDF | AmeriHealth Caritas VIP Care, Erythropoiesis Stimulating Agents (ESAs) | (policy number not checked) | https://www.amerihealthcaritasvipcare.com/content/dam/global/assets/pdf/provider/resources/pharmacy-policies-202606/Erythropoiesis%20Stimulating%20Agents%20(ESAs).pdf.coredownload.inline.pdf |

L40334 and A60381 are a sibling pair and should be chosen together or not at all. The CFR sections sit next to the
development sections 422.568 and 422.572.

**Candidate field-guide lines**, each from an approval decision in the committed approved files, for the project
owner to confirm:

| # | Guide line | Approval decision it comes from |
|---|---|---|
| 1 | A requirement with no stated request type applies to both phases; "prior to the administration of ESA therapy" alone does not make it initial-only | A58982-record: all six items "both", including HCT or Hb "prior to the administration of ESA therapy"; L39237-record and A56462-record: weight, dose, Hb, HCT and eGFR items "both" |
| 2 | A patient group named in a section heading applies to every rule under it, even when the passage does not repeat it | A58982-record and A56462-record carry dialysis status "none" though their quotes do not mention dialysis; L39237-record carries it too |
| 3 | Name the tool as the route; the portal that holds the tool is not a second route, and a menu choice inside the tool is not a route | UHC PA list, J1439 and the cancer drugs rule: route "Prior Authorization and Notification tool, phone" (approved 11 December 2026) |
| 4 | An item on file at the start and a limit checked at continuation are two tests of the same element, each with its phase | L39237-record: ferritin and TSAT "present" at initial, and limits (TSAT at least 20%, ferritin above 100 ng/mL) at continuation |
| 5 | The list of other causes of anemia to rule out is one record item, not a rule with a test per cause | A58982-record: one item, "other causes assessed"; L39237 and L34356: no rule approved for the list |
| 6 | A program listed in the CMS statistics document takes that document's date as its edition, and program keys follow the approved file's form (CMS-PA-, CMS-RCD-, CMS-PPA-) | cms-pa-programs: five programs from the statistics document with edition 2025-09-16; keys such as CMS-PA-HOPD, CMS-RCD-HH, CMS-PPA-DMEPOS |

**Stopped here for review (stop point 2).** Phase 2 has not started.

## Decisions after stop point 2 (14 December 2026)

**Held-out set.** The project owner will write approved files for L40334, 42 CFR 422.570 and the ConnectiCare epoetin
alfa Medicare policy, and possibly the AmeriHealth Caritas VIP Care ESA policy, after checking and saving each
document's current version. v5 is not run on them before the approved files are committed. L40334 is a sibling of the
development LCDs (an ESA LCD for the same use case, like L39237 and L34356). Limit: the web search that found it
returned a one-line summary naming L40334's Hb and HCT starting thresholds; nothing else of the document was seen.

**Examples.** A drafting call never gets an example from the same document or its paired document (L39237 with
A58982, L34356 with A56462, L40334 with A60381). Other documents of the same area may be used.

**Guide lines (final wording, as given by the project owner):**

1. No stated request type means both phases; "prior to the administration of [drug]" alone does not make an item
   initial-only.
2. A patient group named in a section heading applies to every rule under that heading, unless the rule's own words
   say otherwise.
3. Name the tool as the route; the portal that holds it and a menu choice inside it are not routes. Phone, fax, mail
   and electronic transactions remain separate routes.
4. When a document gives one requirement for a lab value at the start of therapy and another at continuation, write
   two tests of the same element, one per phase.
5. A list of conditions to be considered, ruled out or documented is one documentation item, not a rule per
   condition.
6. A rule's edition is the source document's own date; keys follow the approved key form for that document type.

Their sources are the approval decisions in the candidate table above (lines 1 to 6 in the same order).

## Phase 2: the v5 changes (14 December 2026, no model calls)

Code: `kanini_context/ingest/v5/` (`config.py`, `guides.py`, `examples.py`, `draft.py`, `repair.py`, `client.py`,
`run.py`, `estimate.py`). v4's modules are reused by import and are unchanged. Each change has its own switch
(`run.py --off NAME`), built in the approved order.

1. **Repair loop** (`repair`). After the code checks and the proof gate, every finding of a kind the extractor can fix
   goes back to it with its kind of mistake and the words it rests on. The fixed list is the twelve planted kinds plus
   six the diagnosis found: wrong kind, required field missing, misread value, wrong patient group, counterexample,
   misplaced item. Findings the approver must read (an unresolved reference, a merge, a missing quote) are not sent.
   Code rebuilds the corrected rule and reruns every check and the checker. The correction replaces the draft only
   when it has fewer findings. At most two rounds; the second round is told what the first left. Every attempt is kept
   in the draft's review record: findings before and after, the rule before and after, kept or not.
2. **Targeted drafts from completeness flags** (`completeness`). Two kinds of flag name a passage with signs of a rule:
   an in-scope group no kept rule cites whose words have rule cues, and the residue scan's passages (an in-scope sign
   and rule cues, cited by no rule, set aside by none). Each is drafted again on its own, with the flag's words. Its
   rules go through every check, the checker and the repair loop. At most six per document. The program screen does
   the same for passages that name a program no entry cites.
3. **One record per item, in document order** (`flat_items`). The group context lists the group's list items and table
   rows in document order. The extractor gives one flat entry per item for each rule it belongs to, keyed by its path
   (rule number, list, item). An item that belongs to no rule gets one entry with its reason. Code assembles each rule's
   items in document order and flags an entry that names no drafted rule.
4. **Worked examples and field guides** (`examples`). Each drafting call gets up to three approved rules from the
   example library, chosen by rule kind, document type and the fields in play (lists, phase words, routes, a patient
   group in a heading). For a criteria or record group, one example is a rule whose condition comes from a section
   heading whenever an allowed one exists. Each example shows the approved passage, the approved reading as one
   sentence and the approved fields. The six guide lines above are added word for word.
5. **One template per passage** (`template`). Only the template of the group's marked kind is shown. A rule of another
   kind is still accepted and flagged for the approver.

**Example guard.** An example is refused, by name, in code, when it comes from the document being drafted, its paired
document (L39237 and A58982, L34356 and A56462, L40334 and A60381), the sibling the existing leak guard protects
(L39237 and L34356, A58982 and A56462), a held-out document in split.json, or a file outside the fixed library list.
The candidate names (L40334, A60381, 422.570, ConnectiCare, AmeriHealth) are refused whatever source id they get. The
sibling exclusion is stricter than the pairs: the leak guard, unchanged since v2, would stop any call that showed a
sibling's approved text. Checked offline: 136 real prompts (every in-scope group of the nine targets, all on and three
switches off) pass the leak guard and the example guard.

Limit: when A58982 or A56462 is drafted, no heading example is allowed. The only two in the library come from the
document itself or its guarded sibling. L39237, L34356 and the UHC step therapy policy get one.

**Not built:** page images (2 wrong fields at 1 site in the diagnosis) and split passes (0: the errors cluster by
structure, not by field group).

**Tests.** `tests/test_ingest_v5.py`, 19 tests with fake models and no network: switches, the example guard, the task
under each switch, flat assembly, the repair loop (kept, two rounds then flagged, off), targeted drafts, the caller's
own cache. 165 tests pass over v5, the scorer, v3, v4, approval, update and the scorer evaluation.

Four v3 and v4 tests encoded v4's split and were updated to the nine-target split: the held-out check also accepts
`used_up_held_out`; the held-out refusal is tested on a stated held-out list; a planted background copy may change
`quote_continued`; six planted background copies instead of four. One fix in `eval/plant.py`: a node shorter than
25 characters (such as "2.") no longer counts as part of a planted quote. Without it, a citation planted as the UHC
step therapy rule's quote mapped to 15 nodes, most not background. Only the calibration tool was affected; in a run the
cited nodes come from the draft.

**Cost estimate, one development round of nine targets** (`run.py --estimate`). Counts come from v4's last development
drafts: 13 documents, 44 groups, 15 rules checked, 10 rules the repair loop would send back, 19 targeted drafts. The
formula with every switch off gives $3.07 where v4 measured $4.24 on the same targets. The figures below are scaled by
that factor (1.38).

| Switches | Run on its own | New cost after an all-on run (same cache) |
|---|---|---|
| All on | $8.42 | $8.42 |
| Repair off | $6.38 | $0 (every call is in the all-on run) |
| Completeness off | $6.75 | $0 |
| One record per item off | $8.34 | $6.56 |
| Examples and guides off | $7.76 | $5.98 |
| One template off | $8.46 | $6.68 |

One round with all five ablations: about $27.65. This week's OpenRouter usage: $2.88 of the $45 stop ($42.12 left).
Three rounds with full ablations (about $83) do not fit one week.

**Stopped here for review (stop point 3).** No paid call has been made for v5.

## Development round 1 (14 December 2026): every switch on, nine targets

Run `v5-dev-r1`. Cost $7.43 (this week's OpenRouter usage after it: about $10.31 of the $45 stop).

**Two stops, one fix.** The run stopped twice on the UHC PA list. The leak guard refused the checker's prompt because
it held "Prior Authorization and Notification tool, phone", a string of the approved file. The draft was right:
code joins the drafted routes into that phrase for the checker's sentence. Fix (kind: leak guard false positive on
the drafted rule): a checker or repair prompt may hold the protected strings found in what code renders from the
drafted rule under check (its sentence, its fields, the draft it came from). Approved rule keys and every other
protected string still stop the call. The drafted rule comes only from the document and from answers to prompts that
passed the guard. A test covers both sides. The first attempt allowed only the rule's own strings and missed the
joined phrase.

**Scoring.** `golden.py` now computes the safety numbers for v5 drafts too (the pipeline gate lists "v5"). v4 is
shown on the same nine targets twice: stability 7 with held-out 1, and stability 6 with held-out 2.

| Measure | v4 (stab 7 + held 1) | v4 (stab 6 + held 2) | v5 round 1 |
|---|---|---|---|
| Fields right | 274 of 360 (76%) | 241 of 328 (73%) | 229 of 318 (72%) |
| Patient answers agreeing | 300 of 477 (63%) | 319 of 481 (66%) | 332 of 515 (64%) |
| Approved rules agreeing on every patient | 7 of 13 | 6 of 13 | 4 of 13 |
| Unflagged errors | 0 | 0 | 11, all on one clear rule |
| Clear rules (with an error) | 3 (0) | 3 (0) | 4 (1); 95% upper bound 75% |
| Flag rate | 12 of 15 (80%) | 11 of 14 (79%) | 11 of 15 (73%) |
| Flag precision | 8 of 12 (67%) | 7 of 11 (64%) | 7 of 11 (64%) |
| Rule recall | 12 of 13 | 11 of 13 | 11 of 13 |
| Program entries missed | 1 | 1 | 0 |
| Extra rules | 3 | 3 | 4 |
| Cost | $4.24 | not measured | $7.43 |

**The 11 unflagged errors.** One clear rule on A56462: a documentation rule for patients not on dialysis (serum
creatinine, creatinine clearance or eGFR on file). Its words are the document's own (sec_text/p_41) and the checker
found nothing to break. The approved file has no rule for that passage, so the scorer paired it with the approved
medical record rule, which this run still missed, and counted every difference. By the scorer these are 11 unflagged
errors. A proposal for the project owner is in `kanini_context/curation/proposed/mcd-article-a56462-p41.md`.

**Repairs.** 19 attempts on 10 rules; 3 kept; none fixed a real error. Undoing each kept repair and scoring again:
the UHC PA list and step therapy repairs changed no score; the A58982 repair removed every item of the medical record
rule (30 fields right and 24 patient answers lost). Kinds sent: misread value 16, counterexample 12, dropped
condition 6, background source 4, list item dropped 2, route removed 2, any/all flipped 2, wrong kind 1. Three
answers were not readable JSON. Two causes in the repair code:

- The corrected rule usually leaves out fields it was not asked to change (exceptions, inherited conditions). Code
  read them as missing and added four findings, so a correction that fixed the proven error looked worse.
- A correction was kept on a lower count of findings alone. Deleting tests removes the checker's counterexamples, so
  a rule stripped of its items looked better (the A58982 case: three findings before, one "restates its text"
  after).

**Targeted drafts.** 21 made. On the CMS program screen, 2 gave program entries, and 1 of those entries is a program
the run would otherwise have missed. At rule level, 2 of 17 gave a rule, both scored as extra rules; none recovered a
missed rule. The two missed rules: A56462's medical record rule (no targeted draft found it), and the UHC rule that
J0885 needs approval for a cancer diagnosis. The extractor set that row aside as another ESA indication, and so did
its targeted draft. The approved file keeps it as an approval rule.

**By target.** L39237 improved (patient answers 146 of 168, against 55 of 126 in v4 stability 7). A58982 fell
(4 of 70, against 67 of 80), all from the kept repair. The UHC PA list fell (38 of 57, against 57 of 57) from the
set-aside cancer row. The CFR sections stayed right. L34356, A56462 and step therapy are close to v4.

**Proposed fixes for round 2** (each fixes a kind of mistake, none tuned to one document):

1. Repair, unchanged fields: a field the corrected rule leaves out keeps the draft's value.
2. Repair, keeping a correction: kept only when it has fewer findings, no finding of a kind the draft did not have,
   and keeps every item and test a finding did not name.
3. Repair, unreadable answer: asked once more, with the parse error.

Not changed without the project owner's decision: whether an approval row for an in-scope code whose condition is an
out-of-scope indication (the UHC cancer row) is drafted or set aside.

**Stopped here for review.** (Round 1 ends here.)

## Before round 2 (14 December 2026): the project owner's seven points

### 1. Round 1 with every kept repair undone (no model calls)

The 3 kept repairs were undone (the rule before the repair restored, its findings restored as flags) and the drafts
rescored. None of the 3 had fixed a real error.

| Measure | v4 (stab 7 + held 1) | v4 (stab 6 + held 2) | v5 round 1 | v5 round 1, repairs undone |
|---|---|---|---|---|
| Fields right | 274 of 360 (76%) | 241 of 328 (73%) | 229 of 318 (72%) | 259 of 354 (73%) |
| Patient answers agreeing | 300 of 477 (63%) | 319 of 481 (66%) | 332 of 515 (64%) | 356 of 515 (69%) |
| Rules agreeing on every patient | 7 of 13 | 6 of 13 | 4 of 13 | 4 of 13 |
| Unflagged errors, by field | 0 | 0 | 11 | 11 |
| Unflagged errors, by rule | 0 | 0 | 1 | 1 |
| Flag precision | 8 of 12 | 7 of 11 | 7 of 11 | 7 of 11 |
| Rule recall | 12 of 13 | 11 of 13 | 11 of 13 | 11 of 13 |
| Extra rules | 3 | 3 | 4 | 4 |

The repair step cost 30 fields and 24 patient answers, nearly all from stripping the A58982 record rule. Without it,
examples, guide lines, templates and flat items give fields about level with v4 and more patient answers agreeing
(69% against 63% and 66%).

### 2. The repair step, redesigned

The extractor no longer returns a corrected rule. It returns patches, each tied to one finding:

- "set" a field, "item" (set or add one list item with its tests), or "remove_item";
- each kind of finding may change only the fields listed for it (repair.ALLOWED); every other field and item is
  copied from the draft by code;
- "remove_item" is accepted only for an item the finding names.

A repair is kept only when all three hold (repair.keep):

- the proof of each patched finding now gets the document's answer: the checker's proving patient is run through the
  patched rule, the checker's left-out words must now be in the rule, and a code check must no longer raise it;
- no new finding of any kind appears;
- no item or test is removed unless a finding names it.

An unreadable answer is asked once more, with the parse error. At most two rounds, as before. Tests: one per
condition, a locked-field test, the retry, and a stripped rule (every test removed) that must be refused.

### 3. Scope is code's decision

In round 1 the extractor set aside the UHC J0885 row ("Cancer supportive Care") as another ESA indication. Code did
flag it, three times, with none of them a refusal: the code check ("in-scope codes ... neither drafted nor in
not_drafted: J0885"), a completeness flag on the group, and a completeness flag on J0885. The approved rule is an
approval rule for J0885 with a cancer diagnosis as its condition.

Now, for an approval statement or table row that names an in-scope code (scope.json):

- the marking may not set it aside: it is reopened;
- a drafted approval rule for that code that names an out-of-scope patient group is kept, not set aside, and flagged
  for the approver ("scope_kept"); the indication belongs in its conditions;
- if the draft gives no rule, it is drafted once more with a note that scope is code's decision; if that also gives no
  rule, a "scope" flag tells the approver to draft it.

Criteria passages for an out-of-scope indication are still set aside by the scope list's words: in A58982, four such
groups name in-scope codes, and reopening them would draft chemotherapy, HIV and MDS criteria. On round 1's marking
the change touches one group, the UHC J0885 row. Tests cover the refusal and the criteria case.

### 4. Where the A56462 record rule is lost

Marking and grouping were right: group g3 is sec_text/p_36, in scope, documentation_requirement, about esa-ckd-nd.
The template was the right one. The draft was right too: weight, ESA units per kilogram, Hb and HCT, as "other
tests" named by their registered names. The rule was lost in conversion. v4 converts "other tests" with v3's routine,
which reads an element only from the document's words and drops one named by its registered name. With every test
dropped, the rule had no test and was rejected as "restates the text".

Fix (kind: a conversion that drops what the task asked for): each other test becomes an item of its own, so v4's item
path reads it. The rule means the same, since v4 gives each other test its own group, joined by all. Replaying the
cached round 1 answer gives the four tests (weight, units per kilogram, Hb, HCT). Round 2 still lacks the iron item
(TSAT or ferritin), which the draft left as not modelled because the article does not name the tests.

### 5. Targeted drafts: precision and limit

Round 1 made 21 targeted drafts: 6 on the program screen and 15 at rule level.

- Program screen: 1 missed entry recovered.
- Rule level: 2 rules made, both extra (A56462 and A58982 diagnosis restatements); 0 real missed rules found.
  Rescoring without them: missed rules 2 both ways, extra rules 2 fewer.

They mostly add extra rules, so outside the program screen a targeted draft is now made only for a passage that
names an in-scope code that no kept rule cites. A concept rule cites every code of its concept. On round 1 this
leaves one targeted draft, the UHC J0885 row. Test added.

### 5a. The leak guard: both widenings, logged

The guard's check (v4 leakguard.check) takes an "allow" set. v5 fills it only for two call types: "break" (the
checker) and "repair". "mark", "draft" and "targeted" calls get an empty allow set.

- First widening: allow the drafted rule's own strings. It failed on the UHC PA list, because the drafted routes are
  stored separately and code joins them into the checker's sentence as "Prior Authorization and Notification tool,
  phone", a string of the approved file.
- Second widening (in use): allow the protected fingerprints found in what code renders from the drafted rule under
  check (its sentence, its fields, the draft it came from), never approved rule keys ("kc:rule/..."). Every other
  protected string still stops the call. The reasoning: those strings came only from the document and from answers
  to prompts that passed the guard, so they show the draft was right, not a leak.

Drafting prompts are unchanged by both widenings: the drafting code has no allow set and no test changed for it. No
further change to the guard is made without the project owner.

### 6. Unflagged errors are reported by rule and by field

The comparison table now shows both. One clear extra rule counts as one rule.

### 7. A56462 p_41 as an item of A56462-record

The proposal is `curation/proposed/mcd-article-a56462-p41.md`: group 4 of A56462-record (any of serum creatinine,
creatinine clearance, eGFR, "present"), with the passage as quote_continued.

A58982-record does not hold the matching wording. A58982 page 10 reads "Serum creatinine and/or GFR" (list_12, item
1), and neither A58982 rule holds it or lists it as not modelled. A companion change for A58982-record is proposed in
the same file, for the project owner to accept or drop. The two ready files pass the rule checks with the same result
as the approved files. Rescoring v4 and v5 waits for approval.

### Tests

174 pass (v5, golden v5, v4, v3, update, golden eval, approve without the fingerprint test).

## Development round 2 (14 December 2026): every switch on, nine targets

Run `v5-dev-r2`. 114 calls, 36 new (the rest from the response cache); new calls cost $2.31. This week's OpenRouter
usage after it: about $12.06 of the $45 stop. Scored before any decision on the p_41 proposal.

| Measure | v4 (stab 7 + held 1) | v4 (stab 6 + held 2) | v5 round 1, repairs undone | v5 round 2 |
|---|---|---|---|---|
| Fields right | 274 of 360 (76%) | 241 of 328 (73%) | 259 of 354 (73%) | 279 of 369 (76%) |
| Patient answers agreeing | 300 of 477 (63%) | 319 of 481 (66%) | 356 of 515 (69%) | 394 of 537 (73%) |
| Approved rules agreeing on every patient | 7 of 13 | 6 of 13 | 4 of 13 | 5 of 13 |
| Unflagged errors, by field | 0 | 0 | 11 | 2 |
| Unflagged errors, by rule | 0 | 0 | 1 | 2 |
| Clear rules (with an error) | 3 (0) | 3 (0) | 4 (1) | 5 (0) |
| Flag rate | 12 of 15 | 11 of 14 | 11 of 15 | 14 of 19 |
| Flag precision | 8 of 12 | 7 of 11 | 7 of 11 | 8 of 14 |
| Rule recall | 12 of 13 | 11 of 13 | 11 of 13 | 12 of 13 |
| Program entries missed | 1 | 1 | 0 | 0 |
| Extra rules | 3 | 3 | 4 | 7 |

Patient answers by target (v4 A, v4 B, v5 round 2): CFR sections all right in all three; A56462 4/70, 4/70, 31/70;
A58982 67/80, 49/86, 49/98; L34356 79/79, 79/79, 73/79; L39237 55/126, 111/124, 146/168; UHC PA list 57/57, 38/57,
57/57; step therapy 0/27 in all three.

**Repairs.** 23 attempts on 12 rules, 3 kept, none unreadable. Most refusals were a new finding (42 reasons), then a
proof still not met (23). Undoing the 3 kept repairs changes no score: they fixed no real error and broke none.

**Scope.** The UHC J0885 row is now drafted: the rule agrees with the approved rule on all 19 patients. The UHC PA list
agrees on every patient (57 of 57).

**A56462.** The record rule is found (31 of 37 patients). The model split it in two (p_36 and p_37, with different
patient groups), so p_37 counts as an extra rule. The diagnosis rule (A56462-dx) is missed. In round 1 only a
targeted draft gave a rule near it, and that rule was an extra.

**Targeted drafts.** None made outside the program screen. Missed rules are the same with and without them.

**The 7 extra rules.** A56462 p_37 (the record split), p_41 (the proposal), p_45 (a hematocrit warning); A58982-3
(the kept repair: a diagnosis and lab list, 4 flags); L34356 and L39237 "causes of anemia to consider" (L34356's
unflagged); step therapy program text.

**Unflagged, by rule.** 2 rules, 2 fields: A56462 p_41 (the proposal under review) and L34356's "causes of anemia"
rule.

**Stopped here for review.**

## The p_41 approval and the rescore (14 December 2026)

The project owner approved both proposed files (A56462-record and A58982-record, kidney function item as group 4).
Every score below uses them. Rescored on the nine targets:

| Measure | v4 (stab 7 + held 1) | v4 (stab 6 + held 2) | v5 round 1, repairs undone | v5 round 2 |
|---|---|---|---|---|
| Fields right | 274 of 365 (75%) | 241 of 333 (72%) | 274 of 374 (73%) | 279 of 374 (75%) |
| Patient answers agreeing | 304 of 491 (62%) | 323 of 495 (65%) | 362 of 523 (69%) | 404 of 551 (73%) |
| Rules agreeing on every patient | 7 of 13 | 6 of 13 | 4 of 13 | 5 of 13 |
| Unflagged, by field / by rule | 0 / 0 | 0 / 0 | 14 / 1 | 2 / 2 |
| Flag precision | 8 of 12 | 7 of 11 | 7 of 11 | 8 of 14 |
| Rule recall | 12 of 13 | 11 of 13 | 11 of 13 | 12 of 13 |
| Extra rules | 3 | 3 | 4 | 7 |

## Before round 3 (14 December 2026): the project owner's five points

### 1. The 7 extra rules of round 2, by cause

| Cause | Count | Rules |
|---|---|---|
| One approved rule split in two or three | 3 | A56462 p_37 and p_41 (both belong to A56462-record), A58982-3 (a documentation list that also took the diagnosis item) |
| A list of conditions to consider drafted as a rule (guide line 5) | 2 | L34356 and L39237 "causes of anemia" |
| Advisory text drafted as a rule | 1 | A56462 p_45 (hematocrit risk warning) |
| Applicability text drafted as an approval rule | 1 | step therapy p002.03 ("This policy applies to ...") |

New general check (checks5.split_check): two drafted rules from the same passage group with the same kind, subject
and phase are flagged as a possible split. None of round 2's splits would have been caught: the A56462 parts come
from three different groups (g3, g4, g5). The check is kept for splits inside one group.

### 2. Guide lines enforced in code

- Guide line 5 (checks5.consider_list_check): a documentation or criteria rule whose cited passage is a lead-in that
  says its list is to be considered, ruled out or excluded, and whose other cited nodes are that list's items, is
  flagged. On round 2's drafts it flags both "causes of anemia" rules.
- Guide line 3 (checks5.route_check and apply_route_guide): the route check no longer counts a portal that holds a
  named tool, a menu choice inside the tool ("select Specialty Pharmacy from the dropdown menu"), or a longer name that
  holds a route name ("Use the ... tool"). Code also cleans the built rule's routes the same way. On round 2 the UHC
  rules listed "Use the Prior Authorization and Notification tool, UnitedHealthcare Provider Portal, Prior
  Authorization and Notification tool, phone"; they now read "Prior Authorization and Notification tool, phone", as
  approved. The "Specialty Pharmacy" route flag on the J0885 rule is gone.
- Neither flag is sent to repair. Unit tests cover both lines, the split check and the route cleaning.

### 3. Why A56462-dx was missed, and the fix

The page 9 statement "For patients with chronic kidney disease (not yet on dialysis) and anemia - must include D63.1
and one other listed diagnosis" sits under "ICD-10-CM Codes that Support Medical Necessity", next to its code list.
The marking task lists code lists under B (billing), so the whole section was marked B and no group held it. No v4 or
v5 run drafted it from there. Round 1's only nearby rule came from page 6 text through a targeted draft, and it was an
extra.

The same kind of mistake made A58982-dx wrong in round 2: the marking put the diagnosis item ("a diagnosis code of
D63.1 and a diagnosis of ... must be billed with ...") into the large documentation group g9. It was drafted inside a
documentation rule, and the scorer paired the approved rule with an unrelated page 7 criteria rule.

Fix (kind: a diagnosis requirement not given a group of its own). Code decides:

- checks5.dx_groups: a statement in the section of an ICD-10 code list that says a diagnosis must be included,
  billed or reported gets a coverage_criteria group with its code list. It must name the concept's patient group
  (CKD for esa-ckd-nd), and the scope list must set nothing aside. On the nine targets this adds one group, A56462
  Group 2. Group 7 (anemia of chronic disease) and the dialysis group are left out.
- checks5.dx_split: such a statement inside a group of another kind is taken out into a group of its own. On the nine
  targets it moves one node, A58982 list 12 item 4.

### 4. Approved rules v4 got right on every patient that v5 round 2 did not

| Rule | v4 A | v4 B | v5 r2 | Cause |
|---|---|---|---|---|
| A58982-dx | 43/43 | 23/49 | 25/61 | Grouping: the diagnosis item was grouped with the documentation list (point 3). |
| L34356 | 79/79 | 79/79 | 73/79 | Phase of the kidney tests: "both" by guide line 1, "initial" in the approved file. This is the gold-disputed field in split.json; not changed. |
| L39237 | 4/57 | 57/57 | 88/99 | The indication item ("anemia related to ... CKD") was turned into D63.1 and CKD diagnosis tests the passage does not state. Flagged (logic, scope, list); not fixed. |

### 5. Repair

Kept on. The ablation on the frozen code decides whether it stays.

### Tests

All tests pass (v5, golden v5, v4, v3, update, golden eval, approve without the fingerprint test).

## Development round 3 (14 December 2026): every switch on, nine targets

Run `v5-dev-r3`. 116 calls, 33 new; new calls cost $5.14. This week's OpenRouter use after it: about $17.25 of the $45
stop (the key's own figure lags).

| Measure | v4 (stab 7 + held 1) | v4 (stab 6 + held 2) | v5 round 2 | v5 round 3 |
|---|---|---|---|---|
| Fields right | 274 of 365 (75%) | 241 of 333 (72%) | 279 of 374 (75%) | 298 of 395 (75%) |
| Patient answers agreeing | 304 of 491 (62%) | 323 of 495 (65%) | 404 of 551 (73%) | 378 of 505 (75%) |
| Rules agreeing on every patient | 7 of 13 | 6 of 13 | 5 of 13 | 6 of 13 |
| Unflagged errors, by field | 0 | 0 | 2 | 3 |
| Unflagged errors, by rule | 0 | 0 | 2 | 2 |
| Clear rules (with an error) | 3 (0) | 3 (0) | 5 (0) | 5 (1) |
| Flag rate | 12 of 15 (80%) | 11 of 14 (79%) | 14 of 19 (74%) | 16 of 21 (76%) |
| Flag precision | 8 of 12 | 7 of 11 | 8 of 14 | 8 of 16 |
| Rule recall | 12 of 13 | 11 of 13 | 12 of 13 | 13 of 13 |
| Program entries missed | 1 | 1 | 0 | 0 |
| Extra rules | 3 | 3 | 7 | 8 |

**What changed.** A56462-dx is found for the first time (43 of 47 patients). A58982-dx agrees on all 33 patients.
The UHC routes now read as approved. Rule recall is 13 of 13.

**L39237 fell** from 88 of 99 to 11 of 67 patient answers. The groups were the same. L39237's examples include
A56462-record, read from the approved file, which the p_41 approval changed. So the prompt was new and the model gave
a fresh draft: "present" tests where round 2 had thresholds (Hgb below 10, GFR below 45). This is run-to-run variance
in L39237's criteria rule, for the stability runs to measure. A documentation example with "present" tests may also
have pulled the criteria draft that way. Not changed before the freeze.

**Unflagged.** 2 rules, 3 fields:
- A58982-dx: D63.1 and the CKD codes in one "all of" group where the approved rule has two groups. Same meaning; all
  33 patients agree.
- A56462 p_41: still drafted as a rule of its own, where the approved file holds it as an item of A56462-record.

**The 8 extra rules.** Splits: A56462 p_37 and p_41, A58982-3 (the documentation list). Advisory or applicability
text: A56462 p_45, A58982-0 (page 7 limitations), step therapy p002.03. Lists to consider: L34356 and L39237. All but
A56462 p_41 are flagged. L34356's rule now cites only the lead-in, so the guide line 5 check does not fire on it; it
is flagged by the phrase check.

**Repairs.** 1 kept (A58982-3); undoing it changes no score. Targeted drafts: none outside the program screen.

**Freeze.** Code frozen after round 3: 37 files, code hash ec85e650bc2e0a76 (the code round 3 ran on).

## Ablations on the frozen code (14 December 2026)

Each switch was turned off once on the code frozen after round 3 (ec85e650bc2e0a76). Repair off and completeness off
reused cached answers ($0). Examples, flat items and template each drafted afresh: $14.60 together. Week spend after
the ablations: $28.89 of $45.

| Measure | v4 A | v4 B | r3 (all on) | repair off | completeness off | examples off | flat items off | template off |
|---|---|---|---|---|---|---|---|---|
| Fields right | 274/365 | 241/333 | 298/395 | 298/395 | 296/392 | 305/389 | 314/395 | 310/397 |
| Patient answers agreeing | 304/491 | 323/495 | 378/505 | 378/505 | 378/505 | 442/537 | 407/481 | 437/537 |
| Rules right on every patient | 7 | 6 | 6 | 6 | 6 | 7 | 7 | 6 |
| Unflagged, field / rule | 0/0 | 0/0 | 3/2 | 3/2 | 3/2 | 3/2 | 1/1 | 5/4 |
| Flag rate | 12/15 | 11/14 | 16/21 | 16/21 | 16/21 | 18/23 | 17/21 | 14/21 |
| Flag precision | 8/12 | 7/11 | 8/16 | 8/16 | 8/16 | 8/18 | 8/17 | 8/14 |
| Recall | 12/13 | 11/13 | 13/13 | 13/13 | 13/13 | 13/13 | 13/13 | 13/13 |
| Program entries missed | 1 | 1 | 0 | 0 | 1 | 1 | 0 | 0 |
| Extra rules | 3 | 3 | 8 | 8 | 8 | 10 | 8 | 8 |

**Read with care.** The three fresh runs redraft L39237, which round 3 drafted badly (69 of 136 patient answers). In
all three L39237 comes back near its usual level (108 to 146 answers agreeing). Most of their gain is that redraft,
not the switch. Without L39237:

| | r3 | examples off | flat items off | template off |
|---|---|---|---|---|
| Fields right | 225/295 | 221/287 | 231/295 | 225/295 |
| Patient answers agreeing | 309/369 | 299/369 | 299/355 | 291/369 |

**Per switch.**
- Repair: no effect. One patch kept (A58982-3); every score is the same with it off. It adds about 31 calls a run.
  The evidence says repair can go.
- Completeness: earns its place. Off, the program file loses an entry (16/33 fields against 18/36).
- Examples: off, A56462 falls from 80 to 62 patient answers agreeing, and there are 2 more extra rules. Keep.
- Flat items: off, unflagged errors fall to 1 rule and fields rise slightly. Patient answers outside L39237 are
  lower (299/355 against 309/369). Mixed; the stability runs should settle it.
- Template: off, unflagged errors rise to 4 rules (L34356-0 and L39237-1 lose their flags) and A56462 falls from 80
  to 62. Keep.

The frozen code is unchanged. The decision on repair is the project owner's.

## Repair off, the example record and a new measure (15 December 2026)

**Repair off.** On the project owner's decision after the ablations, the repair switch is off. The code was re-frozen
with that one change in config.py and nothing else (ec85e650bc2e0a76 to 29e49b10bebc42c5). The dev-r3 freeze file is
kept as `kanini_context/eval/v5-freeze-dev-r3.json`; the freeze file lists every re-freeze with its note. The switch
test now expects repair off by default.

**The example record.** Each drafting call, targeted drafts included, now records what it showed:
- each example's rule key and document;
- a hash of the example text the call saw, which changes when an approved rule changes under the same key;
- a hash of the whole prompt.

These go in the draft's review (`examples_shown`, by group) and in each targeted draft record. Only the record
changed; the prompts did not. An offline run on the new code took all 85 calls from the cache. The code was re-frozen
(29e49b10bebc42c5 to 71ff97a976053cda). One unit test covers the record.

**The new measure.** "Unflagged errors changing a patient answer, by rule" is reported next to the structural count.
An unflagged error is grouped by its rule. That rule changes a patient answer in four cases:
- A matched drafted rule changes an answer when some boundary patient gets a different answer.
- A missed rule changes an answer when some patient gets a different answer from no rule.
- An extra rule changes an answer when adding it to the approved rules changes the file's answer for some patient.
  The file's answer is the combined criteria state plus the other rules' answers. So an extra rule that only repeats
  a requirement the approved file already has changes nothing.
- A file field is not scored by patients.

| | v4 A | v4 B | v5 r1 | v5 r2 | v5 r3 |
|---|---|---|---|---|---|
| Unflagged errors, by rule | 0 | 0 | 1 | 2 | 2 |
| Of them, changing a patient answer | 0 | 0 | 1 | 1 | 0 |

The ones that change an answer:
- r1: A56462's criteria rule, with the wrong logic and requirements.
- r2: L34356's list of causes to consider.

The round 3 ones change no answer:
- A56462 p_41 repeats a requirement of A56462-record.
- A58982-dx splits one group into two with the same meaning.

## Stability run 1 and the calibration (15 December 2026)

Frozen code 71ff97a976053cda, fresh nonce (stab1): 90 calls, $5.19. Calibration: $1.49. Week spend after both:
$35.59 of $45.

| Measure | v4 A | v4 B | v5 r3 | v5 stab1 |
|---|---|---|---|---|
| Fields right | 274/365 (75%) | 241/333 (72%) | 298/395 (75%) | 301/390 (77%) |
| Patient answers agreeing | 304/491 (62%) | 323/495 (65%) | 378/505 (75%) | 442/589 (75%) |
| Rules right on every patient | 7 | 6 | 6 | 5 |
| Unflagged errors, field / rule | 0/0 | 0/0 | 3/2 | 3/3 |
| Unflagged errors changing a patient answer, by rule | 0 | 0 | 0 | 2 |
| Clear rules (with an error) | 3 (0) | 3 (0) | 5 (1) | 6 (0) |
| Flag rate | 12/15 | 11/14 | 16/21 | 13/19 |
| Flag precision | 8/12 | 7/11 | 8/16 | 9/13 |
| Recall | 12/13 | 11/13 | 13/13 | 13/13 |
| Program entries missed | 1 | 1 | 0 | 2 (flagged) |
| Extra rules | 3 | 3 | 8 | 6 |

**L39237 swings again, but not because of the examples.** Its criteria group (g1) was shown the same three examples
in round 3 and in stab1: A56462-record, A56462-dx and caresource-oh-ida. The approved A56462 file was last changed at
11:54 on 14 December, before round 3 drafted L39237 at 12:09, so the example text was the same too. Yet the two runs
went opposite ways:
- Round 3 wrote "present" tests and agreed on 11 of 67 patients.
- stab1 wrote thresholds (Hb below 10, Hct below 30, eGFR below 45) and agreed on 88 of 99.
- The record rule went the other way: 58 of 69 agreeing in round 3, 45 of 65 in stab1, where it turned two
  thresholds into "present".

The marking also differed: round 3's g1 held sec_ind/p_3, stab1's held p_18 in its place. The swing is run-to-run
variance in marking and drafting. Pinning one example set per document type would not have changed it, because the
example set was already the same. No pinning is proposed.

**Other swings.**
- A58982: the marking put the diagnosis list in one group with the other criteria. The resulting rule is flagged
  (24 flags), and A58982-dx agrees on 49 of 89 patients.
- Program file: CMS-RCD-HH and CMS-RCD-IRF were missed. Both misses are flagged.

**Unflagged in stab1 (3 rules).**
- A56462-2 (p_41) repeats a requirement of A56462-record and changes no answer.
- A56462-3 changes answers. It drafts p_45, which says the record must support a target Hgb above 12 or Hct above
  36%, as a requirement with those thresholds.
- L39237-1 changes answers. It is the list of anemia causes to consider. It cites only the lead-in sentence (p_9),
  not the list items, so the guide line 5 check does not fire. L34356 had the same gap in round 3.

A fix would flag a lead-in matching the consider wording even when no list item is cited. That is a change to frozen
code, so it waits for the project owner.

**Calibration** (`kanini_context/eval/plant5.py`, results in
`propel/baseline/results/plant5-sonnet-1.md`).
- The 86 planted copies and the 13 clean rules are regenerated from the nine development approved files. They go
  through v5's checks (the guide line 3 route check and the guide line 5 check), the Sonnet checker and the proof
  gate.
- plant5.py is measurement code outside the frozen files. plant.py's own run would use v4's client, writing v4's
  spend file and cache, and v4's route check.

| Kind | Rules | Flagged | By code checks | By the checker |
|---|---|---|---|---|
| clean (false flags) | 13 | 7 | 1 | 6 |
| dropped_condition | 10 | 8 | 2 | 7 |
| any_all_flipped | 8 | 7 | 4 | 7 |
| list_item_dropped | 8 | 7 | 3 | 5 |
| route_removed | 2 | 2 | 2 | 2 |
| threshold_changed | 5 | 5 | 5 | 4 |
| phase_swapped | 8 | 8 | 1 | 7 |
| concept_for_code | 3 | 3 | 3 | 1 |
| wrong_passage | 9 | 8 | 5 | 6 |
| restates_text | 11 | 11 | 11 | 6 |
| contradictory_condition | 8 | 8 | 8 | 8 |
| duplicate_tests | 8 | 8 | 8 | 6 |
| background_source | 6 | 6 | 6 | 4 |

Planted caught: 81 of 86 (94%). Clean rules flagged: 7 of 13.

The 5 missed:
- three L39237-record copies: dropped condition, any/all flipped, list item dropped;
- L39237: dropped condition;
- A56462-dx: wrong passage.

The 7 clean flags:
- 6 are checker findings that passed the proof gate:
  - "left out" items: A58982-dx's li_4 and li_1, the UHC cancer plan exclusions, L34356 p_8, and A56462 p_45;
  - counterexamples on A58982-record and A56462-dx.
- 1 is the code logic check on UHC step therapy.

Several of the "left out" findings name text the approved rule leaves out on purpose: advisory text, consider lists
and plan exclusions. v4's last calibration (n4) gave 43 of 48 caught and 4 of 9 clean flagged, on fewer rules.

## Three general checks and a re-freeze (15 December 2026)

On the project owner's instruction. Re-frozen once: 71ff97a976053cda to 775cc3fd2fd0bad0 (38 files: checker.py is
new). Nothing was spent.

**1. Guide line 5 without the items (kind: a consider list drafted as a rule, citing only its lead-in).** The check
now flags a rule in two cases:
- its only cited passage, apart from list items, is one node that introduces a list (a list item names it as its
  lead-in, or it ends with a colon) and says the list is to be considered, ruled out or excluded. The items need not
  be cited.
- it cites only the items of such a list.

A rule that cites other passages too is not flagged. That is how a record rule holds the list as one item.

**2. Dropped thresholds (kind: a number in the document drafted as "present").** A test with no value on a lab
element (Hb, Hct, eGFR, creatinine clearance, serum creatinine, ferritin, TSAT) is flagged when the cited passage
states a number with a unit for that element. The element's name must come first in the sentence, at most 60
characters before the number. It is not flagged when the rule already has a valued test of that element; that is how
one test per phase is written.

On its first version, the check flagged one approved rule. L39237-record cites "Evidence-based medical literature
describes a significant increase in ESA administration risk associated with hematocrit levels > 36%." That sentence
is background, not a limit. So the check now skips sentences that report risk, literature or evidence. After that it
flags none of the 13 approved rules.

**3. The checker gets the six field guide lines.** `checker.py` gives the checker the six guide lines the extractor
gets (guides.text). They follow v4's checker prompt under a heading saying that a difference the guide settles is not
a finding. The proof gate and the answer format are v4's. run.check_rule uses it, and so does plant5.py.

The checker prompt changed, so the checker's cached answers no longer apply. Its effect is measured only on the next
paid run.

**Tests.** Five new tests:
- guide line 5 with the lead-in only, and the cases it does not flag;
- the threshold check flags;
- the threshold check passes valued tests, background sentences and text with no number;
- the checker prompt carries the six lines;
- check_rule uses the new checker and checks.

All suites pass.

**Offline rerun on the saved drafts** (code checks only; no model call):

| Run | Guide line 5, new flags | Threshold, new flags | Decision-changing unflagged errors now caught |
|---|---|---|---|
| r1 | none | A58982-3 (Hb < 10 g/dL, TSAT at least 20%, ferritin at least 100 ng/mL) | 0 of 1 (A56462-2, a matched rule with the wrong logic) |
| r2 | L34356-0, L39237-1 | A58982-3 (same three) | 1 of 1 (L34356-0) |
| r3 | L34356-0 | L39237-0 (Hb < 10 g/dL, HCT < 30%, GFR less than 45 mL/min) | none to catch |
| stab1 | L39237-1 | L39237-4 (TSAT at least 20%, ferritin at least 100 ng/mL) | 1 of 2 (L39237-1) |

On the calibration set, the code-only pass gives:
- no new flag on the 13 clean rules;
- 1 wrong-passage copy and 2 background-source copies newly flagged by the threshold check.

**Round 3's L39237 "present" criteria rule (L39237-0)** was already flagged, by the checker, the logic and scope
checks, the list check and the quote check. The threshold check now adds a direct reason: three dropped numbers.

**Still not caught by code:**
- stab1's A56462-3. Its tests carry values. It drafts advisory text (sec_text/p_45) as a rule, and whether that text
  is a requirement is the project owner's decision.
- r1's A56462-2, with the wrong logic on a matched rule.

The checker with the guide lines may catch either; that is measured next week.

## Guide line 7, the A56462 p_45 proposal and a re-freeze (15 December 2026)

**The decision.** The project owner decided on A56462 sec_text/p_45 (page 6, under the heading "Not Applicable"):
- stab1's A56462-3 is wrong. It made "Hgb above 12" a threshold the patient must meet, where the text says that
  aiming above it must be justified in the medical record.
- The approved A56462-record is also incomplete.

**The proposal.** `kanini_context/curation/proposed/mcd-article-a56462-p45.md`, with the ready file
`kanini_context/curation/proposed/files/mcd-article-a56462-p45.json`.
- It adds two notes, not tests, to A56462-record's payload `applies_when`, in the same form as L39237-record ("Not
  modelled as tests: ..."):
  - "delayed reductions or reductions of less than 25% must be justified in the medical record";
  - "the medical record must support the necessity of a target Hgb greater than 12 g/dL or Hct greater than 36%".
- Nothing else changes, so no patient answer changes. The rule checks give no findings on it, as on the approved
  file.
- It is not approved. The approved file is unchanged.

**Guide line 7** (wording by the project owner): "A sentence that says the record must justify or support exceeding a
limit, or a dose change, is a documentation note. It is not a threshold the patient must meet."
- Source: the decision above on A56462 sec_text/p_45. It is consistent with L39237-record, which holds "delayed
  reductions or reductions of less than 25% must be justified" as a note.
- The extractor and the checker both read it (guides.text). The guide list is now seven lines.
- No code check enforces it.

**Re-freeze.** 775cc3fd2fd0bad0 to 58188777c44a0352, with guide line 7 as the only change. The drafting and checker
prompts changed, so the next paid run gets no cached answers for those calls.

**Tests.** The guide count test now expects seven lines, and one new test checks that line 7 reaches both the
extractor and the checker. 178 pass and 1 is skipped (v5, golden v5, v4, v3, golden eval, update); approve passes
8 (without the fingerprint test).

**Offline rerun.** The same as the section above. Guide line 7 changes prompts, not code checks.
- Guide line 5 now catches L34356-0 (r2, r3) and L39237-1 (r2, stab1).
- The threshold check catches A58982-3 (r1, r2), L39237-0 (r3) and L39237-4 (stab1).
- No approved rule is flagged.
- Of the decision-changing unflagged errors:
  - r2's L34356-0 and stab1's L39237-1 are now caught;
  - stab1's A56462-3 and r1's A56462-2 are not caught by code.

  Guide line 7 is aimed at the drafting mistake behind A56462-3. Whether it prevents that draft, or helps the
  checker flag it, is measured only on next week's paid run.

No paid call this week. Week spend stays at $35.59 of $45.

## The p_45 approval and the rescore (15 December 2026)

The project owner approved the A56462 p_45 change: A56462-record now carries both notes. The approved file matches
the proposal file, apart from its review block. v4 (A: dev-stab7 and held-1; B: dev-stab6 and held-2) and v5 (r1
with repairs undone, r2, r3, stab1) were rescored with no model call. Every number is the same as before. The notes
sit in `applies_when`, which is neither a scored field nor a test, so no field or patient answer changes.

| Measure | v4 A | v4 B | v5 r1 | v5 r2 | v5 r3 | v5 stab1 |
|---|---|---|---|---|---|---|
| Fields right | 274/365 | 241/333 | 274/374 | 279/374 | 298/395 | 301/390 |
| Patient answers agreeing | 304/491 | 323/495 | 362/523 | 404/551 | 378/505 | 442/589 |
| Rules right on every patient | 7 | 6 | 4 | 5 | 6 | 5 |
| Unflagged errors, field / rule | 0/0 | 0/0 | 14/1 | 2/2 | 3/2 | 3/3 |
| Unflagged errors changing a patient answer | 0 | 0 | 1 | 1 | 0 | 2 |
| Flag rate | 12/15 | 11/14 | 11/15 | 14/19 | 16/21 | 13/19 |
| Flag precision | 8/12 | 7/11 | 7/11 | 8/14 | 8/16 | 9/13 |
| Recall | 12/13 | 11/13 | 11/13 | 12/13 | 13/13 | 13/13 |
| Program entries missed | 1 | 1 | 0 | 0 | 0 | 2 |
| Extra rules | 3 | 3 | 4 | 7 | 8 | 6 |

**Open question for the project owner: L34356's disputed phase.** The kidney-function tests (L34356 Coverage
Criteria B, page 8) are marked "initial" in the approved file and listed as disputed in split.json. The passage was
quoted to the project owner, who will decide whether they stay "initial" or become "both" under guide line 1. The
split.json note is unchanged.

## The L34356 phase decision and the rescore (15 December 2026)

**Decision.** In L34356 Coverage Criteria B (page 8), the project owner set the three kidney-function tests of item 2
to phase "both": serum creatinine, creatinine clearance and GFR. The Hb and Hct tests of item 1 stay "initial" ("at
initiation of therapy"). The reason: item 2 states no phase and section B has no continuation wording, so guide line 1
applies. This is the same reading as the L39237 GFR decision.

The proposal is `curation/proposed/mcd-lcd-l34356-phase.md`, with the file `curation/proposed/files/mcd-lcd-l34356.json`.
It was approved with approve.py, and the approved file matches the proposal apart from its review block.

split.json's gold_disputed entry for L34356 is now marked resolved, with this reason. Its field list is empty, and
the old list is kept as `fields_were`. This replaces the earlier rule that the note stays unchanged, on the project
owner's instruction.

**Rescore.** No model call. Results are in `propel/baseline/results/v5-rescore-l34356-20261215.md` and `.json`.

| Measure | v4 A | v4 B | v5 r1 | v5 r2 | v5 r3 | v5 stab1 |
|---|---|---|---|---|---|---|
| Fields right | 271/365 | 238/333 | 277/374 | 282/374 | 301/395 | 304/390 |
| Patient answers agreeing | 298/491 | 317/495 | 368/523 | 410/551 | 384/505 | 448/589 |
| Rules right on every patient | 6 | 5 | 5 | 6 | 7 | 6 |
| Unflagged errors, field / rule | 0/0 | 0/0 | 14/1 | 2/2 | 3/2 | 3/3 |
| Unflagged errors changing a patient answer | 0 | 0 | 1 | 1 | 0 | 2 |
| Flag rate | 12/15 | 11/14 | 11/15 | 14/19 | 16/21 | 13/19 |
| Flag precision | 8/12 | 7/11 | 7/11 | 8/14 | 8/16 | 9/13 |
| Recall | 12/13 | 11/13 | 11/13 | 12/13 | 13/13 | 13/13 |
| Program entries missed | 1 | 1 | 0 | 0 | 0 | 2 |
| Extra rules | 3 | 3 | 4 | 7 | 8 | 6 |

**What moved, and why.** Only L34356's scores moved. The cause is the change to the approved file, not a change in
either version: no draft and no code changed.
- v4 drafted the kidney tests as "initial", matching the old approved file. It loses 3 fields and 6 patient answers
  in each of held-1 and held-2, and the L34356 rule is no longer right on every patient.
- v5 drafted them as "both" (guide line 1). It gains 3 fields and 6 patient answers in every run, and the rule is now
  right on every patient (79 of 79).
- The flag and unflagged measures do not change.
- The three disputed-field errors that v5 runs had are now ordinary agreements.

As a result, rules right on every patient are now v4 A 6 and v4 B 5, against v5 r3 7 and stab1 6. Before the decision
they were 7 and 6 against 6 and 5.

## The v5 held-out set and the guards (15 December 2026)

The project owner chose the held-out set and committed its approved files (commit d56ecc3): mcd-lcd-l40334,
chpw-epoetin-pm136 and excellus-iv-iron-116. The same commit added registry lines for the new payers and regions.
Those approved files were not opened. Only the leak guard's code reads them, to build the fingerprints it blocks.

On the project owner's instruction:
- **Held-out list.** split.json `held_out` lists the three documents, and its "about" note says so.
- **Leak guard.** mcd-lcd-l40334 is a guarded sibling of mcd-lcd-l39237 and mcd-lcd-l34356, both ways, in scope.json
  `siblings`. While any one of the three is drafted, the approved files of all three are protected.
- **Example guard.** It takes its siblings from the leak guard (refused_sources), so no example from L39237 or L34356
  is shown while L40334 is drafted, and the reverse. Its held-out words add l40334, chpw, pm136 and excellus. The
  earlier candidates' words stay, which only makes the guard stricter.
- **Tests.** One v2 test now expects the larger protected set. Two new v5 tests cover the sibling in both guards and
  the held-out set: it is refused as examples and is never in the example library. 229 pass and 1 is skipped (v5,
  golden v5, v4, v3, v2, golden eval, update); approve passes 8.

**Re-freeze.** 58188777c44a0352 to ee1c6a10a1d25cde. The only frozen files that changed are scope.json and
examples.py; no pipeline logic changed. split.json is not a frozen file.

**Not changed, for the project owner.** The example guard's document types do not cover the two new payer prefixes:
"chpw-" and "excellus-" fall under "other", not "payer PDF". Examples for them are then picked by rule kind and the
fields in play, without the document-type match.

## L40334 guarded against its siblings' articles (21 December 2026)

**What was found.** The Phase 0 check before the held-out run found that the example guard still allowed four
examples while L40334 is drafted: A58982-dx, A58982-record, A56462-dx and A56462-record. These are the billing
articles of L40334's siblings, L39237 and L34356.

**The change.** On the project owner's instruction, one line in scope.json `siblings`: mcd-lcd-l40334 now also lists
mcd-article-a58982 and mcd-article-a56462. While L40334 is drafted:
- the leak guard protects those two articles' approved files;
- the example guard refuses their examples.

**Nothing changes for development.** For each of the nine development targets, the allowed examples, the refused
sources and the protected sources are identical before and after the change.

**Tests and freeze.** The v2 and v5 guard tests now expect the two articles. 229 pass and 1 is skipped; approve
passes 8. Re-frozen: ee1c6a10a1d25cde to d706965d3ffbd7da.

**Phase 0, redone.**
- The working tree matches the freeze.
- The leak guard protects L39237, L34356 and L40334 together, and the two articles for L40334.
- Example guard for L40334:
  - allowed (9): 422.568-b3, 422.572-a2, the three UHC MA rules, UHC step therapy and the three CareSource rules;
  - refused (7): L39237, L39237-record, L34356, A58982-dx, A58982-record, A56462-dx, A56462-record.
- Example guard for CHPW PM136 and Excellus 116: all 16 library examples allowed, since neither has a sibling in the
  library. The held-out files are never in the library.

## Phase A: stability run 2 (21 December 2026)

Frozen code d706965d3ffbd7da, fresh nonce (stab2), the same nine targets and switches as stab1. Repair was off.
81 calls cost $5.06; the week's spend is about $5.06 of $45. Scored with eval/golden.py:
`propel/baseline/results/golden-candidates-v5-dev-stab2-20261221-1011.md`.

stab1 is scored against the current approved files (A56462 p_41 and p_45, L34356 phases). stab1 ran on code
71ff97a976053cda; stab2 adds the three checks, guide line 7 and the held-out guards.

| Measure | stab1 | stab2 | Moved |
|---|---|---|---|
| Fields right | 304/390 (78%) | 263/347 (76%) | -2 points |
| Patient answers agreeing | 448/589 (76%) | 411/519 (79%) | +3 points |
| Rules right on every patient | 6/13 | 6/13 | 0 |
| Recall | 13/13 | 13/13 | 0 |
| Program entries missed | 2 | 2 | 0 |
| Extra rules | 6 | 6 | 0 |
| Flag rate | 13/19 (68%) | 15/19 (79%) | +11 points |
| Flag precision | 9/13 (69%) | 9/15 (60%) | -9 points |
| Unflagged errors, field / rule | 3/3 | 1/1 | -2 rules |
| Unflagged errors changing a patient answer | 2 | 1 | -1 |

**Unflagged errors that change a patient answer.**
- stab1 (2):
  - A56462-3: p_45 drafted as a patient threshold.
  - L39237-1: the list of anemia causes to consider.
- stab2 (1): kc:rule/esa-ckd-nd/draft-A56462-1. It drafts p_37 ("Documentation supporting the indication for ESA
  administration must be made available ... this includes Hgb/Hct and documentation of adequate iron stores") as a
  separate rule: Hb present, with no condition. The approved A56462-record asks for Hb or Hct, for patients not on
  dialysis. The extra rule changes 6 of 71 boundary patients:
  - a patient not on dialysis with Hct but no Hb on file goes from met to unknown;
  - a patient on dialysis gets an Hb requirement the approved file does not have.

  stab1 drafted the same passage as a rule too, but its checker flagged it.

**The two stab1 errors in stab2.**
- The consider list: L39237-1 is drafted again and is now flagged (guide line 5 and the checker). L34356-0, drafted
  from the lead-in only, is flagged by guide line 5 and the checker.
- p_45: no rule cites p_45 in stab2, so the patient-threshold mistake did not recur. A single run cannot say whether
  guide line 7 or run-to-run variance is the cause.

**Swings by file.**
- A58982: 55/79 fields to 41/62; 79/132 patient answers to 48/84; extra rules 0 to 1.
- L39237: 85/102 fields to 58/77; 133/164 patient answers to 109/142.
- A56462: 62/92 patient answers to 80/92; extra rules 3 to 2.
- The other six files are the same in both runs.

## Held-out finding: an LCD cannot be read from its PDF alone (21 December 2026)

The first held-out attempt (v5 held-1 to held-3, and v4 once) stopped on mcd-lcd-l40334 before any rule was
checked. It stopped in every run, at the same point (the file check, `authority.kind` missing). It cost $2.19 in all:
$1.83 for the three v5 attempts and $0.36 for v4.

Cause: `metadata.authority` takes an LCD's key and kind only from an "LCD ID L#####" line on the first two pages of
the PDF. The L40334 print has no such line there, so the entry has no kind. The run fills a missing key from the
manifest id but never a missing kind, and the file check then fails. The development LCDs never met this: L39237
has the line on page 2, and both were read from saved Medicare Coverage Database download rows.

At the project owner's direction the code is not changed. The finding is that the frozen code cannot read an LCD
from its PDF alone when it lacks the "LCD ID" line. It goes in INGEST_V5.md under errors and limits.

The download rows for L40334 were then saved, as for the development LCDs. CMS current_lcd.zip was downloaded on
21 December 2026, sha256 8ed94016...99e8c. It holds L40334 version 3 only, with revision effective 2026-07-15 and
status active. Only the L40334 rows were saved, to structured/2026-12-21/mcd-lcd-l40334-v3.json: the same files and
the same manifest record that `sources.py --mcd` writes. The other MCD records were left as they were. The rows
change how the tree is read (265 nodes from the rows; 460 from the PDF). They do not change the authority kind,
which the frozen code still takes from the PDF header. So L40334 still cannot run at the frozen code.

Fixed-base scoring was added for every report from here on. Its base is every field and every patient answer in
the approved files. A missed rule or test counts every one of its fields wrong. Patients are built from the
approved rule alone. Extra rules are counted apart. The earlier method's denominators depend on the draft:
- a missed rule counts one field per test;
- an extra test in a matched rule adds a wrong row;
- the draft's own thresholds add patients.

Development figures on the fixed base, all scored against the current approved files:

| Run | Six common documents: fields | Patient answers | Rules right on every patient | L34356, A56462, step therapy: fields | Patient answers |
|---|---|---|---|---|---|
| v4 B (dev-stab6) | 178/293 (61%) | 210/283 (74%) | 5/9 | (v4 held-out) | |
| v4 A (dev-stab7) | 211/293 (72%) | 181/283 (64%) | 5/9 | (v4 held-out) | |
| v5 stab1 | 210/293 (72%) | 242/283 (86%) | 6/9 | 94/177 (53%) | 130/184 (71%) |
| v5 stab2 | 169/293 (58%) | 212/283 (75%) | 5/9 | 94/177 (53%) | 143/184 (78%) |

v4's development set was six documents. L34356, A56462 and the UHC step therapy policy were v4's held-out set,
and v5 added them to development. On those three, v4's held-out runs (held-1 and held-2) score 60/177 fields
and 77/184 patient answers on the fixed base.

## Held-out crash fix: LCD kind from the manifest (21 December 2026)

As frozen, neither v4 nor v5 could read an LCD that has no "LCD ID" line in its header. This remains a held-out
finding. The project owner approved one fix, made the same way in both versions in `ingest/v4/draft.py`
`entry_for`, the place where a missing key is already filled. When the header gives no kind and the source id is
mcd-lcd-, the kind is set to lcd and flagged for the approver. Nothing else changed.

The offline proof was run with and without the fix, at no cost:
- Authority, entry and tree are identical for all 13 development sources in v5 and all 10 in v4.
- Replaying v5 stab2 (nonce stab2, 81 calls) and v4 dev-stab7 (nonce stab7, 52 calls) from the response cache
  gives identical drafts for every file. Both replays also match the original runs.
- Only L40334's entry changes. Its kind is now lcd, and its key stays CMS-MCD-LCD-L40334, filled from the manifest
  id as before. The approved key is LCD-L40334, so that field will score wrong.

Second held-out crash, not fixed. The CHPW and Excellus runs (v5 hc-1 to hc-3, v4 once, $2.36) stopped on CHPW.
Its edition date is not found in the document, so the edition falls back to the saved date with no quote or page,
and the file check needs `edition.locator`. As frozen, neither version can read a document whose edition date it
cannot find.

## Held-out crash fix 2: drafted edition with no quote (21 December 2026)

The second held-out finding: as frozen, neither v4 nor v5 could finish a document whose edition date it could not
find. The edition falls back to the saved date with no quote or page, and the file check needs `edition.locator`.
The project owner approved one fix, the same in both versions, in `curation/checks.py` `check_file`. On a drafted
file only (`is_draft`), an edition with no quote skips the edition quote and locator check and gets a warning. The
warning reaches the approver as a file flag on edition.valid_from. Approved files and approve.py are unchanged.
Teaching the date reader the held-out documents' wording was refused: that would be tuning on held-out documents.

The offline proof cost nothing:
- Replaying v5 stab2 and v4 dev-stab7 gives identical drafts with and without the fix. Both replays also match the
  original runs.
- check_file gives identical findings, with and without the fix, on every approved file except the three held-out
  ones, which were not opened.

During the proof, the v4 patch was first written back unchanged, by a line-ending bug in the scratch patch script.
It was found, the patch was applied again, and v4's proof was rerun on the patched code.

Key field note: for L40334, the drafted authority key is CMS-MCD-LCD-L40334, from the manifest fallback in
entry_for. Approved LCD keys use the header form LCD-L#####, so that field scores wrong in both versions. It was
left as it is, at the project owner's direction.

## Phase C: held-out run (21 December 2026)

v5 was run three times (final-1 to final-3) at freeze 36c31d1aed9973f6, and v4 once (v5set-final-1) at freeze
af2d796796627c5a. All three documents finished in every run. Both versions read L40334 from the same download
rows. The run logs give $6.90 for the new calls; the earlier crashed attempts' cached drafting was reused. Each run
was scored with golden.py --final (propel/baseline/results/golden-candidates-heldout-*-20261221-1240) and on the
fixed base.

Totals over the three documents (8 approved rules). v5 is the mean of three runs, with min and max in brackets.

| Measure | v5 | v4 |
|---|---|---|
| Fields, fixed base | 53% (42 to 67) of 263 | 104/263 (40%) |
| Patient answers, fixed base | 48% (42 to 58) of 310 | 89/310 (29%) |
| Fields, current method | 64% (55 to 73) | 104/179 (58%) |
| Patient answers, current method | 54% (41 to 65) | 119/366 (33%) |
| Recall | 83% (6 to 7 of 8) | 7/8 |
| Extra rules | 4.0 (1 to 8) | 1 |
| Flag rate | 100% in every run | 8/8 |
| Flag precision | 67% (43 to 88) | 7/8 |
| Unflagged errors changing a patient answer | 1, 1, 2 | 1 |
| Rules right on every patient, fixed base | 2, 2, 1 of 8 | 1 of 8 |

Every drafted held-out rule was flagged, in both versions. Every unflagged error is either a missed Excellus rule or
the bindings field of the two payer files.
- Missed rules: kc:rule/J1439/excellus-ma-ida (v5 runs 1 and 3; 0 of 49 boundary patients agree) and
  kc:rule/J1439/excellus-ma-records (v5 runs 2 and 3 and v4; 0 of 21 agree).
- The bindings field changes no patient answer.
