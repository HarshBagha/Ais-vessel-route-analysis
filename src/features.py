"""
features.py
-----------
Step 6 of the project: FEATURE ENGINEERING.

Raw AIS gives us position + reported speed at each ping. To analyze
*movement*, we compute what happened BETWEEN consecutive pings of the
SAME vessel: how much time passed, how far it moved, how fast that
implies it was going, and how sharply it turned.

New columns created (all explained in the README):
    time_diff_minutes    - minutes since this vessel's previous ping
    distance_km          - great-circle distance from previous point
    calculated_speed_kmh - distance / time  (our own speed estimate, km/h)
    calculated_speed_knots
    speed_difference     - |reported SOG - our calculated speed| (knots)
    heading_difference   - change in heading vs previous ping (0..180 deg)
    is_large_time_gap    - True if the gap is unusually long
    is_unrealistic_speed - True if reported speed is impossibly high
    is_position_jump     - True if implied speed between points is impossible
"""

import numpy as np
import pandas as pd

try:
    from . import config
except ImportError:  # pragma: no cover
    import config


def calculate_haversine_distance(lat1, lon1, lat2, lon2):
    """
    Great-circle distance (in km) between two points on Earth using the
    Haversine formula. Works on single numbers OR numpy arrays (vectorized),
    which makes it fast on millions of rows.

    Why Haversine? Straight-line ("Euclidean") distance is wrong on a
    sphere. Haversine accounts for Earth's curvature.
    """
    lat1 = np.asarray(lat1, dtype=float)
    lon1 = np.asarray(lon1, dtype=float)
    lat2 = np.asarray(lat2, dtype=float)
    lon2 = np.asarray(lon2, dtype=float)

    R = 6371.0088  # mean Earth radius in km
    phi1, phi2 = np.radians(lat1), np.radians(lat2)
    d_phi = np.radians(lat2 - lat1)
    d_lambda = np.radians(lon2 - lon1)

    a = (np.sin(d_phi / 2.0) ** 2
         + np.cos(phi1) * np.cos(phi2) * np.sin(d_lambda / 2.0) ** 2)
    c = 2 * np.arcsin(np.sqrt(a))
    return R * c


def engineer_features(df, verbose=True):
    """
    Add movement features to a cleaned AIS DataFrame.

    IMPORTANT: features are computed PER VESSEL (grouped by mmsi) so we
    never accidentally measure distance between two different ships.
    """
    df = df.sort_values(["mmsi", "timestamp"]).reset_index(drop=True)
    g = df.groupby("mmsi", sort=False)

    # ---- Previous ping's values, per vessel (shift by 1 row) ----
    prev_time = g["timestamp"].shift(1)
    prev_lat = g["lat"].shift(1)
    prev_lon = g["lon"].shift(1)
    prev_heading = g["heading"].shift(1)

    # ---- time_diff_minutes ----
    df["time_diff_minutes"] = (
        (df["timestamp"] - prev_time).dt.total_seconds() / 60.0
    )

    # ---- distance_km (Haversine from previous point) ----
    df["distance_km"] = calculate_haversine_distance(
        prev_lat, prev_lon, df["lat"], df["lon"]
    )
    # The first ping of each vessel has no "previous" -> distance is NaN.
    df.loc[prev_lat.isna(), "distance_km"] = np.nan

    # ---- calculated speed (distance / time) ----
    hours = df["time_diff_minutes"] / 60.0
    with np.errstate(divide="ignore", invalid="ignore"):
        df["calculated_speed_kmh"] = np.where(
            hours > 0, df["distance_km"] / hours, np.nan
        )
    df["calculated_speed_knots"] = (
        df["calculated_speed_kmh"] / config.KM_PER_NAUTICAL_MILE
    )

    # ---- speed_difference: reported vs calculated (knots) ----
    df["speed_difference"] = (df["sog"] - df["calculated_speed_knots"]).abs()

    # ---- heading_difference (0..180 degrees) ----
    raw_diff = (df["heading"] - prev_heading).abs()
    # A turn from 350 -> 10 deg is 20 deg, not 340. Normalize to <=180.
    df["heading_difference"] = np.minimum(raw_diff, 360 - raw_diff)

    # ---- Boolean flags used later for anomaly detection ----
    df["is_large_time_gap"] = df["time_diff_minutes"] > config.LARGE_TIME_GAP_MIN
    df["is_unrealistic_speed"] = df["sog"] > config.UNREALISTIC_SPEED_KNOTS
    df["is_position_jump"] = (
        df["calculated_speed_knots"] > config.POSITION_JUMP_SPEED_KNOTS
    )

    if verbose:
        print("Feature engineering complete. New columns added:")
        new_cols = [
            "time_diff_minutes", "distance_km", "calculated_speed_kmh",
            "calculated_speed_knots", "speed_difference", "heading_difference",
            "is_large_time_gap", "is_unrealistic_speed", "is_position_jump",
        ]
        print("  " + ", ".join(new_cols))

    return df


if __name__ == "__main__":
    from data_loader import load_data
    from cleaning import clean_ais_data
    sample = config.DATA_RAW / "ais_sample.csv"
    if sample.exists():
        df = engineer_features(clean_ais_data(load_data(sample, verbose=False),
                                              verbose=False))
        print(df[["mmsi", "timestamp", "distance_km",
                  "calculated_speed_knots"]].head())
    else:
        print("Run: python src/generate_sample_data.py first.")
