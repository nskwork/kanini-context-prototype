# Drafts scored against the approved rules

Folder: `kanini_context\ingest\drafts\v5-final-1`

| Draft | Checks pass | Field accuracy | Gold fields | Missed rules | Extra rules | Codes P/R | Meaning errors | Caught strict | Caught loose | Errors in a passing draft |
|---|---|---|---|---|---|---|---|---|---|---|
| chpw-epoetin-pm136.json | no | 74% (37/50) | 76% (37/49) | 0 | 1 | 0%/100% | 13 | 8/14 | 10/14 | 0 |
| excellus-iv-iron-116.json | yes | 59% (45/76) | 59% (45/76) | 1 | 0 | 100%/100% | 28 | 2/33 | 3/33 | 33 |
| mcd-lcd-l40334.json | no | 82% (93/113) | 82% (93/113) | 0 | 0 | 100%/100% | 3 | 3/22 | 22/22 | 0 |

All drafts: 175 of 239 fields right (73%); 175 of 238 fields of the approved files (74%); 1 rules and 0 program entries missed; 1 extra rules; decisions: 229 of 350 patient answers agree (65%), 1 of 8 approved rules agree on every patient; 44 meaning disagreements; 13 of 69 errors caught strictly, 35 loosely; 33 errors in drafts that pass every check (30 of them with no warning on the rule); 33 errors in the 1 drafts that pass the automated checks (leaving out the model's second check).

## chpw-epoetin-pm136.json

- CHPW-PM136: authority.key: expected `CHPW-PM136`, got `SRC-CHPW-EPOETIN-PM136`; loose: codes, logic, quote, scope; strict: none
- CHPW-PM136: edition.valid_from: expected `2026-05-15`, got `2026-12-15`; loose: codes, logic, quote, scope; strict: quote
- CHPW-PM136: bindings: expected `["('medicare_advantage', 'WA', 'chpw-ma', 'drugs')"]`, got `[]`; loose: codes, logic, quote, scope; strict: quote
- CHPW-PM136: codes: expected `[]`, got `['HCPCS|J0888', 'HCPCS|Q5106']`; loose: codes, logic, quote, scope; strict: codes
- kc:rule/esa-ckd-nd/chpw-ma: scope: expected `{'program': 'medicare_advantage', 'payer': 'chpw'}`, got `{}`; loose: logic, scope; strict: scope
- kc:rule/esa-ckd-nd/chpw-ma: payload.logic: expected `all`, got `any`; loose: logic, scope; strict: logic
- kc:rule/esa-ckd-nd/chpw-ma: requirement LOINC|718-7 value: expected `12`, got `11`; loose: logic, scope; strict: logic
- kc:rule/esa-ckd-nd/chpw-ma: requirement LOINC|718-7 when: expected `continuation`, got `initial`; loose: logic, scope; strict: logic
- kc:rule/esa-ckd-nd/chpw-ma-record: scope: expected `{'program': 'medicare_advantage', 'payer': 'chpw'}`, got `{}`; loose: none; strict: none
- kc:rule/esa-ckd-nd/chpw-ma-record: requirement LOINC|29463-7 group: expected `['KCDE|esa-dose-and-route', 'LOINC|29463-7']`, got `['LOINC|29463-7']`; loose: none; strict: none
- kc:rule/esa-ckd-nd/chpw-ma-record: requirement KCDE|esa-dose-and-route group: expected `['KCDE|esa-dose-and-route', 'LOINC|29463-7']`, got `['KCDE|esa-dose-and-route']`; loose: none; strict: none
- kc:rule/esa-ckd-nd/chpw-ma-record: requirement KCDE|prescriber-specialty: expected `absent`, got `invented`; loose: none; strict: none
- kc:rule/esa-ckd-nd/draft-chpw-epoetin-pm136-1: invented rule: expected `absent`, got `invented`; loose: logic; strict: none
- kc:rule/esa-ckd-nd/chpw-ma: meaning, 13 patients disagree; loose: logic, scope; strict: logic

## excellus-iv-iron-116.json

- EXCELLUS-PHARMACY-116: authority.key: expected `EXCELLUS-PHARMACY-116`, got `SRC-EXCELLUS-IV-IRON-116`; loose: quote; strict: none
- EXCELLUS-PHARMACY-116: edition.valid_from: expected `2026-09-14`, got `2026-12-15`; loose: quote; strict: quote
- EXCELLUS-PHARMACY-116: bindings: expected `["('medicare_advantage', 'NY', 'excellus-ma', 'drugs')"]`, got `[]`; loose: quote; strict: quote
- kc:rule/J1439/excellus-ma-pa: scope: expected `{'program': 'medicare_advantage', 'payer': 'excellus'}`, got `{}`; loose: none; strict: none
- kc:rule/J1439/excellus-ma-pa: payload.applies_to: expected `initial`, got `None`; loose: none; strict: none
- kc:rule/J1439/excellus-ma-ndd-ckd: subject: expected `{'code': 'HCPCS|J1439'}`, got `{'concept': 'iv-iron'}`; loose: none; strict: none
- kc:rule/J1439/excellus-ma-ndd-ckd: scope: expected `{'program': 'medicare_advantage', 'payer': 'excellus'}`, got `{}`; loose: none; strict: none
- kc:rule/J1439/excellus-ma-ndd-ckd: requirement LOINC|718-7 when: expected `initial`, got `both`; loose: none; strict: none
- kc:rule/J1439/excellus-ma-ndd-ckd: requirement LOINC|2276-4 value: expected `300`, got `100`; loose: none; strict: none
- kc:rule/J1439/excellus-ma-ndd-ckd: requirement LOINC|2276-4 when: expected `initial`, got `both`; loose: none; strict: none
- kc:rule/J1439/excellus-ma-ndd-ckd: requirement LOINC|2276-4 value: expected `100`, got `300`; loose: none; strict: none
- kc:rule/J1439/excellus-ma-ndd-ckd: requirement LOINC|2276-4 logic: expected `any`, got `all`; loose: none; strict: none
- kc:rule/J1439/excellus-ma-ndd-ckd: requirement LOINC|2276-4 when: expected `initial`, got `both`; loose: none; strict: none
- kc:rule/J1439/excellus-ma-ndd-ckd: requirement LOINC|2502-3 logic: expected `any`, got `all`; loose: none; strict: none
- kc:rule/J1439/excellus-ma-ndd-ckd: requirement LOINC|2502-3 when: expected `initial`, got `both`; loose: none; strict: none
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
- kc:rule/J1439/excellus-ma-records: subject: expected `{'code': 'HCPCS|J1439'}`, got `{'concept': 'iv-iron'}`; loose: none; strict: none
- kc:rule/J1439/excellus-ma-records: scope: expected `{'program': 'medicare_advantage', 'payer': 'excellus'}`, got `{}`; loose: none; strict: none
- kc:rule/J1439/excellus-ma-records: requirement KCDE|iron-labs-improved when: expected `continuation`, got `both`; loose: none; strict: none
- kc:rule/J1439/excellus-ma-ndd-ckd: meaning, 19 patients disagree; loose: none; strict: none
- kc:rule/J1439/excellus-ma-records: meaning, 9 patients disagree; loose: none; strict: none

## mcd-lcd-l40334.json

- LCD-L40334: authority.key: expected `LCD-L40334`, got `CMS-MCD-LCD-L40334`; loose: logic, numbers, scope; strict: none
- LCD-L40334: bindings: expected `["('medicare_advantage', 'J6', None, 'drugs')", "('medicare_advantage', 'JK', None, 'drugs')", "('medicare_ffs', 'J6', None, 'drugs')", "('medicare_ffs', 'JK', None, 'drugs')"]`, got `["('medicare_advantage', 'JK', None, 'drugs')", "('medicare_ffs', 'JK', None, 'drugs')"]`; loose: logic, numbers, scope; strict: none
- kc:rule/esa-ckd-nd/L40334: requirement ICD10CM|D63.1: expected `absent`, got `invented`; loose: logic, scope; strict: logic
- kc:rule/esa-ckd-nd/L40334-record: conditions: expected `[('dialysis_status', 'in', '["none"]')]`, got `[]`; loose: numbers; strict: none
- kc:rule/esa-ckd-nd/L40334-record: locator.page: expected `22`, got `21`; loose: numbers; strict: none
- kc:rule/esa-ckd-nd/L40334-record: requirement LOINC|29463-7 group: expected `['KCDE|esa-dose-units-per-kg', 'LOINC|29463-7']`, got `['ICD10CM|ckd-not-on-dialysis', 'KCDE|esa-dose-units-per-kg', 'LOINC|2276-4', 'LOINC|2502-3', 'LOINC|29463-7', 'LOINC|4544-3', 'LOINC|718-7', 'LOINC|98979-8']`; loose: numbers; strict: none
- kc:rule/esa-ckd-nd/L40334-record: requirement KCDE|esa-dose-units-per-kg group: expected `['KCDE|esa-dose-units-per-kg', 'LOINC|29463-7']`, got `['ICD10CM|ckd-not-on-dialysis', 'KCDE|esa-dose-units-per-kg', 'LOINC|2276-4', 'LOINC|2502-3', 'LOINC|29463-7', 'LOINC|4544-3', 'LOINC|718-7', 'LOINC|98979-8']`; loose: numbers; strict: none
- kc:rule/esa-ckd-nd/L40334-record: requirement LOINC|718-7 group: expected `['LOINC|4544-3', 'LOINC|718-7']`, got `['ICD10CM|ckd-not-on-dialysis', 'KCDE|esa-dose-units-per-kg', 'LOINC|2276-4', 'LOINC|2502-3', 'LOINC|29463-7', 'LOINC|4544-3', 'LOINC|718-7', 'LOINC|98979-8']`; loose: numbers; strict: none
- kc:rule/esa-ckd-nd/L40334-record: requirement LOINC|718-7 logic: expected `any`, got `all`; loose: numbers; strict: none
- kc:rule/esa-ckd-nd/L40334-record: requirement LOINC|718-7 when: expected `both`, got `initial`; loose: numbers; strict: none
- kc:rule/esa-ckd-nd/L40334-record: requirement LOINC|4544-3 group: expected `['LOINC|4544-3', 'LOINC|718-7']`, got `['ICD10CM|ckd-not-on-dialysis', 'KCDE|esa-dose-units-per-kg', 'LOINC|2276-4', 'LOINC|2502-3', 'LOINC|29463-7', 'LOINC|4544-3', 'LOINC|718-7', 'LOINC|98979-8']`; loose: numbers; strict: none
- kc:rule/esa-ckd-nd/L40334-record: requirement LOINC|4544-3 logic: expected `any`, got `all`; loose: numbers; strict: none
- kc:rule/esa-ckd-nd/L40334-record: requirement LOINC|4544-3 when: expected `both`, got `initial`; loose: numbers; strict: none
- kc:rule/esa-ckd-nd/L40334-record: requirement LOINC|2502-3 group: expected `['LOINC|2276-4', 'LOINC|2502-3']`, got `['LOINC|2502-3']`; loose: numbers; strict: none
- kc:rule/esa-ckd-nd/L40334-record: requirement LOINC|2276-4 group: expected `['LOINC|2276-4', 'LOINC|2502-3']`, got `['LOINC|2276-4']`; loose: numbers; strict: none
- kc:rule/esa-ckd-nd/L40334-record: requirement LOINC|2502-3 group: expected `['LOINC|2276-4', 'LOINC|2502-3']`, got `['LOINC|2502-3']`; loose: numbers; strict: none
- kc:rule/esa-ckd-nd/L40334-record: requirement LOINC|2276-4 group: expected `['LOINC|2276-4', 'LOINC|2502-3']`, got `['LOINC|2276-4']`; loose: numbers; strict: none
- kc:rule/esa-ckd-nd/L40334-record: requirement LOINC|98979-8 group: expected `['LOINC|98979-8']`, got `['ICD10CM|ckd-not-on-dialysis', 'KCDE|esa-dose-units-per-kg', 'LOINC|2276-4', 'LOINC|2502-3', 'LOINC|29463-7', 'LOINC|4544-3', 'LOINC|718-7', 'LOINC|98979-8']`; loose: numbers; strict: none
- kc:rule/esa-ckd-nd/L40334-record: requirement ICD10CM|ckd-not-on-dialysis: expected `absent`, got `invented`; loose: numbers; strict: none
- kc:rule/esa-ckd-nd/L40334-record: requirement KCDE|anemia-other-causes-assessed: expected `absent`, got `invented`; loose: numbers; strict: none
- kc:rule/esa-ckd-nd/L40334: meaning, 1 patients disagree; loose: logic, scope; strict: logic
- kc:rule/esa-ckd-nd/L40334-record: meaning, 2 patients disagree; loose: numbers; strict: numbers
