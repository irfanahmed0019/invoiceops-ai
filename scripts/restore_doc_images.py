"""Restore checked-in diagram/demo images from checksum-verified base64 fixtures."""
import base64
import hashlib
import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]
for target, info in json.loads((root / 'fixtures/doc_images.json').read_text()).items():
    data = base64.b64decode((root / 'fixtures' / info['fixture']).read_text())
    if hashlib.sha256(data).hexdigest() != info['sha256']:
        raise ValueError('Image fixture checksum mismatch')
    path = root / target
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    print(target)
