# InvoiceOps AI test record (29 Nov 2026)

Method: FastAPI TestClient and a live uvicorn + curl run against the code. Before = original ZIP given by the user. After = this ZIP.
Real Sarvam provider calls made: 2 (before-fixes run, eval_01_clean_modern.pdf, both returned 200 with all 9 fields matching ground truth). Actual charge unknown (billing page not reachable). No provider calls in the after-fix run.

## Confirmed failures found, and fixes
| # | Finding (before) | Fix (after) | After result |
|---|---|---|---|
| 1 | Fresh install fails: requirements.txt pins versions not on PyPI (annotated-doc==0.0.7, pymupdf==2.2, pymupdf4llm==2.2); sarvamai missing | New minimal requirements.txt with version floors, sarvamai added | Clean venv install succeeded |
| 2 | App import fails: pymupdf4llm.ocr not available (pymupdf4llm 2.0 on the index installs no module) | OCR now calls rapidocr-onnxruntime directly | Real OCR of both scanned eval PDFs works locally (tests/test_ocr.py) |
| 3 | No API logging | Logging added (upload, rejection reason, processing, errors). No file contents, invoice values or client file names logged (a test checks the file name stays out) | tests + log lines seen in live uvicorn run |
| 4 | Non-numeric amount ("abc") crashes validator (uncaught InvalidOperation, 500) | Reported as a validation error message | tests/test_validator_edge.py |
| 5 | 0-byte upload returned 400, checklist says empty PDF = 422 | 0-byte now 422 "Uploaded file is empty." (valid zero-page PDF was already 422) | live curl + test |
| 6 | Swagger showed only 200/422 | 400/413/415/422/500 documented | docs page |
| 7 | .env.example missing | Added | |

## Flagged, not treated as bugs (business rules not decided)
Negative amounts (e.g. credit notes), tax larger than subtotal: now add a "Warning: ..." line in validation_errors for review. They are not rejected. Zero-value invoices pass cleanly. The 0.01 rounding gap is still an error (exact match, no tolerance): decide whether you want a tolerance.

## Results after fixes
API (live uvicorn, curl, dummy key, no provider calls): root 200; .txt 415; fake PDF 400; 11 MB 413; corrupted 422; 0-byte 422; zero-page PDF 422; missing file 422; no temp files left behind.
Valid PDF 200: only verified with a REAL provider call BEFORE the fixes (original code). After the fixes it was only run with a stubbed LLM (plumbing only). Not re-run live.
Automated: `pytest tests` = 24 passed (clean venv, no API key set).

## Round 2 (offline, 29 Nov 2026 evening): AI-reply handling and page mapping
Method: fake Sarvam client / stubbed LLM, no provider calls, no cost. `pytest tests` = 42 passed (62 after Round 2b) (SARVAM_API_KEY unset).
| # | Finding | Fix |
|---|---|---|
| 8 | Malformed/empty/wrong-shape AI reply was a ValueError, so the API returned 422 (blamed the user) and the message could include parser text | New LLMResponseError; API returns 502 with a generic message, nothing from the invoice in the response |
| 9 | Reply wrapped as unclosed ```json fence, fence without newline, or prose around the JSON failed to parse | Parser takes the first `{` to the last `}` |
| 10 | Provider exceptions (network, auth) surfaced as 500 | Wrapped into the same 502 path |
| 11 | Pages before the first invoice header were silently dropped from output | Response now lists `unassigned_pages` |
| 12 | app/config.py raised if GEMINI_API_KEY was missing (module unused) | Made optional |
Also now covered: password-protected PDF -> 422; scanned PDFs through the API (real OCR, stubbed LLM); evidence page mapping across invoices incl. out-of-range page numbers.
### Round 2b: provider timeout, rate limits, retries (offline)
Installed SDK sarvamai 0.1.50 was read (not called). Finding: its default is 2 automatic retries on 429/408/409/5xx, and each retry would be another paid call. Now every request passes `request_options={timeout_in_seconds: SARVAM_TIMEOUT_SECONDS (default 60), max_retries: 0}`. Errors are classified: timeout -> 504, rate limit (429) -> 429, anything else -> 502, all with the same generic body. A test asserts each failure makes exactly one call. JSON parsing now accepts exactly one object (fence or prose around it is fine); two objects, trailing objects, stray braces, arrays and truncated JSON are rejected. `pytest tests` = 62 passed, SARVAM_API_KEY unset. Not verifiable offline: that the real Sarvam service honours the timeout value (the SDK passes it to httpx; tested only through fakes).

Still needs real Sarvam calls (not run): live extraction accuracy after fixes, the 10-document evaluation, real multi-page behaviour, model reply formats beyond the shapes above, provider timeouts/rate limits (the client call has no timeout or retry setting), billing.

## Still unverified
Real extraction after the fixes (needs Sarvam credits). Real multi-page extraction (splitter verified with stubbed LLM). 10-document 90/90 evaluation (only your earlier report; not re-run by me). Incorrect-value handling by the LLM itself. Full Swagger valid-upload demo. Sarvam billing impact.
Not changed: app/config.py still requires GEMINI_API_KEY (unused by the API path); root-level test_*.py scripts call providers; samples/ contains files that may be real invoices (SALAB CYCLE 2.pdf, invoice.pdf), remove before sharing.

## GitHub copy
The repo copy excludes samples/ (possible real invoices), `.env`, and the root manual scripts. Empty `__init__.py` files contain a one-line comment because the web uploader cannot save empty files. Tests use only the synthetic PDFs in InvoiceOpsAI_eval_pack/.


## Round 3, Problem 5, 30 November 2026

Focused extraction submission, no RAG features. Added actual source-quote page verification, all-field
status/evidence checks, finite-number protection and issue-count logging. Default Sarvam adapter is
preserved, optional local CPU model uses loopback only. 71 offline tests pass (run from a fresh clone, Python 3.10). Real Qwen local inference
on ten fictional PDFs: 58/90 status+value matches, 64.44%; limitations and actual outputs are in the
current evaluation report. No new Sarvam/provider calls. This low score is not presented as production
accuracy. Diagram and real HTTP demo are supplied separately.
