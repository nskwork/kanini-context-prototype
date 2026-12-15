# Drafts scored against the approved rules

Folder: `..\kanini-context-prototype-v4\kanini_context\ingest\drafts\v4-dev-stab4`

| Draft | Checks pass | Field accuracy | Gold fields | Missed rules | Extra rules | Codes P/R | Meaning errors | Caught strict | Caught loose | Errors in a passing draft |
|---|---|---|---|---|---|---|---|---|---|---|
| cfr-42-422-572.json | yes | 100% (13/13) | 100% (13/13) | 0 | 0 | 100%/100% | 0 | 0/0 | 0/0 | 0 |
| cms-pa-programs.json | yes | 47% (14/30) | 47% (14/30) | 0 (+2 entries) | 0 | 100%/100% | 0 | 0/16 | 0/16 | 16 |
| ecfr-42-422-568.json | yes | 100% (13/13) | 100% (13/13) | 0 | 0 | 100%/100% | 0 | 0/0 | 0/0 | 0 |
| mcd-article-a58982.json | no | 74% (54/73) | 75% (54/72) | 0 | 1 | 100%/100% | 3 | 1/20 | 7/20 | 0 |
| mcd-lcd-l39237.json | no | 78% (79/101) | 78% (79/101) | 0 | 0 | 100%/100% | 2 | 3/23 | 3/23 | 0 |
| uhc-ma-pa-list.json | no | 61% (19/31) | 61% (19/31) | 1 | 0 | 100%/100% | 0 | 1/12 | 1/12 | 0 |

All drafts: 192 of 261 fields right (74%); 192 of 260 fields of the approved files (74%); 1 rules and 2 program entries missed; 1 extra rules; decisions: 243 of 317 patient answers agree (77%), 6 of 9 approved rules agree on every patient; 5 meaning disagreements; 5 of 71 errors caught strictly, 11 loosely; 16 errors in drafts that pass every check (16 of them with no warning on the rule); 16 errors in the 3 drafts that pass the automated checks (leaving out the model's second check).

## cms-pa-programs.json

- CMS-PA-HOPD: authority.key: expected `CMS-PA-HOPD`, got `CMS-NPAPRHOS`; loose: none; strict: none
- CMS-PA-HOPD: edition.valid_from: expected `2025-09-16`, got `2020-07-01`; loose: none; strict: none
- CMS-PA-RSNAT: authority.key: expected `CMS-PA-RSNAT`, got `CMS-RPAM`; loose: none; strict: none
- CMS-PA-RSNAT: edition.valid_from: expected `2025-09-16`, got `2021-12-01`; loose: none; strict: none
- CMS-PA-DMEPOS: authority.key: expected `CMS-PA-DMEPOS`, got `CMS-NPAPACPD`; loose: none; strict: none
- CMS-RCD-HH: authority.key: expected `CMS-RCD-HH`, got `CMS-HHSHR`; loose: none; strict: none
- CMS-RCD-HH: edition.valid_from: expected `2025-09-16`, got `2019-06-01`; loose: none; strict: none
- CMS-RCD-HH: bindings: expected `["('medicare_ffs', 'FL', None, 'all')", "('medicare_ffs', 'IL', None, 'all')", "('medicare_ffs', 'NC', None, 'all')", "('medicare_ffs', 'OH', None, 'all')", "('medicare_ffs', 'OK', None, 'all')", "('medicare_ffs', 'TX', None, 'all')"]`, got `["('medicare_ffs', 'FL', None, 'all')", "('medicare_ffs', 'IL', None, 'all')", "('medicare_ffs', 'NC', None, 'all')", "('medicare_ffs', 'OH', None, 'all')", "('medicare_ffs', 'TX', None, 'all')"]`; loose: none; strict: none
- CMS-RCD-IRF: entry found: expected `True`, got `False`; loose: none; strict: none
- CMS-WISER: entry found: expected `True`, got `False`; loose: none; strict: none
- CMS-PA-ASC: authority.key: expected `CMS-PA-ASC`, got `CMS-ASC`; loose: none; strict: none
- CMS-PA-ASC: bindings: expected `["('medicare_ffs', 'AZ', None, 'all')", "('medicare_ffs', 'CA', None, 'all')", "('medicare_ffs', 'FL', None, 'all')", "('medicare_ffs', 'GA', None, 'all')", "('medicare_ffs', 'MD', None, 'all')", "('medicare_ffs', 'NY', None, 'all')", "('medicare_ffs', 'OH', None, 'all')", "('medicare_ffs', 'PA', None, 'all')", "('medicare_ffs', 'TN', None, 'all')", "('medicare_ffs', 'TX', None, 'all')"]`, got `["('medicare_ffs', 'CA', None, 'all')", "('medicare_ffs', 'FL', None, 'all')", "('medicare_ffs', 'GA', None, 'all')", "('medicare_ffs', 'MD', None, 'all')", "('medicare_ffs', 'NY', None, 'all')", "('medicare_ffs', 'PA', None, 'all')", "('medicare_ffs', 'TN', None, 'all')"]`; loose: none; strict: none
- CMS-PPA-DMEPOS: authority.key: expected `CMS-PPA-DMEPOS`, got `CMS-DMEPOS`; loose: none; strict: none
- CMS-RCD-IRF-EXP: authority.key: expected `CMS-RCD-IRF-EXP`, got `CMS-IRF`; loose: none; strict: none
- CMS-RCD-IRF-EXP: edition.valid_from: expected `2026-03-02`, got `2027-01-01`; loose: none; strict: none
- CMS-RCD-IRF-EXP: bindings: expected `["('medicare_ffs', 'AL', None, 'all')", "('medicare_ffs', 'CA', None, 'all')", "('medicare_ffs', 'GA', None, 'all')", "('medicare_ffs', 'TN', None, 'all')", "('medicare_ffs', 'TX', None, 'all')"]`, got `["('medicare_ffs', 'US', None, 'all')"]`; loose: none; strict: none

## mcd-article-a58982.json

- kc:rule/esa-ckd-nd/A58982-dx: requirement ICD10CM|D63.1 op: expected `includes`, got `present`; loose: numbers; strict: none
- kc:rule/esa-ckd-nd/A58982-dx: requirement ICD10CM|D63.1 value: expected `D63.1`, got `None`; loose: numbers; strict: numbers
- kc:rule/esa-ckd-nd/A58982-dx: requirement ICD10CM|D63.1 group: expected `['ICD10CM|D63.1']`, got `['ICD10CM|D63.1', 'ICD10CM|ckd-not-on-dialysis']`; loose: numbers; strict: none
- kc:rule/esa-ckd-nd/A58982-dx: requirement ICD10CM|ckd-not-on-dialysis group: expected `['ICD10CM|ckd-not-on-dialysis']`, got `['ICD10CM|D63.1', 'ICD10CM|ckd-not-on-dialysis']`; loose: numbers; strict: none
- kc:rule/esa-ckd-nd/A58982-dx: requirement LOINC|98979-8: expected `absent`, got `invented`; loose: numbers; strict: none
- kc:rule/esa-ckd-nd/A58982-dx: requirement LOINC|2160-0: expected `absent`, got `invented`; loose: numbers; strict: none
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
- kc:rule/esa-ckd-nd/draft-A58982-5: invented rule: expected `absent`, got `invented`; loose: numbers; strict: none
- kc:rule/esa-ckd-nd/A58982-record: meaning, 3 patients disagree; loose: none; strict: none

## mcd-lcd-l39237.json

- kc:rule/esa-ckd-nd/L39237: requirement LOINC|718-7 group: expected `['LOINC|4544-3', 'LOINC|718-7']`, got `['ICD10CM|D63.1', 'LOINC|4544-3', 'LOINC|718-7']`; loose: logic, scope; strict: logic
- kc:rule/esa-ckd-nd/L39237: requirement LOINC|4544-3 group: expected `['LOINC|4544-3', 'LOINC|718-7']`, got `['ICD10CM|D63.1', 'LOINC|4544-3', 'LOINC|718-7']`; loose: logic, scope; strict: logic
- kc:rule/esa-ckd-nd/L39237: requirement ICD10CM|D63.1: expected `absent`, got `invented`; loose: logic, scope; strict: logic
- kc:rule/esa-ckd-nd/L39237-record: conditions: expected `[('dialysis_status', 'in', '["none"]')]`, got `[]`; loose: none; strict: none
- kc:rule/esa-ckd-nd/L39237-record: payload.logic: expected `all`, got `any`; loose: none; strict: none
- kc:rule/esa-ckd-nd/L39237-record: requirement LOINC|29463-7 group: expected `['KCDE|esa-dose-units-per-kg', 'LOINC|29463-7']`, got `['ICD10CM|ckd-not-on-dialysis', 'KCDE|esa-dose-units-per-kg', 'LOINC|2276-4', 'LOINC|2502-3', 'LOINC|29463-7', 'LOINC|4544-3', 'LOINC|718-7', 'LOINC|98979-8']`; loose: none; strict: none
- kc:rule/esa-ckd-nd/L39237-record: requirement KCDE|esa-dose-units-per-kg group: expected `['KCDE|esa-dose-units-per-kg', 'LOINC|29463-7']`, got `['ICD10CM|ckd-not-on-dialysis', 'KCDE|esa-dose-units-per-kg', 'LOINC|2276-4', 'LOINC|2502-3', 'LOINC|29463-7', 'LOINC|4544-3', 'LOINC|718-7', 'LOINC|98979-8']`; loose: none; strict: none
- kc:rule/esa-ckd-nd/L39237-record: requirement LOINC|718-7 group: expected `['LOINC|4544-3', 'LOINC|718-7']`, got `['ICD10CM|ckd-not-on-dialysis', 'KCDE|esa-dose-units-per-kg', 'LOINC|2276-4', 'LOINC|2502-3', 'LOINC|29463-7', 'LOINC|4544-3', 'LOINC|718-7', 'LOINC|98979-8']`; loose: none; strict: none
- kc:rule/esa-ckd-nd/L39237-record: requirement LOINC|718-7 logic: expected `any`, got `all`; loose: none; strict: none
- kc:rule/esa-ckd-nd/L39237-record: requirement LOINC|718-7 when: expected `both`, got `initial`; loose: none; strict: none
- kc:rule/esa-ckd-nd/L39237-record: requirement LOINC|4544-3 group: expected `['LOINC|4544-3', 'LOINC|718-7']`, got `['ICD10CM|ckd-not-on-dialysis', 'KCDE|esa-dose-units-per-kg', 'LOINC|2276-4', 'LOINC|2502-3', 'LOINC|29463-7', 'LOINC|4544-3', 'LOINC|718-7', 'LOINC|98979-8']`; loose: none; strict: none
- kc:rule/esa-ckd-nd/L39237-record: requirement LOINC|4544-3 logic: expected `any`, got `all`; loose: none; strict: none
- kc:rule/esa-ckd-nd/L39237-record: requirement LOINC|4544-3 when: expected `both`, got `initial`; loose: none; strict: none
- kc:rule/esa-ckd-nd/L39237-record: requirement LOINC|2502-3 group: expected `['LOINC|2276-4', 'LOINC|2502-3']`, got `['ICD10CM|ckd-not-on-dialysis', 'KCDE|esa-dose-units-per-kg', 'LOINC|2276-4', 'LOINC|2502-3', 'LOINC|29463-7', 'LOINC|4544-3', 'LOINC|718-7', 'LOINC|98979-8']`; loose: none; strict: none
- kc:rule/esa-ckd-nd/L39237-record: requirement LOINC|2502-3 when: expected `initial`, got `both`; loose: none; strict: none
- kc:rule/esa-ckd-nd/L39237-record: requirement LOINC|2276-4 group: expected `['LOINC|2276-4', 'LOINC|2502-3']`, got `['ICD10CM|ckd-not-on-dialysis', 'KCDE|esa-dose-units-per-kg', 'LOINC|2276-4', 'LOINC|2502-3', 'LOINC|29463-7', 'LOINC|4544-3', 'LOINC|718-7', 'LOINC|98979-8']`; loose: none; strict: none
- kc:rule/esa-ckd-nd/L39237-record: requirement LOINC|2276-4 when: expected `initial`, got `both`; loose: none; strict: none
- kc:rule/esa-ckd-nd/L39237-record: requirement LOINC|2502-3: expected `present`, got `missing`; loose: none; strict: none
- kc:rule/esa-ckd-nd/L39237-record: requirement LOINC|2276-4: expected `present`, got `missing`; loose: none; strict: none
- kc:rule/esa-ckd-nd/L39237-record: requirement LOINC|98979-8 group: expected `['LOINC|98979-8']`, got `['ICD10CM|ckd-not-on-dialysis', 'KCDE|esa-dose-units-per-kg', 'LOINC|2276-4', 'LOINC|2502-3', 'LOINC|29463-7', 'LOINC|4544-3', 'LOINC|718-7', 'LOINC|98979-8']`; loose: none; strict: none
- kc:rule/esa-ckd-nd/L39237-record: requirement ICD10CM|ckd-not-on-dialysis: expected `absent`, got `invented`; loose: none; strict: none
- kc:rule/esa-ckd-nd/L39237-record: requirement KCDE|anemia-other-causes-assessed: expected `absent`, got `invented`; loose: none; strict: none
- kc:rule/esa-ckd-nd/L39237-record: meaning, 2 patients disagree; loose: none; strict: none

## uhc-ma-pa-list.json

- UHC-MA-PA: authority.key: expected `UHC-MA-PA`, got `UHC-UHC-MA-PA-LIST`; loose: codes; strict: none
- kc:rule/J1439/uhc-ma-pa: locator.page: expected `17`, got `19`; loose: none; strict: none
- kc:rule/J1439/uhc-ma-pa: payload.submit_via: expected `Prior Authorization and Notification tool, phone`, got `Use the Prior Authorization and Notification tool, UnitedHealthcare Provider Portal, Specialty Pharmacy, phone`; loose: none; strict: none
- kc:rule/J0885/uhc-ma-pa-cancer: found: expected `True`, got `False`; loose: none; strict: codes
- kc:rule/J0885/uhc-ma-pa-cancer: rule_kind: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/J0885/uhc-ma-pa-cancer: subject: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/J0885/uhc-ma-pa-cancer: scope: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/J0885/uhc-ma-pa-cancer: conditions: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/J0885/uhc-ma-pa-cancer: locator.page: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/J0885/uhc-ma-pa-cancer: required: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/J0885/uhc-ma-pa-cancer: applies_to: expected `(rule missed)`, got `None`; loose: none; strict: none
- kc:rule/J0885/uhc-ma-pa-cancer: submit_via: expected `(rule missed)`, got `None`; loose: none; strict: none
