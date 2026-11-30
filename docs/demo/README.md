# Recorded demo

`runtime.txt` and `http_response.json` record a real HTTP request to uvicorn backed by local Qwen model
weights. `proof.png` is a readable rendering of that text record, not a browser screenshot or video.
The valid invoice took 87.60 seconds and returned HTTP 200 with a non-numeric amount warning. It did
not extract all amounts correctly. `openapi.json` is the app's actual generated Swagger schema.
`pytest.txt` is separate offline evidence, not a real model result.

To reproduce, restore sample PDFs, start the local model and API as `docs/LOCAL_MODEL.md` describes,
then run `python scripts/http_demo.py --allow-model-call`. That flag confirms you understand that a
valid upload calls whichever model is configured. Do not run it against Sarvam without checking billing.
