"""Run against an already started API. The valid upload makes a real model call."""
import argparse
import json
from pathlib import Path
import httpx

parser = argparse.ArgumentParser()
parser.add_argument('--url', default='http://127.0.0.1:8000')
parser.add_argument('--allow-model-call', action='store_true', help='Required: valid upload may use provider credits')
args = parser.parse_args()
if not args.allow_model_call:
    parser.error('Confirm local mode or provider billing, then pass --allow-model-call')
root = Path(__file__).resolve().parents[1]
with httpx.Client(timeout=180) as client:
    print('GET /docs', client.get(args.url + '/docs').status_code)
    fixtures = [('bad.txt', b'hello'), ('fake.pdf', b'not a PDF'), ('empty.pdf', b''),
                ('eval_01_clean_modern.pdf', (root / 'InvoiceOpsAI_eval_pack/pdfs/eval_01_clean_modern.pdf').read_bytes())]
    for name, data in fixtures:
        response = client.post(args.url + '/api/extract-invoice', files={'file': (name, data)})
        print(name, response.status_code)
        print(json.dumps(response.json(), indent=2))
