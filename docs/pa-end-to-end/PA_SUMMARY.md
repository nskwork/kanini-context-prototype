# Prior authorization, end to end: summary

Short version of `PA_END_TO_END.md`, in the same order as the slide deck. Status as of 30 November 2026. Numbers in brackets are sources in the full document.

## What PA is

Prior authorization (PA) is the payer's approval, asked for before a service is given, that the service meets the plan's coverage rules. Every request goes through five steps:

1. **Check.** Is PA needed, and what is required? The prototype does this today.
2. **Gather.** Collect the evidence and answers from the chart.
3. **Submit.** Send the request to the payer.
4. **Response.** Approved, denied, pended, more information needed, or partly approved.
5. **Follow-up.** Deadlines, status, peer-to-peer review and appeals.

A person approves before anything is sent, and a person decides on every denial.

## The three routes

**Route A: plans under the federal ePA rule.** Who: Medicare Advantage, Medicaid and CHIP (fee-for-service and managed care), and QHP issuers on the federally facilitated exchanges [2][3]. Today staff use payer websites, X12 278 or fax until each payer's API is live. With the agent: at order signing it asks the payer's CRD service, whose answer decides; it fills the payer's DTR form from the chart; after a person approves, it sends through PAS and the decision returns to the EHR [4][5][6][7]. Key date: the API is due 1 January 2027 (managed care by rating period, exchange plans by plan year) [66]; 72-hour and 7-day decisions apply from 2026 [3]. Drugs are excluded until CMS-0062-P is final [11][12].

**Route B: employer and commercial plans.** Who: employer and other commercial plans outside the federal rule. Today staff read each payer's own lists and policies and submit mostly on payer websites, otherwise by X12 278, phone or fax [26][32][33]. With the agent: the client's rule store answers the check, the agent matches chart evidence to the payer's list, and after a person approves it sends X12 278 through a clearinghouse, or prepares a website or fax package that staff send; it never runs bots on payer websites [30]. Key date: none federal; states set their own, for example Washington from 1 January 2027 [37][77].

**Route C: government programs run directly (Original Medicare; Medicaid until 2027).** Who: Original Medicare, through its contractors (MACs), and Medicaid run by each state [55][60][61]. Today Original Medicare uses PA only for listed programs, sent by portal, esMD or fax; the decision carries a tracking number for the claim [46][48][56]. With the agent: the rule store screens every program by state and date (built today), and after a person approves the agent sends X12 278 through esMD and tracks the number [57]. Key dates: 7 calendar days for OPD and DMEPOS since 1 January 2025, other programs vary [47][49]; Medicaid and CHIP move to Route A from 2027 [3][66].

**Medicare and Medicaid in two routes.** Medicare Advantage is Route A; Original Medicare is Route C. State-run Medicaid runs its own process today (Route C) and joins Route A in 2027. Medicaid managed care plans already fall under the federal deadlines, so they are Route A today [3][66]. Routes describe how a request travels, not the program name.

## First choice: provider or payer first (two options)

**Option A, provider first and payer-ready (recommended).** The same agents serve a provider or a payer, through a persona setting. For a provider, the value is where EHR-native ePA stops: payers without ePA, deadlines, requests for more information, appeals, and evidence from free-text notes [65]. For a payer, the same agents answer CRD and DTR from its rules, receive requests through its PAS API, and ask for more documents through CDex.

**Option B, payer-side API build.** Help payers build the CMS-0057-F Prior Authorization API (CRD, DTR, PAS) from 1 January 2027, by plan year [3][66]. In a WEDI survey fielded in February 2026, 10 percent of payers had not started [72]. KANINI Context's `PAT-PA-API` is already payer-side.

## Recommendation

- **Start with Route A (ePA).** The Submit agent's PAS adapter comes first; the other channels follow. The date and standards are fixed, and EHR certification and the ePA measure (optional 2027, mandatory 2028) pull providers in [13][15].
- **Provider flow first, built as separate agents with a persona setting**, so the payer flow can follow on the same platform.
- **Use the payer's CRD answer when it is offered; it is the authority.** The rule store is the backup, and an early warning when the two disagree. A person approves every submission.

**How it is built (a design option).** A set of agents on one platform, each usable alone: Check and Gather; Submit (ePA when the payer offers it; otherwise X12 278, a portal package, fax, or esMD for Original Medicare); Response and Follow-up; and, for payers only, Review, which may approve but never denies on medical necessity [20][17]. An orchestrator runs them, and a person approves every send. They share the payer configuration, the audit log and plug-ins such as document AI. They plug in through CDS Hooks with a SMART app, a FHIR API, a REST API or an MCP server. The single-agent design meets the same brief. Pilot one service across two or three payers; whether it is a drug is one factor, since drug PA is outside CMS-0057-F until CMS-0062-P is final.

## Decisions needed on Friday

1. Provider or payer first, and who the target client is.
2. One agent or a set of agents (suggested: a set).
3. Which route first, and which agent first.
4. Which service to pilot.
5. Whether the build-time and run-time split is confirmed: KANINI Context guides the build, and the deployed agents use only the client's own data.
6. Whether KANINI curates payer rules as a service.

Prepared by NANDHU S K
