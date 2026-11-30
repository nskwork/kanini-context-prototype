# Prior authorization end to end: three kinds of payer, and where KANINI's work fits

Research and design only. No application code was written or changed. Status as of 30 November 2026. Every regulatory, standards, date, payer and program claim carries a source number from the list at the end. Anything that could not be read in an official source is marked "not verified".

## Contents

- [One-page summary](#one-page-summary)
- [Part 1: the three cases](#part-1-the-three-cases)
- [Part 2: the journey matrix](#part-2-the-journey-matrix)
- [Part 3: system diagrams](#part-3-system-diagrams)
- [Part 4: where the existing work fits](#part-4-where-the-existing-work-fits)
- [Part 5: options and recommendation](#part-5-options-and-recommendation)
- [Part 6: a pluggable ePA agent (design only)](#part-6-a-pluggable-epa-agent-design-only)
- [Corrections to the inputs](#corrections-to-the-inputs)
- [Not verified](#not-verified)
- [Sources](#sources)

---

## One-page summary

**The question.** The prototype answers the first question of prior authorization (PA): does this order need PA, and are the criteria met. The rest of the journey is gather, submit, response and follow-up. How each step works depends on the kind of payer.

**Three cases.**

| | Case A: ePA under CMS-0057-F | Case B: payers without ePA | Case C: Medicare and Medicaid directly |
| :-- | :-- | :-- | :-- |
| Who | Medicare Advantage (MA), Medicaid and CHIP fee-for-service (FFS), Medicaid managed care, CHIP managed care, QHP issuers on the Federally Facilitated Exchanges [2][3] | Commercial and other private plans outside the rule (employer and fully insured plans) | Original Medicare, run through Medicare Administrative Contractors (MACs) [55]; Medicaid and CHIP FFS run by each state |
| Channel in 2027 | FHIR Prior Authorization API, with HL7 Da Vinci CRD, DTR and PAS recommended [3][4] | Payer portals, multi-payer portals, X12 278 through clearinghouses, phone and fax [26][32][33] | MAC portals, esMD (including X12 278), fax and mail [48][56][57]; state portals for Medicaid FFS [60][61] |
| Required dates | 72 hours expedited and 7 calendar days standard from 1 January 2026; specific denial reason from 2026; API by 1 January 2027 [3] | Set by state law and ERISA, for example Washington's 2027 API mandate and response times [37][45] | Original Medicare programs: 7 calendar days standard for OPD and DMEPOS since 1 January 2025 [47][49]; Medicaid and CHIP FFS are Case A payers [21][23] |
| Drugs | Excluded from CMS-0057-F [3]; CMS-0062-P proposes to add them from 1 October 2027 [11] | Pharmacy benefit uses NCPDP SCRIPT ePA [41] | Medicaid outpatient drugs: 24-hour response (from a state plan) [62] |

**The journey.** Five steps: check, gather, submit, response, follow-up. The payer can answer approved, denied, pended, more information needed, or partly approved. Follow-up covers deadlines, status, peer-to-peer review and appeals.

**Where KANINI's work sits.**

- **KANINI Context is the build-time context.** It tells a team building a PA agent what it must implement: CMS-0057-F, CRD, DTR and PAS, the guardrails, and the gates. Today it holds CMS-0057-F and the Da Vinci guides, but only for payer projects. Its one PA pattern, `PAT-PA-API`, is the payer-side API stack. It has no provider-side pattern.
- **The prototype's payer-rule store is the agent's run-time ground truth.** It covers the check step for one use case, and parts of gather and submit (documentation lists, decision clocks, the payer's channels). It does not submit, track or appeal.

**The main finding.** CMS-0057-F makes ePA a regulated channel from 1 January 2027, but only for impacted payers and only for items and services that are not drugs [3]. The prototype's use case (ESAs and IV iron) is a drug use case, so that channel will not carry it until CMS-0062-P is final. CMS-0062-P was still a proposed rule on 30 November 2026 [12]. On the provider side, HTI-4 created EHR certification criteria for CRD, DTR and PAS [13]. The CMS ePA measure is optional with bonus points in 2027 and mandatory from 2028, for hospitals and for MIPS clinicians [1][15]. Provider demand for ePA tools therefore has a date.

**Recommendation (Part 5).**

- Focus on Case A: a provider-side ePA agent built on CRD, DTR and PAS, with the client's rule store as the check and fallback, and a human approval before every submission.
- Pilot it on a non-drug service for one MA or Medicaid managed care payer with a live API, while the drug use case waits for CMS-0062-P.

---

## Part 1: the three cases

### Case A: ePA under CMS-0057-F

**Who it applies to.**

- **Impacted payers:** Medicare Advantage organizations, state Medicaid and CHIP fee-for-service programs, Medicaid managed care plans, CHIP managed care entities, and QHP issuers on the Federally Facilitated Exchanges (FFEs) [2][3].
- **Original Medicare:** not an impacted payer [2].
- **QHP issuers on the FFEs:** excluded from the decision timeframe provision only [3]. CMS-0062-P proposes to add 7-day and 72-hour non-drug timeframes for them from 1 October 2027 [11].

**What the rule requires, and from when.**

| Requirement | Date | Source |
| :-- | :-- | :-- |
| Decide expedited requests within 72 hours and standard requests within 7 calendar days (not QHP issuers on the FFEs) | 1 January 2026 | [3] |
| Give a specific reason for every denial, by any channel (portal, fax, email, mail or phone) | 2026 | [3] |
| Publicly report PA metrics; first report | by 31 March 2026 | [3] |
| Prior Authorization API, Provider Access API, Payer-to-Payer API, PA data in the Patient Access API | 1 January 2027 (exact dates vary by payer type) | [3] |
| None of the rule's policies apply to PA for drugs | | [3] |

The same timeframes appear in each program's regulation:

- **MA:** 42 CFR 422.568(b)(1) and 422.572(a) [18][19].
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

**The Da Vinci guides and how they reach the EHR.**

| Guide | What it does | How it reaches the EHR | Version |
| :-- | :-- | :-- | :-- |
| CRD (Coverage Requirements Discovery) | The EHR asks the payer, during ordering, whether coverage applies, whether PA is needed and what documentation is required | CDS Hooks. Six hooks: appointment-book, encounter-start, encounter-discharge, order-dispatch, order-select and order-sign. Clients must support order-sign for the order types they support [5] | 2.2.1, published 27 March 2026 [5] |
| DTR (Documentation Templates and Rules) | The payer supplies FHIR Questionnaires with CQL logic. The EHR fills in what it can from the chart, and the clinician completes the rest | A SMART on FHIR app, or the same function built into the EHR [6] | 2.2.0, published 27 March 2026 [6] |
| PAS (Prior Authorization Support) | Sends the request as a FHIR Claim bundle and receives the decision as a ClaimResponse | FHIR API: `Claim/$submit` for requests, updates and cancels; `$inquire` for status; R4 subscriptions (R5 backport) for updates on pended requests [7] | 2.2.1, published 27 March 2026 [7] |

CMS-0057-F named CRD 2.0.1, DTR 2.0.0 and PAS 2.0.1 [3]. Payers may use updated versions [3]. CMS-0062-P proposes the 2.2 versions [11].

**PAS and X12 278.**

- HIPAA names X12 278 as the standard for the referral certification and authorization transaction. PAS was built to be converted to and from X12 278 by an intermediary [8].
- On 28 February 2024, CMS announced enforcement discretion [9][10]. It will take no HIPAA enforcement action against covered entities that choose not to use X12 278 as part of an electronic FHIR prior authorization process. The letter states no end date [9].
- Covered entities may also keep an X12-only PA transaction [3].
- CMS-0062-P proposes that HHS adopt FHIR and FHIR implementation guides for the PA-related HIPAA transactions, and the Da Vinci CDex guide for attachments [11]. Compliance would be 24 months after the final rule (36 months for small health plans) [11]. The CMS fact sheet does not say whether FHIR would replace X12 278 or sit beside it (not verified).
- PAS carries X12 278 Review Decision Reason Codes. X12 maintains and copyrights these codes, so using them needs an X12 licence check [25].

**Drugs.** CMS-0057-F does not apply to drugs [3]. CMS-0062-P was released on 10 April 2026 [11]. Its comment period closed on 15 June 2026, and it was still a proposed rule on the CMS page last modified 8 October 2026 [12]. It proposes:

- drugs under the medical benefit in the PA APIs;
- NCPDP SCRIPT, Formulary and Benefit, and RTPB for pharmacy-benefit drugs at Medicaid, CHIP and FFE QHP issuers;
- 24-hour drug decisions for Medicaid and CHIP;
- 72 hours standard and 24 hours expedited for FFE QHP issuers;
- most of it from 1 October 2027 [11].

**Readiness: what is live today and what comes in 2027.**

- **Payers.**
  - The APIs are required from 1 January 2027. CMS asks providers to start testing now [1].
  - The June 2025 industry pledge commits the signing plans to:
    - standardize ePA on FHIR;
    - reduce the services subject to PA by 1 January 2026;
    - give real-time approvals for most requests by 2027;
    - have medical professionals review clinical denials [16].
  - The AHIP letter on the pledge says the FHIR ePA will be "operational and available" by 1 January 2027. It also says at least 80 percent of electronic approvals with complete documentation will be answered in real time in 2027 [44].
  - No CMS source was found that counts payers live in production today (not verified).
- **EHR vendor networks.** At least one EHR vendor offers payers a single FHIR-based connection to the providers on its EHR network. Payers then receive CRD, DTR and PAS traffic through that network instead of building one connection per provider [65]. This is a vendor statement, and the network size it gives is the vendor's own figure (not verified). Where a provider's EHR already offers ePA this way, a separate provider-side agent has to add value beyond the three guides.
- **CAQH 2025 Index.**
  - 63 percent of medical plans are still developing their ePA FHIR APIs.
  - 20 percent of providers have begun implementation [27].
- **EHRs.**
  - HTI-4 took effect on 1 October 2025 [13]. It added certification criteria for provider-side CRD (g)(31), DTR (g)(32) and PAS (g)(33), plus workflow triggers and subscriptions [13].
  - It also requires NCPDP SCRIPT ePA transactions for e-prescribing [13][14].
- **Provider incentives.**
  - Hospitals: the ePA measure is an optional bonus measure for CY 2027 and mandatory from CY 2028 [1][15].
  - MIPS clinicians: the ePA measure is optional with 10 bonus points in CY 2027 [15]. It is required from CY 2028, using modules certified to (g)(31) to (g)(33) [15].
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

- Compare the CRD answer with the client's own rule store and flag differences.
- Prefill DTR from the chart and show what is missing.
- Assemble the PAS bundle.
- Subscribe to pended responses.
- Map denial reason codes to next steps.
- Draft peer-to-peer briefs and appeals.

**Where a person must stay in the loop.**

- **Before submission:** a clinician signs the clinical answers and the order. Staff approve the submission.
- **On denials:** a person decides between resubmitting, peer-to-peer review and appeal.
- **On every clinical statement** the agent drafts.

The KANINI Context guardrail GR-AI-02 already says that no adverse decision on care or coverage is fully automated. For MA, CMS requires adverse medical necessity decisions on the payer side to be reviewed by a physician or other appropriate health care professional [20]. The February 2024 CMS FAQ says MA plans may use algorithms to assist, but not to decide on data other than the individual patient's circumstances [17].

### Case B: payers without ePA (commercial and other private payers)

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
- **Utilization management vendors** run PA for some payers and specialties. For example, Cigna works with EviCore for precertification [33].
- **Clearinghouses** carry the X12 278 between provider systems and payers.

**How documentation requirements are published.**

- PA code lists, for example UnitedHealthcare's advance notification lists and Cigna's precertification list [32][33].
- Medical policies and clinical policy bulletins [34].
- Licensed criteria sets. For example, a UnitedHealthcare commercial policy uses InterQual for medical necessity and level of care [35].

None of this is machine-readable in a standard form. This is the gap Input A describes: the same MRI order needs different evidence at four payers.

**Responses and denials.**

- Answers come back in the same channel as the request: a portal message, an X12 278 response, a fax letter or a phone call.
- ERISA plans must decide urgent pre-service claims within 72 hours and other pre-service claims within 15 days [45].
- Their internal appeals must be decided within 72 hours (urgent) and 30 days (pre-service, one level) [45].
- External review rules under 45 CFR 147.136 could not be read in an official source (not verified).

**State laws (three examples).**

| State | What it does | Dates | Source |
| :-- | :-- | :-- | :-- |
| Washington (RCW 48.43.830) | Carriers must run a PA API consistent with CMS final rules, for medical services and for prescription drugs. Enforced from 1 January 2027 even if the federal rules are delayed. Response limits: electronic requests within 3 calendar days (standard) and 1 calendar day (expedited); non-electronic requests within 5 and 2 calendar days | API from 1 January 2027 | [37] |
| Texas (HB 3459, 2021; updated by HB 3812, 2025) | Gold carding: a physician whose PA requests were approved at least 90 percent of the time is exempt. HB 3812 extended the evaluation period from six months to one year. Medicaid and CHIP plans are not included. Plans report exemption data annually from 2027 | HB 3812 effective 1 September 2025 | [38][39] |
| California (SB 1120, 2024) | In utilization review, AI tools may not supplant provider decision making. Medical necessity decisions are made only by a licensed physician or licensed health care professional | Effective date not verified | [40] |

Illinois' Prior Authorization Reform Act (215 ILCS 200) could not be read: the legislature's site returned an error (not verified).

**Pharmacy benefit and medical benefit.**

- **Pharmacy benefit.** Drugs under the pharmacy benefit use NCPDP SCRIPT ePA transactions, such as PAInitiationRequest, PARequest, PAResponse and PAAppealRequest [41]. Medicare Part D must use SCRIPT version 2023011 exclusively from 1 January 2028 [41][42]. ePA networks carry these transactions; Surescripts and CoverMyMeds are well-known examples [33][43].
- **Medical benefit.** Drugs given in a clinic, such as the prototype's ESAs and IV iron, go through the medical PA channels above.

**Electronic adoption.**

- **Share of PA that is fully electronic** (CAQH Index) [26][27]:
  - 31 percent in 2023;
  - 35 percent in 2024;
  - 40 percent in 2025.
- **Cost per PA transaction** (2024 report) [26]:
  - $16.29 manual;
  - $8.98 partly electronic;
  - $5.43 fully electronic.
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

### Case C: Medicare and Medicaid directly

**Original Medicare.** Original Medicare uses PA or prior review only through named programs, each with a closed list of items or services. The CMS index lists them [46].

| Program | What it covers | Where | Timeframe | Source |
| :-- | :-- | :-- | :-- | :-- |
| Hospital outpatient department (OPD) PA | Blepharoplasty, botulinum toxin, panniculectomy, rhinoplasty, vein ablation (from July 2020); implanted spinal neurostimulators and cervical fusion with disc removal (July 2021); facet joint interventions (July 2023) | Nationwide | 7 calendar days standard (requests from 1 January 2025); 2 business days expedited | [47] |
| DMEPOS Required Prior Authorization List | Listed HCPCS items, for example power mobility devices and orthoses; seven codes added January 2026, eight more from 28 October 2026; phase three from 26 April 2027 | Nationwide | 7 calendar days standard (from 1 January 2025); 2 business days expedited | [49] |
| Repetitive scheduled non-emergent ambulance (RSNAT) | Independent ambulance suppliers; PA by the fourth round trip in 30 days, or prepayment review | Nationwide since 2022 | 7 calendar days standard (from 9 January 2025); expedited removed | [50] |
| Ambulatory surgical center (ASC) demonstration | Same five services as OPD; five years | CA, FL, TN, PA, MD, GA, NY (from 19 January 2026); TX, AZ, OH (from 16 February 2026) | Not verified | [51] |
| WISeR model | Skin and tissue substitutes, electrical nerve stimulator implants, knee arthroscopy for knee osteoarthritis; technology participants with clinician review | Six states (NJ, OH, OK, TX, AZ, WA), 1 January 2026 to 31 December 2031 | Not verified | [52] |
| Review Choice Demonstration, home health | Pre-claim review or postpayment review | IL, OH, TX, NC, FL, OK; California from 18 January 2027 | Not verified | [53] |
| Review Choice Demonstration, IRF | IRF services | AL (2023), PA (2024), TX (March 2026), CA (May 2026); all of Jurisdiction J from 1 January 2027 | Not verified | [54] |
| DMEPOS probationary PA | Newly enrolled suppliers of certain DMEPOS | Listed in the CMS index | Not verified | [46] |

The prototype's manifest already holds the program statistics, WISeR, ASC, DMEPOS probationary and IRF sources (`kanini_context/sources/manifest.json`).

**Who handles it.**

- **A/B MACs** process Part A and Part B claims for 12 geographic jurisdictions [55].
- **DME MACs** process DMEPOS claims in 4 jurisdictions [55].
- **WISeR:** requests can go to the model participant directly or through the MAC. Denials are decided by licensed clinicians [52].

**How requests are submitted and answered.**

- **Channels.** Providers submit to their MAC by fax, mail, esMD or the MAC's portal [48]. esMD replaces mail and fax for PA documentation in OPD, RSNAT, home health review choice and DMEPOS [56].
- **X12 278 through esMD.** esMD accepts X12 278 requests from health information handlers over CAQH CORE connectivity [57].
- **Decisions.** The decision notice carries a unique tracking number (UTN). The UTN must be on the claim, and it is valid for 120 days [48].
- **FHIR for Original Medicare.** CMS is building a prototype Documentation Requirement Lookup Service (DRLS) using CRD and DTR with pilot participants [58]. No production FHIR PA API for Original Medicare was found (not verified).

**Appeals.** Original Medicare has five levels [63]:

1. MAC redetermination.
2. Qualified Independent Contractor reconsideration.
3. Office of Medicare Hearings and Appeals.
4. Medicare Appeals Council.
5. Federal district court.

**Medicare Advantage.**

- MA is a private plan and an impacted payer, so it belongs to Case A [2].
- Until its API is live, it uses the Case B channels: portals, X12 278, phone and fax [32].
- CMS-4201-F requires MA plans to [59]:
  - follow NCDs and LCDs;
  - give a 90-day transition for an active course of treatment;
  - keep an approval valid as long as medically necessary;
  - run a utilization management committee.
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
- **Outpatient drugs.** Medicaid outpatient drugs already need a response within 24 hours, under section 1927(d)(5) as cited in a state plan [62]. The statute itself could not be read (not verified).
- **Clock before 2026.** The managed care maximum before CMS-0057-F was 14 days, but this was not confirmed on a page (not verified).

**Where Case C overlaps Case A.**

- Medicaid and CHIP FFS are run by states but are Case A impacted payers.
- MA is Case A.
- Only Original Medicare sits outside CMS-0057-F, with its own programs, MACs and esMD.

**What is hard today, and what an agent would do.**

- **Hard today.** Program lists change often: DMEPOS added codes in 2026, and IRF and home health reach new states in 2027 [49][53][54]. Each program has its own timeframe and UTN handling.
- **What an agent would do.**
  - Screen every program bound to the state and date. The prototype already does this.
  - Gather against the LCD and the program's documentation checklist.
  - Submit through esMD X12 278 through a health information handler.
  - Store the UTN for the claim.
- **Where a person stays in the loop.** Every submission, and every response to a non-affirmation.

---

## Part 2: the journey matrix

Legend: **[P]** the prototype covers this today; **[p]** the prototype covers part of it; no mark means not covered.

| Step | Case A: ePA under CMS-0057-F | Case B: payers without ePA | Case C: Medicare and Medicaid directly |
| :-- | :-- | :-- | :-- |
| **1. Check** (is PA needed, what is required) | **Today:** payer PA lists and portals until the payer's CRD service is live [3]. **Automated:** CRD at order-sign through CDS Hooks [5], compared with the client's rule store. **[P]** The rule store answers for UHC MA (`kanini_context/rules/uhc-ma-pa-list.json`), but a CRD call is not built | **Today:** code lists, medical policies, licensed criteria, portal lookups [32][33][35]. **Automated:** the client's rule store, curated from payer documents and kept current. **[p]** The method is proven (`rules_evaluate`); no commercial payer is loaded | **Today:** program code lists, LCDs and billing articles, MAC sites [46]. **Automated:** screen every program bound to the state and date, plus LCD criteria. **[P]** TN and OH LCDs, every Original Medicare program screened (`kanini_context/rules/cms-pa-programs.json`, `mcd-lcd-*.json`) |
| **2. Gather** (documents and answers) | **Today:** staff collect notes and labs; the payer's form. **Automated:** DTR questionnaire prefilled from the chart by CQL [6]; the clinician completes and signs. **[p]** `get_documentation_form` lists what to send from the rules; no DTR | **Today:** staff read policy, collect notes and attachments [26]. **Automated:** extract evidence from the chart against the rule store's documentation lists; show gaps. **[p]** `get_documentation_form`, `not_checked` items, and the agent reading the raw chart (README, E2 tests) | **Today:** LCD documentation, program checklists [48]. **Automated:** same as B, against the LCD and the program checklist. **[p]** LCD criteria tested; `missing_facts` asks for labs |
| **3. Submit** | **Today:** portal, X12 278, fax. **Automated:** PAS `Claim/$submit` [7]; X12 278 only where the payer keeps it [3]. Not covered (the prototype records the decision with `journey_record` but does not submit) | **Today:** portal (most common), X12 278 by clearinghouse, phone, fax [26]. **Automated:** X12 278 by clearinghouse or payer API; a portal or fax package prepared for staff. **[p]** `route` gives the payer's live channels (`kanini_context/db/api.sql`, step 5) | **Today:** MAC portal, esMD, fax, mail [48]. **Automated:** esMD X12 278 through a health information handler [57]. Not covered |
| **4. Response** (approved, denied, pended, more information, partly approved) | **Today:** portal or letter; specific denial reason required from 2026 [3]. **Automated:** PAS ClaimResponse with X12 review decision reason codes [7][25]; subscriptions for pended requests [7]. Not covered (`map_reason_code` exists for CARC and RARC claim codes, not X12 278 review codes) | **Today:** portal message, X12 278 response, fax letter, call. **Automated:** parse X12 278 responses and portal status; route a pend or request for information to gather. Not covered | **Today:** decision letter with UTN [48]. **Automated:** parse the esMD response; store the UTN for the claim. Not covered |
| **5. Follow-up** (deadlines, status, peer-to-peer, appeals) | **Today:** staff watch clocks; peer-to-peer by phone; appeal levels by program [63][64]. **Automated:** clock tracker (72 hours and 7 days [3]; MA Part B drugs 72 and 24 hours [18][19]); `$inquire` status [7]; peer-to-peer brief and appeal drafts for a person to edit. **[p]** `decision_clock` gives the deadline; the decision log records the outcome; no tracker, no appeal support | **Today:** calls and portal checks. **Automated:** tracker under state law (for example Washington's 3 and 1 calendar days [37]) or ERISA [45]; appeal drafts. **[p]** `get_obligations` can return appeal windows when loaded; none loaded | **Today:** MAC redetermination and later levels [63]. **Automated:** UTN validity tracking (120 days [48]); appeal drafts. Not covered |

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
  subgraph RT["Run time: client environment"]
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
```

KANINI Context has no line into the run-time box. The client's rule store is curated in its own pipeline (in the prototype: `curation/checks.py`, `curation/approve.py`, `release/build.py`). Whether KANINI supplies that curation as a service is an open question (Part 4).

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
    A->>P: CRD (CDS Hooks order-sign)
    P-->>A: Coverage information, documentation needed
  end
  A->>A: Compare rule store and CRD answers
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
      Note over S: HUMAN: approve the resubmission
      A->>P: Update the same request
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
    CHK["Requirement check<br/>client rule store first;<br/>CRD where the payer offers it"]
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

The prototype repository names its rule store "Kanini Context". In this document, that store is the client's payer-rule store: the PA agent's own run-time ground truth. It is not the build-time KANINI Context.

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
| Regulation (new) | `CMS-0062-P` (proposed) | Drugs in the PA APIs, NCPDP for pharmacy benefit, FHIR for HIPAA PA transactions, CDex attachments; proposed 1 October 2027; status proposed [11][12] |
| Regulation (new) | `HIPAA-X12-278-ENF-DISCRETION` | Enforcement discretion for all-FHIR PA, 28 February 2024, no end date [9] |
| Regulation (new) | `ONC-HTI-4` and `CMS-PI-MIPS-EPA` | Certification criteria (g)(31) to (g)(33); ePA measure optional in 2027 and mandatory in 2028 [13][15] |
| Regulation (new) | `CMS-MEDICARE-FFS-PA-PROGRAMS` | OPD, DMEPOS, RSNAT, ASC, WISeR, review choice demonstrations, with dates [46] to [54] |
| Regulation (new, state) | `WA-RCW-48.43.830`, `TX-GOLD-CARD` | Washington API and response times [37]; Texas gold carding [38][39] |
| Regulation (fix) | `CA-SB1120` | Replace the secondary source with the CDI guidance [40] |
| Regulation (fix) | `CMS-MA-AI-COVERAGE` | Add the CMS FAQ as primary source [17] and 42 CFR 422.566(d) [20] |
| Standard (update) | `DAVINCI-CRD`, `-DTR`, `-PAS` | Pin versions (CRD 2.2.1, DTR 2.2.0, PAS 2.2.1 current [5][6][7]; 0057-F baseline [3]); add CDS Hooks and `DAVINCI-CDEX` |
| Standard (new) | `NCPDP-SCRIPT-EPA` | ePA transactions; SCRIPT 2023011 required for Part D from 1 January 2028 [41][42] |
| Standard (new) | `X12-278-REVIEW-CODES` | Licence note: X12 copyright [25] |
| Pattern (new) | `PAT-PA-PROVIDER-AGENT` next to `PAT-PA-API` | Provider-side PA agent: rule store check, CRD/DTR/PAS client, channel router with fallbacks, clock tracker, human approval, audit (Parts 3 and 6) |
| Guardrail (new) | `GR-PA-01` | Never automate payer portals against their terms of use [30] |
| Guardrail (new) | `GR-PA-02` | No PA submission or appeal leaves without a named human approval; silence in the rules is never "no PA" |

### Open questions for the Friday meeting

1. **Build time and run time.** Is it confirmed that the deployed PA agent never calls KANINI Context, and that the payer-rule store ships as the client's own run-time data?
2. **Naming.** The prototype repository calls its run-time rule store "Kanini Context". Should it be renamed, for example to "payer-rule store", so the two are not confused?
3. **Who curates the rule store.** Does KANINI curate payer rules as a service (shared release plus client overlay, as the prototype's schema allows), or does each client curate its own? This decides licensing, freshness and liability.
4. **Is KANINI Context only for building?** Can KANINI Context hold run-time-grade rules at all, or only build-time guidance? The `PAT-PA-API` example (ingest the ePA rules so the team knows to implement CRD, DTR and PAS) suggests guidance only.
5. **Who the client is.** Is the target client a provider, an EHR or health IT vendor, or a payer? `PAT-PA-API` serves payers; this document assumes a provider-side agent.
6. **Use case for the pilot.** The current use case is a drug use case, so CMS-0057-F does not cover it. Should the pilot move to a non-drug service, or wait for CMS-0062-P?
7. **Licensed content.** Do clients hold licences for X12 code lists, InterQual or MCG criteria, and CPT descriptors (KANINI Context guardrail `GR-TRM-01`)?
8. **Delivery form.** Which form comes first: CDS Hooks service, SMART app, MCP server, or REST API (Part 6)?
9. **EHR-native ePA.** Some EHR vendors build CRD, DTR and PAS into the EHR and connect payers through their own networks [65]. For a client on such an EHR, should the agent focus on what the EHR does not do: the rule-store cross-check, fallback channels for payers without APIs, clock tracking, and follow-up and appeals?

---

## Part 5: options and recommendation

| | Option 1: Case A, ePA under CMS-0057-F | Option 2: Case B, payers without ePA | Option 3: Case C, Original Medicare and Medicaid FFS |
| :-- | :-- | :-- | :-- |
| **Value** | Regulated channel from 1 January 2027 [3]. Provider demand from HTI-4 certification and the ePA measure (optional 2027, mandatory 2028) [13][15]. Standard interfaces reused across payers | Largest share of commercial volume and the most manual work (portals and fax [26]). Clear pain in Input A | Closed program lists and clear rules. The prototype already screens every program. esMD X12 278 is one national channel [57] |
| **Effort** | High: CRD, DTR and PAS clients, EHR integration, payer onboarding, Inferno testing [1] | High and per payer: rule curation for each payer, clearinghouse integration, state law tracking | Medium: esMD through a health information handler, LCD curation per MAC |
| **Dependencies** | Payer APIs live; EHR support for CDS Hooks and SMART; drugs excluded until CMS-0062-P is final [11] | Clearinghouse contracts; payer documents; licensed criteria | Health information handler onboarding for esMD; MAC jurisdictions |
| **Timing** | Payer APIs due 1 January 2027; real-time approvals pledged for 2027 [16][44] | No federal date; state dates (for example Washington 1 January 2027 [37]) | Programs keep changing (DMEPOS and IRF updates through 2027 [49][54]) |
| **Risks** | Uneven payer readiness; version drift (2.0 versus 2.2) [3][11]; X12 licence for reason codes [25]; EHR vendors offering native ePA through their own payer networks [65], which narrows the room for a separate agent to the steps the EHR does not cover | Portal automation breaches terms [30]; fragmented, fast-changing requirements | Narrow scope of services; volume small next to MA and commercial |

**Recommendation: Option 1, Case A.** Build a provider-side ePA agent on CRD, DTR and PAS. Keep the client's rule store as the check and as the fallback when a payer has no API. Route other payers to X12 278 through a clearinghouse or esMD, with a human approval before every submission.

Reasons:

- The date and the standards are fixed.
- Certification and incentive measures pull providers in from 2027 and 2028.
- The prototype's deterministic check carries over as the cross-check and the fallback.
- The router makes Cases B and C additions of channels, not new products.
- The agent keeps its value on EHRs that already offer native ePA [65]. There it brings the rule-store cross-check, payers without APIs, deadlines and follow-up, rather than repeating CRD, DTR and PAS.

Pilot it on a non-drug service at one MA or Medicaid managed care payer that has a live or sandbox API. Keep the ESA and IV iron use case in the rule store until CMS-0062-P is final.

---

## Part 6: a pluggable ePA agent (design only)

**Goal.** A provider-side agent that plugs into any EHR or application and runs the five steps. It uses ePA where the payer offers it, and other channels where it does not.

### Integration options

| Option | What it exposes | Best for | Notes |
| :-- | :-- | :-- | :-- |
| CDS Hooks service | `order-select`, `order-sign`, `appointment-book` responses as cards and Coverage Information system actions [5] | Check at the point of ordering in any EHR that supports CDS Hooks | The agent acts as a CRD intermediary: it calls the payer's CRD where live, and answers from the rule store otherwise |
| SMART on FHIR app | DTR questionnaire rendering, review screen, submission approval, status view [6] | Gather and approve inside the EHR | Launch with EHR context; reads the chart through the EHR's FHIR API |
| FHIR API backend | PAS-shaped `Claim/$submit` and `$inquire` passthrough; subscriptions [7] | EHRs that already have certified CRD, DTR and PAS clients | The agent adds routing, fallbacks, clocks and audit behind a PAS interface |
| MCP server | Tools: `pa_check`, `pa_documentation`, `pa_prepare_submission`, `pa_submit` (approval-gated), `pa_status`, `pa_followup_draft` | AI applications and assistants | Same contract as the REST API; submission tools need an approval token |
| Plain REST API | The same operations as JSON | Practice management, RCM and scheduling systems | OpenAPI contract; idempotency keys on submission |

### Authentication and authorization

- **EHR launch.** SMART App Launch with OAuth 2.0 and user-level scopes, so actions are taken as the signed-in user [4].
- **System to system.** SMART Backend Services (client credentials with signed JWT) for system-to-system calls.
- **Payers.** Payer connections use each payer's OAuth registration. Clearinghouse and esMD connections use their own credentials, held in the client's secret store.
- **Approval tokens.** Each approval is bound to a user, an order and a content hash. A submission without a valid token is refused.

### Where the rule store and human approval sit

- **Rule store.** It runs inside the client's environment, next to the agent. It is read-only to the agent and updated only by the curation release. Every answer carries the rule reference, edition and source.
- **Human approval.** It sits between gather and submit, and again on every response that needs a choice: partial approval, denial or request for more information. A clinician signs clinical content. Staff approve submission.

### Fallback when a payer has no ePA

The router reads the payer's channels from the rule store's endpoint data. It tries them in order:

1. PAS.
2. X12 278 through a clearinghouse.
3. esMD for Original Medicare.
4. A portal package for staff to submit by hand. The agent never automates the portal against its terms [30].
5. A fax package.

Each channel returns into the same status tracker.

### Audit

The audit record stores, for every step:

- the order reference;
- the rule references and editions;
- what was sent and to whom;
- who approved;
- the clock;
- the response and reason codes.

It is held in the client's environment under the KANINI Context guardrails GR-AUD-01 and GR-PHI-02. No PHI goes to KANINI.

### Testing

- **Standards conformance.** Inferno test kits for CRD, DTR and PAS [1].
- **Answer key.** The prototype's 23 scope tests and its A/B/C comparison, extended to new payers.
- **Adversarial cases.** Contract tests per channel, with synthetic X12 278 and PAS bundles. Failure tests: payer down, clock breached, prompt injection in a note (as in the prototype's E2 tests). Every test uses synthetic data only.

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
  E->>G: CDS Hooks order-sign
  G->>R: rules check (plan, state, code, date)
  G->>P: CRD order-sign
  P-->>G: PA required, questionnaire available
  G-->>E: Card: PA required (payer and rule store agree), launch DTR
  C->>E: Launch DTR app
  E->>G: SMART launch with context
  G->>P: Fetch questionnaire package
  G->>E: Read chart (FHIR)
  G-->>C: Prefilled answers, two gaps
  C->>G: Complete and sign answers
  G-->>S: Draft PAS request for approval
  S->>G: Approve (approval token)
  G->>P: Claim/$submit
  P-->>G: Pended
  G->>P: Subscribe to updates
  G->>G: Start clock (7 calendar days standard)
  P-->>G: Notification: request for more information
  G-->>C: Items requested, drafted from chart
  C->>G: Confirm items
  S->>G: Approve update
  G->>P: Claim/$submit (update)
  P-->>G: Approved, authorization number, dates
  G-->>E: Write authorization to the order
  G->>G: Audit entries for every step
```

---

## Corrections to the inputs

| Input | Statement | Finding |
| :-- | :-- | :-- |
| Input A, section 3 | The CMS-0057-F timeframes "may not be applicable" to MA, Medicaid, CHIP | Not correct. MA, Medicaid and CHIP FFS, Medicaid managed care and CHIP managed care are impacted payers, and their timeframes are in 42 CFR 422.568, 422.572, 440.230, 438.210 and 457.495 [3][18][19][21][22][23]. Only QHP issuers on the FFEs are excluded from the timeframes [3]. Drugs are excluded for all [3] |
| Input A, section 3 | "As of November 2026" the rule sets 7 days and 72 hours | Correct, from 1 January 2026 [3] |
| Input B | 42 CFR 422.566(d) review "by a physician" | Partly. The text says "a physician or other appropriate health care professional" [20] |
| Input B | MA Part B drugs 72 hours, not extendable; expedited 24 hours; missed deadline is an adverse determination | Confirmed [18][19] |
| Input B | X12 278 review decision reason codes are maintained and copyrighted by X12 | Confirmed [25] |
| Input B | CMS FAQ on algorithms, February 2024 | Confirmed; primary source found [17] |
| Input B | UHC Medicare Part B step therapy policy | Confirmed: Policy IAP.001.32, effective 1 January 2027, for most UHC MA plans [36]. The prototype holds IAP.001.30 (`kanini_context/sources/manifest.json`) |
| Input B | Original Medicare programs in the manifest | Confirmed against CMS pages [46] to [54] |
| Earlier figure | OPD and DMEPOS standard review "10 business days" | Out of date. 7 calendar days since 1 January 2025; expedited 2 business days [47][49] |

## Not verified

- **Step 0 link.** The athenahealth blog page returned HTTP 403 to automated access. It was read from a printed copy supplied on 30 November 2026 [65]. That copy has two gaps at page breaks (`link_notes.md`). Its figures (survey share, network size) are the vendor's and were not checked.
- **eCFR and the Federal Register.** These redirected automated requests to a block page. CFR text was read from Cornell LII [18] to [23] and from the GovInfo annual edition [45]. No workaround was used.
- **Original Medicare timeframes.** Decision timeframes for the ASC demonstration, WISeR, and the home health and IRF review choice demonstrations.
- **Original Medicare FHIR API.** No production FHIR PA API for Original Medicare (DRLS is a prototype [58]).
- **Payer counts.** The number of payers with a live Prior Authorization API today.
- **Medicaid and commercial appeals.** The Medicaid managed care 14-day maximum before 2026; Medicaid fair hearing changes; the section 1927(d)(5) statute text; ACA external review under 45 CFR 147.136.
- **State laws.** The Illinois Prior Authorization Reform Act (site returned an error); the California SB 1120 effective date; West Virginia, Michigan and Louisiana laws (not checked).
- **CAQH 2024 split.** The partial and manual split (43 and 22 percent) was read from extracted chart labels and needs a visual check. Only the fully electronic share is used above.
- **CMS-0062-P and X12 278.** Whether CMS-0062-P would replace X12 278 or sit beside it. The CMS fact sheet does not say.
- **CMS-0062-P status.** Whether it has been finalized after 8 October 2026.
- **Commercial vendors and criteria.** Carelon's PA role (own page returned 404); Cigna's and Aetna's use of MCG.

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

Prepared by NANDHU S K
