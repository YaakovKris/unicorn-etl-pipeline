"""
streamlit_app.py
Web front-end for the Unicorn Startups ETL pipeline.

This is a VIEW over the existing pipeline, not a second implementation:
it calls the same src/ modules the CLI calls, so a fix in clean.py or a
new chart in visualize.CHARTS shows up here automatically.

Run locally:   streamlit run streamlit_app.py
"""
from pathlib import Path

import pandas as pd
import streamlit as st

from src import clean, extract, transform, visualize

BASE = Path(__file__).parent
RAW_CSV = BASE / "data" / "unicorns_till_sep_2022.csv"

st.set_page_config(
    page_title="Unicorn Startups ETL",
    page_icon="🦄",
    layout="wide",
    initial_sidebar_state="expanded",
)


# --------------------------------------------------------------- loading

@st.cache_data(show_spinner="Reading the raw CSV...")
def load_raw() -> pd.DataFrame:
    """The untouched source file - used by the Data quality tab."""
    return extract.load_raw(str(RAW_CSV))


@st.cache_data(show_spinner="Running the pipeline...")
def load_clean() -> pd.DataFrame:
    """extract -> clean -> transform, i.e. exactly main.get_clean_df()."""
    df = clean.clean_data(extract.load_raw(str(RAW_CSV)))
    df = transform.add_valuation_tier(df)
    df = transform.add_investor_count(df)
    return df


try:
    raw_df = load_raw()
    df = load_clean()
except FileNotFoundError:
    st.error(f"Raw data file not found: `{RAW_CSV}`. "
             "It ships with the repository - check that `data/` was deployed.")
    st.stop()
except (ValueError, AssertionError) as exc:
    # clean_data fails loudly on purpose; surface that instead of a stack trace
    st.error(f"The cleaning step rejected this data: {exc}")
    st.stop()


# --------------------------------------------------------------- sidebar

st.sidebar.title("🦄 Filters")
st.sidebar.caption("Every chart and number on the right reflects this selection.")

countries = sorted(df["Country"].unique())
industries = sorted(df["Industry"].unique())
year_min, year_max = int(df["Year Joined"].min()), int(df["Year Joined"].max())
val_max = float(df["Valuation ($B)"].max())

sel_countries = st.sidebar.multiselect("Country", countries, placeholder="All countries")
sel_industries = st.sidebar.multiselect("Industry", industries, placeholder="All industries")
sel_years = st.sidebar.slider("Year joined", year_min, year_max, (year_min, year_max))
min_val = st.sidebar.slider("Minimum valuation ($B)", 1.0, val_max, 1.0, step=0.5)

filtered = transform.filter_data(
    df,
    country=sel_countries or None,
    industry=sel_industries or None,
    min_valuation=min_val if min_val > 1.0 else None,
    year_from=sel_years[0],
    year_to=sel_years[1],
)

st.sidebar.divider()
st.sidebar.metric("Companies in selection", f"{len(filtered):,}", f"{len(filtered) - len(df):,}")
st.sidebar.caption(
    f"Source: Kaggle *Global Unicorn Startups*, {len(df):,} companies "
    "valued at $1B+ as of Sep 2022."
)


# ---------------------------------------------------------------- header

st.title("Unicorn Startups ETL")
st.markdown(
    "An end-to-end pipeline over the Global Unicorn Startups dataset: "
    "**extract → clean → transform → load → visualize**. "
    "This app is a live view over the same `src/` modules the CLI runs — "
    "see the **Data quality** tab for what cleaning actually had to fix."
)

if filtered.empty:
    st.warning("No companies match these filters. Loosen them in the sidebar.")
    st.stop()

c1, c2, c3, c4 = st.columns(4)
c1.metric("Companies", f"{len(filtered):,}")
c2.metric("Combined valuation", f"${filtered['Valuation ($B)'].sum():,.0f}B")
c3.metric("Median valuation", f"${filtered['Valuation ($B)'].median():.2f}B")
c4.metric("Top country", filtered["Country"].value_counts().idxmax())

st.caption(
    f"Mean valuation is ${filtered['Valuation ($B)'].mean():.2f}B against a median of "
    f"${filtered['Valuation ($B)'].median():.2f}B — the gap is the point: a handful of "
    "mega-valuations drag the average away from what a typical unicorn looks like, "
    "which is why the median is the honest headline number."
)

tab_charts, tab_data, tab_quality, tab_about = st.tabs(
    ["📊 Charts", "🔎 Data", "🧹 Data quality", "ℹ️ About"]
)


# ----------------------------------------------------------------- charts

with tab_charts:
    st.subheader("Summary")
    st.markdown(transform.text_summary(filtered).replace("\n", "\n\n"))
    st.divider()

    # Rendered from visualize.CHARTS, the same registry the CLI exports to
    # HTML - adding a chart there adds it here with no changes in this file.
    labels = [c.label for c in visualize.CHARTS]
    chosen = st.selectbox("Chart", labels, index=0)
    chart = visualize.CHARTS[labels.index(chosen)]

    st.caption(chart.question)
    try:
        st.plotly_chart(chart.build(filtered), width="stretch")
    except (ValueError, IndexError, KeyError) as exc:
        # Some charts need more than a handful of rows (the heatmap needs
        # several countries, the investor chart needs known investors).
        st.info(
            f"This chart can't be drawn for the current selection ({len(filtered)} "
            f"companies): {exc}. Widen the filters and it will come back."
        )

    with st.expander("Show every chart at once"):
        for c in visualize.CHARTS:
            try:
                st.plotly_chart(c.build(filtered), width="stretch",
                                key=f"all_{c.filename}")
            except (ValueError, IndexError, KeyError):
                st.caption(f"*{c.label}: not enough data in this selection.*")


# ------------------------------------------------------------------ data

with tab_data:
    st.subheader("Cleaned data")
    cols = ["Company", "Country", "City", "Industry", "Valuation ($B)",
            "Year Joined", "Valuation Tier", "Investor Count", "Investors"]
    sort_col = st.selectbox("Sort by", ["Valuation ($B)", "Year Joined", "Investor Count", "Company"])
    view = filtered[cols].sort_values(sort_col, ascending=sort_col == "Company")

    st.dataframe(view, width="stretch", hide_index=True)
    st.download_button(
        "Download this selection as CSV",
        view.to_csv(index=False).encode("utf-8"),
        file_name="unicorns_selection.csv",
        mime="text/csv",
    )

    st.divider()
    st.subheader("Aggregations")
    left, right = st.columns(2)
    with left:
        st.caption("By country")
        st.dataframe(transform.group_by_country(filtered), width="stretch")
    with right:
        st.caption("By industry")
        st.dataframe(transform.group_by_industry(filtered), width="stretch")


# ---------------------------------------------------------- data quality

with tab_quality:
    st.subheader("What the raw file actually looked like")
    st.markdown(
        "The cleaning step in this project is not boilerplate — every rule "
        "exists because of a defect found by inspecting *this* CSV."
    )

    q1, q2, q3 = st.columns(3)
    q1.metric("Raw rows", f"{len(raw_df):,}")
    q2.metric("Rows with nulls", f"{int(raw_df.isna().any(axis=1).sum()):,}")
    q3.metric("Fully duplicated rows", f"{int(raw_df.duplicated().sum()):,}")

    st.caption("Null counts per column, straight from the raw file:")
    nulls = raw_df.isna().sum().rename("Nulls").to_frame()
    nulls["Dtype"] = raw_df.dtypes.astype(str)
    st.dataframe(nulls, width="stretch")

    st.divider()
    st.subheader("The column-shift bug")

    shifted = raw_df[~raw_df["Industry"].isin(clean.VALID_INDUSTRIES)]
    null_investors = int(raw_df["Investors"].isna().sum())

    st.markdown(
        f"`Investors` is null in **{null_investors}** rows — but that null is "
        f"a symptom, not the disease. In **{len(shifted)}** of them the `City` "
        "field is empty in the source file, and because the value is *empty* "
        "rather than missing from the end of the line, pandas shifts the rest "
        "of the row one column left: the industry lands in `City`, the "
        "investors land in `Industry`, and `Investors` falls off the end.\n\n"
        "They are detected by testing `Industry` against the set of categories "
        f"seen in the other {len(raw_df) - len(shifted):,} rows — a row whose "
        "industry is a company name or an investor list cannot be genuine.\n\n"
        f"The remaining **{null_investors - len(shifted)}** row is not broken "
        "at all: its columns line up correctly and the investor field is "
        "simply empty, so it is left alone and becomes `\"Unknown\"`."
    )

    show_cols = [c for c in raw_df.columns if c.strip() in
                 {"Company", "City", "Industry", "Investors"}]

    st.caption(f"**Before** — the {len(shifted)} shifted rows as pandas read them:")
    st.dataframe(shifted[show_cols], width="stretch", hide_index=True)

    st.caption("**After** — the same companies once the row is re-aligned:")
    fixed = df[df["Company"].isin(shifted["Company"])]
    st.dataframe(fixed[["Company", "City", "Industry", "Investors"]],
                 width="stretch", hide_index=True)

    st.info(
        "The original `City` value is unrecoverable — it was never written to "
        'the file — so it is marked `"Unknown"` rather than guessed.'
    )

    st.divider()
    st.subheader("Every cleaning rule, and why")
    st.markdown(
        "- **Column names** — the source header is `\"City\\xa0\"`, ending in a "
        "non-breaking space, so a plain `df[\"City\"]` lookup raises `KeyError`.\n"
        "- **Shifted rows** — re-aligned as shown above.\n"
        "- **`Valuation ($B)`** — `\"$1,200\"` (text) → `1200.0` (float). "
        "Anything still non-numeric raises instead of silently becoming `NaN`.\n"
        "- **`Date Joined`** — text → `datetime`, plus a derived `Year Joined`.\n"
        "- **Missing investors** — `NaN` → `\"Unknown\"`, so `Investor Count` "
        "can distinguish *no data* from *zero investors*.\n"
        "- **Whitespace and duplicates** — stripped and dropped.\n"
        "- **Assertions** — no non-positive valuation, no nameless company, no "
        "unrecognized industry. The pipeline fails loudly rather than shipping "
        "bad data downstream."
    )


# ----------------------------------------------------------------- about

with tab_about:
    st.subheader("How this is built")
    st.markdown(
        "```\n"
        "data/unicorns_till_sep_2022.csv\n"
        "        |\n"
        "  src/extract.py     read + observe, no mutation\n"
        "  src/clean.py       fix defects, assert invariants\n"
        "  src/transform.py   tiers, investor counts, filters, aggregations\n"
        "        |\n"
        "  src/load.py        -> csv / json / sqlite\n"
        "  src/visualize.py   -> 10 plotly figures\n"
        "        |\n"
        "  main.py            CLI          streamlit_app.py   this page\n"
        "```"
    )
    st.markdown(
        "Both front-ends call the same modules. The CLI writes the figures to "
        "standalone HTML; this app renders them live from the same "
        "`visualize.CHARTS` registry, so the two can never drift apart."
    )

    arch = BASE / "docs" / "architecture.png"
    if arch.exists():
        st.image(str(arch), caption="Full architecture diagram")

    st.markdown(
        "**CLI equivalents**\n"
        "```bash\n"
        "python main.py observe     # raw data report\n"
        "python main.py store-raw   # archive raw CSV in SQLite, pre-clean\n"
        "python main.py clean       # clean + write csv/json/sql\n"
        "python main.py visualize   # write the 10 charts as HTML\n"
        "python main.py all         # everything above, in order\n"
        "python main.py analyze --country India --sort valuation --top 10\n"
        "```"
    )
    st.caption(
        "Naya College mid-project — Python for Data Engineers. "
        "Valuations are point-in-time as of the Sep 2022 snapshot, not current "
        "market caps."
    )
