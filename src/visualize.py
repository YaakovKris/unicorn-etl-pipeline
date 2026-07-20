"""
visualize.py
Presentation step: meaningful plotly charts, saved as standalone HTML
(so they're viewable without needing to keep Python running).
"""
from pathlib import Path
import pandas as pd
import plotly.express as px

from . import transform


def _save(fig, out_dir: str, filename: str) -> None:
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    path = Path(out_dir) / filename
    fig.write_html(str(path), include_plotlyjs="cdn")
    print(f"[viz] Wrote chart -> {path}")


def chart_top_companies(df: pd.DataFrame, out_dir: str, n: int = 15) -> None:
    top = transform.top_n_by_valuation(df, n)
    fig = px.bar(
        top.sort_values("Valuation ($B)"),
        x="Valuation ($B)", y="Company", orientation="h",
        color="Industry",
        title=f"Top {n} Unicorns by Valuation ($B)",
    )
    _save(fig, out_dir, "top_companies.html")


def chart_valuation_by_industry(df: pd.DataFrame, out_dir: str) -> None:
    g = transform.group_by_industry(df).reset_index()
    fig = px.treemap(
        g, path=["Industry"], values="Total_Valuation_B",
        color="Avg_Valuation_B", color_continuous_scale="Blues",
        title="Total Unicorn Valuation by Industry ($B)",
    )
    _save(fig, out_dir, "valuation_by_industry.html")


def chart_unicorns_by_country(df: pd.DataFrame, out_dir: str, top_n: int = 15) -> None:
    g = transform.group_by_country(df).reset_index().head(top_n)
    fig = px.bar(
        g, x="Country", y="Unicorn_Count",
        color="Total_Valuation_B", color_continuous_scale="Viridis",
        title=f"Unicorn Count by Country (top {top_n})",
    )
    _save(fig, out_dir, "unicorns_by_country.html")


def chart_growth_over_time(df: pd.DataFrame, out_dir: str) -> None:
    g = transform.group_by_year(df).reset_index()
    fig = px.bar(
        g, x="Year Joined", y="New_Unicorns",
        title="New Unicorns per Year",
    )
    _save(fig, out_dir, "growth_over_time.html")


def chart_valuation_distribution(df: pd.DataFrame, out_dir: str) -> None:
    fig = px.histogram(
        df, x="Valuation ($B)", nbins=40, log_y=True,
        title="Distribution of Unicorn Valuations (log scale, note the long tail)",
    )
    _save(fig, out_dir, "valuation_distribution.html")


def chart_top_investors(df: pd.DataFrame, out_dir: str, n: int = 15) -> None:
    g = transform.top_investors(df, n).reset_index()
    fig = px.bar(
        g.sort_values("Unicorn_Investments"),
        x="Unicorn_Investments", y="Investor", orientation="h",
        color="Portfolio_Valuation_B", color_continuous_scale="Purples",
        title=f"Top {n} Investors by Number of Unicorn Investments",
        labels={"Unicorn_Investments": "Number of Unicorns Backed"},
    )
    _save(fig, out_dir, "top_investors.html")


def chart_valuation_tiers(df: pd.DataFrame, out_dir: str) -> None:
    counts = df["Valuation Tier"].value_counts().sort_index()
    fig = px.pie(
        values=counts.values, names=counts.index, hole=0.45,
        title="Share of Unicorns by Valuation Tier",
    )
    fig.update_traces(textinfo="percent+label")
    _save(fig, out_dir, "valuation_tiers.html")


def chart_investors_vs_valuation(df: pd.DataFrame, out_dir: str) -> None:
    fig = px.scatter(
        df, x="Investor Count", y="Valuation ($B)",
        color="Industry", hover_name="Company",
        log_y=True, size="Valuation ($B)", size_max=25,
        title="Investor Count vs Valuation (log scale) - more backers doesn't mean higher valuation",
    )
    _save(fig, out_dir, "investors_vs_valuation.html")


def chart_country_industry_heatmap(df: pd.DataFrame, out_dir: str) -> None:
    pivot = transform.country_industry_matrix(df)
    fig = px.imshow(
        pivot, text_auto=True, aspect="auto", color_continuous_scale="Blues",
        title="Unicorn Count: Top Countries x Top Industries",
        labels=dict(x="Industry", y="Country", color="Unicorns"),
    )
    _save(fig, out_dir, "country_industry_heatmap.html")


def chart_cumulative_growth(df: pd.DataFrame, out_dir: str) -> None:
    g = transform.cumulative_growth(df).reset_index()
    fig = px.line(
        g, x="Year Joined", y="Cumulative_Unicorns", markers=True,
        title="Cumulative Number of Unicorns Over Time",
    )
    fig.update_traces(line_color="#6c5ce7")
    _save(fig, out_dir, "cumulative_growth.html")


def build_all_charts(df: pd.DataFrame, out_dir: str) -> None:
    chart_top_companies(df, out_dir)
    chart_valuation_by_industry(df, out_dir)
    chart_unicorns_by_country(df, out_dir)
    chart_growth_over_time(df, out_dir)
    chart_valuation_distribution(df, out_dir)
    chart_top_investors(df, out_dir)
    chart_valuation_tiers(df, out_dir)
    chart_investors_vs_valuation(df, out_dir)
    chart_country_industry_heatmap(df, out_dir)
    chart_cumulative_growth(df, out_dir)
