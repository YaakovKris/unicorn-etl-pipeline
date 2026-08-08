# Unicorn Startups ETL — Naya College Mid-Project

## What this is
An end-to-end ETL pipeline over the **Global Unicorn Startups** dataset
(1,186 private companies valued at $1B+, tracked up to Sep 2022).
Source columns: `Company, Valuation ($B), Date Joined, Country, City,
Industry, Investors`.

## Why this dataset creates value
It's a ready-made answer to three questions any VC/founder/analyst
actually asks: *where* are unicorns being built (country), *what*
they're building (industry), and *how fast* the phenomenon is growing
(unicorns/year). The pipeline turns raw text into those three answers,
reproducibly, plus a queryable database instead of a static CSV.

## Interactive app

The pipeline has two front-ends over the **same** `src/` modules — a CLI
and a Streamlit app:

```bash
pip install -r requirements.txt
streamlit run streamlit_app.py
```

The app filters the dataset live (country / industry / year / valuation),
renders the same 10 Plotly figures the CLI exports to HTML, and has a
**Data quality** tab that shows the raw broken rows next to their cleaned
versions — the part of this project that actually required engineering.

It reads `data/unicorns_till_sep_2022.csv` directly and needs no database,
so it deploys to [Streamlit Community Cloud](https://share.streamlit.io)
as-is: point it at this repo, main file `streamlit_app.py`.

## Architecture

![Architecture of the Unicorn Startups ETL pipeline](docs/architecture.png)

The diagram is generated from `docs/architecture_diagram.py` (matplotlib
only, no graphviz) — edit that script and re-run it to update the image:

```bash
python docs/architecture_diagram.py     # -> docs/architecture.png
```

## Pipeline stages (`main.py` orchestrates all of these)

1. **Extract** (`src/extract.py`) — reads the raw CSV, no mutation.
   `observe()` prints shape / dtypes / null counts / duplicates so
   cleaning decisions are based on evidence, not assumption.

2. **Clean** (`src/clean.py`) — this is the step that actually mattered:
   - **Found a real bug**: 18 rows have an empty `City` field. Because
     it's genuinely empty (not just missing from the end of the line),
     pandas' parser shifts `Industry` and `Investors` one column to the
     left for those rows — e.g. FTX's row had `City="Fintech"`,
     `Industry="Sequoia Capital, Thoma Bravo, Softbank"`,
     `Investors=NaN`. 17 of the 18 are this exact shift bug and get
     auto-corrected by comparing `Industry` against the known set of
     valid industry categories. The 1 remaining is a genuinely missing
     investor field, left as `"Unknown"`.
   - `Valuation ($B)`: `"$140"` (string) → `140.0` (float).
   - `Date Joined`: string → `datetime`, plus derived `Year Joined`.
   - Whitespace stripped from all text columns; column names normalized
     — the source header is `"City\xa0"`, ending in a **non-breaking
     space**, so an unnormalized `df["City"]` raises `KeyError`.
   - Assertions at the end fail loudly if anything looks wrong
     (non-positive valuation, missing company name, unrecognized
     industry) instead of silently shipping bad data downstream.

3. **Transform** (`src/transform.py`) — manipulation layer:
   - Indexing: `set_company_index()`
   - Modification: `Valuation Tier` bucket (`pd.cut`), `Investor Count`
     derived from the raw investor string
   - Filtering: by country / industry / min valuation / year
   - Aggregation: group-by country, industry, and year with count +
     sum + mean valuation
   - `text_summary()` — plain-English summary of any slice of the data

4. **Load** (`src/load.py`) — storage in three formats:
   - CSV and JSON (`outputs/unicorns_clean.*`)
   - SQLite (`outputs/unicorns.db`) — **raw data is stored in the DB
     before cleaning** (`unicorns_raw` table) as its own step, then the
     cleaned version again as `unicorns_clean`, so you can always query
     what changed.

5. **Visualize** (`src/visualize.py`) — 10 interactive Plotly charts.
   Each `fig_*` function only *builds* a figure; saving is separate, and
   the `CHARTS` registry is what both front-ends iterate over — so the
   CLI writes them to standalone HTML in `outputs/charts/` while the
   Streamlit app renders the identical figures live, with no second copy
   of the chart definitions. Each one answers a specific question, not
   just "here's a chart of column X":

   | Chart file | Question it answers |
   |---|---|
   | `top_companies.html` | Who are the 15 most valuable unicorns, and what industry are they in? |
   | `valuation_by_industry.html` (treemap) | Which industries hold the most combined unicorn value? |
   | `unicorns_by_country.html` | Which countries produce the most unicorns, and how valuable are they? |
   | `growth_over_time.html` | How many new unicorns appeared each year? |
   | `cumulative_growth.html` | How fast is the *total* unicorn count accelerating over time? |
   | `valuation_distribution.html` | What does the overall valuation spread look like? (log scale — see Findings below) |
   | `valuation_tiers.html` (donut) | What share of unicorns sit just above the $1B floor ($1-2B) vs. deep into mega-valuation territory ($10B+)? |
   | `top_investors.html` | Which investors have backed the most unicorns, and what's their combined portfolio worth? |
   | `investors_vs_valuation.html` (scatter) | Does having more investors correlate with a higher valuation? |
   | `country_industry_heatmap.html` | Is each industry global, or concentrated in specific countries? |

## Key findings (from this run of the pipeline)
- **1,186 companies**, combined valuation **$3,856B**, spanning 2007-2022.
- Valuation distribution is heavily right-skewed: mean ($3.25B) is more
  than double the median ($1.60B) — a small number of mega-unicorns
  (ByteDance $140B, SpaceX $127B, SHEIN $100B) pull the average far
  above what a "typical" unicorn looks like. **Use median, not mean,
  when describing a "typical" unicorn.**
- The United States dominates both unicorn count and Fintech is the
  single largest industry by company count.
- More investors per deal does **not** reliably predict a higher
  valuation (see the scatter chart) — most companies cluster around
  2-3 investors regardless of valuation tier, so investor count alone
  is a weak predictor.
- Country-industry concentration is real: e.g. Fintech shows up
  strongly across almost every major country in the heatmap, while
  some industries are much more geographically concentrated — check
  `country_industry_heatmap.html` directly, since which industries
  concentrate where shifts depending on how many top-N countries/
  industries you include.

## CLI usage
```bash
pip install -r requirements.txt

python main.py observe                     # raw data report
python main.py store-raw                   # bonus: DB populated pre-clean
python main.py clean                       # clean + write csv/json/sql
python main.py visualize                   # charts + full summary
python main.py all                         # run everything above, in order

# bonus: dynamic filter/sort CLI
python main.py analyze --country India --sort valuation --top 10
python main.py analyze --industry Fintech --min-valuation 5
python main.py analyze --year-from 2021 --sort year

streamlit run streamlit_app.py            # the same pipeline, in a browser
```

Regenerating the architecture diagram needs the dev extras
(`pip install -r requirements-dev.txt`); the runtime `requirements.txt`
stays minimal so the Cloud deployment installs only what the app needs.

## Known limitations (said out loud, not hidden)
- The original `City` value for the 17 shift-bug rows is genuinely
  unrecoverable from this file — it was never written. Marked
  `"Unknown"` rather than guessed.
- `Investors` is a free-text comma-separated string in the source, not
  normalized entities — `Investor Count` from `split(",")` will
  slightly over/undercount if any investor name itself contains a
  comma (checked manually against a sample; not found in this dataset,
  but worth knowing if the dataset is refreshed).
- Valuations are point-in-time (as of joining unicorn status or Sep
  2022 snapshot) — not current market caps.
