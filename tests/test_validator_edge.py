from app.validation.validator import validate_invoice
from tests.test_validator import make_invoice


def test_rounding_gap_is_flagged():
    assert any("does not equal total" in e for e in validate_invoice(make_invoice(total="118.01")))


def test_non_numeric_value_no_crash():
    errors = validate_invoice(make_invoice(subtotal="abc"))
    assert any("not a valid number" in e for e in errors)


def test_negative_tax_warns_not_errors():
    errors = validate_invoice(make_invoice(subtotal="100", tax="-18", total="82"))
    assert any(e.startswith("Warning: negative") for e in errors)
    assert not any("does not equal" in e for e in errors)


def test_credit_note_warns_only():
    errors = validate_invoice(make_invoice(subtotal="-100", tax="-18", total="-118"))
    assert errors and all(e.startswith("Warning") for e in errors)


def test_zero_invoice_clean():
    assert validate_invoice(make_invoice(subtotal="0", tax="0", total="0")) == []


def test_tax_larger_than_subtotal_warns():
    errors = validate_invoice(make_invoice(subtotal="100", tax="500", total="600"))
    assert any("tax is larger" in e for e in errors)
