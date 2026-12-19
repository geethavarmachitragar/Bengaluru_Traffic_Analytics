"""Flask backend application for the Bengaluru Traffic & Transportation Analysis Dashboard."""

import io
import json
import os
from pathlib import Path

from flask import Flask, Response, jsonify, render_template, request

from src.analytics import (
    get_congestion_data,
    get_location_data,
    get_map_data,
    get_overview_data,
    get_peak_periods_data,
    get_transportation_data,
    get_trends_data,
)
from src.data_service import filter_dataframe, get_filter_options
from src.mapillary_service import fetch_street_imagery
from src.report_service import generate_markdown_report

BASE_DIR = Path(__file__).resolve().parent
EDA_SUMMARY_PATH = BASE_DIR / "data" / "processed" / "eda_summary.json"

app = Flask(__name__)


def _extract_filters() -> dict:
    return {
        "start_date": request.args.get("start_date") or None,
        "end_date": request.args.get("end_date") or None,
        "area": request.args.get("area") or "All",
        "road": request.args.get("road") or "All",
        "weather": request.args.get("weather") or "All",
        "roadwork": request.args.get("roadwork") or "All",
    }


def _get_filtered_df():
    filters = _extract_filters()
    return filter_dataframe(**filters), filters


@app.route("/")
def index():
    """Render the main interactive dashboard."""
    return render_template("index.html")


@app.route("/api/filters")
def api_filters():
    """Return available filter bounds and options."""
    return jsonify(get_filter_options())


@app.route("/api/eda-summary")
def api_eda_summary():
    """Return preprocessing & EDA summary metadata."""
    if EDA_SUMMARY_PATH.exists():
        with open(EDA_SUMMARY_PATH, "r", encoding="utf-8") as f:
            return jsonify(json.load(f))
    return jsonify({"error": "EDA summary not found"}), 404


@app.route("/api/overview")
def api_overview():
    df, _ = _get_filtered_df()
    return jsonify(get_overview_data(df))


@app.route("/api/locations")
def api_locations():
    df, _ = _get_filtered_df()
    return jsonify(get_location_data(df))


@app.route("/api/peaks")
def api_peaks():
    df, _ = _get_filtered_df()
    return jsonify(get_peak_periods_data(df))


@app.route("/api/trends")
def api_trends():
    df, _ = _get_filtered_df()
    return jsonify(get_trends_data(df))


@app.route("/api/congestion")
def api_congestion():
    df, _ = _get_filtered_df()
    return jsonify(get_congestion_data(df))


@app.route("/api/transportation")
def api_transportation():
    df, _ = _get_filtered_df()
    return jsonify(get_transportation_data(df))


@app.route("/api/map")
def api_map():
    df, _ = _get_filtered_df()
    return jsonify(get_map_data(df))


@app.route("/api/street-imagery")
def api_street_imagery():
    """Fetch real street-level imagery from Mapillary for given coordinates."""
    try:
        lat = float(request.args.get("lat", "12.9716"))
        lng = float(request.args.get("lng", "77.5946"))
    except ValueError:
        return jsonify({"status": "error", "message": "Invalid coordinates."}), 400
    return jsonify(fetch_street_imagery(lat=lat, lng=lng))


@app.route("/api/report/csv")
def api_report_csv():
    """Download the filtered dataset as a CSV file."""
    df, _ = _get_filtered_df()
    buf = io.StringIO()
    df.to_csv(buf, index=False)
    return Response(
        buf.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=bengaluru_traffic_filtered.csv"},
    )


@app.route("/api/report/markdown")
def api_report_markdown():
    """Download a formatted analytical report in Markdown."""
    df, filters = _get_filtered_df()
    report_md = generate_markdown_report(df, filters)
    return Response(
        report_md,
        mimetype="text/markdown",
        headers={"Content-Disposition": "attachment; filename=bengaluru_traffic_report.md"},
    )


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(debug=True, host="127.0.0.1", port=port)
