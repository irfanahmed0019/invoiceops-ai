"""Real local OCR (RapidOCR) on the scanned synthetic PDFs. No provider calls."""
from pathlib import Path

from app.extraction.pdf_extractor import extract_pdf_text

PACK = Path(__file__).resolve().parents[1] / "InvoiceOpsAI_eval_pack" / "pdfs"


def test_scanned_pdf_ocr_text():
    pages = extract_pdf_text(PACK / "eval_10_scanned_missing_fields.pdf")
    assert pages[0]["extraction_method"] == "rapidocr"
    text = pages[0]["text"].replace(" ", "").lower()
    assert "sc-2026-1010" in text and "2124.00" in text
