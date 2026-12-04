# Prior authorization path map: setting, service, payer and channel

Research and design only. No application code was written or changed. Status as of 4 December 2026. Every regulatory, date, payer and program claim carries a source number from the list at the end. Anything that could not be read in a public source is marked "not verified". Where no source describes how work is done, the item is listed as a question for the subject-matter expert (SME) instead of a guess. Points marked "KANINI analysis" are reasoning, not sourced fact.

This document extends phase 1 (`PA_END_TO_END.md`). Phase 1 split prior authorization (PA) by payer: Route A (ePA payers), private payers, and Medicare and Medicaid. After this first use, the plain names are used. This document puts the care setting and the service first, and groups them into six paths.

## Contents

- [1. Find your path](#1-find-your-path)
- [2. Path cards](#2-path-cards)
- [3. Lookup: setting and service to path](#3-lookup-setting-and-service-to-path)
- [4. Payer and channel adapters](#4-payer-and-channel-adapters)
- [5. Service types](#5-service-types)
- [6. Emergency and urgent care in detail](#6-emergency-and-urgent-care-in-detail)
- [7. What this means for the rule store](#7-what-this-means-for-the-rule-store)
- [8. Questions for the subject-matter expert](#8-questions-for-the-subject-matter-expert)
- [9. Corrections to phase 1](#9-corrections-to-phase-1)
- [10. Not verified](#10-not-verified)
- [Sources](#sources)

---

## 1. Find your path

### 1.1 Why six paths, not hundreds

Settings, services, payers and channels multiply into hundreds of branches. Most of them do not change the steps. They change only a detail inside a step. So the map separates the two (KANINI analysis):

- **What changes the flow, and so makes a separate path:**
  - clinical timing: an emergency, or an inpatient stay with review during the stay;
  - the benefit: pharmacy-benefit drugs run on their own ePA standard;
  - who holds the PA: the ordering clinician is not the organization that performs and bills;
  - a discharge dependency: a post-acute transfer during an inpatient stay.
- **What changes only a detail, and so is a table or an adapter:**
  - the payer route and the channel (section 4);
  - a specialty hospital, which follows the path for its service;
  - the specific service, which changes the documentation checklist inside the Gather step, not the steps themselves (PAYER_DOCUMENTATION.md, section 4).

### 1.2 The hub

```mermaid
flowchart TD
    A[Order, booking or arrival] --> E{Emergency?}
    E -- Yes --> P1[1 Emergency and<br/>post-stabilization]
    E -- No --> W{Which path?}
    W --> P2[2 Scheduled outpatient,<br/>clinic, infusion]
    W --> P3[3 Split ownership:<br/>lab, imaging center, DME]
    W --> P4[4 Pharmacy drug]
    W --> P5[5 Elective admission]
    W --> P6[6 Post-acute transfer]
    P1 & P2 & P3 & P4 & P5 & P6 --> C[Check]
    C --> G[Gather:<br/>documentation assembly]
    G --> S[Submit]
    S --> R[Response]
    R --> F[Follow-up]
    S --- AD[Payer and channel adapters:<br/>PAS, X12 278, portal, fax, esMD, SCRIPT]
    classDef core fill:#0072B4,color:#fff,stroke:#0072B4
    class G core
```

**Gather is the centre of the value.** The same case needs different documents for different payers. For example, IV iron needs trials of two preferred irons for one plan, post-infusion lab results for another, and a prescriber statement for a third (PAYER_DOCUMENTATION.md, sections 1 and 4.3). The documentation assembly agent does this work inside Gather.

### 1.3 The six paths in plain words

| Path | Example settings and services | When PA happens | Main pain points | Which agent helps | Where a person decides |
| :-- | :-- | :-- | :-- | :-- | :-- |
| [1. Emergency and post-stabilization](#21-path-1-emergency-and-post-stabilization) | Emergency department visit; admission from the emergency department | Never for screening and stabilization. After stabilizing treatment starts: notice of admission, and pre-approval of post-stabilization care for some payers | Notice deadlines differ by payer. Post-stabilization rules differ by payer type | Follow-up tracks the notice deadline and the 1-hour clock. No agent prompts for PA before stabilizing treatment has started | The treating physician decides when the patient is stable. Staff send the notice |
| [2. Scheduled outpatient, clinic and infusion](#22-path-2-scheduled-outpatient-clinic-and-infusion) | A procedure in the office, a hospital outpatient department or a surgery center; an infused drug; therapy | At order entry or at scheduling, before the service | Hard to know whether PA is needed. The same procedure can need PA in one setting and not another. Each payer wants different evidence for the same drug | Check and Gather says whether PA is needed and builds the evidence. Submit sends it by the payer's channel | The clinician signs the clinical answers. Staff approve before sending |
| [3. Split ownership](#23-path-3-split-ownership) | An outside lab or genetic test; a freestanding imaging center; equipment from a DME supplier; scheduled non-emergency ambulance | At order entry by the ordering clinician, or by the supplier before it delivers. The performing organization must know the PA is in place before the service | It is unclear who submits. Key evidence, such as family history, sits in notes | Check and Gather at the ordering side; a status check at the performing side before the service | The ordering clinician signs. The performing organization decides whether to go ahead |
| [4. Pharmacy-benefit drugs](#24-path-4-pharmacy-benefit-drugs) | A drug the patient fills at a retail or mail pharmacy | At prescribing, through e-prescribing | Few EHRs offer ePA for drugs. The PA information in the EHR is often wrong | Check and Gather confirms the benefit and the evidence; the request goes on the e-prescribing ePA standard | The prescriber signs |
| [5. Elective inpatient admission](#25-path-5-elective-inpatient-admission-with-concurrent-review) | A planned surgery with a hospital stay | Before admission, at admission (notice), and during the stay (concurrent review) | PA and notice run on different clocks. Late notice costs payment. Repeated clinical updates during the stay | Check and Gather before admission. Follow-up tracks notice and each review request, and drafts the clinical update | The admitting physician decides. Review staff approve each update. A person decides on appeals |
| [6. Post-acute transition](#26-path-6-post-acute-transition) | A move from the hospital to a skilled nursing facility, inpatient rehab, long-term care hospital or home health | At discharge planning, during the inpatient stay | The patient waits in the hospital for the decision. Medicare Advantage plans overturn almost all appealed nursing facility denials | Check and Gather pulls functional status and therapy notes. Follow-up tracks the decision against the discharge date | The physician chooses the setting. The case manager approves the package. A person decides on appeal |

### 1.4 Testing the proposed six paths

The six proposed paths were tested against the research. Two changes and one clarification follow:

- **Non-emergency ambulance moves from path 2 to path 3.** Medicare's ambulance PA program applies to the ambulance supplier, not the ordering clinician (phase 1, Route C table) [8].
- **DME stays in path 3.** In Medicare's DME program, CMS answers "the requester of the PAR (i.e., the entity who will submit the claim for payment)", which is the supplier, not the ordering clinician [57].
- **Hospital outpatient and surgery center procedures stay in path 2,** with one hand-off. Under Original Medicare, a physician may submit for the hospital, and the tracking number must reach the hospital's claim (partly verified). The steps are the same, so this is a note on the card, not a separate path. Who submits for surgery center cases is SME question 5.
- **Imaging at a freestanding center** sits in path 3 when the center is a separate organization from the ordering clinician. At UnitedHealthcare, "The ordering health care professional's office is responsible" for the PA, and the center must confirm it before the scan [56]. Other payers were not checked (SME question 12).
- **Specialty hospitals** are not a path. No public source sets PA rules specific to them, so they follow path 2 or path 5 by service (SME question 9).
- **Later care after an emergency** leaves path 1. Follow-up after discharge falls under normal PA rules (section 6.2), so it joins path 2, 3 or 5.

## 2. Path cards

Every card has the same layout:
- when PA happens;
- a swimlane flowchart: agents on top, then the ordering clinician, PA staff, the performing organization where ownership is split, and the payer;
- the five steps as the spine;
- where a person decides;
- two or three numbered pain points.

In the flowcharts, blue boxes are agents and green boxes are decisions made by a person.

### 2.1 Path 1: Emergency and post-stabilization

**When PA happens.** Never for emergency screening and stabilization [30][31][33][36][40]. The hospital may contact the plan once screening is done and stabilizing treatment has started [31][32]. After admission, payer contracts require notice [24][48]. For Medicare Advantage and Medicaid managed care, care after stabilization needs pre-approval, under a 1-hour rule [34][37]. Later care follows normal PA rules [35].

```mermaid
flowchart LR
    subgraph AG[Agents]
        F[Response and Follow-up:<br/>notice deadline, 1-hour clock]
    end
    subgraph CL[Treating clinician]
        T[Screening and<br/>stabilizing treatment]
        D[Decides patient<br/>is stable]
    end
    subgraph ST[PA staff]
        N[Send admission notice]
        Q[Request post-stabilization<br/>approval]
    end
    subgraph PY[Payer]
        P[Answer within 1 hour,<br/>or the plan pays]
    end
    T --> N --> F
    T --> D --> Q --> P --> F
    classDef agent fill:#0072B4,color:#fff,stroke:#0072B4
    classDef human fill:#C5DD6F,color:#231F20,stroke:#C5DD6F
    class F agent
    class D,N,Q human
```

| Step | In this path | Agent | Person |
| :-- | :-- | :-- | :-- |
| Check | Is this emergency screening or stabilization? Then no PA. Which notice and post-stabilization rule applies to this payer type [34][37][41] | Check and Gather reads the payer type and loads the rule. It never prompts for PA before stabilizing treatment has started [31] | |
| Gather | Only for a post-stabilization request or later care | Documentation assembly builds the clinical summary | The clinician confirms it |
| Submit | Admission notice by the payer's channel, for example portal or electronic transaction [24]. Post-stabilization request to Medicare Advantage or Medicaid managed care | Submit uses the payer's adapter | Staff send the notice |
| Response | The plan must answer a post-stabilization request within 1 hour, or it pays for care given to keep the patient stable [34] | Response and Follow-up records the request time | |
| Follow-up | Notice deadlines: 24 hours at UnitedHealthcare, two business days at Aetna [24][48]. The plan's duty ends at takeover, transfer, agreement or discharge [34] | Response and Follow-up tracks each clock | A person handles any disagreement with the plan |

**Where a person decides.** The treating physician decides when the patient is stable, and that decision binds the plan [34][37]. Staff send the notice and the post-stabilization request.

**Pain points.**
1. Notice deadlines differ by payer: 24 hours at one, two business days at another [24][48].
2. Post-stabilization rules differ by payer type. Medicare Advantage and Medicaid managed care use pre-approval with a 1-hour rule [34][37]. For private plans, out-of-network care stays emergency care until notice and consent conditions are met [41][43].
3. Staff must judge when PA rules start again (KANINI analysis).

Original Medicare has no PA program that covers emergency services [5][11]. Section 6 gives the full rules and sources.

### 2.2 Path 2: Scheduled outpatient, clinic and infusion

One organization orders and performs. Examples: a procedure in the office, a hospital outpatient department or a surgery center; an infused or injected drug on the medical benefit; therapy.

**When PA happens.** At order entry or at scheduling, before the service [15].

```mermaid
flowchart LR
    subgraph AG[Agents]
        A1[Check and Gather]
        A2[Documentation<br/>assembly]
        A3[Submit:<br/>channel adapter]
        A4[Response and<br/>Follow-up]
    end
    subgraph CL[Ordering clinician]
        O[Orders or books]
        S[Signs clinical<br/>answers]
    end
    subgraph ST[PA staff]
        V[Approve before<br/>sending]
        X[Peer-to-peer<br/>or appeal]
    end
    subgraph PY[Payer]
        P[Decision]
    end
    O --> A1 --> A2 --> S --> V --> A3 --> P --> A4
    A4 -. denial .-> X
    classDef agent fill:#0072B4,color:#fff,stroke:#0072B4
    classDef human fill:#C5DD6F,color:#231F20,stroke:#C5DD6F
    class A1,A2,A3,A4 agent
    class S,V,X human
```

| Step | In this path | Agent | Person |
| :-- | :-- | :-- | :-- |
| Check | Is the service on the payer's PA list, and is the site of care reviewed? Aetna reviews some procedures in "an outpatient hospital setting (NOT in an ambulatory surgical facility or office setting)" [17] | Check and Gather answers from the payer's CRD service where live, and from the rule store otherwise | |
| Gather | The payer's evidence list for this service. For drugs, step therapy records [28] | Documentation assembly finds each item in the chart and lists the gaps | The clinician signs the clinical answers |
| Submit | By the payer's channel. Original Medicare listed procedures go through esMD | Submit picks the adapter | Staff approve before sending |
| Response | Decision within 7 calendar days, or 72 hours if expedited, for the payers under CMS-0057-F from 2026 [2][3]. Original Medicare outpatient list: 7 calendar days, or 2 business days if expedited [6] | Response and Follow-up reads the decision and the reason codes | |
| Follow-up | Under Original Medicare, the tracking number must reach the hospital's claim (partly verified) | Response and Follow-up passes it to billing | A person decides on peer-to-peer talks and appeals |

**What sits in this path.**
- **Original Medicare, hospital outpatient list:**
  - Blepharoplasty, botulinum toxin injections, panniculectomy, rhinoplasty and vein ablation since July 2020.
  - Cervical fusion with disc removal and implanted spinal neurostimulators since July 2021.
  - Facet joint interventions since July 2023 [6].
  - The CY 2027 outpatient payment rule keeps these eight categories and adds eight botulinum toxin codes from 1 July 2027 [51].
- **The ASC demonstration** covers the same five services in ten states from 2026. It is voluntary; without PA the claim gets prepayment review [9].
- **The WISeR model** covers selected services in outpatient hospitals, surgery centers, offices and homes, in six states, for Original Medicare only. Technology companies review the requests, and their clinicians review any non-affirmation [10].
- **Medical-benefit drugs** are outside CMS-0057-F [1]. CMS-0062-P would bring them onto the FHIR PA API from 1 October 2027, but its payer provisions are still proposed [4][54]. The prototype already holds rules for this path: the Palmetto ESA LCD and the UnitedHealthcare Medicare Advantage step therapy policy for IV iron.
- **Therapy** example: UnitedHealthcare Medicare Advantage requires PA for physical, speech and occupational therapy in some Arizona and California plans from 1 February 2026 [26].

**Where a person decides.** The clinician signs the clinical answers. Staff approve before sending. A person decides whether to move a case to another site when site-of-care review applies, and on peer-to-peer talks and appeals.

**Pain points.**
1. It is hard to know whether PA is needed: 63% of physicians say so for drugs and 62% for medical services. Phone is still the most common channel for medical services [15].
2. The same procedure can need PA in one setting and not another [17].
3. Each payer asks for different evidence for the same drug (PAYER_DOCUMENTATION.md, section 4.3).

### 2.3 Path 3: Split ownership

The ordering clinician is not the organization that performs and bills. Examples: an outside lab or genetic test, a freestanding imaging center, equipment from a DME supplier, and scheduled non-emergency ambulance.

**When PA happens.** At order entry, by the ordering clinician, or by the supplier before it delivers. Either way, the performing organization must know the PA is in place before the service.

```mermaid
flowchart LR
    subgraph AG[Agents]
        A1[Check and Gather]
        A2[Documentation<br/>assembly]
        A3[Submit and<br/>Follow-up]
    end
    subgraph CL[Ordering clinician]
        O[Orders]
        S[Signs clinical<br/>answers]
    end
    subgraph PF[Performing organization]
        C[Confirms PA<br/>before service]
        G[Goes ahead<br/>or returns order]
    end
    subgraph PY[Payer]
        P[Decision]
    end
    O --> A1 --> A2 --> S --> A3 --> P --> C --> G
    classDef agent fill:#0072B4,color:#fff,stroke:#0072B4
    classDef human fill:#C5DD6F,color:#231F20,stroke:#C5DD6F
    class A1,A2,A3 agent
    class S,G human
```

| Step | In this path | Agent | Person |
| :-- | :-- | :-- | :-- |
| Check | Who holds the PA for this payer and service? UnitedHealthcare requires labs to register their tests in its Genetic Test Registry [18]. Some plans hand lab and imaging review to benefit managers [19][20] | Check and Gather reads the payer's rule, including who must request | |
| Gather | The evidence list. For genetic tests, family history usually sits in notes (PAYER_DOCUMENTATION.md, section 4.4) | Documentation assembly | The ordering clinician signs |
| Submit | By whoever holds the PA. Under Medicare, the DME supplier requests [57], and ambulance suppliers request under the ambulance program [8]. At UnitedHealthcare, the ordering office requests imaging [56] | Submit, for the party that holds the PA | Staff approve before sending |
| Response | The decision goes to the requester | Response and Follow-up | |
| Follow-up | The performing organization checks the PA before the service | A status check at the performing side | The performing organization decides whether to go ahead |

**What sits in this path.**
- **Outside labs and genetic tests.** One plan's lab program puts a duty on the performing lab to confirm the ordering physician got PA (partly verified). Lab benefit managers run these reviews for some plans [19].
- **Freestanding imaging centers.** At UnitedHealthcare, the ordering office gets the PA. "Before performing the advanced outpatient imaging procedure", the center must confirm that PA is complete [56]. Some payers delegate imaging review to a radiology benefit manager, and site-of-care review can steer a case from the hospital to a freestanding center [20].
- **DME.** Original Medicare keeps a required PA list for DME [7]. The supplier, as the party that bills, submits the request [57].
- **Scheduled non-emergency ambulance.** Medicare's program applies to ambulance suppliers [8].
- **Home health started from the community, without a hospital stay.** In the Review Choice Demonstration, the home health agency chooses pre-claim review or postpayment review [13].

**Where a person decides.** The ordering clinician signs the clinical answers. Staff approve before sending. The performing organization decides whether to go ahead.

**Pain points.**
1. Who submits differs by service and payer: the supplier for Medicare DME [57], the ordering office for UnitedHealthcare imaging [56], and no clear public rule for many genetic tests (SME questions 6 and 12).
2. Key evidence for genetic tests, such as a three-generation pedigree, usually sits in notes (PAYER_DOCUMENTATION.md, section 4.4).
3. The performing organization needs the approval but did not make the request (KANINI analysis).

### 2.4 Path 4: Pharmacy-benefit drugs

A drug the patient fills at a retail or mail pharmacy. The plan or its pharmacy benefit manager reviews it.

**When PA happens.** At prescribing. The prescriber's system sends the request in NCPDP SCRIPT, and the payer answers in SCRIPT [4].

```mermaid
flowchart LR
    subgraph AG[Agents]
        A1[Check and Gather:<br/>benefit and evidence]
        A4[Response and<br/>Follow-up]
    end
    subgraph CL[Prescriber]
        O[Prescribes]
        S[Signs]
    end
    subgraph ST[PA staff]
        V[Approve before<br/>sending]
    end
    subgraph PY[Plan or pharmacy benefit manager]
        E[SCRIPT ePA<br/>request]
        P[Decision]
    end
    O --> A1 --> S --> V --> E --> P --> A4
    classDef agent fill:#0072B4,color:#fff,stroke:#0072B4
    classDef human fill:#C5DD6F,color:#231F20,stroke:#C5DD6F
    class A1,A4 agent
    class S,V human
```

| Step | In this path | Agent | Person |
| :-- | :-- | :-- | :-- |
| Check | Medical or pharmacy benefit? Is PA needed? | Check and Gather | Staff decide the benefit when the plan's rules are unclear (KANINI analysis) |
| Gather | Prior drugs tried, labs, diagnosis | Documentation assembly | The prescriber signs |
| Submit | NCPDP SCRIPT ePA through e-prescribing. Part D has required support since 2022 [29] (partly verified) | Submit's SCRIPT adapter, or a hand-off to the EHR's e-prescribing | Staff approve before sending |
| Response | Decision in SCRIPT [4] | Response and Follow-up | |
| Follow-up | Appeal if denied | Response and Follow-up drafts the appeal | A person decides on appeal |

**What sits in this path.** CMS-0057-F excludes all drugs [1]. CMS-0062-P proposes NCPDP SCRIPT for pharmacy-benefit drugs from 1 October 2027; it is still proposed [4][54].

**Where a person decides.** The prescriber signs. Staff approve before sending. A person decides on appeal.

**Pain points.**
1. Only 24% of physicians say their EHR offers ePA for prescription drugs [15].
2. 27% say the drug PA information in their EHR is "rarely or never accurate" [15].
3. Drugs are outside the federal ePA rule today; the rule that would add them is only proposed [1][4].

### 2.5 Path 5: Elective inpatient admission with concurrent review

**When PA happens.** Before admission (PA), at admission (notice), and during the stay (concurrent review).

```mermaid
flowchart LR
    subgraph AG[Agents]
        A1[Check and Gather]
        A2[Documentation<br/>assembly]
        A4[Follow-up: notice<br/>and review clocks]
    end
    subgraph CL[Admitting physician]
        O[Plans admission]
    end
    subgraph ST[PA and review staff]
        V[Approve request]
        U[Approve each<br/>clinical update]
    end
    subgraph PY[Payer]
        P[PA decision]
        R[Concurrent review]
    end
    O --> A1 --> A2 --> V --> P --> A4 --> U --> R --> A4
    classDef agent fill:#0072B4,color:#fff,stroke:#0072B4
    classDef human fill:#C5DD6F,color:#231F20,stroke:#C5DD6F
    class A1,A2,A4 agent
    class O,V,U human
```

| Step | In this path | Agent | Person |
| :-- | :-- | :-- | :-- |
| Check | Does the stay need PA? Aetna lists "Inpatient stays (except hospice)" [17]. Original Medicare has no PA for admission (inferred from the CMS program list) [5] | Check and Gather | |
| Gather | Evidence for admission. Medicare Advantage plans must follow the inpatient admission criteria in 42 CFR 412.3, including the "two-midnight benchmark" [22] | Documentation assembly | The admitting physician decides on admission; plans should defer to that judgment [22] |
| Submit | The PA request, then notice at admission: 24 hours at UnitedHealthcare, two business days at Aetna [24][48][49] | Submit | Staff approve |
| Response | After notice, UnitedHealthcare decides "within 1 business day of receiving complete clinical information" [25]. From 2026, a Medicare Advantage plan may reopen an approved admission only "for obvious error or fraud" [23] | Response and Follow-up | |
| Follow-up | Concurrent review during the stay. Decisions during a stay can be appealed [23] | Follow-up drafts each clinical update from the chart | Review staff approve each update. A person decides on peer-to-peer talks and appeals |

**Where a person decides.** The admitting physician decides on admission. Review staff approve each clinical update. A person decides on peer-to-peer talks and appeals.

**Pain points.**
1. PA and notice run on different clocks, and the notice deadline differs by payer [24][25][48].
2. Late notice reduces payment under some contracts [24].
3. The plan asks for clinical updates during the stay. How often is not found in a public source (SME question 2).

### 2.6 Path 6: Post-acute transition

A move from the hospital to a skilled nursing facility (SNF), inpatient rehab facility (IRF), long-term care hospital (LTCH) or home health.

**When PA happens.** At discharge planning, while the patient is still in the hospital.

```mermaid
flowchart LR
    subgraph AG[Agents]
        A1[Check and Gather]
        A2[Documentation<br/>assembly]
        A4[Follow-up: decision<br/>vs discharge date]
    end
    subgraph CL[Physician]
        O[Chooses the<br/>post-acute setting]
    end
    subgraph ST[Case manager]
        V[Approves the<br/>package]
        X[Appeal or<br/>other setting]
    end
    subgraph PY[Payer]
        P[Decision]
    end
    O --> A1 --> A2 --> V --> P --> A4
    A4 -. denial .-> X
    classDef agent fill:#0072B4,color:#fff,stroke:#0072B4
    classDef human fill:#C5DD6F,color:#231F20,stroke:#C5DD6F
    class A1,A2,A4 agent
    class O,V,X human
```

| Step | In this path | Agent | Person |
| :-- | :-- | :-- | :-- |
| Check | Original Medicare: no PA for SNF or LTCH stays; IRF and home health use pre-claim review in listed states [12][13]. Medicare Advantage plans may require PA, for example UnitedHealthcare for SNF, IRF and LTAC in certain plans [27] | Check and Gather | |
| Gather | Functional status and therapy notes | Documentation assembly | The physician chooses the setting |
| Submit | By the payer's channel | Submit | The case manager approves the package |
| Response | If the physician orders a setting and the patient meets Medicare criteria, a Medicare Advantage plan "cannot deny admission to that post-acute setting and/or redirect the care to a different setting" [22] | Response and Follow-up flags a denial that conflicts with that rule | |
| Follow-up | A length-of-stay prediction "alone must not be used as the basis to terminate post-acute care services" [22]. New enrollees get a 90-day transition period [21] | Follow-up tracks the decision against the discharge date | A person decides on appeal or another setting |

**Where a person decides.** The physician chooses the post-acute setting. The case manager approves the package. A person decides on appeal or another setting.

**Pain points.**
1. In an OIG review of 19 Medicare Advantage plans, 12% of SNF admission requests were denied in June 2024. Of the 18% of denials appealed, 95% were overturned. OIG: "The extremely high overturn rate indicates that some enrollees were initially denied medically necessary care" [55].
2. One contractor handled half of all requests and denied 14%, against 11% for plans reviewing in-house. Requests from nursing home residents were denied 40% of the time, against 11% for other enrollees [55].
3. The patient waits in the hospital until the decision comes (KANINI analysis; how long is SME question 4).

## 3. Lookup: setting and service to path

| Setting | Service | Path |
| :-- | :-- | :-- |
| Emergency department | Screening and stabilizing treatment | 1 |
| Emergency department | Admission to stabilize | 1, then 5 for the rest of the stay (KANINI analysis) |
| Physician office or clinic | Procedure done in the office | 2 |
| Physician office or clinic | Drug infused or injected in the office (medical benefit) | 2 |
| Physician office or clinic | Imaging done in its own department | 2 |
| Physician office or clinic | Imaging at a freestanding center | 3 |
| Physician office or clinic | Outside lab test, including genetic tests | 3 |
| Physician office or clinic | Equipment from a DME supplier | 3 |
| Physician office or clinic | Drug filled at a pharmacy | 4 |
| Hospital outpatient department | Scheduled procedure, infusion or therapy | 2 |
| Ambulatory surgery center | Scheduled procedure | 2 |
| Ambulance supplier | Repetitive scheduled non-emergency transport | 3 |
| Home health agency | Home health without a hospital stay | 3 |
| Hospital inpatient | Planned surgery or medical stay | 5 |
| Hospital inpatient | Move to SNF, IRF, LTCH or home health | 6 |
| Specialty hospital | Any | 2 or 5, by service |

## 4. Payer and channel adapters

The payer route and the channel change how the Submit agent sends the request and how fast the payer must answer. They do not change the path.

| Route | Who | Channel today | From 2027 | Decision clock |
| :-- | :-- | :-- | :-- | :-- |
| ePA payers | Medicare Advantage; Medicaid and CHIP, fee-for-service and managed care; QHP issuers on the federally facilitated exchanges [2] | X12 278, portal or fax [1] | FHIR PA API (CRD, DTR, PAS) from 1 January 2027 [2] | 72 hours expedited, 7 calendar days standard, from 2026. Exchange plan issuers are exempt from these clocks [2] |
| Private payers | Employer and commercial plans | X12 278 through a clearinghouse, portal, fax or phone [1] | No federal change | ERISA plans: 72 hours urgent, 15 days standard [47] |
| Medicare and Medicaid | Original Medicare; each state's own process | Original Medicare: esMD to the MAC for the listed programs. Medicaid: the state's channel | Original Medicare unchanged. State-run Medicaid and CHIP join the ePA payers | Original Medicare programs: 7 calendar days standard, 2 business days expedited [6][7] |

| Channel adapter in the Submit agent | Used for |
| :-- | :-- |
| Da Vinci PAS (FHIR) | ePA payers once their API is live |
| X12 278 with X12 275 attachments | Payers reached through a clearinghouse |
| esMD | Original Medicare's listed programs |
| Portal package | Staff submit by hand; the agent never automates a portal against its terms (phase 1, Part 6) |
| Fax packet | Payers with no electronic channel |
| NCPDP SCRIPT | Pharmacy-benefit drugs (path 4) |

Drugs are outside CMS-0057-F on every route [1]. The package each adapter sends is described in PAYER_DOCUMENTATION.md, section 6.

## 5. Service types

**How regulators group services.** CMS-0057-F covers "items and services" and excludes "drugs of any type", including drugs "administered by a provider" [1]. The AMA physician survey splits PA into two groups only, "prescription medications" and "medical services" [15]. The CAQH Index tracks PA as one transaction and does not split it by service [16]. No public source found gives an industry-standard list of service types. The groups below come from CMS program lists and one large payer's published list [5][17].

| Service type | Original Medicare PA? | Under CMS-0057-F? | Typical reviewer in private and MA plans | Notes |
| :-- | :-- | :-- | :-- | :-- |
| Advanced imaging (MRI, CT, PET) | No. The imaging appropriate use program was rescinded from 1 January 2024 [14] (partly verified) | Yes, as an item or service [1] | The plan, or a radiology benefit manager it delegates to [20] | Payers may add site-of-care review, which steers requests to freestanding centers [20] |
| Surgery and procedures | Only listed services: hospital outpatient list [6], ASC demonstration [9], WISeR model in six states [10] | Yes [1] | The plan; some procedures delegated | Aetna lists orthopedic and spine surgery, cardiology procedures and neurostimulators [17] |
| Genetic and molecular lab tests | MolDX is test registration and coverage, not PA (partly verified) | Yes [1] | The plan, or a lab benefit manager (category) [19] | UnitedHealthcare requires labs to register tests in its registry [18]. Aetna lists whole exome and whole genome sequencing [17] |
| Drugs, medical benefit (infused or injected in a clinic or outpatient hospital) | Botulinum toxin in the outpatient and ASC programs only [6][9] | No: excluded [1] | Plan medical review | CMS-0062-P proposes the FHIR PA API for these from 1 October 2027 (proposed only) [4] |
| Drugs, pharmacy benefit | Part D, through the plan | No: excluded [1] | The plan or its pharmacy benefit manager | NCPDP SCRIPT ePA. Part D has required support since 2022 [29] (partly verified) |
| Durable medical equipment | Yes, required list (DMEPOS) [7] | Yes [1] | The plan | |
| Post-acute stays (SNF, IRF, LTCH, home health) | No PA. Review Choice Demonstrations for IRF and home health in some states offer pre-claim review [12][13] | Yes [1] | The plan, sometimes a delegated vendor [27] | MA rules limit denials (path 6, section 2.6) [22] |
| Therapy (PT, OT, speech) | No | Yes [1] | The plan or a delegated vendor | Example: UnitedHealthcare MA in some Arizona and California plans from 1 February 2026 [26] |
| Non-emergency ambulance | Repetitive scheduled trips only (RSNAT) [8] | Yes [1] | The plan | |

**Medical benefit or pharmacy benefit.** This choice decides the channel for a drug. Aetna describes medical-benefit drugs as drugs "you usually wouldn't give yourself", given at a doctor's office or hospital outpatient department, and "not the same as" formulary drugs [17]. Medicare Advantage plans may apply step therapy to Part B drugs since 1 January 2019 [28]. The prototype's demo case, ESAs and IV iron, is a medical-benefit case.

## 6. Emergency and urgent care in detail

**The claim checked.** A common belief is that emergencies have no PA. The core of that belief is right, but it is too broad. Path 1 (section 2.1) shows how the work flows.

### 6.1 What holds: no PA for emergency screening and stabilization

| Payer type | Rule | Source |
| :-- | :-- | :-- |
| All, as a hospital duty (EMTALA) | The hospital "may not seek, or direct an individual to seek, authorization" for screening or stabilization until screening is done and stabilizing treatment has started. It may ask about insurance at registration if that causes no delay | 42 CFR 489.24(d)(4) [31]; 42 USC 1395dd(h) [30] |
| Medicare Advantage | The plan pays "Regardless of whether there is prior authorization for the services", using the prudent layperson test "regardless of final diagnosis" | 42 USC 1395w-22(d)(1)(E) [33]; 42 CFR 422.113(b)(2) [34] |
| Medicaid managed care | Coverage "without regard to prior authorization" is in the statute. The plan may not refuse to cover emergency services because notice was not given within 10 calendar days | 42 USC 1396u-2(b)(2)(A)(i) [36]; 42 CFR 438.114(d)(1)(ii) [37] |
| Private plans, including grandfathered plans | Coverage "Without the need for any prior authorization determination, even if the services are provided on an out-of-network basis" | 45 CFR 149.110(b)(1) [41]; 45 CFR 149.20(a)(1) [42]; 42 USC 300gg-111 [40] |
| Original Medicare | No PA program covers emergency services. The WISeR model "excludes ... emergency services" | [5][11] |

Emergency services include inpatient care needed to stabilize the patient. Medicare Advantage covers "inpatient and outpatient services" needed to stabilize [34]. Private plan rules cover stabilizing care "regardless of the department of the hospital" [41]. The treating physician decides when the patient is stable, and that decision binds the plan [34][37].

### 6.2 What still applies

1. **Contact with the plan.** Once screening is done and stabilizing treatment has started, the hospital "may seek authorization for all services from the plan", as long as this does not delay care [32].
2. **Admission notification.** Notification is not PA. Federal examples say a plan that "merely required that it be notified rather than a prior authorization" does not break the rule [38]. Payer contracts often require notice of an admission. UnitedHealthcare's example asks for notice within 24 hours, or the next business day, "from the time coverage information is known", and does not reduce payment for an emergency delay [25]. Aetna asks for notice of admissions through the emergency department "within two business days of the admission" [48].
3. **Post-stabilization care, Medicare Advantage and Medicaid managed care.**
   - Pre-approval applies [34][37]. The plan must still pay for care given:
     - to keep the patient stable within 1 hour of a pre-approval request;
     - when the plan does not answer within 1 hour;
     - when the plan cannot be reached;
     - when the plan and the treating physician disagree and no plan physician is available [34].
   - This duty ends when one of these happens:
     - a plan physician with privileges at the hospital takes over;
     - the patient is transferred to a plan physician;
     - the plan and the physician agree;
     - the patient is discharged [34].
4. **Post-stabilization care, private plans.**
   - Out-of-network care after stabilization stays "emergency services", with no PA, until every condition in 45 CFR 149.410(b) is met [41][43]:
     - the patient can travel by non-medical or non-emergency transport;
     - notice and consent are given;
     - the patient can consent.
   - Notice and consent never apply to care given "as a result of unforeseen, urgent medical needs that arise at the time an item or service is furnished" [43].
   - No agency text was found on whether in-network post-stabilization care can be put through ordinary utilization review. The 2021 interim final rules speak only of emergency services and of post-stabilization care that stays covered until notice and consent are given [50].
5. **Later and unrelated care.**
   - Elective follow-up after discharge falls under normal PA rules.
   - So does non-emergency transport.
   - An MA plan "is not responsible for the care provided for an unrelated non-emergency problem during treatment for an emergency situation" [35].
6. **"No PA" does not mean "always paid".** Plans may review claims afterward under the prudent layperson test. They may not use diagnosis lists or codes alone [37][41].

### 6.3 Urgent PA is a different thing

Two different ideas share the word "urgent":

| Term | What it means | Source |
| :-- | :-- | :-- |
| Expedited ("urgent") PA request | A service that still needs PA, decided on a faster clock: 72 hours for Medicare Advantage, Medicaid managed care and ERISA urgent care claims | 42 CFR 422.572(a)(1) [45]; 42 CFR 438.210(d)(2) [46]; 29 CFR 2560.503-1(f)(2)(i) [47] |
| MA "urgently needed services" | No PA, but defined by circumstance, not by the type of clinic: the member is out of the service area, or the network is "temporarily unavailable or inaccessible" | 42 CFR 422.113(b)(1)(iii) [34] |

So a visit to an in-network urgent care center inside the plan's area is not, by that fact alone, an "urgently needed service". Whether any MA plan requires PA for such visits was not verified. For private plans, the federal emergency rule covers hospital emergency departments and state-licensed freestanding emergency departments [41].

Standard decisions under CMS-0057-F take 7 calendar days from 2026, with 72 hours for expedited requests. This applies to Medicare Advantage, Medicaid managed care, Medicaid fee-for-service and CHIP [44][46][52][53].

### 6.4 Verdict

- **Correct:** no payer type may require PA for emergency screening and stabilization, including inpatient care needed to stabilize.
- **Too broad:** notification, post-stabilization pre-approval (MA and Medicaid managed care), and normal PA for later care all still apply.
- **Correction:** the ACA emergency rule (45 CFR 147.138(b)) applies only to plan years before 2022 [38][39]. The No Surprises Act rule replaced it and also covers grandfathered plans [42].

## 7. What this means for the rule store

The client's rule store already has the kinds this map needs. Each one is listed in `kanini_context/db/registry.sql`.

| Map element | Rule kind today | Fit |
| :-- | :-- | :-- |
| Is PA needed for this service, payer and site | `approval_required` | Fits. Site of care is held as a fact (`place_of_service`) |
| Emergency and post-stabilization exemptions | `exemption`, reasons `emergency`, `post_stabilization`, `emergency_or_urgent` | Fits. The federal rules in section 6.1 can be loaded as T1 rules with these reasons |
| Decision clocks | `decision_timeframe` (standard and expedited hours) | Fits |
| Evidence to send | `documentation_requirement` | Fits. See PAYER_DOCUMENTATION.md |
| Admission notification deadline | None | **Proposed:** a new obligation kind, for example `notification_deadline` with `hours`, `business_day_rule` and `clock_starts` (admission, or the time coverage is known) |
| The 1-hour post-stabilization response window | None | **Proposed:** hold it under the same obligation kind, or as a `decision_timeframe` with a minutes field. A design choice for the team |
| Site-of-care review | `approval_required` with a `place_of_service` condition | Fits, if site-of-care rules are written per place of service |

These are proposals for the curation team. No rule was added.

## 8. Questions for the subject-matter expert

No public source was found for these. They are listed instead of guessed.

1. In a hospital, how is PA work split between scheduling or patient access, utilization review, case management and physician office staff? Does it differ for elective admissions and admissions from the emergency department?
2. Who sends the admission notification, and who handles concurrent review updates? How often do payers ask for updates?
3. Which criteria sets do hospital review teams and payers use for inpatient versus observation status, and how are disputes handled (for example, peer-to-peer talks)?
4. For post-acute transitions, does the hospital case manager or the receiving SNF, IRF or LTCH submit the PA? How long do patients typically wait in the hospital for a decision?
5. For ASC cases, does the surgeon's office or the ASC submit the PA?
6. For genetic tests, does the ordering clinician or the performing lab submit, and how is it coordinated?
7. Which genetic and molecular tests most often need PA in practice?
8. For drugs given in a clinic, who checks medical versus pharmacy benefit and submits?
9. Do specialty hospitals follow any PA practices that differ from general acute hospitals?
10. How widely does each hospital department use payer portals, X12 278 and fax today?
11. For post-stabilization requests to MA and Medicaid plans, how do hospitals record the time of the request so the 1-hour rule can be shown later?
12. For imaging at a freestanding center, and for lab tests, who must get the PA at payers other than UnitedHealthcare: the ordering clinician or the performing organization?

## 9. Corrections to phase 1

- **ACA emergency rule.** Any phase 1 reference to 45 CFR 147.138 as the current emergency rule for private plans should point to the No Surprises Act rule, 45 CFR 149.110, for plan years from 2022 [38][41]. Phase 1 does not cite 147.138 directly; this note guards later work.
- **Emergency care.** Phase 1 did not cover emergency care. Path 1 (section 2.1) and section 6 add it.
- **Inpatient and concurrent review.** Phase 1 gave these one line. Path 5 (section 2.5) adds them.

## 10. Not verified

- MolDX described as registration and coverage, not PA: read from search summaries only.
- That a missing tracking number leads to a denied Original Medicare outpatient claim, and who may submit for the hospital: read from a MAC page summary only.
- That the imaging appropriate use program was rescinded from 1 January 2024: the CMS page was read in summary only.
- MA Part B drug decision times of 72 hours standard and 24 hours expedited: confirmed only in a payer guide.
- That no Original Medicare PA covers inpatient admission: inferred from the CMS program list.
- One plan's rule that the performing lab must confirm the ordering physician's PA: read in a search summary only.
- Whether any MA plan requires PA for in-network urgent care center visits.
- Whether in-network post-stabilization care for private plans may be put through utilization review. No agency text was found [50].
- Admission notification rules of payers other than UnitedHealthcare and Aetna.

## Sources

Checked between 1 and 4 December 2026.

1. CMS, CMS-0057-F final rule text. https://www.cms.gov/files/document/cms-0057-f.pdf
2. CMS, fact sheet: CMS Interoperability and Prior Authorization Final Rule (CMS-0057-F), 17 January 2024. https://www.cms.gov/newsroom/fact-sheets/cms-interoperability-and-prior-authorization-final-rule-cms-0057-f
3. CMS, FAQ: Improving prior authorization processes. https://www.cms.gov/initiatives/burden-reduction/overview/interoperability/frequently-asked-questions/improving-prior-authorization-processes
4. CMS, briefing slides: 2026 Interoperability Standards and Prior Authorization for Drugs Proposed Rule (CMS-0062-P). https://www.cms.gov/files/document/cms-0062-p-briefing-slides.pdf
5. CMS, Prior Authorization and Pre-Claim Review Initiatives. https://www.cms.gov/data-research/monitoring-programs/medicare-fee-service-compliance-programs/prior-authorization-and-pre-claim-review-initiatives
6. CMS, Prior Authorization for Certain Hospital Outpatient Department Services. https://www.cms.gov/data-research/monitoring-programs/medicare-fee-service-compliance-programs/prior-authorization-and-pre-claim-review-initiatives/prior-authorization-certain-hospital-outpatient-department-opd-services
7. CMS, Prior Authorization Process for Certain DMEPOS Items. https://cms.gov/data-research/monitoring-programs/medicare-fee-service-compliance-programs/prior-authorization-and-pre-claim-review-initiatives/prior-authorization-process-certain-durable-medical-equipment-prosthetics-orthotics-and-supplies
8. CMS, Prior Authorization of Repetitive, Scheduled Non-Emergent Ambulance Transport. https://cms.gov/data-research/monitoring-programs/medicare-fee-service-compliance-programs/prior-authorization-and-pre-claim-review-initiatives/prior-authorization-repetitive-scheduled-non-emergent-ambulance-transport-rsnat
9. CMS, Prior Authorization Demonstration for Certain Ambulatory Surgical Center Services. https://www.cms.gov/data-research/monitoring-programs/medicare-fee-service-compliance-programs/prior-authorization-and-pre-claim-review-initiatives/prior-authorization-demonstration-certain-ambulatory-surgical-center-services
10. CMS, WISeR Model provider fact sheet. https://www.cms.gov/priorities/innovation/files/wiser-provider-fact-sheet.pdf
11. CMS Innovation Center, WISeR Model. https://www.cms.gov/priorities/innovation/innovation-models/wiser
12. CMS, Review Choice Demonstration for Inpatient Rehabilitation Facility Services. https://www.cms.gov/data-research/monitoring-programs/medicare-fee-service-compliance-programs/prior-authorization-and-pre-claim-review-initiatives/review-choice-demonstration-inpatient-rehabilitation-facility-services
13. CMS, Review Choice Demonstration for Home Health Services. https://www.cms.gov/data-research/monitoring-programs/medicare-fee-service-compliance-programs/prior-authorization-and-pre-claim-review-initiatives/review-choice-demonstration-home-health-services
14. CMS, Appropriate Use Criteria Program (read in summary only). https://www.cms.gov/medicare/quality/appropriate-use-criteria-program
15. American Medical Association, prior authorization physician survey (fielded December 2025). https://www.ama-assn.org/system/files/prior-authorization-survey.pdf
16. CAQH, 2025 CAQH Index Executive Report. https://index.caqh.org/hubfs/Index/CAQH_IndexReport_2025_Executive%20Report_v6.pdf
17. Aetna, Understanding prior authorization (Medicare, 2026). https://www.aetna.com/content/dam/aetna/pdfs/wwwaetnamedicarecomSSL/individual/2026/member/2026_Precertification_Authorization.pdf
18. UnitedHealthcare, Genetic and Molecular Lab Testing prior authorization and notification. https://www.uhcprovider.com/en/prior-auth-advance-notification/genetic-molecular-lab.html
19. Highmark, Laboratory Management Program (read in summary only). https://providers.highmark.com/policies-and-programs/care-management/laboratory-management-program
20. Blue Cross and Blue Shield of Illinois, utilization management review expanding for advanced imaging, 26 September 2024. https://www.bcbsil.com/provider/education/education-reference/news/2024/09-26-2024-utilization-management-review-expanding-for-advanced-imaging
21. CMS, fact sheet: 2024 Medicare Advantage and Part D Final Rule (CMS-4201-F). https://www.cms.gov/newsroom/fact-sheets/2024-medicare-advantage-and-part-d-final-rule-cms-4201-f
22. CMS, FAQs related to coverage criteria and utilization management requirements in CMS-4201-F, 6 February 2024 (CMS memo, hosted by the AHA). https://www.aha.org/system/files/media/file/2024/02/faqs-related-to-coverage-criteria-and-utilization-management-requirements-in-cms-final-rule-cms-4201-f.pdf
23. CMS, fact sheet: Contract Year 2026 Policy and Technical Changes to the Medicare Advantage Program (CMS-4208-F), 4 April 2025. https://www.cms.gov/newsroom/fact-sheets/contract-year-2026-policy-and-technical-changes-medicare-advantage-program-medicare-prescription-final
24. UnitedHealthcare, Admission notification required to avoid reduced reimbursement, 17 July 2025. https://www.uhcprovider.com/en/resource-library/news/2025/admission-notification-avoids-reduced-reimbursement.html
25. UnitedHealthcare, 2026 Care Provider Administrative Guide, Chapter 7. https://www.uhcprovider.com/content/dam/provider/docs/public/admin-guides/2026-UHC-Administrative-Guide.pdf
26. UnitedHealthcare, prior authorization for outpatient therapy in Arizona and California, 1 November 2025. https://www.uhcprovider.com/en/resource-library/news/2025/az-ca-prior-auth-outpatient.html
27. UnitedHealthcare, Medicare post-acute care management change, 1 December 2025. https://www.uhcprovider.com/en/resource-library/news/2025/medicare-post-acute-care-management-change.html
28. CMS, fact sheet: Medicare Advantage Prior Authorization and Step Therapy for Part B Drugs, 7 August 2018. https://www.cms.gov/newsroom/fact-sheets/medicare-advantage-prior-authorization-and-step-therapy-part-b-drugs
29. CMS, E-Prescribing adopted standards and transactions (read in summary only). https://www.cms.gov/Medicare/E-Health/Eprescribing/Adopted-Standard-and-Transactions
30. 42 USC 1395dd (EMTALA). https://www.law.cornell.edu/uscode/text/42/1395dd
31. 42 CFR 489.24. https://www.ecfr.gov/current/title-42/section-489.24
32. CMS, State Operations Manual, Appendix V, Rev. 191, 19 July 2019. https://www.cms.gov/Regulations-and-Guidance/Guidance/Manuals/downloads/som107ap_v_emerg.pdf
33. 42 USC 1395w-22. https://www.law.cornell.edu/uscode/text/42/1395w-22
34. 42 CFR 422.113. https://www.ecfr.gov/current/title-42/section-422.113
35. CMS, Medicare Managed Care Manual, Chapter 4, sections 20.2 to 20.5. https://www.cms.gov/regulations-and-guidance/guidance/manuals/downloads/mc86c04.pdf
36. 42 USC 1396u-2. https://www.law.cornell.edu/uscode/text/42/1396u-2
37. 42 CFR 438.114. https://www.ecfr.gov/current/title-42/section-438.114
38. 45 CFR 147.138. https://www.ecfr.gov/current/title-45/section-147.138
39. 42 USC 300gg-19a. https://www.law.cornell.edu/uscode/text/42/300gg-19a
40. 42 USC 300gg-111. https://www.law.cornell.edu/uscode/text/42/300gg-111
41. 45 CFR 149.110. https://www.ecfr.gov/current/title-45/section-149.110
42. 45 CFR 149.20. https://www.ecfr.gov/current/title-45/section-149.20
43. 45 CFR 149.410. https://www.ecfr.gov/current/title-45/section-149.410
44. 42 CFR 422.568. https://www.ecfr.gov/current/title-42/section-422.568
45. 42 CFR 422.572. https://www.ecfr.gov/current/title-42/section-422.572
46. 42 CFR 438.210. https://www.ecfr.gov/current/title-42/section-438.210
47. 29 CFR 2560.503-1. https://www.ecfr.gov/current/title-29/section-2560.503-1
48. Aetna, Provider manual (form 8102800-01-01, June 2026), page 34. https://www.aetna.com/content/dam/aetna/pdfs/aetnacom/health-care-professionals/office_manual_hcp.pdf
49. Aetna, Participating provider precertification list, updated 1 December 2026. https://www.aetna.com/content/dam/aetna/pdfs/aetnacom/healthcare-professionals/2026_Precert_List.pdf
50. Federal Register via GovInfo, Requirements Related to Surprise Billing; Part I, interim final rules, 86 FR 36872 (13 July 2021). https://www.govinfo.gov/content/pkg/FR-2021-07-13/html/2021-14379.htm
51. Federal Register via GovInfo, CY 2027 OPPS and ASC payment system final rule, FR Doc 2026-22739 (6 November 2026), amending 42 CFR 419.83. https://www.govinfo.gov/content/pkg/FR-2026-11-06/html/2026-22739.htm
52. 42 CFR 440.230. https://www.ecfr.gov/current/title-42/section-440.230
53. 42 CFR 457.495. https://www.ecfr.gov/current/title-42/section-457.495
54. Federal Register via GovInfo, FY 2027 IPPS and LTCH final rule (CMS-1849-F and CMS-0062-F), 91 FR 49570 (4 August 2026). https://www.govinfo.gov/content/pkg/FR-2026-08-04/html/2026-15833.htm
55. HHS OIG, Medicare Advantage Organizations Overturned Nearly All Appealed Prior Authorization Denials for Skilled Nursing Facility Admission, Raising Concerns About Initial Denials, OEI-09-24-00331, June 2026, highlights. https://oig.hhs.gov/documents/evaluation/11696/OEI-09-24-00331-highlights.pdf
56. UnitedHealthcare, Outpatient radiology prior authorization program: frequently asked questions (commercial and Individual Exchange), February 2026. https://www.uhcprovider.com/content/dam/provider/docs/public/prior-auth/radiology/COMM-Exchange-Radiology-Prior-Auth-FAQ.pdf
57. CMS, Prior Authorization Process for Certain DMEPOS Items: Frequently Asked Questions, updated 24 August 2026. https://www.cms.gov/Research-Statistics-Data-and-Systems/Monitoring-Programs/Medicare-FFS-Compliance-Programs/DMEPOS/Downloads/DMEPOS-PA-Frequently-Asked-Questions-06-01-2018.pdf

Prepared by NANDHU S K
