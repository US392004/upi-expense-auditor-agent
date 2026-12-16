
import csv
import json
import math
import sys
import tempfile
from pathlib import Path

# Add project root to Python path
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from src.agent.tools import (
    categorize_csv,
    find_duplicates,
    monthly_burn,
)


DATASET_PATH = PROJECT_ROOT / "eval" / "dataset.json"


def check_value(name, actual, expected):
    """Compare numeric values with a small floating-point tolerance."""

    passed = math.isclose(
        float(actual),
        float(expected),
        rel_tol=1e-9,
        abs_tol=0.01,
    )

    status = "PASS" if passed else "FAIL"

    print(
        f"  [{status}] {name}: "
        f"Expected={expected}, Actual={actual}"
    )

    return passed


def check_categories(actual, expected):
    """Compare category totals."""

    passed = True

    all_categories = set(actual) | set(expected)

    for category in sorted(all_categories):
        actual_value = actual.get(category, 0)
        expected_value = expected.get(category, 0)

        result = check_value(
            f"Category - {category}",
            actual_value,
            expected_value,
        )

        passed = passed and result

    return passed


def check_monthly(actual, expected):
    """Compare monthly financial results."""

    passed = True

    if set(actual) != set(expected):
        print(
            "  [FAIL] Monthly periods do not match. "
            f"Expected={sorted(expected)}, "
            f"Actual={sorted(actual)}"
        )
        return False

    for month in sorted(expected):
        print(f"\n  Month: {month}")

        for metric in [
            "expenses",
            "income",
            "net_cash_flow",
        ]:
            result = check_value(
                f"{month} - {metric}",
                actual[month][metric],
                expected[month][metric],
            )

            passed = passed and result

    return passed


def create_csv(transactions, file_path):
    """Create a temporary standardized transaction CSV."""

    columns = [
        "transaction_id",
        "date",
        "description",
        "amount",
        "type",
        "reference",
    ]

    with open(
        file_path,
        "w",
        newline="",
        encoding="utf-8",
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=columns,
        )

        writer.writeheader()
        writer.writerows(transactions)


def evaluate_test_case(test_case):
    """Run all financial checks for one test case."""

    name = test_case["name"]
    expected = test_case["expected"]

    print("\n" + "=" * 65)
    print(f"TEST CASE: {name}")
    print(test_case["description"])
    print("=" * 65)

    with tempfile.TemporaryDirectory() as temp_dir:

        csv_path = Path(temp_dir) / "test_transactions.csv"

        create_csv(
            test_case["transactions"],
            csv_path,
        )

        # Run the actual project financial tools.
        expense_result = categorize_csv(str(csv_path))
        duplicate_result = find_duplicates(str(csv_path))
        monthly_result = monthly_burn(str(csv_path))

        results = []

        print("\nFinancial overview:")

        results.append(
            check_value(
                "Transaction count",
                len(expense_result["transactions"]),
                expected["transaction_count"],
            )
        )

        results.append(
            check_value(
                "Total expenses",
                expense_result["total_expenses"],
                expected["total_expenses"],
            )
        )

        results.append(
            check_value(
                "Total income",
                expense_result["total_income"],
                expected["total_income"],
            )
        )

        print("\nExpense categories:")

        results.append(
            check_categories(
                expense_result["category_totals"],
                expected["category_totals"],
            )
        )

        print("\nRepeated transaction detection:")

        results.append(
            check_value(
                "Duplicate count",
                duplicate_result["count"],
                expected["duplicate_count"],
            )
        )

        results.append(
            check_value(
                "Exact match rows",
                duplicate_result["exact_match_rows"],
                expected["exact_match_rows"],
            )
        )

        results.append(
            check_value(
                "Possible match rows",
                duplicate_result["possible_match_rows"],
                expected["possible_match_rows"],
            )
        )

        print("\nMonthly financial summary:")

        results.append(
            check_monthly(
                monthly_result,
                expected["monthly"],
            )
        )

        passed = sum(results)
        total = len(results)

        score = (passed / total) * 100 if total else 0

        print("\nTest case result:")
        print(f"Assertions passed: {passed}/{total}")
        print(f"Evaluation score: {score:.2f}%")

        return passed, total


def main():

    print("\nUPI & BANK STATEMENT EXPENSE AUDITOR")
    print("AUTOMATED EVALUATION")
    print("=" * 65)

    if not DATASET_PATH.exists():
        raise FileNotFoundError(
            f"Evaluation dataset not found: {DATASET_PATH}"
        )

    with open(
        DATASET_PATH,
        "r",
        encoding="utf-8",
    ) as file:
        dataset = json.load(file)

    total_passed = 0
    total_assertions = 0
    failed_cases = []

    for test_case in dataset["test_cases"]:

        try:
            passed, total = evaluate_test_case(test_case)

            total_passed += passed
            total_assertions += total

            if passed != total:
                failed_cases.append(test_case["name"])

        except Exception as error:
            failed_cases.append(test_case["name"])

            print(
                f"\n[ERROR] Test case failed: {test_case['name']}"
            )
            print(f"Reason: {error}")

    overall_score = (
        (total_passed / total_assertions) * 100
        if total_assertions
        else 0
    )

    print("\n" + "=" * 65)
    print("FINAL EVALUATION SUMMARY")
    print("=" * 65)

    print(f"Total test cases: {len(dataset['test_cases'])}")
    print(f"Passed assertions: {total_passed}")
    print(f"Total assertions: {total_assertions}")
    print(f"Overall score: {overall_score:.2f}%")

    if failed_cases:
        print("\nFailed test cases:")

        for name in failed_cases:
            print(f"- {name}")

    else:
        print("\nAll evaluation test cases passed!")

    print("=" * 65)

    if failed_cases:
        sys.exit(1)


if __name__ == "__main__":
    main()
