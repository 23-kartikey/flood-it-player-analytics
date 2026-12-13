"""Command-line entry point for the AppPulse analysis pipeline."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from apppulse.analysis import (
    build_cohort_retention,
    build_segment_summary,
    calculate_retention_summary,
    create_charts,
    validate_daily_activity,
    validate_level_progression,
    validate_user_summary,
)


def _safe_number(value: object) -> float | int | None:
    if pd.isna(value):
        return None
    if hasattr(value, "item"):
        value = value.item()
    return value  # type: ignore[return-value]


def run_pipeline(input_dir: Path, output_dir: Path) -> dict[str, object]:
    required_files = {
        "daily_activity": input_dir / "daily_activity.csv",
        "user_summary": input_dir / "user_summary.csv",
        "level_progression": input_dir / "level_progression.csv",
    }
    missing = [str(path) for path in required_files.values() if not path.exists()]
    if missing:
        missing_text = "\n".join(f"- {item}" for item in missing)
        raise FileNotFoundError(
            "Required BigQuery CSV exports are missing:\n"
            f"{missing_text}\n\n"
            "Run the SQL exports in the README and save the CSV files in the input directory."
        )

    daily = validate_daily_activity(pd.read_csv(required_files["daily_activity"]))
    users = validate_user_summary(pd.read_csv(required_files["user_summary"]))
    levels = validate_level_progression(pd.read_csv(required_files["level_progression"]))

    output_dir.mkdir(parents=True, exist_ok=True)
    processed_dir = input_dir.parent / "processed"
    processed_dir.mkdir(parents=True, exist_ok=True)
    daily.to_csv(processed_dir / "daily_activity.csv", index=False)
    users.to_csv(processed_dir / "user_summary.csv", index=False)
    levels.to_csv(processed_dir / "level_progression.csv", index=False)

    retention = calculate_retention_summary(users)
    cohorts = build_cohort_retention(users)
    segments = build_segment_summary(users)
    retention.to_csv(output_dir / "retention_summary.csv", index=False)
    cohorts.to_csv(output_dir / "cohort_retention.csv", index=False)
    segments.to_csv(output_dir / "segment_summary.csv", index=False)

    metrics: dict[str, object] = {
        "players": int(users["user_pseudo_id"].nunique()),
        "first_observed_date": users["first_observed_date"].min().date().isoformat(),
        "observation_end_date": daily["activity_date"].max().date().isoformat(),
        "daily_rows": int(len(daily)),
        "level_rows": int(len(levels)),
        "retention": {
            row.metric: {
                "eligible_players": int(row.eligible_players),
                "retained_players": int(row.retained_players),
                "rate": _safe_number(row.retention_rate),
            }
            for row in retention.itertuples(index=False)
        },
        "average_dau": float(daily["active_users"].mean()),
        "total_events_in_daily_export": int(daily["event_count"].sum()),
        "total_sessions_in_daily_export": int(daily["session_count"].sum()),
    }
    (output_dir / "summary_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    chart_paths = create_charts(daily, retention, levels, str(output_dir))
    report_lines = [
        "# AppPulse Analysis Summary",
        "",
        "> Generated from the locally exported Google Flood-It! BigQuery sample. "
        "Review the source-data caveats before interpreting the results.",
        "",
        "## Dataset coverage",
        f"- Players: {metrics['players']:,}",
        f"- First observed player date: {metrics['first_observed_date']}",
        f"- Observation end date: {metrics['observation_end_date']}",
        f"- Daily activity rows: {metrics['daily_rows']:,}",
        f"- Level rows: {metrics['level_rows']:,}",
        f"- Average DAU across exported dates: {metrics['average_dau']:.2f}",
        "",
        "## Exact-day retention",
        "",
        "| Metric | Eligible players | Retained players | Retention |",
        "|---|---:|---:|---:|",
    ]
    for row in retention.itertuples(index=False):
        rate = "N/A" if pd.isna(row.retention_rate) else f"{row.retention_rate:.2%}"
        report_lines.append(f"| {row.metric} | {row.eligible_players:,} | {row.retained_players:,} | {rate} |")
    report_lines.extend([
        "",
        "## Interpretation guardrails",
        "",
        "- Retention is measured on an exact return day and uses only cohorts old enough to be observed for that window.",
        "- The cohort anchor is first observed event date, not a verified install timestamp.",
        "- Segment differences are descriptive and do not establish causality.",
        "- Confirm gameplay event names and level parameter availability using `sql/02_event_inventory.sql`.",
        "- Google describes the source sample as obfuscated; treat placeholder values and inconsistencies cautiously.",
        "",
        "## Generated charts",
        "",
    ])
    for chart in chart_paths:
        report_lines.append(f"- `{Path(chart).relative_to(output_dir).as_posix()}`")
    (output_dir / "analysis_summary.md").write_text("\n".join(report_lines) + "\n", encoding="utf-8")
    return metrics


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate AppPulse exports and generate product analytics outputs.")
    parser.add_argument("--input-dir", type=Path, default=Path("data/raw"), help="Directory containing BigQuery CSV exports.")
    parser.add_argument("--output-dir", type=Path, default=Path("reports"), help="Directory for generated reports and charts.")
    args = parser.parse_args()
    metrics = run_pipeline(args.input_dir, args.output_dir)
    print(f"Analysis complete. Players analysed: {metrics['players']:,}")
    print(f"Outputs written to: {args.output_dir.resolve()}")


if __name__ == "__main__":
    main()
