from decimal import Decimal

from app.validation.schemas import (
    InvoiceData,
    ExtractedField,
    FieldStatus,
)
from app.validation.validator import validate_invoice


def make_field(value, evidence, status=FieldStatus.EXTRACTED):
    return ExtractedField(
        value=value,
        status=status,
        evidence=evidence,
        page_number=1 if evidence else None,
    )


def make_invoice(subtotal="100.00", tax="18.00", total="118.00"):
    return InvoiceData(
        invoice_number=make_field("INV-001", "Invoice No: INV-001"),
        invoice_date=make_field("2026-11-29", "Invoice Date: 29-Nov-2026"),
        vendor_name=make_field("Test Vendor", "Test Vendor"),
        customer_name=make_field("Test Customer", "Bill To: Test Customer"),
        subtotal=make_field(subtotal, f"Taxable Value: {subtotal}"),
        tax=make_field(tax, f"IGST: {tax}"),
        total=make_field(total, f"Total: {total}"),
        currency=make_field("INR", "Currency: INR"),
        due_date=make_field(None, None, FieldStatus.MISSING),
    )


def test_correct_invoice_passes():
    invoice = make_invoice()

    assert validate_invoice(invoice) == []


def test_incorrect_total_is_detected():
    invoice = make_invoice(total="150.00")

    errors = validate_invoice(invoice)

    assert any("does not equal total" in error for error in errors)


def test_missing_subtotal_evidence_is_detected():
    invoice = make_invoice()

    invoice.subtotal.evidence = None

    errors = validate_invoice(invoice)

    assert any("without supporting evidence" in error for error in errors)


def test_invalid_subtotal_evidence_is_detected():
    invoice = make_invoice()

    invoice.subtotal.evidence = "Grand Total: 118.00"

    errors = validate_invoice(invoice)

    assert any("Subtotal evidence" in error for error in errors)


def test_invalid_tax_evidence_is_detected():
    invoice = make_invoice()

    invoice.tax.evidence = "CESS: 18.00"

    errors = validate_invoice(invoice)

    assert any("Tax evidence" in error for error in errors)
