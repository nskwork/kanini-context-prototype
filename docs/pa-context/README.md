# Prior authorization: context

This folder holds KANINI Software Solutions' context on prior authorization (PA) in the United States. It describes how PA is done today and the rules and standards behind it. It is written so that a person, or an AI coding tool building a PA solution, can rely on it as the reference for the current process.

## Documents

| Document | What it covers |
| :-- | :-- |
| [PA_OVERVIEW.md](PA_OVERVIEW.md) | The PA process today: the three kinds of payer, the five steps of every request (whether an appointment or a lab test needs PA, what a request contains, how each channel works: phone, fax, portal, mail, X12 278, esMD, FHIR API, NCPDP SCRIPT; deadlines, denials and appeal levels), the six paths by care setting, emergency care, the evidence payers ask for, upcoming changes, test environments, open questions and a glossary |
| [PA_STANDARDS.md](PA_STANDARDS.md) | The standards and rules behind the electronic channels: the federal rule for ePA payers (CMS-0057-F), the FHIR guides CRD, DTR and PAS, X12 278 and 275 with their decision codes, esMD for Original Medicare, NCPDP SCRIPT for pharmacy drugs, EHR certification, proposed rules and state laws |

Read the overview first. The standards document goes into the technical detail that the overview summarizes.

## Scope

- Current practice and published rules only. Rules that are final but not yet in effect, and rules that are only proposed, are labelled as such.
- No solution designs or proposals.
- Data that a PA solution needs at run time, such as code sets or a client's own payer policies, is not part of this context.
- Vendors are named by category, not by name. Payers, government programs and standards bodies are named.

## Status

- Claims are cited to numbered sources in each document's own list. "KANINI analysis" marks KANINI's own conclusions and "partly verified" marks points the sources support only in part. The overview lists unknowns as open questions in section 10; the standards document lists them under "Not verified" in section 12.
- Both documents were checked claim by claim against their sources and against each other: the overview on 8 December 2026 and the standards document on 9 December 2026. They have not yet been reviewed by a revenue-cycle subject-matter expert; the open questions in section 10 of the overview are for that review.
- Rules and payer policies change often. Each document gives the date it was checked.

Prepared by NANDHU S K.
