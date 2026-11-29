# InvoiceOps AI test record (29 Nov 2026)

Method: FastAPI TestClient and a live uvicorn + curl run against the code. Before = original ZIP given by the user. After = this ZIP.
Real Sarvam provider calls made: 2 (before-fixes run, eval_01_clean_modern.pdf, both returned 200 with all 9 fields matching ground truth). Actual charge unknown (billing page not reachable). No provider calls in the after-fix run.

## Confirmed failures found, and fixes
| # | Finding (before) | Fix (after) | After result |
|---|---|---|---|
| 1 | Fresh install fails: requirements.txt pins versions not on PyPI (annotated-doc==0.0.7, pymupdf==2.2, pymupdf4llm==2.2); sarvamai missing | New minimal requirements.txt with version floors, sarvamai added | Clean venv install succeeded |
| 2 | App import fails: pymupdf4llm.ocr not available (pymupdf4llm 2.0 on the index installs no module) | OCR now calls rapidocr-onnxruntime directly | Real OCR of both scanned eval PDFs works locally (tests/test_ocr.py) |
| 3 | No API logging | Logging added (upload, rejection reason, processing, errors). No file contents or invoice values logged | tests + log lines seen in live uvicorn run |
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

## Still unverified
Real extraction after the fixes (needs Sarvam credits). Real multi-page extraction (splitter verified with stubbed LLM). 10-document 90/90 evaluation (only your earlier report; not re-run by me). Incorrect-value handling by the LLM itself. Full Swagger valid-upload demo. Sarvam billing impact.
Not changed: app/config.py still requires GEMINI_API_KEY (unused by the API path); root-level test_*.py scripts call providers; samples/ contains files that may be real invoices (SALAB CYCLE 2.pdf, invoice.pdf), remove before sharing.

## GitHub copy
The repo copy excludes samples/ (possible real invoices), `.env`, and the root manual scripts. Empty `__init__.py` files contain a one-line comment because the web uploader cannot save empty files. Tests use only the synthetic PDFs in InvoiceOpsAI_eval_pack/.
