"""
data_loader.py
--------------
Step 4 of the project: LOAD the raw AIS CSV and get it into a clean,
standard shape that every other module understands.

What this module does:
  1. Read the CSV into a pandas DataFrame.
  2. Rename messy real-world columns into our standard names.
  3. Convert the timestamp text into a real datetime.
  4. Sort by vessel (mmsi) then time so each vessel's track is in order.
  5. Print a quick health report (shape, missing values, duplicates).
"""

import pandas as pd

# When run as a script (python src/data_loader.py) vs imported as a package,
# the import path differs. This try/except supports both.
try:
    from . import config
except ImportError:  # pragma: no cover
    import config


def _build_rename_map(df_columns):
    """
    Look at the columns actually present in the CSV and build a
    {raw_name: standard_name} dictionary using config.COLUMN_ALIASES.

    We compare in lower-case so "LAT", "Lat" and "lat" all match.
    """
    lower_to_actual = {c.lower(): c for c in df_columns}
    rename_map = {}

    for standard_name, aliases in config.COLUMN_ALIASES.items():
        for alias in aliases:
            actual = lower_to_actual.get(alias.lower())
            if actual is not None:
                rename_map[actual] = standard_name
                break  # first matching alias wins
    return rename_map


def standardize_columns(df):
    """
    Rename columns to the project's standard names and add any missing
    OPTIONAL columns as empty, so downstream code never crashes on a
    missing column.
    """
    rename_map = _build_rename_map(df.columns)
    df = df.rename(columns=rename_map)

    # Required columns must exist. If not, tell the user clearly.
    required = ["mmsi", "timestamp", "lat", "lon"]
    missing_required = [c for c in required if c not in df.columns]
    if missing_required:
        raise ValueError(
            f"Could not find required column(s): {missing_required}. "
            f"Found columns: {list(df.columns)}. "
            f"Add the correct alias in config.COLUMN_ALIASES."
        )

    # Optional columns: create them empty if absent (fallback logic).
    for col in config.STANDARD_COLUMNS:
        if col not in df.columns:
            df[col] = pd.NA

    # Keep only the standard columns, in a predictable order.
    df = df[config.STANDARD_COLUMNS]
    return df


def data_health_report(df):
    """Print a quick, human-readable summary of the dataset."""
    print("=" * 55)
    print("DATA HEALTH REPORT")
    print("=" * 55)
    print(f"Rows x Columns : {df.shape[0]:,} x {df.shape[1]}")
    print(f"Columns        : {list(df.columns)}")
    print(f"Duplicate rows : {df.duplicated().sum():,}")
    print("\nMissing values per column:")
    print(df.isna().sum().to_string())
    print("\nData types:")
    print(df.dtypes.to_string())
    print("=" * 55)


def load_data(csv_path, nrows=None, verbose=True):
    """
    Main entry point for loading AIS data.

    Parameters
    ----------
    csv_path : str or Path
        Path to the raw AIS CSV file.
    nrows : int, optional
        Read only the first N rows. Handy for testing on a huge file.
    verbose : bool
        If True, print the health report.

    Returns
    -------
    pandas.DataFrame with standardized columns, sorted by (mmsi, timestamp).
    """
    # low_memory=False avoids dtype-guessing warnings on big files.
    df = pd.read_csv(csv_path, nrows=nrows, low_memory=False)

    df = standardize_columns(df)

    # Convert timestamp text -> real datetime. errors="coerce" turns any
    # unparseable value into NaT (missing) instead of crashing.
    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")

    # Make numeric columns actually numeric (some CSVs store them as text).
    for col in ["lat", "lon", "sog", "cog", "heading"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    # Sort so every vessel's pings are in time order (critical for features).
    df = df.sort_values(["mmsi", "timestamp"]).reset_index(drop=True)

    if verbose:
        data_health_report(df)

    return df


if __name__ == "__main__":
    # Quick manual test: python src/data_loader.py
    sample = config.DATA_RAW / "ais_sample.csv"
    if sample.exists():
        load_data(sample, nrows=5000)
    else:
        print(f"No sample file at {sample}. "
              f"Run: python src/generate_sample_data.py first.")
