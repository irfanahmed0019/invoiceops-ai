# Troubleshooting

Logs go to the console. Set `LOG_LEVEL=DEBUG` for more. Logs hold the processing stage, sizes, page and
invoice counts, issue counts and provider error kinds. They do not hold file contents or API keys.
Do not paste invoice contents into issues.

| What you see | Likely cause | Check | Fix |
|---|---|---|---|
| App stops at start with "SARVAM_API_KEY is missing" | No `.env` or no key | `ls -a` (the file is hidden), check the variable name | Copy `.env.example` to `.env` and add the key, or set `INVOICE_PROVIDER=local` |
| 415 | File name does not end in .pdf | Response detail | Upload a .pdf |
| 400 "Invalid PDF file." | File does not start with `%PDF-` (renamed file) | `head -c 5 file.pdf` | Upload a real PDF |
| 413 | Upload over 10 MiB | File size | Split or compress the PDF |
| 422 "Uploaded file is empty." | 0-byte upload | File size | Re-export the file |
| 422 password-protected, corrupt, or no pages | Encrypted, damaged or zero-page PDF | Open it in a PDF viewer | Remove the password or re-export |
| 422 "No invoices detected" | No page has both an "Invoice number/no." label and an "Invoice date" label | Read the page text | Pages before the first match are listed in `unassigned_pages`. The splitter needs both labels |
| 500 on a scanned PDF | OCR engine failed to load or run | Log line "Unexpected error", check `rapidocr-onnxruntime` is installed | Reinstall requirements |
| 504 | Provider did not answer within `SARVAM_TIMEOUT_SECONDS` (60). Local model: `LOCAL_LLM_TIMEOUT` (180) | Log "AI step failed (504, timeout)" | Retry later or raise the timeout. There are no automatic retries |
| 429 | Provider rate limit | Log kind `rate_limit` | Wait and retry. Free tiers are limited |
| 502 | Provider error or unusable reply (no JSON, an array, two objects, wrong shape) | Log kind `provider` or `bad_reply` | Retry. A small local model produces more of these |
| 200 with `validation_errors` | The request worked, the data needs review | Read the messages | See the next rows |
| "evidence quote was not found in the source text" | The model's quote is not on any page of the invoice | Compare with the page text | Treat the value as unverified. Normalized dates and summed tax can trigger this |
| "marked extracted but has no value" or "must have a null value" | Status and value disagree | The field in the response | Review by hand |
| "not a valid number" | Amount like `:14750.00` | The field | Seen with the local Qwen model. Values are flagged, not cleaned |
| Subtotal + tax does not equal total | Wrong read, rounding, discount or cess | The three fields | The check is exact with no tolerance. Verify against the PDF |
| `unassigned_pages` not empty | Pages came before the first invoice header | Page numbers | Check the labels on those pages |
| Local model is very slow | CPU only, about 76 to 100 s per short page | Measured in `docs/EVALUATION.md` | Expected. See `docs/LOCAL_MODEL.md` |
