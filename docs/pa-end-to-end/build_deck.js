// Builds PA_END_TO_END.pptx: "Prior authorization, end to end" (KANINI brand).
//
// Needs the KANINI brand kit (scripts/kanini_theme.js, scripts/apply_theme.js, assets/*.png)
// and pptxgenjs. Run:
//   KANINI_BRAND_DIR=/path/to/brand NODE_PATH=/path/to/node_modules node build_deck.js [out.pptx]
//
// All diagrams are native shapes and lines, so they stay editable in PowerPoint.
// Colour meaning, the same on every slide:
//   Integrity Blue fill  = the PA agent (what KANINI would build)
//   White fill, blue line = clinic systems, payer systems and channels
//   June bud fill        = a person decides or approves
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
const SKY = BRAND.skyBlue;
const MIST = BRAND.mist;
const MUTED = BRAND.muted;
const CW = 13.333 - 2 * MX; // content width 11.83 in

const pres = new pptxgen();
defineKaniniLayouts(pres);
pres.title = "Prior authorization, end to end";
pres.subject = "Prior authorization end to end: routes, system diagrams and recommendation";

// ---------- helpers ----------
const STYLE = {
  agent: { fill: BLUE, line: BLUE, color: "FFFFFF" },
  system: { fill: "FFFFFF", line: BLUE, color: INK },
  person: { fill: BUD, line: BUD, color: INK },
  soft: { fill: MIST, line: MIST, color: INK },
};

// A rounded box with a bold heading and an optional detail line, as one editable shape.
function box(s, name, x, y, w, h, title, detail, kind = "system", o = {}) {
  const st = STYLE[kind];
  const runs = [{ text: title, options: { fontFace: o.plain ? BODY : HEAD, bold: !o.plain, fontSize: o.titleSize || 14, breakLine: !!detail } }];
  if (detail) runs.push({ text: detail, options: { fontFace: BODY, fontSize: o.detailSize || 12 } });
  s.addText(runs, {
    shape: pres.shapes.ROUNDED_RECTANGLE, rectRadius: 0.1, x, y, w, h,
    fill: { color: st.fill }, line: { color: st.line, width: 1.5 },
    color: st.color, align: o.align || "center", valign: "middle", margin: 4,
    paraSpaceAfter: 2, objectName: name,
  });
}

// A straight arrow from (x1, y1) to (x2, y2).
function arrow(s, x1, y1, x2, y2, o = {}) {
  s.addShape(pres.shapes.LINE, {
    x: Math.min(x1, x2), y: Math.min(y1, y2), w: Math.abs(x2 - x1), h: Math.abs(y2 - y1),
    flipH: x2 < x1, flipV: y2 < y1,
    line: { color: o.color || MUTED, width: o.width || 2, endArrowType: o.noHead ? undefined : "triangle", dashType: o.dash || "solid" },
    objectName: o.name || "Arrow",
  });
}

// A path of segments; only the last one has an arrow head.
function elbow(s, pts, o = {}) {
  for (let i = 0; i < pts.length - 1; i++) {
    arrow(s, pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], { ...o, noHead: i < pts.length - 2 });
  }
}

function label(s, text, x, y, w, h, o = {}) {
  s.addText(text, {
    x, y, w, h, fontFace: o.head ? HEAD : BODY, fontSize: o.size || 12, bold: !!o.bold, italic: !!o.italic,
    color: o.color || INK, align: o.align || "left", valign: o.valign || "middle", margin: 0,
    fill: o.fill ? { color: o.fill } : undefined, isTextBox: true, objectName: o.name || "Label",
  });
}

// One-line caption that says what to notice.
function caption(s, text, y = 6.4) {
  s.addText([
    { text: "What to notice: ", options: { bold: true, color: BLUE } },
    { text, options: { color: INK } },
  ], { x: MX, y, w: CW, h: 6.85 - y, fontFace: BODY, fontSize: 14, margin: 0, valign: "middle", isTextBox: true, objectName: "Caption" });
}

// Small colour key, so the June bud meaning is explicit on every diagram slide.
function legend(s, x, y, items = ["agent", "system", "person"]) {
  const text = { agent: "PA agent", system: "Clinic or payer system", person: "A person decides" };
  let cx = x;
  for (const k of items) {
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: cx, y: y + 0.04, w: 0.3, h: 0.22, rectRadius: 0.04, fill: { color: STYLE[k].fill }, line: { color: STYLE[k].line, width: 1.25 }, objectName: `Legend swatch ${text[k]}` });
    label(s, text[k], cx + 0.38, y, 2.3, 0.3, { size: 12, color: MUTED, name: `Legend ${text[k]}` });
    cx += 0.38 + (text[k].length * 0.1) + 0.4;
  }
}

function sidePanel(s, name, x, y, w, h, heading, bullets) {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.12, fill: { color: MIST }, line: { type: "none" }, objectName: name });
  const runs = [{ text: heading, options: { fontFace: HEAD, bold: true, fontSize: 16, color: BLUE, breakLine: true, paraSpaceAfter: 8 } }];
  bullets.forEach((b, i) => runs.push({ text: b, options: { bullet: { indent: 14 }, breakLine: i < bullets.length - 1, paraSpaceAfter: 8 } }));
  s.addText(runs, { x: x + 0.25, y: y + 0.2, w: w - 0.45, h: h - 0.4, fontFace: BODY, fontSize: 14, color: INK, valign: "top", margin: 0, isTextBox: true, objectName: `${name} text` });
}

// Before and after: the same five steps, today (no agent) on top; below, three lanes show
// where the agent sits: between the clinic's EHR and staff, and the payer.
function beforeAfter(s, cfg) {
  const labW = 1.45, x0 = MX + labW + 0.1, colW = (CW - labW - 0.1) / 5, bw = colW - 0.3;
  const steps = ["1  Check", "2  Gather", "3  Submit", "4  Response", "5  Follow-up"];
  steps.forEach((t, i) => label(s, t, x0 + i * colW, 1.5, bw, 0.32, { size: 14, head: true, bold: true, color: BLUE, align: "center", name: `Step header ${i + 1}` }));
  // Today
  const r1 = 1.86, r1h = 0.95;
  s.addShape(pres.shapes.RECTANGLE, { x: MX, y: r1, w: CW, h: r1h, fill: { color: MIST }, line: { type: "none" }, objectName: "Today band" });
  label(s, [{ text: "Today", options: { breakLine: true } }, { text: "staff do every step", options: { fontSize: 12, bold: false, color: INK } }], MX + 0.12, r1, labW - 0.1, r1h, { size: 15, head: true, bold: true, color: BLUE, name: "Today label" });
  cfg.today.forEach((d, i) => {
    const x = x0 + i * colW;
    box(s, `Today ${i + 1}`, x, r1 + 0.07, bw, r1h - 0.14, d, null, "system", { titleSize: 12, plain: true });
    if (i < 4) arrow(s, x + bw + 0.03, r1 + r1h / 2, x + colW - 0.03, r1 + r1h / 2);
  });
  s.addText([{ text: "Different from the other routes: ", options: { bold: true, color: BLUE } }, { text: cfg.diff, options: { color: INK } }],
    { x: MX, y: r1 + r1h + 0.04, w: CW, h: 0.3, fontFace: BODY, fontSize: 14, margin: 0, valign: "middle", isTextBox: true, objectName: "Different strip" });
  s.addText([{ text: "The pain: ", options: { bold: true, color: BLUE } }, { text: cfg.pain, options: { color: INK } }],
    { x: MX, y: r1 + r1h + 0.34, w: CW, h: 0.3, fontFace: BODY, fontSize: 14, margin: 0, valign: "middle", isTextBox: true, objectName: "Pain line" });
  // With the agent: three lanes
  label(s, "With the PA agent", MX, 3.47, 3.0, 0.26, { size: 14, head: true, bold: true, color: BLUE, name: "With agent heading" });
  const lanes = [
    { key: "clinic", name: "Clinic EHR and staff", y: 3.75, h: 0.6, fill: MIST },
    { key: "agent", name: "PA agent", sub: "between clinic and payer", y: 4.39, h: 0.8, fill: "DCEBF5" },
    { key: "payer", name: "Payer", y: 5.23, h: 0.6, fill: MIST },
  ];
  lanes.forEach((l) => {
    s.addShape(pres.shapes.RECTANGLE, { x: MX, y: l.y, w: CW, h: l.h, fill: { color: l.fill }, line: { type: "none" }, objectName: `${l.name} lane` });
    const runs = [{ text: l.name, options: { breakLine: !!l.sub } }];
    if (l.sub) runs.push({ text: l.sub, options: { fontSize: 12, bold: false, color: INK } });
    label(s, runs, MX + 0.12, l.y, labW - 0.1, l.h, { size: 14, head: true, bold: true, color: BLUE, name: `${l.name} lane label` });
  });
  const [cl, ag, py] = lanes;
  for (let i = 0; i < 5; i++) {
    const x = x0 + i * colW;
    const [ct, person] = [].concat(cfg.clinic[i]);
    box(s, `Clinic ${i + 1}`, x, cl.y + 0.08, bw, cl.h - 0.16, ct, null, person ? "person" : "system", { titleSize: 12, plain: !person });
    box(s, `Agent ${i + 1}`, x, ag.y + 0.08, bw, ag.h - 0.16, cfg.agent[i], null, "agent", { titleSize: 13, plain: true });
    box(s, `Payer ${i + 1}`, x, py.y + 0.08, bw, py.h - 0.16, cfg.payer[i], null, "system", { titleSize: 12, plain: true });
    const cx = x + bw / 2;
    const link = (y1, y2, n) => s.addShape(pres.shapes.LINE, { x: cx, y: y1, w: 0, h: y2 - y1, line: { color: BLUE, width: 1.5, beginArrowType: "triangle", endArrowType: "triangle" }, objectName: n });
    link(cl.y + cl.h - 0.08, ag.y + 0.08, `Clinic link ${i + 1}`);
    link(ag.y + ag.h - 0.08, py.y + 0.08, `Payer link ${i + 1}`);
    if (i < 4) arrow(s, x + bw + 0.03, ag.y + ag.h / 2, x + colW - 0.03, ag.y + ag.h / 2, { color: BLUE });
  }
  s.addText([{ text: "How it plugs in: ", options: { bold: true, color: BLUE } }, { text: cfg.plug, options: { color: INK } }],
    { x: MX, y: 5.9, w: CW, h: 0.32, fontFace: BODY, fontSize: 14, margin: 0, valign: "middle", isTextBox: true, objectName: "Plug line" });
}
const title = (s, t) => s.addText(t, { placeholder: "title" });

// ---------- 1. Cover ----------
let s = pres.addSlide({ masterName: "KANINI_COVER" });
title(s, "Prior authorization,\nend to end");
// Own text box, not the subtitle placeholder: the layout's wide letter spacing suits a short tag line, not a full sentence.
s.addText("From the PA check to the final decision, for every kind of payer", { x: MX, y: 5.9, w: 10.5, h: 0.5, fontFace: "Poppins Light", fontSize: 18, color: "FFFFFF", margin: 0, valign: "top", isTextBox: true, objectName: "Subtitle" });
s.addText("Prepared by NANDHU S K", { placeholder: "meta" });
s.addNotes([
  "Purpose: give one end-to-end picture of prior authorization, so we can decide on Friday which route to focus on.",
  "Our prototype answers the first question today: does this order need PA, and are the criteria met. This deck covers the rest of the journey, for every kind of payer.",
  "Status of all facts: 30 November 2026. Source numbers in these notes refer to the source list in PA_END_TO_END.md.",
  "The prototype's current drug use case was demo scope only. It is not a decision about what to build next.",
].join("\n"));

// ---------- 2. What PA is ----------
s = pres.addSlide({ masterName: "KANINI_TITLE_ONLY" });
title(s, "Prior authorization is five steps, not one");
label(s, "Prior authorization (PA) is the payer's approval, asked for before a service is given, that the service meets the plan's coverage rules.", MX, 1.6, CW, 0.75, { size: 18, valign: "top", name: "Definition" });
{
  const steps = [
    ["1  Check", "Is PA needed? What is required?"],
    ["2  Gather", "Collect evidence from the chart"],
    ["3  Submit", "Send the request to the payer"],
    ["4  Response", "Approved, denied, pended or more information"],
    ["5  Follow-up", "Deadlines, status, peer-to-peer, appeals"],
  ];
  const w = 2.0, gap = (CW - 5 * w) / 4, y = 3.35, h = 1.1;
  steps.forEach(([t, d], i) => {
    const x = MX + i * (w + gap);
    box(s, `Step ${i + 1}`, x, y, w, h, t, null, i === 0 ? "agent" : "system", { titleSize: 18 });
    label(s, d, x, y + h + 0.15, w, 0.75, { size: 14, valign: "top", name: `Step ${i + 1} detail` });
    if (i < 4) arrow(s, x + w + 0.06, y + h / 2, x + w + gap - 0.06, y + h / 2, { name: `Step arrow ${i + 1}` });
  });
  s.addText("The prototype does this today", {
    shape: pres.shapes.ROUNDED_RECTANGLE, rectRadius: 0.08, x: MX, y: 2.85, w: 3.1, h: 0.38,
    fill: { color: "FFFFFF" }, line: { color: BLUE, width: 1.25 }, fontFace: BODY, fontSize: 12, bold: true, color: BLUE, align: "center", valign: "middle", margin: 0, objectName: "Prototype tag",
  });
}
caption(s, "step 1 is built and tested today. Steps 2 to 5 change with the kind of payer.");
s.addNotes([
  "PA is the payer's approval before care that the service meets its coverage rules. Every request goes through the same five steps: check, gather, submit, response and follow-up.",
  "Our prototype does step 1 today. Its payer-rule store answers 'is PA needed and are the criteria met' deterministically from reviewed rules, with sources.",
  "Steps 2 to 5 are where staff time goes. How they work depends on the payer, which is why the next slide splits payers into three routes.",
  "The payer can answer approved, denied, pended, more information needed, or partly approved. Follow-up covers deadlines, status, peer-to-peer review and appeals.",
  "Sources: document One-page summary and Part 2; CAQH Index [26][27]; AMA survey, 13 hours a week on PA [28].",
].join("\n"));

// ---------- 3. Three routes ----------
s = pres.addSlide({ masterName: "KANINI_TITLE_ONLY" });
title(s, "Every payer falls into one of three routes");
{
  const hdr = (t) => ({ text: t, options: { bold: true, color: "FFFFFF", fill: { color: BLUE }, fontFace: HEAD, fontSize: 14 } });
  const rh = (t) => ({ text: t, options: { bold: true, color: BLUE, fill: { color: MIST }, fontFace: HEAD, fontSize: 13 } });
  const c = (t) => ({ text: t, options: { color: INK, fontSize: 12 } });
  s.addTable([
    [{ text: "", options: { fill: { color: "FFFFFF" } } }, hdr("Route A: ePA"), hdr("Route B: private payers"), hdr("Route C: Medicare and Medicaid directly")],
    [rh("Who it covers"), c("Medicare Advantage, Medicaid and CHIP, federal exchange plans"), c("Employer and other commercial plans"), c("Original Medicare; each state's own Medicaid")],
    [rh("How requests travel"), c("Payer's FHIR PA API: CRD, DTR, PAS"), c("X12 278, payer websites, fax, phone"), c("MAC portal, esMD, fax; state portals")],
    [rh("Key date"), c("Payer APIs due 1 January 2027"), c("No federal date; states set their own, such as Washington, 1 January 2027"), c("Medicare: 7-day decisions since 2025. Medicaid: ePA from 2027")],
    [rh("Payer's deadline today"), c("72 hours urgent, 7 days standard, since 2026"), c("No CMS rule. ERISA: 72 hours urgent, 15 days other; some states shorter (Washington electronic: 3 days, 1 expedited)"), c("Medicare: mostly 7 days, 2 business days expedited; varies by program. Medicaid: 72 hours, 7 days")],
    [rh("Electronic today"), c("ePA API not yet (due 2027); X12 278 or websites"), c("Partly; payer websites most common"), c("Medicare: yes, through esMD. Medicaid: state portals")],
    [rh("If the answer is no"), c("Plan appeal, then independent review (MA) or state fair hearing (Medicaid)"), c("Internal appeal, then external review"), c("Medicare: resubmit; appeal only after a claim denial. Medicaid: state fair hearing")],
  ], { x: MX, y: 1.6, w: CW, colW: [1.9, 3.31, 3.31, 3.31], rowH: [0.45, 0.55, 0.5, 0.55, 0.85, 0.55, 0.75], border: { type: "solid", pt: 0.75, color: "D9DEE2" }, valign: "middle", margin: [0.03, 0.1, 0.03, 0.1], fontFace: BODY, objectName: "Routes table" });
}
caption(s, "Medicaid appears twice. States run it (Route C), but the ePA rule covers it (Route A).");
s.addNotes([
  "Route A is the payers that CMS-0057-F covers: Medicare Advantage, Medicaid and CHIP fee-for-service and managed care, and QHP issuers on the federally facilitated exchanges. Their FHIR Prior Authorization API is due 1 January 2027; Medicaid and CHIP managed care follow their rating period and exchange plans their plan year [2][3][66].",
  "Route B is commercial and employer plans outside the rule. Requests go by X12 278 through clearinghouses, payer websites, phone and fax [26][32][33]. Timing comes from state law and ERISA, for example Washington's PA API from 1 January 2027 [37][45].",
  "Route C is Original Medicare, through the Medicare Administrative Contractors (MACs), and Medicaid run by each state [55][60][61]. Original Medicare decides most PA programs within 7 calendar days since 1 January 2025 [47][49].",
  "Medicaid and CHIP are run by states but are Route A payers, so they get the same API from 2027 [3][21][23].",
  "Payer's deadline today. Route A: 72 hours expedited and 7 calendar days standard from 1 January 2026, or shorter under state law for Medicaid [3][21]. Route B: no CMS rule; ERISA plans decide urgent pre-service claims within 72 hours and others within 15 days [45]; Washington requires 3 calendar days standard and 1 expedited for electronic requests [37]. Route C: OPD and DMEPOS 7 calendar days standard and 2 business days expedited since 1 January 2025; other programs differ, for example home health 10 business days [47][49][53]. Medicaid is under the same 72-hour and 7-day clocks as Route A [3][21].",
  "Electronic today. Route A payers' ePA APIs are due 1 January 2027; until then requests go by website, X12 278 or fax [3][66]. Route B: providers most often use payer websites; 40 percent of medical plan PA was fully electronic in the 2025 CAQH Index [26][27]. Route C: esMD replaces mail and fax for PA documentation in several programs and accepts X12 278 [56][57]; Medicaid FFS uses state portals and paper [60][61].",
  "If the answer is no. Medicare Advantage: plan reconsideration, Independent Review Entity, then ALJ, Appeals Council, federal court [64]. Medicaid managed care: one internal appeal, then a state fair hearing [102][103]. Route B: ERISA internal appeal, then binding external review [45][76]. Original Medicare: a non-affirmation cannot be appealed but can be resubmitted; appeal rights start after a claim is denied [48][63]. Medicaid FFS: a state fair hearing for a PA decision [119][120].",
].join("\n"));

// ---------- 4. Two ways KANINI could play ----------
s = pres.addSlide({ masterName: "KANINI_TITLE_ONLY" });
title(s, "Two ways KANINI could play");
{
  const cols = [
    {
      name: "Provider side",
      what: "a PA agent for clinics",
      body: "Value sits where EHR-native ePA stops: payers without ePA, deadline tracking, requests for more information, appeals, and evidence from free-text notes",
      rows: [
        ["Value", "Demand from EHR certification and the ePA measure, optional 2027, mandatory 2028"],
        ["Effort", "High: CRD, DTR and PAS clients, EHR integration, a channel per payer"],
        ["Client", "Provider organisations, or EHR and health IT vendors"],
      ],
    },
    {
      name: "Payer side",
      what: "help payers build the PA API",
      body: "The CMS-0057-F API (CRD, DTR and PAS) by 1 January 2027, with a payer-rule store as the source of coverage and documentation requirements",
      rows: [
        ["Value", "In February 2026, 10% of payers had not started (WEDI). KANINI Context's PAT-PA-API is already payer-side"],
        ["Effort", "Medium to high: FHIR services over the payer's own systems, conformance testing"],
        ["Client", "Medicare Advantage, Medicaid and CHIP plans, state Medicaid, exchange plans"],
      ],
    },
  ];
  const w = (CW - 0.35) / 2, y = 1.65, h = 4.6;
  cols.forEach((c, i) => {
    const x = MX + i * (w + 0.35);
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.12, fill: { color: MIST }, line: { type: "none" }, objectName: `${c.name} card` });
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h: 0.6, rectRadius: 0.12, fill: { color: BLUE }, line: { type: "none" }, objectName: `${c.name} header` });
    label(s, `${c.name}: ${c.what}`, x + 0.25, y, w - 0.5, 0.6, { size: 16, head: true, bold: true, color: "FFFFFF", name: `${c.name} heading` });
    label(s, c.body, x + 0.25, y + 0.75, w - 0.5, 1.15, { size: 14, valign: "top", name: `${c.name} summary` });
    c.rows.forEach(([k, v], j) => {
      const ry = y + 1.95 + j * 0.85;
      s.addShape(pres.shapes.LINE, { x: x + 0.25, y: ry - 0.06, w: w - 0.5, h: 0, line: { color: "D9DEE2", width: 0.75 }, objectName: `${c.name} rule ${j + 1}` });
      label(s, k, x + 0.25, ry, 1.0, 0.75, { size: 14, bold: true, color: BLUE, valign: "top", name: `${c.name} ${k} label` });
      label(s, v, x + 1.3, ry, w - 1.55, 0.75, { size: 14, valign: "top", name: `${c.name} ${k} text` });
    });
  });
}
caption(s, "both start from the same payer-rule store; the choice decides who the client is.");
s.addNotes([
  "Provider side: a PA agent for clinics. EHR vendors already build CRD, DTR and PAS into the EHR and connect payers through their own networks, so the agent's value is where that stops: payers without ePA, deadlines, requests for more information, appeals, and evidence from free-text notes [65]. Demand follows HTI-4 certification and the ePA measure, optional with bonus points in 2027 and mandatory from 2028 [13][15].",
  "Payer side: impacted payers must offer the Prior Authorization API by 1 January 2027 (managed care by rating period, exchange plans by plan year) [3][66]. A WEDI survey fielded in February 2026 found 10 percent of payers had not started, down from 33 percent in October 2025 [72]. The CAQH 2025 Index found 63 percent of medical plans still developing their ePA FHIR APIs [27][86].",
  "On the payer side, a payer-rule store would be the source the payer's CRD and DTR services answer from. KANINI Context already has a payer-side pattern, PAT-PA-API, the payer-side FHIR API stack (document Part 4).",
  "Effort and later demand: conformance testing uses the Inferno test kits [1]. If CMS-0062-P is finalized, the guides become required and FHIR replaces X12 278 for HIPAA PA transactions, which brings more payer work [67].",
  "This is the first decision for Friday.",
].join("\n"));

// ---------- 5. Route A: today and with the agent ----------
s = pres.addSlide({ masterName: "KANINI_TITLE_ONLY" });
title(s, "Route A, ePA: before and after");
beforeAfter(s, {
  today: ["Payer PA lists and websites until CRD is live", "Copy notes and labs into the payer's form", "Send by website, fax or X12 278", "A specific denial reason, required since 2026", "Staff watch 72-hour and 7-day clocks (since 2026)"],
  diff: "federal clocks and denial reasons already apply; the API is due 1 January 2027.",
  pain: "the clinician leaves the EHR, and missing documents are often found only after a denial.",
  clinic: ["Order signed in the EHR", ["Clinician signs the answers", 1], ["Staff approve sending", 1], "Decision shown in the EHR", ["A person decides on a denial", 1]],
  agent: ["Asks the payer's CRD; rule store as backup", "Fills the payer's form from the chart", "Sends the request", "Writes the decision back", "Tracks clocks; drafts appeals"],
  payer: ["CRD: answers what is needed", "DTR: the payer's form", "PAS: receives the request", "PAS: approves, denies or asks", "Asks for more, or hears the appeal"],
  plug: "the agent lane above plugs in as shown on slide 9.",
})
caption(s, "today the work looks alike in every route; what differs is the rules each payer must follow and the channel it offers.", 6.26);
s.addNotes([
  "Today row and the strip, Route A: until a payer's CRD service is live, staff use payer PA lists and websites; a specific denial reason is required from 2026; staff watch the 72-hour and 7-day clocks that apply from 1 January 2026; the API is due 1 January 2027 [3][66].",
  "Top row: how Route A payers are worked today, before their APIs are live. Staff look up the payer's list, copy chart data into the payer's form, send by website, fax or X12 278, and watch for the answer. The clinician leaves the EHR, and gaps often show up only after a denial [65].",
  "Bottom row: with the agent. When the order is signed, the agent asks the payer's CRD service whether PA is needed and what is required. It fills the payer's DTR form from the chart and flags gaps. After a person approves, it sends the request through PAS, and the decision returns into the EHR. Requests for more information are answered through CDex [3][5][6][7][106].",
  "The payer's CRD answer is the authority. The client's rule store is the backup when a payer has no CRD, and an early warning when the two disagree.",
  "Who must offer it: Medicare Advantage, Medicaid and CHIP, and plans on the federal exchange, from 1 January 2027; decisions within 72 hours (expedited) or 7 calendar days (standard) [3][66]. Not for drugs until CMS-0062-P, still a proposed rule, is final [11][12].",
].join("\n"));

// ---------- 6. Route B: today and with the agent ----------
s = pres.addSlide({ masterName: "KANINI_TITLE_ONLY" });
title(s, "Route B, private payers: before and after");
beforeAfter(s, {
  today: ["Each payer's own code lists, policies and licensed criteria", "Gather evidence by hand", "Mostly websites: 16 min; phone or fax: 24 min", "Website message, letter or call", "No CMS clock; ERISA or state rules"],
  diff: "no CMS rule; ERISA or state law sets the clock; every payer differs; mostly payer websites.",
  pain: "every payer wants different documents, and each request takes staff about 16 to 24 minutes.",
  clinic: ["Order signed in the EHR", ["Clinician confirms the evidence", 1], ["Staff approve; send packages", 1], "Answer shown in the EHR", ["A person decides on a denial", 1]],
  agent: ["Client rule store: PA needed? What to send?", "Matches the chart to the payer's list", "Sends X12 278, or builds a package", "Reads the reply; routes requests", "Tracks state or ERISA clocks; drafts appeals"],
  payer: ["No API: lists and policies only", "The payer's document list", "Clearinghouse, website or fax", "X12 278 reply or letter", "Appeal, then external review"],
  plug: "the agent lane above plugs in as shown on slide 9.",
})
caption(s, "the agent does the reading and matching; staff approve and, where needed, press send.");
s.addNotes([
  "Today row and the strip, Route B: each payer publishes its own code lists, medical policies and licensed criteria such as InterQual or MCG [32][33][35][88]. Payer websites are the most common channel; CAQH reports about 16 minutes per request on a plan portal and 24 by phone, fax or email [26]. No CMS rule sets the clock: ERISA sets 72 hours urgent and 15 days other for employer plans, and states such as Washington set shorter limits [37][45].",
  "Top row: commercial and employer plans today. Staff read each payer's lists, policies and criteria, gather evidence by hand, and submit most often on payer websites, otherwise by fax or phone [26][32][33][35]. CAQH reports about 16 minutes per request on a portal and 24 minutes by phone, fax or email [26].",
  "Bottom row: with the agent. These payers have no CRD, so the client's rule store answers whether PA is needed and what to send. The agent matches chart evidence against the payer's list and flags gaps.",
  "After a person approves, it sends X12 278 through a clearinghouse. Where a payer accepts only its website or fax, the agent prepares a package and staff send it. The agent never automates a payer website, because terms such as Availity's forbid bots [30].",
  "It tracks the clock that applies, for example Washington's 3 calendar days for electronic requests, or ERISA's 72 hours urgent and 15 days other [37][45]. A person decides on every denial.",
].join("\n"));

// ---------- 7. Route C: today and with the agent ----------
s = pres.addSlide({ masterName: "KANINI_TITLE_ONLY" });
title(s, "Route C, Medicare and Medicaid: before and after");
beforeAfter(s, {
  today: ["Closed CMS program lists and LCDs", "Collect records against the checklist", "MAC portal, esMD (already electronic), fax", "Decision with a tracking number for the claim", "Resubmit; appeal only after a claim denial"],
  diff: "only listed services; already electronic through esMD; resubmit instead of appeal.",
  pain: "program lists change often, and each program has its own clock and tracking number rules.",
  clinic: ["Order signed in the EHR", ["Clinician confirms the evidence", 1], ["Staff approve sending", 1], "Tracking number on the order", ["A person decides the next step", 1]],
  agent: ["Rule store screens every CMS program", "Matches the chart to the checklist", "Sends X12 278 through esMD", "Stores the tracking number", "Tracks validity; prepares resubmission"],
  payer: ["CMS program lists and coverage rules", "Program checklist", "esMD to the Medicare contractor", "Decision with a tracking number", "Resubmission; appeal after claim"],
  plug: "the agent lane above plugs in as shown on slide 9.",
})
caption(s, "the rows show Original Medicare; the prototype does step 1 today. Medicaid joins Route A from 2027.");
s.addNotes([
  "Today row and the strip, Route C: Original Medicare uses PA only for named programs with closed lists, checked with LCDs [46]. Requests go by MAC portal, esMD or fax, so the channel is already electronic [48][56][57]. The decision carries a tracking number for the claim; a non-affirmation is resubmitted, and appeals start only after a claim denial [48][63].",
  "Top row: Original Medicare uses PA only for named programs, such as hospital outpatient services, DMEPOS items, ambulance, the ASC demonstration, WISeR and the review choice demonstrations [46] to [54]. Staff send to the Medicare Administrative Contractor by portal, esMD, fax or mail [48][56].",
  "The decision carries a unique tracking number that must be on the claim; it is valid for 120 days for OPD, ASC and WISeR. A non-affirmation is resubmitted, and appeals start after a claim denial [48][63][90][93].",
  "Bottom row: the prototype already screens every program by state and date. The agent adds evidence matching against the local coverage determination, X12 278 through esMD via a health information handler, and tracking of the number's validity [57].",
  "Medicaid fee-for-service is run by each state today, through portals and paper [60][61]. Medicaid and CHIP are CMS-0057-F payers, so they move to Route A from 2027 [3][66].",
].join("\n"));

// ---------- 8. Swimlane ----------
s = pres.addSlide({ masterName: "KANINI_TITLE_ONLY" });
title(s, "One journey: a person decides at each turn");
{
  const lanes = ["Clinic EHR and staff", "PA agent", "Payer"];
  const ly0 = 1.65, lh = 1.45, lw = CW, labW = 1.3;
  lanes.forEach((n, i) => {
    const y = ly0 + i * lh;
    s.addShape(pres.shapes.RECTANGLE, { x: MX, y, w: lw, h: lh - 0.08, fill: { color: i % 2 ? "FFFFFF" : MIST }, line: { color: "D9DEE2", width: 0.75 }, objectName: `${n} lane` });
    label(s, n, MX + 0.12, y, labW - 0.15, lh - 0.08, { size: 14, head: true, bold: true, color: BLUE, name: `${n} lane label` });
  });
  const colX = (c) => MX + labW + 0.15 + c * 1.72;
  const bw = 1.45, bh = 0.85;
  const laneY = (l) => ly0 + l * lh + (lh - 0.08 - bh) / 2;
  const cy = (l) => laneY(l) + bh / 2;
  box(s, "Check", colX(0), laneY(1), bw, bh, "1  Check", null, "agent");
  box(s, "Gather", colX(1), laneY(1), bw, bh, "2  Gather", null, "agent");
  box(s, "Person approves", colX(2), laneY(0), bw, bh, "A person approves", null, "person");
  box(s, "Submit", colX(3), laneY(1), bw, bh, "3  Submit", null, "agent");
  box(s, "Response", colX(4), laneY(2), bw, bh, "4  Response", null, "system");
  box(s, "Denied", colX(5), laneY(0), bw + 0.3, bh, "Denied", "Person picks peer-to-peer or appeal", "person", { titleSize: 13, detailSize: 12 });
  box(s, "Approved", colX(5), laneY(1), bw + 0.3, bh, "Approved", "Authorization to the EHR", "agent", { detailSize: 12 });
  box(s, "More information", colX(5), laneY(2), bw + 0.3, bh, "More information", "Back to gather", "system", { detailSize: 12 });
  arrow(s, colX(0) + bw + 0.03, cy(1), colX(1) - 0.03, cy(1));
  arrow(s, colX(1) + bw + 0.03, cy(1), colX(2) - 0.03, cy(0));
  arrow(s, colX(2) + bw + 0.03, cy(0), colX(3) - 0.03, cy(1));
  arrow(s, colX(3) + bw + 0.03, cy(1), colX(4) - 0.03, cy(2));
  arrow(s, colX(4) + bw + 0.03, cy(2), colX(5) - 0.03, cy(0));
  arrow(s, colX(4) + bw + 0.03, cy(2), colX(5) - 0.03, cy(1));
  arrow(s, colX(4) + bw + 0.03, cy(2), colX(5) - 0.03, cy(2));
  // Loop: more information goes back to gather, under the payer lane boxes
  const yl = ly0 + 3 * lh - 0.2;
  elbow(s, [[colX(5) + (bw + 0.3) / 2, laneY(2) + bh + 0.03], [colX(5) + (bw + 0.3) / 2, yl], [colX(1) + bw / 2, yl], [colX(1) + bw / 2, laneY(1) + bh + 0.03]], { color: BLUE, dash: "dash", name: "More information loop" });
  legend(s, MX, 6.0);
}
caption(s, "nothing is sent and no denial is answered without a person deciding.");
s.addNotes([
  "One order in one sequence. The agent checks whether PA is needed and gathers the evidence. A person approves before anything is sent: the clinician signs the clinical answers and staff approve the submission.",
  "The payer answers in one of three ways. Approved: the authorization number goes back to the EHR. More information: the agent gathers the requested items and a person approves them again. Denied: the payer gives a specific reason, and a person chooses between resubmitting, peer-to-peer review and appeal.",
  "This follows GR-AI-02: no adverse decision on care or coverage is fully automated. Partial approvals also need a person's choice.",
  "Payers must give a specific denial reason from 2026, and decide within 72 hours (expedited) or 7 calendar days (standard) under CMS-0057-F [3]. In ePA, more information is answered through CDex [105][106].",
  "Sources: document Part 3, Diagram 2; [3][7][105][106].",
].join("\n"));

// ---------- 9. One agent, plugged into any EHR or app ----------
s = pres.addSlide({ masterName: "KANINI_TITLE_ONLY" });
title(s, "One agent that plugs into any EHR or app");
{
  const C1 = { x: MX, w: 2.55 }, C2 = { x: 3.6, w: 1.95 }, C3 = { x: 5.95, w: 2.85 }, C4 = { x: 9.25, w: CW + MX - 9.25 };
  [["Any app the client uses", C1], ["Plug-in point", C2], ["PA agent", C3], ["Payer, by route", C4]].forEach(([t, c]) =>
    label(s, t, c.x, 1.5, c.w, 0.32, { size: 15, head: true, bold: true, color: BLUE, align: "center", name: `${t} heading` }));
  const hosts = [
    ["EHR, any vendor", "Order screen and chart", "CDS Hooks + SMART", "App at order signing"],
    ["EHR with its own ePA", "Already talks to payers", "FHIR API", "Behind its ePA"],
    ["Billing or front desk", "Works ahead of visits", "REST API", "Same operations"],
    ["AI assistant", "Staff ask in plain words", "MCP server", "Tools, with approval"],
  ];
  const top = 1.9, pitch = 0.72, hh = 0.62;
  const ag = { y: top, h: 2.8 };
  hosts.forEach(([h, hd, p, pd], i) => {
    const y = top + i * pitch;
    box(s, `Host ${i + 1}`, C1.x, y, C1.w, hh, h, hd, "system", { titleSize: 13, detailSize: 12 });
    box(s, `Plug ${i + 1}`, C2.x, y, C2.w, hh, p, pd, "system", { titleSize: 12, detailSize: 12 });
    s.addShape(pres.shapes.LINE, { x: C1.x + C1.w + 0.04, y: y + hh / 2, w: C2.x - C1.x - C1.w - 0.08, h: 0, line: { color: BLUE, width: 1.5, beginArrowType: "triangle", endArrowType: "triangle" }, objectName: `Host link ${i + 1}` });
    arrow(s, C2.x + C2.w + 0.04, y + hh / 2, C3.x - 0.04, y + hh / 2, { color: BLUE, width: 1.5, name: `Plug link ${i + 1}` });
  });
  // What every host app provides
  s.addText([
    { text: "The host app provides: ", options: { bold: true, color: BLUE } },
    { text: "patient and order, chart through FHIR, the signed-in user, a screen to approve", options: { color: INK } },
  ], { x: C1.x, y: top + 3 * pitch + hh + 0.12, w: C2.x + C2.w - C1.x, h: 0.55, fontFace: BODY, fontSize: 12, fill: { color: MIST }, margin: 6, valign: "middle", isTextBox: true, objectName: "Host provides strip" });
  // The agent: the same five operations as the middle lane of slides 5 to 7
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: C3.x, y: ag.y, w: C3.w, h: ag.h, rectRadius: 0.1, fill: { color: BLUE }, line: { color: BLUE, width: 1.5 }, objectName: "PA agent" });
  label(s, "PA agent", C3.x + 0.15, ag.y + 0.08, C3.w - 0.3, 0.34, { size: 16, head: true, bold: true, color: "FFFFFF", align: "center", name: "Agent title" });
  label(s, "Same five operations behind every plug-in point", C3.x + 0.15, ag.y + 0.42, C3.w - 0.3, 0.42, { size: 12, color: "FFFFFF", align: "center", name: "Agent subtitle" });
  ["1  Check", "2  Gather", "3  Submit", "4  Response", "5  Follow-up"].forEach((t, i) => {
    s.addText(t, { shape: pres.shapes.ROUNDED_RECTANGLE, rectRadius: 0.05, x: C3.x + 0.3, y: ag.y + 0.92 + i * 0.36, w: C3.w - 0.6, h: 0.3, fill: { color: "FFFFFF" }, line: { color: "FFFFFF" }, fontFace: HEAD, fontSize: 12, bold: true, color: BLUE, align: "center", valign: "middle", margin: 2, objectName: `Operation ${i + 1}` });
  });
  box(s, "Client data", C3.x, ag.y + ag.h + 0.16, C3.w, 0.42, "Client data: rule store or RAG", null, "system", { titleSize: 12 });
  s.addShape(pres.shapes.LINE, { x: C3.x + C3.w / 2, y: ag.y + ag.h + 0.03, w: 0, h: 0.1, line: { color: BLUE, width: 1.5, beginArrowType: "triangle", endArrowType: "triangle" }, objectName: "Data link" });
  // Payers by route, the same as the bottom lane of slides 5 to 7
  const routes = [
    ["Route A: payer's ePA API", "CRD, DTR, PAS. The payer's CRD answer decides"],
    ["Route B: X12 278", "Via a clearinghouse, or a package staff send"],
    ["Route C: esMD", "To the Medicare contractor"],
  ];
  const rp = 0.97, rh = 0.84;
  routes.forEach(([t, d], i) => {
    const y = top + i * rp;
    box(s, `Payer route ${i + 1}`, C4.x, y, C4.w, rh, t, d, "system", { titleSize: 13, detailSize: 12 });
    arrow(s, C3.x + C3.w + 0.04, y + rh / 2, C4.x - 0.04, y + rh / 2, { color: BLUE, width: 1.5, name: `Route link ${i + 1}` });
  });
  // Delivery and approval
  s.addText([
    { text: "Delivery: ", options: { bold: true, color: BLUE } },
    { text: "runs in the client's environment; one configuration per client (payer endpoints, rule store); SMART and OAuth sign-in; registered once per EHR vendor", options: { color: INK } },
  ], { x: MX, y: 5.42, w: CW, h: 0.5, fontFace: BODY, fontSize: 12, fill: { color: "FFFFFF" }, line: { color: BLUE, width: 1 }, margin: 6, valign: "middle", isTextBox: true, objectName: "Delivery strip" });
  s.addText("A person approves every submission, inside whichever app they already use", { shape: pres.shapes.ROUNDED_RECTANGLE, rectRadius: 0.08, x: MX, y: 5.98, w: CW, h: 0.36, fill: { color: BUD }, line: { color: BUD }, fontFace: BODY, fontSize: 13, bold: true, color: INK, align: "center", valign: "middle", margin: 2, objectName: "Approval strip" });
}
caption(s, "this is the middle lane of slides 5 to 7. A new EHR or app means a new plug-in point, not a new agent.");
s.addNotes([
  "This slide turns the route slides on their side. The PA agent box is the middle lane of slides 5 to 7, with the same five operations: check, gather, submit, response and follow-up. The left two columns are the top lane, the clinic side, and the right column is the bottom lane, the payer for each route.",
  "Plug-in points: for any EHR that supports the standards, a CDS Hooks service at order signing plus a SMART on FHIR app for the form, approval and status [5][6][116]. For an EHR that already has CRD, DTR and PAS clients, a PAS-shaped FHIR API, where the agent adds fallbacks, clocks and appeals [7][65]. Billing and front-desk systems use a REST API with the same operations; AI assistants use an MCP server, and sending needs an approval token (document Part 6, integration options).",
  "What the host app provides: the patient and the order (the CDS Hooks context), access to the chart through the EHR's FHIR server with the token passed in the hook, or prefetched data [113][116]; the signed-in user, through SMART App Launch with user-level scopes, so actions are taken as that user [4]; and a screen where the clinician signs and staff approve. The client decides what chart data may be shared [115].",
  "Delivery: the agent runs in the client's environment with the client's own data, the payer-rule store or a RAG index. Each client has one configuration: its payer endpoints, found through HRex discovery where offered [107], and its rule store. Sign-in uses SMART and OAuth; payer connections follow each payer's registration, and PAS servers should support server-to-server OAuth [108][118]. Registering once per EHR vendor is a design choice to confirm with each vendor.",
  "Payer side, by route: Route A uses the payer's ePA API and the payer's CRD answer decides [3]; Route B uses X12 278 through a clearinghouse, or a package staff send, never bots [30]; Route C uses esMD to the Medicare contractor [57].",
].join("\n"));

// ---------- 10. Which plug-in point first ----------
s = pres.addSlide({ masterName: "KANINI_TITLE_ONLY" });
title(s, "Which plug-in point to start with");
{
  const cards = [
    ["CDS Hooks + SMART app", "EHR, any vendor", "Check at order signing; the form, approval and status open inside the EHR"],
    ["FHIR API", "EHR with its own ePA", "The EHR keeps its CRD, DTR and PAS; the agent adds fallbacks, clocks and appeals"],
    ["REST API", "Billing or front-desk system", "Same operations as JSON, for work done ahead of visits"],
    ["MCP server", "AI assistant", "Same operations as tools; sending needs an approval token"],
  ];
  const w = 2.75, gap = (CW - 4 * w) / 3, y = 2.35, h = 3.55;
  const tags = [
    ["Start here for a provider", MX, w],
    ["Start here when the client is another application", MX + (w + gap), 3 * w + 2 * gap],
  ];
  tags.forEach(([t, x, tw], i) => {
    s.addText(t, { shape: pres.shapes.ROUNDED_RECTANGLE, rectRadius: 0.08, x, y: 1.68, w: tw, h: 0.48, fill: { color: "FFFFFF" }, line: { color: BLUE, width: 1.5 }, fontFace: BODY, fontSize: 14, bold: true, color: BLUE, align: "center", valign: "middle", margin: 2, objectName: `Recommended start ${i + 1}` });
  });
  cards.forEach(([tech, host, d], i) => {
    const x = MX + i * (w + gap);
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.12, fill: { color: MIST }, line: { type: "none" }, objectName: `Card ${i + 1}` });
    s.addShape(pres.shapes.OVAL, { x: x + 0.3, y: y + 0.25, w: 0.56, h: 0.56, fill: { color: BLUE }, line: { type: "none" }, objectName: `Card number circle ${i + 1}` });
    label(s, String(i + 1), x + 0.3, y + 0.25, 0.56, 0.56, { size: 16, head: true, bold: true, color: "FFFFFF", align: "center", name: `Card number ${i + 1}` });
    label(s, tech, x + 0.3, y + 0.95, w - 0.5, 0.75, { size: 18, head: true, bold: true, color: BLUE, valign: "top", name: `Card tech ${i + 1}` });
    label(s, `For: ${host}`, x + 0.3, y + 1.75, w - 0.5, 0.45, { size: 15, head: true, bold: true, valign: "top", name: `Card host ${i + 1}` });
    label(s, d, x + 0.3, y + 2.35, w - 0.5, 1.1, { size: 14, valign: "top", name: `Card text ${i + 1}` });
  });
}
caption(s, "start where the client's users already work: clinicians in the EHR, other apps through calls.");
s.addNotes([
  "These are the same four plug-in points as slide 9, with the recommended starting point.",
  "For a provider organisation, start inside the EHR: a CDS Hooks service at order signing with a SMART on FHIR app for the form, approval and status. Clinicians and staff then never leave the EHR. CRD servers must answer most hooks within 5 seconds, so the agent needs a fallback card when a payer is slow [5][6][113][114].",
  "For a client that is another application, start with an API or the MCP server: that application already has its own screens and needs only the operations. An EHR that already has certified CRD, DTR and PAS clients uses a PAS-shaped FHIR API, and the agent adds routing, fallbacks, clocks and audit behind it [7][65]. Billing and front-desk systems use the REST API. AI assistants use the MCP server; submission tools need an approval token bound to a user, an order and a content hash.",
  "Sources: document Part 6, integration options and recommended starting point.",
].join("\n"));

// ---------- 11. The agent inside ----------
s = pres.addSlide({ masterName: "KANINI_TITLE_ONLY" });
title(s, "Inside the PA agent: six parts and one audit log");
{
  const parts = [
    ["Check", "Payer CRD first; rule store as backup", "agent"],
    ["Gather", "DTR, or chart evidence vs lists", "agent"],
    ["Person approves", "Clinician signs, staff approve", "person"],
    ["Route", "PAS, X12 278, esMD, or a package staff send", "agent"],
    ["Track deadlines", "Clocks by payer, state, program", "agent"],
    ["Follow-up", "Peer-to-peer briefs, appeal drafts", "agent"],
  ];
  const w = 1.7, gap = (CW - 6 * w) / 5, y = 1.95, h = 2.0;
  parts.forEach(([t, d, k], i) => {
    const x = MX + i * (w + gap);
    box(s, t, x, y, w, h, t, d, k, { titleSize: 15, detailSize: 12 });
    if (i < 5) arrow(s, x + w + 0.03, y + h / 2, x + w + gap - 0.03, y + h / 2);
    s.addShape(pres.shapes.LINE, { x: x + w / 2, y: y + h, w: 0, h: 0.6, line: { color: MUTED, width: 1.25, dashType: "dash" }, objectName: `Audit link ${t}` });
  });
  s.addText([
    { text: "Audit log", options: { fontFace: HEAD, bold: true, fontSize: 15, breakLine: true } },
    { text: "Rule references, what was sent and to whom, who approved, the clock, the response. Kept in the client's environment.", options: { fontSize: 14 } },
  ], { shape: pres.shapes.ROUNDED_RECTANGLE, rectRadius: 0.1, x: MX, y: y + h + 0.6, w: CW, h: 1.15, fill: { color: MIST }, line: { color: BLUE, width: 1.5 }, color: INK, align: "left", valign: "middle", margin: [6, 16, 6, 16], objectName: "Audit log" });
}
caption(s, "every part writes to the audit log, and nothing is sent without a person's approval.");
s.addNotes([
  "The agent has six parts in order. Check uses the payer's CRD answer when the payer offers it; that answer is the authority. The client's rule store answers when a payer has no CRD, and gives an early warning when the two disagree, for example after a payer changes its policy. Gather uses DTR where the payer offers it, or extracts chart evidence against the store's documentation lists.",
  "A person approves before routing. The router picks the channel: PAS, X12 278 through a clearinghouse or esMD, or a website or fax package that staff send. The tracker runs the clock that applies by payer type, state and program. Follow-up drafts peer-to-peer briefs, appeals and resubmissions, and those go back through a person's approval.",
  "The audit log records rule references and editions, what was sent and to whom, who approved, the clock and the response. Where a model drafted content, it also records the model version and the clinician's edits. It is append-only, kept at least six years, and no PHI goes to KANINI [117].",
  "Sources: document Part 3, Diagram 3, and Part 6 (audit, fallback order); [7][30][117].",
].join("\n"));

// ---------- 12. Build time and run time ----------
s = pres.addSlide({ masterName: "KANINI_TITLE_ONLY" });
title(s, "Build time and run time stay separate");
{
  const fy = 1.7, fh = 4.4;
  // Build time frame
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: MX, y: fy, w: 5.0, h: fh, rectRadius: 0.12, fill: { color: MIST }, line: { type: "none" }, objectName: "Build time frame" });
  label(s, "Build time", MX + 0.25, fy + 0.15, 4.5, 0.4, { size: 16, head: true, bold: true, color: BLUE, name: "Build time heading" });
  s.addText([
    { text: "KANINI Context", options: { fontFace: HEAD, bold: true, fontSize: 15, breakLine: true } },
    { text: "Regulations, standards, patterns and gates", options: { fontSize: 13 } },
  ], { shape: pres.shapes.ROUNDED_RECTANGLE, rectRadius: 0.1, x: MX + 0.3, y: fy + 0.75, w: 4.4, h: 1.25, fill: { color: "FFFFFF" }, line: { color: BLUE, width: 1.5 }, color: INK, align: "center", valign: "middle", margin: 0.08, objectName: "KANINI Context box" });
  arrow(s, MX + 2.5, fy + 2.04, MX + 2.5, fy + 2.66, { label: "guides" });
  label(s, "guides", MX + 2.62, fy + 2.15, 1.2, 0.35, { size: 12, color: MUTED, name: "Guides label" });
  box(s, "Delivery team", MX + 0.3, fy + 2.7, 4.4, 1.25, "Team that builds the agent", "Design, code, tests, gate evidence", "system");
  // Run time frame
  const rx = 7.05, rw = 5.53;
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: rx, y: fy, w: rw, h: fh, rectRadius: 0.12, fill: { color: MIST }, line: { type: "none" }, objectName: "Run time frame" });
  label(s, "Run time: client environment", rx + 0.25, fy + 0.15, rw - 0.5, 0.4, { size: 16, head: true, bold: true, color: BLUE, name: "Run time heading" });
  box(s, "PA agent", rx + 0.3, fy + 1.45, 1.9, 1.6, "PA agent", "Deployed", "agent");
  const sx = rx + 2.85, sw = 2.38, sh = 0.95;
  const srcs = [["Client's own data", "Payer-rule store or RAG"], ["EHR", "Orders and chart"], ["Payer systems", "ePA API, X12 278, esMD"]];
  srcs.forEach(([t, d], i) => {
    const y = fy + 0.7 + i * 1.2;
    box(s, t, sx, y, sw, sh, t, d, "system", { detailSize: 12 });
    s.addShape(pres.shapes.LINE, { x: rx + 2.2, y: Math.min(fy + 2.25, y + sh / 2), w: sx - rx - 2.2, h: Math.abs(y + sh / 2 - (fy + 2.25)), flipV: y + sh / 2 < fy + 2.25, line: { color: MUTED, width: 1.5 }, objectName: `Link ${t}` });
  });
  // Release arrow
  arrow(s, MX + 5.04, fy + 3.33, rx + 0.3, fy + 2.6, { color: BLUE, width: 2.5, name: "Release arrow" });
  label(s, "release", MX + 5.15, fy + 3.25, 1.0, 0.35, { size: 14, bold: true, color: BLUE, name: "Release label" });
}
caption(s, "the deployed agent does not call KANINI Context. It uses only the client's own data.");
s.addNotes([
  "Build time: KANINI Context holds the regulations, standards, patterns and gates that tell the delivery team what a PA agent must implement, for example CMS-0057-F, CRD, DTR and PAS, the guardrails and the human review gates.",
  "Run time: the deployed agent works inside the client's environment, with the client's own data (the payer-rule store, or a RAG index), the EHR and the payer systems. The only link from build time to run time is the release.",
  "The rule store is curated in its own pipeline and updated by release. The agent can send de-identified signals back to curation, such as where CRD and the store disagree, without sending patient data anywhere.",
  "This split is to be confirmed on Friday: does the deployed agent never call KANINI Context, and does the rule store ship as the client's own run-time data?",
  "Sources: document Part 3, Diagram 1, and Part 4, open questions 1 to 4.",
].join("\n"));

// ---------- 13. Recommendation and decisions ----------
s = pres.addSlide({ masterName: "KANINI_TITLE_ONLY" });
title(s, "Recommendation and decisions for Friday");
{
  const y = 1.7, h = 3.95;
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: MX, y, w: 5.6, h, rectRadius: 0.12, fill: { color: BLUE }, line: { type: "none" }, objectName: "Recommendation card" });
  s.addText([
    { text: "If we choose the provider side", options: { fontFace: HEAD, bold: true, fontSize: 18, breakLine: true, paraSpaceAfter: 10 } },
    { text: "Start with Route A (ePA)", options: { bullet: { indent: 16 }, breakLine: true, paraSpaceAfter: 10 } },
    { text: "Use the payer's CRD answer when offered; the rule store is the backup and an early warning", options: { bullet: { indent: 16 }, breakLine: true, paraSpaceAfter: 10 } },
    { text: "Give fallback routes for payers without ePA, with a person approving every submission", options: { bullet: { indent: 16 } } },
  ], { x: MX + 0.3, y: y + 0.25, w: 5.0, h: h - 0.5, fontFace: BODY, fontSize: 16, color: "FFFFFF", valign: "top", margin: 0, isTextBox: true, objectName: "Recommendation text" });
  const dx = MX + 5.9, dw = CW - 5.9;
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: dx, y, w: dw, h, rectRadius: 0.12, fill: { color: MIST }, line: { type: "none" }, objectName: "Decisions card" });
  const dec = [
    "Provider side or payer side?",
    "Which route first",
    "Which service to pilot",
    "Build-time and run-time split confirmed",
    "Who the target client is: provider, EHR vendor or payer",
    "Whether KANINI curates payer rules as a service",
  ];
  const runs = [{ text: "Decisions for Friday", options: { fontFace: HEAD, bold: true, fontSize: 18, color: BLUE, breakLine: true, paraSpaceAfter: 10 } }];
  dec.forEach((d, i) => runs.push({ text: d, options: { bullet: { type: "number", indent: 18 }, bold: i === 0, breakLine: i < dec.length - 1, paraSpaceAfter: 8 } }));
  s.addText(runs, { x: dx + 0.3, y: y + 0.25, w: dw - 0.55, h: h - 0.5, fontFace: BODY, fontSize: 16, color: INK, valign: "top", margin: 0, isTextBox: true, objectName: "Decisions text" });
}
caption(s, "the first decision sets the client; the provider-side plan on the left follows if we choose it.");
s.addNotes([
  "The first decision is provider side or payer side (slide 4). The payer side helps impacted payers build the CMS-0057-F API, due 1 January 2027 [3][66]; WEDI found 10 percent of payers had not started in February 2026 [72].",
  "If we choose the provider side: a provider-side ePA agent on CRD, DTR and PAS, because the date and the standards are fixed and provider demand follows HTI-4 certification and the ePA measure, optional in 2027 and mandatory in 2028 [3][13][15].",
  "When the payer offers CRD, its answer is the authority. The rule store is the backup for payers without CRD, and an early warning when the two disagree, for example after a payer's policy changes. Other payers go to X12 278 through a clearinghouse or esMD, then website or fax packages, always with a person's approval [30][57]. The agent's lasting value is where EHR-native ePA stops [65].",
  "Pilot service: choose one service across two or three payers, at least one with a live Medicare Advantage FHIR API and one reached through X12 278 or a website package. Drugs are one factor in the choice: CMS-0057-F excludes them until CMS-0062-P is final [3][11][12]. Volume, payer readiness and the client's needs are others.",
  "What would change the provider-side view: if the target client is mostly commercial and its EHR already runs native ePA for its main Medicare Advantage plans, Route B would pay back sooner (document Part 5).",
].join("\n"));

// ---------- 14. What to add to KANINI Context ----------
s = pres.addSlide({ masterName: "KANINI_TITLE_ONLY" });
title(s, "Five additions to KANINI Context");
{
  const items = [
    ["CMS-0057-F for provider-side projects", "Today it applies only when the client is a payer", "A provider-side team would not be told about the decision clocks, denial reasons or the 2027 API"],
    ["CMS-0062-P, as a proposed rule", "Drugs in the PA APIs; FHIR in place of X12 278", "If final, FHIR becomes the HIPAA standard for PA at every payer, drugs included"],
    ["Pinned Da Vinci versions", "CRD 2.2.1, DTR 2.2.0, PAS 2.2.1; HTI-4 baseline 2.0.1", "An agent must handle both versions while payers and EHRs move at different speeds"],
    ["A provider-side PA pattern", "Next to the payer-side PAT-PA-API", "Today the only PA pattern serves payers"],
    ["PA guardrails", "No website bots; a named person approves every submission; share only allowed chart data", "Website bots breach payer terms, and gates need a rule to check approval and sharing"],
  ];
  const pitch = 0.95, y0 = 1.62;
  items.forEach(([t, d, why], i) => {
    const y = y0 + i * pitch;
    s.addShape(pres.shapes.OVAL, { x: MX, y: y + 0.12, w: 0.6, h: 0.6, fill: { color: BLUE }, line: { type: "none" }, objectName: `Addition number circle ${i + 1}` });
    label(s, String(i + 1), MX, y + 0.12, 0.6, 0.6, { size: 18, head: true, bold: true, color: "FFFFFF", align: "center", name: `Addition number ${i + 1}` });
    label(s, t, MX + 0.85, y, 10.9, 0.34, { size: 16, head: true, bold: true, name: `Addition title ${i + 1}` });
    label(s, d, MX + 0.85, y + 0.33, 10.9, 0.28, { size: 14, color: INK, name: `Addition detail ${i + 1}` });
    s.addText([
      { text: "Why it matters: ", options: { bold: true, color: BLUE } },
      { text: why, options: { color: INK } },
    ], { x: MX + 0.85, y: y + 0.6, w: 10.9, h: 0.28, fontFace: BODY, fontSize: 14, margin: 0, valign: "middle", isTextBox: true, objectName: `Addition why ${i + 1}` });
  });
}
caption(s, "each addition goes to council review through the normal pull request path.");
s.addNotes([
  "These are the top proposed additions from Part 4 of the document. Today CMS-0057-F in KANINI Context applies only when the client is a payer, so a provider-side project would not receive it [3].",
  "CMS-0062-P would add drugs to the PA APIs and make FHIR (CRD, DTR, PAS) the HIPAA standard in place of X12 278, 24 months after a final rule. It is still proposed [11][12][67].",
  "The Da Vinci standards have no pinned versions. Current versions are CRD 2.2.1, DTR 2.2.0 and PAS 2.2.1; HTI-4 certified 2.0.1; CMS-0057-F named 2.0.1, 2.0.0 and 2.0.1 [3][5][6][7][68][69][122].",
  "A provider-side pattern would sit next to PAT-PA-API, which is payer-side only. The guardrails: never automate payer websites against their terms [30]; no submission or appeal leaves without a named person's approval, and silence in the rules is never 'no PA'; apply the client's sharing rules, including Part 2 records, before chart data goes to a payer [115].",
].join("\n"));

// ---------- 15. Closing ----------
s = pres.addSlide({ masterName: "KANINI_END" });
s.addText("Thank you", { placeholder: "title" });
s.addText("KANINI Software Solutions", { placeholder: "contact" });
s.addNotes("Close by restating the decisions for Friday: provider side or payer side, which route first, which service to pilot, the build-time and run-time split, the target client, and whether KANINI curates payer rules as a service. The full document, PA_END_TO_END.md, has all sources.");

(async () => {
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("Wrote " + OUT);
})();
