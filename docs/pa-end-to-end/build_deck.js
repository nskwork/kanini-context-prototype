// Builds PA_END_TO_END.pptx: "Prior authorization, end to end" (KANINI brand).
//
// Needs the KANINI brand kit (scripts/kanini_theme.js, scripts/apply_theme.js, assets/*.png)
// and pptxgenjs. Run:
//   KANINI_BRAND_DIR=/path/to/brand NODE_PATH=/path/to/node_modules node build_deck.js [out.pptx]
//
// Design rules used on every slide:
//   - the title carries the message (one line, at most 10 words); no caption lines;
//   - one visual per slide on a fixed grid; facts sit in panels with small headings;
//   - colour means one thing: Integrity Blue = the PA agent, June bud = a person decides,
//     grey outline = work done by staff or by other systems;
//   - one grey source line at the bottom left; all other detail is in the speaker notes.
// All diagrams are native shapes and lines, so they stay editable in PowerPoint.
// Every fact comes from PA_END_TO_END.md; source numbers in the notes refer to its source list.
const path = require("path");
const pptxgen = require("pptxgenjs");

const BRAND_DIR = process.env.KANINI_BRAND_DIR || path.join(__dirname, "brand");
const { BRAND, THEME, MX, defineKaniniLayouts } = require(path.join(BRAND_DIR, "scripts", "kanini_theme.js"));
const { applyTheme } = require(path.join(BRAND_DIR, "scripts", "apply_theme.js"));
const OUT = process.argv[2] || path.join(__dirname, "PA_END_TO_END.pptx");

const HEAD = "Poppins";
const BODY = "Open Sans";
const INK = BRAND.ink;
const BLUE = BRAND.integrityBlue;
const BUD = BRAND.juneBud;
const MIST = BRAND.mist;
const MUTED = BRAND.muted;
const RULE = "D9DEE2"; // hairlines
const GREY = "A9B4BE"; // outline for work done by staff or other systems
const LINE = "8A96A0"; // arrows
const CW = 13.333 - 2 * MX; // content width 11.83 in
const R = MX + CW; // right edge 12.58 in
const TOP = 1.55; // content top
const SRC_Y = 6.6; // source line

const pres = new pptxgen();
defineKaniniLayouts(pres);
pres.title = "Prior authorization, end to end";
pres.subject = "Prior authorization end to end: routes, system diagrams and recommendation";

// ---------- helpers ----------
const STYLE = {
  agent: { fill: BLUE, line: BLUE, color: "FFFFFF" },
  staff: { fill: "FFFFFF", line: GREY, color: INK },
  person: { fill: BUD, line: BUD, color: INK },
  payer: { fill: MIST, line: MIST, color: INK },
};

const title = (s, t) => s.addText([{ text: t, options: { fontSize: 20 } }], { placeholder: "title" });

function text(s, t, x, y, w, h, o = {}) {
  s.addText(t, {
    x, y, w, h, fontFace: o.head ? HEAD : BODY, fontSize: o.size || 14, bold: !!o.bold,
    color: o.color || INK, align: o.align || "left", valign: o.valign || "middle", margin: 0,
    charSpacing: o.spacing, isTextBox: true, objectName: o.name || "Text",
  });
}

// A rounded box with a label and an optional second line, as one editable shape.
function box(s, name, x, y, w, h, label, detail, kind = "staff", o = {}) {
  const st = STYLE[kind];
  const runs = [{ text: label, options: { fontFace: o.plain ? BODY : HEAD, bold: !o.plain, fontSize: o.size || 13, breakLine: !!detail } }];
  if (detail) runs.push({ text: detail, options: { fontFace: BODY, bold: false, fontSize: o.detailSize || 12 } });
  s.addText(runs, {
    shape: pres.shapes.ROUNDED_RECTANGLE, rectRadius: 0.08, x, y, w, h,
    fill: { color: st.fill }, line: { color: st.line, width: 1.25 },
    color: st.color, align: "center", valign: "middle", margin: 4, objectName: name,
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

// Small outlined tag, for example "Built today" or "Start here for providers".
function tag(s, t, x, y, w, o = {}) {
  s.addText(t, {
    shape: pres.shapes.ROUNDED_RECTANGLE, rectRadius: 0.06, x, y, w, h: o.h || 0.3,
    fill: { color: "FFFFFF" }, line: { color: o.line || BLUE, width: 1 },
    fontFace: BODY, fontSize: 12, bold: true, color: o.color || BLUE, align: "center", valign: "middle", margin: 0, objectName: o.name || "Tag",
  });
}

// A fact panel: small blue headings with short facts under each.
function factPanel(s, x, y, w, h, items) {
  s.addShape(pres.shapes.RECTANGLE, { x, y, w, h, fill: { color: MIST }, line: { type: "none" }, objectName: "Fact panel" });
  const runs = [];
  items.forEach(([hd, body], i) => {
    runs.push({ text: hd, options: { fontFace: HEAD, bold: true, fontSize: 13, color: BLUE, breakLine: true, paraSpaceAfter: 4 } });
    runs.push({ text: body, options: { fontFace: BODY, fontSize: 14, color: INK, breakLine: i < items.length - 1, paraSpaceAfter: 16 } });
  });
  s.addText(runs, { x: x + 0.3, y: y + 0.3, w: w - 0.6, h: h - 0.6, valign: "top", margin: 0, isTextBox: true, objectName: "Fact panel text" });
}

// One grey source line, bottom left.
function source(s, t) {
  text(s, t, MX, SRC_Y, CW, 0.28, { size: 11, color: MUTED, name: "Source line" });
}

// ---------- 1. Cover ----------
let s = pres.addSlide({ masterName: "KANINI_COVER" });
s.addText("Prior authorization,\nend to end", { placeholder: "title" });
s.addText("From the PA check to the final decision, for every kind of payer", { x: MX, y: 5.82, w: 10.5, h: 0.4, fontFace: "Poppins Light", fontSize: 18, color: "FFFFFF", margin: 0, valign: "top", isTextBox: true, objectName: "Subtitle" });
s.addText("Provider view first (recommended); designed to serve payers too", { x: MX, y: 6.22, w: 10.5, h: 0.3, fontFace: BODY, fontSize: 14, color: BRAND.skyBlue, margin: 0, valign: "top", isTextBox: true, objectName: "Persona" });
s.addText("Prepared by NANDHU S K  |  Status as of 1 December 2026", { placeholder: "meta" });
s.addNotes([
  "Purpose: give one end-to-end picture of prior authorization, so the team can decide which route to focus on.",
  "The prototype answers the first question today: does this order need PA, and are the criteria met. This deck covers the rest of the journey, for every kind of payer.",
  "Status of all facts: 30 November 2026. Source numbers in these notes refer to the source list in PA_END_TO_END.md.",
  "The prototype's current drug use case was demo scope only. It is not a decision about what to build next.",
  "Persona: the deck takes the provider's view first, and the agents are designed so the same set can serve payers too (a design review suggestion).",
].join("\n"));

// ---------- 2. Five steps ----------
s = pres.addSlide({ masterName: "KANINI_TITLE_ONLY" });
title(s, "Prior authorization is five steps; the prototype covers the first");
{
  const steps = [
    ["1  Check", "Is PA needed? What is required?"],
    ["2  Gather", "Collect the evidence from the chart"],
    ["3  Submit", "Send the request to the payer"],
    ["4  Response", "The payer approves, denies or asks for more"],
    ["5  Follow-up", "Track deadlines, chase status, appeal"],
  ];
  const w = 2.48, step = (CW - w) / 4, y = 2.2, h = 1.2;
  steps.forEach(([t, d], i) => {
    const x = MX + i * step;
    s.addText(t, {
      shape: i === 0 ? pres.shapes.PENTAGON : pres.shapes.CHEVRON, x, y, w, h,
      fill: { color: i === 0 ? BLUE : MIST }, line: { type: "none" },
      fontFace: HEAD, fontSize: 14, bold: true, color: i === 0 ? "FFFFFF" : INK, align: "center", valign: "middle", margin: 0, objectName: `Step ${i + 1}`,
    });
    text(s, d, x + 0.25, y + h + 0.3, w - 0.4, 0.8, { size: 15, valign: "top", name: `Step ${i + 1} line` });
  });
  tag(s, "The prototype does this today", MX, y - 0.5, 2.75, { name: "Built today tag" });
  tag(s, "Provider view first (recommended); designed to serve payers too", R - 5.6, y - 0.5, 5.6, { line: GREY, color: INK, name: "Persona tag" });
  // Scope: what sits before step 1 and outside a single pass
  const py = 4.95, ph = 1.3, half = (CW - 0.3) / 2;
  [["Before step 1", "Confirm the patient's coverage, and whether the plan hands PA to an outside vendor or medical group."],
   ["Also part of the job", "Reviews during a hospital stay, requests made after care, and changes to a request already sent."]].forEach(([hd, body], i) => {
    const x = MX + i * (half + 0.3);
    s.addShape(pres.shapes.RECTANGLE, { x, y: py, w: half, h: ph, fill: { color: MIST }, line: { type: "none" }, objectName: `Scope panel ${i + 1}` });
    s.addText([
      { text: hd, options: { fontFace: HEAD, bold: true, fontSize: 14, color: BLUE, breakLine: true, paraSpaceAfter: 4 } },
      { text: body, options: { fontFace: BODY, fontSize: 14, color: INK } },
    ], { x: x + 0.3, y: py + 0.2, w: half - 0.6, h: ph - 0.4, valign: "top", margin: 0, isTextBox: true, objectName: `Scope text ${i + 1}` });
  });
}
source(s, "Source: KANINI analysis");
s.addNotes([
  "PA is the payer's approval, before care, that a service meets its coverage rules. Every request goes through the same five steps: check, gather, submit, response and follow-up.",
  "The prototype does step 1 today. Its payer-rule store answers 'is PA needed and are the criteria met' deterministically from reviewed rules, with sources.",
  "Steps 2 to 5 are where staff time goes, and how they work depends on the payer, which is why the next slide splits payers into three routes.",
  "The payer can answer approved, denied, pended, more information needed, or partly approved. Follow-up covers deadlines, status, peer-to-peer review and appeals. Physicians report 13 hours of physician and staff time a week on PA [28].",
].join("\n"));

// ---------- 3. Which route is the patient's plan ----------
s = pres.addSlide({ masterName: "KANINI_TITLE_ONLY" });
title(s, "Every payer falls into one of three routes");
{
  text(s, "Routes describe how a request travels, not the program name. Medicare and Medicaid appear in more than one route for this reason.", MX, TOP - 0.1, CW, 0.6, { size: 15, valign: "top", name: "Routes sentence" });
  const hdr = (t) => ({ text: t, options: { bold: true, color: "FFFFFF", fill: { color: BLUE }, fontFace: HEAD, fontSize: 13 } });
  const rh = (t, d) => ({ text: [
    { text: t, options: { bold: true, fontFace: HEAD, fontSize: 12, color: BLUE, breakLine: !!d } },
    ...(d ? [{ text: d, options: { fontFace: BODY, fontSize: 12, color: INK } }] : []),
  ], options: { fill: { color: MIST } } });
  const c = (t) => ({ text: t, options: { color: INK, fontSize: 12 } });
  const rt = (t) => ({ text: t, options: { color: INK, fontSize: 12, bold: true } });
  s.addTable([
    [hdr("Which route? The patient's plan"), hdr("Who runs it"), hdr("Route today"), hdr("From 2027")],
    [rh("Medicare Advantage", "Private plans that provide Medicare benefits"), c("A private insurer, for Medicare"), rt("A (federal deadlines already apply)"), rt("A (electronic)")],
    [rh("Original Medicare"), c("The federal government, through regional contractors (MACs)"), rt("C"), rt("C")],
    [rh("Medicaid and CHIP (state-run)"), c("The state, directly"), rt("C (state process)"), rt("A (electronic)")],
    [rh("Medicaid and CHIP managed care"), c("A health plan, under contract to the state"), rt("A (federal deadlines already apply)"), rt("A (electronic, by contract year)")],
    [rh("Exchange plans (healthcare.gov)"), c("A private insurer"), rt("A"), rt("A")],
    [rh("Employer and commercial plans"), c("A private insurer, or the employer"), rt("B"), rt("B")],
  ], { x: MX, y: TOP + 0.55, w: CW, colW: [3.55, 3.55, 2.6, 2.13], rowH: [0.4, 0.6, 0.5, 0.5, 0.55, 0.5, 0.5], border: { type: "solid", pt: 0.75, color: RULE }, valign: "middle", margin: [0.04, 0.14, 0.04, 0.14], fontFace: BODY, objectName: "Plan to route table" });
}
source(s, "Sources: CMS-0057-F fact sheet and final rule; CMS, Who are the MACs; 42 CFR 438.210, 440.230, 457.495");
s.addNotes([
  "Read the routes as ways a request travels, not as program names. That is why Medicare and Medicaid each appear in more than one route.",
  "Medicare Advantage plans are private plans that provide Medicare benefits. They are impacted payers under CMS-0057-F: the 72-hour and 7-day deadlines apply from 2026 and the electronic API from 1 January 2027, so they are Route A today [2][3][66]. Original Medicare is run by CMS through Medicare Administrative Contractors and is not an impacted payer, so it stays in Route C [55][66].",
  "Medicaid and CHIP run by the state (fee-for-service) use each state's own process today, through portals and paper (Route C) [60][61]. They are impacted payers: the deadlines apply from 2026, or shorter under state law, and the API is due 1 January 2027, when they join Route A [3][21][23][66].",
  "Medicaid and CHIP managed care plans run their own PA under 42 CFR 438.210 [22]. They are impacted payers: the deadlines apply from the rating period beginning on or after 1 January 2026, and the API from the rating period beginning on or after 1 January 2027 [3][66]. So they count as Route A today for deadlines, and fully electronic once their API is live.",
  "Exchange plans on healthcare.gov (QHP issuers on the federally facilitated exchanges) are impacted payers for the API from the plan year beginning on or after 1 January 2027; they are excluded from the decision-deadline provision [3][66]. Employer and commercial plans are outside the rule (Route B).",
].join("\n"));

// ---------- 4. Three routes compared, step by step ----------
s = pres.addSlide({ masterName: "KANINI_TITLE_ONLY" });
title(s, "Step by step, the three routes work differently");
{
  const rh = (t, d) => ({ text: [
    { text: t, options: { bold: true, fontFace: HEAD, fontSize: 13, color: BLUE, breakLine: true } },
    { text: d, options: { fontFace: BODY, fontSize: 12, color: INK } },
  ], options: { fill: { color: MIST } } });
  const c = (t) => ({ text: t, options: { color: INK, fontSize: 12 } });
  const k = (t) => ({ text: t, options: { color: INK, fontSize: 12, bold: true } });
  const hdr2 = (t, sub) => ({ text: [
    { text: t, options: { bold: true, fontFace: HEAD, fontSize: 13, breakLine: true } },
    { text: sub, options: { fontFace: BODY, fontSize: 12 } },
  ], options: { color: "FFFFFF", fill: { color: BLUE } } });
  s.addTable([
    [{ text: "", options: { fill: { color: "FFFFFF" } } }, hdr2("Route A: plans under the federal ePA rule", "Must offer ePA from 2027"), hdr2("Route B: employer and commercial plans", "Each insurer sets its own process"), hdr2("Route C: government programs run directly", "Original Medicare; state-run Medicaid until 2027")],
    [rh("In one line", "How requests travel"), k("Fully electronic from 2027: the EHR talks to the payer's system"), k("Mostly manual: payer websites, fax and phone"), k("Electronic upload to Medicare, but outside the EHR")],
    [rh("1  Check", "Where rules come from"), c("The payer's check service (CRD) answers at order signing; until 2027, its PA list"), c("Each payer's own lists, policies and criteria (such as InterQual)"), c("Medicare's fixed program lists and regional coverage rules (LCDs)")],
    [rh("2  Gather", "Evidence needed"), c("The payer's own form (DTR), filled from the chart"), c("Whatever each payer's policy asks for; it differs from payer to payer"), c("The records the coverage rule and program checklist ask for")],
    [rh("3  Submit", "How it is sent"), c("Electronic request (PAS); until 2027, website, fax or X12 278"), c("Mostly payer websites (about 16 minutes each); X12 278, fax or phone"), c("Upload to esMD through an approved service, a portal, or fax; Medicaid: state portal")],
    [rh("4  Response", "What comes back"), c("The decision comes back electronically, with a specific reason for any denial"), c("A reply in the same channel: website message, letter, X12 278 or call"), c("A decision letter with a tracking number that must go on the claim")],
    [rh("5  Follow-up", "Deadlines and appeals"), c("72 hours or 7 days; plan appeal, then independent review"), c("72 hours or 15 days (employer plans); internal appeal, then outside review"), c("Mostly 7 days; resend; appeal only after a claim denial")],
  ], { x: MX, y: TOP - 0.05, w: CW, colW: [2.35, 3.16, 3.16, 3.16], rowH: [0.62, 0.58, 0.62, 0.58, 0.62, 0.62, 0.62], border: { type: "solid", pt: 0.75, color: RULE }, valign: "middle", margin: [0.03, 0.12, 0.03, 0.12], fontFace: BODY, objectName: "Routes by step" });
}
source(s, "Sources: CMS-0057-F; HL7 Da Vinci CRD, DTR, PAS; CAQH Index 2024; 29 CFR 2560.503-1; CMS PA program pages and OPD FAQ; esMD guide");
s.addNotes([
  "This is the same five steps, side by side, for the three routes, so the differences are visible at every stage.",
  "Check. Route A: the payer's CRD service answers at order time once it is live; until then, payer PA lists and websites [3][5]. Route B: each payer's own code lists, medical policies and licensed criteria such as InterQual or MCG; nothing is machine-readable in a standard form [32][33][35][88]. Route C: Original Medicare uses closed CMS program lists and LCDs [46][47][49].",
  "Gather. Route A: DTR gives the payer's questionnaire, prefilled from the chart and completed by the clinician [6][112]. Route B: the evidence each payer's documentation list asks for; the same MRI order needs different evidence at different payers (Part 1). Route C: LCD documentation and program checklists [48].",
  "Submit. Route A: PAS from 1 January 2027 (by plan year); until then, websites, X12 278 or fax [3][7][66]. Route B: payer websites most often, about 16 minutes per request online and 24 by phone, fax or email; X12 278 through a clearinghouse [26]. Route C: esMD (which accepts X12 278); for OPD also a MAC portal, fax or mail; state Medicaid portals and TAR systems [48][56][57][60][61].",
  "Response. Route A: the ClaimResponse returns into the EHR; a specific denial reason is required from 2026 [3][7]. Route B: answers come back in the same channel as the request. Route C: the decision carries a unique tracking number that must be on the claim [48].",
  "Follow-up. Route A: 72 hours expedited and 7 calendar days standard from 2026, exchange plans excepted; MA appeals go to plan reconsideration and then an Independent Review Entity; Medicaid managed care to a state fair hearing [3][64][102][103]. Route B: ERISA 72 hours urgent and 15 days other pre-service; internal appeal then external review; states such as Washington set shorter limits [37][45][76]. Route C: OPD and DMEPOS 7 calendar days, other programs vary; a non-affirmation is resubmitted, and appeals start after a claim denial [47][48][49][63].",
].join("\n"));

// ---------- 4 to 6. Route slides: today (detailed) and with the agent, plus a contrast band ----------
// The same five columns on every route slide, so the three routes can be compared step by step.
function routeSlide(cfg) {
  const lab = 1.25, cx0 = MX + lab, colW = (CW - lab) / 5, bw = colW - 0.14;
  tag(s, cfg.config, MX, 1.04, 4.6, { line: GREY, color: INK, h: 0.3, name: "Submit agent configuration" });
  // Definition bar: which payers this route is
  const [rname, rdef] = cfg.def;
  const nw = 3.6, dy = 1.42, dh = 0.74;
  s.addShape(pres.shapes.RECTANGLE, { x: MX, y: dy, w: CW, h: dh, fill: { color: MIST }, line: { type: "none" }, objectName: "Route definition band" });
  s.addShape(pres.shapes.RECTANGLE, { x: MX, y: dy, w: nw, h: dh, fill: { color: INK }, line: { type: "none" }, objectName: "Route name band" });
  text(s, rname, MX + 0.15, dy, nw - 0.3, dh, { size: 13, head: true, bold: true, color: "FFFFFF", align: "left", name: "Route name" });
  text(s, rdef, MX + nw + 0.25, dy, CW - nw - 0.4, dh, { size: 13, name: "Route definition" });
  ["Check", "Gather", "Submit", "Response", "Follow-up"].forEach((t, i) => {
    s.addText(t, { shape: i === 0 ? pres.shapes.PENTAGON : pres.shapes.CHEVRON, x: cx0 + i * colW, y: 2.22, w: colW + 0.06, h: 0.34, fill: { color: MIST }, line: { type: "none" }, fontFace: HEAD, fontSize: 13, bold: true, color: INK, align: "center", valign: "middle", margin: 0, objectName: `Step ${i + 1}` });
  });
  const mc = !!cfg.medicaid;
  const r1 = 2.66, r1h = mc ? 0.92 : 0.98, r2 = mc ? 3.68 : 3.78, r2h = mc ? 1.17 : 1.25;
  text(s, cfg.todayLabel || "Done by staff today", MX, r1, lab - 0.1, r1h, { size: 13, head: true, bold: true, name: "Today label" });
  text(s, "Automated by the agent", MX, r2, lab - 0.1, r2h, { size: 13, head: true, bold: true, color: BLUE, name: "Agent label" });
  // Who does each step today: staff by hand (white, grey outline) or the payer (grey fill).
  cfg.today.forEach(([who, d], i) => {
    const payer = !who.startsWith("Staff");
    s.addText([
      { text: who, options: { fontFace: HEAD, bold: true, fontSize: 12, color: payer ? MUTED : INK, breakLine: true, paraSpaceAfter: 4 } },
      { text: d, options: { fontFace: BODY, fontSize: 12, color: INK } },
    ], { shape: pres.shapes.ROUNDED_RECTANGLE, rectRadius: 0.06, x: cx0 + i * colW, y: r1, w: bw, h: r1h, fill: { color: payer ? MIST : "FFFFFF" }, line: payer ? { type: "none" } : { color: GREY, width: 1.25 }, align: "left", valign: "top", margin: [8, 10, 8, 10], objectName: `Today ${i + 1}` });
  });
  // How the agent does each step: automatic, or a draft for a person (follow-up).
  const agentBox = (name, x, y, h, who, d) => s.addText([
    { text: who, options: { fontFace: HEAD, bold: true, fontSize: 12, color: "FFFFFF", breakLine: true, paraSpaceAfter: 4 } },
    { text: d, options: { fontFace: BODY, fontSize: 12, color: "FFFFFF" } },
  ], { shape: pres.shapes.ROUNDED_RECTANGLE, rectRadius: 0.06, x, y, w: bw, h, fill: { color: BLUE }, line: { color: BLUE }, align: "left", valign: "top", margin: [8, 10, 8, 10], objectName: name });
  cfg.agent.forEach((t, i) => {
    const x = cx0 + i * colW, who = i === 4 ? "Drafted for a person" : "Automated";
    if (i === 2) {
      box(s, "Person approves", x, r2, bw, 0.32, "Person approves", null, "person", { size: 12 });
      agentBox("Agent 3", x, r2 + 0.35, r2h - 0.35, who, t);
    } else {
      agentBox(`Agent ${i + 1}`, x, r2, r2h, who, t);
    }
  });
  // Optional second payer on the slide: state Medicaid today (one row, staff by hand).
  if (mc) {
    const my = r2 + r2h + 0.12, mh = 0.48;
    text(s, "State Medicaid", MX, my, lab - 0.05, mh, { size: 12, head: true, bold: true, name: "Medicaid label" });
    s.addText([
      { text: "Staff, by hand:  ", options: { fontFace: HEAD, bold: true, fontSize: 12, color: INK } },
      { text: cfg.medicaid.text, options: { fontFace: BODY, fontSize: 13, color: INK } },
    ], { shape: pres.shapes.ROUNDED_RECTANGLE, rectRadius: 0.06, x: cx0, y: my, w: CW - lab - 0.14, h: mh, fill: { color: "FFFFFF" }, line: { color: GREY, width: 1.25 }, align: "left", valign: "middle", margin: [4, 10, 4, 10], objectName: "Medicaid row" });
  }
  // What the terms on this slide mean: what each thing is, and who provides it.
  const gy = mc ? 5.56 : 5.15, gh = mc ? 0.86 : 1.3, ncol = mc ? 3 : 2, half = (CW - 0.3 * (ncol - 1)) / ncol, per = Math.ceil(cfg.terms.length / ncol);
  s.addShape(pres.shapes.RECTANGLE, { x: MX, y: gy, w: CW, h: gh, fill: { color: MIST }, line: { type: "none" }, objectName: "Terms panel" });
  text(s, "What the terms mean", MX + 0.25, gy + 0.07, 4, 0.26, { size: 12, head: true, bold: true, color: MUTED, name: "Terms heading" });
  [...Array(ncol)].map((_, c) => cfg.terms.slice(c * per, (c + 1) * per)).forEach((col, c) => {
    const runs = [];
    col.forEach(([t, d], i) => {
      runs.push({ text: t + ": ", options: { bold: true, color: BLUE } });
      runs.push({ text: d, options: { color: INK, breakLine: i < col.length - 1, paraSpaceAfter: 5 } });
    });
    s.addText(runs, { x: MX + 0.25 + c * (half + 0.3), y: gy + 0.32, w: half - 0.3, h: gh - 0.42, fontFace: BODY, fontSize: 12, valign: "top", margin: 0, isTextBox: true, objectName: `Terms column ${c + 1}` });
  });
}

s = pres.addSlide({ masterName: "KANINI_TITLE_ONLY" });
title(s, "Route A, ePA plans: from 2027, EHR and payer connect directly");
routeSlide({
  config: "This route is a payer setting of the Submit agent",
  def: ["Route A: plans under the federal ePA rule", "From 2027 the EHR and the payer's system talk directly, but not every payer will be ready on day one. Covers Medicare Advantage, exchange plans and Medicaid managed care plans, and, from 2027, state-run Medicaid and CHIP (CMS-0057-F). Drugs are not included yet."],
  today: [
    ["Staff, by hand", "Look up the payer's PA list online"],
    ["Staff, by hand", "Copy chart notes into the payer's form"],
    ["Staff, by hand", "Send by website, fax or X12 278"],
    ["The payer", "Replies by letter, with a reason"],
    ["Staff, by hand", "Watch the 72-hour and 7-day deadlines"],
  ],
  agent: ["Asks the payer's check service (CRD) at order signing", "Fills the payer's form (DTR) from the chart", "Sends it to the payer's system (PAS)", "Records the decision in the EHR, or in a work list", "Tracks deadlines and drafts appeals"],
  terms: [
    ["CRD", "The payer's check: is PA needed, and what to send?"],
    ["PA form (DTR)", "The payer's questions; the chart fills most of it."],
    ["PAS", "The payer's system that takes requests and replies."],
    ["X12 278", "The standard electronic PA request."],
    ["Deadlines", "72 hours if urgent, 7 days otherwise (not exchange plans)."],
    ["Denial reason", "Since 2026, the payer must say exactly why."],
  ],
});
{
  // Colour key, shown once in the deck.
  const ky = 1.05, items = [["agent", "Agent", 7.3], ["person", "A person decides", 8.35], ["staff", "Staff", 10.3], ["payer", "Payer", 11.45]];
  items.forEach(([k, t, kx]) => {
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: kx, y: ky + 0.06, w: 0.3, h: 0.2, rectRadius: 0.04, fill: { color: STYLE[k].fill }, line: { color: k === "payer" ? RULE : STYLE[k].line, width: 1 }, objectName: `Key ${t}` });
    text(s, t, kx + 0.38, ky, 1.6, 0.32, { size: 12, color: MUTED, name: `Key label ${t}` });
  });
}
source(s, "Sources: CMS-0057-F fact sheet and final rule; CMS Prior Authorization API workflow; HL7 Da Vinci CRD, DTR, PAS");
s.addNotes([
  "Today: until a payer's CRD service is live, staff use payer PA lists and websites, copy chart data into the payer's form, and send by website, fax or X12 278. A specific denial reason is required from 2026, and staff watch the 72-hour and 7-day clocks that apply from 1 January 2026 [3]. The clinician leaves the EHR, and gaps often show up only after a denial [65].",
  "With the agent: when the order is signed, the agent asks the payer's CRD service whether PA is needed and what is required. It fills the payer's DTR form from the chart and flags gaps. After a person approves, it sends the request through PAS, and the decision returns into the EHR. Requests for more information are answered through CDex [3][5][6][7][106].",
  "The payer's CRD answer is the authority. The client's rule store is the backup when a payer has no CRD, and an early warning when the two disagree.",
  "Who and when: Medicare Advantage, Medicaid and CHIP, and plans on the federal exchange, from 1 January 2027 (managed care by rating period, exchange plans by plan year) [3][66]. A CY 2028 MA proposed rule (20 November 2026) would also require MA providers to submit through the plan's FHIR PA API [75]. Not for drugs until CMS-0062-P, still a proposed rule, is final [11][12].",
  "Colour key, used on every slide: blue is the PA agent, June bud is a person deciding, a grey outline is work done by staff today or by another system.",
  "Connectors research (separate pack): payer readiness varies. Aetna, Elevance and Kaiser say 1 January 2027; UnitedHealthcare and Optum list their APIs as coming soon; some plans list none yet. X12 278 through a clearinghouse stays the working fallback. Whether the decision can be written back into the EHR depends on the EHR: some allow it through FHIR, others are read-only, so the agent keeps a work list as well.",
].join("\n"));

s = pres.addSlide({ masterName: "KANINI_TITLE_ONLY" });
title(s, "Route B, employer plans: staff work through websites, fax and phone");
routeSlide({
  config: "This route is a payer setting of the Submit agent",
  def: ["Route B: employer and commercial plans", "Mostly manual: no federal ePA rule covers employer and commercial plans, so each insurer sets its own process and staff work through payer websites, fax and phone."],
  today: [
    ["Staff, by hand", "Read each payer's own rules"],
    ["Staff, by hand", "Collect the evidence each payer wants"],
    ["Staff, by hand", "Type into payer websites (16 min)"],
    ["The payer", "Replies by website, letter or call"],
    ["Staff, by hand", "Chase status and watch deadlines"],
  ],
  agent: ["Checks the rule store: is PA needed?", "Matches the chart to the payer's list", "Sends X12 278, or a package for staff", "Reads the reply; handles requests for more", "Tracks deadlines and drafts appeals"],
  terms: [
    ["Payer's rules", "Its PA list, policies and criteria (such as InterQual)."],
    ["Rule store", "The client's reviewed copy of payer rules."],
    ["Document list", "The evidence the payer's policy asks for."],
    ["X12 278", "The standard electronic PA request."],
    ["Package", "A finished request staff upload or fax; no bots."],
    ["ERISA", "Federal law for employer plans."],
  ],
});
source(s, "Sources: CAQH Index 2024; 29 CFR 2560.503-1; RCW 48.43.830; payer PA pages; Availity access agreement");
s.addNotes([
  "Today: each payer publishes its own code lists, medical policies and licensed criteria such as InterQual or MCG [32][33][35][88]. Staff gather evidence by hand and submit most often on payer websites, otherwise by X12 278, phone or fax [26]. CAQH reports about 16 minutes per request on a plan portal and 24 minutes by phone, fax or email [26].",
  "With the agent: these payers have no CRD, so the client's rule store answers whether PA is needed and what to send. The agent matches chart evidence against the payer's list and flags gaps. After a person approves, it sends X12 278 through a clearinghouse; where a payer accepts only its website or fax, the agent prepares a package and staff send it. It never automates a payer website, because terms such as Availity's forbid bots [30].",
  "Gather and response today: none of the payer requirements are machine-readable in a standard form, so the same MRI order needs different evidence at different payers. Answers come back in the same channel as the request: a website message, an X12 278 response, a fax letter or a phone call (document Part 1, Route B).",
  "Clocks: no CMS rule applies. ERISA plans decide urgent pre-service claims within 72 hours and others within 15 days [45]; Washington requires 3 calendar days for electronic requests, 1 if expedited [37]. Denials go to internal appeal, then external review [45][76]. A person decides on every denial.",
].join("\n"));

s = pres.addSlide({ masterName: "KANINI_TITLE_ONLY" });
title(s, "Route C, government programs: electronic upload, but outside the EHR");
routeSlide({
  config: "This route is a payer setting of the Submit agent",
  def: ["Route C: government programs run directly (Original Medicare; state-run Medicaid until 2027)", "Electronic, but not inside the EHR: staff upload to Medicare's system (esMD) via an approved service, for listed services only. State Medicaid uses its own portals until 2027."],
  todayLabel: "Original Medicare today",
  medicaid: { label: "State Medicaid today", text: "Staff use the state's portal or a paper form (California: a TAR). Decisions in 72 hours or 7 days." },
  today: [
    ["Staff, by hand", "Check Medicare's PA lists and rules"],
    ["Staff, by hand", "Collect the records the checklist needs"],
    ["Staff, online", "Upload via an esMD service or portal"],
    ["Contractor (MAC)", "Sends a decision and tracking number"],
    ["Staff, by hand", "Resend if not approved"],
  ],
  agent: ["Checks every Medicare PA program", "Matches the chart to the checklist", "Sends through esMD", "Saves the tracking number", "Drafts the resubmission"],
  terms: [
    ["CMS programs", "Medicare's PA lists."],
    ["LCD", "A regional Medicare coverage rule."],
    ["MAC", "Medicare's regional contractor."],
    ["esMD", "Medicare's upload system."],
    ["Tracking number", "Goes on the claim."],
    ["TAR", "California Medicaid's PA form."],
  ],
});
source(s, "Sources: CMS PA and pre-claim review pages; OPD PA FAQ; esMD X12N 278 guide; Texas and California Medicaid PA pages; 42 CFR 431, 440.230");
s.addNotes([
  "Today: Original Medicare uses PA only for named programs with closed lists, checked against LCDs: hospital outpatient services, DMEPOS items, ambulance, the ASC demonstration, WISeR and the review choice demonstrations [46] to [54]. Staff send to the Medicare Administrative Contractor by portal, esMD, fax or mail; esMD is already electronic and accepts X12 278 [48][56][57].",
  "The decision carries a unique tracking number that must be on the claim; it is valid for 120 days for OPD, ASC and WISeR. A non-affirmation cannot be appealed but can be resubmitted; appeals start after a claim denial [48][63][90][93]. OPD and DMEPOS decide within 7 calendar days, 2 business days if expedited; home health review choice takes 10 business days [47][49][53].",
  "With the agent: the prototype already screens every program by state and date. The agent adds evidence matching against the local coverage determination, X12 278 through esMD via a health information handler, and tracking of the number's validity [57].",
  "Second row, state Medicaid today: each state runs its own process, for example Texas through its portal and on paper, and California through Treatment Authorization Requests (TARs) in its electronic TAR system [60][61]. Decisions within 72 hours (expedited) or 7 calendar days (standard) from 2026, or shorter under state law [21]; a PA decision gets a state fair hearing [119][120]. Today the agent can only prepare a state portal package for staff to submit. Medicaid fee-for-service is run by each state today, through portals and paper [60][61]. Medicaid and CHIP are CMS-0057-F payers, so they move to Route A from 2027 [3][66]. A PA decision gets a state fair hearing [119][120].",
  "Connectors research (separate pack): providers do not send to esMD directly. They use one of the 18 CMS-listed Health Information Handlers, or become one; CMS stopped running its own handler service in September 2025.",
].join("\n"));

// ---------- 7. A person decides ----------
s = pres.addSlide({ masterName: "KANINI_TITLE_ONLY" });
title(s, "A person decides at every point that matters");
{
  const lanes = ["Clinic staff", "Agents", "Payer"];
  const ly0 = TOP, lh = 1.5, labW = 1.5;
  s.addShape(pres.shapes.LINE, { x: MX, y: ly0, w: CW, h: 0, line: { color: RULE, width: 0.75 }, objectName: "Top rule" });
  lanes.forEach((n, i) => {
    const y = ly0 + i * lh;
    s.addShape(pres.shapes.LINE, { x: MX, y: y + lh, w: CW, h: 0, line: { color: RULE, width: 0.75 }, objectName: `${n} lane rule` });
    text(s, n, MX, y, labW, lh, { size: 14, head: true, bold: true, color: i === 1 ? BLUE : INK, name: `${n} lane label` });
  });
  const bw = 1.35, bh = 0.7;
  const col = (c) => MX + labW + c * 1.62;
  const ly = (l) => ly0 + l * lh + (lh - bh) / 2;
  const cy = (l) => ly(l) + bh / 2;
  box(s, "Check", col(0), ly(1), bw, bh, "1  Check", null, "agent");
  box(s, "Gather", col(1), ly(1), bw, bh, "2  Gather", null, "agent");
  box(s, "Person approves", col(2), ly(0), bw, bh, "Person approves", null, "person");
  box(s, "Submit", col(3), ly(1), bw, bh, "3  Submit", null, "agent");
  box(s, "Response", col(4), ly(2), bw, bh, "4  Response", null, "staff");
  const ow = 1.75, ox = R - ow;
  box(s, "Denied", ox, ly(0), ow, bh, "Denied", "Person decides next", "person");
  box(s, "Approved", ox, ly(1), ow, bh, "Approved", "Recorded for clinic", "agent");
  box(s, "More information", ox, ly(2), ow, bh, "More information", "Back to step 2", "staff");
  arrow(s, col(0) + bw + 0.04, cy(1), col(1) - 0.04, cy(1));
  elbow(s, [[col(1) + bw + 0.04, cy(1)], [col(2) - 0.17, cy(1)], [col(2) - 0.17, cy(0)], [col(2) - 0.04, cy(0)]]);
  elbow(s, [[col(2) + bw + 0.04, cy(0)], [col(3) - 0.17, cy(0)], [col(3) - 0.17, cy(1)], [col(3) - 0.04, cy(1)]]);
  elbow(s, [[col(3) + bw + 0.04, cy(1)], [col(4) - 0.17, cy(1)], [col(4) - 0.17, cy(2)], [col(4) - 0.04, cy(2)]]);
  // Which agent does each step
  const agentTag = (t, x, w, l) => s.addText(t, { x, y: ly(l) - 0.32, w, h: 0.26, fontFace: BODY, fontSize: 12, bold: true, color: BLUE, align: "center", valign: "middle", margin: 0, isTextBox: true, objectName: `Agent tag ${t}` });
  agentTag("Check and Gather agent", col(0), col(1) + bw - col(0), 1);
  agentTag("Submit agent", col(3) - 0.1, bw + 0.2, 1);
  s.addText("Response and Follow-up agent", { x: ox - 0.1, y: ly(1) - 0.4, w: ow + 0.1, h: 0.38, fontFace: BODY, fontSize: 12, bold: true, color: BLUE, align: "center", valign: "middle", margin: 0, isTextBox: true, objectName: "Agent tag Response" });
  // One spine from Response to the three outcomes
  const sx = ox - 0.3;
  arrow(s, col(4) + bw + 0.04, cy(2), sx, cy(2), { noHead: true, name: "Branch stem" });
  arrow(s, sx, cy(2), sx, cy(0), { noHead: true, name: "Branch spine" });
  [0, 1, 2].forEach((l) => arrow(s, sx, cy(l), ox - 0.04, cy(l), { name: `Branch ${l + 1}` }));
  // More information loops back to Gather
  const yl = ly0 + 3 * lh - 0.14;
  elbow(s, [[ox + ow / 2, ly(2) + bh + 0.04], [ox + ow / 2, yl], [col(1) + bw / 2, yl], [col(1) + bw / 2, ly(1) + bh + 0.04]], { color: BLUE, dash: "dash", name: "More information loop" });
}
source(s, "Sources: CMS-0057-F; HL7 Da Vinci PAS and CDex; KANINI Context guardrail GR-AI-02");
s.addNotes([
  "One order in one sequence. The agent checks whether PA is needed and gathers the evidence. A person approves before anything is sent: the clinician signs the clinical answers and staff approve the submission.",
  "The payer answers in one of three ways. Approved: the authorization number goes back to the EHR. More information: the agent gathers the requested items (dashed line) and a person approves them again before they are sent. Denied: the payer gives a specific reason, and a person chooses between resubmitting, peer-to-peer review and appeal.",
  "Each step is labelled with the agent that does it: the Check and Gather agent, the Submit agent, and the Response and Follow-up agent (a design review suggestion to split the work into agents). A person still approves every send.",
  "This follows GR-AI-02: no adverse decision on care or coverage is fully automated. Partial approvals also need a person's choice.",
  "Payers under CMS-0057-F must give a specific denial reason from 2026, and decide within 72 hours (expedited) or 7 calendar days (standard) [3]. In ePA, more information is answered through CDex [105][106].",
].join("\n"));

// ---------- 8. A set of agents on one shared platform ----------
s = pres.addSlide({ masterName: "KANINI_TITLE_ONLY" });
title(s, "A set of agents on one platform, each usable alone");
{
  const top = TOP + 0.05, P = { x: MX, w: 2.55 }, O = { x: 3.75, w: 2.15 }, A = { x: 6.35, w: R - 6.35 };
  const ah = 0.76, ap = 0.86, total = 3 * ap + ah;
  text(s, "Where it plugs in", P.x, top - 0.02, P.w, 0.26, { size: 12, head: true, bold: true, color: MUTED, name: "Plug heading" });
  text(s, "What runs the steps", O.x, top - 0.02, O.w, 0.26, { size: 12, head: true, bold: true, color: MUTED, name: "Orch heading" });
  text(s, "The agents", A.x, top - 0.02, A.w, 0.26, { size: 12, head: true, bold: true, color: MUTED, name: "Agents heading" });
  const y0 = top + 0.32;
  const plugs = [["Most EHRs", "A SMART app; CDS Hooks where offered"], ["An EHR with its own ePA", "FHIR API"], ["Billing or front desk", "REST API"], ["An AI assistant", "MCP server"]];
  plugs.forEach(([t, d], i) => {
    const y = y0 + i * ap;
    box(s, `Plug ${i + 1}`, P.x, y, P.w, ah, t, d, "staff", { size: 13 });
    arrow(s, P.x + P.w + 0.05, y + ah / 2, O.x - 0.05, y + ah / 2, { name: `Plug arrow ${i + 1}` });
  });
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: O.x, y: y0, w: O.w, h: total, rectRadius: 0.08, fill: { color: BLUE }, line: { color: BLUE }, objectName: "Orchestrator" });
  s.addText([{ text: "Orchestrator", options: { fontFace: HEAD, bold: true, fontSize: 15, breakLine: true, paraSpaceAfter: 6 } }, { text: "Runs the agents in order for each request", options: { fontFace: BODY, fontSize: 12 } }], { x: O.x + 0.15, y: y0 + 0.2, w: O.w - 0.3, h: 1.2, color: "FFFFFF", align: "center", valign: "top", margin: 0, isTextBox: true, objectName: "Orchestrator text" });
  box(s, "Person approves", O.x + 0.15, y0 + total - 0.75, O.w - 0.3, 0.55, "A person approves", "before sending", "person", { size: 12 });
  const agents = [
    ["Check and Gather", "Finds out if PA is needed and collects the evidence this payer wants"],
    ["Submit", "Uses ePA when the payer offers it; otherwise X12 278, a portal package, fax, or esMD for Original Medicare"],
    ["Response and Follow-up", "Tracks deadlines, answers requests for more information, drafts appeals"],
    ["Review (health plans only)", "Approves clear cases; sends the rest to a clinician. Never denies alone."],
  ];
  agents.forEach(([t, d], i) => {
    const y = y0 + i * ap;
    s.addText([
      { text: t, options: { fontFace: HEAD, bold: true, fontSize: 13, breakLine: true } },
      { text: d, options: { fontFace: BODY, fontSize: 12 } },
    ], { shape: pres.shapes.ROUNDED_RECTANGLE, rectRadius: 0.08, x: A.x, y, w: A.w, h: ah, fill: { color: i === 3 ? "FFFFFF" : BLUE }, line: { color: BLUE, width: 1.5, dashType: i === 3 ? "dash" : "solid" }, color: i === 3 ? BLUE : "FFFFFF", align: "left", valign: "middle", margin: [4, 14, 4, 14], objectName: `Agent ${t}` });
    arrow(s, O.x + O.w + 0.05, y + ah / 2, A.x - 0.05, y + ah / 2, { name: `Orch arrow ${i + 1}` });
  });
  // Shared base under the orchestrator and the agents
  const by = y0 + total + 0.2, bh = 0.75, bx = O.x, bw2 = R - O.x;
  s.addShape(pres.shapes.RECTANGLE, { x: bx, y: by, w: bw2, h: bh, fill: { color: MIST }, line: { type: "none" }, objectName: "Shared base" });
  text(s, "Shared by all agents: payer settings and rules, an audit log of every step, and add-ons such as reading faxed documents.", bx + 0.3, by, bw2 - 0.6, bh, { size: 14, name: "Shared base text" });
}
source(s, "Each agent can be offered on its own. Sources: KANINI analysis; HL7 Da Vinci CRD, DTR, PAS, CDex; 42 CFR 422.566(d)");
s.addNotes([
  "Presented as a design option for discussion; the single-agent design meets the same brief.",
  "A design review suggestion: build the PA work as a set of agents on one shared platform, rather than one agent. Each agent has one job, can be tested and sold on its own, and the same set can serve a provider or a payer through a persona setting (document Part 7).",
  "Left to right: the plug-in points are unchanged (CDS Hooks with a SMART app, a FHIR API, a REST API, an MCP server) [5][6][7][116]. The orchestrator runs the steps in order on one case record, and a person approves every send.",
  "The agents. Check and Gather decides whether PA is needed (the payer's CRD answer decides when offered; the rule store is the backup) and builds this payer's evidence, including DTR answers saved as a QuestionnaireResponse [5][112]. Submit has one adapter per payer channel and one routing rule: ePA (PAS, a FHIR Claim bundle) when the payer offers it; otherwise X12 278 through a clearinghouse, a portal package or fax that staff send, or esMD for Original Medicare. The three routes become payer configuration, and the PAS adapter is built first [7][57][30]. Response and Follow-up reads the ClaimResponse or reply, tracks clocks, answers requests for more information (PAS Task, CDex $submit-attachment) and drafts appeals [7][105][106].",
  "Review is for the payer persona only. It may approve clear cases automatically: CMS expects some decisions in real time, with others needing clinical review, and the 2025 industry pledge commits to real-time approvals for more requests [129][15]. Anything else goes to a clinician. It never denies on medical necessity: for Medicare Advantage, such adverse decisions must be reviewed by a physician or other appropriate health care professional (42 CFR 422.566(d)) [20], and CMS says algorithms may assist but decisions must rest on the individual's circumstances [17]. California SB 1120 says AI tools may not supplant provider decision making [40]; Maryland and Nebraska have similar laws (document Part 7) [130][131].",
  "The shared base holds the payer configuration (routes, rule store, endpoints), the audit log, and plug-in capabilities such as document AI for faxed or scanned records, whose output a person checks (Part 7).",
  "Connectors research (separate pack): all seven major EHRs checked offer FHIR R4 and a SMART app launch, but order-time CDS Hooks was confirmed only for Epic, which also runs CRD, DTR and PAS itself. Hence the label 'Most EHRs: a SMART app; CDS Hooks where offered'.",
].join("\n"));

// ---------- 9. Build time and run time ----------
s = pres.addSlide({ masterName: "KANINI_TITLE_ONLY" });
title(s, "KANINI Context guides the build; the agents run on client data");
{
  const y = TOP + 0.15, h = 4.1, lw = 4.6, rx = MX + lw + 1.5, rw = R - rx;
  s.addShape(pres.shapes.RECTANGLE, { x: MX, y, w: lw, h, fill: { color: MIST }, line: { type: "none" }, objectName: "Build time panel" });
  s.addShape(pres.shapes.RECTANGLE, { x: rx, y, w: rw, h, fill: { color: MIST }, line: { type: "none" }, objectName: "Run time panel" });
  text(s, "Build time", MX + 0.3, y + 0.25, lw - 0.6, 0.3, { size: 14, head: true, bold: true, color: BLUE, name: "Build heading" });
  text(s, "Run time, in the client's environment", rx + 0.3, y + 0.25, rw - 0.6, 0.3, { size: 14, head: true, bold: true, color: BLUE, name: "Run heading" });
  box(s, "KANINI Context", MX + 0.3, y + 0.85, lw - 0.6, 1.1, "KANINI Context", "Rules, standards, patterns and quality gates", "staff", { size: 15, detailSize: 13 });
  arrow(s, MX + lw / 2, y + 2.0, MX + lw / 2, y + 2.6, { name: "Guides" });
  box(s, "Delivery team", MX + 0.3, y + 2.65, lw - 0.6, 1.1, "Team that builds the agents", "Design, code, tests", "staff", { size: 15, detailSize: 13 });
  const ax = rx + 0.3, aw = 2.15, acy = y + 2.35;
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: ax, y: y + 0.7, w: aw, h: 3.25, rectRadius: 0.08, fill: { color: BLUE }, line: { color: BLUE }, objectName: "PA agents" });
  text(s, "PA agents, deployed", ax, y + 0.78, aw, 0.32, { size: 13, head: true, bold: true, color: "FFFFFF", align: "center", name: "Agents title" });
  ["Check and Gather", "Submit", "Response and Follow-up", "Review (health plans)"].forEach((t, i) => {
    s.addText(t, { shape: pres.shapes.ROUNDED_RECTANGLE, rectRadius: 0.05, x: ax + 0.15, y: y + 1.2 + i * 0.66, w: aw - 0.3, h: 0.54, fill: { color: "FFFFFF" }, line: { color: "FFFFFF" }, fontFace: HEAD, fontSize: 12, bold: true, color: BLUE, align: "center", valign: "middle", margin: 2, objectName: `Agent ${t}` });
  });
  const ox = ax + aw + 0.4, ow = R - 0.3 - ox;
  [["Client data", "Rule store or search index (RAG)"], ["EHR", "Orders and chart"], ["Payer systems", "ePA, X12 278 and esMD"]].forEach(([t, d], i) => {
    const by = y + 0.85 + i * 1.1;
    box(s, t, ox, by, ow, 0.85, t, d, "staff", { size: 13 });
    arrow(s, ax + aw + 0.05, acy, ox - 0.05, by + 0.425, { noHead: true, name: `Link ${t}` });
  });
  arrow(s, MX + lw - 0.25, y + 3.2, ax - 0.05, acy, { color: BLUE, width: 2.25, name: "Release arrow" });
  text(s, "Release", MX + lw + 0.25, y + 3.05, 1.0, 0.3, { size: 13, bold: true, color: BLUE, align: "center", name: "Release label" });
}
source(s, "Source: KANINI analysis");
s.addNotes([
  "Build time: KANINI Context holds the regulations, standards, patterns and gates that tell the delivery team what a PA agent must implement, for example CMS-0057-F, CRD, DTR and PAS, the guardrails and the human review gates.",
  "Run time: the deployed agents (Check and Gather, Submit, Response and Follow-up, and Review for health plans) work inside the client's environment, with the client's own data (the payer-rule store, or a RAG index), the EHR and the payer systems. The only link from build time to run time is the release. The deployed agent does not call KANINI Context.",
  "The rule store is curated in its own pipeline and updated by release. The agent can send de-identified signals back to curation, such as where CRD and the store disagree, without sending patient data anywhere.",
  "This split is to be confirmed: does the deployed agent never call KANINI Context, and does the rule store ship as the client's own run-time data?",
].join("\n"));

// ---------- 10. Provider or payer first: two options ----------
s = pres.addSlide({ masterName: "KANINI_TITLE_ONLY" });
title(s, "Provider or payer first: two options on the table");
{
  const y = TOP + 0.05, h = 4.75, lw = 7.15, rx = MX + lw + 0.35, rw = R - rx;
  // Option A, recommended
  s.addShape(pres.shapes.RECTANGLE, { x: MX, y, w: lw, h, fill: { color: "FFFFFF" }, line: { color: BLUE, width: 1.5 }, objectName: "Option A" });
  text(s, "Option A: start with clinics, ready for health plans", MX + 0.25, y + 0.15, 5.4, 0.3, { size: 14, head: true, bold: true, color: BLUE, name: "Option A heading" });
  tag(s, "Recommended", MX + lw - 1.65, y + 0.15, 1.4, { name: "Recommended tag" });
  text(s, "The same agents serve both; a setting chooses whose side they work for.", MX + 0.25, y + 0.5, lw - 0.5, 0.3, { size: 14, name: "Option A line" });
  const hdr = (t) => ({ text: t, options: { bold: true, color: "FFFFFF", fill: { color: BLUE }, fontFace: HEAD, fontSize: 12 } });
  const rh = (t) => ({ text: t, options: { bold: true, color: BLUE, fill: { color: MIST }, fontFace: HEAD, fontSize: 12 } });
  const c = (t) => ({ text: t, options: { color: INK, fontSize: 12 } });
  s.addTable([
    [{ text: "Agent", options: { bold: true, color: "FFFFFF", fill: { color: BLUE }, fontFace: HEAD, fontSize: 12 } }, hdr("For a clinic (provider)"), hdr("For a health plan (payer)")],
    [rh("Check and Gather"), c("Finds out if PA is needed and collects the evidence from the chart"), c("Tells clinics what PA needs and which documents to send")],
    [rh("Submit"), c("Sends the request by each payer's channel"), c("Receives requests through the plan's ePA system")],
    [rh("Response and Follow-up"), c("Tracks deadlines, answers questions and drafts appeals"), c("Asks clinics for more documents and tracks its own deadlines")],
    [rh("Review"), c("Not used"), c("Approves clear cases and sends the rest to a clinician")],
  ], { x: MX + 0.25, y: y + 0.95, w: lw - 0.5, colW: [1.75, 2.45, 2.45], rowH: [0.4, 0.8, 0.7, 0.8, 0.7], border: { type: "solid", pt: 0.75, color: RULE }, valign: "middle", margin: [0.03, 0.1, 0.03, 0.1], fontFace: BODY, objectName: "Persona table" });
  // Option B
  s.addShape(pres.shapes.RECTANGLE, { x: rx, y, w: rw, h, fill: { color: MIST }, line: { type: "none" }, objectName: "Option B" });
  s.addText([
    { text: "Option B: help health plans meet the new federal rule", options: { fontFace: HEAD, bold: true, fontSize: 14, color: INK, breakLine: true, paraSpaceAfter: 12 } },
    { text: "Health plans covered by the CMS rule (CMS-0057-F) must offer electronic prior authorization by 1 January 2027.", options: { fontSize: 14, breakLine: true, paraSpaceAfter: 12 } },
    { text: "In a February 2026 industry survey, 1 in 10 had not started.", options: { fontSize: 14, breakLine: true, paraSpaceAfter: 12 } },
    { text: "The KANINI CoE already has a pattern for this (PAT-PA-API), so KANINI could build these systems for plans.", options: { fontSize: 14 } },
  ], { x: rx + 0.3, y: y + 0.2, w: rw - 0.6, h: h - 0.4, fontFace: BODY, color: INK, valign: "top", margin: 0, isTextBox: true, objectName: "Option B text" });
}
source(s, "Sources: CMS-0057-F; WEDI survey (March 2026); HL7 Da Vinci CRD, DTR, PAS, CDex; 42 CFR 422.566(d); KANINI Context PAT-PA-API");
s.addNotes([
  "This is decision 1: provider or payer first. Both options stay open; option A is recommended.",
  "Option A, provider first and payer-ready (a design review suggestion): the same agents serve both, with a persona setting. Provider persona: the value is where EHR-native ePA stops: payers without ePA, deadlines, requests for more information, appeals, and evidence from free-text notes [65]. Demand follows HTI-4 certification and the ePA measure, optional with bonus points in 2027 and mandatory from 2028; from 2028 the MIPS measure needs modules certified to (g)(31) to (g)(33) [13][15]. Payer persona: answers CRD and DTR from its rules, receives through its PAS API, asks for more documents through CDex [105][106]. Its Review agent may approve, but adverse medical-necessity decisions need a physician or other appropriate professional for Medicare Advantage (42 CFR 422.566(d)) [20], and decisions must rest on the individual case [17].",
  "Option B, payer-side API build: impacted payers must offer the Prior Authorization API from 1 January 2027 (managed care by rating period, exchange plans by plan year) [3][66]. A WEDI survey fielded in February 2026 found 10 percent of payers had not started, down from 33 percent in October 2025 [72]; the CAQH 2025 Index found 63 percent of medical plans still developing their ePA FHIR APIs [27][86]. KANINI Context already has a payer-side pattern, PAT-PA-API (document Part 4). If CMS-0062-P is finalized, FHIR replaces X12 278 for HIPAA PA transactions, which brings more payer work [67]. Effort: FHIR services over payer systems and conformance testing with the Inferno kits [1].",
].join("\n"));

// ---------- 11. Recommendation and decisions ----------
s = pres.addSlide({ masterName: "KANINI_TITLE_ONLY" });
title(s, "Recommendation and decisions needed");
{
  const y = TOP, h = 4.7, lw = 5.4;
  s.addShape(pres.shapes.RECTANGLE, { x: MX, y, w: lw, h, fill: { color: BLUE }, line: { type: "none" }, objectName: "Recommendation panel" });
  const rec = [
    "Start with Route A. The agent's connection to payers' ePA systems comes first.",
    "Build for clinics first, as separate agents with a setting for health plans.",
    "When the payer answers whether PA is needed, its answer is final. A person approves every request before it is sent.",
  ];
  const runs = [{ text: "Recommendation", options: { fontFace: HEAD, bold: true, fontSize: 16, breakLine: true, paraSpaceAfter: 16 } }];
  rec.forEach((t, i) => runs.push({ text: t, options: { bullet: { indent: 20 }, fontSize: 17, breakLine: i < rec.length - 1, paraSpaceAfter: 20 } }));
  s.addText(runs, { x: MX + 0.4, y: y + 0.4, w: lw - 0.8, h: h - 0.8, fontFace: BODY, color: "FFFFFF", valign: "top", margin: 0, isTextBox: true, objectName: "Recommendation text" });
  const dx = MX + lw + 0.6, dw = R - dx;
  text(s, "Decisions needed", dx, y + 0.05, dw, 0.3, { size: 16, head: true, bold: true, color: BLUE, name: "Decisions heading" });
  const dec = [
    "Start with clinics or with health plans, and which client",
    "One agent, or a set of agents (a set is suggested)",
    "Which route and which agent to build first",
    "Which service to pilot",
  ];
  dec.forEach((t, i) => {
    const ry = y + 0.55 + i * 0.95;
    s.addShape(pres.shapes.LINE, { x: dx, y: ry, w: dw, h: 0, line: { color: RULE, width: 0.75 }, objectName: `Decision rule ${i + 1}` });
    text(s, String(i + 1), dx, ry + 0.15, 0.45, 0.65, { size: 22, head: true, bold: true, color: BLUE, name: `Decision number ${i + 1}` });
    text(s, t, dx + 0.55, ry + 0.15, dw - 0.55, 0.65, { size: 17, name: `Decision ${i + 1}` });
  });
  s.addShape(pres.shapes.LINE, { x: dx, y: y + 0.55 + dec.length * 0.95, w: dw, h: 0, line: { color: RULE, width: 0.75 }, objectName: "Decision rule end" });
}
source(s, "Sources: KANINI analysis; CMS-0057-F; ONC HTI-4; Availity access agreement");
s.addNotes([
  "Recommendation: start with Route A (ePA), so the Submit agent's PAS adapter comes first and the other channels follow; build the provider flow first, as separate agents with a persona setting, so the payer flow can follow on the same platform (slides 9 and 11).",
  "Decision 1 is provider or payer first (slide 11, both options open). Decision 2 is a design review suggestion: build a set of agents rather than one agent, so each can be built, tested and offered on its own; views are welcome, and the single-agent design meets the same brief. Decision 3: which route first, and which agent first (Check and Gather already exists in part in the prototype).",
  "Why the provider flow first: a provider-side ePA flow on CRD, DTR and PAS, because the date and the standards are fixed and provider demand follows HTI-4 certification and the ePA measure, optional in 2027 and mandatory in 2028 [3][13][15].",
  "When the payer offers CRD, its answer is the authority. The rule store is the backup for payers without CRD, and an early warning when the two disagree, for example after a payer's policy changes. Other payers go to X12 278 through a clearinghouse or esMD, then website or fax packages, always with a person's approval [30][57]. The agent's lasting value is where EHR-native ePA stops [65].",
  "Pilot service: choose one service across two or three payers, at least one with a live Medicare Advantage FHIR API and one reached through X12 278 or a website package. Drugs are one factor in the choice: CMS-0057-F excludes them until CMS-0062-P is final [3][11][12]. Volume, payer readiness and the client's needs are others.",
  "What would change the provider-side view: if the target client is mostly commercial and its EHR already runs native ePA for its main Medicare Advantage plans, Route B would pay back sooner (document Part 5).",
].join("\n"));

// ---------- 13. Five additions ----------
s = pres.addSlide({ masterName: "KANINI_TITLE_ONLY" });
title(s, "Five additions to KANINI Context, and where each goes");
{
  const hdr = (t) => ({ text: t, options: { bold: true, color: "FFFFFF", fill: { color: BLUE }, fontFace: HEAD, fontSize: 13 } });
  const sec = (t, f) => ({ text: [
    { text: t, options: { bold: true, fontFace: HEAD, fontSize: 13, color: BLUE, breakLine: true } },
    { text: f, options: { fontFace: BODY, fontSize: 12, color: MUTED } },
  ], options: { fill: { color: MIST } } });
  const c = (t) => ({ text: t, options: { color: INK, fontSize: 13 } });
  s.addTable([
    [hdr("Where in KANINI Context"), hdr("What to add"), hdr("Why it matters")],
    [sec("Regulations", "regulations.yaml"), c("Apply the federal PA rule (CMS-0057-F) to clinic-side projects too"), c("Today it reaches only payer projects, so a clinic-side team misses the deadlines and the 2027 rule")],
    [sec("Regulations", "regulations.yaml"), c("Add the proposed rule on drugs and standards (CMS-0062-P), marked as not final"), c("If it becomes final, drugs join ePA and FHIR replaces X12 278")],
    [sec("Standards", "standards.yaml"), c("Pin both versions of the ePA standards: 2.0.1 and 2.2"), c("Certified EHRs use 2.0.1 and payers move to 2.2, so agents must handle both")],
    [sec("Patterns", "patterns folder"), c("Add a clinic-side PA pattern next to the payer-side one (PAT-PA-API)"), c("The only PA pattern today is for health plans")],
    [sec("Guardrails", "next to GR-AI-02"), c("No website bots; a named person approves; share only allowed chart data"), c("Builds these limits into every PA project's quality gates")],
  ], { x: MX, y: TOP, w: CW, colW: [2.6, 4.6, 4.63], rowH: [0.45, 0.82, 0.78, 0.78, 0.78, 0.78], border: { type: "solid", pt: 0.75, color: RULE }, valign: "middle", margin: [0.05, 0.15, 0.05, 0.15], fontFace: BODY, objectName: "Additions table" });
}
source(s, "Sources: KANINI analysis (KANINI Context files under packs/healthcare); HL7 Da Vinci package lists; 45 CFR 170.215; CMS-0062-P");
s.addNotes([
  "These are the top proposed additions from Part 4 of the document, shown by the KANINI Context section they belong to: regulations, standards, patterns and guardrails (the sections a building team draws on). Files are under packs/healthcare in the KANINI Context repository. Each goes to council review through the normal pull request path.",
  "1. Today CMS-0057-F in KANINI Context applies only when the client is a payer, so a provider-side team would not be told about the decision clocks, denial reasons or the 2027 API [3].",
  "2. CMS-0062-P would add drugs to the PA APIs and make FHIR (CRD, DTR, PAS) the HIPAA standard in place of X12 278, 24 months after a final rule. It is still proposed [11][12][67].",
  "3. The Da Vinci standards have no pinned versions. Current versions are CRD 2.2.1, DTR 2.2.0 and PAS 2.2.1; HTI-4 certified 2.0.1; CMS-0057-F named 2.0.1, 2.0.0 and 2.0.1. An agent must handle both while payers and EHRs move at different speeds [3][5][6][7][68][69][122].",
  "4. A provider-side pattern would sit next to PAT-PA-API, which is payer-side only; today the only PA pattern serves payers.",
  "5. The guardrails: never automate payer websites against their terms [30]; no submission or appeal leaves without a named person's approval, and silence in the rules is never 'no PA'; apply the client's sharing rules, including Part 2 records, before chart data goes to a payer [115].",
].join("\n"));

// ---------- 13. Closing ----------
s = pres.addSlide({ masterName: "KANINI_END" });
s.addText("Thank you", { placeholder: "title" });
s.addText("KANINI Software Solutions", { placeholder: "contact" });
s.addNotes("Close by restating the four decisions needed: provider or payer first and the target client; one agent or a set of agents; which route and which agent to build first; and which service to pilot. The full document, PA_END_TO_END.md, has all sources.");

// ---------- Appendix ----------
s = pres.addSlide({ masterName: "KANINI_SECTION" });
s.addText("A", { placeholder: "number" });
s.addText("Appendix", { placeholder: "title" });
s.addText("Detail behind the agents and their plug-in points", { placeholder: "subtitle" });
s.addNotes("Appendix: the inside of the PA agent, and the four plug-in options in detail.");

// ---------- A0. Glossary ----------
s = pres.addSlide({ masterName: "KANINI_TITLE_ONLY" });
title(s, "Terms used in this deck");
{
  const left = [
    ["ePA", "Electronic PA: request and answer by API"],
    ["CMS-0057-F", "Rule: Route A plans offer ePA by 2027"],
    ["CMS-0062-P", "Proposed: adds drugs, replaces X12 278"],
    ["CRD, DTR, PAS", "ePA standards: check, form, send"],
    ["X12 278", "HIPAA standard electronic PA request"],
    ["Clearinghouse", "Relays X12 278 between clinics and payers"],
    ["esMD", "CMS system for sending to Medicare"],
    ["MAC", "Medicare contractor that reviews a region"],
    ["LCD", "Regional Medicare coverage rule"],
    ["ERISA", "Federal law for employer health plans"],
    ["Medicare Advantage", "Private plans giving Medicare benefits"],
    ["Original Medicare", "Government-run Medicare, via MACs"],
    ["CDex", "Da Vinci standard for sending records"],
    ["X12 275", "Standard for sending an attachment"],
  ];
  const right = [
    ["EHR", "The clinic's electronic health record"],
    ["FHIR", "HL7 standard for health data by API"],
    ["CDS Hooks", "Lets the EHR call a service at order time"],
    ["SMART on FHIR", "Standard for apps launched inside the EHR"],
    ["REST API", "Plain web API for other systems"],
    ["MCP server", "Interface that AI assistants can call"],
    ["Rule store", "Client's reviewed payer rules"],
    ["RAG", "A search index the agent can look up"],
    ["KANINI Context", "Build-time rules, standards and patterns"],
    ["PAT-PA-API", "KANINI Context's payer-side PA pattern"],
    ["HTI-4", "ONC rule certifying EHR support for ePA"],
    ["UTN", "Medicare tracking number for the claim"],
    ["Orchestrator", "Runs the agents' steps in order"],
    ["Document AI", "Reads faxed or scanned pages into data"],
  ];
  const tw = (CW - 0.4) / 2;
  const rows = (list) => list.map(([t, d], i) => [
    { text: t, options: { bold: true, color: BLUE, fontFace: HEAD, fontSize: 12, fill: { color: i % 2 ? "FFFFFF" : MIST } } },
    { text: d, options: { color: INK, fontSize: 12, fill: { color: i % 2 ? "FFFFFF" : MIST } } },
  ]);
  [left, right].forEach((list, c) => s.addTable(rows(list), { x: MX + c * (tw + 0.4), y: TOP, w: tw, colW: [2.15, tw - 2.15], rowH: 0.34, border: { type: "none" }, valign: "middle", margin: [0.02, 0.12, 0.02, 0.12], fontFace: BODY, objectName: `Glossary ${c + 1}` }));
}
source(s, "Sources: KANINI analysis; CMS-0057-F; CMS-0062-P; HL7 Da Vinci; ONC HTI-4; CMS esMD");
s.addNotes("Plain definitions of the terms on the slides, so a reader who is new to prior authorization can follow every slide. All definitions follow PA_END_TO_END.md (Parts 1, 3, 4 and 6).");

// ---------- A1. Inside each agent ----------
s = pres.addSlide({ masterName: "KANINI_TITLE_ONLY" });
title(s, "Inside each agent: what it takes, gives and needs");
{
  const hdr = (t) => ({ text: t, options: { bold: true, color: "FFFFFF", fill: { color: BLUE }, fontFace: HEAD, fontSize: 12 } });
  const rh = (t) => ({ text: t, options: { bold: true, color: BLUE, fill: { color: MIST }, fontFace: HEAD, fontSize: 12 } });
  const c = (t) => ({ text: t, options: { color: INK, fontSize: 12 } });
  const ph = (t) => ({ text: t, options: { color: INK, fontSize: 12, fill: { color: "EEF5DA" } } });
  s.addTable([
    [{ text: "", options: { fill: { color: "FFFFFF" } } }, hdr("What it does"), hdr("What it takes in"), hdr("What it gives back"), hdr("What it uses"), hdr("Where a person decides")],
    [rh("Check and Gather"), c("Decides if PA is needed and builds the evidence"), c("The order, the chart and the payer's settings"), c("The payer's answer and the completed form"), c("CRD, DTR, the rule store, document reading"), ph("The clinician signs the answers")],
    [rh("Submit"), c("Sends the request by the payer's channel"), c("The approved request"), c("A PAS request, an X12 278, an esMD upload or a package"), c("One connector per channel"), ph("Staff approve before sending")],
    [rh("Response and Follow-up"), c("Follows the request to the end"), c("The payer's reply, by any channel"), c("Status, replies to requests, appeal drafts"), c("A deadline tracker; CDex for documents"), ph("A person decides on every denial")],
    [rh("Review (health plans only)"), c("Sorts incoming requests"), c("The request and its attachments"), c("An approval, or a case for a clinician"), c("Plan rules, document reading"), ph("A clinician makes every denial")],
  ], { x: MX, y: TOP, w: CW, colW: [1.95, 1.9, 2.0, 2.1, 1.9, 1.98], rowH: [0.45, 0.74, 0.74, 0.74, 0.74], border: { type: "solid", pt: 0.75, color: RULE }, valign: "middle", margin: [0.04, 0.1, 0.04, 0.1], fontFace: BODY, objectName: "Agents table" });
  factPanel(s, MX, 5.1, CW, 1.35, [["Limits on the Review agent", "It can approve, but it never denies on medical necessity. For Medicare Advantage, a physician or other qualified professional must review such a denial, and each decision must rest on the patient's own case. California law also bars AI from replacing the clinician's decision."]]);
}
source(s, "Sources: HL7 Da Vinci CRD, DTR, PAS, CDex; 42 CFR 422.566(d); CMS UM FAQ (6 February 2024); California CDI SB 1120 guidance");
s.addNotes([
  "One row per agent: its purpose, what it takes in, what it gives out, the tools it uses, and where a person decides (a design review suggestion to split the work this way; document Part 7).",
  "There is no HIPAA attachments standard for prior authorization: the March 2026 final rule (CMS-0053-F) adopted attachments standards for claims only [125]. In ePA, PA attachments travel through PAS and CDex [106][127].",
  "Hand-offs use standard data. Check and Gather passes the CRD answer and the DTR QuestionnaireResponse [5][112]. Submit sends a PAS Claim bundle through $submit, or an X12 278 [7][8]. Response and Follow-up reads the ClaimResponse; when a payer pends a request, PAS creates a Task for each item requested, and the answer goes back through CDex $submit-attachment [105][106].",
  "Review agent limits. For Medicare Advantage, an adverse decision based on medical necessity must be reviewed by a physician or other appropriate health care professional (42 CFR 422.566(d)) [20]. CMS's February 2024 FAQ says MA plans may use algorithms to assist, but decisions must rest on the individual patient's circumstances [17]. California SB 1120 says AI tools may not supplant provider decision making, and medical necessity decisions are made only by a licensed physician or health care professional [40][79]. Maryland says an AI or algorithm may not deny, delay or modify services [130]; Nebraska says AI may not be the sole basis of a medical-necessity denial [131]. So the Review agent approves clear cases or prepares the case; a clinician decides every denial.",
  "Every agent writes to the shared audit log: rule references, what was sent and to whom, who approved, the clock and the response; kept at least six years [117].",
].join("\n"));

// ---------- A2. Plug-in options in detail ----------
s = pres.addSlide({ masterName: "KANINI_TITLE_ONLY" });
title(s, "Different connectors, the same agents behind them");
{
  const cards = [
    ["SMART + CDS Hooks", "Most EHRs", "An app in the EHR; order-time checks where allowed"],
    ["FHIR API", "EHRs with ePA", "Adds backup channels and appeals"],
    ["REST API", "Billing tools", "Includes overnight screening"],
    ["MCP server", "An AI assistant", "A person still approves sending"],
  ];
  const w = 2.75, gap = (CW - 4 * w) / 3, y = TOP + 0.5, h = 1.75;
  tag(s, "Start here for clinics", MX, TOP, w, { h: 0.32, name: "Provider tag" });
  tag(s, "Start here for other apps", MX + w + gap, TOP, 3 * w + 2 * gap, { h: 0.32, name: "Other apps tag" });
  const by = y + h + 0.4, bh = 0.6;
  cards.forEach(([tech, host, d], i) => {
    const x = MX + i * (w + gap);
    s.addShape(pres.shapes.RECTANGLE, { x, y, w, h, fill: { color: MIST }, line: { type: "none" }, objectName: `Card ${i + 1}` });
    text(s, tech, x + 0.22, y + 0.15, w - 0.4, 0.38, { size: 15, head: true, bold: true, color: BLUE, name: `Card ${i + 1} tech` });
    text(s, [{ text: "Used by: ", options: { color: MUTED } }, { text: host, options: { bold: true } }], x + 0.22, y + 0.6, w - 0.4, 0.3, { size: 13, name: `Card ${i + 1} host` });
    text(s, d, x + 0.22, y + 1.05, w - 0.4, 0.55, { size: 13, valign: "top", name: `Card ${i + 1} text` });
    arrow(s, x + w / 2, y + h + 0.05, x + w / 2, by - 0.05, { color: BLUE, name: `Connector arrow ${i + 1}` });
  });
  s.addText([
    { text: "The same agents and rules: ", options: { bold: true, fontFace: HEAD } },
    { text: "Check and Gather, Submit, Response and Follow-up", options: { fontFace: BODY } },
  ], { shape: pres.shapes.ROUNDED_RECTANGLE, rectRadius: 0.08, x: MX, y: by, w: CW, h: bh, fill: { color: BLUE }, line: { color: BLUE }, fontSize: 15, color: "FFFFFF", align: "center", valign: "middle", margin: 4, objectName: "Same agents bar" });
  const py = by + bh + 0.3, ph = 1.3, half = (CW - 0.3) / 2;
  const panel = (x, head, items, name) => {
    s.addShape(pres.shapes.RECTANGLE, { x, y: py, w: half, h: ph, fill: { color: "FFFFFF" }, line: { color: RULE, width: 1 }, objectName: name });
    const runs = [{ text: head, options: { fontFace: HEAD, bold: true, fontSize: 14, color: BLUE, breakLine: true, paraSpaceAfter: 6 } }];
    runs.push({ text: items, options: { fontSize: 14 } });
    s.addText(runs, { x: x + 0.3, y: py + 0.18, w: half - 0.6, h: ph - 0.3, fontFace: BODY, color: INK, valign: "top", margin: 0, isTextBox: true, objectName: `${name} text` });
  };
  panel(MX, "What the host app must provide", "Patient and order details, access to the chart, the signed-in user, and a screen to approve.", "Host panel");
  panel(MX + half + 0.3, "How it is delivered", "Runs in the client's own environment with secure sign-in (SMART and OAuth). Registered with each EHR vendor, then switched on by each hospital or practice.", "Delivery panel");
}
source(s, "Sources: KANINI analysis; HL7 CDS Hooks 2.0; Da Vinci CRD and PAS");
s.addNotes([
  "Four different connectors, one set of agents: whichever way an app connects, the same Check and Gather, Submit, and Response and Follow-up agents and the same rules run behind it. These are the same four plug-in points as slide 9, with the recommended starting point. The two lower panels list what the host app must provide (patient and order context, chart access through FHIR, the signed-in user through SMART sign-in, an approval screen) and how the agents are delivered [4][113][116]. Each EHR vendor registers the app, and then each hospital or practice must switch it on; some EHRs charge fees or need a contract for write access (connectors research, Part 1).",
  "For a provider organisation, start inside the EHR: a CDS Hooks service at order signing with a SMART on FHIR app for the form, approval and status. Clinicians and staff then never leave the EHR. CRD servers must answer most hooks within 5 seconds, so the agent needs a fallback card when a payer is slow [5][6][113][114].",
  "For a client that is another application, start with an API or the MCP server: that application already has its own screens and needs only the operations. An EHR that already has certified CRD, DTR and PAS clients uses a PAS-shaped FHIR API, and the agent adds routing, fallbacks, clocks and audit behind it [7][65]. Billing and front-desk systems use the REST API. AI assistants use the MCP server; submission tools need an approval token bound to a user, an order and a content hash.",
  "Connectors research (separate pack): CDS Hooks at order time was confirmed only for Epic; the other EHRs offer a SMART app launch. Each hospital or practice switches on the app after vendor registration.",
].join("\n"));

(async () => {
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("Wrote " + OUT);
})();
