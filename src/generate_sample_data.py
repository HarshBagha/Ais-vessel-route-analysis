"""
generate_sample_data.py
------------------------
Creates a small SYNTHETIC AIS dataset so the whole project runs
immediately, even before you download a real dataset.

It mimics the U.S. Marine Cadastre AIS format (MMSI, BaseDateTime,
LAT, LON, SOG, COG, Heading, VesselName, VesselType, Status) and
deliberately injects some DIRTY rows and ANOMALIES so the cleaning
and anomaly-detection code has something to catch.

Run:  python src/generate_sample_data.py
Output: data/raw/ais_sample.csv
"""

import numpy as np
import pandas as pd

try:
    from . import config
except ImportError:  # pragma: no cover
    import config


def generate(n_vessels=25, points_per_vessel=400, seed=42):
    rng = np.random.default_rng(seed)
    rows = []

    # A base time; each vessel pings roughly every few minutes.
    base_time = pd.Timestamp("2024-01-01 00:00:00")

    for v in range(n_vessels):
        mmsi = 200000000 + v * 137            # fake but MMSI-shaped
        vessel_type = int(rng.choice([30, 52, 60, 70, 80]))  # AIS-style codes
        vessel_name = f"VESSEL_{v:02d}"

        # Start somewhere in a plausible ocean box (North Atlantic-ish)
        lat = rng.uniform(25, 45)
        lon = rng.uniform(-80, -60)
        heading = rng.uniform(0, 360)
        t = base_time + pd.Timedelta(minutes=int(rng.integers(0, 500)))

        for _ in range(points_per_vessel):
            sog = max(0.0, rng.normal(12, 4))          # ~12 knots cruising
            # Move a little in the heading direction (rough, not exact geodesy)
            step_deg = sog / 600.0
            lat += step_deg * np.cos(np.radians(heading)) + rng.normal(0, 0.002)
            lon += step_deg * np.sin(np.radians(heading)) + rng.normal(0, 0.002)
            heading = (heading + rng.normal(0, 5)) % 360
            cog = (heading + rng.normal(0, 3)) % 360
            t = t + pd.Timedelta(minutes=int(rng.integers(2, 8)))

            rows.append([mmsi, t, lat, lon, round(sog, 1),
                         round(cog, 1), round(heading, 1),
                         vessel_name, vessel_type, 0])

    df = pd.DataFrame(rows, columns=[
        "MMSI", "BaseDateTime", "LAT", "LON", "SOG",
        "COG", "Heading", "VesselName", "VesselType", "Status",
    ])

    # ---- Inject DIRTY data so cleaning has work to do ----
    dirty = df.sample(frac=0.02, random_state=seed).index
    df.loc[dirty[:len(dirty)//4], "LAT"] = 999            # impossible latitude
    df.loc[dirty[len(dirty)//4:len(dirty)//2], "SOG"] = -5  # negative speed
    df.loc[dirty[len(dirty)//2:3*len(dirty)//4], "Heading"] = 511  # AIS "n/a"
    df.loc[dirty[3*len(dirty)//4:], ["LAT", "LON"]] = np.nan  # missing GPS

    # A handful of exact duplicate rows
    df = pd.concat([df, df.sample(50, random_state=seed)], ignore_index=True)

    # ---- Inject ANOMALIES that SURVIVE cleaning so detection can catch them ----
    # 1) Position jumps: teleport the point ~2 deg (~220 km) but keep SOG normal,
    #    so cleaning keeps the row and the *calculated* speed becomes impossible.
    jump_idx = df.sample(15, random_state=seed + 1).index
    df.loc[jump_idx, "LAT"] = df.loc[jump_idx, "LAT"] + 2

    # 2) Unrealistic-but-not-dropped speed: 55 kn is below the 60 kn cleaning
    #    cutoff yet above the 50 kn anomaly threshold -> flagged, not removed.
    spike_idx = df.sample(15, random_state=seed + 2).index
    df.loc[spike_idx, "SOG"] = 55

    config.DATA_RAW.mkdir(parents=True, exist_ok=True)
    out_path = config.DATA_RAW / "ais_sample.csv"
    df.to_csv(out_path, index=False)
    print(f"Generated {len(df):,} rows -> {out_path}")
    return out_path


if __name__ == "__main__":
    generate()
