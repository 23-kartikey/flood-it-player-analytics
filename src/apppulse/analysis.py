"""Reusable metric calculations for AppPulse.

The functions in this module deliberately distinguish eligible retention
cohorts from players who have not yet had enough observation time.
"""

from __future__ import annotations

from collections.abc import Iterable

import pandas as pd

RETENTION_WINDOWS = (1, 7, 30)
SEGMENT_COLUMNS = ("platform", "country", "device_category")


def _as_binary(series: pd.Series, column_name: str) -> pd.Series:
    values = pd.to_numeric(series, errors="coerce").fillna(0)
    invalid = ~values.isin([0, 1])
    if invalid.any():
        raise ValueError(f"{column_name} must contain only 0/1 values.")
    return values.astype("int64")


def validate_user_summary(users: pd.DataFrame) -> pd.DataFrame:
    """Validate and normalize the one-row-per-player export."""
    required = {
        "user_pseudo_id", "first_observed_date", "platform", "country",
        "device_category", "event_count", "active_days", "sessions",
        *(f"retained_d{day}" for day in RETENTION_WINDOWS),
        *(f"eligible_d{day}" for day in RETENTION_WINDOWS),
    }
    missing = sorted(required.difference(users.columns))
    if missing:
        raise ValueError(f"user_summary.csv is missing columns: {', '.join(missing)}")

    frame = users.copy()
    if frame.empty:
        raise ValueError("user_summary.csv contains no player records.")
    frame["user_pseudo_id"] = frame["user_pseudo_id"].astype("string").str.strip()
    frame = frame.loc[frame["user_pseudo_id"].notna() & frame["user_pseudo_id"].ne("")].copy()
    if frame["user_pseudo_id"].duplicated().any():
        duplicates = int(frame["user_pseudo_id"].duplicated().sum())
        raise ValueError(f"user_summary.csv must have one row per player; found {duplicates} duplicate IDs.")

    frame["first_observed_date"] = pd.to_datetime(frame["first_observed_date"], errors="coerce")
    if frame["first_observed_date"].isna().any():
        raise ValueError("first_observed_date contains missing or invalid dates.")

    numeric_columns = ["event_count", "active_days", "sessions"]
    for column in numeric_columns:
        frame[column] = pd.to_numeric(frame[column], errors="coerce")
        if frame[column].isna().any() or (frame[column] < 0).any():
            raise ValueError(f"{column} must contain non-negative numeric values.")

    for day in RETENTION_WINDOWS:
        frame[f"retained_d{day}"] = _as_binary(frame[f"retained_d{day}"], f"retained_d{day}")
        frame[f"eligible_d{day}"] = _as_binary(frame[f"eligible_d{day}"], f"eligible_d{day}")
        if (frame[f"retained_d{day}"] > frame[f"eligible_d{day}"]).any():
            raise ValueError(f"retained_d{day}=1 is inconsistent with eligible_d{day}=0.")

    for column in SEGMENT_COLUMNS:
        frame[column] = frame[column].astype("string").fillna("Unknown").replace("", "Unknown")
    return frame.sort_values("first_observed_date").reset_index(drop=True)


def validate_daily_activity(daily: pd.DataFrame) -> pd.DataFrame:
    required = {"activity_date", "active_users", "event_count", "session_count", "newly_observed_users", "returning_observed_users"}
    missing = sorted(required.difference(daily.columns))
    if missing:
        raise ValueError(f"daily_activity.csv is missing columns: {', '.join(missing)}")
    frame = daily.copy()
    if frame.empty:
        raise ValueError("daily_activity.csv contains no activity records.")
    frame["activity_date"] = pd.to_datetime(frame["activity_date"], errors="coerce")
    if frame["activity_date"].isna().any():
        raise ValueError("activity_date contains missing or invalid dates.")
    if frame["activity_date"].duplicated().any():
        raise ValueError("daily_activity.csv must have one row per activity_date.")
    numeric_columns = ["active_users", "event_count", "session_count", "newly_observed_users", "returning_observed_users"]
    for column in numeric_columns:
        frame[column] = pd.to_numeric(frame[column], errors="coerce")
        if frame[column].isna().any() or (frame[column] < 0).any():
            raise ValueError(f"{column} must contain non-negative numeric values.")
    return frame.sort_values("activity_date").reset_index(drop=True)


def validate_level_progression(levels: pd.DataFrame) -> pd.DataFrame:
    required = {"level_identifier", "players_started", "players_completed", "players_failed"}
    missing = sorted(required.difference(levels.columns))
    if missing:
        raise ValueError(f"level_progression.csv is missing columns: {', '.join(missing)}")
    frame = levels.copy()
    frame["level_identifier"] = frame["level_identifier"].astype("string").str.strip()
    frame = frame.loc[frame["level_identifier"].notna() & frame["level_identifier"].ne("")].copy()
    if frame["level_identifier"].duplicated().any():
        raise ValueError("level_progression.csv must have one row per level_identifier.")
    for column in ("players_started", "players_completed", "players_failed"):
        frame[column] = pd.to_numeric(frame[column], errors="coerce")
        if frame[column].isna().any() or (frame[column] < 0).any():
            raise ValueError(f"{column} must contain non-negative numeric values.")
    frame["completion_rate"] = frame["players_completed"].div(frame["players_started"].where(frame["players_started"] > 0))
    frame["failure_rate"] = frame["players_failed"].div(frame["players_started"].where(frame["players_started"] > 0))
    return frame.sort_values("level_identifier").reset_index(drop=True)


def calculate_retention_summary(users: pd.DataFrame) -> pd.DataFrame:
    """Calculate exact-day retention using only players eligible for each window."""
    rows: list[dict[str, object]] = []
    for day in RETENTION_WINDOWS:
        eligible = users.loc[users[f"eligible_d{day}"] == 1]
        eligible_count = int(len(eligible))
        retained_count = int(eligible[f"retained_d{day}"].sum())
        rows.append({
            "metric": f"D{day}",
            "eligible_players": eligible_count,
            "retained_players": retained_count,
            "retention_rate": retained_count / eligible_count if eligible_count else float("nan"),
        })
    return pd.DataFrame(rows)


def build_cohort_retention(users: pd.DataFrame) -> pd.DataFrame:
    """Weekly first-observed cohorts with maturity-aware D1/D7/D30 rates."""
    frame = users.copy()
    frame["cohort_week"] = frame["first_observed_date"].dt.to_period("W-SUN").dt.start_time
    rows: list[dict[str, object]] = []
    for cohort_week, cohort in frame.groupby("cohort_week", dropna=False):
        for day in RETENTION_WINDOWS:
            eligible = cohort.loc[cohort[f"eligible_d{day}"] == 1]
            denominator = int(len(eligible))
            numerator = int(eligible[f"retained_d{day}"].sum())
            rows.append({
                "cohort_week": cohort_week,
                "metric": f"D{day}",
                "cohort_players": int(len(cohort)),
                "eligible_players": denominator,
                "retained_players": numerator,
                "retention_rate": numerator / denominator if denominator else float("nan"),
            })
    return pd.DataFrame(rows)


def build_segment_summary(users: pd.DataFrame) -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    for dimension in SEGMENT_COLUMNS:
        for segment_value, group in users.groupby(dimension, dropna=False):
            row: dict[str, object] = {
                "segment_dimension": dimension,
                "segment_value": str(segment_value),
                "players": int(len(group)),
                "avg_active_days": float(group["active_days"].mean()),
                "avg_events_per_player": float(group["event_count"].mean()),
                "avg_sessions_per_player": float(group["sessions"].mean()),
            }
            for day in RETENTION_WINDOWS:
                eligible = group.loc[group[f"eligible_d{day}"] == 1]
                denominator = len(eligible)
                row[f"d{day}_eligible_players"] = int(denominator)
                row[f"d{day}_retention"] = (
                    float(eligible[f"retained_d{day}"].mean()) if denominator else float("nan")
                )
            rows.append(row)
    return pd.DataFrame(rows)


def create_charts(daily: pd.DataFrame, retention: pd.DataFrame, levels: pd.DataFrame, output_dir: str) -> list[str]:
    """Create PNG charts. Imports matplotlib only when charting is requested."""
    from pathlib import Path
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    charts_dir = Path(output_dir) / "charts"
    charts_dir.mkdir(parents=True, exist_ok=True)
    created: list[str] = []

    fig, ax = plt.subplots(figsize=(10, 5))
    ax.plot(daily["activity_date"], daily["active_users"], linewidth=1.8)
    ax.set(title="Daily Active Players", xlabel="Date", ylabel="Active players")
    ax.grid(alpha=0.25)
    fig.autofmt_xdate()
    fig.tight_layout()
    path = charts_dir / "daily_active_players.png"
    fig.savefig(path, dpi=180)
    plt.close(fig)
    created.append(str(path))

    fig, ax = plt.subplots(figsize=(7, 5))
    labels = retention["metric"].tolist()
    values = retention["retention_rate"].mul(100)
    ax.bar(labels, values)
    ax.set(title="Exact-Day Player Retention", xlabel="Return day", ylabel="Eligible players retained (%)")
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    path = charts_dir / "retention_rates.png"
    fig.savefig(path, dpi=180)
    plt.close(fig)
    created.append(str(path))

    chart_levels = levels.loc[levels["players_started"] > 0].copy()
    if not chart_levels.empty:
        chart_levels = chart_levels.sort_values("players_started", ascending=False).head(25)
        fig, ax = plt.subplots(figsize=(11, 5))
        ax.bar(chart_levels["level_identifier"].astype(str), chart_levels["completion_rate"].mul(100))
        ax.set(title="Player Completion Rate by Level (Top 25 by Starts)", xlabel="Level", ylabel="Completed among starters (%)")
        ax.tick_params(axis="x", rotation=45)
        ax.grid(axis="y", alpha=0.25)
        fig.tight_layout()
        path = charts_dir / "level_completion_rate.png"
        fig.savefig(path, dpi=180)
        plt.close(fig)
        created.append(str(path))

    return created
