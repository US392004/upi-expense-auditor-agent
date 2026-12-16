
from pathlib import Path

from src.agent.tools import (
    categorize_csv,
    find_duplicates,
    monthly_burn,
)

DATA_FILE = (
    Path(__file__).resolve().parents[1]
    / "data"
    / "sample_transactions.csv"
)


def main():
    print("\n===== EXPENSE CATEGORIZATION =====")
    result = categorize_csv(DATA_FILE)

    print("Total expenses:", result["total_expenses"])
    print("Total income:", result["total_income"])
    print("Category totals:", result["category_totals"])

    print("\n===== DUPLICATE DETECTION =====")
    duplicates = find_duplicates(DATA_FILE)
    print("Potential duplicates:", duplicates["possible_duplicate_count"])

    print("\n===== MONTHLY BURN =====")
    print(monthly_burn(DATA_FILE))


if __name__ == "__main__":
    main()
