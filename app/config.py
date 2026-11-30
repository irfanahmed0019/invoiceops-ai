import os
from dotenv import load_dotenv

# reads the .env file so keys never have to live in the code
load_dotenv()

# not used by the api path, extraction uses SARVAM_API_KEY. kept optional
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
