from app.validation.validator import validate_invoice
from tests.test_validator import make_invoice


def test_missing_field_cannot_keep_a_value():
    invoice = make_invoice()
    invoice.vendor_name.status = 'missing'
    assert any('null value' in e for e in validate_invoice(invoice))


def test_nonfinancial_evidence_required():
    invoice = make_invoice()
    invoice.invoice_number.evidence = None
    assert any('invoice_number: extracted without' in e for e in validate_invoice(invoice))


def test_nan_does_not_break_validator():
    invoice = make_invoice(subtotal='NaN')
    assert any('finite' in e for e in validate_invoice(invoice))


def test_plausible_page_does_not_hide_fabricated_quote(monkeypatch):
    import app.services.document_processor as dp
    invoice = make_invoice()
    monkeypatch.setattr(dp, 'extract_pdf_text', lambda p: [{'page_number': 1, 'text': 'Invoice Number A1 Invoice Date 2026-01-01', 'has_text': True}])
    monkeypatch.setattr(dp, 'extract_invoice_data', lambda t: invoice)
    result = dp.process_document('fictional.pdf')['invoices'][0]
    assert result['invoice_data']['total']['page_number'] is None
    assert any('not found in the source' in e for e in result['validation_errors'])
