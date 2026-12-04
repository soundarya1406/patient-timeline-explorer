# Evaluation (38 patients, split=all)
Answer key: truth.

| Method | Patients | Statements | Verified | Must-include recall | Note-only recall | Key-finding coverage | Patients with an absent term | Failure types |
|---|---|---|---|---|---|---|---|---|
| rule-based, basic (2 labs, no notes) | 38 | 159 | 100% | 30% | 0% | 22% | 0 | none |
| rule-based, smart (with note extractor) | 38 | 173 | 100% | 88% | 100% | 26% | 0 | none |

Recall by fact type (facts found / facts in the answer key):

| Method | acute_event | dose_change | latest_abnormal | med_stop | note_only | peak | trough |
|---|---|---|---|---|---|---|---|
| rule-based, basic (2 labs, no notes) | 0/27 | 6/6 | 14/28 | 7/58 | 0/1 | 24/45 | 0/16 |
| rule-based, smart (with note extractor) | 26/27 | 6/6 | 28/28 | 13/58 | 1/1 | 40/45 | 16/16 |

Verified = statements with no checker errors. Recall = share of must-include ground-truth facts cited by a verified statement.
