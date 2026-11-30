import json
import os

from dotenv import load_dotenv
from sarvamai import SarvamAI

from app.validation.schemas import InvoiceData

# load the api key from .env
load_dotenv()

api_key = os.getenv("SARVAM_API_KEY")

# sarvam is the default model, so stop early if the key is missing
# (the local model option doesn't need it)
if not api_key and os.getenv("INVOICE_PROVIDER", "sarvam") != "local":
    raise RuntimeError("SARVAM_API_KEY is missing from .env")

# this is the client for the sarvam model
client = SarvamAI(api_subscription_key=api_key) if api_key else None

# how long we wait for the model. the sdk default waits much longer
LLM_TIMEOUT_SECONDS = int(os.getenv("SARVAM_TIMEOUT_SECONDS", "60"))
# the sdk retries twice by default and every retry is a paid call,
# so retries are off. a failure is reported once and the caller decides
LLM_MAX_RETRIES = 0


class LLMResponseError(RuntimeError):
    """The model call failed or the reply was unusable.

    kind is one of: timeout, rate_limit, provider, bad_reply.
    the message never contains invoice text.
    """

    def __init__(self, message: str, kind: str = "bad_reply"):
        super().__init__(message)
        self.kind = kind


def _classify_call_error(exc: Exception) -> "LLMResponseError":
    # turn a raw sdk error into one of our own error kinds
    import httpx

    status = getattr(exc, "status_code", None)
    if isinstance(exc, httpx.TimeoutException) or status in (408, 504):
        return LLMResponseError("AI provider timed out.", "timeout")
    if status == 429:
        return LLMResponseError("AI provider rate limit reached.", "rate_limit")
    return LLMResponseError("AI provider call failed.", "provider")


def _parse_reply(response_text: str) -> InvoiceData:
    """Accept exactly one json object from the model reply.

    it can sit inside a markdown fence or have text around it.
    two objects, or any extra braces after the first one, are rejected.
    """
    start = response_text.find("{")
    if start == -1:
        raise LLMResponseError("AI reply contained no JSON object.")
    # a "[" right before the brace means the model sent a list
    if response_text[:start].rstrip().endswith("["):
        raise LLMResponseError("AI reply was an array, not a JSON object.")
    try:
        result, end = json.JSONDecoder().raw_decode(response_text[start:])
        # anything with braces after the first object is a second object
        if "{" in response_text[start + end:] or "}" in response_text[start + end:]:
            raise LLMResponseError("AI reply contained more than one JSON object.")
        if not isinstance(result, dict):
            raise LLMResponseError("AI reply was not a JSON object.")
        # pydantic checks the shape and the allowed statuses
        return InvoiceData.model_validate(result)
    except LLMResponseError:
        raise
    except ValueError as exc:  # json error or pydantic validation error
        raise LLMResponseError("AI reply was not valid invoice JSON.") from exc


def extract_invoice_data(document_text: str) -> InvoiceData:
    # option 1: the free local model (llama.cpp server on this machine)
    if os.getenv("INVOICE_PROVIDER", "sarvam") == "local":
        from app.extraction.local_extractor import extract_local
        try:
            return extract_local(document_text)
        except Exception as exc:
            raise _classify_call_error(exc) from exc

    # option 2 (default): ask the sarvam model. this is the prompt it gets
    prompt = f"""
    You are an intelligent invoice data extraction system.

    Extract the following information from the invoice:

    1. Invoice number
    2. Invoice date
    3. Vendor name
    4. Customer name
    5. Subtotal
    6. Tax
    7. Total
    8. Currency
    9. Due date

    STRICT RULES:
    - The status field MUST use exactly one of these values:
    "extracted", "missing", or "ambiguous".
    - IMPORTANT DATE CONFLICT RULE:
    - Examine all date references related to the invoice date.
    - If multiple different invoice-date candidates appear,
    mark invoice_date as "ambiguous".
    - This includes labels such as "Invoice Date" and
    "Revised Invoice Date".
    - Do not automatically prefer the revised date.
    - Do not guess which date is correct.
    - Set value to null.
    - Set status to "ambiguous".
    - Include all conflicting date lines in the evidence.
    - Preserve the correct page number.
    - Never use "present", "not_found", or any other status.
    - If a value is found, status must be "extracted".
    - Extract only information explicitly present in the document.
    - Never invent or assume values.
    - If a field is absent, use null and status "missing".
    - If information is unclear or conflicting, use null and status "ambiguous".
    - Include a short evidence quote for every extracted value.
    - Include the correct page number for the evidence.
    - Use ISO format YYYY-MM-DD for dates.
    - Use numeric values for monetary amounts.
    - Use INR, USD, EUR, etc. for currency codes.
    - Return only valid JSON. Do not use Markdown code fences.

    FINANCIAL EXTRACTION RULES:

    - Subtotal must represent the taxable value, not gross amount.
    - If the invoice contains a field named "Taxable Value",
    use that value for subtotal.
    - Never use "Gross Amount", "Total", or "Grand Total"
    as the subtotal.
    - Tax must be the sum of actual tax amounts:
    IGST + CGST + SGST.
    - CESS must not replace IGST, CGST, or SGST.
    - If multiple tax components exist, add their amounts.
    - Never infer subtotal or tax from the invoice total.
    - Extract monetary evidence from the exact source lines.


    Return JSON matching this structure:

    {{
      "invoice_number": {{"value": null, "status": "missing", "evidence": null, "page_number": null}},
      "invoice_date": {{"value": null, "status": "missing", "evidence": null, "page_number": null}},
      "vendor_name": {{"value": null, "status": "missing", "evidence": null, "page_number": null}},
      "customer_name": {{"value": null, "status": "missing", "evidence": null, "page_number": null}},
      "subtotal": {{"value": null, "status": "missing", "evidence": null, "page_number": null}},
      "tax": {{"value": null, "status": "missing", "evidence": null, "page_number": null}},
      "total": {{"value": null, "status": "missing", "evidence": null, "page_number": null}},
      "currency": {{"value": null, "status": "missing", "evidence": null, "page_number": null}},
      "due_date": {{"value": null, "status": "missing", "evidence": null, "page_number": null}}
    }}

    DOCUMENT TEXT:

    {document_text}

    """

    # call the model
    try:
        response = client.chat.completions(
            model="sarvam-105b",
            messages=[{"role": "user", "content": prompt}],
            reasoning_effort=None,
            max_tokens=4096,
            temperature=0.1,  # low so the answers stay steady
            request_options={
                "timeout_in_seconds": LLM_TIMEOUT_SECONDS,
                "max_retries": LLM_MAX_RETRIES,
            },
        )
    except Exception as exc:
        raise _classify_call_error(exc) from exc

    # check the reply is not empty before we parse it
    if not response.choices:
        raise LLMResponseError("AI provider returned no choices.", "bad_reply")

    response_text = response.choices[0].message.content

    if not response_text or not response_text.strip():
        raise LLMResponseError("AI provider returned an empty response.")

    return _parse_reply(response_text.strip())
