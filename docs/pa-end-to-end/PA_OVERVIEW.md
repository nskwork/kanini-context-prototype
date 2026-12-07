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
- [11. Where to read more](#11-where-to-read-more)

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

```mermaid
flowchart LR
    C["1. Check<br/>Is PA needed?"] --> G["2. Gather<br/>Collect the payer's<br/>documents"]
    G --> S["3. Submit<br/>Send the request"]
    S --> R{"4. Response"}
    R -- Approved --> OK(["Give the service"])
    R -- "More information" --> G
    R -- Denied --> F["5. Follow-up<br/>Peer-to-peer talk,<br/>then appeal"]
    classDef payer fill:#0072B4,color:#fff,stroke:#0072B4
    class R payer
```

| Step | What happens today | Who does it today |
| :-- | :-- | :-- |
| 1. Check | Staff look up the payer's lists, portal or phone line to see if PA is needed [DM 15] | Office or hospital staff |
| 2. Gather | Staff collect the notes, labs and answers this payer wants; the clinician completes and signs the clinical answers ([DM] section 1.3) | Staff, then the clinician signs |
| 3. Submit | Portal, fax, phone or X12 278; esMD for Original Medicare's listed services [DM 1][DM 6] | Staff |
| 4. Response | Approved, denied, or more information needed. A payer reviewer decides | The payer |
| 5. Follow-up | Watch deadlines, answer requests, peer-to-peer talk, appeal | Staff and the clinician |

The payer's answer can also be pended or partly approved ([E2E] Part 2).

---

## 3. Who pays: the three routes

```mermaid
flowchart TD
    Q{"Who pays?"} --> A["Medicare Advantage,<br/>Medicaid and CHIP,<br/>exchange plans"]
    Q --> B["Employer and<br/>commercial plans"]
    Q --> C["Original Medicare"]
    A --> RA["Route: ePA payers<br/>Decisions in 72 hours or 7 days<br/>(exchange plans exempt)<br/>FHIR PA API from 1 January 2027"]
    B --> RB["Route: private payers<br/>Each payer's own lists and portals<br/>Clocks set by ERISA and state law"]
    C --> RC["Route: Original Medicare<br/>PA only for listed services<br/>Sent by esMD to the contractor"]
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
    S(["Order, booking or arrival"]) --> E{"Emergency?"}
    E -- Yes --> P1["Path 1<br/>Emergency"]
    E -- No --> D{"A drug filled<br/>at a pharmacy?"}
    D -- Yes --> P4["Path 4<br/>Pharmacy drug"]
    D -- No --> O{"Ordered by one organization,<br/>done by another?"}
    O -- Yes --> P3["Path 3<br/>Split ownership"]
    O -- No --> I{"A hospital stay?"}
    I -- No --> P2["Path 2<br/>Scheduled outpatient"]
    I -- "Yes, planned" --> P5["Path 5<br/>Inpatient stay"]
    I -- "Yes, and moving to<br/>post-acute care" --> P6["Path 6<br/>Post-acute move"]
    classDef path fill:#0072B4,color:#fff,stroke:#0072B4
    class P1,P2,P3,P4,P5,P6 path
```

The diagram simplifies the order of the questions; the full flow is in [DM] section 1.2.

| Path | Examples | When PA happens | Main pain |
| :-- | :-- | :-- | :-- |
| **1. Emergency** | Emergency department visit; admission from it | Never for screening and stabilizing. After that: notice of admission, and approval of post-stabilization care for some payers | Notice deadlines and post-stabilization rules differ by payer [DM 24][DM 34][DM 37] |
| **2. Scheduled outpatient** | A procedure in an office, hospital outpatient department or surgery center; an infused drug; therapy | At order entry or scheduling | Hard to know if PA is needed: 63% of physicians say so for drugs, 62% for services [DM 15] |
| **3. Split ownership** | Outside lab or genetic test; freestanding imaging; DME; scheduled ambulance | At ordering, or by the supplier before delivery | Unclear who submits: the supplier for Medicare DME, the ordering office for some imaging [DM 56][DM 57] |
| **4. Pharmacy drug** | A drug filled at a retail or mail pharmacy | At prescribing, or when the pharmacy claim is rejected | Only 24% of physicians say their EHR offers drug ePA [DM 15] |
| **5. Inpatient stay** | A planned surgery with a hospital stay | Before admission, at admission (notice), and during the stay (review) | PA and notice run on different clocks; late notice can cut payment [DM 24] |
| **6. Post-acute move** | Hospital to a nursing facility, rehab, long-term care hospital or home health | During discharge planning | The patient waits in hospital for the decision. In an OIG review of 19 Medicare Advantage plans, 95% of appealed nursing facility denials were overturned [DM 55] |

---

## 5. How a case is placed

Three questions place any case. The answers combine; they do not compete.

| Question | It decides | Example |
| :-- | :-- | :-- |
| Where is the care, and what is it? | The **path**: the order of the steps and who does them | An infused drug in a hospital outpatient department is path 2 |
| Who pays? | The **route**: the channel and the clock | A Medicare Advantage plan is an ePA payer: 7 days standard, FHIR PA API from 2027 |
| What is the service, and which plan? | The **documents** to gather | IV iron: one plan wants two preferred irons tried first, another wants lab results (section 7) |

Cases that are often placed wrongly ([DM] sections 1.5 and 4):

- An outpatient procedure that ends in an admission starts on path 2 and moves to path 5.
- Imaging at a freestanding center is path 3; imaging in the clinic's own department is path 2.
- Observation is an outpatient status, not an admission; it becomes path 5 only if the patient is admitted.
- Long-term nursing home care paid by Medicaid is not a hospital PA path; the state sets the level of care.
- A specialty hospital is not its own path; it follows path 2 or 5 by service.

---

## 6. The six paths in detail

Green boxes are decisions or signatures by a person; blue boxes are the payer.

**Path 1: Emergency** [DM 31][DM 34][DM 37][DM 24]

```mermaid
flowchart LR
    A(["Arrives at the<br/>emergency department"]) --> B["Screen and stabilize:<br/>no PA"]
    B --> C{"Admitted?"}
    C -- No --> D["Later care follows<br/>normal PA rules"]
    C -- Yes --> E["Notify the plan"]
    E --> PS{"Medicare Advantage or<br/>Medicaid managed care?"}
    PS -- Yes --> F["Ask approval for<br/>post-stabilization care:<br/>1-hour answer"]
    PS -- No --> G["Continued-stay review"]
    F --> G
    classDef payer fill:#0072B4,color:#fff,stroke:#0072B4
    class G payer
```

**Path 2: Scheduled outpatient** [DM 1][DM 15][DM 56]

```mermaid
flowchart LR
    A(["Order or booking"]) --> B["Check:<br/>is PA needed?"]
    B --> C["Gather this<br/>payer's documents"]
    C --> D["Clinician signs"]
    D --> E["Submit"]
    E --> F{"Payer decides"}
    F --> G["Hospital or center confirms<br/>PA before the service"]
    classDef person fill:#C5DD6F,color:#231F20,stroke:#C5DD6F
    classDef payer fill:#0072B4,color:#fff,stroke:#0072B4
    class D person
    class F payer
```

**Path 3: Split ownership** [DM 8][DM 56][DM 57]

```mermaid
flowchart LR
    A(["Clinician orders<br/>a test, scan or equipment"]) --> B{"Who requests?"}
    B -- "Ordering office<br/>(for example some imaging)" --> C["Submit"]
    B -- "Supplier<br/>(for example Medicare DME, ambulance)" --> C
    C --> D{"Payer decides"}
    D --> E["The lab, center or supplier<br/>confirms PA before the service"]
    classDef payer fill:#0072B4,color:#fff,stroke:#0072B4
    class D payer
```

**Path 4: Pharmacy drug** [DM 65][DM 66]

```mermaid
flowchart LR
    A(["Prescription"]) --> B["At prescribing, or when<br/>the pharmacy claim is<br/>rejected (code 75)"]
    B --> C["Prescriber sends ePA<br/>(NCPDP SCRIPT), or by<br/>portal, phone or fax"]
    C --> D{"Payer decides"}
    D --> E["Pharmacy fills"]
    classDef payer fill:#0072B4,color:#fff,stroke:#0072B4
    class D payer
```

**Path 5: Inpatient stay** [DM 24][DM 48][DM 63][DM 81]

```mermaid
flowchart LR
    A(["Planned surgery<br/>with a stay"]) --> B["PA before admission"]
    B --> C["Notify at admission:<br/>24 hours at one payer,<br/>2 business days at another"]
    C --> D["Continued-stay review:<br/>clinical updates<br/>when the plan asks"]
    D --> E(["Discharge"])
    classDef payer fill:#0072B4,color:#fff,stroke:#0072B4
    class D payer
```

**Path 6: Post-acute move** [DM 55][DM 64][DM 83][DM 85]

```mermaid
flowchart LR
    A(["Inpatient stay"]) --> B["Physician picks the setting;<br/>case manager plans discharge"]
    B --> C["Hospital or receiving facility<br/>requests PA, by payer"]
    C --> D{"Payer decides,<br/>while the patient<br/>waits in hospital"}
    D -- Approved --> E(["Move to nursing facility, rehab,<br/>long-term care hospital or home health"])
    D -- Denied --> F["Appeal"]
    classDef person fill:#C5DD6F,color:#231F20,stroke:#C5DD6F
    classDef payer fill:#0072B4,color:#fff,stroke:#0072B4
    class B person
    class D payer
```

---

## 7. Gather: where payers differ most

The same service needs different documents for different payers ([PD] section 1).

```mermaid
flowchart LR
    O(["One order:<br/>IV iron, Injectafer"]) --> M["Original Medicare:<br/>no PA"]
    O --> U["UHC Medicare Advantage:<br/>two preferred irons tried first"]
    O --> UC["UHC commercial:<br/>oral iron, then labs after<br/>two IV irons"]
    O --> CI["Cigna commercial:<br/>oral iron tried, per the prescriber"]
    O --> CS["CareSource Ohio Medicaid:<br/>labs in the last 30 days,<br/>oral iron, one preferred iron"]
    classDef payer fill:#0072B4,color:#fff,stroke:#0072B4
    class M,U,UC,CI,CS payer
```

| Payer | PA needed? | What must be tried first | Labs |
| :-- | :-- | :-- | :-- |
| Original Medicare | No [PD 17] | None | None stated |
| UHC Medicare Advantage | Yes, for non-preferred irons [PD 18] | At least 3 weeks of two preferred IV irons, or intolerance to two [PD 18] | Not stated |
| UHC commercial | Yes [PD 19] | Oral iron, then two IV irons with lab results showing failure [PD 19] | Ferritin under 30 or TSAT under 20% [PD 19] |
| Cigna commercial | Yes [PD 20] | Oral iron tried and, per the prescriber, ineffective or not tolerated [PD 20] | None |
| CareSource Ohio Medicaid | Yes [PD 51] | 30 days of oral iron (or a reason it is not suitable), then one preferred IV iron [PD 51] | Hemoglobin under 13 (men) or 12 (women), and ferritin under 100 or TSAT under 20%, in the last 30 days [PD 51] |

**Even inside one payer the lists differ.** Original Medicare needs no PA for the anemia drug for kidney disease (ESA), but the medical record must hold a set list, and each Medicare contractor writes its own. The contractor for Tennessee asks for blood pressure and names iron levels for continuing treatment; the contractor for Ohio and Kentucky asks for "adequate iron stores" with no number [PD 21][PD 49][PD 50].

**Where the evidence sits.** Some evidence is structured and easy to find (labs, drug records). Some sits in notes (a failed trial, a family history, a graded exam) and needs a person to read it ([PD] section 4.5, KANINI analysis).

---

## 8. Emergency care

The common statement that emergencies need no PA is correct at its core but too broad ([DM] section 7).

| | |
| :-- | :-- |
| **True** | No payer type may require PA for emergency screening and stabilization, including inpatient care needed to stabilize [DM 31][DM 34][DM 37][DM 41] |
| **Still applies** | Notice of admission; approval of post-stabilization care in Medicare Advantage and Medicaid managed care (1-hour rule); normal PA for later care [DM 24][DM 34][DM 37] |
| **Not the same thing** | An "urgent" PA request is a service that still needs PA, decided faster: 72 hours for Medicare Advantage, Medicaid managed care and employer plans [DM 45][DM 46][DM 47] |

---

## 9. What changes and when

```mermaid
flowchart LR
    Y26["2026<br/>ePA payers must answer in<br/>72 hours urgent, 7 days standard,<br/>and give a specific denial reason"] --> Y27["1 January 2027<br/>ePA payers must offer<br/>a FHIR PA API"]
    Y27 --> Y27b["1 October 2027 (proposed)<br/>FHIR PA API for drugs<br/>given by a provider"]
    Y27b --> Y28["2028<br/>The ePA measure becomes<br/>mandatory for hospitals<br/>and clinicians"]
    classDef prop fill:#C5DD6F,color:#231F20,stroke:#C5DD6F
    class Y27b prop
```

The green box is a proposal, not yet a rule. Exchange plan issuers are exempt from the 2026 decision clocks, and the denial-reason rule does not cover drugs. For Medicaid and CHIP managed care and exchange plans, the API date applies from the first rating period or plan year on or after 1 January 2027 [E2E 66]. Sources: 2026 and 2027 [DM 2]; drugs, a proposed rule only (CMS-0062-P) [DM 4]; the ePA measure, optional with bonus points in 2027 and mandatory from 2028 [E2E 15].

| | Medical services today | From 1 January 2027, ePA payers |
| :-- | :-- | :-- |
| Is PA needed? | Staff check lists, portals or phone | The payer's service answers in the EHR (CRD) [DM 88] |
| What to send | Staff collect each payer's documents by hand | The payer sends its documentation questions (DTR) [DM 88] |
| How it is sent | Portal, fax, phone or X12 278 | Through the FHIR PA API (PAS) [DM 88] |

CMS requires the FHIR PA API and lists the CRD, DTR and PAS guides as recommended, not required [DM 88].

---

## 10. Open questions for the expert

Public sources do not answer these. Numbering follows [DM] section 8, which lists all twelve:

1. **(Q1)** In a hospital, how is PA work split between scheduling or patient access, utilization review, case management and physician office staff?
2. **(Q2)** Who sends the admission notice, and who handles the clinical updates during a stay?
3. **(Q4)** For post-acute moves, does the hospital case manager or the receiving facility submit the PA, and how long do patients wait for a decision?
4. **(Q5, Q6)** For surgery center cases, does the surgeon's office or the center submit? For genetic tests, the ordering clinician or the lab?
5. **(Q8)** For drugs given in a clinic, who checks medical or pharmacy benefit, and who submits?
6. **(Q10)** How widely does each hospital department use payer portals, X12 278 and fax today?

---

## 11. Where to read more

| For | Read |
| :-- | :-- |
| Each path in detail, with swimlanes and who does what | `PA_DECISION_MAP.md`, section 2 |
| Routes, channels and clocks in detail | `PA_DECISION_MAP.md`, section 5; `PA_END_TO_END.md`, Part 1 |
| Why payers ask for different documents, with worked examples | `PAYER_DOCUMENTATION.md` |
| The decision map as slides | `PA_PATH_MAP.pptx` |
| The decision map as an interactive page | `dashboard/index.html` |

Prepared by NANDHU S K
