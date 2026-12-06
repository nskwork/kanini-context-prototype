# How prior authorization works today: decision map

Research only. No application code was written or changed. Status as of 4 December 2026, updated 6 December 2026. This document describes how prior authorization (PA) is done today: by care setting, service and payer, who does each step, through which channel, and where it hurts. Every regulatory, date, payer and program claim carries a source number from the list at the end. Anything that could not be read in a public source is marked "not verified". Where no source describes how work is done, the item is listed as a question for the subject-matter expert (SME) instead of a guess. Points marked "KANINI analysis" are reasoning, not sourced fact.

This document extends phase 1 (`PA_END_TO_END.md`). Phase 1 split PA by payer: Route A (ePA payers), private payers, and Medicare and Medicaid. After this first use, the plain names are used. This document puts the care setting and the service first, and groups them into six paths. Proposals for what could be built are kept apart, in `PA_PROPOSAL_NOTES.md`, and are not part of this review.

> **Today in numbers**
>
> - **Volume and time:** physicians complete an average of 40 PAs per week. PA takes an average of 13 hours of physician and staff time each week, and 40% of physicians employ staff who work only on PA [58].
> - **Channel:** electronic adoption for medical PA rose from 31% (2023 CAQH Index) to 40% (2025 CAQH Index) [62]. So about 60% of medical PA is still not fully electronic (KANINI analysis).
> - **Decisions, Medicare Advantage, 2024:** nearly 53 million PA requests; 4.1 million (7.7%) denied in full or in part; 11.5% of denials appealed; 80.7% of appeals partly or fully overturned [67].

## Contents

- [1. Find your path](#1-find-your-path)
- [2. Path cards](#2-path-cards)
- [3. Who does the work today](#3-who-does-the-work-today)
- [4. Lookup: setting and service to path](#4-lookup-setting-and-service-to-path)
- [5. Payer route and channel today](#5-payer-route-and-channel-today)
- [6. Service types](#6-service-types)
- [7. Emergency and urgent care in detail](#7-emergency-and-urgent-care-in-detail)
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
- **What changes only a detail, and so is a table:**
  - the payer route and the channel (section 5);
  - a specialty hospital, which follows the path for its service;
  - the specific service, which changes the documents the payer wants in the Gather step, not the steps themselves (PAYER_DOCUMENTATION.md, section 4).

Every path runs the same five steps today: **Check** (is PA needed), **Gather** (collect the payer's documents), **Submit**, **Response** and **Follow-up**.

### 1.2 The decision flow: which path

```mermaid
flowchart TD
    S([Order, booking or arrival]) --> E{Emergency screening<br/>or stabilizing?}
    E -- Yes --> N0[No PA for screening<br/>and stabilizing]
    N0 --> AD{Admitted?}
    AD -- Yes --> NT[Notify the plan]
    NT --> PS{Medicare Advantage or<br/>Medicaid managed care?}
    PS -- Yes --> PSA[Ask for post-stabilization<br/>approval: 1-hour answer]
    PS -- No --> CR[Continued-stay review]
    PSA --> CR
    AD -- No --> LT[Later care: normal<br/>PA rules apply]
    E -- No --> W{Where is the care<br/>and what is it?}
    W --> P2[Clinic, hospital outpatient<br/>or surgery center: path 2]
    W --> D{A drug: medical or<br/>pharmacy benefit?}
    D -- Medical --> P2
    D -- Pharmacy --> P4[Pharmacy claim rejects<br/>with code 75: path 4]
    W --> P3[Ordered by one organization,<br/>done by another: who must<br/>request? path 3]
    W --> P5[Planned hospital stay: path 5]
    W --> P6[Discharge to post-acute care:<br/>case manager plans it: path 6]
    P2 & P3 & P4 & P5 & P6 --> C[The common steps: 1.3]
```

Sources: emergency rules [31][34][37][41] (section 7); notice [24][48]; post-stabilization 1-hour rule [34][37]; code 75 [65]; discharge planning [64]; who must request in path 3 [8][56][57].

### 1.3 The decision flow: the common steps

```mermaid
flowchart TD
    WP[Who pays?] --> LK[Staff look up whether<br/>PA is needed]
    LK --> RQ{Required?}
    RQ -- No --> GO[Go ahead]
    RQ -- Yes --> COL[Staff collect this<br/>payer's documents]
    COL --> SG[Clinician completes and<br/>signs the clinical answers]
    SG --> SUB[Staff submit by the<br/>payer's channel]
    SUB --> RV[The plan's reviewer reviews]
    RV --> DC{Decision}
    DC -- Approved --> AP[Hospital, center or lab staff<br/>confirm the PA before the service]
    AP --> ST[For a stay: notify at admission,<br/>then continued-stay review]
    DC -- More information --> COL
    DC -- Denied --> P2P[Peer-to-peer talk] --> APL[Appeal]
    classDef decide fill:#C5DD6F,color:#231F20,stroke:#C5DD6F
    classDef payer fill:#0072B4,color:#fff,stroke:#0072B4
    class SG decide
    class RV,DC payer
```

**Gather is where most of the pain sits.** The same case needs different documents for different payers. For example, IV iron needs trials of two preferred irons for one plan, post-infusion lab results for another, and a prescriber statement for a third (PAYER_DOCUMENTATION.md, sections 1 and 4.3).

| Step in the flow | What applies today | Source |
| :-- | :-- | :-- |
| Staff submit by the payer's channel | Portal, fax, X12 278 or phone | [1] |
| | Plans under the federal rule (Medicare Advantage; Medicaid and CHIP; exchange plan issuers) must offer a FHIR PA API from 1 January 2027 | [2] |
| | Original Medicare listed services: esMD to the MAC; for the hospital outpatient program, also fax, mail or the MAC's portal | [6][7][89] |
| | Pharmacy-benefit drugs: NCPDP SCRIPT ePA in the EHR or a web ePA portal, phone or fax | [65][66][86][87] |
| The plan's reviewer reviews | In Medicare Advantage, a partly or fully adverse medical-necessity decision "must be reviewed by a physician or other appropriate health care professional" before it is issued | 42 CFR 422.566(d) [69] |
| Decision | Approve, deny or ask for more information. For pharmacy drugs this is the SCRIPT workflow's wording | [66] |
| Confirm before the service | At UnitedHealthcare, a freestanding imaging center must confirm PA is complete before the scan | [56] |
| Notify at admission | 24 hours at UnitedHealthcare, two business days at Aetna | [24][48] |

Pharmacy PA can also be sent through web ePA portals run by ePA vendors, or a plan's own portal [86][87].

### 1.4 The six paths in plain words

| Path | Example settings and services | When PA happens | Main pain points | Who does it today | Channel today |
| :-- | :-- | :-- | :-- | :-- | :-- |
| [1. Emergency and post-stabilization](#21-path-1-emergency-and-post-stabilization) | Emergency department visit; admission from the emergency department | Never for screening and stabilization. After stabilizing treatment starts: notice of admission, and pre-approval of post-stabilization care for some payers | Notice deadlines differ by payer. Post-stabilization rules differ by payer type | The treating physician stabilizes and decides when the patient is stable [34]. Hospital staff notify the plan; which team does it is a question for the expert | Notice by portal or electronic transaction [24] |
| [2. Scheduled outpatient, clinic and infusion](#22-path-2-scheduled-outpatient-clinic-and-infusion) | A procedure in the office, a hospital outpatient department or a surgery center; an infused drug; therapy | At order entry or at scheduling, before the service | Hard to know whether PA is needed. The same procedure can need PA in one setting and not another. Each payer wants different evidence for the same drug | The clinician signs. Physician office staff start the request, including for hospital-scheduled services at one health system [59]. Hospital pre-registration or financial clearance staff confirm it with the payer [60][80] | Portal, fax, X12 278 or phone [1]; esMD for Original Medicare listed services [6] |
| [3. Split ownership](#23-path-3-split-ownership) | An outside lab or genetic test; a freestanding imaging center; equipment from a DME supplier; scheduled non-emergency ambulance | At order entry by the ordering clinician, or by the supplier before it delivers. The performing organization must know the PA is in place before the service | It is unclear who submits. Key evidence, such as family history, sits in notes | The ordering office for UnitedHealthcare imaging [56]; the supplier for Medicare DME [57] and ambulance [8]. The performing organization confirms before the service [56] | As path 2. Some plans hand review to a lab or imaging benefit manager [19][20] |
| [4. Pharmacy-benefit drugs](#24-path-4-pharmacy-benefit-drugs) | A drug the patient fills at a retail or mail pharmacy | At prescribing, or when the pharmacy claim rejects | Few EHRs offer ePA for drugs. The PA information in the EHR is often wrong | The pharmacist sees the claim reject (code 75). The prescriber starts the PA [65][66] | NCPDP SCRIPT ePA in the EHR or a web ePA portal, phone or fax [65][66][86][87] |
| [5. Elective inpatient admission](#25-path-5-elective-inpatient-admission-with-concurrent-review) | A planned surgery with a hospital stay | Before admission, at admission (notice), and during the stay (concurrent review) | PA and notice run on different clocks. Late notice costs payment. Repeated clinical updates during the stay | The physician office requests PA (question for the expert). Hospital staff send the notice. At one Medicaid plan, the plan asks the hospital's utilization or case management department for clinical updates on review dates it sets [81]; which team does this at the client's hospitals is a question for the expert. Hospitals must also run their own utilization review [63] | As path 2; notice by portal or electronic transaction [24] |
| [6. Post-acute transition](#26-path-6-post-acute-transition) | A move from the hospital to a skilled nursing facility, inpatient rehab, long-term care hospital or home health | At discharge planning, during the inpatient stay | The patient waits in the hospital for the decision. Medicare Advantage plans overturn almost all appealed nursing facility denials | The physician chooses the setting. The case manager plans the discharge [64]. The discharging hospital or the receiving facility submits the PA, depending on the payer [83][84][85] | The payer's channel, as path 2 |

### 1.5 Testing the proposed six paths

The six proposed paths were tested against the research. Two changes and one clarification follow:

- **Non-emergency ambulance moves from path 2 to path 3.** Medicare's ambulance PA program applies to the ambulance supplier, not the ordering clinician (phase 1, Route C table) [8].
- **DME stays in path 3.** In Medicare's DME program, CMS answers "the requester of the PAR (i.e., the entity who will submit the claim for payment)", which is the supplier, not the ordering clinician [57].
- **Hospital outpatient and surgery center procedures stay in path 2,** with one hand-off. Under Original Medicare, a physician may submit for the hospital, and the tracking number must reach the hospital's claim (partly verified). At one health system, physician offices start the requests for hospital-scheduled services [59]. The steps are the same, so this is a note on the card, not a separate path. Who submits for surgery center cases is SME question 5.
- **Imaging at a freestanding center** sits in path 3 when the center is a separate organization from the ordering clinician. At UnitedHealthcare, "The ordering health care professional's office is responsible" for the PA, and the center must confirm it before the scan [56]. Other payers were not checked (SME question 12).
- **Specialty hospitals** are not a path. No public source sets PA rules specific to them, so they follow path 2 or path 5 by service (SME question 9).
- **An outpatient case that becomes a hospital stay** is not a new path. Payers treat it as an admission that needs notice, so the case moves from path 2 to path 5 for the rest of the stay (section 2.5) [76][78].
- **Observation** is a hospital outpatient status, not an admission. It is described with path 5 because a change to inpatient status triggers admission notice (section 2.5) [73][75].
- **Long-term nursing home care** is not path 6. Path 6 covers skilled post-acute care after a hospital stay. Long-term custodial care paid by Medicaid needs a state-defined level of care, decided outside the hospital's PA work (section 2.6) [82][83].
- **Later care after an emergency** leaves path 1. Follow-up after discharge falls under normal PA rules (section 7.2), so it joins path 2, 3 or 5.

## 2. Path cards

Every card has the same layout:
- when PA happens;
- a swimlane flowchart with one lane for each role that does the work today, and the payer reviewer;
- the five steps, with what happens and who does it today;
- two or three numbered pain points.

In the flowcharts, green boxes are decisions or signatures made by a person, and blue boxes are the payer's review.

### 2.1 Path 1: Emergency and post-stabilization

**When PA happens.** Never for emergency screening and stabilization [30][31][33][36][40]. The hospital may contact the plan once screening is done and stabilizing treatment has started [31][32]. After admission, payer contracts require notice [24][48]. For Medicare Advantage and Medicaid managed care, care after stabilization needs pre-approval, under a 1-hour rule [34][37]. Later care follows normal PA rules [35].

```mermaid
flowchart LR
    subgraph CL[Treating clinician]
        T[Screening and<br/>stabilizing treatment]
        D[Decides patient<br/>is stable]
    end
    subgraph HS[Hospital staff]
        N[Notify the plan<br/>of the admission]
        Q[Ask for post-stabilization<br/>approval]
        U[Continued-stay review]
    end
    subgraph PY[Payer reviewer]
        P[Answer within 1 hour,<br/>or the plan pays]
    end
    T --> D
    D --> N --> U
    D --> Q --> P --> U
    classDef decide fill:#C5DD6F,color:#231F20,stroke:#C5DD6F
    classDef payer fill:#0072B4,color:#fff,stroke:#0072B4
    class D decide
    class P payer
```

| Step | What happens today | Who does it today |
| :-- | :-- | :-- |
| Check | Is this emergency screening or stabilization? Then no PA. Which notice and post-stabilization rule applies to this payer type [34][37][41] | Hospital staff. Which team is a question for the expert (SME question 1) |
| Gather | Only for a post-stabilization request or later care: a clinical summary | The treating clinician confirms it |
| Submit | Admission notice by the payer's channel, for example portal or electronic transaction [24]. Post-stabilization request to Medicare Advantage or Medicaid managed care | Hospital staff. Which team is a question for the expert (SME question 2) |
| Response | The plan must answer a post-stabilization request within 1 hour, or it pays for care given to keep the patient stable [34] | Payer reviewer |
| Follow-up | Notice deadlines: 24 hours at UnitedHealthcare, two business days at Aetna [24][48]. The plan's duty ends at takeover, transfer, agreement or discharge [34] | Hospital staff; a person handles any disagreement with the plan |

The treating physician decides when the patient is stable, and that decision binds the plan [34][37].

**Pain points.**
1. Notice deadlines differ by payer: 24 hours at one, two business days at another [24][48].
2. Post-stabilization rules differ by payer type. Medicare Advantage and Medicaid managed care use pre-approval with a 1-hour rule [34][37]. For private plans, out-of-network care stays emergency care until notice and consent conditions are met [41][43].
3. Staff must judge when PA rules start again (KANINI analysis).

Original Medicare has no PA program that covers emergency services [5][11].

### 2.2 Path 2: Scheduled outpatient, clinic and infusion

Examples: a procedure in the office, a hospital outpatient department or a surgery center; an infused or injected drug on the medical benefit; therapy.

**When PA happens.** At order entry or at scheduling, before the service [15].

```mermaid
flowchart LR
    subgraph CL[Ordering clinician]
        O[Orders or books]
        S[Signs the<br/>clinical answers]
        PP[Peer-to-peer,<br/>then appeal]
    end
    subgraph OS[Physician office staff]
        L[Look up whether<br/>PA is needed]
        C[Collect this<br/>payer's documents]
        SB[Submit: portal, fax,<br/>X12 278 or phone]
    end
    subgraph HA[Hospital or center access staff]
        CF[Confirm PA<br/>before the service]
    end
    subgraph PY[Payer reviewer]
        R[Review and decide]
    end
    O --> L --> C --> S --> SB --> R
    R -- approved --> CF
    R -- denied --> PP
    classDef decide fill:#C5DD6F,color:#231F20,stroke:#C5DD6F
    classDef payer fill:#0072B4,color:#fff,stroke:#0072B4
    class S,PP decide
    class R payer
```

| Step | What happens today | Who does it today |
| :-- | :-- | :-- |
| Check | Is the service on the payer's PA list, and is the site of care reviewed? Aetna reviews some procedures in "an outpatient hospital setting (NOT in an ambulatory surgical facility or office setting)" [17] | Physician office staff [59]. 40% of physicians employ staff who work only on PA [58] |
| Gather | The payer's evidence list for this service. For drugs, step therapy records [28] | Office staff collect; the clinician signs the clinical answers |
| Submit | By the payer's channel: portal, fax, X12 278 or phone [1]. Original Medicare listed procedures go through esMD [6] | Physician office staff. At one health system, "health plans require that physicians initiate authorization requests" for hospital-scheduled services [59] |
| Response | Decision within 7 calendar days, or 72 hours if expedited, for the payers under CMS-0057-F from 2026 [2][3]. Original Medicare outpatient list: 7 calendar days, or 2 business days if expedited [6] | Payer reviewer |
| Follow-up | Hospital or center pre-registration staff call the payer to confirm the PA, including the dates of service and the codes [60][80]. Under Original Medicare, the tracking number must reach the hospital's claim (partly verified). Peer-to-peer talks and appeals after a denial | Hospital or center access staff; the clinician for peer-to-peer talks |

**What sits in this path.**
- **Original Medicare, hospital outpatient list:**
  - Blepharoplasty, botulinum toxin injections, panniculectomy, rhinoplasty and vein ablation since July 2020.
  - Cervical fusion with disc removal and implanted spinal neurostimulators since July 2021.
  - Facet joint interventions since July 2023 [6].
  - The CY 2027 outpatient payment rule keeps these eight categories and adds eight botulinum toxin codes from 1 July 2027 [51].
- **The ASC demonstration** covers the same five services in ten states from 2026. It is voluntary; without PA the claim gets prepayment review [9].
- **The WISeR model** covers selected services in outpatient hospitals, surgery centers, offices and homes, in six states, for Original Medicare only. Technology companies review the requests, and their clinicians review any non-affirmation [10].
- **Medical-benefit drugs** are outside CMS-0057-F [1]. CMS-0062-P would bring them onto the FHIR PA API from 1 October 2027, but its payer provisions are still proposed [4][54].
- **Therapy** example: UnitedHealthcare Medicare Advantage requires PA for physical, speech and occupational therapy in some Arizona and California plans from 1 February 2026 [26].
- **Delay:** at one orthopedic specialty hospital, it took 11 days on average from order to scheduling "because of inefficiencies related to prior authorization" [61] (sponsored content).

**Pain points.**
1. It is hard to know whether PA is needed: 63% of physicians say so for drugs and 62% for medical services. Phone is still the most common channel for medical services [15].
2. The same procedure can need PA in one setting and not another [17].
3. Each payer asks for different evidence for the same drug (PAYER_DOCUMENTATION.md, section 4.3).
4. If the surgeon finds and treats more than was approved, the new procedure codes are not on the approval, and the claim is at risk of denial [79].

### 2.3 Path 3: Split ownership

The ordering clinician is not the organization that performs and bills. Examples: an outside lab or genetic test, a freestanding imaging center, equipment from a DME supplier, and scheduled non-emergency ambulance.

**When PA happens.** At order entry, by the ordering clinician, or by the supplier before it delivers. Either way, the performing organization must know the PA is in place before the service.

```mermaid
flowchart LR
    subgraph CL[Ordering clinician]
        O[Orders]
        S[Signs the<br/>clinical answers]
    end
    subgraph OS[Physician office staff]
        L[Who must request?<br/>Look it up]
        SO[Submit: imaging<br/>at UnitedHealthcare]
    end
    subgraph SL[Supplier or lab staff]
        SS[Submit: Medicare DME,<br/>ambulance]
        CF[Confirm PA, then<br/>go ahead]
    end
    subgraph PY[Payer reviewer]
        R[Review and decide]
    end
    O --> L --> S
    S --> SO --> R
    S --> SS --> R
    R --> CF
    classDef decide fill:#C5DD6F,color:#231F20,stroke:#C5DD6F
    classDef payer fill:#0072B4,color:#fff,stroke:#0072B4
    class S,CF decide
    class R payer
```

| Step | What happens today | Who does it today |
| :-- | :-- | :-- |
| Check | Who holds the PA for this payer and service? UnitedHealthcare requires labs to register their tests in its Genetic Test Registry [18]. Some plans hand lab and imaging review to benefit managers [19][20] | Office staff or supplier staff |
| Gather | The evidence list. For genetic tests, family history usually sits in notes (PAYER_DOCUMENTATION.md, section 4.4) | Office staff collect; the ordering clinician signs |
| Submit | By whoever holds the PA. Under Medicare, the DME supplier requests [57], and ambulance suppliers request under the ambulance program [8]. At UnitedHealthcare, the ordering office requests imaging [56] | The ordering office or the supplier, by payer and service |
| Response | The decision goes to the requester | Payer reviewer |
| Follow-up | At UnitedHealthcare, "Before performing the advanced outpatient imaging procedure", the center must confirm PA is complete [56] | Supplier, lab or center staff |

**What sits in this path.**
- **Outside labs and genetic tests.** One plan's lab program puts a duty on the performing lab to confirm the ordering physician got PA (partly verified). Lab benefit managers run these reviews for some plans [19].
- **Freestanding imaging centers.** At UnitedHealthcare, the ordering office gets the PA, and the center confirms it before the scan [56]. Some payers delegate imaging review to a radiology benefit manager, and site-of-care review can steer a case from the hospital to a freestanding center [20].
- **DME.** Original Medicare keeps a required PA list for DME [7]. The supplier, as the party that bills, submits the request [57].
- **Scheduled non-emergency ambulance.** Medicare's program applies to ambulance suppliers [8].
- **Home health started from the community, without a hospital stay.** In the Review Choice Demonstration, the home health agency chooses pre-claim review or postpayment review [13].

**Pain points.**
1. Who submits differs by service and payer: the supplier for Medicare DME [57], the ordering office for UnitedHealthcare imaging [56], and no clear public rule for many genetic tests (SME questions 6 and 12).
2. Key evidence for genetic tests, such as a three-generation pedigree, usually sits in notes (PAYER_DOCUMENTATION.md, section 4.4).
3. The performing organization needs the approval but did not make the request (KANINI analysis).

### 2.4 Path 4: Pharmacy-benefit drugs

A drug the patient fills at a retail or mail pharmacy. The plan or its pharmacy benefit manager reviews it.

**When PA happens.** At prescribing, or when the pharmacy claim rejects. If PA is required, the prescriber "prepares and submits" the request to the payer in NCPDP SCRIPT, and the payer "reviews and makes determination" [66]. In one CMS pharmacy program, a claim that needs PA rejects with NCPDP code 75, "Prior Authorization Required", and the pharmacy is told to "Initiate prior authorization with prescriber via ePA or fax" [65].

```mermaid
flowchart LR
    subgraph PR[Prescriber and office staff]
        RX[Prescribes]
        PA[Start PA: SCRIPT ePA,<br/>portal, phone or fax]
        S[Signs]
        AP[Appeal]
    end
    subgraph PH[Pharmacist]
        RJ[Claim rejects:<br/>code 75]
        FL[Fills]
    end
    subgraph PY[Payer or PBM reviewer]
        R[Review: approve, deny<br/>or more information]
    end
    RX --> RJ --> PA
    RX -- ePA at prescribing --> PA
    PA --> S --> R
    R -- approved --> FL
    R -- denied --> AP
    classDef decide fill:#C5DD6F,color:#231F20,stroke:#C5DD6F
    classDef payer fill:#0072B4,color:#fff,stroke:#0072B4
    class S,AP decide
    class R payer
```

| Step | What happens today | Who does it today |
| :-- | :-- | :-- |
| Check | The prescriber checks the plan's formulary and benefit rules [66]; or the pharmacy claim rejects with code 75 [65]. Medical or pharmacy benefit? | Prescriber and office staff; the pharmacist sees the reject |
| Gather | Prior drugs tried, labs, diagnosis | Office staff; the prescriber signs |
| Submit | NCPDP SCRIPT ePA through e-prescribing [66]; a web ePA portal run by an ePA vendor, or the PBM's own portal [86][87]; phone [86]; or fax [65][87]. Part D has required support since 2022 [29] (partly verified) | Prescriber and office staff [66] |
| Response | Approve, deny or ask for more information, in SCRIPT [66] | Payer or PBM reviewer |
| Follow-up | Appeal if denied, also in SCRIPT [66] | Prescriber |

**What sits in this path.** CMS-0057-F excludes all drugs [1]. CMS-0062-P proposes NCPDP SCRIPT for pharmacy-benefit drugs from 1 October 2027; it is still proposed [4][54].

**Pain points.**
1. Only 24% of physicians say their EHR offers ePA for prescription drugs [15].
2. 27% say the drug PA information in their EHR is "rarely or never accurate" [15].
3. Drugs are outside the federal ePA rule today; the rule that would add them is only proposed [1][4].

### 2.5 Path 5: Elective inpatient admission with concurrent review

**When PA happens.** Before admission (PA), at admission (notice), and during the stay (concurrent review).

```mermaid
flowchart LR
    subgraph PH[Admitting physician]
        PL[Plans the admission]
        PP[Peer-to-peer,<br/>then appeal]
    end
    subgraph OS[Physician office staff]
        RQ[Request PA<br/>before admission]
    end
    subgraph HS[Hospital staff]
        NT[Confirm PA; notify<br/>at admission]
        CU[Clinical updates<br/>during the stay]
    end
    subgraph PY[Payer reviewer]
        R1[Decide on admission]
        R2[Continued-stay<br/>decision]
    end
    PL --> RQ --> R1 --> NT --> CU --> R2
    R2 -- denied --> PP
    classDef decide fill:#C5DD6F,color:#231F20,stroke:#C5DD6F
    classDef payer fill:#0072B4,color:#fff,stroke:#0072B4
    class PL,PP decide
    class R1,R2 payer
```

| Step | What happens today | Who does it today |
| :-- | :-- | :-- |
| Check | Does the stay need PA? Aetna lists "Inpatient stays (except hospice)" [17]. Original Medicare has no PA for admission (inferred from the CMS program list) [5] | Physician office staff or hospital access staff (SME question 1) |
| Gather | Evidence for admission. Medicare Advantage plans must follow the inpatient admission criteria in 42 CFR 412.3, including the "two-midnight benchmark" [22] | Staff collect; the admitting physician decides on admission, and plans should defer to that judgment [22] |
| Submit | The PA request, then notice at admission: 24 hours at UnitedHealthcare, two business days at Aetna [24][48][49] | Request: question for the expert. Notice: hospital staff; which team is a question for the expert (SME question 2) |
| Response | After notice, UnitedHealthcare decides "within 1 business day of receiving complete clinical information" [25]. From 2026, a Medicare Advantage plan may reopen an approved admission only "for obvious error or fraud" [23]. An approval made before or during the stay cannot later be denied for lack of medical necessity [71] | Payer reviewer |
| Follow-up | Concurrent review during the stay. At one Medicaid managed care plan, the plan reviews the continued stay against national criteria, sets the next review date, and on that date asks the hospital's utilization or case management department for clinical information by phone, fax, e-mail or on site [68][81]. Decisions during a stay can be appealed [23]. Separately, a hospital must run its own utilization review plan for Medicare and Medicaid patients, through a committee of two or more practitioners [63]. Original Medicare: no payer concurrent review found in the sources; the hospital runs its own utilization review [63]. | Hospital utilization or case management staff at one plan [81]; which team at the client's hospitals is SME question 2 |

**Pain points.**
1. PA and notice run on different clocks, and the notice deadline differs by payer [24][25][48].
2. Late notice reduces payment under some contracts [24].
3. The plan asks for clinical updates during the stay, on dates the plan sets. At one plan the next review date never passes the expected discharge date [81]. How often other payers ask is SME question 2.

**Observation is not admission.** Observation is a hospital outpatient status. Hospitals must give Medicare patients, including Medicare Advantage enrollees, the Medicare Outpatient Observation Notice (MOON) [73] when observation runs more than 24 hours, "no later than 36 hours after observation services are initiated or, if sooner, upon release" [74]. Medicare Advantage plans must follow the inpatient admission criteria in 42 CFR 412.3 and the inpatient-only list [70][72]. At one group of Louisiana Medicaid plans, observation up to 48 hours needs no notice or authorization, observation past 48 hours needs authorization, and a change to inpatient needs notice "within one (1) business day of the order to admit" [75]. Which criteria hospital teams and payers use for status, and how disputes are handled, is SME question 3.

**When an outpatient case becomes a hospital stay.** A surgery booked as outpatient can end in an admission. Payers treat this as an admission that needs notice:
- UnitedHealthcare Community Plan of Indiana listed "Admissions following outpatient surgery" and "Admissions following Observations" among the admissions that need notice within 24 hours (2021) [76]. In 2025 the same plan asked general acute care facilities to notify it within 48 hours of an admission, by X12 278N, its online tool, phone or fax [77].
- Peoples Health asks hospitals to notify it by 6 p.m. on the next business day of a level of care change, including "transitioning from an outpatient procedure to an inpatient or observation stay", with clinical information at the call or within 24 hours [78].
- So the case follows path 2 up to the procedure and path 5 for the rest of the stay (KANINI analysis). If the surgeon does more than was approved, the new codes are not on the approval [79].

### 2.6 Path 6: Post-acute transition

A move from the hospital to a skilled nursing facility (SNF), inpatient rehab facility (IRF), long-term care hospital (LTCH) or home health.

**When PA happens.** At discharge planning, while the patient is still in the hospital. Medicare's hospital rules require the discharge planning evaluation to be timely, so that "appropriate arrangements for post-hospital care will be made before discharge and to avoid unnecessary delays in discharge" [64].

```mermaid
flowchart LR
    subgraph PH[Physician]
        CH[Chooses the<br/>post-acute setting]
    end
    subgraph CM[Case manager]
        DP[Plans the discharge]
        SB[Submit PA, or the<br/>receiving facility does,<br/>by payer]
        AL[Appeal or<br/>another setting]
    end
    subgraph RF[Receiving facility]
        AC[Accepts the patient]
    end
    subgraph PY[Payer reviewer]
        R[Review and decide]
    end
    CH --> DP --> SB --> R
    R -- approved --> AC
    R -- denied --> AL
    classDef decide fill:#C5DD6F,color:#231F20,stroke:#C5DD6F
    classDef payer fill:#0072B4,color:#fff,stroke:#0072B4
    class CH,AL decide
    class R payer
```

| Step | What happens today | Who does it today |
| :-- | :-- | :-- |
| Check | Original Medicare: no PA for SNF or LTCH stays; IRF and home health use pre-claim review in listed states [12][13]. Medicare Advantage plans may require PA, for example UnitedHealthcare for SNF, IRF and LTAC in certain plans [27] | Case manager (question for the expert, SME question 4) |
| Gather | Functional status and therapy notes | Hospital staff; the physician chooses the setting |
| Submit | By the payer's channel. UnitedHealthcare Medicare Advantage requests go through its post-acute vendor's portal [85] | Depends on the payer. UnitedHealthcare: "The discharging hospital or SNF can submit the request" [85]. Medicaid nursing facility stays in North Carolina and Medicare skilled stays in one Ohio program: the nursing facility submits [83][84] |
| Response | If the physician orders a setting and the patient meets Medicare criteria, a Medicare Advantage plan "cannot deny admission to that post-acute setting and/or redirect the care to a different setting" [22] | Payer reviewer |
| Follow-up | A length-of-stay prediction "alone must not be used as the basis to terminate post-acute care services" [22]. New enrollees get a 90-day transition period [21] | Case manager; a person decides on appeal or another setting |

**Pain points.**
1. In an OIG review of 19 Medicare Advantage plans, 12% of SNF admission requests were denied in June 2024. Of the 18% of denials appealed, 95% were overturned. OIG: "The extremely high overturn rate indicates that some enrollees were initially denied medically necessary care" [55].
2. One contractor handled half of all requests and denied 14%, against 11% for plans reviewing in-house. Requests from nursing home residents were denied 40% of the time, against 11% for other enrollees [55].
3. The patient waits in the hospital until the decision comes (KANINI analysis; how long is SME question 4).

**Long-term care is not this path.** Medicaid lists three kinds of nursing facility services: skilled care, rehabilitation and long-term care, and "Many nursing homes are also certified as a Medicare skilled nursing facility (SNF)" [82]. A skilled stay after a hospital stay follows this path. Long-term custodial care paid by Medicaid works differently: "Need for nursing facility services is defined by states, all of whom have established NF level of care criteria" [82]. Under North Carolina Medicaid managed care, the nursing facility submits the PA, the health plan approves the level of care, and the county Department of Social Services decides long-term care financial eligibility [83]. In one Ohio program, level of care does not apply while Medicare pays for a skilled stay; when the payer switches to Medicaid, the facility follows the Medicaid level-of-care process [84].

## 3. Who does the work today

This section answers SME questions 1 to 5 as far as public sources allow. Where they do not, it says so.

### 3.1 In physician offices

- Physicians complete an average of 40 PAs per week, and PA takes 13 hours of physician and staff time a week. Two in five physicians (40%) "employ staff dedicated exclusively to prior authorization tasks" [58].
- For pharmacy drugs, the prescriber prepares and submits the request in NCPDP SCRIPT, and the payer reviews it [66]. When the pharmacy claim rejects with code 75, the pharmacy is told to start the PA "with prescriber via ePA or fax" [65].

### 3.2 In hospitals, for scheduled services (SME questions 1 and 5)

- At one health system (Texas Health Resources), "The majority of scheduled patients are scheduled by their physician offices", and "health plans require that physicians initiate authorization requests". The source adds that this "is not the access center's purview" [59].
- At one health system, a central pre-registration and financial clearance team calls insurers "to confirm the authorization initiated by the physician's office", checking the dates of service and the CPT and ICD-10 codes. At another, patient access staff handle more than 1,500 requests a month from physician offices to obtain authorizations for scheduled services [60].
- At a third, pre-registration "contacts the patient's insurance carrier to verify benefits and required authorizations" after scheduling, and patient access "follows up with the physician's office to obtain any necessary authorizations that are pending" [80].
- Delay: at one orthopedic specialty hospital, it took 11 days on average from order to scheduling because of PA [61] (sponsored content).
- **Still open:** how the split works at the client's hospitals; whether it differs for elective admissions and admissions from the emergency department (question 1); who submits for surgery center cases (question 5). The sources above describe four health systems, not a standard.

### 3.3 Admission notice and concurrent review (SME question 2)

- Payers set the notice deadline: 24 hours at UnitedHealthcare, two business days at Aetna [24][48]. After notice, UnitedHealthcare decides within 1 business day of complete clinical information [25].
- Hospitals must run their own utilization review for Medicare and Medicaid patients, through a committee of "two or more practitioners", at least two of them doctors of medicine or osteopathy [63]. This is the hospital's own review, separate from the payer's concurrent review (KANINI analysis).
- One Medicaid managed care plan defines concurrent review as review "during an enrollee's course of treatment or inpatient stay", including continued-stay review, and reviews the stay against national criteria [68]. The same plan sets a next review date and asks "the hospital/facility UM/CM Department" for clinical information on that date by "phone, fax, e-mail, on-site, etc." [81].
- Notice of an admission after outpatient surgery or observation: section 2.5 [75][76][77][78].
- **Still open:** which hospital team sends the notice and the updates at the client's hospitals, and how often payers other than this one ask for updates.

### 3.4 Post-acute transitions (SME question 4)

- The hospital must make the discharge planning evaluation timely, so post-hospital arrangements are made before discharge and unnecessary delays are avoided [64].
- Medicare Advantage plans may require PA for SNF, IRF and LTAC stays [27]. In June 2024, 12% of SNF admission requests were denied across 19 plans, and 95% of appealed denials were overturned [55].
- Who submits depends on the payer. UnitedHealthcare accepts the request from the discharging hospital or the SNF [85]. For Medicaid nursing facility stays in North Carolina, and Medicare skilled stays in one Ohio program, the nursing facility submits [83][84].
- **Still open:** which party submits at the client's payers, and how long patients wait in the hospital for a decision.

### 3.5 Split ownership

- Medicare DME: the supplier, as "the entity who will submit the claim for payment" [57]. Medicare ambulance: the ambulance supplier [8].
- UnitedHealthcare imaging: the ordering office requests; the center confirms before the scan [56].
- **Still open:** who submits for imaging and labs at other payers (question 12), and for genetic tests (question 6).

### 3.6 Summary

| SME question | Answered from sources | Still open |
| :-- | :-- | :-- |
| 1. How PA work is split in a hospital | Partly: physician offices start requests for scheduled services at one health system [59]; hospitals must run a utilization review committee [63] | The split at the client's hospitals; elective versus emergency admissions |
| 2. Notice and concurrent review | Partly: deadlines [24][48]; decision time [25]; at one Medicaid plan, the plan asks the hospital's utilization or case management department for updates on review dates it sets [81] | Which team at the client's hospitals; how often other payers ask |
| 3. Inpatient versus observation | Partly: the MOON notice [73][74]; MA must follow 42 CFR 412.3 [70][72]; one state's observation and conversion rules [75] | Criteria sets used; how disputes are handled |
| 4. Post-acute | Partly: discharge planning must be timely [64]; who submits varies by payer [83][84][85] | Who submits at the client's payers; how long patients wait |
| 5. Surgery center cases | No ASC-specific source found. Related: physician offices start requests for hospital-scheduled services at one health system [59] | Who submits for ASC cases |

## 4. Lookup: setting and service to path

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
| Hospital outpatient or surgery center | Procedure that ends in an admission | 2, then 5 for the rest of the stay (section 2.5) |
| Hospital | Observation stay | Outpatient status; path 5 notice if it becomes an admission |
| Nursing facility | Long-term custodial stay paid by Medicaid | Not a hospital PA path: level of care follows state criteria (the long-term care note in section 2.6 explains it) |
| Specialty hospital | Any | 2 or 5, by service |

## 5. Payer route and channel today

The payer route and the channel change how the request is sent and how fast the payer must answer. They do not change the path.

| Route | Who | Channel today | From 2027 | Decision clock |
| :-- | :-- | :-- | :-- | :-- |
| ePA payers | Medicare Advantage; Medicaid and CHIP, fee-for-service and managed care; QHP issuers on the federally facilitated exchanges [2] | X12 278, portal or fax [1] | FHIR PA API (CRD, DTR, PAS) from 1 January 2027 [2] | 72 hours expedited, 7 calendar days standard, from 2026. Exchange plan issuers are exempt from these clocks. Denials must give a specific reason from 2026, except for drugs [2] |
| Private payers | Employer and commercial plans | X12 278 through a clearinghouse, portal, fax or phone [1] | No federal change | ERISA plans: 72 hours urgent, 15 days standard [47] |
| Original Medicare | Original Medicare, through its contractors (MACs) | esMD to the MAC for the listed programs [6][7]; for the hospital outpatient program, also fax, mail or the MAC's portal [89] | No change | 7 calendar days standard, 2 business days expedited [6][7][89] |

Phase 1's third route, Medicare and Medicaid, is narrowed here to Original Medicare: state Medicaid and CHIP fee-for-service programs are ePA payers under CMS-0057-F, so they sit in the first row [2]. Phase 1 grouped them by channel, keeping them in its third route until their PA API is due in 2027; their decision clocks already follow the rule from 2026.

| Channel | Used today for | Source |
| :-- | :-- | :-- |
| Payer portal | Online form and uploads, entered by staff | [1] |
| Fax | Payers with no electronic channel; pharmacy PA in one CMS program | [1][65] |
| Phone | Still the most common channel for medical services | [15] |
| X12 278 with X12 275 attachments | Payers reached through a clearinghouse | [1] |
| esMD | Original Medicare's listed programs; fax, mail and the MAC's portal are also accepted for the hospital outpatient program | [6][7][89] |
| NCPDP SCRIPT ePA, in the EHR or through web ePA portals | Pharmacy-benefit drugs; phone and fax are also accepted | [66][86][87] |
| Da Vinci PAS (FHIR PA API) | Plans under CMS-0057-F, required from 1 January 2027 | [2] |

Drugs are outside CMS-0057-F on every route [1]. What each channel carries today is described in PAYER_DOCUMENTATION.md, section 5.

**When the payer needs more information.** A request for more information can extend the decision time. Medicaid managed care plans may extend a standard decision by up to 14 calendar days when they need more information [46]. Medicare Advantage plans may extend by up to 14 calendar days only when the enrollee asks, when the plan needs medical evidence from an out-of-network provider that could change a denial, or in extraordinary circumstances [90]. For standard (non-urgent) pre-service requests, employer plans may take one 15-day extension and must give at least 45 days to supply missing information [91]. Extension rules for state Medicaid and CHIP fee-for-service programs were not checked for this document.

### 5.1 Electronic PA today and from 2027

| | Medical services today | Medical services from 1 January 2027, ePA payers | Pharmacy-benefit drugs today |
| :-- | :-- | :-- | :-- |
| Is PA needed? | Staff check payer lists, portals or phone [15] | Coverage Requirements Discovery (CRD) tells the provider in the EHR whether PA is required and what supports approval [88] | The prescriber checks formulary and benefit rules, or the pharmacy claim rejects with code 75 [65][66] |
| What to send | Staff collect each payer's documents by hand (PAYER_DOCUMENTATION.md) | Documentation Templates and Rules (DTR) sends the payer's documentation requirements to the provider [88] | Questions come back in NCPDP SCRIPT [66] |
| How it is sent | Portal, fax, phone or X12 278 [1][15] | Prior Authorization Support (PAS) sends the request and the decision through a FHIR API [88] | SCRIPT ePA in the EHR or a web portal, phone or fax [66][86][87] |
| Rule | No single standard in use | FHIR PA API required from 1 January 2027 [2]. CMS lists CRD, DTR and PAS as recommended guides; FHIR and US Core are required [88] | Excluded from CMS-0057-F [1]; SCRIPT ePA for drugs is still proposed [4][54] |

## 6. Service types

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

**Medical benefit or pharmacy benefit.** This choice decides the channel for a drug. Aetna describes medical-benefit drugs as drugs "you usually wouldn't give yourself", given at a doctor's office or hospital outpatient department, and "not the same as" formulary drugs [17]. Medicare Advantage plans may apply step therapy to Part B drugs since 1 January 2019 [28].

## 7. Emergency and urgent care in detail

**The claim checked.** A common belief is that emergencies have no PA. The core of that belief is right, but it is too broad. Path 1 (section 2.1) shows how the work flows.

### 7.1 What holds: no PA for emergency screening and stabilization

| Payer type | Rule | Source |
| :-- | :-- | :-- |
| All, as a hospital duty (EMTALA) | The hospital "may not seek, or direct an individual to seek, authorization" for screening or stabilization until screening is done and stabilizing treatment has started. It may ask about insurance at registration if that causes no delay | 42 CFR 489.24(d)(4) [31]; 42 USC 1395dd(h) [30] |
| Medicare Advantage | The plan pays "Regardless of whether there is prior authorization for the services", using the prudent layperson test "regardless of final diagnosis" | 42 USC 1395w-22(d)(1)(E) [33]; 42 CFR 422.113(b)(2) [34] |
| Medicaid managed care | Coverage "without regard to prior authorization" is in the statute. The plan may not refuse to cover emergency services because notice was not given within 10 calendar days | 42 USC 1396u-2(b)(2)(A)(i) [36]; 42 CFR 438.114(d)(1)(ii) [37] |
| Private plans, including grandfathered plans | Coverage "Without the need for any prior authorization determination, even if the services are provided on an out-of-network basis" | 45 CFR 149.110(b)(1) [41]; 45 CFR 149.20(a)(1) [42]; 42 USC 300gg-111 [40] |
| Original Medicare | No PA program covers emergency services. The WISeR model "excludes ... emergency services" | [5][11] |

Emergency services include inpatient care needed to stabilize the patient. Medicare Advantage covers "inpatient and outpatient services" needed to stabilize [34]. Private plan rules cover stabilizing care "regardless of the department of the hospital" [41]. The treating physician decides when the patient is stable, and that decision binds the plan [34][37].

### 7.2 What still applies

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

### 7.3 Urgent PA is a different thing

Two different ideas share the word "urgent":

| Term | What it means | Source |
| :-- | :-- | :-- |
| Expedited ("urgent") PA request | A service that still needs PA, decided on a faster clock: 72 hours for Medicare Advantage, Medicaid managed care and ERISA urgent care claims | 42 CFR 422.572(a)(1) [45]; 42 CFR 438.210(d)(2) [46]; 29 CFR 2560.503-1(f)(2)(i) [47] |
| MA "urgently needed services" | No PA, but defined by circumstance, not by the type of clinic: the member is out of the service area, or the network is "temporarily unavailable or inaccessible" | 42 CFR 422.113(b)(1)(iii) [34] |

So a visit to an in-network urgent care center inside the plan's area is not, by that fact alone, an "urgently needed service". Whether any MA plan requires PA for such visits was not verified. For private plans, the federal emergency rule covers hospital emergency departments and state-licensed freestanding emergency departments [41].

Standard decisions under CMS-0057-F take 7 calendar days from 2026, with 72 hours for expedited requests. This applies to Medicare Advantage, Medicaid managed care, Medicaid fee-for-service and CHIP [44][46][52][53].

### 7.4 Verdict

- **Correct:** no payer type may require PA for emergency screening and stabilization, including inpatient care needed to stabilize.
- **Too broad:** notification, post-stabilization pre-approval (MA and Medicaid managed care), and normal PA for later care all still apply.
- **Correction:** the ACA emergency rule (45 CFR 147.138(b)) applies only to plan years before 2022 [38][39]. The No Surprises Act rule replaced it and also covers grandfathered plans [42].

## 8. Questions for the subject-matter expert

No public source fully answers these. They are listed instead of guessed. Section 3 gives partial answers to questions 1, 2, 4 and 5 and says what is still open.

1. In a hospital, how is PA work split between scheduling or patient access, utilization review, case management and physician office staff? Does it differ for elective admissions and admissions from the emergency department?
2. Who sends the admission notification, and who handles concurrent review updates? How often do payers ask for updates? (Partly answered in section 3.3.)
3. Which criteria sets do hospital review teams and payers use for inpatient versus observation status, and how are disputes handled (for example, peer-to-peer talks)? (Partly answered in section 2.5.)
4. For post-acute transitions, does the hospital case manager or the receiving SNF, IRF or LTCH submit the PA? How long do patients typically wait in the hospital for a decision? (Who submits is partly answered in section 3.4.)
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
- **Emergency care.** Phase 1 did not cover emergency care. Path 1 (section 2.1) and section 7 add it.
- **Inpatient and concurrent review.** Phase 1 gave these one line. Path 5 (section 2.5) adds them.
- **Second review, 4 December 2026.** Added observation status, the outpatient case that becomes a hospital stay, long-term care versus post-acute care, electronic PA today and from 2027, and the rules when a payer needs more information. Sources [60] and [68] are now verified. Pharmacy PA by web portal is now sourced [86][87]. For the hospital outpatient program, Original Medicare also accepts fax, mail and the MAC's portal [89]. Sources 70 to 91 were added.

## 10. Not verified

- MolDX described as registration and coverage, not PA: read from search summaries only.
- That a missing tracking number leads to a denied Original Medicare outpatient claim, and who may submit for the hospital: read from a MAC page summary only.
- That the imaging appropriate use program was rescinded from 1 January 2024: the CMS page was read in summary only.
- MA Part B drug decision times of 72 hours standard and 24 hours expedited: confirmed only in a payer guide.
- That no Original Medicare PA covers inpatient admission: inferred from the CMS program list.
- One plan's rule that the performing lab must confirm the ordering physician's PA: read in a search summary only.
- Whether any MA plan requires PA for in-network urgent care center visits.
- Whether in-network post-stabilization care for private plans may be put through utilization review. No agency text was found [50].
- CAQH's definitions of manual and partly electronic PA: not on the page read [62].
- The Peoples Health handout does not say which plan types it covers [78].
- The Ohio nursing facility guide is from October 2018 and may be out of date [84].

## Sources

Checked between 1 and 4 December 2026. Sources 58 to 69 were added on 4 December 2026 for the current-state review, and sources 70 to 91 in the second review the same day.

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
58. American Medical Association, press release: AMA survey: Prior authorization reform pledge falls short with physicians, 13 May 2026 (2025 AMA Prior Authorization Physician Survey). https://www.ama-assn.org/press-center/ama-press-releases/ama-survey-prior-authorization-reform-pledge-falls-short-physicians
59. HFMA, How Texas Health Resources improved patient access and preservice revenue, 17 June 2019, updated 30 November 2022. https://www.hfma.org/revenue-cycle/patient-access/how-texas-health-resources-improved-patient-access-and-preservic/
60. Relias Media, Hospital Access Management, article 136690, 1 December 2015. The Relias page returned 403; the same article was read at clinician.com under the headline "There's Got To Be A Better Way". https://www.clinician.com/articles/136690-getting-auth-for-the-hospital-do-the-same-for-your-physicians
61. HFMA, Revamping prior authorization: How AI and automation could boost care and revenue, 5 October 2021, updated 29 September 2026 (sponsored content). https://www.hfma.org/technology/revamping-prior-authorization-how-ai-and-automation-could-boost-care-and-revenue/
62. AJMC, CAQH Index Finds $20 Billion in Cost Savings Opportunities, 1 May 2026. https://www.ajmc.com/view/caqh-index-finds-20-billion-in-cost-savings-opportunities
63. 42 CFR 482.30, Condition of participation: Utilization review (LII). https://www.law.cornell.edu/cfr/text/42/482.30
64. 42 CFR 482.43, Condition of participation: Discharge planning (LII). https://www.law.cornell.edu/cfr/text/42/482.43
65. CMS, Medicare GLP-1 Bridge Pharmacy NCPDP Error Code Troubleshooting Reference Tool. https://www.cms.gov/files/document/medicare-glp-1-bridge-pharmacy-reject-code-reference-tool.pdf
66. CMS, Proposal To Support National Council for Prescription Drug Programs Standards (CMS-0062-P), workflow. https://www.cms.gov/files/document/ncpdp-standards-workflow-cms-0062-p.pdf
67. KFF, Medicare Advantage Insurers Made Nearly 53 Million Prior Authorization Determinations in 2024, 28 January 2026. https://www.kff.org/medicare/medicare-advantage-insurers-made-nearly-53-million-prior-authorization-determinations-in-2024/
68. Louisiana Healthcare Connections, Concurrent Review, policy LA.UM.36 (formerly LA.UM.01.07), revised 4 March 2026, posted by the Louisiana Department of Health. https://ldh.la.gov/assets/medicaid/MCPP/05_22_26/2026-LHCC-991_LA.UM.36_Concurrent_Review_Committee.pdf
69. 42 CFR 422.566 (LII). https://www.law.cornell.edu/cfr/text/42/422.566
70. 42 CFR 422.101 (LII). https://www.law.cornell.edu/cfr/text/42/422.101
71. 42 CFR 422.138 (eCFR.io, edition of 1 July 2026). https://ecfr.io/Title-42/Section-422.138
72. CMS, Two-Midnight Rule fact sheet. https://www.cms.gov/files/document/two-midnight-rule-fact-sheet.pdf
73. CMS, FFS and MA MOON. https://www.cms.gov/medicare/medicare-general-information/bni/moon
74. CMS, fact sheet: Medicare Outpatient Observation Notice (MOON), 8 December 2016. https://cms.gov/newsroom/fact-sheets/medicare-outpatient-observation-notice-moon
75. Aetna Better Health of Louisiana, Common Hospital Observation Policy 7200.08, for the Healthy Louisiana managed care organizations, effective 1 July 2018, posted by the Louisiana Department of Health. https://www.ldh.la.gov/assets/medicaid/MCPP/4.29.24/2377_ABH_A_LA_7200_08_Common_Hospital_Observation_Policy.pdf
76. UnitedHealthcare Community Plan of Indiana, IHCP Works 2021: Prior Authorization 101, posted by Indiana Medicaid. https://www.in.gov/medicaid/providers/files/IHCPWorks2021-UHC-PA-101.pdf
77. UnitedHealthcare Community Plan of Indiana, IHCP Works 2025: Prior Authorization, posted by Indiana Medicaid. https://secure.in.gov/medicaid/providers/files/IHCP-Works-2025-UHC-Prior-Authorization.pdf
78. Peoples Health, Acute Inpatient, Post-Acute Inpatient and Post-Discharge Services for Peoples Health Patients, March 2024. https://www.peopleshealth.com/wp-content/uploads/2024/03/Hospital-Handout_Service-Ordering-and-Auth-Process.pdf
79. Relias Media, Hospital Access Management, Vol. 40, No. 5, May 2021, "Revenue Depends on Correct CPT Codes; Beware Sudden Changes" (copy posted by Amundsen Davis). https://www.amundsendavislaw.com/assets/htmldocuments/HAM-0521.pdf
80. Relias Media, Hospital Access Management, article 135876, "Avoidable no-authorization denials cut by 60%" (read at clinician.com; the page shows no date). https://www.clinician.com/articles/135876-avoidable-no-authorization-denials-cut-by-60-avoid-postponing-procedure-at-your-hospital
81. Louisiana Healthcare Connections, Continued Stay and Discharge Planning Review, policy LA.UM.31, revised 7 May 2026, posted by the Louisiana Department of Health. https://ldh.la.gov/assets/medicaid/MCPP/06-04-26/110_LHCC_LA.UM.31_Continued_Stay_and_Discharge_Planning_Committee.pdf
82. Medicaid.gov, Nursing Facilities. https://medicaid.gov/medicaid/long-term-services-supports/institutional-long-term-care/nursing-facilities/index.html
83. NC Medicaid, What Health Plans Need to Know About Nursing Facility Placements (fact sheet). https://medicaid.ncdhhs.gov/fact-sheet-nc-medicaid-managed-carenursing-facility-health-plan-process/open
84. Ohio Department of Medicaid, MyCare Ohio Prior Authorization and Level of Care for Medicare Nursing Facility Stays, October 2018. https://dam.assets.ohio.gov/image/upload/medicaid.ohio.gov/Providers/ProviderTypes/Managed%20Care/PolicyGuidance/MCOP-NF-FAQ.pdf
85. UnitedHealthcare, Skilled nursing facility prior authorization and inpatient admission process, quick reference guide PCA-3-24-02281 (December 2024). https://ams-gateway.uhcprovider.com/content/dam/provider/docs/public/resources/skilled-nursing-facilities/SNF-PA-Inpatient-Admission-Process.pdf
86. Express Scripts, Prior Authorization Program, updated 2 August 2023. https://www.express-scripts.com/art/open_enrollment/KeyCorpPriorAuthorization.pdf
87. Medi-Cal Rx (California DHCS), Prior Authorization Submission Reminders (read 4 December 2026). https://medi-calrx.dhcs.ca.gov/cms/medicalrx/static-assets/documents/provider/bulletins/2022.05_A_PA_Submission_Reminders.pdf
88. CMS, Prior Authorization Application Programming Interface Workflow (CMS-0057-F). https://www.cms.gov/files/document/prior-authorization-api-workflow-cms-0057-f.pdf
89. CMS, Prior Authorization Process for Certain Hospital Outpatient Department (OPD) Services: Frequently Asked Questions, 14 November 2024. https://www.cms.gov/files/document/opd-frequently-asked-questions.pdf
90. 42 CFR 422.568 (LII). https://www.law.cornell.edu/cfr/text/42/422.568
91. US Department of Labor, An Employer's Guide to Health and Disability Benefit Claims, September 2018. https://www.dol.gov/sites/dolgov/files/ebsa/about-ebsa/our-activities/resource-center/publications/an-employers-guide-to-health-and-disability-benefit-claims.pdf

Prepared by NANDHU S K
