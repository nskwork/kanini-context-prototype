/* Prior authorization today: dashboard logic.
   Text comes from data/research.js (built from the research documents); layout from data/model.js. */
(() => {
"use strict";
const R = window.PA_RESEARCH, M = window.PA_MODEL, NUMS = window.PA_NUMBERS, G = window.PA_LOGIC;
const $ = s => document.querySelector(s);
const reduced = () => matchMedia("(prefers-reduced-motion: reduce)").matches;
const esc = t => String(t == null ? "" : t).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const safeUrl = u => /^https?:\/\//i.test(u || "") ? u : "";
const card = n => R.paths.find(p => p.n === n);
const pathName = n => card(n).title;

/* ---------- text: bold, source numbers, open questions, internal references ---------- */
function rich(t, opt = {}) {
  const keep = [];
  let h = esc(t)
    .replace(/\[([^\]]+)\]\(#[^)]+\)/g, "$1")
    .replace(/\*\*(.+?)\*\*/g, "<b>$1</b>")
    .replace(/\(?PAYER_DOCUMENTATION\.md(?:,? (sections? [\d.]+(?: and [\d.]+)?))?\)?/g, (m, sec) => {
      keep.push(m.startsWith("(") && m.endsWith(")") ? `(payer documentation${sec ? ", " + sec : ""})` : `the payer documentation${sec ? ", " + sec : ""}`);
      return "\u0001" + (keep.length - 1) + "\u0002";
    })
    .replace(/PA_PROPOSAL_NOTES\.md/g, "the proposal notes")
    .replace(/PA_DECISION_MAP\.md\s*/g, "")
    .replace(/\(section 2\.(\d)\)/g, (m, n) => `(path ${n})`)
    .replace(/[Ss]ection 2\.(\d)/g, (m, n) => `path ${n}`)
    .replace(/\b([Ss]ections?) (\d+(?:\.\d+)?(?: and \d+(?:\.\d+)?)?)/g, "$1 $2 of the research document")
    .replace(/SME questions? (\d+)(?: and (\d+))?/g, (m, a, c) => `<button class="oq" data-q="${a}">open question ${a}</button>${c ? ` and <button class="oq" data-q="${c}">${c}</button>` : ""}`)
    .replace(/\(KANINI analysis(?:;\s*([^)]*))?\)/g, (m, rest) => KA + (rest ? ` (${rest})` : ""))
    .replace(/KANINI analysis(?![^<]*<\/span>)/g, KA)
    .replace(/\u0001(\d+)\u0002/g, (m, k) => keep[+k]);
  return h.replace(/\[(\d+)\]/g, (m, n) => cite(n, opt.pd));
}
const KA = '<span class="tag ka" title="Reasoning in the research, not a sourced fact">KANINI analysis</span>';
function cite(n, pd) {
  const s = pd ? R.payerdoc.sources[n] : R.sources[n];
  if (!s) return `[${n}]`;
  return `<button class="cite" data-src="${pd ? "p" : ""}${n}" title="${esc(s.title)}">[${pd ? "P" : ""}${n}]</button>`;
}
function srcList(text, pd) {
  const ns = [...new Set([...String(text).matchAll(/\[(\d+)\]/g)].map(m => m[1]))];
  if (!ns.length) return "";
  return `<div><span class="lbl">Sources</span><ul class="srcs">${ns.map(n => {
    const s = (pd ? R.payerdoc.sources : R.sources)[n]; if (!s) return "";
    const u = safeUrl(s.url);
    return `<li><span class="n">[${pd ? "P" : ""}${n}]</span>${u ? `<a href="${esc(u)}" target="_blank" rel="noopener">${esc(s.title)}</a>` : esc(s.title)}${s.notVerified ? '<span class="nv">not verified</span>' : ""}</li>`;
  }).join("")}</ul></div>`;
}
const isOpen = t => /question for the expert|SME question/.test(t);
const isNV = t => /not verified/i.test(t);

/* ---------- pages and history ---------- */
const PAGES = ["map", "walk", "ref", "src"];
let page = "map";
function show(p, push, arg) {
  if (!PAGES.includes(p)) p = "map";
  page = p;
  for (const id of PAGES) $("#page-" + id).hidden = id !== p;
  document.querySelectorAll(".pages button").forEach(b => b.dataset.page === p ? b.setAttribute("aria-current", "page") : b.removeAttribute("aria-current"));
  if (p === "walk") { if (arg && M.paths[+arg]) setPath(+arg, false); renderWalk(); }
  if (p === "ref") renderRef(arg && REFTABS.some(t => t[0] === arg) ? arg : refTab);
  if (p === "src") renderSrc(arg);
  const hash = "#" + p + (arg ? "-" + arg : "");
  if (push && location.hash !== hash) history.pushState(null, "", hash);
}
document.querySelector(".pages").addEventListener("click", e => {
  const b = e.target.closest("button[data-page]"); if (!b) return;
  show(b.dataset.page, true, b.dataset.page === "walk" ? String(cur.path) : null);
});
addEventListener("hashchange", () => { const h = location.hash.slice(1); const i = h.indexOf("-"); show(i < 0 ? h : h.slice(0, i), false, i < 0 ? null : h.slice(i + 1)); });
document.addEventListener("click", e => {
  const c = e.target.closest(".cite[data-src]");
  if (c) { e.preventDefault(); closeDrawer(true); show("src", true, c.dataset.src); return; }
  const q = e.target.closest(".oq[data-q]");
  if (q) { e.preventDefault(); closeDrawer(true); show("src", true, "q" + q.dataset.q); }
});
$("#ver").textContent = "Research as of " + R.status;

/* ---------- drawer ---------- */
const drawer = $("#drawer"), scrim = $("#scrim"); let lastFocus = null;
function openDrawer(kind, html) {
  lastFocus = document.activeElement;
  $("#dkind").textContent = kind; $("#dbody").innerHTML = html; $("#dbody").scrollTop = 0;
  drawer.hidden = false; scrim.hidden = false; $("#dclose").focus();
}
function closeDrawer(silent) {
  if (drawer.hidden) return;
  drawer.hidden = true; scrim.hidden = true;
  document.querySelectorAll(".step.sel").forEach(s => s.classList.remove("sel"));
  if (!silent && lastFocus && document.contains(lastFocus)) lastFocus.focus();
}
$("#dclose").onclick = () => closeDrawer();
scrim.onclick = () => closeDrawer();
document.addEventListener("keydown", e => {
  if (drawer.hidden) return;
  if (e.key === "Escape") { closeDrawer(); return; }
  if (e.key === "Tab") {           /* keep focus inside the drawer */
    const f = [...drawer.querySelectorAll("button,a[href],select,input,[tabindex]")].filter(x => !x.disabled && x.offsetParent);
    if (!f.length) return;
    if (e.shiftKey && document.activeElement === f[0]) { e.preventDefault(); f[f.length - 1].focus(); }
    else if (!e.shiftKey && document.activeElement === f[f.length - 1]) { e.preventDefault(); f[0].focus(); }
  }
});

/* ======================= 1. Decision map ======================= */
const lookRows = R.lookup.slice(1);
const settings = M.facilities.map(f => f.label);
const pathsIn = t => [...new Set((String(t).replace(/\([^)]*\)/g, "").match(/\b[1-6]\b/g) || []).map(Number))];
let selSetting = null, gateAns = {};
function renderMap() {
  $("#settings").innerHTML = [`<button class="pill" data-set="" aria-pressed="${selSetting === null}">All settings</button>`]
    .concat(settings.map(s => `<button class="pill" data-set="${esc(s)}" aria-pressed="${selSetting === s}">${esc(s)}</button>`)).join("");

  let lit = new Set();
  if (selSetting) {
    const fac = M.facilities.find(f => f.label === selSetting), rows = lookRows.filter(r => fac.settings.includes(r[0]));
    rows.forEach(r => pathsIn(r[2]).forEach(n => lit.add(n)));
    $("#left-title").textContent = selSetting;
    $("#left").innerHTML = `<p class="small mute">Services in this setting and the path each one follows (lookup table, section 4).</p>` +
      rows.map(r => `<div class="lookrow"><span>${fac.settings.length > 1 ? `<b>${esc(r[0])}.</b> ` : ""}${rich(r[1])}</span><span class="to">${rich(r[2])}</span></div>`).join("") +
      `<button class="btn ghost sm" data-set="">Back to the questions</button>`;
  } else {
    $("#left-title").textContent = "Questions that pick the path";
    let html = "", stop = false, next = M.gates[0].id;
    for (const g of M.gates) {
      const shown = g.id === next && !stop;
      if (g.id === "drug" && gateAns.where !== "A drug") continue;
      const a = gateAns[g.id];
      html += `<div class="gate${shown || a ? "" : " dim"}"><span class="q">${esc(g.q)}</span>${g.answers.map(([label, to]) =>
        `<button class="ans" data-gate="${g.id}" data-a="${esc(label)}" aria-pressed="${a === label}"><span>${esc(label)}</span><span class="to">${typeof to === "number" ? "Path " + to : "next"}</span></button>`).join("")}</div>`;
      if (a) {
        const to = g.answers.find(x => x[0] === a)[1];
        if (typeof to === "number") { lit.add(to); stop = true; } else next = to;
      } else stop = true;
    }
    html += `<p class="small mute">From the decision flow in section 1.2 of the research. ${Object.keys(gateAns).length ? '<button class="oq" style="color:var(--link)" data-reset>Clear answers</button>' : ""}</p>`;
    $("#left").innerHTML = html.replace(/section 1\.2/, "section 1.2");
  }
  $("#pathcards").innerHTML = R.summary.map((s, i) => {
    const n = i + 1, cls = lit.size ? (lit.has(n) ? " on" : " off") : "";
    return `<button class="pcard${cls}" data-path="${n}" aria-label="Path ${n}: ${esc(pathName(n))}. Walk this path">
      <span class="num">Path ${n}</span><h3>${esc(pathName(n))}</h3>
      <span class="row"><b>When PA happens.</b> ${esc(strip(s.when))}</span>
      <span class="row"><b>Main pain.</b> ${esc(strip(s.pains))}</span>
      <span class="row who"><b>Who does it today.</b> ${esc(strip(s.who).replace(/\s*\((?:SME questions?[^)]*|not verified)\)/g, ""))}</span>
      <span class="go">Walk this path</span></button>`;
  }).join("");
  $("#payercards").innerHTML = R.routes.slice(1).map(r => `<div class="payer"><h3>${esc(r[0])}</h3><dl>
    <dt>Who</dt><dd>${rich(r[1])}</dd><dt>Channel</dt><dd>${rich(r[2])}</dd><dt>From 2027</dt><dd>${rich(r[3])}</dd><dt>Clock</dt><dd>${rich(r[4])}</dd></dl></div>`).join("") +
    `<p class="small mute">${rich("Drugs are outside CMS-0057-F on every route [1].")}</p>`;
}
const strip = t => String(t).replace(/\[\d+\]/g, "").replace(/\s+([.;,])/g, "$1").trim();
$("#page-map").addEventListener("click", e => {
  const s = e.target.closest("[data-set]");
  if (s) { selSetting = s.dataset.set || null; renderMap(); return; }
  const a = e.target.closest(".ans");
  if (a) {
    const ids = M.gates.map(g => g.id), i = ids.indexOf(a.dataset.gate);
    ids.slice(i).forEach(id => delete gateAns[id]);
    gateAns[a.dataset.gate] = a.dataset.a; renderMap(); return;
  }
  if (e.target.closest("[data-reset]")) { gateAns = {}; renderMap(); return; }
  const p = e.target.closest(".pcard");
  if (p) show("walk", true, p.dataset.path);
});

/* ======================= 2. Walk a path ======================= */
const cur = { path: 2, sw: {}, route: "epa", outcome: "ok", caseIdx: "" };
try { const s = JSON.parse(sessionStorage.getItem("pa.walk") || "null"); if (s && M.paths[s.path]) Object.assign(cur, s); } catch (e) {}
const save = () => { try { sessionStorage.setItem("pa.walk", JSON.stringify(cur)); } catch (e) {} };
function setPath(n, clearCase = true) { if (cur.path !== n) { cur.path = n; if (clearCase) cur.caseIdx = ""; } }

$("#pathpick").innerHTML = R.paths.map(p => `<button role="tab" id="pt-${p.n}" data-n="${p.n}" aria-controls="lanepanel"><b>${p.n}</b><span>${esc(shortName(p.n))}</span></button>`).join("");
function shortName(n) { return { 1: "Emergency", 2: "Scheduled outpatient", 3: "Split ownership", 4: "Pharmacy drugs", 5: "Hospital stay", 6: "Post-acute" }[n]; }
$("#casepick").innerHTML = `<option value="">Choose a case</option>` + M.cases.map((c, i) => `<option value="${i}">${esc(c.name)}, ${esc(c.payer)} (path ${c.path})</option>`).join("");

function radios(id, title, options, value, attr) {
  return `<div class="sw"><span class="q" id="${id}-q">${esc(title)}</span><div class="seg${options.length > 2 || options.some(o => o[1].length > 22) ? " col" : ""}" role="radiogroup" aria-labelledby="${id}-q">${options.map(([v, l]) =>
    `<button role="radio" aria-checked="${v === value}" tabindex="${v === value ? 0 : -1}" ${attr}="${esc(v)}">${esc(l)}</button>`).join("")}</div></div>`;
}

function renderWalk() {
  const n = cur.path, p = M.paths[n], c = card(n);
  document.querySelectorAll("#pathpick button").forEach(b => { const on = +b.dataset.n === n; b.setAttribute("aria-selected", on); b.tabIndex = on ? 0 : -1; });
  $("#lanepanel").setAttribute("aria-labelledby", "pt-" + n);
  $("#casepick").value = cur.caseIdx;
  const sw = cur.sw[n] || (cur.sw[n] = {});
  const act = G.activeSwitches(n, sw);
  $("#switches").innerHTML = (p.switches || []).filter(s => !s.when || G.matches(s.when, act))
    .map(s => radios("sw-" + s.id, s.q, s.options, act[s.id], "data-sw-" + s.id)).join("");
  if (p.payerLens) {
    $("#lens").innerHTML = radios("lens", "Who pays?", M.payers.map(x => [x.id, x.label]), cur.route, "data-route") +
      `<p class="lensnote">Changes the channel and the decision clock shown on the Submit and Response steps.</p>`;
  } else {
    $("#lens").innerHTML = `<div class="sw"><span class="q">Who pays?</span><p class="lensnote">${n === 4 ? rich("Drugs are outside CMS-0057-F on every route [1]. The channel is the same for every payer.") : "The payer type is the question above: Medicare Advantage and Medicaid managed care use the 1-hour rule."}</p></div>`;
  }
  $("#outcome").innerHTML = p.outcomes ? radios("out", "The payer's decision", M.outcomes.map(o => [o.id, o.label]), cur.outcome, "data-out") : "";
  $("#painbox").innerHTML = `<h2 class="lbl">Pain points on this path</h2><ol class="painlist">${c.pains.map(x => `<li>${rich(x)}</li>`).join("")}</ol>`;
  const qs = [...new Set([...JSON.stringify(c).matchAll(/SME questions? (\d+)(?: and (\d+))?/g)].flatMap(m => [m[1], m[2]]).filter(Boolean).map(Number))].sort((a, b) => a - b);
  $("#openbox").innerHTML = qs.length ? `<h2 class="lbl">Still open on this path</h2><ul class="openlist">${qs.map(q => `<li><b>Q${q}</b>${esc(R.sme[q - 1])}</li>`).join("")}</ul>` : "";

  $("#lane-kicker").textContent = "Path " + n;
  $("#lane-title").textContent = c.title;
  $("#lane-when").innerHTML = `<b>When PA happens.</b> ${rich(c.when)}`;
  drawLanes();
  save();
}

let lastRoute = null;
function drawLanes() {
  const n = cur.path, p = M.paths[n];
  const r = lastRoute = G.route(n, cur.sw[n] || {}, p.outcomes ? cur.outcome : null);
  const L = r.layout, vis = new Set(r.visible.map(s => s.id));
  const grid = $("#swimgrid");
  grid.style.gridTemplateColumns = `minmax(92px,${L.cols.length > 5 ? 112 : 140}px) repeat(${L.cols.length}, minmax(${L.cols.length > 5 ? 118 : 140}px,1fr))`;
  grid.style.gridTemplateRows = `40px repeat(${L.lanes.length}, minmax(84px,auto))`;
  const routeRow = M.payers.find(x => x.id === cur.route);
  const lensRow = p.payerLens ? R.routes.find(x => x[0] === routeRow.row) : null;
  /* cells are placed explicitly, so "order" can put them in step order on a phone */
  let h = `<div class="colhead first" style="grid-area:1/1">Who does it</div>` + L.cols.map((c, ci) => `<div class="colhead" style="grid-area:1/${ci + 2}">${esc(c)}</div>`).join("");
  L.lanes.forEach((lane, li) => {
    h += `<div class="lanelabel" style="grid-area:${li + 2}/1">${esc(lane.label)}</div>`;
    L.cols.forEach((col, ci) => {
      const here = r.visible.filter(s => s.lane === lane.id && s.col === ci);
      h += `<div class="cell" style="grid-area:${li + 2}/${ci + 2};order:${ci * 10 + li}">${here.map(s => stepHtml(s, r, lane, lensRow, n)).join("")}</div>`;
    });
  });
  grid.innerHTML = h;
  requestAnimationFrame(drawArrows);
}
function rowOf(n, s) { return s.row ? card(n).rows.find(x => x[0] === s.row) : null; }
function stepHtml(s, r, lane, lensRow, n) {
  const row = rowOf(n, s), text = row ? row[1] + " " + row[2] : "";
  const on = r.on.has(s.id), isEnd = r.ends.includes(s.id) && (s.ok || s.end);
  const tags = [];
  if (row && isNV(text)) tags.push('<span class="tag open" title="Part of this step is not verified in a public source">Unverified</span>');
  else if (row && isOpen(row[2])) tags.push('<span class="tag open" title="Who does part of this step is an open question for the expert">Open</span>');
  const colOf = id => r.layout.steps.find(x => x.id === id).col;
  const ins = [...new Set(r.edges.filter(([a, b, l]) => b === s.id && l && colOf(a) < s.col).map(e => e[2]))];
  let extra = "";
  if (lensRow && (s.row === "Submit" || s.row === "Response") && (s.id !== "NT")) {
    extra = s.row === "Submit" ? `<span class="x"><b>Channel:</b> ${esc(strip(lensRow[2]))}</span>` : `<span class="x"><b>Clock:</b> ${esc(strip(lensRow[4]).split(". ")[0].replace(/, from 2026$/, ""))}</span>`;
  }
  const cls = ["step", on ? "on" : (r.on.size ? "dim" : ""), on && s.ok && isEnd ? "okend" : ""].join(" ");
  return `<button class="${cls}" data-step="${s.id}" aria-label="${esc(lane.label + ": " + s.label + (on ? ", on this route" : ""))}">
    <span class="lanetag">${esc(lane.label)} · ${esc(M.paths[n].cols[s.col])}</span>
    ${ins.length ? `<span class="kick">${esc(ins.map(l => l[0].toUpperCase() + l.slice(1)).join(" or "))}</span>` : ""}<span class="t">${esc(s.label)}</span>${extra}${tags.length ? `<span class="tags">${tags.join("")}</span>` : ""}${s.link ? `<span class="x keep">Continues on path ${s.link}</span>` : ""}</button>`;
}

function drawArrows() {
  const svg = $("#arrows"), g = $("#arrowg"), grid = $("#swimgrid"), r = lastRoute;
  if (!r || getComputedStyle(svg).display === "none") return;
  const W = grid.scrollWidth, H = grid.scrollHeight;
  svg.setAttribute("width", W); svg.setAttribute("height", H); svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
  const gr = grid.getBoundingClientRect();
  const box = id => { const el = grid.querySelector(`[data-step="${id}"]`); if (!el) return null; const b = el.getBoundingClientRect(); return { x: b.left - gr.left, y: b.top - gr.top, w: b.width, h: b.height }; };
  const litKeys = new Set(r.lit.map(e => e[0] + ">" + e[1]));
  let paths = "", flows = "", labels = "";
  const ordered = [...r.edges].sort((a, b) => litKeys.has(a[0] + ">" + a[1]) - litKeys.has(b[0] + ">" + b[1]));
  for (const [a, b, label] of ordered) {
    const A = box(a), B = box(b); if (!A || !B) continue;
    const sa = r.layout.steps.find(s => s.id === a), sb = r.layout.steps.find(s => s.id === b);
    const lit = litKeys.has(a + ">" + b);
    let d, lx, ly, anchor = "middle";
    if (sb.col > sa.col) {                       /* forward: right edge to left edge */
      const x1 = A.x + A.w, y1 = A.y + A.h / 2, x2 = B.x - 2, y2 = B.y + B.h / 2, k = Math.max(24, (x2 - x1) / 2);
      d = `M${x1},${y1} C${x1 + k},${y1} ${x2 - k},${y2} ${x2},${y2}`; lx = x2 - 8; ly = y2 - 9; anchor = "end";
    } else if (sb.col === sa.col) {              /* same column: down on the left, up on the right */
      const down = B.y > A.y, off = down ? -16 : 16;
      const x1 = A.x + A.w / 2 + off, y1 = down ? A.y + A.h : A.y, x2 = B.x + B.w / 2 + off, y2 = down ? B.y - 2 : B.y + B.h + 2;
      d = `M${x1},${y1} C${x1},${(y1 + y2) / 2} ${x2},${(y1 + y2) / 2} ${x2},${y2}`; lx = x1 + (down ? -8 : 8); ly = (y1 + y2) / 2 + 4; anchor = down ? "end" : "start";
    } else {                                     /* back to an earlier step: from the left edge to the step's underside */
      const x1 = A.x - 2, y1 = A.y + A.h / 2, x2 = B.x + B.w / 2, y2 = B.y + B.h + 2;
      const cy = y2 + Math.min(90, Math.abs(y1 - y2) / 2 + 30);
      d = `M${x1},${y1} C${x1 - 60},${y1} ${x2},${cy} ${x2},${y2}`;
      lx = 0.125 * x1 + 0.375 * (x1 - 60) + 0.375 * x2 + 0.125 * x2; ly = 0.125 * y1 + 0.375 * y1 + 0.375 * cy + 0.125 * y2 + 4;
    }
    paths += `<path class="e${lit ? " lit" : ""}" d="${d}" marker-end="url(#${lit ? "ab" : "ag"})"/>`;
    if (lit && !reduced()) flows += `<path class="flowline" d="${d}"/>`;
    if (label && sb.col <= sa.col) labels += `<text x="${lx}" y="${ly}" text-anchor="${anchor}" class="${lit ? "lit" : ""}">${esc(label)}</text>`;
  }
  g.innerHTML = paths + flows + labels;
}
new ResizeObserver(() => { if (page === "walk") requestAnimationFrame(drawArrows); }).observe($("#swim"));

$("#page-walk").addEventListener("click", e => {
  const t = e.target.closest("#pathpick button");
  if (t) { setPath(+t.dataset.n); closeDrawer(true); history.replaceState(null, "", "#walk-" + t.dataset.n); renderWalk(); return; }
  const b = e.target.closest("button[role=radio]");
  if (b) {
    const n = cur.path;
    for (const a of b.getAttributeNames()) {
      if (a.startsWith("data-sw-")) { cur.sw[n][a.slice(8)] = b.getAttribute(a); cur.caseIdx = ""; }
      if (a === "data-route") { cur.route = b.getAttribute(a); cur.caseIdx = ""; }
      if (a === "data-out") { cur.outcome = b.getAttribute(a); cur.caseIdx = ""; }
    }
    closeDrawer(true); renderWalk();
    const again = document.querySelector(`#page-walk button[role=radio][aria-checked=true]${[...b.attributes].filter(x => x.name.startsWith("data-")).map(x => `[${x.name}]`).join("")}`);
    if (again) again.focus();
    return;
  }
  const s = e.target.closest(".step");
  if (s) { openStep(s.dataset.step); s.classList.add("sel"); return; }
  if (e.target.closest("#fullcard")) openPathCard(cur.path);
});
$("#page-walk").addEventListener("keydown", e => {
  const g = e.target.closest("[role=radiogroup],[role=tablist]"); if (!g) return;
  const items = [...g.querySelectorAll("button")], i = items.indexOf(e.target);
  let j = -1;
  if (["ArrowRight", "ArrowDown"].includes(e.key)) j = (i + 1) % items.length;
  if (["ArrowLeft", "ArrowUp"].includes(e.key)) j = (i - 1 + items.length) % items.length;
  if (e.key === "Home") j = 0; if (e.key === "End") j = items.length - 1;
  if (j < 0) return;
  e.preventDefault(); items[j].click();
});
$("#casepick").addEventListener("change", e => {
  const i = e.target.value; if (i === "") { cur.caseIdx = ""; save(); return; }
  const c = M.cases[+i];
  cur.caseIdx = i; cur.path = c.path; cur.sw[c.path] = { ...c.sw };
  if (c.route) cur.route = c.route; if (c.outcome) cur.outcome = c.outcome;
  closeDrawer(true); history.replaceState(null, "", "#walk-" + c.path); renderWalk();
});

/* The drawer for one step: the document's own text for that step */
const EXAMPLES = { 2: ["4.1", "4.2", "4.3"], 3: ["4.4"], 5: ["4.2"] };
function openStep(id) {
  const n = cur.path, p = M.paths[n], c = card(n);
  const s = G.layout(n).steps.find(x => x.id === id), lane = G.layout(n).lanes.find(l => l.id === s.lane);
  const row = rowOf(n, s);
  let h = `<h2 id="dtitle">${esc(s.label)}</h2><p class="wholine">Lane: <b>${esc(lane.label)}</b>. Column: <b>${esc(p.cols[s.col])}</b>.</p>`, used = "";
  if (row) {
    h += `<div class="fact"><span class="lbl">What happens today (${esc(row[0])} step)</span><div>${rich(row[1])}</div></div>
          <div class="fact"><span class="lbl">Who does it today</span><div>${rich(row[2])}</div></div>`;
    used += row[1] + row[2];
  }
  if (p.payerLens && (s.row === "Submit" || s.row === "Response")) {
    const pr = M.payers.find(x => x.id === cur.route), rr = R.routes.find(x => x[0] === pr.row);
    h += `<div class="lensline"><b>${esc(pr.label)}.</b> Channel today: ${rich(rr[2])} From 2027: ${rich(rr[3])} Decision clock: ${rich(rr[4])}</div>`;
    used += rr.join(" ");
    if (s.row === "Response" && p.outcomes && cur.outcome === "more") { h += `<div class="fact"><span class="lbl">When the payer needs more information</span><div>${rich(R.moreInfo)}</div></div>`; used += R.moreInfo; }
  }
  if (s.note) { const t = noteBlock(s.notePath || n, s.note); h += `<div class="fact">${t.html}</div>`; used += t.text; }
  if (s.common) {
    const dec = R.commonTable.find(r => r[0] === "Decision");
    h += `<div class="fact"><span class="lbl">From the common steps</span><div>This step is one of the steps every path shares (section 1.3 of the research).${/Denied|Approved|AP -->/.test(s.common) && dec ? " " + rich(dec[1] + " " + dec[2]) : ""}</div></div>`;
    if (dec) used += dec[2];
  }
  if (s.show === "when") { h += `<div class="fact"><span class="lbl">When PA happens</span><div>${rich(c.when)}</div></div>`; used += c.when; }
  if (s.link) h += `<button class="btn ghost sm" data-go="${s.link}">Walk path ${s.link}: ${esc(pathName(s.link))}</button>`;
  if (s.row === "Gather" && EXAMPLES[n]) h += examplesHtml(EXAMPLES[n], true);
  h += srcList(used);
  if (s.row === "Gather" && EXAMPLES[n]) h += srcList(EXAMPLES[n].map(x => JSON.stringify(R.payerdoc.examples.find(e => e.id === x))).join(" "), true);
  openDrawer("Step", h);
}
function noteBlock(n, start) {
  const lines = card(n).notes, i = lines.findIndex(l => l.replace(/\*\*/g, "").startsWith(start));
  const out = [lines[i]];
  for (let j = i + 1; j < lines.length && (lines[j].startsWith("- ") || lines[j].startsWith("  - ")); j++) out.push(lines[j]);
  return { text: out.join(" "), html: notesHtml(out) };
}
function notesHtml(lines) {
  let h = "", list = false;
  for (const l of lines) {
    const t = l.trim();
    if (t.startsWith("- ")) { if (!list) { h += "<ul>"; list = true; } h += `<li>${rich(t.slice(2))}</li>`; continue; }
    if (list) { h += "</ul>"; list = false; }
    h += `<p>${rich(t)}</p>`;
  }
  return h + (list ? "</ul>" : "");
}
function examplesHtml(ids, compact) {
  const first = ids[0];
  return `<div class="fact"><span class="lbl">Same case, different payers</span><div>${rich(R.gatherNote)}</div>
    ${ids.length > 1 ? `<div class="seg" role="tablist" aria-label="Worked example">${ids.map(x => `<button role="tab" aria-selected="${x === first}" data-ex="${x}">${esc(R.payerdoc.examples.find(e => e.id === x).title.split(":")[0])}</button>`).join("")}</div>` : ""}
    <div class="exbody">${exampleTable(first)}</div></div>`;
}
function exampleTable(id) {
  const ex = R.payerdoc.examples.find(e => e.id === id), t = ex.table;
  const st = R.payerdoc.structured.find(r => ex.title.toLowerCase().includes(r[0].toLowerCase().split(" ").pop()));
  return `<p class="extitle">${esc(ex.title)}</p><div class="tblwrap"><table class="tbl wide"><thead><tr>${t[0].map(c => `<th scope="col">${c ? esc(c) : '<span class="sr">Item</span>'}</th>`).join("")}</tr></thead><tbody>${t.slice(1).map(r => `<tr>${r.map(c => `<td>${rich(c, { pd: true })}</td>`).join("")}</tr>`).join("")}</tbody></table></div>
    ${ex.shows ? `<p><b>What it shows.</b> ${rich(ex.shows, { pd: true })}</p>` : ""}
    ${st ? `<p><b>Usually in structured data:</b> ${esc(st[1])}.</p><p><b>Usually in free text:</b> ${esc(st[2])}. <span class="tag ka">KANINI analysis</span></p>` : ""}`;
}
document.addEventListener("click", e => {
  const x = e.target.closest("[data-ex]");
  if (x) { const box = x.closest(".fact,.exwrap"); box.querySelectorAll("[data-ex]").forEach(b => b.setAttribute("aria-selected", b === x)); box.querySelector(".exbody").innerHTML = exampleTable(x.dataset.ex); return; }
  const go = e.target.closest("[data-go]");
  if (go) { closeDrawer(true); show("walk", true, go.dataset.go); }
});
function openPathCard(n) {
  const c = card(n);
  const h = `<h2 id="dtitle">Path ${n}: ${esc(c.title)}</h2>${c.intro ? `<p>${rich(c.intro)}</p>` : ""}
    <div class="fact"><span class="lbl">When PA happens</span><div>${rich(c.when)}</div></div>
    <div class="tblwrap"><table class="tbl"><thead><tr><th scope="col">Step</th><th scope="col">What happens today</th><th scope="col">Who does it today</th></tr></thead>
    <tbody>${c.rows.map(r => `<tr><td>${esc(r[0])}</td><td>${rich(r[1])}</td><td>${rich(r[2])}</td></tr>`).join("")}</tbody></table></div>
    <h3>Pain points</h3><ol class="painlist">${c.pains.map(p => `<li>${rich(p)}</li>`).join("")}</ol>
    ${c.notes.length ? `<h3>More on this path</h3>${notesHtml(c.notes.filter(l => !/^\*\*Pain points/.test(l)))}` : ""}
    ${srcList(JSON.stringify(c))}`;
  openDrawer("Path card", h);
}

/* ======================= 3. Reference ======================= */
const REFTABS = [["numbers", "Today in numbers"], ["types", "Types of PA"], ["epa", "Electronic PA"], ["examples", "Same case, different payers"], ["who", "Who does the work"], ["lookup", "Setting lookup"]];
let refTab = "numbers";
$("#reftabs").innerHTML = REFTABS.map(([id, l]) => `<button role="tab" id="rt-${id}" data-ref="${id}" aria-controls="refbody" aria-selected="false">${esc(l)}</button>`).join("");
$("#reftabs").addEventListener("click", e => { const b = e.target.closest("[data-ref]"); if (b) { renderRef(b.dataset.ref); history.replaceState(null, "", "#ref-" + b.dataset.ref); } });
tabKeys("#reftabs");
function table(t, wide) {
  return `<div class="tblwrap"><table class="tbl${wide ? " wide" : ""}"><thead><tr>${t[0].map(c => `<th scope="col">${c ? esc(c.replace(/^SME question$/, "Open question")) : '<span class="sr">Item</span>'}</th>`).join("")}</tr></thead><tbody>${t.slice(1).map(r => `<tr>${r.map(c => `<td>${rich(c)}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`;
}
function renderRef(id) {
  refTab = id;
  document.querySelectorAll("#reftabs button").forEach(b => { const on = b.dataset.ref === id; b.setAttribute("aria-selected", on); b.tabIndex = on ? 0 : -1; });
  $("#refbody").setAttribute("aria-labelledby", "rt-" + id);
  let h = "";
  if (id === "numbers") {
    h = `<div class="intro"><h1>Today in numbers</h1><p>Published figures on how much PA work there is, how it is sent and how it ends. Each figure links to its source.</p></div>` +
      NUMS.map(g => `<section class="numgroup"><h2 class="h2">${esc(g.title)}</h2><p class="note">${esc(g.note)}</p><div class="tiles">${g.tiles.map(t =>
        `<div class="panel tile"><div class="big"><span class="v">${esc(t.v)}</span><span class="u">${esc(t.u)}</span></div><p>${esc(t.t)} ${t.src.map(n => cite(n)).join("")}</p></div>`).join("")}</div></section>`).join("");
  } else if (id === "types") {
    h = `<div class="intro"><h1>Types of PA</h1></div><div class="prose"><p>${rich(R.serviceIntro)}</p></div>${table(R.serviceTypes, true)}${R.benefitNote ? `<div class="prose"><p><b>Medical benefit or pharmacy benefit.</b> ${rich(R.benefitNote)}</p></div>` : ""}`;
  } else if (id === "epa") {
    h = `<div class="intro"><h1>Electronic PA today and from 2027</h1><p>How a request is sent today, what the federal rule changes from 1 January 2027, and why drugs run on their own standard.</p></div>${table(R.epa, true)}
      <h2 class="h2">Payer routes</h2>${table(R.routes, true)}<h2 class="h2">Channels</h2>${table(R.channels)}
      <div class="prose"><p><b>When the payer needs more information.</b> ${rich(R.moreInfo)}</p></div>`;
  } else if (id === "examples") {
    const ids = R.payerdoc.examples.map(e => e.id);
    h = `<div class="intro"><h1>Same case, different payers</h1><p>${rich(R.gatherNote)}</p></div>
      <div class="exwrap"><div class="seg" role="tablist" aria-label="Worked example">${ids.map((x, i) => `<button role="tab" aria-selected="${i === 0}" data-ex="${x}">${esc(R.payerdoc.examples[i].title.split(":")[0])}</button>`).join("")}</div>
      <div class="exbody">${exampleTable(ids[0])}</div></div>
      <div class="prose"><p><b>The pattern.</b> ${rich(R.payerdoc.pattern, { pd: true })}</p><p class="small mute">Source numbers starting with P are from the payer documentation's own list.</p></div>`;
  } else if (id === "who") {
    h = `<div class="intro"><h1>Who does the work today</h1><p>What public sources say about who does each part of the work, and what is still open.</p></div><div class="whogrid">${R.who.map(w => w.table
      ? `<section class="panel whocard wide"><h3>What public sources answer, and what is still open</h3>${table(w.table)}</section>`
      : `<section class="panel whocard"><h3>${esc(w.title)}</h3><ul>${w.items.map(i => `<li${/^\*\*Still open/.test(i) ? ' class="open"' : ""}>${rich(i)}</li>`).join("")}</ul></section>`).join("")}</div>`;
  } else if (id === "lookup") {
    h = `<div class="intro"><h1>Setting lookup</h1><p>Each care setting and service, and the path it follows. The decision map's setting buttons use this table.</p></div>${table(R.lookup)}`;
  }
  $("#refbody").innerHTML = h;
}

/* ======================= 4. Sources and open questions ======================= */
const SRCTABS = [["research", `Research sources (${Object.keys(R.sources).length})`], ["payerdoc", `Payer documentation sources (${Object.keys(R.payerdoc.sources).length})`], ["questions", `Open questions (${R.sme.length})`], ["nv", "Not verified"]];
let srcTab = "research", srcQuery = "";
$("#srctabs").innerHTML = SRCTABS.map(([id, l]) => `<button role="tab" id="st-${id}" data-st="${id}" aria-controls="srcbody" aria-selected="false">${esc(l)}</button>`).join("");
$("#srctabs").addEventListener("click", e => { const b = e.target.closest("[data-st]"); if (b) { srcTab = b.dataset.st; srcQuery = ""; drawSrc(); } });
tabKeys("#srctabs");
function renderSrc(arg) {
  let hit = null;
  if (arg && /^\d+$/.test(arg)) { srcTab = "research"; hit = "s-" + arg; }
  else if (arg && /^p\d+$/.test(arg)) { srcTab = "payerdoc"; hit = "p-" + arg.slice(1); }
  else if (arg && /^q\d+$/.test(arg)) { srcTab = "questions"; hit = "q-" + arg.slice(1); }
  srcQuery = "";
  drawSrc(hit);
}
function drawSrc(hit) {
  document.querySelectorAll("#srctabs button").forEach(b => { const on = b.dataset.st === srcTab; b.setAttribute("aria-selected", on); b.tabIndex = on ? 0 : -1; });
  $("#srcbody").setAttribute("aria-labelledby", "st-" + srcTab);
  let h = "";
  if (srcTab === "research" || srcTab === "payerdoc") {
    const pd = srcTab === "payerdoc", list = pd ? R.payerdoc.sources : R.sources;
    h = `<div class="intro"><h1>${pd ? "Payer documentation sources" : "Research sources"}</h1><p>${pd ? "The numbered list of the payer documentation. In the dashboard these show as P1, P2 and so on." : "The same numbered list as the research document. Every [n] in the dashboard opens this list at that source."}</p></div>
      <label class="search"><span class="lbl">Search sources</span><input id="q" type="search" value="${esc(srcQuery)}" placeholder="For example CMS, Aetna or 482"></label>
      <p class="count" id="srccount" aria-live="polite"></p><ol class="srclist" id="srclist"></ol>`;
    $("#srcbody").innerHTML = h;
    const draw = () => {
      const q = srcQuery.trim().toLowerCase(), keys = Object.keys(list).sort((a, b) => a - b).filter(k => !q || (k + " " + list[k].title + " " + list[k].url).toLowerCase().includes(q));
      $("#srccount").textContent = q ? `${keys.length} of ${Object.keys(list).length} sources match` : `${keys.length} sources`;
      $("#srclist").innerHTML = keys.length ? keys.map(k => { const s = list[k], u = safeUrl(s.url); return `<li id="${pd ? "p" : "s"}-${k}"><span class="n">${pd ? "P" : ""}${k}</span><span class="t">${u ? `<a href="${esc(u)}" target="_blank" rel="noopener">${esc(s.title)}</a>` : esc(s.title)}${s.notVerified ? '<span class="nv">not verified</span>' : ""}${u ? `<span class="u">${esc(u)}</span>` : ""}</span></li>`; }).join("")
        : `<li><span></span><span class="t">No source matches "${esc(q)}". Try a shorter word.</span></li>`;
    };
    draw();
    $("#q").addEventListener("input", e => { srcQuery = e.target.value; draw(); });
  } else if (srcTab === "questions") {
    $("#srcbody").innerHTML = `<div class="intro"><h1>Open questions for the subject-matter expert</h1><p>No public source fully answers these. They are listed instead of guessed. Section 3 of the research gives partial answers where sources allow.</p></div>
      <ol class="qlist">${R.sme.map((q, i) => `<li id="q-${i + 1}"><b>Q${i + 1}</b><span>${rich(q)}</span></li>`).join("")}</ol>`;
  } else {
    $("#srcbody").innerHTML = `<div class="intro"><h1>Not verified</h1><p>Points the research could not confirm in a public source. They are kept apart from the facts.</p></div>
      <ul class="qlist">${R.notVerified.map(t => `<li><b>!</b><span>${rich(t)}</span></li>`).join("")}</ul>`;
  }
  const el = hit && document.getElementById(hit);
  if (el) { el.classList.add("hit"); el.scrollIntoView({ block: "center", behavior: reduced() ? "auto" : "smooth" }); }
  else $("#page-src").scrollTop = 0;
}

function tabKeys(sel) {
  $(sel).addEventListener("keydown", e => {
    const items = [...$(sel).querySelectorAll("button")], i = items.indexOf(e.target);
    let j = -1;
    if (e.key === "ArrowRight") j = (i + 1) % items.length; if (e.key === "ArrowLeft") j = (i - 1 + items.length) % items.length;
    if (e.key === "Home") j = 0; if (e.key === "End") j = items.length - 1;
    if (j < 0) return; e.preventDefault(); items[j].click(); items[j].focus();
  });
}

/* ---------- start ---------- */
renderMap();
const h0 = location.hash.slice(1), i0 = h0.indexOf("-");
show(i0 < 0 ? (h0 || "map") : h0.slice(0, i0), false, i0 < 0 ? null : h0.slice(i0 + 1));
})();
