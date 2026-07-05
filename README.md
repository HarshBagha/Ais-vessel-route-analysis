# 🚢 AIS Vessel Movement Cleaning & Route Analysis using Python

Clean, structure, and analyze raw maritime **AIS (Automatic Identification System)**
vessel-movement data — then detect anomalies and visualize vessel routes on
interactive maps.

---

## 🎯 Objective
Turn messy, real-world AIS pings into trustworthy vessel tracks, compute
movement metrics (distance, speed, heading change), flag suspicious behaviour
with transparent rules, and communicate the results through professional
charts and interactive maps.

## 🧩 Problem Statement
AIS data is broadcast by ships every few seconds and collected globally, but it
is **noisy**: duplicate messages, missing GPS fixes, impossible coordinates
(latitude 999), negative speeds, "not available" codes (heading 511), and GPS
"teleport" jumps. Before any maritime analytics — traffic monitoring, route
optimization, illegal-fishing or dark-vessel detection — the data must be
**cleaned, structured per vessel, and validated**. This project builds that
foundation and layers rule-based anomaly detection and route visualization on top.

## 📚 Dataset Source
This project is built around the **U.S. Marine Cadastre AIS** column format
(`MMSI, BaseDateTime, LAT, LON, SOG, COG, Heading, VesselName, VesselType,
Status`). See [Dataset options](#-dataset-options) below.

A **synthetic sample generator** is included, so the project runs end-to-end
even before you download real data.

## 🛠️ Tools & Technologies
| Purpose | Library |
|---|---|
| Data wrangling | **pandas**, **numpy** |
| Static charts | **matplotlib**, **seaborn** |
| Interactive charts | **plotly** |
| Interactive maps | **folium** |
| Distance | Haversine formula (vectorized with numpy) |
| Notebook | **jupyter** |
| Optional geospatial | geopandas, shapely |

---

## 🔁 Project Workflow
```
raw CSV
  └─▶ load_data()          standardize columns, parse datetime, sort per vessel
       └─▶ clean_ais_data() drop duplicates/invalid coords/bad speeds
            └─▶ engineer_features() time gaps, Haversine distance, speeds, turns
                 └─▶ detect_anomalies() rule-based flags + reasons
                      └─▶ create_vessel_summary() one row per vessel
                           └─▶ visualization  charts (PNG) + route map (HTML)
```

## 🧮 Key Features Created
| Feature | Meaning (plain English) |
|---|---|
| `time_diff_minutes` | Minutes since the vessel's previous ping |
| `distance_km` | Great-circle distance from the previous point (Haversine) |
| `calculated_speed_kmh` / `_knots` | Our own speed estimate = distance ÷ time |
| `speed_difference` | Gap between reported speed and our calculated speed |
| `heading_difference` | How sharply the ship turned (0–180°) |
| `is_large_time_gap` | Ping silence longer than 60 min |
| `is_unrealistic_speed` | Reported speed above 50 kn |
| `is_position_jump` | Implied speed between two points is impossible (>80 kn) |

## 📊 Visualizations
Saved to `outputs/charts/` (PNG) and `outputs/maps/` (HTML):
- Distribution of Speed Over Ground (SOG)
- Top 10 vessels by AIS records
- Top 10 vessels by distance travelled
- Time-gap distribution (with the 60-min threshold marked)
- Distance-between-points distribution
- Speed-over-time for a selected vessel
- **Interactive route map** (start/end markers, route line, anomaly points)
- Optional position **heatmap** of shipping lanes

## 📈 Results & Insights (example, from sample data)
- Cleaning removes the injected invalid rows (impossible coords, negative speed,
  duplicates) — typically a few percent of rows.
- A small fraction of pings are flagged as anomalies, dominated by
  **position jumps** and **unrealistic speeds** — exactly the GPS-error and
  spoofing patterns AIS analysts look for.
- The per-vessel summary table ranks vessels by distance travelled and average
  speed, giving an at-a-glance fleet overview.

*(Replace with your real numbers after running on an actual dataset.)*

---

## ▶️ How to Run the Project
```bash
# 1. (optional) create a virtual environment
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

# 2. install dependencies
pip install -r requirements.txt

# 3. generate the sample dataset (skip if you have real data in data/raw/)
python src/generate_sample_data.py

# 4. run the full pipeline
python main.py
#    or on a real file:
python main.py data/raw/your_ais_file.csv

# 5. explore interactively
jupyter notebook notebooks/ais_route_analysis.ipynb
```
Outputs appear in `data/processed/`, `outputs/charts/`, and `outputs/maps/`.

## 🗂️ Folder Structure
```
ais-vessel-route-analysis/
│── data/
│   ├── raw/            # original AIS CSVs (git-ignored)
│   └── processed/      # cleaned CSV + vessel_summary.csv
│── notebooks/          # ais_route_analysis.ipynb
│── src/                # modular Python code
│   ├── config.py
│   ├── data_loader.py
│   ├── cleaning.py
│   ├── features.py
│   ├── analysis.py
│   ├── anomaly.py
│   ├── visualization.py
│   └── generate_sample_data.py
│── outputs/
│   ├── charts/         # PNG charts
│   └── maps/           # interactive HTML maps
│── main.py             # end-to-end pipeline
│── requirements.txt
│── README.md
```

## 📥 Dataset Options
1. **Marine Cadastre AIS (NOAA / BOEM, USA)** — free, huge, official.
   Columns already match this project. https://marinecadastre.gov/ais/
2. **Danish Maritime Authority (DMA) AIS** — free European AIS archive.
   https://web.ais.dk/aisdata/
3. **Kaggle AIS datasets** — search "AIS ship tracking" for smaller,
   ready-to-download samples if you want something lightweight.

If your dataset uses different column names, just add the alias in
`src/config.py → COLUMN_ALIASES` and everything else keeps working.

## 🚀 Future Improvements
- Machine-learning anomaly detection (Isolation Forest / DBSCAN on speed+heading).
- Port-call and stop detection (cluster low-speed points).
- Trajectory compression (Douglas–Peucker) for lighter maps.
- GeoPandas + Shapely for spatial joins against ports / EEZ boundaries.
- Stream/large-file handling with chunked reads or Dask/Polars.

---
*Built as a portfolio data-science project. Contributions and feedback welcome.*
