"""
visualize.py
Presentation step.

Each fig_* function BUILDS a plotly figure and returns it - it never
writes anything. Saving is a separate concern (_save / build_all_charts),
which is what lets the CLI dump standalone HTML files while the Streamlit
app renders the exact same figures live. One definition, two consumers.

CHARTS is the registry both consumers iterate over, so adding a chart in
one place makes it show up in the HTML export AND in the web app.
"""
from pathlib import Path
from typing import Callable, NamedTuple

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from . import transform


class Chart(NamedTuple):
    """One chart: how to build it, what to call it, what it answers."""
    filename: str
    label: str
    question: str
    build: Callable[[pd.DataFrame], go.Figure]


# --------------------------------------------------------------- figures

def fig_top_companies(df: pd.DataFrame, n: int = 15) -> go.Figure:
    top = transform.top_n_by_valuation(df, n)
    return px.bar(
        top.sort_values("Valuation ($B)"),
        x="Valuation ($B)", y="Company", orientation="h",
        color="Industry",
        title=f"Top {n} Unicorns by Valuation ($B)",
    )


def fig_valuation_by_industry(df: pd.DataFrame) -> go.Figure:
    g = transform.group_by_industry(df).reset_index()
    return px.treemap(
        g, path=["Industry"], values="Total_Valuation_B",
        color="Avg_Valuation_B", color_continuous_scale="Blues",
        title="Total Unicorn Valuation by Industry ($B)",
    )


def fig_unicorns_by_country(df: pd.DataFrame, top_n: int = 15) -> go.Figure:
    g = transform.group_by_country(df).reset_index().head(top_n)
    return px.bar(
        g, x="Country", y="Unicorn_Count",
        color="Total_Valuation_B", color_continuous_scale="Viridis",
        title=f"Unicorn Count by Country (top {top_n})",
    )


def fig_growth_over_time(df: pd.DataFrame) -> go.Figure:
    g = transform.group_by_year(df).reset_index()
    return px.bar(
        g, x="Year Joined", y="New_Unicorns",
        title="New Unicorns per Year",
    )


def fig_valuation_distribution(df: pd.DataFrame) -> go.Figure:
    return px.histogram(
        df, x="Valuation ($B)", nbins=40, log_y=True,
        title="Distribution of Unicorn Valuations (log scale, note the long tail)",
    )


def fig_top_investors(df: pd.DataFrame, n: int = 15) -> go.Figure:
    g = transform.top_investors(df, n).reset_index()
    return px.bar(
        g.sort_values("Unicorn_Investments"),
        x="Unicorn_Investments", y="Investor", orientation="h",
        color="Portfolio_Valuation_B", color_continuous_scale="Purples",
        title=f"Top {n} Investors by Number of Unicorn Investments",
        labels={"Unicorn_Investments": "Number of Unicorns Backed"},
    )


def fig_valuation_tiers(df: pd.DataFrame) -> go.Figure:
    counts = df["Valuation Tier"].value_counts().sort_index()
    fig = px.pie(
        values=counts.values, names=counts.index, hole=0.45,
        title="Share of Unicorns by Valuation Tier",
    )
    fig.update_traces(textinfo="percent+label")
    return fig


def fig_investors_vs_valuation(df: pd.DataFrame) -> go.Figure:
    return px.scatter(
        df, x="Investor Count", y="Valuation ($B)",
        color="Industry", hover_name="Company",
        log_y=True, size="Valuation ($B)", size_max=25,
        title="Investor Count vs Valuation (log scale) - more backers doesn't mean higher valuation",
    )


def fig_country_industry_heatmap(df: pd.DataFrame) -> go.Figure:
    pivot = transform.country_industry_matrix(df)
    return px.imshow(
        pivot, text_auto=True, aspect="auto", color_continuous_scale="Blues",
        title="Unicorn Count: Top Countries x Top Industries",
        labels=dict(x="Industry", y="Country", color="Unicorns"),
    )


def fig_cumulative_growth(df: pd.DataFrame) -> go.Figure:
    g = transform.cumulative_growth(df).reset_index()
    fig = px.line(
        g, x="Year Joined", y="Cumulative_Unicorns", markers=True,
        title="Cumulative Number of Unicorns Over Time",
    )
    fig.update_traces(line_color="#6c5ce7")
    return fig


# -------------------------------------------------------------- registry

CHARTS: list[Chart] = [
    Chart("top_companies.html", "Top companies",
          "Who are the 15 most valuable unicorns, and what industry are they in?",
          fig_top_companies),
    Chart("valuation_by_industry.html", "Valuation by industry",
          "Which industries hold the most combined unicorn value?",
          fig_valuation_by_industry),
    Chart("unicorns_by_country.html", "Unicorns by country",
          "Which countries produce the most unicorns, and how valuable are they?",
          fig_unicorns_by_country),
    Chart("growth_over_time.html", "New unicorns per year",
          "How many new unicorns appeared each year?",
          fig_growth_over_time),
    Chart("cumulative_growth.html", "Cumulative growth",
          "How fast is the total unicorn count accelerating over time?",
          fig_cumulative_growth),
    Chart("valuation_distribution.html", "Valuation distribution",
          "What does the overall valuation spread look like?",
          fig_valuation_distribution),
    Chart("valuation_tiers.html", "Valuation tiers",
          "What share of unicorns sit just above the $1B floor vs deep into $10B+ territory?",
          fig_valuation_tiers),
    Chart("top_investors.html", "Top investors",
          "Which investors have backed the most unicorns, and what is their portfolio worth?",
          fig_top_investors),
    Chart("investors_vs_valuation.html", "Investors vs valuation",
          "Does having more investors correlate with a higher valuation?",
          fig_investors_vs_valuation),
    Chart("country_industry_heatmap.html", "Country x industry",
          "Is each industry global, or concentrated in specific countries?",
          fig_country_industry_heatmap),
]


# ----------------------------------------------------------- html export

def _save(fig: go.Figure, out_dir: str, filename: str) -> None:
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    path = Path(out_dir) / filename
    fig.write_html(str(path), include_plotlyjs="cdn")
    print(f"[viz] Wrote chart -> {path}")


def build_all_charts(df: pd.DataFrame, out_dir: str) -> None:
    """Write every registered chart to out_dir as standalone HTML."""
    for chart in CHARTS:
        _save(chart.build(df), out_dir, chart.filename)
