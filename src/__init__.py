"""
Unicorn Startups ETL pipeline package.

Each module owns exactly one stage and communicates only through
DataFrames, so both front-ends (main.py CLI and streamlit_app.py) drive
the same code:

    extract   read the raw CSV and report what is in it, no mutation
    clean     fix the defects found in this specific file, assert invariants
    transform derive columns, filter, group, aggregate, summarize
    load      write CSV / JSON / SQLite
    visualize build the plotly figures (CHARTS registry)
"""
