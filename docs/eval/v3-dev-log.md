# Ingestion agent v3: development log

Development set only (kanini_context/eval/split.json). At most three rounds with Opus. Held-out documents are not
opened while building.

## Round 1 (run dev-r1, 2 December 2026)

Extractor anthropic/claude-opus-4.5 (OpenRouter), checker GPT-5 mini (Azure, reasoning effort high).
72 new calls. Spend after the round: OpenRouter $2.86, Azure $0.24.

The first attempt stopped on a malformed template: Opus wrote registered element names (for example "Hemoglobin")
in the element slot instead of pointing at words. The code now rejects a slot that is not a span and flags it; a
template that cannot be read flags its group instead of stopping the run. The round was then resumed from the cache.

Scores (eval/golden.py, results file golden-candidates-v3-dev-r1-20261202-1539):

- Rules drafted: 7. Flagged: 7 (flag rate 100%). Clear: 0.
- Field accuracy: 62 of 104 fields (60%).
- Errors on clear rules: 0. Errors not flagged: 25, all from rules or program entries that were missed with no
  completeness flag naming them (8 CMS program entries, the 42 CFR 422.568 Part B drug rule, the UHC J1439 rule).

What went wrong, and the change made for round 2:

1. CMS programs: 10 of 11 groups had no program name, because the name sits in the heading above the group and the
   heading was not shown. Change: every group now shows the heading piece it sits under.
2. UHC J1439: the row's statement does not name the code; only its code block does. Opus labelled the row as about
   nothing, and the completeness check skipped set-aside pieces. Change: a rule-type row is also about the in-scope
   codes of its code blocks, matched by code; an in-scope code that no rule drafts is flagged even when its piece was
   set aside.
3. 42 CFR 422.568: the Part B drug paragraph does not say "standard"; only the section title does. Change: when the
   pieces do not say standard or expedited, code reads the section title.
4. L39237: the typed element names were rejected, so the tests were missing. Change: the fill prompt says the element
   slot points at words too, and that conditions are only facts about the patient or the request.
5. 42 CFR 422.572: "expedited" was also turned into an urgency condition. Change: for a decision timeframe, standard or
   expedited is the deadline's own part, never a condition.
6. A missed program that could not be drafted now gives a file flag on the missing entry.
7. Scoring fix: for a missed rule, every field row is judged like its "found" row (a completeness flag naming the
   subject covers all of them). Before, only the "found" row was.

## Round 2 (run dev-r2, 2 December 2026)

95 new calls. Spend after the round: OpenRouter $5.75, Azure $0.62.

Scores (results file golden-candidates-v3-dev-r2-20261202-1617):

- Rules drafted: 16. Flagged: 16 (flag rate 100%). Clear: 0.
- Field accuracy: 105 of 132 fields (80%), up from 60%. Rules missed: 0 (was 2).
- Errors not flagged: 0 (was 25). The CMS program entries are still missed, but each failure now carries a flag.

Every rule was flagged, so the approver would get no clear rule at all. Most flags were mechanical, not
disagreements about meaning. Changes for round 3:

1. The CMS statistics report is printed in two columns. The segmenter measured each line against the page's right
   edge, so every line of the narrower column looked deliberately short and became its own piece. A line now breaks
   when it is short against its neighbours in the same column, or short against the page with the next line starting
   a new sentence or item. The L39237 criteria list keeps one piece per item, with the same ids.
2. Words are matched across the printed line-break hyphen ("expe- dited"), and a qualifier may be found in the
   heading a piece sits under.
3. The second labeller is compared at the level of concepts (J0885 counts as the ESA concept).
4. The read-back prompt says that extra detail in the document (who must notify whom) is not a difference; only a
   different part, or a missing condition that changes an answer, is.
5. The quiz asks a timeframe rule only about requests of its own speed; the other speed is another rule's question.
6. The labelling prompt says that a statement about the same drugs for another indication is not about the concept.
7. A decision timeframe that is not for a Part B drug (extensions, items and services) is set aside by the scope list
   instead of drafted.

## Round 3 (run dev-r3, 2 December 2026)

79 new calls. Spend after the round: OpenRouter $8.46, Azure $0.92.

Scores (results file golden-candidates-v3-dev-r3-20261202-1652):

- Rules drafted: 9. Flagged: 8. Clear: 1 (the UHC emergency or urgent care exemption, right in every field).
- Field accuracy: 104 of 127 fields (82%). Both CFR timeframe rules are right in every field. Rules missed: 0.
- Errors not flagged: 0.

What is left, and not tuned further (this was the last development round):

1. The read-back check still flags the two correct CFR rules, asking for wording that a rule does not record ("as
   expeditiously as the enrollee's health condition requires").
2. The UHC J0885 rule reads "for a cancer diagnosis" as ICD-10-CM C and D0 codes. Both cross-checks dispute it.
   The reading is marked interpreted, so the flag is fair.
3. The CMS program screen is weak: 5 entries drafted, 8 of the 9 approved programs not found. Every miss carries a
   flag, so none reaches the approver as clear.
4. Most other flags come from the second labeller (41 on the coverage rules), which labels criteria items as
   documentation requirements more often than Opus does.

The code was frozen after this round (kanini_context/eval/v3-freeze.json).

## After the freeze: model comparison and one re-freeze (3 December 2026)

The Sonnet comparison run on the development set finished with the frozen code (results file
golden-candidates-v3-dev-sonnet-20261203-0756): 10 rules, all flagged, 79 of 103 fields right (77%), 0 errors not
flagged.

The GPT-5 mini comparison run stopped twice. The first stop was an Azure connection error; the run resumed from the
cache. The second was a crash: GPT-5 mini drafted a UHC approval rule whose subject is a concept, not a code, and the
code that points the quote at the row's code cell assumed a code. A guard now skips that step for a concept or value
set subject. Runs that did not reach this case give the same output, so the Opus and Sonnet results stand. The code was
re-frozen once (new hash in kanini_context/eval/v3-freeze.json, old hash kept as previous_code_hash). No held-out
document had been run or scored before the re-freeze.
