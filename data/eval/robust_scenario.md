# Evaluation (30 patients, split=all)
Answer key: truth.

| Method | Patients | Statements | Verified | Must-include recall | Note-only recall | Key-finding coverage | Patients with an absent term | Failure types |
|---|---|---|---|---|---|---|---|---|
| rule-based, basic (2 labs, no notes) | 30 | 121 | 100% | 29% | 0% | 22% | 0 | none |
| rule-based, smart (with note extractor) | 30 | 137 | 100% | 92% | 100% | 24% | 0 | none |

Recall by fact type (facts found / facts in the answer key):

| Method | acute_event | dose_change | latest_abnormal | med_stop | note_only | peak | trough |
|---|---|---|---|---|---|---|---|
| rule-based, basic (2 labs, no notes) | 0/18 | 6/6 | 6/15 | 7/12 | 0/1 | 16/35 | 0/12 |
| rule-based, smart (with note extractor) | 18/18 | 6/6 | 15/15 | 12/12 | 1/1 | 30/35 | 12/12 |

Verified = statements with no checker errors. Recall = share of must-include ground-truth facts cited by a verified statement.
