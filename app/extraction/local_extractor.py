"""Optional CPU model adapter. Talks only to a locally started llama.cpp server."""
import json
import os
import re
from urllib.parse import urlparse

import httpx

from app.validation.schemas import InvoiceData

FIELDS = list(InvoiceData.model_fields)
SCHEMA = {"type": "object", "properties": {k: {"type": ["string", "null"]} for k in FIELDS},
          "required": FIELDS, "additionalProperties": False}


def _flat(text):
    return re.sub(r'[^a-z0-9]', '', text.casefold())


def extract_local(document_text: str) -> InvoiceData:
    # No implicit download or cloud fallback. Reject non-loopback destinations.
    url = os.getenv('LOCAL_LLM_URL', 'http://127.0.0.1:8766')
    if urlparse(url).hostname not in {'127.0.0.1', 'localhost', '::1'}:
        raise ValueError('LOCAL_LLM_URL must be a loopback address.')
    prompt = ('Extract these invoice fields as strings or null if absent: ' + ','.join(FIELDS) +
              '. Dates YYYY-MM-DD. For conflicting dates return AMBIGUOUS. Subtotal is taxable value; '
              'tax is tax amount, sum CGST+SGST when needed. Never infer missing amounts.\n' + document_text)
    response = httpx.post(url.rstrip('/') + '/v1/chat/completions', json={
        'messages': [{'role': 'user', 'content': prompt}], 'temperature': 0,
        'max_tokens': 300, 'response_format': {'type': 'json_schema', 'json_schema': {'name': 'invoice', 'schema': SCHEMA}}},
        timeout=float(os.getenv('LOCAL_LLM_TIMEOUT', '180')))
    response.raise_for_status()
    content = response.json()['choices'][0]['message']['content']
    values = json.loads(content)
    if set(values) != set(FIELDS):
        raise ValueError('Local model returned the wrong fields.')
    result = {}
    lines = document_text.splitlines()
    for name in FIELDS:
        value = values[name]
        if value is None or str(value).strip().lower() in {'null', 'none', ''}:
            status, value, evidence = 'missing', None, None
        elif str(value).upper() == 'AMBIGUOUS':
            status, value = 'ambiguous', None
            evidence = ' | '.join(l for l in lines if 'date' in l.lower()) or None
        else:
            status = 'extracted'
            # Match the model value to source text; no invented quote or page number.
            evidence = next((l.strip() for l in lines if _flat(str(value)) in _flat(l)), None)
        result[name] = {'value': value, 'status': status, 'evidence': evidence, 'page_number': None}
    return InvoiceData.model_validate(result)
