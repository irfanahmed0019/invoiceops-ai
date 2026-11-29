"""LLM response handling, tested with a FAKE Sarvam client. No provider calls, no cost.
These test our parsing/validation of the model reply, not the model's accuracy."""
import json
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

import app.extraction.llm_extractor as le
from app.main import app

EMPTY = {"value": None, "status": "missing", "evidence": None, "page_number": None}
GOOD = {k: dict(EMPTY) for k in le.InvoiceData.model_fields}
GOOD["invoice_number"] = {"value": "INV-1", "status": "extracted", "evidence": "Invoice No INV-1", "page_number": 1}


def fake_client(content):
    def completions(**kw):
        msg = SimpleNamespace(content=content)
        return SimpleNamespace(choices=[SimpleNamespace(message=msg)] if content is not None else [])
    return SimpleNamespace(chat=SimpleNamespace(completions=completions))


@pytest.fixture
def reply(monkeypatch):
    def set_reply(content):
        monkeypatch.setattr(le, "client", fake_client(content))
    return set_reply


@pytest.mark.parametrize("wrap", [
    lambda j: j,
    lambda j: "```json\n" + j + "\n```",
    lambda j: "```\n" + j + "\n```",
    lambda j: "```json\n" + j,                       # fence never closed
    lambda j: "Here is the JSON:\n" + j + "\nDone.",  # prose around it
    lambda j: "```json" + j + "```",                 # no newline after fence
])
def test_parses_common_reply_shapes(reply, wrap):
    reply(wrap(json.dumps(GOOD)))
    assert le.extract_invoice_data("x").invoice_number.value == "INV-1"


@pytest.mark.parametrize("bad", [None, "", "not json at all", "{\"invoice_number\": 1}",
                                 json.dumps({**GOOD, "extra_field": EMPTY}),
                                 json.dumps({**GOOD, "total": {**EMPTY, "status": "present"}})])
def test_bad_reply_raises_llm_error_not_valueerror(reply, bad):
    reply(bad)
    with pytest.raises(le.LLMResponseError):
        le.extract_invoice_data("secret invoice text 12345")


def test_bad_reply_via_api_is_502_and_leaks_nothing(reply):
    from pathlib import Path
    pdf = (Path(__file__).resolve().parents[1] / "InvoiceOpsAI_eval_pack" / "pdfs" / "eval_01_clean_modern.pdf").read_bytes()
    reply("not json, mentions INV-SECRET")
    r = TestClient(app).post("/api/extract-invoice", files={"file": ("a.pdf", pdf, "application/pdf")})
    assert r.status_code == 502
    assert "INV-SECRET" not in r.text and "Traceback" not in r.text
