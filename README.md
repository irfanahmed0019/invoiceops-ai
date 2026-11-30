# InvoiceOps AI

FastAPI service that extracts structured data from invoice PDFs (Sarvam AI LLM, RapidOCR for scanned pages) and validates the numbers.

## Setup
```
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env      # hidden file: use `ls -a`; then put your real SARVAM_API_KEY in .env
uvicorn app.main:app --reload
```
Swagger UI: http://localhost:8000/docs. Endpoint: `POST /api/extract-invoice` (multipart field `file`, PDF only, max 10 MB). Set `LOG_LEVEL=DEBUG` for more logs.

Status codes: 200 ok, 400 not a real PDF, 413 over 10 MB, 415 not .pdf, 422 empty/corrupted/zero-page PDF or missing file, 500 unexpected.

## Tests (no API key or provider calls needed)
```
pytest tests
```
The HTTP tests replace the LLM call with a stub, so they test upload handling, not extraction quality. Real extraction needs `SARVAM_API_KEY` and uses Sarvam credits.

See docs/TEST_RECORD.md for historical checks. Current Problem 5 work and limits are in docs/EVALUATION.md.

## What is in this repo / what is not
Included: app/, tests/, evaluation/, docs/, the synthetic evaluation PDFs stored as checksum-verified base64 text in fixtures/ (restored to InvoiceOpsAI_eval_pack/pdfs/ by `python scripts/restore_eval_pdfs.py`; the tests and conftest do it automatically; the two scanned PDFs stay image-only), requirements, .env.example.
Left out on purpose: `.env` and any keys; the original `samples/` folder (it may hold real invoices); the root-level manual scripts (`test_*.py`, `sarvam_test.py`) that read those samples or call providers; the unfinished Gemini test.

## Verification status (see docs/TEST_RECORD.md)
`pytest tests` passed 62/62 (24 original + 38 added offline) on a clean install, with the AI call stubbed or faked; see docs/TEST_RECORD.md. Real AI extraction was seen working on one synthetic invoice before the fixes (2 live calls); it was not re-run after the fixes. The 10-document evaluation in evaluation/evaluation_report.json (90/90) was not re-run by the tester. Real multi-page extraction is unverified.


Note: this ZIP also contains samples/ (may hold real invoices, keep private) and the root manual scripts (they call providers). The GitHub copy leaves them out.


## Problem 5 submission map

- Modular API: `app/api`, `app/extraction`, `app/services`, `app/validation`.
- Setup: above. Optional no-billing CPU model: `docs/LOCAL_MODEL.md`. Sarvam remains the default.
- Swagger/OpenAPI: `/docs`, `/openapi.json`; request and status reference in `docs/API.md`.
- Ten fictional documents: `InvoiceOpsAI_eval_pack/pdfs` after restore; expected fields in
  `evaluation/ground_truth.json`; actual local model outputs in `evaluation/local_outputs/`.
- Diagram: `docs/ARCHITECTURE.md` and `docs/architecture.png`.
- Decisions: `docs/TECHNICAL_DECISIONS.md`. Evaluation and limitations: `docs/EVALUATION.md`.
- Demonstration: `docs/demo/`. Local real-model evidence is distinct from offline tests and historical Sarvam tests.

Do not run `evaluation/evaluate.py` without first confirming your provider and billing. It calls the
selected real model and overwrites `evaluation/evaluation_report.json`. The old 90/90 file is preserved
as `historical_unverified_report.json`, not presented as a newly verified result. The new local model
is intentionally not called by pytest; those tests use fakes.

For a GitHub checkout, run `python scripts/restore_doc_images.py` to restore the pipeline PNG and
recorded demo proof from checksum-verified base64 fixtures. They are already present in the ZIP.
The new real local-model evaluation is 58/90 status+value matches (64.44%); monetary fields are weak.
This version needs human review and is not ready for unattended financial use.
