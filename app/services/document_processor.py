from pathlib import Path

from app.extraction.pdf_extractor import extract_pdf_text
from app.extraction.invoice_splitter import split_invoices
from app.extraction.llm_extractor import extract_invoice_data
from app.validation.validator import validate_invoice


def find_evidence_page(evidence, invoice_pages, all_pages):
    """Find which pdf page actually contains the evidence quote."""
    if not evidence:
        return None

    # lowercase + collapse spaces so tiny formatting differences don't break the match
    normalized_evidence = " ".join(evidence.lower().split())

    for page_number in invoice_pages:
        # grab the text of this page
        page_text = next(
            (p["text"] for p in all_pages if p["page_number"] == page_number),
            "",
        )
        normalized_text = " ".join(page_text.lower().split())

        if normalized_evidence in normalized_text:
            return page_number

    return None


def process_document(pdf_path: str | Path) -> dict:
    """Run the whole pipeline: read pdf, split invoices, extract, validate."""

    # step 1: get the text out of every page (ocr for scanned ones)
    pages = extract_pdf_text(pdf_path)

    pages_without_text = [p["page_number"] for p in pages if not p["has_text"]]
    if pages_without_text:
        raise ValueError("Some pages have no extractable text. OCR support is required.")

    # step 2: one pdf can hold many invoices, so split them
    invoices = split_invoices(pages)
    if not invoices:
        raise ValueError("No invoices detected in the PDF.")

    results = []

    # step 3: send each invoice to the model and check what comes back
    for index, invoice_data in enumerate(invoices, start=1):
        invoice = extract_invoice_data(invoice_data["text"])

        # we find the evidence page ourselves. a page number from the model
        # is not proof that the quote is really on that page
        evidence_errors = []
        for field_name in invoice.__class__.model_fields:
            field = getattr(invoice, field_name)
            if field.status == "extracted":
                field.page_number = find_evidence_page(
                    field.evidence, invoice_data["pages"], pages
                )
                if field.evidence and field.page_number is None:
                    evidence_errors.append(
                        f"{field_name}: evidence quote was not found in the source text."
                    )

        # step 4: run the rule checks (totals add up etc.)
        validation_errors = validate_invoice(invoice) + evidence_errors

        results.append({
            "invoice_index": index,
            "pages": invoice_data["pages"],
            "invoice_data": invoice.model_dump(mode="json"),
            "validation_errors": validation_errors,
        })

    # step 5: build the final response
    return {
        "filename": Path(pdf_path).name,
        "total_pages": len(pages),
        "total_invoices": len(results),
        # pages that belong to no invoice, like a cover page before the first header
        "unassigned_pages": sorted(
            {p["page_number"] for p in pages} - {n for r in results for n in r["pages"]}
        ),
        "invoices": results,
    }
