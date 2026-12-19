# Bengaluru Traffic & Transportation Data Analysis Dashboard

An interactive, modular Flask analytics dashboard for exploring Bengaluru traffic volume, average speed, congestion patterns, transportation indicators, OpenStreetMap geospatial heatmaps, and Mapillary street-level road imagery.

## Project Structure

```text
Bengaluru_Traffic_Analytics/
├── app.py                          # Flask application & REST API endpoints
├── requirements.txt                # Isolated Python dependencies
├── .env.example                    # Optional Mapillary API token configuration
├── data/
│   ├── raw/
│   │   └── Banglore_traffic_Dataset.csv
│   └── processed/
│       ├── bengaluru_traffic_cleaned.csv
│       └── eda_summary.json
├── src/
│   ├── locations.py                # Bengaluru intersection coordinates
│   ├── preprocess_and_eda.py       # Data cleaning, feature engineering, Seaborn/Matplotlib EDA
│   ├── data_service.py             # Dataset loader & global filter engine
│   ├── analytics.py                # KPI, trend, congestion & map analytics
│   ├── mapillary_service.py        # Mapillary Graph API v4 street-level imagery service
│   └── report_service.py           # Markdown & CSV report generator
├── static/
│   ├── charts/                     # Generated Matplotlib/Seaborn PNGs
│   ├── css/style.css               # Dashboard styling
│   └── js/dashboard.js             # Plotly, Leaflet.js & Mapillary frontend logic
└── templates/
    └── index.html                  # Main dashboard UI
```

## Setup & Execution (Isolated Virtual Environment)

All commands should be run inside `d:\Traffic_And_Transportation_Analysis\Bengaluru_Traffic_Analytics` using the project's `venv`:

1. **Activate the virtual environment (PowerShell):**
   ```powershell
   cd d:\Traffic_And_Transportation_Analysis\Bengaluru_Traffic_Analytics
   .\venv\Scripts\Activate.ps1
   ```

2. **(Optional) Re-run Preprocessing & EDA Static Charts:**
   ```powershell
   python -m src.preprocess_and_eda
   ```

3. **(Optional) Enable Live Mapillary Street-Level Imagery:**
   Set your Mapillary Graph API v4 client token before starting Flask:
   ```powershell
   $env:MAPILLARY_ACCESS_TOKEN = "your_mapillary_client_token"
   ```
   *(If unset, the Street-Level Imagery module honestly reports the missing token and provides a direct link to open the coordinates in the Mapillary web app—ordinary map tiles are never substituted.)*

4. **Start the Flask Dashboard Server:**
   ```powershell
   python app.py

   or(use below one to run)THIS LINE IS CUSTOM

    .\venv\Scripts\python.exe app.py
   ```
   *(If port `5000` is already used by another local project, run on another port such as `5050`: `$env:PORT = "5050"; .\venv\Scripts\python.exe app.py`)*

   Once the server is running locally, open `http://127.0.0.1:5000` (or `http://127.0.0.1:5050` if you set `PORT`) in your browser.
