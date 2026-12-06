// Checks the dashboard data against the research before every build.
// Fails (exit 1) on: a source number not in the document, a step that is not in the
// document's flowchart, a document arrow the dashboard drops, a route that ends on a
// question, a preset case that is invalid, or a figure whose wording is not in the document.
// Usage: node tools/check.mjs
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import vm from "node:vm";
import path from "node:path";

const root = path.dirname(path.dirname(fileURLToPath(import.meta.url)));
const ctx = { window: {} };
ctx.globalThis = ctx.window;
vm.createContext(ctx);
for (const f of ["data/research.js", "data/model.js", "data/numbers.js", "logic.js"])
  vm.runInContext(readFileSync(path.join(root, f), "utf8"), ctx, { filename: f });
const { PA_RESEARCH: R, PA_MODEL: M, PA_NUMBERS: NUMS, PA_LOGIC: G } = ctx.window;

const errors = [], notes = [];
const err = m => errors.push(m), note = m => notes.push(m);
const allText = JSON.stringify(R);

// 1. Source numbers used in the research text all exist
const cited = new Set([...allText.matchAll(/\[(\d+)\]/g)].map(m => +m[1]));
const pdCited = new Set();
for (const ex of R.payerdoc.examples) for (const m of JSON.stringify(ex).matchAll(/\[(\d+)\]/g)) pdCited.add(+m[1]);
for (const n of cited) if (!R.sources[n] && !R.payerdoc.sources[n]) err(`source [${n}] is cited but not in either source list`);
for (const n of pdCited) if (!R.payerdoc.sources[n]) err(`payer documentation source [${n}] is missing`);

// 2. Paths: every flowchart node and arrow of the document is in the dashboard
for (const card of R.paths) {
  const p = M.paths[card.n];
  if (!p) { err(`path ${card.n} has no layout`); continue; }
  const docIds = new Set(card.flow.lanes.flatMap(l => l.nodes.map(n => n.id)));
  const laneIds = new Set(card.flow.lanes.map(l => l.id));
  const ids = new Set(p.steps.map(s => s.id));
  const rows = new Set(card.rows.map(r => r[0]));
  for (const id of docIds) if (!ids.has(id)) err(`path ${card.n}: document step ${id} is missing`);
  for (const s of p.steps) {
    if (!s.extra && !docIds.has(s.id)) err(`path ${card.n}: step ${s.id} is not in the document flowchart (mark it extra)`);
    if (s.extra && !laneIds.has(s.lane)) err(`path ${card.n}: extra step ${s.id} has unknown lane ${s.lane}`);
    if (s.col < 0 || s.col >= p.cols.length) err(`path ${card.n}: step ${s.id} column out of range`);
    if (s.row && !rows.has(s.row)) err(`path ${card.n}: step ${s.id} points to missing row ${s.row}`);
    if (s.extra && !s.row && !s.note && !s.common && !s.show) err(`path ${card.n}: extra step ${s.id} has no text from the document`);
    if (s.note) {
      const src = R.paths.find(x => x.n === (s.notePath || card.n));
      if (!src.notes.some(l => l.replace(/\*\*/g, "").startsWith(s.note))) err(`path ${card.n}: step ${s.id} note "${s.note}" not found`);
    }
    if (s.common && !R.commonFlow.includes(s.common.split(" --> ")[0])) err(`path ${card.n}: step ${s.id} common "${s.common}" not in section 1.3`);
    if (s.extra) note(`path ${card.n}: ${s.id} "${s.label}" added from ${s.row ? "table row " + s.row : s.note ? "note: " + s.note : s.common ? "section 1.3" : "When PA happens"}`);
  }
  // each document arrow is kept, directly or through added steps only
  const extra = new Set(p.steps.filter(s => s.extra).map(s => s.id));
  for (const [a, b] of card.flow.edges) {
    const seen = new Set([a]), q = [a];
    let ok = false;
    while (q.length && !ok) {
      const x = q.shift();
      for (const [f, t] of p.edges) if (f === x) {
        if (t === b) { ok = true; break; }
        if (extra.has(t) && !seen.has(t)) { seen.add(t); q.push(t); }
      }
    }
    if (!ok) err(`path ${card.n}: document arrow ${a} -> ${b} is not shown`);
  }
  for (const [a, b] of p.edges) if (!ids.has(a) || !ids.has(b)) err(`path ${card.n}: arrow ${a} -> ${b} uses an unknown step`);

  // 3. Every combination of answers and outcomes gives a route that ends on an end step
  const outs = p.outcomes ? M.outcomes.map(o => o.id) : [null];
  for (const sw of G.combos(card.n)) for (const out of outs) {
    const r = G.route(card.n, sw, out);
    const tag = `path ${card.n} ${JSON.stringify(sw)} ${out || ""}`;
    if (!r.starts.length) err(`${tag}: no start`);
    for (const id of r.ends) {
      const s = r.layout.steps.find(x => x.id === id);
      const last = s.col >= p.cols.length - 1 || s.end || s.link;
      if (!last) err(`${tag}: route stops at ${id} "${s.label}" in column ${p.cols[s.col]}`);
    }
    const lonely = r.visible.filter(s => !r.on.has(s.id) && !r.edges.some(([a, b]) => a === s.id || b === s.id));
    for (const s of lonely) err(`${tag}: step ${s.id} is shown but not connected`);
  }
}

// 3b. Every step can be reached by some answer, and each decision changes the route
for (const card of R.paths) {
  const p = M.paths[card.n], outs = p.outcomes ? M.outcomes.map(o => o.id) : [null];
  const reached = new Set();
  for (const sw of G.combos(card.n)) {
    const routes = outs.map(out => { const r = G.route(card.n, sw, out); r.on.forEach(id => reached.add(id)); return r; });
    const showOut = p.outcomes && (!p.outcomeWhen || G.matches(p.outcomeWhen, G.activeSwitches(card.n, sw)));
    if (showOut) {
      const keys = routes.map(r => r.lit.map(e => e.join(">")).sort().join("|"));
      if (new Set(keys).size !== keys.length) err(`path ${card.n} ${JSON.stringify(sw)}: two outcomes light the same route`);
    }
  }
  for (const s of p.steps) if (!reached.has(s.id)) err(`path ${card.n}: step ${s.id} is never on any route`);
  for (const sw of p.switches || []) {
    /* each option of a switch must change what is shown or lit somewhere */
    const sig = c => { const r = G.route(card.n, c, p.outcomes ? "ok" : null); return r.lit.map(e => e.join(">")).sort().join("|") + "#" + r.visible.map(v => v.id).join(","); };
    const byOpt = {};
    for (const c of G.combos(card.n)) if (c[sw.id] !== undefined) (byOpt[c[sw.id]] = byOpt[c[sw.id]] || new Set()).add(sig(c));
    const sets = Object.values(byOpt).map(x => [...x].sort().join("~"));
    if (new Set(sets).size < 2) err(`path ${card.n}: switch ${sw.id} never changes the route`);
  }
  for (const [route, byStep] of Object.entries(p.lensText || {})) for (const [id, t] of Object.entries(byStep)) {
    if (!JSON.stringify(card.rows).includes(t)) err(`path ${card.n}: lens text for ${route}/${id} not found in the path card`);
  }
}
for (const f of M.facilities) for (const d of f.doc || []) {
  const pool = R.paths.flatMap(p => p.notes).concat(R.who.flatMap(w => w.items)).concat(R.why.split("\n")).concat(R.tests);
  if (!pool.some(l => l.includes(d))) err(`care setting ${f.label}: note "${d}" not found in the document`);
}

// 4. Preset cases
for (const c of M.cases) {
  const p = M.paths[c.path];
  if (!p) { err(`case ${c.name}: no path ${c.path}`); continue; }
  for (const [k, v] of Object.entries(c.sw)) {
    const s = (p.switches || []).find(x => x.id === k);
    if (!s || !s.options.some(o => o[0] === v)) err(`case ${c.name}: bad answer ${k}=${v}`);
  }
  if (p.payerLens && !M.payers.some(x => x.id === c.route)) err(`case ${c.name}: needs a payer route`);
  if (p.outcomes && !M.outcomes.some(x => x.id === c.outcome)) err(`case ${c.name}: needs an outcome`);
}
for (const pr of M.payers) if (!R.routes.some(r => r[0] === pr.row)) err(`payer lens row "${pr.row}" not in section 5`);

// 5. Figures: the wording and source must be in the document
for (const g of NUMS) for (const t of g.tiles) {
  for (const q of t.check) if (!allText.includes(q)) err(`figure ${t.v} ${t.u}: "${q}" not found in the document`);
  for (const n of t.src) if (!R.sources[n]) err(`figure ${t.v}: source [${n}] missing`);
}

// 6. Every setting in the lookup table belongs to one care-setting button
const grouped = M.facilities.flatMap(f => f.settings);
for (const r of R.lookup.slice(1)) if (!grouped.includes(r[0])) err(`lookup setting "${r[0]}" has no care-setting button`);
for (const s of grouped) if (!R.lookup.some(r => r[0] === s)) err(`care-setting button lists unknown setting "${s}"`);
// 6b. The map lights paths from the lookup text the same way app.js does; a row that is not a PA path lights none
const appSrc = readFileSync(path.join(root, "app.js"), "utf8");
const pathsIn = eval(appSrc.match(/const pathsIn = (t => [^\n]+);/)[1]);
for (const r of R.lookup.slice(1)) {
  const got = pathsIn(r[2]);
  if (/^Not a hospital PA path/.test(r[2]) && got.length) err(`lookup "${r[1]}" says it is not a PA path but lights paths ${got}`);
  if (!/^Not a hospital PA path/.test(r[2]) && !got.length) note(`lookup "${r[1]}" lights no path`);
}

// 7. Gates point at real paths
for (const g of M.gates) for (const [, to] of g.answers) if (typeof to === "number" ? !M.paths[to] : !M.gates.some(x => x.id === to)) err(`gate ${g.id}: bad target ${to}`);

for (const n of notes) console.log("note  " + n);
if (errors.length) { for (const e of errors) console.log("ERROR " + e); console.log(`\n${errors.length} error(s)`); process.exit(1); }
console.log(`\nAll checks passed: ${R.paths.length} paths, ${M.cases.length} cases, ${Object.keys(R.sources).length} sources.`);
