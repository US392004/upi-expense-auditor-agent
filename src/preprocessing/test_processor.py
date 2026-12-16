
import pandas as pd

from src.preprocessing.csv_processor import (
    detect_columns,
    standardize_transactions,
)


# Simulated bank statement with separate debit and credit columns
data = {
    "Txn ID": ["101", "102", "103", "104"],
    "Date": [
        "01-11-2026",
        "02-11-2026",
        "03-11-2026",
        "04-11-2026",
    ],
    "Particulars": [
        "Zomato",
        "Amazon",
        "Salary",
        "Uber",
    ],
    "Withdrawal": [
        "450",
        "1,299",
        "",
        "280",
    ],
    "Deposit": [
        "",
        "",
        "35,000",
        "",
    ],
    "UTR": [
        "UPI1001",
        "UPI1002",
        "UPI1003",
        "UPI1004",
    ],
}

df = pd.DataFrame(data)

print("ORIGINAL COLUMNS:")
print(list(df.columns))

# Automatic column detection
detected = detect_columns(df)

print("\nDETECTED MAPPING:")
print(detected)

# Standardize transactions
standardized = standardize_transactions(
    df,
    detected,
)

print("\nSTANDARDIZED TRANSACTIONS:")
print(standardized.to_string(index=False))

print("\nTEST COMPLETED SUCCESSFULLY!")

print("\nTOTAL DEBIT:")
print(standardized.loc[
    standardized["type"] == "DEBIT", "amount"
].sum())

print("\nTOTAL CREDIT:")
print(standardized.loc[
    standardized["type"] == "CREDIT", "amount"
].sum())
