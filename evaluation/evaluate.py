import json
from decimal import Decimal, InvalidOperation
from pathlib import Path

from app.services.document_processor import process_document


BASE_DIR = Path(__file__).resolve().parent.parent
PDF_DIR = BASE_DIR / "InvoiceOpsAI_eval_pack" / "pdfs"
GROUND_TRUTH = BASE_DIR / "evaluation" / "ground_truth.json"

FIELDS = [
    "invoice_number",
    "invoice_date",
    "vendor_name",
    "customer_name",
    "subtotal",
    "tax",
    "total",
    "currency",
    "due_date",
]


def normalize(value):
    if value is None:
        return None

    try:
        return Decimal(str(value)).normalize()
    except InvalidOperation:
        return str(value).strip().casefold()


def compare_field(actual, expected):
    return (
        actual.get("status") == expected.get("status")
        and normalize(actual.get("value"))
        == normalize(expected.get("value"))
    )


def main():
    with open(GROUND_TRUTH, encoding="utf-8") as file:
        ground_truth = json.load(file)

    total_fields = 0
    correct_fields = 0
    results = []

    for filename, expected_data in ground_truth.items():
        print(f"\nProcessing: {filename}")

        try:
            result = process_document(PDF_DIR / filename)
            if result["total_invoices"] != 1:
                raise ValueError(
                    f"Expected 1 invoice, found {result['total_invoices']}"
                )

            actual_data = result["invoices"][0]["invoice_data"]
            

            document_correct = 0
            
            for field in FIELDS:
                expected = expected_data[field]
                actual = actual_data[field]

                correct = compare_field(actual, expected)

                total_fields += 1
                correct_fields += int(correct)
                document_correct += int(correct)

                status = "PASS" if correct else "FAIL"

                print(
                    f"  {field:16} "
                    f"{status:5} "
                    f"Expected: {expected['value']} "
                    f"| Actual: {actual['value']}"
                )

            results.append({
                "filename": filename,
                "correct_fields": document_correct,
                "total_fields": len(FIELDS),
            })

        except Exception as error:
            print(f"  ERROR: {error}")

            total_fields += len(FIELDS)

            results.append({
                "filename": filename,
                "error": str(error),
                "correct_fields": 0,
                "total_fields": len(FIELDS),
            })

    accuracy = (
        correct_fields / total_fields * 100
        if total_fields else 0
    )

    report = {
        "total_documents": len(ground_truth),
        "total_fields": total_fields,
        "correct_fields": correct_fields,
        "incorrect_fields": total_fields - correct_fields,
        "accuracy_percentage": round(accuracy, 2),
        "documents": results,
    }

    output = BASE_DIR / "evaluation" / "evaluation_report.json"

    with open(output, "w", encoding="utf-8") as file:
        json.dump(report, file, indent=4, ensure_ascii=False)

    print("\n========== EVALUATION SUMMARY ==========")
    print(f"Documents: {len(ground_truth)}")
    print(f"Correct fields: {correct_fields}/{total_fields}")
    print(f"Accuracy: {accuracy:.2f}%")
    print(f"Report saved: {output}")


if __name__ == "__main__":
    main()
