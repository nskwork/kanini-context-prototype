// Builds PA_PATH_MAP.pptx: "How prior authorization works today" (KANINI brand).
//
// Needs the KANINI brand kit (scripts/kanini_theme.js, scripts/apply_theme.js, assets/*.png)
// and pptxgenjs. Run:
//   KANINI_BRAND_DIR=/path/to/brand NODE_PATH=/path/to/node_modules node build_path_map.js [out.pptx]
//
// Current state only: who does each step today, the channel, the deadlines and the pain points.
// Proposals are kept apart in PA_PROPOSAL_NOTES.md and are not in this deck.
//
// Design rules used on every slide:
//   - the title carries the message; no caption lines;
//   - colour means one thing on every slide: Integrity Blue = the payer's review,
//     June bud = a person decides or signs, orange = a pain point;
//     grey outline = routine work done by people today;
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
const BLUE = BRAND.integrityBlue; // the payer's review
const BUD = BRAND.juneBud; // a person decides or signs
const PAIN = BRAND.orange; // pain points
const MIST = BRAND.mist;
const RULE = "D9DEE2";
const GREY = "A9B4BE";
const LINE = "8A96A0";
const CW = 13.333 - 2 * MX;
const R = MX + CW;

const pres = new pptxgen();
defineKaniniLayouts(pres);
pres.title = "How prior authorization works today";
pres.subject = "Prior authorization today by care setting and service: who does each step, the channel and the pain points";

// ---------- helpers ----------
const STYLE = {
  payer: { fill: BLUE, line: BLUE, color: "FFFFFF" },
  person: { fill: BUD, line: BUD, color: INK },
  work: { fill: "FFFFFF", line: GREY, color: INK },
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

// Colour key: one swatch and label per item.
const KEY = { payer: [BLUE, "Payer review"], person: [BUD, "Decides or signs"], pain: [PAIN, "Pain point"] };
function legendRows(s, x, y, rowH, kinds) {
  kinds.forEach((k, i) => legendItem(s, x, y + i * rowH, rowH, k));
}
function legendItem(s, x, y, rowH, k, w = 2.2) {
  const [fill, label] = KEY[k];
  s.addShape(k === "pain" ? pres.shapes.OVAL : pres.shapes.ROUNDED_RECTANGLE, {
    x, y: y + (rowH - 0.2) / 2, w: 0.2, h: 0.2, rectRadius: 0.03,
    fill: { color: fill }, line: { color: fill }, objectName: `Key ${label}`,
  });
  text(s, label, x + 0.3, y, w, rowH, { size: 12, name: `Key ${label} label` });
}

// ---------- cover ----------
let s = pres.addSlide({ masterName: "KANINI_COVER" });
s.addText("How prior authorization\nworks today", { placeholder: "title" });
s.addText("Six paths by setting and service: who does each step, the channel, and where it hurts", { x: MX, y: 5.82, w: 11, h: 0.4, fontFace: "Poppins Light", fontSize: 18, color: "FFFFFF", margin: 0, valign: "top", isTextBox: true, objectName: "Subtitle" });
s.addText("Prepared by NANDHU S K, status as of 4 December 2026", { placeholder: "meta" });
s.addNotes([
  "Purpose: a map of how prior authorization is done today, by setting, service and payer: who does each step, through which channel, and where it hurts.",
  "This deck describes the current state only. What could be built comes later, after this map is agreed.",
  "Every fact comes from PA_DECISION_MAP.md. Source numbers in these notes refer to its source list. Points marked KANINI analysis are reasoning, not sourced fact.",
].join("\n"));

// ---------- today in numbers ----------
s = pres.addSlide({ masterName: "KANINI_TITLE_ONLY" });
title(s, "PA today: high volume, not yet electronic, often overturned");
{
  const stats = [
    ["40", "PAs per physician each week", "AMA 2025 survey [58]"],
    ["13 hours", "of physician and staff time on PA each week", "AMA 2025 survey [58]"],
    ["40%", "of physicians employ staff who work only on PA", "AMA 2025 survey [58]"],
    ["40%", "of medical PA fully electronic, up from 31% in the 2023 index", "CAQH Index 2025 [62]"],
    ["53 million", "Medicare Advantage PA requests in 2024; 7.7% denied in full or in part", "KFF [67]"],
    ["80.7%", "of Medicare Advantage appeals overturned; only 11.5% of denials appealed", "KFF [67]"],
  ];
  const gw = 0.3, cw = (CW - 2 * gw) / 3, ch = 2.35, gy = 0.25;
  stats.forEach(([n, d, src], i) => {
    const x = MX + (i % 3) * (cw + gw), y = 1.5 + Math.floor(i / 3) * (ch + gy);
    s.addShape(pres.shapes.RECTANGLE, { x, y, w: cw, h: ch, fill: { color: MIST }, line: { type: "none" }, objectName: `Stat ${i + 1} card` });
    text(s, n, x + 0.3, y + 0.2, cw - 0.6, 0.75, { size: 36, bold: true, head: true, valign: "bottom", name: `Stat ${i + 1} number` });
    text(s, d, x + 0.3, y + 1.0, cw - 0.6, 0.85, { size: 16, valign: "top", name: `Stat ${i + 1} text` });
    text(s, src, x + 0.3, y + ch - 0.42, cw - 0.6, 0.3, { size: 12, color: BRAND.muted, name: `Stat ${i + 1} source` });
  });
}
s.addNotes([
  "Volume and time: physicians complete an average of 40 prior authorizations per week. PA consumes an average of 13 hours of physician and staff time each week, and two in five physicians (40%) employ staff dedicated exclusively to PA tasks. Source: 2025 AMA Prior Authorization Physician Survey, 1,000 physicians, press release of 13 May 2026 [58].",
  "Channel: electronic adoption for medical PA rose from 31% in the 2023 CAQH Index to 40% in the 2025 Index [62]. So about 60% is still done by phone, fax, portal or other partly manual means (KANINI analysis; the CAQH definitions were not verified on the page read).",
  "Medicare Advantage, 2024: nearly 53 million PA requests; 4.1 million (7.7%) denied in full or in part; 11.5% of denials appealed; 80.7% of appeals partly or fully overturned [67].",
  "Delay example, not on the slide: at one orthopedic specialty hospital it took 11 days on average from order to scheduling because of PA [61].",
].join("\n"));

// ---------- hub ----------
s = pres.addSlide({ masterName: "KANINI_TITLE_ONLY" });
title(s, "Six paths, one five-step spine, and Gather hurts most");
{
  // Emergency gate
  box(s, "Start", MX, 1.5, 2.3, 0.6, "Order, booking or arrival", null, "work", { size: 13 });
  arrow(s, MX + 2.3, 1.8, 3.2, 1.8, { name: "Start to gate" });
  box(s, "Emergency gate", 3.2, 1.42, 2.4, 0.76, "Emergency?", null, "work", { shape: pres.shapes.DIAMOND, size: 12, margin: 0 });
  arrow(s, 5.6, 1.8, 6.0, 1.8, { name: "Yes arrow" });
  text(s, "Yes", 5.6, 1.5, 0.4, 0.26, { size: 12, align: "center", name: "Yes label" });
  box(s, "Path 1 tile", 6.0, 1.47, R - 6.0, 0.66, "1  Emergency and post-stabilization", "No PA to screen and stabilize; notify the plan after admission", "work", { align: "left", margin: 8 });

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
  text(s, "Every path runs the same five steps today", MX + 0.2, py + 0.06, 6, 0.32, { size: 14, bold: true, head: true, name: "Spine heading" });
  legendItem(s, 7.4, py + 0.06, 0.32, "payer", 1.4);
  legendItem(s, 9.0, py + 0.06, 0.32, "person", 1.7);
  legendItem(s, 11.0, py + 0.06, 0.32, "pain", 1.3);
  const ix = MX + 0.2, iw = CW - 0.4, gap = 0.2, cw = (iw - 4 * gap) / 5;
  const cx = (i) => ix + i * (cw + gap);
  const steps = [
    ["Check", "Is PA needed?"],
    ["Gather", "Biggest pain point: same case, different documents per payer"],
    ["Submit", "By the payer's channel"],
    ["Response", "Approve, deny or ask for more"],
    ["Follow-up", "Confirm, track, appeal"],
  ];
  steps.forEach(([t, d], i) => {
    const g = i === 1;
    box(s, `Step ${t}`, cx(i), g ? 4.24 : 4.33, cw, g ? 0.9 : 0.72, t, d, "work", { size: 14, line: g ? PAIN : GREY, lineWidth: g ? 3.5 : 1.25 });
    if (i < 4) arrow(s, cx(i) + cw, 4.7, cx(i + 1), 4.7, { name: `Step arrow ${i + 1}` });
  });
  const who = [
    "Office or hospital access staff check the payer's list",
    "Office staff collect this payer's documents",
    "Office, hospital or supplier staff send it",
    "The payer's reviewer decides",
    "Staff confirm and track deadlines",
  ];
  who.forEach((t, i) => box(s, `Who ${steps[i][0]}`, cx(i), 5.2, cw, 0.62, t, null, i === 3 ? "payer" : "work", { plain: true, size: 12 }));
  box(s, "Person Gather", cx(1), 5.9, cw, 0.32, "The clinician signs", null, "person", { plain: true, size: 12 });
  box(s, "Person Follow-up", cx(4), 5.9, cw, 0.32, "Peer-to-peer and appeal", null, "person", { plain: true, size: 12 });
  box(s, "Channel bar", ix, 6.29, iw, 0.5, "Channels today:  portal, fax, phone, X12 278;  esMD for Original Medicare (its outpatient program also takes fax, mail or the MAC's portal);  SCRIPT ePA, web portal, phone or fax for pharmacy drugs.  FHIR PA API required from 1 January 2027 for plans under CMS-0057-F", null, "work", { plain: true, size: 12 });
}
s.addNotes([
  "How to read the hub. First the emergency gate: emergency screening and stabilization never need PA, so emergencies take path 1 [30][31][33][36][40]. Everything else falls into one of five paths by setting and service.",
  "Why six paths: only four things change the flow today. Clinical timing (an emergency, or an inpatient stay with review during the stay), the benefit (pharmacy drugs run on their own ePA standard), who holds the PA (the ordering clinician is not the organization that performs and bills), and a discharge dependency (a post-acute transfer). Payer route, channel, specialty hospital and the specific service change only a detail inside a step (KANINI analysis).",
  "Path tests: scheduled non-emergency ambulance sits in path 3, because Medicare's program applies to the ambulance supplier [8]. DME is path 3: the requester is the entity who will submit the claim [57]. Freestanding imaging is path 3: at UnitedHealthcare the ordering office requests and the center confirms before the scan [56]. Specialty hospitals are not a path.",
  "Who does it today: physician office staff start most requests; at one health system, health plans require that physicians initiate authorization requests for hospital-scheduled services [59]. 40% of physicians employ staff who work only on PA [58]. At several health systems, central pre-registration or financial clearance staff call the payer to confirm the authorization the office started, checking dates and codes [60][80]. Suppliers request for Medicare DME [57] and ambulance [8].",
  "Gather hurts most: the same case needs different documents for different payers. For example, IV iron needs trials of two preferred irons for one plan, post-infusion lab results for another, and a prescriber statement for a third (PAYER_DOCUMENTATION.md, sections 1 and 4.3). The Reference tab of the dashboard shows four worked examples side by side.",
  "Payer review: in Medicare Advantage, an adverse medical-necessity decision must be reviewed by a physician or other appropriate health care professional before it is issued [69].",
  "Channels: portal, fax, X12 278 or phone [1]; phone is still the most common channel for medical services [15]; esMD for Original Medicare listed services [6][7], and for its hospital outpatient program also fax, mail or the MAC's portal [89]; NCPDP SCRIPT ePA in the EHR, a web ePA portal run by an ePA vendor, phone or fax for pharmacy drugs [65][66][86][87]; FHIR PA API required from 1 January 2027 for Medicare Advantage, Medicaid and CHIP, and exchange plan issuers [2].",
].join("\n"));

// ---------- same case, different payers ----------
s = pres.addSlide({ masterName: "KANINI_TITLE_ONLY" });
title(s, "Same case, different payers: IV iron needs different evidence");
{
  const hd = (t) => ({ text: t, options: { bold: true, fontFace: HEAD, color: "FFFFFF", fill: { color: INK } } });
  const b = (t) => ({ text: t, options: { bold: true } });
  const t = [
    [hd(""), hd("Original Medicare"), hd("UnitedHealthcare Medicare Advantage"), hd("UnitedHealthcare commercial"), hd("Cigna commercial")],
    [b("PA needed"), "No", "Yes, for non-preferred products", "Yes", "Yes"],
    [b("What must be shown"), "No PA; the NCD covers dialysis patients on an ESA", "At least 3 weeks on two preferred IV irons with minimal response", "Oral iron failed, then labs showing two IV irons failed, taken 4 to 12 weeks after the last dose", "Oral iron tried and, per the prescriber, did not work or was not tolerated"],
    [b("Labs"), "None stated", "Not stated", "Ferritin under 30 ng/mL or TSAT under 20% (other limits for kidney and heart failure)", "None in the criteria"],
    [b("Other"), "", "A paid claim in the past 365 days counts", "Prescriber statement that it is expected to be better", "Kidney disease: a kidney or blood specialist prescribes"],
  ];
  s.addTable(t, {
    x: MX, y: 1.4, w: CW, colW: [1.9, 1.9, 2.8, 2.8, CW - 9.4], fontFace: BODY, fontSize: 13, color: INK,
    border: { type: "solid", color: RULE, pt: 0.75 }, valign: "top", margin: [5, 8, 5, 8], objectName: "IV iron table",
  });
  const y = 5.45;
  s.addShape(pres.shapes.RECTANGLE, { x: MX, y, w: CW, h: 1.25, fill: { color: MIST }, line: { type: "none" }, objectName: "Where evidence sits panel" });
  s.addText([
    { text: "Where the evidence sits today", options: { fontFace: HEAD, bold: true, breakLine: true } },
    { text: "Usually structured: ferritin, TSAT and hemoglobin with dates, diagnosis codes, medication administration records, dialysis status.", options: { breakLine: true } },
    { text: "Usually free text: oral iron intolerance or failure, \"minimal clinical response\", the prescriber's statement, the specialist consultation.", options: {} },
  ], { x: MX + 0.25, y: y + 0.1, w: CW - 0.5, h: 1.05, fontFace: BODY, fontSize: 13, color: INK, valign: "top", margin: 0, isTextBox: true, objectName: "Where evidence sits text" });
}
s.addNotes([
  "This is the core problem: the same case needs different documents for different payers. Worked example from PAYER_DOCUMENTATION.md, section 4.3: IV iron, Injectafer (HCPCS J1439). Source numbers here are from PAYER_DOCUMENTATION.md's own list.",
  "Original Medicare: no PA; NCD 110.10 covers IV iron for dialysis patients on an ESA; no LCD for J1439 was verified (PAYER_DOCUMENTATION.md source 17).",
  "UnitedHealthcare Medicare Advantage: PA for non-preferred products, approval lasts 12 months. Step therapy: a trial of at least 3 weeks of therapy to at least two of the preferred IV iron therapies, each resulting in minimal clinical response; or contraindication or intolerance to two; or continuation of prior therapy within the past 365 days. A paid claim within the past 365 days counts as current therapy (source 18).",
  "UnitedHealthcare commercial: oral iron failure first, then laboratory values demonstrating treatment failure to at least two IV irons, taken within 4 to 12 weeks after the last dose. Iron deficiency defined as serum ferritin under 30 ng/mL or TSAT under 20%, with other limits for CKD and heart failure. A prescriber attestation that Injectafer would be expected to be superior (source 19).",
  "Cigna commercial: PA required. For iron deficiency anemia (other), oral iron tried and, according to the prescriber, ineffective or intolerable; no IV step for that indication. CKD: prescribed by or with a nephrologist or hematologist (source 20).",
  "Where the evidence sits: from PAYER_DOCUMENTATION.md, section 4.5. The split into structured and free text is KANINI analysis.",
  "The dashboard's Reference tab shows three more worked examples side by side: lumbar MRI, lumbar fusion and BRCA testing.",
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

  // Colour key in the corner
  legendRows(s, MX, 1.97, 0.27, ["payer", "person", "pain"]);

  // Who does each step today
  cfg.who.forEach((t, i) => box(s, `Who ${STEPS[i]}`, colX(i), 1.97, COLW, 0.82, t, null, i === 3 ? "payer" : "work", { plain: true, size: t.length > 52 ? 11 : 12 }));

  // Step spine
  STEPS.forEach((t, i) => {
    box(s, `Step ${t}`, colX(i), 2.87, COLW, 0.3, `${i + 1}  ${t}`, null, "work", { size: 13, fill: MIST, line: MIST });
    if (i < 4) arrow(s, colX(i) + COLW, 3.02, colX(i + 1), 3.02, { name: `Spine arrow ${i + 1}` });
  });

  // Lanes
  const top = 3.25, bottom = 5.47, n = cfg.lanes.length, lh = (bottom - top) / n;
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
  who: ["Hospital staff; which team is a question for the expert", "The clinician confirms the summary", "Hospital staff send the notice and requests", "Payer reviewer: answer within 1 hour", "Hospital staff track the notice deadline"],
  lanes: ["Treating clinician", "Hospital staff", "Payer reviewer"],
  boxes: [
    { id: "t", lane: 0, col: 0, text: "Screening and stabilizing", kind: "work" },
    { id: "d", lane: 0, col: 1, text: "Decides the patient is stable", kind: "person" },
    { id: "n", lane: 1, col: 2, text: "Notifies the plan; asks for approval", kind: "work" },
    { id: "p", lane: 2, col: 3, text: "Answers in 1 hour, or the plan pays", kind: "payer" },
    { id: "u", lane: 1, col: 4, text: "Continued-stay review", kind: "work" },
  ],
  flow: [["t", "d"], ["d", "n"], ["n", "p"], ["p", "u"]],
  pains: [
    "Notice deadlines differ by payer: 24 hours at one, two business days at another [24][48]",
    "Post-stabilization rules differ by payer type: a 1-hour pre-approval rule in MA and Medicaid managed care [34][37]",
    "Staff must judge when PA rules start again",
  ],
  notes: [
    "When PA happens: never for emergency screening and stabilization [30][31][33][36][40]. The hospital may contact the plan once screening is done and stabilizing treatment has started [31][32]. After admission, payer contracts require notice [24][48]. For Medicare Advantage and Medicaid managed care, care after stabilization needs pre-approval, under a 1-hour rule [34][37]. Later care follows normal PA rules [35] and joins path 2, 3 or 5.",
    "Who does it today: the treating physician decides when the patient is stable, and that decision binds the plan [34][37]. Which hospital team sends the notice and the post-stabilization request is a question for the expert (SME questions 1 and 2).",
    "Submit: the admission notice goes by the payer's channel, for example portal or electronic transaction [24].",
    "Response: the plan must answer a post-stabilization request within 1 hour, or it pays for care given to keep the patient stable [34]. The plan's duty ends at takeover, transfer, agreement or discharge [34].",
    "Pain point 2 in full: for private plans, out-of-network care stays emergency care until notice and consent conditions are met [41][43].",
    "Pain point 3 is KANINI analysis, not a sourced fact.",
    "Original Medicare has no PA program that covers emergency services [5][11]. Section 7 of PA_DECISION_MAP.md gives the full rules.",
  ],
});

// Path 2
pathCard({
  title: "Path 2: Scheduled outpatient, clinic and infusion",
  when: "At order entry or at scheduling, before the service [15]. Physician office staff start the request, also for many hospital-scheduled services [59].",
  who: ["Office staff check the payer's PA list", "Office staff collect; the clinician signs", "Office staff: portal, fax, X12 278 or phone", "ePA payers: 7 calendar days or 72 hours (not exchange plans)", "Access staff confirm; clinician appeals"],
  lanes: ["Ordering clinician", "Physician office staff", "Hospital or center staff", "Payer reviewer"],
  boxes: [
    { id: "o", lane: 0, col: 0, text: "Orders or books", kind: "work" },
    { id: "s", lane: 0, col: 1, text: "Signs the clinical answers", kind: "person" },
    { id: "c", lane: 1, col: 1, text: "Collects this payer's documents", kind: "work" },
    { id: "sb", lane: 1, col: 2, text: "Submits the request", kind: "work" },
    { id: "r", lane: 3, col: 3, text: "Reviews and decides", kind: "payer" },
    { id: "cf", lane: 2, col: 4, text: "Confirms PA before the service", kind: "work" },
  ],
  flow: [["o", "c"], ["c", "s"], ["s", "sb"], ["sb", "r"], ["r", "cf"]],
  pains: [
    "Hard to know if PA is needed: 63% of physicians say so for drugs, 62% for medical services [15]",
    "The same procedure can need PA in one setting and not another [17]",
    "Each payer asks for different evidence for the same drug, for example IV iron (slide 4)",
  ],
  notes: [
    "Examples: a procedure in the office, a hospital outpatient department or a surgery center; an infused or injected drug on the medical benefit; therapy.",
    "Who does it today: physician office staff. 40% of physicians employ staff who work only on PA [58]. At one health system, the majority of scheduled patients are scheduled by their physician offices, and health plans require that physicians initiate authorization requests; this is not the hospital access center's role [59]. At one health system, a central pre-registration and financial clearance team calls insurers to confirm the authorization the physician office started, checking dates of service and codes [60]; at another, pre-registration verifies required authorizations after scheduling and follows up with the office for pending ones [80]. Who submits for surgery center cases is SME question 5.",
    "Check: Aetna reviews some procedures in an outpatient hospital setting but not in a surgery center or office [17].",
    "Gather: the payer's evidence list for this service. For drugs, step therapy records [28].",
    "Submit: portal, fax, X12 278 or phone [1]. Original Medicare listed procedures go through esMD [6].",
    "Response: 7 calendar days, or 72 hours if expedited, for the payers under CMS-0057-F from 2026 [2][3]. Original Medicare outpatient list: 7 calendar days, or 2 business days if expedited [6].",
    "Follow-up: under Original Medicare, the tracking number must reach the hospital's claim (partly verified). Peer-to-peer talks and appeals after a denial.",
    "Delay: at one orthopedic specialty hospital it took 11 days on average from order to scheduling because of PA [61] (sponsored content).",
    "Pain points 1 to 3 are from PA_DECISION_MAP.md path 2; pain point 3 is from PAYER_DOCUMENTATION.md, section 4.3 (see slide 4).",
    "Fourth pain point, not on the slide: if the surgeon finds and treats more than was approved, the new procedure codes are not on the approval, and the claim is at risk of denial [79]. If the patient is admitted after the procedure, the case moves to path 5 (next slides).",
    "Submit, Original Medicare hospital outpatient program: requests go to the MAC by fax, mail, esMD or the MAC's portal [89].",
    "Pain point 1 in full: phone is still the most common channel for medical services [15].",
  ],
});

// Path 3
pathCard({
  title: "Path 3: Split ownership",
  when: "At order entry by the ordering clinician, or by the supplier before it delivers. The performing organization must know the PA is in place before the service.",
  who: ["Office or supplier staff: who must request?", "Office staff collect; the clinician signs", "Ordering office or supplier, by payer", "Payer reviewer tells the requester", "Supplier, lab or center confirms"],
  lanes: ["Ordering clinician", "Physician office staff", "Supplier or lab staff", "Payer reviewer"],
  boxes: [
    { id: "o", lane: 0, col: 0, text: "Orders", kind: "work" },
    { id: "s", lane: 0, col: 1, text: "Signs the clinical answers", kind: "person" },
    { id: "so", lane: 1, col: 2, text: "Submits: UHC imaging", kind: "work" },
    { id: "ss", lane: 2, col: 2, text: "Submits: Medicare DME, ambulance", kind: "work" },
    { id: "r", lane: 3, col: 3, text: "Reviews and decides", kind: "payer" },
    { id: "cf", lane: 2, col: 4, text: "Confirms PA, then goes ahead", kind: "person" },
  ],
  flow: [["o", "s"], ["s", "so"], ["s", "ss"], ["so", "r"], ["ss", "r"], ["r", "cf"]],
  pains: [
    "Who submits differs: the supplier for Medicare DME [57], the ordering office for UnitedHealthcare imaging [56]",
    "Key evidence for genetic tests, such as a family pedigree, sits in notes",
    "The performing organization needs the approval but did not request it",
  ],
  notes: [
    "Examples: an outside lab or genetic test, a freestanding imaging center, equipment from a DME supplier, scheduled non-emergency ambulance, and home health started without a hospital stay.",
    "Who does it today: under Medicare, the DME supplier requests, as the entity who will submit the claim for payment [57]; ambulance suppliers request under the ambulance program [8]. At UnitedHealthcare, the ordering office requests imaging, and the center must confirm PA is complete before the scan [56]. Other payers were not checked (SME question 12). For genetic tests, who submits is SME question 6.",
    "Check: UnitedHealthcare requires labs to register tests in its Genetic Test Registry [18]. Some plans hand lab and imaging review to benefit managers [19][20].",
    "Home health from the community: in the Review Choice Demonstration, the agency chooses pre-claim review or postpayment review [13].",
    "Labs: one plan's lab program puts a duty on the performing lab to confirm the ordering physician got PA (partly verified).",
    "Pain point 2: PAYER_DOCUMENTATION.md, section 4.4. Pain point 3 is KANINI analysis, not a sourced fact.",
  ],
});

// Path 4
pathCard({
  title: "Path 4: Pharmacy-benefit drugs",
  when: "At prescribing, or when the pharmacy claim rejects with code 75, \"Prior Authorization Required\" [65]. The prescriber submits by SCRIPT ePA, a web ePA portal, phone or fax [65][66][86][87].",
  who: ["Prescriber checks; pharmacist sees code 75", "Office staff collect; the prescriber signs", "Prescriber: SCRIPT ePA, portal, phone or fax", "Payer or PBM reviewer", "Prescriber appeals; pharmacist fills"],
  lanes: ["Prescriber and office staff", "Pharmacist", "Payer or PBM reviewer"],
  boxes: [
    { id: "rx", lane: 0, col: 0, text: "Prescribes", kind: "work" },
    { id: "rj", lane: 1, col: 0, text: "Claim rejects: code 75", kind: "work" },
    { id: "s", lane: 0, col: 1, text: "Signs", kind: "person" },
    { id: "pa", lane: 0, col: 2, text: "Sends ePA, portal or fax", kind: "work" },
    { id: "r", lane: 2, col: 3, text: "Reviews and decides", kind: "payer" },
    { id: "fl", lane: 1, col: 4, text: "Fills", kind: "work" },
  ],
  flow: [["rx", "rj"], ["rj", "s"], ["s", "pa"], ["pa", "r"], ["r", "fl"]],
  pains: [
    "Only 24% of physicians say their EHR offers ePA for prescription drugs [15]",
    "27% say the drug PA information in their EHR is rarely or never accurate [15]",
    "Drugs are outside the federal ePA rule; the rule to add them is only proposed [1][4]",
  ],
  notes: [
    "A drug the patient fills at a retail or mail pharmacy. The plan or its pharmacy benefit manager reviews it.",
    "Who does it today: if PA is required, the prescriber prepares and submits the request to the payer in NCPDP SCRIPT; the payer reviews and decides to approve, deny, or ask for more information [66]. In the CMS reference tool for one Medicare pharmacy program, reject code 75 means Prior Authorization Required, and the pharmacy is told to initiate prior authorization with the prescriber via ePA or fax [65].",
    "Submit: Part D has required support for SCRIPT ePA since 2022 [29] (partly verified). Pharmacy PA can also go through web ePA portals run by ePA vendors, or the plan's or PBM's own portal, and by phone [86][87].",
    "CMS-0057-F excludes all drugs [1]. CMS-0062-P proposes NCPDP SCRIPT for pharmacy-benefit drugs from 1 October 2027; it is still proposed [4][54].",
  ],
});

// Path 5
pathCard({
  title: "Path 5: Elective inpatient admission with concurrent review",
  when: "Before admission (PA), at admission (notice), and during the stay (concurrent review, with clinical updates to the plan).",
  who: ["Office or access staff: question for the expert", "Staff collect; the physician decides", "Office requests; hospital sends notice", "Payer reviewer: 1 business day after notice (UHC)", "Hospital staff send updates (UM or case management at one plan)"],
  lanes: ["Admitting physician", "Physician office staff", "Hospital staff", "Payer reviewer"],
  boxes: [
    { id: "pl", lane: 0, col: 0, text: "Plans the admission", kind: "work" },
    { id: "d", lane: 0, col: 1, text: "Decides on admission", kind: "person" },
    { id: "rq", lane: 1, col: 2, text: "Requests PA", kind: "work" },
    { id: "r", lane: 3, col: 3, text: "Decides; asks for updates", kind: "payer" },
    { id: "cu", lane: 2, col: 4, text: "Notice, then updates on review dates", kind: "work" },
  ],
  flow: [["pl", "d"], ["d", "rq"], ["rq", "r"], ["r", "cu"]],
  pains: [
    "PA and notice run on different clocks, and the notice deadline differs by payer [24][25][48]",
    "Late notice reduces payment under some contracts [24]",
    "The plan sets the review dates and asks for updates on each one; at one plan the next date never passes the expected discharge [81]",
  ],
  notes: [
    "Who does it today: which team requests the PA and which sends the notice and clinical updates is a question for the expert (SME questions 1 and 2). Hospitals must also run their own utilization review plan for Medicare and Medicaid patients, through a committee of two or more practitioners [63]; this is separate from the payer's concurrent review (KANINI analysis).",
    "Check: Aetna lists inpatient stays (except hospice) [17]. Original Medicare has no PA for admission (inferred from the CMS program list) [5].",
    "Gather: Medicare Advantage plans must follow the inpatient admission criteria in 42 CFR 412.3, including the two-midnight benchmark [22]. Plans should defer to the admitting physician's judgment [22].",
    "Submit: the PA request, then notice at admission: 24 hours at UnitedHealthcare, two business days at Aetna [24][48][49].",
    "Response: after notice, UnitedHealthcare decides within 1 business day of receiving complete clinical information [25]. From 2026, a Medicare Advantage plan may reopen an approved admission only for obvious error or fraud [23].",
    "Follow-up: concurrent review during the stay. At one Medicaid managed care plan, the plan reviews the continued stay against national criteria, sets the next review date, and on that date asks the hospital's utilization or case management department for clinical information by phone, fax, e-mail or on site [68][81]. How often other payers ask is SME question 2. Decisions during a stay can be appealed [23]. An approval made before or during the stay cannot later be denied for lack of medical necessity in Medicare Advantage [71].",
  ],
});

// Path 6
pathCard({
  title: "Path 6: Post-acute transition",
  when: "At discharge planning, while the patient is still in the hospital. Discharge planning must be timely, to avoid unnecessary delays in discharge [64].",
  who: ["Case manager checks the plan's rules", "Hospital staff; the physician chooses", "Hospital or receiving facility, by payer", "Payer reviewer", "Case manager: appeal or other setting"],
  lanes: ["Physician", "Case manager", "Receiving facility", "Payer reviewer"],
  boxes: [
    { id: "ch", lane: 0, col: 0, text: "Chooses the post-acute setting", kind: "person" },
    { id: "dp", lane: 1, col: 1, text: "Plans the discharge", kind: "work" },
    { id: "sb", lane: 1, col: 2, text: "Submits (or the facility does)", kind: "work" },
    { id: "r", lane: 3, col: 3, text: "Reviews and decides", kind: "payer" },
    { id: "ac", lane: 2, col: 4, text: "Accepts the patient", kind: "work" },
  ],
  flow: [["ch", "dp"], ["dp", "sb"], ["sb", "r"], ["r", "ac"]],
  pains: [
    "Medicare Advantage plans denied 12% of SNF requests; 95% of appealed denials were overturned [55]",
    "Nursing home residents were denied 40% of the time, against 11% for others [55]",
    "The patient waits in the hospital until the decision comes",
  ],
  notes: [
    "Who does it today: the physician chooses the post-acute setting. Under Medicare's hospital rules, the discharge planning evaluation must be made on a timely basis so that post-hospital arrangements are made before discharge and unnecessary delays are avoided [64]. Who submits depends on the payer: UnitedHealthcare accepts the request from the discharging hospital or the SNF [85]; for Medicaid nursing facility stays in North Carolina, and Medicare skilled stays in one Ohio program, the nursing facility submits [83][84]. Which party submits at the client's payers is still SME question 4.",
    "Check: Original Medicare has no PA for SNF or LTCH stays; IRF and home health use pre-claim review in listed states [12][13]. Medicare Advantage plans may require PA, for example UnitedHealthcare for SNF, IRF and LTAC in certain plans [27].",
    "Response: if the physician orders a setting and the patient meets Medicare criteria, a Medicare Advantage plan cannot deny admission to that post-acute setting or redirect the care to a different setting [22].",
    "Follow-up: a length-of-stay prediction alone must not be used to end post-acute care [22]. New enrollees get a 90-day transition period [21].",
    "Pain points 1 and 2 come from the OIG review of 19 Medicare Advantage plans, June 2024 (OEI-09-24-00331, highlights PDF) [55]. Of denials, 18% were appealed. One contractor handled half of all requests and denied 14%, against 11% for plans reviewing in-house [55].",
    "Pain point 3 is KANINI analysis; how long the patient waits is SME question 4.",
  ],
});

// ---------- cases that cross paths ----------
s = pres.addSlide({ masterName: "KANINI_TITLE_ONLY" });
title(s, "Three cases that cross paths");
{
  const cards = [
    ["Surgery that ends in an admission", "Path 2, then path 5", [
      "Payers treat it as an admission that needs notice",
      "Deadlines differ: 24 hours, 48 hours, or 6 p.m. the next business day",
      "Notice by portal, X12 278N, phone or fax",
      "Extra work done in surgery is not on the original approval",
    ]],
    ["Observation is not admission", "Outpatient status", [
      "Observation is a hospital outpatient status",
      "After 24 hours, Medicare patients must get the observation notice, within 36 hours",
      "Medicare Advantage plans must use Medicare's inpatient rules, including two midnights",
      "One state's Medicaid plans: notice within one business day of the admit order",
    ]],
    ["Long-term care is not post-acute care", "Not a hospital PA path", [
      "A skilled stay after a hospital stay follows path 6",
      "Long-term nursing home care paid by Medicaid needs a state-defined level of care",
      "North Carolina: the facility submits, the plan approves the level of care",
      "When Medicare stops paying, the facility moves to the Medicaid process",
    ]],
  ];
  const gw = 0.3, cw = (CW - 2 * gw) / 3, y0 = 1.45, ch = 5.35;
  cards.forEach(([h, chip, items], i) => {
    const x = MX + i * (cw + gw);
    s.addShape(pres.shapes.RECTANGLE, { x, y: y0, w: cw, h: ch, fill: { color: MIST }, line: { type: "none" }, objectName: `Cross ${i + 1} card` });
    text(s, h, x + 0.25, y0 + 0.2, cw - 0.5, 0.75, { size: 18, bold: true, head: true, valign: "top", name: `Cross ${i + 1} heading` });
    box(s, `Cross ${i + 1} chip`, x + 0.25, y0 + 1.0, 2.6, 0.38, chip, null, i === 2 ? "work" : "payer", { plain: true, size: 13, fill: i === 2 ? "FFFFFF" : BLUE });
    s.addText(items.map((t, k) => ({ text: t, options: { bullet: true, breakLine: k < items.length - 1, paraSpaceAfter: 10 } })), {
      x: x + 0.25, y: y0 + 1.6, w: cw - 0.5, h: ch - 1.8, fontFace: BODY, fontSize: 15, color: INK, valign: "top", margin: 0, isTextBox: true, objectName: `Cross ${i + 1} points`,
    });
  });
}
s.addNotes([
  "These are the cases from the acute care question: an outpatient surgery that ends in an admission, observation, and long-term care. None of them is a separate path. They move a case between paths, or out of hospital PA work.",
  "Surgery that ends in an admission: UnitedHealthcare Community Plan of Indiana listed admissions following outpatient surgery and admissions following observation among the admissions that need notice within 24 hours (2021) [76]; in 2025 the same plan asked general acute care facilities to notify it within 48 hours, by X12 278N, its online tool, phone or fax [77]. Peoples Health asks hospitals to notify it by 6 p.m. on the next business day of a level of care change, including a move from an outpatient procedure to an inpatient or observation stay [78]. If the surgeon does more than was approved, the new codes are not on the approval, and the claim is at risk [79]. The case follows path 2 up to the procedure and path 5 for the rest of the stay (KANINI analysis).",
  "Observation: hospitals must give Medicare patients, including Medicare Advantage enrollees, the Medicare Outpatient Observation Notice (MOON) [73] when observation runs more than 24 hours, no later than 36 hours after it starts [74]. Medicare Advantage plans must follow the inpatient admission criteria in 42 CFR 412.3 and the inpatient-only list [70][72]. At one group of Louisiana Medicaid plans, observation up to 48 hours needs no notice or authorization, longer needs authorization, and a change to inpatient needs notice within one business day of the order to admit [75]. Which criteria hospitals and payers use for status, and how disputes are handled, is SME question 3.",
  "Long-term care: Medicaid lists skilled care, rehabilitation and long-term care as nursing facility services, and many nursing homes are also Medicare SNFs [82]. Need for nursing facility services is defined by states through level of care criteria [82]. Under North Carolina Medicaid managed care, the nursing facility submits the PA, the health plan approves the level of care, and the county Department of Social Services decides financial eligibility [83]. In one Ohio program, level of care does not apply while Medicare pays for a skilled stay; when the payer switches to Medicaid, the facility follows the Medicaid process [84].",
].join("\n"));

// ---------- lookup ----------
s = pres.addSlide({ masterName: "KANINI_TITLE_ONLY" });
title(s, "Find the path from the care setting and the service");
{
  const hd = (t) => ({ text: t, options: { bold: true, fontFace: HEAD, color: "FFFFFF", fill: { color: INK } } });
  const look = [
    [hd("Care setting"), hd("Service"), hd("Path")],
    ["Emergency department", "Screening, stabilizing, admission to stabilize", "1, then 5 for the stay"],
    ["Office or clinic", "Procedure, infused or injected drug, own imaging", "2"],
    ["Hospital outpatient or surgery center", "Scheduled procedure, infusion or therapy", "2"],
    ["Hospital outpatient or surgery center", "Procedure that ends in an admission", "2, then 5"],
    ["Office or clinic", "Outside lab or genetic test, freestanding imaging, DME", "3"],
    ["Ambulance supplier or home health agency", "Scheduled non-emergency ambulance; home health without a stay", "3"],
    ["Any prescriber", "A drug filled at a pharmacy", "4"],
    ["Hospital", "Planned surgery or medical stay", "5"],
    ["Hospital", "Observation stay", "Outpatient; notice if admitted"],
    ["Hospital", "Move to SNF, IRF, LTCH or home health", "6"],
    ["Nursing facility", "Long-term stay paid by Medicaid", "State level of care"],
    ["Specialty hospital", "Any", "2 or 5, by service"],
  ];
  s.addTable(look, {
    x: MX, y: 1.4, w: CW, colW: [3.6, CW - 3.6 - 3.0, 3.0], fontFace: BODY, fontSize: 14, color: INK, rowH: 0.38,
    border: { type: "solid", color: RULE, pt: 0.75 }, valign: "middle", margin: [2, 8, 2, 8], objectName: "Lookup table",
  });
}
s.addNotes([
  "The lookup from setting and service to path (PA_DECISION_MAP.md, section 4). Specialty hospitals follow path 2 or path 5 by service; no public source sets PA rules specific to them (SME question 9). Admission from the emergency department is path 1, then path 5 for the rest of the stay (KANINI analysis).",
  "Procedure that ends in an admission, observation, and long-term care: see the previous slide and section 2.5 and 2.6 of PA_DECISION_MAP.md.",
  "Path 3 rows: the ambulance supplier requests under Medicare's program [8]; the DME supplier is the requester [57]; at UnitedHealthcare the ordering office requests imaging and the center confirms [56].",
].join("\n"));

// ---------- payer route ----------
s = pres.addSlide({ masterName: "KANINI_TITLE_ONLY" });
title(s, "The payer changes the channel and the clock, not the path");
{
  const hd = (t) => ({ text: t, options: { bold: true, fontFace: HEAD, color: "FFFFFF", fill: { color: INK } } });
  const route = [
    [hd("Payer route"), hd("Channel today"), hd("From 2027"), hd("Decision clock")],
    ["Federal ePA rule payers: Medicare Advantage, Medicaid and CHIP (fee-for-service and managed care), exchange plans", "X12 278, portal or fax", "FHIR PA API from 1 January 2027", "72 hours expedited, 7 calendar days standard; exchange plans exempt"],
    ["Private payers: employer and commercial plans", "X12 278 by clearinghouse, portal, fax or phone", "No federal change", "ERISA plans: 72 hours urgent, 15 days standard"],
    ["Original Medicare", "esMD to the MAC; outpatient program also fax, mail or MAC portal", "No change", "7 calendar days standard, 2 business days expedited"],
  ];
  s.addTable(route, {
    x: MX, y: 1.4, w: CW, colW: [3.3, 3.1, 2.4, CW - 8.8], fontFace: BODY, fontSize: 13, color: INK,
    border: { type: "solid", color: RULE, pt: 0.75 }, valign: "top", margin: [4, 8, 4, 8], objectName: "Payer and channel table",
  });
  const y = 4.3;
  s.addShape(pres.shapes.RECTANGLE, { x: MX, y, w: CW, h: 1.75, fill: { color: MIST }, line: { type: "none" }, objectName: "More information panel" });
  s.addText([
    { text: "When the payer needs more information, the clock can stretch. ", options: { fontFace: HEAD, bold: true, breakLine: true } },
    { text: "Medicaid managed care plans may add up to 14 calendar days. Medicare Advantage plans may add up to 14 calendar days only when the enrollee asks, when out-of-network evidence could change a denial, or in extraordinary circumstances. For standard (non-urgent) requests, employer plans may take one 15-day extension and must allow at least 45 days to send what is missing.", options: { breakLine: true, paraSpaceAfter: 6 } },
    { text: "Federal ePA rule payers must give a specific reason for a denial. Drugs are outside the federal ePA rule on every route.", options: {} },
  ], { x: MX + 0.25, y: y + 0.12, w: CW - 0.5, h: 1.5, fontFace: BODY, fontSize: 14, color: INK, valign: "top", margin: 0, isTextBox: true, objectName: "More information text" });
}
s.addNotes([
  "Federal ePA rule payers: Medicare Advantage; Medicaid and CHIP, fee-for-service and managed care; QHP issuers on the federally facilitated exchanges [2]. Channel today X12 278, portal or fax [1]; FHIR PA API (CRD, DTR, PAS) from 1 January 2027 [2]. Clocks from 2026: 72 hours expedited, 7 calendar days standard; exchange plan issuers are exempt from these clocks. From 2026 these payers must give a specific reason for a denial, except for drugs [2].",
  "Private payers: X12 278 through a clearinghouse, portal, fax or phone [1]. No federal change. ERISA plans: 72 hours urgent, 15 days standard [47].",
  "Original Medicare: requests for the listed programs go to the MAC by esMD [6][7]; the hospital outpatient program also accepts fax, mail or the MAC's portal [89]; 7 calendar days standard, 2 business days expedited [6][7][89]. Phase 1 grouped state Medicaid with Original Medicare; state Medicaid and CHIP fee-for-service programs are CMS-0057-F payers, so they sit in the first row [2].",
  "More information: Medicaid managed care plans may extend a standard decision by up to 14 calendar days when they need more information [46]. Medicare Advantage plans may extend by up to 14 calendar days only when the enrollee asks, when the plan needs medical evidence from an out-of-network provider that could change a denial, or in extraordinary circumstances [90]. For standard (non-urgent) pre-service requests, employer plans may take one 15-day extension and must give at least 45 days to supply missing information [91]. Extension rules for state Medicaid and CHIP fee-for-service programs were not checked.",
  "Drugs are outside CMS-0057-F on every route [1].",
].join("\n"));

// ---------- electronic PA ----------
s = pres.addSlide({ masterName: "KANINI_TITLE_ONLY" });
title(s, "Electronic PA today and from 2027: three steps move into the EHR");
{
  const hd = (t) => ({ text: t, options: { bold: true, fontFace: HEAD, color: "FFFFFF", fill: { color: INK } } });
  const t = [
    [hd(""), hd("Medical services today"), hd("From 1 January 2027, federal ePA rule payers"), hd("Pharmacy-benefit drugs today")],
    [{ text: "Is PA needed?", options: { bold: true } }, "Staff check payer lists, portals or phone", "CRD tells the provider in the EHR whether PA is needed and what supports approval", "The prescriber checks the formulary, or the claim rejects with code 75"],
    [{ text: "What to send", options: { bold: true } }, "Staff collect each payer's documents by hand", "DTR sends the payer's documentation requirements to the provider", "Questions come back in NCPDP SCRIPT"],
    [{ text: "How it is sent", options: { bold: true } }, "Portal, fax, phone or X12 278", "PAS sends the request and the decision through a FHIR API", "SCRIPT ePA in the EHR, a web portal, phone or fax"],
    [{ text: "Rule", options: { bold: true } }, "No single standard in use", "FHIR PA API required; CRD, DTR and PAS are recommended guides", "Outside the federal rule; SCRIPT ePA for drugs is still proposed"],
  ];
  s.addTable(t, {
    x: MX, y: 1.4, w: CW, colW: [1.9, 3.0, 3.9, CW - 8.8], fontFace: BODY, fontSize: 14, color: INK,
    border: { type: "solid", color: RULE, pt: 0.75 }, valign: "top", margin: [5, 8, 5, 8], objectName: "Electronic PA table",
  });
}
s.addNotes([
  "From PA_DECISION_MAP.md, section 5.1.",
  "Today: staff check payer lists, portals or phone [15]; send by portal, fax, phone or X12 278 [1][15]. Electronic adoption for medical PA was 40% in the 2025 CAQH Index [62].",
  "From 1 January 2027: plans under CMS-0057-F must offer a FHIR PA API [2]. Coverage Requirements Discovery (CRD) tells the provider in the EHR whether PA is required and what supports approval; Documentation Templates and Rules (DTR) sends the payer's documentation requirements; Prior Authorization Support (PAS) sends the request and decision. CMS lists CRD, DTR and PAS as recommended guides; FHIR and US Core are required [88].",
  "Drugs: the prescriber checks formulary and benefit rules, or the pharmacy claim rejects with code 75 [65][66]. SCRIPT ePA in the EHR, web ePA portals, phone or fax [66][86][87]. Drugs are excluded from CMS-0057-F [1]; SCRIPT ePA for drugs under CMS-0062-P is still proposed [4][54].",
].join("\n"));

// ---------- closing ----------
s = pres.addSlide({ masterName: "KANINI_END" });
s.addText("Thank you", { placeholder: "title" });
s.addText("KANINI Software Solutions", { placeholder: "contact" });
s.addNotes("Close by asking the client which paths carry most of their PA volume, and who does each step in their organization. The SME questions in PA_DECISION_MAP.md, section 8, list what still needs a person who does this work to confirm.");

(async () => {
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("Wrote " + OUT);
})();
