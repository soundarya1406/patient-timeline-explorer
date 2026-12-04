# Evaluation (12 patients, split=test)
Answer key: truth.

| Method | Patients | Statements | Verified | Must-include recall | Note-only recall | Key-finding coverage | Patients with an absent term | Failure types |
|---|---|---|---|---|---|---|---|---|
| gemini:gemini-3.5-flash-lite | 12 | 81 | 96% | 82% | 100% | 43% | 0 | {'wrong value': 1, 'unsupported detail': 2} |

Recall by fact type (facts found / facts in the answer key):

| Method | acute_event | dose_change | latest_abnormal | med_stop | note_only | peak | trough |
|---|---|---|---|---|---|---|---|
| gemini:gemini-3.5-flash-lite | 8/8 | 2/2 | 4/9 | 3/13 | 1/1 | 11/13 | 4/5 |

Verified = statements with no checker errors. Recall = share of must-include ground-truth facts cited by a verified statement.
