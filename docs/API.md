# API

Start `uvicorn app.main:app --host 127.0.0.1 --port 8000`.
Open http://127.0.0.1:8000/docs for Swagger or `/openapi.json` for the machine-readable schema.

`POST /api/extract-invoice`, multipart field `file`, PDF only, maximum 10 MiB.
Use `curl -F 'file=@InvoiceOpsAI_eval_pack/pdfs/eval_01_clean_modern.pdf' http://127.0.0.1:8000/api/extract-invoice`.
This makes a real model call. Sarvam may use paid credits; confirm billing before running it.

200 returns `total_pages`, `total_invoices`, `unassigned_pages` and `invoices`.
Each invoice has source pages, nine `invoice_data` fields and a `validation_errors` list.
Each field has value, status (`extracted`, `missing`, `ambiguous`), evidence and page_number.
Missing values are null. A null page or evidence on an extracted value needs review.
`filename` is currently the temporary processing filename, not the original client name.

400: PDF signature missing. 413: over 10 MiB. 415: unsupported extension.
422: missing upload, empty/corrupt/encrypted/zero-page PDF or no invoice detected.
429: model rate limit. 502: unusable model output or provider error. 504: model timeout.
500: unexpected processing failure, including OCR engine failure.

The endpoint is synchronous internally. There is no user authentication, queue, concurrency limit
or retention policy for server logs. Run on localhost for this exercise, not an internet-facing service.
