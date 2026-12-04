# Evaluation (26 patients, split=dev)
Answer key: truth.

| Method | Patients | Statements | Verified | Must-include recall | Note-only recall | Key-finding coverage | Patients with an absent term | Failure types |
|---|---|---|---|---|---|---|---|---|
| rule-based, basic (2 labs, no notes) | 26 | 109 | 100% | 31% | n/a | 21% | 0 | none |
| rule-based, smart (with note extractor) | 26 | 119 | 100% | 90% | n/a | 26% | 0 | none |

Recall by fact type (facts found / facts in the answer key):

| Method | acute_event | dose_change | latest_abnormal | med_stop | peak | trough |
|---|---|---|---|---|---|---|
| rule-based, basic (2 labs, no notes) | 0/19 | 4/4 | 9/19 | 5/45 | 17/32 | 0/11 |
| rule-based, smart (with note extractor) | 18/19 | 4/4 | 19/19 | 9/45 | 29/32 | 11/11 |

Verified = statements with no checker errors. Recall = share of must-include ground-truth facts cited by a verified statement.
