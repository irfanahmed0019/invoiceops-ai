from pathlib import Path
import pymupdf
import logging

logger = logging.getLogger(__name__)

# the ocr engine is slow to load, so we build it once and reuse it
_ocr_engine = None


def _ocr_page(page, dpi: int = 300) -> str:
    """OCR one page with RapidOCR and return the text."""
    global _ocr_engine
    if _ocr_engine is None:
        # imported here so digital pdfs never pay the loading cost
        from rapidocr_onnxruntime import RapidOCR
        _ocr_engine = RapidOCR()

    # turn the page into an image first, ocr reads images
    pixmap = page.get_pixmap(dpi=dpi)
    result, _ = _ocr_engine(pixmap.tobytes("png"))

    if not result:
        return ""

    # each item is [box, text, confidence]. sort top to bottom, then left to right
    items = sorted(result, key=lambda r: (round(r[0][0][1] / 12), r[0][0][0]))

    # glue words on the same row back into one line
    lines, current, current_key = [], [], None
    for box, text, _conf in items:
        key = round(box[0][1] / 12)
        if current_key is not None and key != current_key:
            lines.append(" ".join(current))
            current = []
        current_key = key
        current.append(text)
    if current:
        lines.append(" ".join(current))
    return "\n".join(lines)


def extract_pdf_text(pdf_path: str | Path) -> list[dict]:
    """Get the text of every page. Native text for digital pages, OCR for scans."""
    pdf_path = Path(pdf_path)

    if not pdf_path.exists():
        raise FileNotFoundError(f"PDF not found: {pdf_path}")

    if not pdf_path.is_file():
        raise ValueError("The supplied path is not a file.")

    try:
        with pymupdf.open(pdf_path) as document:
            # we can't read locked pdfs
            if document.is_encrypted:
                raise ValueError("Password-protected PDFs are unsupported.")

            if len(document) == 0:
                raise ValueError("PDF contains no pages.")

            extracted_pages = []

            for page_number, page in enumerate(document, start=1):
                # try the normal text layer first, it is fast and exact
                text = page.get_text("text").strip()
                extraction_method = "native"

                # nothing selectable means a scan, so fall back to ocr
                if not text:
                    try:
                        text = _ocr_page(page).strip()
                        extraction_method = "rapidocr"
                    except Exception as exc:
                        raise RuntimeError(
                            f"RapidOCR failed on page {page_number}: {exc}"
                        ) from exc

                extracted_pages.append({
                    "page_number": page_number,
                    "text": text,
                    "has_text": bool(text),
                    "extraction_method": extraction_method,
                })

            return extracted_pages

    except pymupdf.FileDataError as exc:
        raise ValueError("Invalid or corrupted PDF file.") from exc
