"""
config.py
---------
Central place for all "settings" of the project.

Keeping thresholds and column names in ONE file means:
- You do not hunt through the code to change a number.
- Every module (cleaning, features, anomaly) reads the SAME rules.

Beginner tip: think of this file as the project's control panel.
"""

from pathlib import Path

# ----------------------------------------------------------------------
# 1. FOLDER PATHS
#    We build absolute paths from this file's location so the project
#    runs no matter which folder you launch Python from.
# ----------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parents[1]   # ais-vessel-route-analysis/

DATA_RAW = PROJECT_ROOT / "data" / "raw"
DATA_PROCESSED = PROJECT_ROOT / "data" / "processed"
OUTPUT_CHARTS = PROJECT_ROOT / "outputs" / "charts"
OUTPUT_MAPS = PROJECT_ROOT / "outputs" / "maps"

# Make sure output folders exist (safe to call every run)
for _folder in (DATA_PROCESSED, OUTPUT_CHARTS, OUTPUT_MAPS):
    _folder.mkdir(parents=True, exist_ok=True)


# ----------------------------------------------------------------------
# 2. STANDARD COLUMN NAMES
#    We rename every dataset into these names so the rest of the code
#    never has to worry about "LAT" vs "Latitude" vs "lat".
# ----------------------------------------------------------------------
STANDARD_COLUMNS = [
    "mmsi",          # unique vessel ID (like a ship's phone number)
    "timestamp",     # date + time of the AIS ping
    "lat",           # latitude  (-90 .. 90)
    "lon",           # longitude (-180 .. 180)
    "sog",           # speed over ground (knots)
    "cog",           # course over ground (degrees, direction of travel)
    "heading",       # where the ship's nose points (degrees)
    "vessel_name",   # optional
    "vessel_type",   # optional
    "status",        # optional (e.g. under way, at anchor)
]

# COLUMN_ALIASES maps many possible raw names -> our standard name.
# Add more aliases here if your dataset uses different spellings.
COLUMN_ALIASES = {
    "mmsi":        ["mmsi", "MMSI"],
    "timestamp":   ["basedatetime", "BaseDateTime", "timestamp", "time",
                    "datetime", "date_time", "t"],
    "lat":         ["lat", "LAT", "latitude", "Latitude", "y"],
    "lon":         ["lon", "LON", "longitude", "Longitude", "long", "x"],
    "sog":         ["sog", "SOG", "speed", "speed_over_ground"],
    "cog":         ["cog", "COG", "course", "course_over_ground"],
    "heading":     ["heading", "Heading", "head", "true_heading"],
    "vessel_name": ["vesselname", "VesselName", "vessel_name", "name", "shipname"],
    "vessel_type": ["vesseltype", "VesselType", "vessel_type", "type", "shiptype"],
    "status":      ["status", "Status", "navstatus", "navigational_status"],
}


# ----------------------------------------------------------------------
# 3. CLEANING & ANOMALY THRESHOLDS
#    These are the "rules" for what counts as valid or suspicious.
#    Change them here and the whole pipeline updates.
# ----------------------------------------------------------------------
# Valid physical ranges
LAT_MIN, LAT_MAX = -90.0, 90.0
LON_MIN, LON_MAX = -180.0, 180.0
HEADING_MIN, HEADING_MAX = 0.0, 360.0     # 511 is the AIS "not available" code
COG_MIN, COG_MAX = 0.0, 360.0

# Speed sanity limits (knots). Most commercial ships stay well under 40 kn.
MAX_REALISTIC_SOG_KNOTS = 60.0            # above this = almost certainly bad data

# Anomaly rule thresholds
LARGE_TIME_GAP_MIN = 60.0                 # gap > 60 min between pings
UNREALISTIC_SPEED_KNOTS = 50.0            # reported/calculated speed too high
POSITION_JUMP_SPEED_KNOTS = 80.0          # implied speed between 2 points too high
SHARP_HEADING_CHANGE_DEG = 120.0          # turn > 120 deg between consecutive pings

# Unit conversion constant
KM_PER_NAUTICAL_MILE = 1.852              # 1 knot = 1.852 km/h
