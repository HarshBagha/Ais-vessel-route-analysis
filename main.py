"""
main.py
-------
End-to-end pipeline that ties every module together and produces all
outputs (cleaned CSV, summary table, charts, and an interactive map).

Run from the project root:

    python main.py                       # uses data/raw/ais_sample.csv
    python main.py data/raw/your_ais.csv # use a real dataset

If no CSV is given and no sample exists, it generates a synthetic one.
"""

import sys
from pathlib import Path

from src import config
from src.data_loader import load_data
from src.cleaning import clean_ais_data, save_clean_data
from src.features import engineer_features
from src.anomaly import detect_anomalies, anomaly_summary, print_anomaly_summary
from src.analysis import (
    count_unique_vessels, create_vessel_summary, save_vessel_summary,
    pick_busiest_vessel,
)
from src import visualization as viz


def resolve_input_path(argv):
    """Decide which CSV to use; generate a sample if needed."""
    if len(argv) > 1:
        return Path(argv[1])

    sample = config.DATA_RAW / "ais_sample.csv"
    if not sample.exists():
        print("No input given and no sample found -> generating sample data...")
        from src.generate_sample_data import generate
        generate()
    return sample


def run_pipeline(csv_path):
    print(f"\nSTEP 1/6  Loading data from {csv_path}")
    df = load_data(csv_path)

    print("\nSTEP 2/6  Cleaning data")
    df = clean_ais_data(df)
    save_clean_data(df)

    print("\nSTEP 3/6  Engineering movement features")
    df = engineer_features(df)

    print("\nSTEP 4/6  Detecting anomalies")
    df = detect_anomalies(df)
    print_anomaly_summary(anomaly_summary(df))

    print("\nSTEP 5/6  Building vessel summary")
    print(f"Unique vessels: {count_unique_vessels(df)}")
    summary = create_vessel_summary(df)
    save_vessel_summary(summary)
    print(summary.head(10).to_string(index=False))

    print("\nSTEP 6/6  Creating charts and route map")
    viz.plot_speed_distribution(df)
    viz.plot_top_vessels_by_records(df)
    viz.plot_top_vessels_by_distance(df)
    viz.plot_time_gap_distribution(df)
    viz.plot_distance_distribution(df)
    viz.plot_vessel_type_distribution(df)

    # Pick the busiest vessel for the detailed route views
    focus_mmsi = pick_busiest_vessel(df)
    print(f"Detailed views for busiest vessel: {focus_mmsi}")
    viz.plot_vessel_speed_over_time(df, focus_mmsi)
    viz.plot_selected_vessel_route(df, focus_mmsi,
                                   filename="selected_vessel_route.html")
    viz.plot_position_heatmap(df)

    print("\nDONE. Check the outputs/ folder for charts and maps.")
    return df, summary


if __name__ == "__main__":
    input_path = resolve_input_path(sys.argv)
    run_pipeline(input_path)
