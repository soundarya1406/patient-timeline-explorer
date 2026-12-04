# Evaluation (12 patients, split=test)
Answer key: truth.

| Method | Patients | Statements | Verified | Must-include recall | Note-only recall | Key-finding coverage | Patients with an absent term | Failure types |
|---|---|---|---|---|---|---|---|---|
| gemini:gemini-3.5-flash-lite | 11 | 76 | 97% | 90% | 100% | 58% | 0 | {'invented record': 1, 'unsupported detail': 1} |

Recall by fact type (facts found / facts in the answer key):

| Method | acute_event | dose_change | latest_abnormal | med_stop | note_only | peak | trough |
|---|---|---|---|---|---|---|---|
| gemini:gemini-3.5-flash-lite | 7/7 | 2/2 | 7/8 | 3/13 | 1/1 | 10/11 | 5/5 |

Verified = statements with no checker errors. Recall = share of must-include ground-truth facts cited by a verified statement.
