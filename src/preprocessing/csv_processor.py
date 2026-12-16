
import pandas as pd
import re


# --------------------------------------------------
# COLUMN ALIASES
# --------------------------------------------------

COLUMN_ALIASES = {
    "transaction_id": [
        "transaction_id",
        "transaction id",
        "txn id",
        "txn_id",
        "transaction no",
        "transaction number",
        "sr no",
        "serial no",
        "id",
    ],

    "date": [
        "date",
        "transaction date",
        "txn date",
        "value date",
        "timestamp",
    ],

    "description": [
        "description",
        "narration",
        "remarks",
        "particulars",
        "merchant",
        "details",
        "category",
        "transaction details",
    ],

    "amount": [
        "amount",
        "transaction amount",
        "value",
        "txn amount",
    ],

    "type": [
        "type",
        "dr/cr",
        "transaction type",
        "debit/credit",
        "transaction mode",
    ],

    "debit_amount": [
        "debit",
        "debit amount",
        "withdrawal",
        "withdrawals",
        "withdrawal amount",
        "dr amount",
        "dr",
    ],

    "credit_amount": [
        "credit",
        "credit amount",
        "deposit",
        "deposits",
        "deposit amount",
        "cr amount",
        "cr",
    ],

    "reference": [
        "reference",
        "reference no",
        "reference number",
        "utr",
        "utr number",
        "upi ref",
        "rrn",
        "ref no",
        "refno",
        "reference id",
    ],
}


# --------------------------------------------------
# NORMALIZE COLUMN NAMES
# --------------------------------------------------

def normalize_column_name(name):
    """
    Normalize column names for matching.

    Example:
    Transaction_Date -> transaction date
    UTR-Number -> utr number
    """

    name = str(name).strip().lower()

    name = name.replace("_", " ")
    name = name.replace("-", " ")

    name = re.sub(r"\s+", " ", name)

    return name


# --------------------------------------------------
# AUTOMATIC COLUMN DETECTION
# --------------------------------------------------

def detect_columns(df):
    """
    Automatically detect standard transaction columns.

    Returns:
        {
            "date": "Date",
            "description": "Category",
            "debit_amount": "Withdrawal",
            ...
        }
    """

    detected_mapping = {}

    normalized_columns = {
        normalize_column_name(column): column
        for column in df.columns
    }

    for standard_name, aliases in COLUMN_ALIASES.items():

        for alias in aliases:

            normalized_alias = normalize_column_name(alias)

            if normalized_alias in normalized_columns:

                detected_mapping[standard_name] = (
                    normalized_columns[normalized_alias]
                )

                break

    return detected_mapping


# --------------------------------------------------
# CLEAN AMOUNT VALUES
# --------------------------------------------------

def clean_amount(value):
    """
    Convert currency-formatted values into numbers.

    Examples:
        '1,299' -> 1299.0
        '₹450' -> 450.0
        'Rs. 500' -> 500.0
        '' -> 0.0
    """

    if pd.isna(value):
        return 0.0

    value = str(value).strip()

    if value == "":
        return 0.0

    value = value.replace(",", "")
    value = value.replace("₹", "")
    value = value.replace("Rs.", "")
    value = value.replace("Rs", "")
    value = value.replace(" ", "")

    value = value.replace("(", "-").replace(")", "")

    try:
        return float(value)

    except ValueError:
        raise ValueError(
            f"Invalid transaction amount: {value}"
        )


# --------------------------------------------------
# CLEAN TRANSACTION TYPE
# --------------------------------------------------

def normalize_transaction_type(value):
    """
    Convert different debit/credit labels into
    standard DEBIT or CREDIT values.
    """

    if pd.isna(value):
        raise ValueError("Transaction type is missing.")

    value = str(value).strip().upper()

    debit_values = [
        "DR",
        "DEBIT",
        "WITHDRAWAL",
        "WITHDRAW",
        "WITHDRAWN",
        "PAYMENT",
    ]

    credit_values = [
        "CR",
        "CREDIT",
        "DEPOSIT",
        "DEPOSITED",
        "RECEIVED",
    ]

    if value in debit_values:
        return "DEBIT"

    if value in credit_values:
        return "CREDIT"

    raise ValueError(
        f"Unknown transaction type: {value}. "
        "Expected Debit/Dr or Credit/Cr."
    )


# --------------------------------------------------
# PARSE TRANSACTION DATES
# --------------------------------------------------

def parse_transaction_dates(date_series):
    """
    Parse common bank statement date formats.

    Supports examples:
        01-11-2026
        2026-11-01
        01/11/2026
        1/1/2023
        2026/11/01
        dates containing timestamps
    """

    date_values = date_series.astype("string").str.strip()

    # Use mixed format when supported by pandas.
    try:

        parsed_dates = pd.to_datetime(
            date_values,
            format="mixed",
            dayfirst=True,
            errors="coerce",
        )

    except (TypeError, ValueError):

        # Compatibility fallback for older pandas versions.
        parsed_dates = pd.to_datetime(
            date_values,
            dayfirst=True,
            errors="coerce",
        )

    return parsed_dates


# --------------------------------------------------
# STANDARDIZE TRANSACTIONS
# --------------------------------------------------

def standardize_transactions(df, column_mapping):
    """
    Convert uploaded bank/UPI statement data into
    the standard transaction format.

    Supported formats:

    1. Single amount + transaction type

       amount | type
       450    | DEBIT
       35000  | CREDIT

    2. Separate debit and credit columns

       Withdrawal | Deposit
       450        | 0
       0          | 35000

    Standard output:

       transaction_id
       date
       description
       amount
       type
       reference
    """

    if df is None or df.empty:
        raise ValueError("Uploaded CSV contains no transactions.")

    # Remove rows that are completely empty.
    df = df.dropna(how="all").copy()

    # Check required mappings.
    required_fields = [
        "date",
        "description",
    ]

    for field in required_fields:

        if not column_mapping.get(field):
            raise ValueError(
                f"Please map the required '{field}' column."
            )

        if column_mapping[field] not in df.columns:
            raise ValueError(
                f"Selected column '{column_mapping[field]}' "
                f"for '{field}' does not exist."
            )

    # Create initial standardized DataFrame.
    standardized = pd.DataFrame(index=df.index)

    # Transaction ID
    transaction_id_col = column_mapping.get("transaction_id")

    if transaction_id_col:

        standardized["transaction_id"] = (
            df[transaction_id_col].astype("string").str.strip()
        )

        missing_ids = (
            standardized["transaction_id"].isna()
            | standardized["transaction_id"].eq("")
        )

        standardized.loc[
            missing_ids,
            "transaction_id"
        ] = [
            f"TXN{i:04d}"
            for i in range(1, missing_ids.sum() + 1)
        ]

    else:

        standardized["transaction_id"] = [
            f"TXN{i:04d}"
            for i in range(1, len(df) + 1)
        ]

    # Date
    standardized["date"] = parse_transaction_dates(
        df[column_mapping["date"]]
    )

    # Description
    standardized["description"] = (
        df[column_mapping["description"]]
        .fillna("Unknown")
        .astype(str)
        .str.strip()
    )

    # Reference
    reference_col = column_mapping.get("reference")

    if reference_col:

        standardized["reference"] = (
            df[reference_col]
            .fillna("")
            .astype(str)
            .str.strip()
        )

    else:

        standardized["reference"] = ""

    # --------------------------------------------------
    # FORMAT 1: SINGLE AMOUNT + TYPE
    # --------------------------------------------------

    amount_col = column_mapping.get("amount")
    type_col = column_mapping.get("type")

    # --------------------------------------------------
    # FORMAT 2: SEPARATE DEBIT + CREDIT
    # --------------------------------------------------

    debit_col = column_mapping.get("debit_amount")
    credit_col = column_mapping.get("credit_amount")

    if amount_col and type_col:

        standardized["amount"] = (
            df[amount_col].apply(clean_amount)
        )

        standardized["type"] = (
            df[type_col].apply(normalize_transaction_type)
        )

    elif debit_col and credit_col:

        debit_values = df[debit_col].apply(clean_amount)
        credit_values = df[credit_col].apply(clean_amount)

        # Negative amounts need explicit handling.
        if (debit_values < 0).any() or (credit_values < 0).any():
            raise ValueError(
                "Negative values found in Debit/Credit columns. "
                "Please check the original statement."
            )

        # A row should not contain both debit and credit values.
        both_present = (
            (debit_values > 0)
            & (credit_values > 0)
        )

        if both_present.any():

            raise ValueError(
                "Some rows contain both Withdrawal and Deposit "
                "amounts. Please check these rows in your CSV."
            )

        standardized["amount"] = debit_values.where(
            debit_values > 0,
            credit_values
        )

        standardized["type"] = debit_values.apply(
            lambda value: "DEBIT" if value > 0 else "CREDIT"
        )

    else:

        raise ValueError(
            "Invalid transaction mapping. Select either "
            "Amount + Type or Debit + Credit columns."
        )

    # --------------------------------------------------
    # VALIDATION
    # --------------------------------------------------

    # Remove rows that have no transaction information.
    empty_transactions = (
        standardized["date"].isna()
        & standardized["description"].eq("Unknown")
        & standardized["amount"].eq(0)
    )

    standardized = standardized.loc[
        ~empty_transactions
    ].copy()

    if standardized.empty:
        raise ValueError("No valid transaction rows were found.")

    # Check invalid dates.
    invalid_dates = standardized["date"].isna()

    if invalid_dates.any():

        invalid_values = df.loc[
            standardized.index[invalid_dates],
            column_mapping["date"]
        ].head(5).tolist()

        raise ValueError(
            "Some transaction dates are invalid. "
            f"Problematic values: {invalid_values}"
        )

    # Check amounts.
    if standardized["amount"].isna().any():
        raise ValueError("Some transaction amounts are missing.")

    if (standardized["amount"] < 0).any():
        raise ValueError("Negative transaction amounts are not supported.")

    # Format dates consistently.
    standardized["date"] = standardized["date"].dt.strftime(
        "%Y-%m-%d"
    )

    # Ensure standard column order.
    standardized = standardized[
        [
            "transaction_id",
            "date",
            "description",
            "amount",
            "type",
            "reference",
        ]
    ]

    standardized = standardized.reset_index(drop=True)

    return standardized
