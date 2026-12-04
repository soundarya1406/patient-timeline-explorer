# Evaluation (12 patients, split=test)
Answer key: truth.

| Method | Patients | Statements | Verified | Must-include recall | Note-only recall | Key-finding coverage | Patients with an absent term | Failure types |
|---|---|---|---|---|---|---|---|---|
| rule-based, basic (2 labs, no notes) | 12 | 50 | 100% | 29% | 0% | 24% | 0 | none |
| rule-based, smart (with note extractor) | 12 | 54 | 100% | 85% | 100% | 24% | 0 | none |

Recall by fact type (facts found / facts in the answer key):

| Method | acute_event | dose_change | latest_abnormal | med_stop | note_only | peak | trough |
|---|---|---|---|---|---|---|---|
| rule-based, basic (2 labs, no notes) | 0/8 | 2/2 | 5/9 | 2/13 | 0/1 | 7/13 | 0/5 |
| rule-based, smart (with note extractor) | 8/8 | 2/2 | 9/9 | 4/13 | 1/1 | 11/13 | 5/5 |

Verified = statements with no checker errors. Recall = share of must-include ground-truth facts cited by a verified statement.
