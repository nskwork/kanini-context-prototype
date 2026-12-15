# Drafts scored against the approved rules

Folder: `..\kanini-context-prototype-v4\kanini_context\ingest\drafts\v4-dev-r2`

| Draft | Checks pass | Field accuracy | Gold fields | Missed rules | Extra rules | Codes P/R | Meaning errors | Caught strict | Caught loose | Errors in a passing draft |
|---|---|---|---|---|---|---|---|---|---|---|
| cfr-42-422-572.json | yes | 100% (13/13) | 100% (13/13) | 0 | 0 | 100%/100% | 0 | 0/0 | 0/0 | 0 |
| cms-pa-programs.json | yes | 52% (17/33) | 52% (17/33) | 0 (+1 entries) | 0 | 100%/100% | 0 | 0/16 | 0/16 | 16 |
| ecfr-42-422-568.json | yes | 92% (12/13) | 92% (12/13) | 0 | 0 | 100%/100% | 1 | 0/2 | 0/2 | 2 |
| mcd-article-a58982.json | no | 73% (43/59) | 74% (43/58) | 0 | 1 | 100%/100% | 18 | 0/18 | 0/18 | 0 |
| mcd-lcd-l39237.json | no | 68% (38/56) | 68% (38/56) | 1 | 0 | 100%/100% | 10 | 4/19 | 3/19 | 0 |
| uhc-ma-pa-list.json | no | 65% (20/31) | 65% (20/31) | 1 | 0 | 100%/100% | 0 | 1/11 | 1/11 | 0 |

All drafts: 143 of 205 fields right (70%); 143 of 204 fields of the approved files (70%); 2 rules and 1 program entries missed; 1 extra rules; decisions: 151 of 277 patient answers agree (55%), 3 of 9 approved rules agree on every patient; 29 meaning disagreements; 5 of 66 errors caught strictly, 4 loosely; 18 errors in drafts that pass every check (18 of them with no warning on the rule); 18 errors in the 3 drafts that pass the automated checks (leaving out the model's second check).

## cms-pa-programs.json

- CMS-PA-HOPD: authority.key: expected `CMS-PA-HOPD`, got `CMS-NPAPRHOS`; loose: none; strict: none
- CMS-PA-HOPD: edition.valid_from: expected `2025-09-16`, got `2020-07-01`; loose: none; strict: none
- CMS-PA-RSNAT: authority.key: expected `CMS-PA-RSNAT`, got `CMS-RPAM`; loose: none; strict: none
- CMS-PA-RSNAT: edition.valid_from: expected `2025-09-16`, got `2021-12-01`; loose: none; strict: none
- CMS-PA-DMEPOS: authority.key: expected `CMS-PA-DMEPOS`, got `CMS-NPAPACPD`; loose: none; strict: none
- CMS-RCD-HH: authority.key: expected `CMS-RCD-HH`, got `CMS-RCDHHS`; loose: none; strict: none
- CMS-RCD-HH: bindings: expected `["('medicare_ffs', 'FL', None, 'all')", "('medicare_ffs', 'IL', None, 'all')", "('medicare_ffs', 'NC', None, 'all')", "('medicare_ffs', 'OH', None, 'all')", "('medicare_ffs', 'OK', None, 'all')", "('medicare_ffs', 'TX', None, 'all')"]`, got `["('medicare_ffs', 'FL', None, 'all')", "('medicare_ffs', 'IL', None, 'all')", "('medicare_ffs', 'NC', None, 'all')", "('medicare_ffs', 'OH', None, 'all')", "('medicare_ffs', 'TX', None, 'all')"]`; loose: none; strict: none
- CMS-RCD-IRF: entry found: expected `True`, got `False`; loose: none; strict: none
- CMS-WISER: authority.key: expected `CMS-WISER`, got `CMS-WM`; loose: none; strict: none
- CMS-WISER: bindings: expected `["('medicare_ffs', 'AZ', None, 'all')", "('medicare_ffs', 'NJ', None, 'all')", "('medicare_ffs', 'OH', None, 'all')", "('medicare_ffs', 'OK', None, 'all')", "('medicare_ffs', 'TX', None, 'all')", "('medicare_ffs', 'WA', None, 'all')"]`, got `["('medicare_ffs', 'US', None, 'all')"]`; loose: none; strict: none
- CMS-PA-ASC: authority.key: expected `CMS-PA-ASC`, got `CMS-ASC`; loose: none; strict: none
- CMS-PA-ASC: bindings: expected `["('medicare_ffs', 'AZ', None, 'all')", "('medicare_ffs', 'CA', None, 'all')", "('medicare_ffs', 'FL', None, 'all')", "('medicare_ffs', 'GA', None, 'all')", "('medicare_ffs', 'MD', None, 'all')", "('medicare_ffs', 'NY', None, 'all')", "('medicare_ffs', 'OH', None, 'all')", "('medicare_ffs', 'PA', None, 'all')", "('medicare_ffs', 'TN', None, 'all')", "('medicare_ffs', 'TX', None, 'all')"]`, got `["('medicare_ffs', 'CA', None, 'all')", "('medicare_ffs', 'FL', None, 'all')", "('medicare_ffs', 'GA', None, 'all')", "('medicare_ffs', 'MD', None, 'all')", "('medicare_ffs', 'NY', None, 'all')", "('medicare_ffs', 'PA', None, 'all')", "('medicare_ffs', 'TN', None, 'all')"]`; loose: none; strict: none
- CMS-PPA-DMEPOS: authority.key: expected `CMS-PPA-DMEPOS`, got `CMS-DMEPOS`; loose: none; strict: none
- CMS-RCD-IRF-EXP: authority.key: expected `CMS-RCD-IRF-EXP`, got `CMS-IRF`; loose: none; strict: none
- CMS-RCD-IRF-EXP: edition.valid_from: expected `2026-03-02`, got `2027-01-01`; loose: none; strict: none
- CMS-RCD-IRF-EXP: bindings: expected `["('medicare_ffs', 'AL', None, 'all')", "('medicare_ffs', 'CA', None, 'all')", "('medicare_ffs', 'GA', None, 'all')", "('medicare_ffs', 'TN', None, 'all')", "('medicare_ffs', 'TX', None, 'all')"]`, got `["('medicare_ffs', 'US', None, 'all')"]`; loose: none; strict: none

## ecfr-42-422-568.json

- kc:rule/part-b-drug/422.568-b3: conditions: expected `[]`, got `[('urgency', 'in', '["standard"]')]`; loose: none; strict: none
- kc:rule/part-b-drug/422.568-b3: meaning, 1 patients disagree; loose: none; strict: none

## mcd-article-a58982.json

- kc:rule/esa-ckd-nd/A58982-dx: locator.page: expected `10`, got `11`; loose: none; strict: none
- kc:rule/esa-ckd-nd/A58982-dx: requirement ICD10CM|D63.1: expected `present`, got `missing`; loose: none; strict: none
- kc:rule/esa-ckd-nd/A58982-dx: requirement ICD10CM|ckd-not-on-dialysis: expected `present`, got `missing`; loose: none; strict: none
- kc:rule/esa-ckd-nd/A58982-record: conditions: expected `[('dialysis_status', 'in', '["none"]')]`, got `[]`; loose: none; strict: none
- kc:rule/esa-ckd-nd/A58982-record: requirement LOINC|85354-9 group: expected `['LOINC|29463-7', 'LOINC|85354-9']`, got `['KCDE|anemia-other-causes-assessed', 'KCDE|esa-dose-and-route', 'LOINC|29463-7', 'LOINC|718-7', 'LOINC|85354-9']`; loose: none; strict: none
- kc:rule/esa-ckd-nd/A58982-record: requirement LOINC|85354-9 when: expected `both`, got `initial`; loose: none; strict: none
- kc:rule/esa-ckd-nd/A58982-record: requirement LOINC|29463-7 group: expected `['LOINC|29463-7', 'LOINC|85354-9']`, got `['KCDE|anemia-other-causes-assessed', 'KCDE|esa-dose-and-route', 'LOINC|29463-7', 'LOINC|718-7', 'LOINC|85354-9']`; loose: none; strict: none
- kc:rule/esa-ckd-nd/A58982-record: requirement LOINC|29463-7 when: expected `both`, got `initial`; loose: none; strict: none
- kc:rule/esa-ckd-nd/A58982-record: requirement LOINC|718-7 group: expected `['LOINC|4544-3', 'LOINC|718-7']`, got `['KCDE|anemia-other-causes-assessed', 'KCDE|esa-dose-and-route', 'LOINC|29463-7', 'LOINC|718-7', 'LOINC|85354-9']`; loose: none; strict: none
- kc:rule/esa-ckd-nd/A58982-record: requirement LOINC|718-7 logic: expected `any`, got `all`; loose: none; strict: none
- kc:rule/esa-ckd-nd/A58982-record: requirement LOINC|4544-3: expected `present`, got `missing`; loose: none; strict: none
- kc:rule/esa-ckd-nd/A58982-record: requirement KCDE|anemia-other-causes-assessed group: expected `['KCDE|anemia-other-causes-assessed', 'KCDE|esa-dose-and-route']`, got `['KCDE|anemia-other-causes-assessed', 'KCDE|esa-dose-and-route', 'LOINC|29463-7', 'LOINC|718-7', 'LOINC|85354-9']`; loose: none; strict: none
- kc:rule/esa-ckd-nd/A58982-record: requirement KCDE|anemia-other-causes-assessed when: expected `both`, got `initial`; loose: none; strict: none
- kc:rule/esa-ckd-nd/A58982-record: requirement KCDE|esa-dose-and-route group: expected `['KCDE|anemia-other-causes-assessed', 'KCDE|esa-dose-and-route']`, got `['KCDE|anemia-other-causes-assessed', 'KCDE|esa-dose-and-route', 'LOINC|29463-7', 'LOINC|718-7', 'LOINC|85354-9']`; loose: none; strict: none
- kc:rule/esa-ckd-nd/A58982-record: requirement KCDE|esa-dose-and-route when: expected `both`, got `initial`; loose: none; strict: none
- kc:rule/esa-ckd-nd/draft-A58982-4: invented rule: expected `absent`, got `invented`; loose: none; strict: none
- kc:rule/esa-ckd-nd/A58982-dx: meaning, 15 patients disagree; loose: none; strict: none
- kc:rule/esa-ckd-nd/A58982-record: meaning, 3 patients disagree; loose: none; strict: none

## mcd-lcd-l39237.json

- kc:rule/esa-ckd-nd/L39237: requirement LOINC|718-7 logic: expected `any`, got `all`; loose: logic, scope; strict: logic
- kc:rule/esa-ckd-nd/L39237: requirement LOINC|4544-3 logic: expected `any`, got `all`; loose: logic, scope; strict: logic
- kc:rule/esa-ckd-nd/L39237-record: found: expected `True`, got `False`; loose: none; strict: scope
- kc:rule/esa-ckd-nd/L39237-record: rule_kind: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/esa-ckd-nd/L39237-record: subject: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/esa-ckd-nd/L39237-record: scope: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/esa-ckd-nd/L39237-record: conditions: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/esa-ckd-nd/L39237-record: locator.page: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/esa-ckd-nd/L39237-record: logic: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/esa-ckd-nd/L39237-record: requirement LOINC|29463-7: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/esa-ckd-nd/L39237-record: requirement KCDE|esa-dose-units-per-kg: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/esa-ckd-nd/L39237-record: requirement LOINC|718-7: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/esa-ckd-nd/L39237-record: requirement LOINC|4544-3: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/esa-ckd-nd/L39237-record: requirement LOINC|2502-3: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/esa-ckd-nd/L39237-record: requirement LOINC|2276-4: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/esa-ckd-nd/L39237-record: requirement LOINC|2502-3: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/esa-ckd-nd/L39237-record: requirement LOINC|2276-4: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/esa-ckd-nd/L39237-record: requirement LOINC|98979-8: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/esa-ckd-nd/L39237: meaning, 10 patients disagree; loose: logic, scope; strict: logic

## uhc-ma-pa-list.json

- UHC-MA-PA: authority.key: expected `UHC-MA-PA`, got `UHC-UHC-MA-PA-LIST`; loose: codes; strict: none
- kc:rule/J1439/uhc-ma-pa: locator.page: expected `17`, got `15`; loose: none; strict: none
- kc:rule/J0885/uhc-ma-pa-cancer: found: expected `True`, got `False`; loose: none; strict: codes
- kc:rule/J0885/uhc-ma-pa-cancer: rule_kind: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/J0885/uhc-ma-pa-cancer: subject: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/J0885/uhc-ma-pa-cancer: scope: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/J0885/uhc-ma-pa-cancer: conditions: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/J0885/uhc-ma-pa-cancer: locator.page: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/J0885/uhc-ma-pa-cancer: required: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/J0885/uhc-ma-pa-cancer: applies_to: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/J0885/uhc-ma-pa-cancer: submit_via: expected `(rule missed)`, got `None`; loose: none; strict: none
