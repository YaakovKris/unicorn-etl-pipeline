"""
load.py
Storage step: write results out as CSV, JSON, and SQL (SQLite).
"""
import sqlite3
from pathlib import Path
import pandas as pd


def to_csv(df: pd.DataFrame, path: str) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False)
    print(f"[load] Wrote CSV  -> {path}")


def to_json(df: pd.DataFrame, path: str) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    df.to_json(path, orient="records", indent=2, date_format="iso")
    print(f"[load] Wrote JSON -> {path}")


def to_sqlite(df: pd.DataFrame, db_path: str, table_name: str) -> None:
    """Write df to a table in a SQLite database, replacing it if it exists."""
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(db_path)
    try:
        df.to_sql(table_name, con, if_exists="replace", index=False)
        print(f"[load] Wrote SQL  -> {db_path} (table: {table_name}, {len(df)} rows)")
    finally:
        con.close()


def load_raw_into_db(csv_path: str, db_path: str, table_name: str = "unicorns_raw") -> None:
    """Bonus requirement: store the dataset in a database IN ADVANCE,
    i.e. before any cleaning happens - raw, as-is, warts and all."""
    df = pd.read_csv(csv_path)
    to_sqlite(df, db_path, table_name)


def read_sql(db_path: str, table_name: str) -> pd.DataFrame:
    con = sqlite3.connect(db_path)
    try:
        return pd.read_sql(f"SELECT * FROM {table_name}", con)
    finally:
        con.close()
