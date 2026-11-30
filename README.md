# InvoiceOps AI

A FastAPI service that reads invoice PDFs and returns structured, validated data. Every field has a
value, a status (`extracted`, `missing` or `ambiguous`), an evidence quote and a page number. The
service checks the model's output instead of trusting it. This is a submission for Problem 5
(document understanding and structured extraction). It needs human review and is not ready for
unattended financial use.

**Live API docs:** https://invoiceops-ai.onrender.com/docs (health check: https://invoiceops-ai.onrender.com/health)

## At a glance

- **What it does:** PDF in, validated JSON out. Missing or unclear fields are returned as `missing` or `ambiguous`, not guessed.
- **Measured result:** 58 of 90 fields correct (64.44%) on 10 synthetic invoices with the local Qwen2.5-0.5B model. Sarvam accuracy is unverified because no Sarvam run was made.
- **Tests:** 71 offline tests pass with a stubbed model, plus a compile check. CI runs both and builds the Docker image.
- **Known weak spots:** subtotal, tax and total are the least reliable fields, and scanned pages are slow. See [Known limitations](#known-limitations).
- **Where to look first:** [Architecture](docs/ARCHITECTURE.md), [Evaluation](docs/EVALUATION.md), [Requirements mapping](docs/REQUIREMENTS_MAPPING.md).

## Contents

1. [Architecture](#architecture)
2. [Features](#features)
3. [Setup and example](#setup)
4. [Technical decisions](#technical-decisions)
5. [Evaluation](#evaluation)
6. [Requirements mapping](#requirements-mapping)
7. [Samples](#samples)
8. [Demo](#demo)
9. [Troubleshooting](#troubleshooting)
10. [Local model](#local-model)
11. [Known limitations](#known-limitations)
12. [Development approach and AI tool usage](#development-approach-and-ai-tool-usage)
13. [All docs](#all-docs)

## Architecture

![InvoiceOps architecture](docs/assets/invoiceops-architecture.png)

Editable source of the same pipeline:

```mermaid
flowchart TD
    A[PDF upload] --> B[Extension, 10 MiB, PDF signature checks]
    B --> C[Temporary PDF file]
    C --> D[PyMuPDF page text]
    D --> E[RapidOCR for pages without native text]
    E --> F[Group pages by invoice labels]
    F --> G[Sarvam default or optional local Qwen]
    G --> H[Strict JSON parse and Pydantic schema]
    H --> I[Evidence quote search in page text]
    I --> J[Status and arithmetic checks]
    J --> K[JSON response with validation errors]
    K --> L[Temporary file removed]
```

Upload checks, PDF extraction, invoice grouping, model parsing and business validation are separate
functions. **[Click here for the full architecture page](docs/ARCHITECTURE.md).**

## Features

- PDF upload with checks for extension, `%PDF-` signature and a 10 MiB limit.
- Text from PyMuPDF. RapidOCR runs only on pages with no selectable text.
- Pages are grouped into invoices by "invoice number" and "invoice date" labels.
- Extraction with Sarvam (default) or an optional local Qwen2.5-0.5B model through llama.cpp.
- Strict JSON parsing, Pydantic schema validation, evidence quotes searched in the source text,
  and an exact subtotal + tax = total check.
- Provider timeouts and rate limits map to 504 and 429. There are no automatic retries.

Stack: FastAPI, PyMuPDF, RapidOCR, Pydantic, Sarvam (`sarvamai`), llama.cpp (optional), pytest, Docker,
GitHub Actions, Render.

## Setup

```bash
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env     # hidden file. Add your SARVAM_API_KEY
uvicorn app.main:app --reload
```

Swagger UI: http://localhost:8000/docs

| Variable | Purpose | Default |
|---|---|---|
| `SARVAM_API_KEY` | Sarvam key, required unless `INVOICE_PROVIDER=local` | none |
| `SARVAM_TIMEOUT_SECONDS` | Provider timeout | 60 |
| `INVOICE_PROVIDER` | `local` selects the llama.cpp adapter | Sarvam |
| `LOCAL_LLM_URL`, `LOCAL_LLM_TIMEOUT` | Local server (loopback only), timeout | `http://127.0.0.1:8766`, 180 |
| `LOG_LEVEL` | Logging level | INFO |

Example request:

```bash
curl -F 'file=@InvoiceOpsAI_eval_pack/pdfs/eval_01_clean_modern.pdf' \
  http://127.0.0.1:8000/api/extract-invoice
```

This calls the real model. Sarvam may use paid credits, so check billing first. The PDFs are in the repo. A checksum-verified backup in `fixtures/` can rebuild them with
`python scripts/restore_eval_pdfs.py` (the tests do this automatically).

Response shape (two of the nine fields shown):

```json
{
  "filename": "tmpab12cd.pdf",
  "total_pages": 1,
  "total_invoices": 1,
  "unassigned_pages": [],
  "invoices": [
    {
      "invoice_index": 1,
      "pages": [1],
      "invoice_data": {
        "invoice_number": {"value": "EV-2026-1001", "status": "extracted", "evidence": "...", "page_number": 1},
        "vendor_name": {"value": null, "status": "missing", "evidence": null, "page_number": null}
      },
      "validation_errors": []
    }
  ]
}
```

Status codes: 200, 400, 413, 415, 422, 429, 502, 504, 500. **[Click here for the full API reference](docs/API.md).**

Tests: `pytest tests` runs 71 offline tests. They fake the model, so they check upload handling,
parsing and validation, not extraction quality. No API key or paid call is needed.

## Technical decisions

- **Invoice schema.** Invoices give identifiers, dates and amounts that can be checked separately.
  Nine fields keep it small. Missing and ambiguous values are null, never guessed text. It is not a
  universal schema: other document types would need their own schema, prompt and validators.
- **Native text first, OCR second.** PyMuPDF is fast and keeps page numbers. RapidOCR runs only on
  pages with no native text. A page with a broken partial text layer will not trigger OCR.
- **Evidence and uncertainty.** The prompt asks for exact quotes, null for missing values and
  `ambiguous` for conflicting dates. This reduces guessing but cannot prevent it. Amounts use Decimal
  and an exact subtotal + tax = total check, so legitimate rounding differences are flagged.
- **Separate stages.** An invoice starts when a page has both invoice-number and date labels.
  Repeated headers can split one invoice. Multi-page quality is not established.
- **Provider calls.** 60-second timeout and no automatic retries, so an outage cannot multiply
  requests. Timeouts give 504, rate limits 429, other provider failures 502.

**[Click here for the full decisions page](docs/TECHNICAL_DECISIONS.md).**

## Evaluation

Ten fictional one-page invoices, nine fields each, run with the local Qwen2.5-0.5B Q4_K_M model on CPU
(30 November 2026): **58 of 90 fields correct (64.44%)**. No cloud calls were made.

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

Identifiers, currency and dates are good. Amounts are weak: the small model often adds a colon to
numbers (`:14750.00`), and those are counted wrong, not cleaned. It guessed a vendor on the
missing-vendor sample, swapped parties in some layouts and missed the ambiguous date.
Sarvam was not part of this run, so **Sarvam accuracy is unverified**. The older 90/90 report is kept
as `evaluation/historical_unverified_report.json` and is not a verified result. The local model takes
roughly 76 to 100 seconds per short page.

**[Click here for the full evaluation](docs/EVALUATION.md)** and
**[the test record](docs/TEST_RECORD.md)**.

## Requirements mapping

Every functional, technical, reasoning, evaluation and deliverable requirement of Problem 5 is mapped
to code and evidence with a PASS or PARTIAL status. PARTIAL items:

- LLM extraction: Sarvam is unverified, local Qwen scored 58/90.
- Scanned documents: OCR works on two image-only samples, with no separate accuracy figure.
- Preventing invented values: reduced by the prompt and evidence check, not stopped. The local model
  still guessed a vendor.
- Different layouts: several layouts tested, no layout-specific logic.
- Future document types: described, not built.
- Demonstration: a recorded run, not a live demo.

**[Click here for the full requirements mapping](docs/REQUIREMENTS_MAPPING.md).**

## Samples

The ten sample PDFs cover a clean invoice, missing due date, missing vendor, missing tax, GST with
discount, a USD two-column layout, an ambiguous date (sample 7), separate CGST and SGST, and two
scanned image-only pages (samples 9 and 10). Expected values are in `evaluation/ground_truth.json`
and actual outputs in `evaluation/local_outputs/`, kept apart.

**[Click here for the per-sample table](docs/SAMPLES.md).**

## Demo

A recorded run of the real API with the local model: bad file type 415, fake PDF 400, empty file 422,
and a real invoice 200 in 87.6 seconds. The invoice number was right, the total came back as
`:14750.00` and was flagged, not cleaned. This is a recording, not a live demo.

**[Click here for the demo notes](docs/DEMO.md).**

## Troubleshooting

Common cases: 415 (not .pdf), 400 (not a real PDF), 413 (over 10 MiB), 422 (empty, encrypted, corrupt
or no invoices found), 504 (provider timeout), 429 (rate limit), 502 (unusable provider reply), and
200 with `validation_errors` (the request worked, the data needs review). The page lists 20 problems
with cause, check and fix.

**[Click here for troubleshooting](docs/TROUBLESHOOTING.md).**

## Local model

An optional path runs Qwen2.5-0.5B through llama.cpp on CPU, with no API key or billing. It is an
option, not a replacement for Sarvam, and it is small and inaccurate on some fields.

**[Click here for the local model setup](docs/LOCAL_MODEL.md).**

## Known limitations

- Only one document type (invoices). The schema is not universal.
- Multi-page accuracy, handwriting, large-file OCR and concurrent load were not tested.
- Sarvam accuracy is unverified. The local model took roughly 76 to 100 seconds per short page.
- The subtotal + tax = total check has no rounding tolerance.
- No authentication, queue, rate limiting or log retention policy. Run it locally or behind your own controls.

`.env`, real sample invoices and manual provider scripts are not in the repo. The synthetic PDFs are
stored as checksum-verified base64 in `fixtures/`.

## Development approach and AI tool usage

Both projects were developed within the 2-3 day assessment timeline. I prioritised building functional applications that addressed the core requirements while keeping the architecture modular and the implementation practical.

I used AI coding assistants as development tools to accelerate research, explore implementation approaches, assist with debugging, review code, and improve documentation. This helped me work more efficiently within the available time.

However, AI-generated suggestions and code were not treated as automatically correct. I reviewed the proposed implementations, checked them against the project requirements, tested important functionality, and made the final decisions about architecture, technology choices, and implementation trade-offs.

My responsibilities included:

- Understanding the problem statements and translating requirements into application features.
- Selecting the technologies and designing the processing pipelines.
- Reviewing and adapting AI-assisted implementation suggestions.
- Testing functionality, identifying failures, and addressing issues.
- Evaluating results and documenting limitations.
- Deciding which improvements were practical within the assessment timeline.

Given the limited development time, some areas remain open for improvement. These are documented alongside possible future enhancements.

My approach was to use AI to improve development speed while retaining responsibility for the engineering decisions, implementation quality, and final results.

**Decisions specific to InvoiceOps AI.**

- **PDF extraction and OCR fallback:** PyMuPDF reads selectable text and keeps page numbers. RapidOCR runs only on pages with no native text, so scans still work and normal PDFs stay fast.
- **LLM extraction:** Sarvam is the default provider. An optional local Qwen2.5-0.5B model (llama.cpp) lets me measure accuracy without paid calls. Calls have a timeout and no automatic retries.
- **Pydantic validation:** every field has a value, a status (`extracted`, `missing`, `ambiguous`), an evidence quote and a page number. Missing values are `null`, not guessed text.
- **Evidence checking:** each evidence quote is searched in the page text, and unverified quotes are flagged. Amounts are checked with `Decimal` (subtotal + tax = total, no rounding tolerance).
- **Field-level accuracy:** `evaluation/evaluate.py` scores each field against ground truth. The measured local-model result is 58 of 90 fields (64.44%). Sarvam accuracy is unverified. Where the model was wrong I kept the score instead of cleaning the output.

## All docs

| Doc | What it covers |
|---|---|
| [API](docs/API.md) | Endpoint, response fields, status codes |
| [Architecture](docs/ARCHITECTURE.md) | Pipeline diagram and stages |
| [Technical decisions](docs/TECHNICAL_DECISIONS.md) | Why the design is the way it is |
| [Reasoning answers](docs/REASONING.md) | The eight reasoning questions, answered from the code |
| [Evaluation](docs/EVALUATION.md) | 58/90 result, per-field scores, limits |
| [Requirements mapping](docs/REQUIREMENTS_MAPPING.md) | Each requirement with evidence |
| [Troubleshooting](docs/TROUBLESHOOTING.md) | Symptom, cause, check, fix |
| [Samples](docs/SAMPLES.md) | The ten test invoices |
| [Demo](docs/DEMO.md) | Recorded run |
| [Local model](docs/LOCAL_MODEL.md) | Optional llama.cpp setup |
| [Test record](docs/TEST_RECORD.md) | Test history |
