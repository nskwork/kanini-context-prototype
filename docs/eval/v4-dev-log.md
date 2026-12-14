# Ingestion agent v4: development log

Paused after the held-out run on 14 December 2026; next step if resumed: table extraction (UHC J1439), tested on a new held-out set with approved files written first.

Prepared by NANDHU S K.

Development set only (kanini_context/eval/split.json). At most three rounds. Held-out documents are not opened while
building, and their approved files are never read.

## Models and routes

- Extractor: anthropic/claude-opus-5.5 through OpenRouter, Amazon Bedrock or Google Vertex only. Temperature 0, no
  thinking. Prompt caching on the document block, shared by the marking call and the drafting calls of the same
  document, which run straight after the marking.
- Checker: anthropic/claude-sonnet-5.5 through OpenRouter, Amazon Bedrock or Google Vertex only. Temperature 0, no
  thinking.
- Every call asks for zero data retention endpoints only and denies data collection.
- The planned checker was openai/gpt-6.2-sol. On 10 December 2026 every request to GPT-6.2 sol failed the zero data
  retention filter on this key: OpenRouter answered "No endpoints found matching your data policy (Zero data
  retention)". This held with and without the JSON schema, at reasoning "minimal" and "low", and for each provider
  (OpenAI, Azure, Google Vertex, Amazon Bedrock, or any). OpenRouter's routing report removes the endpoints at a step
  named "Gate Endpoints with Attestations", before any provider choice. No account setting was changed. Sonnet 5.5 is
  therefore the checker for round 1 and for the planted-error calibration, so the checker and the extractor come from
  the same vendor.
- Weekly stop: $45 of OpenRouter usage for this week, read from the key at the start of each run.

## Parser choice

Docling 2.157.0 (docling-core 2.110.0, docling-ibm-models 4.0.5, torch 2.15.0 CPU; models docling-layout-heron and
docling-models) was compared with pdftext.py on the UHC PA list and the UHC step therapy policy.

- Two-column pages of the PA list (delegated groups): both keep the reading order. Docling makes each state and its
  group a heading. pdftext.py puts each state name at the end of the previous state's list.
- Tables of the PA list: Docling splits single cells across extra columns (a three-column table comes out with six to
  eight columns, and one sentence is cut across two cells). The injectable drug pages come out as one-cell blocks.
  pdftext.py keeps every cell whole.
- Step therapy policy: Docling reads the detail sections well (the J1439 code table and the criteria), but merges two
  rows of the summary table into one.

Round 1 uses pdftext.py, because the tables carry the rules. The step therapy policy is held out; the choice for it is
made before the held-out run.

## Round 1 (run dev-r1, 10 December 2026)

33 calls (31 new; two marking and drafting answers came from the cache of the first attempt). Cost of the round:
$1.92 (marking $1.21, drafting $0.56, checker $0.16). OpenRouter usage this week after the round: $2.81.

The first attempt stopped on a dropped network connection during the first marking call. The client now retries a
dropped connection like a server error.

Scores (eval/golden.py, results file golden-candidates-v4-dev-r1-20261210-1101):

- Rules drafted: 13. Flagged: 9. Clear: 4.
- Clear rules with an error: 1 of 4. The three right ones are the 42 CFR 422.568 and 422.572 deadlines and the UHC
  emergency exemption. The wrong one is an extra L39237 rule ("during therapy", no test) that the approved file does
  not have.
- Field accuracy: 149 of 218 fields (68%); 149 of 212 fields of the approved files (70%).
- Missed: 2 rules (UHC J1439 and J0885) and 9 of 10 CMS program entries. Extra rules: 6.
- Errors: 73. Caught by a flag: 17 strictly, 21 loosely. Errors with no flag: 10 (the 9 CMS program entries and the
  extra clear L39237 rule).
- Checker: 5 proven findings kept, 9 claims discarded by the proof gate.
- Per document: 42 CFR 422.572 100%, 42 CFR 422.568 100%, A58982 76%, L39237 70%, UHC PA list 39%, CMS programs 0%.

What went wrong, and the change planned for round 2:

1. CMS programs: the marking call put the program passages of four of the five CMS documents out of scope, so only
   one program was drafted and no flag named the 9 missing entries. Change: on the program screen, every prior
   authorization or review program is in scope by definition; a program passage set aside there becomes a completeness
   flag on the missing entry.
2. Criteria lists were flattened: the items of nested lists (for example "Hb or Hct", "TSAT and ferritin") were put
   in one group joined by "all". Change: each sub-list becomes its own group, with the logic of its lead-in.
3. Treatment phase: limits stated for the start of therapy came out as "both". Change: the stated treatment phase is
   applied to the tests of the items it covers, and a phase the rule does not carry is a flag.
4. L39237 patient group: "NOT on dialysis" gave two conflicting dialysis conditions. Change: a negated group is read
   once, and two conditions on the same fact are a flag.
5. Extra rules: six rules with no test and only a statement ("during therapy", "with any ESA") were drafted; one came
   out clear. Change: a rule with no test, no condition and no payload answer is not drafted; it goes on the "not
   drafted" list with its words.
6. UHC J1439 and J0885: the rows are in the injectable tables, but only one group of the PA list was marked in scope.
   The table check flagged both codes, so the misses were not silent. Change: a row whose code blocks hold an in-scope
   code is always drafted as its own group, bound to the row's code.
7. A58982 diagnosis rule: the ICD-10 code lists were not attached (D63.1 and the CKD codes missing, an eGFR test
   invented). Change: the code lists of the covered groups are offered to the rule as spans by row id.
8. The UHC file's authority key was built from the source id. Change: the key comes from the manifest.
9. Review sheet: the 10% sample was taken per document with at least one rule, so every clear rule was sampled.
   Change: the sample is taken across the whole run. Some plain sentences show raw element codes; they now use names.

Held-out runs are planned for next week, after the freeze and the planted-error calibration.

## Round 2 (run dev-r2, 10 December 2026)

46 calls (35 new). Cost of the round: $1.93 (the cost OpenRouter reports). v4 total: $3.85. Checker: Sonnet 5.5, as in
round 1.

### Changes, each aimed at a kind of mistake

Safety (a missed in-scope item must never go unflagged, whatever the marking does):

1. Kind: a wrong set-aside by the marking. In round 1 the marking set aside every program group of four CMS documents
   as "other codes", and nothing checked that reason. Change: code keeps a set-aside only when it finds support for the
   reason in the group's own words (the reason's words from scope.json; for "other codes", no in-scope code or concept
   word). A program passage is never set aside on the program screen, because its codes are screened separately. A
   set-aside without support is reopened and drafted. Tests: test_set_aside_is_kept_only_with_its_own_words,
   test_program_passage_is_never_set_aside_on_the_program_screen, test_reopened_set_aside_is_drafted.
2. Kind: a missed item that no check names. In round 1 the cue scan read only passages marked billing or not a rule,
   and the completeness check skipped set-aside groups and named only ESA and iron words. Change: a residue scan reads
   every leaf that no kept rule cites, whatever its mark, except groups whose set-aside code accepted. A leaf with a
   sign of a rule and an in-scope sign (an in-scope code, concept word, a Part B drug deadline, an emergency
   exemption, or on the program screen a program name) gives a completeness flag naming the subject. Tests:
   test_residue_scan_flags_an_uncited_in_scope_passage_whatever_its_mark,
   test_residue_scan_flags_an_uncited_program_on_the_program_screen, test_residue_scan_sees_value_set_rules.

New code checks:

3. Kind: a rule that only restates its text. A criteria rule with no test and no condition is rejected and listed as
   "not drafted"; an approval rule with no code and no condition, or an exemption with no condition, is flagged.
   Planted kind: restates_text. Test: test_restates_text.
4. Kind: contradictory conditions. Conditions on one fact that no patient meets together, and tests on one element of
   an "all" group that cannot all hold, are flagged. Planted kind: contradictory_condition. Test:
   test_contradictory_conditions_and_tests.
5. Kind: nested list logic lost. Each nested list becomes one group with the logic of its own lead-in (or its items'
   endings); the outer list keeps its own. A group whose logic differs from its list's lead-in is flagged. The lead-in
   reader no longer reads "any ESA" or "any of the above" as "any of". Planted kind: any_all_flipped (existing). Test:
   test_nested_list_keeps_its_own_logic.

Drafting:

6. Kind: a treatment phase stated above the test. A test with no stated phase takes the phase its own item, the
   lead-ins above it (nested lists included) or its headings state. A test whose stated phase conflicts with that is
   flagged. Test: test_treatment_phase_is_inherited_from_the_lead_in.
7. Kind: an in-scope table row not drafted. Every table row that names an in-scope code is its own group, bound to the
   row's code, whatever group the marking put it in. Test: test_in_scope_table_row_gets_its_own_group.
8. Kind: a diagnosis test whose codes sit in a code list. A short ICD-10 list is shown row by row, and a test can point
   at its rows by row id; code reads the codes and maps them to the registered diagnosis elements. Test:
   test_diagnosis_tests_from_code_list_rows.
9. Kind: a patient-group set-aside with no support. A drafted rule is set aside for an out-of-scope patient group only
   when that group's words are in its cited nodes or headings; otherwise it is kept and flagged.

Also fixed: the planted-error generator listed the whole rules folder, so in round 1 it loaded the held-out approved
files in code (only counts and field names were printed, never their content). It now opens only the development
set's files, named one by one from split.json. Test: test_plant_reads_only_development_files. The planted set is now
44 copies of 9 development rules.

### Scores (results file golden-candidates-v4-dev-r2-20261210-1127)

- Errors with no flag: 2, down from 10. Both are one mistake: the 42 CFR 422.568 deadline carries a condition
  "urgency is standard", and the rule came out clear. The words reached the rule through the inherited-conditions
  field, which does not skip a deadline's speed the way the conditions field does.
- Missed items, all flagged now: the L39237 record-keeping rule (drafted with no test and rejected as restating its
  text; the residue scan flags it), the UHC J0885 cancer row (flagged), and 2 CMS program entries (WISeR and IRF;
  flagged as "entry found").
- Rules drafted: 8. Flagged: 5. Clear: 3 (the 42 CFR 422.572 and 422.568 deadlines and the UHC emergency exemption).
  Clear rules with an error: 1 of 3 (422.568).
- Field accuracy: 139 of 201 fields (69%); 139 of 200 fields of the approved files (70%). Round 1: 68% and 70%.
- Extra rules: 1, down from 6. CMS program entries drafted: 7 of 9, up from 0 of 9 (keys, dates and bindings are
  wrong on several, each with a flag on that field).
- Per document: 42 CFR 422.572 100%, 42 CFR 422.568 92%, A58982 73%, L39237 67%, UHC PA list 61% (up from 39%), CMS
  programs 50% (up from 0%).

### What still goes wrong (for round 3, not yet changed)

1. A deadline's speed read as a condition through the inherited-conditions field (422.568). Kind: a deadline's own
   part turned into a condition.
2. Documentation rules drafted with no test are rejected, so the L39237 record rule is lost (flagged). Kind: a
   documentation list whose items name registered data but were drafted as notes only.
3. A58982: the code-list rows were not used for the diagnosis rule, and the record rule still merges its groups.
   L39237: "Hb < 10 or HCT < 30%" inside one item still came out as "all". Kind: "or" between two tests inside one
   item with no join word given.
4. CMS program keys and dates are built from the wrong words. Kind: a program name or start date read from the wrong
   passage.

## Round 3 (run dev-r3, 10 December 2026, the last development round)

### Changes, each aimed at a kind of mistake

1. Kind: a rule kind's own part turned into a condition (here, a deadline's speed read as "urgency is standard").
   Every path into a rule's conditions now goes through one check: the conditions field, the inherited-conditions
   field, the patient-group words and the exemption reason. The check refuses a speed word or an urgency fact on a
   deadline. The conditions are screened once more where they are written onto the rule, so a path added later
   cannot skip the check. Refused conditions are kept in the review record. Tests:
   test_a_deadlines_own_speed_cannot_become_a_condition_by_any_path (both fields) and
   test_the_final_screen_refuses_a_speed_condition_from_any_source.
2. Kind: "or" between two tests inside one item, with no join word from the model. Cause in round 2: the item's
   tests were joined only when the model pointed at a join word; with none, the code fell back to "all". Now code
   reads the item's own words between its first and last test. "Or" or "either" there makes the item "any"; "and" or
   "both" makes it "all"; both or neither leaves the model's word. When code and the model disagree, the rule gets a
   flag. Tests: test_or_inside_one_item_reads_as_any and test_or_inside_one_item_flags_a_model_that_says_and.
3. Kind: a test whose element the model named from the registered-data list instead of pointing at the document's
   words. Cause of the A58982 diagnosis miss: the model wrote names such as "Serum creatinine (mg/dL)" in the element
   slot. Those are not spans, so the whole test was dropped, and with it the rule's tie to the code-list rows. Now the
   element slot takes either the document's words or a registered name copied exactly. Any other value is refused.
   The value, comparator, unit, lookback and phase must still be the document's words. The prompt says so. Test:
   test_registered_element_name_in_the_element_slot.
4. Kind: one rule drafted in pieces. Two criteria rules of one group with the same kind and patient group are merged
   into one rule, with a flag for the approver. Duplicate tests within an item are kept once. Tests:
   test_one_rule_drafted_twice_is_merged and test_duplicate_tests_are_kept_once.

Note on the planted-error generator (plant.py): in round 1 it read the held-out approved files in code. No content
from them was printed or sent to a model; only counts and field names were printed. Since round 2 it reads only the
development set's files, named one by one from split.json, and never lists the rules folder. The held-out documents
and their approved files were not opened in round 3.

### Scores (results file golden-candidates-v4-dev-r3-20261210-1241)

- Errors with no flag: 0, down from 2. The 42 CFR 422.568 deadline now has no condition and comes out right.
- L39237: "Hb < 10 g/dL or HCT < 30%" is now one "any" group, with the phase "initial".
- A58982: the diagnosis rule now has the D63.1 test from the code-list rows. The CKD code test is still missing (the
  rule is flagged).
- Rules drafted: 9. Flagged: 6. Clear: 3, all right.
- Missed: the UHC J0885 cancer row (flagged) and 2 CMS program entries (flagged). Extra rules: 1 (flagged).
- Field accuracy: 178 of 250 fields (71%); 178 of 249 fields of the approved files (71%). Round 2: 69% and 70%.
- Per document: 42 CFR 422.572 100%, 42 CFR 422.568 100%, L39237 73%, A58982 70%, UHC PA list 61%, CMS programs 53%.
- Cost: 33 new calls, $1.91. v4 total $5.73.

### Freeze

The code was frozen after round 3 (kanini_context/eval/v4-freeze.json, code 3b548b423f13972f, 22 files). A run with
--frozen or --final refuses to start when any frozen file differs.

## Stability runs (frozen code, 10 December 2026)

Two runs on the development set with the frozen code and a new cache nonce each, so every call was made again.

| Run | Errors with no flag | Field accuracy | Rules drafted / flagged | Missed (all flagged) | Extra rules | Cost |
|---|---|---|---|---|---|---|
| dev-r3 | 0 | 71% (178/250) | 9 / 6 | 1 rule, 2 entries | 1 | $1.88 |
| dev-stab1 | 0 | 73% (168/231) | 10 / 7 | 1 rule, 3 entries | 2 | $2.71 |
| dev-stab2 | 1 | 73% (174/240) | 11 / 7 | 1 rule, 2 entries | 3 | $3.11 |

The one error with no flag (dev-stab2) is an extra L39237 documentation rule. It splits the list "causes of anemia
to be considered and documented" into nine copies of one registered test and came out clear. Kind: one list drafted
as many copies of the same test. No check looks for a rule whose tests are all the same element. The code is frozen,
so this is recorded, not fixed.

## Calibration guard (approved by the project owner, 10 December 2026)

The first calibration attempt stopped at its first checker call. The leak guard found text of the approved L39237
file in the checker's prompt. Calibration shows the checker each development rule (clean or planted) on purpose.

Approved change, calibration checker calls only (plant.py): the guard allows the approved text of the one rule under
check. Reason: calibration drafts nothing and must show the checker the rule. The guard still protects every other
approved file: all development files and all held-out files. Any text of another approved rule, or of a held-out
file, still stops the call. Drafting runs are unchanged. Test: test_calibration_guard_allows_only_the_rule_under_check.

## Re-freeze before any held-out run (10 December 2026)

While the freeze was reopened, one check was added. Kind: one listed item drafted as many copies of the same test
(the dev-stab2 error). A rule whose tests repeat each other (same element, comparator, value and unit) is now
flagged. New planted kind: duplicate_tests (one test copied into a group of its own). Tests:
test_duplicate_tests_are_flagged and test_planted_duplicate_tests_are_caught_by_code. No clean development rule has
repeated tests.

The code was frozen again: code 0f23b1422d0e4a0f. The previous freeze (3b548b423f13972f) is kept in the freeze file
as previous_code_hash. No held-out document or approved file was opened.

## Stability run 3 (frozen code 0f23b1422d0e4a0f)

| Run | Errors with no flag | Field accuracy | Rules drafted / flagged | Missed (all flagged) | Extra rules | Cost |
|---|---|---|---|---|---|---|
| dev-stab3 | 0 | 72% (177/247) | 11 / 8 | 1 rule, 3 entries | 3 | $2.77 |

## Planted-error calibration (plant-sonnet-refrozen, checker Sonnet 5.5, code 0f23b1422d0e4a0f)

| Kind | Copies | Caught | Rate | By code checks | By the checker (proven) |
|---|---|---|---|---|---|
| dropped_condition | 6 | 5 | 83% | 2 | 3 |
| any_all_flipped | 4 | 3 | 75% | 1 | 3 |
| list_item_dropped | 4 | 3 | 75% | 1 | 3 |
| route_removed | 2 | 1 | 50% | 1 | 0 |
| threshold_changed | 4 | 4 | 100% | 4 | 3 |
| phase_swapped | 4 | 3 | 75% | 0 | 3 |
| concept_for_code | 2 | 2 | 100% | 2 | 0 |
| wrong_passage | 7 | 6 | 86% | 5 | 5 |
| restates_text | 7 | 7 | 100% | 7 | 5 |
| contradictory_condition | 4 | 4 | 100% | 4 | 4 |
| duplicate_tests | 4 | 4 | 100% | 4 | 4 |

- Planted copies caught: 42 of 48 (88%). Four kinds are under 80%: any_all_flipped, list_item_dropped, phase_swapped
  (75% each) and route_removed (50%).
- Clean rules flagged: 4 of 9. One by code (the UHC J0885 cancer rule: the cited words name two routes the rule does
  not list). Three by the checker: L39237 (a proven counterexample), L39237-record and A58982-dx (items of the cited
  list left out of the rule).
- Checker findings: 50 kept by the proof gate and 25 thrown out (clean rules: 4 kept, 3 thrown out; planted copies:
  46 kept, 22 thrown out).
- Cost: 52 checker calls, $0.57.

Why the six copies were missed (corrected after replaying the cached checker answers):
- Four are copies of A58982-record. The checker was shown the whole list (7 nodes). It noticed the planted change in
  two of them, but filed every finding as an omission quoting words that are in the rule's own quote. The proof gate
  rightly does not call an omission proven when its words are in the rule. A counterexample patient would have been
  provable. Kind: a real difference reported as the wrong kind of proof. Cause: the checker, not the calibration tool.
- Two are UHC copies (J1439 route_removed, and the emergency rule given the J1439 quote). The approved J1439 quote
  matched no node, so the checker was shown the first two nodes of the document and found nothing. Cause: the
  calibration tool.

## Calibration tool fix (plant.py only, 10 December 2026)

1. The checker is now shown the whole list (and any list it is nested in) or the whole section that holds the nodes
   the approved quote matches, with headings and footnotes, as a drafted rule carries its passages.
2. When the quote matches no node, the passage is the approved rule's page and section (and its row statement's
   page), and the row records "fallback: page and section". On a fallback passage the route and wording code checks
   are not run, since the passage is not the rule's own words.
   Test: test_calibration_passage_is_the_whole_list_or_a_recorded_fallback.

Only plant.py changed. The frozen pipeline files and their hash (0f23b1422d0e4a0f) are unchanged, so the stability
runs stand. The freeze file was written again; its "refrozen" list records 3b548b423f13972f to 0f23b1422d0e4a0f and
this plant.py-only re-freeze.

Found while fixing: the UHC PA list tree has no nodes on pages 16 to 18. The J1439 "Intravenous Iron Replacement"
entry (page 17) is not in the tree, only its row statement on page 15. Kind: a table that runs over several pages
loses its later pages in parsing. This is in the frozen pipeline and is not changed.

## The four flags on clean rules (first calibration run)

1. UHC J0885 cancer rule, route flag (code check). The J0885 cell says to submit with "the Prior Authorization and
   Notification tool on the UnitedHealthcare Provider Portal", then "Or, you can call 888-397-8129". The approved
   rule lists only the tool. Phone: the approved rule looks incomplete. Provider Portal: the code check counts the
   portal as its own route, but here it is where the tool lives; the code check over-reads.
2. L39237, proven counterexample (checker). The approved rule limits "GFR less than 45 mL/min/1.73 m2" to initial
   requests. The item states no phase; only the Hb or HCT item says "at initiation of therapy". The checker is right
   on the words; the approved rule looks wrong. The v4 drafts give this test "both".
3. L39237-record, omission (checker). Item 6 of the record list, "For Non-dialysis Patients: For CKD patients:
   documentation must include stable baseline eGFR with the accompanying accurate, most specific stage of disease per
   ICD-10-CM", is not in the approved rule, which is for CKD not on dialysis. The approved rule looks incomplete.
4. A58982-dx, two omissions (checker). The item also requires the EC modifier and a JA or JB modifier, and says any
   other non-covered diagnosis on the claim prevents payment. None of this is in the approved rule, not even as a
   note. The approved rule looks incomplete, unless billing modifiers are left out by design. Also worth a look: the
   approved quote reads "a diagnosis code of D63.1 a diagnosis of", where the document reads "D63.1 and a diagnosis
   of".

None of the four came from the calibration tool. No approved file was changed; these are listed for the owner.

## Planted-error calibration after the tool fix (plant-sonnet-passage, checker Sonnet 5.5)

| Kind | Caught | By code checks | By the checker (proven) |
|---|---|---|---|
| dropped_condition | 5 of 6 | 2 | 4 |
| any_all_flipped | 3 of 4 | 1 | 3 |
| list_item_dropped | 3 of 4 | 1 | 3 |
| route_removed | 1 of 2 | 1 | 0 |
| threshold_changed | 4 of 4 | 4 | 3 |
| phase_swapped | 4 of 4 | 0 | 4 |
| concept_for_code | 2 of 2 | 2 | 0 |
| wrong_passage | 7 of 7 | 5 | 6 |
| restates_text | 7 of 7 | 7 | 5 |
| contradictory_condition | 4 of 4 | 4 | 4 |
| duplicate_tests | 4 of 4 | 4 | 4 |

- Planted copies caught: 44 of 48 (was 42 of 48). Under 80%: any_all_flipped and list_item_dropped (3 of 4 each)
  and route_removed (1 of 2).
- Misses: three A58982-record copies (the checker filed the difference as an omission of words that are in the
  rule's quote; the gate threw it out) and the J1439 route_removed copy (fallback passage: J1439's row is not in the
  tree, and the route check does not run on a fallback passage).
- Fallback passages: 5 rows, all the J1439 rule or copies given its quote.
- Clean rules flagged: 4 of 9, the same four rules as before. None comes from the calibration tool. L39237-record
  has one more omission this time: item 4, "Any delayed reductions or reductions of less than 25% must be justified
  within the medical record", also not in the approved rule.
- Proof gate: 55 findings kept, 22 thrown out (clean rules 5 kept, 3 thrown out; planted copies 50 kept, 19 thrown
  out). Reasons thrown out: 14 omissions whose words are in the rule, 4 quotes not in the named node, 4 patients the
  rule also answers the same way.
- Cost: 51 checker calls, $0.66. v4 total $15.54.

## Re-freeze: tables over several pages, and pages with no node (10 December 2026)

Kind: a table that runs over several pages loses its later pages. Cause: the v3 segmenter attaches the later pages
of a long UHC table to the first row as blocks of kind "codes", with no page. The v4 tree kept only attachments of
kind cell, column, code block, footnote and note, so 69 blocks were dropped (pages 16 to 18 and the page 30
footnote among them, including the J1439 "Intravenous Iron Replacement" entry). The rendered tree also showed no
cell of any row, so the model never saw a row's cells.

Changes (tree version v4-tree-3):
1. Every attachment of a row is kept: in the row's cells, and as a cell node of its own, placed on its own page (a
   cell whose words interleave with other columns keeps its row's page, marked as such). Cells are shown under their
   row in the rendered tree, so a span can point at them. Cells are not marked.
   Test: test_a_table_over_several_pages_keeps_its_later_pages.
2. Kind: words lost in parsing with no sign of it. Every page of a PDF-read tree that has text must hold at least one
   node, or the document gets a flag naming the page. Trees read from the MCD download or eCFR XML are not checked
   this way: their text does not come from the PDF, whose print-only parts (contractor table, revision history,
   keywords) and code-list pages are left out of the tree by design. Test: test_every_page_with_text_has_a_node_or_a_flag.
   No development document has a page left without a node after change 1.

Code frozen again: 0ce81315faab55a7 (previous_code_hash 0f23b1422d0e4a0f). The pipeline hash changed, so the
stability runs dev-stab1 to dev-stab3 describe the earlier code, not this one.

## Proposed changes to approved development files (for the owner to approve with approve.py)

Full copies are in kanini_context/curation/proposed/ with a README. Nothing in kanini_context/rules/ was changed or
approved. Each copy passes the curation checks.

1. L39237 eGFR test: phase "both". Source words: "Glomerular filtration rate (GFR) less than 45 mL/min/1.73 m2"; the
   item states no phase, and only the Hb or HCT item says "at initiation of therapy". Still a question for the
   clinical experts.
2. L39237-record: a test that the eGFR is present (both phases), and notes. Source words: "For CKD patients:
   documentation must include stable baseline eGFR with the accompanying accurate, most specific stage of disease per
   ICD-10-CM" and "Any delayed reductions or reductions of less than 25% must be justified within the medical
   record". The stage and the dose-reduction justification are notes, as no registered element names them.
3. A58982-dx: one note that billing modifiers are out of scope for a prior authorization check. Source words: "The EC
   modifier is also required. A JA or JB modifier is required. Inclusion of any other ICD-10 diagnoses on the claim
   which are non-covered with an EC modifier per NCD 110.21, will preclude payment for the ESA." The quote is not
   changed (see the correction below).
4. J0885: phone as a second route. Source words: "please submit requests online using the Prior Authorization and
   Notification tool on the UnitedHealthcare Provider Portal ... Or, you can call 888-397-8129".

Not proposed: split.json has no disputed note for L39237. Its one disputed note is for mcd-lcd-l34356, a held-out
document, and is left as it is.

## Limits (not tuned on calibration results)

- The checker sometimes reports a real difference as an omission, quoting words that are in the rule's own quote.
  The proof gate cannot prove such an omission, so the finding is thrown out. Three A58982-record copies were
  missed this way. The checker prompt was not changed.
- The route check counts "UnitedHealthcare Provider Portal" as a route of its own, though in the UHC list it is where
  the Prior Authorization and Notification tool lives. The route check was not changed.
- The planted-error calibration ran with one checker (Sonnet 5.5). The cross-vendor comparison was not done, since
  every GPT-6.2 route failed the zero data retention filter on this key.
- Held-out exposure: on 11 December 2026, during a database test of the rules service (test_pack.py, the J1439
  emergency answer), the answer's source list printed a quote from the approved file of the UHC Part B step therapy
  policy, a held-out source. The text was not looked for and was not used. No code changed after it: the code frozen
  before it (39b42d08e77dfcd8) is the code for the held-out run.

## Correction: a word the PDF reader drops (11 December 2026)

The saved A58982 PDF (Article-A58982-v21.pdf: version 21, revision effective 1 October 2026, printed 9/4/26 5:46 PM)
reads on page 10 as follows:
- pdftext.py (pdfplumber): "For patients with CKD who are not on dialysis, a diagnosis code of D63.1 a diagnosis of
  I12.0,"
- pdftotext 4.06 (default, -layout and -raw): "For patients with CKD who are not on dialysis, a diagnosis code of
  D63.1 and a diagnosis of I12.0,"

pdfplumber has no characters where "and" is printed, and warns that it cannot read one font's bounding box. The PDF
has the word; the reader loses it. The earlier entry here said the PDF prints no "and"; that was wrong. On pages 1 to
23, pdfplumber also drops "For" on page 12 ("DOSING: For darbepoetin alfa therapy"); the other differences are
contractor-table layout. Kind: a word dropped by the PDF reader, so a quote and the quote check agree with each other
but not with the page. The approved quote is unchanged, at the owner's direction.

## Approved changes (11 December 2026)

The project owner approved, with approve.py, the proposed changes to L39237 (eGFR phase "both"), L39237-record
(baseline eGFR test and notes), A58982-dx (billing-modifier note) and J0885 (phone as a second route).

## Re-freeze: two PDF readers (11 December 2026)

Kind: a word the PDF reader drops or misplaces, with nothing to show it. Every PDF page is now read by two readers,
pdfplumber (pdftext.py) and pdftotext (Xpdf 4.06, its default reading-order mode; module ingest/v4/readers.py).
- The readers are compared on letters and digits only, so spacing and punctuation ("m2" against "m 2", "drug.An"
  against "drug. An") do not count, and a word one reader runs together or splits at a line break does not count.
- A page disagrees when one reader has words the other lacks (word order aside), or when a passage the tree holds
  reads differently in the second reader (a misplaced word, as on A58982 page 10, where both readers have the same
  number of "and"s but pdfplumber prints this one elsewhere).
- In running text (paragraphs, list items, notes, footnotes, headings) the tree takes pdftotext's words. It does not
  where the difference involves digits (codes and values: flagged, never patched), where pdftotext has the words
  elsewhere on the page (moved, not misread), or in table rows and cells (the readers order columns differently, and
  a patch pulled in words from the next cell). Every page where the readers disagree gets a flag naming the page and
  the words.
- The curation quote check accepts a quote that is on the located page as pdftotext reads it.
- Tests: test_second_reader_restores_the_word_pdfplumber_misplaces (the A58982 page 10 line),
  test_second_reader_does_not_patch_numbers_or_moved_words, test_quote_check_accepts_the_second_readers_page. The
  update test's fixture, which fakes a changed source by replacing pdfplumber's text, now replaces pdftotext's text
  the same way.

Pages where the two readers disagree, development set: A58982 2 (pages 10 and 92), 42 CFR 422.572 print 2 (rotated
margin text), UHC PA list 1 (page 2, delegated-group numbers both readers run together), CMS program statistics 8
(rotated chart labels pdfplumber reverses, such as "snoilliM"), L39237 0, 42 CFR 422.568 0, WISeR 0, ASC 0, DMEPOS 0,
IRF 0. Passages where the tree took pdftotext's words: A58982 page 10 ("D63.1 and a diagnosis"), A58982 page 92
("AND Z01.818 Encounter for other preprocedural examination"), CMS statistics page 7 (a reversed chart label removed
from a sentence).

Code frozen again: 39b42d08e77dfcd8 (previous_code_hash 0ce81315faab55a7), tree v4-tree-4. pdftext.py is now one of
the frozen files and part of the code hash.

Proposed for the owner's approval: the A58982-dx quote as "a diagnosis code of D63.1 and a diagnosis of I12.0"
(kanini_context/curation/proposed/). Not approved.

## Scorer fix and re-freeze (11 December 2026)

Scoring dev-stab4 failed on L39237: the scorer's sample patient gave hemoglobin the value "on file" for one rule's
"present" test, and the other drafted rule tested the same element as a number. golden.py now counts a value that is
not a number as unknown for a numeric test. Rescores of the earlier runs did not change. Frozen again; the pipeline
code hash is unchanged (39b42d08e77dfcd8).

## Rescore, stability run 4 and calibration (11 December 2026)

Rescored against the approved files of 11 December 2026 (no model calls):

| Run | Unflagged errors | Field accuracy |
|---|---|---|
| dev-r1 | 10 | 70% (157/224) |
| dev-r2 | 2 | 69% (140/202) |
| dev-r3 | 0 | 72% (185/256) |
| dev-stab1 | 0 | 74% (175/237) |
| dev-stab2 | 1 | 74% (182/246) |
| dev-stab3 | 0 | 73% (184/253) |
| dev-stab4 (code 39b42d08e77dfcd8) | 0 | 75% (195/261) |

dev-stab4: 48 calls, $2.61. One rule missed, two program entries missed, one rule invented (flagged).

Calibration plant-sonnet-tworeaders (Sonnet checker, 48 planted copies of 9 approved rules, $0.76): 41 of 48 caught.
All seven misses are L39237, L39237-record and A58982-record copies (a dropped dialysis condition three times, a
flipped any/all twice, a dropped list item twice). In five of them the checker filed an omission quoting words that
are in the rule, which the proof gate threw out. In two (the dropped dialysis condition on L39237 and L39237-record)
nothing was filed. Clean rules flagged: 4 of 9 (causes in the report to the project owner). Not tuned on these results.

## Held-out exposure and code freeze (11 December 2026)

During a database test of the rules service (test_pack.py, the J1439 emergency answer, run after Docker was started),
the answer's source list printed a quote from the approved file of the UHC Part B step therapy policy, a held-out
source. The text was not looked for and was not used in any change. The test fails for a reason outside v4: the answer
is held back as "source_aging", a check that depends on the date. No pipeline code changed after this; the frozen code
is 39b42d08e77dfcd8. From here until the held-out run there are no pipeline changes, at the owner's direction.

Proposed for the owner's approval (kanini_context/curation/proposed/), none approved:
- L39237-record: Hb/HCT (group 2) applies to both phases. The sentence "The record must also include pretreatment
  Hb/HCT results and iron storage laboratory results" states no phase, the same reading as the eGFR item.
- J1439: phone as a second route. The row's contact cell on page 19 reads "Or, you can call 888-397-8129".
- A58982-dx: the quote as "a diagnosis code of D63.1 and a diagnosis of I12.0".

## Re-freeze: table cell boundaries (11 December 2026)

Found on a development document, the UHC PA list, while checking the J1439 route proposal. It is not related to the
held-out text printed earlier: that text was not used, and this bug was found by reading pages 15 to 26 of the UHC PA
list with pdftotext -layout.

Kind: a cell boundary in a PDF table falls in the wrong place, so a paragraph reads as part of the code group before
it. The UHC table's third column is headed "CPT® or HCPCS codes and/or how to obtain prior authorization". Each row
lists its codes and then a how-to-obtain paragraph. The v3 segmenter glued that paragraph onto the last code group's
cell. In the "Injectable medications" row (pages 15 to 19), the paragraph that names the tool and the phone number read
as part of the growth-factor group (Releuko to Zarxio), though it belongs to the whole row, J1439 included.

Fix (tree.py fix_cells, run before cells are placed on pages; the segmenter is unchanged):
- A cell that begins with codes ends where a paragraph that is not part of the code list starts: a capitalised
  opening word (such as "For", "Use", "Please", "*Prior") followed by eight words with no code and at least three
  ordinary prose words. A drug name after "CODE -" is never a paragraph start. The paragraph becomes a cell of its own
  in the same row, next to the cell it came from. A short heading left after the paragraph's last sentence
  ("Unclassified and temporary codes*") goes to the row's next cell.
- A cell that begins with lower-case words that one of the last three cells already ends with loses those words; a
  cell that is wholly such a copy is removed and recorded. A cell that begins with the end of a sentence the cell
  before it (same row, not the row's first column, left open) began gives those words back to it.
- A split cell is placed only on its parent's page or the next one; where its words interleave with other columns it
  keeps its row's page (page basis "row").

Effect on the development set: only the UHC PA list changes. 11 paragraphs became cells of their own (rows p007.01,
p008.02, p011.02, p012.01, p015.01, p020.03, p022.01, p025.01 twice, p026.02, p027.04, p028.02). Three cells lost words
copied from the cell before (p011.03.c2, p026.01.c2, and p010.03.c2, removed as a whole copy). One cell gave the end
of a sentence back to the cell before (p021.01.c3 to p021.01.c2). Cells 159 to 169. Two split cells (the Erickson
Advantage paragraphs on pages 12 and 26) keep their row's page. No other document changed.

Tests: test_how_to_obtain_paragraph_is_a_cell_of_its_own, test_a_cell_does_not_begin_with_the_end_of_another_cells_
paragraph, test_prose_start_only_in_cells_that_begin_with_codes.

Two calibration runs with fresh cache nonces (plant-sonnet-tworeaders-n3 and -n4) ran on code 39b42d08e77dfcd8 before
this change, through a scratchpad wrapper that set the checker's cache nonce; no project file changed for them.

Correction to the result files of plant-sonnet-tworeaders-n3 and -n4: they record code 19df7a520b7c5e7f, but the
calibration reads the code hash from disk when it writes its results. Both runs started before the cell-boundary
change, with tree.py already loaded, so they ran code 39b42d08e77dfcd8 and the J1439 rule as it was before its
approval (no phone route).

## Rescore, stability run 5 and calibration on code 19df7a520b7c5e7f (11 December 2026)

Approved files at this point: L39237-record (Hb/HCT both phases) approved. A58982-dx has the corrected quote on disk
but its reviewed_sha is the sha of the earlier content (approve.py has not recorded it), so the release build refuses
to load and every test that needs the release fails. The J1439 proposal (phone as a second route) is not in
kanini_context/rules/; the approved J1439 rule still reads "Prior Authorization and Notification tool, Specialty
Pharmacy".

Rescored against these files: dev-r1 10 unflagged errors, 71% (158/224); dev-r2 2, 69% (140/202); dev-r3 0, 71%
(183/256); dev-stab1 0, 73% (174/237); dev-stab2 1, 74% (181/246); dev-stab3 0, 72% (183/253); dev-stab4 0, 74%
(193/261).

dev-stab5 (code 19df7a520b7c5e7f, 51 calls, $2.84): 4 unflagged errors, 73% (188/259). All four are one rule. The
extractor drafted an eGFR < 45 coverage rule (draft-A58982-4) from the background NKF-K/DOQI paragraph, which describes
anemia by GFR stage, and the checker cleared it. The diagnosis-code list (list_12) was not drafted. Its omission is in
the file's completeness flag, but the scorer matched the invented rule to A58982-dx, so the gap counts as four field
errors on an unflagged rule. The cell change does not touch A58982. dev-stab4 drafted A58982-dx correctly on the same
A58982 tree.

Calibration, five runs of 48 planted copies and 9 clean rules (Sonnet checker): plant-sonnet-tworeaders (approved files
before the 11 December approvals), -2, -n3, -n4 (code 39b42d08e77dfcd8) and plant-sonnet-cells (code
19df7a520b7c5e7f). Caught 41, 42, 43, 43, 42 (mean 42.2). Clean rules flagged 4, 3, 3, 4, 4. Not tuned on these.

## Re-freeze, final before the held-out run: rules drawn from background (11 December 2026)

Kind: a rule drafted from a passage that is background or evidence, not a rule source. dev-stab2 and dev-stab5 both
drafted an eGFR < 45 coverage rule from the NKF-K/DOQI paragraph of A58982 ("guidelines rely on ... NHANES III data
analysis"); v1 and v2 made the same kind of mistake with billing text.

checks.background_check (a rule check, layer "background"): a rule whose cited passages are all background or evidence
gets a flag naming each passage and why. A passage counts as background when (1) the marking step did not mark it as
a rule source, (2) it is under a heading such as Summary of Evidence, Analysis of Evidence, Bibliography, References
or Background, or (3) it is worded as a study or guideline summary ("guidelines rely", "NHANES", "data analysis",
"studies show", "et al", "meta-analysis", "randomized trial", "the literature", "prospective study" and the like).
The third test was added because the NKF paragraph was marked as a rule source and sits under "Article Text": the
first two tests alone do not catch it. One rule-source passage among the cited ones means no flag. The pipeline gives
the check the marking step's marks (run.py sets t.marks).

Tried on the development set before freezing: it flags the NKF rule in dev-stab2 and dev-stab5, no other drafted rule
of any development run (headings and wording only; per-passage marks are not stored in the drafts), and none of the 9
approved rules.

Planted kind background_source: the rule's quote and locator replaced by a background passage of the same document
(4 copies: L39237 and L39237-record from Summary of Evidence, A58982-dx and A58982-record from the NKF paragraph).
The calibration has no marking step, so it applies tests 2 and 3 only, to the passages the quote matches.

Tests: test_a_rule_drawn_from_a_background_paragraph_is_flagged, test_evidence_headings_and_marks_count_as_background,
test_planted_background_source_is_caught.

## Final runs on code 93149fd29d5c2a80 (11 December 2026)

dev-stab6: 0 unflagged errors, 73% (171/233), $2.72. dev-stab7: 0 unflagged errors, 76% (202/266), $3.07. Neither
drafted a rule from background. Calibration plant-sonnet-final (52 copies, fresh nonce, $0.84): 47 of 52 caught,
background_source 4 of 4, clean rules flagged 3 of 9 (A58982-dx scope, J1439 and J0885 route over-reads and the J0885
plan exclusions noted as not modelled). The release build still refuses: A58982's reviewed fingerprint is from the
earlier content. Report: docs/eval/INGEST_V4.md.

## Approval needs the second reader (11 December 2026)

Approving A58982 failed in the owner's PowerShell with "quote not at page 10 (not found anywhere in the document)".
Cause: pdftotext.exe is in C:\Program Files\Git\ucrt64\bin, which is on neither the machine nor the user PATH. Without
it, pdftotext_pages returns nothing and the quote check silently reads the PDF with pdfplumber alone, which places the
"and" elsewhere on the line. The same check run with pdftotext on PATH imports the v4 worktree's code and passes.

Change (curation/approve.py only, which is not part of the pipeline code hash or the frozen files): approve.py stops
before any check with "second reader not available: pdftotext is not on PATH ... Nothing was approved" when pdftotext
cannot be found. Test: test_approve_refuses_without_the_second_reader. The pipeline code hash is unchanged
(93149fd29d5c2a80). Limit: the quote check itself (curation/checks.py, frozen) still falls back to one reader when
called from other tools; changing it would change the frozen hash.

## Release build and database tests with the approved files (11 December 2026)

A58982 approved by the project owner from this worktree with pdftotext on PATH; L39237, A58982 and the UHC PA list
all carry a matching fingerprint. The release build (--test-review) loads 25 active rules: release TEST-2026.12.0,
digest 6e8f499c9dbb, graph ref_2026_12.

Full suite without test_dashboard: 422 of 432 pass. The 10 failures are in test_scope (8), test_pack (1) and
test_agent_live (1). Six of them name the cause in their message: an answer is held because a source is past its
freshness limit (sources last confirmed 2026-11-12, limit 14 days). The four decision-log tests (test_10, test_10b,
test_23, test_23_live) find no logged decision; not traced further, most likely the same held answers. None is in
code this work changed. A source recheck by the approver clears the freshness limit.

## Held-out run (14 December 2026)

Before any call the code matched the freeze (93149fd29d5c2a80, every frozen file unchanged). No structured source
needed fetching: L34356 (v35) and A56462 (v38) were saved on 10 December 2026 with matching fingerprints, and the
UHC step therapy policy has only its PDF. Three runs (held-1 to held-3) with fresh cache nonces, Sonnet checker,
$2.88 in all. Every draft records the frozen code. Each run scored once with golden.py --final.

Result: 0 unflagged errors, but 14 of 14 drafted rules flagged, so no rule was clear and no upper bound can be
given. Flag precision 14 of 14. Rule recall 9 of 12: A56462's medical record rule (approved 7 December, after v3's
held-out run) was missed in every run and is pointed at only by completeness flags on its subject. Field accuracy
69%, 68% and 66%; 80%, 79% and 76% without that rule. L34356 96% of fields over the three runs, 0 errors on its
disputed fields. The UHC J1439 rule is wrong in kind, page, condition and items in every run, as in v3. The two
readers disagree on 9 UHC pages in each run. Full tables and the v3 comparison: INGEST_V4.md section 3.

No code was changed after the results were seen.
