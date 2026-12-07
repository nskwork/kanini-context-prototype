# Validating the conversion from documents to rules (interim)

Interim report, 24 November 2026. For internal review; slides come later.

Follow-up: the ingestion agent v2 (two measured steps toward 100% extraction accuracy) is reported in [INGEST_V2.md](INGEST_V2.md).

The question this answers: "Anyone can put PDFs in a database. How do you prove the conversion is accurate? Isn't your check just a grep that the number appears?" The work below adds stronger checks, shows which layer catches which kind of error, scores decisions by risk on a test bench, and scores an ingestion agent's drafts against the approved rules.

## 1. Summary

1. **Logic check.** A sixth automated check compares the quote's wording with the structured rule (comparators, "and" against "or", exceptions, units, lookbacks). On the 9 approved files it flags 1 rule: the UHC step therapy rule says "within the past 365 days" but has no lookback field. It is a warning for review; the file was not changed.
2. **Mutation test.** 10 errors were injected into copies of approved files, one per copy. All 10 were caught, each by the layer expected. A "less than" changed to "at most" passes the numbers check and is caught only by the logic check and the meaning check.
3. **Test bench, KANINI Context with no AI.** 121 synthetic orders. With a freshly synced client copy: 0 critical, 1 serious, 8 other wrong, 9 safe escalations, 103 correct. 51 of the 64 orders that have a definite expected answer were answered definitely and correctly (automation rate 42.1% of all orders). None of the 121 expected answers is confirmed by an expert yet; the 1 serious and 8 other wrong are disputed rows, not confirmed errors.
4. **Ingestion agent.** One run per source with gpt-5-mini: 145 model calls, about 645,000 tokens in and 214,000 out. 163 of 259 fields matched the approved rules (63%), from 100% on LCD L34356 to 7% on the CMS programs. The drafts produced 47 meaning disagreements on synthetic patients and 39 rules the approved files do not have.
5. **What the checks caught.** 8 of 9 drafts failed the checks and could not load; the 1 that passed was fully correct. No wrong draft got through. Error by error, the checks flagged 46 of 100. The ones they missed (standard against expedited hours, rules left out of uncited pages, extra rules) sat in blocked files and show where to strengthen them next.

## 2. The safety layers

| Layer | What it does |
|---|---|
| Quote | Every quote is found word for word on the page (or the column of the page) its locator names. |
| Numbers | Every threshold, hour count and code in a rule appears in that rule's quote. |
| Negation | A quote that says "not required" or "exempt" cannot produce required = true. |
| Schema | Every payload fits its rule kind's schema; every condition and test names a registered fact or data element. |
| Codes | Every HCPCS code on a cited page is drafted, or listed as not drafted with a reason. |
| Logic (new) | The quote's wording agrees with the rule: comparators, "and" or "or", exceptions, units, lookbacks. Blocks drafts; warns on other files. |
| Meaning check (new) | Synthetic patients around every threshold go through the approved and the drafted rule; any different answer is an error, even when every number is in the quote. |
| Targeted second check (new) | For each drafted rule, one small model call reads only the quote, the two sentences after it and the rule, and answers: and/or, comparators, a left-out exception. A "no" sends the draft back for repair. |
| Human approval | A person reads each rule with its page and quote and approves it (`curation/approve.py`). Drafts never load (`curation/load.py` refuses them, even in a test build). |
| Change detection | Sources are checked on a schedule. A changed PDF is now compared by the text of the pages the rules cite before a change is flagged. |

## 3. Mutation test

Copies of approved files, one injected error each. Each copy is marked as a draft, as an agent's draft would be. Source: `propel/baseline/results/golden-mutations-20261124-2150.json`.

| Injected error | Caught by |
|---|---|
| L39237 GFR test "less than" changed to "at most" (lt to le) | logic, meaning check, field comparison (numbers passes: 45 is still in the quote) |
| L39237 GFR threshold 45 changed to 54 | numbers, meaning check, field comparison |
| L39237 Hb and HCT group "any" changed to "all" | logic, meaning check, field comparison |
| L39237 creatinine lookback (1 month) removed | logic, meaning check, field comparison |
| A58982 code J0888 dropped | codes, field comparison |
| L34356 locator page 8 changed to 9 | quote, field comparison |
| 42 CFR 422.572 expedited hours 24 changed to 72 | numbers, meaning check, field comparison |
| UHC emergency exemption made "required = true" | negation, meaning check, field comparison |
| L39237 bound to J15 instead of JJ | field comparison only |
| UHC emergency exemption removed | field comparison only |

Two errors are seen only by the field comparison against an approved file. A wrong region binding leaves every quote, number and code intact. A rule left out entirely leaves nothing for the logic check to read: no remaining quote mentions the emergency exception. Both are why human approval stays a layer, and why new documents need a second reviewer until the agent has a track record.

## 4. Test bench

**How the orders were built.** 121 synthetic orders (`kanini_context/eval/bench/orders.json`, fixed seed 20261124, no PHI), stratified across: Tennessee (53), Ohio (34), Kentucky, Georgia, North Carolina, South Carolina, Virginia, West Virginia and Alabama; covered states with no LCD in the pack (Texas, Florida, California); two states outside the pack (Minnesota, Colorado); Original Medicare (94), the UHC Medicare Advantage plan (25) and an unknown plan (2); the ESA codes J0881, J0885, J0888 and Q5106, J1439 (IV iron) and an unrelated code; dates before an edition, between editions, inside, and after the pack; Hb, HCT, eGFR, serum creatinine and creatinine clearance below, at and above each threshold; missing labs; stale creatinine; implausible values; dialysis status; continuation requests.

**Expected answers do not come from KANINI Context.** Each order has a proposed answer worked out by a small hand-written reading of the documents' own quotes (`bench.py`, `REFERENCE`), with the source, page and quote, and empty fields for an expert's confirmed answer. `kanini_context/eval/bench/review_sheet.csv` has one row per order with the inputs, the proposed answer, the reason, the quote and page, the KANINI Context answer, and empty "Correct? (yes/no)" and "Correct answer" columns.

**Categories.** Critical: says "no PA needed" when PA is required. Serious: says the criteria are met when they are not. Other wrong: any other wrong definite answer. Safe escalation: "send to staff" or "not yet known" when a definite answer existed. Correct.

**Results, KANINI Context with no AI** (`kc_api.evaluate_order` on the client database). Two runs, because the client copy last synced on 19 November: past 48 hours, answers that rest on an insurer's list are held for staff.

| Run | Critical | Serious | Other wrong | Safe escalation | Correct | Automation rate |
|---|---|---|---|---|---|---|
| As of a fresh sync (recorded 19 Nov, one hour after the last sync) | 0 | 1 | 8 | 9 | 103 | 42.1% |
| As of today (client copy 5 days since sync) | 0 | 1 | 8 | 15 | 97 | 37.2% |

The critical rate is 0% in both. The 6 extra escalations today are the sync safety net at work: UHC answers held because the copy is out of date. All 121 expected answers are still unconfirmed.

**Disputed rows** (18 in the fresh-sync run), not resolved here:

| Orders | Proposed (from the quotes) | KANINI Context | The question for the expert |
|---|---|---|---|
| B114, B115, B116 (dialysis) | send to staff | no PA needed | The quoted criteria are for CKD NOT on dialysis. Is "proceed" right for a dialysis patient, or should the answer say the dialysis criteria were not checked? |
| B119 (continuation, eGFR 48, Tennessee) | criteria not met | criteria met (serious) | Only the Hb/HCT line of L39237 says "at initiation of therapy". The approved rule applies GFR < 45 at initiation only. Does GFR apply to continuation? |
| B121 (continuation, Ohio, no renal lab) | needs facts | criteria met | The same question for L34356 item 2. |
| B054 (Ohio, J0888) | send to staff | criteria met | A56462 lists J0881, J0885 and Q5106, not J0888. Does the J15 billing article apply to J0888? |
| B066, B073, B081 (UHC, J0885, cancer diagnosis) | PA required | criteria not met | KANINI Context applies the CKD criteria to a cancer patient. Should a cancer diagnosis route to the chemotherapy criteria instead? |
| B069, B076 (UHC, urgent care, ESA) | exempt | needs facts | UHC exempts urgent care from PA; KANINI Context still asks for the LCD labs. |
| B065, B070, B072, B077 (UHC, ESA, no cancer) | no PA needed | send to staff | The UHC list does not say it is complete. KANINI Context treats it as an open list and escalates; the proposed answer reads it as the list of what needs PA. |
| B084, B085, B086 (Original Medicare, J1439) | no PA needed | send to staff | No CMS program list in the pack names J1439, but the pack screened the programs only for ESAs. |

## 5. Ingestion agent

**How it works** (`kanini_context/ingest/extract.py`). Inputs: the manifest entry; the relevant pages only, with page numbers and table footnotes attached; the document's header facts pinned to the prompt; the registry (rule kinds and schemas, facts, data elements, programs, plans, places); and one approved file from a different source of the same kind as a format example. The approved file of the same source is never in the prompt (tested). The model drafts the whole file in JSON mode. All six checks run; failures go back for a corrected file, at most 2 repair rounds. Each drafted rule then gets the targeted second check, whose "no" also goes back for repair. Drafts are saved with `review.status` "draft", the model, the prompt version, the repair rounds, every check and second-check result, and the tokens used. There is no approver, and the loader refuses a draft even in a test build.

**Runs made.** One run per source, model gpt-5-mini (Azure), prompt version `71b795e3ae87`, on 24 and 25 November (paused once to save quota, resumed from the cache). 145 model calls in all, about 645,000 tokens in and 214,000 out. The dry run planned 19 to 57 calls; the real number was higher because the agent drafted many extra rules, and each drafted rule gets its own second-check call in every round. One source (42 CFR 422.568) reached the 40-call budget and stopped cleanly with its draft saved. Drafts: `kanini_context/ingest/drafts/validation-r1/`. Scores: `propel/baseline/results/golden-candidates-20261125-1421.json`.

**Field accuracy per source** (field comparison with the approved file; "meaning errors" are synthetic patients on which the drafted and the approved rule disagree):

| Source | Checks pass | Fields right | Approved rules found | Extra rules drafted | Codes precision / recall | Meaning errors | Errors the checks flagged |
|---|---|---|---|---|---|---|---|
| LCD L34356 | yes | 47 of 47 (100%) | 1 of 1 | 0 | n/a | 0 | n/a |
| Article A56462 | no | 24 of 28 (86%) | 1 of 1 | 1 | 43% / 100% | 0 | 3 of 4 |
| Article A58982 | no | 25 of 30 (83%) | 1 of 1 | 3 | 50% / 100% | 0 | 3 of 5 |
| LCD L39237 | no | 32 of 42 (76%) | 1 of 1 | 7 | n/a | 17 | 6 of 11 |
| UHC step therapy | no | 7 of 15 (47%) | 1 of 1 | 0 | 0% / 0% | 10 | 9 of 9 |
| 42 CFR 422.572 | no | 9 of 22 (41%) | 1 of 1 | 9 | n/a | 10 | 5 of 14 |
| 42 CFR 422.568 | no | 10 of 29 (34%) | 1 of 1 | 16 | n/a | 10 | 3 of 20 |
| UHC PA list | no | 8 of 32 (25%) | 1 of 3 | 1 | n/a | 0 | 5 of 24 |
| CMS programs (7 of the 8 CMS documents in the manifest; the index of initiatives was not given to the agent) | no | 1 of 14 (7%) | 1 of 9 programs (WISeR, with wrong fields) | 2 | n/a | 0 | 12 of 13 |
| **All** | **1 of 9** | **163 of 259 (63%)** | | | | **47** | **46 of 100** |

**What the checks caught.** 8 of the 9 drafts failed the automated checks, so none of them could load. Seven failed after two repair rounds. 42 CFR 422.568 stopped when it reached the 40-call budget during its second repair round, before that round was checked. The one draft that passed, L34356, matched the approved file on every field. No wrong draft passed the checks. Counted error by error, the checks flagged 46 of the 100 field and meaning errors on the rule or file where they occur. The other 54 sit in files that were blocked anyway. They fall into three kinds, the gaps to close next (a fourth, an unknown test op, is in example 1 below):
- **Standard against expedited hours.** In both CFR drafts the agent put the expedited deadline under `standard_hours` (or the reverse). The number is in the quote, so the numbers check passes, and the logic check does not yet read the word "expedited". A rule for the logic check: "expedited" in the quote means `expedited_hours`.
- **Rules left out on pages the draft never cited.** The UHC list draft missed the J1439 and J0885 rules. The codes check looks only at pages the draft cites, so a page the agent ignores is not seen. Checking completeness against the relevant pages given to the agent would close this.
- **Extra rules.** The agent drafted rules the approved files do not have: other ESA indications in L39237 (dialysis, chemotherapy, HIV, surgery, MDS), and notice and extension rules in the CFR sections, 39 in all. No check looks for over-drafting; only the comparison with an approved file and human review see it. For a new document, the reviewer sees each one.

**What is left for human review.** Every draft. The 8 failing drafts carry their remaining failures in `review.check_failures`. The passing L34356 draft still needs an approver before it could load, like any rule file.

**Examples.**
1. *L39237, the error the logic and meaning checks exist for.* The agent drafted Hb < 10 or HCT < 30 and GFR < 45 correctly. But it tested the creatinine with an op named "presence" on the serum creatinine value, with no lookback, where the approved rule requires a creatinine result dated within the past month. The logic check flagged "the quote says 'within the past month' but no matching requirement has a lookback". "presence" is not a test the database knows, so the drafted rule can never be met. The meaning check found 17 synthetic patients answered differently: 15 that the approved rule finds met and 2 it finds not met (a stale creatinine), all "unknown" under the draft. The schema check does not validate a test's op; that is a fourth gap. The agent also reflowed the quote ("1. Anemia of CKD ...") so it no longer matched the page, which the quote check caught.
2. *42 CFR 422.572, an error only the field comparison saw.* The agent recorded the 24-hour Part B drug deadline as `standard_hours` instead of `expedited_hours`. Every number is in the quote. A plan asking for the expedited clock would get no answer from this rule. The file was blocked by other failures, but this error itself was flagged only by the comparison with the approved file.
3. *A58982, the second check can be wrong too.* The quote reads "a diagnosis code of D63.1 a diagnosis of I12.0, ... must be billed". The second check read it as D63.1 *or* a CKD code; the approved rule (and the billing practice) requires both. The second check only sends a draft back for repair; it never approves one. Here it raised a false alarm, not a false pass.

## 6. Footnotes and the PDF text check

**Footnotes.** The UHC prior authorization list has table footnotes that change a row's meaning. On page 7, codes marked "*" (J0897, J1442, J1447, J9332, Q5108, Q5110, Q5111, Q5122 and Q5125) "also require prior authorization for non-oncology diagnosis". On page 8, "*" marks procedures for which PA is not required for a list of diagnosis codes. On page 29, two different "*" footnotes sit on one page. The page text reads the columns line by line, so a footnote's words are split across lines with the next column's text. A new function, `pdftext.page_with_footnotes`, reads each footnote in its own column using pdfplumber's word positions and attaches it to every line that references it. Where two footnotes share a marker, the one that names the code wins. It feeds the ingestion agent only; the quote check still reads the page text unchanged. In A56462 (page 9) "I12.9*" and "I13.0*" have no footnote line: the meaning is in a "Note:" above the codes, which the agent's input already contains. Tests: `tests/test_footnotes.py`.

**PDF text check.** For the payer PDF and plain PDF sources, a file whose fingerprint changed is now compared by the normalised text of the pages the approved rules cite, from the new file and the saved copy. Same text: the check is recorded with outcome `changed_file_same_text` and the new fingerprint, and no change flag is raised. Different text, a missing page, or a file that cannot be read: flagged as before. A closed code list, which a screen reads whole, is compared on every page. The saved copy stays the reviewed reference. Tests with fixture PDFs built in the test, no network: `tests/test_pdf_text_check.py`.

## 7. Not done yet

- **Expert confirmation of the bench answers.** All 121 proposed answers are unconfirmed; the review sheet is ready. The disputed rows above come first.
- **New documents the agent has never seen.** The agent was scored on the 9 sources whose approved files exist. Each prompt used an approved file from a different source of the same kind as its format example. A real test is a new LCD or payer list, scored after an expert drafts its gold file.
- **The comparison with "AI loads PDFs into a database with no checks".** The same drafts, loaded without the checks and the repair loop, scored on the bench.
- **More runs when quota allows.** One run per source so far; agreement across runs needs at least three.
- **The check gaps the agent run found** (section 5): "expedited" in the logic check, completeness over the pages given to the agent, a check on test ops, and a count of extra rules for the reviewer.
- **One existing test fails**, unrelated to this work: `test_dashboard.py::test_explain_shows_the_stored_rows_behind_each_step` (a sort-order difference between SQL and Python). It fails on the original code too. The rest of the suite passes: 285 of 286.
- **The logic check on the approved step therapy rule**: the approver decides whether "within the past 365 days" should become a lookback.
- **Ingestion agent v3** (the model labels pieces and points at words; code writes the rule): see `docs/eval/INGEST_V3.md`. Held-out: 0 errors that pass every check and cross-check in three Opus runs, 66% of fields right, every rule flagged.

Prepared by NANDHU S K
