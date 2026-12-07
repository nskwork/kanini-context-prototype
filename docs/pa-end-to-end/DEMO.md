# Demo run-through: Kanini Context for prior authorization

Status as of 7 December 2026. Prepared by NANDHU S K.

A 20-minute run-through of the research and the prototype, in six parts. It opens with `PA_OVERVIEW.md` for the picture of PA today, then moves to the dashboard for the live part. Every figure below comes from a source document or a recorded test run, named beside it.

## Before the demo

| When | Do | Why |
| :-- | :-- | :-- |
| The day before | `git pull` on `pa-end-to-end`, then `python -m kanini_context.release.build` | The release has the newest rules and source checks |
| The day before | `python -m kanini_context.sources.check_sources`, then build again | Freshness is current, so answers are not held for an old check |
| The day before (optional) | Terminal 1: `python -m kanini_context.server.mcp_server --http 8765`. Terminal 2: `python -m propel.baseline.compare --runs 5` | Fills the A and B columns of the "Which documents" tab. Uses the model key; about 1 to 2 hours on Azure |
| 15 minutes before | Terminal 1: the tool server as above. Terminal 2: `python -m propel.dashboard.server` | The dashboard at http://127.0.0.1:8090 |
| 15 minutes before | On "Check an order", run the Tennessee case once | Opens the tool connections, so the first live run is not slow |
| If the model key fails | `python -m propel.dashboard.server --scripted` | A scripted stand-in model; the page says so. C is unchanged |

Screen: 1366 by 768 or larger. Open `PA_OVERVIEW.md` in a second tab.

## Run-through

### 1. The problem (3 minutes): `PA_OVERVIEW.md`, sections 1, 3, 4 and 5

Show the summary diagram, then the three routes and the six paths.

- Prior authorization runs the same five steps everywhere: check, gather, submit, response, follow-up.
- Who pays decides the channel and the clock (three routes). Where the care happens decides who does each step (six paths).
- Scale: physicians complete an average of 40 PAs a week, about 13 hours of physician and staff time [DM 58]. In Medicare Advantage in 2024, 7.7% of nearly 53 million requests were denied in full or in part, and 80.7% of appealed denials were partly or fully overturned [DM 67].

### 2. Where payers differ (3 minutes): `PA_OVERVIEW.md`, section 8

Show the IV iron diagram, then the ESA contractor diagram.

- The same order needs a different set of records for each payer. For IV iron (Injectafer), Original Medicare needs no PA, UnitedHealthcare Medicare Advantage wants two preferred irons tried first, and CareSource Ohio Medicaid wants labs from the last 30 days [PD 17][PD 18][PD 51].
- Even one payer differs by contractor. For the same anemia drug under Original Medicare, the Tennessee contractor asks for blood pressure and names iron levels for continuing treatment; the Ohio and Kentucky contractor asks for "adequate iron stores" with no number [PD 21][PD 49][PD 50].
- So the hard step is Gather, and that is where Kanini Context works.

### 3. One order, three ways (6 minutes): dashboard, "Check an order"

For each case: pick the case, press **Run all three**, and open **Records to keep or send** on the answer card.

| Case | What to show | Expected |
| :-- | :-- | :-- |
| Tennessee | C answers first, from the approved rules, with the source and page. The records list is the Tennessee contractor's, including blood pressure | No prior authorization needed |
| Ohio | Same patient values, Ohio's rules: a different kidney limit and a shorter records list, with no blood pressure | No prior authorization needed |
| UHC | Injectafer under UnitedHealthcare Medicare Advantage: PA required, and the records are the step therapy options, any one of which is enough | Prior authorization required |
| UHC, epoetin | The plan's list does not settle this order, so the answer goes to staff | Send to staff |
| No hemoglobin | A lab result is missing, so the answer asks for it | Missing patient information |

Points to make:
- C uses no AI: approved rules applied by plain code, the same answer every time, in about 0.03 seconds.
- B is the same AI agent with Kanini Context. It states C's answer and lists the records from the same rules.
- A is the same agent without Kanini Context, reading the documents itself. In the 17 November run it got the Ohio case wrong in 5 of 5 runs, reading the Tennessee policy, and said "PA required" for the UHC epoetin case in 5 of 5 runs, reading the plan's silence as a rule (`compare-20261117-1503`; README, "Why A gets orders wrong"). Live, A may land either way: the point is that it varies.
- **Why is this right?** opens the trace: each step, the stored rows behind it, and the query.

### 4. Keeping it current (4 minutes): dashboard, "Policy sources"

- Every source shows its edition, last check and freshness. A nightly check compares each saved copy with the live source.
- Example from 7 December 2026: the check found a new edition of the UnitedHealthcare Part B step therapy policy (IAP.001.32, effective 1 January 2027).
- The update step carried over the rules that did not change, had the model draft the changed one (27 model calls), and checked the draft against the new PDF. The checks caught three problems before anyone approved it: a quote no longer on its page, a missing 365-day lookback, and the wrong page cited.
- A person corrects and approves the draft. The new edition is taken in on 1 January 2027: until then the current edition stays in force, and the change flag sends answers dated from 1 January to staff.

### 5. The results (3 minutes): dashboard, "Test results"

- Over six orders and five runs each (17 November, GPT-5 mini on Azure): A matched the answer key in 17 of 30 runs and changed its answer between runs on 3 of 6 orders. B used the rules' answer in 30 of 30. C needs no model calls (README, "Results").
- **Which documents** tab: the records each answer names, scored against a list written from the documents with page numbers. C names every item: 11 of 11 for Tennessee, 7 of 7 for Ohio, 1 of 1 for UHC Injectafer (`documents-20261207-1427`). The A and B columns fill after the next model run.

### 6. Limits and next steps (1 minute)

- Scope today: two plans, a few regions and two drugs. Every new payer or state is curation work, with a person approving each rule.
- Next: Medicaid rules for the same drugs in more states, measured the same way, and the open questions in `PA_OVERVIEW.md` section 11 for a revenue-cycle expert.

## If something goes wrong

| What | Do |
| :-- | :-- |
| A or B says "not run" or "not reachable" | Check terminal 1 is running the tool server; C still answers on its own |
| The model is slow or the key fails | Show C and the recorded results on "Test results"; restart with `--scripted` if needed |
| An answer says "Hold for staff review" because a source is old | Run `check_sources` and rebuild; this is the freshness guard working as designed |

Sources: [DM n] is source n in `PA_DECISION_MAP.md`; [PD n] is source n in `PAYER_DOCUMENTATION.md`. Test runs are in `propel/baseline/results/`.

Prepared by NANDHU S K
