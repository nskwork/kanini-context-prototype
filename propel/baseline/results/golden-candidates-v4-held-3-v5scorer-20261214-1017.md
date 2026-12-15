# Drafts scored against the approved rules

Folder: `..\kanini-context-prototype-v4\kanini_context\ingest\drafts\v4-held-3`

| Draft | Checks pass | Field accuracy | Gold fields | Missed rules | Extra rules | Codes P/R | Meaning errors | Caught strict | Caught loose | Errors in a passing draft |
|---|---|---|---|---|---|---|---|---|---|---|
| mcd-article-a56462.json | no | 35% (11/31) | 35% (11/31) | 1 | 0 | 100%/100% | 15 | 6/21 | 8/21 | 0 |
| mcd-lcd-l34356.json | no | 94% (45/48) | 96% (45/47) | 0 | 1 | 100%/100% | 0 | 0/3 | 2/3 | 0 |
| uhc-ma-partb-step-therapy.json | no | 44% (7/16) | 47% (7/15) | 0 | 1 | 100%/100% | 10 | 0/10 | 2/10 | 0 |

All drafts: 63 of 95 fields right (66%); 63 of 93 fields of the approved files (68%); 1 rules and 0 program entries missed; 2 extra rules; decisions: 104 of 198 patient answers agree (53%), 1 of 4 approved rules agree on every patient; 25 meaning disagreements; 6 of 34 errors caught strictly, 12 loosely; 0 errors in drafts that pass every check (0 of them with no warning on the rule); 0 errors in the 0 drafts that pass the automated checks (leaving out the model's second check).

## mcd-article-a56462.json

- kc:rule/esa-ckd-nd/A56462-dx: rule_kind: expected `coverage_criteria`, got `documentation_requirement`; loose: logic; strict: none
- kc:rule/esa-ckd-nd/A56462-dx: locator.page: expected `9`, got `6`; loose: logic; strict: none
- kc:rule/esa-ckd-nd/A56462-dx: requirement ICD10CM|D63.1: expected `present`, got `missing`; loose: logic; strict: logic
- kc:rule/esa-ckd-nd/A56462-dx: requirement ICD10CM|ckd-not-on-dialysis: expected `present`, got `missing`; loose: logic; strict: logic
- kc:rule/esa-ckd-nd/A56462-dx: requirement LOINC|2164-2: expected `absent`, got `invented`; loose: logic; strict: logic
- kc:rule/esa-ckd-nd/A56462-dx: requirement LOINC|2160-0: expected `absent`, got `invented`; loose: logic; strict: logic
- kc:rule/esa-ckd-nd/A56462-dx: requirement LOINC|98979-8: expected `absent`, got `invented`; loose: logic; strict: logic
- kc:rule/esa-ckd-nd/A56462-record: found: expected `True`, got `False`; loose: none; strict: none
- kc:rule/esa-ckd-nd/A56462-record: rule_kind: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/esa-ckd-nd/A56462-record: subject: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/esa-ckd-nd/A56462-record: scope: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/esa-ckd-nd/A56462-record: conditions: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/esa-ckd-nd/A56462-record: locator.page: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/esa-ckd-nd/A56462-record: logic: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/esa-ckd-nd/A56462-record: requirement LOINC|29463-7: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/esa-ckd-nd/A56462-record: requirement KCDE|esa-dose-units-per-kg: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/esa-ckd-nd/A56462-record: requirement LOINC|718-7: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/esa-ckd-nd/A56462-record: requirement LOINC|4544-3: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/esa-ckd-nd/A56462-record: requirement LOINC|2502-3: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/esa-ckd-nd/A56462-record: requirement LOINC|2276-4: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/esa-ckd-nd/A56462-dx: meaning, 15 patients disagree; loose: logic; strict: logic

## mcd-lcd-l34356.json

- kc:rule/esa-ckd-nd/L34356: payload.not_modelled: expected `None`, got `['The item names the anemia as anemia of ESRD, although the lead-in is for chronic kidney disease patients not on dialysis. Only the Hgb/Hct thresholds are modelled.: "Anemia of ESRD"', 'A therapy goal and dose-titration guidance for all non-chemotherapy indications, not a coverage test.: "Hemoglobin levels should not intentionally exceed 11g/dL due to increased risk of adverse events."', 'Dose-titration expectation, with no testable limit.: "Doses must be titrated according to the patient\'s response."', 'Dosing guidance with no testable threshold.: "Use the lowest dose of an ESA that will gradually increase the Hgb concentration to the lowest level sufficient to avoid the need for red blood cell transfusion."']`; loose: scope; strict: none
- kc:rule/esa-ckd-nd/L34356: requirement LOINC|2160-0 unit: expected `mg/dl`, got `None`; loose: scope; strict: none
- kc:rule/esa-ckd-nd/draft-L34356-0: invented rule: expected `absent`, got `invented`; loose: none; strict: none

## uhc-ma-partb-step-therapy.json

- UHC-MA-PARTB-STEP: authority.key: expected `UHC-MA-PARTB-STEP`, got `UHC-UHC-MA-PARTB-STEP-THERAPY`; loose: codes, quote; strict: none
- kc:rule/J1439/uhc-step-therapy: rule_kind: expected `documentation_requirement`, got `approval_required`; loose: none; strict: none
- kc:rule/J1439/uhc-step-therapy: conditions: expected `[('dialysis_status', 'in', '["none"]')]`, got `[]`; loose: none; strict: none
- kc:rule/J1439/uhc-step-therapy: locator.page: expected `8`, got `2`; loose: none; strict: none
- kc:rule/J1439/uhc-step-therapy: payload.logic: expected `any`, got `None`; loose: none; strict: none
- kc:rule/J1439/uhc-step-therapy: requirement KCDE|iv-iron-preferred-trials: expected `present`, got `missing`; loose: none; strict: none
- kc:rule/J1439/uhc-step-therapy: requirement KCDE|iv-iron-preferred-intolerance: expected `present`, got `missing`; loose: none; strict: none
- kc:rule/J1439/uhc-step-therapy: requirement KCDE|iv-iron-continuation-365d: expected `present`, got `missing`; loose: none; strict: none
- kc:rule/iv-iron/draft-uhc-ma-partb-step-therapy-0: invented rule: expected `absent`, got `invented`; loose: quote; strict: none
- kc:rule/J1439/uhc-step-therapy: meaning, 10 patients disagree; loose: none; strict: none
