# small python image, enough for fastapi + pymupdf + rapidocr
FROM python:3.11-slim

# rapidocr (onnxruntime / opencv) needs these system libs
RUN apt-get update && apt-get install -y --no-install-recommends libglib2.0-0 libgl1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# install packages first so docker can cache this layer
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# then copy the code
COPY app ./app

# the host gives us a PORT, default 8000 for local runs
ENV PORT=8000
EXPOSE 8000

# SARVAM_API_KEY must be set in the host env, it is never baked into the image
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT}"]
