# Reasoning questions (Problem 5)

Short answers to the eight reasoning questions in the assessment. Each answer says what the code does
today and what is only a plan. Details are in the linked docs.

## 1. Why invoices, and why this schema?
Invoices have identifiers, dates and amounts that can be checked on their own, and the amounts have
arithmetic rules (subtotal + tax = total). That makes wrong output visible. The schema has nine fields:
invoice number, invoice date, vendor, customer, subtotal, tax, total, currency, due date. Each field
carries a value, a status (`extracted`, `missing`, `ambiguous`), an evidence quote and a page number.
See `app/validation/schemas.py` and [TECHNICAL_DECISIONS.md](TECHNICAL_DECISIONS.md).

## 2. How are missing or ambiguous values handled?
The prompt tells the model to return `null` with status `missing` when a value is absent, and
`ambiguous` when the page conflicts with itself (for example two possible dates). The validator
(`app/validation/validator.py`) rejects a field whose status and value disagree, for example a
`missing` field that still has a value. Problems come back in `validation_errors` instead of being
hidden. Sample 3 (no vendor) and sample 7 (ambiguous date) test this.

## 3. How is the model stopped from inventing values?
It is reduced, not stopped. The prompt asks for exact quotes and null for missing data. The code then
searches each evidence quote in the page text and flags quotes it cannot find. The local Qwen model
still guessed a vendor on the missing-vendor sample, and the score counts that as wrong.
Output is for human review, not unattended use.

## 4. How is extracted data validated?
Four layers: strict JSON parsing (one object, no arrays), Pydantic schema validation, the evidence
check from question 3, and business rules. The rules use `Decimal` and require exact subtotal + tax =
total with no rounding tolerance. A legitimate rounding difference is therefore flagged.
Negative amounts are warnings, since they may be credit notes.

## 5. How would different layouts be handled?
Today the code has no layout-specific logic. It reads text in PyMuPDF order and lets the model find the
fields, so it depends on the model, not on templates. The ten samples cover several layouts, and the
results show the weak spots: vendor and customer get swapped on some layouts, and amounts pick up
prefixes (see [EVALUATION.md](EVALUATION.md)). Plan, not built: layout-aware reading order for tables,
and a larger sample set per layout family before trusting any score.

## 6. When is OCR needed?
A page with selectable text uses PyMuPDF only. RapidOCR runs for a page with no native text, such as a
scan or photo (`app/extraction/pdf_extractor.py`). A page with a broken partial text layer will not
trigger OCR, which is a known gap. OCR is slow and can lose spaces in names, which is why it is the
fallback and not the default.

## 7. How is accuracy measured?
`evaluation/evaluate.py` compares extracted values with `evaluation/ground_truth.json` after
normalizing them. Amounts are compared as `Decimal`. A wrong value counts as wrong, and a wrong
guess where the truth is "missing" counts as wrong. The report gives accuracy per field. Current
measured result: 58 of 90 fields (64.44%) with the local Qwen2.5-0.5B model on 10 synthetic invoices.
Sarvam was not part of this run, so its accuracy is unverified. Ten samples is a small corpus, so
the numbers show direction, not a benchmark.

## 8. How would other document types be supported?
Not built. The plan is a document-type selection step in front of the pipeline, then one schema, one
prompt and one set of validators per type (a resume needs different fields and checks than an
invoice). PDF reading, OCR, parsing and the status model can be shared. Each new type would need its own
labelled samples and accuracy report before use.
