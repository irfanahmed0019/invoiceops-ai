import logging
import os

from fastapi import FastAPI
from app.api.routes import router

# log level comes from the env so we can turn on debug without touching code
logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO").upper(),
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)

# the main fastapi app, swagger docs show up at /docs
app = FastAPI(
    title="InvoiceOps AI",
    description="AI-powered invoice understanding and structured data extraction API",
    version="1.0.0",
)

# all the extraction routes live under /api
app.include_router(router, prefix="/api", tags=["Invoice Extraction"])


@app.get("/")
def home():
    # simple welcome page so we know the server is up
    return {"message": "Welcome to InvoiceOps AI", "status": "running"}


@app.get("/health")
def health():
    # used by the host (render) to check the app is alive. no ai call here
    return {"status": "ok"}
