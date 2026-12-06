# Patient Timeline Explorer

An HCI + AI + healthcare course prototype. It lets a clinician review a patient chart as a timeline, with summaries in which every statement is checked against the record. Motivated by Yang et al., CHI 2016 (https://doi.org/10.1145/2858036.2858373). **All data is synthetic. Nothing here is clinically validated or for patient care.**

**Public demo:** <https://soundarya1406.github.io/patient-timeline-explorer/>. The static demo supports the timeline, rule-based summaries and handover. LLM generation requires the local server and a private API key, so it is unavailable on the public demo.

**Share the demo:**

<img src="patient-timeline-explorer-qr.png" alt="QR code for the public demo" width="240">

**Optional hosted LLM demo (separate from GitHub Pages):** A Render Blueprint is provided in `render.yaml`. In Render, create a **New Blueprint Instance** connected to this repository, then supply `PTX_API_KEY` (Gemini by default) and a strong private `PTX_DEMO_CODE` when prompted. Never put either secret in GitHub, this repository, or a QR code. Share the hosted service URL and access code through separate channels. The existing GitHub Pages URL and QR remain a static fallback with rule-based summaries; they are not changed by this deployment.

The hosted endpoint asks for the private code in the browser and keeps it in that browser tab's session storage. The server limits LLM calls to 25 per UTC day per running process (configurable up to 100). This is a small demo guard, not a billing guarantee: process restarts reset the counter, so also set a provider-side spending/quota limit. Render's free service can sleep when idle. To use a different provider, change `PROVIDER` in Render to the matching value (`groq`, `openrouter`, or `anthropic`) and supply that provider's key as `PTX_API_KEY`. A custom endpoint needs the existing `CUSTOM_BASE_URL` configuration and is not set up by this Blueprint.

## Quick start
1. In a terminal inside this folder: `python3 server.py` (Windows: `py server.py`). Needs Python 3.8+ only, no installs. Your browser opens at http://127.0.0.1:8000.
   Opening `index.html` directly also works for everything except the LLM button.
2. Rule-based summaries work immediately. Pick a patient and explore.
3. **To use a real LLM:** copy `.env.example` to `.env`, paste ONE key (easiest free option: Gemini, https://aistudio.google.com/apikey), restart the server, then press **Generate with LLM**. To try the whole flow with no key, set `PROVIDER=mock` in `.env` (clearly labelled fake output).
   The browser never sees your key; `server.py` calls the model and refuses to serve `.env`. Send only synthetic data to any API (Google may use free-tier prompts to improve its products). Free tiers rate-limit and change often; Groq's free tier has small token limits, so Gemini is the safer first choice. The model is picked automatically from what your provider offers (override with `MODEL=`).
4. Check everything: `python3 tools/run_checks.py`.

**Not tested against a real provider.** The LLM path was built and tested only with the mock model, because the development sandbox had no internet. Expect to debug your first real call; `python3 tools/llm.py --check` and `--list-models` help.

## What the page has
- **Overview banner:** age, sex, conditions, allergies, family and social history, last encounter and chief complaint. Family and social history are synthetic additions.
- **Timeline:** up to three lab tracks, medications (stopped ones hidden until ticked), visits, notes and annotations. Click or tap any marker (the nearest marker to your pointer is chosen) and the record opens under the chart. Drag across the chart to pick a period: everything else fades and the summary shows only that period. Keyboard: Tab, then Enter or Space.
- **Summary** (right, in date order): each statement shows its date, citation chips and a checker verdict. Click a date or statement to highlight its records on the timeline; click a record to light up the statements that cite it. Choose **Rule-based** or **LLM**; **Summarize selected period** asks the LLM about just the dragged period.
- **Course:** a dated chronology built directly from the records, with no AI (conditions, periods outside range, visits, notes, medications, annotations).
- **List:** tables of the same data, including a Conditions tab.
- **Handover:** an I-PASS draft (Starmer et al., NEJM 2014) built from the checked statements; the clinician edits and exports it. The clinician can also mark records on the timeline and include those highlights in the handover text. Severity and recheck suggestions come from the latest lab results only (not vitals) and are not clinical advice. Edits and highlights are not saved after a reload.
- **Belief network:** a small Bayesian network with node monitors. See below.
- **Annotations:** Note, Concern, Question, To do or Ruled out, attached to a record, a period or the whole chart. Saved in this browser only; downloadable as JSON.

## Summaries and the checker
- **Rule-based (default, `tools/rulesum.py`)**: no AI. It picks candidates (out-of-range results, emergency visits and admissions, medication changes, and note sentences about over-the-counter use or allergies, skipping negated mentions, plus the doctor's plan), scores them by readable rules, keeps the best 8 and says why it chose each. The weights and thresholds are my hand-set choices, not clinical standards. It ignores vitals and weight and reads only the cues it was given.
- **Basic rule-based (`summary_basic`)**: the earlier two-lab version, kept only as an evaluation baseline.
- **LLM (`tools/llm.py`)**: gets only the chart (records and notes), is told to use nothing else, cite row ids and copy numbers exactly; temperature 0.
- **Checker** (`app.js` and `tools/verify.py`, same logic, tested to agree on 11,682 statements): each sentence is tested against the records it cites: dates (ISO or written out), numbers, units, drug and lab names (including names absent from the chart), quoted text (must appear word for word), "above, below, within range" claims, "highest, lowest, latest" claims and the number named after "peaked at / highest / lowest". Failures are labelled invented record, wrong value, unsupported detail, altered quote or wrong claim. Causal and time-relationship wording only raises a "use your judgment" note. It cannot tell whether a true statement is misleading, and it cannot catch an invented sentence that has no number, date, unit, name or range claim. `verify(s, R, v=1)` is the original checker, kept for the benchmark.
- **Omission check:** lists key findings (latest out-of-range labs, active medications, most recent visit) that no verified statement mentions.
- An LLM is not explainable AI by itself. Citations plus checking give verifiable sourcing, not an explanation of the model's reasoning.

## Dataset and evaluation
- `data/dataset_v2.js` (loaded by the page; also `.json`): 38 patients (8 Synthea-derived, 30 generated scenario patients), with doctor notes, a ground-truth answer key, "absent" terms for catching hallucination and a dev/test split. Rebuild with `python3 tools/build_dataset.py` (reproducible); validate with `python3 tools/validate_dataset.py data/dataset_v2.js --stats`. Full description, limits and the answer-key revision: `data/DATASET.md`.
- Score summaries: `python3 tools/run_eval.py --source basic,rule --origin scenario` (add `llm` or use `--source all` once a key works). Options: `--split dev|test`, `--origin scenario|synthea`, `--truth v1`, `--min-severity 0.5`. Output goes to `data/eval/`.
- No clinician has reviewed the answer key or the scenarios.

## Checker benchmark (`tools/benchmark_checker.py`)
No participants and no API needed. It builds 651 true statements (every fact the rule-based summarizer can write, for all 38 patients), injects one known error into each applicable statement (20 error types, 3 of them deliberate blind spots; 11,682 test statements in all: 651 true, 11,031 injected or reworded), and also applies harmless rewordings that should not be flagged. Full tables with 95% confidence intervals: `data/eval/checker_benchmark.md`.

| Injected error (should be flagged) | Original checker | Current checker |
|---|---|---|
| Units changed (mg/dL to mmol/L) | 0% | 100% |
| Quoted note text altered | 0% | 100% |
| Peak or highest claim reversed | 86% | 96% |
| Wrong date, written out (1 July 2026) | 99% | 100% |
| Wrong number, wrong value in the citation, wrong ISO date, wrong lab, swapped drug, citation to another result or patient, citation removed (8 types, each) | 100% | 100% |
| [not caught] plain invented sentence | 0% | 0% |
| [not caught] 'peaked' changed to 'fell' | 0% | 0% |
| [partly caught] 'returned to normal' changed to 'remained above' | 48% | 48% |

| Harmless rewording (should NOT be flagged) | Original checker | Current checker |
|---|---|---|
| Lead-in word such as 'Furthermore,' | 100% | 0% |
| Correct date written out (1 July 2026) | 82% | 0% |
| True statements flagged as errors | 1 of 651 | 0 of 651 |

How to read this:
- The current checker was **tuned after seeing the original checker's results on this same benchmark**, so its numbers are optimistic. The original column is the untuned measurement. The benchmark found a real false alarm on true data (a Synthea drug called "naproxen sodium") and caught two regressions I introduced while fixing it.
- The true statements are template-written, not real LLM output. Real model errors will look different, so treat these as a best case. The first real LLM run is the real test.
- Known weaknesses: a lead-in word with no comma ("Importantly creatinine ...") is flagged; an invented number is missed when it also appears in a cited note or dose; dates like "5th of October 2026" and units written in words are not parsed.
- `python3 tools/benchmark_checker.py --versions 1,2 --parity` regenerates the report and also checks that the page and Python checkers agree on every statement (needs Playwright).

## Belief network (illustrative)
20 nodes: 9 conditions and drugs, 5 possible problems, 6 test findings. Evidence comes from the chart as of a chosen date (including a doctor's note that mentions over-the-counter ibuprofen). Each monitor shows its probability now (bar) and with no evidence (tick). Set any node to Yes, No or Unknown to ask "what if"; the question box shows which evidence moves a result most. **Every probability was set by hand; none comes from data or the literature.** Edit `data/bn_model.js` to change them. `python3 tools/check_bn.py` checks the engine against a brute-force calculation over all 2^20 joint states.

## Files
- `server.py` local server and LLM proxy; `index.html`, `style.css`, `app.js` the page; `bn.js` belief-network engine.
- `data/` the dataset, `bn_model.js`, `synthea_export.js` (the Synthea source used by the builder), `eval/` results, `llm_cache/` saved LLM output. See `data/README.md`.
- `tools/` build, validate, evaluate and check scripts. See `tools/README.md`.
- `legacy/` retired code and data from earlier stages. Not used by anything else.
- `study/` empty. A hidden participant-study mode (counterbalanced tasks, NASA-TLX, SUS) is still in `app.js` behind the `hidden` Study button in `index.html`. It needs patients with a `questions` list, which dataset v2 does not have, so it is unmaintained.

## Known limitations
- Synthetic, template-generated notes (median 54 words) are cleaner than real notes, so LLM scores here will likely be optimistic.
- Answer key and belief-network numbers are unreviewed, hand-set and partly circular (the same author wrote the scenarios, key, summarizer and model).
- No zoom or pan; no import of annotations; belief network shows one date at a time.
- 38 patients is too few to learn model probabilities from; see the discussion of using a larger dataset.
