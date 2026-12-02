# Connecting the PA agents: what exists today

A research note that complements `docs/pa-end-to-end/PA_END_TO_END.md`. That document designs the agents and their plug-in points (Parts 6 and 7). This note looks outward: which EHRs, payer systems, networks and tools the agents would actually connect to, and how. The two are kept separate; neither edits the other.

Status as of 2 December 2026. Facts come from official sources where possible: vendor developer documentation and disclosures, CMS, ONC/ASTP, HL7 and WEDI. Statements from a company's own marketing are labelled "vendor claim". Anything that could not be read is marked "not verified". No site that blocked automated access was worked around. Source numbers refer to the list at the end of this note.

## Contents

- [Summary](#summary)
- [Part 1: connecting to the EHR](#part-1-connecting-to-the-ehr)
- [Part 2: connecting to payers](#part-2-connecting-to-payers)
- [Part 3: building blocks](#part-3-building-blocks)
- [Part 4: who else is in the market](#part-4-who-else-is-in-the-market)
- [Part 5: what this means for the design](#part-5-what-this-means-for-the-design)
- [Points that affect PA_END_TO_END.md](#points-that-affect-pa_end_to_endmd)
- [Not verified](#not-verified)
- [Sources](#sources)

---

## Summary

- **EHRs.** Every major EHR checked offers a FHIR R4 API and some form of SMART app launch, so a SMART app is a realistic way in almost everywhere. CDS Hooks at order signing, the plug-in point the design relies on for the check step, was confirmed only for Epic. Epic also already runs the ePA standards (CRD, DTR, PAS) itself, as the client that calls payers [1][2].
- **Write-back is uneven.** Epic, Oracle Health and eClinicalWorks document FHIR create or update for some resources. Veradigm's FHIR API is read-only (its proprietary API can write). MEDITECH describes its FHIR APIs as view-only [1][4][7][10][11].
- **Every EHR needs per-client setup.** Health systems or practices enable each app themselves (Epic, eClinicalWorks, Oracle Health, NextGen, Veradigm). "Register once per EHR vendor" is not enough [1][3][6][9][10][11].
- **Payers are not live yet.** Most large payers say their Prior Authorization API arrives on or around 1 January 2027, and several list it as "coming soon". There is no CMS directory of payer endpoints; one is only proposed in CMS-0062-P [13][14][15][16][21].
- **X12 278 is the route that works today.** It runs through clearinghouses such as Availity and Optum, and through esMD for Original Medicare [22][23][25][26].
- **Testing is available now.** ONC's Inferno test kits cover CRD, DTR and PAS (draft versions), and WEDI publishes a free directory of payer and vendor test endpoints [27][28].

---

## Part 1: connecting to the EHR

### 1.1 What each EHR offers

| EHR | How a third-party app gets in | Standards confirmed | Built-in ePA | Writing back through FHIR | ePA certification, (g)(31) to (g)(33) |
| :-- | :-- | :-- | :-- | :-- | :-- |
| Epic | App creation and API access through Epic on FHIR (open.epic) at no charge; Vendor Services is an optional paid tier; listing in Showroom for eligible categories. Each health system downloads the app's client ID [1][3] | SMART EHR launch; CDS Hooks order-select, order-sign and patient-view; FHIR R4; US Core 8 (USCDI v5); bulk data; Da Vinci CRD, DTR and PAS [1][2][3] | Yes: the EHR sends CRD, DTR and PAS requests to payers [2] | Create for some resources, including Observation, DocumentReference (clinical notes), Condition, Communication and QuestionnaireResponse [1] | Not verified |
| Oracle Health (Cerner) | Developer program and Code Console; Oracle Healthcare Marketplace through Oracle PartnerNetwork. Each client contracts and implements. Published optional fees include OPN membership ($500) and environment access ($5,000); separate certified-API fees for providers [4][5] | SMART (v1 and v2 scopes); FHIR R4; US Core; bulk data [4]. CDS Hooks and Da Vinci: not verified | Not verified (e-prescribing marketing mentions prior authorizations, likely for drugs; vendor claim) | Create or update for Observation, DocumentReference, Communication, Coverage, MedicationRequest, QuestionnaireResponse and others; not ServiceRequest or Claim [4] | The vendor's disclosure lists (g)(10) and no (g)(31) to (g)(33) [5] |
| athenahealth | Marketplace and developer documentation are behind a login or block automated access; approval steps not verified | SMART EHR and standalone launch; FHIR R4; US Core 3.1.1 and 6.1.0; bulk data, per its published capability statement [6] | Not verified | Only QuestionnaireResponse create listed in the FHIR capability statement [6] | Not verified |
| eClinicalWorks | Developer portal and App Gallery: register, test in a sandbox, publish, then share an activation code; each practice activates the app. Write access needs a signed contract and pricing agreement [7] | SMART EHR and standalone launch; backend and bulk export; FHIR R4; US Core 6.1.0 [7] | Not verified | 21 create and 6 update APIs, including DocumentReference, Coverage, ServiceRequest and MedicationRequest (contract needed) [7] | The vendor's November 2026 disclosure lists (g)(10) and no (g)(31) to (g)(33) [8] |
| MEDITECH Expanse | Greenfield Workspace sandbox (register for OAuth credentials) and the MEDITECH Alliance partner program [9] | FHIR R4 US Core APIs, described as view-only and for patient workflows; scheduling APIs [9]. Provider SMART launch and CDS Hooks: not verified | Not verified | Not documented; FHIR described as view-only [9] | Not verified |
| NextGen | API Developer Program: free for clients' own use; a distributor program with variable fees, higher for read and write. Clients grant access to each app in the client portal [10] | FHIR DSTU2 and R4 patient-access APIs; a large proprietary REST API [10]. SMART EHR launch and CDS Hooks: not verified | Not verified | Through the proprietary API ("read and write" apps); FHIR write not verified [10] | The vendor's disclosure lists (g)(10) and no (g)(31) to (g)(33) [10] |
| Veradigm | Developer program and App Expo; clients license apps in a license management portal; per-client activation. Plans from free to $4,500 a quarter; proprietary API fees per connection [11] | FHIR R4; US Core 3.1.1 and 6.1; SMART patient and provider launch; bulk export [11] | Not verified | FHIR is read-only; the proprietary Unity API can write, for example notes [11] | Not verified |

ONC's certification criteria for the ePA standards in EHRs are (g)(31) CRD, (g)(32) DTR and (g)(33) PAS, effective with HTI-4 on 1 October 2025 [12]. The official certified product list (CHPL) needs an API key for automated queries, so certification was checked only through vendors' own disclosures. Three vendors' disclosures do not list these criteria; the rest are not verified.

### 1.2 What this means for each plug-in point

| Plug-in point (from PA_END_TO_END.md Part 6) | Where it is realistic today |
| :-- | :-- |
| CDS Hooks at order signing | Confirmed only for Epic [1]. For other EHRs it is not verified, so the check step may need to start from a SMART app or a worklist instead |
| SMART app inside the EHR | Supported in some form by all seven EHRs checked; provider-facing launch confirmed for Epic, athenahealth, eClinicalWorks and Veradigm [1][6][7][11] |
| FHIR API | Reading is broadly available; writing back an authorization is limited and EHR-specific [1][4][7] |
| REST or proprietary API | Needed for write-back on NextGen and Veradigm [10][11] |
| MCP server | Epic plans "Agent Factory" connectors for outside agents in the first quarter of 2027 (pre-release, subject to change) [2]. Its current open.epic MCP server serves documentation only, not patient data [3] |

---

## Part 2: connecting to payers

### 2.1 Payer ePA (FHIR) APIs

| Payer | What the official page says | How a provider-side app gets access |
| :-- | :-- | :-- |
| UnitedHealthcare | Prior Authorization API (CRD, DTR, PAS) marked "coming soon" [13] | Not verified |
| Optum (UnitedHealth Group) | "Optum Real" Prior Authorization API, one FHIR API for CRD, DTR and PAS, marked "coming soon" (vendor claim) [23] | Developer portal account [23] |
| Elevance (Anthem) | The Prior Authorization API "will be implemented … by 1/1/27" [14] | Developer registration; production credentials "can take several weeks" [14] |
| Aetna | "Effective January 1, 2027, the PA API will be available", reachable "either directly or through your EHR" [15] | Developer portal (content not readable; not verified) |
| Blue Cross NC | Lists a Prior Authorization API product for coverage checks, required documentation and status [16] | Payers, providers and third-party developers register; review takes about 10 business days [16] |
| Kaiser Permanente | Self-reported: CRD and DTR in production on 1 January 2027 [28] | Not verified |
| Molina, Florida Blue | Developer portals list other interoperability APIs, but no Prior Authorization API yet [17][18] | Self sign-up for the APIs listed [17][18] |
| Cigna, Humana, Centene | Developer portals could not be read (they load only in a browser); not verified. Cigna routes PA through EviCore, which says it gives plans DTR and PAS APIs (vendor claim) [19] | Not verified |

- **No endpoint directory yet.** CMS-0062-P proposes that impacted payers report their API endpoints and registration documents to CMS for central publication. It was still a proposed rule in CMS's November 2026 summary [20][21].
- **Pledges are not live systems.** CMS's Health Tech Ecosystem lists early-adopter ePA pledges from payers including Aetna, Cigna, Elevance, Humana and UnitedHealthcare; networks including CommonWell, eHealth Exchange, Kno2 and b.well; and EHRs including athenahealth, eClinicalWorks, Epic, MEDITECH and Oracle [22].
- **How apps register with payers** is set by each payer. No CMS rule on it was found. The Inferno test kits test SMART Backend Services and UDAP security, which suggests these are the expected options [27].

### 2.2 Clearinghouses and networks (X12 278 and FHIR)

| Organisation | X12 278 | FHIR ePA | How a vendor joins |
| :-- | :-- | :-- | :-- |
| Availity | Yes: multi-payer front door, by portal, trading partner, X12 or API (vendor claim) [24] | "Prior Authorization Connectivity Hub" that routes FHIR requests to payers' CRD, DTR and PAS (vendor claim) [24] | Developer portal: register an app; a sandbox plan is approved automatically; production through sales [25] |
| Optum (Change Healthcare) | Yes: a Prior Authorization API that takes X12 278 content as JSON; sandbox available; production needs a contract [23] | "Coming soon" (above) | Developer portal account [23] |
| Waystar | Authorization product (vendor claim); also an esMD handler [26] | Self-reported: CRD, DTR and PAS testing ready April 2026 [28] | Partner programme; no public API documents found |
| Surescripts | Pharmacy-benefit ePA inside e-prescribing; not medical-benefit PAS [29] | No | Network Alliance Partner Program [29] |
| Experian Health | Authorization product (vendor claim) | Not verified | Sales contact only |
| CoverMyMeds | Site blocked automated access; not verified | Not verified | Not verified |

### 2.3 Medicare esMD (Original Medicare)

- **Who can submit.** Providers submit through a Health Information Handler (HIH), or build their own gateway and register as one [30]. CMS lists 18 handlers, including Inovalon, MRO, CIOX, Waystar, Craneware and Claim MD [30].
- **Becoming a handler** means signing the esMD HIH agreement, submitting an onboarding form with self-test results, and running a CONNECT-compatible gateway [31].
- **Technical requirements** include an HL7 OID, a TLS certificate and a gateway endpoint. Transport is XDR, or X12 278 and 275 over CONNECT using the CAQH CORE profile. There is a newer CAQH CORE REST option with OAuth, and an esMD FHIR "pull" option [32].
- **No CMS-run handler.** CMS's own handler service ended on 14 September 2025. A no-cost FHIR pilot (PCG-FHIR) exists, but its page was last updated in September 2024 [31][33].

### 2.4 Testing

- **Inferno test kits** (ONC/ASTP), all marked draft and last updated 3 November 2026 [27]:
  - CRD v0.15.0, for STU 2.0.1 and 2.2.1;
  - DTR v0.18.1, for 2.0.1 and 2.2.0;
  - PAS v0.16.0, for 2.0.1 and 2.2.1.
- **WEDI testing directory** [28]: free; about 38 self-reported entries giving versions, readiness dates and test endpoints, for organisations including Availity, Optum, Kaiser, BCBS NC, BCBS Michigan, Wellmark, Oracle and Smile.
- **Public test endpoint:** at least one vendor (Smile) lists public CRD and PAS test endpoints [28]. They were not called.
- **Industry testing event:** ONC and CMS announced an ePA industry testing initiative in November 2026, and state that testing is not certification [12].

---

## Part 3: building blocks

### 3.1 Open-source components

| Component | Licence | Latest release | Use in the agents |
| :-- | :-- | :-- | :-- |
| SMART on FHIR JavaScript client (`fhirclient`) | Apache 2.0 | 3.0.2, 16 November 2026 [34] | The SMART app inside the EHR |
| HAPI FHIR (Java) | Apache 2.0 | 9.0.0, 18 November 2026 [35] | A FHIR server or client for building and testing |
| CQL engine and translator (Java) | Apache 2.0 | 5.8.0, 25 November 2026 [36] | Running the payer's form logic (DTR prefill) |
| Clinical reasoning library (Java) | Apache 2.0 | 4.17.0, 26 November 2026 [37] | Questionnaire operations used by DTR |
| CQL engine (JavaScript, `cql-execution`) | Apache 2.0 | 3.3.2, 3 June 2026 [38] | DTR prefill in a browser app |
| CDS Hooks specification and sandbox | Specification published; sandbox online [39] | 2.0.1 (current) | Testing the order-time check |

The HL7 Da Vinci reference implementations for CRD, DTR and PAS are linked from each guide, but their repositories and support pages could not be reached (login required, or access refused in this environment). Their licence and maintenance status are not verified.

### 3.2 MCP servers for health data

- **The standard.** The MCP specification's current version is 2026-07-28. Authorization is optional. When it is used, the server acts as an OAuth 2.1 resource server and must publish protected-resource metadata. A separate page sets out security best practices, such as no token passthrough [40].
- **The registry.** The official MCP registry is in preview. A listing means the namespace was verified, not that the server was vetted [41].
- **Vendor and community servers:**
  - **AWS:** a HealthLake MCP server with read and write FHIR tools and a read-only mode (vendor claim) [42].
  - **Google:** FHIR tools through its MCP Toolbox, under pre-release terms (vendor claim) [43].
  - **Medplum:** a hosted MCP server with OAuth login (vendor claim) [44].
  - **Epic:** today's MCP server serves documentation only; connectors for outside agents are planned (Part 1.2) [2][3].
  - **Community:** several FHIR servers in the registry are at early versions. They are not vetted and are unsuitable for patient data without review [41].

### 3.3 Cloud FHIR platforms

| Platform | FHIR | SMART | Source |
| :-- | :-- | :-- | :-- |
| Google Cloud Healthcare API | DSTU2, STU3, R4 | Standalone launch | [45] |
| Azure Health Data Services | R4 (4.0.1), STU3 | SMART v1 and v2 scopes through Microsoft Entra ID | [46] |
| AWS HealthLake | R4 | SMART-enabled data stores | [47] |

### 3.4 Document AI for faxed or scanned records

| Service | What it reads | HIPAA | Caveat stated by the provider |
| :-- | :-- | :-- | :-- |
| Google Document AI | Printed and handwritten text in many languages; forms; custom extractors | Covered by the Google Cloud BAA [48] | Offers a human "validation and correction" step [48] |
| Azure AI Document Intelligence | Printed and handwritten text; layout; insurance cards | Microsoft offers a BAA for in-scope services; whether this service is in scope is not verified [49] | None found |
| AWS Textract | Text and layout | On the AWS HIPAA-eligible list [50] | None found |
| AWS Comprehend Medical | Medical terms, with ICD-10-CM, RxNorm and SNOMED CT codes | On the AWS HIPAA-eligible list [50] | "Not a substitute for professional medical advice"; advises human review before use in care [51] |

None of these publishes an accuracy figure for prior authorization documents. This matches PA_END_TO_END.md Part 7.4: a person checks every extracted fact.

---

## Part 4: who else is in the market

Categories with a few well-known examples, from each company's own site. All are vendor claims. No ranking or recommendation is implied.

| Category | Examples |
| :-- | :-- |
| EHR-built ePA | Epic: health systems live with CRD checks with payers including UnitedHealthcare and Aetna (August 2026) [52] |
| Clearinghouse and revenue-cycle PA tools | Availity; Waystar ("automates the entire prior authorization process") [24][26] |
| Standalone PA automation | Myndshft (medical and pharmacy PA); Infinitus (AI voice agents for PA follow-up calls) [53][54] |
| Payer utilization management | Cohere Health; Optum InterQual; MCG [55][56][57] |
| Pharmacy-benefit ePA | Surescripts [29] |

---

## Part 5: what this means for the design

KANINI analysis, based on the facts above.

1. **Lead with a SMART app; add CDS Hooks where the EHR supports it.** SMART launch is the common ground across EHRs. Order-time CDS Hooks is confirmed only for Epic, where Epic already runs CRD, DTR and PAS itself.
2. **On Epic, add what Epic does not do.** Epic already calls payers' ePA services, so the agents' value there is what the main document lists: fallback channels, deadlines, requests for more information, appeals and chart evidence (Part 5 of PA_END_TO_END.md).
3. **Plan setup for each client, not once per vendor.** Every EHR checked needs each health system or practice to enable the app. Some charge fees, and some need a contract for write access.
4. **Write-back differs by EHR.** Recording the authorization on the order is possible on some EHRs through FHIR. On others it needs a proprietary API, or is not documented.
5. **For payers in 2027, start through a hub and test now.** Payer ePA APIs are only arriving, with no central directory. A pilot could:
   - route through a clearinghouse hub that already reaches many payers;
   - keep X12 278 as the working fallback;
   - test against the Inferno kits and the endpoints in the WEDI directory now.
6. **Original Medicare: partner, do not build.** Becoming an esMD handler means agreements and gateway infrastructure, and CMS no longer runs its own handler. Partnering with one of the 18 listed handlers is the shorter path.
7. **Treat MCP as early.** The registry is in preview and EHR connectors are only announced. Use OAuth as the specification describes, keep servers read-only where possible, and keep a person approving every submission.

---

## Points that affect PA_END_TO_END.md

These are listed here, not edited into the main document.

- **"Registered once with each EHR vendor"** (PA_END_TO_END.md Part 6; deck slide 18, delivery panel) is too simple. Every EHR checked needs each health system or practice to enable the app, and some need contracts or fees (Part 1.1).
- **CDS Hooks "in any EHR that supports CDS Hooks"** (Part 6) holds, but support was confirmed only for Epic. The deck's "Any EHR" label for CDS Hooks plus SMART should read "EHRs that support it".
- **Epic's native ePA** is now confirmed from Epic's own documentation [2], which strengthens the point the main document made from a vendor blog [65 in that document].
- **esMD:** CMS's own handler service ended on 14 September 2025 [31]. The main document's esMD route still holds, through a listed handler.

---

## Not verified

- **Certification:** which EHRs are certified to (g)(31) to (g)(33). CHPL needs an API key for automated access; only vendor disclosures were read.
- **EHR standards support:** CDS Hooks and Da Vinci support at Oracle Health, athenahealth, eClinicalWorks, MEDITECH, NextGen and Veradigm.
- **Native ePA** at all EHRs except Epic.
- **athenahealth:** app approval process and fees; its website blocked automated access.
- **Payer portals:** the ePA plans of Cigna, Humana and Centene, and the details of Aetna and Kaiser. These portals load only in a browser.
- **Da Vinci reference implementations:** repositories and support pages could not be reached.
- **Pharmacy ePA:** whether Surescripts or CoverMyMeds support FHIR PAS for drugs under the medical benefit; CoverMyMeds blocked automated access.
- **Azure Document Intelligence:** whether it is on Microsoft's HIPAA in-scope list.
- **Epic's MCP connectors:** details beyond Epic's own pre-release note.
- **WEDI directory:** entries are self-reported by each organisation, and some cells could not be read.

---

## Sources

All accessed 2 December 2026.

1. Epic, Epic on FHIR: resources and documentation. https://fhir.epic.com/
2. Epic, Epic on FHIR documentation: CDS Hooks, CMS-0057 prior authorization playbook, Agent Factory connectors (updated 18 November 2026). https://fhir.epic.com/Documentation?docId=cds-hooks
3. Epic, open.epic: USCDI v5 and US Core 8; open.epic MCP server. https://open.epic.com/
4. Oracle Health, Millennium Platform R4 APIs (23 April 2026). https://docs.oracle.com/en/industries/health/millennium-platform-apis/mfrap/r4_overview.html
5. Oracle Health, developer API fees and certified health IT disclosures. https://www.oracle.com/health/developer/api/ and https://www.oracle.com/health/certified-health-it/
6. athenahealth, FHIR R4 capability statement and SMART configuration. https://api.platform.athenahealth.com/fhir/r4/metadata
7. eClinicalWorks, developer portal: getting started and documentation. https://fhir.eclinicalworks.com/ecwopendev/
8. eClinicalWorks, certified EHR technology disclosure (November 2026). https://www.eclinicalworks.com/resources/certified-ehr-technology/
9. MEDITECH, Greenfield Workspace and MEDITECH Alliance. https://ehr.meditech.com/ehr-solutions/greenfield-workspace
10. NextGen, API developer program and certification disclosures. https://www.nextgen.com/api and https://www.nextgen.com/certifications-and-cost-disclosures
11. Veradigm, developer program: FHIR and Unity guides. https://developer.veradigm.com/
12. ASTP/ONC, test methods for 170.315(g)(31), (g)(32), (g)(33); HTI-4; ePA industry testing news (12 November 2026). https://healthit.gov/
13. UnitedHealthcare, interoperability APIs. https://www.uhc.com/legal/interoperability-apis
14. Elevance (Anthem), developers page and endpoint support document v15.0. https://www.anthem.com/developers
15. Aetna, OfficeLink Updates, September 2026. https://www.aetna.com/content/dam/aetna/pdfs/olu/officelink-updates-september-2026-olu.pdf
16. Blue Cross NC, API access. https://www.bluecrossnc.com/policies-best-practices/api-access
17. Molina Healthcare, interoperability developer portal. https://developer.interop.molinahealthcare.com/
18. Florida Blue, interoperability developer portal. https://developer.bcbsfl.com/interop/interop-developer-portal/
19. EviCore/Evernorth, interoperability white paper (June 2026); vendor claim.
20. CMS, CMS-0062-P policy page (modified 8 October 2026). https://www.cms.gov/initiatives/burden-reduction/overview/interoperability/policies-regulations/cms-interoperability-standards-prior-authorization-drugs-proposed-rule-cms-0062-p
21. CMS, electronic prior authorization: industry commitments, finalized and proposed rulemaking (November 2026). https://www.cms.gov/files/document/electronic-prior-authorization-industry-commitments-finalized-proposed-rulemaking.pdf
22. CMS, Health Technology Ecosystem: electronic prior authorization pledges (modified 27 November 2026). https://www.cms.gov/initiatives/health-technology-ecosystem/overview/early-adopters-all-pledgees/additional-use-case/additional-use-case-electronic-prior-authorization
23. Optum, developer portal: Prior Authorization API (X12 278 as JSON) and Optum Real Prior Authorization API. https://developer.optum.com/
24. Availity, CMS-0057-F interoperability suite and end-to-end authorizations (modified 5 November 2026). https://www.availity.com/cms-0057-f-interoperability-suite/
25. Availity, developer portal: getting started. https://developer.availity.com/partner/gettingstarted
26. Waystar, authorizations (modified 10 July 2026). https://www.waystar.com/our-platform/financial-clearance/authorizations/
27. ASTP/ONC, Inferno test kits for Da Vinci CRD, DTR and PAS (3 November 2026). https://inferno.healthit.gov/test-kits/davinci-crd/
28. WEDI, CMS-0057-F testing directory (modified 30 November 2026). https://www.wedi.org/2026/02/11/wedi-testing-directory/
29. Surescripts, electronic prior authorization (modified 27 October 2026). https://surescripts.com/products/electronic-prior-authorization
30. CMS, esMD for Medicare providers and suppliers (modified 24 September 2026). https://www.cms.gov/data-research/computer-data-systems/esmd/esmd-medicare-providers-and-suppliers
31. CMS, esMD Health Information Handlers (modified 2 September 2026). https://www.cms.gov/data-research/computer-data-systems/esmd/esmd-health-information-handlers
32. CMS, esMD HIH Implementation Guide AR2026.10.0 (17 July 2026). https://www.cms.gov/files/document/esmd-hih-implementation-guide.pdf
33. CMS, Provider Compliance Group FHIR (PCG-FHIR). https://www.cms.gov/data-research/computer-data-systems/electronic-submission-medical-documentation-esmd/provider-compliance-group-fast-healthcare-interoperability-resources-pcg-fhir
34. npm, `fhirclient` package. https://www.npmjs.com/package/fhirclient
35. Maven Central, HAPI FHIR (ca.uhn.hapi.fhir). https://hapifhir.io/
36. Maven Central, CQL engine (org.cqframework). https://central.sonatype.com/namespace/org.cqframework
37. Maven Central, clinical reasoning (org.opencds.cqf.fhir). https://central.sonatype.com/namespace/org.opencds.cqf.fhir
38. npm, `cql-execution` package. https://www.npmjs.com/package/cql-execution
39. HL7, CDS Hooks 2.0; CDS Hooks sandbox. https://cds-hooks.hl7.org/ and https://sandbox.cds-hooks.org/
40. Model Context Protocol specification 2026-07-28: authorization and security best practices. https://modelcontextprotocol.io/specification/latest
41. Model Context Protocol registry (preview). https://modelcontextprotocol.io/registry/about
42. AWS, HealthLake MCP server. https://awslabs.github.io/mcp/servers/healthlake-mcp-server
43. Google Cloud, Healthcare API prebuilt tools with MCP Toolbox (updated 1 December 2026). https://docs.cloud.google.com/healthcare-api/docs/tutorials/pre-built-tools-with-mcp-toolbox
44. Medplum, MCP documentation. https://www.medplum.com/docs/ai/mcp
45. Google Cloud, Healthcare API FHIR concepts and SMART on FHIR. https://cloud.google.com/healthcare-api/docs/concepts/fhir
46. Microsoft, Azure Health Data Services FHIR features and SMART on FHIR (2026). https://learn.microsoft.com/azure/healthcare-apis/fhir/
47. AWS, HealthLake developer guide and SMART on FHIR reference. https://docs.aws.amazon.com/healthlake/latest/devguide/what-is.html
48. Google Cloud, Document AI and HIPAA compliance (updated November 2026). https://cloud.google.com/security/compliance/hipaa
49. Microsoft, Azure AI Document Intelligence (8 September 2026) and HIPAA offering. https://learn.microsoft.com/azure/ai-services/document-intelligence/
50. AWS, HIPAA eligible services reference (16 November 2026). https://aws.amazon.com/compliance/hipaa-eligible-services-reference/
51. AWS, Comprehend Medical developer guide. https://docs.aws.amazon.com/comprehend-medical/
52. Epic, newsroom: real-time prior authorization checks (17 August 2026); vendor claim. https://www.epic.com/epic/newsroom
53. Myndshft, website; vendor claim. https://www.myndshft.com/
54. Infinitus, website; vendor claim. https://www.infinitus.ai/
55. Cohere Health, website; vendor claim. https://www.coherehealth.com/
56. Optum, InterQual; vendor claim. https://www.optum.com/
57. MCG, Indicia; vendor claim. https://www.mcg.com/

Prepared by NANDHU S K
