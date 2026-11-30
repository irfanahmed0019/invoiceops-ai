"""Optional cpu model adapter. Only talks to a llama.cpp server on this machine."""
import json
import os
import re
from urllib.parse import urlparse

import httpx

from app.validation.schemas import InvoiceData

# the field names come straight from the schema so they never go out of sync
FIELDS = list(InvoiceData.model_fields)
# json schema that forces the local model to answer in our shape
SCHEMA = {"type": "object", "properties": {k: {"type": ["string", "null"]} for k in FIELDS},
          "required": FIELDS, "additionalProperties": False}


def _flat(text):
    # lowercase and drop everything except letters and digits, for loose matching
    return re.sub(r'[^a-z0-9]', '', text.casefold())


def extract_local(document_text: str) -> InvoiceData:
    # no download and no cloud fallback. only loopback addresses are allowed
    url = os.getenv('LOCAL_LLM_URL', 'http://127.0.0.1:8766')
    if urlparse(url).hostname not in {'127.0.0.1', 'localhost', '::1'}:
        raise ValueError('LOCAL_LLM_URL must be a loopback address.')

    # short prompt because the local model is small
    prompt = ('Extract these invoice fields as strings or null if absent: ' + ','.join(FIELDS) +
              '. Dates YYYY-MM-DD. For conflicting dates return AMBIGUOUS. Subtotal is taxable value; '
              'tax is tax amount, sum CGST+SGST when needed. Never infer missing amounts.\n' + document_text)

    # call the local server (openai style endpoint)
    response = httpx.post(url.rstrip('/') + '/v1/chat/completions', json={
        'messages': [{'role': 'user', 'content': prompt}], 'temperature': 0,
        'max_tokens': 300, 'response_format': {'type': 'json_schema', 'json_schema': {'name': 'invoice', 'schema': SCHEMA}}},
        timeout=float(os.getenv('LOCAL_LLM_TIMEOUT', '180')))
    response.raise_for_status()
    content = response.json()['choices'][0]['message']['content']
    values = json.loads(content)

    # the model must return exactly our fields, nothing more or less
    if set(values) != set(FIELDS):
        raise ValueError('Local model returned the wrong fields.')

    result = {}
    lines = document_text.splitlines()
    for name in FIELDS:
        value = values[name]
        if value is None or str(value).strip().lower() in {'null', 'none', ''}:
            # model said nothing, so the field is missing
            status, value, evidence = 'missing', None, None
        elif str(value).upper() == 'AMBIGUOUS':
            # conflicting dates: keep every date line as evidence
            status, value = 'ambiguous', None
            evidence = ' | '.join(l for l in lines if 'date' in l.lower()) or None
        else:
            status = 'extracted'
            # find the source line that holds the value. no made up quotes or pages
            evidence = next((l.strip() for l in lines if _flat(str(value)) in _flat(l)), None)
        result[name] = {'value': value, 'status': status, 'evidence': evidence, 'page_number': None}
    return InvoiceData.model_validate(result)
