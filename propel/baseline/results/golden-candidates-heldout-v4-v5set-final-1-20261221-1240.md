# Drafts scored against the approved rules

Folder: `kanini_context\ingest\drafts\..\..\..\..\kanini-context-prototype-v4\kanini_context\ingest\drafts\v4-v5set-final-1`

| Draft | Checks pass | Field accuracy | Gold fields | Missed rules | Extra rules | Codes P/R | Meaning errors | Caught strict | Caught loose | Errors in a passing draft |
|---|---|---|---|---|---|---|---|---|---|---|
| chpw-epoetin-pm136.json | no | 36% (9/25) | 36% (9/25) | 0 | 0 | 0%/100% | 26 | 13/18 | 18/18 | 0 |
| excellus-iv-iron-116.json | yes | 32% (17/53) | 32% (17/53) | 1 | 0 | 100%/100% | 50 | 2/38 | 3/38 | 38 |
| mcd-lcd-l40334.json | no | 77% (78/101) | 78% (78/100) | 0 | 1 | 100%/100% | 32 | 5/25 | 7/25 | 0 |

All drafts: 104 of 179 fields right (58%); 104 of 178 fields of the approved files (58%); 1 rules and 0 program entries missed; 1 extra rules; decisions: 119 of 366 patient answers agree (33%), 1 of 8 approved rules agree on every patient; 108 meaning disagreements; 20 of 81 errors caught strictly, 28 loosely; 38 errors in drafts that pass every check (35 of them with no warning on the rule); 38 errors in the 1 drafts that pass the automated checks (leaving out the model's second check).

## chpw-epoetin-pm136.json

- CHPW-PM136: authority.key: expected `CHPW-PM136`, got `SRC-CHPW-EPOETIN-PM136`; loose: codes, logic, quote; strict: none
- CHPW-PM136: edition.valid_from: expected `2026-05-15`, got `2026-12-15`; loose: codes, logic, quote; strict: quote
- CHPW-PM136: bindings: expected `["('medicare_advantage', 'WA', 'chpw-ma', 'drugs')"]`, got `[]`; loose: codes, logic, quote; strict: quote
- CHPW-PM136: codes: expected `[]`, got `['HCPCS|J0888', 'HCPCS|Q5106']`; loose: codes, logic, quote; strict: codes
- kc:rule/esa-ckd-nd/chpw-ma: scope: expected `{'program': 'medicare_advantage', 'payer': 'chpw'}`, got `{}`; loose: logic; strict: none
- kc:rule/esa-ckd-nd/chpw-ma: conditions: expected `[('dialysis_status', 'in', '["none"]')]`, got `[('request_type', 'in', '["initial"]')]`; loose: logic; strict: logic
- kc:rule/esa-ckd-nd/chpw-ma: payload.logic: expected `all`, got `any`; loose: logic; strict: logic
- kc:rule/esa-ckd-nd/chpw-ma: requirement LOINC|718-7: expected `present`, got `missing`; loose: logic; strict: logic
- kc:rule/esa-ckd-nd/chpw-ma: requirement LOINC|718-7: expected `present`, got `missing`; loose: logic; strict: logic
- kc:rule/esa-ckd-nd/chpw-ma-record: rule_kind: expected `documentation_requirement`, got `coverage_criteria`; loose: logic; strict: none
- kc:rule/esa-ckd-nd/chpw-ma-record: scope: expected `{'program': 'medicare_advantage', 'payer': 'chpw'}`, got `{}`; loose: logic; strict: none
- kc:rule/esa-ckd-nd/chpw-ma-record: locator.page: expected `1`, got `3`; loose: logic; strict: none
- kc:rule/esa-ckd-nd/chpw-ma-record: payload.logic: expected `all`, got `any`; loose: logic; strict: logic
- kc:rule/esa-ckd-nd/chpw-ma-record: requirement LOINC|29463-7: expected `present`, got `missing`; loose: logic; strict: logic
- kc:rule/esa-ckd-nd/chpw-ma-record: requirement KCDE|esa-dose-and-route: expected `present`, got `missing`; loose: logic; strict: logic
- kc:rule/esa-ckd-nd/chpw-ma-record: requirement ICD10CM|D63.1: expected `absent`, got `invented`; loose: logic; strict: logic
- kc:rule/esa-ckd-nd/chpw-ma: meaning, 16 patients disagree; loose: logic; strict: logic
- kc:rule/esa-ckd-nd/chpw-ma-record: meaning, 10 patients disagree; loose: logic; strict: logic

## excellus-iv-iron-116.json

- EXCELLUS-PHARMACY-116: authority.key: expected `EXCELLUS-PHARMACY-116`, got `SRC-EXCELLUS-IV-IRON-116`; loose: quote; strict: none
- EXCELLUS-PHARMACY-116: edition.valid_from: expected `2026-09-14`, got `2026-12-15`; loose: quote; strict: quote
- EXCELLUS-PHARMACY-116: bindings: expected `["('medicare_advantage', 'NY', 'excellus-ma', 'drugs')"]`, got `[]`; loose: quote; strict: quote
- kc:rule/J1439/excellus-ma-pa: scope: expected `{'program': 'medicare_advantage', 'payer': 'excellus'}`, got `{}`; loose: none; strict: none
- kc:rule/J1439/excellus-ma-pa: payload.applies_to: expected `initial`, got `None`; loose: none; strict: none
- kc:rule/J1439/excellus-ma-ndd-ckd: rule_kind: expected `coverage_criteria`, got `approval_required`; loose: none; strict: none
- kc:rule/J1439/excellus-ma-ndd-ckd: scope: expected `{'program': 'medicare_advantage', 'payer': 'excellus'}`, got `{}`; loose: none; strict: none
- kc:rule/J1439/excellus-ma-ndd-ckd: conditions: expected `[('dialysis_status', 'in', '["none"]')]`, got `[]`; loose: none; strict: none
- kc:rule/J1439/excellus-ma-ndd-ckd: locator.page: expected `5`, got `4`; loose: none; strict: none
- kc:rule/J1439/excellus-ma-ndd-ckd: payload.logic: expected `all`, got `None`; loose: none; strict: none
- kc:rule/J1439/excellus-ma-ndd-ckd: payload.not_modelled: expected `['Serum ferritin of 100 ng/mL or less, or 300 ng/mL or less with TSAT 30% or less, is written as ferritin 300 or less and (ferritin 100 or less or TSAT 30% or less), which means the same', 'Adults only; age is not a registered fact', 'Not for any non-FDA approved indication; initial approval 6 months, recertification 1 year']`, got `None`; loose: none; strict: none
- kc:rule/J1439/excellus-ma-ndd-ckd: requirement LOINC|718-7: expected `present`, got `missing`; loose: none; strict: none
- kc:rule/J1439/excellus-ma-ndd-ckd: requirement LOINC|2276-4: expected `present`, got `missing`; loose: none; strict: none
- kc:rule/J1439/excellus-ma-ndd-ckd: requirement LOINC|2276-4: expected `present`, got `missing`; loose: none; strict: none
- kc:rule/J1439/excellus-ma-ndd-ckd: requirement LOINC|2502-3: expected `present`, got `missing`; loose: none; strict: none
- kc:rule/J1439/excellus-ma-ida: subject: expected `{'code': 'HCPCS|J1439'}`, got `{'concept': 'iv-iron'}`; loose: none; strict: none
- kc:rule/J1439/excellus-ma-ida: scope: expected `{'program': 'medicare_advantage', 'payer': 'excellus'}`, got `{}`; loose: none; strict: none
- kc:rule/J1439/excellus-ma-ida: conditions: expected `[]`, got `[('dialysis_status', 'in', '["none"]')]`; loose: none; strict: none
- kc:rule/J1439/excellus-ma-ida: requirement LOINC|2276-4 op: expected `lt`, got `le`; loose: none; strict: none
- kc:rule/J1439/excellus-ma-ida: requirement LOINC|2276-4 value: expected `30`, got `100`; loose: none; strict: none
- kc:rule/J1439/excellus-ma-ida: requirement LOINC|2276-4 group: expected `['LOINC|2276-4', 'LOINC|2502-3']`, got `['LOINC|2276-4']`; loose: none; strict: none
- kc:rule/J1439/excellus-ma-ida: requirement LOINC|2276-4 logic: expected `any`, got `all`; loose: none; strict: none
- kc:rule/J1439/excellus-ma-ida: requirement LOINC|2276-4 when: expected `initial`, got `both`; loose: none; strict: none
- kc:rule/J1439/excellus-ma-ida: requirement LOINC|2502-3: expected `present`, got `missing`; loose: none; strict: none
- kc:rule/J1439/excellus-ma-ida: requirement KCDE|oral-iron-30d-inadequate: expected `present`, got `missing`; loose: none; strict: none
- kc:rule/J1439/excellus-ma-ida: requirement KCDE|oral-iron-intolerance: expected `present`, got `missing`; loose: none; strict: none
- kc:rule/J1439/excellus-ma-ida: requirement KCDE|oral-iron-not-appropriate: expected `present`, got `missing`; loose: none; strict: none
- kc:rule/J1439/excellus-ma-ida: requirement LOINC|718-7: expected `absent`, got `invented`; loose: none; strict: none
- kc:rule/J1439/excellus-ma-records: found: expected `True`, got `False`; loose: none; strict: none
- kc:rule/J1439/excellus-ma-records: rule_kind: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/J1439/excellus-ma-records: subject: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/J1439/excellus-ma-records: scope: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/J1439/excellus-ma-records: conditions: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/J1439/excellus-ma-records: locator.page: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/J1439/excellus-ma-records: logic: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/J1439/excellus-ma-records: requirement KCDE|iron-labs-improved: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/J1439/excellus-ma-ndd-ckd: meaning, 27 patients disagree; loose: none; strict: none
- kc:rule/J1439/excellus-ma-ida: meaning, 23 patients disagree; loose: none; strict: none

## mcd-lcd-l40334.json

- LCD-L40334: authority.key: expected `LCD-L40334`, got `CMS-MCD-LCD-L40334`; loose: logic, scope; strict: none
- LCD-L40334: bindings: expected `["('medicare_advantage', 'J6', None, 'drugs')", "('medicare_advantage', 'JK', None, 'drugs')", "('medicare_ffs', 'J6', None, 'drugs')", "('medicare_ffs', 'JK', None, 'drugs')"]`, got `["('medicare_advantage', 'JK', None, 'drugs')", "('medicare_ffs', 'JK', None, 'drugs')"]`; loose: logic, scope; strict: none
- kc:rule/esa-ckd-nd/L40334: conditions: expected `[('dialysis_status', 'in', '["none"]')]`, got `[('dialysis_status', 'in', '["home", "in_center"]'), ('dialysis_status', 'in', '["none"]')]`; loose: logic, scope; strict: logic
- kc:rule/esa-ckd-nd/L40334: requirement LOINC|718-7 group: expected `['LOINC|4544-3', 'LOINC|718-7']`, got `['ICD10CM|D63.1', 'LOINC|4544-3', 'LOINC|718-7']`; loose: logic, scope; strict: logic
- kc:rule/esa-ckd-nd/L40334: requirement LOINC|4544-3 group: expected `['LOINC|4544-3', 'LOINC|718-7']`, got `['ICD10CM|D63.1', 'LOINC|4544-3', 'LOINC|718-7']`; loose: logic, scope; strict: logic
- kc:rule/esa-ckd-nd/L40334: requirement ICD10CM|D63.1: expected `absent`, got `invented`; loose: logic, scope; strict: logic
- kc:rule/esa-ckd-nd/L40334-record: conditions: expected `[('dialysis_status', 'in', '["none"]')]`, got `[]`; loose: none; strict: none
- kc:rule/esa-ckd-nd/L40334-record: requirement LOINC|29463-7 group: expected `['KCDE|esa-dose-units-per-kg', 'LOINC|29463-7']`, got `['KCDE|esa-dose-units-per-kg', 'LOINC|2276-4', 'LOINC|2502-3', 'LOINC|29463-7', 'LOINC|4544-3', 'LOINC|718-7']`; loose: none; strict: none
- kc:rule/esa-ckd-nd/L40334-record: requirement KCDE|esa-dose-units-per-kg group: expected `['KCDE|esa-dose-units-per-kg', 'LOINC|29463-7']`, got `['KCDE|esa-dose-units-per-kg', 'LOINC|2276-4', 'LOINC|2502-3', 'LOINC|29463-7', 'LOINC|4544-3', 'LOINC|718-7']`; loose: none; strict: none
- kc:rule/esa-ckd-nd/L40334-record: requirement LOINC|718-7 group: expected `['LOINC|4544-3', 'LOINC|718-7']`, got `['KCDE|esa-dose-units-per-kg', 'LOINC|2276-4', 'LOINC|2502-3', 'LOINC|29463-7', 'LOINC|4544-3', 'LOINC|718-7']`; loose: none; strict: none
- kc:rule/esa-ckd-nd/L40334-record: requirement LOINC|718-7 logic: expected `any`, got `all`; loose: none; strict: none
- kc:rule/esa-ckd-nd/L40334-record: requirement LOINC|718-7 when: expected `both`, got `initial`; loose: none; strict: none
- kc:rule/esa-ckd-nd/L40334-record: requirement LOINC|4544-3 group: expected `['LOINC|4544-3', 'LOINC|718-7']`, got `['KCDE|esa-dose-units-per-kg', 'LOINC|2276-4', 'LOINC|2502-3', 'LOINC|29463-7', 'LOINC|4544-3', 'LOINC|718-7']`; loose: none; strict: none
- kc:rule/esa-ckd-nd/L40334-record: requirement LOINC|4544-3 logic: expected `any`, got `all`; loose: none; strict: none
- kc:rule/esa-ckd-nd/L40334-record: requirement LOINC|4544-3 when: expected `both`, got `initial`; loose: none; strict: none
- kc:rule/esa-ckd-nd/L40334-record: requirement LOINC|2502-3: expected `present`, got `missing`; loose: none; strict: none
- kc:rule/esa-ckd-nd/L40334-record: requirement LOINC|2276-4: expected `present`, got `missing`; loose: none; strict: none
- kc:rule/esa-ckd-nd/L40334-record: requirement LOINC|2502-3 group: expected `['LOINC|2276-4', 'LOINC|2502-3']`, got `['KCDE|esa-dose-units-per-kg', 'LOINC|2276-4', 'LOINC|2502-3', 'LOINC|29463-7', 'LOINC|4544-3', 'LOINC|718-7']`; loose: none; strict: none
- kc:rule/esa-ckd-nd/L40334-record: requirement LOINC|2276-4 op: expected `gt`, got `ge`; loose: none; strict: none
- kc:rule/esa-ckd-nd/L40334-record: requirement LOINC|2276-4 group: expected `['LOINC|2276-4', 'LOINC|2502-3']`, got `['KCDE|esa-dose-units-per-kg', 'LOINC|2276-4', 'LOINC|2502-3', 'LOINC|29463-7', 'LOINC|4544-3', 'LOINC|718-7']`; loose: none; strict: none
- kc:rule/esa-ckd-nd/L40334-record: requirement LOINC|98979-8 group: expected `['LOINC|98979-8']`, got `['ICD10CM|ckd-not-on-dialysis', 'LOINC|98979-8']`; loose: none; strict: none
- kc:rule/esa-ckd-nd/L40334-record: requirement ICD10CM|ckd-not-on-dialysis: expected `absent`, got `invented`; loose: none; strict: none
- kc:rule/esa-ckd-nd/draft-mcd-lcd-l40334-1: invented rule: expected `absent`, got `invented`; loose: none; strict: none
- kc:rule/esa-ckd-nd/L40334: meaning, 30 patients disagree; loose: logic, scope; strict: logic
- kc:rule/esa-ckd-nd/L40334-record: meaning, 2 patients disagree; loose: none; strict: none
