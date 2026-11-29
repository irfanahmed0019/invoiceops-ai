import logging
import os

from fastapi import FastAPI
from app.api.routes import router

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO").upper(),
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)

app = FastAPI(
    title="InvoiceOps AI",
    description="AI-powered invoice understanding and structured data extraction API",
    version="1.0.0"
)

app.include_router(
    router,
    prefix="/api",
    tags=["Invoice Extraction"]
)


@app.get("/")
def home():
    return {
        "message": "Welcome to InvoiceOps AI",
        "status": "running"
    }
