# Drafts scored against the approved rules

Folder: `..\kanini-context-prototype-v4\kanini_context\ingest\drafts\v4-dev-r1`

| Draft | Checks pass | Field accuracy | Gold fields | Missed rules | Extra rules | Codes P/R | Meaning errors | Caught strict | Caught loose | Errors in a passing draft |
|---|---|---|---|---|---|---|---|---|---|---|
| cfr-42-422-572.json | yes | 100% (13/13) | 100% (13/13) | 0 | 0 | 100%/100% | 0 | 0/0 | 0/0 | 0 |
| cms-pa-programs.json | yes | 17% (2/12) | 17% (2/12) | 0 (+8 entries) | 0 | 100%/100% | 0 | 0/10 | 0/10 | 10 |
| ecfr-42-422-568.json | yes | 100% (13/13) | 100% (13/13) | 0 | 0 | 100%/100% | 0 | 0/0 | 0/0 | 0 |
| mcd-article-a58982.json | no | 76% (52/68) | 80% (52/65) | 0 | 3 | 100%/100% | 15 | 11/18 | 16/18 | 0 |
| mcd-lcd-l39237.json | no | 81% (73/90) | 84% (73/87) | 0 | 3 | 100%/100% | 30 | 3/19 | 3/19 | 0 |
| uhc-ma-pa-list.json | no | 39% (12/31) | 39% (12/31) | 2 | 0 | 100%/100% | 0 | 2/19 | 1/19 | 0 |

All drafts: 165 of 227 fields right (73%); 165 of 221 fields of the approved files (75%); 2 rules and 8 program entries missed; 6 extra rules; decisions: 162 of 307 patient answers agree (53%), 3 of 9 approved rules agree on every patient; 45 meaning disagreements; 16 of 66 errors caught strictly, 20 loosely; 10 errors in drafts that pass every check (10 of them with no warning on the rule); 10 errors in the 3 drafts that pass the automated checks (leaving out the model's second check).

## cms-pa-programs.json

- CMS-PA-HOPD: entry found: expected `True`, got `False`; loose: none; strict: none
- CMS-PA-RSNAT: entry found: expected `True`, got `False`; loose: none; strict: none
- CMS-PA-DMEPOS: entry found: expected `True`, got `False`; loose: none; strict: none
- CMS-RCD-HH: entry found: expected `True`, got `False`; loose: none; strict: none
- CMS-RCD-IRF: entry found: expected `True`, got `False`; loose: none; strict: none
- CMS-WISER: authority.key: expected `CMS-WISER`, got `CMS-WM`; loose: none; strict: none
- CMS-WISER: bindings: expected `["('medicare_ffs', 'AZ', None, 'all')", "('medicare_ffs', 'NJ', None, 'all')", "('medicare_ffs', 'OH', None, 'all')", "('medicare_ffs', 'OK', None, 'all')", "('medicare_ffs', 'TX', None, 'all')", "('medicare_ffs', 'WA', None, 'all')"]`, got `["('medicare_ffs', 'US', None, 'all')"]`; loose: none; strict: none
- CMS-PA-ASC: entry found: expected `True`, got `False`; loose: none; strict: none
- CMS-PPA-DMEPOS: entry found: expected `True`, got `False`; loose: none; strict: none
- CMS-RCD-IRF-EXP: entry found: expected `True`, got `False`; loose: none; strict: none

## mcd-article-a58982.json

- kc:rule/esa-ckd-nd/A58982-dx: locator.page: expected `10`, got `7`; loose: numbers, scope; strict: none
- kc:rule/esa-ckd-nd/A58982-dx: requirement ICD10CM|D63.1: expected `present`, got `missing`; loose: numbers, scope; strict: none
- kc:rule/esa-ckd-nd/A58982-dx: requirement ICD10CM|ckd-not-on-dialysis: expected `present`, got `missing`; loose: numbers, scope; strict: none
- kc:rule/esa-ckd-nd/A58982-dx: requirement LOINC|98979-8: expected `absent`, got `invented`; loose: numbers, scope; strict: none
- kc:rule/esa-ckd-nd/A58982-record: conditions: expected `[('dialysis_status', 'in', '["none"]')]`, got `[]`; loose: logic; strict: logic
- kc:rule/esa-ckd-nd/A58982-record: requirement LOINC|85354-9 group: expected `['LOINC|29463-7', 'LOINC|85354-9']`, got `['KCDE|anemia-other-causes-assessed', 'KCDE|esa-dose-and-route', 'LOINC|29463-7', 'LOINC|4544-3', 'LOINC|718-7', 'LOINC|85354-9']`; loose: logic; strict: logic
- kc:rule/esa-ckd-nd/A58982-record: requirement LOINC|29463-7 group: expected `['LOINC|29463-7', 'LOINC|85354-9']`, got `['KCDE|anemia-other-causes-assessed', 'KCDE|esa-dose-and-route', 'LOINC|29463-7', 'LOINC|4544-3', 'LOINC|718-7', 'LOINC|85354-9']`; loose: logic; strict: logic
- kc:rule/esa-ckd-nd/A58982-record: requirement LOINC|718-7 group: expected `['LOINC|4544-3', 'LOINC|718-7']`, got `['KCDE|anemia-other-causes-assessed', 'KCDE|esa-dose-and-route', 'LOINC|29463-7', 'LOINC|4544-3', 'LOINC|718-7', 'LOINC|85354-9']`; loose: logic; strict: logic
- kc:rule/esa-ckd-nd/A58982-record: requirement LOINC|718-7 logic: expected `any`, got `all`; loose: logic; strict: logic
- kc:rule/esa-ckd-nd/A58982-record: requirement LOINC|4544-3 group: expected `['LOINC|4544-3', 'LOINC|718-7']`, got `['KCDE|anemia-other-causes-assessed', 'KCDE|esa-dose-and-route', 'LOINC|29463-7', 'LOINC|4544-3', 'LOINC|718-7', 'LOINC|85354-9']`; loose: logic; strict: logic
- kc:rule/esa-ckd-nd/A58982-record: requirement LOINC|4544-3 logic: expected `any`, got `all`; loose: logic; strict: logic
- kc:rule/esa-ckd-nd/A58982-record: requirement KCDE|anemia-other-causes-assessed group: expected `['KCDE|anemia-other-causes-assessed', 'KCDE|esa-dose-and-route']`, got `['KCDE|anemia-other-causes-assessed', 'KCDE|esa-dose-and-route', 'LOINC|29463-7', 'LOINC|4544-3', 'LOINC|718-7', 'LOINC|85354-9']`; loose: logic; strict: logic
- kc:rule/esa-ckd-nd/A58982-record: requirement KCDE|esa-dose-and-route group: expected `['KCDE|anemia-other-causes-assessed', 'KCDE|esa-dose-and-route']`, got `['KCDE|anemia-other-causes-assessed', 'KCDE|esa-dose-and-route', 'LOINC|29463-7', 'LOINC|4544-3', 'LOINC|718-7', 'LOINC|85354-9']`; loose: logic; strict: logic
- kc:rule/esa-ckd-nd/draft-A58982-1: invented rule: expected `absent`, got `invented`; loose: none; strict: none
- kc:rule/esa-ckd-nd/draft-A58982-3: invented rule: expected `absent`, got `invented`; loose: none; strict: none
- kc:rule/esa-ckd-nd/draft-A58982-4: invented rule: expected `absent`, got `invented`; loose: numbers; strict: none
- kc:rule/esa-ckd-nd/A58982-dx: meaning, 13 patients disagree; loose: numbers, scope; strict: numbers
- kc:rule/esa-ckd-nd/A58982-record: meaning, 2 patients disagree; loose: logic; strict: logic

## mcd-lcd-l39237.json

- kc:rule/esa-ckd-nd/L39237: conditions: expected `[('dialysis_status', 'in', '["none"]')]`, got `[('dialysis_status', 'in', '["home", "in_center"]'), ('dialysis_status', 'in', '["none"]')]`; loose: logic, scope; strict: logic
- kc:rule/esa-ckd-nd/L39237: requirement ICD10CM|D63.1: expected `absent`, got `invented`; loose: logic, scope; strict: logic
- kc:rule/esa-ckd-nd/L39237-record: conditions: expected `[('dialysis_status', 'in', '["none"]')]`, got `[]`; loose: none; strict: none
- kc:rule/esa-ckd-nd/L39237-record: requirement LOINC|29463-7 group: expected `['KCDE|esa-dose-units-per-kg', 'LOINC|29463-7']`, got `['LOINC|2276-4', 'LOINC|2502-3', 'LOINC|29463-7', 'LOINC|718-7']`; loose: none; strict: none
- kc:rule/esa-ckd-nd/L39237-record: requirement KCDE|esa-dose-units-per-kg: expected `present`, got `missing`; loose: none; strict: none
- kc:rule/esa-ckd-nd/L39237-record: requirement LOINC|718-7 group: expected `['LOINC|4544-3', 'LOINC|718-7']`, got `['LOINC|2276-4', 'LOINC|2502-3', 'LOINC|29463-7', 'LOINC|718-7']`; loose: none; strict: none
- kc:rule/esa-ckd-nd/L39237-record: requirement LOINC|718-7 logic: expected `any`, got `all`; loose: none; strict: none
- kc:rule/esa-ckd-nd/L39237-record: requirement LOINC|4544-3: expected `present`, got `missing`; loose: none; strict: none
- kc:rule/esa-ckd-nd/L39237-record: requirement LOINC|2502-3: expected `present`, got `missing`; loose: none; strict: none
- kc:rule/esa-ckd-nd/L39237-record: requirement LOINC|2276-4: expected `present`, got `missing`; loose: none; strict: none
- kc:rule/esa-ckd-nd/L39237-record: requirement LOINC|2502-3 group: expected `['LOINC|2276-4', 'LOINC|2502-3']`, got `['LOINC|2276-4', 'LOINC|2502-3', 'LOINC|29463-7', 'LOINC|718-7']`; loose: none; strict: none
- kc:rule/esa-ckd-nd/L39237-record: requirement LOINC|2276-4 op: expected `gt`, got `ge`; loose: none; strict: none
- kc:rule/esa-ckd-nd/L39237-record: requirement LOINC|2276-4 unit: expected `ng/ml`, got `None`; loose: none; strict: none
- kc:rule/esa-ckd-nd/L39237-record: requirement LOINC|2276-4 group: expected `['LOINC|2276-4', 'LOINC|2502-3']`, got `['LOINC|2276-4', 'LOINC|2502-3', 'LOINC|29463-7', 'LOINC|718-7']`; loose: none; strict: none
- kc:rule/esa-ckd-nd/draft-L39237-1: invented rule: expected `absent`, got `invented`; loose: none; strict: none
- kc:rule/esa-ckd-nd/draft-L39237-3: invented rule: expected `absent`, got `invented`; loose: none; strict: none
- kc:rule/esa-ckd-nd/draft-L39237-4: invented rule: expected `absent`, got `invented`; loose: none; strict: none
- kc:rule/esa-ckd-nd/L39237: meaning, 28 patients disagree; loose: logic, scope; strict: logic
- kc:rule/esa-ckd-nd/L39237-record: meaning, 2 patients disagree; loose: none; strict: none

## uhc-ma-pa-list.json

- UHC-MA-PA: authority.key: expected `UHC-MA-PA`, got `UHC-UHC-MA-PA-LIST`; loose: codes; strict: none
- kc:rule/J1439/uhc-ma-pa: found: expected `True`, got `False`; loose: none; strict: codes
- kc:rule/J1439/uhc-ma-pa: rule_kind: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/J1439/uhc-ma-pa: subject: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/J1439/uhc-ma-pa: scope: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/J1439/uhc-ma-pa: conditions: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/J1439/uhc-ma-pa: locator.page: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/J1439/uhc-ma-pa: required: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/J1439/uhc-ma-pa: applies_to: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/J1439/uhc-ma-pa: submit_via: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/J0885/uhc-ma-pa-cancer: found: expected `True`, got `False`; loose: none; strict: codes
- kc:rule/J0885/uhc-ma-pa-cancer: rule_kind: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/J0885/uhc-ma-pa-cancer: subject: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/J0885/uhc-ma-pa-cancer: scope: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/J0885/uhc-ma-pa-cancer: conditions: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/J0885/uhc-ma-pa-cancer: locator.page: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/J0885/uhc-ma-pa-cancer: required: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/J0885/uhc-ma-pa-cancer: applies_to: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/J0885/uhc-ma-pa-cancer: submit_via: expected `(rule missed)`, got `None`; loose: none; strict: none
