# Payer documentation: why it differs, and an agent that assembles it

Research and design only. No application code was written or changed. Status as of 4 December 2026. Every regulatory, standards, payer and policy claim carries a source number from the list at the end. Anything that could not be read in a public source is marked "not verified". Design proposals are labeled as proposals. Points marked "KANINI analysis" are reasoning, not sourced fact. All patient details are synthetic.

This document extends phase 1 (`PA_END_TO_END.md`) and sits beside `PA_DECISION_MAP.md`. It covers the Gather step: for one order and one payer, what evidence the payer wants, where that evidence sits in the chart, and how it reaches the Submit agent.

## Contents

- [1. The core problem](#1-the-core-problem)
- [2. Evidence that requirements differ](#2-evidence-that-requirements-differ)
- [3. Where payers publish requirements](#3-where-payers-publish-requirements)
- [4. Worked examples, side by side](#4-worked-examples-side-by-side)
- [5. The documentation assembly agent (design)](#5-the-documentation-assembly-agent-design)
- [6. The package for each channel](#6-the-package-for-each-channel)
- [7. Denial reasons and the documentation that prevents them](#7-denial-reasons-and-the-documentation-that-prevents-them)
- [8. Assistant or person: a per-payer, per-step framework](#8-assistant-or-person-a-per-payer-per-step-framework)
- [9. Questions for the subject-matter expert](#9-questions-for-the-subject-matter-expert)
- [10. Not verified](#10-not-verified)
- [Sources](#sources)

---

## 1. The core problem

The same service needs different evidence for different payers. The differences are not small.

- **Different gates.** For a lumbar MRI, Original Medicare needs no PA and no trial of conservative care [9]. A large commercial plan needs a documented 6-week trial of provider-directed treatment, a graded nerve exam and a re-evaluation [10].
- **Different evidence for the same drug.** For IV iron (Injectafer), each payer asks for something different:
  - UnitedHealthcare Medicare Advantage asks for trials of two preferred IV irons [18].
  - UnitedHealthcare commercial asks for lab results showing that two IV irons failed, drawn 4 to 12 weeks after the last dose [19].
  - Cigna asks for a prescriber statement about oral iron for one indication [20].
- **Different places.** Criteria sit in public policies, in licensed criteria sets, in vendor guidelines, or in questionnaires that only appear when a request is made (section 3).
- **Different sources in the chart.** Lab values and codes are structured data. "Failed" conservative care, functional limits and family history usually sit in free-text notes (section 4.5).

Staff today read each policy, find each item in the chart, and build a package for each channel. When an item is missing, the request is pended or denied (section 7).

## 2. Evidence that requirements differ

**Burden (AMA 2025 survey, fielded December 2025, 1,000 physicians) [1]:**
- Practices complete 40 PAs per physician each week, and physicians and staff spend 13 hours a week on them.
- 40% of physicians have staff who work only on PA.
- 63% say it is difficult to know whether a drug needs PA, and 62% say the same for a medical service.
- 35% say "PA criteria are rarely or never evidence-based".
- Burden rated high or extremely high was highest for Medicare Advantage (69%), then commercial (63%), Medicaid (62%) and Original Medicare (47%).

The survey has no item that measures documentation burden on its own (not verified as a separate measure).

**Plans asking for evidence they do not need (OIG, April 2022) [3]:**
- In a sample of Medicare Advantage denials, "13 percent met Medicare coverage rules".
- One cause was clinical criteria not in Medicare rules, "requiring an x-ray before approving more advanced imaging".
- Another cause was documentation. Plans said some requests "did not have enough documentation to support approval, yet our reviewers found that the beneficiary medical records already in the case file were sufficient". Some reviewers "asked for copies of documentation already contained in the case file".
- One case matches example A below: a plan denied a lumbar MRI because the patient "had not completed 6 weeks of provider-directed treatment", although "the NCD for MRIs does not require" it.

**Scale (KFF, 28 January 2026, 2024 data) [4]:**
- Medicare Advantage plans made 52.8 million PA decisions, and 7.7% were denied in full or in part.
- 11.5% of denials were appealed, and 80.7% of appeals were partly or fully overturned.
- Denial rates ranged from 4.2% to 12.8% across insurers.

**Electronic adoption (CAQH Index 2025) [2]:**
- Fully electronic PA among medical plans rose from 31% (2023) to 35% (2024) to 40% (2025).
- Attachments were the lowest of all transactions.

## 3. Where payers publish requirements

| Source type | Example | Can an automated pipeline read it? |
| :-- | :-- | :-- |
| Medicare NCDs and LCDs | NCD 220.2 MRI [9]; LCD L37848 lumbar fusion [13]; LCD L39237 ESAs [21] | Yes, public |
| Medicare Advantage internal criteria | Plans must publish them: criteria "cannot be behind a paywall or require a subscription", and must be open to the public [5] | Yes, by rule |
| Commercial medical policies | Aetna CPB 0743 [14]; UnitedHealthcare IV iron policy [19]; Cigna IP0748 [20] | Yes, public |
| PA code lists | UnitedHealthcare commercial radiology CPT list [11]; Iowa Medicaid radiology list [12] | Yes, public |
| Records checklists | UnitedHealthcare "Medical Records Documentation Used for Reviews" [16] | Public. It carries a notice against "unauthorized copying, use, or distribution", so only short quotes are used here |
| Licensed criteria sets | InterQual (UnitedHealthcare's commercial fusion policy points to it [15]; access needs a free account [6]); MCG ("access is strictly controlled" [6]) | No. A person must read them under the client's license |
| Vendor guidelines | Imaging and lab benefit managers | Varies. One vendor's public guidelines prohibit use "by any external AI entity" without written permission, so they were left out of this research. A person can read them by hand |
| Payer questionnaires (Da Vinci DTR) | Questionnaires "represent the information needs that providers must satisfy"; they "SHALL include logic that supports population from the EHR where possible" [7] | Yes, through the payer's DTR service, at request time |
| Medicare WISeR checklists | Documentation checklists per service, in the WISeR provider guide [8] | Yes, public |

**What this means for the ingestion agent.** Policy documents go in, draft rules come out, and a person approves every rule before use. Public policies and checklists can feed that pipeline. Licensed criteria, and guidelines whose terms bar AI use, cannot. For those, a person writes the rule by hand from the client's licensed copy, or the rule store records only that PA is required and leaves the criteria to staff.

## 4. Worked examples, side by side

Each example compares the same service across payers. The quotes are the payers' own words.

### 4.1 Imaging: lumbar spine MRI without contrast (CPT 72148), low back pain

| | Original Medicare | UnitedHealthcare commercial | Iowa Medicaid |
| :-- | :-- | :-- | :-- |
| Source | NCD 220.2 [9] | Spine Imaging Guidelines SP-1, SP-5.1, SP-6.1, effective 2 February 2027 [10]; code list [11] | Radiology codes requiring PA, updated 4 February 2026 [12] |
| PA needed | No | Yes. Approval "valid for 45 calendar days" [11] | Yes [12] |
| Conservative care | Not required [9] | "A documented failure of a 6-week trial of provider-directed treatment", unless a red flag is present [10] | No MRI-specific criteria published. The state rule bases approval on "diagnosis, symptoms, history of illness, course of treatment, and treatment plan" [48] |
| Re-evaluation | Not required | "Clinical re-evaluation after treatment period", which may be "other meaningful contact" such as a call or video visit [10] | Not verified |
| Exam | General reasonable and necessary standard | An in-person evaluation with a neurological exam documenting at least one of: motor strength, sensory exam, reflexes, nerve root tension signs. Motor deficits graded 0 to 5, reflexes 0 to 4+ [10] | Not verified |
| Red flags (skip the 6 weeks) | Not applicable | Motor weakness, aortic aneurysm or dissection, cancer, cauda equina syndrome, fracture, infection, severe radicular pain [10] | Not verified |
| Records rule | Not applicable | "submission of legible medical records"; insufficient detail means the request "cannot be approved" [10] | Not verified |

**What it shows.** The 6-week rule exists in a commercial guideline. OIG found a Medicare Advantage plan using the same kind of rule to deny a Medicare patient, although Medicare does not require it [3]. Whether a vendor reviews UnitedHealthcare commercial imaging cases is not stated on the page (not verified).

### 4.2 Surgery: lumbar spinal fusion (CPT 22630, 22633)

Lumbar fusion was chosen over knee arthroscopy because more payers publish comparable policies.

| | Original Medicare (Palmetto) | Aetna commercial | UnitedHealthcare commercial |
| :-- | :-- | :-- | :-- |
| Source | LCD L37848, revision effective 12 September 2024 [13] | CPB 0743, last reviewed 30 July 2026 [14] | Policy 2026T0639K, effective 1 December 2026 [15]; records checklist effective 1 December 2026 [16] |
| PA needed | No routine PA for lumbar fusion | Yes. Spinal fusion codes 22630 and 22633 are on the precertification list [46] | Yes, "for all states" [47] |
| Criteria | One of four indications, such as instability or neural compression needing disc excision [13] | Spondylolisthesis grade II to V, or dynamic instability of at least 4 mm or 10 degrees, after 6 weeks of conservative care. Fusion for degenerative disc disease is experimental [14] | Licensed: the policy refers to InterQual [15] |
| Conservative care | The record must show which treatments were tried. No duration is set for degenerative instability [13] | "within the past year", including "active physical therapy (in-person as opposed to home or virtual physical therapy)", confirmed "by the actual PT notes, or by documentation in the member claims history" [14] | "Prior treatments tried, failed, or contraindicated. Include the dates, duration and reason for discontinuation" [16] |
| Imaging | Radiographic evidence of instability [13] | Advanced imaging within the past year. Aetna reads the official report, and a surgeon who disagrees needs "a written addendum to the official report" [14] | A radiologist report stating instability on a validated scale, compression levels and other findings. Images must go through the portal: "faxes will not be accepted" [16] |
| Labs | None | Diabetics: "HbA1c ... less than 8 percent within 3 months prior to surgery". Recent nicotine users: a lab result of 10 ng/ml or less within 6 weeks before surgery [14] | Smoking status and the date the patient stopped [16] |
| Exam and function | Shared decision making should be documented [13] | A neurological exam performed or reviewed by the operating surgeon. Daily activities limited by symptoms [14] | Symptoms, pain and their effect on daily activities; a neurological exam; the planned technique [16] |

**What it shows.** Aetna names specific lab thresholds and the evidence it accepts. UnitedHealthcare keeps its criteria in a licensed set but publishes a records checklist. Medicare sets no duration for degenerative instability.

### 4.3 Drug, medical benefit: IV iron, Injectafer (HCPCS J1439), with the rule store in use

| | Original Medicare | UnitedHealthcare MA | UnitedHealthcare commercial | Cigna commercial |
| :-- | :-- | :-- | :-- | :-- |
| Source | NCD 110.10 [17] | Part B Step Therapy Programs, effective 1 July 2026 [18] | Policy 2026D0088S, effective 1 December 2026 [19] | IP0748, effective 15 October 2026 [20] |
| PA needed | No. The NCD covers IV iron for dialysis patients on an ESA. No LCD for J1439 was verified | Yes, for non-preferred products. Approval lasts 12 months [18] | Yes [19] | "Prior Authorization is required" [20] |
| Step therapy | None | "Trial of at least 3 weeks of therapy, to at least two of the preferred intravenous iron therapies each, resulting in minimal clinical response"; or contraindication or intolerance to two; or "Continuation of prior therapy within the past 365 days" [18] | Oral iron failure first. Then "laboratory values demonstrating treatment failure to at least two" IV irons, taken "within 4 to 12 weeks following the last dose" [19] | For "IDA, Other", oral iron tried and, "According to the prescriber", ineffective or intolerable. No IV step for that indication [20] |
| Labs | None stated | Not stated in the step policy | Iron deficiency defined as "Serum ferritin < 30 ng/mL or transferrin saturation (TSAT) < 20%", with other limits for CKD and heart failure [19] | None in the criteria |
| Other | | A paid claim "within the past 365 days" counts as current therapy [18] | A prescriber attestation that Injectafer "would be expected to be superior" [19] | CKD: prescribed by or with a nephrologist or hematologist [20] |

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

### 4.4 Lab test: BRCA1 and BRCA2 hereditary cancer testing (CPT 81162, 81163, 81165)

| | Original Medicare (NCD 90.2) | Original Medicare (Novitas LCD L36715) | Aetna commercial | UnitedHealthcare commercial |
| :-- | :-- | :-- | :-- | :-- |
| Source | NCD 90.2 [22] | LCD L36715, revision effective 10 December 2020 [23] | CPB 0227, last reviewed 17 November 2026 [24] | Policy 2026T0009VV, effective 1 October 2026 [25] |
| PA needed | No | No | 81163 and 81165: yes. 81162: "for Medicare Advantage members only" [46] | 81162 and 81163: yes, "performed in an outpatient setting". 81165 is not on the list [47] |
| Personal cancer required | Yes: breast or ovarian cancer, plus a risk factor, and not tested before with the same test [22] | Yes. Testing an unaffected person "is considered not reasonable and necessary" [23] | No. Covered "once per lifetime" for people who meet NCCN criteria [24]; NCCN needs free registration | No. Covers people with cancer (for example breast cancer at 65 or younger) and people without cancer with a risk model score of 5% or more [25] |
| Family history | Through the risk factor | Personal or family history criteria [23] | Through NCCN criteria [24] | "Complete family history (usually three-generation pedigree)" [25] |
| Genetic counseling | Not mentioned | Recommended by NCCN, "not required for payment" [23] | Not required for this test [24] | "strongly recommended", not required [25] |
| Other | Results go to the treating physician [22] | Records kept and available on request [23] | Not for people under 18 [24] | Prior test results, family members' results, and "How clinical management will be impacted" [25] |

**What it shows.** Medicare and UnitedHealthcare disagree on who can be tested at all, not just on paperwork. The most important item, the pedigree, usually sits outside structured data. Medicare's lab program, MolDX, works through test registration and coverage rules rather than PA (partly verified; see PA_DECISION_MAP.md section 5).

### 4.5 Structured data and free text

| Example | Usually structured | Usually free text |
| :-- | :-- | :-- |
| Lumbar MRI | Diagnosis codes; prior imaging and therapy procedure codes with dates; medication orders; encounter dates | Symptom onset; failure of the 6-week trial; graded exam findings; red-flag reasoning; a call or video visit counted as re-evaluation |
| Lumbar fusion | Diagnosis codes; therapy procedure codes and dates; HbA1c and nicotine results; smoking status; imaging dates | Radiologist findings on slip and instability; surgeon addendum; limits on daily activities; reasons therapy stopped; shared decision note |
| IV iron | Ferritin, TSAT, hemoglobin with dates; diagnosis codes; medication administration records; dialysis status; ejection fraction | Intolerance or failure of oral iron; "minimal clinical response"; prescriber attestation; specialist consultation |
| BRCA | Cancer diagnosis codes and age at diagnosis; receptor results; prior germline test orders and results | Three-generation pedigree; ancestry; counseling note; how results will change care |

Source: payer text in sections 4.1 to 4.4. The split into structured and free text is KANINI analysis.

**The pattern.** Payers ask for exam findings in graded, near-structured terms (motor strength 0 to 5, reflexes 0 to 4+) [10]. Most notes do not record them that way (KANINI analysis; SME question 3).

## 5. The documentation assembly agent (design)

This is a design proposal. It is part of the Check and Gather agent in phase 1, Part 7, and it feeds the Submit agent.

### 5.1 Where it sits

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

### 5.2 Inputs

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

### 5.3 Steps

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

### 5.4 Output: the evidence manifest

The manifest does not depend on the channel. The Submit agent turns it into the payer's format (section 6). For each item it records:
- the rule key, the data element and the requirement text;
- the status: met, not met, missing, or reviewed by a person;
- references to the evidence (FHIR resource ids, document pages);
- who reviewed it and when;
- the payer questionnaire response, where one exists.

### 5.5 How the ingestion agent and the rule store stay current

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

### 5.6 Proposed additions to the registry

These are proposals for the curation team. Nothing was added.

| Proposal | Why |
| :-- | :-- |
| New KCDE data elements for the worked examples:<br/>- a 6-week provider-directed trial;<br/>- a graded neurological exam;<br/>- a clinical re-evaluation;<br/>- an in-person PT course;<br/>- a three-generation pedigree;<br/>- a prescriber attestation | They are needed to express sections 4.1, 4.2 and 4.4 as rules |
| A `source_kind` on each requirement item: `structured`, `note`, `attestation` or `signature` | It tells the assembly agent which items it can test and which a person must supply |
| Split mixed items into a structured part and an attachment part (section 4.3) | More items become testable without removing the person's review |
| A `licensed_criteria` flag on `approval_required` rules | It records that PA is required while the criteria sit in a licensed set the client must read itself, such as InterQual for UnitedHealthcare fusion [15] |
| Link `rule_requirement` to X12 denial codes | When a payer denies with code 44, the agent can show which items were weak (section 7) |

### 5.7 Where a person decides

| Step | Person |
| :-- | :-- |
| Every `attachment` item | Staff confirm the proposed passage says what the agent says it says |
| Attestations and signatures | The clinician only. The agent never attests |
| Any fact from document AI | Staff check it against the page (phase 1, Part 7.4) |
| A gap the chart cannot fill | The clinician decides whether to document more, order a test, or change the plan |
| The package before sending | Staff approve (phase 1, Part 7.5) |
| A new or changed rule | A reviewer approves it before release |

## 6. The package for each channel

| Channel | What the package is | Attachments | Source |
| :-- | :-- | :-- | :-- |
| Da Vinci PAS (FHIR) | A Bundle of type collection, with the Claim (`use` = preauthorization) as the first entry. Every supporting resource in the Bundle must be referenced by the Claim | Through Claim `supportingInfo`. Non-FHIR files such as PDF, CDA or JPG go in a DocumentReference. The DTR QuestionnaireResponse can be included as supporting information | [26][27][28] |
| X12 278 with X12 275 | A 278 request with a PWK segment for each attachment. PWK02 = EL (electronic), and PWK06 holds the attachment control number | An X12 275 whose TRN02 equals the 278's PWK06 | [29] |
| esMD (Original Medicare) | The X12 278 through a health information handler, matched to documents by attachment control number and NPI | X12 275, or XDR on the SOAP path. On success the response is pended with code 0U. After 2 business days without documents there is a warning (0P). After 4 business days the request is cancelled (0P) | [29] |
| Payer portal | Online form plus uploads. UnitedHealthcare's portal offers online submission and status tracking, and also lists phone, EDI and API [30]. A training deck shows an "Upload documents" step when the plan finds information missing [31] | A typical set: identifiers, codes, dates and units, site of service, the payer's questionnaire, recent notes, results, prior treatment history, a signed order. This set is reasoned from the forms above, not from one source. File types and size limits: not verified | [30][31] |
| Fax | A payer cover sheet, then the payer's request form, then attachments, then clinical notes, in the order one state Medicaid program requires [32]. Payer forms are updated often and may be barcoded [33] | Paper. A packet built for one payer cannot be reused for another (KANINI analysis) | [32][33] |
| Da Vinci CDex (payer asks for more) | The pended response names the documents by PWK or LOINC code, or with LOINC 102089-0 for a payer questionnaire. Each request becomes a CDex Task [34] | The provider returns documents with `$submit-attachment`, with a tracking id and AttachTo = preauthorization [35][36] | [34][35][36] |

**The proposed change.** CMS-0062-P proposes FHIR "in place of the X12N 278 and X12N 270/271" for PA transactions, with CDex for attachments. HIPAA covered entities would have 24 months after a final rule, and 36 months for small health plans [37][38]. It is a proposed rule only.

**For the Submit agent.** One evidence manifest produces each of these packages. The PAS and CDex forms carry references to coded resources. The X12 and fax forms carry documents. Phase 1's rule still applies: the agent never automates a payer portal against its terms (phase 1, Part 6).

## 7. Denial reasons and the documentation that prevents them

### 7.1 The expert's codes, verified

All eleven codes from the expert are on X12's public code list 886, "Service Review Decision Reason Codes" [39]. In the X12 278 response they go in **HCR03**, the review decision reason, next to the action code in HCR01 (A3 means not certified) [29]. PAS carries the same codes as `reviewAction.reasonCode`, with a required binding to this list [40].

| Code | X12 list 886 text (HCR03) | Second source |
| :-- | :-- | :-- |
| 0F | "Not Medically Necessary" | Anthem 278N guide, Appendix B [41] |
| 0G | "Level of Care Not Appropriate" | [41] |
| 0M | "Non-covered Service" | [41] |
| 0N | "No Prior Approval" | [41] |
| 0P | "Requested Information Not Received" | [41]; it replaced the former code 90 [42]; esMD uses it as a warning and on cancellation [29] |
| 0R | "Service Inconsistent with Diagnosis" | [41] |
| 0T | "Experimental Service or Procedure" | [41] |
| 0U | "Additional Patient Information required" | [41]; esMD uses it for a pended request waiting for documents [29] |
| 35 | "The documentation submitted is not legible." (from 1 March 2022) | X12 only |
| 36 | "Signed documentation is required to support medical necessity." (from 1 March 2022) | X12 only |
| 44 | "Documentation of conservative treatment failure is required." (from 1 March 2022) | X12 only |

**A label correction.** The expert called these "reject reason" codes. In a denial they are review decision reasons (HCR03). Reject reason codes are a different element, AAA03, used when a request fails validation. Some numbers mean something else there:
- In the CMS esMD guide, AAA03 code 35 is "Out of Network" and 44 is "Invalid/Missing Provider Name" [29][43].
- The AAA03 meaning of 36 was not verified.
- The full AAA03 list sits in the licensed X12 guide, which was not accessed.

The agent should always read a code together with its element.

**What CMS-0057-F adds.** From 1 January 2026, an impacted payer's denial "must include a specific reason for the denial, regardless of the method used to communicate that information" [44]. CMS says this "goes beyond using a single code set". The provider must be able to tell whether to "appeal, submit additional documentation, or identify alternative treatment options" [44]. So a bare code may not be enough, and the agent should also capture the payer's free-text reason (KANINI analysis).

X12 claims copyright on its code lists [39]. This document quotes only the codes needed and links to X12 for the full list.

### 7.2 Mapping reasons to prevention

| Denial reason | X12 list 886 codes | What prevents it | Basis |
| :-- | :-- | :-- | :-- |
| Medical necessity not met | 0F, 0G, 0R, 36 | Notes matched to the payer's criteria. Signed notes. The payer's questionnaire completed | Sourced: a state Medicaid program tells providers to "document all relevant clinical aspects" [45]; OIG found 13% of MA denials met Medicare rules [3]. The code mapping is reasoned |
| Information missing or not received | 0U (pend), 0P, 35, 37, 54 | A complete package at first submission. Answer requests before the deadline. Legible, current, patient-matched records with a signed order | Sourced: the same state program lists "Additional information request not received" and illegible documentation as top reasons [45]; esMD cancels after 4 business days [29]; OIG found requests for documents already on file [3] |
| Conservative treatment not shown | 44, 47 | A dated record of each treatment, its length and its result. Prior imaging where the payer requires it | Sourced in part: the code text itself [39]; OIG's x-ray example [3]. The documents per service are in section 4 |
| Out of network | 09 | A network check of the provider and facility before submission; ask for an exception where allowed | Reasoned. Code text verified [39] |
| Not covered | 0M, 32 | Benefit check (X12 270/271 or portal) for the service and plan; check exclusions | Reasoned. Code text verified [39] |
| Duplicate request | 0Q | Check for an existing authorization before sending; send an update rather than a new request | Reasoned. Code text verified [39] |
| Patient not eligible | 53 (from 1 July 2026) | An eligibility check for the dates of service before submission | Sourced: the same state program says to "review the recipient's eligibility information prior to PA submission" [45] |
| No prior approval | 0N | Run the "is PA needed" check before the service | Reasoned |

### 7.3 How denial codes feed back

Each code the payer returns is recorded against the rule items in the evidence manifest (section 5.6, last proposal). Codes 44, 36, 35 and 0P point at documentation. When the same code recurs for one payer and service, curation looks first at that rule's documentation items (section 5.5). Codes 09, 0M, 0Q and 53 point at checks before the Gather step, not at documentation.

## 8. Assistant or person: a per-payer, per-step framework

### 8.1 Four questions decide the split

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

### 8.2 Filled in for the worked examples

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

## 9. Questions for the subject-matter expert

1. Which denial reason codes do the client's payers actually return? Is HCR03 filled in, or only free text?
2. How often do payers ask for more information, and for which services?
3. Do clinicians record graded exam findings (motor 0 to 5, reflexes 0 to 4+) in structured fields, or only in notes?
4. Is family history kept in the EHR's structured module, or in genetics notes and scanned forms?
5. Do staff send full notes, or excerpts marked against the payer's criteria?
6. Which payers accept which file types and sizes in their portals?
7. When a payer's questionnaire and its published policy disagree, which one do staff follow?
8. Who holds the client's InterQual or MCG license, and may an internal tool read it?

## 10. Not verified

- Which clinical criteria Iowa Medicaid's reviewer applies to lumbar MRI. The state publishes only a general rule [48], and its criteria library has no lumbar MRI item.
- Whether a vendor reviews UnitedHealthcare commercial imaging cases.
- Vendor guidelines that did not render, or were left out because their terms bar AI use.
- MolDX described as registration and coverage, not PA.
- The meaning of AAA03 code 36. Also a conflict between two public guides on AAA03 codes 43 and 51.
- Portal file type and size limits.
- Whether X12 278 would stay allowed alongside FHIR if CMS-0062-P is finalized. Its comment period closed on 15 June 2026, and its payer provisions were still proposed on 4 December 2026 (PA_DECISION_MAP.md, sections 2.2 and 2.4).

**Access notes.** None of the following was worked around:
- The OIG report was read on oversight.gov, the official Inspectors General site, because oig.hhs.gov returned a server error.
- ecfr.gov sent automated requests to a bot wall during this stage. The CMS-hosted rule text was used instead [44].
- A state Medicaid site returned 403.
- A UnitedHealthcare companion guide returned 502.

## Sources

Checked between 1 and 4 December 2026. [registry] refers to `kanini_context/db/registry.sql` and `kanini_context/db/schema.sql` in this repository.

1. American Medical Association, 2025 prior authorization physician survey. https://www.ama-assn.org/system/files/prior-authorization-survey.pdf
2. CAQH, 2025 CAQH Index Executive Report. https://index.caqh.org/hubfs/Index/CAQH_IndexReport_2025_Executive%20Report_v6.pdf
3. HHS OIG, Some Medicare Advantage Organization Denials of Prior Authorization Requests Raise Concerns About Beneficiary Access to Medically Necessary Care, OEI-09-18-00260, April 2022. https://www.oversight.gov/sites/default/files/oig-reports/HHSOIG/OEI-09-18-00260.pdf
4. KFF, Medicare Advantage Insurers Made Nearly 53 Million Prior Authorization Determinations in 2024, 28 January 2026. https://www.kff.org/medicare/medicare-advantage-insurers-made-nearly-53-million-prior-authorization-determinations-in-2024/
5. CMS, HPMS memo: FAQs related to coverage criteria and utilization management requirements in CMS-4201-F, 6 February 2024. https://www.cms.gov/files/document/hpms-memo-faq-coverage-criteria-and-utilization-management-020604pdf.pdf
6. Optum, clinical coverage criteria. https://optum.com/en/care/clinical-coverage-criteria.html
7. HL7, Da Vinci Documentation Templates and Rules (DTR) 2.2.0, specification. https://hl7.org/fhir/us/davinci-dtr/STU2/specification.html
8. CMS, WISeR Provider and Supplier Operational Guide, version 7.0, 24 July 2026. https://www.cms.gov/priorities/innovation/files/wiser-provider-supplier-guide.pdf
9. CMS, NCD 220.2 Magnetic Resonance Imaging. https://www.cms.gov/medicare-coverage-database/view/ncd.aspx?ncdid=177
10. UnitedHealthcare, Cardiovascular and Radiology Imaging Guidelines V1.0.2027 (commercial and exchange), effective 2 February 2027. https://www.uhcprovider.com/content/dam/provider/docs/public/prior-auth/r-c/COMM-Exchange-Rad-Card-Guidelines-02-2027.pdf
11. UnitedHealthcare, commercial radiology prior notification and authorization CPT code list. https://www.uhcprovider.com/content/dam/provider/docs/public/prior-auth/radiology/COMM-Radiology-Prior-Notification-Authorization-CPT-Code-List.pdf
12. Iowa HHS, Radiology Codes Requiring Prior Authorization, updated 4 February 2026. https://hhs.iowa.gov/media/11666/download
13. CMS, LCD L37848 Lumbar Spinal Fusion (Palmetto GBA). https://www.cms.gov/medicare-coverage-database/view/lcd.aspx?lcdid=37848
14. Aetna, Clinical Policy Bulletin 0743, Spinal Surgery: Laminectomy and Fusion. https://www.aetna.com/cpb/medical/data/700_799/0743.html
15. UnitedHealthcare, Spinal Fusion and Decompression, 2026T0639K, effective 1 December 2026. https://www.uhcprovider.com/content/dam/provider/docs/public/policies/comm-medical-drug/spinal-fusion-decompression.pdf
16. UnitedHealthcare, Medical Records Documentation Used for Reviews, MRDUR01.26, effective 1 December 2026. https://www.uhcprovider.com/content/dam/provider/docs/public/policies/protocols/Medical-Record-Requirements-for-Pre-Service.pdf
17. CMS, NCD 110.10 Intravenous Iron Therapy. https://www.cms.gov/medicare-coverage-database/view/ncd.aspx?NCDId=156
18. UnitedHealthcare, Medicare Part B Step Therapy Programs, IAP.001.30, effective 1 July 2026. https://www.uhcprovider.com/content/dam/provider/docs/public/policies/index/mamp/medicare-part-b-step-therapy-programs-07012026.pdf
19. UnitedHealthcare, Intravenous Iron Replacement Therapy (Injectafer and Monoferric), 2026D0088S, effective 1 December 2026. https://www.uhcprovider.com/content/dam/provider/docs/public/policies/comm-medical-drug/iv-iron-replacement-therapy.pdf
20. Cigna, Drug Coverage Policy IP0748, Ferric Carboxymaltose, effective 15 October 2026. https://static.cigna.com/assets/chcp/pdf/coveragePolicies/pharmacy/ip_0748_coveragepositioncriteria_injectafer.pdf
21. CMS, LCD L39237 Erythropoiesis Stimulating Agents (Palmetto GBA). https://www.cms.gov/medicare-coverage-database/view/lcd.aspx?lcdid=39237
22. CMS, NCD 90.2 Next Generation Sequencing. https://www.cms.gov/medicare-coverage-database/view/ncd.aspx?ncdid=372
23. CMS, LCD L36715 BRCA1 and BRCA2 Genetic Testing (Novitas). https://www.cms.gov/medicare-coverage-database/view/lcd.aspx?lcdid=36715
24. Aetna, Clinical Policy Bulletin 0227, Breast and Ovarian Cancer Susceptibility Gene Testing. https://www.aetna.com/cpb/medical/data/200_299/0227.html
25. UnitedHealthcare, Genetic Testing for Hereditary Cancer, 2026T0009VV, effective 1 October 2026. https://www.uhcprovider.com/content/dam/provider/docs/public/policies/comm-medical-drug/genetic-testing-hereditary-cancer.pdf
26. HL7, Da Vinci PAS 2.2.1, specification. https://hl7.org/fhir/us/davinci-pas/en/specification.html
27. HL7, Da Vinci PAS, request Bundle profile. https://hl7.org/fhir/us/davinci-pas/en/StructureDefinition-profile-pas-request-bundle.html
28. HL7, Da Vinci PAS, Claim profile. https://hl7.org/fhir/us/davinci-pas/en/StructureDefinition-profile-claim.html
29. CMS, esMD X12N 278 Companion Guide, version 19.0, 23 January 2026. https://www.cms.gov/files/document/esmd-x12n-278-companion-guide.pdf
30. UnitedHealthcare, Prior authorization and notification. https://www.uhcprovider.com/en/prior-auth-advance-notification.html
31. Indiana Health Coverage Programs, IHCP Works 2026: UnitedHealthcare Provider Portal. https://www.in.gov/medicaid/providers/files/IHCP-Works-2026-UHC-Provider-Portal.pdf
32. Wisconsin ForwardHealth, Prior Authorization Fax Cover Sheet, F-01176. https://www.dhs.wisconsin.gov/forms/f0/f01176.pdf
33. Independence Blue Cross, Prior Authorization Request Form (pharmacy). https://www.ibx.com/pdfs/resources/for-providers/forms/general-prior-authorization.pdf
34. HL7, Da Vinci PAS, Request for Additional Information. https://hl7.org/fhir/us/davinci-pas/en/additionalinfo.html
35. HL7, Da Vinci CDex 2.1.0, Using CDex Attachments with Da Vinci PAS. https://hl7.org/fhir/us/davinci-cdex/burden-reduction.html
36. HL7, Da Vinci CDex 2.1.0, Sending Attachments. https://hl7.org/fhir/us/davinci-cdex/sending-attachments.html
37. CMS, CMS-0062-P summary of changes, 10 April 2026. https://www.cms.gov/files/document/summary-changes-provisions-rule-10apr26-final-508-compliant.pdf
38. CMS, fact sheet: 2026 CMS Interoperability Standards and Prior Authorization for Drugs Proposed Rule (CMS-0062-P). https://www.cms.gov/newsroom/fact-sheets/2026-cms-interoperability-standards-prior-authorization-drugs-proposed-rule
39. X12, Service Review Decision Reason Codes (code list 886). https://x12.org/codes/service-review-decision-reason-codes
40. HL7, Da Vinci PAS, reviewAction extension. https://hl7.org/fhir/us/davinci-pas/en/StructureDefinition-extension-reviewAction.html
41. Anthem Blue Cross, 278N Health Care Services Review Notification and Acknowledgment Guide, June 2024, Appendix B. https://anthembluecross.com/content/dam/digital/docs/anthembluecross/provider/commercial/general/ABC_UM_Decision_SuppGuide.pdf
42. X12, RFI 1972, 278 HCR03 90 and PWK. https://x12.org/resources/requests-for-interpretation/rfi-1972-278-hcr03-90-pwk
43. Wisconsin ForwardHealth, 278 companion guide, P-00293, version 1.1, September 2025. https://dhs.wisconsin.gov/publications/p0/p00293.pdf
44. CMS, CMS-0057-F final rule text. https://www.cms.gov/files/document/cms-0057-f.pdf
45. Nevada Medicaid, Web Announcement 3227, 30 November 2023. https://www.medicaid.nv.gov/Downloads/provider/web_announcement_3227_20231130.pdf
46. Aetna, Participating provider precertification list, updated 1 December 2026. https://www.aetna.com/content/dam/aetna/pdfs/aetnacom/healthcare-professionals/2026_Precert_List.pdf
47. UnitedHealthcare, Prior authorization requirements for UnitedHealthcare commercial plans, effective 1 November 2026. https://www.uhcprovider.com/content/dam/provider/docs/public/prior-auth/pa-requirements/commercial/UHC-Commercial-PA-Requirements-11-2026.pdf
48. Iowa Administrative Code, 441 IAC 78.28. https://www.legis.iowa.gov/docs/iac/rule/05-27-2026.441.78.28.pdf

Prepared by NANDHU S K
