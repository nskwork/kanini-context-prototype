---
title: "Prior authorization, end to end"
subtitle: "How prior authorization works across payer types, where the work is still manual, and a proposed agent design to automate it"
author: "Prepared by NANDHU S K"
date: "Status as of 2 December 2026, updated 6 December 2026"
---

## About this report

This report describes how prior authorization works from the moment a service is ordered to the final decision, for each type of health plan in the US, and proposes a set of agents to automate the work. It is a design document. Apart from the existing prototype described in section 2, nothing in it has been built.

Facts come from primary sources: federal regulations, CMS guidance, HL7 implementation guides, state statutes, and vendors' technical documentation. Bracketed numbers refer to the source list at the end. Points that could not be confirmed are listed in section 14.

In the figures, dark blue marks work done by an agent, green marks a human decision, white boxes mark manual work, grey marks the payer or another external system, and light blue marks the client's own data.

## 1. Summary

Prior authorization (PA) is still largely manual. Clinic staff look up payer-specific rules, copy clinical notes into payer portals or fax forms, and chase decisions. US physicians report an average of 40 PA requests and 13 hours of physician and staff time a week on it [28].

KANINI's PA prototype automates the first step. Given an order, it determines whether PA is required and whether the payer's criteria are met, using a reviewed set of payer rules. Gathering evidence, submitting, tracking the response and following up are still done by hand.

How the remaining steps work depends on the type of plan. US plans fall into three routes:

- **ePA payers.** Medicare Advantage, Medicaid and CHIP managed care, and plans sold on healthcare.gov. Under CMS-0057-F they must offer an electronic PA API from 1 January 2027, and most must already decide within 72 hours (urgent) or 7 calendar days (standard) [3]. State-run Medicaid joins this group in 2027.
- **Private payers.** Employer and commercial plans. No federal ePA mandate applies. Each insurer sets its own rules and channels, and most requests still go through payer websites, fax and phone [26].
- **Medicare and Medicaid.** The programs the government runs itself. Original Medicare requires PA only for listed services, submitted through its esMD system, and state-run Medicaid uses its own portals and forms until 2027, although the 72-hour and 7-day decision clocks already apply to it from 2026 [46][56][66].

The proposed design is a set of agents on a shared platform: one checks whether PA is needed and assembles the evidence, one submits through whichever channel the payer accepts, one tracks the response and handles follow-up, and, for health plans only, one reviews incoming requests. A clinician or staff member approves every submission, and no denial is issued or accepted without a human decision.

The recommendation is to start on the provider side with the ePA route. The deadline and the standards are fixed, EHR certification and a CMS measure push clinics toward ePA in 2027 and 2028, and the same agents can reach the other two routes by adding submission paths rather than new products. The main risk is that some EHRs already run ePA natively; on those sites the agents have to earn their place on what the EHR does not cover: payers without an API, deadlines, requests for more information, and appeals.

Four decisions are needed: whether to start with providers or payers (and with which client), whether to build one agent or a set, which route and agent to build first, and which service to pilot.

## 2. The prior authorization workflow

![](diagrams/d01_journey.svg)

*Figure 1. The five steps of prior authorization and the possible outcomes.*

Prior authorization is the payer's approval, before care is delivered, that a service meets its coverage rules. Every request passes through five steps:

1. **Check.** Determine whether PA is required for this service under this patient's plan, and what documentation the payer expects.
2. **Gather.** Collect the supporting evidence from the chart: clinical notes, test results, prior treatments.
3. **Submit.** Send the request through a channel the payer accepts.
4. **Response.** The payer approves, partially approves, denies, or pends the request and asks for more information.
5. **Follow-up.** Track decision deadlines and status, answer requests for information, and resubmit or appeal after a denial.

A request for more information sends the work back to step 2, and this loop is where many requests stall. Some work also falls outside a single pass. Before step 1, staff verify coverage and find out whether the plan has delegated PA to a utilization management vendor or medical group. After the first decision there can be concurrent review during an inpatient stay, retrospective requests made after care, and changes to a request already submitted [73].

### What already exists

The KANINI PA prototype covers step 1. It answers two questions deterministically from 19 reviewed rules: does this order need PA, and are the criteria met? The rules include Tennessee and Ohio local coverage determinations and billing articles, UnitedHealthcare's Medicare Advantage PA list and step therapy rule, the Medicare Advantage decision-timeframe regulations, and every Original Medicare PA program. Alongside the answer it returns the evidence used, the facts still missing, the payer's documentation form, the decision clock and the payer's submission channels. It does not submit, track or appeal. Its demonstration case, ESAs and IV iron, was chosen for the demo only and is not a recommendation for the pilot.

The prototype's repository calls its rule store "KANINI Context". In this report that store is called the client's rule store, to keep it distinct from KANINI Context, the build-time library described in section 11.

## 3. Three routes

![](diagrams/d02_which_route.svg)

*Figure 2. The three routes: which plans belong to each, how requests are sent, and what changes in 2027.*

The routes describe how a request travels, not which program pays for the care. The Medicare and Medicaid route covers only the programs the government runs itself. Medicare Advantage plans are private insurers that provide Medicare benefits and fall under the federal rule, while Original Medicare is run by CMS through regional Medicare Administrative Contractors (MACs) and is explicitly outside it [2][66]. Medicaid and CHIP managed care plans are likewise run by private insurers and are on the ePA route. State-run Medicaid and CHIP fee-for-service programs are covered by the rule's decision deadlines from 2026 but keep their own portals and forms until their API is due in 2027 [3][21][23].

### What CMS-0057-F requires, and of whom

CMS-0057-F applies to "impacted payers": Medicare Advantage organizations, state Medicaid and CHIP fee-for-service programs, Medicaid managed care plans, CHIP managed care entities, and qualified health plan issuers on the federally facilitated exchanges [2][3]. The obligations fall on these payers, not on clinics:

- decide expedited requests within 72 hours and standard requests within 7 calendar days, from 1 January 2026 (exchange plans are exempt from this provision);
- give a specific reason for every denial;
- offer a Prior Authorization API from 1 January 2027, by rating period for managed care and by plan year for exchange plans [3][66].

CMS recommends, but does not yet require, the HL7 Da Vinci implementation guides for the API: Coverage Requirements Discovery (CRD), Documentation Templates and Rules (DTR) and Prior Authorization Support (PAS). The proposed rule CMS-0062-P would make them required from 1 October 2027 and would bring drugs into scope; drugs are currently excluded [11][12][67].

Clinics are not obliged to use the API, but the pressure on them is growing. EHRs can now be certified for CRD, DTR and PAS under HTI-4, and the CMS electronic prior authorization measure for hospitals and MIPS clinicians is optional with bonus points in 2027 and mandatory from 2028 [13][15].

### When ePA applies

A request can use ePA when three conditions hold: the patient's plan is on the ePA route, the service is not a drug, and that payer's API is live. In every other case, which includes private payers, Original Medicare, state-run Medicaid before 2027, drugs, and any ePA payer whose API is not ready, the request goes through the payer's other channels: an X12 278 transaction through a clearinghouse, the payer's website, fax or phone, or esMD for Original Medicare.

### How the routes differ at each step

| Step | ePA payers | Private payers | Medicare and Medicaid |
| :-- | :-- | :-- | :-- |
| Check | CRD returns the answer when the order is signed (from 2027) | Staff read each payer's PA lists, policies and criteria | Medicare program lists and local coverage determinations |
| Gather | DTR questionnaire, prefilled from the chart | Whatever each payer's policy asks for | The program's documentation checklist |
| Submit | PAS; until the API is live, website, fax or X12 278 | Mostly payer websites: about 16 minutes each, 24 by phone or fax | esMD through a CMS-listed handler; for the hospital outpatient program also a MAC portal, fax or mail |
| Response | Electronic, with a specific reason for any denial | Same channel as the request | Decision letter with a unique tracking number |
| Deadline | 72 hours urgent, 7 days standard (not exchange plans) | Employer plans under ERISA: 72 hours urgent, 15 days standard | Mostly 7 calendar days; a non-affirmation is resubmitted, not appealed |

<p class="source">Sources: [3][5][6][7][26][45][46][47][48][49].</p>

## 4. Knowing each payer's documentation requirements

![](diagrams/d03_requirements.svg)

*Figure 3. Where documentation requirements come from on each route.*

The same service can need different evidence at different payers; subject-matter experts consulted for this work described one MRI order that required different documentation at four payers. Where those requirements come from depends on the route.

For ePA payers, the payer supplies them directly. When the order is signed, the EHR calls the payer's CRD service, which states whether PA is required and what documentation is needed. The payer's DTR questionnaire then supplies the specific questions for that service, and the EHR prefills what the chart already contains [5][6].

Private payers publish their requirements as PA lists, medical policies, and often licensed criteria such as InterQual or MCG [32][33][35]. None of this is in a standard machine-readable form, so it has to be read, reviewed and loaded into the client's rule store with its source, and kept current as payers revise their policies.

Original Medicare publishes a fixed list of services for each PA program, and the local coverage determinations (LCDs) issued by each MAC specify the records required [46][47]. The prototype's rule store already covers every Original Medicare PA program.

The Check and Gather agent uses whichever source applies, compares the chart against the requirements, and flags missing items before a clinician reviews the request. Where a payer offers CRD, its answer takes precedence. If it disagrees with the client's rule store, the discrepancy goes to staff and to whoever maintains the rules, since it usually means the payer has changed its policy.

## 5. The ePA route

![](diagrams/d04_route_a.svg)

*Figure 4. The ePA route: the manual process today and the agent-assisted process.*

This route covers Medicare Advantage, Medicaid and CHIP managed care, exchange plans on healthcare.gov, and, from 2027, state-run Medicaid and CHIP [2][66]. It is the only route with a mandated end-to-end electronic standard. CRD answers at order signing, DTR supplies and prefills the payer's questions, and PAS carries the request and returns the decision [5][6][7]. When the payer needs more, it requests documents through the CDex guide and receives them the same way [106].

Until a payer's API is live, staff look up its PA list, transcribe chart notes into its form, submit by website, fax or X12 278, and track the 72-hour and 7-day deadlines manually.

With the agents, the Check and Gather agent calls CRD as the order is signed and prefills the DTR questionnaire from the chart. The clinician reviews and signs the answers, and staff approve the submission. The Submit agent sends it through PAS, and the Response and Follow-up agent records the decision in the EHR where the EHR accepts write-back, or in the agents' own work list where it does not. It also tracks deadlines, answers CDex requests and drafts appeals for staff to review.

Payer readiness is uneven. Aetna, Elevance and Kaiser Permanente publish 1 January 2027 for their APIs, UnitedHealthcare and Optum list them as "coming soon", and others publish nothing yet [C13][C14][C15][C23]. Until a payer is live, the Submit agent falls back to X12 278 through a clearinghouse.

## 6. The private payer route

![](diagrams/d05_route_b.svg)

*Figure 5. The private payer route: the manual process today and the agent-assisted process.*

No federal ePA rule covers employer and commercial plans, so each insurer sets its own process. For employer plans, ERISA requires a decision within 72 hours for urgent requests and 15 days for other pre-service requests [45]. Some states set tighter limits; Washington, for example, requires 3 calendar days for electronic requests and 1 for urgent ones [37].

There is no single submission format. Payers accept some combination of their own website, a shared multi-payer portal such as Availity, X12 278 through a clearinghouse, phone and fax [26][30][32][33]. HIPAA names X12 278 as the standard electronic transaction for PA, but payer support for it, and especially for attachments, varies [8][26]. Portals remain the most common channel, at about 16 minutes per request, against 24 minutes by phone or fax [26].

This is where most manual work sits. Staff read each payer's lists and policies, assemble the evidence each one expects, and type requests into portals one at a time. The agents replace the reading with the client's rule store, match the chart against the payer's documentation list, and, after staff approval, submit X12 278 through a clearinghouse. Where a payer accepts only its website or fax, the agent prepares a complete package for staff to send. The agents never automate payer portals: access agreements such as Availity's prohibit bots and allow suspension and legal action [30].

If CMS-0062-P is finalized as proposed, the Da Vinci standards would replace X12 278 as the HIPAA standard for PA transactions across all covered entities, bringing private payers onto the same standards as the ePA route [67].

## 7. The Medicare and Medicaid route

![](diagrams/d06_route_c.svg)

*Figure 6. The Medicare and Medicaid route: the manual process today and the agent-assisted process.*

Original Medicare uses PA only within named programs, each with a fixed list of services, such as certain hospital outpatient procedures and some durable medical equipment [46][47][49]. MACs review the requests [55], mostly within 7 calendar days, or 2 business days when expedited [47][49]. An approval carries a unique tracking number that must appear on the claim; for hospital outpatient services it is valid for 120 days [48]. A non-affirmation cannot be appealed. The provider can resubmit, and appeal rights start only after a claim is denied [48][63].

For the hospital outpatient program, providers send requests to their MAC through its portal, esMD, fax or mail [48]. esMD, Medicare's electronic submission system, has replaced mail and fax for PA documentation in several programs and accepts X12 278 requests [56][57]. Providers cannot connect to esMD directly; they go through one of the 18 health information handlers that CMS lists, or become one. CMS stopped operating its own handler service in September 2025 [C30][C31]. CMS is piloting FHIR services for Original Medicare, but no production FHIR PA interface was found [58][123].

State-run Medicaid programs use their own portals and forms today; California's Medi-Cal, for example, uses Treatment Authorization Requests. The federal 72-hour and 7-day deadlines already apply, and a denial can go to a state fair hearing [21][60][61][119]. In 2027 these programs move to the ePA route.

For Original Medicare, the Check and Gather agent screens every PA program for the service, state and date of service, which the prototype already does, and matches the chart against the program's checklist. After approval, the Submit agent sends the request through esMD by way of a handler and stores the tracking number for the claim. After a non-affirmation it drafts a resubmission for staff to review. For state-run Medicaid before 2027, it prepares the package for staff to submit through the state portal.

## 8. A worked example: one MRI order, two patients

The following example is synthetic. It follows the same order for two patients through the agents to show where the routes diverge. Assume a clinician orders an outpatient lumbar spine MRI for low back pain, and that both patients' plans require PA for it and ask for evidence of prior conservative treatment.

Patient 1 is enrolled in a Medicare Advantage plan whose PA API is live. Patient 2 has an employer plan, governed by ERISA, whose insurer accepts its own website or X12 278.

| Step | Patient 1: Medicare Advantage, API live | Patient 2: employer plan |
| :-- | :-- | :-- |
| Check | When the order is signed, the agent calls the plan's CRD service, which replies that PA is required and returns a DTR questionnaire | The agent finds the MRI on the insurer's PA list in the client's rule store, with the insurer's policy and its documentation list |
| Gather | The agent prefills the questionnaire from the chart (symptom duration, imaging history, physical therapy notes) and flags one unanswered question. The clinician completes and signs it | The agent matches the chart against the documentation list and flags a missing physical therapy note. Staff attach it and the clinician signs the clinical summary |
| Submit | After staff approval, the agent sends the request through PAS | After staff approval, the agent sends an X12 278 through the clearinghouse. If the insurer did not accept it, the agent would prepare a portal package for staff |
| Response | The decision comes back through PAS, with a specific reason if it is a denial. The plan has 7 calendar days for a standard request | The decision comes back through the clearinghouse or the portal. ERISA allows 15 days for a standard pre-service request |
| Follow-up | The agent records the authorization in the EHR or work list and watches the deadline. If the plan pends the request, the agent answers the CDex request after staff approval | The agent records the authorization and watches the deadline. After a denial, it drafts an appeal and staff decide whether to file it |

In both cases the same three agents do the work and the same people make the same decisions. Only the source of the rules and the submission channel change. For Patient 2, the manual steps removed are reading the policy, assembling the attachments and typing the request into a portal, which take about 16 minutes per request on a portal [26]. For Patient 1, the agents add what an EHR's built-in ePA typically leaves out: evidence drawn from free-text notes, deadline tracking and follow-up.

## 9. Agent design

![](diagrams/d07_full_flow.svg)

*Figure 7. How the agents hand work to each other, and where people approve or decide.*

The work is split into agents with one job each, so that each can be deployed and sold on its own. This structure came out of a design review. A single agent covering all five steps would meet the same requirements; the split mainly affects packaging and testing.

| Agent | Responsibility | Human control point |
| :-- | :-- | :-- |
| Check and Gather | Determines whether PA is required, collects the evidence and completes the payer's questionnaire or form | The clinician reviews and signs the clinical answers |
| Submit | Sends the request through the payer's channel: PAS where available, otherwise X12 278, a portal or fax package, or esMD for Original Medicare | Staff approve before anything is sent |
| Response and Follow-up | Interprets the response, tracks deadlines, answers requests for information and drafts appeals | Staff decide on every denial: resubmit, request a peer-to-peer review, or appeal |
| Review (health plans only) | Approves clear-cut requests and routes the rest to a clinical reviewer | A clinician makes every adverse decision |

![](diagrams/d08_agents.svg)

*Figure 8. The agents, the orchestrator, the entry points and the payer channels.*

An orchestrator runs the agents in sequence on a single case record. All agents share the payer configuration and rule store, an audit log kept for at least six years (the HIPAA documentation retention period), and add-on services such as document extraction from faxes and scans [117]. Each payer channel is a configuration of the Submit agent, so adding a payer means adding configuration rather than building a new product.

The agents are exposed through four entry points, so that different host systems can use the same agents:

- a SMART on FHIR app inside the EHR, with a CDS Hooks call at order signing where the EHR supports it, which is the recommended starting point for clinics;
- a FHIR API for EHRs that already run their own ePA, where the agents add fallback channels, deadline tracking and appeals;
- a REST API for revenue cycle and scheduling systems, including overnight screening of the next day's orders;
- an MCP server for AI assistants, with the same human approval before submission.

Between agents, data moves in the same FHIR resources the payers use: QuestionnaireResponse for completed DTR questionnaires, Claim and ClaimResponse for the request and decision, and Task for CDex requests for information [7][106][112]. There is still no federal attachments standard for PA; the 2026 attachments rule covers claims only [125]. No official source reports the accuracy of document extraction on PA records, so a person verifies every value extracted from a fax or scan [C48][C51].

## 10. Integration today

![](diagrams/d09_connections.svg)

*Figure 9. What exists today on the EHR side and the payer side.*

Seven of the most widely used US EHRs were checked against their vendors' developer documentation.

- **SMART apps.** All seven offer a FHIR R4 API and some form of SMART app launch, so an embedded app is a realistic entry point almost everywhere [C1 to C11].
- **Order-time calls.** CDS Hooks at order signing was confirmed only for Epic. Epic already runs CRD, DTR and PAS natively, so on Epic the agents' value lies in what Epic does not cover: payers without an API, deadlines, requests for information, appeals, and evidence from free-text notes [C1][C2].
- **Per-client enablement.** Apps are registered with each EHR vendor and then enabled by each hospital or practice. Some vendors charge fees or require a contract for write access [C3][C5][C7][C10][C11].
- **Write-back.** Some EHRs accept the decision through FHIR for some resource types; Veradigm's FHIR API is read-only and MEDITECH describes its FHIR APIs as view-only, so the agents keep their own work list as well [C1][C4][C7][C9][C11].

On the payer side, PA APIs are arriving around 1 January 2027, unevenly, and there is no central directory of payer endpoints; CMS-0062-P proposes one [C13 to C21]. Clearinghouses carry X12 278 today and already reach many payers [C23][C24][C25]. Original Medicare is reached through esMD handlers [C30][C31]. Testing can start now: ONC's Inferno test kits cover CRD, DTR and PAS, and WEDI publishes a free directory of payer and vendor test endpoints [C27][C28].

For a pilot, this points to a SMART app first, CDS Hooks where the EHR supports it, a clearinghouse for payers whose APIs are not live, and conformance testing against Inferno and the WEDI endpoints before go-live.

## 11. Where KANINI Context fits

![](diagrams/d10_build_run.svg)

*Figure 10. KANINI Context is used at build time; the deployed agents run on the client's data.*

KANINI Context is a build-time library. It holds the regulations, standards, design patterns and quality gates that tell a delivery team what a PA agent must do. For example, because CMS-0057-F applies to ePA payers, KANINI Context tells a team building a PA agent that it must implement CRD, DTR and PAS, keep an audit trail and require human approval before submission. The team builds and tests against those requirements.

At run time the deployed agents live in the client's environment and work only with the client's data: the client's rule store or a retrieval index, the EHR, and the payer systems. The rule store is the agents' source of truth and belongs to the client. The deployed agents never call KANINI Context, and no patient data flows back to KANINI.

## 12. Provider side or payer side

![](diagrams/d11_personas.svg)

*Figure 11. What each agent does for a provider and for a health plan.*

The same agents can serve either side, with configuration deciding which. For a provider, they determine whether PA is required, assemble evidence, submit, track and draft appeals. For a health plan, they publish coverage requirements through CRD and DTR, receive requests through the plan's PAS endpoint, request documents through CDex, and review incoming requests.

**Option A (recommended): provider first, payer-ready.** This builds on the prototype and on the demand created by EHR certification and the CMS measure. The main risk is EHR vendors offering native ePA through their own payer networks, which narrows the agents' role on those sites to the steps the EHR does not cover [65].

**Option B: build payers' Prior Authorization APIs.** The deadline is fixed at 1 January 2027 [3]. In a WEDI survey fielded in February 2026, 10 percent of payers had not started the API work, down from 33 percent in October 2025 [72]. KANINI Context already has a payer-side pattern for this (PAT-PA-API). The risk is timing: the first deadline is one month away, and later work depends on CMS-0062-P and on version updates to the guides [67].

Automated review on the payer side is tightly limited. For Medicare Advantage, a denial based on medical necessity must be reviewed by a physician or other appropriate health care professional (42 CFR 422.566(d)) [20], and CMS has said that algorithms may assist but each decision must rest on the individual patient's circumstances [17]. California bars AI tools from supplanting a provider's decision [40]. Maryland bars an algorithm from denying, delaying or modifying care [130], Nebraska bars AI from being the sole basis of such a denial [131], and Arizona requires the medical director to review each such denial individually [132]. The Review agent therefore approves clear-cut requests and routes everything else to a clinician. It never issues a denial.

## 13. Recommendation

**Start on the provider side, with the ePA route.** This is the one route with a fixed date and fixed standards, and demand is being created by HTI-4 certification and the CMS ePA measure in 2027 and 2028 [13][15]. Building against CRD, DTR and PAS produces interfaces that work across every federal ePA payer, and CMS-0062-P would extend the same standards to private payers [67]. The prototype's deterministic rule check carries over as the fallback and early warning.

**Treat the payer's answer as authoritative.** Where a payer offers CRD, its answer decides. The client's rule store covers payers without CRD, and a disagreement between the two goes to staff and to rule maintenance rather than being resolved automatically.

**Position the product where EHR-native ePA stops.** A plain CRD, DTR and PAS client competes directly with EHR vendors. The lasting value is in turning free-text notes into DTR answers for review, covering payers without APIs, tracking deadlines, handling requests for information and drafting appeals.

**Add the other routes as submission paths.** Private payers carry the most manual work, but each payer needs its own rule curation and no portal automation is allowed [26][30]. Original Medicare is narrower in scope, but the prototype already screens every program and esMD is a single national channel [57]. Both become additional configurations of the Submit agent rather than separate builds.

**Pilot one service with two or three payers:** at least one with a live API and one reached through X12 278 or a portal package. Choose the service on volume, payer readiness and the client's priorities. Drugs remain outside the federal rule until CMS-0062-P is final.

### Decisions needed

1. Provider side or payer side first, and with which client.
2. One agent or a set of agents (a set is proposed).
3. Which route and which agent to build first.
4. Which service to pilot.

### Proposed additions to KANINI Context

1. Apply CMS-0057-F to provider-side projects, not only payer projects.
2. Record CMS-0062-P, marked as proposed.
3. Pin both versions of the Da Vinci guides in use (2.0.1 in HTI-4 and 2.2 in later regulations) [68][69].
4. Add a provider-side PA pattern alongside the existing payer-side PAT-PA-API.
5. Add PA guardrails: no portal automation, a named person approves every submission, and only the minimum necessary chart data is shared.

## 14. Open questions

The following could not be confirmed from primary sources:

- which payers will have a live PA API on 1 January 2027, since several payer developer portals could not be read;
- which EHRs are certified for CRD, DTR and PAS, and which besides Epic support CDS Hooks at order signing;
- whether any production FHIR PA interface exists for Original Medicare;
- whether and when CMS-0062-P will be finalized;
- the accuracy of document extraction services on PA records.

## Glossary

| Term | Meaning |
| :-- | :-- |
| CDex | Clinical Data Exchange: the HL7 Da Vinci guide a payer uses to request, and receive, additional documents |
| CDS Hooks | HL7 standard that lets an EHR call an external service at points such as order signing |
| CHIP | Children's Health Insurance Program |
| Clearinghouse | Company that relays electronic transactions between providers and payers |
| CMS | Centers for Medicare & Medicaid Services |
| CMS-0057-F | 2024 federal rule requiring impacted payers to meet PA decision deadlines and offer a PA API by 2027 |
| CMS-0062-P | Proposed rule that would require the Da Vinci guides, add drugs and replace X12 278 with FHIR |
| CRD | Coverage Requirements Discovery: the payer service that states whether PA is required and what documentation is needed |
| Delegated PA | PA performed for a plan by a utilization management vendor or medical group |
| DTR | Documentation Templates and Rules: the payer's questionnaire for a service, prefilled from the chart |
| EHR | Electronic health record system |
| ePA | Electronic prior authorization |
| ERISA | Federal law governing employer-sponsored health plans |
| esMD | Electronic Submission of Medical Documentation: Medicare's system for receiving PA requests and records |
| FHIR | HL7 standard for exchanging health data |
| Health information handler | CMS-listed organization that connects providers to esMD |
| Impacted payer | A payer covered by CMS-0057-F |
| LCD | Local coverage determination: a MAC's regional coverage rule |
| MAC | Medicare Administrative Contractor |
| MCP server | Interface through which AI assistants call external tools |
| Medicare Advantage | Private plans that provide Medicare benefits |
| Original Medicare | Medicare fee-for-service, administered by CMS through MACs |
| PA | Prior authorization |
| PAS | Prior Authorization Support: the payer interface that receives the request and returns the decision |
| Peer-to-peer review | Discussion between the ordering clinician and the payer's medical reviewer |
| Rule store | The client's reviewed copy of payer rules, with the source of each rule |
| SMART on FHIR | Standard for launching apps inside an EHR |
| X12 278 | HIPAA standard transaction for PA requests and responses |
