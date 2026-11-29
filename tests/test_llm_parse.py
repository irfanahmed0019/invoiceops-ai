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


# ---- timeout / rate-limit / retry behaviour (fake client, no network, no cost) ----
import httpx
from sarvamai.core.api_error import ApiError


def raising_client(exc, seen):
    def completions(**kw):
        seen.append(kw)
        raise exc
    return SimpleNamespace(chat=SimpleNamespace(completions=completions))


@pytest.mark.parametrize("exc,kind", [
    (httpx.ReadTimeout("slow"), "timeout"),
    (httpx.ConnectTimeout("slow"), "timeout"),
    (ApiError(status_code=504, body="x"), "timeout"),
    (ApiError(status_code=408, body="x"), "timeout"),
    (ApiError(status_code=429, body="rate"), "rate_limit"),
    (ApiError(status_code=402, body="credits"), "provider"),
    (ApiError(status_code=401, body="key"), "provider"),
    (ApiError(status_code=500, body="boom"), "provider"),
    (RuntimeError("anything"), "provider"),
])
def test_call_errors_classified_and_called_once(monkeypatch, exc, kind):
    seen = []
    monkeypatch.setattr(le, "client", raising_client(exc, seen))
    with pytest.raises(le.LLMResponseError) as ei:
        le.extract_invoice_data("text")
    assert ei.value.kind == kind and len(seen) == 1   # no app-level retry


def test_request_sets_timeout_and_zero_retries(monkeypatch):
    seen = []
    monkeypatch.setattr(le, "client", raising_client(RuntimeError("x"), seen))
    with pytest.raises(le.LLMResponseError):
        le.extract_invoice_data("t")
    ro = seen[0]["request_options"]
    assert ro["max_retries"] == 0 and ro["timeout_in_seconds"] == le.LLM_TIMEOUT_SECONDS > 0


def test_sdk_accepts_these_request_options():
    """The installed SDK really supports the keys we pass (inspected, not called)."""
    from sarvamai.core.request_options import RequestOptions
    assert {"timeout_in_seconds", "max_retries"} <= set(RequestOptions.__annotations__)


@pytest.mark.parametrize("exc,code", [(httpx.ReadTimeout("t"), 504), (ApiError(status_code=429, body="r"), 429),
                                      (ApiError(status_code=500, body="b"), 502)])
def test_api_status_codes_generic_body(monkeypatch, exc, code):
    from pathlib import Path
    pdf = (Path(__file__).resolve().parents[1] / "InvoiceOpsAI_eval_pack" / "pdfs" / "eval_01_clean_modern.pdf").read_bytes()
    monkeypatch.setattr(le, "client", raising_client(exc, []))
    r = TestClient(app).post("/api/extract-invoice", files={"file": ("a.pdf", pdf, "application/pdf")})
    assert r.status_code == code
    assert r.json()["detail"] == "The AI extraction step failed. Try again later."


@pytest.mark.parametrize("txt", [
    json.dumps(GOOD) + json.dumps(GOOD),                 # two objects back to back
    json.dumps(GOOD) + "\n" + json.dumps(GOOD),          # two objects
    json.dumps(GOOD) + "\nExtra: {\"a\": 1}",            # trailing object
    json.dumps(GOOD) + " }",                             # stray brace
    "[" + json.dumps(GOOD) + "]",                        # array, not object
    json.dumps(GOOD)[:-1],                               # truncated
])
def test_multiple_trailing_or_truncated_json_rejected(reply, txt):
    reply(txt)
    with pytest.raises(le.LLMResponseError):
        le.extract_invoice_data("x")
