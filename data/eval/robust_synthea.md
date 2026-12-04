# Evaluation (8 patients, split=all)
Answer key: truth.

| Method | Patients | Statements | Verified | Must-include recall | Note-only recall | Key-finding coverage | Patients with an absent term | Failure types |
|---|---|---|---|---|---|---|---|---|
| rule-based, basic (2 labs, no notes) | 8 | 38 | 100% | 35% | n/a | 23% | 0 | none |
| rule-based, smart (with note extractor) | 8 | 36 | 100% | 74% | n/a | 31% | 0 | none |

Recall by fact type (facts found / facts in the answer key):

| Method | acute_event | latest_abnormal | med_stop | peak | trough |
|---|---|---|---|---|---|
| rule-based, basic (2 labs, no notes) | 0/9 | 8/13 | 0/46 | 8/10 | 0/4 |
| rule-based, smart (with note extractor) | 8/9 | 13/13 | 1/46 | 10/10 | 4/4 |

Verified = statements with no checker errors. Recall = share of must-include ground-truth facts cited by a verified statement.
