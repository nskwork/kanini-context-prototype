# Prior authorization end to end: three kinds of payer, and where KANINI's work fits

Research and design only. No application code was written or changed. Status as of 30 November 2026. Every regulatory, standards, date, payer and program claim carries a source number from the list at the end. Anything that could not be read in an official source is marked "not verified".

## Contents

- [One-page summary](#one-page-summary)
- [Part 1: the three routes](#part-1-the-three-routes)
- [Part 2: the journey matrix](#part-2-the-journey-matrix)
- [Part 3: system diagrams](#part-3-system-diagrams)
- [Part 4: where the existing work fits](#part-4-where-the-existing-work-fits)
- [Part 5: options and recommendation](#part-5-options-and-recommendation)
- [Part 6: a pluggable ePA agent (design only)](#part-6-a-pluggable-epa-agent-design-only)
- [Part 7: multi-agent design](#part-7-multi-agent-design)
- [Phase 2 additions (4 December 2026)](#phase-2-additions-4-december-2026)
- [Corrections to the inputs](#corrections-to-the-inputs)
- [Not verified](#not-verified)
- [Sources](#sources)

---

## One-page summary

**The question.** The prototype answers the first question of prior authorization (PA): does this order need PA, and are the criteria met. The rest of the journey is gather, submit, response and follow-up. How each step works depends on the kind of payer.

**Three routes.**

| | Route A: ePA under CMS-0057-F | Route B: payers without ePA | Route C: Medicare and Medicaid directly |
| :-- | :-- | :-- | :-- |
| Who | Medicare Advantage (MA), Medicaid and CHIP fee-for-service (FFS), Medicaid managed care, CHIP managed care, QHP issuers on the Federally Facilitated Exchanges [2][3] | Commercial and other private plans outside the rule (employer and fully insured plans) | Original Medicare, run through Medicare Administrative Contractors (MACs) [55]; Medicaid and CHIP FFS run by each state |
| Channel in 2027 | FHIR Prior Authorization API, with HL7 Da Vinci CRD, DTR and PAS recommended [3][4] | Payer portals, multi-payer portals, X12 278 through clearinghouses, phone and fax [26][32][33] | MAC portals, esMD (including X12 278), fax and mail [48][56][57]; state portals for Medicaid FFS [60][61] |
| Required dates | 72 hours expedited and 7 calendar days standard from 1 January 2026; specific denial reason from 2026; API by 1 January 2027 (Medicaid and CHIP managed care: rating period from that date; FFE QHP issuers: plan year from that date) [3][66] | Set by state law and ERISA, for example Washington's 2027 API mandate and response times [37][45] | Original Medicare programs: 7 calendar days standard for OPD and DMEPOS since 1 January 2025 [47][49]; Medicaid and CHIP FFS are Route A payers [21][23] |
| Drugs | Excluded from CMS-0057-F [3]; CMS-0062-P proposes to add them from 1 October 2027 [11] | Pharmacy benefit uses NCPDP SCRIPT ePA [41] | Medicaid outpatient drugs: 24-hour response (from a state plan) [62] |

**Why Medicare and Medicaid appear in two routes.** Medicare Advantage is a private plan and an impacted payer, so it is Route A; Original Medicare is run by CMS through MACs and is not an impacted payer, so it is Route C [2][66]. State Medicaid and CHIP fee-for-service run their own PA process today (Route C), but they are impacted payers: the 72-hour and 7-day clocks apply from 2026, and the API is due in 2027, when they join Route A [3][21][23][66].

**The journey.** Five steps: check, gather, submit, response, follow-up. The payer can answer approved, denied, pended, more information needed, or partly approved. Follow-up covers deadlines, status, peer-to-peer review and appeals.

**Where KANINI's work sits.**

- **KANINI Context is the build-time context.** It tells a team building a PA agent what it must implement: CMS-0057-F, CRD, DTR and PAS, the guardrails, and the gates. Today it holds CMS-0057-F and the Da Vinci guides, but only for payer projects. Its one PA pattern, `PAT-PA-API`, is the payer-side API stack. It has no provider-side pattern.
- **The prototype's payer-rule store is the agent's run-time ground truth.** It covers the check step for one demo use case, and parts of gather and submit (documentation lists, decision clocks, the payer's channels). It does not submit, track or appeal.

**The main finding.** CMS-0057-F makes ePA a regulated channel from 1 January 2027, but only for impacted payers and only for items and services that are not drugs [3]. Drug PA will not travel on that channel until CMS-0062-P is final, and CMS-0062-P was still a proposed rule on 30 November 2026 [1][12]. This is one factor when choosing a pilot service. The prototype's drug example (ESAs and IV iron) was demo scope only, not a decision about what to build next. On the provider side, HTI-4 created EHR certification criteria for CRD, DTR and PAS [13]. The CMS ePA measure is optional with bonus points in 2027 and mandatory from 2028, for hospitals and for MIPS clinicians [1][15]. Provider demand for ePA tools therefore has a date.

Two proposals, not yet final, would widen the FHIR channel:

- **CMS-0062-P.** It would replace X12 278 with FHIR (CRD, DTR, PAS) as the HIPAA standard for PA transactions, 24 months after a final rule [67]. HIPAA standards bind all covered entities, so this would bring commercial payers (Route B) onto the same channel.
- **CY 2028 MA proposed rule (20 November 2026).** It would require MA provider contracts to include a term that in-network providers submit PA requests and documentation through the plan's FHIR Prior Authorization API [75].

**Recommendation (Part 5).**

- **First choice: provider side or payer side.** KANINI could build a provider-side PA agent for clinics, or help impacted payers build their CMS-0057-F Prior Authorization API by 1 January 2027 (Part 5). The points below are the provider-side recommendation.
- Focus on Route A: a provider-side ePA agent built on CRD, DTR and PAS, and a human approval before every submission. The payer's CRD answer is the authority when offered; the client's rule store is the backup for payers without CRD and an early warning when the two disagree.
- Put its value where EHR-native ePA stops: chart evidence for documentation, the rule store as backup and early warning, channels for payers without APIs, deadlines, and follow-up and appeals.
- Pilot one service line across two or three payers: at least one with a live MA FHIR API and one reached through X12 278 or a portal package. Choose the service on volume, payer readiness and the client's needs. Whether it is a drug is one factor: drug PA is outside CMS-0057-F until CMS-0062-P is final.

---

## Part 1: the three routes

### Route A: ePA under CMS-0057-F

**Who it applies to.**

- **Impacted payers:** Medicare Advantage organizations, state Medicaid and CHIP fee-for-service programs, Medicaid managed care plans, CHIP managed care entities, and QHP issuers on the Federally Facilitated Exchanges (FFEs) [2][3].
- **Original Medicare:** not an impacted payer ("Medicare FFS is not an impacted payer") [66].
- **QHP issuers on the FFEs:** excluded from the decision timeframe provision only [3]. CMS-0062-P proposes to add 7-day and 72-hour non-drug timeframes for them from 1 October 2027 [11].

**What the rule requires, and from when.**

| Requirement | Date | Source |
| :-- | :-- | :-- |
| Decide expedited requests within 72 hours and standard requests within 7 calendar days (not QHP issuers on the FFEs) | 1 January 2026 for MA and Medicaid and CHIP FFS; rating period beginning on or after 1 January 2026 for Medicaid and CHIP managed care | [3][66] |
| Give a specific reason for every denial, by any channel (portal, fax, email, mail or phone) | 2026 (same staggering as above; plan year for FFE QHP issuers) | [3][66] |
| Publicly report PA metrics; first report | by 31 March 2026 | [3] |
| Prior Authorization API, Provider Access API, Payer-to-Payer API, PA data in the Patient Access API | 1 January 2027 for MA and Medicaid and CHIP FFS; rating period beginning on or after 1 January 2027 for Medicaid and CHIP managed care; plan year beginning on or after 1 January 2027 for FFE QHP issuers | [66] |
| None of the rule's policies apply to PA for drugs | | [3] |

The same timeframes appear in each program's regulation:

- **MA:** 42 CFR 422.568(b)(1) and 422.572(a) [18][19]. Both clocks may be extended by up to 14 calendar days in defined cases: the enrollee asks, the plan needs information from a non-contract provider, or there are extraordinary circumstances. The plan must give written notice [18][19].
- **Medicaid FFS:** 42 CFR 440.230(e)(1), "unless a shorter minimum timeframe is established under State law" [21].
- **Medicaid managed care:** 42 CFR 438.210(d), extendable by up to 14 days [22].
- **CHIP:** 42 CFR 457.495(d) [23].

CMS lists all of these together in its FAQ [24].

MA has stricter clocks for Part B drugs:

- **Standard:** 72 hours, which may not be extended [18].
- **Expedited:** 24 hours [19].
- **Late decisions:** a decision that is not made in time is itself an adverse determination, and it can be appealed [18].

**The Prior Authorization API.** The API must:

- list covered items and services;
- identify documentation requirements;
- support a PA request and response;
- say whether the payer approves (and until when), denies (with a specific reason) or asks for more information [3].

The CMS workflow [4] shows these steps from inside the EHR:

1. Coverage requirements discovery through CRD and CDS Hooks.
2. Documentation through a SMART app (DTR).
3. The request and decision through PAS.

USCDI, FHIR, US Core and SMART App Launch are required. CRD, DTR and PAS are recommended [4].

**Provider Access API.** From 1 January 2027 it also lets in-network providers with a treatment relationship see a patient's PA status and decision dates for items and services (not drugs), unless the patient opts out. The requirement applies to all impacted payers; the MA regulation is cited here [109][110].

**The Da Vinci guides and how they reach the EHR.**

| Guide | What it does | How it reaches the EHR | Version |
| :-- | :-- | :-- | :-- |
| CRD (Coverage Requirements Discovery) | The EHR asks the payer, during ordering, whether coverage applies, whether PA is needed and what documentation is required | CDS Hooks. Six hooks: appointment-book, encounter-start, encounter-discharge, order-dispatch, order-select and order-sign. Clients must support order-sign for the order types they support [5] | 2.2.1, published 27 March 2026 [5] |
| DTR (Documentation Templates and Rules) | The payer supplies FHIR Questionnaires with CQL logic. The EHR fills in what it can from the chart, and the clinician completes the rest | A SMART on FHIR app, or the same function built into the EHR [6] | 2.2.0, published 27 March 2026 [6] |
| PAS (Prior Authorization Support) | Sends the request as a FHIR Claim bundle and receives the decision as a ClaimResponse | FHIR API: `Claim/$submit` for requests, and for changes and cancels. Subscriptions are required for pended outcomes (R4 backport, rest-hook, full resource). `$inquire` is for manual status checks and should not be used to poll for a final result [7] | 2.2.1, published 27 March 2026 [7] |

Three more Da Vinci pieces matter for the journey:

- **CDex (Clinical Data Exchange, 2.1.0).** When a payer asks for more information on a pended request, the provider system creates a PAS Task for each request type (`attachment-request-code` or `attachment-request-questionnaire`). It returns the material with the CDex `$submit-attachment` operation to the payer's address in the Task [105][106]. A Claim update through `$submit` is for changing or cancelling the request, not for answering it [7].
- **HRex endpoint discovery (1.2.0).** A payer can publish where its CRD, DTR and PAS endpoints are through a `.well-known/davinci-configuration` address returned in the X12 271 eligibility response [107].
- **A "satisfied" answer in CRD.** CRD can return `pa-needed = satisfied` with a `satisfied-pa-id` (an authorization number). This means the conditions are already met and no separate PAS request is needed [111].

**Versions.**

- **CMS-0057-F** named CRD 2.0.1, DTR 2.0.0 and PAS 2.0.1, and payers may use updated versions [3].
- **HTI-4** (August 2025) adopted version 2.0.1 of all three for EHR certification [68].
- **45 CFR 170.215** now lists CRD 2.2.1, DTR 2.2.0 and PAS 2.2.1, as amended by the final rule published on 4 August 2026 (91 FR 50367), effective 1 October 2026 [69][122]. That rule finalized only the health IT standards part of CMS-0062-P; its payer provisions are still proposed [12][122].
- **CMS-0062-P** proposes to make the three guides required for impacted payers, not only recommended, from 1 October 2027 [67].

An agent therefore has to handle more than one version at a time.

**PAS and X12 278.**

- HIPAA names X12 278 as the standard for the referral certification and authorization transaction. PAS was built to be converted to and from X12 278 by an intermediary [8].
- On 28 February 2024, CMS announced enforcement discretion [9][10]. It will take no HIPAA enforcement action against covered entities that choose not to use X12 278 as part of an electronic FHIR prior authorization process. The letter states no end date [9].
- Covered entities may also keep an X12-only PA transaction [3].
- CMS-0062-P (Federal Register, 14 April 2026) proposes that HHS adopt FHIR with the CRD, DTR and PAS guides "in place of" the X12N 278 standard [67]:
  - **Scope:** dental, professional and institutional PA transactions, not retail pharmacy [67].
  - **Related standards:** FHIR in place of X12N 270/271 for eligibility checks tied to PA, and CDex for attachments [67].
  - **Compliance:** 24 months after a final rule, or 36 months for small health plans [67].
  - **No parallel standards:** HHS says it disagrees with adopting multiple standards for the same transaction indefinitely [67].
  - **Reach:** HIPAA transaction standards bind all covered entities, including commercial plans.
- PAS carries X12 278 Review Decision Reason Codes. X12 maintains and copyrights these codes, so using them needs an X12 licence check [25].

**Drugs.** CMS-0057-F does not apply to drugs [3]. CMS-0062-P was released on 10 April 2026 [11]. Its comment period closed on 15 June 2026, and it was still a proposed rule on the CMS page last modified 8 October 2026 [12] and on the CMS ePA overview last modified 10 November 2026 [1]. It proposes:

- drugs under the medical benefit in the PA APIs;
- NCPDP SCRIPT, Formulary and Benefit, and RTPB for pharmacy-benefit drugs at Medicaid, CHIP and FFE QHP issuers;
- drug decisions for Medicaid and CHIP managed care and Medicaid FFS within 24 hours for covered outpatient drugs, and within 7 days (standard) or 72 hours (expedited) for other drugs; 24 hours for CHIP FFS prescription drugs with federal matching funds [11][67];
- 72 hours standard and 24 hours expedited for FFE QHP issuers;
- most of it from 1 October 2027 [11].

It also proposes [67]:

- adding small-group QHP issuers on the FF-SHOPs as impacted payers;
- requiring impacted payers to report their API endpoints to CMS within 60 days of a final rule, for central publication.

**Readiness: what is live today and what comes in 2027.**

- **Payers.**
  - The APIs are required from 1 January 2027. CMS asks providers to start testing now [1].
  - The June 2025 industry pledge commits the signing plans to:
    - standardize ePA on FHIR;
    - reduce the services subject to PA by 1 January 2026;
    - give real-time approvals for most requests by 2027;
    - have medical professionals review clinical denials [16].
  - The AHIP letter on the pledge says the FHIR ePA will be "operational and available" by 1 January 2027. It also says at least 80 percent of electronic approvals with complete documentation will be answered in real time in 2027 [44].
  - No CMS source was found that counts payers live in production today (not verified). CMS-0062-P's proposed endpoint reporting would create one [67].
  - A WEDI survey fielded in February 2026 (86 responses) found that 10 percent of payers had not started the API work, down from 33 percent in October 2025. Of the providers who answered, 47 percent expected to meet the 1 January 2027 date, down from 69 percent [72].
- **EHR vendor networks.** At least one EHR vendor offers payers a single FHIR-based connection to the providers on its EHR network. Payers then receive CRD, DTR and PAS traffic through that network instead of building one connection per provider [65]. This is a vendor statement, and the network size it gives is the vendor's own figure (not verified). Where a provider's EHR already offers ePA this way, a separate provider-side agent has to add value beyond the three guides.
- **CAQH 2025 Index.**
  - 63 percent of medical plans are still developing their ePA FHIR APIs.
  - 20 percent of providers have begun implementation [27][86].
- **EHRs.**
  - HTI-4 took effect on 1 October 2025 [13]. It added certification criteria for provider-side CRD (g)(31), DTR (g)(32) and PAS (g)(33), plus workflow triggers (j)(20) and subscriptions (j)(21) [13].
  - It also requires NCPDP SCRIPT ePA transactions for e-prescribing [13], and a Real-Time Prescription Benefit criterion, (b)(4), in the Base EHR definition from 1 January 2028 [13].
- **Provider incentives.**
  - Hospitals: the ePA measure is an optional bonus measure for CY 2027 and mandatory from CY 2028 [1][15].
  - MIPS clinicians: the ePA measure is optional with 10 bonus points in CY 2027 [15]. It is required from CY 2028, using modules certified to (g)(31) to (g)(33) [15].
  - The CY 2027 Physician Fee Schedule final rule also adds an Electronic Prior Authorization for Prescription Drugs measure, required from the CY 2028 performance period [70][71].
- **Testing.** ONC-supported Inferno test kits exist for CRD, DTR and PAS [1].

**What is hard today.**

- Payer readiness varies, and APIs arrive payer by payer.
- Drugs are excluded.
- CRD and DTR need EHR support at the point of ordering.
- The X12 path stays in place alongside the FHIR path.
- Decision clocks are met in the payer's operations, not by the API [3].

**How it could be automated.**

- An EHR-integrated agent calls CRD at order-sign, runs DTR to prefill the questionnaire, and submits PAS.
- It subscribes to updates and tracks the decision clock.

**What a provider-side agent would do.**

- Use the payer's CRD answer as the authority. Compare it with the client's rule store only as an early warning: a difference (for example, after a payer's policy changed) is flagged to a person and to rule curation, and never overrides CRD.
- Prefill DTR from the chart and show what is missing.
- Assemble the PAS bundle.
- Subscribe to pended responses.
- Answer requests for more information through CDex.
- Map denial reason codes to next steps.
- Draft peer-to-peer briefs and appeals.

**Where a person must stay in the loop.**

- **Before submission:** a clinician signs the clinical answers and the order. Staff approve the submission.
- **On denials:** a person decides between resubmitting, peer-to-peer review and appeal.
- **On every clinical statement** the agent drafts.

The KANINI Context guardrail GR-AI-02 already says that no adverse decision on care or coverage is fully automated. For MA, CMS requires adverse medical necessity decisions on the payer side to be reviewed by a physician or other appropriate health care professional [20]. The February 2024 CMS FAQ says MA plans may use algorithms to assist, but not to decide on data other than the individual patient's circumstances [17].

### Route B: payers without ePA (commercial and other private payers)

**Who it applies to.** Commercial and other private plans that CMS-0057-F does not cover. Examples are employer plans (self-funded plans under ERISA) and fully insured plans outside the FFE.

**How PA is done today.**

- **Modes.** The CAQH Index groups PA into three modes [26]:
  - fully electronic (X12 278);
  - partially electronic (web portals and IVR phone menus);
  - fully manual (phone, mail, fax, email).
- **Most common channel.** Providers most often request PA through a portal [26].
- **Time per request.** CAQH reports 24 minutes by phone, fax or email, and 16 minutes on a plan portal [26].
- **Channels by payer.**
  - Multi-payer portals: for example Availity Essentials. Some payers use it as their only provider portal [29].
  - Payer portals plus EDI, API, phone and fax: for example UnitedHealthcare. UnitedHealthcare accepts commercial fax only in four states [32].
  - X12 278, phone and fax: for example Cigna [33].
  - EDI through the provider website and Availity: for example Aetna [34].
- **Utilization management vendors** run PA for some payers and specialties. Cigna works with EviCore for precertification [33]. Carelon Medical Benefits Management runs PA for specialty and post-acute care through its own provider portal [87]. A plan's PA can therefore be delegated to a vendor or to a delegated medical group with its own rules (`docs/SCOPE_FINDINGS.md`, section 3).
- **Clearinghouses** carry the X12 278 between provider systems and payers.

**How documentation requirements are published.**

- PA code lists, for example UnitedHealthcare's advance notification lists and Cigna's precertification list [32][33].
- Medical policies and clinical policy bulletins [34].
- Licensed criteria sets. Examples:
  - A UnitedHealthcare commercial policy uses InterQual for medical necessity and level of care [35].
  - Aetna lists MCG guidelines among the criteria for utilization management [88].
  - Evernorth Behavioral Health uses MCG for mental health level-of-care reviews, ASAM criteria for substance use disorder, and LOCUS or CALOCUS in six states [89].

None of this is machine-readable in a standard form. This is the gap the subject-matter expert notes describe: the same MRI order needs different evidence at four payers.

**Responses and denials.**

- Answers come back in the same channel as the request: a portal message, an X12 278 response, a fax letter or a phone call.
- ERISA plans must decide urgent pre-service claims within 72 hours and other pre-service claims within 15 days [45].
- Their internal appeals must be decided within 72 hours (urgent) and 30 days (pre-service, one level) [45].
- After internal appeals, non-grandfathered plans and issuers must offer binding external review under 45 CFR 147.136 [76]:
  - It runs through a state process that meets the NAIC model act protections, or otherwise the federal process.
  - The federal process covers determinations based on medical necessity, appropriateness, health care setting, level of care or effectiveness. It also covers experimental treatment, rescissions and No Surprises Act protections.
  - The decision binds the plan and the claimant.

**State laws (three examples).**

| State | What it does | Dates | Source |
| :-- | :-- | :-- | :-- |
| Washington (RCW 48.43.830; WAC 284-43-2050) | **API:** carriers must run a PA API consistent with CMS final rules for medical services, enforced from 1 January 2027 even if the federal rules are delayed. Separately, they must offer an interoperable electronic process or API for prescription drug PA from 1 January 2027. A 2024 insurance department advisory gave 1 January 2026 for services; the current statute and rule replace that date. **Response limits:** electronic requests within 3 calendar days, excluding holidays (standard), and 1 calendar day (expedited); non-electronic requests within 5 and 2 calendar days. **When the clock starts:** under the statute, from submission of a request that contains the necessary information, with any request for missing information due within one calendar day; under the rule, once the carrier has the necessary information | API from 1 January 2027 for services; electronic process or API for drugs from the same date | [37][77][78] |
| Texas (HB 3459, 2021; updated by HB 3812, 2025) | Gold carding: a physician whose PA requests were approved at least 90 percent of the time is exempt. HB 3812 extended the evaluation period from six months to one year. Medicaid and CHIP plans are not included. Plans report exemption data annually from 2027 | HB 3812 effective 1 September 2025 | [38][39] |
| California (SB 1120, 2024) | In utilization review, AI tools may not supplant provider decision making. Medical necessity decisions are made only by a licensed physician or licensed health care professional. Insurance department guidance (5 May 2025) also points to the ACA Section 1557 nondiscrimination rules for decision support tools | 1 January 2025 | [40][79] |

**Gold carding in other states.** The rules are not uniform, so a rule store needs a per-state shape:

- **90 percent approval thresholds:**
  - Arkansas, from 1 January 2024 [80].
  - West Virginia, with an average of 30 procedures a year (in its HMO article) [81].
  - Wyoming, from 1 January 2026: a 12-month exemption, excluding pharmacy and prescription drugs, when at least 90 percent of requests for a service were approved and the provider made at least five requests in the past 12 months [82][121].
- **Payer-designed programs with no statutory percentage:**
  - Louisiana, at the issuer's discretion, pharmacy excluded [83].
  - Michigan, developed with participating providers [84].
- **Exemption for primary care:** Vermont bars PA for items and services ordered by a contracted primary care provider, except prescription drugs and out-of-network care, from 1 January 2025 [85].

Illinois' Prior Authorization Reform Act (215 ILCS 200) could not be read: the legislature's site returned an error on three attempts (not verified).

**Pharmacy benefit and medical benefit.**

- **Pharmacy benefit.** Drugs under the pharmacy benefit use NCPDP SCRIPT ePA transactions, such as PAInitiationRequest, PARequest, PAResponse and PAAppealRequest [41]. Medicare Part D must use SCRIPT version 2023011 exclusively from 1 January 2028 [41][42]. ePA networks carry these transactions; Surescripts and CoverMyMeds are well-known examples [33][43].
- **Medical benefit.** Drugs given in a clinic, such as ESAs and IV iron (the prototype's demo example), go through the medical PA channels above.

**Electronic adoption.**

- **Share of medical plan PA that is fully electronic** (CAQH Index editions; each edition reports the previous calendar year) [26][27]:
  - 31 percent in the 2023 Index;
  - 35 percent in the 2024 Index (calendar year 2023 data);
  - 40 percent in the 2025 Index.
- **How medical plans received PA, 2024 Index (calendar year 2023 data)** [26]:
  - 35 percent fully electronic;
  - 43 percent partly electronic (portals and IVR);
  - 22 percent fully manual.
- **Cost per PA transaction** (2024 report; industry cost, which is plan plus provider) [26]:
  - $16.29 manual (provider share $12.88);
  - $8.98 partly electronic (provider share $8.93);
  - $5.43 fully electronic (provider share $5.38).
- **AMA survey (May 2026)** [28]:
  - physicians average 40 PAs and 13 hours of physician and staff time a week;
  - 95 percent say PA delays care.

**Automation options and their risks.**

- **X12 278 through a clearinghouse.** This is the standard electronic path. Payer support and attachment handling vary.
- **Payer APIs.** Some payers offer them today, for example UnitedHealthcare [32]. Each one is a separate integration.
- **Portal automation (bots, screen scraping).**
  - Availity's access agreement forbids bots and scraping and allows suspension and legal action [30].
  - Availity points to its APIs as the alternative [31].
  - Portal automation is therefore a contract risk, not only a technical one.
- **Fax with structured cover sheets and tracking.** This is the fallback of last resort.
- **The voluntary industry pledge.** It covers commercial coverage as well as MA and Medicaid managed care [44]. It is not law.

**What a provider-side agent would do.**

- Check with the client's rule store.
- Gather evidence against the payer's documentation list.
- Fill the payer's form or X12 278 request.
- Route to a clearinghouse or API, or prepare a portal or fax package for staff.
- Track the clock that applies under state law or ERISA.

**Where a person must stay in the loop.**

- Every submission, every clinical statement and every response to a denial.
- Any portal step that the payer's terms reserve for a person.

### Route C: Medicare and Medicaid directly

**Original Medicare.** Original Medicare uses PA or prior review only through named programs, each with a closed list of items or services. The CMS index lists them [46].

| Program | What it covers | Where | Timeframe | Source |
| :-- | :-- | :-- | :-- | :-- |
| Hospital outpatient department (OPD) PA | Blepharoplasty, botulinum toxin, panniculectomy, rhinoplasty, vein ablation (from July 2020); implanted spinal neurostimulators and cervical fusion with disc removal (July 2021); facet joint interventions (July 2023) | Nationwide | 7 calendar days standard (requests from 1 January 2025); 2 business days expedited | [47] |
| DMEPOS Required Prior Authorization List | Listed HCPCS items, for example power mobility devices and orthoses; seven codes added January 2026, eight more from 28 October 2026; phase three from 26 April 2027. From 1 January 2026, suppliers with a provisional affirmation rate of at least 90 percent may be exempted (they may decline); first exemption cycle from 1 June 2026 | Nationwide | 7 calendar days standard (from 1 January 2025); 2 business days expedited | [49][99] |
| Repetitive scheduled non-emergent ambulance (RSNAT) | Independent ambulance suppliers; PA by the fourth round trip in 30 days, or prepayment review | Nationwide since 2022 | 7 calendar days standard (from 9 January 2025); expedited removed | [50] |
| Ambulatory surgical center (ASC) demonstration | Same five services as OPD; five years | CA, FL, TN, PA, MD, GA, NY (from 19 January 2026); TX, AZ, OH (from 16 February 2026) | 7 calendar days for initial and resubmitted requests; reasonable efforts to decide expedited requests within 2 business days | [51][90][91] |
| WISeR model | A list of selected items and services in an appendix to the provider guide. Examples: skin substitutes, electrical nerve stimulation, knee arthroscopy for knee osteoarthritis. PA is optional; claims without it get prepayment medical review | Six states (NJ, OH, OK, TX, AZ, WA), 1 January 2026 to 31 December 2031 | Participants typically decide within 3 calendar days for initial or resubmitted requests, and 2 calendar days if expedited. The 72-hour turnaround applies to the participant portal from 5 January 2026 (dates of service from 15 January 2026). Requests sent through the MAC may take longer | [52][92][93] |
| Review Choice Demonstration, home health | Pre-claim review or postpayment review; under pre-claim review each 30-day billing period gets its own UTN | IL, OH, TX, NC, FL, OK; California from 18 January 2027; extended to 31 May 2029 | 10 business days for initial and resubmitted requests | [53][94][95] |
| Review Choice Demonstration, IRF | IRF services | AL (2023), PA (2024), TX (March 2026), CA (May 2026); all of Jurisdiction J from 1 January 2027 | 2 business days for initial and resubmitted requests (business day ends 5 p.m. MAC local time) | [54][96] |
| DMEPOS probationary PA | Newly enrolled suppliers, or ownership changes, effective on or after 15 October 2026; 40 codes (38 orthoses, 2 osteogenesis stimulators); one year from the supplier's first claim | All newly enrolled DMEPOS suppliers | By the 5th business day, not more than 7 calendar days; expedited: reasonable efforts within 2 business days; affirmations valid 60 days | [97][98] |

The prototype's manifest already holds the program statistics, WISeR, ASC, DMEPOS probationary and IRF sources (`kanini_context/sources/manifest.json`).

**Who handles it.**

- **A/B MACs** process Part A and Part B claims for 12 geographic jurisdictions [55].
- **DME MACs** process DMEPOS claims in 4 jurisdictions [55].
- **WISeR:** requests can go to the model participant directly or through the MAC. Denials are decided by licensed clinicians [52].

**How requests are submitted and answered.**

- **Channels.** Providers submit to their MAC by fax, mail, esMD or the MAC's portal [48]. esMD replaces mail and fax for PA documentation in OPD, RSNAT, home health review choice and DMEPOS [56].
- **X12 278 through esMD.** esMD accepts X12 278 requests from health information handlers over CAQH CORE connectivity [57].
- **Decisions.** The decision notice carries a unique tracking number (UTN), which must be on the claim [48]. How long it is valid depends on the program:
  - 120 days for OPD, ASC and WISeR [48][90][93];
  - 60 days for DMEPOS probationary PA [97];
  - one UTN for each 30-day billing period in home health [94].
- **Non-affirmation.** A non-affirmed request is not an initial determination and cannot be appealed. The provider may resubmit an unlimited number of times, as long as the claim has not yet been submitted and denied [48][90][93]. If the service is expected to be denied as not reasonable and necessary, the provider should give the patient an Advance Beneficiary Notice before performing it and bill with the GA modifier [90][93].
- **FHIR for Original Medicare.** CMS is building a prototype Documentation Requirement Lookup Service (DRLS) using CRD and DTR with pilot participants [58]. CMS also invites providers to pilot its PCG-FHIR server for PA requests through esMD [123]. The WISeR guide (July 2026) lists mail, fax, esMD and portal, not FHIR [93]. No production FHIR PA API for Original Medicare was found (not verified).

**Appeals.** Appeal rights start once a claim is denied, not at the PA decision [48]. Original Medicare has five levels [63]:

1. MAC redetermination.
2. Qualified Independent Contractor reconsideration.
3. Office of Medicare Hearings and Appeals.
4. Medicare Appeals Council.
5. Federal district court.

**Medicare Advantage.**

- MA is a private plan and an impacted payer, so it belongs to Route A [2].
- Until its API is live, it uses the Route B channels: portals, X12 278, phone and fax [32].
- CMS-4201-F requires MA plans to [59]:
  - follow NCDs and LCDs;
  - give a 90-day transition for an active course of treatment;
  - keep an approval valid as long as medically necessary;
  - run a utilization management committee.
- Later MA rules:
  - **CY 2026 final rule (CMS-4208-F).** Decisions made while the enrollee is receiving services (concurrent review) are organization determinations, so they can be appealed. Providers must get notice. Plans may not reopen an approved inpatient admission except for obvious error or fraud [73].
  - **CY 2027 final rule (CMS-4208-F3 and CMS-4212-F, effective 1 June 2026).** Rescinds the utilization management committee's health equity analysis [74].
  - **CY 2028 proposed rule (CMS-4214-P2, 20 November 2026).** Would require MA provider contracts to include a term that in-network providers submit PA requests and documentation through the plan's FHIR Prior Authorization API. Plans would test each year that providers can use it [75].
- MA appeals run through:
  1. the plan's reconsideration;
  2. an Independent Review Entity;
  3. an ALJ;
  4. the Appeals Council;
  5. federal court [64].

**Medicaid and CHIP.**

- **Fee-for-service.** Each state agency runs its own PA. Examples:
  - Texas Medicaid FFS takes PA through its portal and on paper [60].
  - California's Medi-Cal uses Treatment Authorization Requests through an electronic TAR system, reviewed by state consultants [61].
- **Managed care.** Each plan runs its own PA under 42 CFR 438.210 [22].
- **What CMS-0057-F changes.** Medicaid and CHIP FFS and managed care are impacted payers. The 7-day and 72-hour clocks apply from 2026, or shorter where state law says so. The API is due in 2027 [3][21][22][23].
- **Outpatient drugs.** Section 1927(d)(5) of the Social Security Act requires a response by telephone or other telecommunication device within 24 hours of a PA request. It also requires at least a 72-hour supply in an emergency [100][62].
- **Clock before 2026.** Before CMS-0057-F, 42 CFR 438.210(d) allowed managed care plans up to 14 calendar days for standard decisions and 72 hours for expedited ones. Each could be extended by up to 14 days [101].
- **Managed care appeals (42 CFR Part 438, Subpart F).**
  - **Internal appeal.** One level of internal plan appeal. The enrollee has 60 calendar days to file. The plan resolves it within 30 calendar days (standard) or 72 hours (expedited), with extensions allowed [102][103].
  - **State fair hearing.** The enrollee has 90 to 120 calendar days after the plan's resolution to request one. If the plan misses its notice or timing rules, the enrollee is deemed to have exhausted the internal appeal [102][103].
  - **External review.** A state may offer an external medical review [102].
  - **Providers.** A provider may appeal for the enrollee only with the enrollee's written consent and where state law permits. A provider cannot request continuation of benefits [102][104].
- **Fair hearings for PA decisions.** CMS-0057-F also amended 42 CFR 431 Subpart E. A state must grant a fair hearing for "a prior authorization decision", and an "action" now includes reducing services for which there is a current approved prior authorization [119][120].

**Where Route C overlaps Route A.**

- Medicaid and CHIP FFS are run by states but are Route A impacted payers.
- MA is Route A.
- Only Original Medicare sits outside CMS-0057-F, with its own programs, MACs and esMD.

**Outside the three routes.** Some payers and arrangements fall outside this model, and a build must either scope them in or exclude them explicitly:

- TRICARE;
- VA community care;
- workers' compensation;
- auto and no-fault insurance;
- delegated medical groups and specialty benefit managers that run their own PA lists.

The prototype's scope findings already note the last one (`docs/SCOPE_FINDINGS.md`, section 3). Sources for the first four were not gathered.

**What is hard today, and what an agent would do.**

- **Hard today.** Program lists change often: DMEPOS added codes in 2026, and IRF and home health reach new states in 2027 [49][53][54]. Each program has its own timeframe and UTN handling.
- **What an agent would do.**
  - Screen every program bound to the state and date. The prototype already does this.
  - Gather against the LCD and the program's documentation checklist.
  - Submit through esMD X12 278 through a health information handler.
  - Store the UTN for the claim, and track its validity by program.
  - On a non-affirmation, prepare a resubmission, and flag where an Advance Beneficiary Notice applies.
- **Where a person stays in the loop.** Every submission, and every response to a non-affirmation.

---

## Part 2: the journey matrix

Legend: **[P]** the prototype covers this today; **[p]** the prototype covers part of it; no mark means not covered.

**Before step 1.** Eligibility and benefits are checked first, usually with an X12 270/271 exchange. The 271 response can also carry the payer's address for discovering its CRD, DTR and PAS endpoints [107]. CMS-0062-P proposes FHIR in place of 270/271 for eligibility checks tied to PA [67]. The same step finds out whether the plan delegates PA to a vendor or a medical group.

| Step | Route A: ePA under CMS-0057-F | Route B: payers without ePA | Route C: Medicare and Medicaid directly |
| :-- | :-- | :-- | :-- |
| **1. Check** (is PA needed, what is required) | **Today:** payer PA lists and portals until the payer's CRD service is live [3]. **Automated:** CRD at order-select and order-sign through CDS Hooks [5]; the payer's CRD answer is the authority, and the client's rule store answers only where CRD is not offered, or warns when the two disagree. A "satisfied" answer with an authorization number ends the journey here [111]. **[P]** The rule store answers for UHC MA (`kanini_context/rules/uhc-ma-pa-list.json`), but a CRD call is not built | **Today:** code lists, medical policies, licensed criteria, portal lookups [32][33][35]. **Automated:** the client's rule store, curated from payer documents and kept current. **[p]** The method is proven (`rules_evaluate`); no commercial payer is loaded | **Today:** program code lists, LCDs and billing articles, MAC sites [46]. **Automated:** screen every program bound to the state and date, plus LCD criteria. **[P]** TN and OH LCDs, every Original Medicare program screened (`kanini_context/rules/cms-pa-programs.json`, `mcd-lcd-*.json`) |
| **2. Gather** (documents and answers) | **Today:** staff collect notes and labs; the payer's form. **Automated:** DTR questionnaire prefilled by CQL from structured FHIR data [112]; adaptive forms through `$next-question` [112]; facts that sit only in free-text notes need extraction and a person's review; the clinician completes and signs, and the completed QuestionnaireResponse is saved to the EHR [112]. **[p]** `get_documentation_form` lists what to send from the rules; no DTR | **Today:** staff read policy, collect notes and attachments [26]. **Automated:** extract evidence from the chart against the rule store's documentation lists; show gaps. **[p]** `get_documentation_form`, `not_checked` items, and the agent reading the raw chart (README, E2 tests) | **Today:** LCD documentation, program checklists [48]. **Automated:** same as B, against the LCD and the program checklist. **[p]** LCD criteria tested; `missing_facts` asks for labs |
| **3. Submit** | **Today:** portal, X12 278, fax. **Automated:** PAS `Claim/$submit` [7]; X12 278 only where the payer keeps it [3]. Not covered (the prototype records the decision with `journey_record` but does not submit) | **Today:** portal (most common), X12 278 by clearinghouse, phone, fax [26]. **Automated:** X12 278 by clearinghouse or payer API; a portal or fax package prepared for staff. **[p]** `route` gives the payer's live channels (`kanini_context/db/api.sql`, step 5) | **Today:** MAC portal, esMD, fax, mail [48]; WISeR participant portals [93]; state Medicaid FFS portals and TAR systems [60][61]. **Automated:** esMD X12 278 through a health information handler [57]; participant and state portals by staff. Not covered |
| **4. Response** (approved, denied, pended, more information, partly approved) | **Today:** portal or letter; specific denial reason required from 2026 [3]. **Automated:** PAS ClaimResponse with X12 review decision reason codes [7][25]; subscriptions for pended requests [7]; requests for more information answered through CDex `$submit-attachment` [106]. Not covered (`map_reason_code` exists for CARC and RARC claim codes, not X12 278 review codes) | **Today:** portal message, X12 278 response, fax letter, call. **Automated:** parse X12 278 responses and portal status; route a pend or request for information to gather. Not covered | **Today:** decision letter with UTN [48]. **Automated:** parse the esMD response; store the UTN for the claim. Not covered |
| **5. Follow-up** (deadlines, status, peer-to-peer, appeals) | **Today:** staff watch clocks; peer-to-peer by phone; appeal levels by program [63][64]. **Automated:** clock tracker (72 hours and 7 days [3]; MA Part B drugs 72 and 24 hours [18][19]; 14-day extensions [18][19]); status from subscription notifications, with `$inquire` only for manual checks [7]; peer-to-peer brief and appeal drafts for a person to edit. **[p]** `decision_clock` gives the deadline; the decision log records the outcome; no tracker, no appeal support | **Today:** calls and portal checks. **Automated:** tracker under state law (for example Washington's 3 and 1 calendar days [37]) or ERISA [45]; appeal and external review drafts [76]. **[p]** `get_obligations` can return appeal windows when loaded; none loaded | **Today:** non-affirmations are resubmitted, not appealed; appeals start after a claim denial [48][63]; Medicaid managed care has one internal appeal, then a state fair hearing [102][103]. **Automated:** UTN validity by program (120 days, 60 days or per billing period [48][94][97]); resubmission packages; Advance Beneficiary Notice flags [90]; appeal drafts with enrollee consent where required [102]. Not covered |

Not shown in the matrix but needed in a build: concurrent (continued-stay) review, now appealable in MA [73]; retrospective requests; and changes or cancellations of an existing request, which PAS handles as a Claim update [7].

---

## Part 3: system diagrams

### Diagram 1: build time and run time

KANINI Context guides the team that builds the PA agent. At run time, the agent uses only the client's own data and does not call KANINI Context.

```mermaid
flowchart LR
  subgraph BT["Build time: KANINI Context"]
    direction TB
    REG["Regulations<br/>CMS-0057-F, HIPAA X12 278,<br/>state PA laws"]
    STD["Standards<br/>FHIR R4, CRD, DTR, PAS,<br/>X12 278, NCPDP SCRIPT"]
    PAT["Patterns<br/>PAT-PA-API (payer side)<br/>provider-side PA agent (proposed)"]
    GR["Guardrails and gates<br/>GR-AI-02 a person decides,<br/>PHI and audit guardrails"]
    MCPK["KANINI Context MCP server<br/>resolve_project, get_stage_context,<br/>get_gate_card"]
    REG --> MCPK
    STD --> MCPK
    PAT --> MCPK
    GR --> MCPK
  end
  subgraph BUILD["Delivery team"]
    direction TB
    TEAM["Engineers with Propel<br/>or an AI coding assistant"]
    ART["Design, code, tests,<br/>gate evidence"]
    TEAM --> ART
  end
  MCPK -- "what must be built:<br/>CRD, DTR, PAS, audit, human review" --> TEAM
  ART -- "signals: gate results, lessons" --> MCPK
  subgraph RT["Run time (client)"]
    direction TB
    AGENT["PA agent (deployed)"]
    STORE[("Client payer-rule store<br/>reviewed rules, sources,<br/>documentation lists, clocks")]
    EHR["EHR<br/>orders, chart, CDS Hooks,<br/>SMART launch"]
    PAYER["Payer systems<br/>FHIR PA API, X12 278 via<br/>clearinghouse, portal, fax"]
    STAFF["Provider staff<br/>approve and sign"]
    AGENT <--> STORE
    AGENT <--> EHR
    AGENT <--> PAYER
    AGENT <--> STAFF
  end
  ART -- "release" --> AGENT
  RCUR["Rule curation for the store<br/>(sources, checks, approval)"] --> STORE
  AGENT -. "de-identified signals: CRD and store disagree,<br/>source aging, channel changes" .-> RCUR
```

KANINI Context has no line into the run-time box. The client's rule store is the agent's ground truth at run time; it could also be held as a retrieval (RAG) index, but either way it sits with the client, not in KANINI Context. It is curated in its own pipeline (in the prototype: `curation/checks.py`, `curation/approve.py`, `release/build.py`). The dotted line is how the store stays current without sending patient data anywhere. The agent reports de-identified signals back to curation: counts of agreement and disagreement per rule (the prototype's `kc_client.feedback_count` table), aging sources, and payer channel changes. Whether KANINI supplies that curation as a service is an open question (Part 4).

### Diagram 2: the PA journey as swimlanes

```mermaid
sequenceDiagram
  autonumber
  participant S as Provider staff and clinician
  participant A as PA agent
  participant R as Client rule store
  participant P as Payer
  S->>A: Order signed or scheduled
  A->>R: Check: PA needed? criteria met?
  opt Payer offers CRD
    A->>P: CRD (CDS Hooks order-select or order-sign, with EHR FHIR access or prefetch)
    P-->>A: Coverage information: no PA, PA needed with documentation, or already satisfied
  end
  A->>A: CRD answer decides when offered, rule store is backup and early warning
  alt No PA, or criteria not met, or unknown
    A-->>S: Decision card with source and reason
    Note over S: HUMAN: accept, or route to review
  else PA required
    A->>A: Gather: DTR prefill or chart extraction against the documentation list
    A-->>S: Draft request, gaps flagged
    Note over S: HUMAN: clinician completes answers and signs
    S->>A: Approve submission
    A->>P: Submit (PAS, X12 278, portal or fax package)
    A->>A: Start the decision clock (72 h or 7 days, or state or program clock)
    P-->>A: Response
    alt Approved or partly approved
      A-->>S: Authorization number, units, dates
      Note over S: HUMAN: accept the partial approval or challenge it
    else Pended or more information
      A->>A: Gather the requested items
      A-->>S: Items to supply
      Note over S: HUMAN: approve what is sent
      S->>A: Approve
      A->>P: Send the items against the same request (CDex in ePA)
    else Denied
      A-->>S: Specific reason, options, peer-to-peer brief, appeal draft
      Note over S: HUMAN: choose resubmit, peer-to-peer or appeal
    end
  end
  A->>A: Audit log entry for every step
```

### Diagram 3: the PA agent's components

```mermaid
flowchart TB
  subgraph IN["Inputs"]
    ORD["Order from the EHR"]
    CHART["Chart: notes, labs,<br/>imaging, history"]
  end
  subgraph AGENT["Provider-side PA agent"]
    direction TB
    CHK["Requirement check<br/>payer CRD decides when offered;<br/>rule store as backup and early warning"]
    GATH["Documentation gathering<br/>DTR where available;<br/>otherwise chart extraction against<br/>the rule store's documentation lists"]
    APPR{{"Human approval<br/>clinician signs, staff approve"}}
    ROUT["Submission router"]
    TRK["Status and deadline tracker<br/>clocks by payer type, state, program"]
    FUP["Follow-up support<br/>peer-to-peer briefs, appeal drafts,<br/>resubmission packages"]
    AUD[("Audit log<br/>rule refs, sources, who approved,<br/>what was sent, when")]
  end
  subgraph CH["Channels"]
    PAS["ePA: PAS (FHIR)"]
    X12["X12 278 via clearinghouse<br/>or esMD (Original Medicare)"]
    PORT["Portal package<br/>(staff submit)"]
    FAX["Fax package"]
  end
  STORE[("Client payer-rule store")]
  ORD --> CHK
  STORE --> CHK
  CHK --> GATH
  CHART --> GATH
  STORE --> GATH
  GATH --> APPR
  APPR --> ROUT
  ROUT --> PAS
  ROUT --> X12
  ROUT --> PORT
  ROUT --> FAX
  PAS --> TRK
  X12 --> TRK
  PORT --> TRK
  FAX --> TRK
  TRK --> FUP
  FUP --> APPR
  CHK --> AUD
  GATH --> AUD
  APPR --> AUD
  ROUT --> AUD
  TRK --> AUD
  FUP --> AUD
```

---

## Part 4: where the existing work fits

### What the prototype covers, and what is missing for each step

The prototype repository also uses the name "KANINI Context" for its rule store. In this document, that store is the client's payer-rule store: the PA agent's own run-time ground truth. It is not the build-time KANINI Context.

| Step | What exists (files) | What is missing |
| :-- | :-- | :-- |
| 1. Check | `rules_evaluate` and `context_applicable_rules` (`kanini_context/server/mcp_server.py`, `kanini_context/db/api.sql`) answer deterministically from 19 reviewed rules: TN and OH LCDs and billing articles, UHC MA PA list and step therapy, 42 CFR 422.568 and 422.572, every Original Medicare PA program screened (`kanini_context/rules/*.json`). Silence is never "no PA" (`docs/PROTOTYPE_NOTES.md` section 5). Results: README "Results" | Other services and payers; commercial plans; Medicaid; a CRD client and the comparison of CRD answers with the store; automated source watching (`docs/PROTOTYPE_NOTES.md` section 6) |
| 2. Gather | `get_documentation_form` (spec 7.4), `evidence`, `missing_facts` and `coverage_criteria.not_checked` in the `rules_evaluate` packet (`docs/PROTOTYPE_NOTES.md` section 4); the agent builds facts from the raw chart (`propel/journey/charts.json`, README E2 tests) | DTR client (questionnaire, CQL, SMART launch); attachment assembly; payer-specific forms |
| 3. Submit | `route` lists the payer's live channels and the rule's "submit via" (`kanini_context/db/api.sql`, step 5; endpoints in `kanini_context/rules/uhc-ma-pa-list.json`); `get_payer_capabilities` | Submission itself: PAS client, X12 278 builder, clearinghouse and esMD connections, portal and fax packages |
| 4. Response | `kc_core.reason_code` table and `map_reason_code` for CARC and RARC claim codes (`kanini_context/db/schema.sql`, section 8) | Parsing PAS ClaimResponse and X12 278 responses; X12 278 review decision reason codes (licence needed [25]); handling partial approvals |
| 5. Follow-up | `decision_clock` (72 h and 24 h for MA Part B drugs from 42 CFR 422.568 and 422.572); `get_obligations` for decision timeframes and appeal windows; decision log with staff approval (`propel/journey/server.py` `journey_record`, `require_confirmation` in `propel/agent/authorization_agent/agent.py`) | Status tracker and subscriptions; appeal windows loaded; peer-to-peer briefs; appeal drafts |
| Across steps | Client overlay tables for a client's own policies and gold-card status (`kanini_context/db/schema.sql`, section 9); audit rows with no patient data (`docs/PROTOTYPE_NOTES.md` section 3, 7.5) | Payer contracts and gold-card data loaded; a full PHI-bearing audit trail on the provider side |

### What could be added to KANINI Context from this research

Observed in the KANINI Context repository (read only):

- `CMS-0057-F` in `packs/healthcare/regulations.yaml` applies only when `project.client_type` is `payer`. A provider-side PA agent project would not receive it.
- The Da Vinci standards in `packs/healthcare/standards.yaml` have `last_verified: null` and no pinned versions.
- `PAT-PA-API` (`packs/healthcare/patterns/pat-payer-prior-auth-api.yaml`) is the payer-side FHIR facade.
- `CA-SB1120` cites a law firm article, not the state source.

Proposed additions, each for council review through the normal pull request path:

| Kind | Proposed unit | Content and source |
| :-- | :-- | :-- |
| Regulation (change) | `CMS-0057-F` applicability | Also apply when `client_type: provider` and the project submits PA; add the provider-facing facts: decision clocks, specific denial reason, API date, drugs excluded [3] |
| Regulation (new) | `CMS-0062-P` (proposed) | Drugs in the PA APIs, NCPDP for pharmacy benefit, FHIR in place of X12 278 and 270/271 for HIPAA PA transactions, CDex attachments, CRD/DTR/PAS required, FF-SHOP issuers, endpoint reporting; proposed 1 October 2027; status proposed [11][12][67] |
| Regulation (new) | `CMS-MA-CY2026-2028` | Concurrent review appealable; approved admissions not reopened; proposed contract term requiring providers to use the plan's FHIR PA API [73][74][75] |
| Regulation (new) | `HIPAA-X12-278-ENF-DISCRETION` | Enforcement discretion for all-FHIR PA, 28 February 2024, no end date [9] |
| Regulation (new) | `ONC-HTI-4` and `CMS-PI-MIPS-EPA` | Certification criteria (g)(31) to (g)(33), (j)(20), (j)(21), (b)(4); ePA measure optional in 2027 and mandatory in 2028; drug ePA MIPS measure from 2028 [13][15][70] |
| Regulation (new) | `MEDICAID-MC-APPEALS` | One internal appeal, state fair hearing, provider appeals only with enrollee consent [102][103][104] |
| Regulation (new) | `HIPAA-DOC-RETENTION` link | Six-year retention of required documentation applies to PA audit records [117] |
| Regulation (new) | `CMS-MEDICARE-FFS-PA-PROGRAMS` | OPD, DMEPOS, RSNAT, ASC, WISeR, review choice demonstrations, with dates [46] to [54] |
| Regulation (new, state) | `WA-RCW-48.43.830`, `TX-GOLD-CARD`, state gold-card units | Washington API and response times [37][77]; Texas gold carding [38][39]; Arkansas, West Virginia, Wyoming, Louisiana, Michigan, Vermont [80] to [85] |
| Regulation (fix) | `CA-SB1120` | Replace the secondary source with the CDI guidance [40] |
| Regulation (fix) | `CMS-MA-AI-COVERAGE` | Add the CMS FAQ as primary source [17] and 42 CFR 422.566(d) [20] |
| Standard (update) | `DAVINCI-CRD`, `-DTR`, `-PAS` | Pin versions: CRD 2.2.1, DTR 2.2.0, PAS 2.2.1 current [5][6][7] and in 45 CFR 170.215 [69]; HTI-4 baseline 2.0.1 [68]; CMS-0057-F baseline [3] |
| Standard (new) | `CDS-HOOKS`, `DAVINCI-CDEX`, `DAVINCI-HREX` | CDS Hooks 2.0 [116]; CDex 2.1.0 for requested information [105]; HRex 1.2.0 endpoint discovery and security options [107][108] |
| Standard (new) | `NCPDP-SCRIPT-EPA` | ePA transactions; SCRIPT 2023011 required for Part D from 1 January 2028 [41][42] |
| Standard (new) | `X12-278-REVIEW-CODES` | Licence note: X12 copyright [25] |
| Pattern (new) | `PAT-PA-PROVIDER-AGENT` next to `PAT-PA-API` | Provider-side PA agent: CRD/DTR/PAS client (CRD is the authority), rule store as backup and early warning, channel router with fallbacks, clock tracker, human approval, audit (Parts 3 and 6) |
| Guardrail (new) | `GR-PA-01` | Never automate payer portals against their terms of use [30] |
| Guardrail (new) | `GR-PA-02` | No PA submission or appeal leaves without a named human approval; silence in the rules is never "no PA" |
| Guardrail (new) | `GR-PA-03` | Before any chart data goes to a payer, apply the client's sharing rules: patient restrictions, self-pay orders, and Part 2 substance use disorder records (existing `GR-P2-01`). CRD makes the client the final arbiter of what is shared [115] |

### Open questions for the Friday meeting

1. **Build time and run time.** Is it confirmed that the deployed PA agent never calls KANINI Context, and that the payer-rule store ships as the client's own run-time data?
2. **Naming.** The prototype repository also uses the name "KANINI Context" for its run-time rule store. Should it be renamed, for example to "payer-rule store", so the two are not confused?
3. **Who curates the rule store.** Does KANINI curate payer rules as a service (shared release plus client overlay, as the prototype's schema allows), or does each client curate its own? This decides licensing, freshness and liability.
4. **Is KANINI Context only for building?** Can KANINI Context hold run-time-grade rules at all, or only build-time guidance? The `PAT-PA-API` example (ingest the ePA rules so the team knows to implement CRD, DTR and PAS) suggests guidance only.
5. **Who the client is.** Is the target client a provider, an EHR or health IT vendor, or a payer? `PAT-PA-API` serves payers; this document assumes a provider-side agent.
6. **Service for the pilot.** Which service should the pilot cover? The prototype's drug example was demo scope only. Factors: volume, payer readiness, the client's needs, and coverage by the regulated channel (CMS-0057-F excludes drugs until CMS-0062-P is final).
7. **Licensed content.** Do clients hold licences for X12 code lists, InterQual or MCG criteria, and CPT descriptors (KANINI Context guardrail `GR-TRM-01`)?
8. **Delivery form.** Which form comes first: CDS Hooks service, SMART app, MCP server, or REST API (Part 6)?
9. **EHR-native ePA.** Some EHR vendors build CRD, DTR and PAS into the EHR and connect payers through their own networks [65]. For a client on such an EHR, should the agent focus on what the EHR does not do: the rule store as backup and early warning, fallback channels for payers without APIs, clock tracking, and follow-up and appeals?
10. **Payer connections at scale.** Does the agent register with each payer's authorization server, or connect through a clearinghouse or network hub? Who runs endpoint discovery (HRex [107]) and keeps credentials?
11. **New rules.** If CMS-0062-P and the CY 2028 MA proposal are finalized [67][75], FHIR becomes the HIPAA standard for PA and MA providers must use the plan's API. Does that change build or buy, and when?
12. **Sensitive data.** How will the agent hold back Part 2 records, self-pay orders and patient restrictions during CRD and DTR data exchange [115]?
13. **Delegated PA.** How will the rule store know when a plan delegates PA to a medical group or a specialty benefit manager?
14. **Liability and provenance.** Who signs off when the agent drafts clinical answers? Which records are kept, and for how long (six years for HIPAA documentation [117])?

---

## Part 5: options and recommendation

### First choice: provider side or payer side

The routes below assume a provider-side agent. KANINI could also play on the payer side. This is the first decision for Friday.

| | Provider side: a PA agent for clinics | Payer side: helping payers build the PA API |
| :-- | :-- | :-- |
| **What it is** | An agent that runs the five steps for a provider organisation | Helping impacted payers build the CMS-0057-F Prior Authorization API (CRD, DTR, PAS), with a payer-rule store as the source of their coverage and documentation requirements [3][66] |
| **Value** | Where EHR-native ePA stops: payers without ePA, deadline tracking, requests for more information, appeals, and evidence from free-text notes [65]. Demand from HTI-4 certification and the ePA measure (optional 2027, mandatory 2028) [13][15] | A fixed date, 1 January 2027 (managed care by rating period, exchange plans by plan year) [66]. A WEDI survey fielded in February 2026 found 10 percent of payers had not started, down from 33 percent in October 2025 [72]; the CAQH 2025 Index found 63 percent of medical plans still developing their FHIR APIs [27][86]. KANINI Context's PA pattern, `PAT-PA-API`, is already payer-side (Part 4). If CMS-0062-P is finalized, the guides become required and FHIR replaces X12 278 [67] |
| **Effort** | High: CRD, DTR and PAS clients, EHR integration, a channel per payer | Medium to high: FHIR services over the payer's own utilization management systems, conformance testing with Inferno [1] |
| **Who the client is** | Provider organisations, or EHR and health IT vendors | Medicare Advantage organizations, Medicaid and CHIP managed care plans, state Medicaid and CHIP agencies, QHP issuers on the FFEs [2][3] |
| **Main risk** | EHR vendors offering native ePA through their own payer networks [65] | The first deadline is one month away; later work depends on version updates and on CMS-0062-P [67] |

The rest of this part is the provider-side recommendation.

### Provider side: options by route

| | Option 1: Route A, ePA under CMS-0057-F | Option 2: Route B, payers without ePA | Option 3: Route C, Original Medicare and Medicaid FFS |
| :-- | :-- | :-- | :-- |
| **Value** | Regulated channel from 1 January 2027 [3]. Provider demand from HTI-4 certification and the ePA measure (optional 2027, mandatory 2028) [13][15]. Standard interfaces reused across payers. Proposals would make FHIR the HIPAA standard for all payers and require MA providers to use plan APIs [67][75] | Largest share of commercial volume and the most manual work (portals and fax [26]). Clear pain in the subject-matter expert notes | Closed program lists and clear rules. The prototype already screens every program. esMD X12 278 is one national channel [57] |
| **Effort** | High: CRD, DTR and PAS clients, EHR integration, payer onboarding, Inferno testing [1] | High and per payer: rule curation for each payer, clearinghouse integration, state law tracking | Medium: esMD through a health information handler, LCD curation per MAC |
| **Dependencies** | Payer APIs live; EHR support for CDS Hooks and SMART; drugs excluded until CMS-0062-P is final [11] | Clearinghouse contracts; payer documents; licensed criteria | Health information handler onboarding for esMD; MAC jurisdictions |
| **Timing** | Payer APIs due 1 January 2027; real-time approvals pledged for 2027 [16][44] | No federal date; state dates (for example Washington 1 January 2027 [37]) | Programs keep changing (DMEPOS and IRF updates through 2027 [49][54]) |
| **Risks** | Uneven payer readiness [72]; version drift (2.0.1 in HTI-4, 2.2 in 45 CFR 170.215 and CMS-0062-P) [68][69][67]; X12 licence for reason codes [25]; EHR vendors offering native ePA through their own payer networks [65], which narrows the room for a separate agent to the steps the EHR does not cover | Portal automation breaches terms [30]; fragmented, fast-changing requirements | Narrow scope of services; volume small next to MA and commercial |

**Provider-side recommendation: Option 1, Route A.** Build a provider-side ePA agent on CRD, DTR and PAS. When the payer offers CRD, its answer is the authority. The client's rule store is the backup when a payer has no CRD, and an early warning when the two disagree (for example, after a payer's policy changed). A disagreement goes to a person and to rule curation; the agent never overrides the payer's CRD answer. Keep the rule store as the fallback when a payer has no API. Route other payers to X12 278 through a clearinghouse or esMD, with a human approval before every submission.

Reasons:

- The date and the standards are fixed.
- Certification and incentive measures pull providers in from 2027 and 2028.
- The prototype's deterministic check carries over as the backup and the early warning.
- The router makes Routes B and C additions of channels, not new products.
- The agent keeps its value on EHRs that already offer native ePA [65]. There it brings the rule store as backup and early warning, payers without APIs, deadlines and follow-up, rather than repeating CRD, DTR and PAS.

**Positioning.** A plain CRD, DTR and PAS client would compete with EHRs that already offer native ePA. The agent's lasting value is where EHR-native ePA stops:

- evidence from free-text notes turned into DTR answers, for a person to review;
- the rule store as backup for payers without CRD, and as an early warning when it disagrees with CRD;
- payers without APIs;
- deadlines, requests for more information, and appeals.

**Pilot.** Pick one high-volume service line, for example advanced imaging. Choose it on volume, payer readiness and the client's needs. Whether it is a drug is one factor: CMS-0057-F does not cover drug PA until CMS-0062-P is final, so a drug service would reach Route A payers only through fallback channels for now. Run the pilot across two or three payers:

- at least one MA plan with a live FHIR API (MA's API date is fixed at 1 January 2027, while Medicaid managed care follows its rating period [66]);
- one payer reached through X12 278 or a portal package.

This tests routing and fallback, not only the happy path. The ESA and IV iron rules stay in the rule store as tested content, whichever service is chosen.

**What would change this view.** Option 2 would come first if the target client is mostly commercial and its EHR already runs native ePA for its main MA plans. Then evidence gathering and appeal support for commercial payers would pay back sooner.

---

## Part 6: a pluggable ePA agent (design only)

**Goal.** A provider-side agent that plugs into any EHR or application and runs the five steps. It uses ePA where the payer offers it, and other channels where it does not.

### Integration options

| Option | What it exposes | Best for | Notes |
| :-- | :-- | :-- | :-- |
| CDS Hooks service | `order-select`, `order-sign`, `appointment-book` responses as cards and Coverage Information system actions [5] | Check at the point of ordering in any EHR that supports CDS Hooks | The agent acts as a CRD intermediary: it calls the payer's CRD where live, and answers from the rule store otherwise. CRD allows an intermediary if calls start in the system the user works in, cards reach the user, and the token and FHIR endpoint passed on reach all relevant data [114]. CRD servers must answer within 5 seconds for most hooks, 90 percent of the time [113]; the agent needs its own time budget and a fallback card when the payer is slow |
| SMART on FHIR app | DTR questionnaire rendering, review screen, submission approval, status view [6] | Gather and approve inside the EHR | Launch with EHR context; reads the chart through the EHR's FHIR API. DTR names a "Full DTR EHR" (form filling built in) and a "Light DTR EHR" (a SMART-enabled EHR that relies on a SMART DTR client app) [6]; the agent's app serves the second |
| Batch work queue | Nightly screening of next days' appointments and orders | Revenue cycle teams working ahead of visits | Uses the same check as the hooks; results land in a staff work queue |
| FHIR API backend | PAS-shaped `Claim/$submit` and `$inquire` passthrough; subscriptions [7]; CDex `$submit-attachment` [105] | EHRs that already have certified CRD, DTR and PAS clients | The agent adds routing, fallbacks, clocks and audit behind a PAS interface |
| MCP server | Tools: `pa_check`, `pa_documentation`, `pa_prepare_submission`, `pa_submit` (approval-gated), `pa_status`, `pa_followup_draft` | AI applications and assistants | Same contract as the REST API; submission tools need an approval token |
| Plain REST API | The same operations as JSON | Practice management, RCM and scheduling systems | OpenAPI contract; idempotency keys on submission |

**Connection checks (from the separate connectors research, `docs/pa-integration/CONNECTORS_RESEARCH.md`).** All seven major EHRs checked offer FHIR R4 and a SMART app launch, but order-time CDS Hooks was confirmed only for Epic. Each EHR vendor registers an app, and then each hospital or practice must switch it on; some charge fees or need a contract for write access. Writing the decision back into the EHR is possible through FHIR on some EHRs and not on others, so the agent also keeps its own work list. For Original Medicare, esMD is reached through a CMS-listed Health Information Handler.

**Recommended starting point.** For a provider organisation, start inside the EHR: a CDS Hooks service at order time with a SMART app for the form, approval and status, because clinicians and staff then never leave the EHR. For a client that is another application (billing, scheduling, an EHR that already has its own ePA, or an AI assistant), start with the FHIR or REST API or the MCP server, because that application already has its own screens and needs only the operations. The agent core, the rules and the approvals are the same behind every plug-in point.

### Authentication and authorization

- **EHR launch.** SMART App Launch with OAuth 2.0 and least-privilege user-level scopes (never broad wildcard scopes), so actions are taken as the signed-in user [4].
- **System to system.** SMART Backend Services (client credentials with signed JWT) for system-to-system calls.
- **Payers.** The agent holds two sets of authorization at once: the EHR's, and one per payer. Payer connections follow each payer's registration. HRex lists SMART App Launch, mutual TLS, the HL7 UDAP security guide, and SMART Backend Services as options [108]. PAS servers should support server-to-server OAuth [118]. Tokens for long-running subscriptions need refresh. Clearinghouse and esMD connections use their own credentials, held in the client's secret store.
- **CRD data access.** The CDS Hooks request passes `fhirServer` and `fhirAuthorization`, or prefetched data, so the payer's CRD service can read what it needs from the EHR [116][113]. The client decides what may be shared, including patient restrictions [115]. The agent also applies the client's own rules for self-pay orders and Part 2 records (KANINI Context guardrail `GR-P2-01`).
- **Approval tokens.** Each approval is bound to a user, an order and a content hash. A submission without a valid token is refused.

### Where the rule store and human approval sit

- **Rule store.** It runs inside the client's environment, next to the agent. It is read-only to the agent and updated only by the curation release. Every answer carries the rule reference, edition and source.
- **Rule store and CRD.** When the payer offers CRD, its answer is the authority. The client's rule store is the backup when a payer has no CRD, and an early warning when the two disagree (for example, after a payer's policy changed). A disagreement goes to a person and to rule curation; the agent never overrides the payer's CRD answer.
- **Human approval.** It sits between gather and submit, and again on every response that needs a choice: partial approval, denial or request for more information. A clinician signs clinical content. Staff approve submission.

### Fallback when a payer has no ePA

Before routing, the agent:

- checks eligibility (X12 270/271);
- reads the payer's endpoints through HRex discovery where offered [107];
- detects delegation to a utilization management vendor or medical group.

The router reads the payer's channels from the rule store's endpoint data. It tries them in order:

1. PAS.
2. X12 278 through a clearinghouse.
3. esMD for Original Medicare.
4. A portal package for staff to submit by hand. The agent never automates the portal against its terms [30].
5. A fax package.

Each channel returns into the same status tracker.

**Resilience.**

- A circuit breaker on each payer endpoint.
- A second clearinghouse as failover, so one outage does not stop all submissions.
- When a channel fails, the request moves to the next channel with a person's approval.

### Audit

The audit record stores, for every step:

- the order reference;
- the rule references and editions;
- what was sent and to whom;
- who approved;
- the clock;
- the response and reason codes.

Where a model drafted content, the record also stores the model version, a hash of its input, the chart excerpts it cited, and the clinician's edits or overrides. This supports GR-AI-02 and a review for bias under ACA Section 1557.

How the record is kept:

- in the client's environment, under the KANINI Context guardrails GR-AUD-01 and GR-PHI-02;
- tamper-evident (append-only, hash-chained);
- for at least six years, the HIPAA documentation retention period [117];
- with no PHI going to KANINI.

### Testing

- **Standards conformance.** Inferno test kits for CRD, DTR and PAS [1].
- **Answer key.** The prototype's 23 scope tests and its A/B/C comparison, extended to new payers.
- **Version matrix.** Da Vinci 2.0.1 (HTI-4 baseline) and 2.2.x (current) side by side [68][69]; CQL execution tests for DTR prefill.
- **Round trips.** CDex attachment tests; X12 278 request and response tests.
- **Load.** CDS Hooks latency tests against the 5-second target [113].
- **Adversarial cases.** Contract tests per channel, with synthetic X12 278 and PAS bundles. Failure tests: payer down, clock breached, prompt injection in a note (as in the prototype's E2 tests). Leakage tests: no other patient's data and no Part 2 data in what is sent.
- **Data.** Every test uses synthetic data only.

### Component diagram

```mermaid
flowchart LR
  subgraph EHRZ["EHR or host application"]
    UI["Clinician and staff UI"]
    HOOK["CDS Hooks client"]
    FHIRS["EHR FHIR API"]
  end
  subgraph AG["Pluggable ePA agent (client environment)"]
    direction TB
    GW["Interfaces: CDS Hooks service,<br/>SMART app, FHIR backend,<br/>MCP server, REST API"]
    AUTH["Auth: SMART, OAuth,<br/>approval tokens"]
    CORE["Orchestrator: check, gather,<br/>approve, submit, track, follow up"]
    STORE[("Client rule store<br/>(read only)")]
    ROUTER["Channel router"]
    TRK["Clock and status tracker"]
    AUD[("Audit log")]
    GW --> AUTH --> CORE
    CORE --> STORE
    CORE --> ROUTER
    CORE --> TRK
    CORE --> AUD
  end
  subgraph PY["Payers and networks"]
    CRD["Payer CRD and DTR"]
    PAS["Payer PAS API"]
    CH["Clearinghouse X12 278"]
    ES["esMD (Original Medicare)"]
    PF["Portal or fax package<br/>(staff send)"]
  end
  UI --> GW
  HOOK --> GW
  CORE --> FHIRS
  CORE --> CRD
  ROUTER --> PAS
  ROUTER --> CH
  ROUTER --> ES
  ROUTER --> PF
```

### Sequence diagram for one order (synthetic example: an MA member, a non-drug service on the payer's PA list)

```mermaid
sequenceDiagram
  autonumber
  participant C as Clinician
  participant E as EHR
  participant G as ePA agent
  participant R as Rule store
  participant P as Payer (CRD, DTR, PAS)
  participant S as Staff
  C->>E: Sign order
  E->>G: CDS Hooks order-sign (fhirServer, fhirAuthorization)
  G->>R: rules check (plan, state, code, date)
  G->>P: CRD order-sign (passes EHR FHIR access or prefetch)
  P->>E: Reads more chart data if needed (FHIR)
  P-->>G: PA required, questionnaire available
  G-->>E: Card: PA required (payer and rule store agree), launch DTR
  C->>E: Launch DTR app
  E->>G: SMART launch with context
  G->>P: Fetch questionnaire package
  G->>E: Read chart (FHIR), run CQL prefill
  G-->>C: Prefilled answers, two gaps
  C->>G: Complete and sign answers
  G->>E: Save completed QuestionnaireResponse
  G-->>S: Draft PAS request for approval
  S->>G: Approve (approval token)
  G->>P: Claim/$submit
  P-->>G: Pended
  G->>P: Subscribe to updates
  G->>G: Start clock (7 calendar days standard)
  P-->>G: Notification: request for more information
  G->>G: Create PAS Task for the request
  G-->>C: Items requested, drafted from chart
  C->>G: Confirm items
  S->>G: Approve what is sent
  G->>P: CDex $submit-attachment
  P-->>G: Notification: approved, authorization number, dates
  G-->>E: Write authorization to the order
  G->>G: Audit entries for every step
```

---

## Part 7: multi-agent design

This part records a design review suggestion: split the PA work into a set of agents on one shared platform, instead of one agent. It is presented as a design option for discussion; the single-agent design in Part 6 meets the same brief. Facts here come from official sources, checked on 1 December 2026. Market categories (section 7.6) are KANINI analysis.

### 7.1 How the work splits across agents

| Agent | Persona | Job | Takes in | Hands on |
| :-- | :-- | :-- | :-- | :-- |
| Check and Gather | Provider (payer: answers CRD and DTR) | Is PA needed; build this payer's evidence | Order, chart through FHIR, payer configuration | CRD coverage information [5][111]; the completed DTR QuestionnaireResponse, which the DTR client must save to the EHR [112] |
| Submit | Provider (payer: receives) | Send by the payer's channel | Approved request | PAS request: a Bundle containing a FHIR Claim [7]; or X12 278, esMD, or a package that staff send |
| Response and Follow-up | Both | Track the request to the end | PAS response: a Bundle containing a ClaimResponse [7]; X12 278 reply; letters | Status, answers to requests for more information, appeal drafts |
| Review | Payer only | Triage incoming requests | Claim bundle and attachments | Approval, or a case for a clinician (7.3) |

**Routing rule in the Submit agent.** ePA (PAS) when the payer offers it; otherwise X12 278 through a clearinghouse, a portal package or fax that staff send, or esMD for Original Medicare (Part 6 fallback order). The three routes become payer configuration of one agent. The PAS adapter is built first, in line with the recommendation to start with Route A.

**Hand-offs use standard data.**

- A pended PAS response must be followed through a subscription [7].
- When a payer needs more information, PAS uses a Task with the code `attachment-request-code` (return the documents named by LOINC or PWK01 codes) or `attachment-request-questionnaire` (complete a questionnaire through DTR). In both cases the provider system returns the material with the `$submit-attachment` operation [106].
- A DTR QuestionnaireResponse can also travel as a PA attachment, through PAS, CDex or traditional attachment channels [112].

**Shared and per-agent context.**

- Shared, in the client's environment: the case record (order, payer, clocks, status), the payer configuration (routes, rule store, endpoints), and the audit log (Part 6).
- Per agent: only the data its step needs. For example, Submit sees the approved request, not the full chart.
- KANINI Context stays build-time only (Part 3).

**Orchestration.** An orchestrator runs the agents in order on one case record. It stops for a person:

- before any submission;
- on every request for more information;
- on every denial or partial approval.

This follows GR-AI-02 and GR-PA-02 (Part 4).

### 7.2 How payers ask for more documents

- **HL7 Da Vinci CDex 2.1.0** (STU2, 11 February 2025) supports requesting and sending attachments for claims and prior authorization [127][128].
  - A payer uses a Task-based attachment request, and the provider answers with `$submit-attachment` [127].
  - The guide states it is compatible with the X12 277 request for additional information and the X12 278 response [127].
- **X12 275** carries patient information, solicited or unsolicited, between health care entities. **X12 277** lets a payer request additional information about a claim or a health care services review [126].
- **HIPAA attachments standard.**
  - CMS proposed attachments standards for both claims and prior authorization in December 2022 (CMS-0053-P) [124]. For prior authorization this was X12 275 06020X316, with X12 278 6020 for the payer's request.
  - The final rule (CMS-0053-F, 24 March 2026) adopts standards for **claims attachments only**: HL7 CDA attachments, X12 275 06020X314 and X12 277 006020X313, with compliance from 26 May 2028 [125].
  - It states: "we are not adopting an attachments standard for prior authorization at this time" [125].
  - So no HIPAA attachments standard applies to PA today. In ePA, PA attachments travel through PAS and CDex.

### 7.3 What payers may automate

- **Approval.** CMS-0057-F did not require real-time processing. CMS said "incorporating a level of automation" could improve processing times, and that some decisions may be made in real time while others "will continue to necessitate review and evaluation by clinical staff" [129]. The June 2025 industry pledge includes "real-time approvals for more requests by 2027" and "ensure medical professionals review all clinical denials" [15].
- **Denials on medical necessity need a clinician (Medicare Advantage).** If a plan expects a partly or fully adverse medical-necessity decision, the determination "must be reviewed by a physician or other appropriate health care professional" before it is issued (42 CFR 422.566(d)) [20].
- **Algorithms may assist, not decide (Medicare Advantage).** CMS's FAQ of 6 February 2024 says an algorithm or AI may "assist MA plans in making coverage determinations", but the decision must rest on "the individual patient's circumstances". An algorithm deciding on a larger data set is not compliant [17].
- **State laws on AI in utilization review** (official sources):
  - **California, SB 1120** (insurers regulated by CDI): a tool must not supplant provider decision making, and "shall not deny, delay, or modify health care services based on medical necessity". A determination of medical necessity is made only by a licensed physician or licensed health care professional [40].
  - **Maryland, HB 820** (Chapter 747, effective 1 October 2025): an AI, algorithm or other software tool "may not deny, delay or modify health care services", and must be reviewed at least quarterly [130].
  - **Nebraska, LB 77** (operative 1 January 2026): an AI-based algorithm "shall not be the sole basis" of a decision to deny, delay or modify services on medical necessity; AI use must be disclosed [131].
  - **Arizona** (A.R.S. 20-3407): before a medical-necessity denial of a PA request, the medical director must review it individually and "may not rely solely on recommendations from any other source". The enacted text does not name AI [132].
- **Design rule for the Review agent.** It may approve clear cases automatically. It never denies on medical necessity. Anything that is not a clear approval goes to a clinician with the case prepared. The agent prepares; a clinician decides.

### 7.4 Document AI for faxed or scanned records

- **What it does.** A pluggable capability in the gather step. It reads faxed or scanned pages (outside records, letters, payer forms) into data the Check and Gather agent can match against the payer's evidence list, and links each extracted fact to the page it came from.
- **Where it fits in the standards.** HL7 CDA allows the body of an attachment to be an image, such as a scanned page, with a machine-readable header for routing and indexing [125]. Turning that image into data is outside the standards.
- **Accuracy.** No official CMS or ONC source on the accuracy of OCR or AI extraction for PA attachments was found (not verified). Known risks are KANINI analysis: misread values, missed pages, wrong patient, and handwriting.
- **Control.** A person checks every extracted fact before it goes into a submission. The audit log records the source page, the extracted value and the person's correction (Part 6).

### 7.5 What each agent needs from a person

| Agent | Person decides |
| :-- | :-- |
| Check and Gather | The clinician signs the clinical answers; any fact from document AI is checked |
| Submit | Staff approve before sending |
| Response and Follow-up | A person chooses the next step on every denial or partial approval, and approves what is sent for more information |
| Review (payer) | A clinician makes every adverse decision [20][40] |

### 7.6 Market categories (KANINI analysis, not verified)

Each agent lines up with a kind of product that is already bought separately. This list names categories only and is not a recommendation:

- **Check and Gather:** PA requirement lookup and documentation tools, often inside EHRs (EHR-native ePA [65]).
- **Submit:** clearinghouses and multi-payer portals (for example Availity [29]); ePA networks for pharmacy-benefit drugs (for example Surescripts and CoverMyMeds [43]).
- **Response and Follow-up:** revenue cycle and denial management tools.
- **Review (payer):** utilization management platforms and vendors (for example EviCore and Carelon [33][87]).
- **Document AI:** intelligent document processing.

So each agent can be offered on its own, or the set as one product.

---

## Phase 2 additions (4 December 2026)

Two documents and a dashboard extend this research. Each document has its own numbered sources.

- **`PA_DECISION_MAP.md`** shows how prior authorization works today. It sorts every case into one of six paths by care setting and service: emergency, scheduled outpatient, split ownership, pharmacy-benefit drugs, elective inpatient and post-acute. Each path has a card with a flowchart, when PA happens, the five steps and the main pain points. It also sets out who does the work today, a lookup table from setting and service to path, the payer route and channel today, and a check of the belief that emergencies have no PA. `PA_PATH_MAP.pptx` shows the map as slides.
- **`PAYER_DOCUMENTATION.md`** shows why documentation requirements differ by payer for the same service. It gives four side-by-side examples: lumbar MRI, lumbar fusion, IV iron and BRCA testing. It also covers what each channel carries today and the denial reasons that missing documentation causes.
- **`docs/pa-end-to-end/dashboard`** is an interactive view of the two documents. Open `dashboard/index.html` in a browser; no server or internet connection is needed. It adds no facts of its own. Its check script fails if the dashboard drifts from the documents.

**Corrections and refinements to this document.**

| Statement here | Finding in phase 2 |
| :-- | :-- |
| Part 1: PAS carries X12 review decision reason codes, and "using them needs an X12 licence check" | Refined. X12 code list 886 can be read in public without a login, and all eleven expert codes are on it as HCR03 review decision reasons. X12 claims copyright on the list, so quote only the codes needed and link to X12. The AAA03 reject reason list is in the licensed X12 guide (PAYER_DOCUMENTATION.md, section 6.1) |
| Expert notes: the listed codes are "reject reason" codes | In a denial they are review decision reasons (HCR03). AAA03 reject reasons are a different element, and some numbers mean something else there (PAYER_DOCUMENTATION.md, section 6.1) |
| No statement on emergency care | Added. No payer type may require PA for emergency screening and stabilization. Notification, post-stabilization pre-approval in Medicare Advantage and Medicaid managed care, and normal PA for later care still apply. The ACA emergency rule (45 CFR 147.138) applies only to plan years before 2022; the No Surprises Act rule (45 CFR 149.110) replaced it (PA_DECISION_MAP.md, path 1 in section 2.1, and section 7) |
| Inpatient and concurrent review given one line | Added as path 5 (PA_DECISION_MAP.md, section 2.5) |

**Does the recommendation change?** No. Starting on the provider side with the ePA route still holds. Phase 2 adds two points for choosing the pilot service:
- Documentation for some services is mostly structured data and can be tested. Examples are lab values and drug administration records for IV iron step therapy.
- For other services, most evidence sits in notes and needs a person's review. Examples are the graded exam and the failed trial for a lumbar MRI.

A pilot on a service of the first kind shows value sooner, but drugs stay outside CMS-0057-F (KANINI analysis). The decision belongs to the team.

**New questions for the subject-matter expert** are listed in PA_DECISION_MAP.md (section 8) and PAYER_DOCUMENTATION.md (section 7).

## Corrections to the inputs

| Input | Statement | Finding |
| :-- | :-- | :-- |
| Subject-matter expert notes, section 3 | The CMS-0057-F timeframes "may not be applicable" to MA, Medicaid, CHIP | Not correct. MA, Medicaid and CHIP FFS, Medicaid managed care and CHIP managed care are impacted payers, and their timeframes are in 42 CFR 422.568, 422.572, 440.230, 438.210 and 457.495 [3][18][19][21][22][23]. Only QHP issuers on the FFEs are excluded from the timeframes [3]. Drugs are excluded for all [3] |
| Subject-matter expert notes, section 3 | "As of November 2026" the rule sets 7 days and 72 hours | Correct, from 1 January 2026 [3] |
| Earlier figure | OPD and DMEPOS standard review "10 business days" | Out of date. 7 calendar days since 1 January 2025; expedited 2 business days [47][49] |

## Not verified

Rechecked on 30 November 2026 from official sources only. No site that blocked automated access was worked around.

**Now verified (moved into the text):**

- **Medicaid fair hearings.** CMS-0057-F amended 42 CFR 431.201 and 431.220 so that PA decisions get a fair hearing [119][120] (Part 1, Medicaid and CHIP).
- **Wyoming.** The statute text, W.S. 26-55-112, read from the legislature's Title 26 file [121].
- **ONC version update.** 91 FR 50367 (4 August 2026, effective 1 October 2026) adopts CRD 2.2.1, DTR 2.2.0 and PAS 2.2.1 in 45 CFR 170.215 [122].
- **WEDI survey wording.** Re-read: the release quotes 43 percent of payers not started and 13 percent at or near completion; the body text gives 33 percent and 16 percent (expected to be 75 to 100 percent complete). The body text is used [72].

**Partly verified:**

- **Original Medicare FHIR API.** DRLS is still a prototype (page last modified 4 March 2026) [58], and PCG-FHIR is a pilot [123]. No production FHIR PA API was found.
- **California SB 1120.** The CDI guidance confirms the Insurance Code amendment (10123.135) and that tools must not supplant provider decision making [40]. The bill site returned 403, so the Health and Safety Code amendment and the 1 January 2025 date still rest on the State Senate press release [79].
- **CAQH 2024 split.** The 35, 43 and 22 percent figures match the report's chart labels; the report's text states only the overall rise [26].
- **CMS-0062-P status.** Still proposed on every CMS page checked (8 October and 10 November 2026) [1][12]. Only its health IT standards part was finalized, in the 4 August 2026 rule [122]. A search for a later final rule could not be run (GovInfo search returned a rate-limit error).

**Still not verified:**

- **Document AI accuracy.** No official CMS or ONC source on OCR or AI-extraction accuracy for PA attachments was found (Part 7.4).
- **Market categories.** The categories in Part 7.6 are KANINI analysis, not checked against an official source.
- **California SB 1120 for health plans.** The DMHC rules for health care service plans were not checked; the CDI guidance covers insurers.
- **Payer auto-approval.** No CMS source says in so many words that payers may approve automatically; CMS describes automation and real-time decisions [129][15].
- **Step 0 link.** The athenahealth blog page still returns HTTP 403 to automated access. It was read from a printed copy supplied on 30 November 2026 [65]. That copy has two gaps at page breaks (`link_notes.md`). Its figures (survey share, network size) are the vendor's and were not checked.
- **eCFR and the Federal Register website.** Both still redirect automated requests to an access request page. CFR text was read from Cornell LII and from GovInfo editions; Federal Register documents were read from GovInfo.
- **Payer counts.** No official count of payers with a live Prior Authorization API. The CMS Health Tech Ecosystem page lists payers that pledged, not live APIs; CMS-0062-P only proposes endpoint reporting [67].
- **Illinois.** The Prior Authorization Reform Act (215 ILCS 200): the legislature's site failed with a certificate error.
- **West Virginia.** Parallel sections outside the HMO article: the code site reset every connection.
- **TRICARE and others.** TRICARE (bot challenge), VA community care (no official page found), workers' compensation (DOL page returned 403) and auto insurance. Named as out of scope only.

---

## Sources

All accessed on 30 November 2026. "LII" is the Legal Information Institute copy of the CFR, used because eCFR blocked automated access.

1. CMS, Electronic Prior Authorization overview (last modified 10 November 2026). https://www.cms.gov/priorities/electronic-prior-authorization/overview
2. CMS, Fact sheet: CMS Interoperability and Prior Authorization Final Rule (CMS-0057-F). https://www.cms.gov/newsroom/fact-sheets/cms-interoperability-and-prior-authorization-final-rule-cms-0057-f
3. CMS, CMS-0057-F fact sheet (PDF, 17 January 2024). https://www.cms.gov/files/document/fact-sheet-cms-interoperability-and-prior-authorization-final-rule-cms-0057-f.pdf
4. CMS, Prior Authorization API workflow (PDF). https://www.cms.gov/files/document/prior-authorization-api-workflow-cms-0057-f.pdf
5. HL7, Da Vinci CRD 2.2.1, hooks; version list. https://hl7.org/fhir/us/davinci-crd/2.2.1/en/hooks.html and https://hl7.org/fhir/us/davinci-crd/package-list.json
6. HL7, Da Vinci DTR 2.2.0; version list. https://hl7.org/fhir/us/davinci-dtr/2.2.0/en/index.html and https://hl7.org/fhir/us/davinci-dtr/package-list.json
7. HL7, Da Vinci PAS 2.2.1, specification; version list. https://hl7.org/fhir/us/davinci-pas/2.2.1/en/specification.html and https://hl7.org/fhir/us/davinci-pas/package-list.json
8. HL7, Da Vinci PAS 2.2.1, home page (HIPAA and X12 278). https://hl7.org/fhir/us/davinci-pas/2.2.1/en/index.html
9. CMS, Enforcement discretion guidance letter GL-2024-02, X12 278 (28 February 2024). https://www.cms.gov/files/document/discretion-x12-278-enforcement-guidance-letter-remediated-2024-02-28.pdf
10. CMS, HIPAA transaction enforcement discretion FAQ. https://www.cms.gov/priorities/burden-reduction/overview/interoperability/frequently-asked-questions/hipaa-transaction-enforcement-discretion
11. CMS, Fact sheet: 2026 CMS Interoperability Standards and Prior Authorization for Drugs Proposed Rule (CMS-0062-P). https://www.cms.gov/newsroom/fact-sheets/2026-cms-interoperability-standards-prior-authorization-drugs-proposed-rule
12. CMS, CMS-0062-P policy page (last modified 8 October 2026). https://www.cms.gov/priorities/burden-reduction/overview/interoperability/policies-regulations/cms-interoperability-standards-prior-authorization-drugs-proposed-rule-cms-0062-p
13. ASTP/ONC, HTI-4 overview and key dates. https://healthit.gov/resources/hti-4-overview-and-key-dates-for-certification-program/
14. ASTP/ONC, Electronic prior authorization fact sheet (October 2025). https://healthit.gov/wp-content/uploads/2025/10/ePrior-Authorization-fact-sheet_OCT2025_508.pdf
15. CMS, Electronic prior authorization: industry commitments, finalized and proposed rulemaking (snapshot PDF). https://www.cms.gov/files/document/electronic-prior-authorization-industry-commitments-finalized-proposed-rulemaking.pdf
16. CMS, Press release on the industry pledge to fix prior authorization (23 June 2025). https://www.cms.gov/newsroom/press-releases/hhs-secretary-kennedy-cms-administrator-oz-secure-industry-pledge-fix-broken-prior-authorization
17. CMS, HPMS memo: FAQs on coverage criteria and utilization management requirements in CMS-4201-F (6 February 2024). https://www.cms.gov/files/document/hpms-memo-faq-coverage-criteria-and-utilization-management-020604pdf.pdf
18. 42 CFR 422.568 (LII). https://www.law.cornell.edu/cfr/text/42/422.568
19. 42 CFR 422.572 (LII). https://www.law.cornell.edu/cfr/text/42/422.572
20. 42 CFR 422.566 (LII). https://www.law.cornell.edu/cfr/text/42/422.566
21. 42 CFR 440.230 (LII). https://www.law.cornell.edu/cfr/text/42/440.230
22. 42 CFR 438.210 (LII). https://www.law.cornell.edu/cfr/text/42/438.210
23. 42 CFR 457.495 (LII). https://www.law.cornell.edu/cfr/text/42/457.495
24. CMS, FAQ: Improving prior authorization processes. https://www.cms.gov/initiatives/burden-reduction/overview/interoperability/frequently-asked-questions/prior-authorization-api/improving-prior-authorization-processes
25. HL7, Da Vinci PAS, ValueSet X12 278 Review Decision Reason Code. https://hl7.org/fhir/us/davinci-pas/en/ValueSet-X12278ReviewDecisionReasonCode.html
26. CAQH, 2024 CAQH Index Report (PDF). https://www.caqh.org/hubfs/Index/2024%20Index%20Report/CAQH_IndexReport_2024_FINAL.pdf
27. CAQH, 2025 CAQH Index Executive Report (PDF). https://index.caqh.org/hubfs/Index/CAQH_IndexReport_2025_Executive%20Report_v6.pdf
28. AMA, Press release: survey on the prior authorization reform pledge (13 May 2026). https://www.ama-assn.org/press-center/ama-press-releases/ama-survey-prior-authorization-reform-pledge-falls-short-physicians
29. Availity, Availity Essentials. https://www.availity.com/essentials
30. Availity, Essentials Organization Access Agreement (PDF, V2024.0718). https://essentials.availity.com/availity/documents/Availity_OAA.pdf
31. Availity, Why APIs are better than bots (1 April 2022). https://www.availity.com/blog/why-apis-are-better-than-bots/
32. UnitedHealthcare, Prior authorization and notification. https://www.uhcprovider.com/en/prior-auth-advance-notification.html
33. Cigna, Precertification. https://www.cigna.com/health-care-providers/coverage-and-claims/precertification
34. Aetna, Precertification. https://www.aetna.com/health-care-professionals/precertification.html
35. UnitedHealthcare, Hospital Services: Observation and Inpatient, commercial policy 2026T0643J. https://www.uhcprovider.com/content/dam/provider/docs/public/policies/comm-medical-drug/hospital-services-observation-inpatient.pdf
36. UnitedHealthcare, Medicare Advantage Drug Policy IAP.001.32, Medicare Part B Step Therapy Programs (effective 1 January 2027). https://www.uhcprovider.com/content/dam/provider/docs/public/policies/index/mamp/medicare-part-b-step-therapy-programs-01012027.pdf
37. Washington State Legislature, RCW 48.43.830. https://app.leg.wa.gov/rcw/default.aspx?cite=48.43.830
38. Texas Department of Insurance, Preauthorization exemptions (HB 3459). https://tdi.texas.gov/health/hb3459.html
39. Texas Legislature, HB 3812 (89R) bill analysis. https://capitol.texas.gov/tlodocs/89R/analysis/html/HB03812E.htm
40. California Department of Insurance, SB 1120 guidance on AI in utilization management (5 May 2025). https://www.insurance.ca.gov/0250-insurers/0500-legal-info/0200-regulations/HealthGuidance/upload/SB-1120-1-Guidance-Use-of-Artificial-Intelligence-Algorithms-and-Other-Software-Tools-in-Utilization-Management.pdf
41. Federal Register via GovInfo, 17 June 2024, Medicare Part D standards rule (NCPDP SCRIPT 2023011). https://www.govinfo.gov/content/pkg/FR-2024-06-17/html/2024-12842.htm
42. CMS, E-Prescribing. https://www.cms.gov/EPrescribing/
43. Surescripts, Electronic prior authorization. https://surescripts.com/what-we-do/electronic-prior-authorization
44. AHIP, Letter to NCOIL on the prior authorization industry initiative (14 July 2025). https://ncoil.org/wp-content/uploads/2025/07/AHIP-Letter-to-NCOIL-on-PA-Industry-Initiative-1.pdf
45. 29 CFR 2560.503-1, GovInfo annual edition 2024. https://www.govinfo.gov/content/pkg/CFR-2024-title29-vol9/xml/CFR-2024-title29-vol9-sec2560-503-1.xml
46. CMS, Prior Authorization and Pre-Claim Review Initiatives. https://www.cms.gov/data-research/monitoring-programs/medicare-fee-service-compliance-programs/prior-authorization-and-pre-claim-review-initiatives
47. CMS, Prior authorization for certain hospital OPD services. https://www.cms.gov/data-research/monitoring-programs/medicare-fee-service-compliance-programs/prior-authorization-and-pre-claim-review-initiatives/prior-authorization-certain-hospital-outpatient-department-opd-services
48. CMS, OPD prior authorization FAQ (PDF, 14 November 2024). https://www.cms.gov/files/document/opd-frequently-asked-questions.pdf
49. CMS, Prior authorization process for certain DMEPOS items. https://cms.gov/Research-Statistics-Data-and-Systems/Monitoring-Programs/Medicare-FFS-Compliance-Programs/DMEPOS/Prior-Authorization-Process-for-Certain-Durable-Medical-Equipment-Prosthetic-Orthotics-Supplies-Items.html
50. CMS, Prior authorization of RSNAT. https://www.cms.gov/data-research/monitoring-programs/medicare-fee-service-compliance-programs/prior-authorization-and-pre-claim-review-initiatives/prior-authorization-repetitive-scheduled-non-emergent-ambulance-transport-rsnat
51. CMS, Prior authorization demonstration for certain ASC services. https://www.cms.gov/data-research/monitoring-programs/medicare-fee-service-compliance-programs/prior-authorization-pre-claim-review-initiatives/prior-authorization-demonstration-certain-ambulatory-surgical-center-services
52. CMS Innovation Center, WISeR model. https://www.cms.gov/priorities/innovation/innovation-models/wiser
53. CMS, Review Choice Demonstration for home health services. https://www.cms.gov/data-research/monitoring-programs/medicare-fee-service-compliance-programs/prior-authorization-and-pre-claim-review-initiatives/review-choice-demonstration-home-health-services
54. CMS, Review Choice Demonstration for IRF services. https://www.cms.gov/data-research/monitoring-programs/medicare-fee-service-compliance-programs/prior-authorization-and-pre-claim-review-initiatives/review-choice-demonstration-inpatient-rehabilitation-facility-services
55. CMS, Who are the MACs. https://www.cms.gov/medicare/coding-billing/medicare-administrative-contractors-macs/who-are-macs
56. CMS, esMD. https://www.cms.gov/esMD
57. CMS, esMD X12N 278 companion guide (AR2026.04.0, PDF). https://www.cms.gov/files/document/esmd-x12n-278-companion-guide.pdf
58. CMS, Documentation Requirement Lookup Service initiative. https://www.cms.gov/data-research/monitoring-programs/medicare-fee-service-compliance-programs/documentation-requirement-lookup-service-initiative
59. CMS, Fact sheet: 2024 Medicare Advantage and Part D final rule (CMS-4201-F). https://www.cms.gov/newsroom/fact-sheets/2024-medicare-advantage-and-part-d-final-rule-cms-4201-f
60. Texas Medicaid and Healthcare Partnership, Prior authorization. https://www.tmhp.com/topics/prior-authorization
61. California DHCS, Medi-Cal provider manual, Treatment Authorization Request (TAR) overview (PDF). https://mcweb.apps.prd.cammis.medi-cal.ca.gov/assets/2BBFC792-1A02-466C-94B2-5CD286CE120C/tar.pdf
62. Medicaid.gov, Alabama state plan amendment AL-19-0009 (cites section 1927(d)(5)). https://www.medicaid.gov/sites/default/files/State-resource-center/Medicaid-State-Plan-Amendments/Downloads/AL/AL-19-0009_0.pdf
63. CMS, Original Medicare (fee-for-service) appeals. https://www.cms.gov/medicare/appeals-grievances/fee-for-service
64. CMS, Medicare managed care appeals. https://www.cms.gov/medicare/appeals-grievances/managed-care
65. athenahealth (EHR vendor), blog "Medical ePA: How it fits inside the EHR workflow" (27 November 2026; read from a printed copy, as the site returned HTTP 403 to automated access). https://www.athenahealth.com/resources/blog/medical-electronic-prior-authorization-inside-ehr
66. CMS, CMS-0057-F final rule text (PDF). https://www.cms.gov/files/document/cms-0057-f.pdf
67. Federal Register via GovInfo, CMS-0062-P proposed rule, 91 FR 19890 (14 April 2026). https://www.govinfo.gov/content/pkg/FR-2026-04-14/html/2026-07205.htm
68. Federal Register via GovInfo, HTI-4 final rule, 90 FR 36536 (4 August 2025). https://www.govinfo.gov/content/pkg/FR-2025-08-04/html/2025-14681.htm
69. 45 CFR 170.215 (LII). https://www.law.cornell.edu/cfr/text/45/170.215
70. CMS Quality Payment Program, CY 2027 final rule fact sheet. https://qpp.cms.gov/content-management/resources/document/2102bc02-f514-4a1f-b318-925bbb6dbe56/download/file
71. Federal Register via GovInfo, CY 2027 Physician Fee Schedule final rule (CMS-1848-F), 91 FR 70992 (9 November 2026). https://www.govinfo.gov/content/pkg/FR-2026-11-09/html/2026-22743.htm
72. WEDI, survey on implementing the CMS Interoperability and Prior Authorization final rule (10 March 2026). https://www.wedi.org/2026/03/11/wedi-survey-shows-progress-in-implementing-cms-interoperability-and-prior-authorization-final-rule/
73. CMS, Fact sheet: CY 2026 MA and Part D final rule (CMS-4208-F). https://www.cms.gov/newsroom/fact-sheets/contract-year-2026-policy-and-technical-changes-medicare-advantage-program-medicare-prescription-final
74. Federal Register via GovInfo, CY 2027 MA and Part D final rule (CMS-4208-F3 and CMS-4212-F), 91 FR 17384 (6 April 2026). https://www.govinfo.gov/content/pkg/FR-2026-04-06/html/2026-06600.htm
75. CMS, Fact sheet: CY 2028 MA and Part D proposed rule (CMS-4214-P2, 20 November 2026). https://www.cms.gov/newsroom/fact-sheets/contract-year-2028-policy-technical-changes-medicare-advantage-program-medicare-prescription-drug
76. 45 CFR 147.136 (LII). https://www.law.cornell.edu/cfr/text/45/147.136
77. Washington Administrative Code, WAC 284-43-2050. https://app.leg.wa.gov/wac/default.aspx?cite=284-43-2050
78. Washington State Register, WSR 24-02-001 (insurance department technical assistance advisory, 2024). https://lawfilesext.leg.wa.gov/law/wsr/2024/02/24-02-001.htm
79. California State Senate, District 13 press release on SB 1120 (9 December 2024). https://sd13.senate.ca.gov/news/press-release/december-9-2024/landmark-law-prohibits-health-insurance-companies-using-ai-to
80. Arkansas General Assembly, Act 575 of 2023 (HB 1271). https://arkleg.state.ar.us/Acts/FTPDocument?path=%2FACTS%2F2023R%2FPublic%2F&file=575.pdf&ddBienniumSession=2023%2F2023R
81. West Virginia Code 33-25A-8s. https://code.wvlegislature.gov/33-25A-8S/
82. Wyoming Department of Insurance, Prior authorization. https://doi.wyo.gov/companies/prior-auth
83. Louisiana Revised Statutes 22:1020.61. https://www.legis.la.gov/Legis/LawPrint.aspx?d=1296611
84. Michigan Compiled Laws 500.2212e. https://www.legislature.mi.gov/Laws/MCL?objectName=mcl-500-2212e
85. Vermont Statutes, 18 V.S.A. 9418b. https://legislature.vermont.gov/statutes/section/18/221/09418b
86. CAQH, 2025 CAQH Index, FHIR and Interoperability Chartbook Module (PDF). https://www.caqh.org/hubfs/CAQH_IndexReport_2025_FHIR%20Report.pdf
87. Carelon, Medical Benefits Management for providers. https://providers.carelon.com/medical-benefits-management
88. Aetna, Health care professional office manual (PDF). https://www.aetna.com/document-library/health-care-professionals/office-manual-hcp.pdf
89. Evernorth Behavioral Health, Medical necessity criteria. https://www.evernorth.com/providers/behavioral/precertifications/medical-necessity-criteria
90. CMS, ASC prior authorization demonstration operational guide (PDF, 3 March 2026). https://www.cms.gov/files/document/op-guide-asc.pdf
91. CMS, ASC prior authorization demonstration FAQs (PDF). https://www.cms.gov/files/document/asc-demonstration-faqs.pdf
92. CMS Innovation Center, WISeR model FAQs. https://www.cms.gov/priorities/innovation/files/document/wiser-model-frequently-asked-questions
93. CMS Innovation Center, WISeR provider and supplier guide (PDF, version 7.0). https://www.cms.gov/priorities/innovation/files/wiser-provider-supplier-guide.pdf
94. CMS, Review Choice Demonstration for home health, operational guide (PDF). https://www.cms.gov/research-statistics-data-and-systems/monitoring-programs/medicare-ffs-compliance-programs/review-choice-demonstration/downloads/rcd-operational-guide.pdf
95. CMS, Review Choice Demonstration for home health, FAQs (PDF). https://www.cms.gov/research-statistics-data-and-systems/monitoring-programs/medicare-ffs-compliance-programs/review-choice-demonstration/downloads/rcd-faqs.pdf
96. CMS, Review Choice Demonstration for IRF, operational guide (PDF). https://www.cms.gov/files/document/irf-rcd-operational-guide.pdf
97. CMS, DMEPOS probationary prior authorization FAQs (PDF). https://www.cms.gov/files/document/dmepos-ppa-faqs.pdf
98. CMS, Probationary prior authorization process for newly enrolled suppliers of certain DMEPOS. https://www.cms.gov/data-research/monitoring-programs/medicare-fee-service-compliance-programs/prior-authorization-pre-claim-review-initiatives/probationary-prior-authorization-process-newly-enrolled-suppliers-certain-durable-medical-equipment
99. CMS, Medicare Learning Network, Medicare payment systems. https://www.cms.gov/outreach-and-education/medicare-learning-network-mln/mlnproducts/html/medicare-payment-systems.html
100. 42 U.S.C. 1396r-8 (Social Security Act section 1927) (LII). https://www.law.cornell.edu/uscode/text/42/1396r-8
101. 42 CFR 438.210, 2023 annual edition (GovInfo). https://www.govinfo.gov/content/pkg/CFR-2023-title42-vol4/xml/CFR-2023-title42-vol4-sec438-210.xml
102. 42 CFR 438.402 (LII). https://www.law.cornell.edu/cfr/text/42/438.402
103. 42 CFR 438.408 (LII). https://www.law.cornell.edu/cfr/text/42/438.408
104. 42 CFR 438.420 (LII). https://www.law.cornell.edu/cfr/text/42/438.420
105. HL7, Da Vinci CDex 2.1.0, sending attachments. https://hl7.org/fhir/us/davinci-cdex/STU2.1/sending-attachments.html
106. HL7, Da Vinci PAS 2.2.1, additional information. https://hl7.org/fhir/us/davinci-pas/2.2.1/en/additionalinfo.html
107. HL7, Da Vinci HRex 1.2.0, endpoint discovery. https://hl7.org/fhir/us/davinci-hrex/1.2.0/en/endpoint-discovery.html
108. HL7, Da Vinci HRex 1.2.0, security. https://hl7.org/fhir/us/davinci-hrex/1.2.0/en/security.html
109. 42 CFR 422.119 (LII). https://www.law.cornell.edu/cfr/text/42/422.119
110. 42 CFR 422.121 (LII). https://www.law.cornell.edu/cfr/text/42/422.121
111. HL7, Da Vinci CRD 2.2.1, coverage information extension. https://hl7.org/fhir/us/davinci-crd/2.2.1/en/StructureDefinition-ext-coverage-information.html
112. HL7, Da Vinci DTR 2.2.0, specification. https://hl7.org/fhir/us/davinci-dtr/2.2.0/en/specification.html
113. HL7, Da Vinci CRD 2.2.1, foundation. https://hl7.org/fhir/us/davinci-crd/2.2.1/en/foundation.html
114. HL7, Da Vinci CRD 2.2.1, home page (intermediaries). https://hl7.org/fhir/us/davinci-crd/2.2.1/en/index.html
115. HL7, Da Vinci CRD 2.2.1, security. https://hl7.org/fhir/us/davinci-crd/2.2.1/en/security.html
116. HL7, CDS Hooks 2.0. https://cds-hooks.hl7.org/2.0/
117. 45 CFR 164.316 (LII). https://www.law.cornell.edu/cfr/text/45/164.316
118. HL7, Da Vinci PAS 2.2.1, privacy and security. https://hl7.org/fhir/us/davinci-pas/2.2.1/en/privacy.html
119. 42 CFR 431.220 (LII). https://www.law.cornell.edu/cfr/text/42/431.220
120. 42 CFR 431.201 (LII). https://www.law.cornell.edu/cfr/text/42/431.201
121. Wyoming Legislature, Wyoming Statutes Title 26 (W.S. 26-55-112). https://wyoleg.gov/statutes/compress/title26.pdf
122. Federal Register via GovInfo, FY 2027 IPPS and LTCH final rule and adoption of updated health IT standards (CMS-1849-F and CMS-0062-F), 91 FR 50367 (4 August 2026). https://www.govinfo.gov/content/pkg/FR-2026-08-04/pdf/2026-15833.pdf
123. CMS, Provider Compliance Group FHIR (PCG-FHIR) server for esMD. https://www.cms.gov/data-research/computer-data-systems/electronic-submission-medical-documentation-esmd/provider-compliance-group-fast-healthcare-interoperability-resources-pcg-fhir
124. Federal Register via GovInfo, CMS-0053-P, Adoption of Standards for Health Care Attachments Transactions and Electronic Signatures (proposed), 87 FR 78438 (21 December 2022). https://www.govinfo.gov/content/pkg/FR-2022-12-21/pdf/2022-27437.pdf
125. Federal Register via GovInfo, CMS-0053-F, Adoption of Standards for Health Care Claims Attachments Transactions and Electronic Signatures (final), 91 FR 14350 (24 March 2026). https://www.govinfo.gov/content/pkg/FR-2026-03-24/pdf/2026-05676.pdf
126. X12, Transaction sets (275 Patient Information; 277). https://x12.org/products/transaction-sets
127. HL7, Da Vinci CDex 2.1.0, requesting attachments using attachment codes. https://hl7.org/fhir/us/davinci-cdex/STU2.1/requesting-attachments-code.html
128. HL7, Da Vinci CDex home page and version list. https://hl7.org/fhir/us/davinci-cdex/ and https://hl7.org/fhir/us/davinci-cdex/package-list.json
129. Federal Register via GovInfo, CMS-0057-F final rule, 89 FR 8758 (8 February 2024). https://www.govinfo.gov/content/pkg/FR-2024-02-08/pdf/2024-00895.pdf
130. Maryland General Assembly, HB 820, Chapter 747 (2025). https://mgaleg.maryland.gov/2025RS/Chapters_noln/CH_747_hb0820t.pdf
131. Nebraska Legislature, LB 77 (2025), slip law. https://nebraskalegislature.gov/FloorDocs/109/PDF/Slip/LB77.pdf
132. Arizona Legislature, A.R.S. 20-3407. https://www.azleg.gov/ars/20/03407.htm

Prepared by NANDHU S K
