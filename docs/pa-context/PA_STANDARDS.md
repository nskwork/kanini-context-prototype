# Electronic prior authorization today: standards and rules

Status as of 9 December 2026. Prepared by NANDHU S K.

This document describes the electronic standards and the federal and state rules that shape how a prior authorization (PA) request travels today, and which rule changes are already scheduled or only proposed. It is the technical companion to `PA_OVERVIEW.md`, which describes the PA process itself. It describes current practice and published rules only, and makes no design proposals. Every rule below is labelled as in force, final but not yet in effect, or proposed.

How to read it:

- A number in square brackets, such as [1], points to a source in the list at the end (section 13).
- "KANINI analysis" marks a conclusion that KANINI Software Solutions drew from the sources; "partly verified" marks a point the sources support only in part.
- Terms such as X12 278 or CRD are explained in section 2.

## Contents

- [1. Summary](#1-summary)
- [2. Terms used](#2-terms-used)
- [3. The federal rule for ePA payers (CMS-0057-F)](#3-the-federal-rule-for-epa-payers-cms-0057-f)
- [4. The FHIR PA API: CRD, DTR and PAS](#4-the-fhir-pa-api-crd-dtr-and-pas)
- [5. X12 278 and X12 275](#5-x12-278-and-x12-275)
- [6. Original Medicare: esMD and the FHIR pilots](#6-original-medicare-esmd-and-the-fhir-pilots)
- [7. Pharmacy drugs: NCPDP SCRIPT ePA](#7-pharmacy-drugs-ncpdp-script-epa)
- [8. EHR certification and provider incentives](#8-ehr-certification-and-provider-incentives)
- [9. Rules proposed but not final](#9-rules-proposed-but-not-final)
- [10. State laws](#10-state-laws)
- [11. Adoption today](#11-adoption-today)
- [12. Not verified](#12-not-verified)
- [13. Sources](#13-sources)

---

## 1. Summary

- **Two electronic standards carry medical PA requests today.** X12 278 is the HIPAA standard, sent through a clearinghouse or, for Original Medicare, through esMD. FHIR, through the HL7 Da Vinci guides CRD, DTR and PAS, is the standard for the Prior Authorization API that the federal rule requires from 1 January 2027 [2][3].
- **The federal rule (CMS-0057-F) covers only some payers and no drugs.** It applies to Medicare Advantage, Medicaid and CHIP (fee-for-service and managed care) and exchange plans on the federal marketplace. It does not apply to Original Medicare, to employer and other private plans, or to PA for drugs [4][3].
- **CMS requires the API but only recommends the three Da Vinci guides** [1]. A proposed rule, CMS-0062-P, would make them required and adopt FHIR in place of X12 278 for PA under HIPAA. It is still proposed [5][6].
- **Pharmacy drugs use a different standard,** NCPDP SCRIPT ePA, which Medicare Part D plans must support [7].
- **Original Medicare is outside the federal ePA rule.** Its PA programs take requests through esMD (X12 278), fax, mail or the contractor's portal. Its FHIR services are a prototype and a pilot [8][9][10].
- **States add their own rules** for the plans they regulate: response times, PA APIs, gold carding and limits on automated decisions [11][12][13].

## 2. Terms used

| Term | Meaning |
| :-- | :-- |
| PA | Prior authorization: the payer's approval, before a service, that it will pay |
| ePA payers | The payers covered by CMS-0057-F: Medicare Advantage organizations, state Medicaid and CHIP fee-for-service programs, Medicaid managed care plans, CHIP managed care entities, and qualified health plan (QHP) issuers on the federally facilitated exchanges (FFEs) |
| Original Medicare | Medicare run by the federal government through regional contractors (MACs), not by a private plan |
| HIPAA transaction standard | The electronic format that health plans and providers must use for a given transaction under HIPAA. For PA it is X12 278 |
| X12 278, X12 275 | X12 278 is the standard electronic PA request and response. X12 275 carries attachments (documents) and is linked to the 278 by a control number |
| X12 270/271 | The standard electronic eligibility check: the 270 asks whether coverage is active, and the 271 answers |
| Clearinghouse | A company that routes electronic transactions between providers and payers |
| FHIR | Fast Healthcare Interoperability Resources: the HL7 standard for exchanging health data through web APIs |
| HL7 Da Vinci | The HL7 project that wrote the guides for PA in FHIR |
| CRD | Coverage Requirements Discovery: the EHR asks the payer, while the order is placed, whether PA is needed and what documentation is required |
| DTR | Documentation Templates and Rules: the payer's questionnaire, filled in from the chart and completed by the clinician |
| PAS | Prior Authorization Support: the PA request and the payer's decision, sent through FHIR |
| CDex | Clinical Data Exchange: the Da Vinci guide used to send documents the payer asks for |
| HRex | Health Record Exchange: the Da Vinci guide with shared rules, including how payers publish their API addresses and which security methods apply |
| CDS Hooks | A standard by which an EHR calls an outside service at set points in the clinician's work, such as signing an order |
| SMART on FHIR | A standard way to launch an app inside an EHR and give it access to the chart |
| esMD | Electronic Submission of Medical Documentation: the CMS gateway that takes PA requests and documents for Original Medicare |
| Health information handler | A company connected to esMD that sends requests and documents on behalf of providers |
| UTN | Unique tracking number on an Original Medicare PA decision; it goes on the claim |
| NCPDP SCRIPT | The standard for electronic prescriptions, which includes the ePA transactions for pharmacy drugs |
| HTI-4 | The federal health IT rule that added ePA certification criteria for EHRs |
| MAC | Medicare administrative contractor: a company that processes claims and PA for Original Medicare in a region |
| CHIP | Children's Health Insurance Program |
| ERISA | The federal law for employer benefit plans; self-funded employer plans fall under it rather than state insurance law |
| QHP, FFE, SHOP | Qualified health plan; federally facilitated exchange (the federal marketplace); the Small Business Health Options Program exchange for small employers |
| Rating period | The contract year between a state and a Medicaid or CHIP managed care plan |
| NPI | National Provider Identifier: the 10-digit number for each clinician and facility |
| USCDI, US Core | The federal core data set for health data exchange, and the FHIR guide that defines it for US use |
| CQL | Clinical Quality Language: the logic language DTR uses to fill questionnaires from the chart |
| LOINC | A standard code system for lab tests and clinical documents |
| CDA, XDR, SOAP | An older HL7 document format; a document-exchange method; the older web-service protocol esMD also supports |
| CAQH CORE | Industry operating rules for electronic transactions, including how systems connect |
| OAuth, mutual TLS, UDAP, SMART Backend Services | Methods by which one computer system proves its identity to another and gets access without a person signing in |
| Formulary and Benefit, Real-Time Prescription Benefit | NCPDP standards that tell the prescriber which drugs a plan covers and what the patient would pay |
| Base EHR, MIPS, CY | The core functions every certified EHR must have; Medicare's Merit-based Incentive Payment System for clinicians; calendar year |
| Organization determination | A Medicare Advantage plan's coverage decision, which can be appealed |
| WISeR, review choice, surgery center demonstration | Original Medicare programs that add PA or review for listed services in some states |
| Gold carding | A rule that exempts a clinician with a high approval rate from PA |
| Impacted payer | The rule's own name for an ePA payer |
| Proposed rule | A rule published for comment that is not law until a final rule is issued |

## 3. The federal rule for ePA payers (CMS-0057-F)

**Who it covers.** Medicare Advantage organizations, state Medicaid and CHIP fee-for-service programs, Medicaid managed care plans, CHIP managed care entities, and QHP issuers on the FFEs [4]. Original Medicare is not covered: CMS states that "Medicare FFS is not an impacted payer" [3]. QHP issuers on the FFEs are left out of the decision time limits only [4]. None of the rule's policies apply to PA for drugs [4].

**What it requires, and from when.**

| Requirement | Date | Status |
| :-- | :-- | :-- |
| Decide expedited requests within 72 hours and standard requests within 7 calendar days (not QHP issuers on the FFEs) | 1 January 2026 for Medicare Advantage and Medicaid and CHIP fee-for-service; the rating period starting on or after 1 January 2026 for Medicaid and CHIP managed care [4][3] | In force |
| Give a specific reason for every denial, through any channel (portal, fax, email, mail or phone) | 2026, on the same schedule; the plan year for QHP issuers on the FFEs [4][3] | In force |
| Publicly report PA metrics | First report by 31 March 2026 [4] | In force |
| Prior Authorization API, Provider Access API, Payer-to-Payer API, and PA data in the Patient Access API | 1 January 2027 for Medicare Advantage and Medicaid and CHIP fee-for-service; the rating period starting on or after 1 January 2027 for Medicaid and CHIP managed care; the plan year starting on or after 1 January 2027 for QHP issuers on the FFEs [3] | Final, not yet in effect |

**The same time limits in each program's regulation.**

- **Medicare Advantage:** 42 CFR 422.568(b)(1) and 422.572(a). Both may be extended by up to 14 calendar days if the enrollee asks, if the plan needs information from a non-contract provider, or in extraordinary circumstances, with written notice [14][15].
- **Medicaid fee-for-service:** 42 CFR 440.230(e)(1), "unless a shorter minimum timeframe is established under State law", extendable by up to 14 days [16].
- **Medicaid managed care:** 42 CFR 438.210(d), extendable by up to 14 days [17].
- **CHIP fee-for-service:** 42 CFR 457.495(d), which also allows an extension of up to 14 days or the state's own PA time law [18]. CHIP managed care follows the managed care rules.

**Part B drugs in Medicare Advantage** have shorter limits: 72 hours for a standard request, which may not be extended, and 24 hours for an expedited one. A decision not made in time is itself a denial that can be appealed [14][15].

**What the Prior Authorization API must do.** List the covered items and services, identify the documentation required, take a PA request and return a response, and say whether the payer approves (and until when), denies (with a specific reason) or needs more information [4].

**Provider Access API.** From 1 January 2027, in-network providers to whom the payer attributes the patient can also see a patient's PA status and decision dates for items and services (not drugs) through this API, unless the patient opts out [19][20].

**What the rule does not change.** The decision time limits are met in the payer's own operations, not by the API (KANINI analysis). CMS did not require real-time decisions. It said that "incorporating a level of automation" could improve processing times, and that some requests "will continue to necessitate review and evaluation by clinical staff" [3]. In Medicare Advantage, a denial on medical necessity must be reviewed by a physician or other appropriate health care professional before it is issued [21]. CMS's February 2024 guidance says Medicare Advantage plans may use algorithms to assist, but a coverage decision must rest on the individual patient's circumstances [22].

## 4. The FHIR PA API: CRD, DTR and PAS

CMS requires USCDI, FHIR, US Core and SMART App Launch for the API, and recommends, but does not require, the three Da Vinci guides [1]. Where the payer and the EHR both use them, the request runs as follows.

```mermaid
flowchart LR
    subgraph EHR["Provider's EHR"]
        direction TB
        O["Clinician selects<br/>or signs an order"]
        Q["DTR: the payer's<br/>questionnaire, filled in<br/>from the chart; the<br/>clinician completes it"]
        B["PAS: the request<br/>bundle is built"]
        R["Decision shown;<br/>more documents sent<br/>if asked (CDex)"]
    end
    subgraph PAY["Payer"]
        direction TB
        C["CRD service:<br/>PA needed? which<br/>documents?"]
        D["DTR: questionnaire<br/>and its logic (CQL)"]
        S["PAS service:<br/>Claim/$submit"]
        X["Decision: approved,<br/>denied or pended;<br/>a subscription sends<br/>the final answer"]
    end
    O -- "CDS Hooks call" --> C
    C -- "Card: PA needed,<br/>or already satisfied" --> Q
    D -- "Questionnaire" --> Q
    Q --> B
    B -- "FHIR bundle" --> S
    S --> X
    X -- "ClaimResponse or<br/>notification" --> R
    classDef payer fill:#0072B4,color:#fff,stroke:#0072B4
    class C,D,S,X payer
```

In the diagram, blue boxes are the payer side.

| Guide | What it does | How it reaches the EHR | Current version |
| :-- | :-- | :-- | :-- |
| CRD | While an order is placed, the EHR asks the payer whether coverage applies, whether PA is needed and what documentation is required | CDS Hooks, with six hooks: appointment-book, encounter-start, encounter-discharge, order-dispatch, order-select and order-sign. EHRs must support order-sign for the order types they support [23] | 2.2.1, published 27 March 2026 [23] |
| DTR | The payer supplies FHIR questionnaires with CQL logic. The EHR fills in what it can from the chart, and the clinician completes the rest | A SMART on FHIR app, or the same function built into the EHR [24] | 2.2.0, published 27 March 2026 [24] |
| PAS | Sends the request as a FHIR bundle and returns the decision | The FHIR operation `Claim/$submit` for requests, changes and cancellations. Subscriptions are required for pended answers. `Claim/$inquire` is for checking status by hand and should not be used to poll for a final answer [25] | 2.2.1, published 27 March 2026 [25] |

**What the PAS request contains.** A bundle whose first entry is a Claim marked as a preauthorization. The bundle must also hold every resource the Claim refers to and any supporting information, and the Claim must point to each supporting-information resource [25]. Files that are not FHIR data, such as PDF, CDA or image files, go in as document references, and the completed DTR questionnaire can be included [25][26][27].

**When the payer asks for more.** The pended answer names the documents wanted, by X12 attachment code or LOINC code, or with LOINC 102089-0 for a payer questionnaire. A separate task is created for each kind of request (X12 attachment code, LOINC code or questionnaire), and the provider sends the material with the CDex operation `$submit-attachment` to the address in the task [28][29][30]. The Claim `$submit` operation is used to cancel or change a request, or to add items and supporting information the provider chooses to send; requests from the payer for more information are answered through CDex [25][28].

**A "satisfied" answer.** CRD can answer that PA is already satisfied and give an authorization number. The extension carries the code and the authorization number [31]; that no separate PAS request is then needed is KANINI analysis.

**Finding the payer's API.** A payer can publish the addresses of its CRD, DTR and PAS services at a `.well-known/davinci-configuration` address, which can be returned in the X12 271 eligibility response [32].

**Security.** HRex lists SMART App Launch, mutual TLS, the HL7 UDAP security guide and SMART Backend Services as the options for connecting systems [33]. PAS servers should support server-to-server OAuth [34]. In a CRD call, the EHR passes the address of its FHIR server and an access token, or sends data in advance, so the payer's service can read what it needs. The provider decides what may be shared, including patient restrictions [35][36][37]. CRD services must answer within 5 seconds for most hooks, 90 percent of the time [36].

**Review decision reason codes.** PAS carries the X12 review decision reason codes, for approved, denied or pended items, in the reason code part of its `reviewAction` extension, with a required binding to the X12 code list [38]. Section 5 lists the codes.

**Versions in use.**

- CMS-0057-F recommended CRD 2.0.1, DTR 2.0.0 and PAS 2.0.1, and lets payers voluntarily use updated versions if certain conditions are met [3].
- HTI-4 (August 2025) adopted version 2.0.1 of all three for EHR certification [39].
- 45 CFR 170.215 now lists CRD 2.2.1, DTR 2.2.0 and PAS 2.2.1, from a final rule published on 4 August 2026 and effective 1 October 2026. That rule finalized only the health IT standards part of CMS-0062-P [40][41].

Payers and EHRs can therefore be on different versions at the same time.

## 5. X12 278 and X12 275

**The HIPAA standard.** HIPAA names X12 278 as the standard for the referral certification and authorization transaction. PAS was designed so that an intermediary can convert it to and from X12 278 [2].

**Enforcement discretion for FHIR.** On 28 February 2024, CMS said it will take no HIPAA enforcement action against covered entities that use FHIR for PA without X12 278. The letter states no end date [42][43]. Covered entities may also keep using X12 278 alone [4].

**How documents travel with a 278.** The 278 request carries a PWK segment for each attachment: PWK02 = EL (electronic) and PWK06 holds the attachment control number. The documents travel in an X12 275 whose TRN02 equals the 278's PWK06 [44].

**How a decision is coded.** In the X12 278 response, HCR01 is the action (A3 means not certified) and HCR03 is the review decision reason, from X12 code list 886 [44][45]. Selected codes from X12 code list 886:

| Code | X12 code list 886 text (HCR03) |
| :-- | :-- |
| 0F | "Not Medically Necessary" [46] |
| 0G | "Level of Care Not Appropriate" [46] |
| 0M | "Non-covered Service" [46] |
| 0N | "No Prior Approval" [46] |
| 0P | "Requested Information Not Received"; it replaced the former code 90 [46][47] |
| 0R | "Service Inconsistent with Diagnosis" [46] |
| 0T | "Experimental Service or Procedure" [46] |
| 0U | "Additional Patient Information required" [46] |
| 35 | "The documentation submitted is not legible." (from 1 March 2022) [45] |
| 36 | "Signed documentation is required to support medical necessity." (from 1 March 2022) [45] |
| 44 | "Documentation of conservative treatment failure is required." (from 1 March 2022) [45] |

X12 code list 886 can be read in public, but X12 claims copyright on it, so documents quote only the codes they need and link to X12 [45]. Reject reasons are a different element, AAA03, used when a request fails validation, and some numbers mean something else there. In the CMS esMD guide, AAA03 code 35 is "Out of Network" and 44 is "Invalid/Missing Provider Name" [44][48].

**Attachments rule.** In December 2022 CMS proposed attachment standards for both claims and PA (CMS-0053-P) [49]. The final rule, CMS-0053-F (24 March 2026, effective 26 May 2026), adopted attachment standards for claims only. It says CMS is "not adopting an attachments standard for prior authorization at this time" [50]. For PA, documents therefore still travel as described above.

## 6. Original Medicare: esMD and the FHIR pilots

**Channels.** Every Original Medicare PA and pre-claim review program whose guide was read takes requests by mail, fax, esMD or the contractor's portal (the probationary equipment FAQ does not say how requests are sent [51]); for example, the hospital outpatient program [8], equipment [52] and scheduled ambulance [53]. WISeR requests can also go to the model participant directly [54]. esMD is the electronic alternative to mail and fax for PA requests and documents in the outpatient, repetitive ambulance, home health review choice and equipment programs [55]. None of these program guides lists FHIR as a channel [8][52][53][54][56][57].

**X12 278 through esMD.** esMD accepts X12 278 requests from health information handlers over CAQH CORE connectivity [44]. The request is matched to its documents by attachment control number and NPI. Documents come in an X12 275, or by XDR on the SOAP path. On success the request is pended with code 0U. After 2 business days without documents a warning is sent (0P), and after 4 business days the request is cancelled (0P) [44].

**Decisions.** The decision letter carries a UTN, which must be on the claim [8]. How long it lasts depends on the program: 120 days for the outpatient program, the surgery center demonstration and WISeR; 60 days for probationary equipment PA; one UTN for each 30-day billing period in home health [8][56][54][51][57].

**FHIR for Original Medicare.** CMS is building a prototype Documentation Requirement Lookup Service (DRLS) using CRD and DTR with pilot participants [9], and invites providers to pilot its PCG-FHIR server for PA requests through esMD [10]. Original Medicare is not an ePA payer, and no production FHIR PA API for it was found.

**Test environments.** esMD has a validation environment for health information handlers and a test environment for its FHIR API. These and the public FHIR test kits are listed in `PA_OVERVIEW.md`, section 9.

## 7. Pharmacy drugs: NCPDP SCRIPT ePA

- **Transactions.** Drugs under the pharmacy benefit use NCPDP SCRIPT ePA transactions, such as PAInitiationRequest, PARequest, PAResponse and PAAppealRequest, exchanged between the prescriber's EHR and the drug plan [7].
- **Medicare Part D.** Part D sponsors have had to use SCRIPT (version 2017071) for ePA since 1 January 2022, under a final rule of 31 December 2020 [58], and must use SCRIPT version 2023011 alone from 1 January 2028 [7][59].
- **EHRs.** HTI-4 requires NCPDP SCRIPT ePA transactions for e-prescribing certification [60].
- **Medicaid outpatient drugs.** Section 1927(d)(5) of the Social Security Act requires an answer by telephone or other telecommunication device within 24 hours of a PA request, and at least a 72-hour supply in an emergency [61][62].
- **Drugs given in a clinic** (for example infused drugs) are billed under the medical benefit and go through the medical PA channels, not SCRIPT. CMS-0057-F does not cover PA for any drugs [4].

## 8. EHR certification and provider incentives

- **HTI-4,** in effect from 1 October 2025, added certification criteria for the provider side of CRD (g)(31), DTR (g)(32) and PAS (g)(33), with workflow triggers (j)(20) and subscriptions (j)(21) [60]. It also adds a Real-Time Prescription Benefit criterion, (b)(4), to the Base EHR definition from 1 January 2028 [60].
- **Hospitals:** the CMS ePA measure is an optional bonus measure for CY 2027 and required from CY 2028 [63][64].
- **MIPS clinicians:** the ePA measure is optional, with 10 bonus points, in CY 2027, needing at least one module certified to (g)(31) to (g)(33), and required from CY 2028, needing all three [64]. The CY 2027 Physician Fee Schedule final rule adds an Electronic Prior Authorization for Prescription Drugs measure, required from the CY 2028 performance period [65][66].

## 9. Rules proposed but not final

**CMS-0062-P,** released 10 April 2026, comment period closed 15 June 2026. CMS's page still describes it as a proposed rule [67][6]. Only its health IT standards part has been finalized (section 4) [41]. It proposes:

- drugs under the medical benefit in the PA APIs [67];
- NCPDP SCRIPT, Formulary and Benefit, and Real-Time Prescription Benefit standards for pharmacy drugs at Medicaid, CHIP and QHP issuers on the FFEs [67][5];
- decision times for drugs: in Medicaid fee-for-service, Medicaid managed care and CHIP managed care, within 24 hours, in line with existing time limits; in CHIP fee-for-service, within 24 hours for prescription drugs with federal matching funds; for QHP issuers on the FFEs, 72 hours standard and 24 hours expedited [67][5];
- 7-day and 72-hour decision times for non-drug requests at QHP issuers on the FFEs [67];
- making CRD, DTR and PAS required for ePA payers, not only recommended [5];
- adopting FHIR with CRD, DTR and PAS "in place of" X12 278 as the HIPAA standard for dental, professional and institutional PA (not retail pharmacy), FHIR in place of X12 270/271 for eligibility checks tied to PA, and CDex for attachments. Covered entities would have 24 months after the effective date of a final rule, or 36 months for small health plans [5]. Because HIPAA standards bind all covered entities, this would reach commercial plans too (KANINI analysis);
- adding small-group QHP issuers on the federal SHOP exchanges as ePA payers, and requiring ePA payers to report their API addresses to CMS for central publication [5];
- most provisions from 1 October 2027 [67].

**CY 2028 Medicare Advantage and Part D proposed rule (released 20 November 2026).** It would require Medicare Advantage plans to write into their contracts that in-network providers submit PA requests through the plan's FHIR Prior Authorization API, beginning 1 January 2028, and would require plans to check each year that providers can use it [68][69].

**Already final for Medicare Advantage.** The CY 2026 final rule (CMS-4208-F) made decisions during a stay (concurrent review) appealable organization determinations, required notice to providers, and barred plans from reopening an approved inpatient admission except for obvious error or fraud [70].

## 10. State laws

State laws apply to the plans each state regulates, not to self-funded employer plans under ERISA. Three examples:

| State | What it requires | Dates |
| :-- | :-- | :-- |
| Washington (RCW 48.43.830; WAC 284-43-2050) | A PA API consistent with the CMS rules for medical services, enforced even if the federal rules are delayed, and an interoperable electronic process or API for prescription drug PA. Decisions on electronic requests within 3 calendar days, excluding holidays, or 1 calendar day if expedited; on other requests within 5 and 2 calendar days [11][71] | API and drug process from 1 January 2027 [11][71] |
| Texas (HB 3459, 2021; HB 3812, 2025) | Gold carding: a physician whose PA requests were approved at least 90 percent of the time is exempt. HB 3812 lengthened the evaluation period from six months to one year. Medicaid and CHIP plans are not included [12][72]. Texas also requires state-regulated plans, and its Medicaid and CHIP plans, to accept one standard PA request form for health care services, sent by fax or mail [73][74] | HB 3812 effective 1 September 2025 [72] |
| California (SB 1120, 2024) | AI tools used in utilization review may not supplant provider decision making; medical necessity decisions are made only by a licensed physician or licensed health care professional [13][75] | 1 January 2025 [75] |

**Gold carding elsewhere.** Arkansas (from 1 January 2024) and West Virginia (in its HMO article, with an average of 30 procedures a year) use a 90 percent approval threshold [76][77]. Wyoming, from 1 January 2026, exempts a provider for 12 months, excluding pharmacy and prescription drugs, when at least 90 percent of requests for a service were approved and at least five were made in the past 12 months [78][79]. Louisiana leaves gold carding to the issuer, excluding pharmacy, and Michigan has programs developed with participating providers [80][81]. Vermont bars PA for items and services ordered by a primary care provider, except prescription drugs and out-of-network care, from 1 January 2025; a 2025 amendment limits this to providers contracted and enrolled with the plan as primary care providers, applied by 1 January 2026 [82][83][84].

## 11. Adoption today

- **How PA is sent.** The CAQH Index groups PA into three modes: fully electronic (X12 278), partly electronic (web portals and automated phone menus) and fully manual (phone, mail, fax, email) [85]. In the 2024 Index (2023 data), medical plans received 35 percent fully electronic, 43 percent partly electronic and 22 percent fully manual [85]. The fully electronic share was 31 percent in the 2023 Index, 35 percent in the 2024 Index and 40 percent in the 2025 Index [85][86].
- **Cost and time.** The 2024 Index puts the industry cost per PA at $16.29 manual, $8.98 partly electronic and $5.43 fully electronic, and staff time at 24 minutes by phone, fax or email against 16 minutes on a portal [85].
- **FHIR readiness.** In the 2025 CAQH Index, 63 percent of medical plans were still developing their FHIR PA APIs and 20 percent of providers had begun implementation [86][87]. A WEDI survey fielded in February 2026 found 10 percent of payers had not started the API work, down from 33 percent in October 2025 (a quote on the same page gives 43 percent); 47 percent of responding providers said they were somewhat or very likely to meet the 1 January 2027 date, down from 69 percent in an earlier survey [88].
- **Industry pledge.** In June 2025, signing plans pledged to standardize ePA on FHIR, reduce the services under PA, answer at least 80 percent of electronic PA approvals (with all needed clinical documentation) in real time in 2027, and have medical professionals review clinical denials [64][89]. The pledge covers commercial coverage as well as Medicare Advantage and Medicaid managed care, and is not law [89].
- **No official count of live APIs.** No CMS source found counts payers with a live PA API. CMS-0062-P's proposed address reporting would create one [5].

## 12. Not verified

- **California SB 1120:** the insurance department guidance confirms the Insurance Code change. The Health and Safety Code change and the 1 January 2025 date rest on the State Senate press release because the bill text itself could not be read [13][75].
- **West Virginia:** sections outside the HMO article could not be reached.
- **Regulation text** was read from Cornell LII and GovInfo editions rather than eCFR or the Federal Register website.

## 13. Sources

Each source was read for this document or for the research it draws on. Web pages were read between 30 November and 9 December 2026.

1. CMS, Prior Authorization API workflow (PDF). https://www.cms.gov/files/document/prior-authorization-api-workflow-cms-0057-f.pdf
2. HL7, Da Vinci PAS 2.2.1, home page (HIPAA and X12 278). https://hl7.org/fhir/us/davinci-pas/2.2.1/en/index.html
3. CMS, CMS-0057-F final rule text (PDF). https://www.cms.gov/files/document/cms-0057-f.pdf
4. CMS, CMS-0057-F fact sheet (PDF, 17 January 2024). https://www.cms.gov/files/document/fact-sheet-cms-interoperability-and-prior-authorization-final-rule-cms-0057-f.pdf
5. Federal Register via GovInfo, CMS-0062-P proposed rule, 91 FR 19890 (14 April 2026). https://www.govinfo.gov/content/pkg/FR-2026-04-14/html/2026-07205.htm
6. CMS, CMS-0062-P policy page (last modified 8 October 2026). https://www.cms.gov/priorities/burden-reduction/overview/interoperability/policies-regulations/cms-interoperability-standards-prior-authorization-drugs-proposed-rule-cms-0062-p
7. Federal Register via GovInfo, 17 June 2024, Medicare Part D standards rule (NCPDP SCRIPT 2023011). https://www.govinfo.gov/content/pkg/FR-2024-06-17/html/2024-12842.htm
8. CMS, OPD prior authorization FAQ (PDF, 14 November 2024). https://www.cms.gov/files/document/opd-frequently-asked-questions.pdf
9. CMS, Documentation Requirement Lookup Service initiative. https://www.cms.gov/data-research/monitoring-programs/medicare-fee-service-compliance-programs/documentation-requirement-lookup-service-initiative
10. CMS, Provider Compliance Group FHIR (PCG-FHIR) server for esMD. https://www.cms.gov/data-research/computer-data-systems/electronic-submission-medical-documentation-esmd/provider-compliance-group-fast-healthcare-interoperability-resources-pcg-fhir
11. Washington State Legislature, RCW 48.43.830. https://app.leg.wa.gov/rcw/default.aspx?cite=48.43.830
12. Texas Department of Insurance, Preauthorization exemptions (HB 3459). https://tdi.texas.gov/health/hb3459.html
13. California Department of Insurance, SB 1120 guidance on AI in utilization management (5 May 2025). https://www.insurance.ca.gov/0250-insurers/0500-legal-info/0200-regulations/HealthGuidance/upload/SB-1120-1-Guidance-Use-of-Artificial-Intelligence-Algorithms-and-Other-Software-Tools-in-Utilization-Management.pdf
14. 42 CFR 422.568 (LII). https://www.law.cornell.edu/cfr/text/42/422.568
15. 42 CFR 422.572 (LII). https://www.law.cornell.edu/cfr/text/42/422.572
16. 42 CFR 440.230 (LII). https://www.law.cornell.edu/cfr/text/42/440.230
17. 42 CFR 438.210 (LII). https://www.law.cornell.edu/cfr/text/42/438.210
18. 42 CFR 457.495 (LII). https://www.law.cornell.edu/cfr/text/42/457.495
19. 42 CFR 422.119 (LII). https://www.law.cornell.edu/cfr/text/42/422.119
20. 42 CFR 422.121 (LII). https://www.law.cornell.edu/cfr/text/42/422.121
21. 42 CFR 422.566 (LII). https://www.law.cornell.edu/cfr/text/42/422.566
22. CMS, HPMS memo: FAQs on coverage criteria and utilization management requirements in CMS-4201-F (6 February 2024). https://www.cms.gov/files/document/hpms-memo-faq-coverage-criteria-and-utilization-management-020604pdf.pdf
23. HL7, Da Vinci CRD 2.2.1, hooks; version list. https://hl7.org/fhir/us/davinci-crd/2.2.1/en/hooks.html and https://hl7.org/fhir/us/davinci-crd/package-list.json
24. HL7, Da Vinci DTR 2.2.0; version list. https://hl7.org/fhir/us/davinci-dtr/2.2.0/en/index.html and https://hl7.org/fhir/us/davinci-dtr/package-list.json
25. HL7, Da Vinci PAS 2.2.1, specification; version list. https://hl7.org/fhir/us/davinci-pas/2.2.1/en/specification.html and https://hl7.org/fhir/us/davinci-pas/package-list.json
26. HL7, Da Vinci PAS, request Bundle profile. https://hl7.org/fhir/us/davinci-pas/en/StructureDefinition-profile-pas-request-bundle.html
27. HL7, Da Vinci PAS, Claim profile. https://hl7.org/fhir/us/davinci-pas/en/StructureDefinition-profile-claim.html
28. HL7, Da Vinci PAS, Request for Additional Information. https://hl7.org/fhir/us/davinci-pas/en/additionalinfo.html
29. HL7, Da Vinci CDex 2.1.0, Using CDex Attachments with Da Vinci PAS. https://hl7.org/fhir/us/davinci-cdex/burden-reduction.html
30. HL7, Da Vinci CDex 2.1.0, Sending Attachments. https://hl7.org/fhir/us/davinci-cdex/sending-attachments.html
31. HL7, Da Vinci CRD 2.2.1, coverage information extension. https://hl7.org/fhir/us/davinci-crd/2.2.1/en/StructureDefinition-ext-coverage-information.html
32. HL7, Da Vinci HRex 1.2.0, endpoint discovery. https://hl7.org/fhir/us/davinci-hrex/1.2.0/en/endpoint-discovery.html
33. HL7, Da Vinci HRex 1.2.0, security. https://hl7.org/fhir/us/davinci-hrex/1.2.0/en/security.html
34. HL7, Da Vinci PAS 2.2.1, privacy and security. https://hl7.org/fhir/us/davinci-pas/2.2.1/en/privacy.html
35. HL7, CDS Hooks 2.0. https://cds-hooks.hl7.org/2.0/
36. HL7, Da Vinci CRD 2.2.1, foundation. https://hl7.org/fhir/us/davinci-crd/2.2.1/en/foundation.html
37. HL7, Da Vinci CRD 2.2.1, security. https://hl7.org/fhir/us/davinci-crd/2.2.1/en/security.html
38. HL7, Da Vinci PAS, reviewAction extension. https://hl7.org/fhir/us/davinci-pas/en/StructureDefinition-extension-reviewAction.html
39. Federal Register via GovInfo, HTI-4 final rule, 90 FR 36536 (4 August 2025). https://www.govinfo.gov/content/pkg/FR-2025-08-04/html/2025-14681.htm
40. 45 CFR 170.215 (LII). https://www.law.cornell.edu/cfr/text/45/170.215
41. Federal Register via GovInfo, FY 2027 IPPS and LTCH final rule and adoption of updated health IT standards (CMS-1849-F and CMS-0062-F), 91 FR 49570, amending 45 CFR 170.215 at 91 FR 50367 (4 August 2026). https://www.govinfo.gov/content/pkg/FR-2026-08-04/pdf/2026-15833.pdf
42. CMS, Enforcement discretion guidance letter GL-2024-02, X12 278 (28 February 2024). https://www.cms.gov/files/document/discretion-x12-278-enforcement-guidance-letter-remediated-2024-02-28.pdf
43. CMS, HIPAA transaction enforcement discretion FAQ. https://www.cms.gov/priorities/burden-reduction/overview/interoperability/frequently-asked-questions/hipaa-transaction-enforcement-discretion
44. CMS, esMD X12N 278 Companion Guide, version 19.0, 23 January 2026. https://www.cms.gov/files/document/esmd-x12n-278-companion-guide.pdf
45. X12, Service Review Decision Reason Codes (code list 886). https://x12.org/codes/service-review-decision-reason-codes
46. Anthem Blue Cross, 278N Health Care Services Review Notification and Acknowledgment Guide, June 2024, Appendix B. https://anthembluecross.com/content/dam/digital/docs/anthembluecross/provider/commercial/general/ABC_UM_Decision_SuppGuide.pdf
47. X12, RFI 1972, 278 HCR03 90 and PWK. https://x12.org/resources/requests-for-interpretation/rfi-1972-278-hcr03-90-pwk
48. Wisconsin ForwardHealth, 278 companion guide, P-00293, version 1.1, September 2025. https://dhs.wisconsin.gov/publications/p0/p00293.pdf
49. Federal Register via GovInfo, CMS-0053-P, Adoption of Standards for Health Care Attachments Transactions and Electronic Signatures (proposed), 87 FR 78438 (21 December 2022). https://www.govinfo.gov/content/pkg/FR-2022-12-21/pdf/2022-27437.pdf
50. Federal Register via GovInfo, CMS-0053-F, Adoption of Standards for Health Care Claims Attachments Transactions and Electronic Signatures (final), 91 FR 14350 (24 March 2026). https://www.govinfo.gov/content/pkg/FR-2026-03-24/pdf/2026-05676.pdf
51. CMS, DMEPOS probationary prior authorization FAQs (PDF). https://www.cms.gov/files/document/dmepos-ppa-faqs.pdf
52. CMS, DMEPOS prior authorization operational guide (2 September 2026), section 4.1.1: mail, fax, esMD or the DME MAC portal. https://www.hhs.gov/guidance/sites/default/files/hhs-guidance-documents/CMS/dmepos-pa-operational-guide-09.02.2026.pdf
53. CMS, MLN6805343, Repetitive Scheduled Non-Emergent Ambulance Transport Prior Authorization Model: mail, fax, esMD or the MAC portal. https://www.cms.gov/files/document/mln6805343-repetitive-scheduled-non-emergent-ambulance-transport-prior-authorization-model.pdf
54. CMS Innovation Center, WISeR provider and supplier guide (PDF, version 7.0). https://www.cms.gov/priorities/innovation/files/wiser-provider-supplier-guide.pdf
55. CMS, esMD. https://www.cms.gov/esMD
56. CMS, ASC prior authorization demonstration operational guide (PDF, 3 March 2026). https://www.cms.gov/files/document/op-guide-asc.pdf
57. CMS, Review Choice Demonstration for home health, operational guide (PDF). https://www.cms.gov/research-statistics-data-and-systems/monitoring-programs/medicare-ffs-compliance-programs/review-choice-demonstration/downloads/rcd-operational-guide.pdf
58. CMS, E-Prescribing adopted standards and transactions (Electronic Prior Authorization for Medicare Part D final rule, CMS-4189-F). https://www.cms.gov/Medicare/E-Health/Eprescribing/Adopted-Standard-and-Transactions
59. CMS, E-Prescribing. https://www.cms.gov/EPrescribing/
60. ASTP/ONC, HTI-4 overview and key dates. https://healthit.gov/resources/hti-4-overview-and-key-dates-for-certification-program/
61. 42 U.S.C. 1396r-8 (Social Security Act section 1927) (LII). https://www.law.cornell.edu/uscode/text/42/1396r-8
62. Medicaid.gov, Alabama state plan amendment AL-19-0009 (cites section 1927(d)(5)). https://www.medicaid.gov/sites/default/files/State-resource-center/Medicaid-State-Plan-Amendments/Downloads/AL/AL-19-0009_0.pdf
63. CMS, Electronic Prior Authorization overview (last modified 10 November 2026). https://www.cms.gov/priorities/electronic-prior-authorization/overview
64. CMS, Electronic prior authorization: industry commitments, finalized and proposed rulemaking (snapshot PDF). https://www.cms.gov/files/document/electronic-prior-authorization-industry-commitments-finalized-proposed-rulemaking.pdf
65. CMS Quality Payment Program, CY 2027 final rule fact sheet. https://qpp.cms.gov/content-management/resources/document/2102bc02-f514-4a1f-b318-925bbb6dbe56/download/file
66. Federal Register via GovInfo, CY 2027 Physician Fee Schedule final rule (CMS-1848-F), 91 FR 70992 (9 November 2026). https://www.govinfo.gov/content/pkg/FR-2026-11-09/html/2026-22743.htm
67. CMS, Fact sheet: 2026 CMS Interoperability Standards and Prior Authorization for Drugs Proposed Rule (CMS-0062-P). https://www.cms.gov/newsroom/fact-sheets/2026-cms-interoperability-standards-prior-authorization-drugs-proposed-rule
68. CMS, Fact sheet: CY 2028 MA and Part D proposed rule (20 November 2026). https://www.cms.gov/newsroom/fact-sheets/contract-year-2028-policy-technical-changes-medicare-advantage-program-medicare-prescription-drug
69. Medical Economics, Medicare Advantage plans would have to require electronic prior authorization from in-network physicians under CMS proposal (1 December 2026). https://www.medicaleconomics.com/view/medicare-advantage-plans-electronic-prior-authorization-in-network-physicians-cms-2028-proposal
70. CMS, Fact sheet: CY 2026 MA and Part D final rule (CMS-4208-F). https://www.cms.gov/newsroom/fact-sheets/contract-year-2026-policy-and-technical-changes-medicare-advantage-program-medicare-prescription-final
71. Washington Administrative Code, WAC 284-43-2050. https://app.leg.wa.gov/wac/default.aspx?cite=284-43-2050
72. Texas Legislature, HB 3812 (89R) bill analysis. https://capitol.texas.gov/tlodocs/89R/analysis/html/HB03812E.htm
73. Texas Department of Insurance, Texas Standard Prior Authorization Request Form for Health Care Services (NOFR001). https://www.tdi.texas.gov/forms/lhlifehealth/nofr001.pdf
74. Texas Standard Prior Authorization Request Form for Health Care Services, instructions (copy hosted by Cigna). https://www.cigna.com/static/www-cigna-com/docs/tx-standard-prior-auth-form.pdf
75. California State Senate, District 13 press release on SB 1120 (9 December 2024). https://sd13.senate.ca.gov/news/press-release/december-9-2024/landmark-law-prohibits-health-insurance-companies-using-ai-to
76. Arkansas General Assembly, Act 575 of 2023 (HB 1271). https://arkleg.state.ar.us/Acts/FTPDocument?path=%2FACTS%2F2023R%2FPublic%2F&file=575.pdf&ddBienniumSession=2023%2F2023R
77. West Virginia Code 33-25A-8s. https://code.wvlegislature.gov/33-25A-8S/
78. Wyoming Department of Insurance, Prior authorization. https://doi.wyo.gov/companies/prior-auth
79. Wyoming Legislature, Wyoming Statutes Title 26 (W.S. 26-55-112). https://wyoleg.gov/statutes/compress/title26.pdf
80. Louisiana Revised Statutes 22:1020.61. https://www.legis.la.gov/Legis/LawPrint.aspx?d=1296611
81. Michigan Compiled Laws 500.2212e. https://www.legislature.mi.gov/Laws/MCL?objectName=mcl-500-2212e
82. Vermont Statutes, 18 V.S.A. 9418b. https://legislature.vermont.gov/statutes/section/18/221/09418b
83. Vermont Department of Financial Regulation, Act 111 implementation FAQ. https://dfr.vermont.gov/sites/finreg/files/regbul/Act_111_Implementation_FAQ.pdf
84. Vermont H.31 (Act 3 of 2025), as enacted: definition of primary care provider for the PA exemption. https://legiscan.com/VT/text/H0031/id/3159310/Vermont-2025-H0031-Chaptered.pdf
85. CAQH, 2024 CAQH Index Report (PDF). https://www.caqh.org/hubfs/Index/2024%20Index%20Report/CAQH_IndexReport_2024_FINAL.pdf
86. CAQH, 2025 CAQH Index Executive Report (PDF). https://index.caqh.org/hubfs/Index/CAQH_IndexReport_2025_Executive%20Report_v6.pdf
87. CAQH, 2025 CAQH Index, FHIR and Interoperability Chartbook Module (PDF). https://www.caqh.org/hubfs/CAQH_IndexReport_2025_FHIR%20Report.pdf
88. WEDI, survey on implementing the CMS Interoperability and Prior Authorization final rule (10 March 2026). https://www.wedi.org/2026/03/11/wedi-survey-shows-progress-in-implementing-cms-interoperability-and-prior-authorization-final-rule/
89. AHIP, Letter to NCOIL on the prior authorization industry initiative (14 July 2025). https://ncoil.org/wp-content/uploads/2025/07/AHIP-Letter-to-NCOIL-on-PA-Industry-Initiative-1.pdf
