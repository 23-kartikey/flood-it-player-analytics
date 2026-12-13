import pandas as pd
import pytest

from apppulse.analysis import (
    build_cohort_retention,
    calculate_retention_summary,
    validate_user_summary,
)


def sample_users() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "user_pseudo_id": ["u1", "u2", "u3", "u4"],
            "first_observed_date": ["2024-01-01", "2024-01-02", "2024-01-08", "2024-01-09"],
            "platform": ["ANDROID", "IOS", "ANDROID", "IOS"],
            "country": ["A", "A", "B", "B"],
            "device_category": ["mobile", "mobile", "tablet", "mobile"],
            "event_count": [8, 3, 6, 2],
            "active_days": [3, 1, 2, 1],
            "sessions": [3, 1, 2, 1],
            "retained_d1": [1, 0, 1, 0],
            "retained_d7": [1, 0, 0, 0],
            "retained_d30": [0, 0, 0, 0],
            "eligible_d1": [1, 1, 1, 1],
            "eligible_d7": [1, 1, 1, 1],
            "eligible_d30": [1, 1, 0, 0],
        }
    )


def test_retention_uses_eligible_denominator_only() -> None:
    users = validate_user_summary(sample_users())
    result = calculate_retention_summary(users).set_index("metric")
    assert result.loc["D1", "eligible_players"] == 4
    assert result.loc["D1", "retained_players"] == 2
    assert result.loc["D1", "retention_rate"] == pytest.approx(0.5)
    assert result.loc["D30", "eligible_players"] == 2
    assert result.loc["D30", "retention_rate"] == pytest.approx(0.0)


def test_duplicate_player_ids_are_rejected() -> None:
    users = sample_users()
    users.loc[1, "user_pseudo_id"] = "u1"
    with pytest.raises(ValueError, match="one row per player"):
        validate_user_summary(users)


def test_cohort_retention_contains_each_window() -> None:
    users = validate_user_summary(sample_users())
    result = build_cohort_retention(users)
    assert set(result["metric"]) == {"D1", "D7", "D30"}
    assert (result["eligible_players"] <= result["cohort_players"]).all()
