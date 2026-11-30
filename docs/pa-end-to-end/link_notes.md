# Step 0: notes on the links shared in the call

Read on 30 November 2026.

## 1. athenahealth blog: "Medical electronic prior authorization inside the EHR"

URL: https://www.athenahealth.com/resources/blog/medical-electronic-prior-authorization-inside-ehr

- **Not read.** The page returned HTTP 403 (Forbidden) to automated access. No workaround was attempted.
- **What it may contribute (not verified).** The title suggests an EHR vendor's view of medical ePA inside the EHR workflow. That would be the provider-side experience of CRD, DTR and PAS that Case A describes.
- **To use it.** Someone opens it in a browser and adds a short summary here. Vendor claims should be read as marketing unless they cite CMS or HL7.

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
- The pointer to CMS-0062-P, which matters because the prototype's use case is a drug use case and CMS-0057-F excludes drugs.

Prepared by NANDHU S K
