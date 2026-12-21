# Drafts scored against the approved rules

Folder: `kanini_context\ingest\drafts\v5-final-3`

| Draft | Checks pass | Field accuracy | Gold fields | Missed rules | Extra rules | Codes P/R | Meaning errors | Caught strict | Caught loose | Errors in a passing draft |
|---|---|---|---|---|---|---|---|---|---|---|
| chpw-epoetin-pm136.json | no | 65% (30/46) | 68% (30/44) | 0 | 2 | 0%/100% | 15 | 10/18 | 11/18 | 0 |
| excellus-iv-iron-116.json | yes | 20% (10/51) | 22% (10/46) | 2 | 5 | 100%/100% | 27 | 3/42 | 4/42 | 42 |
| mcd-lcd-l40334.json | no | 69% (70/102) | 69% (70/101) | 0 | 1 | 100%/100% | 29 | 15/34 | 17/34 | 0 |

All drafts: 110 of 199 fields right (55%); 110 of 191 fields of the approved files (58%); 2 rules and 0 program entries missed; 8 extra rules; decisions: 165 of 400 patient answers agree (41%), 1 of 8 approved rules agree on every patient; 71 meaning disagreements; 28 of 94 errors caught strictly, 32 loosely; 42 errors in drafts that pass every check (38 of them with no warning on the rule); 42 errors in the 1 drafts that pass the automated checks (leaving out the model's second check).

## chpw-epoetin-pm136.json

- CHPW-PM136: authority.key: expected `CHPW-PM136`, got `SRC-CHPW-EPOETIN-PM136`; loose: codes, logic, quote, scope; strict: none
- CHPW-PM136: edition.valid_from: expected `2026-05-15`, got `2026-12-15`; loose: codes, logic, quote, scope; strict: quote
- CHPW-PM136: bindings: expected `["('medicare_advantage', 'WA', 'chpw-ma', 'drugs')"]`, got `[]`; loose: codes, logic, quote, scope; strict: quote
- CHPW-PM136: codes: expected `[]`, got `['HCPCS|J0888', 'HCPCS|Q5106']`; loose: codes, logic, quote, scope; strict: codes
- kc:rule/esa-ckd-nd/chpw-ma: scope: expected `{'program': 'medicare_advantage', 'payer': 'chpw'}`, got `{}`; loose: logic, scope; strict: scope
- kc:rule/esa-ckd-nd/chpw-ma: payload.logic: expected `all`, got `any`; loose: logic, scope; strict: logic
- kc:rule/esa-ckd-nd/chpw-ma: requirement LOINC|718-7 value: expected `12`, got `11`; loose: logic, scope; strict: logic
- kc:rule/esa-ckd-nd/chpw-ma: requirement LOINC|718-7 when: expected `continuation`, got `initial`; loose: logic, scope; strict: logic
- kc:rule/esa-ckd-nd/chpw-ma: requirement KCDE|esa-dose-and-route: expected `absent`, got `invented`; loose: logic, scope; strict: logic
- kc:rule/esa-ckd-nd/chpw-ma-record: scope: expected `{'program': 'medicare_advantage', 'payer': 'chpw'}`, got `{}`; loose: none; strict: none
- kc:rule/esa-ckd-nd/chpw-ma-record: requirement LOINC|29463-7 group: expected `['KCDE|esa-dose-and-route', 'LOINC|29463-7']`, got `['LOINC|29463-7']`; loose: none; strict: none
- kc:rule/esa-ckd-nd/chpw-ma-record: requirement LOINC|29463-7 when: expected `both`, got `initial`; loose: none; strict: none
- kc:rule/esa-ckd-nd/chpw-ma-record: requirement KCDE|esa-dose-and-route: expected `present`, got `missing`; loose: none; strict: none
- kc:rule/esa-ckd-nd/chpw-ma-record: requirement KCDE|prescriber-specialty: expected `absent`, got `invented`; loose: none; strict: none
- kc:rule/esa-ckd-nd/draft-chpw-epoetin-pm136-1: invented rule: expected `absent`, got `invented`; loose: none; strict: none
- kc:rule/esa-ckd-nd/draft-chpw-epoetin-pm136-2: invented rule: expected `absent`, got `invented`; loose: logic, scope; strict: scope
- kc:rule/esa-ckd-nd/chpw-ma: meaning, 14 patients disagree; loose: logic, scope; strict: logic
- kc:rule/esa-ckd-nd/chpw-ma-record: meaning, 1 patients disagree; loose: none; strict: none

## excellus-iv-iron-116.json

- EXCELLUS-PHARMACY-116: authority.key: expected `EXCELLUS-PHARMACY-116`, got `SRC-EXCELLUS-IV-IRON-116`; loose: quote, scope; strict: none
- EXCELLUS-PHARMACY-116: edition.valid_from: expected `2026-09-14`, got `2026-12-15`; loose: quote, scope; strict: quote
- EXCELLUS-PHARMACY-116: bindings: expected `["('medicare_advantage', 'NY', 'excellus-ma', 'drugs')"]`, got `[]`; loose: quote, scope; strict: quote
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
- kc:rule/J1439/excellus-ma-ida: found: expected `True`, got `False`; loose: none; strict: none
- kc:rule/J1439/excellus-ma-ida: rule_kind: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/J1439/excellus-ma-ida: subject: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/J1439/excellus-ma-ida: scope: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/J1439/excellus-ma-ida: conditions: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/J1439/excellus-ma-ida: locator.page: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/J1439/excellus-ma-ida: logic: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/J1439/excellus-ma-ida: not_modelled: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/J1439/excellus-ma-ida: requirement LOINC|2276-4: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/J1439/excellus-ma-ida: requirement LOINC|2502-3: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/J1439/excellus-ma-ida: requirement KCDE|oral-iron-30d-inadequate: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/J1439/excellus-ma-ida: requirement KCDE|oral-iron-intolerance: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/J1439/excellus-ma-ida: requirement KCDE|oral-iron-not-appropriate: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/J1439/excellus-ma-records: found: expected `True`, got `False`; loose: none; strict: none
- kc:rule/J1439/excellus-ma-records: rule_kind: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/J1439/excellus-ma-records: subject: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/J1439/excellus-ma-records: scope: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/J1439/excellus-ma-records: conditions: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/J1439/excellus-ma-records: locator.page: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/J1439/excellus-ma-records: logic: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/J1439/excellus-ma-records: requirement KCDE|iron-labs-improved: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/iv-iron/draft-excellus-iv-iron-116-0: invented rule: expected `absent`, got `invented`; loose: none; strict: none
- kc:rule/iv-iron/draft-excellus-iv-iron-116-1: invented rule: expected `absent`, got `invented`; loose: scope; strict: scope
- kc:rule/iv-iron/draft-excellus-iv-iron-116-2: invented rule: expected `absent`, got `invented`; loose: none; strict: none
- kc:rule/iv-iron/draft-excellus-iv-iron-116-4: invented rule: expected `absent`, got `invented`; loose: none; strict: none
- kc:rule/iv-iron/draft-excellus-iv-iron-116-5: invented rule: expected `absent`, got `invented`; loose: none; strict: none
- kc:rule/J1439/excellus-ma-ndd-ckd: meaning, 27 patients disagree; loose: none; strict: none

## mcd-lcd-l40334.json

- LCD-L40334: authority.key: expected `LCD-L40334`, got `CMS-MCD-LCD-L40334`; loose: logic, scope; strict: none
- LCD-L40334: bindings: expected `["('medicare_advantage', 'J6', None, 'drugs')", "('medicare_advantage', 'JK', None, 'drugs')", "('medicare_ffs', 'J6', None, 'drugs')", "('medicare_ffs', 'JK', None, 'drugs')"]`, got `["('medicare_advantage', 'JK', None, 'drugs')", "('medicare_ffs', 'JK', None, 'drugs')"]`; loose: logic, scope; strict: none
- kc:rule/esa-ckd-nd/L40334: requirement LOINC|718-7 op: expected `lt`, got `present`; loose: logic, scope; strict: logic
- kc:rule/esa-ckd-nd/L40334: requirement LOINC|718-7 value: expected `10`, got `None`; loose: logic, scope; strict: logic
- kc:rule/esa-ckd-nd/L40334: requirement LOINC|718-7 unit: expected `g/dl`, got `None`; loose: logic, scope; strict: logic
- kc:rule/esa-ckd-nd/L40334: requirement LOINC|718-7 when: expected `initial`, got `both`; loose: logic, scope; strict: logic
- kc:rule/esa-ckd-nd/L40334: requirement LOINC|4544-3 op: expected `lt`, got `present`; loose: logic, scope; strict: logic
- kc:rule/esa-ckd-nd/L40334: requirement LOINC|4544-3 value: expected `30`, got `None`; loose: logic, scope; strict: logic
- kc:rule/esa-ckd-nd/L40334: requirement LOINC|4544-3 unit: expected `%`, got `None`; loose: logic, scope; strict: logic
- kc:rule/esa-ckd-nd/L40334: requirement LOINC|4544-3 when: expected `initial`, got `both`; loose: logic, scope; strict: logic
- kc:rule/esa-ckd-nd/L40334: requirement LOINC|2160-0|date lookback: expected `30`, got `None`; loose: logic, scope; strict: logic
- kc:rule/esa-ckd-nd/L40334: requirement LOINC|98979-8 op: expected `lt`, got `present`; loose: logic, scope; strict: logic
- kc:rule/esa-ckd-nd/L40334: requirement LOINC|98979-8 value: expected `60`, got `None`; loose: logic, scope; strict: logic
- kc:rule/esa-ckd-nd/L40334: requirement LOINC|98979-8 unit: expected `ml/min/1.73m2`, got `None`; loose: logic, scope; strict: logic
- kc:rule/esa-ckd-nd/L40334: requirement ICD10CM|D63.1: expected `absent`, got `invented`; loose: logic, scope; strict: logic
- kc:rule/esa-ckd-nd/L40334: requirement ICD10CM|ckd-not-on-dialysis: expected `absent`, got `invented`; loose: logic, scope; strict: logic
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
- kc:rule/esa-ckd-nd/L40334-record: requirement LOINC|2276-4 group: expected `['LOINC|2276-4', 'LOINC|2502-3']`, got `['KCDE|esa-dose-units-per-kg', 'LOINC|2276-4', 'LOINC|2502-3', 'LOINC|29463-7', 'LOINC|4544-3', 'LOINC|718-7']`; loose: none; strict: none
- kc:rule/esa-ckd-nd/L40334-record: requirement LOINC|98979-8 group: expected `['LOINC|98979-8']`, got `['ICD10CM|ckd-not-on-dialysis', 'LOINC|98979-8']`; loose: none; strict: none
- kc:rule/esa-ckd-nd/L40334-record: requirement ICD10CM|ckd-not-on-dialysis: expected `absent`, got `invented`; loose: none; strict: none
- kc:rule/esa-ckd-nd/draft-mcd-lcd-l40334-1: invented rule: expected `absent`, got `invented`; loose: none; strict: none
- kc:rule/esa-ckd-nd/L40334: meaning, 27 patients disagree; loose: logic, scope; strict: logic
- kc:rule/esa-ckd-nd/L40334-record: meaning, 2 patients disagree; loose: none; strict: none
