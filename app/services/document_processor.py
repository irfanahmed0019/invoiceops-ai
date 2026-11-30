
from pathlib import Path

from app.extraction.pdf_extractor import extract_pdf_text
from app.extraction.invoice_splitter import split_invoices
from app.extraction.llm_extractor import extract_invoice_data
from app.validation.validator import validate_invoice


def find_evidence_page(evidence, invoice_pages, all_pages):
    """
    Find which original PDF page contains the evidence quote.
    """

    if not evidence:
        return None

    normalized_evidence = " ".join(evidence.lower().split())

    for page_number in invoice_pages:
        page_text = next(
            (
                page["text"]
                for page in all_pages
                if page["page_number"] == page_number
            ),
            ""
        )

        normalized_text = " ".join(page_text.lower().split())

        if normalized_evidence in normalized_text:
            return page_number

    return None


def process_document(pdf_path: str | Path) -> dict:
    """
    Extract and process multiple invoices from a PDF.
    """

    # Step 1: Extract PDF text
    pages = extract_pdf_text(pdf_path)

    pages_without_text = [
        page["page_number"]
        for page in pages
        if not page["has_text"]
    ]

    if pages_without_text:
        raise ValueError(
            "Some pages have no extractable text. OCR support is required."
        )

    # Step 2: Split PDF into separate invoices
    invoices = split_invoices(pages)

    if not invoices:
        raise ValueError("No invoices detected in the PDF.")

    results = []

    # Step 3: Process each invoice
    for index, invoice_data in enumerate(invoices, start=1):

        invoice = extract_invoice_data(invoice_data["text"])

        # Locate every evidence quote ourselves, even when the model supplied a page.
        # A plausible page number is not proof that a quote exists there.
        evidence_errors = []
        for field_name in invoice.__class__.model_fields:
            field = getattr(invoice, field_name)
            if field.status == "extracted":
                field.page_number = find_evidence_page(field.evidence, invoice_data["pages"], pages)
                if field.evidence and field.page_number is None:
                    evidence_errors.append(f"{field_name}: evidence quote was not found in the source text.")

        validation_errors = validate_invoice(invoice) + evidence_errors

        # Step 6: Store result
        results.append({
            "invoice_index": index,
            "pages": invoice_data["pages"],
            "invoice_data": invoice.model_dump(mode="json"),
            "validation_errors": validation_errors
        })

    # Step 7: Return final output
    return {
        "filename": Path(pdf_path).name,
        "total_pages": len(pages),
        "total_invoices": len(results),
        # Pages that belong to no invoice (e.g. cover pages before the first invoice header).
        "unassigned_pages": sorted(
            {p["page_number"] for p in pages} - {n for r in results for n in r["pages"]}
        ),
        "invoices": results
    }
