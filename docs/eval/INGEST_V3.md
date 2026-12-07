# Ingestion agent v3: the model labels and points, code writes the rule

Interim report, 3 December 2026. For internal review.

## 1. Result in three lines

**Held-out set** (3 documents, 3 approved rules, never opened while building; 3 Opus runs, scored once):

1. **Errors that pass every check and both cross-checks: 0** in each of the three Opus runs (and 0 in the Sonnet run).
2. **Field accuracy:** 158 of 240 fields right (66%) over the three Opus runs: 55%, 69% and 70%.
3. **Flag rate:** 100%. Every drafted rule (30 of 30) carries at least one flag. No rule reaches the approver as clear.

**Development set** (6 targets, 13 approved rules and program entries; round 3 and three stability runs with Opus):

1. **Errors that pass everything:** 0 in round 3 and in stability run 2; **1 in stability runs 1 and 3** (the same field, section 4).
2. **Field accuracy:** 82% in round 3; 78%, 78% and 84% in the stability runs.
3. **Flag rate:** 89% in round 3 (8 of 9 rules); 78%, 89% and 78% in the stability runs.

So the target of zero unflagged errors held on the held-out set, but not in every development run. It holds mostly
because the checks flag nearly everything. The approver still reads every rule; the flags tell them where to look.

**How each number is scored.** `kanini_context/eval/golden.py` compares each draft with the approved file of the same
source. A rule is "clear" when its review record has no flag. An unflagged error is an error on a clear rule, a clear
rule that is not in the approved file, a missed rule with no completeness flag naming it, or a wrong file-level field
with no file flag. Every score records the code hash `5b4c340437023f51` (section 7 explains the one re-freeze).

## 2. How v3 works

v3 was rebuilt from scratch in `kanini_context/ingest/v3/`. The model never writes a rule. Code does the rest.

1. **Segment** (`segment.py`, code only). The saved PDF text is split into numbered pieces: headings, paragraphs, list
   items, table rows. Notes, footnotes, table cells and code blocks are attached to their piece. References to other
   documents are resolved to saved copies or recorded as unresolved. Nothing is fetched.
2. **Label** (`label.py`, extractor model). For each piece the model picks one label from a fixed list: what it is about
   (scope items from `scope.json`, or none), one of ten statement types, qualifiers copied word for word, and the
   earlier piece it continues. Code rejects any label outside the list and any qualifier not found in the text.
3. **Fill** (`fill.py`, extractor model). Pieces of the five rule types about an in-scope item are grouped. For each
   group the model fills a fixed template by pointing at exact words in the pieces. It types no values.
4. **Convert** (`phrases.py`, code only). A phrase dictionary turns the words into values: "less than" to `lt`, "g/dL"
   to `g/dL`, "72 hours" to 72, "Hgb" to its LOINC code. Words it cannot convert become a flag, never a guess.
5. **Compile and check** (`compiler.py`, `curation/checks.py`, `v3/checks.py`, code only). The existing compiler and
   checks run, plus a completeness check: every in-scope piece and code is drafted or set aside with a reason.
6. **Cross-check** (`readback.py`, `quiz.py`, GPT-5 mini). Two checks by a different model.
7. **Review sheet** (`review.py`). One HTML page per draft with the highlighted words, the read-back sentence, every
   flag, and what was set aside.

Drafts go to `kanini_context/ingest/drafts/` with `review.status = "draft"` and no approver. They are never loaded.

| Layer | What it catches | Who runs it |
|---|---|---|
| Enum labels | A label or type that does not exist | Code |
| Span check | A slot that does not point at words in the group's pieces | Code |
| Phrase dictionary | Words that do not convert to a known value, unit, fact or code | Code |
| Qualifier check | A limit in the text (a patient group, a request type) that the rule does not carry | Code |
| Existing checks | Numbers not in the quote, logic words, scope, codes, metadata | Code |
| Completeness | An in-scope piece or code with no rule and no reason | Code |
| Second labeller | The other model labels the in-scope pieces again; any disagreement | GPT-5 mini |
| Read-back | Code writes the rule as one sentence; the other model says whether the text says the same | GPT-5 mini |
| Patient quiz | Up to 12 synthetic patients; the other model answers from the text, code answers from the rule | GPT-5 mini |
| Approver | Everything; nothing auto-accepts | A person |

The leak guard (`ingest/leak.py`, plus a v3 check in `client.py`) stops any prompt that contains an approved quote of
the source being extracted or its sibling, unless the words are the document's own text.

## 3. Results

### Held-out set (scored once, with `--final`)

| Run | Document | Fields right | Rules drafted | Flagged | Unflagged errors | Missed | Extra |
|---|---|---|---|---|---|---|---|
| Opus 1 | A56462 | 10 of 16 | 2 | 2 | 0 | 0 | 1 |
| Opus 1 | L34356 | 11 of 19 | 3 | 3 | 0 | 0 | 2 |
| Opus 1 | UHC step therapy | 12 of 25 | 5 | 5 | 0 | 0 | 4 |
| Opus 2 | A56462 | 10 of 16 | 2 | 2 | 0 | 0 | 1 |
| Opus 2 | L34356 | 40 of 49 | 3 | 3 | 0 | 0 | 2 |
| Opus 2 | UHC step therapy | 12 of 25 | 5 | 5 | 0 | 0 | 4 |
| Opus 3 | A56462 | 10 of 16 | 2 | 2 | 0 | 0 | 1 |
| Opus 3 | L34356 | 41 of 49 | 3 | 3 | 0 | 0 | 2 |
| Opus 3 | UHC step therapy | 12 of 25 | 5 | 5 | 0 | 0 | 4 |
| Sonnet | A56462 | 11 of 17 | 3 | 3 | 0 | 0 | 2 |
| Sonnet | L34356 | 38 of 47 | 1 | 1 | 0 | 0 | 0 |
| Sonnet | UHC step therapy | 13 of 25 | 5 | 5 | 0 | 0 | 4 |
| GPT-5 mini | A56462 | 5 of 15 | 0 | 0 | 0 | 1 | 0 |
| GPT-5 mini | L34356 | 11 of 23 | 1 | 1 | 0 | 0 | 0 |
| GPT-5 mini | UHC step therapy | 4 of 15 | 0 | 0 | **10** | 1 | 0 |

The field count differs between runs because a rule with no tests scores fewer test fields. In Opus run 1, the L34356
rule came out with none of its five tests.

Results files (`propel/baseline/results/`): `golden-candidates-v3-heldout-opus-1-20261203-1336`, `-opus-2-`,
`-opus-3-`, `-sonnet-` and `-gpt5mini-` with the same time stamp.

### Development set

| Run | Extractor | Fields right | Rules drafted | Flagged | Unflagged errors | Missed rules | Program entries missed |
|---|---|---|---|---|---|---|---|
| Round 3 | Opus | 104 of 127 (82%) | 9 | 8 | 0 | 0 | 8 of 9 |
| Comparison | Sonnet | 79 of 103 (77%) | 10 | 10 | 0 | 0 | 8 of 9 |
| Comparison | GPT-5 mini | 35 of 105 (33%) | 6 | 6 | **9** | 5 | 8 of 9 |

Both CFR timeframe rules were right in every field with Opus and Sonnet in every run. The CMS program screen is weak
for every model: 8 of 9 approved programs are not drafted, each with a completeness flag. The rounds before the freeze
are in `docs/eval/v3-dev-log.md`.

### Model comparison (same pipeline, same checker)

- **Opus:** held-out 66% over three runs, 0 unflagged errors; development 78% to 84%.
- **Sonnet:** held-out 70%, 0 unflagged errors; development 77%, 0 unflagged errors. One run each.
- **GPT-5 mini:** held-out 38%, 10 unflagged errors; development 33%, 9 unflagged errors. It left many pieces
  unlabelled (151 of 394 in L39237, 180 of 303 in the CMS statistics report). It also checked its own work, so the
  cross-checks were not independent in its runs.

## 4. Every remaining error

Held-out, Opus. The same errors appear in all three runs unless noted. "Flagged by" lists the layers that flagged the
rule the error is on.

| Document | Approved quote (start) | Draft | Flagged by |
|---|---|---|---|
| A56462 | "For patients with chronic kidney disease (not yet on dialysis) and anemia - must include D63.1 and one other listed diagnosis." (page 9) | Drafted from a Home Health paragraph on page 5 instead. No dialysis condition, no D63.1 or CKD diagnosis requirement, an extra not-modelled note. 5 field errors. | Phrase, quiz, read-back (second labeller in runs 1 and 2) |
| A56462 | none | An extra documentation rule ("Medical records ... must be made available upon request") | Phrase, quiz, read-back |
| L34356 | "B. For chronic kidney disease patients NOT on dialysis 1. Anemia of ESRD with a Hgb less than 10 g/dL ..." (page 8) | Runs 2 and 3: quote from page 6; "any" instead of "all"; no creatinine unit; three tests marked "both" instead of "initial"; run 2 also lost the not-on-dialysis condition. Run 1: all five tests missing. | Span, phrase, logic and scope checks, quiz, read-back, second labeller |
| L34356 | none | Two extra rules from statute sections quoted on page 3 (Section 1833(e) and Section 1862(a)(1)(A)) | Read-back, second labeller, scope check (run 3: one of them by read-back only) |
| UHC step therapy | "Injectafer or Monoferric may be covered for iron deficiency anemia ... when any of the criteria listed below are satisfied: Trial of at least 3 weeks ..." (page 8) | Split in two. The criteria list became a rule about the IV iron concept, not code J1439; "all" instead of "any"; two of three criteria missing; no not-on-dialysis condition. The heading sentence became a separate coverage rule, scored as extra. | Span, read-back (second labeller in run 1) |
| UHC step therapy | none | Three more extra rules: the general step therapy statement, the non-preferred-drug statement, and the experimental items statement | Scope check, read-back, quiz, second labeller, phrase |
| UHC step therapy | authority key `UHC-MA-PARTB-STEP` | `UHC-UHC-MA-PARTB-STEP-THERAPY`, built by code from the manifest ID | Metadata file flag |

Held-out, other models:

- **Sonnet**: the same pattern. On L34356 it gave the opposite dialysis condition (home or in-center dialysis instead of
  none). Nine layers flagged it.
- **GPT-5 mini**: missed the A56462 rule (a completeness flag names it) and the UHC J1439 step therapy rule. **Nothing
  flagged the missed J1439 rule.** These are its 10 unflagged errors.

Development, unflagged:

- **Stability runs 1 and 3, UHC list, J1439.** The approved `submit_via` is "Prior Authorization and Notification tool,
  Specialty Pharmacy". The draft points at the words "use the Prior Authorization and Notification tool on the
  UnitedHealthcare Provider Portal at UHCprovider.com". The Specialty Pharmacy route is missing. Flagged by
  **nothing**: the read-back sentence matched the words the draft pointed at, and the quiz does not ask how a request
  is sent. A free-text field that names one route of two passes every layer.
- **GPT-5 mini, development, 42 CFR 422.568.** The Part B drug timeframe rule was missed with no completeness flag
  naming it. Flagged by **nothing**.

Every other development error sits on a flagged rule or a missed program entry with a completeness flag.

## 5. Stability

Three more Opus runs on the development set with the response cache bypassed:

| Run | Fields right | Flagged | Clear | Unflagged errors | L39237 fields |
|---|---|---|---|---|---|
| Round 3 | 104 of 127 (82%) | 8 of 9 | 1 | 0 | 34 of 41 |
| Stability 1 | 100 of 128 (78%) | 7 of 9 | 2 | 1 | 31 of 41 |
| Stability 2 | 81 of 104 (78%) | 8 of 9 | 1 | 0 | 11 of 17 |
| Stability 3 | 108 of 128 (84%) | 7 of 9 | 2 | 1 | 38 of 41 |

- The CFR rules are stable: 13 of 13 fields in every run.
- The same rules are drafted every run (9) and the same rules are missed (none) and extra (2).
- The L39237 criteria list is not stable. In stability run 2 it came out with no tests, as L34356 did in held-out
  run 1. Both times the rule was flagged.
- The UHC exemption is clear and right in every run. The J1439 approval rule is clear in two runs, and in both its
  `submit_via` is the unflagged error above.

## 6. Cost

From `kanini_context/ingest/v3/spend.json` and each run's `_calls.json`. OpenRouter uses the cost OpenRouter reports
per response. GPT-5 mini uses the Azure list price ($0.25 per million tokens in, $2.00 per million out).

| Run (one pass of the set) | Extractor | Checker | Total |
|---|---|---|---|
| Opus, development | $2.74 | $0.31 | $3.04 |
| Opus, held-out | $1.82 | $0.18 | $2.00 |
| Sonnet, development | $2.09 | $0.32 | $2.41 |
| Sonnet, held-out | $1.33 | $0.19 | $1.52 |
| GPT-5 mini, development | $1.45 | $0.18 | $1.63 |
| GPT-5 mini, held-out | $0.77 | $0.05 | $0.82 |

By part, over all Opus calls: labelling $19.85 (90% of the Opus spend), filling $2.24. Checker parts over all runs:
second labeller $1.25, read-back $1.20, quiz $0.62.

Total for the whole piece of work: OpenRouter $25.53 of the $40 cap, Azure $5.30.

**Is Sonnet good enough in place of Opus?** On this evidence, yes for a trial. On the held-out set it matched Opus on
safety (0 unflagged errors) and on field accuracy (70% against 55% to 70%), at about 75% of the cost. On development it
was a little lower (77% against 78% to 84%) and gave no clear rules. It is one run per set. Three Sonnet runs on both
sets would settle it for about $12. Labelling is most of the cost, and Sonnet's saving comes there.

## 7. Limits, stated plainly

- **The held-out documents were seen before.** The v1 and v2 agents ran on all of them, and their approved files were
  written before this work. They were not opened while v3 was built, but they are not new documents.
- **The gold files were approved by one engineer**, and one is disputed: the step therapy rule's "within the past 365
  days", which may need to be a lookback.
- **One use case.** ESA for anemia of CKD not on dialysis and IV iron.
- **A small set.** The held-out set has 3 approved rules in 3 documents. Zero unflagged errors on 3 rules is weak
  evidence of safety in general.
- **Safety comes from flagging almost everything.** On the held-out set every rule was flagged. Many flags are strict
  (the read-back and the second labeller disagree on correct rules). The approver still reads every rule.
- **Free-text fields are weakly checked.** `submit_via` passed every layer while leaving out a route.
- **A missed rule with no in-scope code or labelled piece can go unflagged.** This is how GPT-5 mini missed two rules
  with nothing flagging them.
- **One re-freeze.** The code was frozen after development round 3 (hash `8357689549b63f00`). The GPT-5 mini comparison
  run then crashed on an approval rule whose subject was a concept. A one-line guard fixed it and the code was frozen
  again (hash `5b4c340437023f51`) before any held-out run. Runs that did not reach that case give the same output.
- **Tests.** The 35 v3 tests in `tests/test_ingest_v3.py` pass, with fake models and no network. The full suite has 21
  failures, none in code this work changed. The test_scope failures come from the local database: the saved sources
  were last confirmed on 12 November, past the 14-day limit, and the release graph `ref_2026_11` is not built. Both
  need a source recheck and a build by the approver. The 8 test_raw_chart failures pass when that file runs alone.
  test_dashboard has the known sort-order failure. test_pack and test_agent_live each have one failure that was not
  traced.

Prepared by NANDHU S K
