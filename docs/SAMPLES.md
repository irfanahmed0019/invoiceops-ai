# Evaluation samples

Ten fictional one-page invoices in `InvoiceOpsAI_eval_pack/pdfs/`. The PDFs are committed. A checksum-verified base64 copy in `fixtures/` can rebuild them with
`python scripts/restore_eval_pdfs.py`. The tests run the restore step too, which only rewrites a file if its checksum differs.

| # | File | Layout | What it tests | Missing | Ambiguous | Scanned |
|---|---|---|---|---|---|---|
| 1 | eval_01_clean_modern.pdf | modern | Complete standard invoice | none | none | no |
| 2 | eval_02_compact.pdf | compact | Due date left out | due date | none | no |
| 3 | eval_03_missing_vendor.pdf | minimal | Vendor left out | vendor name | none | no |
| 4 | eval_04_missing_tax.pdf | boxed | Tax and due date left out | tax, due date | none | no |
| 5 | eval_05_discount_taxable_value.pdf | GST | Gross, discount and taxable value | none | none | no |
| 6 | eval_06_usd_layout.pdf | two column | USD currency, two-column layout | none | none | no |
| 7 | eval_07_ambiguous_date.pdf | ambiguous | Conflicting dates (10/11/2026 and 11/10/2026) | due date | invoice date | no |
| 8 | eval_08_multi_tax.pdf | GST | Separate CGST and SGST | none | none | no |
| 9 | eval_09_scanned_invoice.pdf | scanned | Image-only page, needs OCR | none | none | yes |
| 10 | eval_10_scanned_missing_fields.pdf | scanned | Image-only page with a missing field | due date | none | yes |

Where things are:

| What | Where |
|---|---|
| Expected values (ground truth) | `evaluation/ground_truth.json` |
| Actual model output, one file per sample | `evaluation/local_outputs/<sample>.pdf.json` |
| Aggregated score (58/90) | `evaluation/local_evaluation_report.json` |
| Old 90/90 report, unverified | `evaluation/historical_unverified_report.json` |

Expected and actual outputs are kept apart. Nothing in `local_outputs/` was replaced with ground truth.
Source for this table: the `layout` and `notes` entries in `ground_truth.json`.
