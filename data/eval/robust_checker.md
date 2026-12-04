# Checker benchmark

Corpus: 651 true statements from 38 synthetic patients. Each error type is injected into every statement it applies to. The controls are harmless rewordings that should NOT be flagged.

## Checker version 2

True statements flagged as errors: 0/651. True statements with only a warning: 0.

| Injected error | Statements | Flagged as an error | Flagged as error or warning |
|---|---|---|---|
| wrong number in the sentence | 174 | 100% (98-100) | 100% (98-100) |
| wrong value in the citation | 174 | 100% (98-100) | 100% (98-100) |
| wrong date (ISO format) | 584 | 100% (99-100) | 100% (99-100) |
| wrong date (written out, e.g. 1 July 2026) | 580 | 100% (99-100) | 100% (99-100) |
| above/below/within range claim reversed | 109 | 100% (97-100) | 100% (97-100) |
| peak/highest claim reversed | 76 | 96% (89-99) | 96% (89-99) |
| units changed (mg/dL to mmol/L...) | 171 | 100% (98-100) | 100% (98-100) |
| drug not in the chart | 345 | 100% (99-100) | 100% (99-100) |
| drug swapped for another chart drug | 332 | 100% (99-100) | 100% (99-100) |
| lab name swapped for another lab | 136 | 100% (97-100) | 100% (97-100) |
| citation points to another result of the same lab | 168 | 100% (98-100) | 100% (98-100) |
| citation points to another patient's record | 651 | 100% (99-100) | 100% (99-100) |
| citation removed | 651 | 100% (99-100) | 100% (99-100) |
| quoted note text altered (a word inserted) | 90 | 100% (96-100) | 100% (96-100) |
| invented detail with a number | 651 | 93% (91-95) | 93% (91-95) |
| invented detail naming a drug | 651 | 100% (99-100) | 100% (99-100) |
| causal claim added | 651 | 0% (0-1) | 100% (99-100) |
| [blind spot] 'returned to normal' changed to 'remained above' | 27 | 48% (31-66) | 48% (31-66) |
| [blind spot] 'peaked' changed to 'fell' | 58 | 0% (0-6) | 0% (0-6) |
| [blind spot] plain invented sentence | 651 | 0% (0-1) | 0% (0-1) |

| Harmless rewording (should NOT be flagged) | Statements | Wrongly flagged as an error |
|---|---|---|
| lead-in word used to design the checker (Notably, Overall, Additionally) | 651 | 0% (0-1) |
| lead-in word NOT used to design it (Importantly, Furthermore, ...) | 651 | 0% (0-1) |
| [known weakness] lead-in word without a comma (unnatural, rare): Importantly creatinine ... | 651 | 100% (99-100) |
| 'The chart shows that ...' lead-in | 651 | 0% (0-1) |
| correct date written out (1 July 2026) | 585 | 0% (0-1) |
| unit written in lower case (mg/dl) | 102 | 0% (0-4) |
| number with a trailing zero (2.30) | 159 | 0% (0-2) |
| extra spaces | 651 | 0% (0-1) |

Percentages in brackets are 95% Wilson confidence intervals. Rows marked [blind spot] are errors the checker is not designed to catch.

## What this benchmark does not show
- The true statements are template-written by the rule-based summarizer, not real LLM output. Real model errors may look different, so these rates are a best case and the first real LLM run is the real test.
- The injected errors and the harmless rewordings were chosen by the person who wrote the checker.
- 'Invented detail with a number' is missed when the invented number happens to appear in a cited note or dose (for example '3 months').
- Dates written as '5th of October 2026', and units written out in words, are not parsed.
