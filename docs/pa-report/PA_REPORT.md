---
title: "Prior authorization, end to end"
subtitle: "How prior authorization works for every kind of payer, where the work is still manual, and how a set of agents could take it over"
author: "Prepared by NANDHU S K"
date: "Status as of 2 December 2026"
---

## About this report

This report is the full written account of the prior authorization work. The slide deck of the same name is for presenting. This report can be read on its own and shared.

**Scope.** This is design and research only. Nothing here has been built, and no code was written for it. Its purpose is to show the whole picture so the team can choose what to build next.

**How to read it.**

- Each section starts with a short "Key terms" list that explains the jargon in that section.
- Each figure has a colour key at the top and a "Terms in this diagram" box at the bottom. The colours mean the same thing in every figure:
  - **dark blue:** an agent does the work;
  - **green:** a person decides;
  - **white with a grey line:** staff do the work by hand;
  - **light grey:** the payer or another outside system;
  - **light blue:** the client's own data.
- A full list of terms is at the end.

**Where the facts come from.** The report draws on two research files, which stay separate and remain the reference:

- `docs/pa-end-to-end/PA_END_TO_END.md`: the research on prior authorization, the three routes and the agent design. Numbers in square brackets, such as [3], refer to its source list.
- `docs/pa-integration/CONNECTORS_RESEARCH.md`: what exists today to connect the agents to EHRs and payers. Its source numbers carry a C, such as [C2].

Facts come from official sources: federal regulations, CMS, ONC, HL7, state legislatures, and vendors' own technical documentation. Anything that could not be confirmed is marked "not verified", and section 15 lists those points in one place.

---

## 1. What was asked, and where it is answered

The request was to look beyond the first step and show prior authorization from start to finish, for every kind of payer, as one picture. The table maps each part of the request to the section that answers it.

| What was asked | Where it is answered |
| :-- | :-- |
| Each payer needs different documents. How can a clinic know up front what each payer wants? | Section 5 and Figure 3 |
| After the check, what are the next steps? | Section 3 and Figure 1 |
| When is ePA used, and when is it not? | Section 4, "When ePA is used, and when it is not" |
| ePA: which kinds of payer it covers, and what "mandatory from January 2027" means | Section 4 and section 6 |
| Private payers: which format they need, how it is done today, and how to automate it | Section 7 and Figure 5 |
| Medicare and Medicaid: do they use PA, and how do they take in the data? | Section 8 and Figure 6 |
| All three together as one end-to-end solution, at a high level, like a system diagram | Sections 9 and 10, Figures 7 and 8 |
| An agent that can be plugged into any application or EHR | Sections 10 and 11, Figures 8 and 9 |
| How KANINI Context relates to the PA agent | Section 12 and Figure 10 |
| Do not implement yet | This is design and research only (see "Scope" above) |

---

## 2. Executive summary

*Terms used here: PA, prior authorization; ePA, electronic prior authorization; EHR, the clinic's electronic health record system; payer, the health plan that pays for care.*

**The problem.** Before many treatments, a clinic must get the patient's health plan to agree to pay. This is prior authorization (PA). Today it is mostly manual. Staff look up each plan's rules, copy notes from the chart into the plan's form, send the request by website, fax or phone, and chase the answer. US physicians report an average of 40 PA requests and about 13 hours of physician and staff time a week [28].

**What exists today.** The prototype answers the first question for a set of services and payers: does this order need PA, and are the criteria met? Everything after that is still manual.

**Three routes.** How a request travels depends on the patient's plan:

- **Route A, plans under the federal ePA rule.** Medicare Advantage, exchange plans and Medicaid managed care plans, and from 2027 state-run Medicaid and CHIP. A federal rule (CMS-0057-F) requires them to offer electronic PA from 1 January 2027 [3].
- **Route B, employer and commercial plans.** No federal ePA rule applies. Each insurer sets its own process, and most requests go through payer websites, fax and phone [26].
- **Route C, government programs run directly.** Original Medicare, for a fixed list of services, through Medicare's own upload system (esMD); and state-run Medicaid until it joins Route A in 2027 [46][56].

**The proposed design.** A set of agents on one platform, each usable on its own:

- one agent checks whether PA is needed and gathers the evidence;
- one sends the request by whatever channel the payer accepts;
- one tracks the answer, the deadlines and any appeal;
- for health plans only, one reviews incoming requests.

A person approves every request before it is sent, and a person decides on every denial.

**Recommendation.**

- Start with the clinic side (the provider view), and with Route A.
- Build the agents so the same set can later serve health plans.
- When a payer says whether PA is needed, its answer is final; the clinic's own rule store is the backup.

**Decisions needed.**

1. Start with clinics or with health plans, and which client.
2. One agent or a set of agents (a set is suggested).
3. Which route and which agent to build first.
4. Which service to pilot.

---

## 3. What prior authorization is

*Terms used here: delegated PA, when a plan hands its PA work to an outside company or medical group; concurrent review, a review while the patient is still in hospital; retrospective review, a request made after care.*

![](diagrams/d01_journey.svg)

*Figure 1. The five steps of prior authorization, and what can happen after the payer answers.*

Prior authorization is the payer's approval, before care is given, that a service meets its coverage rules. Every request goes through the same five steps:

1. **Check.** Is PA needed for this service and this patient's plan, and what must be sent?
2. **Gather.** Collect the evidence from the patient's chart: notes, test results, earlier treatments.
3. **Submit.** Send the request to the payer.
4. **Response.** The payer approves, partly approves, denies, or asks for more information.
5. **Follow-up.** Watch the deadlines, chase the status, and appeal or send again if the answer is no.

If the payer asks for more information, the work goes back to step 2. That loop is common, and it is where many requests stall.

Some work sits outside the five steps:

- **Before step 1,** staff confirm the patient's coverage and find out whether the plan has handed PA to an outside company (delegated PA).
- **Outside a single pass,** there are reviews during a hospital stay (concurrent review), requests made after care (retrospective review), and changes to a request already sent [73].

The prototype covers step 1 today. Steps 2 to 5 are where most staff time goes, and how they work depends on the kind of plan. That is why the payers are split into three routes.

---

## 4. The three routes

*Terms used here: Medicare Advantage, private plans that provide Medicare benefits; Original Medicare, Medicare run directly by the government; CHIP, the Children's Health Insurance Program; exchange plans, plans bought on healthcare.gov; managed care, Medicaid run through private plans.*

![](diagrams/d02_which_route.svg)

*Figure 2. Which route each kind of plan follows, today and from 2027.*

A route describes **how a request travels**, not the name of a program. That is why Medicare and Medicaid each appear in more than one route:

- **Medicare Advantage** plans are private plans that provide Medicare benefits. The federal rule covers them, so they are Route A [2][3].
- **Original Medicare** is run by the federal government through regional contractors called MACs. The rule does not cover it ("Medicare FFS is not an impacted payer"), so it is Route C [66].
- **State-run Medicaid and CHIP** follow each state's own process today (Route C). The federal deadlines already apply to them from 2026, and from 2027 they must offer the same electronic system as Route A [3][21][23].
- **Medicaid and CHIP managed care** plans are Route A today. The deadlines apply from their 2026 rating period, and the electronic system from their 2027 contract year [3][66].
- **Exchange plans** on healthcare.gov are Route A for the electronic system, but the federal decision deadlines do not apply to them [3].
- **Employer and commercial plans** are Route B.

### The payer types the federal rule covers, and what "mandatory" means

The federal rule, CMS-0057-F, calls the plans it covers "impacted payers". There are five kinds: Medicare Advantage organizations, state-run Medicaid and CHIP programs, Medicaid managed care plans, CHIP managed care plans, and insurers selling exchange plans on healthcare.gov (the federally run exchanges) [2][3]. Original Medicare is not one of them [66].

"Mandatory" applies to the payers, not to clinics:

- **Payers must** decide within 72 hours for urgent requests and 7 calendar days for others, from 2026 (except exchange plans); give a specific reason for every denial; and offer an electronic Prior Authorization API from 1 January 2027 [3].
- **The standards are recommended, not yet required.** CMS recommends the three HL7 Da Vinci standards (CRD, DTR and PAS). A proposed rule, CMS-0062-P, would make them required from 1 October 2027 [67].
- **Clinics are not required to use ePA,** but there is a push. EHRs can now be certified for the three standards, and a CMS ePA measure for hospitals and clinicians is optional with bonus points in 2027 and mandatory from 2028 [13][15].
- **Drugs are excluded.** The rule covers items and services, not drugs. CMS-0062-P would add them, but it was still a proposal on 2 December 2026 [11][12].

### When ePA is used, and when it is not

A simple rule follows from the routes:

- **ePA is used** when the patient's plan is a Route A plan, the service is not a drug, and that payer's electronic system is live. Some payers say theirs will be live on 1 January 2027; others list it as "coming soon" [C13][C14][C15].
- **ePA is not used** in every other case: Route B plans, Original Medicare, state-run Medicaid before its system is live, drugs, and any Route A payer whose system is not live yet.
- **When ePA is not used,** the request goes by the payer's other channels: X12 278 (the standard electronic request) through a clearinghouse, the payer's website, fax or phone; or, for Original Medicare, esMD.

### The routes stage by stage

| Stage | Route A | Route B | Route C |
| :-- | :-- | :-- | :-- |
| In short | Fully electronic from 2027: the EHR talks to the payer's system | Mostly manual: websites, fax and phone | Electronic upload to Medicare, but outside the EHR |
| Check | The payer's check service answers when the order is signed | Staff read each payer's lists, policies and criteria | Medicare's program lists and regional coverage rules |
| Gather | The payer's own questions, filled in from the chart | Whatever each payer's policy asks for | The program's documentation checklist |
| Submit | Straight to the payer's system; until it is live, website, fax or X12 278 | Mostly payer websites (about 16 minutes each; 24 by phone or fax) | Upload to esMD through an approved handler, a portal, fax or mail |
| Response | Comes back electronically, with a specific reason for any denial | By the same channel: website, letter or call | A decision with a tracking number for the claim |
| Follow-up | 72 hours if urgent, 7 days otherwise (not exchange plans) | Employer plans: 72 hours if urgent, 15 days otherwise | Mostly 7 days; send again if not approved |

Sources: [3][5][6][7][26][45][46][47][48][49].

---

## 5. How the clinic knows what each payer needs

*Terms used here: CRD, the payer's check service; DTR, the payer's form; rule store, the client's reviewed copy of payer rules; InterQual and MCG, licensed sets of clinical criteria that many payers use; LCD, a regional Medicare coverage rule.*

![](diagrams/d03_requirements.svg)

*Figure 3. Where the list of required documents comes from on each route.*

Each payer asks for different documents for the same service. The same MRI order can need different evidence at two payers. Where that information comes from depends on the route:

- **Route A: the payer says so itself.** When the order is signed, the payer's check service (CRD) answers whether PA is needed and which documents are required. The payer's form (DTR) then sends its own questions for that service, and the EHR fills in what the chart already holds [5][6].
- **Route B: each payer publishes its own rules.** These are lists of services that need PA, medical policies, and often licensed criteria such as InterQual or MCG [32][33][35]. They must be read, reviewed and loaded into the client's rule store, with sources, and kept up to date.
- **Route C: Medicare publishes fixed lists.** Each Medicare PA program has a list of services, and the regional coverage rules (LCDs) say what records are needed [46][47]. The prototype's rule store already holds every Medicare PA program.

The Check and Gather agent uses whichever source applies. It then matches the patient's chart against the list of required documents and flags anything missing, before a person reviews it.

**When the payer's answer and the rule store disagree,** the payer's answer decides. The difference is flagged to a person and to whoever keeps the rules, because it often means the payer has changed its policy.

---

## 6. Route A: plans under the federal ePA rule

*Terms used here: PAS, the payer's request system; CDex, the standard a payer uses to ask for and receive more documents; X12 278, the standard electronic PA request; work list, the agent's own list, used where the EHR will not accept the decision.*

![](diagrams/d04_route_a.svg)

*Figure 4. Route A today, and with the agents.*

**Who.** Medicare Advantage, exchange plans and Medicaid managed care plans, and, from 2027, state-run Medicaid and CHIP [3][66].

**How the electronic route works.** Three HL7 standards, called the Da Vinci guides, carry the request:

1. **CRD (the payer's check service).** When the clinician signs an order, the EHR asks the payer whether PA is needed and what must be sent [5].
2. **DTR (the payer's form).** The payer supplies its questions for this service. The EHR fills in what the chart already holds, and the clinician completes the rest [6].
3. **PAS (the payer's request system).** The request goes to the payer's system, and the decision comes back [7].

If the payer needs more, it asks through CDex, and the documents go back the same way [106].

**Today.** Until each payer's system is live, staff look up the payer's PA list, copy chart notes into the payer's form, and send it by website, fax or X12 278. They then watch the deadlines by hand.

**With the agents.**

- The agent asks the payer's check service as the order is signed, and fills in the payer's form from the chart. The clinician checks and signs the answers.
- After staff approve, the agent sends the request and records the decision: in the EHR where the EHR allows it, and in a work list where it does not.
- It tracks the deadlines, answers requests for more documents, and drafts appeals for a person to decide on.

**What to expect in 2027.** Payer readiness varies. Aetna, Elevance and Kaiser give 1 January 2027; UnitedHealthcare and Optum list "coming soon"; others list nothing yet [C13][C14][C15][C23]. Until a payer is live, the agent uses X12 278 through a clearinghouse.

---

## 7. Route B: employer and commercial plans

*Terms used here: ERISA, the federal law for employer health plans; clearinghouse, a company that relays electronic requests between clinics and payers; package, a finished request that staff upload to a website or send by fax.*

![](diagrams/d05_route_b.svg)

*Figure 5. Route B today, and with the agents.*

**Who.** Employer and commercial plans. No federal ePA rule covers them, so each insurer sets its own process.

**The rules that apply.** ERISA requires a decision within 72 hours for urgent requests and 15 days for others [45]. Some states set shorter limits; Washington, for example, requires 3 calendar days for electronic requests, or 1 if urgent [37].

**Which format private payers need.** There is no single format. A private payer accepts one or more of these:

- **its own website (portal),** the most common channel [26];
- **a multi-payer website,** such as Availity, which several payers share [30];
- **X12 278,** the standard electronic request, sent through a clearinghouse. HIPAA names it as the standard for PA requests, but payer support and how attachments are handled vary [8][26];
- **phone and fax** [32][33].

**How it is done today.**

- Each payer publishes its own list of services that need PA and its medical policies, often based on licensed criteria such as InterQual or MCG [32][33][35].
- Staff read these and collect the evidence each payer asks for.
- Most requests are typed into payer websites, at about 16 minutes each. By phone or fax it takes about 24 minutes [26].

**How it can be automated.**

- The clinic's rule store answers whether PA is needed, and the agent matches the chart to the payer's document list.
- After a person approves, the agent sends an X12 278 through a clearinghouse. Where a payer only accepts its website or fax, the agent prepares a finished package that staff send.
- The agent never runs bots on payer websites; access agreements such as Availity's forbid them and allow suspension and legal action [30].

**What may change.** CMS-0062-P would make the ePA standards the HIPAA standard for every payer, which would bring Route B onto the same channel as Route A. It is a proposal only [67].

---

## 8. Route C: government programs run directly

*Terms used here: MAC, Medicare Administrative Contractor, Medicare's regional reviewer; esMD, Medicare's system for receiving requests and records; handler, an approved company that connects providers to esMD; tracking number, the number on Medicare's decision that must go on the claim; TAR, California Medicaid's PA form; fair hearing, a state-run appeal for Medicaid patients.*

![](diagrams/d06_route_c.svg)

*Figure 6. Route C today, and with the agents.*

**Who.** Original Medicare, and state-run Medicaid until 2027.

### Does Original Medicare use PA?

Yes, but only for named programs with fixed lists of services, such as certain hospital outpatient procedures and some medical equipment [46][47][49].

- **Who decides:** regional contractors (MACs) [55].
- **Timing:** mostly within 7 calendar days, or 2 business days if urgent [47][49].
- **The answer:** the decision carries a tracking number that must appear on the claim. For hospital outpatient services it is valid for 120 days [48].
- **If the answer is no:** it cannot be appealed, only sent again. Appeals start only after a claim is denied [48][63].

### How Medicare takes in the data

- **Channels:** providers send requests to their MAC through the MAC's website, esMD, fax or mail [48].
- **esMD** is Medicare's electronic upload system. It replaces mail and fax for PA records in several programs, and accepts X12 278 requests [56][57].
- **Providers cannot connect to esMD directly.** They use one of the 18 handlers that CMS lists, or become one. CMS stopped running its own handler service in September 2025 [C30][C31].
- **FHIR is not in use yet.** CMS is piloting FHIR services for Medicare, but no live FHIR PA system for Original Medicare was found (not verified) [58][123].

### Does Medicaid use PA, and how does it take in the data?

Yes. State-run Medicaid follows each state's own process today:

- requests go through a state website or on a state form (California calls its form a TAR);
- the state decides within 72 hours or 7 days;
- a denial can go to a state fair hearing [21][60][61][119].

From 2027 state-run Medicaid must offer the same electronic system as Route A. Medicaid managed care plans are already Route A.

### With the agents

- The agent checks every Medicare PA program for the service, state and date; the prototype already does this.
- It matches the chart to the program's checklist.
- After a person approves, it sends the request through esMD by way of an approved handler, and stores the tracking number for the claim.
- If the answer is no, it drafts a resubmission, and a person decides whether to send it.
- For state-run Medicaid, it prepares the package for staff to send through the state's website.

---

## 9. One request from start to finish

*Terms used here: peer-to-peer, a call between the ordering clinician and the payer's reviewer; authorization number, the payer's reference for an approval; claim, the bill the clinic sends after care.*

![](diagrams/d07_full_flow.svg)

*Figure 7. Which agent does each step, and the three points where a person decides.*

Figure 7 puts the three routes together. Whatever the route, the same agents do the same steps; only the channel to the payer changes.

The agents do the reading, matching and sending, but a person makes every decision that matters:

1. **Before anything is sent:** the clinician signs the clinical answers, and staff approve sending the request.
2. **When the payer asks for more information:** the agent collects it, and a person approves it before it goes.
3. **When the answer is no:** a person decides between sending again, a peer-to-peer call with the payer's reviewer, or an appeal. The agent drafts; the person chooses.

No adverse decision on care or coverage is fully automated. This follows a KANINI Context guardrail.

---

## 10. A set of agents on one platform

*Terms used here: orchestrator, the part that runs the agents in order for each request; audit log, a permanent record of what each agent did and who approved it; SMART app, an app that opens inside the EHR; CDS Hooks, which lets the EHR call the agent when an order is signed; FHIR API and REST API, ways for other systems to call the agents; MCP server, an interface that AI assistants can call.*

![](diagrams/d08_agents.svg)

*Figure 8. The agents, what runs them, the ways in, and the payer channels.*

The work is split into agents, each with one job, so each can be offered on its own. This was a design review suggestion; a single agent would meet the same brief.

| Agent | What it does | Where a person decides |
| :-- | :-- | :-- |
| Check and Gather | Finds out if PA is needed, collects the evidence this payer wants, fills in the payer's form | The clinician signs the answers |
| Submit | Sends by the payer's channel: ePA when the payer offers it, otherwise X12 278, a portal package, fax, or esMD for Original Medicare | Staff approve before sending |
| Response and Follow-up | Reads the reply, tracks deadlines, answers requests for more information, drafts appeals | A person decides on every denial |
| Review (health plans only) | Approves clear cases and sends the rest to a clinician | A clinician makes every denial |

**How they fit together.**

- **The orchestrator** runs the agents in order for each request, on one case record.
- **Shared by all agents:** the payer settings and rules, an audit log of every step kept for at least six years (the HIPAA retention period), and add-ons such as reading faxed documents [117].
- **Routes as settings.** Each route is a setting of the Submit agent. Adding a payer means adding a setting, not building a new product.

**How the agents can be plugged into any application.** Four kinds of connector let different systems use the same agents:

- **An app inside the EHR (SMART), with an order-time check (CDS Hooks) where the EHR offers it.** For clinics; the recommended starting point.
- **A FHIR API.** For EHRs that already run their own ePA; the agents add backup channels, deadlines and appeals.
- **A REST API.** For billing and front-desk systems, including overnight screening of the next day's orders.
- **An MCP server.** For AI assistants; a person still approves sending.

**How data passes between agents.** The agents use the same standard formats as the payers: the payer's completed form, the request and decision, and the payer's requests for more documents (FHIR QuestionnaireResponse, Claim and ClaimResponse, and Task with CDex) [7][106][112]. There is no federal attachments standard for PA yet; a 2026 rule set one for claims only [125].

**Reading faxed documents.** Records that arrive by fax or scan can be read by document-reading services. No official source gives their accuracy on PA records, so a person checks every fact taken from them [C48][C51].

---

## 11. How the agents connect today

*Terms used here: SMART, the standard for apps that open inside the EHR; FHIR, the standard for exchanging health data; Inferno, free test kits from ONC, the federal health IT office; WEDI, an industry group that publishes a directory of payer test points.*

![](diagrams/d09_connections.svg)

*Figure 9. What exists today on the EHR side and the payer side.*

The separate connectors research checked the seven most widely used US EHRs and the main payer channels.

**EHR side.**

- **Apps inside the EHR.** All seven EHRs checked offer a FHIR API and some form of SMART app launch, so an app inside the EHR is a realistic starting point almost everywhere [C1 to C11].
- **Order-time checks.** These were confirmed only for Epic; for the others they are not verified. Epic also runs the payer check, form and request itself, so on Epic the agents add what Epic does not do: backup channels, deadlines, requests for more information, appeals, and evidence from free-text notes [C1][C2].
- **Switched on per client.** The app is registered with each EHR vendor, then switched on by each hospital or practice. Some vendors charge fees or need a contract for write access [C3][C5][C7][C10][C11].
- **Writing the decision back.** Some EHRs allow it through FHIR for some kinds of record; others are read-only or view-only, so the agents also keep their own work list [C1][C4][C7][C9][C11].

**Payer side.**

- **Payer ePA systems** are arriving around 1 January 2027, unevenly. There is no central list of payer connection points yet; one is only proposed in CMS-0062-P [C13 to C21].
- **Clearinghouses** carry X12 278 requests today and already reach many payers [C23][C24][C25].
- **Medicare esMD** is reached through one of the 18 CMS-listed handlers [C30][C31].
- **Testing can start now.** ONC's free Inferno test kits cover the check, form and request standards, and WEDI publishes a free directory of payer and vendor test points [C27][C28].

**What this means for a pilot.** Start with a SMART app, add order-time checks where the EHR supports them, reach payers through a clearinghouse until their ePA systems are live, and test against Inferno and WEDI now.

---

## 12. Where KANINI Context fits

*Terms used here: KANINI Context, KANINI's build-time library of rules, standards, patterns and quality gates; build time, when the agents are designed, built and tested; run time, when the deployed agents handle real requests; RAG, a search index the agents can look things up in.*

![](diagrams/d10_build_run.svg)

*Figure 10. KANINI Context guides the build; the agents run on the client's own data.*

KANINI Context is used when **building** the agents, not when they run.

**At build time.** KANINI Context holds the regulations, standards, patterns and quality gates that tell the team what a PA agent must do. For example:

- the federal rule says Route A payers offer an electronic PA system;
- so when a team builds a PA agent, KANINI Context tells it the agent must support the payer's check service (CRD), the payer's form (DTR) and the payer's request system (PAS), keep an audit log, and let a person approve before sending;
- the team then builds and tests the agent against those requirements.

**At run time.** The deployed agents work inside the client's own environment, with the client's own data: the client's rule store or a search index (RAG), the EHR, and the payer systems. The rule store is the agent's ground truth, and it belongs to the client.

**Nothing flows back.** The deployed agents never call KANINI Context, and no patient data goes to KANINI.

---

## 13. The same agents for a clinic or a health plan

*Terms used here: provider, the clinic or hospital that gives care; payer, the health plan that pays for it; medical necessity, whether a service is needed for the patient's condition; 42 CFR 422.566(d), the federal rule on who must review Medicare Advantage denials.*

![](diagrams/d11_personas.svg)

*Figure 11. What each agent does for a clinic and for a health plan.*

**Option A, recommended: start with clinics, ready for health plans.** The same agents serve both, and a setting chooses whose side they work for:

- **For a clinic,** they find out if PA is needed, collect the evidence, send the request, track deadlines and draft appeals.
- **For a health plan,** they tell clinics whether PA is needed and what to send, receive requests through the plan's own system, ask for more documents, and review incoming requests within the limits below.

**Option B: help health plans meet the federal rule.**

- **The deadline:** plans covered by CMS-0057-F must offer electronic PA by 1 January 2027 [3].
- **Readiness:** in a WEDI survey fielded in February 2026, 10 percent of payers had not started this work, down from 33 percent in October 2025 [72].
- **The fit:** KANINI Context already has a payer-side pattern for this (PAT-PA-API), so KANINI could build these systems for plans.

**Limits on the Review agent.** A health plan may approve automatically. Denials are different:

- For Medicare Advantage, a medical-necessity denial must be reviewed by a physician or other qualified professional (42 CFR 422.566(d)) [20].
- CMS says algorithms may assist, but each decision must rest on the patient's own case [17].
- State laws go further. California bars AI from replacing the clinician's decision [40]. Maryland bars an algorithm from denying, delaying or modifying care [130]. Nebraska bars AI from being the sole basis of such a denial [131]. Arizona requires the medical director to review each such denial personally [132].

So the Review agent never denies on its own.

---

## 14. Recommendation and decisions

*Terms used here: pilot, a first limited rollout with one service and a few payers.*

**Recommendation.**

1. **Start with Route A.** The connection to payers' ePA systems comes first, because the date and the standards are fixed, and EHR certification and the CMS ePA measure push clinics towards ePA in 2027 and 2028 [13][15].
2. **Build for clinics first,** as separate agents with a setting for health plans.
3. **Let the payer's answer decide.** When the payer says whether PA is needed, its answer is final. The clinic's rule store is the backup, and an early warning when the two disagree. A person approves every request before it is sent.

**Choosing a pilot service.** Pick one service with enough volume, and test it with two or three payers: at least one with a live electronic system, and one reached through X12 278 or a website package. Whether the service is a drug is one factor, since drugs are outside the current rule.

**Decisions needed.**

1. Start with clinics or with health plans, and which client.
2. One agent or a set of agents (a set is suggested).
3. Which route and which agent to build first.
4. Which service to pilot.

**Five additions to KANINI Context.** These would help any team that uses KANINI Context to build PA work:

1. Apply the federal PA rule to clinic-side projects, not only payer projects.
2. Record the proposed rule on drugs and standards (CMS-0062-P), marked as not final.
3. Pin both versions of the ePA standards that are in use.
4. Add a clinic-side PA pattern next to the existing payer-side one.
5. Add PA safeguards: no website bots, a named person approves every request, and only allowed chart data is shared.

---

## 15. What is not yet confirmed

These points could not be confirmed from an official source:

- **Payer readiness.** Which payers will have a live ePA system on 1 January 2027. Several payer developer portals could not be read.
- **EHR certification and order-time checks.** Which EHRs are certified for the ePA standards, and which besides Epic support order-time checks.
- **FHIR for Original Medicare.** No live FHIR PA system for Original Medicare was found.
- **Pending rules.** Whether the proposed rule on drugs and standards (CMS-0062-P) will become final, and when.
- **Document reading.** How accurate document-reading services are on PA records.
- **Market claims.** Statements from vendors' marketing, which are labelled as such in the research files.

The full lists are in the "Not verified" sections of both research files.

---

## Terms used in this report

| Term | Meaning |
| :-- | :-- |
| 42 CFR 422.566(d) | The federal rule on who must review Medicare Advantage denials |
| Audit log | A permanent record of what each agent did and who approved it |
| CDex | The standard a payer uses to ask for, and receive, more documents |
| CDS Hooks | The standard that lets an EHR call a service when an order is signed |
| CHIP | The Children's Health Insurance Program |
| Claim | The bill the clinic sends the payer after care |
| Clearinghouse | A company that relays electronic requests between clinics and payers |
| CMS | The Centers for Medicare and Medicaid Services, the federal agency |
| CMS-0057-F | The federal rule that requires Route A plans to offer ePA by 2027 |
| CMS-0062-P | A proposed rule that would add drugs and make the ePA standards required |
| CRD | Coverage Requirements Discovery: the payer's check service |
| Delegated PA | When a plan hands its PA work to an outside company or medical group |
| DTR | Documentation Templates and Rules: the payer's form, filled in from the chart |
| EHR | The clinic's electronic health record system |
| ePA | Electronic prior authorization: request and answer sent between systems |
| ERISA | The federal law for employer health plans |
| esMD | Medicare's system for receiving PA requests and records |
| Exchange plans | Plans bought on healthcare.gov, the federally run exchanges |
| FHIR | The HL7 standard for exchanging health data between systems |
| Handler | An approved company that connects providers to esMD |
| Impacted payer | A plan covered by CMS-0057-F |
| Inferno | Free test kits from ONC, the federal health IT office |
| KANINI Context | KANINI's build-time library of rules, standards, patterns and quality gates |
| LCD | Local Coverage Determination: a regional Medicare coverage rule |
| MAC | Medicare Administrative Contractor: Medicare's regional reviewer |
| MCP server | An interface that AI assistants can call |
| Medicare Advantage | Private plans that provide Medicare benefits |
| Orchestrator | The part that runs the agents in order for each request |
| Original Medicare | Medicare run directly by the government, through MACs |
| PA | Prior authorization: the payer's approval, before care, that a service will be covered |
| PAS | Prior Authorization Support: the payer's request system |
| Payer | The health plan or insurer that pays for care |
| Peer-to-peer | A call between the ordering clinician and the payer's reviewer |
| Portal | A payer's website for PA requests |
| Provider | The clinic or hospital that gives care |
| RAG | A search index the agents can look things up in |
| Rule store | The client's own reviewed copy of payer rules, with sources |
| SMART | The standard for apps that open inside the EHR |
| TAR | Treatment Authorization Request: California Medicaid's PA form |
| Tracking number | The number on Medicare's decision that must go on the claim |
| WEDI | An industry group that publishes a directory of payer test points |
| Work list | The agents' own list, used where the EHR will not accept the decision |
| X12 278 | The standard electronic PA request, sent through a clearinghouse |
