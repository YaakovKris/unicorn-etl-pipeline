#!/usr/bin/env python3
"""
Renders the project's architecture diagram to docs/architecture.png.

Pure matplotlib - no graphviz, no system deps:

    py docs/architecture_diagram.py

Boxes live on a 0..100 canvas in both axes. Card *heights* are derived from
their content via ypt() (points -> canvas units) so nothing overflows when
lines are added or removed.
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

OUT = Path(__file__).parent / "architecture.png"

FIG_W, FIG_H = 17.5, 11.5
INK = "#0F172A"
MUTED = "#55657A"
FAINT = "#94A3B8"
CANVAS = "#FBFCFD"

# kind -> (fill, border, header text)
STYLES = {
    "cli": ("#1E293B", "#1E293B", "#FFFFFF"),
    "source": ("#EEF2F7", "#64748B", "#334155"),
    "extract": ("#E3F2FD", "#1E88E5", "#0D47A1"),
    "clean": ("#FFF4DA", "#E09112", "#8A5200"),
    "transform": ("#ECE7FF", "#6C5CE7", "#3F2FA8"),
    "load": ("#E1F6E7", "#22A05B", "#0F6B37"),
    "visualize": ("#FDE7F1", "#DB2777", "#9B1256"),
    "sink": ("#F1F4F8", "#94A3B8", "#334155"),
}

PAD_TOP = 15.0     # pt from card top to header baseline
GAP_HEAD = 13.5    # pt from header to first detail line
PAD_BOT = 10.0     # pt of slack under the last line


def ypt(points: float) -> float:
    """Convert typographic points to canvas y-units."""
    return points * 100.0 / (FIG_H * 72.0)


def card_height(n_lines: int, lead: float = 11.5) -> float:
    return ypt(PAD_TOP + GAP_HEAD + max(n_lines - 1, 0) * lead + PAD_BOT)


def card(ax, x, top, w, kind, title, lines, title_size=11.0, line_size=8.2,
         lead=11.5, mono=False):
    """Rounded card anchored by its TOP edge. Returns (bottom_y, height)."""
    h = card_height(len(lines), lead)
    fill, border, head = STYLES[kind]
    ax.add_patch(
        FancyBboxPatch(
            (x, top - h), w, h,
            boxstyle="round,pad=0,rounding_size=1.2",
            facecolor=fill, edgecolor=border, linewidth=1.6, zorder=2,
        )
    )
    ax.text(x + 1.5, top - ypt(PAD_TOP), title, fontsize=title_size,
            fontweight="bold", color=head, va="center", ha="left", zorder=3)
    y = top - ypt(PAD_TOP + GAP_HEAD)
    for line in lines:
        if line:
            ax.text(x + 1.5, y, line, fontsize=line_size, color=MUTED,
                    va="center", ha="left", zorder=3,
                    family="monospace" if mono else None)
        y -= ypt(lead)
    return top - h, h


def arrow(ax, start, end, color="#475569", style="-", lw=1.8, rad=0.0,
          label=None, label_pos=None, label_size=7.8):
    ax.add_patch(
        FancyArrowPatch(
            start, end,
            connectionstyle=f"arc3,rad={rad}",
            arrowstyle="-|>,head_length=6,head_width=3.2",
            linestyle=style, linewidth=lw, color=color,
            shrinkA=3, shrinkB=3, zorder=4, mutation_scale=1.0,
        )
    )
    if label:
        lx, ly = label_pos or ((start[0] + end[0]) / 2, (start[1] + end[1]) / 2 + 1.4)
        ax.text(lx, ly, label, fontsize=label_size, style="italic", color=color,
                ha="center", va="center", zorder=5)


def band(ax, y, text, x=1.2):
    ax.text(x, y, text, fontsize=8.6, fontweight="bold", color=FAINT,
            va="center", ha="left", zorder=1)


def main():
    fig, ax = plt.subplots(figsize=(FIG_W, FIG_H), dpi=150)
    # The axes must fill the whole figure, otherwise ypt()'s points-to-units
    # conversion is off by the default subplot margins and cards overflow.
    ax.set_position([0, 0, 1, 1])
    fig.patch.set_facecolor(CANVAS)
    ax.set_facecolor(CANVAS)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis("off")

    # ---------------------------------------------------------------- title
    ax.text(50, 97.8, "Unicorn Startups ETL  -  Architecture", fontsize=20,
            fontweight="bold", color=INK, ha="center", va="center")
    ax.text(50, 94.4,
            "Extract  ->  Clean  ->  Transform  ->  Load (csv / json / sqlite)"
            "  ->  Visualize          pandas + plotly, stdlib argparse & sqlite3",
            fontsize=9.8, color=MUTED, ha="center", va="center")

    # ------------------------------------------------------- entry point
    band(ax, 91.0, "ENTRY POINTS   (two front-ends, one pipeline)")
    fill, border, _ = STYLES["cli"]
    ax.add_patch(FancyBboxPatch((3, 78.5), 94, 11.0,
                                boxstyle="round,pad=0,rounding_size=1.2",
                                facecolor=fill, edgecolor=border,
                                linewidth=1.6, zorder=2))
    ax.text(5.0, 87.4, "main.py", fontsize=13, fontweight="bold",
            color="#FFFFFF", ha="left", va="center", zorder=3)
    ax.text(13.5, 87.3,
            "argparse CLI - orchestrates the pipeline. src/ modules never call "
            "each other's side effects; they just take and return DataFrames.",
            fontsize=9.0, color="#CBD5E1", ha="left", va="center", zorder=3)
    ax.text(78.5, 87.4, "streamlit_app.py", fontsize=11, fontweight="bold",
            color="#7DD3FC", ha="left", va="center", zorder=3)
    ax.text(78.5, 84.9, "live web view over the same\nmodules and the same\n"
            "visualize.CHARTS registry",
            fontsize=8.0, color="#94A3B8", ha="left", va="top", zorder=3)

    chips = ["observe", "store-raw", "clean", "analyze", "visualize", "all"]
    cx = 5.0
    for name in chips:
        w = 0.52 * len(name) + 3.4
        ax.add_patch(FancyBboxPatch((cx, 83.3), w, 3.0,
                                    boxstyle="round,pad=0,rounding_size=1.5",
                                    facecolor="#334155", edgecolor="#64748B",
                                    linewidth=1.0, zorder=3))
        ax.text(cx + w / 2, 84.8, name, fontsize=8.4, color="#F1F5F9",
                ha="center", va="center", fontweight="bold", zorder=4)
        cx += w + 1.6
    ax.text(cx + 1.5, 84.8,
            "analyze takes --country --industry\n--min-valuation --year-from --sort --top",
            fontsize=7.6, color=FAINT, ha="left", va="center", zorder=3)

    ax.text(5.0, 81.3,
            "get_clean_df()  =  extract.load_raw  ->  clean.clean_data  ->  "
            "transform.add_valuation_tier  ->  transform.add_investor_count",
            fontsize=8.2, color="#A8B6C8", ha="left", va="center",
            family="monospace", zorder=3)
    ax.text(5.0, 79.6,
            "shared by clean / analyze / visualize, so all three see exactly "
            "the same dataframe",
            fontsize=8.0, color="#7A8BA0", ha="left", va="center", zorder=3)

    # ------------------------------------------------------------ pipeline
    band(ax, 76.6, "PIPELINE   (dataframe in, dataframe out)")
    top = 75.2

    src_bot, _ = card(ax, 3.0, top, 19.5, "source", "SOURCE   data/",
                      ["unicorns_till_sep_2022.csv",
                       "Kaggle: Global Unicorn Startups",
                       "1,186 rows x 10 columns",
                       "",
                       "defects found, not assumed:",
                       "- 17 blank City values shift",
                       "  the whole row one col left",
                       '- Valuation stored as "$1,200"',
                       '- "City\\xa0" header ends in a',
                       "  non-breaking space"])

    ext_bot, _ = card(ax, 27.0, top, 19.5, "extract", "1.  EXTRACT",
                      ["src/extract.py",
                       "",
                       "load_raw(path) -> DataFrame",
                       "   read_csv as-is, no fixes",
                       "",
                       "observe(df)  read-only report",
                       "   shape, dtypes, null counts,",
                       "   duplicates, sample rows",
                       "",
                       "why separate: look at the dirty",
                       "data before deciding what",
                       "'clean' should even mean"])

    cln_bot, _ = card(ax, 51.0, top, 21.0, "clean", "2.  CLEAN",
                      ["src/clean.py",
                       "",
                       "clean_data(df) -> DataFrame",
                       "- strip column names",
                       "- _fix_shifted_rows(): re-align",
                       "  the 17 broken rows, detected",
                       "  via VALID_INDUSTRIES whitelist",
                       '- "$1,200" -> 1200.0 float',
                       "- Date Joined -> datetime, +Year",
                       '- NaN Investors -> "Unknown"',
                       "- strip text, drop_duplicates",
                       "- assert invariants -> fail loud,",
                       "  never ship bad data quietly"])

    trf_bot, _ = card(ax, 76.5, top, 20.5, "transform", "3.  TRANSFORM",
                      ["src/transform.py",
                       "",
                       "derive   add_valuation_tier (pd.cut)",
                       "         add_investor_count",
                       "index    set_company_index",
                       "filter   filter_data: country, industry,",
                       "         min valuation, year from",
                       "group    by country / industry / year",
                       "reshape  explode_investors,",
                       "         country_industry_matrix",
                       "agg      top_investors,",
                       "         cumulative_growth",
                       "text     text_summary (plain English)"])

    y_mid = top - 9.0
    arrow(ax, (22.5, y_mid), (27.0, y_mid))
    arrow(ax, (46.5, y_mid), (51.0, y_mid))
    arrow(ax, (72.0, y_mid), (76.5, y_mid))

    # ------------------------------------------------- serialize / present
    pipe_bot = min(src_bot, ext_bot, cln_bot, trf_bot)
    # x offset keeps these labels clear of the store-raw bypass lane
    band(ax, pipe_bot - 3.0, "SERIALIZE  /  PRESENT", x=17.0)
    top2 = pipe_bot - 7.0

    load_x, load_w = 17.0, 27.5
    viz_x, viz_w = 51.0, 33.0

    load_bot, _ = card(ax, load_x, top2, load_w, "load", "4.  LOAD",
                       ["src/load.py",
                        "",
                        "to_csv(df, path)           index=False",
                        "to_json(df, path)          orient=records, ISO",
                        "to_sqlite(df, db, table)   if_exists=replace",
                        "load_raw_into_db(csv, db)  pre-clean bypass",
                        "read_sql(db, table)        round-trip helper"],
                       line_size=7.6, mono=True)

    viz_bot, _ = card(ax, viz_x, top2, viz_w, "visualize", "5.  VISUALIZE",
                      ["src/visualize.py  -  plotly.express",
                       "",
                       "CHARTS registry  ->  10 figures",
                       "build_all_charts(df, dir)  saves them as HTML",
                       "bar        top companies / countries / investors / year",
                       "treemap    valuation by industry",
                       "pie        share by valuation tier",
                       "histogram  valuation spread (log y, long tail)",
                       "scatter    investor count vs valuation",
                       "imshow     country x industry heatmap",
                       "line       cumulative growth"],
                      line_size=7.6, mono=True)

    arrow(ax, (79.0, trf_bot), (load_x + load_w - 3.0, top2), rad=-0.10,
          label="cleaned + enriched df",
          label_pos=(58.0, (trf_bot + top2) / 2 + 1.4))
    arrow(ax, (87.0, trf_bot), (viz_x + viz_w - 5.0, top2), rad=-0.30)

    # ------------------------------------------------------------- outputs
    fan_bot = min(load_bot, viz_bot)
    band(ax, fan_bot - 2.2, "OUTPUTS", x=1.2)
    top3 = fan_bot - 3.8

    # unicorns.db sits leftmost so the store-raw bypass can drop straight down
    # the left margin without crossing the LOAD card.
    sink_bot, _ = card(ax, 2.0, top3, 24.0, "sink", "unicorns.db  (SQLite)",
                       ["two tables:", "",
                        "unicorns_raw     written BEFORE cleaning",
                        "unicorns_clean   written AFTER cleaning", "",
                        "diff them in SQL to see what cleaning did"],
                       title_size=9.6, line_size=7.9, lead=10.5)
    card(ax, 28.0, top3, 18.0, "sink", "unicorns_clean.csv",
         ["1,186 rows x 12 cols", "", "the 10 raw columns plus",
          "Year Joined, Valuation", "Tier, Investor Count"],
         title_size=9.6, line_size=7.9, lead=10.5)
    card(ax, 48.0, top3, 18.0, "sink", "unicorns_clean.json",
         ["orient=records,", "indent=2,", "ISO-8601 dates", "",
          "drop-in for any web / JS", "consumer"],
         title_size=9.6, line_size=7.9, lead=10.5)
    card(ax, 68.0, top3, 15.0, "sink", "charts/",
         ["10 x .html", "", "standalone,", "interactive,",
          "plotly.js via CDN", "- no Python needed"],
         title_size=9.6, line_size=7.9, lead=10.5)
    card(ax, 85.0, top3, 13.0, "sink", "stdout",
         ["observation report", "[clean] fix log", "[load] write log",
          "analyze table", "text_summary()"],
         title_size=9.6, line_size=7.9, lead=10.5)

    arrow(ax, (21.0, load_bot), (13.0, top3), rad=0.14, lw=1.5)
    arrow(ax, (30.0, load_bot), (35.0, top3), rad=-0.10, lw=1.5)
    arrow(ax, (39.0, load_bot), (56.0, top3), rad=-0.14, lw=1.5)
    arrow(ax, (67.0, viz_bot), (75.5, top3), rad=-0.12, lw=1.5)
    arrow(ax, (98.5, trf_bot - 1.0), (92.0, top3), rad=-0.24, lw=1.5,
          color=FAINT, style=(0, (4, 3)),
          label="print()", label_pos=(96.9, top3 + 5.0))

    # store-raw: raw csv straight into SQLite, deliberately skipping clean
    arrow(ax, (4.0, src_bot), (6.0, top3), rad=0.06, lw=1.7,
          color="#B45309", style=(0, (5, 3)),
          label="store-raw:  the raw file is\n"
                "archived in the DB before\n"
                "cleaning ever touches it\n"
                "(bonus requirement)",
          label_pos=(12.0, (src_bot + top3) / 2), label_size=8.2)

    # --------------------------------------------------------------- notes
    ax.text(2.0, 7.2,
            "Design notes:   one responsibility per module   |   DataFrames are "
            "the only contract between modules   |   clean_data asserts its own "
            "invariants and fails loudly.",
            fontsize=8.4, color=MUTED, ha="left", va="center")
    ax.text(2.0, 4.8,
            "Every cleaning step exists because of a defect actually observed in "
            "this CSV, not as boilerplate.   Everything under outputs/ is "
            "regenerable with  python main.py all.",
            fontsize=8.4, color=MUTED, ha="left", va="center")
    ax.text(2.0, 2.4,
            "Outside the pipeline:   unicorn_etl_tutorial.ipynb is a standalone "
            "teaching walkthrough - it re-implements the same steps inline "
            "(pandas / plotly / sqlite3) rather than importing src/.",
            fontsize=8.4, color=FAINT, ha="left", va="center")

    fig.savefig(OUT, facecolor=CANVAS)
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
