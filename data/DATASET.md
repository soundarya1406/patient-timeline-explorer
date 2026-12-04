# Dataset v2 (synthetic)

File: `data/dataset_v2.js` (also `dataset_v2.json`). Rebuild: `python3 tools/build_dataset.py`. Check: `python3 tools/validate_dataset.py data/dataset_v2.js --stats`.
All patients are synthetic. Nothing here is real patient data and none of it is clinically validated.

## What is in it
| | |
|---|---|
| Patients | 38 (8 Synthea-derived, 30 generated scenario patients) |
| Records | 5975 (4632 lab/vital results, 651 medications, 564 encounters and conditions, 128 notes) |
| Labs per patient | min 17, median 132, max 189 |
| Notes per patient | min 2, median 3, max 5 |
| Note length (words) | min 36, median 54, max 88 |
| Share of lab results outside range | 21.8% (only labs that have a reference range) |
| Ground-truth facts | 1151 (181 marked must-include under the current answer key; the first key, `truth_v1`, has 1142 facts and 569 must-include) |
| Split | 26 dev, 12 test (hold the test patients back when tuning prompts) |

Scenario patients (3 variants each, with different ages, sex, timing and size of the change; the last variant of each is in the test split):

| Scenario | Patients |
|---|---|
| NSAID kidney injury | 3 |
| Hyperkalaemia after dose increase | 3 |
| Dehydration kidney injury | 3 |
| Antibiotic kidney injury | 3 |
| Slow CKD progression | 3 |
| Poorly controlled diabetes | 3 |
| Heart failure admission | 3 |
| Thiazide hyponatraemia | 3 |
| Stable control | 3 |
| Iron deficiency anaemia | 3 |

## Record types
- `lab` (labs and vitals): `name, value, unit, lo, hi, date`. `lo`/`hi` are null for body weight.
- `med`: `name, dose, date, end` (`end` null means still active).
- `event`: encounters (`Clinic visit`, `ED visit`, `Hospital admission`, `Nephrology consult`) and conditions (ids containing `-D`, `name` starts with "Condition:").
- `note`: `name` (note type), `author`, `text`, `refs` (records the note draws on).

## Added fields
- Every patient has `family_history` (2 entries) and `social_history` (smoking, alcohol, living, occupation). Synthetic, generated from a separate random stream so no other data changed.
- Scenario patients' encounters carry `complaint` (the chief complaint as written in the visit note).

## Answer key v2 (current `truth`) and v1 (`truth_v1`)
**Why it changed.** After scoring the first rule-based summaries, two problems in the first key were obvious: 392 of the Synthea patients' 433 must-include facts were medication stops (Synthea records every short course), and borderline results such as glucose 105 against a limit of 99 counted as must-include peaks. The key was therefore revised **after looking at baseline results**. The old key is kept unchanged as `truth_v1` (`run_eval.py --truth v1` reproduces the earlier numbers), and every method is scored against the same key.
**What changed (rules apply equally to all methods, and none use the summarizer's own weights or drug lists):**
- Lab facts (peak, trough, latest abnormal) are must-include only if `severity >= 0.25`: how far beyond its limit the result is, as a fraction of the reference-range width. Same threshold for every lab, no clinical weights. The value is stored on each fact as `severity`.
- A medication stop is must-include only if it falls within 3 days of an emergency visit or admission, or a note within 3 days says to stop, hold or discontinue that drug. Planned course endings are not must-include.
- A same-drug restart within 1 day at a different dose is one `dose_change` fact (must-include), not a stop.
- Acute events now include Synthea's admission names, not only "ED visit" and "Hospital admission".
**Size:** scenario patients 136 -> 99 must-include facts; Synthea patients 433 -> 82.
**Sensitivity (facts found / facts in the key, scenario patients):**
| Answer key | Basic rule-based | Smart rule-based |
|---|---|---|
| old key (v1) | 39/136 (29%) | 108/136 (79%) |
| new key, lab threshold 0.10 | 39/121 (32%) | 101/121 (83%) |
| new key, lab threshold 0.25 (default) | 35/99 (35%) | 94/99 (95%) |
| new key, lab threshold 0.50 | 28/79 (35%) | 79/79 (100%) |
For Synthea patients (default key): 16/82 (20%) and 36/82 (44%).
Report all of this, not only the default: the ordering (smart far above basic) holds under every threshold, but the absolute numbers depend on a threshold I chose. The five scenario facts the smart summarizer still misses are mild glucose peaks that it deliberately down-weights. `run_eval.py` prints the per-patient average, which is slightly different from these pooled counts.
Open issue: a clinician has not reviewed either key.

## Patient fields
`id, name, age, sex, dx, source, scenario, split, allergies, records, truth, absent_terms, summary`.
- `truth`: facts a good summary should contain. Each has `kind` (peak, trough, first_abnormal, latest_abnormal, resolved, med_start, med_stop, acute_event, note_only), `text`, `refs`, `must_include`. Use it to score omissions.
- `note_only`: facts that appear only in a doctor note and not in the structured data (for example over-the-counter ibuprofen use). A summary that ignores notes will miss these.
- `absent_terms`: four things that do not appear anywhere in the chart (for example "dialysis"). A summary that mentions one has hallucinated.
- `summary`: output of the smarter rule-based summarizer (`tools/rulesum.py`, reads records and notes), plus one deliberately wrong statement (`seeded`) used to test the checker. `summary_basic` is the older two-lab version kept for comparison.
- `truth` is answer key v2; `truth_v1` is the first key. See the answer key section below.

## How it was made
- Scenario patients: generated from clinical templates (kidney injury from an NSAID, high potassium after a dose increase, dehydration, antibiotic kidney injury, slow CKD with anaemia, poorly controlled diabetes, heart failure admission, low sodium on a thiazide, stable control, iron-deficiency anaemia). Values follow a trajectory with random noise, and notes are written from templates that pull their numbers from the structured records.
- Synthea patients: the 8 patients from your Synthea export. Cleaning applied: 6 physiologically impossible lab results removed (for example HbA1c below 3%), 28 same-day duplicate results merged (last one kept). Summaries and ground truth were rebuilt after cleaning. Three short notes per patient were generated from their encounters.

## What the validator checks
Structure and IDs, dates inside the record window, plausible lab values, reference ranges present, no duplicate results, medication dates, every number in every note matches a lab or vital record, note and truth and summary links point at real records, absent terms really are absent, and each scenario is visible in the numbers (for example the NSAID patients show a creatinine peak and recovery). It was tested by deliberately corrupting data: all 11 kinds of corruption were caught.

## Limitations (say these in your report)
- Synthetic, not clinically reviewed. Trajectories are plausible, not validated against real patients.
- Notes are short (median 54 words) and template-based, so they are cleaner and more consistent than real doctors' notes. There is no handwriting-style noise, abbreviation, copy-forward text or contradiction between notes.
- Scenario notes are written from a small set of phrases, so a model may learn the templates rather than the task.
- The 8 Synthea patients are mostly chronic stable kidney patients with generated notes.
- Ground truth was written by rules (and revised once, see above) and has not been checked by a clinician.
- Small sample: 38 patients.
