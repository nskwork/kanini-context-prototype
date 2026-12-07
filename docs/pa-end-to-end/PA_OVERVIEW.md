# Prior authorization today: overview

Status as of 7 December 2026. Prepared by NANDHU S K.

This document summarizes `PA_DECISION_MAP.md` (how PA works today, by care setting), `PA_END_TO_END.md` (PA by kind of payer) and `PAYER_DOCUMENTATION.md` (how payers ask for evidence). Every number and rule cites its source in those documents:

- **[DM n]** is source n in `PA_DECISION_MAP.md`;
- **[PD n]** is source n in `PAYER_DOCUMENTATION.md`;
- **[E2E n]** is source n in `PA_END_TO_END.md`.

Points marked "KANINI analysis" are reasoning, not sourced fact. The document describes current practice only.

## Contents

- [1. Summary](#1-summary)
- [2. The five steps](#2-the-five-steps)
- [3. Who pays: the three routes](#3-who-pays-the-three-routes)
- [4. Where the care happens: the six paths](#4-where-the-care-happens-the-six-paths)
- [5. How a case is placed](#5-how-a-case-is-placed)
- [6. The six paths in detail](#6-the-six-paths-in-detail)
- [7. Gather: where payers differ most](#7-gather-where-payers-differ-most)
- [8. Emergency care](#8-emergency-care)
- [9. What changes and when](#9-what-changes-and-when)
- [10. Open questions for the expert](#10-open-questions-for-the-expert)
- [11. Source documents](#11-source-documents)

---

## 1. Summary

**What PA is.** Prior authorization (PA) is the payer's approval, asked for before a service is given, that the service meets the plan's coverage rules.

**Three ideas sort every case:**

1. **Five steps.** Every PA runs the same steps: Check, Gather, Submit, Response, Follow-up.
2. **Three routes.** Who pays decides how a request is sent and how fast the payer must answer: ePA payers, private payers, Original Medicare.
3. **Six paths.** Where the care happens decides the order of the steps and who does them: emergency, scheduled outpatient, split ownership, pharmacy drugs, inpatient stay, post-acute move.

**Where payers differ most.** The same service needs different documents for different payers, so the Gather step carries most of the variation (section 7; KANINI analysis).

> **Today in numbers**
>
> - Physicians complete an average of **40 PAs a week**, about **13 hours** of physician and staff time; 40% of physicians employ staff who work only on PA [DM 58].
> - Electronic adoption for medical PA was **40%** in the 2025 CAQH Index, up from 31% in 2023 [DM 62].
> - Medicare Advantage, 2024: nearly **53 million** PA requests; **7.7%** denied in full or in part; 11.5% of denials appealed, and **80.7%** of appeals partly or fully overturned [DM 67].

```mermaid
flowchart LR
    P["Who pays?<br/>3 routes"] --> CASE(("One PA case"))
    W["Where is the care?<br/>6 paths"] --> CASE
    S["What is the service?<br/>the payer's documents"] --> CASE
    CASE --> STEPS["The same 5 steps:<br/>Check, Gather, Submit,<br/>Response, Follow-up"]
    classDef box fill:#0072B4,color:#fff,stroke:#0072B4
    class P,W,S box
```

The route changes the channel and the clock. The path changes the order of the steps and who does them. The service changes the documents. None of them changes the five steps (KANINI analysis, [DM] section 1.1).

---

## 2. The five steps

Every PA runs the same five steps, whatever the payer, the setting or the service.

```mermaid
flowchart TD
    WP(["Who pays? This sets the<br/>channel and the clock"]) --> LK["1. Check<br/>Staff look up the payer's<br/>lists, portal or phone line"]
    LK --> RQ{"PA required?"}
    RQ -- No --> GO(["Give the service"])
    RQ -- Yes --> COL["2. Gather<br/>Staff collect the notes, labs<br/>and answers this payer wants"]
    COL --> SG["The clinician completes and<br/>signs the clinical answers"]
    SG --> SUB["3. Submit<br/>Staff send the request by<br/>the payer's channel"]
    SUB --> RV["The plan's reviewer reviews.<br/>Medicare Advantage: a physician<br/>or other appropriate professional<br/>reviews any adverse decision<br/>before it is issued"]
    RV --> DC{"4. Response"}
    DC -- Approved --> AP["Hospital, center or lab<br/>staff confirm the PA,<br/>dates of service and codes<br/>before the service"]
    AP --> GO2(["Give the service. For a stay:<br/>notify at admission, then<br/>continued-stay review"])
    DC -- "Partly approved" --> PT["A person accepts the<br/>partial approval or<br/>challenges it"]
    PT -- Accept --> AP
    PT -- Challenge --> P2P
    DC -- "Pended or more<br/>information" --> COL
    DC -- Denied --> P2P["5. Follow-up<br/>Peer-to-peer talk"]
    P2P --> APL["Appeal"]
    classDef person fill:#C5DD6F,color:#231F20,stroke:#C5DD6F
    classDef payer fill:#0072B4,color:#fff,stroke:#0072B4
    class SG,PT person
    class RV,DC payer
```

| Step | What happens today | Who does it today |
| :-- | :-- | :-- |
| 1. Check | Staff look up the payer's lists, portal or phone line to see if PA is needed [DM 15] | Office or hospital staff |
| 2. Gather | Staff collect the notes, labs and answers this payer wants; the clinician completes and signs the clinical answers. The documents differ by payer and by service (section 7) | Staff, then the clinician signs |
| 3. Submit | Portal, fax, phone or X12 278; esMD for Original Medicare's listed services; NCPDP SCRIPT ePA, a web ePA portal, phone or fax for pharmacy drugs [DM 1][DM 6][DM 66][DM 86][DM 87] | Staff; the prescriber for pharmacy drugs |
| 4. Response | Approved, denied, pended, more information needed, or partly approved. In Medicare Advantage, an adverse medical-necessity decision must be reviewed by a physician or other appropriate health care professional [DM 69]. Original Medicare's decision letter carries a tracking number for the claim ([E2E] Part 2) | The payer |
| 5. Follow-up | Confirm the PA before the service [DM 56][DM 60]; watch deadlines and status; answer requests; peer-to-peer talk; appeal | Staff and the clinician |

A request for more information can extend the payer's clock: up to 14 calendar days for Medicaid managed care and, in set cases, Medicare Advantage; one 15-day extension for employer plans, which must give at least 45 days to supply what is missing [DM 46][DM 90][DM 91].

---

## 3. Who pays: the three routes

```mermaid
flowchart TD
    Q{"Who pays?"} --> A["Medicare Advantage,<br/>Medicaid and CHIP,<br/>exchange plans"]
    Q --> B["Employer and<br/>commercial plans"]
    Q --> C["Original Medicare"]
    A --> RA["Route: ePA payers<br/>Today: X12 278, portal or fax<br/>Decisions: 72 hours urgent,<br/>7 days standard, from 2026<br/>(exchange plans exempt)<br/>FHIR PA API from 1 January 2027"]
    B --> RB["Route: private payers<br/>Today: X12 278, portal, fax or phone<br/>ERISA plans: 72 hours urgent,<br/>15 days standard<br/>State law may add more<br/>No federal API rule"]
    C --> RC["Route: Original Medicare<br/>PA only for listed services<br/>Today: esMD to the contractor;<br/>outpatient list also fax,<br/>mail or portal<br/>7 days standard,<br/>2 business days expedited"]
    classDef route fill:#0072B4,color:#fff,stroke:#0072B4
    class RA,RB,RC route
```

| | ePA payers | Private payers | Original Medicare |
| :-- | :-- | :-- | :-- |
| **Who** | Medicare Advantage; Medicaid and CHIP (fee-for-service and managed care); plan issuers on the federally facilitated exchanges [DM 2] | Employer and commercial plans | Original Medicare, through its contractors (MACs) |
| **Channel today** | X12 278, portal or fax [DM 1] | X12 278 through a clearinghouse, portal, fax or phone [DM 1] | esMD to the contractor; for the hospital outpatient program also fax, mail or the contractor's portal [DM 6][DM 7][DM 89] |
| **From 2027** | FHIR PA API, from 1 January 2027 [DM 2] | No federal change | No change |
| **How fast the payer must answer** | 72 hours urgent, 7 calendar days standard, from 2026 (exchange plans exempt) [DM 2] | ERISA plans: 72 hours urgent, 15 days standard [DM 47] | 7 calendar days standard, 2 business days expedited [DM 6][DM 7][DM 89] |

**Why Medicare and Medicaid appear in two places.** Medicare Advantage is a private plan under the federal rule, so it is an ePA payer. Original Medicare is run by CMS through its contractors and is not under the rule, so it is its own route. State Medicaid and CHIP fee-for-service programs are under the rule and follow its decision clocks from 2026 [DM 2].

**Drugs.** Drugs are outside the federal ePA rule on every route [DM 1]. Pharmacy-benefit drugs use their own ePA standard, NCPDP SCRIPT [DM 66].

---

## 4. Where the care happens: the six paths

Settings, services and payers multiply into hundreds of branches, but only four things change the flow itself (KANINI analysis, [DM] section 1.1):

- clinical timing: an emergency, or an inpatient stay reviewed during the stay;
- the benefit: pharmacy drugs run on their own ePA standard;
- who holds the PA: the ordering clinician is not the organization that performs the service;
- a discharge: a move to post-acute care during an inpatient stay.

Clinical timing gives paths 1 and 5; the benefit gives path 4; who holds the PA gives path 3; a discharge gives path 6. A scheduled service with none of these is path 2. Everything else, such as the payer or the specific service, changes only a detail inside a step.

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
    classDef path fill:#0072B4,color:#fff,stroke:#0072B4
    class P1,P2,P3,P4,P5,P6 path
```

Sources: emergency rules [DM 31][DM 34][DM 37][DM 41]; code 75 [DM 65]; who must request in path 3 [DM 8][DM 56][DM 57]; discharge planning [DM 64].

| Path | Examples | When PA happens | Main pain |
| :-- | :-- | :-- | :-- |
| **1. Emergency** | Emergency department visit; admission from it | Never for screening and stabilizing. After that: notice of admission, and approval of post-stabilization care for some payers | Notice deadlines and post-stabilization rules differ by payer [DM 24][DM 34][DM 37] |
| **2. Scheduled outpatient** | A procedure in an office, hospital outpatient department or surgery center; an infused drug; therapy | At order entry or scheduling | Hard to know if PA is needed: 63% of physicians say so for drugs, 62% for services [DM 15] |
| **3. Split ownership** | Outside lab or genetic test; freestanding imaging; DME; scheduled ambulance | At ordering, or by the supplier before delivery | Unclear who submits: the supplier for Medicare DME, the ordering office for some imaging [DM 56][DM 57] |
| **4. Pharmacy drug** | A drug filled at a retail or mail pharmacy | At prescribing, or when the pharmacy claim is rejected | Only 24% of physicians say their EHR offers drug ePA [DM 15] |
| **5. Inpatient stay** | A planned surgery with a hospital stay | Before admission, at admission (notice), and during the stay (review) | PA and notice run on different clocks; late notice can cut payment [DM 24] |
| **6. Post-acute move** | Hospital to a skilled nursing facility, rehab facility, long-term care hospital or home health | During discharge planning | The patient waits in hospital for the decision. In an OIG review of 19 Medicare Advantage plans, 95% of appealed skilled nursing facility denials were overturned [DM 55] |

---

## 5. How a case is placed

Three questions place any case. The answers combine; they do not compete.

| Question | It decides | Example |
| :-- | :-- | :-- |
| Where is the care, and what is it? | The **path**: the order of the steps and who does them | An infused drug in a hospital outpatient department is path 2 |
| Who pays? | The **route**: the channel and the clock | A Medicare Advantage plan is an ePA payer: 7 days standard, FHIR PA API from 2027 |
| What is the service, and which plan? | The **documents** to gather | IV iron: one plan wants two preferred irons tried first, another wants lab results (section 7) |

**Setting and service to path.**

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
| Hospital inpatient | Move to a skilled nursing facility, rehab facility, long-term care hospital or home health | 6 |
| Hospital outpatient or surgery center | Procedure that ends in an admission | 2, then 5 for the rest of the stay |
| Hospital | Observation stay | Outpatient status; path 5 notice if it becomes an admission |
| Nursing facility | Long-term custodial stay paid by Medicaid | Not a hospital PA path: the state sets the level of care |
| Specialty hospital | Any | 2 or 5, by service |

**Cases that move between paths.**

```mermaid
flowchart LR
    P1["Path 1<br/>Emergency"] -- "Admitted:<br/>the rest of the stay" --> P5["Path 5<br/>Inpatient stay"]
    P1 -- "Later or unrelated care:<br/>normal PA rules" --> L["Path 2, 3 or 5,<br/>by service"]
    P2["Path 2<br/>Scheduled outpatient"] -- "Ends in an admission:<br/>payers want notice" --> P5
    OB["Observation:<br/>an outpatient status"] -- "Changed to inpatient:<br/>admission notice" --> P5
    P5 -- "Discharge to<br/>post-acute care" --> P6["Path 6<br/>Post-acute move"]
    classDef path fill:#0072B4,color:#fff,stroke:#0072B4
    class P1,P2,P5,P6 path
```

- An outpatient surgery that ends in an admission is treated as an admission that needs notice: within 24 hours at one plan, and by 6 p.m. the next business day for a level-of-care change at another [DM 76][DM 78]. If the surgeon does more than was approved, the new codes are not on the approval [DM 79].
- Observation is a hospital outpatient status, not an admission [DM 73]. At one group of Louisiana Medicaid plans, observation up to 48 hours needs no notice or authorization, past 48 hours needs authorization, and a change to inpatient needs notice within one business day of the order to admit [DM 75].
- After an emergency, elective follow-up after discharge and non-emergency transport fall under normal PA rules; a Medicare Advantage plan is not responsible for an unrelated non-emergency problem treated during an emergency [DM 35].
- Imaging at a freestanding center is path 3 when the center is a separate organization from the ordering clinician; imaging in the clinic's own department is path 2 [DM 56].
- Specialty hospitals follow path 2 or 5 by service; no public source sets PA rules specific to them.
- Long-term custodial nursing home care paid by Medicaid is not path 6: states define the nursing facility level of care. Under North Carolina Medicaid managed care, the nursing facility submits the PA, the plan approves the level of care, and the county decides financial eligibility [DM 82][DM 83].

---

## 6. The six paths in detail

Each path is drawn as a swimlane, with one lane for each role that does the work today and one for the payer. Green boxes are decisions or signatures by a person; blue boxes are the payer.

### Path 1: Emergency and post-stabilization

```mermaid
flowchart LR
    subgraph CL["Treating clinician"]
        T["Screening and stabilizing<br/>treatment: no PA<br/>on any route"]
        D["Decides the patient<br/>is stable: the decision<br/>binds the plan"]
    end
    subgraph HS["Hospital staff"]
        AD{"Admitted?"}
        L["Later or unrelated care:<br/>normal PA rules"]
        N["Notify the plan of<br/>the admission:<br/>24 hours (UnitedHealthcare),<br/>2 business days (Aetna)"]
        Q["Medicare Advantage or<br/>Medicaid managed care:<br/>ask approval for<br/>post-stabilization care"]
        U["Continued-stay review"]
    end
    subgraph PY["Payer reviewer"]
        P["Answer within 1 hour,<br/>or the plan pays for care<br/>that keeps the patient stable"]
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

- No payer type may require PA for emergency screening and stabilization, including inpatient care needed to stabilize [DM 31][DM 34][DM 37][DM 41]. Once screening is done and stabilizing treatment has started, the hospital may contact the plan, as long as care is not delayed [DM 32].
- The 1-hour rule applies to Medicare Advantage and Medicaid managed care. The plan also pays when it cannot be reached, or when it and the treating physician disagree and no plan physician is available [DM 34][DM 37].
- Private plans: out-of-network care after stabilization stays emergency care, with no PA, until notice and consent conditions are met [DM 41][DM 43].
- Original Medicare has no PA program that covers emergency services [DM 5][DM 11].
- Main pain: notice deadlines and post-stabilization rules differ by payer and payer type [DM 24][DM 48].

### Path 2: Scheduled outpatient, clinic and infusion

```mermaid
flowchart LR
    subgraph CL["Ordering clinician"]
        O["Orders or books<br/>the service"]
        S["Signs the<br/>clinical answers"]
        PP["Peer-to-peer,<br/>then appeal"]
    end
    subgraph OS["Physician office staff"]
        L["Look up: on this payer's<br/>PA list? Is the site<br/>of care reviewed?"]
        C["Collect this<br/>payer's documents"]
        SB["Submit: portal, fax,<br/>X12 278 or phone;<br/>esMD for Original<br/>Medicare's listed services"]
    end
    subgraph HA["Hospital or center access staff"]
        CF["Confirm the PA, dates<br/>of service and codes<br/>before the service"]
    end
    subgraph PY["Payer reviewer"]
        R{"Review and decide:<br/>7 days standard;<br/>expedited 72 hours,<br/>or 2 business days<br/>for Original Medicare"}
    end
    O --> L --> C --> S --> SB --> R
    R -- Approved --> CF
    R -- "More information" --> C
    R -- Denied --> PP
    classDef person fill:#C5DD6F,color:#231F20,stroke:#C5DD6F
    classDef payer fill:#0072B4,color:#fff,stroke:#0072B4
    class S,PP person
    class R payer
```

- Examples: a procedure in an office, a hospital outpatient department or a surgery center; an infused or injected drug on the medical benefit; therapy.
- Decision clocks: 7 calendar days standard and 72 hours expedited for ePA payers from 2026 [DM 2][DM 3]; 7 calendar days or 2 business days expedited for Original Medicare's hospital outpatient list [DM 6]. Under Original Medicare, the tracking number must reach the hospital's claim (partly verified, [DM] section 2.2).
- Who submits: physician office staff. At one health system, plans require the physician to start requests for hospital-scheduled services [DM 59].
- The same procedure can need PA in one setting and not another; Aetna reviews some procedures only in the hospital outpatient setting [DM 17].
- Original Medicare's outpatient list has eight categories, such as blepharoplasty, cervical fusion with disc removal and facet joint interventions; eight botulinum toxin codes are added from 1 July 2027 [DM 6][DM 51]. A voluntary surgery center demonstration in ten states and the WISeR model in six states add PA or review for selected services [DM 9][DM 10].
- Medical-benefit drugs are outside CMS-0057-F [DM 1]; CMS-0062-P would bring them onto the FHIR PA API from 1 October 2027, but it is still proposed [DM 4][DM 54].
- Main pains: 63% of physicians say it is hard to know if PA is needed for drugs, 62% for medical services, and phone is still the most common channel for medical services [DM 15]. If the surgeon treats more than was approved, the new codes are not on the approval and the claim is at risk [DM 79].

### Path 3: Split ownership

```mermaid
flowchart LR
    subgraph CL["Ordering clinician"]
        O["Orders a test, scan,<br/>equipment or transport"]
        S["Signs the<br/>clinical answers"]
    end
    subgraph OS["Physician office staff"]
        L["Who must request?<br/>Look it up by<br/>payer and service"]
        SO["Submit, for example<br/>imaging at UnitedHealthcare"]
    end
    subgraph SL["Supplier, lab or center staff"]
        SS["Submit, for example<br/>Medicare DME and<br/>scheduled ambulance"]
        CF["Confirm the PA,<br/>then perform<br/>or deliver"]
    end
    subgraph PY["Payer reviewer or benefit manager"]
        R{"Review and decide;<br/>the decision goes<br/>to the requester"}
    end
    O --> L --> S
    S --> SO --> R
    S --> SS --> R
    R --> CF
    classDef person fill:#C5DD6F,color:#231F20,stroke:#C5DD6F
    classDef payer fill:#0072B4,color:#fff,stroke:#0072B4
    class S,CF person
    class R payer
```

- The ordering clinician is not the organization that performs and bills: an outside lab or genetic test, a freestanding imaging center, DME, or scheduled non-emergency ambulance.
- Who submits differs: the supplier for Medicare DME [DM 57], ambulance suppliers under Medicare's ambulance program [DM 8], the ordering office for UnitedHealthcare imaging, where the center must confirm PA before the scan [DM 56]. Many genetic tests have no clear public rule (open questions 6 and 12).
- Some plans hand lab and imaging review to benefit managers [DM 19][DM 20]. UnitedHealthcare requires labs to register their tests in its genetic test registry [DM 18].
- Home health started from the community, without a hospital stay, sits here: under the Review Choice Demonstration the agency chooses pre-claim or postpayment review [DM 13].
- Main pain: key evidence for genetic tests, such as a three-generation pedigree, usually sits in notes ([PD] section 4.4), and the performing organization needs an approval it did not request (KANINI analysis).

### Path 4: Pharmacy-benefit drugs

```mermaid
flowchart LR
    subgraph PR["Prescriber and office staff"]
        RX["Prescribes; checks<br/>formulary and<br/>benefit rules"]
        PA["Start PA: SCRIPT ePA,<br/>web ePA portal,<br/>phone or fax"]
        S["Prescriber signs"]
        AP["Appeal"]
    end
    subgraph PH["Pharmacist"]
        RJ["Claim rejects:<br/>code 75, PA required"]
        FL["Fills"]
    end
    subgraph PY["Payer or PBM reviewer"]
        R{"Approve, deny or<br/>ask for more<br/>information"}
    end
    RX --> RJ --> PA
    RX -- "ePA at prescribing" --> PA
    PA --> S --> R
    R -- Approved --> FL
    R -- "More information" --> PA
    R -- Denied --> AP
    classDef person fill:#C5DD6F,color:#231F20,stroke:#C5DD6F
    classDef payer fill:#0072B4,color:#fff,stroke:#0072B4
    class S,AP person
    class R payer
```

- A drug filled at a retail or mail pharmacy, reviewed by the plan or its pharmacy benefit manager (PBM). In NCPDP SCRIPT the prescriber prepares and submits the request and the payer decides; the appeal also runs in SCRIPT [DM 66]. In one CMS program, a rejected claim tells the pharmacy to start PA with the prescriber by ePA or fax [DM 65].
- Part D has required ePA support since 2022 (partly verified) [DM 29].
- CMS-0057-F excludes all drugs [DM 1]. CMS-0062-P proposes SCRIPT for pharmacy-benefit drugs from 1 October 2027; it is still proposed [DM 4][DM 54].
- Main pains: only 24% of physicians say their EHR offers drug ePA, and 27% say the drug PA information in it is "rarely or never accurate" [DM 15].

### Path 5: Elective inpatient admission with concurrent review

```mermaid
flowchart LR
    subgraph PH["Admitting physician"]
        PL["Decides on admission;<br/>Medicare Advantage plans<br/>should defer to this"]
        PP["Peer-to-peer,<br/>then appeal"]
    end
    subgraph OS["Physician office staff"]
        RQ["Request PA<br/>before admission"]
    end
    subgraph HS["Hospital staff"]
        NT["Confirm the PA;<br/>notify at admission:<br/>24 hours (UnitedHealthcare),<br/>2 business days (Aetna)"]
        CU["Clinical updates on<br/>dates the plan sets:<br/>phone, fax, e-mail<br/>or on site"]
        UR["The hospital's own<br/>utilization review,<br/>for Medicare and<br/>Medicaid patients"]
    end
    subgraph PY["Payer reviewer"]
        R1{"Decide on admission;<br/>Medicare Advantage:<br/>two-midnight benchmark"}
        R2{"Continued-stay<br/>decision"}
    end
    PL --> RQ --> R1 --> NT --> CU --> R2
    R2 -- "Next review date" --> CU
    R2 -- Denied --> PP
    NT -.-> UR
    classDef person fill:#C5DD6F,color:#231F20,stroke:#C5DD6F
    classDef payer fill:#0072B4,color:#fff,stroke:#0072B4
    class PL,PP person
    class R1,R2 payer
```

- Three clocks: PA before admission, notice at admission, and review during the stay. Aetna lists "Inpatient stays (except hospice)" [DM 17]; Original Medicare has no PA for admission (inferred from the CMS program list) [DM 5].
- After notice, UnitedHealthcare decides within 1 business day of complete clinical information [DM 25]. Late notice reduces payment under some contracts [DM 24].
- Medicare Advantage plans must follow the inpatient admission criteria in 42 CFR 412.3 [DM 22]. From 2026 they may reopen an approved admission only for obvious error or fraud, and decisions during a stay can be appealed [DM 23]. An approval made before or during the stay cannot later be denied for lack of medical necessity [DM 71].
- At one Medicaid managed care plan, the next review date never passes the expected discharge date [DM 68][DM 81]. Original Medicare: no payer concurrent review was found; the hospital runs its own utilization review through a committee of two or more practitioners [DM 63].
- Observation is an outpatient status, not an admission. Medicare patients get the MOON notice when observation runs more than 24 hours, no later than 36 hours after it starts [DM 73][DM 74].
- An outpatient case that ends in an admission follows path 2 up to the procedure and this path afterwards; payers treat it as an admission that needs notice [DM 76][DM 77][DM 78].

### Path 6: Post-acute transition

```mermaid
flowchart LR
    subgraph PH["Physician"]
        CH["Chooses the setting:<br/>nursing facility, rehab,<br/>long-term care hospital<br/>or home health"]
    end
    subgraph CM["Case manager"]
        DP["Plans the discharge<br/>early, to avoid delay"]
        CK["Check: does this<br/>payer need PA<br/>for this setting?"]
        SB["Submit PA:<br/>the hospital, or the<br/>receiving facility,<br/>by payer"]
        AL["Appeal or<br/>another setting"]
    end
    subgraph RF["Receiving facility"]
        AC["Accepts<br/>the patient"]
    end
    subgraph PY["Payer reviewer"]
        R{"Review and decide,<br/>while the patient<br/>waits in hospital"}
    end
    CH --> DP --> CK --> SB --> R
    R -- Approved --> AC
    R -- Denied --> AL
    classDef person fill:#C5DD6F,color:#231F20,stroke:#C5DD6F
    classDef payer fill:#0072B4,color:#fff,stroke:#0072B4
    class CH,AL person
    class R payer
```

- Original Medicare: no PA for skilled nursing facility or long-term care hospital stays; rehab facilities and home health use pre-claim review in listed states [DM 12][DM 13]. Medicare Advantage plans may require PA, for example UnitedHealthcare in certain plans [DM 27].
- Who submits depends on the payer: at UnitedHealthcare Medicare Advantage, the discharging hospital or the nursing facility, through its post-acute vendor's portal [DM 85]; in two state programs, the nursing facility [DM 83][DM 84].
- If the physician orders a setting and the patient meets Medicare criteria, a Medicare Advantage plan cannot deny admission to it or redirect the care to another setting. A length-of-stay prediction alone must not end post-acute services [DM 22]. New enrollees get a 90-day transition period [DM 21].
- In an OIG review of 19 Medicare Advantage plans, 12% of skilled nursing facility admission requests were denied in June 2024; 18% of denials were appealed, and 95% of those were overturned. Requests from nursing home residents were denied 40% of the time, against 11% for other enrollees [DM 55].
- Long-term custodial care paid by Medicaid is not this path: the state sets the level of care [DM 82].

---

## 7. Gather: where payers differ most

The same service needs different documents for different payers ([PD] section 1).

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
| Original Medicare | No. The NCD covers IV iron for dialysis patients on an ESA [PD 17] | None | None stated | No LCD for this code was verified [PD 17] |
| UHC Medicare Advantage | Yes, for non-preferred irons; approval lasts 12 months [PD 18] | At least 3 weeks of two preferred IV irons with minimal response, or intolerance or a contraindication to two, or continuing therapy from the past 365 days [PD 18] | Not stated in the step policy | A paid claim in the past 365 days counts as current therapy [PD 18] |
| UHC commercial | Yes [PD 19] | Oral iron fails first; then lab results, taken 4 to 12 weeks after the last dose, showing two IV irons failed [PD 19] | Iron deficiency: ferritin under 30 ng/mL or TSAT under 20%, with other limits for kidney disease and heart failure [PD 19] | Prescriber attests the drug "would be expected to be superior" [PD 19] |
| Cigna commercial | Yes [PD 20] | For the indication "IDA, Other": oral iron tried and, per the prescriber, ineffective or not tolerated; no IV step [PD 20] | None in the criteria | Kidney disease: prescribed by or with a nephrologist or hematologist [PD 20] |
| CareSource Ohio Medicaid | Yes; 3 months, then 6 more on reauthorization [PD 51] | 30 days of oral iron with inadequate response, intolerance, or a reason it is not appropriate; then one preferred IV iron (Ferrlecit, Infed or Venofer) [PD 51] | In the last 30 days: hemoglobin under 13 g/dL (men) or 12 g/dL (women), other limits in pregnancy and for children; and ferritin under 100 ng/mL or TSAT under 20% [PD 51] | Prescribed by or with one of six named specialties. Reauthorization: notes or labs must show improvement [PD 51] |

**Even inside one payer the lists differ.** Original Medicare needs no PA for the anemia drug for kidney disease (ESA) in a patient not on dialysis, but the medical record must hold a set list, and each Medicare contractor writes its own.

```mermaid
flowchart LR
    O(["One order: ESA,<br/>patient not on dialysis,<br/>Original Medicare: no PA"]) --> PA["Palmetto GBA<br/>(Tennessee)<br/>Weight, dose per kg, route<br/>Most recent blood pressure<br/>Pretreatment Hb or HCT<br/>Iron labs; to continue:<br/>TSAT at least 20% and<br/>ferritin above 100 ng/mL<br/>Other causes of anemia ruled out"]
    O --> CG["CGS<br/>(Ohio and Kentucky)<br/>Weight, units per kg<br/>Hb or HCT<br/>Adequate iron stores,<br/>no test or level named"]
    classDef payer fill:#0072B4,color:#fff,stroke:#0072B4
    class PA,CG payer
```

| Record item | Palmetto GBA (Tennessee) | CGS (Ohio and Kentucky) |
| :-- | :-- | :-- |
| Weight and dose | Weight in kilograms, units per kilogram; dose and route documented [PD 21][PD 49] | Weight in kilograms, units per kilogram [PD 50] |
| Blood pressure | The most recent reading, showing reasonable control [PD 49] | Not listed |
| Hemoglobin or hematocrit | Result before treatment, with its date [PD 21][PD 49] | Listed [PD 50] |
| Iron | Iron labs before treatment. To continue: TSAT at least 20% and ferritin above 100 ng/mL [PD 21] | "Adequate iron stores", with no test or level named [PD 50] |
| Other causes of anemia | Assessment ruling them out [PD 49] | Not listed |
| Doses above the usual | Justification [PD 21] | Justification [PD 50] |
| On the claim | Most recent HCT or Hb (value code 48 or 49, or loop 2400 MEA); claims without it are returned [PD 49] | The same reporting [PD 50] |

**Where the evidence sits.** Some evidence is structured and easy to find (labs, drug records). Some sits in notes (a failed trial, a family history, a graded exam) and needs a person to read it (KANINI analysis, [PD] section 4.5).

---

## 8. Emergency care

The common statement that emergencies need no PA is correct at its core but too broad.

| Payer type | Rule | Source |
| :-- | :-- | :-- |
| All, as a hospital duty (EMTALA) | The hospital may not seek authorization for screening or stabilization until screening is done and stabilizing treatment has started. It may ask about insurance at registration if that causes no delay | [DM 30][DM 31] |
| Medicare Advantage | The plan pays regardless of prior authorization, using the prudent layperson test, regardless of final diagnosis | [DM 33][DM 34] |
| Medicaid managed care | Coverage without regard to prior authorization. The plan may not refuse to cover emergency services because notice was not given within 10 calendar days | [DM 36][DM 37] |
| Private plans, including grandfathered plans | No PA, even out of network | [DM 40][DM 41][DM 42] |
| Original Medicare | No PA program covers emergency services | [DM 5][DM 11] |

Emergency services include inpatient care needed to stabilize the patient: Medicare Advantage covers inpatient and outpatient services needed to stabilize, and private plan rules cover stabilizing care in any department of the hospital. The treating physician decides when the patient is stable, and that decision binds the plan [DM 34][DM 37][DM 41].

| What still applies | Detail | Source |
| :-- | :-- | :-- |
| Contact with the plan | Once screening is done and stabilizing treatment has started, the hospital may seek authorization from the plan, as long as care is not delayed | [DM 32] |
| Notice of admission | Notice is not PA. UnitedHealthcare: within 24 hours, or the next business day, from when coverage is known, with no payment cut for an emergency delay. Aetna: within two business days for admissions through the emergency department | [DM 25][DM 38][DM 48] |
| Post-stabilization care: Medicare Advantage and Medicaid managed care | Pre-approval applies. The plan pays for care that keeps the patient stable if it does not answer within 1 hour, cannot be reached, or disagrees with the treating physician with no plan physician available. The duty ends at takeover by a plan physician, transfer, agreement or discharge | [DM 34][DM 37] |
| Post-stabilization care: private plans | Out-of-network care stays emergency care, with no PA, until the patient can travel by non-emergency transport, notice and consent are given, and the patient can consent. Notice and consent never apply to unforeseen urgent needs | [DM 41][DM 43] |
| Later and unrelated care | Elective follow-up after discharge and non-emergency transport follow normal PA rules | [DM 35] |
| Review after the claim | Plans may review claims afterwards under the prudent layperson test, but not by diagnosis lists or codes alone | [DM 37][DM 41] |

**"Urgent" means two different things.** An expedited ("urgent") PA request is a service that still needs PA, decided within 72 hours for Medicare Advantage, Medicaid managed care and employer plans [DM 45][DM 46][DM 47]. Medicare Advantage "urgently needed services" need no PA, but are defined by circumstance: the member is out of the service area, or the network is temporarily unavailable. A visit to an in-network urgent care center inside the plan's area is not one by that fact alone [DM 34].

---

## 9. What changes and when

```mermaid
flowchart LR
    Y26["2026<br/>ePA payers must answer in<br/>72 hours urgent, 7 days standard,<br/>and give a specific denial reason<br/>(not exchange plans for the clocks)"] --> Y27["1 January 2027<br/>ePA payers must offer<br/>a FHIR PA API.<br/>The ePA measure is optional,<br/>with bonus points"]
    Y27 --> Y27a["1 July 2027<br/>Original Medicare's outpatient<br/>PA list adds eight<br/>botulinum toxin codes"]
    Y27a --> Y27b["1 October 2027 (proposed)<br/>Drugs given by a provider:<br/>FHIR PA API.<br/>Pharmacy drugs: NCPDP SCRIPT"]
    Y27b --> Y28["2028<br/>The ePA measure becomes<br/>mandatory for hospitals<br/>and clinicians"]
    classDef prop fill:#C5DD6F,color:#231F20,stroke:#C5DD6F
    class Y27b prop
```

The green box is a proposal, not yet a rule. CMS-0057-F does not cover drugs [DM 1]. Exchange plan issuers are exempt from the 2026 decision clocks. Medicaid and CHIP managed care apply the clocks from the first rating period on or after 1 January 2026, and the API from the first rating period on or after 1 January 2027; exchange plans apply the API from the first plan year on or after 1 January 2027 [E2E 66]. Sources: 2026 and 2027 [DM 2]; the outpatient list [DM 51]; drugs, a proposed rule only (CMS-0062-P) [DM 4][DM 54]; the ePA measure [E2E 15].

| | Medical services today | From 1 January 2027, ePA payers |
| :-- | :-- | :-- |
| Is PA needed? | Staff check lists, portals or phone | The payer's service answers in the EHR (CRD) [DM 88] |
| What to send | Staff collect each payer's documents by hand | The payer sends its documentation questions (DTR) [DM 88] |
| How it is sent | Portal, fax, phone or X12 278 | Through the FHIR PA API (PAS) [DM 88] |

CMS requires the FHIR PA API and lists the CRD, DTR and PAS guides as recommended, not required [DM 88].

---

## 10. Open questions for the expert

Public sources do not fully answer these:

1. In a hospital, how is PA work split between scheduling or patient access, utilization review, case management and physician office staff? Does it differ for elective admissions and admissions from the emergency department?
2. Who sends the admission notice, and who handles the clinical updates during a stay? How often do payers ask for updates?
3. Which criteria do hospital review teams and payers use for inpatient versus observation status, and how are disputes handled?
4. For post-acute moves, does the hospital case manager or the receiving facility submit the PA, and how long do patients wait in hospital for a decision?
5. For surgery center cases, does the surgeon's office or the center submit the PA?
6. For genetic tests, does the ordering clinician or the performing lab submit, and how is it coordinated?
7. Which genetic and molecular tests most often need PA in practice?
8. For drugs given in a clinic, who checks medical versus pharmacy benefit, and who submits?
9. Do specialty hospitals follow any PA practices that differ from general acute hospitals?
10. How widely does each hospital department use payer portals, X12 278 and fax today?
11. For post-stabilization requests to Medicare Advantage and Medicaid plans, how do hospitals record the time of the request so the 1-hour rule can be shown later?
12. For imaging at a freestanding center, and for lab tests, who must get the PA at payers other than UnitedHealthcare: the ordering clinician or the performing organization?

---

## 11. Source documents

| Document | Covers |
| :-- | :-- |
| `PA_DECISION_MAP.md` [DM] | PA by care setting: the six paths, who does the work, routes and channels, emergency rules, with sources |
| `PA_END_TO_END.md` [E2E] | PA by kind of payer: regulations, standards and dates, with sources |
| `PAYER_DOCUMENTATION.md` [PD] | The documents each payer asks for, with worked examples and sources |

Prepared by NANDHU S K
