# Tools
Run from the project folder. Standard library only unless noted.

| Script | Purpose |
|---|---|
| `run_checks.py` | Runs the checks below in one go and prints PASS or FAIL. Browser checks run only if Playwright is installed. |
| `build_dataset.py` | Builds `data/dataset_v2.*` from `data/synthea_export.js` plus generated scenario patients. Reproducible. |
| `validate_dataset.py` | Validates the dataset (structure, dates, ranges, note-vs-record numbers, links, scenario signatures). `--stats` prints counts. |
| `rulesum.py` | The rule-based summarizer with note extractor. `python3 tools/rulesum.py S01` prints one patient's statements and why. |
| `test_rulesum.py` | Tests the note extractor (negation) and that every rule-based statement passes the checker. |
| `verify.py` | The checker and omission check (Python twin of the page's). `python3 tools/verify.py data/dataset_v2.js` scores stored summaries. |
| `test_llm.py` | Tests `llm.py` with no network: messy model output, retries, error messages, model choice, `.env` handling, and that prompts never contain the answer key. |
| `llm.py` | LLM calls (Gemini, Groq, OpenRouter, Anthropic, custom, mock). `--check`, `--list-models`, `--prompt S01`. |
| `run_eval.py` | Scores basic, rule-based and LLM summaries against the answer key. |
| `benchmark_checker.py` | Benchmark of the claim checker: injects known errors into true statements and reports detection and false-alarm rates (original vs current checker). `--check` for a pass/fail, `--parity` to compare with the page (needs Playwright). |
| `check_bn.py` | Checks `bn.js` against brute-force inference (needs numpy and Node). |
| `convert_synthea.py` | Converts a Synthea CSV export to this project's record format (tested only on a small mock). |
| `inspect_tables.py` | Describes any folder of CSV files (columns, ranges, records per patient) to judge whether a dataset fits. |
| `ui_checks.py` | Browser checks (needs `pip install playwright` and `playwright install chromium`): checker parity with Python, selection band, clicks, annotations, random-interaction stress test. |
