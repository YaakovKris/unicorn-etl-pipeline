"""
transform.py
Manipulation step: indexing, modification, grouping, filtering, aggregation.
"""
import pandas as pd


def add_valuation_tier(df: pd.DataFrame) -> pd.DataFrame:
    """Modification: bucket companies into valuation tiers via pd.cut."""
    df = df.copy()
    # $1B is the unicorn entry threshold (dataset floor), so it's the lower
    # bound of the first bucket, not a category of its own.
    bins = [1, 2, 5, 10, float("inf")]
    labels = ["$1-2B", "$2-5B", "$5-10B", "$10B+"]
    df["Valuation Tier"] = pd.cut(
        df["Valuation ($B)"], bins=bins, labels=labels,
        right=False, include_lowest=True,
    )
    return df


def add_investor_count(df: pd.DataFrame) -> pd.DataFrame:
    """Modification: derive a numeric column from the raw Investors text."""
    df = df.copy()
    df["Investor Count"] = df["Investors"].apply(
        lambda s: 0 if s == "Unknown" else len([x for x in s.split(",") if x.strip()])
    )
    return df


def set_company_index(df: pd.DataFrame) -> pd.DataFrame:
    """Indexing: Company as the index for lookup-style access."""
    return df.set_index("Company", drop=False)


def filter_data(
    df: pd.DataFrame,
    country: str | None = None,
    industry: str | None = None,
    min_valuation: float | None = None,
    year_from: int | None = None,
) -> pd.DataFrame:
    """Filtering: apply any combination of optional filters."""
    out = df
    if country:
        out = out[out["Country"].str.lower() == country.lower()]
    if industry:
        out = out[out["Industry"].str.lower() == industry.lower()]
    if min_valuation is not None:
        out = out[out["Valuation ($B)"] >= min_valuation]
    if year_from is not None:
        out = out[out["Year Joined"] >= year_from]
    return out


def top_n_by_valuation(df: pd.DataFrame, n: int = 10) -> pd.DataFrame:
    return df.sort_values("Valuation ($B)", ascending=False).head(n)


def group_by_country(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregation: unicorn count + total/mean valuation per country."""
    g = (
        df.groupby("Country")
        .agg(
            Unicorn_Count=("Company", "count"),
            Total_Valuation_B=("Valuation ($B)", "sum"),
            Avg_Valuation_B=("Valuation ($B)", "mean"),
        )
        .sort_values("Total_Valuation_B", ascending=False)
    )
    return g.round(2)


def group_by_industry(df: pd.DataFrame) -> pd.DataFrame:
    g = (
        df.groupby("Industry")
        .agg(
            Unicorn_Count=("Company", "count"),
            Total_Valuation_B=("Valuation ($B)", "sum"),
            Avg_Valuation_B=("Valuation ($B)", "mean"),
        )
        .sort_values("Total_Valuation_B", ascending=False)
    )
    return g.round(2)


def group_by_year(df: pd.DataFrame) -> pd.DataFrame:
    g = (
        df.dropna(subset=["Year Joined"])
        .groupby("Year Joined")
        .agg(New_Unicorns=("Company", "count"))
    )
    g.index = g.index.astype(int)
    return g


def explode_investors(df: pd.DataFrame) -> pd.DataFrame:
    """Turn the comma-separated Investors string into one row per
    (Company, Investor) pair. Rows with 'Unknown' investors are dropped -
    they carry no information for investor-level aggregation."""
    long = df[df["Investors"] != "Unknown"][
        ["Company", "Country", "Industry", "Valuation ($B)", "Investors"]
    ].copy()
    long["Investor"] = long["Investors"].str.split(",")
    long = long.explode("Investor")
    long["Investor"] = long["Investor"].str.strip()
    long = long[long["Investor"] != ""]
    return long.drop(columns=["Investors"])


def top_investors(df: pd.DataFrame, n: int = 15) -> pd.DataFrame:
    """Aggregation over the exploded investor list: who backs the most
    unicorns, and how much combined valuation sits in their portfolio."""
    long = explode_investors(df)
    g = (
        long.groupby("Investor")
        .agg(
            Unicorn_Investments=("Company", "count"),
            Portfolio_Valuation_B=("Valuation ($B)", "sum"),
        )
        .sort_values("Unicorn_Investments", ascending=False)
        .head(n)
    )
    return g.round(2)


def country_industry_matrix(df: pd.DataFrame, top_countries: int = 10, top_industries: int = 8) -> pd.DataFrame:
    """Cross-tab (pivot) of unicorn counts: top countries x top industries.
    Useful for spotting concentration, e.g. 'is Fintech dominant everywhere
    or mainly a US/UK story?'"""
    countries = df["Country"].value_counts().head(top_countries).index
    industries = df["Industry"].value_counts().head(top_industries).index
    sub = df[df["Country"].isin(countries) & df["Industry"].isin(industries)]
    pivot = pd.crosstab(sub["Country"], sub["Industry"])
    return pivot.reindex(index=countries, columns=industries, fill_value=0)


def cumulative_growth(df: pd.DataFrame) -> pd.DataFrame:
    """Running totals of unicorn count and valuation, year over year -
    shows the acceleration of unicorn creation, not just the yearly count."""
    yearly = group_by_year(df).sort_index()
    yearly["Cumulative_Unicorns"] = yearly["New_Unicorns"].cumsum()
    val_by_year = df.dropna(subset=["Year Joined"]).groupby("Year Joined")["Valuation ($B)"].sum()
    val_by_year.index = val_by_year.index.astype(int)
    yearly["Cumulative_Valuation_B"] = val_by_year.reindex(yearly.index, fill_value=0).cumsum().round(2)
    return yearly


def text_summary(df: pd.DataFrame) -> str:
    """Presentation step: a human-readable, non-technical summary."""
    if df.empty:
        return "No companies to summarize (empty selection)."
    total = len(df)
    total_val = df["Valuation ($B)"].sum()
    top = df.sort_values("Valuation ($B)", ascending=False).iloc[0]
    top_country = df["Country"].value_counts().idxmax()
    top_industry = df["Industry"].value_counts().idxmax()
    span = f"{int(df['Year Joined'].min())}-{int(df['Year Joined'].max())}"

    lines = [
        f"This dataset covers {total} companies that reached unicorn status "
        f"({span}), worth a combined ${total_val:,.1f}B.",
        f"The single most valuable unicorn is {top['Company']} at "
        f"${top['Valuation ($B)']:.1f}B ({top['Industry']}, {top['Country']}).",
        f"{top_country} produces the most unicorns of any country.",
        f"{top_industry} is the most common industry among them.",
        f"Average valuation across all companies: ${df['Valuation ($B)'].mean():.2f}B, "
        f"median: ${df['Valuation ($B)'].median():.2f}B "
        "(mean >> median means a handful of mega-valuations are pulling the average up).",
    ]
    return "\n".join(lines)
