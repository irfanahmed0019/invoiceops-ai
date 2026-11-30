# Optional local model

This path runs real model weights on your CPU, with no inference billing or API key. It is an option,
not a replacement for Sarvam by default. The 0.5B model is small and inaccurate on some fields.
Inspect the evaluation outputs before deciding whether it fits your use case.

1. Download and build llama.cpp from https://github.com/ggml-org/llama.cpp . The test used a source
   snapshot downloaded 30 November 2026. Build `llama-server` with CMake (CPU only is enough).
2. Download `qwen2.5-0.5b-instruct-q4_k_m.gguf` from the official model repository:
   https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF . About 0.5 GB, Apache 2.0 model license.
3. Start it: `llama-server -m /path/to/model.gguf -c 2048 -t 1 --port 8766`.
4. Set `INVOICE_PROVIDER=local`, then start `uvicorn app.main:app --host 127.0.0.1 --port 8000`.
   Sarvam key is not required in this mode. The local server URL is restricted to loopback addresses.

The adapter uses constrained nine-key JSON, then maps returned strings into the existing schema.
It locates evidence lines by alphanumeric value matching and leaves page numbers to the shared
pipeline. A normalised date may not match the source's different date format. Summed tax does not
have a single matching source value. Such cases lack evidence and are flagged, not silently trusted.
The small model may emit punctuation inside amount strings or guess a missing vendor. These are
real failures, not fixed ground-truth outputs. No cloud fallback is made on local failure.

The CPU test took roughly 80 to 90 seconds per page with one thread. Memory was about 2 GB total.
2048 context is only for short sample invoices, not long documents. Requirements.txt does not bundle
llama.cpp or model weights. Those downloads and compilation are a separate optional setup step.
