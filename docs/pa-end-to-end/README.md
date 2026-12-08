# Prior authorization, end to end

Research on prior authorization (PA) for KANINI Software Solutions. Prepared by NANDHU S K.

The work has two phases. Phase 1 describes PA by payer route and proposes how to automate it. Phase 2 describes how PA is done today, by care setting and role, and how payers ask for evidence. Phase 2 is current state only; its design ideas are kept apart in `PA_PROPOSAL_NOTES.md`.

## Start here

| File | What it is | Status |
| :-- | :-- | :-- |
| `PA_OVERVIEW.md` | Overview of the research, readable on its own: the three routes, the five steps (including whether PA is needed, channels, deadlines and appeals), the six paths (what each is and when it applies), how a case is placed, emergency care, where payers' evidence differs, upcoming dates and test environments, open questions and a glossary. 18 diagrams; every figure cites its original source. Also in `docs/pa-context/` | As of 8 December 2026 |
| `DEMO.md` | A 20-minute run-through: the overview, then the dashboard (one order three ways, records per payer, keeping sources current, test results), with setup and fallbacks | As of 7 December 2026 |

## Phase 2: how PA is done today

| File | What it is | Status |
| :-- | :-- | :-- |
| `PA_DECISION_MAP.md` | The research. The four questions that change the steps, the six paths, who does each of the five steps on each path, the payer routes, open questions for the expert. 91 numbered sources | As of 4 December 2026, updated 6 December 2026 |
| `PAYER_DOCUMENTATION.md` | How payers ask for evidence: four worked examples of the same case across payers, and where the evidence sits in the chart. 48 sources, shown as P1 to P48 in the dashboard | As of 4 December 2026 |
| `PA_PATH_MAP.pptx` | The 15-slide deck built from the two documents by `build_path_map.js`. Slide previews in `path_map_preview/` | Built 6 December 2026 |
| `dashboard/` | The interactive dashboard built from the two documents. Open `dashboard/index.html`; see `dashboard/README.md` | Built 6 December 2026 |
| `PA_PROPOSAL_NOTES.md` | Design ideas raised during phase 2, kept out of the current-state material | Notes, not a deliverable |

The deck and the dashboard write no facts of their own: their text comes from the two documents, and `dashboard/tools/check.mjs` fails if a source, step or figure does not match.

## Phase 1: PA by payer route, and a proposed design

| File | What it is | Status |
| :-- | :-- | :-- |
| `PA_END_TO_END.md` | The phase 1 research and design: three payer routes, the five steps, the agent design, the provider-or-payer choice. `PA_END_TO_END.html` is the same text as a web page | As of 30 November 2026; Original Medicare channel wording corrected 6 December 2026 |
| `PA_SUMMARY.md` | Short version of `PA_END_TO_END.md`, in deck order | As of 30 November 2026, updated 6 December 2026 |
| `PA_END_TO_END.pptx` | The phase 1 deck, built by `build_deck.js`. Previews in `deck_preview/` | As of 1 December 2026 |
| `link_notes.md` | Notes on the links shared in the first call | As of 30 November 2026 |
| `../pa-report/PA_REPORT.pdf` | The phase 1 report as a designed PDF (also `.md` and `.html`), built by `../pa-report/build_report.js` | As of 2 December 2026, updated 6 December 2026 |

## How the two phases fit together

- **Payer routes.** Phase 1 groups payers by how a request travels: ePA payers, private payers, and Medicare and Medicaid. Phase 2 keeps the first two and narrows the third to Original Medicare, because state Medicaid and CHIP fee-for-service programs already follow the federal ePA rule's decision clocks from 2026. Phase 1 keeps them in its third route for their own channels until their PA API is due in 2027. Section 5 of `PA_DECISION_MAP.md` explains the change.
- **The five steps.** Both phases use the same five steps: Check, Gather, Submit, Response and Follow-up.
- **Source numbers.** Each document has its own numbered source list. A number in brackets refers to the list in the same document. The report renumbers its sources in order of first use.
