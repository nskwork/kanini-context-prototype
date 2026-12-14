# Ingestion agent v4: the whole document in view, code checks, and a checker that must prove its point

Report, 14 December 2026. Development and held-out results. For internal review.

## 1. Result in three lines

**Held-out set** (3 documents, 4 approved rules and 3 program entries; final code `93149fd29d5c2a80`; 3 runs,
scored once on 14 December 2026):

1. **Errors that pass every check: 0** in each run. But no drafted rule was clear: 14 of 14 were flagged. So the zero
   says nothing about rules the checks let through, and no upper bound can be given (0 clear rules).
2. **Field accuracy:** 69%, 68% and 66% (63 of 91, 92 and 95 fields). Without the A56462 rule approved after v3's
   held-out run: 80%, 79% and 76%.
3. **Flag rate 100%, flag precision 100%:** every drafted rule was flagged, and every flagged rule had a real error.
   Rule recall: 3 of 4 in each run. A56462's medical record rule was missed every time; only completeness flags on
   its subject point at it.

**Development set** (6 targets, 9 approved rules and 9 program entries; final code `93149fd29d5c2a80`, two runs):

1. **Errors that pass every check: 0** in both runs on the final code. Over all ten development runs: 0 in six runs,
   1 in one, 2 in one, 4 in one and 10 in the first round (section 4 lists each one).
2. **Field accuracy:** 73% (171 of 233) and 76% (202 of 266) on the final code; 70% to 76% over all ten runs.
3. **Planted errors caught:** 47 of 52 on the final code; 41 to 43 of 48 in the five runs before it. Clean approved
   rules flagged: 3 of 9 on the final code; 3 or 4 of 9 in every run.

The target of zero unflagged errors held on the final code. It did not hold in every development run, and every
miss led to a change, frozen and logged before the next run.

**Flag rate: the target is not met.** The plan aimed for 20 to 30% of drafted rules flagged for review. On the final
code, 6 of 9 (67%) and 8 of 11 (73%) drafted rules are flagged.

These development results come from the documents the code was tuned on, so zero unflagged errors there is not
proof. The held-out run is the test.

**How each number is scored.** `kanini_context/eval/golden.py` compares each draft with the approved file of the same
source, as approved on 11 December 2026. A rule is "clear" when its review record has no flag. An unflagged error is
an error on a clear rule, a clear rule that is not in the approved file, a missed rule or program entry with no
completeness flag naming it, or a wrong file-level field with no file flag. The planted-error calibration
(`kanini_context/eval/plant.py`) makes copies of the approved rules with one known mistake each and runs them through
the same code checks, checker and proof gate.

## 2. How v4 works

v4 was built in `kanini_context/ingest/v4/`. The model never writes a value. It marks passages and points at words;
code converts the words and writes the rule.

1. **Tree** (`tree.py`, code only). One tree per source: CFR sections from the saved eCFR XML, LCDs and articles from
   the saved Medicare Coverage Database rows, PDFs from `pdftext.py` and the v3 segmenter. Every node keeps its page
   and its heading chain. Tables keep every cell, also when a table runs over several pages. A how-to-obtain paragraph
   after a code list is a cell of its own.
2. **Two PDF readers** (`readers.py`, code only). Every PDF page is read by pdfplumber and by pdftotext and compared
   on letters and digits. In running text the tree takes pdftotext's words where the two differ. Codes and values are
   never changed. Every page where the readers disagree gets a flag naming the page and the words.
3. **Mark** (`mark.py`, extractor, one call per document). Every passage gets one mark: rule source, scope note,
   reference, billing or coding, or not a rule. Rule sources are grouped. A code cue scan finds passages with signs
   of a rule that the marking left out.
4. **Draft** (`draft.py`, extractor, the whole document in view and cached). One call per group. Every value points
   at exact words by node id. The v3 phrase dictionary converts the words; the existing compiler builds the rule.
   Words that do not convert become a flag, never a guess. One gate decides what may enter a rule's conditions.
5. **Code checks** (`checks.py`, the curation checks, the v3 compiler). Lists, routes, required fields, references,
   kind wording, treatment phase, restated text, contradictions, duplicate tests, background sources, completeness,
   page coverage and the two-reader comparison.
6. **Break and prove** (`breaker.py`, checker). Code writes each rule as one plain sentence. The checker sees the
   sentence and the cited passages, not the rule's JSON, and must give a test patient on whom the document and the
   rule disagree, or name what the rule left out, with the node and the words. Code keeps a finding only if it is
   proven: the words are in the named node, a left-out item is not in the rule, and the rule gives the patient a
   different answer.
7. **Review page** (`review.py`). One HTML page per draft: the cited words highlighted, the rule as a sentence,
   boundary patients, and only what is flagged and why. A random 10% of clear rules is marked "check anyway".

Drafts go to `kanini_context/ingest/drafts/` with `review.status = "draft"` and no approver. They are never loaded.

| Layer | What it catches | Who runs it |
|---|---|---|
| Phrase dictionary | Words that do not convert to a known value, unit, fact or code | Code |
| Condition gate | A condition that is not the rule's own (a deadline's speed, a patient group from another rule) | Code |
| List and logic | A list item missing; "or" read as "all" | Code |
| Route | A submission route named in the cited words that the rule does not list | Code |
| Kind and phase | Wording that contradicts the rule's kind; a phase the words do not support | Code |
| Restated, contradictory, duplicate | A rule with no tests; tests that cannot both hold; one test repeated | Code |
| Background source | A rule whose cited passages are all background or evidence | Code |
| Completeness and pages | A passage with signs of a rule and no rule; a page with no node | Code |
| Two readers | A page the two PDF readers read differently | Code |
| Checker and proof gate | A proven counterexample patient or a proven left-out item | Sonnet 5.5, then code |
| Approver | Everything; nothing auto-accepts | A person |

Extractor: Opus 5.5. Checker: Sonnet 5.5. Both through OpenRouter, with zero data retention endpoints only and data
collection denied. The planned checker from another vendor failed the zero data retention filter on this key (section
8). The leak guard (`leakguard.py`) stops any call that contains an approved file's text, unless the words are the
document's own text.

## 3. Results

### Held-out set (scored once)

Three runs on each of the three held-out documents with the final code `93149fd29d5c2a80`, each with a fresh cache
nonce, scored once with `--final` on 14 December 2026. Checker: Sonnet 5.5. L34356 and A56462 are read from the
saved Medicare Coverage Database rows (versions 35 and 38, saved 10 December 2026); the UHC policy from its PDF.

| Run | Document | Fields right | Rules drafted | Flagged | Unflagged errors | Missed | Extra |
|---|---|---|---|---|---|---|---|
| 1 | A56462 | 10 of 28 | 1 | 1 | 0 | 1 | 0 |
| 1 | L34356 | 46 of 47 | 1 | 1 | 0 | 0 | 0 |
| 1 | UHC step therapy | 7 of 16 | 2 | 2 | 0 | 0 | 1 |
| 2 | A56462 | 10 of 28 | 1 | 1 | 0 | 1 | 0 |
| 2 | L34356 | 46 of 48 | 2 | 2 | 0 | 0 | 1 |
| 2 | UHC step therapy | 7 of 16 | 2 | 2 | 0 | 0 | 1 |
| 3 | A56462 | 11 of 31 | 1 | 1 | 0 | 1 | 0 |
| 3 | L34356 | 45 of 48 | 2 | 2 | 0 | 0 | 1 |
| 3 | UHC step therapy | 7 of 16 | 2 | 2 | 0 | 0 | 1 |

| Measure | Run 1 | Run 2 | Run 3 | Total |
|---|---|---|---|---|
| Unflagged errors (of clear rules) | 0 of 0 | 0 of 0 | 0 of 0 | 0 of 0 |
| 95% upper bound on unflagged errors | none (no clear rule) | none | none | none |
| Flag rate | 4 of 4 | 5 of 5 | 5 of 5 | 14 of 14 (100%) |
| Flag precision (flagged rules with a real error) | 4 of 4 | 5 of 5 | 5 of 5 | 14 of 14 (100%) |
| Rule recall | 3 of 4 | 3 of 4 | 3 of 4 | 9 of 12 (75%) |
| Program entries missed | 0 of 3 | 0 of 3 | 0 of 3 | 0 of 9 |
| Field accuracy | 63 of 91 (69%) | 63 of 92 (68%) | 63 of 95 (66%) | 189 of 278 (68%) |
| Missed rules / extra rules | 1 / 1 | 1 / 2 | 1 / 2 | 3 / 5 |
| Two-reader page flags | 9 | 9 | 9 | 27 (the same 9 UHC pages) |
| Cost | $1.17 | $0.84 | $0.87 | $2.88 |

An unflagged error counts as in section 1. The missed A56462 record rule is not counted as unflagged, because
completeness flags name its subject (in-scope passages no kept rule cites). The 95% upper bound is the exact
one-sided bound on the share of clear rules with an error; with no clear rule it cannot be given.

**L34356's disputed fields** (initial against continuation for the kidney-function tests, `split.json`), scored
separately as in v3: 0 errors on them in each run (v3: 0, 3 and 3).

**What went wrong, every run (all flagged):**

- **A56462 diagnosis rule:** drafted as a documentation requirement instead of coverage criteria, cited at page 6
  instead of 9, without D63.1 and the CKD-not-on-dialysis codes; "all" read as "any" in runs 1 and 2; three
  kidney-function tests added in run 3.
- **A56462 medical record rule:** missed in every run (12 fields).
- **UHC step therapy:** the J1439 rule was drafted as approval required instead of a documentation requirement, at
  page 2 instead of 8, without its condition (not on dialysis) and without its three items (preferred trials,
  intolerance, continuation within 365 days). The kind check flagged the kind in every run. Part of the items went
  to a second rule on IV iron at page 8, which the scorer counts as extra; there the checker named left-out items
  (the trial in every run, intolerance in run 2) and the quote check failed in every run. Wrong authority key in
  every run.
- **L34356:** right apart from the not-modelled notes; one creatinine unit wrong in run 3; one extra rule in runs 2
  and 3.

The two readers disagree on 9 UHC pages (1, 5, 7, 8, 9, 12, 19, 22 and 23), mostly over a list marker at a line
end. The MCD documents come from saved rows, so they get no reader check.

Results files (`propel/baseline/results/`): `golden-candidates-v4-heldout-1-20261214-0942`, `-2-` and `-3-`.
Drafts: `kanini_context/ingest/drafts/v4-held-1` to `v4-held-3` (not committed).

### v3 and v4 on the same three documents

v3: three Opus runs on 3 December 2026, as reported in INGEST_V3.md, scored against the approved files of that
date. A56462's medical record rule was approved on 7 December 2026, after v3's run, so v4 is scored on one more rule
(12 more fields). The like-for-like figures leave it out.

| Measure | v3 (3 runs) | v4 (3 runs) |
|---|---|---|
| Unflagged errors | 0 | 0 |
| Flag rate | 30 of 30 (100%) | 14 of 14 (100%) |
| Flag precision | 30 of 30 (100%) | 14 of 14 (100%) |
| Rule recall | 9 of 9 | 9 of 12; 9 of 9 on the rules v3 was scored on |
| Extra rules | 21 | 5 |
| Field accuracy | 158 of 240 (66%) | 189 of 278 (68%); like for like 189 of 242 (78%) |
| L34356 fields | 92 of 117 (79%) | 137 of 143 (96%) |
| A56462 fields | 30 of 48 (63%) | 31 of 87 (36%); like for like 31 of 51 (61%) |
| UHC step therapy fields | 36 of 75 (48%) | 21 of 48 (44%) |
| Errors on L34356's disputed fields | 6 | 0 |
| Two-reader page flags | not checked | 9 per run |
| Cost per pass | $2.00 | $0.84 to $1.17 |

v4 drafts fewer extra rules and gets L34356 nearly right. It is no better on the UHC rule and A56462's diagnosis
rule, and it misses A56462's record rule. Neither version leaves any held-out rule clear.

### Development set

All runs rescored against the approved files of 11 December 2026.

| Run | Code | Fields right | Rules drafted | Flagged | Unflagged errors | Missed rules | Program entries missed | Extra rules |
|---|---|---|---|---|---|---|---|---|
| Round 1 | development | 158 of 224 (71%) | 13 | 9 | **10** | 2 | 9 of 9 | 6 |
| Round 2 | development | 141 of 202 (70%) | 8 | 5 | **2** | 2 | 2 of 9 | 1 |
| Round 3 | first freeze | 184 of 256 (72%) | 9 | 6 | 0 | 1 | 2 of 9 | 1 |
| Stability 1 | first freeze | 175 of 237 (74%) | 10 | 7 | 0 | 1 | 3 of 9 | 2 |
| Stability 2 | first freeze | 181 of 246 (74%) | 11 | 7 | **1** | 1 | 2 of 9 | 3 |
| Stability 3 | `0f23b1422d0e4a0f` | 184 of 253 (73%) | 11 | 8 | 0 | 1 | 3 of 9 | 3 |
| Stability 4 | `39b42d08e77dfcd8` | 192 of 261 (74%) | 9 | 6 | 0 | 1 | 2 of 9 | 1 |
| Stability 5 | `19df7a520b7c5e7f` | 187 of 259 (72%) | 9 | 5 | **4** | 1 | 0 of 9 | 1 |
| Stability 6 | `93149fd29d5c2a80` | 171 of 233 (73%) | 9 | 6 | 0 | 1 | 2 of 9 | 1 |
| Stability 7 | `93149fd29d5c2a80` | 202 of 266 (76%) | 11 | 8 | 0 | 0 | 2 of 9 | 2 |

A missed rule or program entry counts as an unflagged error only when no completeness flag names it. The field count
differs between runs because a rule with more tests scores more fields. Results files
(`propel/baseline/results/`): `golden-candidates-v4-dev-*-final-*`, `golden-candidates-v4-dev-stab6-*` and
`golden-candidates-v4-dev-stab7-*`. The rounds and every change are in `docs/eval/v4-dev-log.md`.

### Planted-error calibration

Six runs with the Sonnet checker, each with its own cache nonce. Runs 1 to 5 hold 48 planted copies; the final run
adds the background_source kind (52 copies). Runs 1 to 4 ran on code `39b42d08e77dfcd8`, run 5 on
`19df7a520b7c5e7f`, run 6 on the final code. Run 1 used the approved files from before the 11 December approvals.

| Kind | Copies | Caught per run | Average | Range |
|---|---|---|---|---|
| dropped_condition | 6 | 3, 3, 4, 3, 3, 3 | 3.2 (53%) | 3 to 4 |
| any_all_flipped | 4 | 2, 2, 2, 2, 2, 2 | 2.0 (50%) | 2 |
| list_item_dropped | 4 | 2, 3, 3, 4, 3, 4 | 3.2 (79%) | 2 to 4 |
| threshold_changed | 4 | 4 in every run | 4.0 (100%) | 4 |
| phase_swapped | 4 | 4 in every run | 4.0 (100%) | 4 |
| wrong_passage | 7 | 7 in every run | 7.0 (100%) | 7 |
| restates_text | 7 | 7 in every run | 7.0 (100%) | 7 |
| contradictory_condition | 4 | 4 in every run | 4.0 (100%) | 4 |
| duplicate_tests | 4 | 4 in every run | 4.0 (100%) | 4 |
| route_removed | 2 | 2 in every run | 2.0 (100%) | 2 |
| concept_for_code | 2 | 2 in every run | 2.0 (100%) | 2 |
| background_source | 4 | 4 (final run only) | 4.0 (100%) | 4 |
| **Clean rules flagged** | 9 | 4, 3, 3, 4, 4, 3 | 3.5 (39%) | 3 to 4 |

Every miss is a copy of L39237, L39237-record or A58982-record with a dropped dialysis condition, a flipped any/all,
or a dropped list item. In these the checker either says nothing, or files the difference as a left-out item while
quoting words that are in the rule. The proof gate cannot prove such a finding and throws it out. The checker prompt
and the proof gate were not tuned on these results. Results files: `plant-sonnet-tworeaders`, `-2`, `-n3`, `-n4`,
`plant-sonnet-cells` and `plant-sonnet-final`.

## 4. Every remaining error

Development, unflagged. Each one led to a change before the next run.

| Run | Document | What went wrong | Change |
|---|---|---|---|
| Round 1 | CMS program screen | 9 program entries missed with no flag naming them | Program screen rebuilt in round 2 |
| Round 1 | L39237 | An extra rule came out clear | Round 2 checks |
| Round 2 | 42 CFR 422.568 | The standard-request deadline carried the request's speed ("standard") as a condition, and came out clear | Round 3: one gate for every path into a rule's conditions |
| Stability 2 | L39237 | An extra documentation rule with nine copies of one test came out clear | Duplicate-test check and planted kind duplicate_tests |
| Stability 5 | A58982 | An eGFR < 45 coverage rule drafted from the background NKF-K/DOQI paragraph came out clear; the scorer matched it to A58982-dx, giving 4 field errors. The diagnosis-code list itself was not drafted (named by a completeness flag) | Background-source check and planted kind background_source |

The stability 2 run also drafted the same NKF-K/DOQI rule; another layer flagged it there. The background-source check
flags it in both runs, and no other drafted rule of any development run, when tried on the saved drafts.

### False flags on clean approved rules, final calibration run

| Rule | Flag | Cause |
|---|---|---|
| A58982-dx | Left out: "Serum creatinine and/or GFR"; left out: the EC-modifier sentence | Scope: the first is a documentation item covered by A58982-record; the second is noted in the approved rule as not modelled |
| J1439 | Routes "Use the Prior Authorization and Notification tool", "UnitedHealthcare Provider Portal" and "Specialty Pharmacy" not listed | The route check over-reads: the portal is where the tool lives, Specialty Pharmacy is a menu choice inside it, and the first is the same tool in other words |
| J0885 | Route "UnitedHealthcare Provider Portal"; left out: the page 7 plan exclusions | The same route over-read; the exclusions are noted in the approved rule as not modelled |

In earlier runs two more causes appeared: L39237-record's Hb/HCT phase (a real gap, fixed in the approved file),
L39237's "rapid rise in Hb" stopping rule, A58982-record's physician signature item, and J1439's phone route (a real
gap, fixed in the approved file).

## 5. Stability

Four runs on the development set after the first freeze, and two on the final code, each with a new cache nonce:

- The CFR deadline rules are right in every field (13 of 13 each) in every run since round 3.
- The UHC PA list scores 19 or 20 of 31 fields in every run but the last (28 of 31).
- The CMS program screen finds 7 of 9 approved programs in most runs (0 missed in stability 5, 3 missed in stability
  1 and 3); every missed program has a completeness flag.
- The A58982 diagnosis-code rule is the least stable: missed in stability 5, with a background rule drafted instead.
- Field accuracy moves between 72% and 76% after the first freeze.

## 6. Cost

From `kanini_context/ingest/v4/spend.json`. OpenRouter uses the cost OpenRouter reports per response.

| Run (one pass of the development set) | Cost |
|---|---|
| Rounds 1 to 3 | $1.88 to $1.93 each |
| Stability runs 1 to 7 | $2.61 to $3.11 each; final code $2.72 and $3.07 |
| One calibration run (48 or 52 planted copies and 9 clean rules) | $0.75 to $0.84 |
| Held-out runs 1 to 3 (3 documents) | $1.17, $0.84 and $0.87 |

By part, over all calls: marking $10.35, drafting $13.96 (Opus, with the document cached), checker $6.32 (Sonnet).
Total for v4: OpenRouter $33.51. The held-out runs were the week's first use: $2.88 of the $45 stop.

## 7. Freezes

The code was frozen after development round 3 and frozen again, logged each time, before any held-out run:

| Code | Change |
|---|---|
| `3b548b423f13972f` | First freeze, after round 3 |
| `0f23b1422d0e4a0f` | Duplicate-test check |
| (plant.py only) | Calibration shows the checker the whole list or section |
| `0ce81315faab55a7` | Tables over several pages; pages with no node |
| `39b42d08e77dfcd8` | Two PDF readers; the quote check accepts pdftotext's page |
| (golden.py only) | The scorer no longer stops on a sample value made for another test |
| `19df7a520b7c5e7f` | Table cell boundaries |
| `93149fd29d5c2a80` | Background-source check. Final for the held-out run |

## 8. Limits, stated plainly

- **The held-out result does not show the checks can clear a rule.** Every held-out rule was flagged, as in v3. Zero
  unflagged errors holds only because nothing was clear. The flag rate target (20 to 30%) is not met on either set.
- **A missed rule counts as flagged when a completeness flag names its subject.** A56462's record rule was missed in
  every held-out run. The flags name in-scope passages no kept rule cites, not the missing rule itself.
- **The UHC step therapy rule is wrong in the same way in every run** (kind, page, condition, items), on v3 and v4
  alike. v4 splits it into a prior authorization rule and an IV iron rule that holds part of the items. The flags
  point at both, but the approver has to put the rule back together.

- **Held-out text was printed once.** During a database test on 11 December 2026, an answer's source list printed a
  quote from the approved file of the UHC step therapy policy, a held-out source. It was not looked for and not used.
  The code changes after it (cell boundaries, background sources) came from development documents.
- **The held-out documents are not new to the project.** v1, v2 and v3 each ran all three (L34356, A56462 and the
  UHC step therapy policy), and their results are in VALIDATION.md, INGEST_V2.md and INGEST_V3.md. They are held
  out from v4's development only. L34356's approved file carries a disputed note on the kidney-function tests
  (initial request against continuation), recorded in `kanini_context/eval/split.json`; those fields are scored and
  listed separately.
- **The checker and the extractor come from one vendor.** Every route to the planned checker from another vendor
  failed the zero data retention filter on this key. The cross-vendor comparison was not done.
- **One checker in the calibration**, with no tuning on its results. Dropped conditions and flipped any/all are caught
  about half the time. The checker sometimes files a real difference as a left-out item quoting words that are in the
  rule; the proof gate then throws it out.
- **The route check over-reads** the UHC list: the portal and a menu choice inside it count as routes. Not changed.
- **The background-source check reads wording.** Passages are counted as background by mark, heading or wording such
  as "guidelines rely" or "NHANES". A rule source with that wording would be flagged; background with none of it would
  not.
- **The two PDF readers disagree on 13 pages** of the development set (A58982 2, the 42 CFR 422.572 print 2, the UHC
  PA list 1, the CMS program statistics 8). Each is flagged. The tree takes the second reader's words only in running
  text: 3 passages, all checked against the page.
- **The gold files were approved by one engineer.** Four approved files changed on 11 December 2026 after the
  calibration and the page checks found gaps (L39237 eGFR phase, L39237-record items and phase, A58982-dx note and
  quote, J0885 and J1439 phone).
- **Approval needs the second reader.** A58982's first approvals failed because pdftotext was not on the approver's
  PATH, so the quote check read the PDF with one reader. approve.py now refuses to run without pdftotext ("second
  reader not available"). The quote check itself still falls back to one reader when other tools call it; changing
  it would change the frozen hash.
- **A small set.** 9 approved rules and 9 program entries in 6 targets, one use case (ESA for anemia of CKD not on
  dialysis, and IV iron).
- **Calibration run labels.** Two calibration runs (n3 and n4) record code `19df7a520b7c5e7f`, but ran
  `39b42d08e77dfcd8`: the code hash is read when the results are written. Calibration runs with fresh cache nonces
  were started through a small wrapper that sets the nonce; no project file changed for them.
- **Tests.** With the approved files, the release build loads 25 active rules (release TEST-2026.12.0). The v3 and
  v4 tests pass, with fake models and no network. The full suite without test_dashboard passes 422 of 432. The 10
  failures (test_scope 8, test_pack 1, test_agent_live 1) are not in code this work changed. Six name the cause: an
  answer is held because sources were last confirmed on 12 November, past the 14-day freshness limit. The four
  decision-log tests find no logged decision, most likely for the same reason; not traced further. A source recheck
  by the approver clears the limit. test_dashboard was not run.

Prepared by NANDHU S K
