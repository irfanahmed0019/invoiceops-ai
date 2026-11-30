"""HTTP tests. The LLM call is stubbed (no provider calls, no cost).
A stubbed 200 proves upload/validation plumbing only, NOT real extraction."""
import glob
import logging
import tempfile
from pathlib import Path

import pymupdf
import pytest
from fastapi.testclient import TestClient

import app.services.document_processor as dp
from app.main import app
from app.validation.schemas import InvoiceData

client = TestClient(app)
PACK = Path(__file__).resolve().parents[1] / "InvoiceOpsAI_eval_pack" / "pdfs"
EMPTY = {"value": None, "status": "missing", "evidence": None, "page_number": None}
llm_calls = []


def fake_llm(text):
    llm_calls.append(text)
    return InvoiceData.model_validate({k: EMPTY for k in InvoiceData.model_fields})


@pytest.fixture
def stub_llm(monkeypatch):
    llm_calls.clear()
    monkeypatch.setattr(dp, "extract_invoice_data", fake_llm)


def post(name, data, ctype="application/pdf"):
    return client.post("/api/extract-invoice", files={"file": (name, data, ctype)})


def tmp_pdfs():
    return set(glob.glob(str(Path(tempfile.gettempdir()) / "tmp*.pdf")))


def test_root():
    r = client.get("/")
    assert r.status_code == 200 and r.json()["status"] == "running"


def test_valid_pdf_stubbed_llm(stub_llm):
    before = tmp_pdfs()
    r = post("a.pdf", (PACK / "eval_01_clean_modern.pdf").read_bytes())
    assert r.status_code == 200
    assert r.json()["total_invoices"] == 1 and len(llm_calls) == 1
    assert tmp_pdfs() == before


def test_txt_415():
    assert post("a.txt", b"hello", "text/plain").status_code == 415


def test_fake_pdf_400():
    assert post("a.pdf", b"not a pdf").status_code == 400


def test_zero_byte_pdf_422():
    assert post("a.pdf", b"").status_code == 422


def test_oversize_413():
    assert post("big.pdf", b"%PDF-1.4\n" + b"0" * (10 * 1024 * 1024 + 10)).status_code == 413


def test_corrupted_422_and_cleanup():
    before = tmp_pdfs()
    r = post("c.pdf", b"%PDF-1.4\ngarbage not a real structure")
    assert r.status_code == 422
    assert tmp_pdfs() == before


def test_zero_page_pdf_422():
    data = (b"%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n"
            b"2 0 obj<</Type/Pages/Kids[]/Count 0>>endobj\ntrailer<</Root 1 0 R>>\n%%EOF")
    r = post("e.pdf", data)
    assert r.status_code == 422 and "no pages" in r.json()["detail"]


def test_missing_file_422():
    assert client.post("/api/extract-invoice").status_code == 422


def test_logging_records_events(caplog):
    with caplog.at_level(logging.INFO, logger="invoiceops.api"):
        post("a.txt", b"hello", "text/plain")
        post("a.pdf", b"not a pdf")
    text = caplog.text
    assert "Upload received" in text and "Rejected (415)" in text and "Rejected (400)" in text


def test_logging_has_no_invoice_content(stub_llm, caplog):
    with caplog.at_level(logging.DEBUG, logger="invoiceops"):
        post("a.pdf", (PACK / "eval_01_clean_modern.pdf").read_bytes())
    assert "BluePeak" not in caplog.text and "EV-2026" not in caplog.text
    assert "Processing finished" in caplog.text


def test_multipage_split_with_stubbed_llm(stub_llm):
    d = pymupdf.open()
    d.new_page().insert_text((72, 72), "Invoice Number: A-1\nInvoice Date: 2026-01-01\nItem")
    d.new_page().insert_text((72, 72), "Continued items\nTaxable Value 100\nIGST 18\nTotal 118")
    d.new_page().insert_text((72, 72), "Invoice Number: B-2\nInvoice Date: 2026-01-02\nTotal 50")
    j = post("m.pdf", d.tobytes()).json()
    assert j["total_pages"] == 3 and j["total_invoices"] == 2
    assert [i["pages"] for i in j["invoices"]] == [[1, 2], [3]]
    assert len(llm_calls) == 2


def test_password_protected_pdf_422():
    doc = pymupdf.open()
    doc.new_page().insert_text((72, 72), "Invoice Number X Invoice Date Y")
    data = doc.tobytes(encryption=pymupdf.PDF_ENCRYPT_AES_256, user_pw="pw", owner_pw="pw")
    r = post("locked.pdf", data)
    assert r.status_code == 422 and "Password" in r.json()["detail"]


@pytest.mark.parametrize("name", ["eval_09_scanned_invoice.pdf", "eval_10_scanned_missing_fields.pdf"])
def test_scanned_pdf_through_api_ocr_then_stubbed_llm(stub_llm, name):
    r = post("s.pdf", (PACK / name).read_bytes())
    assert r.status_code == 200 and len(llm_calls) == 1
    assert len(llm_calls[0].strip()) > 50   # OCR produced real text for the LLM step


def test_health_endpoint_ok():
    # the host pings /health, it must answer fast and never call the ai model
    before = len(llm_calls)
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json() == {"status": "ok"}
    assert len(llm_calls) == before


def test_logging_never_contains_client_filename(stub_llm, caplog):
    # file names can identify a person or company, so they must stay out of the logs
    with caplog.at_level(logging.DEBUG, logger="invoiceops"):
        post("secret_client_name.txt", b"hello", "text/plain")
        post("secret_client_name.pdf", (PACK / "eval_01_clean_modern.pdf").read_bytes())
    assert "secret_client_name" not in caplog.text


def test_uppercase_pdf_extension_is_accepted(stub_llm):
    r = post("INVOICE.PDF", (PACK / "eval_01_clean_modern.pdf").read_bytes())
    assert r.status_code == 200
