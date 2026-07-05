"""
visualization.py
-----------------
Steps 8 & 9 of the project: CHARTS and interactive MAPS.

Static charts are made with matplotlib/seaborn and saved as PNG into
outputs/charts/. The interactive route map is made with folium and
saved as HTML into outputs/maps/.

Every function saves a file AND returns the path, so the pipeline and
the notebook can both reuse them.
"""

import matplotlib
matplotlib.use("Agg")   # non-interactive backend: safe for scripts/servers
import matplotlib.pyplot as plt
import seaborn as sns
import folium

try:
    from . import config, analysis
except ImportError:  # pragma: no cover
    import config
    import analysis

sns.set_theme(style="whitegrid")   # clean default look


# ----------------------------------------------------------------------
# STATIC CHARTS
# ----------------------------------------------------------------------
def plot_speed_distribution(df, filename="speed_distribution.png"):
    """Histogram of speed over ground (SOG) across all pings."""
    fig, ax = plt.subplots(figsize=(9, 5))
    data = df["sog"].dropna()
    sns.histplot(data, bins=50, kde=True, ax=ax, color="#2c7fb8")
    ax.set_title("Distribution of Speed Over Ground (SOG)", fontsize=14, weight="bold")
    ax.set_xlabel("Speed Over Ground (knots)")
    ax.set_ylabel("Number of AIS pings")
    return _save(fig, filename)


def plot_top_vessels_by_records(df, n=10, filename="top_vessels_records.png"):
    """Bar chart of the N vessels with the most AIS pings."""
    top = analysis.top_vessels_by_records(df, n)
    fig, ax = plt.subplots(figsize=(9, 5))
    sns.barplot(data=top, x="record_count", y=top["mmsi"].astype(str),
                ax=ax, color="#41ab5d")
    ax.set_title(f"Top {n} Vessels by Number of AIS Records",
                 fontsize=14, weight="bold")
    ax.set_xlabel("AIS record count")
    ax.set_ylabel("Vessel MMSI")
    return _save(fig, filename)


def plot_top_vessels_by_distance(df, n=10, filename="top_vessels_distance.png"):
    """Bar chart of the N vessels that travelled the furthest."""
    top = analysis.top_vessels_by_distance(df, n)
    fig, ax = plt.subplots(figsize=(9, 5))
    sns.barplot(data=top, x="total_distance_km", y=top["mmsi"].astype(str),
                ax=ax, color="#fe9929")
    ax.set_title(f"Top {n} Vessels by Distance Travelled",
                 fontsize=14, weight="bold")
    ax.set_xlabel("Total distance (km)")
    ax.set_ylabel("Vessel MMSI")
    return _save(fig, filename)


def plot_time_gap_distribution(df, filename="time_gap_distribution.png"):
    """Histogram of time gaps between consecutive pings (clipped for readability)."""
    fig, ax = plt.subplots(figsize=(9, 5))
    data = df["time_diff_minutes"].dropna()
    data = data[data <= 120]   # focus on 0..2 hours; long gaps are rare outliers
    sns.histplot(data, bins=60, ax=ax, color="#756bb1")
    ax.axvline(config.LARGE_TIME_GAP_MIN, color="red", linestyle="--",
               label=f"large-gap threshold ({config.LARGE_TIME_GAP_MIN:.0f} min)")
    ax.set_title("Time Gap Between Consecutive AIS Pings",
                 fontsize=14, weight="bold")
    ax.set_xlabel("Time gap (minutes, capped at 120)")
    ax.set_ylabel("Count")
    ax.legend()
    return _save(fig, filename)


def plot_distance_distribution(df, filename="distance_distribution.png"):
    """Histogram of distance between consecutive pings (clipped for readability)."""
    fig, ax = plt.subplots(figsize=(9, 5))
    data = df["distance_km"].dropna()
    data = data[data <= data.quantile(0.99)]   # drop top 1% extreme jumps
    sns.histplot(data, bins=60, ax=ax, color="#2c7fb8")
    ax.set_title("Distance Between Consecutive AIS Pings",
                 fontsize=14, weight="bold")
    ax.set_xlabel("Distance (km, 99th percentile capped)")
    ax.set_ylabel("Count")
    return _save(fig, filename)


def plot_vessel_speed_over_time(df, mmsi, filename=None):
    """Line chart of one vessel's speed over time."""
    track = analysis.analyze_single_vessel(df, mmsi)
    if filename is None:
        filename = f"vessel_{mmsi}_speed_over_time.png"
    fig, ax = plt.subplots(figsize=(11, 5))
    ax.plot(track["timestamp"], track["sog"], color="#2c7fb8",
            linewidth=1, label="Reported SOG")
    ax.set_title(f"Speed Over Time - Vessel {mmsi}", fontsize=14, weight="bold")
    ax.set_xlabel("Time")
    ax.set_ylabel("Speed (knots)")
    fig.autofmt_xdate()
    ax.legend()
    return _save(fig, filename)


def plot_vessel_type_distribution(df, filename="vessel_type_distribution.png"):
    """Bar chart of vessel types (falls back gracefully if column is empty)."""
    dist = analysis.vessel_type_distribution(df)
    if dist is None:
        return None
    fig, ax = plt.subplots(figsize=(9, 5))
    sns.barplot(data=dist.head(15), x="count",
                y=dist.head(15)["vessel_type"].astype(str),
                ax=ax, color="#41ab5d")
    ax.set_title("Vessel Type Distribution", fontsize=14, weight="bold")
    ax.set_xlabel("Count")
    ax.set_ylabel("Vessel type (code)")
    return _save(fig, filename)


# ----------------------------------------------------------------------
# INTERACTIVE MAP (Step 9)
# ----------------------------------------------------------------------
def plot_selected_vessel_route(df, mmsi, filename=None):
    """
    Build an interactive Folium map of one vessel's route:
      - blue line following the route in time order
      - green marker at START, red marker at END
      - red circle markers on any ANOMALY points (if detected)
    Saves an HTML file into outputs/maps/ and returns its path.
    """
    track = analysis.analyze_single_vessel(df, mmsi).dropna(subset=["lat", "lon"])
    if track.empty:
        raise ValueError(f"Vessel {mmsi} has no valid coordinates to map.")

    if filename is None:
        filename = f"vessel_{mmsi}_route.html"

    coords = list(zip(track["lat"], track["lon"]))
    center = [track["lat"].mean(), track["lon"].mean()]

    m = folium.Map(location=center, zoom_start=7, tiles="CartoDB positron")

    # Route line
    folium.PolyLine(coords, color="#2c7fb8", weight=3, opacity=0.8,
                    tooltip=f"Route of vessel {mmsi}").add_to(m)

    # Start marker (green) and End marker (red)
    folium.Marker(coords[0], tooltip="START",
                  icon=folium.Icon(color="green", icon="play")).add_to(m)
    folium.Marker(coords[-1], tooltip="END",
                  icon=folium.Icon(color="red", icon="stop")).add_to(m)

    # Highlight anomaly points if the column exists
    if "is_anomaly" in track.columns:
        anomalies = track[track["is_anomaly"]]
        for _, row in anomalies.iterrows():
            folium.CircleMarker(
                location=[row["lat"], row["lon"]],
                radius=6, color="red", fill=True, fill_opacity=0.9,
                tooltip=f"Anomaly: {row.get('anomaly_reason', 'flagged')}",
            ).add_to(m)

    out_path = config.OUTPUT_MAPS / filename
    m.save(str(out_path))
    print(f"Saved route map -> {out_path}")
    return out_path


def plot_position_heatmap(df, filename="position_heatmap.html", sample=20000):
    """
    Optional: a heatmap of ALL vessel positions to reveal busy shipping
    lanes. Samples the data if it is very large (keeps the map fast).
    """
    from folium.plugins import HeatMap
    pts = df.dropna(subset=["lat", "lon"])
    if len(pts) > sample:
        pts = pts.sample(sample, random_state=42)
    center = [pts["lat"].mean(), pts["lon"].mean()]
    m = folium.Map(location=center, zoom_start=6, tiles="CartoDB positron")
    HeatMap(list(zip(pts["lat"], pts["lon"])), radius=8, blur=6).add_to(m)
    out_path = config.OUTPUT_MAPS / filename
    m.save(str(out_path))
    print(f"Saved position heatmap -> {out_path}")
    return out_path


# ----------------------------------------------------------------------
# helper
# ----------------------------------------------------------------------
def _save(fig, filename):
    """Save a matplotlib figure into outputs/charts/ at good quality."""
    out_path = config.OUTPUT_CHARTS / filename
    fig.tight_layout()
    fig.savefig(out_path, dpi=120, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved chart -> {out_path}")
    return out_path
