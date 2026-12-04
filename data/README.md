# Data

| File | What it is |
|---|---|
| `dataset_v2.js`, `dataset_v2.json` | **The dataset the page uses.** Built by `tools/build_dataset.py`; see `DATASET.md`. Do not edit by hand. |
| `DATASET.md` | What is in the dataset, how it was made, the answer-key revision and limitations. |
| `synthea_export.js` | The 8 Synthea-derived patients (labs, medications, encounters, conditions) as exported earlier. The builder cleans these and adds notes, histories and the answer key. |
| `bn_model.js` | Belief-network structure and probabilities (hand-set). Edit here. |
| `eval/` | `latest.md` and `latest.json`: the most recent `tools/run_eval.py` run. |
| `llm_cache/` | Saved LLM responses, one file per provider, model, patient and period. Safe to delete. |

Notes
- Conditions (record ids containing `-D`) are kept off the timeline; see the Conditions tab in the List view.
- Patients with fewer than 8 results for every lab are marked "(sparse labs)" in the dropdown.
- Retired data files are in `../legacy/`.
