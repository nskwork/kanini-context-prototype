# Ingestion agent v5: worked examples, guide lines and targeted drafts

Report, 21 December 2026. Development and held-out results. For internal review.

## Result in brief

**Held-out set** (3 new documents, 8 approved rules; final code `36c31d1aed9973f6`; v5 three runs, v4 one run,
scored once on 21 December 2026, on the fixed base):

1. **v5 beats v4 on held-out:** fields 53% against 40%, patient answers 48% against 29%. It also drafts more extra
   rules: a mean of 4 per run against v4's 1, and 8 in one run.
2. **Both fall sharply from development.** v5's patient answers fall from 76% and 80% (the two development
   runs) to 48%. Its fields fall from 56% and 65% to 53%. The guide lines and examples helped most on the documents
   they were written from.
3. **Flags do not yet reduce review work.** Every drafted held-out rule was flagged, in both versions (flag rate
   100%). The held-out errors that change a patient answer and pass every check were all missed rules, which per-rule
   flags cannot catch.
4. **Not ready to run without review.** On new documents v5 gives the approved answer to fewer than half of the
   boundary patients on average (48% over three runs, 58% in the best run), so every drafted file still needs a full
   review.

**Development set** (9 targets, 13 approved rules and 9 program entries; two stability runs on the code frozen before
the held-out run, scored on the fixed base): fields 65% and 56%, patient answers 80% and 76%, rule recall 13 of 13 in
both. Unflagged errors that change a patient answer: 2 in run 1, 1 in run 2.

**How each number is scored.** `kanini_context/eval/golden.py` compares each draft with the approved file of the same
source. Section 3 explains the fixed base, which replaces the earlier development method. A rule is clear when its
review record has no flag. An unflagged error is an error on a clear rule, a clear extra rule, a missed rule with no
completeness flag naming it, or a wrong file-level field with no file flag. "Changes a patient answer" means at least
one boundary patient gets a different answer from the draft than from the approved file.

## 1. Goal and what changed from v4

v4 left every held-out rule flagged and missed rules that no check could name. v5 kept v4's pipeline (tree, marking,
drafting by pointing at words, code checks, checker with a proof gate) and added five changes, each behind its own
switch, plus seven guide lines.

**Switches** (`kanini_context/ingest/v5/config.py`):

| Switch | What it does | Final state |
|---|---|---|
| repair | Sends fixable findings back to the extractor, at most two rounds | Off: no effect on any score in the ablation, about 31 calls a run |
| completeness | Drafts again, on its own, each passage a completeness flag names | On |
| flat_items | One record per list item or table row, in document order, assembled by code | On |
| examples | Up to three approved rules from a fixed library as worked examples, with the guide lines | On |
| template | Only the template of the group's marked kind is shown | On |

Not built: page images and split passes. The v4 diagnosis found too few errors of their kind to justify them.

**Guide lines** (`guides.py`). The extractor and the checker read the same seven lines:

1. No stated request type means both phases.
2. A patient group named in a section heading applies to every rule under it.
3. Name the tool as the route; the portal that holds it is not a route.
4. One lab value with one requirement at the start and another at continuation is two tests, one per phase.
5. A list of conditions to consider, rule out or document is one documentation item, not a rule per condition.
6. A rule's edition is the document's own date; keys follow the approved key form.
7. A sentence saying the record must justify exceeding a limit is a documentation note, not a patient threshold.

Each line was written from a development document; `guides.py` records the source of each.

**Three general code checks** added on 15 December 2026: a rule that cites only a list's lead-in (guide line 5), a
threshold the cited words state but the rule drops, and the guide lines given to the checker as well.

**Example guard.** An example is refused, in code, when it comes from the document being drafted, its paired
document, a guarded sibling, or a held-out document. The held-out LCD (L40334) is guarded as a sibling of L39237 and
L34356 and of their two billing articles, so no example from any of them was shown while drafting it.

## 2. Method

**Development set.** Nine targets: L39237, A58982, 42 CFR 422.568, 42 CFR 422.572, the UHC MA prior authorization
list, the CMS prior authorization programs (five documents), L34356, A56462 and the UHC step therapy policy. The last
three were v4's held-out set; v5 moved them into development.

**Held-out set.** Three documents chosen by the project owner and not opened while v5 was built: LCD L40334
(Erythropoiesis Stimulating Agents, Wellpoint Federal), Community Health Plan of Washington PM136 (epoetin) and
Excellus BCBS PHARMACY-116 (IV iron). Their approved files were committed before the held-out run and were read only
by the scorer and by the leak guard's fingerprints.

**How the gold files were made.** Each approved file was drafted, then reviewed and approved with `approve.py` by one
engineer. The held-out answer key was drafted by a model of the same family as the extractor, then reviewed and
approved by that engineer. Three development files were changed by the approver during v5 (A56462 p_41 and p_45 notes,
A58982 group 4, the L34356 kidney-test phase), each as a written proposal first. Every run in this report is scored
against the current approved files.

**How scoring works: the fixed base.** Every figure here is on the fixed base:

- **Fields:** every field of every approved entry and rule. Each approved test counts seven fields (comparator, value,
  unit, group, logic, lookback, phase). A missed rule or test counts all its fields wrong.
- **Patient answers:** boundary patients built from the approved rule alone, around each of its thresholds. The drafted
  rule, or "no rule" when it is missed, must give the same answer.
- **Extra rules** are counted apart.

The earlier development method built its denominator from the draft: a missed rule counted one field per test, an
extra test added a wrong row, and the draft's own thresholds added patients. So its totals moved with the draft (390 to
347 fields on the same files). The earlier development figure of about 77% fields came from that method and should not
be quoted. Both methods are given in the held-out tables.

**Content-only figure.** The authority key, bindings and edition follow registry conventions that cannot be read from
a document. A second field figure leaves them out. Patient answers do not depend on them.

**Freeze history.** The code was frozen after development round 3 and frozen again, logged each time:

| Code | Change |
|---|---|
| `ec85e650bc2e0a76` | First freeze, after round 3 |
| `29e49b10bebc42c5` | Repair switched off |
| `71ff97a976053cda` | Each drafting call records the examples it showed |
| `775cc3fd2fd0bad0` | Three general checks; the checker gets the guide lines |
| `58188777c44a0352` | Guide line 7 |
| `ee1c6a10a1d25cde` | Held-out set listed; L40334 guarded as a sibling |
| `d706965d3ffbd7da` | L40334 also guarded against the two development billing articles |
| `27aff4c029e3e92f` | Held-out crash fix 1: LCD authority kind from the manifest |
| `36c31d1aed9973f6` | Held-out crash fix 2: drafted edition with no quote. Final |

v4 ran the held-out documents at its own freeze with the same two fixes (`af2d796796627c5a`).

**Held-out crash fixes.** The first held-out attempts stopped before any rule was checked, in both versions.

1. **L40334.** Both versions take an LCD's key and kind from an "LCD ID" line in the PDF header. The L40334 print has
   none, so the entry had no kind and the file check failed. The download rows for L40334 version 3 were saved, as for
   the development LCDs. Then one fix: when the header gives no kind, an mcd-lcd source gets kind lcd from its manifest
   id, as the key already did, flagged for the approver.
2. **CHPW and Excellus.** Neither document states its edition date in a form the code finds. The edition falls back to
   the saved date with no quote, and the file check needed a quote. The fix: on a drafted file only, an edition with no
   quote skips the edition quote check and is flagged for the approver. Approved files and `approve.py` are unchanged.
   Teaching the date reader these documents' wording was refused, as tuning on held-out documents.

Each fix was applied as an identical patch in v4 and v5 and committed separately. The offline proof, at no cost: every
development document's authority, entry and tree are the same with and without each fix; replays of a v5 and a v4
development run from the response cache give identical drafts with and without each fix and identical to the original
runs; the file check gives the same findings on every approved development file. During the second proof, a line-ending
bug in the patch script first wrote v4's file back unchanged. It was caught before the commit, the patch was applied
again and v4's proof was rerun.

## 3. Results

### Held-out set (scored once)

Totals over the three documents. v5 is the mean of three runs, with the lowest and highest run in brackets.

| Measure | v5 | v4 |
|---|---|---|
| **Fields, fixed base** | **53%** (42 to 67) of 263 | **40%** (104 of 263) |
| Fields, content only | 55% (43 to 69) of 254 | 41% (103 of 254) |
| Fields, earlier method | 64% (55 to 73) | 58% (104 of 179) |
| **Patient answers, fixed base** | **48%** (42 to 58) of 310 | **29%** (89 of 310) |
| Patient answers, earlier method | 54% (41 to 65) | 33% (119 of 366) |
| Rules right on every patient | 2, 2 and 1 of 8 | 1 of 8 |
| Rule recall | 7, 7 and 6 of 8 | 7 of 8 |
| Extra rules | 1, 3 and 8 | 1 |
| Flag rate | 8 of 8, 10 of 10, 14 of 14 | 8 of 8 |
| Flag precision | 7 of 8, 7 of 10, 6 of 14 | 7 of 8 |
| Unflagged errors that change a patient answer | 1, 1 and 2 | 1 |
| Cost | $1.94, $1.73, $1.93 | $1.30 |

Per document, fixed base:

| Document | v5 fields | v5 content only | v4 fields | v4 content only | v5 patient answers | v4 patient answers |
|---|---|---|---|---|---|---|
| L40334 | 74% (64 to 85) | 75% (64 to 86) | 71% | 72% | 75% (73 to 76) | 38% |
| CHPW PM136 | 70% (64 to 79) | 74% (68 to 84) | 19% | 20% | 48% (43 to 55) | 38% |
| Excellus 116 | 24% (9 to 42) | 25% (10 to 44) | 16% | 17% | 27% (13 to 49) | 18% |

Recall was complete on L40334 and CHPW in every run. Excellus lost one rule in v5 runs 1 and 2 and in v4, and two
in v5 run 3, which also drafted five extra rules there.

**Unflagged errors that change a patient answer.** All are missed Excellus rules:

| Run | Rule | What it changed for the patient |
|---|---|---|
| v5 run 1, v5 run 3 | `kc:rule/J1439/excellus-ma-ida` | The requirement that oral iron was tried and was not enough is never asked; 0 of 49 boundary patients get the approved answer |
| v5 run 2, v5 run 3, v4 | `kc:rule/J1439/excellus-ma-records` | The records requirement on improved iron labs is never asked; 0 of 21 boundary patients agree |

The bindings field of both payer files was also wrong and unflagged in every run. It changes no patient answer.

Results files (`propel/baseline/results/`): `golden-candidates-heldout-v5-final-1-20261221-1240` to `-3-`, and
`golden-candidates-heldout-v4-v5set-final-1-20261221-1240`.

### Development set

Both stability runs on code frozen before the held-out run (run 1 on `71ff97a976053cda`, run 2 on
`d706965d3ffbd7da`), each with a fresh cache nonce.

| Measure | Run 1 | Run 2 |
|---|---|---|
| **Fields, fixed base** | **65%** (304 of 470) | **56%** (263 of 470) |
| Fields, content only | 65% (274 of 419) | 56% (233 of 419) |
| **Patient answers, fixed base** | **80%** (372 of 467) | **76%** (355 of 467) |
| Rules right on every patient | 7 of 13 | 6 of 13 |
| Rule recall | 13 of 13 | 13 of 13 |
| Program entries missed | 2 | 2 |
| Extra rules | 6 | 6 |
| Flag rate | 13 of 19 (68%) | 15 of 19 (79%) |
| Flag precision | 9 of 13 | 9 of 15 |
| Unflagged errors that change a patient answer | 2 | 1 |
| Cost | $5.19 | $5.06 |

Most of the swing between the two runs is in two documents: L39237 (fields 85 to 58 of 110) and A58982 (55 to 41 of
90). The CFR sections, the UHC prior authorization list and the program file barely move.

### v4 against v5

On development, six documents are common to both versions' development sets (v4's other three were its held-out set):

| Run | Fields, fixed base | Content only | Patient answers |
|---|---|---|---|
| v4 stability 6 | 178 of 293 (61%) | 156 of 251 (62%) | 210 of 283 (74%) |
| v4 stability 7 | 211 of 293 (72%) | 189 of 251 (75%) | 181 of 283 (64%) |
| v5 run 1 | 210 of 293 (72%) | 188 of 251 (75%) | 242 of 283 (86%) |
| v5 run 2 | 169 of 293 (58%) | 147 of 251 (59%) | 212 of 283 (75%) |

| | Development, fixed base | Held-out, fixed base |
|---|---|---|
| v5 fields | 65% and 56% (nine targets) | 53% |
| v5 patient answers | 80% and 76% | 48% |
| v4 fields | 61% and 72% (six targets) | 40% |
| v4 patient answers | 74% and 64% | 29% |
| v5 flag rate | 68% and 79% | 100% |
| v4 flag rate | 67% and 73% (v4 report) | 100% |

On fields, v5's development runs overlap v4's. On patient answers v5 is higher on both sets, and the gap is wider
on held-out (48% against 29%) than on development. From development to held-out, v4 falls further than v5: about 40
points of patient answers against about 30 for v5, and about 26 points of fields against about 7.

### Planted-error calibration

The last calibration ran on code `71ff97a976053cda`, before guide line 7, the three general checks and the checker
guide lines. It caught 81 of 86 planted errors and flagged 7 of 13 clean approved rules. It was not rerun on the final
code.

## 4. What the errors were, grouped by cause

Held-out wrong fields per run, fixed base. Each column adds up to the wrong fields of that run in section 3:

| Cause | v5 run 1 | v5 run 2 | v5 run 3 | v4 |
|---|---|---|---|---|
| **Document reading** | **61** | **102** | **122** | **134** |
| of which: missed rules | 43 | 14 | 57 | 14 |
| of which: missed tests in a found rule | 0 | 70 | 49 | 98 |
| of which: wrong grouping or logic | 15 | 12 | 10 | 13 |
| of which: rule kind, page, other rule content | 3 | 6 | 6 | 9 |
| Scope: authority key, bindings, codes, scope, conditions, subject | 14 | 15 | 12 | 17 |
| Threshold | 3 | 6 | 11 | 3 |
| Phase | 8 | 5 | 6 | 3 |
| Route | 0 | 0 | 0 | 0 |
| Other: edition date from the saved-copy fallback | 2 | 2 | 2 | 2 |
| **Total wrong fields** | **88** | **130** | **153** | **159** |
| Of these, unflagged | 45 | 16 | 59 | 16 |

A missed rule or test counts all its fields wrong. Extra rules and extra tests are not in this base; section 3 counts
the extra rules.

- **Document reading** is the largest cause in every run and both versions: 69% to 80% of v5's wrong fields and 84% of
  v4's. Most of it is on Excellus, as missed rules and missed tests. Wrong grouping is mostly on L40334.
- **Scope** includes the authority key of every held-out file: the drafted keys come from the manifest fallback
  (CMS-MCD-LCD-L40334), while approved keys use the header form (LCD-L40334). The bindings field of both payer files
  is wrong in every run.
- **Threshold** errors rose in v5 run 3 on L40334 (10 rows).
- **Flags.** Every drafted rule was flagged, so no drafted rule's error went unflagged. The unflagged fields are those of the
  missed Excellus rules and the payer bindings.

Development, unflagged errors that change a patient answer:

| Run | Rule | What went wrong |
|---|---|---|
| Run 1 | A56462-3 | A sentence on justifying Hb above 12 drafted as a patient threshold (led to guide line 7) |
| Run 1 | L39237-1 | The list of anemia causes to consider drafted as a rule from its lead-in only (led to the guide line 5 check) |
| Run 2 | A56462-1 | A sentence on documentation available on request drafted as a separate Hb rule with no condition; 6 of 71 boundary patients change |

In run 2 the guide line 5 check and the checker flagged L39237-1, and no rule cited the p_45 sentence behind A56462-3.

## 5. Limits

- **The held-out answer key was drafted by a model of the same family as the extractor,** then reviewed and approved
  by one engineer. Errors the two share may not show.
- **One engineer approved all gold files,** development and held-out.
- **Some Excellus rule boundaries in the answer key are judgement calls** by the drafter, reviewed by one engineer.
  Excellus carries most of the held-out errors, so its figures depend most on those calls.
- **The held-out set is three documents** and 8 rules, in one use case (ESA and IV iron for anemia of CKD).
- **The LCD held-out document is close to a development document.** L40334 covers the same drugs as L39237 and
  L34356. It was guarded as their sibling, and against their billing articles, so none of their examples were shown.
- **The held-out set has now been seen.** Two crash fixes were made after the first held-out attempts failed, before
  any held-out draft was scored. Both were approved by the project owner, applied to both versions and proven not to
  change any development output. The held-out figures cannot be used to tune a later version.
- **As frozen, neither version could finish these documents.** Neither could read an LCD whose PDF lacks an "LCD ID"
  line, or finish a document whose edition date it could not find.
- **Registry conventions.** The authority key, bindings and plan keys follow registry conventions the extractor cannot
  read from a document. The content-only figure leaves out key, bindings and edition; it moves the held-out totals by
  about two points.
- **Calibration was not rerun on the final freeze.** The 81 of 86 figure predates guide line 7, the three general
  checks and the checker guide lines.
- **Run-to-run variance is large.** v5's three held-out runs range from 42% to 67% fields, and the two development runs
  differ by 9 points. One run is not enough to judge a change.
- **The weekly cap was exceeded by $0.90.** Phase C was capped at $6 and the run logs give $6.90. The cap was enforced
  on the key's usage meter, which lags the run logs. Caps are now enforced on the run-log totals.

## 6. What to do next

- **Test a structural change, not more guide lines.** The largest error cause is document reading: missed rules and
  tests, and wrong grouping. The guide lines helped most where they were written. The next version should test one
  structural change: split passes per section, page images, or a completeness pass per section. Section 1 records
  that the v4 diagnosis judged the first two not needed; the held-out errors now point the other way.
- **Make flags useful.** A 100% flag rate gives the approver no triage. The missed-rule errors need a check at the
  document level, not per rule.
- **A fresh held-out set.** This one has been seen. The next version needs new documents, chosen and approved before
  development starts, with the answer key drafted independently of the extractor's model family and checked by a
  second reviewer.
- **Read edition dates and keys as the registry does,** so that the scope fields stop costing points on every file.
- **Rerun the calibration** on the final code before any new change.

Prepared by NANDHU S K
