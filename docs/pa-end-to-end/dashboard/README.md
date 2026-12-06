# Prior authorization today

An interactive dashboard of how prior authorization (PA) is done today. It shows the current state only and is built from the research documents `PA_DECISION_MAP.md` and `PAYER_DOCUMENTATION.md`.

Prepared by NANDHU S K, KANINI Software Solutions.

## Pages

1. **Decision map.** One screen in three numbered parts: (1) the four questions, joined by arrows to (2) the six paths, each with a small diagram of who does each of the five steps (one row per role, one column per step); and (3) what the payer changes on every path: how the request is sent and how fast the payer must answer. Pick a care setting or answer the questions, and the case's path lights up. Click a path to walk it.
2. **Walk a path.** One path at a time, as role lanes (who does it) across the five steps: Check, Gather, Submit, Response and Follow-up. Choose a preset case, or answer the path's questions, the payer type and the payer's decision; the route lights up. A numbered line under the title gives the route in plain words, and the same numbers sit on the steps. Click any step for the research text for that step, who does it today, and the sources. On the Gather step, the drawer shows the same case across payers.
3. **Reference.** Today in numbers, types of PA, electronic PA today and from 2027, the worked payer examples, who does the work, and the setting lookup table.
4. **Sources and open questions.** All 91 research sources and the 48 payer documentation sources (shown as P1, P2 and so on), the 12 open questions for the subject-matter expert, and the points that are not verified.

Steps marked **Open** have a question for the expert about who does them. Steps marked **Unverified** rest on a point the research could not confirm in a public source. Text marked **KANINI analysis** is reasoning, not a sourced fact.

## Run it

Open `index.html` in a browser. No server and no internet connection are needed. To serve it instead:

```
python -m http.server 8080
```

## How the content stays true to the research

The dashboard writes no facts of its own. Every card, table and drawer shows text taken from the research documents. The one exception is the payer column on the decision map, which shortens two cells of the research document's payer table (the payer list for ePA payers and the Original Medicare channel); both short forms are in `app.js` and match the wording on the deck's payer slide.

| File | What it holds |
| :-- | :-- |
| `data/research.js` | Generated from the two documents by `tools/build_data.py`: path cards and their flowcharts, tables, sources, open questions |
| `data/model.js` | Layout only: which lane and column each step sits in, which answers light which arrows, the preset cases |
| `data/numbers.js` | Figures for the numbers tab, each with the exact wording it comes from |
| `logic.js` | Route logic, shared by the dashboard and the check script |
| `tools/check.mjs` | Fails if a source number is missing, a document step or arrow is dropped, a route stops on a question, a case is invalid, or a figure's wording is not in the document |
| `index.html`, `app.css`, `app.js` | The page, the graphite style and the rendering |
| `vendor/fonts` | IBM Plex Sans and Mono, with licenses |

After the research documents change, rebuild and check:

```
python tools/build_data.py path/to/PA_DECISION_MAP.md path/to/PAYER_DOCUMENTATION.md
node tools/check.mjs
```
