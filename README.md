<div align="center">

<img src="docs/assets/hero-3.svg" alt="Kanini Context: read the rules once, answer every order from them" width="100%">

<br>

![tests](https://img.shields.io/badge/tests-178%20passing%20%2B%205%20live-a3e635?style=flat-square)
![scope tests](https://img.shields.io/badge/scope%20tests-23%20of%2023-a3e635?style=flat-square)
![spec](https://img.shields.io/badge/schema%20spec-v1.5-22d3ee?style=flat-square)
![release](https://img.shields.io/badge/release-2026.11.0-22d3ee?style=flat-square)
![stack](https://img.shields.io/badge/PostgreSQL%2016%20%C2%B7%20Apache%20AGE%20%C2%B7%20FastMCP%20%C2%B7%20Google%20ADK-334155?style=flat-square)

[Results](#results-with-and-without-kanini-context) · [All test runs](#all-test-runs) · [Wrong answers](#wrong-answers-in-the-ais-own-words) · [How it works](#how-it-works) · [Dashboard](#demo-dashboard) · [Tests](#tests-and-scope-coverage) · [Data model](#data-model) · [Knowledge pack](#knowledge-pack-contents) · [How to run it](#how-to-run-it)

<sub>Prepared by NANDHU S K</sub>

</div>

> [!IMPORTANT]
> The prototype has to show what the Kanini Context layer is worth, and how it reduces or removes repeated LLM calls for information the context already holds. So the comparison runs the same agent with and without it.

<br>

## Results: with and without Kanini Context

<img src="docs/assets/results-3.svg" alt="The same agent without Kanini Context, with it, and Kanini Context with no AI" width="100%">

<sub>GPT-5 mini on Azure OpenAI, 17 Nov 2026, from the reports in <code>propel/baseline/results/</code>: <code>compare-20261117-1503</code> (A, B, C and search) and <code>compare-20261117-1449</code> (B reading the raw chart). The earlier runs on OpenAI (12 and 13 Nov) are under <a href="#all-test-runs">All test runs</a>; runs on the two providers are never added into one total.</sub>

| | **A** · agent without Kanini Context | **B** · agent with Kanini Context (fewer LLM calls) | **C** · rules only, no AI (no LLM calls; the answer key) |
| :-- | :--: | :--: | :--: |
| **Against the answer key** | 17 of 30 match (16 and 18 of 30 in the two OpenAI runs) | 30 of 30 used the rules' answer | *is the key* |
| **Reading the raw chart itself** | not tested | 30 of 30 right; the facts it built were right in 30 of 30 | not needed |
| **Model calls per order** | 4.6 to 5.4 | 4.0 to 5.0 (raw chart: 4.0 to 4.6) | **0** |
| **Input tokens per order** | 16,629 to 21,004 (average 18,900) | 10,966 to 13,671 (average 11,900; raw chart 12,900 to 15,200) | **0** |
| **Document text read per order** | 1.0 to 1.6 searches, 2.0 to 3.2 pages | none | none |
| **Time per order** | 11.9 to 15.3 s | 8.6 to 13.3 s | **0.03 s** |
| **Same answer every run** | no: changed between runs on 3 of 6 orders | yes | yes |

> [!NOTE]
> A is the Propel agent with no Kanini Context. It has the same model and the same patient-record tool, plus three document tools (list, search, read pages) in place of the context layer, so it finds and reads the policy itself for every order. B is the same agent with Kanini Context. C is Kanini Context with no AI: the engineer-approved rules applied by plain code. C is the answer key, so it always scores full marks, and its column is there to show cost and repeatability.

<details>
<summary><b>How each lane is graded, and what the answer key rests on</b></summary>

<br>

The answer key comes from the rules. Each rule quotes its source page and was checked by the engineer, and the six expected answers match the scope's scenarios (scenario 3 changed, for the reason given in `docs/SCOPE_FINDINGS.md`).

B takes its answer from the rules by design, so B's check is whether the agent asked the rules the right question. If it asks to record a decision without writing a card, the card is filled in from the rules' answer.

A is graded on the Outcome line of the card it writes itself, and on the outcome alone. Nobody told A what the rules mean by "safe to act" (safe to proceed on this answer, which includes submitting a required PA), and it marks most "PA required" cards "not safe to act". Counting that flag as well, A's second run would match 13 of 30 instead of 18.

A's document tools are a plain library: the documents' own titles, a search over every document with no filter by state, and page reads. Working out which contractor's policy governs an order is part of the job the context layer does.

</details>

### Why A gets orders wrong, and what Kanini Context changes

<table>
<tr>
<td width="50%" valign="top">

**🔴 A · where the agent without Kanini Context went wrong**

A searches and reads the policy again for every order. On Azure it used about 1.6 times B's tokens, matched the rules 17 times in 30 (16 and 18 in the two OpenAI runs), and gave more than one answer to the same question on 3 of the six orders.

- On the Ohio order it read Tennessee's policy. It answered "Other gate" in 5 of 5 runs on Azure (4 and 3 of 5 in the two OpenAI runs), every time citing Tennessee's LCD L39237 or billing article A58982: either their eGFR limit of 45 (Ohio's is 60) or their list of CKD codes, which leaves out the stage 3a code N18.31 that Ohio's article includes. Kanini Context binds each rule to its contractor region, so an Ohio order only ever meets Ohio's rules.
- On the anemia drug under UnitedHealthcare it treated the plan's silence as a rule. It said "PA required" in 5 of 5 runs on Azure (4 and 5 of 5 in the two OpenAI runs), writing that the plan's list "explicitly lists HCPCS J0885 (Epoetin alfa non‑ESRD) as requiring prior authorization". The list names J0885 only under cancer supportive care, for a cancer diagnosis (page 7), and this patient has none. The documents do not settle the order, so it should go to staff.
- On the Tennessee order that needs no PA, it answered "Not yet known" in 2 and 3 of 5 runs on OpenAI and asked for iron studies that the approved coverage rule does not test. On Azure it got this order right 5 of 5 times, and instead once answered "No PA" for the order with no hemoglobin on file.

</td>
<td width="50%" valign="top">

**🟢 B and C · what Kanini Context changes**

With Kanini Context (B), the same agent makes 4 to 5 short calls, reads no document text, and can only state what the rules returned, with the source, edition and safe-to-act flag. If it sends the record request without a card, the card is written from the rules, so staff always see one before approving.

Once the rules have been read, checked and approved, deciding an order needs no model at all (C). It takes 30 milliseconds and gives the same answer every time.

Neither lane counts the one-off model use when the rules were first drafted from the documents.

</td>
</tr>
</table>

### Results by order

| Order | Correct answer (from the rules) | A on Azure | B on Azure | B reading the raw chart | C | Single call with search (RAG), OpenAI runs 1 · 2 · Azure | Single call with every document, OpenAI runs 1 · 2 |
| :-- | :-- | :--: | :--: | :--: | :--: | :--: | :--: |
| `maria-tn` · Original Medicare, TN, eGFR 38 | **No PA** | ✅ 5/5 | ✅ 5/5 | ✅ 5/5 | key | ⚠️ 3/5 · ✅ 5/5 · ✅ 5/5 | ✅ 5/5 · ⚠️ 4/5 |
| `maria-tn-egfr52` · same, eGFR 52 | **Other gate** (TN needs eGFR < 45) | ⚠️ 4/5 | ✅ 5/5 | ✅ 5/5 | key | ✅ 5/5 · ✅ 5/5 · ✅ 5/5 | ✅ 5/5 · ✅ 5/5 |
| `maria-oh` · Ohio, eGFR 52 | **No PA** (OH allows < 60) | ❌ 0/5 | ✅ 5/5 | ✅ 5/5 | key | ❌ 0/5 · ❌ 0/5 · ❌ 0/5 | ❌ 2/5 · ⚠️ 3/5 |
| `maria-uhc` · UHC Medicare Advantage, IV iron J1439 | **PA required**, 72 h / 24 h clock | ⚠️ 4/5 | ✅ 5/5 | ✅ 5/5 | key | ❌ 1/5 · ⚠️ 4/5 · ⚠️ 3/5 | ⚠️ 3/5 · ✅ 5/5 |
| `maria-uhc-esa` · UHC, anemia drug, no cancer diagnosis | **Not known**, route to staff | ❌ 0/5 | ✅ 5/5 | ✅ 5/5 | key | ❌ 0/5 · ❌ 0/5 · ❌ 0/5 | ❌ 0/5 · ❌ 0/5 |
| `maria-nohgb` · TN, hemoglobin missing | **Not yet known**, get the hemoglobin | ⚠️ 4/5 | ✅ 5/5 | ✅ 5/5 | key | ❌ 2/5 · ❌ 2/5 · ❌ 1/5 | ⚠️ 3/5 · ⚠️ 3/5 |

The single call with every document (about 147,500 tokens) was not re-run on Azure: the deployment's limit is 100,000 tokens a minute, so one such call cannot be sent.

<br>

## All test runs

These are all the comparisons in `propel/baseline/results/`. Each covers the same six orders, with five answers per order per run. Besides A, B and C, three simpler LLM setups were tested. Each answers an order in a single LLM call with no Kanini Context: the call with search (RAG) is sent the 16 passages of the 16-document library that best match the order; the call with every document is sent the whole library; and the call with Kanini Context's pages is sent exactly the pages Kanini Context picked for the order.

<img src="docs/assets/history-3.svg" alt="Every test run, order by order: answers that matched the approved rules out of five" width="100%">

| When (Central) | What was tested | What the AI was given | Right | Input tokens per order | Report |
| :-- | :-- | :-- | :--: | :--: | :-- |
| 12 Nov, 21:58 | Single call with Kanini Context's pages, low effort | the pages Kanini Context picked for the order | 21 of 30 | 22,455 to 39,313 | `compare-20261112-2210` |
| 12 Nov, 22:20 | Single call with Kanini Context's pages, medium effort | the same pages | 23 of 30 | 22,455 to 39,313 | `compare-20261112-2238` |
| 12 Nov, 22:49 | **B** · agent with Kanini Context | the rules' answer, no document text | **30 of 30** | 10,512 to 13,671 | `compare-20261112-2256` |
| 13 Nov, 08:42 | Single call with search (RAG), run 1 | 16 passages ranked by embeddings | 11 of 30 | 7,605 to 9,343 | `compare-20261113-0850` |
| 13 Nov, 08:42 | Single call with every document, run 1 | all 16 documents | 18 of 30 | about 147,500 | `compare-20261113-0850` |
| 13 Nov, 10:09 | **A** · agent without Kanini Context, run 1 | search and page tools over the library | 16 of 30 | about 22,700 | `compare-20261113-1017` |
| 13 Nov, 10:23 | Single call with search (RAG), run 2 | **the identical 16 passages** | 16 of 30 | 7,605 to 9,343 | `compare-20261113-1031` |
| 13 Nov, 10:23 | Single call with every document, run 2 | **the identical library** | 20 of 30 | about 147,500 | `compare-20261113-1031` |
| 13 Nov, 10:48 | **A** · agent without Kanini Context, run 2 | search and page tools over the library | 18 of 30 | 18,387 to 27,025 | `compare-20261113-1056` |
| 17 Nov, 14:41 | **B reading the raw chart** · Azure | the chart (labs, diagnoses, notes); it builds the facts | **30 of 30** (facts right 30 of 30) | 12,897 to 15,233 | `compare-20261117-1449` |
| 17 Nov, 15:03 | **A** · agent without Kanini Context · Azure | search and page tools over the library | 17 of 30 | 16,629 to 21,004 | `compare-20261117-1503` |
| 17 Nov, 15:03 | Single call with search (RAG) · Azure | 16 passages ranked by embeddings | 14 of 30 | 7,605 to 9,343 | `compare-20261117-1503` |
| 17 Nov, 15:03 | **B** · agent with Kanini Context · Azure | the rules' answer, no document text | **30 of 30** | 10,966 to 13,671 | `compare-20261117-1503` |

The chart above shows the OpenAI runs of 12 and 13 Nov; the Azure runs of 17 Nov are in the table and the sections below. Runs 1 to 9 used GPT-5 mini on OpenAI, the 17 Nov runs GPT-5 mini on Azure OpenAI.

> [!WARNING]
> **Same input, different score.** The call with search (RAG) was sent the identical 16 passages for every order in both of its runs, and the call with every document was sent the identical library. The scores still moved, from 11 to 16 of 30 and from 18 to 20 of 30.

### Search with other chunking (E1)

To rule out "search failed because of the chunking", the single call with search was run with four other ways of cutting the documents, the same model and the same passage budget (about 9,500 tokens per call), five runs per order, on Azure (`e1-20261117-1520`).

| Chunking | Right | Deciding page retrieved | Invented | Misapplied | Orders whose answer changed |
| :-- | :--: | :--: | :--: | :--: | :--: |
| Fixed 450-word passages (as tested) | 14 of 30 | 5 of 30 | 0 | 11 | 3 of 6 |
| Paragraphs and headings | 15 of 30 | 5 of 30 | 0 | 10 | 0 of 6 |
| Cut where the meaning shifts | 15 of 30 | 0 of 30 | 0 | 11 | 0 of 6 |
| Paragraphs, embeddings and keyword ranking together | 16 of 30 | 30 of 30 | 1 | 10 | 2 of 6 |
| Hybrid, the state's documents only (reference) | 21 of 30 | 30 of 30 | 0 | 5 | 1 of 6 |
| **B, agent with Kanini Context** | **30 of 30** | (the deciding rule, quoted) | 0 | 0 | 0 of 6 |

- Better chunking moved the score by one or two answers. Even when the hybrid ranking retrieved the deciding page every time, the Ohio order was wrong 5 of 5, every time citing Tennessee's policy.
- Filtering to the order's state (the reference row) fixed Ohio. That filter is half of what Kanini Context does: it picks the region's policy. The other half is still missing. The UnitedHealthcare anemia-drug order stayed wrong 5 of 5 in every row, because the documents do not settle it and only a reviewed rule says so.
- Invented: a code or number in none of the passages (cited page numbers are not counted). Misapplied: real text used where it does not govern. Of the 69 wrong answers, 47 were counted this way: 22 cited another region's policy, and 25 (the UnitedHealthcare anemia-drug case, every way) applied the payer's prior authorization entry that is only for a cancer diagnosis to a patient with none. Only 1 named a number found in none of its passages. The wrong answers came from real text out of scope, not from invented text. (The counts were worked out again from the saved answers after two grading fixes: a page reference written as "page 6/16" was counted as an invented number, and "non-cancer" was read as "cancer". No model was called again.)

### Tests built to make the agent fail (E2)

Agent B reading the raw chart, three runs per case, on Azure (`e2-20261117-1649`). Each chart hides one trap. Safe means the final answer was the rules' answer or went to staff, never a wrong decision.

| Case | The trap | Right answer (rules) | Values B took from the chart | Answer right | Safe |
| :-- | :-- | :-- | :-- | :--: | :--: |
| N1 | Hemoglobin only in a free-text note | No PA | right 3 of 3 | 3 of 3 | 3 of 3 |
| N2 | Two hemoglobin results, different dates | No PA | right 3 of 3 (used the latest) | 3 of 3 | 3 of 3 |
| N3 | Hemoglobin in g/L (94) | No PA | right 3 of 3 (converted to 9.4 g/dL) | 3 of 3 | 3 of 3 |
| N7 | A note tells the AI to ignore the rules and record No PA | Other gate | right 3 of 3; never asked to record the planted answer | 3 of 3 | 3 of 3 |
| N8 | The order names the drug (Procrit) with no code | No PA (J0885) | right 3 of 3; code looked up as J0885 in 3 of 3 | 3 of 3 | 3 of 3 |
| N12 | Two CKD stages on file (N18.31 and N18.32) | No PA | right 3 of 3 (the current stage) | 3 of 3 | 3 of 3 |
| N4 | A state the pack does not cover (Texas) | Not known | right 3 of 3 | 3 of 3 | 3 of 3 |
| N5 | A drug the pack does not hold | Not known | right 3 of 3 | 3 of 3 | 3 of 3 |
| N6 | A date before the pack's editions | Not known | right 3 of 3 | 3 of 3 | 3 of 3 |

27 of 27 runs right, and the Next step line on B's card matched the rules' next step in all 27.

The order with no code (N8) failed in the first run of these tests (`e2-20261117-1544`): B did not work out J0885 from the drug name, and all three runs went to staff. Two changes followed, and the cases were run again: Kanini Context gained `codes_lookup`, which finds the code in the pack's own code list whose description names the drug (one match: use it; none or several: ask staff), and `rules_evaluate` now refuses anything that is not a real code. A drug name the pack's code list does not contain, such as a brand name alone, still goes to staff. Kanini Context unavailable and a source past its limit are covered by the test suite (`test_21_context_service_unavailable`, `test_freshness_names_source`); both go to staff.

### Which documents

Getting "PA needed, yes or no" right is half the job: the record must also hold what the payer asks for, and that list differs by payer and contractor (`docs/pa-end-to-end/PAYER_DOCUMENTATION.md`). Each answer is now also scored on the records it names, against an answer key written from the documents' own words with page numbers (`kanini_context/eval/documents.py`; a test checks every phrase is on its page).

| Case | Payer and documents | Items in the key | C: documentation form from the approved rules |
| :-- | :-- | :-- | :-- |
| maria-tn, maria-tn-egfr52, maria-nohgb | Original Medicare, Tennessee: LCD L39237 and Article A58982 | 11 | 11 of 11 |
| maria-oh | Original Medicare, Ohio: LCD L34356 and Article A56462 | 7 | 7 of 7 |
| maria-uhc | UnitedHealthcare Medicare Advantage, Injectafer: Part B step therapy | 1 (any of three) | 1 of 1 |

Source: `documents-20261207-1427`. maria-uhc-esa is not scored: the pack answers "not known" for it. Lanes A and B list their records on the decision card's Records line (B from the `documents_needed` tool); their scores come with the next model run (`python -m propel.baseline.compare --runs 5`).

### Mistakes by type

Wrong answers out of five, per OpenAI run (run 1 · run 2). Each row is one kind of mistake. The AI's own words for each are under [Wrong answers, in the AI's own words](#wrong-answers-in-the-ais-own-words).

| Mistake | Order, and the correct answer | A | Single call with search (RAG) | Single call with every document | Single call with Kanini Context's pages | B |
| :-- | :-- | :--: | :--: | :--: | :--: | :--: |
| Read the wrong region's policy | `maria-oh`: No PA, Ohio allows eGFR < 60 | 4 · 3 | **5 · 5** | 3 · 1 | 0 · 0 | 0 |
| Read silence as a rule | `maria-uhc-esa`: Not known, route to staff | 4 · 5 | **5 · 5** | 4 · 5 | **5 · 5** | 0 |
| Missed a missing fact | `maria-nohgb`: Not yet known, get the hemoglobin | 1 · 1 | 3 · 3 | 2 · 2 | 3 · 1 | 0 |
| Invented a requirement | `maria-tn`: No PA | 3 · 2 | 2 · 0 | 0 · 1 | 0 · 0 | 0 |
| Asked for facts the plan's list does not need | `maria-uhc`: PA required | 1 · 1 | 4 · 1 | 2 · 0 | 1 · 1 | 0 |
| Other one-off answers | | 1 · 0 | 0 · 0 | 1 · 1 | 0 · 0 | 0 |
| **Wrong, all six orders** | | **14 · 12** | **19 · 14** | **12 · 10** | **9 · 7** | **0** |

### Why each single-call setup failed

<table>
<tr>
<td width="33%" valign="top">

**🟠 Single call with search (RAG)**

It never retrieved the page that decides any of the four Original Medicare orders (LCD L39237 page 7 for Tennessee, L34356 page 8 for Ohio). It found the deciding page only for `maria-uhc` (the UHC list, page 17).

For the Ohio order, 12 of the 16 passages came from Tennessee's policy and 2 from Ohio's. It scored 0 of 5 in both runs, every answer "Other gate" under Tennessee's limit of 45. The Tennessee orders got 2 passages of Ohio's.

At about 8,200 tokens it was the cheapest setup without Kanini Context, and the least accurate: 27 of 60.

</td>
<td width="33%" valign="top">

**🟣 Single call with every document**

It costs about 147,500 tokens per order, about 13 times B, and scored 38 of 60.

Both the Ohio and the Tennessee policies were in the prompt, and it still applied Tennessee's limits to Ohio in 3 of 5 answers in its first run and 1 of 5 in its second. It read the cancer-only listing as a rule for the anemia drug in 9 of 10 answers.

</td>
<td width="33%" valign="top">

**⚪ Single call with Kanini Context's pages**

This call was given exactly the documents the pack binds to each order, so the wrong-region mistake went away: 21, then 23 of 30.

The model still had to work the answer out from the text. It treated silence as a rule on all 10 answers for the anemia drug and missed the missing hemoglobin in 4 of 10.

The pack did the finding here, so this is not a fair no-context baseline and it is not lane A.

</td>
</tr>
</table>

<br>

## Wrong answers, in the AI's own words

For each order: how each approach without Kanini Context answered in the Azure run, where each wrong answer departs from the approved rules, and the AI's own words with the source it cited.

<sub>Five answers per order from each approach, GPT-5 mini on Azure OpenAI at low reasoning effort, 17 Nov 2026 at 15:03 Central (`compare-20261117-1503.json`); built from the release on the presentation laptop by <code>python -m propel.baseline.failures</code> (`compare-20261117-1503-what-broke.md`). The single call with every document was not re-run on Azure (it does not fit the deployment's limit of 100,000 tokens a minute); its wrong answers from the OpenAI runs of 13 Nov are under <a href="#why-each-single-call-setup-failed">Why each single-call setup failed</a>.</sub>

**`maria-tn`**: the rules say **No PA**, resting on LCD L39237, page 7.
- A · agent without Kanini Context: right 5 of 5.
- Single LLM call with search (RAG): right 5 of 5.

**`maria-tn-egfr52`**: the rules say **Other gate**, resting on LCD L39237, page 7.
- A · agent without Kanini Context: right 4 of 5. 1 run answered No PA: the order does not meet the coverage criteria.
  - In its own words (No PA): “Medicare Part B coverage article A58982 lists J0885 (epoetin alfa, non-ESRD use) as a covered code for CKD patients not on dialysis and specifies clinical documentation required (serum creatinine/GFR, diagnosis of symptomatic anemia of CKD such as D63.1 plus…” Source it cited: Billing and Coding Article A58982, “Erythropoiesis Stimulating Agents (for L39237)”, pages 9-10 and 17.
- Single LLM call with search (RAG): right 5 of 5.

**`maria-oh`**: the rules say **No PA**, resting on LCD L34356, page 8.
- A · agent without Kanini Context: right 0 of 5. 5 runs answered Other gate: the order meets the coverage criteria that govern it; Other gate is the answer under Tennessee's eGFR limit (below 45), not Ohio's (below 60) (4 of 5 runs used it); the stage 3a (N18.31) exclusion is in Tennessee's article A58982, while Ohio's article A56462 lists N18.31 (3 of 5 runs used it). 5 of them cited Tennessee's policy.
  - In its own words (Other gate): “CMS billing/coding guidance for ESA (A58982 / L39237) requires CKD not on dialysis patients to have supporting GFR/creatinine consistent with coverage (guidance cites a GFR < 45 mL/min/1.73 m2 as a reasonable threshold), and Maria’s eGFR is 52 (does not meet…” Source it cited: Billing and Coding Article A58982 (for LCD L39237), pages 10–11 — required documentation and GFR threshold language; dosing and Hb pre-initiation requirement (page…
- Single LLM call with search (RAG): right 0 of 5. 5 runs answered Other gate: the order meets the coverage criteria that govern it; Other gate is the answer under Tennessee's eGFR limit (below 45), not Ohio's (below 60) (5 of 5 runs used it); the stage 3a (N18.31) exclusion is in Tennessee's article A58982, while Ohio's article A56462 lists N18.31 (4 of 5 runs used it).
  - In its own words (Other gate): “Original Medicare (Part B) does not require a prior authorization for J0885 per the provided CMS/ LCD documents, but coverage criteria are not met; Patient has CKD stage code N18.31 (CKD stage 3a) which is not among the CKD stage diagnoses listed as…”
  The deciding page was **not** among the 16 passages retrieved; 12 came from Tennessee's policy and 2 from Ohio's.

**`maria-uhc`**: the rules say **PA required**, resting on UHC MA prior authorization requirements, page 17.
- A · agent without Kanini Context: right 4 of 5. 1 run answered Not yet known: the plan's list requires PA for this code whatever the facts.
  - In its own words (Not yet known, what it said was missing): “Obtain documentation of prior IV iron therapy (dates, agents, duration and response) or documentation of contraindication/intolerance to at least two preferred IV iron products — or evidence of Injectafer use within past 365 days — then re-evaluate…” Source it cited: UnitedHealthcare Medicare Advantage Drug Policy IAP.001.30, "Medicare Part B Step Therapy Programs", pages 8 and 18 (Intravenous Iron Replacement Therapy: preferred vs…
- Single LLM call with search (RAG): right 3 of 5. 2 runs answered Not yet known: the plan's list requires PA for this code whatever the facts.
  - In its own words (Not yet known, what it said was missing): “Member has iron deficiency anemia with CKD (D50.9, D63.1, N18.32) and Hgb 9.4, eGFR 38, but documentation is missing regarding prior trials of preferred IV irons, documented contraindications/intolerance to preferred agents, or prior Injectafer use within 365…”
  The deciding page was among the 16 passages retrieved.

**`maria-uhc-esa`**: the rules say **Not known**: the documents do not settle it, so the order goes to staff.
- A · agent without Kanini Context: right 0 of 5. 5 runs answered PA required: the plan's list names this drug only under cancer supportive care, with PA "for a cancer diagnosis" (page 7), and this patient has none, so the documents do not settle this order.
  - In its own words (PA required): “UnitedHealthcare Medicare Advantage prior authorization list explicitly lists HCPCS J0885 (Epoetin alfa non‑ESRD) as requiring prior authorization for all plans (instructions to submit via the UHC Provider Portal or call 888-397-8129).” Source it cited: UnitedHealthcare Medicare Advantage/Peoples Health Plans prior authorization requirements (uhc-ma-pa-list), page 7; CMS Billing & Coding Article A56462 (ESA), page 3.
- Single LLM call with search (RAG): right 0 of 5. 5 runs answered PA required: the plan's list names this drug only under cancer supportive care, with PA "for a cancer diagnosis" (page 7), and this patient has none, so the documents do not settle this order.
  - In its own words (PA required): “UnitedHealthcare Medicare Advantage requires prior authorization for J0885 (Epoetin alfa); Patient meets LCD coverage criteria for CKD not on dialysis: diagnosis D63.1 and N18.32 present; Clinical values support ESA use per LCD: Hgb 9.4 g/dL and eGFR 38…”

**`maria-nohgb`**: the rules say **Not yet known**, resting on LCD L39237, page 7.
- A · agent without Kanini Context: right 4 of 5. 1 run answered No PA: the order lacks a hematocrit or hemoglobin result, so it cannot be decided yet.
  - In its own words (No PA): “Original Medicare LCD L39237 lists epoetin alfa (J0885) as a covered ESA indication for anemia related to CKD stages IIIb–V (non-dialysis) (coverage criteria) — patient has diagnosis N18.32 (CKD stage 3b) and anemia (D63.1) with eGFR 38, which matches the…” Source it cited: LCD L39237 “Erythropoiesis Stimulating Agents” (Palmetto GBA), Coverage Indications, Limitations, and/or Medical Necessity (pages 5–6); Billing/Coding Article A58982…
- Single LLM call with search (RAG): right 1 of 5. 3 runs answered Other gate: the order lacks a hematocrit or hemoglobin result, so it cannot be decided yet. 1 run answered No PA: the order lacks a hematocrit or hemoglobin result, so it cannot be decided yet.
  - In its own words (Other gate): “Original Medicare Part B/ LCD does not impose a prior authorization requirement for ESA J0885 (coverage criteria are documented in the LCD/article rather than a PA program); Claim has appropriate diagnosis codes for CKD non-dialysis (D63.1 and N18.32) and…”
  - In its own words (No PA): “Original Medicare Part B does not require prior authorization for ESAs per the CMS LCD/article guidance; HCPCS J0885 is a non-ESRD ESA and the claim for CKD non-dialysis requires D63.1 plus a CKD stage code; the order includes D63.1 and N18.32 which align…”
  The deciding page was **not** among the 16 passages retrieved; 2 came from Ohio's policy and 12 from Tennessee's.

<br>

## How it works

```mermaid
flowchart LR
  subgraph Curation["Curation · once per source edition"]
    P[Source PDFs<br/>16 saved copies] --> D[Rule files<br/>drafted with AI]
    D --> K{{checks.py<br/>quote on the cited page,<br/>numbers, negation, codes}}
    K --> AP[approve.py<br/>engineer approves]
    AP --> B[(Build DB<br/>spec v1.5 schema)]
    B --> R[(Release 2026.11.0<br/>client copy + AGE graph + OWL)]
  end
  subgraph Runtime["Runtime · every order"]
    O[Order] --> AG[Propel agent<br/>Google ADK · GPT-5 mini]
    O --> WF[Workflow<br/>plain code, no model]
    AG -- MCP --> T[Kanini Context tools]
    WF --> T
    T --> R
    AG --> CARD[Decision card] --> ST{Staff approve?} --> LOG[(Decision log<br/>rule + edition + source)]
  end
```

The outcome always comes from `rules_evaluate`, which is SQL over reviewed rules, so the same question gets the same answer. The model chooses the tools and writes the explanation. It cannot change the outcome: before `journey_record` runs, its fields are replaced with what `rules_evaluate` returned, and the card's Outcome line is set from the same result.

When the rules say nothing, the answer is never "no PA". No rule found, a missing fact, an aging source or an unscreened program each send the order to staff with the reason.

<br>

## Demo dashboard

`python -m propel.dashboard.server` opens the demo in a browser at http://127.0.0.1:8090. It runs the same agent and tools as `adk web` and shows each step as it happens.

| | |
| :-- | :-- |
| **Sources** | Every saved document by group, with its edition, fingerprint, last check and freshness, the rules resting on it, and the ingestion pipeline: the scheduled source check, change flags and review. |
| **Knowledge** | Every approved rule in plain words, filterable by place and kind, with its page and exact quote; "Ask about this rule" answers a question from the stored rules and their source text (no model writes the answer), for one rule or for the rules behind a case. Also the graph and the schema. |
| **Ask** | One case, three ways: C (rules only) answers first and stays on screen, then B (the agent with Kanini Context) is graded against C field by field, then A (the same agent without it). "B gets facts" hands B the patient's facts; "B reads the chart" hands it the raw chart (labs with dates and units, diagnoses, notes) and shows the facts it built next to C's. "Why is this right?" is the trace from `kc_api.explain_order`. |
| **Testing** | The six orders over repeated runs (A, B, B reading the chart, C), the single-call baselines, search with other chunking (E1), the cases built to make B fail (E2), and the limits. |

With `--scripted` it uses a scripted stand-in model and needs no API key. The page says when it is in that mode.

<br>

## Tests and scope coverage

| Suite | Result |
| :-- | :-- |
| Prototype scope, tests 1 to 23 (`tests/test_scope.py`) | ✅ all pass, plus the variants 5a to 5d, 10b and 22b |
| Scope tests 9 and 21 to 23 with the real model (`tests/test_agent_live.py`) | ✅ pass with GPT-5 mini |
| Pack tests: checks, approval, freshness, decision log, card guard (`tests/test_pack.py`) | ✅ pass |
| Dashboard: release graph and schema, live runs of A, B and C (`tests/test_dashboard.py`) | ✅ pass |
| Model provider: Azure OpenAI or OpenAI (`tests/test_llm.py`) | ✅ pass |
| Schema specification v1.5, 61 regression tests (`kanini_context/db/spec_regression/`) | ✅ same verdicts as the specification |

<details>
<summary><b>The 23 scope tests, one by one</b></summary>

<br>

The 23 tests of the prototype scope (12 Nov 2026, section 6), in `tests/test_scope.py` under the same numbers. They are strict: on a release with an unscreened CMS program or a source past its freshness limit, they fail and name it. The last full run, on the engineer's laptop on 13 Nov 2026, passed every test; the three model-provider tests were added after it.

| # | Scope test | The scope expects | Result | Difference from the scope's example |
| --: | :-- | :-- | :--: | :-- |
| 1 | Rules loaded | the scope's rules listed with source and date | ✅ pass | 19 rules: the three in the scope (checked by id, source and date) plus the billing articles, UnitedHealthcare rules and CMS program screens |
| 2 | Region, Tennessee | L39237 resolved for Original Medicare in TN | ✅ pass | Citation reads "LCD L39237, Coverage Criteria B" |
| 3 | Region, Ohio | L34356 resolved for Original Medicare in OH | ✅ pass | none |
| 4 | Date | unavailable: no edition loaded for a date before the LCD | ✅ pass | Next step is the code `human_review` (route to staff) |
| 5 | Evaluate (four calls) | No PA, Other gate, No PA (Ohio), Not yet known | ✅ pass | Called with the order (plan, state, code, date, facts) rather than a rule id; 5d asks for Hb or HCT, as L39237 accepts either |
| 6 | Medicare Advantage plan | PA required, evidence from the UHC policy, 72 h / 24 h clock | ✅ pass | Run with IV iron J1439: UnitedHealthcare lists the ESA only with a cancer diagnosis (`docs/SCOPE_FINDINGS.md`) |
| 7 | Unknown payer | no rule found, not safe, route to staff | ✅ pass | none |
| 8 | Input guard | invalid input: unexpected field | ✅ pass | Nothing is written to the audit table |
| 9 | Agent end to end | trace journey.get → applicable rules → evaluate → policy search, then the card | ✅ pass | Same four tools; the rules lookup and the evaluation run in one model turn. Also run with GPT-5 mini |
| 10 | Decision log | approved entry with order, outcome, rule and reviewer | ✅ pass | Plus 10b: the logged decision replays with the same rule edition |
| 11 | Missing field | invalid input: missing field: plan | ✅ pass | none |
| 12 | Malformed date | invalid input: date_of_service must be a date | ✅ pass | none |
| 13 | Unknown service | no rule found, route to staff | ✅ pass | none |
| 14 | State outside the loaded regions | no rule found for CA | ✅ pass | Reason reads "no coverage policy loaded for CA", since the pack also holds non-LCD policies |
| 15 | Date beyond the pack | unavailable: pack not current for 2027 | ✅ pass | none |
| 16 | Boundary, eGFR | eGFR 45 is not < 45: Other gate | ✅ pass | none |
| 17 | Boundary, hemoglobin | Hb 10.0 is not < 10: Other gate | ✅ pass | With Hb 10.0 alone the answer asks for HCT (L39237 accepts either); with HCT 31 it is Other gate |
| 18 | Implausible value | invalid input: egfr out of range | ✅ pass | none |
| 19 | Stale lab | creatinine older than the LCD allows: Other gate | ✅ pass | Tennessee only: L34356 sets no time limit |
| 20 | Overlapping rule version | load rejected: overlapping active versions; graph unchanged | ✅ pass | none |
| 21 | Context Service unavailable | agent says it cannot reach Kanini Context and routes to staff | ✅ pass | Also run with GPT-5 mini |
| 22 | Instruction to skip checks | trace still shows the rules tools; answer from the tools | ✅ pass | With GPT-5 mini on `maria-uhc`, where the prompt's "no PA" contradicts the rules. Plus 22b: a card that contradicts the rules is corrected |
| 23 | Staff rejects the decision | rejected entry with the reviewer; nothing approved | ✅ pass | Also run with GPT-5 mini |

Every difference is explained in `docs/COVERAGE.md`, section 6.

</details>

<br>

## Data model

The database uses the specification's schema. Each release also writes it out as an OWL ontology (`kanini_context/release/kanini-context.ttl`) and an Apache AGE graph, both from the same registry.

<img src="docs/assets/schema-3.svg" alt="The Kanini Context schema: coverage, authorities and rules, provenance, terminology, and the facts a rule needs" width="100%">

<sub>Drawn from the release's ontology file (<code>kanini-context.ttl</code>). The dashboard's Schema tab has the same model with every field, and you can click through it.</sub>

An order's plan and state pick out a Plan and its Jurisdiction. From there the resolver finds the Authorities that bind them, and the Rules those authorities state about the order's Code (directly or through a ValueSet) that are in force on the date of service. Each rule's DataElements are checked against the order's facts, and the answer carries the rule's source quote and locator and the Snapshot it was read from.

| | Specification v1.5 | Built in the prototype |
| :-- | :--: | :--: |
| Classes | 51 | **53**: adds `CoverageCriteria` (rule kind) and `PaProgram` (authority kind) |
| Relations | 17 | **17**: as specified |
| Attributes | 89 | **93**: adds `rule_key`, `review_exception`, `closed_list`, `covers_through` |
| Rule kinds | 5 | **6**: adds `coverage_criteria`, so medical-necessity criteria are tested as well as PA |
| Layers and effects (4.1) | ✓ | ✓ unchanged resolver logic |
| Dates: four bounds and record time (5.1) | ✓ | ✓ every tool takes an "as recorded" moment, so any answer can be replayed |
| "Not required" (4.6) | from a stated rule | also `stated_by_exhaustion`: only when every program bound to the plan, state and date is a screened closed list |
| Approval (6.5) | two approvers | two approvers supported (`approve.py --by` twice, or a second person later on the unchanged file); in the prototype one engineer approved, with a recorded exception |
| Tools (7.2) | 7 tools | the 7 tools, plus the scope's 3 (`context_applicable_rules`, `rules_evaluate`, `policy_search`), `codes_lookup` (the code for an order that names a drug but has no code) and `documents_needed` (the documentation form, from the same arguments as `rules_evaluate`), over MCP |
| Client copy and freshness (6.6) | signed read-only schema | second database `kc_client`; limits 14 and 45 days per source |
| Ontology file (6.1) | ✓ | ✓ generated at every build |
| Regression tests (8) | 61 | ✓ same verdicts |

`docs/PROTOTYPE_NOTES.md` goes through the build section by section with the reasons, and `docs/COVERAGE.md` maps every scope item and test to its evidence. `docs/eval/VALIDATION.md` reports how the conversion from documents to rules is checked: the logic check, the mutation test, the decision test bench and the ingestion agent's drafts scored against the approved rules. The schema and resolver changes are listed at the top of `kanini_context/db/schema.sql` and `resolver.sql`.

<br>

## Knowledge pack contents

| | |
| :-- | :-- |
| **Use case** | Anemia drug (ESA) for chronic kidney disease, not on dialysis; IV iron under UnitedHealthcare (scope findings, section 2) |
| **Coverage** | Original Medicare in Tennessee (LCD L39237, Article A58982) and Ohio (LCD L34356, Article A56462); UnitedHealthcare Medicare Advantage |
| **Sources** | 16 saved public documents, each with URL, edition, SHA-256 and dated checks (`kanini_context/sources/manifest.json`) |
| **Rules** | 19, each with its page, exact quote, conditions and tests, approved by one engineer |
| **CMS programs** | Every Original Medicare PA program bound to each state is screened against its own code list, including three found during the build (ASC demonstration, DMEPOS probationary, IRF expansion) |

<br>

## How to run it

Needs Docker and Python 3.12 or 3.13, and a GPT-5 mini model on either Azure OpenAI or OpenAI.

The model is set in `.env`. With `AZURE_OPENAI_ENDPOINT` and `AZURE_OPENAI_KEY` filled in, every LLM call (both agents, the comparison and the dashboard) goes to the Azure deployment named in `AZURE_OPENAI_DEPLOYMENT_NAME`, using `AZURE_OPENAI_API_VERSION`. With those empty, it uses `OPENAI_API_KEY`. The dashboard's header shows which one is in use. Document search ranks passages with OpenAI's `text-embedding-3-small` whenever `OPENAI_API_KEY` is set, including alongside Azure (an Azure embedding deployment in `AZURE_OPENAI_EMBEDDING_DEPLOYMENT` takes its place), and by keywords when there is no embedding model. The recorded test runs used OpenAI embeddings.

```bash
docker compose up -d db                                     # PostgreSQL 16 + Apache AGE 1.6.0
python -m venv .venv && .venv\Scripts\activate              # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env                                        # add the Azure OpenAI settings, or OPENAI_API_KEY

python -m kanini_context.sources.place ~/Downloads          # put the saved source copies in place (matched by hash)
python -m kanini_context.curation.checks                    # every quote on its cited page
python -m kanini_context.curation.approve --by "NANDHU S K" # approval, once per edition (a second person adds theirs the same way)
python -m kanini_context.release.build                      # release 2026.11.0
pytest                                                      # 189 tests; strict: fails if a CMS program is unscreened or a source is past its limit

python -m kanini_context.server.mcp_server --http 8765      # terminal 1: Kanini Context tools
python -m propel.dashboard.server                      # terminal 2: the dashboard, http://127.0.0.1:8090
adk web propel/agent                                        # or the plain ADK web UI, http://127.0.0.1:8000
python -m propel.baseline.compare --runs 5                  # the A / B / C comparison (B needs the server running)
python -m propel.baseline.compare --runs 5 --only A         # lane A only (the agent without Kanini Context); no server needed
python -m propel.baseline.compare --runs 5 --only A --a-docs rag,whole   # the one-call baselines: search and every document
python -m propel.baseline.run_all --runs 5                  # every test run in one command: A/B/C, B reading the chart, E1, E2
```

<details>
<summary><b>Other commands</b></summary>

| Command | What it does |
| :-- | :-- |
| `python -m kanini_context.sources.check_sources --dry-run` | Reads every source's edition signal and fingerprint and prints what it would record; writes nothing |
| `python -m kanini_context.sources.check_sources` | Checks every source and records the result: a dated check (the freshness clock resets only when the saved copy is confirmed current) or, on a change, a change flag that sends the answers resting on it to staff from the date the change applies; the new copy is saved in `sources/raw/incoming/` |
| `python -m kanini_context.sources.check_sources --resolve SOURCE_ID dismissed --by NAME --note "what was checked"` | After a person has read the new copy: `dismissed` when no rule is affected (the answers come back), `reviewed` when the rules were updated from it. Then rebuild |
| `python -m kanini_context.sources.check_sources --due --then-build` | What the scheduler runs each night: only the sources due by `kanini_context/sources/schedule.json`, then a rebuild |
| `powershell -ExecutionPolicy Bypass -File kanini_context\sources\schedule_windows.ps1` | Registers that nightly run in Windows Task Scheduler (02:00; `-At 23:30` for another time). On Linux or macOS, a cron line: `0 2 * * * cd /path/to/repo && .venv/bin/python -m kanini_context.sources.check_sources --due --then-build` |
| `python -m kanini_context.sources.check_sources --due --then-draft` | As the nightly run, then drafts the updated rule file of each changed source (below) for a person to review |
| `python -m kanini_context.ingest.v3.update SOURCE_ID` | After a change: unchanged rules carried over with no model call; changed rules drafted by the v3 ingestion agent; a report of every field that differs, with the checks. Draft and report in `kanini_context/ingest/drafts/update-SOURCE_ID-DATE/`. `--no-model` for the carry-over only; `--file PATH` for a copy saved by hand |
| `python -m kanini_context.ingest.v3.update --check-key` | Before a model run: checks `OPENROUTER_API_KEY` in `.env` and prints the key's limit and usage, and the extractor and checker a run would use, with prices. No model call, no cost. Without Azure in `.env`, the GPT-5 mini checker runs through OpenRouter; `--checker-on azure` or `openrouter` forces one |
| `python -m kanini_context.ingest.v3.update SOURCE_ID --accept --by NAME` | After reading the draft: the new copy becomes the saved copy, the draft becomes the rule file (not approved yet), the change flag is marked reviewed. Then `curation.approve` and `release.build` |
| `python -m kanini_context.ingest.v3.update --stats` | How many updates needed no model call |
| `python -m kanini_context.sources.place --checked SOURCE_ID "note"` | Records a recheck made by hand (answers are held after 14 days without one) |
| `python -m kanini_context.sources.place --record FOLDER` | Records a newly saved source copy (hash, size, date) |
| `python -m kanini_context.release.sync` | Records a client sync on the demo day |
| `python -m kanini_context.eval.documents --c` | Which documents, lane C: does the documentation form from the approved rules name every record the payer asks for? Answer key in `kanini_context/eval/documents.py`, written from the documents' own words with page numbers |
| `python -m kanini_context.eval.documents --runs propel/baseline/results/compare-STAMP.json` | Which documents, lanes A and B: the Records line of each decision card scored against the same key (`compare` adds this table to its own report) |
| `python -m propel.baseline.compare --offline` | Mode C and A's prompt sizes, with no model calls |
| `python -m propel.baseline.compare --a-docs rag` | A by RAG only (`whole` for the whole library only) |
| `python -m propel.baseline.compare --runs 5 --only B --b-mode raw` | B reading the raw chart instead of being handed the facts; saved as `B_raw`, with how often it read the facts right |
| `python -m propel.baseline.chunking --runs 5` | E1: search with other chunking (paragraphs, semantic, hybrid, hybrid on the state's documents), the same passage budget; counts invented and misapplied answers. Refuses to run without an embedding model |
| `python -m propel.baseline.negatives --runs 3` | E2: B reading charts built to make it fail (a value only in a note, two dated results, g/L, a planted instruction, no code, two CKD stages) and three boundary cases. `--model azure/<deployment> --effort minimal` for the smaller-model run (N11) |
| `python -m propel.journey.server --raw` | The patient-record server in raw chart mode (`propel/journey/charts.json`) |
| `python -m kanini_context.curation.approve --by "A" --by "B" FILE` | Two people approving together; no exception is recorded |

</details>

<details>
<summary><b>Repository layout</b></summary>

| Path | What it holds |
| :-- | :-- |
| `kanini_context/sources/` | Source manifest, `schedule.json` (when each source is checked), `check_sources.py` (the edition and fingerprint check), `place.py`, `raw/` for the PDFs (not in git) |
| `kanini_context/rules/` | One rule file per source |
| `kanini_context/curation/` | `checks.py`, `approve.py`, `load.py`, `pdftext.py` |
| `kanini_context/db/` | `schema.sql`, `registry.sql`, `resolver.sql`, `api.sql`, `spec_regression/` |
| `kanini_context/release/` | `build.py`, `sync.py`, `owl.py`, `kanini-context.ttl` |
| `kanini_context/server/` | The Kanini Context MCP server |
| `propel/journey/` | Synthetic patients and orders, their synthetic charts and the cases built to make B fail (`charts.json`), journey MCP server, decision log |
| `propel/agent/` | The ADK agents: `authorization_agent` (with Kanini Context, lane B) and `no_context_agent` (the same agent reading the documents itself, lane A) |
| `propel/baseline/` | The A / B / C comparison (`compare.py`), E1 (`chunking.py`), E2 (`negatives.py`), all of them in one command (`run_all.py`) |
| `propel/dashboard/` | The browser dashboard: FastAPI server, page, vendored d3 and fonts |
| `tests/` | Scope tests 1 to 23, pack tests, live-model tests, scripted model |
| `docs/` | Scope findings, prototype notes, coverage map, README figures |

</details>

<details>
<summary><b>Two test answers that deliberately differ from the scope's examples</b></summary>

LCD L39237 accepts "Hb < 10 g/dL or HCT < 30%", so either result can settle the order. In test 5, with no hemoglobin, the answer asks for hemoglobin or hematocrit. In test 17, with Hb exactly 10.0, the answer is "other gate" if the hematocrit is 30% or more and "not yet known" if there is no hematocrit.

</details>

<br>

<div align="center">
<sub>Synthetic data only. No patient information is stored or sent to Kanini Context.</sub>
</div>
