# Demo

A recorded run of the real API with the local Qwen2.5-0.5B Q4_K_M model (llama.cpp, CPU, no cloud calls),
30 November 2026. The files are in `docs/demo/`.

| Request | Result | Time |
|---|---|---|
| `GET /docs` | 200 | |
| `POST bad.txt` | 415 | 0.01 s |
| `POST fake.pdf` (not a real PDF) | 400 | 0.00 s |
| `POST empty.pdf` | 422 | 0.00 s |
| `POST eval_01_clean_modern.pdf` | 200 | 87.60 s |

On the 200 response the invoice number was read correctly (`EV-2026-1001`). The total came back as
`:14750.00`, with a colon the small model added. The validator flagged it ("not a valid number, so the
totals could not be checked") and did not clean it. This is the kind of weak result the evaluation reports.

Files: `docs/demo/runtime.txt` (the log above) and `docs/demo/http_response.json` (the actual response).

## Run it yourself

1. Start the API: `uvicorn app.main:app --host 127.0.0.1 --port 8000`.
2. Open http://127.0.0.1:8000/docs and try `POST /api/extract-invoice` with a sample PDF
   (see [SAMPLES.md](SAMPLES.md)).
3. With Sarvam this calls a paid provider. For the local model see [LOCAL_MODEL.md](LOCAL_MODEL.md).
   Expect about 76 to 100 seconds per page on CPU.

This was recorded, not a live demo. The offline tests do not call a model.
