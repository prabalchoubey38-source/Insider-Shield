"""
data_processor.py - Loading, validating and cleaning employee activity CSV files.

The dashboard never crashes on a bad file: every problem is turned into a
readable error (file cannot be used) or warning (file used after a fix).
"""

import io

import pandas as pd

import config


# ----------------------------------------------------------------- reading
def load_csv_bytes(file_bytes):
    """
    Read raw CSV bytes into a DataFrame.
    Returns (dataframe, error_message). On failure dataframe is None.
    """
    if not file_bytes or not file_bytes.strip():
        return None, "The file is empty. Please upload a CSV file that contains data."

    last_error = None
    for encoding in ("utf-8-sig", "latin-1"):
        try:
            df = pd.read_csv(io.BytesIO(file_bytes), encoding=encoding)
            return df, None
        except pd.errors.EmptyDataError:
            return None, "The file has no columns or rows. Please upload a valid CSV file."
        except pd.errors.ParserError as err:
            return None, f"The file could not be read as a CSV table ({err})."
        except UnicodeDecodeError as err:
            last_error = err
        except Exception as err:  # any other unexpected problem
            return None, f"The file could not be read: {err}"
    return None, f"Unsupported text encoding in the file ({last_error})."


def load_sample_dataset():
    """Load the bundled synthetic dataset (creating it first if it is missing)."""
    if not config.SAMPLE_DATASET_PATH.exists():
        from generate_dataset import generate_main_dataset
        generate_main_dataset()
    df = pd.read_csv(config.SAMPLE_DATASET_PATH)
    return validate_and_clean(df)


# ----------------------------------------------------------------- helpers
def _normalise_column_names(df):
    """' Employee ID ' -> 'employee_id' so small header differences are tolerated."""
    df = df.copy()
    df.columns = [str(c).strip().lower().replace(" ", "_") for c in df.columns]
    return df


_TRUE_WORDS = {"true", "yes", "y", "1", "1.0", "t"}
_FALSE_WORDS = {"false", "no", "n", "0", "0.0", "f"}


def _to_bool_series(series):
    """Convert a column to True/False. Returns (bool_series, number_of_bad_values)."""
    result, bad = [], 0
    for value in series.tolist():
        if pd.isna(value):
            result.append(False)
            bad += 1
            continue
        text = str(value).strip().lower()
        if text in _TRUE_WORDS:
            result.append(True)
        elif text in _FALSE_WORDS:
            result.append(False)
        else:
            result.append(False)
            bad += 1
    return pd.Series(result, index=series.index, dtype=bool), bad


# ----------------------------------------------------------------- main validator
def validate_and_clean(raw_df):
    """
    Check a DataFrame and return a result dictionary:

        {"ok": True/False,
         "data": cleaned DataFrame or None,
         "errors": [...],      # reasons the file cannot be analysed
         "warnings": [...],    # problems that were fixed automatically
         "rows_in": int, "rows_out": int}
    """
    result = {"ok": False, "data": None, "errors": [], "warnings": [], "rows_in": 0, "rows_out": 0}

    if raw_df is None or raw_df.empty:
        result["errors"].append("The file contains no data rows.")
        return result

    result["rows_in"] = len(raw_df)
    if len(raw_df) > config.MAX_ROWS:
        result["errors"].append(f"The file has {len(raw_df):,} rows. The limit is {config.MAX_ROWS:,} rows.")
        return result

    df = _normalise_column_names(raw_df)

    missing = [c for c in config.REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        result["errors"].append("Required column(s) missing: " + ", ".join(missing))
        return result

    warnings = result["warnings"]

    # --- employee_id: rows without an ID cannot be analysed
    df["employee_id"] = df["employee_id"].astype("string").str.strip()
    no_id = df["employee_id"].isna() | (df["employee_id"] == "")
    if no_id.any():
        warnings.append(f"{int(no_id.sum())} row(s) removed because employee_id was blank.")
        df = df[~no_id].copy()
    if df.empty:
        result["errors"].append("No valid rows remain after removing rows without an employee_id.")
        return result

    # --- department
    df["department"] = df["department"].astype("string").str.strip()
    no_dept = df["department"].isna() | (df["department"] == "")
    if no_dept.any():
        warnings.append(f"{int(no_dept.sum())} row(s) had no department - set to 'Unknown'.")
        df.loc[no_dept, "department"] = "Unknown"

    # --- login_time
    parsed = pd.to_datetime(df["login_time"], errors="coerce", format="mixed")
    bad_time = parsed.isna()
    if bad_time.any():
        warnings.append(f"{int(bad_time.sum())} row(s) have a missing or invalid login_time "
                        "(Rule 1 cannot be checked for them; other rules still run).")
    df["login_time"] = parsed

    # --- numeric columns
    for col in config.NUMERIC_COLUMNS:
        numbers = pd.to_numeric(df[col], errors="coerce")
        invalid = numbers.isna()
        negative = numbers < 0
        if invalid.any():
            warnings.append(f"Column '{col}': {int(invalid.sum())} missing/non-numeric value(s) replaced with 0.")
        if negative.any():
            warnings.append(f"Column '{col}': {int(negative.sum())} negative value(s) replaced with 0.")
        df[col] = numbers.where(~(invalid | negative), 0).round().astype(int)

    # --- boolean columns
    for col in config.BOOLEAN_COLUMNS:
        df[col], bad = _to_bool_series(df[col])
        if bad:
            warnings.append(f"Column '{col}': {bad} missing/unrecognised value(s) treated as False.")

    # --- consistency checks (warnings only)
    illogical = df["files_downloaded"] > df["files_accessed"]
    if illogical.any():
        warnings.append(f"{int(illogical.sum())} row(s) show more files downloaded than accessed - please check the data.")
    if df.duplicated().any():
        warnings.append(f"{int(df.duplicated().sum())} fully duplicated row(s) found (kept as separate records).")

    # --- optional label column
    if "record_type" not in df.columns:
        df["record_type"] = "UPLOADED"
    df["record_type"] = df["record_type"].astype("string").fillna("UPLOADED")

    df = df.reset_index(drop=True)
    df.insert(0, "record_id", range(1, len(df) + 1))
    df["employee_id"] = df["employee_id"].astype(str)
    df["department"] = df["department"].astype(str)
    df["record_type"] = df["record_type"].astype(str)

    result.update(ok=True, data=df, rows_out=len(df))
    return result
