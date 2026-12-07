# Ingestion agent v2: two measured steps toward 100% extraction accuracy

Interim report, 25 November 2026. For internal review.

## 1. Result in three lines

1. **Field accuracy.** First run (r1): 163 of 259 fields right (63%), 163 of 220 fields of the approved files (74%). Step 1: 207 of 268 (77%), 207 of 259 approved-file fields (80%). Step 2: 184 of 235 (78%), 184 of 228 approved-file fields (81%). Under the v2 scorer, r1 is 165 of 281 (59%) and 165 of 232 (71%).
2. **Errors that would reach the approver unflagged.** r1: 0 errors in drafts that pass every check. Step 1: 0, because no step 1 draft passes every check; but 12 errors sit in 3 drafts that pass the automated checks and were stopped only by the model's own second check. Step 2: **29 errors in 6 drafts that pass every check, none with a warning on the rule.** Step 2 made the drafts slightly more accurate and the checks less able to see what is wrong.
3. **Strict catch rate** (a check names the same rule and a field of that type). r1: 11 of 100 errors with the checks as they were, 75 of 120 under the final checks. Step 1: 13 of 65. Step 2: 12 of 54.

Not 100%. Both CFR sections are now right in both steps (13 of 13 fields each), and the UHC list went from 25% to 81% to 84%. The billing articles got worse, and step 2 brought new failures that pass every check: a missed rule, a wrong rule kind, and a missing condition (section 4).

**Baseline note (Part A).** The r1 L34356 draft, the one draft that passed and scored 100%, was given the approved L39237 file as its format example (`review.example` in `drafts/validation-r1/mcd-lcd-l34356.json`). L39237 and L34356 are near-identical LCDs, so that 100% may be flattered by the example. In step 1 and step 2, no example comes from a source or its sibling, and L34356 scores 86% and 92%.

**How each number is scored.** Field accuracy compares a draft with the approved file of the same source (`kanini_context/eval/golden.py`). "Fields of the approved files" leaves out extra rules. "Passes every check" means no error from the automated checks, no "no" from the model's targeted second check, and a run that did not stop part way. Results files: `propel/baseline/results/golden-candidates-r1-checks-as-run-20261125-1536.json` (r1 as run), `golden-candidates-r1-final-checks-20261125-1702.json` (r1 under the v2 scorer and final checks), `golden-candidates-v2-step1-final-checks-20261125-1702.json` and `golden-candidates-v2-step2-20261125-2006.json`.

## 2. What changed

**Step 1: remove the guessing with code** (`kanini_context/ingest/agent_v2.py --step 1`; still one whole-file model call per source, then repair and the targeted second check).

- **Scope list** (`ingest/scope.json`). The use case's services (ESA for anemia of CKD not on dialysis: J0881, J0885, J0888, Q5106; IV iron: J1439), the rule kinds in scope, and an explicit out-of-scope list (notice content, extensions, dismissals, withdrawals, payment requests, timeframes for items and services that are not Part B drugs, and other ESA indications: dialysis, chemotherapy, HIV, surgery, MDS). It is written from the synthetic orders and the registry, not from any approved file. Out-of-scope statements go to `not_drafted` with a reason. A drafted rule outside the list is named in `review.extra_rules` and the checks warn on it.
- **Enums from the registry.** `ingest/schema.py` reads rule kinds, facts, data elements, units, programs, plans and places from `registry.sql`, and the test and condition operators from `kc_api.evaluate_requirements` and `kc_api.eval_conditions`. The model's answer is requested as JSON against that schema and validated; every schema error goes back in the repair prompt. A new check in `checks.py` blocks a draft whose test operator the database does not know, and only warns on an approved file. No approved file has such a warning.
- **Metadata computed, not guessed** (`ingest/metadata.py`). Authority key and kind, edition date, bindings and, for a payer list, endpoints come from the manifest and the document's own text: the LCD or article ID and the Contractor Information table on page 1, the revision effective date, the CFR part in the title, the plan the registry holds for the payer and program. Each value records its source (a manifest field, or a page and its words) in `review.computed`. A value code cannot compute (for example the UHC authority keys) is drafted by the model and flagged in `review.model_drafted`.
- **Whole-document scan** (`ingest/scope.py`). Every page is scanned for in-scope codes and concept words; running headers are ignored. The pages read are the code pages and two pages either side, the concept pages and the page after each, and page 1. A new completeness rule for drafts: every in-scope code anywhere in the document is drafted or listed in `not_drafted` with a reason, not only codes on cited pages.
- **CMS program screen, one document at a time.** Each of the five CMS program documents is extracted on its own call; code merges the entries, attaches each program's saved code list from the manifest's `related` field, writes a screen per in-scope concept, and checks the merged list against the CMS index page.
- **Prose-aligned intermediate format** (`ingest/compiler.py`). The model drafts decision timeframes as explicit `standard` and `expedited` parts, each with its own quote; exceptions with their quote and how each is handled; tests with operator, value, unit and lookback as written. Code compiles this into the rule format. A new logic rule: "expedited" in a timeframe quote, or in the title of the section it comes from, means `expedited_hours`, and "standard" means `standard_hours`.

**Step 2: change how the model works** (`--step 2`).

- **List the rules first (Stage A).** One call per document lists every candidate rule with page, quote, kind and in scope or not, and builds the working ledger. Code removes duplicates and checks the model's scope answer against the scope list; out-of-scope candidates go to `not_drafted` with the reason.
- **Draft each rule on its own (Stage B).** One drafting conversation per in-scope candidate, with only that rule's page and the next, the ledger, and examples chosen by rule kind from `ingest/examples/<rule_kind>/`, a bank of single rules from approved files of other sources. The source being extracted and its sibling are never chosen.
- **Read-only tools** (`ingest/tools.py`, through LiteLLM function calling): `get_page`, `search_document`, `get_section` (resolves "paragraph (b)" or "(a)(2)" inside a CFR section, or a heading), `get_related_document` (the paired billing article, from the manifest's new `related` field, taken from each document's own related-documents section with its page), `lookup_code` and `run_checks`. At most 8 tool calls per rule. Every call and result is saved in the draft's `review` block. A reference the tools cannot resolve goes to `review.unresolved_refs`; nothing is fetched.
- **Working ledger per document.** Defined terms, exceptions and carve-outs with their pages, and cross-references. Code resolves each cross-reference with the tools before Stage B and records how.
- **Per-rule repair with a guard.** A failing rule goes back alone with the exact failure messages. After a repair every check runs again; a repair that makes a check fail that passed before is rejected, and the earlier version is kept with its failures. At most 2 repair rounds per rule, and the targeted second check per rule.

**No gold leakage** (`ingest/leak.py`). The guard is the only part of the agent that reads the approved files of the source being extracted and of its sibling, and only to block them. It builds fingerprints (the reviewed hash, the rule keys, and every text of the file that is not in any saved source document, the manifest or the registry) and refuses any prompt or tool result that contains one. It stopped the first live run of step 1 before any harm: a repair prompt quoted a drafted rule key that contained the approved key by naming convention. Drafted keys now read `kc:rule/<subject>/draft-<document>-<n>`. The guard also found that a concept label in the first version of the scope list matched the label in an approved billing article word for word; it was reworded.

**Checks added after scoring step 1, before step 2 ran.** An exemption with no condition is blocked, because it would exempt every request. A second coverage rule for the same concept and conditions gets a warning. A compiler bug that narrowed an A58982 rule to one of its two programs was fixed. The step 1 drafts were made before that fix and keep the error. All three columns in section 3 are scored with the final checks.

**Step 2 was run twice.** The first attempt used its 120-call budget on 2 of 9 sources. Stage A split each LCD into single sentences (68 candidates for L39237, 30 marked in scope), and the code-side scope check let documentation statements about a concept through and drafted every coverage statement separately. Fixed in code, without changing the scope list: documentation rules only for an in-scope code, and the in-scope coverage statements for one concept merged into one drafting call, led by the statement with the most thresholds. A scope rule that dropped L34356's criteria (the LCD labels them "Anemia of ESRD" under the heading "NOT on dialysis") was also fixed. The first attempt is kept in `drafts/v2-step2-attempt1/` and its cost is counted in section 6.

## 3. Table per source

Each cell reads r1 / step 1 / step 2. All three are scored with the v2 scorer and the final checks, so the r1 numbers here differ from the r1 report. "Blocked" means the draft does not pass every check.

| Source | Field accuracy | Missed rules | Extra rules | Meaning errors | Caught strictly | Caught loosely | Errors in a draft that passes every check |
|---|---|---|---|---|---|---|---|
| LCD L39237 | 32/42 (76%) / 39/42 (93%) / 38/40 (95%) | 0 / 0 / 0 | 7 / 2 / 0 | 17 / 0 / 0 | 10/11 / 0/3 / 0/2 | 10/11 / 0/3 / 0/2 | blocked / blocked / 2 |
| LCD L34356 | 47/47 (100%) / 42/49 (86%) / 44/48 (92%) | 0 / 0 / 0 | 0 / 1 / 0 | 0 / 0 / 0 | 0/0 / 2/7 / 1/4 | 0/0 / 6/7 / 1/4 | blocked / blocked / blocked |
| Article A58982 | 25/30 (83%) / 11/19 (58%) / 11/21 (52%) | 0 / 0 / 0 | 3 / 1 / 5 | 0 / 22 / 26 | 2/5 / 1/9 / 6/11 | 4/5 / 8/9 / 7/11 | blocked / blocked / blocked |
| Article A56462 | 24/28 (86%) / 19/32 (59%) / 5/17 (29%) | 0 / 0 / 1 | 1 / 5 / 2 | 0 / 5 / 0 | 1/4 / 1/14 / 0/12 | 4/4 / 5/14 / 0/12 | blocked / blocked / 12 |
| UHC PA list | 8/32 (25%) / 26/31 (84%) / 26/32 (81%) | 2 / 0 / 0 | 1 / 0 / 0 | 0 / 16 / 8 | 4/24 / 2/7 / 0/7 | 6/24 / 3/7 / 0/7 | blocked / blocked / 7 |
| UHC step therapy | 7/15 (47%) / 18/33 (55%) / 8/15 (53%) | 0 / 0 / 0 | 0 / 0 / 0 | 10 / 0 / 10 | 6/9 / 2/15 / 0/8 | 9/9 / 15/15 / 0/8 | blocked / blocked / 8 |
| 42 CFR 422.568 | 10/29 (34%) / 13/13 (100%) / 13/13 (100%) | 0 / 0 / 0 | 16 / 0 / 0 | 10 / 0 / 0 | 19/20 / 0/0 / 0/0 | 20/20 / 0/0 / 0/0 | blocked / blocked / 0 |
| 42 CFR 422.572 | 9/22 (41%) / 13/13 (100%) / 13/13 (100%) | 0 / 0 / 0 | 9 / 0 / 0 | 10 / 0 / 0 | 12/14 / 0/0 / 0/0 | 14/14 / 0/0 / 0/0 | blocked / blocked / 0 |
| CMS programs | 3/36 (8%) / 26/36 (72%) / 26/36 (72%) | 0, 4 entries / 0 / 0 | 12 / 0 / 0 | 0 / 0 / 0 | 21/33 / 5/10 / 5/10 | 33/33 / 10/10 / 10/10 | blocked / blocked / blocked |
| **All** | 165/281 (59%) / 207/268 (77%) / 184/235 (78%) | 2, 4 entries / 0 / 1 | 49 / 9 / 7 | 47 / 43 / 44 | 75/120 / 13/65 / 12/54 | 100/120 / 47/65 / 18/54 | 0 / 0 / 29 |

The CMS screen is the same in both steps: step 2 has no rules there, so it reused step 1's per-document answers from the cache. The r1 numbers as reported in `VALIDATION.md` (the r1 checks, entries matched by key only): 163 of 259 fields, 39 extra rules, 47 meaning errors, 11 of 100 errors caught strictly and 46 loosely.

## 4. Every remaining error in step 2, grouped by cause

54 errors in all (field and meaning errors, as the scorer counts them).

**A whole rule missed, every check passes (A56462, 12 errors).** The approved rule is on page 9: "For patients with chronic kidney disease (not yet on dialysis) and anemia - must include D63.1 and one other listed diagnosis." Step 2 drafted no rule from it (10 errors), and drafted two billing-modifier statements on page 3 as rules instead (2 extra rules). Caught by: nothing. The completeness check looks for codes, and the codes were in the code list. No check asks whether each in-scope indication has a rule.

**Wrong rule kind, every check passes (UHC step therapy, 8 errors).** Quote, page 8: "Injectafer or Monoferric may be covered ... when any of the criteria listed below are satisfied". Drafted as `approval_required` instead of a documentation rule with three criteria joined by "or", so the criteria, the logic and the dialysis condition are all missing (6 errors), with 10 meaning errors on synthetic patients (1 error row). The authority key was drafted as the literal word "model" (1 error). Caught by: nothing.

**A condition left out, every check passes (UHC PA list, 7 errors).** Quote, page 7: "prior authorization required for ... drug(s) administered in an outpatient setting for a cancer diagnosis". The J0885 rule has no cancer-diagnosis condition (1 error, and 8 meaning errors in 1 row). `applies_to` was set to both where the list says nothing (1), the `submit_via` wording differs for J0885 and is missing for J1439 (2), an extra code list was drafted (1), and the authority key differs (1). Caught by: nothing.

**Billing instructions drafted as rules, and the wrong statement chosen (A58982, 11 errors).** Five claim-form instructions became rules: modifiers, value codes 48 and 49, item 19 of the CMS-1500 form (5 extra rules; the scope check warned on 1). The diagnosis rule was drafted from the lab target on page 11 ("A pre-initiation Hb level < 10 g/dL ...") instead of the diagnosis statement on page 10, so the D63.1 and CKD code tests are missing and a Hb test is invented (5 errors, 26 meaning errors in 1 row). Caught by: the logic check, strictly, on the Hb comparator; the draft is blocked.

**When a criterion applies (L39237 and L34356, 4 errors).** L39237: "Most recent creatinine within the past month prior to initiation or next dosing of ESA" was drafted as initial only; the approved rule says both. L34356: the three kidney-function tests were drafted as both; the approved rule says initial. The L34356 reading is the one `VALIDATION.md` lists as disputed for the expert (orders B119 and B121). Caught by: nothing; L39237 passes every check with this error.

**A note left out (L39237, 1 error).** The approved rule records two criteria it does not test (an FDA-approved ESA; iron monitoring per the billing article). Step 2 recorded none. Caught by: nothing.

**A code list on an LCD (L34356, 1 error).** The draft lists J0881 and J0885 as the LCD's codes; the approved LCD has none. Caught by: the codes check, strictly. The draft is also blocked because Q5106 (page 22) is neither drafted nor listed as not drafted.

**CMS program screen (10 errors).** Five authority keys differ from KANINI's naming (for example CMS-PA-OPD for CMS-PA-HOPD). RSNAT and the DMEPOS list were bound to states instead of the whole country. WISeR's edition date came out as the date the copy was saved, because the page states "Performance year 1 (PY1) 2026" and no full date. The IRF expansion was dated 2027-01-01 instead of 2026-03-02, with different places. Caught by: the quote check, loosely on all 10 and strictly on the 5 date and place errors; the merged file is blocked.

## 5. References

- **The tools in step 2.** 68 tool calls across the drafted rules: `run_checks` 47, `get_page` 13, `search_document` 6, `get_section` 2. Both `get_section` calls were the 422.572 drafting call following its own references: "paragraph (b)" and "(a)(2)". It drafted 422.572 correctly. `get_related_document` was never called by the model, so no LCD criterion was looked up in its billing article.
- **The ledger.** Stage A recorded 38 cross-references. In the live run, code resolved 2 of them before drafting. The Stage A format did not name the fields of a ledger entry, and the model put the reference under "target" where the code read "ref". This is fixed in code. Measured on the same 38 references, the fixed reader resolves 8: "(a)(2)" and "(b)(2)" in 422.568, a paragraph of 422.572, L34356 from A56462, L39237 from A58982, and the billing article from L39237 three times. It records 9 as unresolved: other CFR sections that are not saved (§ 422.122 twice, § 422.520, § 422.566(c), § 422.568 from 422.572, § 422.574, §§ 422.578 to 422.596, § 422.616, § 422.582). The rest are not paragraph or document references (an FDA label, NCD 110.21, CMS manuals, section names).
- **Related documents in the manifest.** Seven documents now carry a `related` list taken from their own related-documents section or Downloads list, with the page. Resolved: L39237 and A58982, L34356 and A56462, the ASC page and its code list, the DMEPOS page and its code list, the CMS index and the statistics report. Not in the manifest, recorded as unresolved and never fetched: A59114 and A60499 (response-to-comments articles) and NCD 110.21.
- **Unresolved in the drafts.** No step 2 draft lists an unresolved reference: the tools were not asked about any reference outside the documents. Step 1 drafts list none either.

## 6. Cost

Counted from the timestamped response cache: every model call made, including calls whose answers were later replaced.

| Run | Model calls | Tokens in | Tokens out |
|---|---|---|---|
| r1 (from `VALIDATION.md`) | 145 | about 645,000 | about 214,000 |
| Step 1 | 75 | 633,451 | 229,101 |
| Step 2, first attempt (stopped at its budget after 2 sources) | 120 | 884,006 | 274,950 |
| Step 2, final run (120 approved, then 40 more for the two CFR sections; 19 used) | 139 | 1,165,564 | 302,879 |
| Step 2 in all | 259 | 2,049,570 | 577,829 |

Step 1 includes 3 calls from a first attempt that the leak guard stopped, and a stop on an Azure server error, which is now retried. Step 2's final run alone used A58982 58 calls, mostly on billing instructions it should not have drafted. Every call was 20 seconds or more after the one before.

## 7. Limits, stated plainly

- These 9 sources were used to find the problems and then to measure the fixes. This is not an independent result. Rules in the scope list, the metadata patterns and the page-selection rules were written while looking at these documents.
- The fair test is new documents with gold files made by an expert, scored once, with no changes to the agent after seeing them.
- The gold files were approved by one engineer.
- One run per step and per source. Agreement across runs needs at least three.
- The scorer changed in one way between the first run and this one: a CMS program entry whose authority key differs from the approved key is now matched to the drafted entry from the same document with the most overlap in places and title; the key is still scored as a field. The first run is shown both as reported and under the new scorer.

Prepared by NANDHU S K
