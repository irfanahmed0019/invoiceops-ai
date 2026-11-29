import os
from dotenv import load_dotenv

load_dotenv()

# Not used by the API path (extraction uses SARVAM_API_KEY). Kept optional.
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
