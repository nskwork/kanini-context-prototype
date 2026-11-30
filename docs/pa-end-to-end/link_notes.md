# Step 0: notes on the links shared in the call

Read on 30 November 2026.

## 1. athenahealth blog: "Medical electronic prior authorization inside the EHR"

URL: https://www.athenahealth.com/resources/blog/medical-electronic-prior-authorization-inside-ehr

- **How it was read.** The page returned HTTP 403 (Forbidden) to automated access, and no workaround was attempted. It was then read from a printed copy (PDF, 6 pages) supplied on 30 November 2026. The copy has two gaps at page breaks: the list of "three questions" (end of page 1) and the start of the workflow walk-through (between pages 2 and 3).
- **What it is.** An EHR vendor's blog post, dated 27 November 2026, titled "Medical ePA: How it fits inside the EHR workflow". It is aimed at payers and promotes the vendor's payer product. It is marketing, not a regulatory source.

**What it says.**

- **Example.** It uses the same example as Input A: a patient with lower back pain needs an MRI, and the clinician must first find out whether PA is required.
- **The problem.** Today the clinician leaves the EHR, logs into a payer portal, submits with whatever documentation is at hand, and often learns of a gap only after a denial. For payers this means more calls, faxes, manual reviews and resubmissions.
- **The three guides as one sequence:**
  - CRD answers "does this service require PA?" when the order is placed, through a direct API connection to the plan. It returns coverage and documentation requirements.
  - DTR shows the plan's documentation template inside the EHR, prefilled from the chart (treatments, symptoms, exams, medications). Staff complete what is missing.
  - PAS submits the request with the completed DTR documentation. The decision (approval, denial or request for more information) comes back in the EHR, with an "in progress" signal while the payer works.
- **Timeframes.** Determinations within seven calendar days, or 72 hours for urgent requests, under CMS rules for impacted payers "such as Medicare Advantage plans and Medicaid and CHIP programs". Commercial and employer plans follow separate federal and state timeframes. This matches the CMS sources and supports the correction to Input A.
- **API date.** Impacted payers have until 1 January 2027 to meet the API requirements.
- **Network model.** The vendor offers payers one FHIR-based connection to the providers on its network. The network size it states is the vendor's own figure (data as of September 2026).
- **Survey figure.** It says one in three insured adults call PA the single biggest burden of getting care, beyond cost. It links to a survey that was not checked (not verified).

**What it contributes.**

- A plain-language picture of the provider's experience of CRD, DTR and PAS inside the EHR, matching Diagram 2 and the Part 6 sequence.
- An independent restatement that the 7-day and 72-hour clocks cover Medicare Advantage, Medicaid and CHIP.
- A market signal used in Parts 4 and 5: EHR vendors are building native ePA and connecting payers through their own networks. A separate provider-side agent therefore has to add value beyond the three guides: the rule-store cross-check, channels for payers without APIs, deadline tracking, and follow-up and appeals.

## 2. CMS: Electronic Prior Authorization overview

URL: https://www.cms.gov/priorities/electronic-prior-authorization/overview (last modified 10 November 2026)

**What it says.**

- **The initiative.** CMS, health plans and certified EHR vendors are working to make ePA work for medical items and services. The call to action is to start submitting PA requests electronically in 2027.
- **Required APIs.** Certain CMS-regulated plans must implement them from 1 January 2027: Patient Access, Provider Access, Payer-to-Payer, Provider Directory and Prior Authorization.
- **Regulations listed:**
  - CMS-0057-F, effective 8 April 2024.
  - The Health Information Technology Standards final rule, effective 17 July 2024.
  - CMS-0062-P, the proposed rule on interoperability standards and PA for drugs, released 10 April 2026.
  - The FY 2027 IPPS final rule. It makes the ePA measure for hospitals and critical access hospitals an optional bonus measure for CY 2027 and mandatory from CY 2028.
  - The CY 2027 Physician Fee Schedule final rule.
- **Burden estimate.** Providers spend an average of 13 hours a week on PA requests, about $34,000 and 700 hours a year per provider.
- **Steps for providers:**
  1. Confirm readiness with the EHR vendor.
  2. Upgrade templates and workflows.
  3. Test FHIR APIs with vendors and payers.
  4. Check Part D ePA support.
  5. Train staff.
- **Testing.** It points to ONC-supported Inferno test kits for CRD, DTR and PAS.
- **Medicare fee-for-service.** It names the WISeR model, which uses technology with clinician review and includes ePA. It links the Prior Authorization and Pre-Claim Review Initiatives page.
- **Industry pledge.** It lists the June 2025 commitments:
  - standardize ePA on FHIR;
  - reduce the services subject to PA;
  - honor existing authorizations during plan changes;
  - be more transparent;
  - give real-time approvals for most requests by 2027;
  - have medical professionals review clinical denials.
- **Not on the page.** It does not list which plan types are impacted, and it does not mention X12 278 or enforcement discretion. Both come from the CMS-0057-F fact sheet and the enforcement discretion letter (sources 3 and 9 in `PA_END_TO_END.md`).

**What it contributes.**

- The official 2027 date and the provider-side call to action.
- The link between ePA and provider incentive programs (Promoting Interoperability and MIPS), which creates provider demand.
- The pointer to Inferno test kits, used in Part 6 testing.
- The pointer to CMS-0062-P, which matters when choosing a pilot service: CMS-0057-F excludes drugs until CMS-0062-P is final. This is one factor in the choice, not a constraint; the prototype's drug example was demo scope only.

Prepared by NANDHU S K
