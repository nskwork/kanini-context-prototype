# Proposal notes (for later, not for the current-state review)

Not shared yet. This file holds every proposal that was taken out of the current-state documents on 4 December 2026, so that nothing from the research is lost. The text below is moved unchanged; only heading levels are shifted so it nests under the part headings.

- Part A comes from `PA_DECISION_MAP.md`. Its source numbers refer to the source list in `PA_DECISION_MAP.md`, which keeps its numbering.
- Part B comes from `PAYER_DOCUMENTATION.md`. Its source numbers refer to the source list in `PAYER_DOCUMENTATION.md`, which keeps its numbering. [registry] refers to `kanini_context/db/registry.sql` and `kanini_context/db/schema.sql`.
- Section numbers and cross-references inside the moved text are as they were before the move.

The decks keep the same split: the proposal version of the path map deck is the commit before this change on branch `pa-end-to-end` (`build_path_map.js`, commit 002c081).

## Contents

- [A.1 The hub, with agents (was PA_DECISION_MAP.md section 1.2)](#a1-the-hub-with-agents-was-padecisionmapmd-section-12)
- [A.2 The six paths table with agent columns (was section 1.3)](#a2-the-six-paths-table-with-agent-columns-was-section-13)
- [A.3 The path cards with agent lanes and agent columns (was section 2)](#a3-the-path-cards-with-agent-lanes-and-agent-columns-was-section-2)
- [A.4 Channel adapters in the Submit agent (was part of section 4)](#a4-channel-adapters-in-the-submit-agent-was-part-of-section-4)
- [A.5 Sentence on the prototype's demo case (was the end of section 5)](#a5-sentence-on-the-prototypes-demo-case-was-the-end-of-section-5)
- [A.6 What this means for the rule store (was section 7)](#a6-what-this-means-for-the-rule-store-was-section-7)
- [B.1 Original title and scope line (PAYER_DOCUMENTATION.md)](#b1-original-title-and-scope-line-payerdocumentationmd)
- [B.2 What this means for the ingestion agent (was the end of section 3)](#b2-what-this-means-for-the-ingestion-agent-was-the-end-of-section-3)
- [B.3 Original heading of section 4.3](#b3-original-heading-of-section-43)
- [B.4 The rule store walk-through and the proposed gap fix (was the end of section 4.3)](#b4-the-rule-store-walk-through-and-the-proposed-gap-fix-was-the-end-of-section-43)
- [B.5 The documentation assembly agent design (was section 5)](#b5-the-documentation-assembly-agent-design-was-section-5)
- [B.6 For the Submit agent (was the end of section 6)](#b6-for-the-submit-agent-was-the-end-of-section-6)
- [B.7 Two sentences on the agent's use of denial codes (were in section 7.1)](#b7-two-sentences-on-the-agents-use-of-denial-codes-were-in-section-71)
- [B.8 How denial codes feed back (was section 7.3)](#b8-how-denial-codes-feed-back-was-section-73)
- [B.9 Assistant or person framework (was section 8)](#b9-assistant-or-person-framework-was-section-8)
- [B.10 Original SME question 8 (section 9)](#b10-original-sme-question-8-section-9)

---

## Part A: from PA_DECISION_MAP.md

### A.1 The hub, with agents (was PA_DECISION_MAP.md section 1.2)

#### 1.2 The hub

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

### A.2 The six paths table with agent columns (was section 1.3)

#### 1.3 The six paths in plain words

| Path | Example settings and services | When PA happens | Main pain points | Which agent helps | Where a person decides |
| :-- | :-- | :-- | :-- | :-- | :-- |
| [1. Emergency and post-stabilization](#21-path-1-emergency-and-post-stabilization) | Emergency department visit; admission from the emergency department | Never for screening and stabilization. After stabilizing treatment starts: notice of admission, and pre-approval of post-stabilization care for some payers | Notice deadlines differ by payer. Post-stabilization rules differ by payer type | Follow-up tracks the notice deadline and the 1-hour clock. No agent prompts for PA before stabilizing treatment has started | The treating physician decides when the patient is stable. Staff send the notice |
| [2. Scheduled outpatient, clinic and infusion](#22-path-2-scheduled-outpatient-clinic-and-infusion) | A procedure in the office, a hospital outpatient department or a surgery center; an infused drug; therapy | At order entry or at scheduling, before the service | Hard to know whether PA is needed. The same procedure can need PA in one setting and not another. Each payer wants different evidence for the same drug | Check and Gather says whether PA is needed and builds the evidence. Submit sends it by the payer's channel | The clinician signs the clinical answers. Staff approve before sending |
| [3. Split ownership](#23-path-3-split-ownership) | An outside lab or genetic test; a freestanding imaging center; equipment from a DME supplier; scheduled non-emergency ambulance | At order entry by the ordering clinician, or by the supplier before it delivers. The performing organization must know the PA is in place before the service | It is unclear who submits. Key evidence, such as family history, sits in notes | Check and Gather at the ordering side; a status check at the performing side before the service | The ordering clinician signs. The performing organization decides whether to go ahead |
| [4. Pharmacy-benefit drugs](#24-path-4-pharmacy-benefit-drugs) | A drug the patient fills at a retail or mail pharmacy | At prescribing, through e-prescribing | Few EHRs offer ePA for drugs. The PA information in the EHR is often wrong | Check and Gather confirms the benefit and the evidence; the request goes on the e-prescribing ePA standard | The prescriber signs |
| [5. Elective inpatient admission](#25-path-5-elective-inpatient-admission-with-concurrent-review) | A planned surgery with a hospital stay | Before admission, at admission (notice), and during the stay (concurrent review) | PA and notice run on different clocks. Late notice costs payment. Repeated clinical updates during the stay | Check and Gather before admission. Follow-up tracks notice and each review request, and drafts the clinical update | The admitting physician decides. Review staff approve each update. A person decides on appeals |
| [6. Post-acute transition](#26-path-6-post-acute-transition) | A move from the hospital to a skilled nursing facility, inpatient rehab, long-term care hospital or home health | At discharge planning, during the inpatient stay | The patient waits in the hospital for the decision. Medicare Advantage plans overturn almost all appealed nursing facility denials | Check and Gather pulls functional status and therapy notes. Follow-up tracks the decision against the discharge date | The physician chooses the setting. The case manager approves the package. A person decides on appeal |

### A.3 The path cards with agent lanes and agent columns (was section 2)

#### 2. Path cards

Every card has the same layout:
- when PA happens;
- a swimlane flowchart: agents on top, then the ordering clinician, PA staff, the performing organization where ownership is split, and the payer;
- the five steps as the spine;
- where a person decides;
- two or three numbered pain points.

In the flowcharts, blue boxes are agents and green boxes are decisions made by a person.

#### 2.1 Path 1: Emergency and post-stabilization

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

#### 2.2 Path 2: Scheduled outpatient, clinic and infusion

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

#### 2.3 Path 3: Split ownership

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

#### 2.4 Path 4: Pharmacy-benefit drugs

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

#### 2.5 Path 5: Elective inpatient admission with concurrent review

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

#### 2.6 Path 6: Post-acute transition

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

### A.4 Channel adapters in the Submit agent (was part of section 4)

| Channel adapter in the Submit agent | Used for |
| :-- | :-- |
| Da Vinci PAS (FHIR) | ePA payers once their API is live |
| X12 278 with X12 275 attachments | Payers reached through a clearinghouse |
| esMD | Original Medicare's listed programs |
| Portal package | Staff submit by hand; the agent never automates a portal against its terms (phase 1, Part 6) |
| Fax packet | Payers with no electronic channel |
| NCPDP SCRIPT | Pharmacy-benefit drugs (path 4) |

Drugs are outside CMS-0057-F on every route [1]. The package each adapter sends is described in PAYER_DOCUMENTATION.md, section 6.

### A.5 Sentence on the prototype's demo case (was the end of section 5)

The prototype's demo case, ESAs and IV iron, is a medical-benefit case.

### A.6 What this means for the rule store (was section 7)

#### 7. What this means for the rule store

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

## Part B: from PAYER_DOCUMENTATION.md

### B.1 Original title and scope line (PAYER_DOCUMENTATION.md)

Original title: "Payer documentation: why it differs, and an agent that assembles it"

Original scope line:

This document extends phase 1 (`PA_END_TO_END.md`) and sits beside `PA_DECISION_MAP.md`. It covers the Gather step: for one order and one payer, what evidence the payer wants, where that evidence sits in the chart, and how it reaches the Submit agent.

### B.2 What this means for the ingestion agent (was the end of section 3)

**What this means for the ingestion agent.** Policy documents go in, draft rules come out, and a person approves every rule before use. Public policies and checklists can feed that pipeline. Licensed criteria, and guidelines whose terms bar AI use, cannot. For those, a person writes the rule by hand from the client's licensed copy, or the rule store records only that PA is required and leaves the criteria to staff.

### B.3 Original heading of section 4.3

#### 4.3 Drug, medical benefit: IV iron, Injectafer (HCPCS J1439), with the rule store in use

### B.4 The rule store walk-through and the proposed gap fix (was the end of section 4.3)

**The rule store already holds the UnitedHealthcare MA rule.** The prototype rule `kc:rule/J1439/uhc-step-therapy` (in `kanini_context/rules/uhc-ma-partb-step-therapy.json`) is a `documentation_requirement`:
- **Scope:** `medicare_advantage` and `uhc`, with the condition `dialysis_status = none`.
- **One group with `logic: any`.** Any one of three items satisfies it:
  - `KCDE|iv-iron-preferred-trials`;
  - `KCDE|iv-iron-preferred-intolerance`;
  - `KCDE|iv-iron-continuation-365d`.
- **Value type:** all three items are `attachment`.
- **Source text:** the payer's quote, page and section are stored with the rule, and a named person approved it.

**A synthetic walk-through.** A Medicare Advantage member with CKD, not on dialysis, has an order for Injectafer.
1. The assembly agent resolves rules for HCPCS J1439 with the member's coverage and the fact `dialysis_status = none`. It gets the rule above.
2. It searches medication administration records for the four preferred IV irons. It finds two courses, each longer than 3 weeks, with dates.
3. It checks for an Injectafer claim or administration in the past 365 days and finds none.
4. It marks `iv-iron-preferred-trials` as "evidence found, needs review". It attaches the two administration summaries and the progress note that records "minimal clinical response".
5. Staff confirm the note says what the agent says it says. The clinician signs.

If the same member were on a UnitedHealthcare commercial plan, the agent would resolve a different rule: post-infusion ferritin or TSAT values in a 4 to 12 week window, plus an attestation. If the member were on Cigna for "IDA, Other", it would resolve only a prescriber statement. The rule store holds these as separate `documentation_requirement` rules, scoped by payer and program.

**A gap the example exposes (proposal).** The three IV iron items are typed `attachment`, but two of them can be partly answered from structured data: administration records with dates, and claims. A proposed change is to give each item two parts. A structured part is tested by the rules engine (for example, "two distinct preferred products, each given over at least 21 days"). An attachment part holds the clinical note on response. The registry already supports this: a rule can hold several groups, and `data_element.value_type` allows `date`, `coded` and `attachment` [registry].

### B.5 The documentation assembly agent design (was section 5)

#### 5. The documentation assembly agent (design)

This is a design proposal. It is part of the Check and Gather agent in phase 1, Part 7, and it feeds the Submit agent.

#### 5.1 Where it sits

```mermaid
flowchart LR
    A[Order and coverage] --> B[Resolve rules<br/>from the rule store]
    B --> C{Payer DTR<br/>questionnaire live?}
    C -- Yes --> D[Prefill questionnaire<br/>and cross-check]
    C -- No --> E[Find evidence<br/>in the chart]
    D --> E
    E --> F[Gap list<br/>person reviews and signs]
    F --> G[Evidence manifest<br/>to the Submit agent]
```

#### 5.2 Inputs

- **The order:** service code, diagnosis codes, place of service, and whether it is initial or continuation.
- **Coverage:** program, payer, plan and state. These are the same scope keys the rule store resolves on.
- **The rule store**, through the existing resolver, for the rule kinds `coverage_criteria` and `documentation_requirement` [registry]. Each requirement item gives:
  - its data element (LOINC, ICD-10-CM or a KCDE id);
  - a test (for example `lt 10 g/dL`, or `present`);
  - a lookback;
  - when it applies: `initial`, `continuation`, `both`, `appeal` or `always`;
  - the group logic (`all` or `any`).
- **The payer's DTR questionnaire,** where the payer offers DTR. The registry links it to a rule through `documented_by` and stores it as a `knowledge_artifact` [registry].
- **The chart,** through the EHR's FHIR API (US Core resources), plus facts that document AI extracted from scanned pages (phase 1, Part 7.4).

#### 5.3 Steps

1. **Resolve.** Ask the rule store for every documentation and coverage rule that applies to this code, coverage and date. Keep the rule key and source quote with each item, so staff can see why it is asked for.
2. **Use the payer's questionnaire if there is one.** DTR is the payer's own statement of what it needs at request time, so its questions are answered first [7]. The agent cross-checks the questionnaire against the rule store and flags any difference. A difference is either a payer change or a rule store gap.
3. **Find evidence for each item, by value type:**
   - `quantity`, `coded` or `date`: query the chart for the coded resource (Observation by LOINC, Condition by ICD-10-CM, medication administration, procedure), apply the lookback, and run the test. The result is met, not met, or missing.
   - `attachment`: find candidate notes or reports and propose the passage that answers the item, with a link to the source page. The result is always "evidence found, needs review" or "not found". The agent never marks an attachment item as met by itself.
4. **Evaluate groups.** Apply each group's `all` or `any` logic, and the rule's own logic across groups.
5. **Build the gap list:**
   - items missing;
   - items not met;
   - items that need review;
   - items only a person can supply, such as attestations and signatures.
6. **Hand over.** Once a person has reviewed and signed, pass an evidence manifest to the Submit agent.

#### 5.4 Output: the evidence manifest

The manifest does not depend on the channel. The Submit agent turns it into the payer's format (section 6). For each item it records:
- the rule key, the data element and the requirement text;
- the status: met, not met, missing, or reviewed by a person;
- references to the evidence (FHIR resource ids, document pages);
- who reviewed it and when;
- the payer questionnaire response, where one exists.

#### 5.5 How the ingestion agent and the rule store stay current

The ingestion agent is being redesigned, so this design depends only on its contract: payer policy documents in, draft rules out, and a person approves every rule before it is used.

```mermaid
flowchart LR
    A[Payer policy changes<br/>or new denial reason] --> B[Ingestion agent<br/>drafts rule]
    B --> C[Person approves]
    C --> D[Rule store release]
    D --> E[Assembly agent<br/>uses rule]
    E --> F[De-identified signals<br/>gaps, DTR mismatches, denial codes]
    F --> A
```

Three signals from the assembly agent tell curation where a rule is wrong or missing. No patient data leaves the client, in line with phase 1, Part 3.
- **A DTR mismatch:** the payer asked for an item the rule store does not hold.
- **A request for more information** (code 0U or 0P, or a CDex task) that names a document the rule store did not list.
- **A denial reason** that points at documentation, such as code 44 (conservative treatment failure) or 36 (signed documentation).

The prototype already counts agreement per rule in `kc_client.feedback_count` (phase 1, Part 3). These signals would extend that count.

#### 5.6 Proposed additions to the registry

These are proposals for the curation team. Nothing was added.

| Proposal | Why |
| :-- | :-- |
| New KCDE data elements for the worked examples:<br/>- a 6-week provider-directed trial;<br/>- a graded neurological exam;<br/>- a clinical re-evaluation;<br/>- an in-person PT course;<br/>- a three-generation pedigree;<br/>- a prescriber attestation | They are needed to express sections 4.1, 4.2 and 4.4 as rules |
| A `source_kind` on each requirement item: `structured`, `note`, `attestation` or `signature` | It tells the assembly agent which items it can test and which a person must supply |
| Split mixed items into a structured part and an attachment part (section 4.3) | More items become testable without removing the person's review |
| A `licensed_criteria` flag on `approval_required` rules | It records that PA is required while the criteria sit in a licensed set the client must read itself, such as InterQual for UnitedHealthcare fusion [15] |
| Link `rule_requirement` to X12 denial codes | When a payer denies with code 44, the agent can show which items were weak (section 7) |

#### 5.7 Where a person decides

| Step | Person |
| :-- | :-- |
| Every `attachment` item | Staff confirm the proposed passage says what the agent says it says |
| Attestations and signatures | The clinician only. The agent never attests |
| Any fact from document AI | Staff check it against the page (phase 1, Part 7.4) |
| A gap the chart cannot fill | The clinician decides whether to document more, order a test, or change the plan |
| The package before sending | Staff approve (phase 1, Part 7.5) |
| A new or changed rule | A reviewer approves it before release |

### B.6 For the Submit agent (was the end of section 6)

**For the Submit agent.** One evidence manifest produces each of these packages. The PAS and CDex forms carry references to coded resources. The X12 and fax forms carry documents. Phase 1's rule still applies: the agent never automates a payer portal against its terms (phase 1, Part 6).

### B.7 Two sentences on the agent's use of denial codes (were in section 7.1)

The agent should always read a code together with its element.

So a bare code may not be enough, and the agent should also capture the payer's free-text reason (KANINI analysis).

### B.8 How denial codes feed back (was section 7.3)

#### 7.3 How denial codes feed back

Each code the payer returns is recorded against the rule items in the evidence manifest (section 5.6, last proposal). Codes 44, 36, 35 and 0P point at documentation. When the same code recurs for one payer and service, curation looks first at that rule's documentation items (section 5.5). Codes 09, 0M, 0Q and 53 point at checks before the Gather step, not at documentation.

### B.9 Assistant or person framework (was section 8)

#### 8. Assistant or person: a per-payer, per-step framework

#### 8.1 Four questions decide the split

For each payer and service, four questions decide what an assistant can do and what needs a person:

1. **Are the requirements published in a form the pipeline may use?** Public policy, licensed criteria, or vendor terms that bar AI use (section 3).
2. **Is there an electronic channel?** FHIR, X12, or only portal, fax and phone.
3. **Is the evidence structured?** Coded data, or free-text notes (section 4.5).
4. **Does the step need judgment or a signature?** For example an attestation, a decision to appeal, or a clinical choice.

| Step | Assistant can do alone | Assistant drafts, person approves | Person only |
| :-- | :-- | :-- | :-- |
| 1. Check | Answer from the payer's CRD, or from approved rules when the PA list is public and the store is current | When the rule source is stale beyond its sync limit (the registry's `sync_limit` table) | When the criteria are licensed or unpublished |
| 2. Gather | Test structured items | Propose passages for note items; extract scanned pages | Attestations, signatures, clinical choices |
| 3. Submit | Format the package for the channel | Every submission (phase 1, Part 7.5) | Portal entry where automation would break the terms |
| 4. Response | Read the decision, map codes to rule items, start clocks | Answers to requests for more information | |
| 5. Follow-up | Track deadlines, draft appeal letters | Appeal content | Whether to appeal, take a peer-to-peer call, or change the plan |

#### 8.2 Filled in for the worked examples

| Payer and service | 1. Published? | 2. Channel | 3. Structured? | Where the person is needed most |
| :-- | :-- | :-- | :-- | :-- |
| UnitedHealthcare commercial, lumbar MRI | Yes [10] | Portal, plus EDI and API [30] | Partly: dates and codes yes; graded exam and trial failure in notes | Confirm the exam and trial evidence; judge red flags |
| UnitedHealthcare commercial, lumbar fusion | Checklist yes [16]; criteria licensed [15] | Portal; images by portal only [16] | Labs yes; radiology findings and function in notes | Apply licensed criteria; confirm imaging findings |
| Aetna commercial, lumbar fusion | Yes [14] | Not verified | Labs and therapy claims yes; function and addenda in notes | Surgeon addendum; function |
| UnitedHealthcare MA, Injectafer | Yes [18]; in the rule store today | Under CMS-0057-F, but drugs are excluded, so no PA API for this drug [PA_DECISION_MAP.md, sections 2.2 and 5] | Mostly: administration records and claims | Confirm "minimal clinical response" |
| UnitedHealthcare commercial, Injectafer | Yes [19] | Not verified | Labs yes, with a timing window | The prescriber attestation |
| Cigna commercial, Injectafer (IDA, other) | Yes [20] | Not verified | Little to test | The prescriber statement |
| UnitedHealthcare commercial, BRCA | Yes [25][47] | Not verified | Cancer codes yes; pedigree usually not | Pedigree and family history; the reason for testing |
| Original Medicare, any of the four | Yes [9][13][17][22] | No PA for these services | Not applicable | Coverage limits, such as the personal cancer rule for BRCA [22][23] |
| Iowa Medicaid, lumbar MRI | PA list yes [12]; only a general rule, no MRI criteria [48] | Not verified | Not known | Everything after the PA check: the reviewer's criteria are not published |

### B.10 Original SME question 8 (section 9)

8. Who holds the client's InterQual or MCG license, and may an internal tool read it?

Prepared by NANDHU S K
