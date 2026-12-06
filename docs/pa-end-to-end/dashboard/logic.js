/* Route logic shared by the dashboard and tools/check.mjs, so what is tested is what is shown. */
(function (root) {
  "use strict";
  const R = () => root.PA_RESEARCH, M = () => root.PA_MODEL;

  /* The switch values that apply: a switch whose own condition is not met has no value. */
  function activeSwitches(pathNo, sw) {
    const p = M().paths[pathNo], out = {};
    for (const s of p.switches || []) {
      if (s.when && !matches(s.when, out)) continue;
      out[s.id] = sw[s.id] !== undefined ? sw[s.id] : s.options[0][0];
    }
    return out;
  }
  function matches(cond, sw) {
    for (const [k, v] of Object.entries(cond || {})) if (k !== "outcome" && sw[k] !== v) return false;
    return true;
  }
  function choiceOk(edgeVal, chosen) {
    if (chosen === "ok") return edgeVal === "ok";
    if (chosen === "more") return edgeVal === "more" || edgeVal === "ok";
    return edgeVal === chosen;
  }
  function outcomeOk(cond, outcome, pathHasOutcomes) {
    if (!cond || !cond.outcome || !pathHasOutcomes) return true;
    if (outcome === "ok") return cond.outcome === "ok";
    if (outcome === "more") return cond.outcome === "more" || cond.outcome === "ok";
    return cond.outcome === outcome;
  }

  /* Lanes and steps with labels and lanes filled in from the document's flowchart. */
  function layout(pathNo) {
    const card = R().paths.find(x => x.n === pathNo), p = M().paths[pathNo];
    const lanes = card.flow.lanes.map(l => ({ id: l.id, label: l.label }));
    const laneOf = {}, labelOf = {};
    for (const l of card.flow.lanes) for (const n of l.nodes) { laneOf[n.id] = l.id; labelOf[n.id] = n.label; }
    const steps = p.steps.map(s => ({ ...s, lane: s.extra ? s.lane : laneOf[s.id], label: s.label || labelOf[s.id] }));
    return { card, lanes, steps, cols: p.cols, edges: p.edges };
  }

  /* What shows and what lights for one choice of switches and outcome. */
  function route(pathNo, swIn, outcome) {
    const p = M().paths[pathNo], L = layout(pathNo);
    const sw = activeSwitches(pathNo, swIn || {});
    const visible = L.steps.filter(s => matches(s.when, sw));
    const vis = new Set(visible.map(s => s.id));
    /* a "decision" switch works like the payer's decision: its other branches stay drawn, unlit */
    const dec = new Set((p.switches || []).filter(s => s.decision).map(s => s.id));
    const nonDec = c => Object.fromEntries(Object.entries(c || {}).filter(([k]) => !dec.has(k)));
    const decOk = c => [...dec].every(k => !c || c[k] === undefined || choiceOk(c[k], sw[k]));
    const edges = L.edges.filter(([a, b, , c]) => vis.has(a) && vis.has(b) && matches(nonDec(c), sw));
    const lit = edges.filter(([, , , c]) => outcomeOk(c, outcome, p.outcomes) && decOk(c));
    const incoming = new Set(lit.map(e => e[1]));
    const starts = visible.filter(s => s.col === 0 && !incoming.has(s.id)).map(s => s.id);
    const on = new Set(starts), q = [...starts];
    while (q.length) { const id = q.shift(); for (const [a, b] of lit) if (a === id && !on.has(b)) { on.add(b); q.push(b); } }
    const litOn = lit.filter(([a]) => on.has(a));
    const ends = [...on].filter(id => !litOn.some(([a, b]) => a === id && b !== id && !isBack(L, a, b)));
    return { sw, layout: L, visible, edges, lit: litOn, on, starts, ends };
  }
  /* An arrow that goes back to an earlier column (more information, next review). */
  function isBack(L, a, b) {
    const sa = L.steps.find(s => s.id === a), sb = L.steps.find(s => s.id === b);
    return sb.col < sa.col || (sb.col === sa.col && a === b);
  }

  /* Every combination of switch values that can happen on a path. */
  function combos(pathNo) {
    const p = M().paths[pathNo];
    let list = [{}];
    for (const s of p.switches || []) {
      const next = [];
      for (const c of list) {
        if (s.when && !matches(s.when, c)) { next.push(c); continue; }
        for (const [v] of s.options) next.push({ ...c, [s.id]: v });
      }
      list = next;
    }
    return list;
  }

  root.PA_LOGIC = { activeSwitches, matches, layout, route, combos, isBack };
})(typeof window !== "undefined" ? window : globalThis);
