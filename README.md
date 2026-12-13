# AppPulse — Flood-It! Mobile Game Product Analytics

An end-to-end product analytics case study built around the public Flood-It! mobile game event sample published by Google. The project is designed to answer practical product questions about player activity, early engagement, retention, gameplay progression, and player segments.

> **Data note:** This repository contains SQL, Python analysis code, documentation, and dashboard specifications. It does **not** include Google's raw dataset or precomputed findings. Run the BigQuery queries and export the results before presenting numerical findings. The source data is obfuscated and Google notes that some values may be placeholders or internally inconsistent.

## Product questions

- How does daily player activity change over the observation period?
- What share of eligible players return exactly one, seven, or thirty days after their first observed activity?
- Does retention differ by platform, country, or device category?
- At which observed gameplay levels is progression weakest?
- Which findings are strong enough to become product hypotheses, and what should be tested next?

## Data source

Google publishes a 114-day sample of Flood-It! Firebase / Google Analytics event-export data in:

```text
firebase-public-project.analytics_153293282.events_*
```

Start here: [Google — BigQuery sample dataset for Google Analytics gaming app implementation](https://developers.google.com/analytics/bigquery/app-gaming-demo-dataset).

The dataset is queried in BigQuery; no raw event file needs to be committed to this repository. You need a Google Cloud project with BigQuery enabled. Google's documentation says the BigQuery Sandbox or free usage tier can be used for exploration, subject to its limits.

## Repository structure

```text
flood-it-player-analytics/
├── .github/workflows/tests.yml
├── data/
│   ├── raw/                 # Put exported CSVs here (not committed)
│   └── processed/           # Generated clean CSVs (not committed)
├── docs/
│   ├── data_dictionary.md
│   └── methodology.md
├── powerbi/
│   └── dashboard_guide.md
├── reports/                 # Generated report and charts
├── sql/
│   ├── 01_source_profile.sql
│   ├── 02_event_inventory.sql
│   ├── 03_export_daily_activity.sql
│   ├── 04_export_user_summary.sql
│   └── 05_export_level_progression.sql
├── src/apppulse/
│   ├── __init__.py
│   ├── analysis.py
│   └── pipeline.py
├── tests/
│   └── test_analysis.py
├── .gitignore
├── LICENSE
├── pyproject.toml
└── requirements.txt
```

## Workflow

### 1. Inspect the public source in BigQuery

1. Open the [BigQuery Console](https://console.cloud.google.com/bigquery).
2. Select a Google Cloud project where BigQuery is enabled.
3. Open each SQL file in `sql/` and run it in order.
4. Start with `01_source_profile.sql` to confirm event, player, and date coverage.
5. Run `02_event_inventory.sql` to inspect the actual event names and event parameter keys before relying on the gameplay event assumptions in `05_export_level_progression.sql`.

The first two queries are inspection queries. The remaining three return small analytical exports rather than the full raw event stream.

### 2. Export the query results

For each of the three export queries, use **Save results → CSV** in BigQuery and save the files with these exact names:

```text
data/raw/daily_activity.csv
data/raw/user_summary.csv
data/raw/level_progression.csv
```

Keep the CSV headers. Do not upload these raw exports to GitHub unless you have checked the dataset's applicable terms and your repository's data policy.

### 3. Set up Python and run the analysis

Python 3.10 or newer is recommended.

```bash
python -m venv .venv

# Linux / macOS
source .venv/bin/activate

# Windows PowerShell
# .venv\Scripts\Activate.ps1

pip install -r requirements.txt
pip install -e .
python -m apppulse.pipeline
```

To run the test suite:

```bash
pip install -e ".[dev]"
pytest -q
```

The pipeline reads the three CSV exports from `data/raw/`, validates their structure, writes normalized tables to `data/processed/`, and creates its outputs in `reports/`.

Optional paths:

```bash
python -m apppulse.pipeline --input-dir data/raw --output-dir reports
```

### 4. Build the Power BI report

Follow [`powerbi/dashboard_guide.md`](powerbi/dashboard_guide.md) to import the processed CSVs, create measures, and build the four report pages. The `.pbix` file is intentionally not included; create it in Power BI Desktop after loading the real exports.

## Outputs created locally

- `reports/analysis_summary.md` — key metrics and data-quality notes.
- `reports/summary_metrics.json` — machine-readable KPI summary.
- `reports/retention_summary.csv` — eligible-denominator D1/D7/D30 retention.
- `reports/segment_summary.csv` — retention and engagement by segment.
- `reports/cohort_retention.csv` — weekly cohort retention summary.
- `reports/charts/` — daily activity, retention, and level progression charts.

All results are based on the exported source data. No example numbers are hard-coded into the analysis.

## Metric definitions

- **First observed date:** earliest `event_date` present for a player in the sample. This is not assumed to be the installation date.
- **DAU:** distinct pseudonymous players with at least one event on a calendar date.
- **D1 / D7 / D30 retention:** share of eligible players with at least one event exactly 1 / 7 / 30 days after their first observed date.
- **Eligible cohort:** players whose observation window extends at least the required number of days beyond their first observed date.
- **Level completion rate:** distinct players completing a level divided by distinct players starting that level, subject to the event mapping validated in the event inventory.

See [`docs/methodology.md`](docs/methodology.md) for caveats and interpretation rules.

## Important limitations

- The Google sample is obfuscated. Placeholder values and limited internal consistency can affect interpretation.
- `user_pseudo_id` is a pseudonymous identifier, not a verified real-world person.
- First observed activity is used as the cohort anchor; it may not equal the actual install date.
- Exact-day retention differs from rolling retention and should be labeled consistently.
- Level-event names and level parameters must be checked against the source inventory before funnel interpretation.
- Observational differences between player segments do not establish causation.
- Purchase events, if explored, should not be treated as reliable revenue without validating currency, value, and purchase semantics.

## Current project status

The repository provides the analysis workflow and reproducible code. Findings and dashboard screenshots should be added only after running the workflow against the source exports and validating the resulting metrics.

## License and attribution

The original analysis code in this repository is licensed under the MIT License. The Flood-It! sample data is hosted by Google; refer to the [official dataset documentation](https://developers.google.com/analytics/bigquery/app-gaming-demo-dataset) for its description, access requirements, and limitations. This repository does not redistribute the dataset.
