# Decisions and limits

## Invoice schema
Invoices give us identifiers, dates and amounts that can be checked separately. Nine fields keep the
exercise small. Every field has a value, status, evidence quote and page number. Missing and ambiguous
values use null instead of guessed text. Pydantic checks the response shape; business rules check the
amounts. This is not a universal document schema. Resumes or certificates would need their own schema,
prompt and validators behind a document-type selection.

## Native text first, OCR second
PyMuPDF reads selectable text quickly and keeps page numbers. RapidOCR runs only when a page has no
native text. The two scanned fixtures really contain images, not hidden text. A page with a broken
partial text layer may still need OCR but will not trigger it. Layout order, low resolution, handwriting
and lost spaces remain risks. No layout-specific training was done.

## Evidence and uncertainty
The prompt asks for exact quotes, null for missing values, and ambiguous status for conflicting dates.
That reduces guessing but cannot prevent it. Page references are checked against extracted text and
unverified evidence is flagged for review. The amount validator uses Decimal, rejects non-numeric
values safely and keeps exact subtotal + tax = total, with no rounding tolerance. This intentionally
flags legitimate rounding differences. Negative amounts may be credit notes and are review warnings.
Discounts, cess and withheld tax need a richer arithmetic model.

## Separate stages
Upload checks, PDF extraction, invoice grouping, model output parsing and business validation are
separate functions. The grouping rule starts an invoice when a page has invoice-number and date
labels. Unassigned pages are reported. Repeated headers can split one invoice; missing labels can
prevent detection. Multi-page LLM quality has not been established by the small one-page corpus.

## Provider calls
Sarvam stays the default adapter. Calls have a 60-second timeout and zero automatic retries so an
outage cannot silently multiply requests. The API maps timeouts to 504, rate limits to 429 and other
provider failures to 502. A generic response hides provider details. Offline fake-client tests verify
these branches, not the real provider's latency or uptime. A local CPU model is being evaluated as a
no-billing option; it is not a claim of equal model quality.
