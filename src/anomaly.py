"""
anomaly.py
----------
Step 10 of the project: RULE-BASED ANOMALY DETECTION.

We are not using machine learning here (on purpose - it is easier to
explain and to trust). Instead we apply simple, transparent rules:

  1. large_time_gap   - long silence between pings (> 60 min)
  2. unrealistic_speed - reported speed too high (> 50 kn)
  3. position_jump     - implied speed between two points impossible (> 80 kn)
  4. sharp_heading     - sudden big turn (> 120 deg) within a short time

Each rule is its own boolean column, plus an overall `is_anomaly` flag
and `anomaly_reason` text so a human can read WHY a point was flagged.
"""

import pandas as pd

try:
    from . import config
except ImportError:  # pragma: no cover
    import config


def detect_anomalies(df, verbose=True):
    """
    Add anomaly flag columns to a DataFrame that already has engineered
    features. Returns the same DataFrame with extra columns.
    """
    # Rule 1: large time gap (already computed in features, recompute to be safe)
    df["anom_large_time_gap"] = df["time_diff_minutes"] > config.LARGE_TIME_GAP_MIN

    # Rule 2: unrealistic reported speed
    df["anom_unrealistic_speed"] = df["sog"] > config.UNREALISTIC_SPEED_KNOTS

    # Rule 3: position jump (implied speed between two points is impossible)
    df["anom_position_jump"] = (
        df["calculated_speed_knots"] > config.POSITION_JUMP_SPEED_KNOTS
    )

    # Rule 4: sharp heading change over a SHORT time gap. A big turn over
    # a long gap is normal; a big turn in seconds is suspicious.
    df["anom_sharp_heading"] = (
        (df["heading_difference"] > config.SHARP_HEADING_CHANGE_DEG)
        & (df["time_diff_minutes"] <= config.LARGE_TIME_GAP_MIN)
    )

    anom_cols = [
        "anom_large_time_gap",
        "anom_unrealistic_speed",
        "anom_position_jump",
        "anom_sharp_heading",
    ]
    # Fill NaN (first ping of each vessel) with False.
    df[anom_cols] = df[anom_cols].fillna(False)

    # Overall flag: True if ANY rule fired.
    df["is_anomaly"] = df[anom_cols].any(axis=1)

    # Human-readable reason string, e.g. "large_time_gap; position_jump".
    reason_names = {
        "anom_large_time_gap": "large_time_gap",
        "anom_unrealistic_speed": "unrealistic_speed",
        "anom_position_jump": "position_jump",
        "anom_sharp_heading": "sharp_heading",
    }

    def _reason(row):
        return "; ".join(name for col, name in reason_names.items() if row[col])

    df["anomaly_reason"] = df.apply(_reason, axis=1)

    if verbose:
        print("Anomaly detection complete.")
        print(f"  Total flagged points: {int(df['is_anomaly'].sum()):,} "
              f"of {len(df):,} ({100 * df['is_anomaly'].mean():.2f}%)")

    return df


def anomaly_summary(df):
    """
    Build a small dictionary of anomaly statistics for reporting:
      - total anomalies
      - counts per anomaly type
      - anomalies per vessel (top offenders)
      - a few sample anomaly records
    """
    anom_cols = [
        "anom_large_time_gap",
        "anom_unrealistic_speed",
        "anom_position_jump",
        "anom_sharp_heading",
    ]

    type_counts = df[anom_cols].sum().sort_values(ascending=False)

    by_vessel = (
        df[df["is_anomaly"]]
        .groupby("mmsi")
        .size()
        .sort_values(ascending=False)
        .rename("anomaly_count")
    )

    sample_cols = [
        "mmsi", "timestamp", "lat", "lon", "sog",
        "calculated_speed_knots", "time_diff_minutes",
        "heading_difference", "anomaly_reason",
    ]
    samples = df[df["is_anomaly"]][sample_cols].head(15)

    summary = {
        "total_anomalies": int(df["is_anomaly"].sum()),
        "type_counts": type_counts,
        "by_vessel": by_vessel,
        "samples": samples,
    }
    return summary


def print_anomaly_summary(summary):
    """Pretty-print the dictionary from anomaly_summary()."""
    print("=" * 55)
    print("ANOMALY SUMMARY")
    print("=" * 55)
    print(f"Total anomalies: {summary['total_anomalies']:,}\n")
    print("Counts by type:")
    print(summary["type_counts"].to_string())
    print("\nTop 10 vessels by anomaly count:")
    print(summary["by_vessel"].head(10).to_string())
    print("\nSample anomaly records:")
    print(summary["samples"].to_string(index=False))
    print("=" * 55)


if __name__ == "__main__":
    from data_loader import load_data
    from cleaning import clean_ais_data
    from features import engineer_features
    sample = config.DATA_RAW / "ais_sample.csv"
    if sample.exists():
        df = detect_anomalies(
            engineer_features(
                clean_ais_data(load_data(sample, verbose=False), verbose=False),
                verbose=False,
            )
        )
        print_anomaly_summary(anomaly_summary(df))
    else:
        print("Run: python src/generate_sample_data.py first.")
