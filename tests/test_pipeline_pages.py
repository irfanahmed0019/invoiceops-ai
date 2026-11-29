"""Splitter + evidence-page mapping with a stubbed LLM (no provider calls)."""
import pymupdf

import app.services.document_processor as dp
from app.extraction.invoice_splitter import split_invoices
from app.validation.schemas import InvoiceData

EMPTY = {"value": None, "status": "missing", "evidence": None, "page_number": None}


def pdf(pages):
    d = pymupdf.open()
    for t in pages:
        d.new_page().insert_text((72, 72), t)
    p = "/tmp/_pp.pdf"
    d.save(p)
    return p


def test_unheaded_leading_pages_are_reported_not_dropped(monkeypatch, tmp_path):
    monkeypatch.setattr(dp, "extract_invoice_data", lambda t: InvoiceData.model_validate({k: EMPTY for k in InvoiceData.model_fields}))
    d = pymupdf.open()
    for t in ["Cover letter, no header", "Invoice Number A1 Invoice Date 2026-01-01", "Page two of A1"]:
        d.new_page().insert_text((72, 72), t)
    p = tmp_path / "x.pdf"
    d.save(p)
    out = dp.process_document(p)
    assert out["total_pages"] == 3
    covered = sorted(pg for inv in out["invoices"] for pg in inv["pages"])
    assert covered == [1, 2, 3] or out.get("unassigned_pages") == [1]


def test_evidence_page_is_global_page_number(monkeypatch, tmp_path):
    seen = {}

    def llm(text):
        data = {k: dict(EMPTY) for k in InvoiceData.model_fields}
        data["invoice_number"] = {"value": "B2", "status": "extracted", "evidence": "Invoice Number B2", "page_number": 1}
        data["total"] = {"value": "10", "status": "extracted", "evidence": "Grand total 10", "page_number": 99}  # out of range
        return InvoiceData.model_validate(data)

    monkeypatch.setattr(dp, "extract_invoice_data", llm)
    d = pymupdf.open()
    for t in ["Invoice Number A1 Invoice Date 2026-01-01", "Invoice Number B2 Invoice Date 2026-02-02", "Grand total 10"]:
        d.new_page().insert_text((72, 72), t)
    p = tmp_path / "y.pdf"
    d.save(p)
    out = dp.process_document(p)
    inv2 = out["invoices"][1]["invoice_data"]
    assert out["invoices"][1]["pages"] == [2, 3]
    assert inv2["invoice_number"]["page_number"] == 2
    assert inv2["total"]["page_number"] == 3   # bad page 99 -> found by evidence search
