"""Rebuild the 10 synthetic evaluation PDFs (2 are scanned image-only PDFs)
from fixtures/*.b64 and verify each against the SHA-256 in fixtures/MANIFEST.json.
Run: python scripts/restore_eval_pdfs.py   (tests/conftest.py also runs it automatically)."""
import base64
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "InvoiceOpsAI_eval_pack" / "pdfs"


def restore() -> int:
    manifest = json.loads((ROOT / "fixtures" / "MANIFEST.json").read_text())
    OUT.mkdir(parents=True, exist_ok=True)
    for name, digest in manifest.items():
        target = OUT / name
        if target.exists() and hashlib.sha256(target.read_bytes()).hexdigest() == digest:
            continue
        data = base64.b64decode((ROOT / "fixtures" / (name + ".b64")).read_text())
        if hashlib.sha256(data).hexdigest() != digest:
            raise SystemExit(f"Checksum mismatch for {name}")
        target.write_bytes(data)
    return len(manifest)


if __name__ == "__main__":
    print(f"Restored/verified {restore()} PDFs in {OUT}")
