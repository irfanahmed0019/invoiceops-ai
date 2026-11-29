
import json
import os

from dotenv import load_dotenv
from sarvamai import SarvamAI

from app.validation.schemas import InvoiceData


# Load API key from .env
load_dotenv()

api_key = os.getenv("SARVAM_API_KEY")

if not api_key:
    raise RuntimeError("SARVAM_API_KEY is missing from .env")

# Initialize Sarvam client
client = SarvamAI(api_subscription_key=api_key)


class LLMResponseError(RuntimeError):
    """The AI provider call failed or its reply was unusable. Message never contains invoice text."""


def _parse_reply(response_text: str) -> InvoiceData:
    start, end = response_text.find("{"), response_text.rfind("}")
    if start == -1 or end <= start:
        raise LLMResponseError("AI reply contained no JSON object.")
    try:
        result = json.loads(response_text[start:end + 1])
        return InvoiceData.model_validate(result)
    except ValueError as exc:  # JSONDecodeError and pydantic ValidationError
        raise LLMResponseError("AI reply was not valid invoice JSON.") from exc


def extract_invoice_data(document_text: str) -> InvoiceData:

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

    try:
        response = client.chat.completions(
            model="sarvam-105b",
            messages=[
                {"role": "user", "content": prompt}
            ],
            reasoning_effort=None,
            max_tokens=4096,
            temperature=0.1,
        )
    except Exception as exc:
        raise LLMResponseError("AI provider call failed.") from exc

    if not response.choices:
        raise LLMResponseError("AI provider returned no choices.")

    response_text = response.choices[0].message.content

    if not response_text or not response_text.strip():
        raise LLMResponseError("AI provider returned an empty response.")

    return _parse_reply(response_text.strip())
