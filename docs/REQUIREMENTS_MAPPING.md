# Problem 5 requirements mapping

Status values: PASS, PARTIAL, NOT IMPLEMENTED. PASS needs more than a source file: it needs a test,
a recorded run or an evaluation result. Evidence names the file to check. Document type chosen: invoices.

## Functional requirements

| # | Requirement | Where | Evidence | Status | Remaining limit |
|---|---|---|---|---|---|
| 1 | Upload endpoint | `app/api/routes.py`, `POST /api/extract-invoice` | `docs/demo/runtime.txt` (real HTTP run), HTTP tests | PASS | Synchronous, no auth or queue |
| 2 | PDF as primary input | `routes.py` (extension and `%PDF-` check) | Tests for .txt (415) and fake PDF (400) | PASS | PDF only |
| 3 | Extract text | `app/extraction/pdf_extractor.py` (PyMuPDF, RapidOCR) | OCR tests on two scanned PDFs, ten-PDF run | PASS | Layout order from OCR can be wrong |
| 4 | LLM extraction | `llm_extractor.py` (Sarvam default), `local_extractor.py` (optional Qwen) | Local Qwen run on ten PDFs. Sarvam was not re-run | PARTIAL | Sarvam accuracy is not verified. Local score is 58/90 |
| 5 | Predefined JSON format | `app/validation/schemas.py` | Schema tests, `docs/demo/http_response.json` | PASS | Invoice schema only |
| 6 | Schema validation | Pydantic in `schemas.py`, strict JSON parse in `llm_extractor.py` | Parser and schema tests (fake model) | PASS | Valid JSON can still hold wrong values |
| 7 | Missing, incomplete, ambiguous fields | Field status, `validator.py` | Missing-vendor and conflicting-date samples in the evaluation | PASS | The small local model guesses some missing values and misses the ambiguous date |
| 8 | Extracted vs not found | `extracted` / `missing` / `ambiguous`, null for missing | Validator tests | PASS | Depends on the model following the prompt |
| 9 | Invalid, unsupported, oversized files | `routes.py` | Tests and live curl: 415, 400, 413, 422 | PASS | Encrypted and corrupt PDFs return 422 |
| 10 | Scanned or image PDFs | RapidOCR for pages with no native text | Two image-only evaluation PDFs, OCR tests | PARTIAL | Names show OCR spacing errors. No handwriting, no large-file test. A page with a broken partial text layer does not trigger OCR |

## Technical requirements

| Requirement | Where | Evidence | Status |
|---|---|---|---|
| Python and FastAPI | `app/main.py` | Runs, `/docs` returns 200 | PASS |
| PDF extraction library | PyMuPDF | Tests | PASS |
| LLM integration | Sarvam, optional local llama.cpp | See requirement 4 | PARTIAL |
| Pydantic validation | `schemas.py` | Tests | PASS |
| Upload validation and size limit | `routes.py`, 10 MiB | Tests, live 413 | PASS |
| Modular pipeline | `api`, `extraction`, `services`, `validation` | Code layout | PASS |
| Status codes and errors | `routes.py`, `docs/API.md` | Tests for 400, 413, 415, 422, 429, 502, 504 (fake provider) | PASS |
| Separate extraction, validation, response | `document_processor.py` | Code layout | PASS |
| Logging for failed or incomplete work | `routes.py`, logger `invoiceops.api` | Rejections, provider failures and issue counts are logged without file contents | PASS |

## Reasoning questions

Full written answers: [REASONING.md](REASONING.md).

| # | Question | Answered in | Status |
|---|---|---|---|
| 1 | Document type and schema choice | `TECHNICAL_DECISIONS.md`, Invoice schema | PASS |
| 2 | Missing or ambiguous information | `TECHNICAL_DECISIONS.md`, Evidence and uncertainty | PASS |
| 3 | Preventing invented values | Same section. Prompt asks for exact quotes, quotes are searched in the source text | PARTIAL. It reduces guessing, it does not stop it. The local model still guessed a vendor |
| 4 | Validating extracted data | Schema, evidence check, arithmetic check in `validator.py` | PASS |
| 5 | Different layouts | Evaluation covers several layouts. No layout-specific logic | PARTIAL |
| 6 | When OCR is needed | `TECHNICAL_DECISIONS.md`, Native text first | PASS |
| 7 | Measuring accuracy | `docs/EVALUATION.md`, `evaluation/evaluate.py` | PASS |
| 8 | Future document types | `TECHNICAL_DECISIONS.md`: a new schema, prompt and validators per type | PARTIAL. Described, not built |

## Evaluation requirements

| Requirement | Evidence | Status |
|---|---|---|
| At least 10 documents | 10 fictional PDFs, `evaluation/ground_truth.json` | PASS |
| Correct fields | `evaluation/local_evaluation_report.json`: 58/90 (64.44%), local Qwen only | PASS |
| Missing or incomplete fields | Missing-vendor sample | PASS |
| Incorrect values | Amount prefixes, swapped parties, kept as wrong in the score | PASS |
| Different layouts | Several layouts in the ten PDFs | PASS |
| Scanned documents | Two image-only PDFs | PARTIAL. On the two scanned PDFs the local model got 14 of 18 fields (77.8%), against 44 of 72 on the eight digital ones. Only two samples, and the misses were vendor and customer names (OCR spacing). Not a reliable estimate |
| Invalid or unsupported input | `docs/demo/runtime.txt` | PASS |
| Accuracy per field and limits | `docs/EVALUATION.md` | PASS |

The Sarvam provider was not part of this evaluation. The older 90/90 file is kept as
`historical_unverified_report.json` and is not a verified result.

## Deliverables

| # | Deliverable | Location | Status |
|---|---|---|---|
| 1 | Working API | `app/` | PASS |
| 2 | Modular source | `app/` | PASS |
| 3 | README | `README.md` | PASS |
| 4 | OpenAPI / Swagger | `/docs`, `/openapi.json` | PASS |
| 5 | Sample documents and outputs | `InvoiceOpsAI_eval_pack/` (PDFs committed, checksum backup in `fixtures/`), `evaluation/ground_truth.json`, `evaluation/local_outputs/` | PASS |
| 6 | Architecture diagram | `docs/ARCHITECTURE.md` (Mermaid) | PASS |
| 7 | Evaluation report | `docs/EVALUATION.md` | PASS |
| 8 | Decision document | `docs/TECHNICAL_DECISIONS.md` | PASS |
| 9 | Demonstration | `docs/demo/` (recorded local HTTP run) | PARTIAL, a recording of one run, not a live demo |
