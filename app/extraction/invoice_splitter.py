import re


def split_invoices(pages: list[dict]) -> list[dict]:
    """Group pdf pages into separate invoices.

    a new invoice starts when a page has both an invoice number
    label and an invoice date label.
    """
    invoices = []
    current_invoice = None

    for page in pages:
        text = page["text"]

        # look for the invoice number label
        has_invoice_number = bool(
            re.search(r"\b(invoice\s*(number|no\.?))\b", text, re.IGNORECASE)
        )

        # and the invoice date label
        has_invoice_date = bool(re.search(r"\binvoice\s*date\b", text, re.IGNORECASE))

        if has_invoice_number and has_invoice_date:
            # both found, so close the previous invoice and start a new one
            if current_invoice:
                invoices.append(current_invoice)
            current_invoice = {"pages": [page["page_number"]], "text": text}

        elif current_invoice:
            # no labels, so this is a continuation page of the current invoice
            current_invoice["pages"].append(page["page_number"])
            current_invoice["text"] += "\n\n" + text

    # don't forget the last one
    if current_invoice:
        invoices.append(current_invoice)

    return invoices
