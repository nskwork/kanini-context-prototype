// Builds PA_PATH_MAP.pptx: "Prior authorization path map" (KANINI brand).
//
// Needs the KANINI brand kit (scripts/kanini_theme.js, scripts/apply_theme.js, assets/*.png)
// and pptxgenjs. Run:
//   KANINI_BRAND_DIR=/path/to/brand NODE_PATH=/path/to/node_modules node build_path_map.js [out.pptx]
//
// Design rules used on every slide:
//   - the title carries the message; no caption lines;
//   - colour means one thing on every slide: Integrity Blue = an agent, June bud = a person decides,
//     orange = a pain point; grey outline = work done by people or systems, light grey = the payer;
//   - body text 14 pt or larger, diagram labels 12 pt or larger;
//   - all detail and source numbers sit in the speaker notes.
// All diagrams are native shapes and lines, so they stay editable in PowerPoint.
// Every fact comes from PA_DECISION_MAP.md; source numbers refer to its source list.
const path = require("path");
const pptxgen = require("pptxgenjs");

const BRAND_DIR = process.env.KANINI_BRAND_DIR || path.join(__dirname, "brand");
const { BRAND, THEME, MX, defineKaniniLayouts } = require(path.join(BRAND_DIR, "scripts", "kanini_theme.js"));
const { applyTheme } = require(path.join(BRAND_DIR, "scripts", "apply_theme.js"));
const OUT = process.argv[2] || path.join(__dirname, "PA_PATH_MAP.pptx");

const HEAD = "Poppins";
const BODY = "Open Sans";
const INK = BRAND.ink;
const BLUE = BRAND.integrityBlue; // agents
const BUD = BRAND.juneBud; // a person decides
const PAIN = BRAND.orange; // pain points
const MIST = BRAND.mist;
const MUTED = BRAND.muted;
const RULE = "D9DEE2";
const GREY = "A9B4BE";
const LINE = "8A96A0";
const CW = 13.333 - 2 * MX;
const R = MX + CW;

const pres = new pptxgen();
defineKaniniLayouts(pres);
pres.title = "Prior authorization path map";
pres.subject = "Six prior authorization paths by care setting and service, with payer and channel adapters";

// ---------- helpers ----------
const STYLE = {
  agent: { fill: BLUE, line: BLUE, color: "FFFFFF" },
  agentNote: { fill: "FFFFFF", line: BLUE, color: INK },
  work: { fill: "FFFFFF", line: GREY, color: INK },
  person: { fill: BUD, line: BUD, color: INK },
  payer: { fill: MIST, line: GREY, color: INK },
};

const title = (s, t) => s.addText([{ text: t, options: { fontSize: 22 } }], { placeholder: "title" });

function text(s, t, x, y, w, h, o = {}) {
  s.addText(t, {
    x, y, w, h, fontFace: o.head ? HEAD : BODY, fontSize: o.size || 14, bold: !!o.bold,
    color: o.color || INK, align: o.align || "left", valign: o.valign || "middle", margin: 0,
    isTextBox: true, objectName: o.name || "Text",
  });
}

function box(s, name, x, y, w, h, label, detail, kind = "work", o = {}) {
  const st = STYLE[kind];
  const runs = [{ text: label, options: { fontFace: o.plain ? BODY : HEAD, bold: !o.plain, fontSize: o.size || 13, breakLine: !!detail } }];
  if (detail) runs.push({ text: detail, options: { fontFace: BODY, bold: false, fontSize: o.detailSize || 12 } });
  s.addText(runs, {
    shape: o.shape || pres.shapes.ROUNDED_RECTANGLE, rectRadius: 0.06, x, y, w, h,
    fill: { color: o.fill || st.fill }, line: { color: o.line || st.line, width: o.lineWidth || 1.25 },
    color: st.color, align: o.align || "center", valign: "middle", margin: o.margin ?? 3, objectName: name,
  });
}

function arrow(s, x1, y1, x2, y2, o = {}) {
  s.addShape(pres.shapes.LINE, {
    x: Math.min(x1, x2), y: Math.min(y1, y2), w: Math.abs(x2 - x1), h: Math.abs(y2 - y1),
    flipH: x2 < x1, flipV: y2 < y1,
    line: { color: o.color || LINE, width: o.width || 1.5, endArrowType: o.noHead ? undefined : "triangle", dashType: o.dash || "solid" },
    objectName: o.name || "Arrow",
  });
}
function elbow(s, pts, o = {}) {
  for (let i = 0; i < pts.length - 1; i++) arrow(s, pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], { ...o, noHead: i < pts.length - 2 });
}

// Small colour key: one swatch and label per row.
function legend(s, x, y, rowH, items) {
  items.forEach(([kind, label], i) => {
    const yy = y + i * rowH;
    const fill = kind === "agent" ? BLUE : kind === "person" ? BUD : PAIN;
    s.addShape(kind === "pain" ? pres.shapes.OVAL : pres.shapes.ROUNDED_RECTANGLE, {
      x, y: yy + (rowH - 0.2) / 2, w: 0.2, h: 0.2, rectRadius: 0.03,
      fill: { color: fill }, line: { color: fill }, objectName: `Key ${label}`,
    });
    text(s, label, x + 0.3, yy, 1.6, rowH, { size: 12, name: `Key ${label} label` });
  });
}

// ---------- cover ----------
let s = pres.addSlide({ masterName: "KANINI_COVER" });
s.addText("Prior authorization\npath map", { placeholder: "title" });
s.addText("Six paths by care setting and service; payer and channel are adapters", { x: MX, y: 5.82, w: 10.5, h: 0.4, fontFace: "Poppins Light", fontSize: 18, color: "FFFFFF", margin: 0, valign: "top", isTextBox: true, objectName: "Subtitle" });
s.addText("Prepared by NANDHU S K, status as of 4 December 2026", { placeholder: "meta" });
s.addNotes([
  "Purpose: a map a consultant can use with a client. This is your path, these are your pain points, this is where the agents help, and this is where a person decides.",
  "Settings, services, payers and channels multiply into hundreds of branches. Most of them change only a detail inside a step, not the steps. So the map has one hub, six path cards, and two lookup tables.",
  "Every fact comes from PA_DECISION_MAP.md. Source numbers in these notes refer to its source list. Points marked KANINI analysis are reasoning, not sourced fact.",
].join("\n"));

// ---------- hub ----------
s = pres.addSlide({ masterName: "KANINI_TITLE_ONLY" });
title(s, "Six paths, one five-step spine, with Gather at the centre");
{
  // Emergency gate
  box(s, "Start", MX, 1.5, 2.3, 0.6, "Order, booking or arrival", null, "work", { size: 13 });
  arrow(s, MX + 2.3, 1.8, 3.2, 1.8, { name: "Start to gate" });
  box(s, "Emergency gate", 3.2, 1.42, 2.4, 0.76, "Emergency?", null, "work", { shape: pres.shapes.DIAMOND, size: 12, margin: 0 });
  arrow(s, 5.6, 1.8, 6.0, 1.8, { name: "Yes arrow" });
  text(s, "Yes", 5.6, 1.5, 0.4, 0.26, { size: 12, align: "center", name: "Yes label" });
  box(s, "Path 1 tile", 6.0, 1.47, R - 6.0, 0.66, "1  Emergency and post-stabilization", "Emergency department visit, and admission from it", "work", { align: "left", margin: 8 });

  // Paths 2 to 6
  const tw = (CW - 4 * 0.15) / 5;
  const tx = (i) => MX + i * (tw + 0.15);
  const tiles = [
    ["2  Scheduled outpatient, clinic and infusion", "Procedures, infused drugs, therapy"],
    ["3  Split ownership", "Outside labs, freestanding imaging, DME, scheduled ambulance"],
    ["4  Pharmacy-benefit drugs", "A drug filled at a retail or mail pharmacy"],
    ["5  Elective inpatient admission", "Planned stay, with review during the stay"],
    ["6  Post-acute transition", "Hospital to SNF, IRF, LTCH or home health"],
  ];
  arrow(s, 4.4, 2.18, 4.4, 2.3, { noHead: true, name: "No drop" });
  text(s, "No", 4.5, 2.1, 0.4, 0.22, { size: 12, name: "No label" });
  arrow(s, tx(0) + tw / 2, 2.3, tx(4) + tw / 2, 2.3, { noHead: true, name: "No bracket" });
  tiles.forEach(([t, d], i) => {
    arrow(s, tx(i) + tw / 2, 2.3, tx(i) + tw / 2, 2.5, { name: `To path ${i + 2}` });
    s.addText([
      { text: t, options: { fontFace: HEAD, bold: true, fontSize: 12, breakLine: true, paraSpaceAfter: 4 } },
      { text: d, options: { fontFace: BODY, fontSize: 12 } },
    ], { shape: pres.shapes.ROUNDED_RECTANGLE, rectRadius: 0.06, x: tx(i), y: 2.5, w: tw, h: 1.18, fill: { color: "FFFFFF" }, line: { color: GREY, width: 1.25 }, color: INK, align: "left", valign: "top", margin: 6, objectName: `Path ${i + 2} tile` });
  });

  // Spine panel
  const py = 3.78, ph = 3.08;
  s.addShape(pres.shapes.RECTANGLE, { x: MX, y: py, w: CW, h: ph, fill: { color: MIST }, line: { type: "none" }, objectName: "Spine panel" });
  text(s, "Every path runs the same five steps", MX + 0.2, py + 0.06, 6, 0.32, { size: 14, bold: true, head: true, name: "Spine heading" });
  legend(s, 8.9, py + 0.06, 0.32, [["agent", "Agent"]]);
  legend(s, 10.4, py + 0.06, 0.32, [["person", "A person decides"]]);
  const ix = MX + 0.2, iw = CW - 0.4, gap = 0.2, cw = (iw - 4 * gap) / 5;
  const cx = (i) => ix + i * (cw + gap);
  const span = (a, b) => cx(b) + cw - cx(a);
  box(s, "Agent Check and Gather", cx(0), 4.2, span(0, 1), 0.36, "Check and Gather agent", null, "agent");
  box(s, "Agent Submit", cx(2), 4.2, cw, 0.36, "Submit agent", null, "agent");
  box(s, "Agent Response and Follow-up", cx(3), 4.2, span(3, 4), 0.36, "Response and Follow-up agent", null, "agent");
  box(s, "Agent documentation assembly", cx(1), 4.62, cw, 0.4, "Documentation assembly", null, "agent", { size: 12 });
  const steps = [
    ["Check", "Is PA needed?"],
    ["Gather", "Same case, different documents per payer"],
    ["Submit", "One adapter per channel"],
    ["Response", "Approve, deny or ask for more"],
    ["Follow-up", "Clocks, status, appeals"],
  ];
  steps.forEach(([t, d], i) => {
    const g = i === 1;
    box(s, `Step ${t}`, cx(i), g ? 5.1 : 5.15, cw, g ? 0.8 : 0.7, t, d, "work", { size: 14, line: g ? BLUE : GREY, lineWidth: g ? 3 : 1.25 });
    if (i < 4) arrow(s, cx(i) + cw, 5.5, cx(i + 1), 5.5, { name: `Step arrow ${i + 1}` });
  });
  box(s, "Person Gather", cx(1), 6.0, cw, 0.32, "Clinician signs", null, "person", { plain: true, size: 12 });
  box(s, "Person Submit", cx(2), 6.0, cw, 0.32, "Staff approve sending", null, "person", { plain: true, size: 12 });
  box(s, "Person Follow-up", cx(4), 6.0, cw, 0.32, "People handle appeals", null, "person", { plain: true, size: 12 });
  box(s, "Adapter bar", ix, 6.4, iw, 0.34, "Submit adapters by payer and channel:  Da Vinci PAS,  X12 278 with 275,  esMD,  portal package,  fax packet,  NCPDP SCRIPT", null, "agentNote", { plain: true, size: 12 });
}
s.addNotes([
  "How to read the hub. First the emergency gate: emergency screening and stabilization never need PA, so emergencies take path 1 [30][31][33][36][40]. Everything else falls into one of five paths by setting and service.",
  "Why six paths: only four things change the flow. Clinical timing (an emergency, or an inpatient stay with review during the stay), the benefit (pharmacy drugs run on their own ePA standard), who holds the PA (the ordering clinician is not the organization that performs and bills), and a discharge dependency (a post-acute transfer). Payer route, channel, specialty hospital and the specific service change only a detail inside a step (KANINI analysis).",
  "Changes from the six proposed paths: scheduled non-emergency ambulance moved from path 2 to path 3, because Medicare's program applies to the ambulance supplier [8]. DME stays in path 3: the requester is the entity who will submit the claim [57]. Freestanding imaging is path 3: at UnitedHealthcare the ordering office requests and the center confirms before the scan [56]; other payers not checked. Hospital outpatient and surgery center procedures stay in path 2, with a hand-off note (partly verified). Specialty hospitals are not a path.",
  "Gather is the centre of the value. The same case needs different documents for different payers. For example, IV iron needs trials of two preferred irons for one plan, post-infusion lab results for another, and a prescriber statement for a third (PAYER_DOCUMENTATION.md, sections 1 and 4.3). The documentation assembly agent does this work inside Gather.",
  "The adapter bar: the payer route and channel decide which adapter the Submit agent uses. They do not change the path. Portal packages are submitted by staff; the agent never automates a portal against its terms.",
].join("\n"));

// ---------- path cards ----------
const LBL_W = 1.75;
const GX = MX + LBL_W + 0.1;
const CGAP = 0.12;
const COLW = (R - GX - 4 * CGAP) / 5;
const colX = (i) => GX + i * (COLW + CGAP);
const STEPS = ["Check", "Gather", "Submit", "Response", "Follow-up"];

function pathCard(cfg) {
  const s = pres.addSlide({ masterName: "KANINI_TITLE_ONLY" });
  title(s, cfg.title);

  // When PA happens
  s.addShape(pres.shapes.RECTANGLE, { x: MX, y: 1.32, w: CW, h: 0.55, fill: { color: MIST }, line: { type: "none" }, objectName: "When panel" });
  s.addText([
    { text: "When PA happens:  ", options: { fontFace: HEAD, bold: true } },
    { text: cfg.when, options: { fontFace: BODY } },
  ], { x: MX + 0.15, y: 1.32, w: CW - 0.3, h: 0.55, fontSize: 14, color: INK, valign: "middle", margin: 0, isTextBox: true, objectName: "When text" });

  // Colour key in the empty corner
  legend(s, MX, 1.97, 0.3, [["agent", "Agent"], ["person", "A person decides"], ["pain", "Pain point"]]);

  // Agent band: names across their steps, then what each does in this path
  const span = (a, b) => colX(b) + COLW - colX(a);
  box(s, "Agent Check and Gather", colX(0), 1.97, span(0, 1), 0.36, "Check and Gather agent", null, "agent");
  box(s, "Agent Submit", colX(2), 1.97, COLW, 0.36, "Submit agent", null, "agent");
  box(s, "Agent Response and Follow-up", colX(3), 1.97, span(3, 4), 0.36, "Response and Follow-up agent", null, "agent");
  cfg.agents.forEach((t, i) => {
    if (i === 1) box(s, "Documentation assembly", colX(1), 2.38, COLW, 0.5, "Documentation assembly agent", null, "agent", { size: 12 });
    else box(s, `Agent note ${STEPS[i]}`, colX(i), 2.38, COLW, 0.5, t, null, "agentNote", { plain: true, size: 12 });
  });

  // Step spine
  STEPS.forEach((t, i) => {
    box(s, `Step ${t}`, colX(i), 2.95, COLW, 0.3, `${i + 1}  ${t}`, null, "work", { size: 13, fill: MIST, line: MIST });
    if (i < 4) arrow(s, colX(i) + COLW, 3.1, colX(i + 1), 3.1, { name: `Spine arrow ${i + 1}` });
  });

  // Lanes
  const top = 3.33, bottom = 5.45, n = cfg.lanes.length, lh = (bottom - top) / n;
  const bh = Math.min(0.52, lh - 0.12);
  cfg.lanes.forEach((ln, i) => {
    const y = top + i * lh;
    s.addShape(pres.shapes.RECTANGLE, { x: MX, y: y + 0.03, w: LBL_W, h: lh - 0.06, fill: { color: MIST }, line: { type: "none" }, objectName: `Lane ${ln}` });
    text(s, ln, MX + 0.12, y + 0.03, LBL_W - 0.2, lh - 0.06, { size: 13, bold: true, head: true, name: `Lane ${ln} label` });
    if (i > 0) s.addShape(pres.shapes.LINE, { x: GX, y, w: R - GX, h: 0, line: { color: RULE, width: 0.75 }, objectName: "Lane divider" });
  });
  const rect = {};
  cfg.boxes.forEach((b) => {
    const x = colX(b.col), y = top + b.lane * lh + (lh - bh) / 2;
    rect[b.id] = { x, y, w: COLW, h: bh };
    box(s, `Lane box ${b.id}`, x, y, COLW, bh, b.text, null, b.kind, { plain: true, size: 12 });
  });
  cfg.flow.forEach(([a, b, o = {}]) => {
    const A = rect[a], B = rect[b];
    const ay = A.y + A.h / 2, by = B.y + B.h / 2;
    if (Math.abs(A.x - B.x) < 0.01) {
      if (by > ay) arrow(s, A.x + A.w / 2, A.y + A.h, B.x + B.w / 2, B.y, o);
      else arrow(s, A.x + A.w / 2, A.y, B.x + B.w / 2, B.y + B.h, o);
    } else if (Math.abs(ay - by) < 0.01) arrow(s, A.x + A.w, ay, B.x, by, o);
    else {
      const xm = (A.x + A.w + B.x) / 2;
      elbow(s, [[A.x + A.w, ay], [xm, ay], [xm, by], [B.x, by]], o);
    }
  });

  // Pain points
  const pw = (CW - 0.4) / 3, py = 5.58, ph = 1.3;
  cfg.pains.forEach((p, i) => {
    const x = MX + i * (pw + 0.2);
    s.addShape(pres.shapes.RECTANGLE, { x, y: py, w: pw, h: ph, fill: { color: "FFFFFF" }, line: { color: RULE, width: 1 }, objectName: `Pain ${i + 1} card` });
    s.addShape(pres.shapes.RECTANGLE, { x, y: py, w: 0.07, h: ph, fill: { color: PAIN }, line: { color: PAIN }, objectName: `Pain ${i + 1} bar` });
    s.addText(String(i + 1), { shape: pres.shapes.OVAL, x: x + 0.2, y: py + 0.14, w: 0.36, h: 0.36, fill: { color: PAIN }, line: { color: PAIN }, fontFace: HEAD, bold: true, fontSize: 14, color: INK, align: "center", valign: "middle", margin: 0, objectName: `Pain ${i + 1} number` });
    text(s, p, x + 0.68, py + 0.1, pw - 0.8, ph - 0.2, { size: 14, valign: "top", name: `Pain ${i + 1} text` });
  });

  s.addNotes(cfg.notes.join("\n"));
  return s;
}

// Path 1
pathCard({
  title: "Path 1: Emergency and post-stabilization",
  when: "Never for emergency screening and stabilization. After stabilizing treatment starts: notice of admission, and pre-approval of post-stabilization care in Medicare Advantage and Medicaid managed care.",
  agents: ["No PA prompt before stabilizing", "Builds the clinical summary", "Notice by the payer's channel", "Records the request time", "Tracks notice deadline and clock"],
  lanes: ["Treating clinician", "PA staff", "Payer"],
  boxes: [
    { id: "t", lane: 0, col: 0, text: "Screening and stabilizing", kind: "work" },
    { id: "d", lane: 0, col: 1, text: "Decides the patient is stable", kind: "person" },
    { id: "n", lane: 1, col: 2, text: "Sends notice and approval request", kind: "person" },
    { id: "p", lane: 2, col: 3, text: "Answers in 1 hour, or the plan pays", kind: "payer" },
    { id: "f", lane: 1, col: 4, text: "Handles disputes with the plan", kind: "person" },
  ],
  flow: [["t", "d"], ["d", "n"], ["n", "p"], ["p", "f"]],
  pains: [
    "Notice deadlines differ by payer: 24 hours at one, two business days at another [24][48]",
    "Post-stabilization rules differ by payer type: a 1-hour pre-approval rule in MA and Medicaid managed care [34][37]",
    "Staff must judge when PA rules start again (KANINI analysis)",
  ],
  notes: [
    "When PA happens: never for emergency screening and stabilization [30][31][33][36][40]. The hospital may contact the plan once screening is done and stabilizing treatment has started [31][32]. After admission, payer contracts require notice [24][48]. For Medicare Advantage and Medicaid managed care, care after stabilization needs pre-approval, under a 1-hour rule [34][37]. Later care follows normal PA rules [35] and joins path 2, 3 or 5.",
    "Check: the agent reads the payer type and loads the notice and post-stabilization rule [34][37][41]. It never prompts for PA before stabilizing treatment has started [31].",
    "Submit: the admission notice goes by the payer's channel, for example portal or electronic transaction [24].",
    "Response: the plan must answer a post-stabilization request within 1 hour, or it pays for care given to keep the patient stable [34]. The plan's duty ends at takeover, transfer, agreement or discharge [34].",
    "Where a person decides: the treating physician decides when the patient is stable, and that decision binds the plan [34][37]. Staff send the notice and the post-stabilization request.",
    "Pain point 2 in full: for private plans, out-of-network care stays emergency care until notice and consent conditions are met [41][43].",
    "Original Medicare has no PA program that covers emergency services [5][11]. Section 6 of PA_DECISION_MAP.md gives the full rules.",
  ],
});

// Path 2
pathCard({
  title: "Path 2: Scheduled outpatient, clinic and infusion",
  when: "At order entry or at scheduling, before the service [15]. One organization orders and performs.",
  agents: ["Answers from payer CRD or rule store", "Finds each item, lists the gaps", "Picks the payer's adapter", "Reads decision and reason codes", "Passes tracking number to billing"],
  lanes: ["Ordering clinician", "PA staff", "Payer"],
  boxes: [
    { id: "o", lane: 0, col: 0, text: "Orders or books", kind: "work" },
    { id: "s", lane: 0, col: 1, text: "Signs the clinical answers", kind: "person" },
    { id: "a", lane: 1, col: 2, text: "Approves before sending", kind: "person" },
    { id: "p", lane: 2, col: 3, text: "Decides: 7 days, or 72 hours if expedited", kind: "payer" },
    { id: "f", lane: 1, col: 4, text: "Peer-to-peer or appeal, if denied", kind: "person" },
  ],
  flow: [["o", "s"], ["s", "a"], ["a", "p"], ["p", "f"]],
  pains: [
    "Hard to know if PA is needed: 63% of physicians say so for drugs, 62% for medical services [15]",
    "The same procedure can need PA in one setting and not another [17]",
    "Each payer asks for different evidence for the same drug (PAYER_DOCUMENTATION.md, 4.3)",
  ],
  notes: [
    "Examples: a procedure in the office, a hospital outpatient department or a surgery center; an infused or injected drug on the medical benefit; therapy.",
    "Check: is the service on the payer's PA list, and is the site of care reviewed? Aetna reviews some procedures in an outpatient hospital setting but not in a surgery center or office [17].",
    "Gather: the payer's evidence list for this service. For drugs, step therapy records [28].",
    "Submit: by the payer's channel. Original Medicare listed procedures go through esMD.",
    "Response: 7 calendar days, or 72 hours if expedited, for the payers under CMS-0057-F from 2026 [2][3]. Original Medicare outpatient list: 7 calendar days, or 2 business days if expedited [6].",
    "Follow-up: under Original Medicare, a physician may submit for the hospital and the tracking number must reach the hospital's claim (partly verified).",
    "What sits here: the Original Medicare hospital outpatient list, kept and extended by the CY 2027 outpatient rule [6][51]; the ASC demonstration in ten states [9]; the WISeR model for Original Medicare in six states [10]; medical-benefit drugs, outside CMS-0057-F [1], with CMS-0062-P still proposed [4][54]; therapy, for example UnitedHealthcare MA in some Arizona and California plans [26].",
    "Pain point 1 in full: phone is still the most common channel for medical services [15].",
  ],
});

// Path 3
pathCard({
  title: "Path 3: Split ownership",
  when: "At order entry by the ordering clinician, or by the supplier before it delivers. The performing organization must know the PA is in place before the service.",
  agents: ["Reads who must request", "Finds family history in notes", "Submits for whoever holds the PA", "Sends the decision to the requester", "Status check before the service"],
  lanes: ["Ordering clinician", "PA staff of the requester", "Payer", "Performing organization"],
  boxes: [
    { id: "o", lane: 0, col: 0, text: "Orders", kind: "work" },
    { id: "s", lane: 0, col: 1, text: "Signs the clinical answers", kind: "person" },
    { id: "a", lane: 1, col: 2, text: "Approves before sending", kind: "person" },
    { id: "p", lane: 2, col: 3, text: "Decides; tells the requester", kind: "payer" },
    { id: "g", lane: 3, col: 4, text: "Confirms PA, then goes ahead", kind: "person" },
  ],
  flow: [["o", "s"], ["s", "a"], ["a", "p"], ["p", "g"]],
  pains: [
    "Who submits differs: the supplier for Medicare DME [57], the ordering office for UnitedHealthcare imaging [56]",
    "Key evidence for genetic tests, such as a pedigree, sits in notes (PAYER_DOCUMENTATION.md, 4.4)",
    "The performing organization needs the approval but did not request it (KANINI analysis)",
  ],
  notes: [
    "Examples: an outside lab or genetic test, a freestanding imaging center, equipment from a DME supplier, scheduled non-emergency ambulance, and home health started without a hospital stay.",
    "Check: who holds the PA for this payer and service? UnitedHealthcare requires labs to register tests in its Genetic Test Registry [18]. Some plans hand lab and imaging review to benefit managers [19][20].",
    "Submit: by whoever holds the PA. Under Medicare, the DME supplier requests [57], and ambulance suppliers request under the ambulance program [8]. At UnitedHealthcare, the ordering office requests imaging, and the center must confirm PA before the scan [56]. Other payers were not checked (SME question 12).",
    "Home health from the community: in the Review Choice Demonstration, the agency chooses pre-claim review or postpayment review [13].",
    "Labs: one plan's lab program puts a duty on the performing lab to confirm the ordering physician got PA (partly verified).",
    "Pain point 1 in full: there is no clear public rule on who submits for many genetic tests (SME questions 6 and 12).",
  ],
});

// Path 4
pathCard({
  title: "Path 4: Pharmacy-benefit drugs",
  when: "At prescribing. The request and the answer travel in NCPDP SCRIPT through e-prescribing [4].",
  agents: ["Confirms benefit and PA need", "Prior drugs, labs, diagnosis", "SCRIPT adapter or EHR hand-off", "Reads the SCRIPT decision", "Drafts the appeal"],
  lanes: ["Prescriber", "PA staff", "Payer or its PBM"],
  boxes: [
    { id: "o", lane: 0, col: 0, text: "Prescribes", kind: "work" },
    { id: "b", lane: 1, col: 0, text: "Decides the benefit if rules unclear", kind: "person" },
    { id: "s", lane: 0, col: 1, text: "Signs", kind: "person" },
    { id: "a", lane: 1, col: 2, text: "Approves before sending", kind: "person" },
    { id: "p", lane: 2, col: 3, text: "Decides in SCRIPT", kind: "payer" },
    { id: "f", lane: 1, col: 4, text: "Decides on appeal, if denied", kind: "person" },
  ],
  flow: [["o", "s"], ["s", "a"], ["a", "p"], ["p", "f"]],
  pains: [
    "Only 24% of physicians say their EHR offers ePA for prescription drugs [15]",
    "27% say the drug PA information in their EHR is rarely or never accurate [15]",
    "Drugs are outside the federal ePA rule; the rule to add them is only proposed [1][4]",
  ],
  notes: [
    "A drug the patient fills at a retail or mail pharmacy. The plan or its pharmacy benefit manager reviews it.",
    "Check: medical or pharmacy benefit, and is PA needed? Staff decide the benefit when the plan's rules are unclear (KANINI analysis).",
    "Submit: NCPDP SCRIPT ePA through e-prescribing. Part D has required support since 2022 [29] (partly verified).",
    "CMS-0057-F excludes all drugs [1]. CMS-0062-P proposes NCPDP SCRIPT for pharmacy-benefit drugs from 1 October 2027; it is still proposed [4][54].",
    "Pain point 2 quotes the AMA survey wording [15].",
  ],
});

// Path 5
pathCard({
  title: "Path 5: Elective inpatient admission with concurrent review",
  when: "Before admission (PA), at admission (notice), and during the stay (concurrent review).",
  agents: ["Checks the payer's inpatient list", "Evidence for admission", "PA, then the admission notice", "Tracks notice and review clocks", "Drafts each clinical update"],
  lanes: ["Admitting physician", "PA and review staff", "Payer"],
  boxes: [
    { id: "o", lane: 0, col: 0, text: "Plans the admission", kind: "work" },
    { id: "d", lane: 0, col: 1, text: "Decides on admission", kind: "person" },
    { id: "a", lane: 1, col: 2, text: "Approves; sends notice at admission", kind: "person" },
    { id: "p", lane: 2, col: 3, text: "Decides; asks for updates in the stay", kind: "payer" },
    { id: "f", lane: 1, col: 4, text: "Approves each update; appeals", kind: "person" },
  ],
  flow: [["o", "d"], ["d", "a"], ["a", "p"], ["p", "f"]],
  pains: [
    "PA and notice run on different clocks, and the notice deadline differs by payer [24][25][48]",
    "Late notice reduces payment under some contracts [24]",
    "How often the plan asks for clinical updates is not in a public source (SME question 2)",
  ],
  notes: [
    "Check: Aetna lists inpatient stays (except hospice) [17]. Original Medicare has no PA for admission (inferred from the CMS program list) [5].",
    "Gather: Medicare Advantage plans must follow the inpatient admission criteria in 42 CFR 412.3, including the two-midnight benchmark [22]. Plans should defer to the admitting physician's judgment [22].",
    "Submit: the PA request, then notice at admission: 24 hours at UnitedHealthcare, two business days at Aetna [24][48][49].",
    "Response: after notice, UnitedHealthcare decides within 1 business day of receiving complete clinical information [25]. From 2026, a Medicare Advantage plan may reopen an approved admission only for obvious error or fraud [23].",
    "Follow-up: concurrent review during the stay. Decisions during a stay can be appealed [23].",
    "Where a person decides: the admitting physician decides on admission. Review staff approve each clinical update. A person decides on peer-to-peer talks and appeals.",
  ],
});

// Path 6
pathCard({
  title: "Path 6: Post-acute transition",
  when: "At discharge planning, while the patient is still in the hospital. The move is to a SNF, inpatient rehab, long-term care hospital or home health.",
  agents: ["Checks the payer's post-acute rule", "Function and therapy notes", "Sends by the payer's channel", "Flags denials that break MA rules", "Tracks decision against discharge"],
  lanes: ["Physician", "Case manager and PA staff", "Payer"],
  boxes: [
    { id: "o", lane: 0, col: 0, text: "Plans the discharge", kind: "work" },
    { id: "d", lane: 0, col: 1, text: "Chooses the post-acute setting", kind: "person" },
    { id: "a", lane: 1, col: 2, text: "Approves the package", kind: "person" },
    { id: "p", lane: 2, col: 3, text: "Decides", kind: "payer" },
    { id: "f", lane: 1, col: 4, text: "Appeal or another setting", kind: "person" },
  ],
  flow: [["o", "d"], ["d", "a"], ["a", "p"], ["p", "f"]],
  pains: [
    "Medicare Advantage plans denied 12% of SNF requests; 95% of appealed denials were overturned [55]",
    "Nursing home residents were denied 40% of the time, against 11% for others [55]",
    "The patient waits in the hospital until the decision comes (KANINI analysis)",
  ],
  notes: [
    "Check: Original Medicare has no PA for SNF or LTCH stays; IRF and home health use pre-claim review in listed states [12][13]. Medicare Advantage plans may require PA, for example UnitedHealthcare for SNF, IRF and LTAC in certain plans [27].",
    "Response: if the physician orders a setting and the patient meets Medicare criteria, a Medicare Advantage plan cannot deny admission to that post-acute setting or redirect the care to a different setting [22]. The agent flags a denial that conflicts with that rule.",
    "Follow-up: a length-of-stay prediction alone must not be used to end post-acute care [22]. New enrollees get a 90-day transition period [21].",
    "Pain points 1 and 2 come from the OIG review of 19 Medicare Advantage plans, June 2024 (OEI-09-24-00331, highlights PDF) [55]. Of denials, 18% were appealed. OIG found the overturn rate indicates that some enrollees were initially denied medically necessary care. One contractor handled half of all requests and denied 14%, against 11% for plans reviewing in-house [55].",
    "Pain point 3: how long the patient waits is SME question 4.",
  ],
});

// ---------- lookup and payer tables ----------
s = pres.addSlide({ masterName: "KANINI_TITLE_ONLY" });
title(s, "Find the path from the setting, then the adapter from the payer");
{
  const hd = (t) => ({ text: t, options: { bold: true, fontFace: HEAD, color: "FFFFFF", fill: { color: INK } } });
  const look = [
    [hd("Setting and service"), hd("Path")],
    ["Emergency department: screening, stabilizing, admission to stabilize", "1, then 5 for the stay"],
    ["Office, clinic, hospital outpatient or surgery center: procedures, infused drugs, therapy, own imaging", "2"],
    ["Ordered from another organization: outside lab, freestanding imaging, DME", "3"],
    ["Scheduled non-emergency ambulance; home health without a hospital stay", "3"],
    ["Any prescriber: a drug filled at a pharmacy", "4"],
    ["Hospital inpatient: planned surgery or medical stay", "5"],
    ["Hospital inpatient: move to SNF, IRF, LTCH or home health", "6"],
    ["Specialty hospital", "2 or 5, by service"],
  ];
  s.addTable(look, {
    x: MX, y: 1.4, w: 5.6, colW: [4.2, 1.4], fontFace: BODY, fontSize: 14, color: INK,
    border: { type: "solid", color: RULE, pt: 0.75 }, valign: "middle", margin: [3, 6, 3, 6], objectName: "Lookup table",
  });
  const route = [
    [hd("Payer route"), hd("Channel"), hd("Decision clock")],
    ["ePA payers: Medicare Advantage; Medicaid and CHIP, fee-for-service and managed care; exchange plan issuers", "X12 278, portal or fax today; FHIR PA API from 1 January 2027", "72 hours expedited, 7 days standard; exchange plan issuers exempt"],
    ["Private payers: employer and commercial plans", "X12 278 by clearinghouse, portal, fax or phone", "ERISA plans: 72 hours urgent, 15 days standard"],
    ["Medicare and Medicaid: Original Medicare; each state's own process", "Original Medicare: esMD to the MAC. Medicaid: the state's channel", "Original Medicare: 7 days, 2 business days expedited"],
  ];
  s.addTable(route, {
    x: 6.6, y: 1.4, w: R - 6.6, colW: [2.3, 1.9, R - 6.6 - 4.2], fontFace: BODY, fontSize: 14, color: INK,
    border: { type: "solid", color: RULE, pt: 0.75 }, valign: "top", margin: [3, 6, 3, 6], objectName: "Payer and channel table",
  });
}
s.addNotes([
  "Left: the lookup from setting and service to path. Specialty hospitals follow path 2 or path 5 by service; no public source sets PA rules specific to them (SME question 9). Admission from the emergency department is path 1, then path 5 for the rest of the stay (KANINI analysis).",
  "Right: the payer route and channel decide the Submit adapter and the decision clock. They do not change the path.",
  "ePA payers: Medicare Advantage; Medicaid and CHIP, fee-for-service and managed care; QHP issuers on the federally facilitated exchanges [2]. Channel today X12 278, portal or fax [1]; FHIR PA API (CRD, DTR, PAS) from 1 January 2027 [2]. Clocks from 2026: 72 hours expedited, 7 calendar days standard; exchange plan issuers are exempt from these clocks [2].",
  "Private payers: X12 278 through a clearinghouse, portal, fax or phone [1]. No federal change. ERISA plans: 72 hours urgent, 15 days standard [47].",
  "Medicare and Medicaid: Original Medicare uses esMD to the MAC for its listed programs: 7 calendar days standard, 2 business days expedited [6][7]. State-run Medicaid and CHIP join the ePA payers from 2027.",
  "Drugs are outside CMS-0057-F on every route [1].",
].join("\n"));

// ---------- closing ----------
s = pres.addSlide({ masterName: "KANINI_END" });
s.addText("Thank you", { placeholder: "title" });
s.addText("KANINI Software Solutions", { placeholder: "contact" });
s.addNotes("Close by asking the client which paths carry most of their PA volume. The SME questions in PA_DECISION_MAP.md, section 8, list what still needs a person who does this work to confirm.");

(async () => {
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("Wrote " + OUT);
})();
