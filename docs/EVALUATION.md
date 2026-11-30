# Evaluation, 30 November 2026

Real local model: Qwen2.5-0.5B-Instruct, Q4_K_M, running through llama.cpp on CPU. No cloud API calls
or paid credits were used for this evaluation. Sarvam remains the default adapter and was not tested
again. Ten fictional one-page invoices include different layouts, missing fields, a conflicting date,
CGST+SGST and two actual image-only PDFs read through RapidOCR.

Status and normalized value match: **58/90 fields, 64.44%**. Numeric strings are compared with Decimal;
text ignores case and surrounding spaces. This does not measure evidence correctness. The schema,
prompt and adapter were fixed before the ten-document run; no outputs were replaced with expected
values. A preceding smoke prompt returned all values correctly, but the final constrained adapter did
worse. The smoke is not included in the score.

| Field | Correct / 10 |
|---|---:|
| Invoice number | 10 |
| Invoice date | 9 |
| Vendor name | 6 |
| Customer name | 6 |
| Subtotal | 2 |
| Tax | 3 |
| Total | 3 |
| Currency | 10 |
| Due date | 9 |

The small model prefixes many amounts with a colon. Those are counted wrong and flagged as non-numeric,
not silently cleaned to improve the score. It guesses a vendor on the missing-vendor sample, swaps
parties in some layouts and fails the ambiguous-date sample. Scanned names have OCR spacing errors.
All raw actual responses and field checks are in `evaluation/local_outputs/`; expectations are separate
in `ground_truth.json`. `local_evaluation_report.json` aggregates the run. This is too weak for unattended
financial use. Improving the prompt/model and repeating on an untouched corpus is needed.

The checked-in historical 90/90 report was not rerun or verified and is named
`historical_unverified_report.json` to avoid confusing it with this result. Two historical Sarvam calls
on one invoice preceded the fixes; they establish neither current accuracy nor ten-document coverage.

Offline regression tests: **68 passed**, one dependency warning. These include real OCR, upload errors,
strict totals, status consistency, missing evidence, fabricated quote detection, parsing failures,
timeouts/rate limits and local adapter branches. Their model calls are faked. They do not prove model
quality. `docs/demo/runtime.txt` records a separate real local HTTP run, including bad input and a
successful structured response with review issues. `http_response.json` is the actual response.

Runtime: roughly 76 to 100 seconds per short page on one CPU thread. No long/multi-page model evaluation,
handwriting, large-file OCR stress test, authentication or concurrent workload test. Normalized dates
and summed tax can lack a matching literal evidence quote. Financial validation checks arithmetic,
not whether every value was read from the right line. Missing/ambiguous fields remain visible; review
warnings are not an automatic rejection. Do not send real documents to a new provider without approval.
