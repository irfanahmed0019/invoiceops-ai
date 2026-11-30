# InvoiceOps AI

A FastAPI service that reads invoice PDFs and returns structured, validated data. Every field has a
value, a status (`extracted`, `missing` or `ambiguous`), an evidence quote and a page number. The
service checks the model's output instead of trusting it. This is a submission for Problem 5
(document understanding and structured extraction). It needs human review and is not ready for
unattended financial use.

## Features

- PDF upload with checks for extension, `%PDF-` signature and a 10 MiB limit.
- Text from PyMuPDF. RapidOCR runs only on pages with no selectable text.
- Pages are grouped into invoices by "invoice number" and "invoice date" labels.
- Extraction with Sarvam (default) or an optional local Qwen2.5-0.5B model through llama.cpp.
- Strict JSON parsing, Pydantic schema validation, evidence quotes searched in the source text,
  and an exact subtotal + tax = total check.
- Provider timeouts and rate limits map to 504 and 429. There are no automatic retries.

## Stack

FastAPI, PyMuPDF, RapidOCR, Pydantic, Sarvam (`sarvamai`), llama.cpp (optional), pytest, Docker, GitHub Actions, Render.

## Pipeline

![InvoiceOps pipeline](docs/assets/invoiceops-architecture.png)

Editable source:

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

More detail: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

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

## Example

```bash
curl -F 'file=@InvoiceOpsAI_eval_pack/pdfs/eval_01_clean_modern.pdf' \
  http://127.0.0.1:8000/api/extract-invoice
```

This calls the real model. Sarvam may use paid credits, so check billing first. The PDFs are restored by
`python scripts/restore_eval_pdfs.py` (the tests do this automatically).

Response shape:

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

`invoice_data` has nine fields. The example shows two. The full list is in [docs/API.md](docs/API.md).
Status codes: 200, 400, 413, 415, 422, 429, 502, 504, 500.

## Tests

```bash
pytest tests
```

68 offline tests. They fake the model, so they test upload handling, parsing and validation, not
extraction quality. No API key or paid call is needed.

## Evaluation

Ten fictional one-page invoices, nine fields each, run with the local Qwen2.5-0.5B Q4_K_M model on CPU:
**58 of 90 fields correct (64.44%)**. Identifiers, currency and dates are good. Amounts are weak
(subtotal 2/10, tax 3/10, total 3/10). Sarvam was not part of this run, and the older 90/90 file is
kept as `evaluation/historical_unverified_report.json`, not as a verified result.
Details: [docs/EVALUATION.md](docs/EVALUATION.md).

## Known limitations

- Only one document type (invoices). The schema is not universal.
- Multi-page accuracy, handwriting, large-file OCR and concurrent load were not tested.
- Sarvam accuracy is unverified. The local model took roughly 76 to 100 seconds per short page.
- The subtotal + tax = total check has no rounding tolerance.
- No authentication, queue, rate limiting or log retention policy. Run it locally or behind your own controls.

## Repository notes

`.env`, real sample invoices and manual provider scripts are not in the repo. The synthetic PDFs are
stored as checksum-verified base64 in `fixtures/`.

## Docs

[API](docs/API.md), [Architecture](docs/ARCHITECTURE.md), [Technical decisions](docs/TECHNICAL_DECISIONS.md),
[Evaluation](docs/EVALUATION.md), [Requirements mapping](docs/REQUIREMENTS_MAPPING.md),
[Troubleshooting](docs/TROUBLESHOOTING.md), [Local model](docs/LOCAL_MODEL.md),
[Test record](docs/TEST_RECORD.md), [Demo](docs/DEMO.md), [Samples](docs/SAMPLES.md).
