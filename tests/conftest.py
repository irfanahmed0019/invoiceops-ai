import os
import sys
from pathlib import Path

# Dummy key so the module imports. Tests never call Sarvam: the LLM
# function is replaced with a stub wherever the pipeline would reach it.
os.environ.setdefault("SARVAM_API_KEY", "dummy-test-key-not-real")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# Rebuild the synthetic evaluation PDFs from text fixtures (checksum-verified).
from scripts.restore_eval_pdfs import restore  # noqa: E402

restore()
