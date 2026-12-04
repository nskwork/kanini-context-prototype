/* Figures for the numbers tab. "check" holds the exact wording the figure comes from;
   tools/check.mjs fails the build if that wording is not in the research document. */
window.PA_NUMBERS = [
  {
    title: "The work in physician offices",
    note: "From the 2025 AMA prior authorization physician survey.",
    tiles: [
      { v: "40", u: "PAs a week", t: "Average PAs a physician completes each week.", src: [58], check: ["average of 40 PAs per week"] },
      { v: "13", u: "hours a week", t: "Physician and staff time spent on PA each week.", src: [58], check: ["average of 13 hours of physician and staff time each week"] },
      { v: "40%", u: "of physicians", t: "Employ staff who work only on PA.", src: [58], check: ["40% of physicians employ staff who work only on PA"] },
      { v: "62%", u: "find it hard", t: "Say it is hard to know whether a medical service needs PA. For drugs it is 63%.", src: [15], check: ["63% of physicians say so for drugs and 62% for medical services"] }
    ]
  },
  {
    title: "How requests are sent",
    note: "Most medical PA is still not fully electronic.",
    tiles: [
      { v: "40%", u: "fully electronic", t: "Medical PA done fully electronically in the 2025 CAQH Index, up from 31% in 2023.", src: [62], check: ["rose from 31% (2023 CAQH Index) to 40% (2025 CAQH Index)"] },
      { v: "24%", u: "of physicians", t: "Say their EHR offers electronic PA for prescription drugs.", src: [15], check: ["Only 24% of physicians say their EHR offers ePA for prescription drugs"] },
      { v: "27%", u: "of physicians", t: "Say the drug PA information in their EHR is rarely or never accurate.", src: [15], check: ["27% say the drug PA information in their EHR is \\\"rarely or never accurate\\\""] }
    ]
  },
  {
    title: "How requests end in Medicare Advantage, 2024",
    note: "KFF analysis of plan reports.",
    tiles: [
      { v: "53M", u: "requests", t: "Nearly 53 million PA requests in one year.", src: [67], check: ["nearly 53 million PA requests"] },
      { v: "7.7%", u: "denied", t: "4.1 million requests denied in full or in part.", src: [67], check: ["4.1 million (7.7%) denied in full or in part"] },
      { v: "11.5%", u: "appealed", t: "Share of denials that went to appeal.", src: [67], check: ["11.5% of denials appealed"] },
      { v: "80.7%", u: "overturned", t: "Share of appeals partly or fully overturned.", src: [67], check: ["80.7% of appeals partly or fully overturned"] }
    ]
  },
  {
    title: "Skilled nursing facility admissions in Medicare Advantage",
    note: "OIG review of 19 plans, requests from June 2024.",
    tiles: [
      { v: "12%", u: "denied", t: "Share of skilled nursing facility admission requests denied.", src: [55], check: ["12% of SNF admission requests were denied in June 2024"] },
      { v: "95%", u: "overturned", t: "Share of appealed denials overturned. 18% of denials were appealed.", src: [55], check: ["Of the 18% of denials appealed, 95% were overturned"] },
      { v: "40%", u: "denied", t: "Denial rate for nursing home residents, against 11% for other enrollees.", src: [55], check: ["Requests from nursing home residents were denied 40% of the time, against 11% for other enrollees"] }
    ]
  }
];
