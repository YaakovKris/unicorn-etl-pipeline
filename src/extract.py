"""
extract.py
Data Observation & Verification step.

Responsible ONLY for reading the raw file and reporting what's actually
in it before anyone touches it. No cleaning happens here on purpose -
you need to see the dirty data first to know what cleaning is even needed.
"""
from pathlib import Path
import pandas as pd


def load_raw(csv_path: str) -> pd.DataFrame:
    """Load the raw unicorns CSV exactly as-is."""
    path = Path(csv_path)
    if not path.exists():
        raise FileNotFoundError(f"Raw data file not found: {csv_path}")

    df = pd.read_csv(path)
    return df


def observe(df: pd.DataFrame) -> None:
    """Print a data-observation report: shape, dtypes, nulls, samples.

    This is the 'Data Observation & Verification' step from the brief.
    Nothing here mutates df - it's read-only inspection.
    """
    print("=" * 70)
    print("DATA OBSERVATION REPORT")
    print("=" * 70)
    print(f"Shape: {df.shape[0]} rows x {df.shape[1]} columns\n")

    print("Columns and dtypes:")
    print(df.dtypes.to_string())
    print()

    print("Null counts per column:")
    print(df.isna().sum().to_string())
    print()

    dupes = df.duplicated().sum()
    print(f"Fully duplicated rows: {dupes}")

    dupe_companies = df["Company"].duplicated().sum() if "Company" in df.columns else "N/A"
    print(f"Duplicate company names: {dupe_companies}")
    print()

    print("Sample rows:")
    print(df.head(3).to_string())
    print("=" * 70)
