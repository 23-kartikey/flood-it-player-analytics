# Methodology and Interpretation

## Unit of analysis

The source export has event grain: one record represents one tracked event. The SQL transforms this into date-level activity, player-level summaries, and level-level progression aggregates.

## Identity and cohort anchor

`user_pseudo_id` is used as the player key because the sample is an anonymous mobile-app export. The cohort anchor is the player's first observed event date inside the available sample. It is not described as an install date unless a separate validation establishes that equivalence.

## Retention

D1, D7, and D30 are exact-day return metrics. For example, D7 is 1 when at least one event exists exactly seven calendar days after the first observed date. The denominator includes only players with enough dataset coverage to observe that day. This avoids treating immature cohorts as churned.

Exact-day retention is not interchangeable with rolling retention (returned on day N or any later day). State the chosen definition in charts and reports.

## Activity

DAU is the number of distinct pseudonymous players with at least one event per date. Session counts use the `ga_session_id` event parameter paired with player ID. Events with missing session IDs do not contribute to the session count.

## Segmentation

Platform, country, and device category are descriptive segments. The player summary uses the first non-null country and device category observed. Differences between segments may reflect sample composition, acquisition mix, missing values, or other confounders; they do not establish causation.

## Gameplay progression

The level query assumes candidate event names (`level_start`, `level_complete`, `level_fail`) and candidate level parameter keys. Verify the actual event inventory before interpreting outputs. A level event funnel should be calculated at a consistent player-level grain, and incomplete or missing level parameters should be reported rather than silently discarded.

## Source limitations

Google describes the Flood-It! sample as obfuscated and warns that some values are placeholders or may have limited internal consistency. Avoid claims that depend on values that have not been validated. Purchase analysis requires particular care: currencies, event semantics, and validation status must be inspected before calculating revenue or lifetime value.

## Evidence standard

Keep the following separate in the final case study:

1. **Observed fact:** a result computed from a validated export.
2. **Interpretation:** a plausible explanation of that fact.
3. **Hypothesis:** a change that could address the problem.
4. **Recommendation:** a proposed action, including how to measure whether it worked.

Do not invent findings, experiment outcomes, or dashboard validation results. A proposed experiment is not a completed A/B test.
