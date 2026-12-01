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

**Route A: ePA (CMS-0057-F).** Who: Medicare Advantage, Medicaid and CHIP (fee-for-service and managed care), and QHP issuers on the federally facilitated exchanges [2][3]. Today staff use payer websites, X12 278 or fax until each payer's API is live. With the agent: at order signing it asks the payer's CRD service, whose answer decides; it fills the payer's DTR form from the chart; after a person approves, it sends through PAS and the decision returns to the EHR [4][5][6][7]. Key date: the API is due 1 January 2027 (managed care by rating period, exchange plans by plan year) [66]; 72-hour and 7-day decisions apply from 2026 [3]. Drugs are excluded until CMS-0062-P is final [11][12].

**Route B: private payers.** Who: employer and other commercial plans outside the federal rule. Today staff read each payer's own lists and policies and submit mostly on payer websites, otherwise by X12 278, phone or fax [26][32][33]. With the agent: the client's rule store answers the check, the agent matches chart evidence to the payer's list, and after a person approves it sends X12 278 through a clearinghouse, or prepares a website or fax package that staff send; it never runs bots on payer websites [30]. Key date: none federal; states set their own, for example Washington from 1 January 2027 [37][77].

**Route C: Medicare and Medicaid directly.** Who: Original Medicare, through its contractors (MACs), and Medicaid run by each state [55][60][61]. Today Original Medicare uses PA only for listed programs, sent by portal, esMD or fax; the decision carries a tracking number for the claim [46][48][56]. With the agent: the rule store screens every program by state and date (built today), and after a person approves the agent sends X12 278 through esMD and tracks the number [57]. Key dates: 7 calendar days for OPD and DMEPOS since 1 January 2025, other programs vary [47][49]; Medicaid and CHIP move to Route A from 2027 [3][66].

**Medicare and Medicaid in two routes.** Medicare Advantage is Route A; Original Medicare is Route C. State Medicaid runs its own process today (Route C) and joins Route A in 2027 [3][66].

## First choice: provider side or payer side

**Provider side: a PA agent for clinics.** Its value is where EHR-native ePA stops: payers without ePA, deadline tracking, requests for more information, appeals, and evidence from free-text notes [65]. Effort is high. The client is a provider organisation, or an EHR or health IT vendor.

**Payer side: helping payers build the CMS-0057-F Prior Authorization API** (CRD, DTR, PAS) by 1 January 2027, with a payer-rule store as the source of their coverage and documentation requirements [3][66]. In a WEDI survey fielded in February 2026, 10 percent of payers had not started [72]. KANINI Context's PA pattern, `PAT-PA-API`, is already payer-side. Effort is medium to high. The client is a Medicare Advantage, Medicaid, CHIP or exchange plan, or a state Medicaid agency.

## Recommendation (if we choose the provider side)

- **Start with Route A (ePA).** The date and standards are fixed, and EHR certification and the ePA measure (optional 2027, mandatory 2028) pull providers in [13][15].
- **Use the payer's CRD answer when it is offered; it is the authority.** The rule store is the backup for payers without CRD, and an early warning when the two disagree (for example, after a payer's policy changed).
- **Give fallback routes for payers without ePA**, with a person approving every submission. The router turns Routes B and C into extra channels, not new products.

**How it plugs in.** One agent core serves every app. In a provider's EHR it plugs in at order time (CDS Hooks) with an app inside the EHR (SMART on FHIR); other apps use an API or an MCP server. It uses ePA first and falls back to X12 278, esMD or a package staff send. At run time it uses only the client's own data.

Pilot one service across two or three payers, at least one with a live Medicare Advantage API and one reached through X12 278 or a website package. Choose the service on volume, payer readiness and the client's needs. Whether it is a drug is one factor: drug PA is outside CMS-0057-F until CMS-0062-P is final. The prototype's drug example was demo scope only.

## Decisions needed on Friday

1. Provider side or payer side, and who the target client is: a provider, an EHR vendor or a payer.
2. Which route first.
3. Which service to pilot.
4. Whether the build-time and run-time split is confirmed: KANINI Context guides the team that builds the agent, and the deployed agent uses only the client's own data and never calls KANINI Context.
5. Whether KANINI curates payer rules as a service, or each client curates its own.

Prepared by NANDHU S K
