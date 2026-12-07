# Payer documentation today: why it differs

Research only. No application code was written or changed. Status as of 7 December 2026 (section 4.6 and the CareSource Ohio Medicaid column in 4.3 added). This document describes how payer documentation works today. Every regulatory, standards, payer and policy claim carries a source number from the list at the end. Anything that could not be read in a public source is marked "not verified". Points marked "KANINI analysis" are reasoning, not sourced fact. All patient details are synthetic.

This document extends phase 1 (`PA_END_TO_END.md`) and sits beside `PA_DECISION_MAP.md`. It covers the Gather step: for one order and one payer, what evidence the payer wants, where that evidence sits in the chart, and what each channel carries today. Design proposals that were here are in `PA_PROPOSAL_NOTES.md`.

## Contents

- [1. The core problem](#1-the-core-problem)
- [2. Evidence that requirements differ](#2-evidence-that-requirements-differ)
- [3. Where payers publish requirements](#3-where-payers-publish-requirements)
- [4. Worked examples, side by side](#4-worked-examples-side-by-side)
- [5. What each channel carries today](#5-what-each-channel-carries-today)
- [6. Denial reasons and the documentation that prevents them](#6-denial-reasons-and-the-documentation-that-prevents-them)
- [7. Questions for the subject-matter expert](#7-questions-for-the-subject-matter-expert)
- [8. Not verified](#8-not-verified)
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

Staff today read each policy, find each item in the chart, and build a package for each channel. When an item is missing, the request is pended or denied (section 6).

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

### 4.3 Drug, medical benefit: IV iron, Injectafer (HCPCS J1439)

| | Original Medicare | UnitedHealthcare MA | UnitedHealthcare commercial | Cigna commercial | CareSource Ohio Medicaid |
| :-- | :-- | :-- | :-- | :-- | :-- |
| Source | NCD 110.10 [17] | Part B Step Therapy Programs, effective 1 July 2026 [18] | Policy 2026D0088S, effective 1 December 2026 [19] | IP0748, effective 15 October 2026 [20] | OH-MED-P-366685, effective 1 July 2024 [51] |
| PA needed | No. The NCD covers IV iron for dialysis patients on an ESA. No LCD for J1439 was verified | Yes, for non-preferred products. Approval lasts 12 months [18] | Yes [19] | "Prior Authorization is required" [20] | "Prior Authorization Required". Approved for 3 months, then 6 more on reauthorization [51] |
| Step therapy | None | "Trial of at least 3 weeks of therapy, to at least two of the preferred intravenous iron therapies each, resulting in minimal clinical response"; or contraindication or intolerance to two; or "Continuation of prior therapy within the past 365 days" [18] | Oral iron failure first. Then "laboratory values demonstrating treatment failure to at least two" IV irons, taken "within 4 to 12 weeks following the last dose" [19] | For "IDA, Other", oral iron tried and, "According to the prescriber", ineffective or intolerable. No IV step for that indication [20] | "Inadequate response to 30 days of oral iron", intolerance, or a reason oral iron is not appropriate; then "inadequate response to at least 1 preferred alternative" (Ferrlecit, Infed, Venofer) [51] |
| Labs | None stated | Not stated in the step policy | Iron deficiency defined as "Serum ferritin < 30 ng/mL or transferrin saturation (TSAT) < 20%", with other limits for CKD and heart failure [19] | None in the criteria | Both "in the last 30 days": hemoglobin "<13 g/dL for male or <12 g/dL for female" (other limits in pregnancy and for children), and "Ferritin <100 ng/mL and/or TSAT (transferrin saturation) <20%" [51] |
| Other | | A paid claim "within the past 365 days" counts as current therapy [18] | A prescriber attestation that Injectafer "would be expected to be superior" [19] | CKD: prescribed by or with a nephrologist or hematologist [20] | Prescribed by or with a nephrologist, gastroenterologist, OB/GYN, dietician, hematologist/oncologist or cardiologist. Reauthorization: "Chart notes/labs must show improvement" [51] |

### 4.4 Lab test: BRCA1 and BRCA2 hereditary cancer testing (CPT 81162, 81163, 81165)

| | Original Medicare (NCD 90.2) | Original Medicare (Novitas LCD L36715) | Aetna commercial | UnitedHealthcare commercial |
| :-- | :-- | :-- | :-- | :-- |
| Source | NCD 90.2 [22] | LCD L36715, revision effective 10 December 2020 [23] | CPB 0227, last reviewed 17 November 2026 [24] | Policy 2026T0009VV, effective 1 October 2026 [25] |
| PA needed | No | No | 81163 and 81165: yes. 81162: "for Medicare Advantage members only" [46] | 81162 and 81163: yes, "performed in an outpatient setting". 81165 is not on the list [47] |
| Personal cancer required | Yes: breast or ovarian cancer, plus a risk factor, and not tested before with the same test [22] | Yes. Testing an unaffected person "is considered not reasonable and necessary" [23] | No. Covered "once per lifetime" for people who meet NCCN criteria [24]; NCCN needs free registration | No. Covers people with cancer (for example breast cancer at 65 or younger) and people without cancer with a risk model score of 5% or more [25] |
| Family history | Through the risk factor | Personal or family history criteria [23] | Through NCCN criteria [24] | "Complete family history (usually three-generation pedigree)" [25] |
| Genetic counseling | Not mentioned | Recommended by NCCN, "not required for payment" [23] | Not required for this test [24] | "strongly recommended", not required [25] |
| Other | Results go to the treating physician [22] | Records kept and available on request [23] | Not for people under 18 [24] | Prior test results, family members' results, and "How clinical management will be impacted" [25] |

**What it shows.** Medicare and UnitedHealthcare disagree on who can be tested at all, not just on paperwork. The most important item, the pedigree, usually sits outside structured data. Medicare's lab program, MolDX, works through test registration and coverage rules rather than PA (partly verified; see PA_DECISION_MAP.md section 6).

### 4.5 Structured data and free text

| Example | Usually structured | Usually free text |
| :-- | :-- | :-- |
| Lumbar MRI | Diagnosis codes; prior imaging and therapy procedure codes with dates; medication orders; encounter dates | Symptom onset; failure of the 6-week trial; graded exam findings; red-flag reasoning; a call or video visit counted as re-evaluation |
| Lumbar fusion | Diagnosis codes; therapy procedure codes and dates; HbA1c and nicotine results; smoking status; imaging dates | Radiologist findings on slip and instability; surgeon addendum; limits on daily activities; reasons therapy stopped; shared decision note |
| IV iron | Ferritin, TSAT, hemoglobin with dates; diagnosis codes; medication administration records; dialysis status; ejection fraction | Intolerance or failure of oral iron; "minimal clinical response"; prescriber attestation; specialist consultation |
| BRCA | Cancer diagnosis codes and age at diagnosis; receptor results; prior germline test orders and results | Three-generation pedigree; ancestry; counseling note; how results will change care |

Source: payer text in sections 4.1 to 4.4. The split into structured and free text is KANINI analysis.

**The pattern.** Payers ask for exam findings in graded, near-structured terms (motor strength 0 to 5, reflexes 0 to 4+) [10]. Most notes do not record them that way (KANINI analysis; SME question 3).

### 4.6 Drug, medical benefit: anemia drug for kidney disease (ESA), patient not on dialysis

Original Medicare needs no prior authorization for this drug. The medical record still has to hold a set list, and each Medicare contractor writes its own list. The two contractors below cover Tennessee (Palmetto GBA, jurisdiction J) and Ohio and Kentucky (CGS, jurisdiction 15).

| | Palmetto GBA: LCD L39237 and Article A58982 | CGS: LCD L34356 and Article A56462 |
| :-- | :-- | :-- |
| Source | LCD L39237 version 13 [21]; Article A58982 version 21, revision effective 1 October 2026 [49] | Article A56462 version 38, revision effective 27 September 2026 [50] |
| Weight and dose | "weight in kilograms" and "the ESA units/kg dose" [21]; "The dosage and route of administration must be documented" [49] | "patient's weight in kilograms, ESA units administered per kilogram of body weight" [50] |
| Blood pressure | "the most recent blood pressure" showing "reasonable control" [49] | Not listed |
| Hemoglobin or hematocrit | "pretreatment Hb/HCT results" [21]; "date and results of HCT or Hb level prior to the administration of ESA therapy" [49] | "this includes Hgb/Hct" [50] |
| Iron | "iron storage laboratory results" before treatment. To continue: "a transferrin saturation of at least 20% and a ferritin level at least > 100 ng/mL must be resulted" [21] | "documentation of adequate iron stores", with no test or level named [50] |
| Other causes of anemia | "evidence of assessment ruling out other causative factors of anemia" [49] | Not listed in the documentation paragraph |
| Doses above the usual | Justification for "any ESA doses that differ from FDA label instructions" [21] | Justification for "administration of ESAs exceeding usual doses" [50] |
| On the claim | The most recent HCT or Hb: value code 48 or 49 on institutional claims, item 19 or loop 2400 MEA on professional claims. Claims without it "will be returned to the provider" [49] | The same reporting, value codes 48 and 49 and loop 2400 MEA [50] |

**What it shows.** Two contractors applying the same national program ask for different records. Palmetto names iron thresholds for continuing therapy and asks for blood pressure; CGS asks for "adequate iron stores" without a number. A tool that knows only "Medicare" would miss one list or the other.

## 5. What each channel carries today

This section describes the packages payers accept today and the standards they use.

| Channel | What the package is | Attachments | Source |
| :-- | :-- | :-- | :-- |
| Da Vinci PAS (FHIR) | A Bundle of type collection, with the Claim (`use` = preauthorization) as the first entry. Every supporting resource in the Bundle must be referenced by the Claim | Through Claim `supportingInfo`. Non-FHIR files such as PDF, CDA or JPG go in a DocumentReference. The DTR QuestionnaireResponse can be included as supporting information | [26][27][28] |
| X12 278 with X12 275 | A 278 request with a PWK segment for each attachment. PWK02 = EL (electronic), and PWK06 holds the attachment control number | An X12 275 whose TRN02 equals the 278's PWK06 | [29] |
| esMD (Original Medicare) | The X12 278 through a health information handler, matched to documents by attachment control number and NPI | X12 275, or XDR on the SOAP path. On success the response is pended with code 0U. After 2 business days without documents there is a warning (0P). After 4 business days the request is cancelled (0P) | [29] |
| Payer portal | Online form plus uploads. UnitedHealthcare's portal offers online submission and status tracking, and also lists phone, EDI and API [30]. A training deck shows an "Upload documents" step when the plan finds information missing [31] | A typical set: identifiers, codes, dates and units, site of service, the payer's questionnaire, recent notes, results, prior treatment history, a signed order. This set is reasoned from the forms above, not from one source. File types and size limits: not verified | [30][31] |
| Fax | A payer cover sheet, then the payer's request form, then attachments, then clinical notes, in the order one state Medicaid program requires [32]. Payer forms are updated often and may be barcoded [33] | Paper. A packet built for one payer cannot be reused for another (KANINI analysis) | [32][33] |
| Da Vinci CDex (payer asks for more) | The pended response names the documents by PWK or LOINC code, or with LOINC 102089-0 for a payer questionnaire. Each request becomes a CDex Task [34] | The provider returns documents with `$submit-attachment`, with a tracking id and AttachTo = preauthorization [35][36] | [34][35][36] |

**The proposed change.** CMS-0062-P proposes FHIR "in place of the X12N 278 and X12N 270/271" for PA transactions, with CDex for attachments. HIPAA covered entities would have 24 months after a final rule, and 36 months for small health plans [37][38]. It is a proposed rule only.

## 6. Denial reasons and the documentation that prevents them

### 6.1 The expert's codes, verified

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

A code has to be read together with its element.

**What CMS-0057-F adds.** From 1 January 2026, an impacted payer's denial "must include a specific reason for the denial, regardless of the method used to communicate that information" [44]. CMS says this "goes beyond using a single code set". The provider must be able to tell whether to "appeal, submit additional documentation, or identify alternative treatment options" [44]. So a bare code may not be enough on its own; the payer's free-text reason also matters (KANINI analysis).

X12 claims copyright on its code lists [39]. This document quotes only the codes needed and links to X12 for the full list.

### 6.2 Mapping reasons to prevention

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

## 7. Questions for the subject-matter expert

1. Which denial reason codes do the client's payers actually return? Is HCR03 filled in, or only free text?
2. How often do payers ask for more information, and for which services?
3. Do clinicians record graded exam findings (motor 0 to 5, reflexes 0 to 4+) in structured fields, or only in notes?
4. Is family history kept in the EHR's structured module, or in genetics notes and scanned forms?
5. Do staff send full notes, or excerpts marked against the payer's criteria?
6. Which payers accept which file types and sizes in their portals?
7. When a payer's questionnaire and its published policy disagree, which one do staff follow?
8. Who holds the client's InterQual or MCG license, and who on staff reads it today?

## 8. Not verified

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

Checked between 1 and 4 December 2026.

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
49. CMS, Article A58982 Billing and Coding: Erythropoiesis Stimulating Agents (Palmetto GBA), version 21. https://www.cms.gov/medicare-coverage-database/view/article.aspx?articleid=58982&ver=21
50. CMS, Article A56462 Billing and Coding: Erythropoiesis Stimulating Agents (ESA) (CGS), version 38. https://www.cms.gov/medicare-coverage-database/view/article.aspx?articleid=56462&ver=38
51. CareSource, Ohio Medicaid pharmacy policy IV Iron Products, OH-MED-P-366685, effective 1 July 2024. https://www.caresource.com/documents/medicaid-oh-policy-pharmacy-iv-iron-products-20240708.pdf

Prepared by NANDHU S K
