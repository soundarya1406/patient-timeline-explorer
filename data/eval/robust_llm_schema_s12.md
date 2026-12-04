# Evaluation (1 patients, split=test)
Answer key: truth.

| Method | Patients | Statements | Verified | Must-include recall | Note-only recall | Key-finding coverage | Patients with an absent term | Failure types |
|---|---|---|---|---|---|---|---|---|
| gemini:gemini-3.5-flash-lite | 1 | 7 | 100% | 75% | n/a | 40% | 0 | none |

Recall by fact type (facts found / facts in the answer key):

| Method | acute_event | latest_abnormal | peak |
|---|---|---|---|
| gemini:gemini-3.5-flash-lite | 1/1 | 0/1 | 2/2 |

Verified = statements with no checker errors. Recall = share of must-include ground-truth facts cited by a verified statement.
