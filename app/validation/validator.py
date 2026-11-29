from decimal import Decimal, InvalidOperation

from app.validation.schemas import InvoiceData, FieldStatus


def validate_invoice(invoice: InvoiceData) -> list[str]:
    errors = []

    subtotal = invoice.subtotal
    tax = invoice.tax
    total = invoice.total

    # Check financial fields individually
    financial_fields = {
        "Subtotal": subtotal,
        "Tax": tax,
        "Total": total,
    }

    for name, field in financial_fields.items():

        if field.status == FieldStatus.EXTRACTED:

            if field.value is None:
                errors.append(
                    f"{name} is marked extracted but has no value."
                )

            if not field.evidence:
                errors.append(
                    f"{name} is extracted without supporting evidence."
                )

    # Check mathematical consistency
    if (
        subtotal.status == FieldStatus.EXTRACTED
        and tax.status == FieldStatus.EXTRACTED
        and total.status == FieldStatus.EXTRACTED
        and subtotal.value is not None
        and tax.value is not None
        and total.value is not None
    ):

        try:
            subtotal_value = Decimal(str(subtotal.value))
            tax_value = Decimal(str(tax.value))
            total_value = Decimal(str(total.value))
        except InvalidOperation:
            errors.append(
                "Subtotal, tax or total is not a valid number, "
                "so the totals could not be checked."
            )
        else:
            calculated_total = subtotal_value + tax_value

            if calculated_total != total_value:
                errors.append(
                    f"Subtotal + tax does not equal total. "
                    f"Expected {calculated_total}, "
                    f"but extracted total is {total_value}."
                )

            # Not errors: credit notes and zero-value invoices can be valid.
            # Flagged for human review only.
            if tax_value < 0 or subtotal_value < 0 or total_value < 0:
                errors.append(
                    "Warning: negative amount found. This can be a valid "
                    "credit note; review manually."
                )
            if subtotal_value > 0 and tax_value > subtotal_value:
                errors.append(
                    "Warning: tax is larger than the subtotal; "
                    "review manually."
                )

    # Check whether subtotal evidence supports the field
    if (
        subtotal.status == FieldStatus.EXTRACTED
        and subtotal.evidence
    ):

        evidence = subtotal.evidence.lower()

        valid_labels = (
            "taxable value",
            "subtotal",
            "taxable amount",
        )

        if not any(label in evidence for label in valid_labels):
            errors.append(
                "Subtotal evidence does not clearly identify "
                "a subtotal or taxable value."
            )

    # Check whether tax evidence supports the field
    if (
        tax.status == FieldStatus.EXTRACTED
        and tax.evidence
    ):

        evidence = tax.evidence.lower()

        valid_labels = (
            "igst",
            "cgst",
            "sgst",
            "tax",
        )

        if not any(label in evidence for label in valid_labels):
            errors.append(
                "Tax evidence does not identify a recognized "
                "tax component."
            )

    return errors
