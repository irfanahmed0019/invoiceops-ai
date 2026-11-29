import re


def split_invoices(pages: list[dict]) -> list[dict]:
    """
    Group PDF pages into separate invoices.

    A new invoice starts when a page contains an
    invoice number and an invoice date.
    """

    invoices = []
    current_invoice = None

    for page in pages:
        text = page["text"]

        # Detect invoice identifiers
        has_invoice_number = bool(
            re.search(r"\b(invoice\s*(number|no\.?))\b", text, re.IGNORECASE)
        )

        has_invoice_date = bool(
            re.search(r"\binvoice\s*date\b", text, re.IGNORECASE)
        )

        # Start a new invoice when both identifiers appear
        if has_invoice_number and has_invoice_date:

            if current_invoice:
                invoices.append(current_invoice)

            current_invoice = {
                "pages": [page["page_number"]],
                "text": text
            }

        elif current_invoice:
            current_invoice["pages"].append(page["page_number"])
            current_invoice["text"] += "\n\n" + text

    if current_invoice:
        invoices.append(current_invoice)

    return invoices
