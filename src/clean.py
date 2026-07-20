"""
clean.py
Data Cleaning step.

Every fix here exists because of something ACTUALLY found by inspecting
this specific CSV (see extract.observe / README). Nothing is generic
boilerplate - each transformation has a reason, logged when it runs.

KNOWN ISSUE (the one that matters):
18 rows have an empty 'City' value. Because the field is truly empty
(not just missing at the end), pandas' CSV parser shifts everything one
column to the left for those rows: Industry ends up holding the City's
old neighbour's value, and Investors ends up NaN with its real content
sitting in the Industry column. Example (FTX):
    raw   -> City='Fintech', Industry='Sequoia Capital, Thoma Bravo, Softbank', Investors=NaN
    fixed -> City=NaN (unrecoverable), Industry='Fintech', Investors='Sequoia Capital, Thoma Bravo, Softbank'
The original City value is genuinely gone - it was never written to the
file - so we mark it 'Unknown' rather than guessing.
"""
import pandas as pd

# The only real Industry categories seen in the OTHER 1168 clean rows.
# Anything in the Industry column that is NOT in this list is a signature
# of the shifted-row bug.
VALID_INDUSTRIES = {
    "Artificial intelligence", "Other", "E-commerce & direct-to-consumer",
    "Fintech", "Internet software & services",
    "Supply chain, logistics, & delivery", "Data management & analytics",
    "Edtech", "Hardware", "Consumer & retail", "Health",
    "Auto & transportation", "Cybersecurity", "Mobile & telecommunications",
    "Travel", "Artificial Intelligence", "Internet",
}


def _fix_shifted_rows(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    mask = df["Industry"].astype(str).apply(lambda v: v not in VALID_INDUSTRIES)
    n = mask.sum()
    if n:
        print(f"[clean] Fixing {n} rows with shifted columns (empty City field in source)")
        # shift right: Investors <- Industry, Industry <- City, City <- Unknown
        df.loc[mask, "Investors"] = df.loc[mask, "Industry"]
        df.loc[mask, "Industry"] = df.loc[mask, "City"]
        df.loc[mask, "City"] = "Unknown"
    return df


def clean_data(df: pd.DataFrame) -> pd.DataFrame:
    """Return a cleaned copy of the raw unicorns dataframe."""
    if df.empty:
        raise ValueError("clean_data received an empty dataframe - nothing to clean")

    df = df.copy()

    # 1. Normalize column names (source has a trailing space on 'City ')
    df.columns = [c.strip() for c in df.columns]

    # 2. Fix the shifted-column bug described above
    df = _fix_shifted_rows(df)

    # 3. Valuation: "$140" or "$1,200" (string) -> 140.0 (float, billions USD).
    #    Strip the '$' and any thousands separators, then convert. Anything
    #    that still isn't numeric is a real data problem, so report it clearly
    #    instead of letting astype(float) raise a cryptic ValueError.
    raw_val = df["Valuation ($B)"].astype(str).str.replace(r"[$,]", "", regex=True)
    val = pd.to_numeric(raw_val, errors="coerce")
    bad = val.isna() & raw_val.str.strip().ne("")
    if bad.any():
        examples = df.loc[bad, "Valuation ($B)"].head(5).tolist()
        raise ValueError(
            f"{int(bad.sum())} rows have a non-numeric valuation, e.g. {examples}"
        )
    df["Valuation ($B)"] = val

    # 4. Date Joined: string -> real datetime, plus a derived Year column
    df["Date Joined"] = pd.to_datetime(df["Date Joined"], format="%m/%d/%Y", errors="coerce")
    bad_dates = df["Date Joined"].isna().sum()
    if bad_dates:
        print(f"[clean] Warning: {bad_dates} rows had unparseable dates")
    df["Year Joined"] = df["Date Joined"].dt.year

    # 5. Missing investors -> explicit 'Unknown' instead of NaN
    df["Investors"] = df["Investors"].fillna("Unknown")

    # 6. Strip stray whitespace everywhere text-based
    text_cols = ["Company", "Country", "City", "Industry", "Investors"]
    for c in text_cols:
        df[c] = df[c].astype(str).str.strip()

    # 7. Drop exact duplicate rows (there were none, but pipelines that
    #    assume "there could be duplicates next month" don't break later)
    before = len(df)
    df = df.drop_duplicates()
    if before != len(df):
        print(f"[clean] Dropped {before - len(df)} exact duplicate rows")

    # 8. Sanity checks - fail loudly rather than silently ship bad data
    assert df["Valuation ($B)"].min() > 0, "Found non-positive valuation"
    assert df["Company"].isna().sum() == 0, "Found rows with no company name"
    assert set(VALID_INDUSTRIES).issuperset(set(df["Industry"].unique())), \
        "Shifted-row fix did not fully clean the Industry column"

    df = df.reset_index(drop=True)
    return df
