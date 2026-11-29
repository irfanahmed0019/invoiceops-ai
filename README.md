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
The HTTP tests replace the LLM call with a stub, so they test upload handling, not extraction quality. Real extraction needs `SARVAM_API_KEY` and uses Sarvam credits. Scripts at the repo root (`test_*.py`) are manual scripts that DO call providers.

See docs/TEST_RECORD.md for what was verified, what failed and what is still unverified.

## What is in this repo / what is not
Included: app/, tests/, evaluation/, docs/, the synthetic evaluation PDFs stored as checksum-verified base64 text in fixtures/ (restored to InvoiceOpsAI_eval_pack/pdfs/ by `python scripts/restore_eval_pdfs.py`; the tests and conftest do it automatically; the two scanned PDFs stay image-only), requirements, .env.example.
Left out on purpose: `.env` and any keys; the original `samples/` folder (it may hold real invoices); the root-level manual scripts (`test_*.py`, `sarvam_test.py`) that read those samples or call providers; the unfinished Gemini test.

## Verification status (see docs/TEST_RECORD.md)
`pytest tests` passed 24/24 on a clean install, with the AI call stubbed. Real AI extraction was seen working on one synthetic invoice before the fixes (2 live calls); it was not re-run after the fixes. The 10-document evaluation in evaluation/evaluation_report.json (90/90) was not re-run by the tester. Real multi-page extraction is unverified.
