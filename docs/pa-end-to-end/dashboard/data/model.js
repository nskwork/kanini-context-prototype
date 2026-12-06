/* How the dashboard lays out the research. Facts are not written here: every card
   shows text from PA_DECISION_MAP.md (data/research.js). This file only says where each
   step sits (role lane and column), which answers light which arrows, and the preset cases.
   tools/check.mjs checks this file against the document before every build. */
window.PA_MODEL = {
  /* Decision map: the four things that change the flow (section 1.1), asked in the order
     of the decision flow (section 1.2). Each answer leads to a path or to the next question. */
  gates: [
    { id: "emerg", q: "Emergency screening or stabilizing?", answers: [["Yes", 1], ["No", "stay"]] },
    { id: "stay", q: "Part of a hospital stay?", answers: [["A planned admission", 5], ["Discharge to post-acute care", 6], ["No", "drug"]] },
    { id: "drug", q: "A drug filled at a pharmacy (pharmacy benefit)?", answers: [["Yes", 4], ["No", "split"]] },
    { id: "split", q: "Ordered by one organization, done by another?", answers: [["Yes", 3], ["No", 2]] }
  ],

  /* Care settings on the decision map: groups of the settings in the lookup table (section 4) */
  facilities: [
    { label: "Emergency department", settings: ["Emergency department"] },
    { label: "Physician office or clinic", settings: ["Physician office or clinic"] },
    { label: "Hospital outpatient or surgery center", settings: ["Hospital outpatient department", "Ambulatory surgery center", "Hospital outpatient or surgery center"] },
    { label: "Hospital stay", settings: ["Hospital inpatient", "Hospital"] },
    { label: "Specialty hospital", settings: ["Specialty hospital"], doc: ["Specialty hospitals** are not a path", "Delay: at one orthopedic specialty hospital"] },
    { label: "Ambulance or home health", settings: ["Ambulance supplier", "Home health agency"] },
    { label: "Nursing facility", settings: ["Nursing facility"] }
  ],

  /* Payer lens: rows of the route table in section 5 */
  payers: [
    { id: "epa", label: "Federal ePA rule payers", short: "MA, Medicaid, exchange", row: "ePA payers" },
    { id: "private", label: "Private payers", short: "Employer and commercial", row: "Private payers" },
    { id: "gov", label: "Original Medicare", short: "Paid through the MACs", row: "Original Medicare" }
  ],

  outcomes: [
    { id: "ok", label: "Approved" },
    { id: "more", label: "More information" },
    { id: "no", label: "Denied" }
  ],

  /* One entry per path. cols are the doc's five steps; a path may split Follow-up in two.
     step.row names the row of the path card table the drawer shows.
     step.note names a paragraph in the path's notes ("Observation is not admission").
     step.common = taken from the common steps in section 1.3.
     edge: [from, to, label, condition]. condition keys: outcome, or a switch id. */
  paths: {
    1: {
      cols: ["Check", "Gather", "Submit", "Response", "Follow-up"],
      payerLens: false, outcomes: false,
      switches: [
        { id: "adm", q: "Admitted after stabilizing?", options: [["yes", "Yes, admitted"], ["no", "No, discharged"]] },
        { id: "ps", q: "Medicare Advantage or Medicaid managed care?", options: [["yes", "Yes"], ["no", "No, another payer"]], when: { adm: "yes" } }
      ],
      steps: [
        { id: "T", col: 0, row: "Check" },
        { id: "D", col: 1, row: "Gather" },
        { id: "N", col: 2, row: "Submit", when: { adm: "yes" } },
        { id: "Q", col: 2, row: "Submit", when: { adm: "yes", ps: "yes" } },
        { id: "P", col: 3, row: "Response", when: { adm: "yes", ps: "yes" } },
        { id: "U", col: 4, row: "Follow-up", when: { adm: "yes" }, link: 5 },
        { id: "LT", extra: true, lane: "HS", col: 4, label: "Later care: normal PA rules apply", show: "when", when: { adm: "no" } }
      ],
      edges: [
        ["T", "D"], ["D", "N", "", { adm: "yes" }], ["N", "U"], ["D", "Q", "", { ps: "yes" }], ["Q", "P"], ["P", "U"],
        ["D", "LT", "discharged", { adm: "no" }]
      ]
    },
    2: {
      cols: ["Check", "Gather", "Submit", "Response", "Follow-up"],
      payerLens: true, outcomes: true, outcomeWhen: { req: "yes" },
      switches: [
        { id: "req", q: "Does this payer require PA for it?", options: [["yes", "Yes"], ["no", "No"]] },
        { id: "site", q: "Where is it done?", options: [["hosp", "Hospital outpatient or surgery center"], ["office", "In the office or clinic"]] },
        { id: "conv", q: "Does the case end in a hospital stay?", options: [["no", "No"], ["yes", "Yes, admitted after the procedure"]], when: { site: "hosp" } }
      ],
      steps: [
        { id: "O", col: 0, row: "Check" },
        { id: "L", col: 0, row: "Check" },
        { id: "GO0", extra: true, lane: "OS", col: 1, label: "No PA needed: go ahead", common: "RQ -- No --> GO", when: { req: "no" }, end: true, ok: true },
        { id: "C", col: 1, row: "Gather", when: { req: "yes" } },
        { id: "S", col: 1, row: "Gather", when: { req: "yes" } },
        { id: "SB", col: 2, row: "Submit", label: "Submit the request", when: { req: "yes" } },
        { id: "R", col: 3, row: "Response", when: { req: "yes" } },
        { id: "CF", col: 4, row: "Follow-up", when: { req: "yes", site: "hosp" }, ok: true },
        { id: "GO", extra: true, lane: "CL", col: 4, label: "Approved: the service goes ahead", common: "DC -- Approved", when: { req: "yes", site: "office" }, end: true, ok: true },
        { id: "PP", col: 4, row: "Follow-up", when: { req: "yes" } },
        { id: "AD", extra: true, lane: "HA", col: 4, label: "Admitted: notify the plan, path 5 from here", note: "When an outpatient case becomes a hospital stay", notePath: 5, when: { site: "hosp", conv: "yes" }, link: 5 }
      ],
      edges: [
        ["O", "L"], ["L", "C", "", { req: "yes" }], ["L", "GO0", "not required", { req: "no" }], ["C", "S"], ["S", "SB"], ["SB", "R"],
        ["R", "CF", "approved", { outcome: "ok", site: "hosp" }], ["R", "GO", "approved", { outcome: "ok", site: "office" }],
        ["R", "C", "more information", { outcome: "more" }], ["R", "PP", "denied", { outcome: "no" }],
        ["CF", "AD", "admitted", { conv: "yes" }], ["GO0", "AD", "admitted", { site: "hosp", conv: "yes" }]
      ]
    },
    3: {
      cols: ["Check", "Gather", "Submit", "Response", "Follow-up"],
      payerLens: true, outcomes: true, outcomeWhen: { req: "yes" },
      switches: [
        { id: "req", q: "Does this payer require PA for it?", options: [["yes", "Yes"], ["no", "No"]] },
        { id: "holder", q: "Who must request the PA?", options: [["office", "The ordering office"], ["supplier", "The supplier, lab or center"]], when: { req: "yes" } }
      ],
      steps: [
        { id: "O", col: 0, row: "Check" },
        { id: "L", col: 0, row: "Check" },
        { id: "GO0", extra: true, lane: "OS", col: 1, label: "No PA needed: go ahead", common: "RQ -- No --> GO", when: { req: "no" }, end: true, ok: true },
        { id: "S", col: 1, row: "Gather", when: { req: "yes" } },
        { id: "SO", col: 2, row: "Submit", label: "Ordering office submits", when: { req: "yes", holder: "office" } },
        { id: "SS", col: 2, row: "Submit", label: "Supplier, lab or center submits", when: { req: "yes", holder: "supplier" } },
        { id: "R", col: 3, row: "Response", when: { req: "yes" } },
        { id: "CF", col: 4, row: "Follow-up", when: { req: "yes" }, ok: true },
        { id: "AP", extra: true, lane: "CL", col: 4, label: "Peer-to-peer talk, then appeal", common: "DC -- Denied --> P2P --> APL", when: { req: "yes" } }
      ],
      edges: [
        ["O", "L"], ["L", "S", "", { req: "yes" }], ["L", "GO0", "not required", { req: "no" }],
        ["S", "SO", "", { holder: "office" }], ["SO", "R"], ["S", "SS", "", { holder: "supplier" }], ["SS", "R"],
        ["R", "CF", "approved", { outcome: "ok" }], ["R", "S", "more information", { outcome: "more" }], ["R", "AP", "denied", { outcome: "no" }]
      ]
    },
    4: {
      cols: ["Check", "Gather", "Submit", "Response", "Follow-up"],
      payerLens: false, outcomes: true,
      switches: [
        { id: "how", q: "How does the need for PA show up?", options: [["reject", "The pharmacy claim rejects"], ["epa", "At prescribing, by ePA"]] }
      ],
      steps: [
        { id: "RX", col: 0, row: "Check" },
        { id: "RJ", col: 0, row: "Check", when: { how: "reject" } },
        { id: "PA", col: 1, row: "Gather" },
        { id: "S", col: 2, row: "Submit" },
        { id: "R", col: 3, row: "Response" },
        { id: "FL", col: 4, row: "Follow-up", ok: true },
        { id: "AP", col: 4, row: "Follow-up" }
      ],
      edges: [
        ["RX", "RJ", "", { how: "reject" }], ["RJ", "PA"], ["RX", "PA", "ePA at prescribing", { how: "epa" }], ["PA", "S"], ["S", "R"],
        ["R", "FL", "approved", { outcome: "ok" }], ["R", "PA", "more information", { outcome: "more" }], ["R", "AP", "denied", { outcome: "no" }]
      ]
    },
    5: {
      cols: ["Check", "Gather", "Submit", "Response", "Follow-up", "During the stay", "After each review"],
      payerLens: true, outcomes: true,
      outcomeLabel: "The admission decision", outcomeWhen: { start: "planned", adpa: "yes" },
      noLens: ["NT", "R2", "CU"],
      lensText: { gov: { PL: "Original Medicare has no PA for admission", CU: "Original Medicare: no payer concurrent review found in the sources" } },
      lensLabel: { gov: { NT: "Admit the patient", CU: "The hospital's own utilization review" } },
      switches: [
        { id: "start", q: "How does the stay start?", options: [["planned", "A planned admission"], ["op", "An outpatient procedure that ends in an admission"], ["obs", "Observation that becomes an admission"]] },
        { id: "adpa", q: "Does the admission need PA?", options: [["yes", "Yes"], ["no", "No"]], when: { start: "planned" }, hidden: true, fromLens: { gov: "no" } },
        { id: "pcr", q: "Does the payer review the stay?", options: [["yes", "Yes"], ["no", "No"]], hidden: true, fromLens: { gov: "no" } },
        { id: "cs", q: "The continued-stay decision", hideOnOutcome: "no", when: { pcr: "yes" }, options: [["ok", "Approved"], ["more", "More information"], ["no", "Denied"]], last: true, decision: true }
      ],
      steps: [
        { id: "PL", col: 0, row: "Check", when: { start: "planned" } },
        { id: "OP", extra: true, lane: "HS", col: 0, label: "Outpatient procedure ends in an admission", note: "When an outpatient case becomes a hospital stay", when: { start: "op" } },
        { id: "OB", extra: true, lane: "HS", col: 0, label: "Observation: outpatient status, then admitted", note: "Observation is not admission", when: { start: "obs" } },
        { id: "GA", extra: true, lane: "OS", col: 1, row: "Gather", label: "Collect evidence for admission", when: { start: "planned", adpa: "yes" } },
        { id: "RQ", col: 2, row: "Submit", when: { start: "planned", adpa: "yes" } },
        { id: "R1", col: 3, row: "Response", when: { start: "planned", adpa: "yes" } },
        { id: "NT", col: 4, row: "Submit" },
        { id: "CU", col: 5, row: "Follow-up" },
        { id: "R2", col: 5, row: "Response", when: { pcr: "yes" } },
        { id: "DS", extra: true, lane: "HS", col: 6, label: "Discharge, or move to path 6", common: "AP --> ST", ok: true, end: true, link: 6 },
        { id: "PP0", extra: true, lane: "PH", col: 4, label: "Peer-to-peer talk, then appeal", common: "DC -- Denied --> P2P --> APL", when: { start: "planned", adpa: "yes" }, end: true },
        { id: "PP", col: 6, row: "Follow-up", when: { pcr: "yes" } }
      ],
      edges: [
        ["PL", "GA", "", { adpa: "yes" }], ["PL", "NT", "admitted, no PA", { adpa: "no" }], ["GA", "RQ"], ["RQ", "R1"], ["R1", "NT", "approved", { outcome: "ok" }], ["R1", "GA", "more information", { outcome: "more" }],
        ["R1", "PP0", "denied", { outcome: "no" }],
        ["OP", "NT", "notice"], ["OB", "NT", "notice"],
        ["NT", "CU"], ["CU", "R2", "", { pcr: "yes" }], ["CU", "DS", "", { pcr: "no" }], ["R2", "DS", "approved", { cs: "ok" }], ["R2", "CU", "next review date", { cs: "ok" }],
        ["R2", "CU", "more information", { cs: "more" }], ["R2", "PP", "denied", { cs: "no" }]
      ]
    },
    6: {
      cols: ["Check", "Gather", "Submit", "Response", "Follow-up"],
      payerLens: true, outcomes: true,
      switches: [
        { id: "sub", q: "Who submits the PA?", options: [["hosp", "The discharging hospital"], ["rf", "The receiving facility"]] }
      ],
      steps: [
        { id: "CH", col: 0, row: "Check" },
        { id: "DP", col: 1, row: "Gather" },
        { id: "SB", col: 2, row: "Submit", when: { sub: "hosp" } },
        { id: "RS", extra: true, lane: "RF", col: 2, row: "Submit", label: "Receiving facility submits PA", when: { sub: "rf" } },
        { id: "R", col: 3, row: "Response" },
        { id: "AC", col: 4, row: "Follow-up", ok: true },
        { id: "AL", col: 4, row: "Follow-up" }
      ],
      edges: [
        ["CH", "DP"], ["DP", "SB", "", { sub: "hosp" }], ["SB", "R"], ["DP", "RS", "", { sub: "rf" }], ["RS", "R"],
        ["R", "AC", "approved", { outcome: "ok" }], ["R", "DP", "more information", { outcome: "more" }], ["R", "AL", "denied", { outcome: "no" }]
      ]
    }
  },

  /* Preset cases. Only settings, payer route and outcome: no patient data. */
  cases: [
    { name: "Infused drug in a clinic", payer: "Medicare Advantage", path: 2, sw: { req: "yes", site: "office" }, route: "epa", outcome: "ok" },
    { name: "Knee surgery at a surgery center", payer: "Employer plan", path: 2, sw: { req: "yes", site: "hosp", conv: "no" }, route: "private", outcome: "more" },
    { name: "Outpatient surgery that ends in an admission", payer: "Medicare Advantage", path: 2, sw: { req: "yes", site: "hosp", conv: "yes" }, route: "epa", outcome: "ok" },
    { name: "The hospital stay after outpatient surgery", payer: "Medicare Advantage", path: 5, sw: { start: "op", cs: "ok" }, route: "epa", outcome: "ok" },
    { name: "Emergency visit, admitted", payer: "Medicare Advantage", path: 1, sw: { adm: "yes", ps: "yes" } },
    { name: "Genetic test at an outside lab", payer: "Commercial plan", path: 3, sw: { req: "yes", holder: "office" }, route: "private", outcome: "no" },
    { name: "Planned surgery stay", payer: "Commercial plan", path: 5, sw: { start: "planned" }, route: "private", outcome: "ok" },
    { name: "Observation that becomes an admission", payer: "Medicaid managed care", path: 5, sw: { start: "obs" }, route: "epa", outcome: "ok" },
    { name: "Discharge to a nursing facility", payer: "Medicare Advantage", path: 6, sw: { sub: "hosp" }, route: "epa", outcome: "no" },
    { name: "Prescription at a pharmacy", payer: "Employer plan", path: 4, sw: { how: "reject" }, outcome: "ok" }
  ]
};
