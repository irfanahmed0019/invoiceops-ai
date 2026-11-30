import logging
from pathlib import Path
from tempfile import NamedTemporaryFile

from fastapi import APIRouter, UploadFile, File, HTTPException

from app.extraction.llm_extractor import LLMResponseError
from app.services.document_processor import process_document

logger = logging.getLogger("invoiceops.api")

router = APIRouter()


MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB


@router.post(
    "/extract-invoice",
    responses={
        400: {"description": "File has a .pdf name but is not a PDF."},
        413: {"description": "File is larger than 10 MB."},
        415: {"description": "Only .pdf files are supported."},
        422: {"description": "Corrupted, empty or unreadable PDF, or missing file."},
        502: {"description": "AI provider failed or returned an unusable reply."},
        504: {"description": "AI provider timed out (SARVAM_TIMEOUT_SECONDS, default 60)."},
        429: {"description": "AI provider rate limit reached. Not retried automatically."},
        500: {"description": "Unexpected processing error."},
    },
)
async def extract_invoice(file: UploadFile = File(...)):
    # Logs never include file contents or extracted invoice values.
    # The client-supplied filename is logged with %r so odd characters are escaped.
    logger.info("Upload received: filename=%r", file.filename)

    # Check file extension
    if Path(file.filename or "").suffix.lower() != ".pdf":
        logger.warning("Rejected (415): unsupported extension filename=%r", file.filename)
        raise HTTPException(
            status_code=415,
            detail="Only PDF files are supported."
        )

    content = await file.read(MAX_FILE_SIZE + 1)

    # Check file size
    if len(content) > MAX_FILE_SIZE:
        logger.warning("Rejected (413): file over %d bytes", MAX_FILE_SIZE)
        raise HTTPException(
            status_code=413,
            detail="File exceeds the 10 MB limit."
        )

    # Empty upload (0 bytes) is an empty PDF per the test checklist: 422
    if len(content) == 0:
        logger.warning("Rejected (422): empty file")
        raise HTTPException(status_code=422, detail="Uploaded file is empty.")

    # Check PDF file signature
    if not content.startswith(b"%PDF-"):
        logger.warning("Rejected (400): missing PDF signature, size=%d bytes", len(content))
        raise HTTPException(
            status_code=400,
            detail="Invalid PDF file."
        )

    temp_path = None

    try:
        with NamedTemporaryFile(suffix=".pdf", delete=False) as temp_file:
            temp_file.write(content)
            temp_path = Path(temp_file.name)

        logger.info("Processing started: size=%d bytes", len(content))
        result = process_document(temp_path)

        issues = sum(len(i["validation_errors"]) for i in result["invoices"])
        if issues:
            logger.warning("Processing needs review: invoices=%d issue_count=%d", result["total_invoices"], issues)
        logger.info(
            "Processing finished: pages=%d invoices=%d",
            result["total_pages"],
            result["total_invoices"],
        )
        return result

    except LLMResponseError as exc:
        code = {"timeout": 504, "rate_limit": 429}.get(exc.kind, 502)
        logger.error("AI step failed (%d, %s): %s", code, exc.kind, exc)
        raise HTTPException(status_code=code, detail="The AI extraction step failed. Try again later.")

    except ValueError as exc:
        logger.warning("Rejected (422): %s", exc)
        raise HTTPException(status_code=422, detail=str(exc))

    except Exception:
        logger.exception("Unexpected error during invoice processing")
        raise HTTPException(
            status_code=500,
            detail="An unexpected error occurred during invoice processing."
        )

    finally:
        if temp_path and temp_path.exists():
            temp_path.unlink()
            logger.debug("Temporary file removed")
