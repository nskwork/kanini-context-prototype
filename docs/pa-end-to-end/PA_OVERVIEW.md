# Prior authorization today: overview

Status as of 8 December 2026. Prepared by NANDHU S K.

This document explains how prior authorization works in the United States today: how the payer changes the request, the steps every request goes through, how the care setting changes who does the work, and what payers ask for as evidence. It describes current practice only, not a proposed design.

How to read it:

- A number in square brackets, such as [1], points to a source in the list at the end (section 12): a federal rule, a payer's own policy, a government report or a survey.
- "KANINI analysis" marks a conclusion that KANINI Software Solutions drew from the sources, not a fact quoted from them.
- "Partly verified" marks a point that the sources support only in part.
- Terms such as Medicare Advantage, LCD or X12 278 are explained in section 11.

## Contents

- [1. Summary](#1-summary)
- [2. Who pays: the three routes](#2-who-pays-the-three-routes)
- [3. The five steps of every request](#3-the-five-steps-of-every-request)
  - [Step 1. Check: does this service need PA?](#step-1-check-does-this-service-need-pa)
  - [Step 2. Gather: what a request contains](#step-2-gather-what-a-request-contains)
  - [Step 3. Submit: the channels and how each works](#step-3-submit-the-channels-and-how-each-works)
    - [Do payer portals have APIs?](#do-payer-portals-have-apis)
  - [Step 4. Response: deadlines, requests for more information and denials](#step-4-response-deadlines-requests-for-more-information-and-denials)
  - [Step 5. Follow-up: confirmation, peer-to-peer and appeals](#step-5-follow-up-confirmation-peer-to-peer-and-appeals)
- [4. Where the care happens: the six paths](#4-where-the-care-happens-the-six-paths)
- [5. How a case is placed](#5-how-a-case-is-placed)
- [6. The six paths in detail](#6-the-six-paths-in-detail)
  - [Path 1: Emergency and post-stabilization](#path-1-emergency-and-post-stabilization)
  - [Path 2: Scheduled outpatient, clinic and infusion](#path-2-scheduled-outpatient-clinic-and-infusion)
  - [Path 3: Split ownership](#path-3-split-ownership)
  - [Path 4: Pharmacy-benefit drugs](#path-4-pharmacy-benefit-drugs)
  - [Path 5: Elective inpatient admission with concurrent review](#path-5-elective-inpatient-admission-with-concurrent-review)
  - [Path 6: Post-acute transition](#path-6-post-acute-transition)
- [7. Emergency care](#7-emergency-care)
- [8. Gather: where payers differ most](#8-gather-where-payers-differ-most)
- [9. What changes and when, and test environments](#9-what-changes-and-when-and-test-environments)
  - [Test environments available today](#test-environments-available-today)
- [10. Open questions](#10-open-questions)
- [11. Terms used](#11-terms-used)
- [12. Sources](#12-sources)

---

## 1. Summary

**What prior authorization is.** Prior authorization (PA) is approval from the payer, asked for before a service is given, confirming that the service meets the plan's coverage rules. Without it, the payer can refuse to pay for a service that needed it.

**Three ideas sort every case:**

1. **Five steps.** Every PA request goes through the same five steps: Check whether PA is needed, Gather the evidence, Submit the request, receive the payer's Response, and Follow up.
2. **Three routes.** Who pays decides how the request is sent and how fast the payer must answer. The three routes are ePA payers, private payers and Original Medicare (section 2).
3. **Six paths.** Where the care happens decides the order of the steps and who does them. The six paths are emergency and post-stabilization, scheduled outpatient, split ownership, pharmacy-benefit drugs, elective inpatient admission and post-acute transition (section 4).

**Where payers differ most.** The same service needs different evidence for different payers, so the Gather step carries most of the variation (section 8; KANINI analysis).

**Is PA needed for an appointment?** Booking a routine office visit with an in-network doctor does not by itself need PA in the payer lists found. PA depends on what the visit is for or leads to: a test, scan, procedure, drug, equipment or stay. Section 3, step 1, shows how staff check this at booking, including for lab tests.

> **Today in numbers**
>
> - Physicians complete an average of **40 PA requests a week**, taking about **13 hours** of physician and staff time; 40% of physicians employ staff who work only on PA [2].
> - Electronic adoption for PA of medical services, as measured by the CAQH Index, was **40%** in the 2025 Index, up from 35% in the 2024 Index and 31% in the 2023 Index (each Index reports the year before) [3][4][5].
> - Medicare Advantage plans made nearly **53 million** PA decisions in 2024. They denied **7.7%** in full or in part; 11.5% of the denials were appealed, and **80.7%** of the appeals were partly or fully overturned [6].

```mermaid
flowchart LR
    P["Who pays?<br/>3 routes"] --> CASE(("One PA case"))
    W["Where is the care?<br/>6 paths"] --> CASE
    S["What is the service?<br/>the payer's documents"] --> CASE
    CASE --> STEPS["The same 5 steps:<br/>Check, Gather, Submit,<br/>Response, Follow-up"]
    classDef box fill:#E8F1F8,color:#231F20,stroke:#0072B4
    class P,W,S box
```

Each case is placed by three questions. Who pays sets the route: the channel for the request and the payer's deadline. Where the care happens sets the path: the order of the steps and who does them. The service and the plan set the evidence to gather. None of them changes the five steps themselves (KANINI analysis).

---

## 2. Who pays: the three routes

A **route** is the set of rules that comes with the payer: how a PA request is sent, and how fast the payer must answer. The route depends only on who pays for the patient's care, not on the service or the setting. A case is on exactly one route at a time.

**Route 1: ePA payers.**
- *What it is:* the payers covered by the federal rule CMS-0057-F. The rule sets their decision deadlines and requires them to accept electronic PA requests, which is where the name comes from.
- *When a case is on this route:* the patient is covered by a Medicare Advantage plan, by Medicaid or CHIP (the Children's Health Insurance Program; fee-for-service or managed care), or by a plan bought on the federal marketplace [7].
- *What it means:* since 2026 (for Medicaid and CHIP managed care, from the first rating period, the contract year between the state and the plan, starting on or after 1 January 2026) the payer must decide within 72 hours for an urgent request and 7 calendar days for a standard one (marketplace plans are exempt from these deadlines). From 1 January 2027 it must offer a FHIR PA API (for Medicaid and CHIP managed care and marketplace plans, from the rating period or plan year starting on or after that date) [7].

**Route 2: private payers.**
- *What it is:* employer and commercial insurance outside the federal rule.
- *When a case is on this route:* the patient is covered through an employer, or by insurance bought privately rather than on the federal marketplace.
- *What it means:* each payer sets its own PA lists, forms and portals. Deadlines come from ERISA, the federal law for employer plans (72 hours urgent, 15 days standard) and from state law [8]. No federal rule requires an API.

**Route 3: Original Medicare.**
- *What it is:* Medicare run by CMS itself, through regional contractors (MACs).
- *When a case is on this route:* the patient has Original Medicare (Part A and Part B) and no Medicare Advantage plan.
- *What it means:* most services need no PA. PA applies only to services on specific CMS program lists, such as certain hospital outpatient procedures, some equipment and scheduled non-emergency ambulance. Requests go to the contractor by esMD, mail, fax or the contractor's portal [9]. For the hospital outpatient list and equipment, decisions take 7 calendar days, or 2 business days if expedited [10][11][12][13][9].

**Medicaid run by the state.** In Medicaid fee-for-service, each state agency runs its own PA. For example, Texas Medicaid fee-for-service takes PA requests through its portal, by fax and by mail [14][15], and California's Medi-Cal uses Treatment Authorization Requests, sent electronically (eTAR) or on paper by mail or fax, and reviewed by state staff [16]. In Medicaid managed care, each plan runs its own PA under the federal rules [17].

**Outside the three routes.** Some coverage does not fit these routes and is not covered by this document: TRICARE, VA community care, workers' compensation, and auto or no-fault insurance. Plans that delegate PA to a medical group or a specialty benefit manager stay on their route, but the delegate's own PA list and channel apply.

| Original Medicare program | What it covers | Where | Decision time | How long an approval lasts |
| :-- | :-- | :-- | :-- | :-- |
| Hospital outpatient PA | Eight categories of procedure, such as blepharoplasty, botulinum toxin, cervical fusion and facet joint interventions | Nationwide | 7 calendar days; 2 business days expedited | The tracking number (UTN) is valid for 120 days [11][9] |
| Durable medical equipment list | Listed items, such as power mobility devices and orthoses | Nationwide | 7 calendar days; 2 business days expedited [12] | Not stated in the sources used |
| Scheduled non-emergency ambulance | Repeated scheduled trips, by the fourth round trip in 30 days | Nationwide | 7 calendar days; no expedited review [13] | Not stated in the sources used |
| Surgery center demonstration | Five of the outpatient list's categories: blepharoplasty, botulinum toxin, panniculectomy, rhinoplasty and vein ablation. Voluntary: a center that does not request PA has its claims reviewed before payment | Ten states | 7 calendar days; expedited within 2 business days where possible | 120 days [18][19] |
| WISeR model | Selected services, such as skin substitutes and knee arthroscopy | Six states, 2026 to 2031 | Typically 3 calendar days, 2 expedited; requests to the participant (phone, fax, email or its portal) or to the contractor (mail, fax, esMD or its portal) | 120 days [20][21] |
| Home health review choice | The agency chooses: records reviewed before the claim (pre-claim review), or review after payment | Six states, California from 2027 | 10 business days; 20 for a resubmission [22] | One UTN for each 30-day billing period [23][22] |
| Probationary equipment PA | Newly enrolled equipment suppliers, from 15 October 2026: 40 codes (38 orthoses, 2 bone growth stimulators), for one year | Nationwide | By the 5th business day, no more than 7 calendar days; 2 business days expedited | 60 calendar days [24] |
| Rehabilitation facility review choice | Inpatient rehabilitation stays | Four states; from 1 January 2027 all of Jurisdiction J, the Medicare contractor region for Alabama, Georgia and Tennessee [25] | 2 business days, told by phone, with the letter within 10 business days; no expedited review [26] | Not stated in the sources used [27][26] |

The programs above whose guides were read take requests and documents by esMD, mail, fax or the contractor's portal [9][28][29][19][22][26]; the probationary equipment FAQ does not state how requests are sent [24]. WISeR requests can also go to the model participant directly, by phone, fax, email or its web portal [21].

```mermaid
flowchart TD
    Q{"Who pays?"} --> A["Medicare Advantage,<br/>Medicaid and CHIP,<br/>marketplace plans"]
    Q --> B["Employer and<br/>commercial plans"]
    Q --> C["Original Medicare"]
    A --> RA["Route: ePA payers<br/>Today, by plan: mainly<br/>X12 278, portal, fax,<br/>phone or mail<br/>Decisions: 72 hours urgent,<br/>7 days standard, from 2026<br/>(marketplace plans exempt)<br/>FHIR PA API from 1 January 2027"]
    B --> RB["Route: private payers<br/>Today, by plan: mainly<br/>X12 278, portal, fax or phone<br/>ERISA plans: 72 hours urgent,<br/>15 days standard<br/>State law may add more<br/>No federal API rule"]
    C --> RC["Route: Original Medicare<br/>PA only for listed services<br/>Today: esMD, mail, fax<br/>or the contractor's portal<br/>7 days standard,<br/>2 business days expedited<br/>(outpatient list, equipment)"]
    classDef route fill:#E8F1F8,color:#231F20,stroke:#0072B4
    class RA,RB,RC route
```

| | ePA payers | Private payers | Original Medicare |
| :-- | :-- | :-- | :-- |
| **Who** | Medicare Advantage; Medicaid and CHIP (fee-for-service and managed care); plans on the federal marketplace [7] | Employer and commercial plans | Original Medicare, through its contractors (MACs) |
| **Channel today** | X12 278, portal, fax, phone or mail [30]; requests after an emergency by phone (section 6, path 1) | X12 278 through a clearinghouse, portal, fax or phone [30] | esMD, mail, fax or the contractor's portal [9][28][29] |
| **From 2027** | FHIR PA API, from 1 January 2027 [7] | No federal change | No change |
| **How fast the payer must answer** | 72 hours urgent, 7 calendar days standard, from 2026 (marketplace plans exempt) [7] | Employer plans under ERISA: 72 hours urgent, 15 days standard [8] | Hospital outpatient list and equipment: 7 calendar days standard, 2 business days expedited [11][12][9] |

**Why Medicare and Medicaid appear on more than one route.** Medicare Advantage is run by private insurers under the federal rule, so it is an ePA payer, while Original Medicare is run by CMS itself and is not under the rule. State Medicaid and CHIP programs are under the rule whether the state pays providers itself or through managed care plans, and follow its deadlines from 2026 [7].

**Drugs.** Drugs are outside the federal rule on every route [30]. Pharmacy drugs use their own electronic standard, NCPDP SCRIPT [31].

**Private payers in more detail.** Across medical plans, the CAQH Index finds requests travel three ways: fully electronic (X12 278), partly electronic (portals and automated phone menus) and fully manual (phone, mail, fax, email). A request takes staff about 24 minutes by phone, fax or email and 16 minutes on a portal, and providers most often use a portal [4]. Some payers share one multi-payer portal, and some hand a specialty such as imaging to a benefit manager with its own portal and rules (section 6, path 3) [32][33]. State laws add their own rules for the plans they regulate, for example:

| State | Rule | Source |
| :-- | :-- | :-- |
| Washington | Insurers must run a PA API from 1 January 2027, and answer electronic requests within 3 calendar days excluding holidays (1 if expedited) [34] and other requests within 5 (2 if expedited) | [34][35] |
| Texas | "Gold carding": a physician whose PA requests were approved at least 90% of the time over the evaluation period is exempt from PA; Medicaid and CHIP plans are not included | [36][37] |
| Arkansas, West Virginia, Wyoming | Similar exemptions at a 90% approval rate, each with its own conditions | [38][39][40] |
| Vermont | No PA for items and services ordered by a primary care provider, except drugs and out-of-network care, from 1 January 2025. Since a 2025 amendment, this means a provider contracted and enrolled with the plan as a primary care provider; plans had to apply it by 1 January 2026 | [41][42][43] |
| California | Only a licensed physician or health professional may decide medical necessity; an AI tool may not replace that decision | [44] |

---

## 3. The five steps of every request

Every PA request goes through the same five steps, whatever the payer, the setting or the service:

1. **Check.** Staff find out whether this payer requires PA for this service, in this setting, for this patient.
2. **Gather.** Staff collect the evidence the payer asks for, such as notes, lab results and the history of earlier treatments. The clinician completes and signs the clinical answers.
3. **Submit.** Staff send the request by the payer's channel: a portal, fax, phone, mail, an X12 278 transaction, the FHIR PA API where the payer offers it, or esMD for Original Medicare.
4. **Response.** The payer approves, denies, partly approves, pends the request, or asks for more information.
5. **Follow-up.** Staff confirm the approval before the service, watch deadlines, answer requests for more information, and after a denial arrange a peer-to-peer call and an appeal.

```mermaid
flowchart LR
    subgraph S1["Steps 1 and 2"]
        direction TB
        WP(["Who pays? This sets<br/>the channel and the clock"]) --> LK["1. Check<br/>Staff look up the payer's<br/>PA list, portal tool or phone<br/>line; eligibility by<br/>X12 270/271 or portal"]
        LK --> RQ{"PA<br/>required?"}
        RQ -- No --> GO(["Give the service"])
        RQ -- Yes --> COL["2. Gather<br/>Staff collect the notes,<br/>labs and answers<br/>this payer wants"]
        COL --> SG["The clinician<br/>completes and signs<br/>the clinical answers"]
    end
    subgraph S2["Step 3, then the payer's review"]
        direction TB
        SUB["3. Submit<br/>Portal, fax, phone, mail,<br/>X12 278, or the FHIR PA<br/>API where offered; esMD<br/>for Original Medicare;<br/>SCRIPT ePA for<br/>pharmacy drugs"] --> RV["The plan's reviewer<br/>reviews. Medicare<br/>Advantage: a physician<br/>or other appropriate<br/>professional reviews<br/>any adverse decision<br/>on medical necessity<br/>before it is issued"]
        RV --> NX(["4. Response:<br/>next diagram"])
    end
    S1 -- "Signed answers<br/>go to step 3" --> S2
    classDef person fill:#C5DD6F,color:#231F20,stroke:#C5DD6F
    classDef payer fill:#0072B4,color:#fff,stroke:#0072B4
    class SG person
    class RV payer
```

Steps 4 and 5 continue from the payer's review:

```mermaid
flowchart TD
    DC["4. Response<br/>by the plan's channel,<br/>such as portal, X12 278<br/>reply, letter or phone"]
    DC -- Approved --> AP["Hospital, center or lab<br/>staff confirm the PA,<br/>dates of service and codes<br/>before the service"]
    AP --> GO2(["Give the service. For a stay:<br/>notify at admission, then<br/>continued-stay review"])
    DC -- "Partly approved" --> PT["A person accepts the<br/>partial approval or<br/>challenges it"]
    PT -- Accept --> AP
    PT -- Challenge --> P2P
    DC -- "Pended or more<br/>information" --> COL(["Back to 2. Gather:<br/>send what the<br/>payer asks for"])
    DC -- Denied --> P2P["5. Follow-up<br/>Peer-to-peer: a call<br/>with the plan's physician"]
    P2P --> APL["Appeal: a written request,<br/>within set deadlines"]
    classDef person fill:#C5DD6F,color:#231F20,stroke:#C5DD6F
    classDef payer fill:#0072B4,color:#fff,stroke:#0072B4
    class PT person
    class DC payer
```

In the two diagrams, green boxes are a decision or signature by a person and blue boxes are the payer.

| Step | What happens today | Who does it today |
| :-- | :-- | :-- |
| 1. Check | Staff look up the payer's lists, portal or phone line to see if PA is needed [1] | Office or hospital staff |
| 2. Gather | Staff collect the notes, labs and answers this payer wants; the clinician completes and signs the clinical answers. The evidence differs by payer and by service (section 8) | Staff, then the clinician signs |
| 3. Submit | Portal, fax, phone, mail, X12 278, or the FHIR PA API where offered; esMD for Original Medicare's listed services; NCPDP SCRIPT ePA, a web ePA portal, phone or fax for pharmacy drugs [30][11][31][45][46] | Staff; the prescriber for pharmacy drugs |
| 4. Response | Approved, denied, pended, more information needed, or partly approved. In Medicare Advantage, a decision against the patient on medical necessity must be reviewed by a physician or other appropriate health care professional before it is issued [47]. Original Medicare's decision letter carries a unique tracking number, which goes on the claim [9] | The payer |
| 5. Follow-up | Confirm the approval before the service [48][49]; watch deadlines and status; answer requests; peer-to-peer call; appeal | Staff and the clinician |

Each step is described below, in order.

### Step 1. Check: does this service need PA?

PA is tied to the service, not to the appointment. Staff ask three questions when a visit is booked or a service is ordered: is the patient's coverage active, does the plan need a referral, and is this service on the payer's PA list for this code, setting and plan.

```mermaid
flowchart LR
    IN(["How the need<br/>arrives"]) --> A0["Referral received<br/>from another doctor"]
    IN --> A1["Appointment booked:<br/>office visit or<br/>consultation"]
    IN --> A2["Order placed: lab test,<br/>imaging, procedure,<br/>infusion, therapy,<br/>equipment"]
    IN --> A3["Planned admission"]
    IN --> A6["Discharge to<br/>post-acute care"]
    IN --> A4["Prescription for a<br/>pharmacy drug"]
    IN --> A5["Emergency arrival"]
    A5 --> E1(["No PA for screening and<br/>stabilizing. After that:<br/>admission notice, and approval<br/>of care after stabilization<br/>(path 1)"])
    A4 --> RX(["The drug plan's formulary:<br/>flagged in the EHR, or when<br/>the pharmacy claim rejects<br/>(path 4)"])
    A6 --> PAC(["The case manager checks<br/>the payer's PA for the<br/>receiving setting (path 6)"])
    A0 --> EL["Scheduling or patient access<br/>staff check eligibility and<br/>benefits when booking:<br/>X12 270/271, the payer's<br/>portal or phone. Is the plan<br/>active? Which plan? Is the<br/>provider in network?"]
    A1 --> EL
    A2 --> EL
    A3 --> EL
    EL --> NX(["Referral and<br/>PA list check:<br/>next diagram"])
```

Then the referral and PA list check:

```mermaid
flowchart TD
    EL(["Coverage<br/>checked"]) --> RF["Does the plan need a<br/>referral for this visit?<br/>Mainly HMO-type plans,<br/>for specialists"]
    RF -- Yes --> RR["Referral from the<br/>primary care doctor:<br/>a separate approval,<br/>not PA"]
    RR --> Q
    RF -- No --> Q["Is the service on the PA list<br/>of this payer, or of its benefit<br/>manager, for this code, diagnosis,<br/>setting, plan and network?<br/>Who must request it: the ordering<br/>or the performing provider?<br/>Checked by list, portal tool<br/>or phone"]
    Q -- "No: for example a routine<br/>office visit, most routine<br/>lab tests, X-ray" --> NC["No PA, but coverage<br/>rules still apply. Original<br/>Medicare: if payment may be<br/>denied as not reasonable and<br/>necessary, give the patient an<br/>Advance Beneficiary Notice first"]
    NC --> GO(["Book and give<br/>the service"])
    Q -- "Yes: for example a genetic<br/>test, MRI, listed procedure,<br/>out-of-network care" --> PA["Request PA, expedited<br/>if the patient's health<br/>requires it: steps 2 to 5,<br/>on the path for the setting"]
    PA --> OK["Approved before<br/>the date?"]
    OK -- Yes --> GO
    OK -- No --> RS["The appointment<br/>may be rescheduled"]
    classDef payer fill:#0072B4,color:#fff,stroke:#0072B4
    class Q,OK payer
```

In the second diagram, blue boxes are answered by the payer's rules or the payer's decision. A payer's PA list can depend on the diagnosis as well as the service code: one Medicaid plan, for example, needs no PA for most services only when the diagnosis is a covered one [50]. For Original Medicare, when no PA applies but the provider expects Medicare may not pay because the service is not reasonable and necessary for this patient, the provider gives an Advance Beneficiary Notice before the service [51]. Some payers hand a specialty, such as imaging or lab tests, to a benefit manager with its own list (section 6, path 3), and some say which provider must request the PA, such as the ordering office for imaging at one large insurer [48].

**The coverage check comes first.** Scheduling or patient access staff confirm that the plan is active and find which plan and network apply, by an X12 270 eligibility inquiry and 271 response, on the payer's portal or by phone. Original Medicare answers these in real time through its eligibility system, HETS, which also answers eligibility for specific services [52]; its answer is not a guarantee of payment [53]. Hospitals do this before the patient arrives: one health system verifies eligibility and authorization requirements when the appointment is scheduled and may reschedule the appointment if a required PA cannot be obtained [54]; another calls patients at least five days before the appointment [55].

**From 2027, inside the electronic health record (EHR).** At ePA payers that adopt the CRD guide, the PA check can run inside the EHR at set points, including when an appointment is booked (the appointment-book hook) and when an order is selected or signed [56]. Until a payer offers this, staff check by list, portal tool or phone as above.

**A referral is not PA.** A referral is a written order from the primary care doctor for the patient to see a specialist or get certain services [57]. Mainly HMOs require referrals; plans of any type can require PA, for specific services [58]. One visit can need a referral, a PA, both or neither.

**Is PA required? Common requests.** The last column gives the path (section 4). The answers below come from the published lists of four payers of different types: a large commercial insurer, an integrated health plan, an Arizona provider network and an Oregon Medicaid plan. Lists apply only to their own plans and participating providers, and they change often, so staff check the payer's current list or portal tool for each code and setting [59][60].

| Request | Usually needs PA? | What the published lists say | Path |
| :-- | :-- | :-- | :-- |
| Office visit or consultation with an in-network doctor | No, in the lists found | Kaiser Permanente Colorado: no for primary care physicians, "yes, some" for specialist services [61]. Arizona Priority Care: office visits (99202 to 99215) need no authorization [60]. Advanced Health (Oregon Medicaid): office visit codes need no PA in network for a covered diagnosis [50] | None; path 2 if a procedure is done in the office |
| Specialist visit in an HMO-type plan | A referral, not PA | Mainly HMOs require referrals [58] | None |
| Care from an out-of-network provider | Often yes | Arizona Priority Care: always, for providers outside its network [60]. Maryland: non-emergency visits to an out-of-network specialist generally need prior approval [58] | By service |
| Routine lab tests | Usually no | Arizona Priority Care: in-office tests such as blood draws, urinalysis and glucose, and in-network laboratory services, need no authorization [60]. Kaiser Permanente Colorado: no for tests on its lab formulary, yes for tests not on it [61]. Advanced Health: no for most lab codes in network, but vitamin D testing needs PA [50]. Original Medicare: no PA for lab tests (path 3) | 2 in the organization's own lab, 3 at an outside lab |
| Genetic and molecular tests | Usually yes | UnitedHealthcare commercial: PA for genetic and molecular testing in an outpatient setting, including BRCA [59]. Kaiser Permanente Colorado: yes [61]. Advanced Health: all genetic testing [50]. Original Medicare: no PA (path 3) | 3, or 2 in the organization's own lab |
| X-ray and ultrasound | Usually no | Kaiser Permanente Colorado: no [61]. Arizona Priority Care: plain film X-ray and ultrasound need no authorization [60]. Advanced Health: ultrasounds for medical reasons need no PA [50] | 2, or 3 at a separate center |
| CT, MRI, PET | Often yes, varies by payer | UnitedHealthcare commercial: certain CT, MRI, MRA and PET scans [59]. Kaiser Permanente Colorado: MRI, CT, PET and SPECT [61]. Advanced Health: MRI and PET [50]. Arizona Priority Care lists CT among services that need no authorization [60]. Original Medicare: no PA (section 4) | 2, or 3 at a separate center |
| Physical, occupational or speech therapy | The evaluation usually no; visits past a limit may | Advanced Health: no PA for evaluations; in network with a covered diagnosis, no PA for up to 30 habilitative and 30 rehabilitative visits a year for each modality or condition, and PA from the 31st visit [50] | 2 |
| Elective admission, inpatient or outpatient | Yes | Arizona Priority Care: always [60]; other payers, section 6, path 5 | 2 or 5 |
| Emergency care; urgent care | Emergency screening and stabilization: never (section 7). Urgent care: varies by payer | UnitedHealthcare commercial: PA is not required for emergency or urgent care [59] | 1 |
| Pharmacy drug | Depends on the drug plan's formulary | Flagged in the EHR or when the pharmacy claim rejects (path 4) | 4 |

Procedures, drugs given in a clinic, equipment and post-acute stays are covered by type in section 4, "Which services need PA, by type".

### Step 2. Gather: what a request contains

Whatever the channel, a request carries much the same core data. One plan's list, typical of those found [62]:
- the patient's name, member ID and date of birth;
- the requesting and servicing provider and facility, with their NPI and tax ID, and a contact phone and fax number;
- the dates of service, the diagnosis codes (ICD-10) and the service codes (CPT or HCPCS) with units;
- the clinical evidence: notes, results and the history of treatments tried [62].

On a phone request, one plan asks the caller for the same items, plus the patient's condition, the proposed treatment plan, the place of treatment and, for an admission, the expected length of stay [63]. A portal request has the same fields, with the evidence uploaded; a fax request is the payer's form with the evidence attached, in an order some payers set [64]; an X12 278 carries the data, with documents in an X12 275 [65].

The clinical evidence each payer wants differs by payer and by service; section 8 shows examples.

### Step 3. Submit: the channels and how each works

A request reaches the payer by one of eight channels. The payer decides which channels it accepts, and the same request takes a different form on each. The diagram shows what is sent on each channel and who receives it; the table below it adds how staff use the channel and the form the data takes.

```mermaid
flowchart TD
    ST(["Hospital or office staff,<br/>or the prescriber"])
    ST --> PH["Phone<br/>A live call to the plan's<br/>PA line, or an automated<br/>phone menu (IVR). Spoken, at one plan:<br/>NPI, member ID,<br/>date of birth, setting,<br/>dates, days requested,<br/>CPT or HCPCS and<br/>ICD-10 codes"]
    ST --> FX["Fax<br/>Cover sheet, the payer's<br/>own request form, then<br/>attachments and clinical<br/>notes, in the order<br/>the payer sets"]
    ST --> PO["Portal: the payer's own,<br/>or one for several payers.<br/>Screens for the member,<br/>providers, diagnosis and<br/>service codes, clinical<br/>questions and file upload;<br/>a reference ID for status"]
    ST --> ML["Mail<br/>The payer's form and<br/>the records, on paper"]
    ST --> CH["Clearinghouse<br/>X12 278 request;<br/>documents in an X12 275,<br/>linked by a control number"]
    ST --> AP["FHIR PA API (PAS)<br/>One bundle: the request<br/>and the evidence it<br/>refers to. The API is<br/>required for ePA payers<br/>from 1 January 2027;<br/>the PAS guide is<br/>recommended"]
    ST --> HH["Health information<br/>handler to esMD:<br/>X12 278 and X12 275"]
    ST --> SC["NCPDP SCRIPT ePA<br/>from the prescriber's EHR"]
    PH --> UM["Payer or its benefit<br/>manager: utilization<br/>management review"]
    FX --> UM
    PO --> UM
    ML --> UM
    FX --> MAC
    PO --> MAC
    ML --> MAC
    CH --> UM
    AP --> UM
    HH --> MAC["Original Medicare<br/>contractor"]
    SC --> PBM["Drug plan or PBM"]
    classDef payer fill:#0072B4,color:#fff,stroke:#0072B4
    class UM,MAC,PBM payer
```

In the diagram, blue boxes are the payer side.

| Channel | How staff use it today | What is sent or asked | Form the data takes |
| :-- | :-- | :-- | :-- |
| Phone | Staff call the plan's PA or utilization management line. Some plans answer with an automated phone menu (IVR) in which the caller says each item; others with a person. Post-stabilization requests, admission notices, review updates and peer-to-peer talks are also phone calls on many plans (section 6) | One plan's inpatient menu (not used for its Medicare Advantage members) asks, among other steps: caller type, billing NPI, subscriber ID, the patient's date of birth, the attending and facility NPI, new request or extension, the setting (hospital, rehabilitation, intermediate care or skilled nursing), elective or emergency, the admission date, the number of days requested, each CPT or HCPCS code and the ICD-10 code, and asks the caller to confirm and submit. Callers may say or key in each item [66]. A call with a person covers the core data plus the patient's condition, the treatment plan, the place of treatment and the expected length of stay [63] | Spoken; no standard data format |
| Mail | Staff mail the payer's form with the clinical records. Original Medicare's programs, some state programs and some drug plans list it [9][67][46] | The same as fax | Paper |
| Fax | Staff fill in the payer's own PA form and fax it with the clinical records | One state Medicaid program sets the order: its cover sheet, then the request form, then attachments, then clinical notes [64]. One payer's pharmacy PA form, from its pharmacy benefit manager, notes that its forms are updated often and may be barcoded [68]. Texas requires state-regulated plans, and its Medicaid and CHIP plans, to accept one standard PA request form for health care services, sent by fax or mail [67][69] | Paper or an image |
| Portal | Staff sign in to the payer's portal, or to a multi-payer portal that serves several payers (section 2). They type the request into screens, upload records, and come back to check status or answer a request for more documents [70][71] | One plan's portal: outpatient or inpatient and the service dates; the member; the requesting and servicing provider and the facility; a primary diagnosis code and up to 11 more; place of service, service type and 1 to 20 service lines by CPT code; a contact for clinical questions; then the plan's clinical criteria, files of up to 25 MB, and submit. A reference ID is used to look up the decision [72]. Another plan's web form takes the member ID and date of birth, the facility NPI, the ordering provider, CPT codes with units, up to five ICD-10 codes, a description and up to 10 PDF or Word files of up to 10 MB [73] | Typed into web screens, with files uploaded; no standard data format |
| X12 278 through a clearinghouse | The hospital's system sends the request through a clearinghouse; the payer's answer comes back as an X12 278 response | The request details travel in one standard electronic message (X12 278); each document travels in a companion message (X12 275), tagged with a matching attachment control number so the payer can pair them [65] | Structured electronic data (X12). 35 percent of medical PA requests were fully electronic in the 2024 CAQH Index (2023 data) and 40 percent in the 2025 Index [4][5] |
| esMD (Original Medicare) | A health information handler, a company connected to esMD, sends the request to the contractor for the listed services [65] | X12 278 and X12 275. If the documents do not arrive within 2 business days a warning is sent, and after 4 business days the request is cancelled [65] | Structured electronic data (X12) |
| FHIR PA API | The EHR sends the request straight to the payer's API; where the payer uses the CRD and DTR guides, after its coverage check and questionnaire | A FHIR bundle: the request, marked as a preauthorization, and every document it refers to. Files such as PDF go in as document references, and the questionnaire answers can be included. The EHR sends the bundle to the payer's submit service (Claim/$submit). If the answer is pended, the payer notifies the EHR of the final answer through a subscription, and the EHR can also ask for the status (Claim/$inquire) [74]. The two systems prove who they are to each other with a standard machine-to-machine sign-in, such as SMART Backend Services or UDAP [75] | Structured electronic data (FHIR). The API is required for ePA payers from 1 January 2027; CMS recommends, but does not require, the PAS guide [7][76] |
| NCPDP SCRIPT ePA | The prescriber starts ePA from the EHR, for pharmacy drugs. Depending on the drug plan, a web ePA portal, fax, mail or phone are also used [31][45][46] | The drug, the diagnosis, drugs tried before and lab results (section 6, path 4) | Structured electronic data (NCPDP SCRIPT) |

#### Do payer portals have APIs?

Some do and some do not, and the federal rule changes this only for ePA payers:
- ePA payers (Medicare Advantage, Medicaid and CHIP, and marketplace plans) must offer a FHIR PA API from 1 January 2027 [7]. Before that date an API is the payer's own choice.
- Some payers already offer one next to their portal: UnitedHealthcare lists online submission, phone, EDI and API [70].
- Private payers outside the federal rule have no federal API requirement. Washington requires the insurers it regulates to run a PA API from 1 January 2027 [34][35].
- Original Medicare has no production FHIR PA API: its lookup service (DRLS) is a prototype and its FHIR server for PA requests is a pilot [77][78].
- Which payers in the client's market offer an API today is open question 14.

### Step 4. Response: deadlines, requests for more information and denials

**Deadlines at a glance.** How fast each payer type must decide, and how long there is to appeal.

| Payer | First decision | Extension | Appeal: time to file | Appeal: decision within |
| :-- | :-- | :-- | :-- | :-- |
| Medicare Advantage | 7 calendar days standard (from 2026) and 72 hours expedited, for items and services that need PA [7]. Part B drugs: 72 hours, 24 hours expedited [79][80] | Up to 14 days, in set cases; none for Part B drugs [79] | 65 days [81] | 30 days standard, 72 hours expedited, 7 days for Part B drugs [81][82] |
| Medicaid and CHIP fee-for-service | 7 calendar days standard, 72 hours expedited, from 1 January 2026, or shorter under state law [83][84] | Up to 14 days [83][84] | Medicaid: state fair hearing [85]. CHIP: the state's review process [86] | |
| Medicaid and CHIP managed care | 7 calendar days standard, 72 hours expedited, from the 2026 rating period [7] | Up to 14 days [17] | 60 days [87] | 30 days standard, 72 hours expedited [88] |
| Medicaid outpatient drugs | An answer by telephone or other telecommunication within 24 hours; a 72-hour supply in an emergency [89] | | | |
| Medicare Part D drugs | 72 hours standard, 24 hours expedited [90] | | 65 days from the date of the notice (60 days from receipt) [91][92] | 7 days standard, 72 hours expedited [91] |
| Employer plans (ERISA) | 15 days standard, 72 hours urgent [8] | One 15-day extension [93] | At least 180 days [8] | 30 days before the service, 72 hours urgent [8] |
| Original Medicare listed programs | Outpatient list, equipment and surgery center demonstration: 7 calendar days, 2 business days expedited. Scheduled ambulance: 7 days, no expedited review. WISeR, home health and rehabilitation review choice and probationary equipment PA: see section 2 [11][12][13][19] | | A non-affirmed request (Original Medicare's term for a PA not approved) cannot be appealed: the provider corrects it and resubmits. Appeals start after a claim denial: 120 days to file a redetermination [9][94] | Redetermination by the contractor within 60 days [94] |
| Washington state-regulated plans (an example of a state law) | Electronic requests: 3 calendar days excluding holidays, 1 expedited. Other requests: 5 calendar days, 2 expedited [34] | | | |

**When the payer asks for more information.** The decision deadline can be extended. Medicaid managed care plans may extend a standard decision by up to 14 calendar days. Medicare Advantage plans may extend by up to 14 calendar days only in set cases, such as when the patient asks. Employer plans may take one 15-day extension and must give at least 45 days to supply what is missing [17][79][93].

**How the payer asks for more documents.** In an electronic answer that pends a request, the payer can name the documents it still needs, by code [95]. Some electronic channels pair documents with the request on a short clock: Original Medicare's esMD system, for example, warns after 2 business days without documents and cancels the request after 4 [65]. Deadlines for answering a payer's request for more information are set by each payer and rule (for employer plans, at least 45 days, above). Electronic attachments for PA have no single federal standard today: the 2026 federal attachments rule covers claims only and says "we are not adopting an attachments standard for prior authorization at this time" [96]. Payers use X12 275 attachments, portal uploads, fax, or for ePA payers the FHIR guides [97][98].

**Who may deny.** In Medicare Advantage, a denial on medical necessity must be reviewed by a physician or other appropriate health care professional before it is issued [47]. An algorithm or AI may assist the plan, but the decision must rest on "the individual patient's circumstances" [99]. Several states set similar rules for private insurers: California (SB 1120) and Maryland (HB 820) bar an AI tool from denying, delaying or modifying care, Nebraska (LB 77) bars it from being the sole basis, and Arizona requires the medical director to review each medical-necessity denial individually [44][100][101][102].

**Why requests are denied, and the evidence that prevents it.** In an electronic answer (X12 278 or the FHIR guides), a denial carries a reason code from a standard list, X12 code list 886, and from 2026 an ePA payer's denial must also give a specific reason in words [103][30].

| Reason | Example codes | What prevents it |
| :-- | :-- | :-- |
| Medical necessity not met | 0F, 0G, 0R, 36 | Notes that answer the payer's criteria, signed, and the payer's questionnaire completed. One state Medicaid program tells providers to "document all relevant clinical aspects" [104] |
| Information missing or not received | 0U (pended), 0P, 35 | A complete package at first submission, answered before the deadline: legible, current records and a signed order [104][65] |
| Conservative treatment not shown | 44 | A dated record of each treatment tried, how long, and its result (KANINI analysis; the code text names the failure [103]) |
| Not covered, out of network, patient not eligible | 0M, 09, 53 | A benefit, network and eligibility check before submitting (KANINI analysis; code texts from [103]) |
| No prior approval | 0N | Running the "is PA needed?" check before the service (KANINI analysis) |

### Step 5. Follow-up: confirmation, peer-to-peer and appeals

**Before the service.** Staff confirm the approval, the dates of service and the codes, and for Original Medicare the tracking number (UTN) that goes on the claim (section 6, paths 2 and 3).

**After a denial.** The clinician can ask for a peer-to-peer call, a phone conversation with the plan's physician reviewer; when it can be asked for differs by plan (section 6, path 2). If the denial stands, the patient, or the provider for the patient, can appeal, using the time limits in step 4.

**Appeals.** For employer plans under ERISA, internal appeals must be decided within 72 hours (urgent) or 30 days (before the service). After that, plans that are not grandfathered must offer an external review by an independent reviewer, whose decision binds the plan [8][105]. Medicare Advantage figures on appeals are in section 1.

**Appeal levels by payer type.**

| Payer | Levels after a denial |
| :-- | :-- |
| Original Medicare | A non-affirmed PA is resubmitted, not appealed; appeal rights start once the claim is denied [9]. Then five levels: contractor redetermination, Qualified Independent Contractor reconsideration, Office of Medicare Hearings and Appeals, Medicare Appeals Council, federal district court [106]. If a service is expected to be denied as not reasonable and necessary, the provider gives the patient an Advance Beneficiary Notice before the service (section 3, step 1) [51] |
| Medicare Advantage | The plan's reconsideration, an Independent Review Entity, an administrative law judge, the Medicare Appeals Council, federal court [107] |
| Medicaid managed care | One internal plan appeal (60 days to file; decided in 30 days or 72 hours), then a state fair hearing, requested within 90 to 120 days of the plan's appeal resolution notice. A provider may appeal for the patient only with the patient's written consent and where state law allows [87][88][108] |
| Medicaid, all | A state must grant a fair hearing on a PA decision, including a cut to services under a current approval [85][109] |
| Employer plans (ERISA) | Internal appeal, then external review for plans that are not grandfathered (above) |

---

## 4. Where the care happens: the six paths

A **path** describes how a PA request flows in one kind of care setting: when the request happens, which steps come first, and which people do them. The path depends on where and how the care is given, not on who pays.

Settings, services and payers combine into hundreds of cases, but only four things change the flow itself (KANINI analysis):

- **clinical timing:** an emergency, or a hospital stay that the payer reviews while it is going on;
- **the benefit:** pharmacy drugs run on their own process and standard;
- **who holds the request:** the clinician who orders the service is not the organization that performs and bills it;
- **a discharge:** a move from the hospital to post-acute care.

Clinical timing gives two paths, emergency (path 1) and a stay reviewed while it goes on (path 5); each of the other three gives one; and a scheduled service with none of them is path 2. Everything else, such as the payer or the specific service, changes only a detail inside a step.

**The six paths:**

1. **Emergency and post-stabilization.** *What:* care that starts with an emergency, and the hospital stay that may follow. *When:* the patient arrives with an emergency, usually at an emergency department. No PA applies to screening and stabilizing; the plan is notified afterwards, and some plans must approve care after stabilization, usually through a phone call answered within an hour.
2. **Scheduled outpatient.** *What:* a planned service with no hospital stay, done by the organization whose clinician orders it. *When:* a procedure in an office, a hospital outpatient department or a surgery center; an infused or injected drug given by a clinician; therapy; a lab test done by the ordering organization's own lab. PA is asked for when the service is ordered or booked.
3. **Split ownership.** *What:* one organization orders the service and another performs and bills it. *When:* a lab or genetic test sent to an outside lab, a scan at a separate imaging center, equipment from a DME supplier, or scheduled non-emergency ambulance. Either the ordering office or the performing organization requests PA, depending on the payer and the service.
4. **Pharmacy-benefit drugs.** *What:* a drug the patient fills at a retail or mail pharmacy. *When:* PA is started when the drug is prescribed, or when the pharmacy's claim is rejected because PA is missing.
5. **Elective inpatient admission.** *What:* a planned hospital admission. *When:* a planned surgery or medical stay. PA comes before admission, the plan is notified at admission, and the plan reviews the stay while it lasts.
6. **Post-acute transition.** *What:* a move from the hospital to a skilled nursing facility, rehabilitation facility, long-term care hospital or home health. *When:* during discharge planning, while the patient is still in hospital.

```mermaid
flowchart TD
    S(["Order, booking<br/>or arrival"]) --> E{"Emergency screening<br/>or stabilizing?"}
    E -- Yes --> P1["Path 1: Emergency<br/>No PA for screening and<br/>stabilizing; then notice and<br/>post-stabilization rules"]
    E -- No --> W{"Where is the care,<br/>and what is it?"}
    W -- "Procedure, infusion or therapy<br/>in a clinic, hospital outpatient<br/>department or surgery center" --> P2["Path 2: Scheduled outpatient<br/>PA at order entry<br/>or scheduling"]
    W -- "A drug" --> D{"Medical or<br/>pharmacy benefit?"}
    D -- "Medical: given<br/>by a provider" --> P2
    D -- "Pharmacy: filled at a<br/>retail or mail pharmacy" --> P4["Path 4: Pharmacy drug<br/>PA at prescribing, or when<br/>the claim rejects (code 75)"]
    W -- "Ordered by one organization,<br/>performed and billed by another" --> P3["Path 3: Split ownership<br/>Who must request?<br/>The office or the supplier"]
    W -- "Planned hospital stay" --> P5["Path 5: Inpatient stay<br/>PA, notice at admission,<br/>review during the stay"]
    W -- "Discharge from a stay<br/>to post-acute care" --> P6["Path 6: Post-acute move<br/>The case manager plans it;<br/>PA during discharge planning"]
    classDef path fill:#E8F1F8,color:#231F20,stroke:#0072B4
    class P1,P2,P3,P4,P5,P6 path
```

Sources: emergency rules [110][111][112][113]; the pharmacy claim reject [114]; who must request on path 3 [13][48][115]; discharge planning [116].

| Path | Examples | When PA happens | Main difficulty today |
| :-- | :-- | :-- | :-- |
| **1. Emergency** | Emergency department visit; admission from it | Never for screening and stabilizing. After that: notice of the admission, and for some payers approval of care after stabilization | Notice deadlines and post-stabilization rules differ by payer [117][111][112] |
| **2. Scheduled outpatient** | A procedure in an office, hospital outpatient department or surgery center; an infused drug; therapy | When the service is ordered or scheduled | Knowing whether PA is needed at all: 63% of physicians say this is hard for drugs and 62% for medical services [1] |
| **3. Split ownership** | Outside lab or genetic test; separate imaging center; DME; scheduled ambulance | When the service is ordered, or by the supplier before delivery | It is unclear who submits: the supplier for Medicare DME, the ordering office for some imaging [48][115] |
| **4. Pharmacy drug** | A drug filled at a retail or mail pharmacy | When the drug is prescribed, or when the pharmacy claim is rejected | Only 24% of physicians say their EHR offers ePA for drugs [1] |
| **5. Inpatient stay** | A planned surgery with a hospital stay | Before admission, at admission (notice), and during the stay (review) | PA and notice run on different deadlines; late notice can reduce payment [117] |
| **6. Post-acute move** | Hospital to a skilled nursing facility, rehabilitation facility, long-term care hospital or home health | During discharge planning | The patient waits in hospital for the decision. In an OIG review of 19 Medicare Advantage plans, 95% of appealed skilled nursing facility denials were overturned [118] |

**Which services need PA, by type.** The kind of service decides who usually reviews it and which path it follows. Groups follow the CMS program lists and one large payer's published list [10][119].

| Service type | Original Medicare PA? | Under the federal ePA rule? | Usual reviewer at private and Medicare Advantage plans | Path |
| :-- | :-- | :-- | :-- | :-- |
| Advanced imaging (MRI, CT, PET) | No. Medicare's imaging appropriate-use program was rescinded from 1 January 2024 (partly verified) [120] | Yes [30] | The plan, or a radiology benefit manager; some plans also review the site of care, which steers scans to separate imaging centers [33] | 2, or 3 at a separate imaging center |
| Surgery and procedures | Only listed services: the hospital outpatient list, the surgery center demonstration and the WISeR model [11][18][121] | Yes [30] | The plan; Aetna lists orthopedic and spine surgery, cardiology procedures and neurostimulators [119] | 2, or 5 with a stay |
| Genetic and molecular lab tests | No PA (MolDX registration and coverage rules instead; partly verified) | Yes [30] | The plan, or a lab benefit manager [32] | 3, or 2 in the organization's own lab |
| Drugs given by a clinician (medical benefit) | Botulinum toxin in the outpatient and surgery center programs only [11][18] | No: drugs are excluded [30] | The plan's medical review | 2 |
| Pharmacy drugs | Through Part D plans | No: drugs are excluded [30] | The plan or its pharmacy benefit manager | 4 |
| Durable medical equipment | Yes, for items on a required list [12] | Yes [30] | The plan | 3 |
| Post-acute stays | No PA; review before the claim for rehabilitation facilities and home health in some states [27][23] | Yes [30] | The plan, sometimes a post-acute vendor [122] | 6 |
| Therapy (physical, occupational, speech) | No | Yes [30] | The plan or a delegated vendor; for example UnitedHealthcare Medicare Advantage in some Arizona and California plans from 1 February 2026 [123] | 2 |
| Non-emergency ambulance | Repeated scheduled trips only [13] | Yes [30] | The plan | 3 |

---

## 5. How a case is placed

Three questions place any case. Each answers a different part, so the answers combine rather than compete.

| Question | It decides | Example |
| :-- | :-- | :-- |
| Where is the care, and what is it? | The **path**: the order of the steps and who does them | An infused drug in a hospital outpatient department is path 2 |
| Who pays? | The **route**: the channel and the deadline | A Medicare Advantage plan is an ePA payer: 7 days for a standard decision, FHIR PA API from 2027 |
| What is the service, and which plan? | The **evidence** to gather | IV iron: one plan wants two preferred irons tried first, another wants recent lab results (section 8) |

**Setting and service to path.**

| Setting | Service | Path |
| :-- | :-- | :-- |
| Emergency department | Screening and stabilizing treatment | 1 |
| Emergency department | Admission to stabilize | 1, then 5 for the rest of the stay (KANINI analysis) |
| Physician office or clinic | Procedure done in the office | 2 |
| Physician office or clinic | Drug infused or injected in the office (medical benefit) | 2 |
| Physician office or clinic | Imaging done in its own department | 2 |
| Physician office or clinic | Imaging at a separate imaging center | 3 |
| Physician office or clinic | Outside lab test, including genetic tests | 3 |
| Physician office or clinic | Equipment from a DME supplier | 3 |
| Physician office or clinic | Drug filled at a pharmacy | 4 |
| Hospital outpatient department | Scheduled procedure, infusion or therapy | 2 |
| Hospital outpatient department or clinic | Lab test done in its own lab, including genetic tests | 2 (KANINI analysis) |
| Ambulatory surgery center | Scheduled procedure | 2 |
| Ambulance supplier | Repeated scheduled non-emergency transport | 3 |
| Home health agency | Home health without a hospital stay before it | 3 |
| Hospital inpatient | Planned surgery or medical stay | 5 |
| Hospital inpatient | Move to a skilled nursing facility, rehabilitation facility, long-term care hospital or home health | 6 |
| Hospital outpatient or surgery center | Procedure that ends in an admission | 2, then 5 for the rest of the stay |
| Hospital | Observation stay | An outpatient status; it needs path 5's admission notice only if the patient is admitted |
| Nursing facility | Long-term custodial stay paid by Medicaid | Not a hospital PA path: the state decides the level of care |
| Specialty hospital | Any | 2 or 5, by service |

**Cases that move between paths.** Some cases start on one path and continue on another.

```mermaid
flowchart LR
    P1["Path 1<br/>Emergency"] -- "Admitted:<br/>the rest of the stay" --> P5["Path 5<br/>Inpatient stay"]
    P1 -- "Later or unrelated care:<br/>normal PA rules" --> L["Path 2, 3 or 5,<br/>by service"]
    P2["Path 2<br/>Scheduled outpatient"] -- "Ends in an admission:<br/>payers want notice" --> P5
    OB["Observation:<br/>an outpatient status"] -- "Changed to inpatient:<br/>admission notice" --> P5
    P5 -- "Discharge to<br/>post-acute care" --> P6["Path 6<br/>Post-acute move"]
    classDef path fill:#E8F1F8,color:#231F20,stroke:#0072B4
    class P1,P2,P5,P6 path
```

- An outpatient surgery that ends in an admission is treated as an admission that needs notice: within 24 hours at one plan, and by 6 p.m. the next business day for a change in level of care at another [124][125]. If the surgeon does more than was approved, the new procedure codes are not on the approval [126].
- Observation is a hospital outpatient status, not an admission [127]. At one group of Louisiana Medicaid plans, observation up to 48 hours needs no notice or approval, observation past 48 hours needs approval, and a change to inpatient needs notice within one business day of the order to admit [128].
- After an emergency, elective follow-up after discharge and non-emergency transport fall under normal PA rules (KANINI analysis). A Medicare Advantage plan is not responsible for an unrelated non-emergency problem treated during an emergency [129].
- Imaging at a separate imaging center is path 3 when the center is a different organization from the ordering clinician; imaging in the clinic's own department is path 2 [48].
- Specialty hospitals follow path 2 or 5 by service; no public source sets PA rules specific to them.
- Long-term custodial nursing home care paid by Medicaid is not path 6: each state defines the nursing facility level of care. Under North Carolina Medicaid managed care, the nursing facility submits the PA, the plan approves the level of care, and the county decides financial eligibility [130][131].

---

## 6. The six paths in detail

Each path below starts with what it is and when it applies, then a swimlane diagram: one lane for each role that does the work today, and one for the payer. Green boxes are a decision or signature by a person; blue boxes are the payer. Where a box names a payer, a state or "one plan", it is an example from the sources used: other plans may use other channels and deadlines, and not every plan's channels could be checked. Key facts follow each diagram.

### Path 1: Emergency and post-stabilization

**What it is and when it applies.** The patient arrives with an emergency. Federal law requires the hospital to screen and stabilize the patient, and no payer may require PA for that care. PA rules start again only after the patient is stable: the hospital notifies the plan of an admission, and Medicare Advantage and Medicaid managed care plans that do not answer a request for care after stabilization within one hour must pay for that care.

```mermaid
flowchart LR
    subgraph CL["Treating clinician"]
        T["Screening and stabilizing<br/>treatment: no PA<br/>on any route"]
        D["Decides the patient<br/>is stable: the decision<br/>binds the plan"]
    end
    subgraph HS["Hospital staff"]
        AD{"Admitted?"}
        L["Later or unrelated care:<br/>normal PA rules"]
        N["Notify the plan of the admission<br/>by its channel. Examples (other<br/>plans differ): UnitedHealthcare<br/>(commercial, Individual Exchange,<br/>Medicare Advantage): portal or X12 278 only,<br/>24 hours. Aetna: phone or EDI,<br/>2 business days"]
        Q["Medicare Advantage or<br/>Medicaid managed care:<br/>request approval, mostly<br/>by phone to the plan's line<br/>(federal rules name no<br/>channel; one plan also<br/>takes fax). Michigan<br/>Medicaid: clinical status<br/>and treatment plan"]
        U["Continued-stay review:<br/>updates on dates the plan sets.<br/>Examples (other plans differ):<br/>one Louisiana Medicaid plan:<br/>its reviewer contacts the hospital<br/>by phone, fax, email or on site.<br/>UnitedHealthcare: new clinical<br/>information by fax or portal;<br/>a request to reconsider<br/>by phone only"]
    end
    subgraph PY["Payer reviewer"]
        P["Answer within 1 hour<br/>(30 minutes for DMHC-licensed<br/>plans in California,<br/>not Medicare Advantage).<br/>No answer: the plan pays<br/>for care to maintain, improve<br/>or resolve the stable condition"]
        E["The plan's duty ends at<br/>takeover, transfer,<br/>agreement or discharge"]
    end
    T --> D --> AD
    AD -- No --> L
    AD -- Yes --> N --> U
    AD -- Yes --> Q --> P --> E
    P --> U
    classDef person fill:#C5DD6F,color:#231F20,stroke:#C5DD6F
    classDef payer fill:#0072B4,color:#fff,stroke:#0072B4
    class D person
    class P,E payer
```

**How it is done today.**

| Interaction | Who | Channel today | What is sent or asked | Deadline |
| :-- | :-- | :-- | :-- | :-- |
| Screening and stabilizing | Treating clinician | No request: no PA on any route [110] | Nothing | None |
| Notice of the admission | Hospital staff | Varies by payer. UnitedHealthcare commercial, Individual Exchange and Medicare Advantage: its portal tool or an X12 278 notification only, not phone or fax except where state law requires [117]. Aetna: phone or EDI through its portal [132]. One UnitedHealthcare Medicaid plan: X12 278, portal, phone or fax [133] | That the patient was admitted; at one plan, clinical information at the call or within 24 hours [125] | UnitedHealthcare: 24 hours on weekdays, and by 5 p.m. the next business day for weekend and holiday admissions [117]; two business days (Aetna); 48 hours (one UnitedHealthcare Medicaid plan, 2025) [134][132][133] |
| Approval of care after stabilization (Medicare Advantage, Medicaid managed care) | Hospital staff with the treating physician | Mostly a phone call to the plan's line. Federal rules name no channel [129]. Michigan Medicaid requires non-contracted hospitals to make and document these requests by telephone [135]; California requires its DMHC-licensed plans to give hospitals one 24-hour phone number [136]; one plan runs a 24/7 line [137], and another takes the request by phone or by fax for the clinical notes [138]. No rule or plan page found names an API for this request | The patient's clinical status on arrival and the initial treatment plan (Michigan) [135] | 1 hour from the request, or the plan pays [111]; 30 minutes for DMHC-licensed plans in California, not Medicare Advantage [136] |
| Review during the stay | Hospital utilization review or case management, with the plan's reviewer | Varies by plan. At one Louisiana Medicaid plan, the plan's reviewer contacts the hospital by phone, fax, email or on site, on dates the plan sets [139]. At UnitedHealthcare, new clinical information goes by fax or its portal, unless its nurse reviews the hospital's EHR directly, and a request to reconsider a review with new information is made by phone only; the process may not be available in all states or markets [140] | Clinical updates | The next review date set by the plan |

- No payer type may require PA for emergency screening and stabilization, including inpatient care needed to stabilize [110][111][112][113]. Once screening is done and stabilizing treatment has started, the hospital may contact the plan, as long as care is not delayed [141].
- The one-hour rule applies to Medicare Advantage and Medicaid managed care. The plan also pays when it cannot be reached, or when it and the treating physician disagree and no plan physician is available [111][112].
- Private plans: care after stabilization from an out-of-network hospital stays emergency care, with no PA, until notice and consent conditions are met [113][142].
- Original Medicare has no PA program that covers emergency services [10][20].
- Main difficulty: notice deadlines and post-stabilization rules differ by payer and by kind of payer [117][132].

### Path 2: Scheduled outpatient, clinic and infusion

**What it is and when it applies.** A planned service with no hospital stay, where the organization whose clinician orders it also performs it. This covers procedures in an office, a hospital outpatient department or a surgery center, drugs infused or injected by a clinician, and therapy. Office staff request PA when the service is ordered or booked, and the hospital or center confirms the approval before the service.

```mermaid
flowchart LR
    subgraph CL["Ordering clinician"]
        O["Orders or books<br/>the service"]
        S["Signs the<br/>clinical answers"]
        PP["Peer-to-peer call,<br/>then a written appeal"]
    end
    subgraph OS["Physician office staff"]
        L["Look up: the payer's PA list<br/>or portal tool, or phone;<br/>eligibility by X12 270/271"]
        C["Collect this payer's<br/>documents: notes, labs,<br/>treatments tried"]
        SB["Submit by the plan's channel,<br/>such as portal, fax,<br/>X12 278 or phone;<br/>esMD for Original<br/>Medicare's listed services"]
    end
    subgraph HA["Hospital or center access staff"]
        CF["Call the payer, or check<br/>its portal, to confirm the PA,<br/>dates and codes before<br/>the service"]
    end
    subgraph PY["Payer reviewer"]
        R{"Review and decide:<br/>7 days standard,<br/>72 hours expedited<br/>(ePA payers except<br/>marketplace plans);<br/>Original Medicare list:<br/>7 days or 2 business days"}
    end
    O --> L --> C --> S --> SB --> R
    R -- "Approved: by the plan's<br/>channel, such as portal,<br/>X12 278 reply or letter" --> CF
    R -- "More information" --> C
    R -- Denied --> PP
    classDef person fill:#C5DD6F,color:#231F20,stroke:#C5DD6F
    classDef payer fill:#0072B4,color:#fff,stroke:#0072B4
    class S,PP person
    class R payer
```

**How it is done today.**

| Interaction | Who | Channel today | What is sent or asked | Deadline |
| :-- | :-- | :-- | :-- | :-- |
| Is PA needed? | Office staff | The payer's PA list or portal lookup tool, or a phone call; eligibility by X12 270/271 or portal [1][52] | Plan, service codes, site of care | Before the service is booked |
| Request | Office staff | Portal (the most common), X12 278 through a clearinghouse, phone or fax [4]; for Original Medicare's outpatient list, esMD, fax, mail or the contractor's portal [9] | The core data (section 3, step 2) with notes, results and treatments tried; the payer's questionnaire where it has one | |
| Decision | Payer | Portal status, X12 278 reply, fax letter or phone; Original Medicare sends a decision letter with a tracking number (UTN) [9] | Approved, partly approved, denied, pended or more information needed; a denial gives the reason (section 3, step 4) | 7 days or 72 hours (ePA payers except marketplace plans); 15 days or 72 hours (employer plans); 7 days or 2 business days (Original Medicare outpatient list); Part B drugs at Medicare Advantage 72 or 24 hours (section 3) |
| Confirm before the service | Hospital or center access staff | A call to the payer [49], or the payer's portal or verification tools [143] | The approval, dates of service and codes | Before the service; an Original Medicare UTN is valid for 120 days [9] |
| Peer-to-peer after a denial | Ordering clinician | A phone conversation with the plan's physician reviewer [144] | The clinical case | Windows vary: within 5 business days of the notice at one Medicaid plan, 14 business days at another, and, at the plans found, before an appeal is filed [145][146][147] |
| Appeal | Clinician or staff, for the patient | A written request, unless the plan accepts verbal ones [81] | The reasons and the supporting records | Section 3, step 4: deadlines at a glance |

- Deadlines: 7 calendar days for a standard decision and 72 hours for an expedited one for ePA payers from 2026 [7][148]; 7 calendar days, or 2 business days if expedited, for Original Medicare's hospital outpatient list [11]. Under Original Medicare, the tracking number on the approval must be on the hospital's claim [149].
- Lab tests done by the ordering organization's own lab, such as a hospital outpatient lab, stay on this path (KANINI analysis). Some payers tie lab PA to the setting: UnitedHealthcare commercial plans require PA for the BRCA gene tests 81162 and 81163 when "performed in an outpatient setting" [59].
- Who submits: usually the ordering physician's office; at one health system, plans require the physician to start requests for services the hospital schedules [150]. Some payers expect the hospital or the rendering provider to request or confirm the PA (path 3).
- The same procedure can need PA in one setting and not in another; Aetna reviews some procedures only when they are done in a hospital outpatient department [119].
- Original Medicare's hospital outpatient PA list has eight categories of service, such as eyelid surgery (blepharoplasty), cervical fusion with disc removal and facet joint interventions; eight more botulinum toxin codes are added to the existing botulinum toxin category from 1 July 2027 [11][151]. A voluntary surgery center demonstration in ten states (a center that does not request PA has its claims reviewed before payment) and the WISeR model in six states add PA or review for selected services [18][121].
- Drugs given by a clinician are outside CMS-0057-F [30]. The proposed rule CMS-0062-P would bring them onto the FHIR PA API from 1 October 2027, but its drug provisions are not yet final; only its health IT standards part was finalized [152][153].
- Main difficulties: 63% of physicians say it is hard to know whether PA is needed for drugs and 62% for medical services [1]. Physicians surveyed by the AMA in 2024 said the phone was the most common way they completed PA [154], while the CAQH Index, which counts requests, finds that providers most often use a portal [4]. If the surgeon treats more than was approved, the new codes are not on the approval and the claim is at risk [126].

### Path 3: Split ownership

**What it is and when it applies.** The clinician who orders the service works for one organization, and a different organization performs and bills it: an outside lab or genetic test, a separate imaging center, equipment from a DME supplier, or scheduled non-emergency ambulance. Depending on the payer and the service, either the ordering office or the performing organization requests PA, and the performing organization must confirm the approval before it goes ahead.

```mermaid
flowchart LR
    subgraph CL["Ordering clinician"]
        O["Orders a test, scan,<br/>equipment or transport"]
        S["Signs the<br/>clinical answers"]
    end
    subgraph OS["Physician office staff"]
        L["Who must request?<br/>Look it up by<br/>payer and service"]
        SO["Submit by the plan's<br/>channel, for example<br/>imaging at UnitedHealthcare"]
    end
    subgraph SL["Supplier, lab or center staff"]
        SS["Submit by esMD, mail,<br/>fax or the contractor's portal,<br/>for example Medicare DME<br/>and scheduled ambulance<br/>(7 days each)"]
        CF["Confirm the PA with<br/>the plan, then perform<br/>or deliver"]
    end
    subgraph PY["Payer reviewer or benefit manager"]
        R{"Review and decide;<br/>some benefit manager<br/>portals decide in real time"}
    end
    O --> L --> S
    S --> SO --> R
    S --> SS --> R
    R -- "Decision to<br/>the requester" --> CF
    classDef person fill:#C5DD6F,color:#231F20,stroke:#C5DD6F
    classDef payer fill:#0072B4,color:#fff,stroke:#0072B4
    class S person
    class R payer
```

**How it is done today.**

| Interaction | Who | Channel today | What is sent or asked | Deadline |
| :-- | :-- | :-- | :-- | :-- |
| Equipment under Original Medicare | DME supplier | esMD, mail, fax or the contractor's portal [28] | The order and the records showing need | 7 calendar days; 2 business days expedited [12] |
| Scheduled non-emergency ambulance under Original Medicare | Ambulance supplier | esMD, mail, fax or the contractor's portal [29] | Records showing that ambulance transport is needed | 7 calendar days; no expedited review [13] |
| Imaging or lab test at a private or Medicare Advantage plan | Ordering office, or the lab or center, by payer | The plan's portal, or the portal of its imaging or lab benefit manager, or phone; some benefit manager portals give real-time decisions [155][32][33] | The core data (section 3, step 2); for genetic tests, the family history | The payer's deadline for its route (section 3) |
| Confirm before the service | Imaging center or lab | With the plan; the source names no channel [48] | That the approval exists for this patient, test and date | Before the scan or test |
| Home health without a hospital stay (Original Medicare, review choice states) | Home health agency | esMD, mail, fax or the contractor's portal [22] | Records for each 30-day period | 10 business days [23][22] |

- Who submits differs: the supplier for Medicare DME [115]; ambulance suppliers under Medicare's ambulance program [13]; the ordering office for imaging at UnitedHealthcare, where the imaging center must confirm the PA before the scan [48]. For many genetic tests no public rule says who submits (open questions 6 and 12).
- Some plans hand lab and imaging review to benefit managers [32][33]. UnitedHealthcare requires labs to register their tests in its genetic test registry [156].
- Lab tests that need PA are mostly genetic and molecular tests. Aetna's Medicare PA list includes whole exome and whole genome sequencing [119]. Lab tests count as items and services under CMS-0057-F, so ePA payers' deadlines apply to them [30].
- Original Medicare has no PA for lab tests. For molecular tests, some contractors run MolDX, which works through test registration and coverage rules rather than PA (partly verified).
- Home health started from the community, without a hospital stay before it, belongs here. Under the Review Choice Demonstration, the home health agency chooses review before the claim or review after payment [23].
- Main difficulty: key evidence for genetic tests, such as the "complete family history (usually three-generation pedigree)" that UnitedHealthcare asks for [157], usually sits in clinical notes rather than structured data, and the performing organization needs an approval that it did not request (KANINI analysis).

**Lab test example: BRCA1 and BRCA2 genetic testing (CPT 81162, 81163, 81165).** The same test is treated differently by each payer:

| Payer | PA needed? | Who can be tested | Evidence asked for |
| :-- | :-- | :-- | :-- |
| Original Medicare | No | A patient with breast or ovarian cancer and a risk factor, not tested before with the same test [158]. In one contractor's region (LCD L36715, Novitas), testing a person without cancer "is considered not reasonable and necessary" [159] | The personal or family history that meets the criteria [159] |
| Aetna commercial | 81163 and 81165: yes. 81162: for Medicare Advantage members only [160] | People who meet the national cancer guideline (NCCN) criteria, once per lifetime; not people under 18 [161] | What shows the NCCN criteria are met; genetic counseling is not required for this test [161] |
| UnitedHealthcare commercial | 81162 and 81163: yes, when "performed in an outpatient setting"; 81165 is not on the list [59] | People with cancer (for example breast cancer at 65 or younger), and people without cancer with a risk score of 5% or more [157] | "Complete family history (usually three-generation pedigree)", earlier test results, and how the result will change care [157] |

### Path 4: Pharmacy-benefit drugs

**What it is and when it applies.** A drug the patient fills at a retail or mail pharmacy, paid under the pharmacy benefit and reviewed by the plan or its pharmacy benefit manager. PA starts either when the prescriber sends the prescription, or when the pharmacy's claim is rejected because PA is missing. The prescriber then sends the request, usually electronically through the EHR.

```mermaid
flowchart LR
    subgraph PR["Prescriber and office staff"]
        RX["Prescribes; checks<br/>formulary and benefit<br/>rules in the EHR"]
        PA["Start PA by a channel<br/>the plan takes: SCRIPT<br/>ePA in the EHR, web ePA<br/>portal, phone or fax"]
        S["Prescriber signs"]
        AP["Appeal (Part D:<br/>decision in 7 days,<br/>72 hours expedited)"]
    end
    subgraph PH["Pharmacist"]
        RJ["Claim rejects at the<br/>pharmacy: code 75,<br/>PA required"]
        FL["Fills"]
    end
    subgraph PY["Payer or PBM reviewer"]
        R{"Approve, deny or ask for<br/>more information: Part D<br/>72 hours (24 expedited);<br/>Medicaid 24 hours"}
    end
    RX --> RJ --> PA
    RX -- "ePA at prescribing" --> PA
    PA --> S --> R
    R -- Approved --> FL
    R -- "More information" --> PA
    R -- Denied --> AP
    classDef person fill:#C5DD6F,color:#231F20,stroke:#C5DD6F
    classDef payer fill:#0072B4,color:#fff,stroke:#0072B4
    class S person
    class R payer
```

**How it is done today.**

| Interaction | Who | Channel today | What is sent or asked | Deadline |
| :-- | :-- | :-- | :-- | :-- |
| Is PA needed? | Prescriber | The formulary and benefit check in the EHR [31], or the pharmacy claim rejects with code 75 [114] | The drug and the patient's plan; at the pharmacy, the claim for the drug | At the moment of prescribing or filling |
| Request | Prescriber and office staff; in some programs the pharmacy | Varies by drug plan: NCPDP SCRIPT ePA in the EHR, a web ePA portal, fax, mail, or phone where the plan accepts it [31][45][46]. One state Medicaid drug program refuses phone requests and lets pharmacies submit through its portal or an NCPDP transaction [45]; one Medicare drug plan takes requests by phone, or a form by mail or fax [46] | The drug, diagnosis, drugs tried before and lab results; for an exception, the prescriber's supporting statement | Part D: 72 hours, 24 hours expedited [90]; Medicaid: an answer within 24 hours by telephone or telecommunication [89] |
| Decision | Payer or PBM | A SCRIPT response, or by phone, fax or letter [31][46] | Approved or denied; a denial gives the reason | As above |
| Appeal | Prescriber or patient | SCRIPT appeal transaction [31], or a written request | The reasons for the appeal and the prescriber's supporting statement | Part D redetermination: 7 days, 72 hours expedited [91] |

- In the NCPDP SCRIPT standard, the prescriber prepares and submits the request and the payer decides; appeals also run in SCRIPT [31]. In one CMS program, a rejected pharmacy claim (reject code 75, "Prior Authorization Required") tells the pharmacy to start PA with the prescriber by ePA or fax [114].
- Medicare Part D plans (Medicare's pharmacy drug coverage) have had to support ePA since 2022 [162].
- CMS-0057-F excludes all drugs [30]. The proposed rule CMS-0062-P would require SCRIPT ePA for pharmacy drugs at Medicaid, CHIP and federal marketplace plans from 1 October 2027 (Part D already requires it); its drug provisions are not yet final [152][153].
- Main difficulties: only 24% of physicians say their EHR offers ePA for drugs, and 27% say the drug PA information in it is "rarely or never accurate" [1].

### Path 5: Elective inpatient admission with concurrent review

**What it is and when it applies.** A planned hospital stay, such as surgery with an admission. Three things happen on separate deadlines: PA before the admission, notice to the plan at admission, and the plan's review while the patient stays (concurrent review), which can end in a decision that the stay is no longer needed.

```mermaid
flowchart LR
    subgraph PH["Admitting physician"]
        PL["Decides on admission;<br/>Medicare Advantage plans<br/>should defer to this"]
        PP["Peer-to-peer call<br/>before discharge,<br/>then appeal"]
    end
    subgraph OS["Physician office staff"]
        RQ["Request PA before<br/>admission by the plan's<br/>channel, such as portal,<br/>X12 278, phone or fax"]
    end
    subgraph HS["Hospital staff"]
        NT["Confirm the PA; notify at<br/>admission by the plan's channel.<br/>Examples (other plans differ):<br/>UnitedHealthcare: portal or<br/>X12 278 only, 24 hours.<br/>Aetna: phone or EDI,<br/>2 business days"]
        CU["Clinical updates on dates<br/>the plan sets. Examples (other<br/>plans differ): one Louisiana<br/>Medicaid plan: its reviewer<br/>contacts the hospital by phone,<br/>fax, email or on site.<br/>UnitedHealthcare: new clinical<br/>information by fax or portal;<br/>a request to reconsider<br/>by phone only"]
        UR["The hospital's own<br/>utilization review,<br/>for Medicare and<br/>Medicaid patients"]
    end
    subgraph PY["Payer reviewer"]
        R0["PA decision before<br/>admission: 7 days or<br/>72 hours (ePA payers)"]
        R1["Decision on the stay after<br/>notice. Example, UnitedHealthcare:<br/>1 business day after complete<br/>information (partly verified).<br/>Medicare Advantage:<br/>two-midnight benchmark"]
        R2{"Continued-stay<br/>decision"}
    end
    PL --> RQ --> R0 --> NT --> R1 --> CU --> R2
    R2 -- "Next review date" --> CU
    R2 -- Denied --> PP
    NT -.-> UR
    classDef person fill:#C5DD6F,color:#231F20,stroke:#C5DD6F
    classDef payer fill:#0072B4,color:#fff,stroke:#0072B4
    class PL,PP person
    class R0,R1,R2 payer
```

**How it is done today.**

| Interaction | Who | Channel today | What is sent or asked | Deadline |
| :-- | :-- | :-- | :-- | :-- |
| PA before admission | Physician office or hospital access staff | Portal, X12 278, phone or fax (section 3, step 3) | The core data, plus the type of admission and the expected length of stay [63] | 7 days or 72 hours (ePA payers except marketplace plans); 15 days or 72 hours (employer plans) |
| Notice at admission | Hospital staff | Varies by payer: UnitedHealthcare portal or X12 278 only [117]; Aetna phone or EDI [132]; one Medicaid plan: X12 278, portal, phone or fax [133] | That the patient was admitted; clinical information at one plan [125] | 24 hours (UnitedHealthcare), two business days (Aetna) [134][132] |
| Decision on the stay | Payer | Portal, X12 278 reply, fax or phone | Inpatient approved, or denied; a denial can lead to observation status or a peer-to-peer call | UnitedHealthcare (commercial, Individual Exchange and Medicare Advantage): 1 business day after complete clinical information [134] (partly verified) |
| Review during the stay | Hospital utilization review or case management, with the plan's reviewer | Varies by plan. At one Louisiana Medicaid plan, the plan's reviewer contacts the hospital by phone, fax, email or on site, on review dates it sets [139]. At UnitedHealthcare, new clinical information goes by fax or its portal, unless its nurse reviews the hospital's EHR directly, and a request to reconsider a review with new information is made by phone only; the process may not be available in all states or markets [140] | Clinical updates | Each review date |
| Peer-to-peer on a denied stay | Admitting physician | A phone conversation with the plan's physician | The clinical case | Before discharge, at one plan [147] |
| Appeal of a decision during the stay | Physician or hospital, for the patient | Written request, or expedited by phone where the plan accepts it | The reasons and the clinical records | Medicare Advantage expedited reconsideration: 72 hours [82]; appealable from 2026 [163] |
| Observation notice | Hospital staff | The written MOON notice to the patient | That the patient is an outpatient under observation, not admitted, and what that means for the patient's costs | When observation passes 24 hours, no later than 36 hours [164] |

- Aetna lists "Inpatient stays (except hospice)" as needing PA [119]; Original Medicare has no PA for admissions (inferred from the CMS program list) [10].
- After notice, UnitedHealthcare decides within 1 business day of receiving complete clinical information, for its commercial, Individual Exchange and Medicare Advantage plans [134][165] (partly verified: the 2026 guide's text was read only in a quoted copy). Late notice reduces payment under some contracts [117].
- Medicare Advantage plans must follow Medicare's inpatient admission criteria (42 CFR 412.3), including the two-midnight benchmark [99]. From 2026 they may reopen an approved admission only for obvious error or fraud, and decisions during a stay can be appealed [163]. An approval given before or during the stay cannot later be withdrawn for lack of medical necessity [166].
- At one Medicaid managed care plan, the plan sets each next review date, and it never falls after the expected discharge date [167][139]. Under Original Medicare no payer review during the stay was found; the hospital runs its own utilization review through a committee of two or more practitioners [168].
- Observation is an outpatient status, not an admission. Medicare patients receive the MOON notice when observation runs more than 24 hours, no later than 36 hours after it starts [127][164].
- An outpatient case that ends in an admission follows path 2 up to the procedure and this path afterwards; payers treat it as an admission that needs notice [124][133][125].

### Path 6: Post-acute transition

**What it is and when it applies.** A patient in hospital needs care after discharge: a skilled nursing facility, an inpatient rehabilitation facility, a long-term care hospital or home health. The physician chooses the setting, the case manager plans the discharge, and either the hospital or the receiving facility requests PA, depending on the payer. The patient waits in hospital until the payer decides.

```mermaid
flowchart LR
    subgraph PH["Physician"]
        CH["Chooses the setting:<br/>nursing facility, rehab,<br/>long-term care hospital<br/>or home health"]
    end
    subgraph CM["Case manager"]
        DP["Plans the discharge<br/>early, to avoid delay"]
        CK["Check: does this<br/>payer need PA<br/>for this setting?"]
        SB["Submit PA by the plan's channel.<br/>Example, UnitedHealthcare<br/>Medicare Advantage, nursing<br/>facility: portal, phone or fax,<br/>up to 48 hours before discharge,<br/>with history and physical, progress<br/>notes, therapy evaluations and<br/>case management notes"]
        AL["Appeal or<br/>another setting"]
    end
    subgraph RF["Receiving facility"]
        AC["Accepts the patient;<br/>sends continued-stay<br/>updates (UnitedHealthcare:<br/>through its portal)"]
        OM["Original Medicare: no PA,<br/>except review choice states:<br/>the rehab facility or home<br/>health agency submits by esMD,<br/>mail, fax or the portal"]
    end
    subgraph PY["Payer reviewer"]
        R{"Review and decide,<br/>while the patient<br/>waits in hospital"}
    end
    CH --> DP --> CK
    CK -- "Plan needs PA" --> SB --> R
    CK -- "Original Medicare" --> OM
    R -- Approved --> AC
    R -- Denied --> AL
    classDef person fill:#C5DD6F,color:#231F20,stroke:#C5DD6F
    classDef payer fill:#0072B4,color:#fff,stroke:#0072B4
    class CH,AL person
    class R payer
```

**How it is done today.**

| Interaction | Who | Channel today | What is sent or asked | Deadline |
| :-- | :-- | :-- | :-- | :-- |
| Request for a skilled nursing facility (UnitedHealthcare Medicare Advantage) | The discharging hospital or the receiving facility [169] | The plan's portal, phone or fax [169] | History and physical, recent physician progress notes, physical, occupational and speech therapy evaluations and notes, and case management notes [170] | Submitted up to 48 hours before discharge [170]; the plan decides within its Medicare Advantage deadline (section 3) |
| Continued stay at the facility | Receiving facility | The same portal, as continued-stay requests [170] | Therapy and medical notes | On the plan's review dates |
| Nursing facility stays under two state programs | The nursing facility | The state program's channel [131][171] | Level-of-care information | Per program |
| Original Medicare | Rehabilitation facility or home health agency, in review choice states | esMD, mail, fax or the contractor's portal [26][22] | Records for the stay or the 30-day period | Rehabilitation facility: 2 business days; home health: 10 business days [26][22] |

- Original Medicare has no PA for skilled nursing facility or long-term care hospital stays; rehabilitation facilities and home health use review before the claim in listed states [27][23]. Medicare Advantage plans may require PA, for example UnitedHealthcare in certain plans [122].
- Who submits depends on the payer: at UnitedHealthcare Medicare Advantage, the discharging hospital or the nursing facility, by the plan's portal, phone or fax [169]; in two state programs, the nursing facility [131][171].
- If the physician orders a setting and the patient meets Medicare's criteria for it, a Medicare Advantage plan cannot deny admission to it or redirect the care to another setting. A prediction of the length of stay alone must not be used to end post-acute services [99]. Patients new to a plan get a 90-day transition period [172].
- In an OIG review of 19 Medicare Advantage plans, 12% of requests for skilled nursing facility admission were denied in June 2024; 18% of the denials were appealed, and 95% of those were overturned. Requests for nursing home residents were denied 40% of the time, against 11% for other patients [118].
- Long-term custodial care paid by Medicaid is not this path: the state decides the level of care [130].

---

## 7. Emergency care

The common statement that emergencies need no PA is correct at its core but too broad: screening and stabilizing need no PA, but several other rules still apply around them.

**What holds.**

| Payer type | Rule | Source |
| :-- | :-- | :-- |
| All, as a hospital duty under EMTALA | The hospital may not seek authorization for screening or stabilizing until screening is done and stabilizing treatment has started. It may ask about insurance at registration if that causes no delay | [173][110] |
| Medicare Advantage | The plan pays regardless of prior authorization, using the prudent layperson test, whatever the final diagnosis | [174][111] |
| Medicaid managed care | Coverage without regard to prior authorization. The plan may not refuse to cover emergency services because it was not notified within 10 calendar days | [175][112] |
| Private plans, including older "grandfathered" plans | No PA, even out of network | [176][113][177] |
| Original Medicare | No PA program covers emergency services | [10][20] |

Emergency services include inpatient care needed to stabilize the patient: Medicare Advantage covers inpatient and outpatient services needed to stabilize, and private plan rules cover stabilizing care in any department of the hospital. The treating physician decides when the patient is stable, and that decision binds the plan [111][112][113].

**What still applies.**

| Rule | Detail | Source |
| :-- | :-- | :-- |
| Contact with the plan | Once screening is done and stabilizing treatment has started, the hospital may seek authorization from the plan, as long as care is not delayed | [141] |
| Notice of admission | Notice is not PA: it tells the plan about the admission without asking for approval. UnitedHealthcare (commercial, Individual Exchange and Medicare Advantage): within 24 hours on weekdays, and by 5 p.m. the next business day for weekend and holiday admissions [117]; when coverage details are not known at admission, the time runs from when they are known [117]. Aetna: within two business days for admissions through the emergency department | [134][165][132] |
| Care after stabilization: Medicare Advantage and Medicaid managed care | Approval in advance applies. While waiting up to 1 hour for the answer, care to keep the patient stable is covered. If the plan does not answer within 1 hour, cannot be reached, or disagrees with the treating physician when no plan physician is available, it pays for care to maintain, improve or resolve the stabilized condition [111]. This duty ends when a plan physician takes over, the patient is transferred, the plan and the physician agree, or the patient is discharged | [111][112] |
| Channel for the one-hour request | Mostly by phone to the plan's line in the state rules and plan pages found; one plan also takes fax for the clinical notes. Federal rules name no channel, and no rule or plan page found names an API for it. What is asked and how the time is recorded: section 6, path 1, and open question 11 | [129][135][136][138] |
| Care after stabilization: private plans | Out-of-network care stays emergency care, with no PA, until the patient can travel by non-emergency transport, notice and consent are given, and the patient is able to consent. Notice and consent never apply to unforeseen urgent needs | [113][142] |
| Later and unrelated care | Elective follow-up after discharge and non-emergency transport follow normal PA rules (KANINI analysis); the plan is not responsible for an unrelated non-emergency problem | [129] |
| Review after the claim | Plans may review claims afterwards under the prudent layperson test, but not by diagnosis lists or codes alone | [112][113] |

**"Urgent" means two different things.** An expedited ("urgent") PA request is for a service that still needs PA, decided faster: within 72 hours for Medicare Advantage, Medicaid managed care and employer plans [80][17][8]. Medicare Advantage "urgently needed services" need no PA, but they are defined by the circumstances: the patient is outside the plan's service area, or the plan's network is temporarily unavailable. A visit to an in-network urgent care center inside the plan's area is not one by that fact alone [111].

---

## 8. Gather: where payers differ most

To approve a request, each payer asks for its own set of evidence, and the same service needs different evidence for different payers. The examples below show how far this goes.

Why this matters: in the 2025 AMA survey, 35% of physicians said "PA criteria are rarely or never evidence-based" [1]. In a 2022 review of Medicare Advantage denials, OIG found that 13% met Medicare's coverage rules. Causes included criteria that Medicare does not have, such as "requiring an x-ray before approving more advanced imaging", and requests for documents already in the case file [178].

**Where payers publish what they want.**

| Where | Example | Who can read it |
| :-- | :-- | :-- |
| Medicare coverage rules (NCDs, LCDs, billing articles) | NCD 220.2 for MRI; LCD L37848 for lumbar fusion [179][180] | Public |
| Medicare Advantage plans' own criteria | Plans must publish them; they "cannot be behind a paywall or require a subscription" [99] | Public, by rule |
| Commercial medical policies and PA code lists | Aetna's spine surgery policy; UnitedHealthcare's radiology code list [181][182] | Public |
| Records checklists | UnitedHealthcare's list of medical records used for reviews [183] | Public |
| Licensed criteria sets | UnitedHealthcare's commercial spinal fusion policy refers to one [184] | Only under a license |
| Benefit managers' guidelines | Imaging and lab benefit managers | Varies; some forbid automated use |
| The payer's questionnaire at request time | The questionnaires of the FHIR guide DTR | Only when a request is made |

**One scan, three payers: lumbar spine MRI (CPT 72148) for low back pain.**

| | Original Medicare | UnitedHealthcare commercial (guidelines effective 2 February 2027) | Iowa Medicaid |
| :-- | :-- | :-- | :-- |
| PA needed | No [179] | Yes; an approval is "valid for 45 calendar days" [182] | Yes [185] |
| Conservative care first | Not required [179] | "A documented failure of a 6-week trial of provider-directed treatment", unless a red flag such as cancer, fracture or infection is present [186] | No MRI-specific criteria published; approval rests on "diagnosis, symptoms, history of illness, course of treatment, and treatment plan" [187] |
| Exam | General reasonable and necessary standard | An in-person neurological exam documenting motor strength, sensation, reflexes or nerve tension signs, with grades [186] | Not verified |
| Records | Not applicable | "Submission of legible medical records"; without enough detail the request "cannot be approved" [186] | Not verified |

The UnitedHealthcare column quotes its guidelines effective 2 February 2027, published in advance. The versions in force today (effective 1 October and 21 December 2026) are listed on its site but were not compared with these quotes [188].

OIG found a Medicare Advantage plan denying an MRI because the patient "had not completed 6 weeks of provider-directed treatment", although Medicare does not require it [178].

**One surgery, three payers: lumbar spinal fusion (CPT 22630, 22633).**

| | Original Medicare (Palmetto GBA) | Aetna commercial | UnitedHealthcare commercial |
| :-- | :-- | :-- | :-- |
| PA needed | No routine PA | Yes [160] | Yes, "for all states" [59] |
| Criteria | One of four indications, such as instability or nerve compression needing disc removal [180] | A slipped vertebra (spondylolisthesis) of grade II to V, or instability of at least 4 mm or 10 degrees, after 6 weeks of conservative care; fusion for degenerative disc disease is treated as experimental [181] | A licensed criteria set [184] |
| Conservative care | The record must show which treatments were tried; no length is set [180] | Within the past year, including in-person physical therapy, shown by the therapy notes or claims history [181] | Treatments tried, failed or not suitable, with dates, length and reason for stopping [183] |
| Imaging | Imaging showing instability [180] | Advanced imaging within the past year; a surgeon who disagrees with the radiologist needs a written addendum to the report [181] | A radiologist's report on a validated scale; images through the portal, "faxes will not be accepted" [183] |
| Labs | None | Diabetic patients: HbA1c (a blood test of long-term blood sugar) below 8% within 3 months before surgery. Recent nicotine users: a lab result of 10 ng/mL or less within 6 weeks before surgery [181] | Smoking status and the date the patient stopped [183] |

**One drug, five payers.** Injectafer is an IV iron product for iron deficiency anemia. Each payer below asks for something different before it pays for it.

```mermaid
flowchart LR
    O(["One order:<br/>IV iron, Injectafer<br/>(HCPCS J1439)"]) --> M["Original Medicare:<br/>no PA; covered for<br/>dialysis patients on an ESA"]
    O --> U["UHC Medicare Advantage:<br/>PA for non-preferred irons;<br/>first, 3 weeks of two<br/>preferred IV irons,<br/>intolerance to two, or<br/>therapy in the past<br/>365 days"]
    O --> UC["UHC commercial:<br/>oral iron fails, then lab<br/>results showing two IV irons<br/>failed; prescriber attestation"]
    O --> CI["Cigna commercial:<br/>oral iron ineffective or<br/>not tolerated, per the<br/>prescriber; CKD: specialist"]
    O --> CS["CareSource Ohio Medicaid:<br/>hemoglobin and iron labs<br/>in the last 30 days; 30 days<br/>of oral iron; one preferred<br/>IV iron; named specialties"]
    classDef payer fill:#0072B4,color:#fff,stroke:#0072B4
    class M,U,UC,CI,CS payer
```

| Payer | PA needed? | What must be tried first | Labs | Other conditions |
| :-- | :-- | :-- | :-- | :-- |
| Original Medicare | No. The national coverage determination covers IV iron for dialysis patients on an ESA [189] | None | None stated | No local coverage determination for this code was found [189] |
| UHC Medicare Advantage | Yes, for non-preferred irons; an approval lasts 12 months [190] | At least 3 weeks each of two preferred IV irons with minimal response, or intolerance or a medical reason against two of them, or continuing therapy from the past 365 days [190] | Not stated in the step therapy policy | A paid claim in the past 365 days counts as current therapy [190] |
| UHC commercial | Yes [191] | Oral iron fails first; then lab results, taken 4 to 12 weeks after the last dose, showing that two IV irons failed [191] | Iron deficiency: ferritin under 30 ng/mL or TSAT under 20%, with other limits for kidney disease and heart failure [191] | The prescriber states the drug "would be expected to be superior" [191] |
| Cigna commercial | Yes [192] | For the indication "IDA, Other": oral iron tried and, according to the prescriber, ineffective or not tolerated; no IV step [192] | None in the criteria | Kidney disease: prescribed by or with a nephrologist or hematologist [192] |
| CareSource Ohio Medicaid | Yes; approved for 3 months, then 6 more on reauthorization [193] | 30 days of oral iron with inadequate response, intolerance, or a reason it is not appropriate; then one preferred IV iron (Ferrlecit, Infed or Venofer) [193] | In the last 30 days: hemoglobin under 13 g/dL (men) or 12 g/dL (women), with other limits in pregnancy and for children; and ferritin under 100 ng/mL or TSAT under 20% [193] | Prescribed by or with one of six named specialties. Reauthorization: notes or labs must show improvement [193] |

**One payer, two regions.** Even within Original Medicare the lists differ. Original Medicare needs no PA for the anemia drug for kidney disease (an ESA) when the patient is not on dialysis, but the medical record must hold a set list of evidence, and each Medicare contractor writes its own list. Palmetto GBA covers Tennessee and CGS covers Ohio and Kentucky.

```mermaid
flowchart LR
    O(["One order: ESA,<br/>patient not on dialysis,<br/>Original Medicare: no PA"]) --> PA["Palmetto GBA<br/>(Tennessee)<br/>Weight, dose per kg, route<br/>Most recent blood pressure<br/>Pretreatment Hb or HCT<br/>Iron labs; to continue:<br/>TSAT at least 20% and<br/>ferritin above 100 ng/mL<br/>Other causes of anemia ruled out"]
    O --> CG["CGS<br/>(Ohio and Kentucky)<br/>Weight, units per kg<br/>Hb or HCT<br/>Adequate iron stores,<br/>no test or level named"]
    classDef payer fill:#0072B4,color:#fff,stroke:#0072B4
    class PA,CG payer
```

| Record item | Palmetto GBA (Tennessee) | CGS (Ohio and Kentucky) |
| :-- | :-- | :-- |
| Weight and dose | Weight in kilograms and the dose in units per kilogram; dose and route documented [194][195] | Weight in kilograms and units per kilogram [196] |
| Blood pressure | The most recent reading, showing reasonable control [195] | Not listed |
| Hemoglobin or hematocrit | The result before treatment, with its date [194][195] | Listed [196] |
| Iron | Iron lab results before treatment. To continue treatment: TSAT at least 20% and ferritin above 100 ng/mL [194] | "Adequate iron stores", with no test or level named [196] |
| Other causes of anemia | An assessment ruling them out [195] | Not listed |
| Doses above the usual | A justification [194] | A justification [196] |
| On the claim | The most recent HCT or Hb result, in set fields of the claim; claims without it are returned [195] | The same reporting [196] |

**Where the evidence sits.** Some evidence is structured and easy to find in the EHR, such as lab results and drug records. Some is written in free-text clinical notes, such as a failed treatment, a family history or a graded examination, and staff find it by reading the notes (KANINI analysis).

---

## 9. What changes and when, and test environments

Federal rules are moving PA for ePA payers from fax, phone and portals to standard electronic exchange. The timeline below shows the dates that are set, and one that is only proposed.

```mermaid
flowchart LR
    Y26["2026<br/>ePA payers must answer in<br/>72 hours urgent, 7 days standard,<br/>and give a specific denial reason<br/>(not marketplace plans for the clocks)"] --> Y27["1 January 2027<br/>ePA payers must offer<br/>a FHIR PA API.<br/>The ePA measure is optional,<br/>with bonus points"]
    Y27 --> Y27a["1 July 2027<br/>Original Medicare's outpatient<br/>PA list adds eight more<br/>botulinum toxin codes"]
    Y27a --> Y27b["1 October 2027 (proposed)<br/>Drugs given by a provider:<br/>FHIR PA API.<br/>Pharmacy drugs at Medicaid,<br/>CHIP and marketplace plans:<br/>NCPDP SCRIPT"]
    Y27b --> Y28["2028<br/>The ePA measure becomes<br/>mandatory for hospitals<br/>and clinicians"]
    classDef prop fill:#FFFFFF,color:#231F20,stroke:#0072B4,stroke-dasharray:5 5
    class Y27b prop
```

The dashed box is a proposal, not yet a rule. "The ePA measure" is the electronic prior authorization measure in Medicare's scoring of hospitals and clinicians on their use of health IT: optional with bonus points in 2027, required from 2028 [197].

- CMS-0057-F does not cover drugs [30].
- Marketplace plans are exempt from the 2026 decision deadlines [30].
- Medicaid and CHIP managed care plans apply the deadlines from their first contract period (rating period) starting on or after 1 January 2026, and the API from the first one starting on or after 1 January 2027. Marketplace plans apply the API from the first plan year starting on or after 1 January 2027 [30].
- Sources: the 2026 and 2027 dates [7]; the outpatient list [151]; drugs, a proposed rule only (CMS-0062-P) [152][153].

**What the API is designed to change for medical services.** Where both the payer and the EHR use them, the three FHIR guides move the first three steps into the EHR. CMS requires the API but only recommends the guides, so the change depends on adoption by each payer and EHR [76]:

| | Medical services today | From 1 January 2027, at ePA payers that use the guides |
| :-- | :-- | :-- |
| Is PA needed? | Staff check lists, portals or phone | The payer's service answers inside the EHR (CRD) [76] |
| What to send | Staff collect each payer's evidence by hand | The payer sends its documentation questions to the EHR (DTR) [76] |
| How it is sent | Portal, fax, phone or X12 278 | Through the FHIR PA API (PAS) [76] |


### Test environments available today

CMS asks providers to start testing the new APIs now [198]. These environments are open today:

| Environment | What can be tested | Who runs it | Limits |
| :-- | :-- | :-- | :-- |
| ONC Inferno Da Vinci PAS test kit | A PAS client (for example an EHR) or a PAS server (a payer system), against PAS 2.0.1 and 2.2.1 [75] | ONC, on its public Inferno site; the code is open source and can be run locally [75][199] | A draft for preliminary checks, rated low maturity; the public site is for demonstration only and must not hold PHI [75]. Neither suite tests the full scope of the guide [199]. Inferno test kits also exist for CRD and DTR [198] |
| Da Vinci PAS reference implementation | A public reference server to send test requests to; the test kit has a preset for it, and a sample collection of requests for testing a client [199] | HL7 Da Vinci; also published as a container image that runs locally [200] | A reference build of the guide, not a payer |
| CMS PCG-FHIR server | FHIR PA requests for Original Medicare through esMD [78] | CMS; review contractors and providers who want to test or pilot it contact the program [201] | A pilot [78] |
| CMS DRLS | Looking up Original Medicare documentation requirements with CRD and DTR [77] | CMS, with pilot participants [77] | A prototype [77] |
| esMD validation environment (X12) | X12 278 and X12 275 requests to Original Medicare contractors, before going live | CMS; for health information handlers, as part of esMD onboarding [202] | Open to health information handlers, not to individual hospitals |
| esMD FHIR test environment (user acceptance testing, UAT) | FHIR submissions to esMD; it mirrors the production environment | CMS; access is requested through the esMD Service Desk [203] | For health information handlers and providers onboarding to esMD FHIR |

No public test environment from an individual payer, clearinghouse or pharmacy ePA network was found; open question 15 asks about this.

---

## 10. Open questions

Public sources do not fully answer these. They need someone who works in hospital revenue cycle and PA today:

1. In a hospital, how is PA work split between scheduling or patient access, utilization review, case management and physician office staff? Does it differ for planned admissions and admissions from the emergency department?
2. Who sends the admission notice, and who handles the clinical updates during a stay? How often do payers ask for updates?
3. Which criteria do hospital review teams and payers use to decide between inpatient and observation status, and how are disagreements handled?
4. For post-acute moves, does the hospital case manager or the receiving facility submit the PA, and how long do patients wait in hospital for a decision?
5. For surgery center cases, does the surgeon's office or the center submit the PA?
6. For genetic tests, does the ordering clinician or the performing lab submit, and how is it coordinated?
7. Which genetic and molecular tests most often need PA in practice?
8. For drugs given in a clinic, who checks whether the medical or the pharmacy benefit applies, and who submits?
9. Do specialty hospitals follow any PA practices that differ from general hospitals?
10. How widely does each hospital department use payer portals, X12 278 and fax today?
11. For post-stabilization requests to Medicare Advantage and Medicaid plans: is the request always a phone call in practice, what does the plan ask on the call, and how do hospitals record the time of the request so that the one-hour rule can be shown later? Medicare Advantage rules name no channel; the state rules and plan pages found use a 24-hour phone line.
12. For imaging at a separate imaging center, and for lab tests, who must request PA at payers other than UnitedHealthcare: the ordering clinician or the performing organization?
13. For each interaction that happens by phone today (post-stabilization requests, admission notices, review updates, peer-to-peer calls, status checks), what does the payer ask, and what does the hospital record?
14. Which payers in the client's market accept X12 278 or an API for PA today, and for which services? Which still require fax or phone?
15. Which payers, clearinghouses and pharmacy ePA networks in the client's market offer a test environment for PA (FHIR PA API, X12 278 or SCRIPT ePA), and how does a provider enrol in it?
16. When an appointment is booked, how does the scheduling team learn which orders will need PA, how far ahead of the date is the check done, and what happens to the appointment when the PA is not ready?
17. Which denial reason codes do the client's payers actually return? Is the X12 review decision reason filled in, or only free text?
18. How often do payers ask for more information, and for which services?
19. Do clinicians record graded examination findings (for example motor strength 0 to 5 and reflexes 0 to 4+) in structured fields, or only in notes?
20. Is family history kept in the EHR's structured module, or in genetics notes and scanned forms?
21. Do staff send full notes, or excerpts marked against the payer's criteria?
22. Which payers accept which file types and sizes in their portals?
23. When a payer's questionnaire and its published policy disagree, which one do staff follow?
24. Who holds the client's licensed criteria (the clinical guidelines payers license), and who on staff reads them today?

---

## 11. Terms used

**Payers and plans**

| Term | Meaning |
| :-- | :-- |
| Payer | The organization that pays for care: a government program or an insurance company. A plan is one of a payer's products |
| Medicare | The federal health program for people aged 65 and over, and for some younger people with a disability or kidney failure |
| Original Medicare | Medicare run directly by the federal government: Part A (hospital) and Part B (medical). Its claims are handled by regional contractors (see MAC) |
| Medicare Advantage (MA) | Medicare benefits delivered by a private insurance company approved by Medicare, instead of Original Medicare |
| Medicaid | Health coverage for people with low income, run by each state with federal funding. CHIP is the related Children's Health Insurance Program |
| Fee-for-service and managed care | Two ways a state runs Medicaid: the state pays providers itself (fee-for-service), or it pays a private health plan to cover its members (managed care) |
| Marketplace plans | Plans that people buy on the federal health insurance marketplace (the federally facilitated exchanges); also called exchange plans |
| Employer and commercial plans | Insurance through an employer, or bought privately. ERISA is the federal law that sets claim deadlines for most employer plans |
| CMS | The Centers for Medicare & Medicaid Services, the federal agency that runs Medicare and oversees Medicaid |
| MAC | Medicare Administrative Contractor: a company that handles Original Medicare claims for a region. Palmetto GBA covers Tennessee; CGS covers Ohio and Kentucky |
| NCD, LCD and billing article | Coverage rules for Original Medicare. A National Coverage Determination applies everywhere; a Local Coverage Determination applies in one contractor's region. The contractor's billing article adds coding and documentation rules |
| PBM | Pharmacy benefit manager: a company that runs a plan's pharmacy drug benefit, including PA for pharmacy drugs |
| Benefit manager | A company a plan hires to review requests in one area, such as imaging or lab tests (a lab benefit manager) |
| HMO | Health maintenance organization: a plan that covers care from its own network and usually needs a referral from the primary care doctor before a specialist visit |
| Referral | A written order from the primary care doctor for the patient to see a specialist or get certain services. It is a separate approval from PA |
| Part D | Medicare's pharmacy drug coverage, offered by private drug plans |
| Formulary | A plan's list of covered drugs (or, at some plans, lab tests), with its rules such as PA or step therapy |
| Grandfathered plan | An employer or individual plan that existed before March 2010 and has not changed enough to lose that status; some newer federal rules do not apply to it |
| Jurisdiction J | The Medicare contractor region for Alabama, Georgia and Tennessee |
| WISeR | A CMS model in six states, 2026 to 2031, that adds PA or review for selected Original Medicare services |
| UTN | Unique tracking number: the number on an Original Medicare PA decision, which goes on the claim |
| Pre-claim review | Original Medicare review of records before the claim is sent, used in review choice programs |
| Redetermination, reconsideration | The first and second levels of an Original Medicare or Part D appeal. In Medicare Advantage, the first level is the plan's reconsideration |
| OIG | The Office of Inspector General of the Department of Health and Human Services, which audits Medicare and Medicaid |

**Requests and channels**

| Term | Meaning |
| :-- | :-- |
| X12 270/271 | The standard electronic eligibility check: the 270 asks a payer whether the patient's coverage is active and what it covers, and the 271 is the answer. Original Medicare's version is called HETS |
| NPI | National Provider Identifier: the 10-digit number that identifies each clinician and facility in US health care |
| EDI | Electronic data interchange: standard electronic transactions, such as X12, between providers and payers |
| Clearinghouse | A company that routes electronic transactions between providers and payers |
| CAQH Index | A yearly industry report on how much administrative work, including PA, is done electronically |
| HL7, Da Vinci | HL7 is the standards body that publishes FHIR; Da Vinci is its project that wrote the CRD, DTR and PAS guides |
| ONC | The federal Office of the National Coordinator for Health Information Technology, which runs the Inferno test kits |
| DRLS, PCG-FHIR | CMS test systems for Original Medicare: the Documentation Requirement Lookup Service and the Provider Compliance Group FHIR server |
| Licensed criteria | Clinical guidelines that payers license from a vendor; they are not free to read |
| Claim/$submit, Claim/$inquire | The two requests in the FHIR PA API: one sends a PA request, the other asks for the status of one already sent |
| SMART Backend Services, UDAP | Two standard ways for one computer system to sign in to another without a person, used to secure FHIR APIs |
| PHI | Protected health information: data that identifies a patient and their care |
| ePA | Electronic prior authorization: a request sent and answered system to system, rather than by fax, phone or a typed web form |
| Portal | A payer's website where staff type in a request and upload documents |
| X12 278 | The standard electronic transaction for PA requests and answers, usually sent through a clearinghouse (a company that routes transactions to payers). X12 275 carries attached documents |
| esMD | Electronic Submission of Medical Documentation: the CMS system for sending Original Medicare PA requests to the contractor |
| FHIR and API | FHIR is a current standard for exchanging health data; an API is a connection that lets two systems exchange it directly. The "FHIR PA API" is the payer's connection for PA requests that the federal rule requires |
| CRD, DTR and PAS | Three FHIR guides that together make PA electronic: Coverage Requirements Discovery (is PA needed?), Documentation Templates and Rules (what must be sent?) and Prior Authorization Support (send the request, receive the decision) |
| NCPDP SCRIPT | The standard used for electronic prescriptions, which also carries ePA for pharmacy drugs |
| CMS-0057-F | The federal rule announced in January 2024 and published in February 2024 that sets PA deadlines for ePA payers and requires the FHIR PA API. CMS-0062-P is a proposed rule that would extend this to drugs |
| Medical or pharmacy benefit | A drug given by a clinician, such as an infusion, is usually paid under the medical benefit; a drug the patient picks up at a pharmacy is paid under the pharmacy benefit |
| EHR | Electronic health record: the clinic's or hospital's record system |
| Pended | The payer has received the request but not decided, usually because it needs more information |
| Peer-to-peer | A call between the treating clinician and the payer's physician reviewer, usually after a denial, before a formal appeal |

**Care settings and clinical terms**

| Term | Meaning |
| :-- | :-- |
| Hospital outpatient department, surgery center | Places where scheduled procedures are done without a hospital stay. A surgery center (ambulatory surgery center, ASC) is a separate facility |
| DME | Durable medical equipment, such as a wheelchair or a home oxygen unit, supplied by a DME supplier |
| Observation | A hospital outpatient status for monitoring a patient before deciding whether to admit. MOON is the notice Medicare patients receive when observation lasts more than 24 hours |
| Inpatient admission, two-midnight benchmark | A formal hospital stay. Medicare's benchmark treats an admission as generally appropriate when the physician expects the patient to need hospital care across at least two midnights |
| Utilization review, concurrent review | Checks that a hospital stay is still needed. Concurrent review is the payer's check during the stay; hospitals also run their own utilization review |
| Case manager | Hospital staff who plan a patient's discharge and the care after it |
| Post-acute care | Care after a hospital stay: a skilled nursing facility (SNF), an inpatient rehabilitation facility (IRF), a long-term care hospital (LTCH) or home health |
| EMTALA | The federal law that requires hospitals to screen and stabilize anyone who arrives with an emergency |
| Post-stabilization care | Care given after an emergency condition has been stabilized, to keep the patient stable |
| Prudent layperson | The test for an emergency: whether a person with average knowledge of health would expect serious harm without immediate care, whatever the final diagnosis |
| ESA | Erythropoiesis-stimulating agent: a drug that treats anemia, for example in chronic kidney disease (CKD). Epoetin alfa is one (code J0885) |
| IV iron | Iron given through a vein. Injectafer (ferric carboxymaltose, code J1439) is one product |
| HCPCS code, CPT code | Codes that identify what is billed on a claim: CPT codes for procedures and tests, such as 81162 for a BRCA gene test; other HCPCS codes for drugs, supplies and some services, such as J0885 |
| MolDX | A program run by some Medicare contractors for molecular and genetic lab tests: each test is registered, and coverage rules apply to it (partly verified) |
| Hemoglobin (Hb), hematocrit (HCT), ferritin, TSAT, eGFR | Lab results: Hb and HCT measure anemia; ferritin and transferrin saturation (TSAT) measure iron stores; eGFR measures kidney function |
| MRA, SPECT | Two more kinds of scan: magnetic resonance angiography (of blood vessels) and single-photon emission computed tomography |
| IDA | Iron deficiency anemia |
| Site of care | Where a service is given, such as a hospital outpatient department, a surgery center or an office; some payers review it as part of PA |
| Step therapy | A payer rule that preferred, usually lower-cost, treatments must be tried before the requested one |

---

## 12. Sources

Each source was read between 30 November and 7 December 2026.

1. American Medical Association, prior authorization physician survey (fielded December 2025). https://www.ama-assn.org/system/files/prior-authorization-survey.pdf
2. American Medical Association, press release: AMA survey: Prior authorization reform pledge falls short with physicians, 13 May 2026 (2025 AMA Prior Authorization Physician Survey). https://www.ama-assn.org/press-center/ama-press-releases/ama-survey-prior-authorization-reform-pledge-falls-short-physicians
3. AJMC, CAQH Index Finds $20 Billion in Cost Savings Opportunities, 1 May 2026. https://www.ajmc.com/view/caqh-index-finds-20-billion-in-cost-savings-opportunities
4. CAQH, 2024 CAQH Index Report (PDF). https://www.caqh.org/hubfs/Index/2024%20Index%20Report/CAQH_IndexReport_2024_FINAL.pdf
5. CAQH, 2025 CAQH Index Executive Report (PDF). https://index.caqh.org/hubfs/Index/CAQH_IndexReport_2025_Executive%20Report_v6.pdf
6. KFF, Medicare Advantage Insurers Made Nearly 53 Million Prior Authorization Determinations in 2024, 28 January 2026. https://www.kff.org/medicare/medicare-advantage-insurers-made-nearly-53-million-prior-authorization-determinations-in-2024/
7. CMS, fact sheet: CMS Interoperability and Prior Authorization Final Rule (CMS-0057-F), 17 January 2024. https://www.cms.gov/newsroom/fact-sheets/cms-interoperability-and-prior-authorization-final-rule-cms-0057-f
8. 29 CFR 2560.503-1. https://www.ecfr.gov/current/title-29/section-2560.503-1
9. CMS, OPD prior authorization FAQ (PDF, 14 November 2024). https://www.cms.gov/files/document/opd-frequently-asked-questions.pdf
10. CMS, Prior Authorization and Pre-Claim Review Initiatives. https://www.cms.gov/data-research/monitoring-programs/medicare-fee-service-compliance-programs/prior-authorization-and-pre-claim-review-initiatives
11. CMS, Prior Authorization for Certain Hospital Outpatient Department Services. https://www.cms.gov/data-research/monitoring-programs/medicare-fee-service-compliance-programs/prior-authorization-and-pre-claim-review-initiatives/prior-authorization-certain-hospital-outpatient-department-opd-services
12. CMS, Prior Authorization Process for Certain DMEPOS Items. https://cms.gov/data-research/monitoring-programs/medicare-fee-service-compliance-programs/prior-authorization-and-pre-claim-review-initiatives/prior-authorization-process-certain-durable-medical-equipment-prosthetics-orthotics-and-supplies
13. CMS, Prior Authorization of Repetitive, Scheduled Non-Emergent Ambulance Transport. https://cms.gov/data-research/monitoring-programs/medicare-fee-service-compliance-programs/prior-authorization-and-pre-claim-review-initiatives/prior-authorization-repetitive-scheduled-non-emergent-ambulance-transport-rsnat
14. Texas Medicaid Provider Procedures Manual, section 4, prior authorization (November 2026). https://www.tmhp.com/sites/default/files/microsites/provider-manuals/tmppm/html/TMPPM/1_05_Prior_Authorization/1_05_Prior_Authorization.htm
15. Texas Medicaid and Healthcare Partnership, Prior authorization. https://www.tmhp.com/topics/prior-authorization
16. California DHCS, Medi-Cal provider manual, Treatment Authorization Request (TAR) overview (PDF). https://mcweb.apps.prd.cammis.medi-cal.ca.gov/assets/2BBFC792-1A02-466C-94B2-5CD286CE120C/tar.pdf
17. 42 CFR 438.210. https://www.ecfr.gov/current/title-42/section-438.210
18. CMS, Prior Authorization Demonstration for Certain Ambulatory Surgical Center Services. https://www.cms.gov/data-research/monitoring-programs/medicare-fee-service-compliance-programs/prior-authorization-and-pre-claim-review-initiatives/prior-authorization-demonstration-certain-ambulatory-surgical-center-services
19. CMS, ASC prior authorization demonstration operational guide (PDF, 3 March 2026). https://www.cms.gov/files/document/op-guide-asc.pdf
20. CMS Innovation Center, WISeR Model. https://www.cms.gov/priorities/innovation/innovation-models/wiser
21. CMS Innovation Center, WISeR provider and supplier guide (PDF, version 7.0). https://www.cms.gov/priorities/innovation/files/wiser-provider-supplier-guide.pdf
22. CMS, Review Choice Demonstration for home health, operational guide (PDF). https://www.cms.gov/research-statistics-data-and-systems/monitoring-programs/medicare-ffs-compliance-programs/review-choice-demonstration/downloads/rcd-operational-guide.pdf
23. CMS, Review Choice Demonstration for Home Health Services. https://www.cms.gov/data-research/monitoring-programs/medicare-fee-service-compliance-programs/prior-authorization-and-pre-claim-review-initiatives/review-choice-demonstration-home-health-services
24. CMS, DMEPOS probationary prior authorization FAQs (PDF). https://www.cms.gov/files/document/dmepos-ppa-faqs.pdf
25. CMS, Who are the MACs: A/B MAC Jurisdiction J (Alabama, Georgia, Tennessee). https://cms.gov/Medicare/Medicare-Contracting/Medicare-Administrative-Contractors/Archive-J10-now-known-as-Jurisdiction-J
26. CMS, Review Choice Demonstration for IRF, operational guide (PDF). https://www.cms.gov/files/document/irf-rcd-operational-guide.pdf
27. CMS, Review Choice Demonstration for Inpatient Rehabilitation Facility Services. https://www.cms.gov/data-research/monitoring-programs/medicare-fee-service-compliance-programs/prior-authorization-and-pre-claim-review-initiatives/review-choice-demonstration-inpatient-rehabilitation-facility-services
28. CMS, DMEPOS prior authorization operational guide (2 September 2026), section 4.1.1: mail, fax, esMD or the DME MAC portal. https://www.hhs.gov/guidance/sites/default/files/hhs-guidance-documents/CMS/dmepos-pa-operational-guide-09.02.2026.pdf
29. CMS, MLN6805343, Repetitive Scheduled Non-Emergent Ambulance Transport Prior Authorization Model: mail, fax, esMD or the MAC portal. https://www.cms.gov/files/document/mln6805343-repetitive-scheduled-non-emergent-ambulance-transport-prior-authorization-model.pdf
30. CMS, CMS-0057-F final rule text. https://www.cms.gov/files/document/cms-0057-f.pdf
31. CMS, Proposal To Support National Council for Prescription Drug Programs Standards (CMS-0062-P), workflow. https://www.cms.gov/files/document/ncpdp-standards-workflow-cms-0062-p.pdf
32. Highmark, Laboratory Management Program (read in summary only). https://providers.highmark.com/policies-and-programs/care-management/laboratory-management-program
33. Blue Cross and Blue Shield of Illinois, utilization management review expanding for advanced imaging, 26 September 2024. https://www.bcbsil.com/provider/education/education-reference/news/2024/09-26-2024-utilization-management-review-expanding-for-advanced-imaging
34. Washington State Legislature, RCW 48.43.830. https://app.leg.wa.gov/rcw/default.aspx?cite=48.43.830
35. Washington Administrative Code, WAC 284-43-2050. https://app.leg.wa.gov/wac/default.aspx?cite=284-43-2050
36. Texas Department of Insurance, Preauthorization exemptions (HB 3459). https://tdi.texas.gov/health/hb3459.html
37. Texas Legislature, HB 3812 (89R) bill analysis. https://capitol.texas.gov/tlodocs/89R/analysis/html/HB03812E.htm
38. Arkansas General Assembly, Act 575 of 2023 (HB 1271). https://arkleg.state.ar.us/Acts/FTPDocument?path=%2FACTS%2F2023R%2FPublic%2F&file=575.pdf&ddBienniumSession=2023%2F2023R
39. West Virginia Code 33-25A-8s. https://code.wvlegislature.gov/33-25A-8S/
40. Wyoming Department of Insurance, Prior authorization. https://doi.wyo.gov/companies/prior-auth
41. Vermont Statutes, 18 V.S.A. 9418b. https://legislature.vermont.gov/statutes/section/18/221/09418b
42. Vermont Department of Financial Regulation, Act 111 implementation FAQ. https://dfr.vermont.gov/sites/finreg/files/regbul/Act_111_Implementation_FAQ.pdf
43. Vermont H.31 (Act 3 of 2025), as enacted: definition of primary care provider for the PA exemption. https://legiscan.com/VT/text/H0031/id/3159310/Vermont-2025-H0031-Chaptered.pdf
44. California Department of Insurance, SB 1120 guidance on AI in utilization management (5 May 2025). https://www.insurance.ca.gov/0250-insurers/0500-legal-info/0200-regulations/HealthGuidance/upload/SB-1120-1-Guidance-Use-of-Artificial-Intelligence-Algorithms-and-Other-Software-Tools-in-Utilization-Management.pdf
45. Medi-Cal Rx (California DHCS), Prior Authorization Submission Reminders (read 4 December 2026). https://medi-calrx.dhcs.ca.gov/cms/medicalrx/static-assets/documents/provider/bulletins/2022.05_A_PA_Submission_Reminders.pdf
46. UnitedHealthcare, Medicare prescription drug coverage determinations and appeals: how to request. https://www.uhc.com/medicare/resources/prescription-drug-appeals.html
47. 42 CFR 422.566 (LII). https://www.law.cornell.edu/cfr/text/42/422.566
48. UnitedHealthcare, Outpatient radiology prior authorization program: frequently asked questions (commercial and Individual Exchange), February 2026. https://www.uhcprovider.com/content/dam/provider/docs/public/prior-auth/radiology/COMM-Exchange-Radiology-Prior-Auth-FAQ.pdf
49. Relias Media, Hospital Access Management, article 136690, 1 December 2015. Read at clinician.com under the headline "There's Got To Be A Better Way". https://www.clinician.com/articles/136690-getting-auth-for-the-hospital-do-the-same-for-your-physicians
50. Advanced Health (Oregon Health Plan), authorization grid, version 15 April 2026. https://advancedhealth.com/wp-content/uploads/2025/12/Advaced-Health-Auth-Grid-v04152026.pdf.pdf
51. CMS, MLN006266, Medicare Advance Written Notices of Non-coverage (ABN booklet). https://www.cms.gov/files/document/mln006266-medicare-advance-written-notices-non-coverage.pdf
52. CMS, HIPAA Eligibility Transaction System (HETS) 270/271. https://www.cms.gov/hetshelp
53. CMS, HETS 270/271 5010 companion guide, version 12.0 (May 2025). https://www.cms.gov/files/document/hets2025-2-hets-270/271-companion-guide-v12-0.pdf
54. Loma Linda University Health, pre-registration services. https://lluh.org/patients-visitors/patients/admissions
55. HFMA, Patient access: St. Luke's pre-access registration process. https://www.hfma.org/revenue-cycle/patient-access/62346/
56. HL7, Da Vinci CRD 2.2.1, hooks; version list. https://hl7.org/fhir/us/davinci-crd/2.2.1/en/hooks.html and https://hl7.org/fhir/us/davinci-crd/package-list.json
57. HealthCare.gov, Glossary: Referral. https://www.healthcare.gov/glossary/referral/
58. Maryland Insurance Administration, How to use your health plan: referrals. https://insurance.maryland.gov/Consumer/Documents/HOW-TO-USE-YOUR-HEALTH-PLAN/9-HOW-TO-USE-YOUR-HEALTH-PLAN-Referrals.pdf
59. UnitedHealthcare, Prior authorization requirements for UnitedHealthcare commercial plans, effective 1 November 2026. https://www.uhcprovider.com/content/dam/provider/docs/public/prior-auth/pa-requirements/commercial/UHC-Commercial-PA-Requirements-11-2026.pdf
60. Arizona Priority Care, Services that do not require authorization, effective 21 May 2026. https://azprioritycare.com/wp-content/uploads/2026/06/AZPC-2026-Services-That-Do-Not-Require-Authorization_Attachment-A_Effective-5.21.2026.pdf
61. Kaiser Permanente Colorado, commercial authorization grid, effective 1 January 2024. https://espanol.kaiserpermanente.org/content/dam/kporg/final/documents/community-providers/co/2024/commercial-ppo-prior-authorization-en.pdf
62. Wellcare of Iowa, Medicare authorizations: information required for all authorizations. https://es-mx.wellcare.com/iowa/providers/medicare/authorizations
63. Blue Cross and Blue Shield of Oklahoma, prior authorization requests: information to have ready. https://www.bcbsok.com/provider/claims/claims-eligibility/utilization-management/pa-request
64. Wisconsin ForwardHealth, Prior Authorization Fax Cover Sheet, F-01176. https://www.dhs.wisconsin.gov/forms/f0/f01176.pdf
65. CMS, esMD X12N 278 Companion Guide, version 19.0, 23 January 2026. https://www.cms.gov/files/document/esmd-x12n-278-companion-guide.pdf
66. Blue Cross and Blue Shield of Oklahoma, inpatient pre-certification caller guide (automated phone menu). https://www.bcbsok.com/docs/provider/ok/claims/ip-pre-caller-guide.pdf
67. Texas Department of Insurance, Texas Standard Prior Authorization Request Form for Health Care Services (NOFR001). https://www.tdi.texas.gov/forms/lhlifehealth/nofr001.pdf
68. Independence Blue Cross, pharmacy prior authorization request form (from its pharmacy benefit manager). https://www.ibx.com/pdfs/resources/for-providers/forms/general-prior-authorization.pdf
69. Texas Standard Prior Authorization Request Form for Health Care Services, instructions (copy hosted by Cigna). https://www.cigna.com/static/www-cigna-com/docs/tx-standard-prior-auth-form.pdf
70. UnitedHealthcare, Prior authorization and notification. https://www.uhcprovider.com/en/prior-auth-advance-notification.html
71. Indiana Health Coverage Programs, IHCP Works 2026: UnitedHealthcare Provider Portal. https://www.in.gov/medicaid/providers/files/IHCP-Works-2026-UHC-Provider-Portal.pdf
72. EmblemHealth, portal training: create preauthorization requests. https://www.emblemhealth.com/providers/resources/portal-sign-in/portal-training-materials/create-preauthorization-requests
73. Neighborhood Health Plan of Rhode Island, general authorization form. https://www.nhpri.org/providers/general-authorization-form/
74. HL7, Da Vinci PAS 2.2.1, specification. https://hl7.org/fhir/us/davinci-pas/en/specification.html
75. ONC Inferno, Da Vinci Prior Authorization Support (PAS) Test Kit. https://inferno.healthit.gov/test-kits/davinci-pas/
76. CMS, Prior Authorization Application Programming Interface Workflow (CMS-0057-F). https://www.cms.gov/files/document/prior-authorization-api-workflow-cms-0057-f.pdf
77. CMS, Documentation Requirement Lookup Service initiative. https://www.cms.gov/data-research/monitoring-programs/medicare-fee-service-compliance-programs/documentation-requirement-lookup-service-initiative
78. CMS, Provider Compliance Group FHIR (PCG-FHIR) server for esMD. https://www.cms.gov/data-research/computer-data-systems/electronic-submission-medical-documentation-esmd/provider-compliance-group-fast-healthcare-interoperability-resources-pcg-fhir
79. 42 CFR 422.568 (LII). https://www.law.cornell.edu/cfr/text/42/422.568
80. 42 CFR 422.572. https://www.ecfr.gov/current/title-42/section-422.572
81. CMS, Reconsideration by the Medicare Advantage (Part C) Health Plan. https://cms.gov/medicare/appeals-grievances/managed-care/reconsideration-advantage-health-plan-part-c
82. 42 CFR 422.590, Timeframes and responsibility for reconsiderations (eCFR). https://www.ecfr.gov/current/title-42/chapter-IV/subchapter-B/part-422/subpart-M/section-422.590
83. 42 CFR 440.230 (LII). https://www.law.cornell.edu/cfr/text/42/440.230
84. 42 CFR 457.495, CHIP: timely decisions on authorization (LII). https://www.law.cornell.edu/cfr/text/42/457.495
85. 42 CFR 431.220 (LII). https://www.law.cornell.edu/cfr/text/42/431.220
86. 42 CFR 457.1180, CHIP: program-specific review process, notice (LII). https://www.law.cornell.edu/cfr/text/42/457.1180
87. 42 CFR 438.402 (LII). https://www.law.cornell.edu/cfr/text/42/438.402
88. 42 CFR 438.408 (LII). https://www.law.cornell.edu/cfr/text/42/438.408
89. 42 U.S.C. 1396r-8 (Social Security Act section 1927) (LII). https://www.law.cornell.edu/uscode/text/42/1396r-8
90. CMS, Medicare Part D Coverage Determinations. https://www.cms.gov/medicare/appeals-grievances/prescription-drug/coverage-determinations
91. CMS, Medicare Prescription Drug (Part D) Coverage Determination and Appeals Process flowchart (April 2026). https://www.hhs.gov/guidance/sites/default/files/hhs-guidance-documents/CMS/medicare-part-dmedicareprescriptiondrug-flowchart-042026v508.pdf
92. 42 CFR 423.582 (LII). https://www.law.cornell.edu/cfr/text/42/423.582
93. US Department of Labor, An Employer's Guide to Health and Disability Benefit Claims, September 2018. https://www.dol.gov/sites/dolgov/files/ebsa/about-ebsa/our-activities/resource-center/publications/an-employers-guide-to-health-and-disability-benefit-claims.pdf
94. CMS National Training Program, Medicare Appeals Processes (flowcharts). https://cmsnationaltrainingprogram.cms.gov/sites/default/files/shared/Appeals%20Processes_Portrait_FINAL_508.pdf
95. HL7, Da Vinci PAS, Request for Additional Information. https://hl7.org/fhir/us/davinci-pas/en/additionalinfo.html
96. Federal Register via GovInfo, CMS-0053-F, Adoption of Standards for Health Care Claims Attachments Transactions and Electronic Signatures (final), 91 FR 14350 (24 March 2026). https://www.govinfo.gov/content/pkg/FR-2026-03-24/pdf/2026-05676.pdf
97. X12, Transaction sets (275 Patient Information; 277). https://x12.org/products/transaction-sets
98. HL7, Da Vinci CDex 2.1.0, requesting attachments using attachment codes. https://hl7.org/fhir/us/davinci-cdex/STU2.1/requesting-attachments-code.html
99. CMS, FAQs related to coverage criteria and utilization management requirements in CMS-4201-F, 6 February 2024 (CMS memo, hosted by the AHA). https://www.aha.org/system/files/media/file/2024/02/faqs-related-to-coverage-criteria-and-utilization-management-requirements-in-cms-final-rule-cms-4201-f.pdf
100. Maryland General Assembly, HB 820, Chapter 747 (2025). https://mgaleg.maryland.gov/2025RS/Chapters_noln/CH_747_hb0820t.pdf
101. Nebraska Legislature, LB 77 (2025), slip law. https://nebraskalegislature.gov/FloorDocs/109/PDF/Slip/LB77.pdf
102. Arizona Legislature, A.R.S. 20-3407. https://www.azleg.gov/ars/20/03407.htm
103. X12, Service Review Decision Reason Codes (code list 886). https://x12.org/codes/service-review-decision-reason-codes
104. Nevada Medicaid, Web Announcement 3227, 30 November 2023. https://www.medicaid.nv.gov/Downloads/provider/web_announcement_3227_20231130.pdf
105. 45 CFR 147.136 (LII). https://www.law.cornell.edu/cfr/text/45/147.136
106. CMS, Original Medicare (fee-for-service) appeals. https://www.cms.gov/medicare/appeals-grievances/fee-for-service
107. CMS, Medicare managed care appeals. https://www.cms.gov/medicare/appeals-grievances/managed-care
108. 42 CFR 438.420 (LII). https://www.law.cornell.edu/cfr/text/42/438.420
109. 42 CFR 431.201 (LII). https://www.law.cornell.edu/cfr/text/42/431.201
110. 42 CFR 489.24. https://www.ecfr.gov/current/title-42/section-489.24
111. 42 CFR 422.113. https://www.ecfr.gov/current/title-42/section-422.113
112. 42 CFR 438.114. https://www.ecfr.gov/current/title-42/section-438.114
113. 45 CFR 149.110. https://www.ecfr.gov/current/title-45/section-149.110
114. CMS, Medicare GLP-1 Bridge Pharmacy NCPDP Error Code Troubleshooting Reference Tool. https://www.cms.gov/files/document/medicare-glp-1-bridge-pharmacy-reject-code-reference-tool.pdf
115. CMS, Prior Authorization Process for Certain DMEPOS Items: Frequently Asked Questions, updated 24 August 2026. https://www.cms.gov/Research-Statistics-Data-and-Systems/Monitoring-Programs/Medicare-FFS-Compliance-Programs/DMEPOS/Downloads/DMEPOS-PA-Frequently-Asked-Questions-06-01-2018.pdf
116. 42 CFR 482.43, Condition of participation: Discharge planning (LII). https://www.law.cornell.edu/cfr/text/42/482.43
117. UnitedHealthcare, Admission notification required to avoid reduced reimbursement, 17 July 2025. https://www.uhcprovider.com/en/resource-library/news/2025/admission-notification-avoids-reduced-reimbursement.html
118. HHS OIG, Medicare Advantage Organizations Overturned Nearly All Appealed Prior Authorization Denials for Skilled Nursing Facility Admission, Raising Concerns About Initial Denials, OEI-09-24-00331, June 2026, highlights. https://oig.hhs.gov/documents/evaluation/11696/OEI-09-24-00331-highlights.pdf
119. Aetna, Understanding prior authorization (Medicare, 2026). https://www.aetna.com/content/dam/aetna/pdfs/wwwaetnamedicarecomSSL/individual/2026/member/2026_Precertification_Authorization.pdf
120. CMS, Appropriate Use Criteria Program (read in summary only). https://www.cms.gov/medicare/quality/appropriate-use-criteria-program
121. CMS, WISeR Model provider fact sheet. https://www.cms.gov/priorities/innovation/files/wiser-provider-fact-sheet.pdf
122. UnitedHealthcare, Medicare post-acute care management change, 1 December 2025. https://www.uhcprovider.com/en/resource-library/news/2025/medicare-post-acute-care-management-change.html
123. UnitedHealthcare, prior authorization for outpatient therapy in Arizona and California, 1 November 2025. https://www.uhcprovider.com/en/resource-library/news/2025/az-ca-prior-auth-outpatient.html
124. UnitedHealthcare Community Plan of Indiana, IHCP Works 2021: Prior Authorization 101, posted by Indiana Medicaid. https://www.in.gov/medicaid/providers/files/IHCPWorks2021-UHC-PA-101.pdf
125. Peoples Health, Acute Inpatient, Post-Acute Inpatient and Post-Discharge Services for Peoples Health Patients, March 2024. https://www.peopleshealth.com/wp-content/uploads/2024/03/Hospital-Handout_Service-Ordering-and-Auth-Process.pdf
126. Relias Media, Hospital Access Management, Vol. 40, No. 5, May 2021, "Revenue Depends on Correct CPT Codes; Beware Sudden Changes" (copy posted by Amundsen Davis). https://www.amundsendavislaw.com/assets/htmldocuments/HAM-0521.pdf
127. CMS, FFS and MA MOON. https://www.cms.gov/medicare/medicare-general-information/bni/moon
128. Aetna Better Health of Louisiana, Common Hospital Observation Policy 7200.08, for the Healthy Louisiana managed care organizations, effective 1 July 2018, posted by the Louisiana Department of Health. https://www.ldh.la.gov/assets/medicaid/MCPP/4.29.24/2377_ABH_A_LA_7200_08_Common_Hospital_Observation_Policy.pdf
129. CMS, Medicare Managed Care Manual, Chapter 4, sections 20.2 to 20.5. https://www.cms.gov/regulations-and-guidance/guidance/manuals/downloads/mc86c04.pdf
130. Medicaid.gov, Nursing Facilities. https://medicaid.gov/medicaid/long-term-services-supports/institutional-long-term-care/nursing-facilities/index.html
131. NC Medicaid, What Health Plans Need to Know About Nursing Facility Placements (fact sheet). https://medicaid.ncdhhs.gov/fact-sheet-nc-medicaid-managed-carenursing-facility-health-plan-process/open
132. Aetna, Provider manual (form 8102800-01-01, June 2026), page 35. https://www.aetna.com/content/dam/aetna/pdfs/aetnacom/health-care-professionals/office_manual_hcp.pdf
133. UnitedHealthcare Community Plan of Indiana, IHCP Works 2025: Prior Authorization, posted by Indiana Medicaid. https://secure.in.gov/medicaid/providers/files/IHCP-Works-2025-UHC-Prior-Authorization.pdf
134. UnitedHealthcare, 2026 Care Provider Administrative Guide, Chapter 7. https://www.uhcprovider.com/content/dam/provider/docs/public/admin-guides/2026-UHC-Administrative-Guide.pdf
135. Michigan Department of Community Health, Medicaid letter L 09-34, post-stabilization authorization requests by telephone (December 2009). https://www.michigan.gov/documents/mdch/L_09-34_303047_7.pdf
136. California Department of Managed Health Care, All Plan Letter 24-012, Single Point of Contact for Hospitals to Request Authorization for Poststabilization Care (25 June 2024). https://www.dmhc.ca.gov/Portals/0/Docs/OPL/APL24-012-SinglePointofContactforHospitalstoRequestAuthorizationforPoststabilizationCare(6_25_2024).pdf
137. L.A. Care Health Plan, Admissions, Discharges and Transfer Requests. https://lacare.org/node/82036
138. Inland Empire Health Plan, Post-Stabilization Care (non-contracted provider resources). https://providerservices.iehp.org/en/resources/provider-resources/non-contracted-provider-resources
139. Louisiana Healthcare Connections, Continued Stay and Discharge Planning Review, policy LA.UM.31, revised 7 May 2026, posted by the Louisiana Department of Health. https://ldh.la.gov/assets/medicaid/MCPP/06-04-26/110_LHCC_LA.UM.31_Continued_Stay_and_Discharge_Planning_Committee.pdf
140. UnitedHealthcare, Consideration of New Information (CONI), January 2025. https://ams-gateway.uhcprovider.com/content/dam/provider/docs/public/commplan/md/news/UHC-Consideration-New-Information.pdf
141. CMS, State Operations Manual, Appendix V, Rev. 191, 19 July 2019. https://www.cms.gov/Regulations-and-Guidance/Guidance/Manuals/downloads/som107ap_v_emerg.pdf
142. 45 CFR 149.410. https://www.ecfr.gov/current/title-45/section-149.410
143. Relias Media, Hospital Access Management, article 135876, "Avoidable no-authorization denials cut by 60%" (read at clinician.com; the page shows no date). https://www.clinician.com/articles/135876-avoidable-no-authorization-denials-cut-by-60-avoid-postponing-procedure-at-your-hospital
144. University of Utah Health Plans, provider policy and forms: peer-to-peer review is a phone conversation with a plan physician reviewer. https://uhealthplan.utah.edu/providers/policy-forms
145. Molina Healthcare of South Carolina, Peer to Peer. https://www.molinahealthcare.com/providers/sc/medicaid/contacts/Peer-to-Peer.aspx
146. UnitedHealthcare Community Plan of Florida, peer-to-peer review bulletin (2026). https://ams-gateway.uhcprovider.com/content/dam/provider/docs/public/commplan/fl/bulletins/FL_UHCCP-peer-to-peer-review-bulletin.pdf
147. Wellcare of California, bulletin 24-342, guidelines for requesting a peer-to-peer review. https://ilc.wellcare.com/california/providers/bulletins/peer-to-peer-review
148. CMS, FAQ: Improving prior authorization processes. https://www.cms.gov/initiatives/burden-reduction/overview/interoperability/frequently-asked-questions/improving-prior-authorization-processes
149. CGS Administrators (Medicare contractor), OPD prior authorization process: the UTN must be submitted on the hospital outpatient claim. https://cgsmedicare.com/parta/mr/process.html
150. HFMA, How Texas Health Resources improved patient access and preservice revenue, 17 June 2019, updated 30 November 2022. https://www.hfma.org/revenue-cycle/patient-access/how-texas-health-resources-improved-patient-access-and-preservic/
151. Federal Register via GovInfo, CY 2027 OPPS and ASC payment system final rule, FR Doc 2026-22739 (6 November 2026), amending 42 CFR 419.83. https://www.govinfo.gov/content/pkg/FR-2026-11-06/html/2026-22739.htm
152. CMS, briefing slides: 2026 Interoperability Standards and Prior Authorization for Drugs Proposed Rule (CMS-0062-P). https://www.cms.gov/files/document/cms-0062-p-briefing-slides.pdf
153. Federal Register via GovInfo, FY 2027 IPPS and LTCH final rule (CMS-1849-F and CMS-0062-F), 91 FR 49570 (4 August 2026). https://www.govinfo.gov/content/pkg/FR-2026-08-04/html/2026-15833.htm
154. American Medical Association, Have payers changed tune on prior auth? AMA survey says: Nope (5 August 2024). https://www.ama-assn.org/practice-management/prior-authorization/have-payers-changed-tune-prior-auth-ama-survey-says-nope
155. Blue Cross and Blue Shield of Oklahoma, prior authorization: how to submit, including a benefit manager's portal with real-time determinations. https://www.bcbsok.com/provider/clinical/precertification_req
156. UnitedHealthcare, Genetic and Molecular Lab Testing prior authorization and notification. https://www.uhcprovider.com/en/prior-auth-advance-notification/genetic-molecular-lab.html
157. UnitedHealthcare, Genetic Testing for Hereditary Cancer, 2026T0009VV, effective 1 October 2026. https://www.uhcprovider.com/content/dam/provider/docs/public/policies/comm-medical-drug/genetic-testing-hereditary-cancer.pdf
158. CMS, NCD 90.2 Next Generation Sequencing. https://www.cms.gov/medicare-coverage-database/view/ncd.aspx?ncdid=372
159. CMS, LCD L36715 BRCA1 and BRCA2 Genetic Testing (Novitas). https://www.cms.gov/medicare-coverage-database/view/lcd.aspx?lcdid=36715
160. Aetna, Participating provider precertification list, updated 1 December 2026. https://www.aetna.com/content/dam/aetna/pdfs/aetnacom/healthcare-professionals/2026_Precert_List.pdf
161. Aetna, Clinical Policy Bulletin 0227, Breast and Ovarian Cancer Susceptibility Gene Testing. https://www.aetna.com/cpb/medical/data/200_299/0227.html
162. CMS, E-Prescribing adopted standards and transactions (read in summary only). https://www.cms.gov/Medicare/E-Health/Eprescribing/Adopted-Standard-and-Transactions
163. CMS, fact sheet: Contract Year 2026 Policy and Technical Changes to the Medicare Advantage Program (CMS-4208-F), 4 April 2025. https://www.cms.gov/newsroom/fact-sheets/contract-year-2026-policy-and-technical-changes-medicare-advantage-program-medicare-prescription-final
164. CMS, fact sheet: Medicare Outpatient Observation Notice (MOON), 8 December 2016. https://cms.gov/newsroom/fact-sheets/medicare-outpatient-observation-notice-moon
165. UnitedHealthcare, 2026 Care Provider Administrative Guide for Commercial, Individual Exchange and Medicare Advantage plans (notice). https://www.uhcprovider.com/en/resource-library/news/2026/admin-guide-2026.html
166. 42 CFR 422.138 (eCFR.io, edition of 1 July 2026). https://ecfr.io/Title-42/Section-422.138
167. Louisiana Healthcare Connections, Concurrent Review, policy LA.UM.36 (formerly LA.UM.01.07), revised 4 March 2026, posted by the Louisiana Department of Health. https://ldh.la.gov/assets/medicaid/MCPP/05_22_26/2026-LHCC-991_LA.UM.36_Concurrent_Review_Committee.pdf
168. 42 CFR 482.30, Condition of participation: Utilization review (LII). https://www.law.cornell.edu/cfr/text/42/482.30
169. UnitedHealthcare, Skilled nursing facility prior authorization and inpatient admission process, quick reference guide PCA-3-24-02281 (December 2024). https://ams-gateway.uhcprovider.com/content/dam/provider/docs/public/resources/skilled-nursing-facilities/SNF-PA-Inpatient-Admission-Process.pdf
170. UnitedHealthcare post-acute care provider forum slides (2026): request up to 48 hours before discharge, documents, portal. https://green-gateway.uhcprovider.com/content/dam/provider/docs/public/resources/skilled-nursing-facilities/SNF-Post-Acute-Care-Provider-Forum.pdf
171. Ohio Department of Medicaid, MyCare Ohio Prior Authorization and Level of Care for Medicare Nursing Facility Stays, October 2018. https://dam.assets.ohio.gov/image/upload/medicaid.ohio.gov/Providers/ProviderTypes/Managed%20Care/PolicyGuidance/MCOP-NF-FAQ.pdf
172. CMS, fact sheet: 2024 Medicare Advantage and Part D Final Rule (CMS-4201-F). https://www.cms.gov/newsroom/fact-sheets/2024-medicare-advantage-and-part-d-final-rule-cms-4201-f
173. 42 USC 1395dd (EMTALA). https://www.law.cornell.edu/uscode/text/42/1395dd
174. 42 USC 1395w-22. https://www.law.cornell.edu/uscode/text/42/1395w-22
175. 42 USC 1396u-2. https://www.law.cornell.edu/uscode/text/42/1396u-2
176. 42 USC 300gg-111. https://www.law.cornell.edu/uscode/text/42/300gg-111
177. 45 CFR 149.20. https://www.ecfr.gov/current/title-45/section-149.20
178. HHS OIG, Some Medicare Advantage Organization Denials of Prior Authorization Requests Raise Concerns About Beneficiary Access to Medically Necessary Care, OEI-09-18-00260, April 2022. https://www.oversight.gov/sites/default/files/oig-reports/HHSOIG/OEI-09-18-00260.pdf
179. CMS, NCD 220.2 Magnetic Resonance Imaging. https://www.cms.gov/medicare-coverage-database/view/ncd.aspx?ncdid=177
180. CMS, LCD L37848 Lumbar Spinal Fusion (Palmetto GBA). https://www.cms.gov/medicare-coverage-database/view/lcd.aspx?lcdid=37848
181. Aetna, Clinical Policy Bulletin 0743, Spinal Surgery: Laminectomy and Fusion. https://www.aetna.com/cpb/medical/data/700_799/0743.html
182. UnitedHealthcare, commercial radiology prior notification and authorization CPT code list. https://www.uhcprovider.com/content/dam/provider/docs/public/prior-auth/radiology/COMM-Radiology-Prior-Notification-Authorization-CPT-Code-List.pdf
183. UnitedHealthcare, Medical Records Documentation Used for Reviews, MRDUR01.26, effective 1 December 2026. https://www.uhcprovider.com/content/dam/provider/docs/public/policies/protocols/Medical-Record-Requirements-for-Pre-Service.pdf
184. UnitedHealthcare, Spinal Fusion and Decompression, 2026T0639K, effective 1 December 2026. https://www.uhcprovider.com/content/dam/provider/docs/public/policies/comm-medical-drug/spinal-fusion-decompression.pdf
185. Iowa HHS, Radiology Codes Requiring Prior Authorization, updated 4 February 2026. https://hhs.iowa.gov/media/11666/download
186. UnitedHealthcare, Cardiovascular and Radiology Imaging Guidelines V1.0.2027 (commercial and exchange), effective 2 February 2027. https://www.uhcprovider.com/content/dam/provider/docs/public/prior-auth/r-c/COMM-Exchange-Rad-Card-Guidelines-02-2027.pdf
187. Iowa Administrative Code, 441 IAC 78.28. https://www.legis.iowa.gov/docs/iac/rule/05-27-2026.441.78.28.pdf
188. UnitedHealthcare, Radiology prior authorization: list of commercial and exchange imaging guideline versions (2026 and 2027). https://www.uhcprovider.com/en/prior-auth-advance-notification/radiology-prior-authorization.html
189. CMS, NCD 110.10 Intravenous Iron Therapy. https://www.cms.gov/medicare-coverage-database/view/ncd.aspx?NCDId=156
190. UnitedHealthcare, Medicare Part B Step Therapy Programs, IAP.001.30, effective 1 July 2026. https://www.uhcprovider.com/content/dam/provider/docs/public/policies/index/mamp/medicare-part-b-step-therapy-programs-07012026.pdf
191. UnitedHealthcare, Intravenous Iron Replacement Therapy (Injectafer and Monoferric), 2026D0088S, effective 1 December 2026. https://www.uhcprovider.com/content/dam/provider/docs/public/policies/comm-medical-drug/iv-iron-replacement-therapy.pdf
192. Cigna, Drug Coverage Policy IP0748, Ferric Carboxymaltose, effective 15 October 2026. https://static.cigna.com/assets/chcp/pdf/coveragePolicies/pharmacy/ip_0748_coveragepositioncriteria_injectafer.pdf
193. CareSource, Ohio Medicaid pharmacy policy IV Iron Products, OH-MED-P-366685, effective 1 July 2024. https://www.caresource.com/documents/medicaid-oh-policy-pharmacy-iv-iron-products-20240708.pdf
194. CMS, LCD L39237 Erythropoiesis Stimulating Agents (Palmetto GBA). https://www.cms.gov/medicare-coverage-database/view/lcd.aspx?lcdid=39237
195. CMS, Article A58982 Billing and Coding: Erythropoiesis Stimulating Agents (Palmetto GBA), version 21. https://www.cms.gov/medicare-coverage-database/view/article.aspx?articleid=58982&ver=21
196. CMS, Article A56462 Billing and Coding: Erythropoiesis Stimulating Agents (ESA) (CGS), version 38. https://www.cms.gov/medicare-coverage-database/view/article.aspx?articleid=56462&ver=38
197. CMS, Electronic prior authorization: industry commitments, finalized and proposed rulemaking (snapshot PDF). https://www.cms.gov/files/document/electronic-prior-authorization-industry-commitments-finalized-proposed-rulemaking.pdf
198. CMS, Electronic Prior Authorization overview (last modified 10 November 2026). https://www.cms.gov/priorities/electronic-prior-authorization/overview
199. Inferno framework, Da Vinci PAS test kit repository (GitHub): suites, public reference implementation for server testing, sample collection for client testing, local install. https://github.com/inferno-framework/davinci-pas-test-kit
200. HL7 Da Vinci, Prior Authorization Reference Implementation, container image hlseven/davinci-prior-auth. https://hub.docker.com/r/hlseven/davinci-prior-auth
201. CMS, Interoperability frequently asked questions: general (Medicare FFS Prior Authorization API and PCG-FHIR server). https://www.cms.gov/initiatives/burden-reduction/overview/interoperability/frequently-asked-questions/general
202. CMS, esMD Health Information Handler implementation guide (30 September 2025): onboarding and gateway environment testing. https://www.cms.gov/files/document/hih-implementation-guide-9-30-2025.pdf
203. CMS, esMD FHIR implementation guide: onboarding process and UAT test environment. https://esmdguide-fhir.cms.hhs.gov/OnboardingProcess.html

Prepared by NANDHU S K
