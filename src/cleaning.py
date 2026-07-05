"""
cleaning.py
-----------
Step 5 of the project: CLEAN the raw AIS data.

Raw AIS data is noisy: duplicate pings, missing GPS, impossible
coordinates, negative speeds, "not available" codes, etc.
This module removes or fixes those problems and reports exactly
how many rows each rule dropped, so the process is transparent.
"""

import pandas as pd

try:
    from . import config
except ImportError:  # pragma: no cover
    import config


def clean_ais_data(df, verbose=True):
    """
    Apply a series of cleaning rules and return the cleaned DataFrame.

    Each step prints how many rows it removed so you can defend every
    decision in an interview ("I dropped X rows because ...").
    """
    report = []               # list of (rule, rows_removed)
    start_rows = len(df)

    def _log(rule, before):
        removed = before - len(df)
        report.append((rule, removed))

    # 1) Remove exact duplicate rows (same vessel, time, position...).
    before = len(df)
    df = df.drop_duplicates()
    _log("Exact duplicate rows", before)

    # 2) Drop rows missing any KEY field. Without these we cannot
    #    place the vessel in space and time.
    before = len(df)
    df = df.dropna(subset=["mmsi", "timestamp", "lat", "lon"])
    _log("Missing mmsi/timestamp/lat/lon", before)

    # 3) Filter physically impossible latitude values.
    before = len(df)
    df = df[df["lat"].between(config.LAT_MIN, config.LAT_MAX)]
    _log("Latitude outside [-90, 90]", before)

    # 4) Filter physically impossible longitude values.
    before = len(df)
    df = df[df["lon"].between(config.LON_MIN, config.LON_MAX)]
    _log("Longitude outside [-180, 180]", before)

    # 5) Handle invalid SOG (speed over ground).
    #    Negative speed is impossible; extreme speed is bad data.
    #    We DROP negatives and clearly-broken values.
    before = len(df)
    df = df[(df["sog"].isna()) | (df["sog"] >= 0)]
    _log("Negative SOG", before)

    before = len(df)
    df = df[(df["sog"].isna()) | (df["sog"] <= config.MAX_REALISTIC_SOG_KNOTS)]
    _log(f"SOG > {config.MAX_REALISTIC_SOG_KNOTS} kn (unrealistic)", before)

    # 6) Handle invalid heading / course. In AIS, 511 means "not available"
    #    for heading and 360 means "not available" for course. We turn any
    #    out-of-range value into NaN instead of dropping the whole row,
    #    because position data may still be good.
    df.loc[~df["heading"].between(config.HEADING_MIN, config.HEADING_MAX),
           "heading"] = pd.NA
    df.loc[~df["cog"].between(config.COG_MIN, config.COG_MAX),
           "cog"] = pd.NA

    # 7) Re-sort (rows may have shifted) and reset the index.
    df = df.sort_values(["mmsi", "timestamp"]).reset_index(drop=True)

    if verbose:
        print("=" * 55)
        print("CLEANING REPORT")
        print("=" * 55)
        for rule, removed in report:
            print(f"  {rule:<40} removed {removed:>8,} rows")
        end_rows = len(df)
        pct = 100 * (start_rows - end_rows) / start_rows if start_rows else 0
        print("-" * 55)
        print(f"  Rows before : {start_rows:,}")
        print(f"  Rows after  : {end_rows:,}")
        print(f"  Removed     : {start_rows - end_rows:,} ({pct:.2f}%)")
        print("=" * 55)

    return df


def save_clean_data(df, filename="ais_clean.csv"):
    """Save the cleaned DataFrame to data/processed/ and return the path."""
    out_path = config.DATA_PROCESSED / filename
    df.to_csv(out_path, index=False)
    print(f"Saved cleaned data -> {out_path}")
    return out_path


if __name__ == "__main__":
    from data_loader import load_data
    sample = config.DATA_RAW / "ais_sample.csv"
    if sample.exists():
        raw = load_data(sample, verbose=False)
        clean = clean_ais_data(raw)
        save_clean_data(clean)
    else:
        print("Run: python src/generate_sample_data.py first.")
