"""
analysis.py
-----------
Step 7 of the project: VESSEL ROUTE ANALYSIS.

Turn the row-level AIS data into vessel-level insights:
  - how many unique vessels
  - busiest vessels (most pings)
  - furthest-travelling vessels
  - average speed per vessel
  - vessel-type distribution
  - a full per-vessel SUMMARY TABLE (the headline deliverable)
"""

import pandas as pd

try:
    from . import config
except ImportError:  # pragma: no cover
    import config


def count_unique_vessels(df):
    """Total number of distinct vessels (by MMSI)."""
    return df["mmsi"].nunique()


def top_vessels_by_records(df, n=10):
    """Top N vessels with the most AIS pings."""
    return (df["mmsi"].value_counts()
            .head(n)
            .rename("record_count")
            .reset_index()
            .rename(columns={"index": "mmsi"}))


def top_vessels_by_distance(df, n=10):
    """Top N vessels by total distance travelled (km)."""
    return (df.groupby("mmsi")["distance_km"].sum()
            .sort_values(ascending=False)
            .head(n)
            .rename("total_distance_km")
            .reset_index())


def average_speed_by_vessel(df):
    """Average reported speed (SOG) per vessel, sorted high to low."""
    return (df.groupby("mmsi")["sog"].mean()
            .sort_values(ascending=False)
            .rename("avg_sog_knots")
            .reset_index())


def vessel_type_distribution(df):
    """
    Count vessels/pings per vessel_type. Returns None if the dataset has
    no usable vessel_type column (fallback logic).
    """
    if df["vessel_type"].isna().all():
        print("No vessel_type data available - skipping type distribution.")
        return None
    return (df["vessel_type"].value_counts(dropna=True)
            .rename("count")
            .reset_index()
            .rename(columns={"index": "vessel_type"}))


def analyze_single_vessel(df, mmsi):
    """
    Return the full, time-ordered track for one vessel so you can inspect
    or plot its movement.
    """
    track = df[df["mmsi"] == mmsi].sort_values("timestamp").reset_index(drop=True)
    if track.empty:
        raise ValueError(f"No records found for MMSI {mmsi}.")
    return track


def pick_busiest_vessel(df):
    """Convenience: return the MMSI with the most AIS records."""
    return df["mmsi"].value_counts().idxmax()


def create_vessel_summary(df):
    """
    Build ONE row per vessel summarizing its whole journey.

    Columns:
      mmsi, vessel_name, num_records, start_time, end_time,
      duration_hours, total_distance_km, avg_speed_knots, max_speed_knots,
      num_large_gaps, num_anomalies
    """
    # Some anomaly columns may not exist yet if detect_anomalies() was not
    # run. We guard against that so this function works standalone.
    has_anom = "is_anomaly" in df.columns
    has_gap = "is_large_time_gap" in df.columns

    rows = []
    for mmsi, grp in df.groupby("mmsi"):
        grp = grp.sort_values("timestamp")
        start, end = grp["timestamp"].iloc[0], grp["timestamp"].iloc[-1]
        duration_h = (end - start).total_seconds() / 3600.0

        # vessel_name: take the first non-empty value if present
        names = grp["vessel_name"].dropna()
        vessel_name = names.iloc[0] if not names.empty else None

        rows.append({
            "mmsi": mmsi,
            "vessel_name": vessel_name,
            "num_records": len(grp),
            "start_time": start,
            "end_time": end,
            "duration_hours": round(duration_h, 2),
            "total_distance_km": round(grp["distance_km"].sum(), 2),
            "avg_speed_knots": round(grp["sog"].mean(), 2),
            "max_speed_knots": round(grp["sog"].max(), 2),
            "num_large_gaps": int(grp["is_large_time_gap"].sum()) if has_gap else 0,
            "num_anomalies": int(grp["is_anomaly"].sum()) if has_anom else 0,
        })

    summary = pd.DataFrame(rows).sort_values(
        "total_distance_km", ascending=False
    ).reset_index(drop=True)
    return summary


def save_vessel_summary(summary, filename="vessel_summary.csv"):
    """Save the per-vessel summary table to data/processed/."""
    out_path = config.DATA_PROCESSED / filename
    summary.to_csv(out_path, index=False)
    print(f"Saved vessel summary -> {out_path}")
    return out_path


if __name__ == "__main__":
    from data_loader import load_data
    from cleaning import clean_ais_data
    from features import engineer_features
    from anomaly import detect_anomalies
    sample = config.DATA_RAW / "ais_sample.csv"
    if sample.exists():
        df = detect_anomalies(engineer_features(
            clean_ais_data(load_data(sample, verbose=False), verbose=False),
            verbose=False))
        print(f"Unique vessels: {count_unique_vessels(df)}")
        print(create_vessel_summary(df).head())
    else:
        print("Run: python src/generate_sample_data.py first.")
