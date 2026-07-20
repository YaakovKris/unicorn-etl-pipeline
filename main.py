#!/usr/bin/env python3
"""
Unicorn Startups ETL - Naya College Mid-Project (Python for Data Engineers)

Dataset: unicorns_till_sep_2022.csv (Kaggle - Global Unicorn Startups)
Pipeline: Extract -> Clean -> Transform -> Load (csv/json/sql) -> Visualize

Usage examples:
    python main.py all
    python main.py observe
    python main.py clean
    python main.py analyze --country India --sort valuation --top 10
    python main.py analyze --industry Fintech --min-valuation 5
    python main.py visualize
"""
import argparse
import sys
from pathlib import Path

from src import extract, clean, transform, load, visualize

BASE = Path(__file__).parent
RAW_CSV = BASE / "data" / "unicorns_till_sep_2022.csv"
OUT_DIR = BASE / "outputs"
DB_PATH = OUT_DIR / "unicorns.db"
CLEAN_CSV = OUT_DIR / "unicorns_clean.csv"
CLEAN_JSON = OUT_DIR / "unicorns_clean.json"
CHARTS_DIR = OUT_DIR / "charts"


def get_clean_df():
    """Shared helper: raw -> clean -> transformed, ready for analysis."""
    raw = extract.load_raw(str(RAW_CSV))
    df = clean.clean_data(raw)
    df = transform.add_valuation_tier(df)
    df = transform.add_investor_count(df)
    return df


def cmd_observe(_args):
    raw = extract.load_raw(str(RAW_CSV))
    extract.observe(raw)


def cmd_store_raw(_args):
    """Bonus: store the dataset in a database IN ADVANCE (before cleaning)."""
    load.load_raw_into_db(str(RAW_CSV), str(DB_PATH), table_name="unicorns_raw")


def cmd_clean(_args):
    df = get_clean_df()
    load.to_csv(df, str(CLEAN_CSV))
    load.to_json(df, str(CLEAN_JSON))
    load.to_sqlite(df, str(DB_PATH), table_name="unicorns_clean")
    print(f"\n[clean] Done. {len(df)} rows cleaned and stored (csv + json + sql).")


def cmd_analyze(args):
    df = get_clean_df()

    filtered = transform.filter_data(
        df,
        country=args.country,
        industry=args.industry,
        min_valuation=args.min_valuation,
        year_from=args.year_from,
    )

    if filtered.empty:
        print("No rows match those filters. Try loosening them.")
        return

    sort_map = {"valuation": "Valuation ($B)", "year": "Year Joined", "investors": "Investor Count"}
    sort_col = sort_map.get(args.sort, "Valuation ($B)")
    filtered = filtered.sort_values(sort_col, ascending=False)

    if args.top:
        filtered = filtered.head(args.top)

    cols = ["Company", "Country", "Industry", "Valuation ($B)", "Year Joined", "Investor Count"]
    print(f"\n{len(filtered)} matching companies (sorted by {sort_col}, desc):\n")
    print(filtered[cols].to_string(index=False))

    print("\n--- Summary of this slice ---")
    print(transform.text_summary(filtered) if len(filtered) > 1 else
          f"{filtered.iloc[0]['Company']}: ${filtered.iloc[0]['Valuation ($B)']:.1f}B, "
          f"{filtered.iloc[0]['Industry']}, {filtered.iloc[0]['Country']}")


def cmd_visualize(_args):
    df = get_clean_df()
    visualize.build_all_charts(df, str(CHARTS_DIR))
    print(f"\n[viz] All charts written to {CHARTS_DIR}")
    print("\n--- Full dataset summary ---")
    print(transform.text_summary(df))


def cmd_all(args):
    print(">>> STEP 1: OBSERVE\n")
    cmd_observe(args)
    print("\n>>> STEP 2: STORE RAW (bonus - db populated before cleaning)\n")
    cmd_store_raw(args)
    print("\n>>> STEP 3: CLEAN + STORE\n")
    cmd_clean(args)
    print("\n>>> STEP 4: VISUALIZE + SUMMARY\n")
    cmd_visualize(args)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Unicorn Startups ETL pipeline")
    sub = p.add_subparsers(dest="command", required=True)

    sub.add_parser("observe", help="Print the raw data observation report").set_defaults(func=cmd_observe)
    sub.add_parser("store-raw", help="Store raw CSV into SQLite before cleaning (bonus)").set_defaults(func=cmd_store_raw)
    sub.add_parser("clean", help="Clean data, write csv/json/sql").set_defaults(func=cmd_clean)
    sub.add_parser("visualize", help="Build plotly charts + print summary").set_defaults(func=cmd_visualize)
    sub.add_parser("all", help="Run the full pipeline end to end").set_defaults(func=cmd_all)

    a = sub.add_parser("analyze", help="Dynamic filter/sort analysis (bonus)")
    a.add_argument("--country", type=str, default=None)
    a.add_argument("--industry", type=str, default=None)
    a.add_argument("--min-valuation", type=float, default=None, dest="min_valuation")
    a.add_argument("--year-from", type=int, default=None, dest="year_from")
    a.add_argument("--sort", choices=["valuation", "year", "investors"], default="valuation")
    a.add_argument("--top", type=int, default=None)
    a.set_defaults(func=cmd_analyze)

    return p


def main():
    parser = build_parser()
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    sys.exit(main())
