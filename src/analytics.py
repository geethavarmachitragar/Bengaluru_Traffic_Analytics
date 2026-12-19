"""Analytics computation module for all Bengaluru Traffic Dashboard views."""

import numpy as np
import pandas as pd

from src.locations import BENGALURU_CENTER

WEEKDAY_ORDER = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def _empty_response() -> dict:
    return {"empty": True, "message": "No records match the current filter selection."}


def get_overview_data(df: pd.DataFrame) -> dict:
    """Module 2: Traffic Overview KPIs, top hotspots, and key statistical insights."""
    if df.empty:
        return _empty_response()

    area_summary = (
        df.groupby("Area Name", as_index=False)
        .agg(
            avg_volume=("Traffic Volume", "mean"),
            avg_speed=("Average Speed", "mean"),
            avg_congestion=("Congestion Level", "mean"),
            total_incidents=("Incident Reports", "sum"),
            records=("Traffic Volume", "count"),
        )
        .round(2)
        .sort_values("avg_volume", ascending=False)
    )

    road_summary = (
        df.groupby(["Area Name", "Road/Intersection Name"], as_index=False)
        .agg(
            avg_volume=("Traffic Volume", "mean"),
            avg_congestion=("Congestion Level", "mean"),
            avg_speed=("Average Speed", "mean"),
        )
        .round(2)
        .sort_values("avg_volume", ascending=False)
    )

    top_area = area_summary.iloc[0]
    top_cong = area_summary.sort_values("avg_congestion", ascending=False).iloc[0]
    top_road = road_summary.iloc[0]
    corr_vol_cong = round(float(df["Traffic Volume"].corr(df["Congestion Level"])), 3)
    corr_vol_speed = round(float(df["Traffic Volume"].corr(df["Average Speed"])), 3)

    insights = [
        f"{top_area['Area Name']} records the highest average daily volume at {top_area['avg_volume']:,.0f} vehicles.",
        f"{top_cong['Area Name']} experiences the highest average congestion at {top_cong['avg_congestion']:.1f}%.",
        f"{top_road['Road/Intersection Name']} ({top_road['Area Name']}) is the busiest corridor ({top_road['avg_volume']:,.0f} avg vehicles/day).",
        f"Traffic volume correlates strongly with congestion (r = {corr_vol_cong}) and inversely with speed (r = {corr_vol_speed}).",
    ]

    return {
        "empty": False,
        "kpis": {
            "total_records": int(len(df)),
            "avg_volume": round(float(df["Traffic Volume"].mean()), 1),
            "max_volume": int(df["Traffic Volume"].max()),
            "avg_speed": round(float(df["Average Speed"].mean()), 2),
            "avg_congestion": round(float(df["Congestion Level"].mean()), 2),
            "avg_tti": round(float(df["Travel Time Index"].mean()), 3),
            "avg_capacity_util": round(float(df["Road Capacity Utilization"].mean()), 2),
            "total_incidents": int(df["Incident Reports"].sum()),
        },
        "area_summary": area_summary.to_dict(orient="records"),
        "top_roads": road_summary.head(8).to_dict(orient="records"),
        "insights": insights,
    }


def get_location_data(df: pd.DataFrame) -> dict:
    """Module 3: Location-based traffic volume, speed, and congestion comparisons."""
    if df.empty:
        return _empty_response()

    area_stats = (
        df.groupby("Area Name", as_index=False)
        .agg(
            avg_volume=("Traffic Volume", "mean"),
            median_volume=("Traffic Volume", "median"),
            avg_speed=("Average Speed", "mean"),
            avg_congestion=("Congestion Level", "mean"),
            avg_capacity=("Road Capacity Utilization", "mean"),
            total_incidents=("Incident Reports", "sum"),
            records=("Traffic Volume", "count"),
        )
        .round(2)
        .sort_values("avg_volume", ascending=False)
    )

    road_stats = (
        df.groupby(["Area Name", "Road/Intersection Name"], as_index=False)
        .agg(
            avg_volume=("Traffic Volume", "mean"),
            avg_speed=("Average Speed", "mean"),
            avg_congestion=("Congestion Level", "mean"),
            avg_tti=("Travel Time Index", "mean"),
            total_incidents=("Incident Reports", "sum"),
            records=("Traffic Volume", "count"),
        )
        .round(2)
        .sort_values("avg_congestion", ascending=False)
    )

    return {
        "empty": False,
        "area_stats": area_stats.to_dict(orient="records"),
        "road_stats": road_stats.to_dict(orient="records"),
    }


def get_peak_periods_data(df: pd.DataFrame) -> dict:
    """
    Module 4a: Peak traffic period analysis based on actual daily granularity.
    Note: Dataset records are daily (Date); no hourly timestamp column exists.
    """
    if df.empty:
        return _empty_response()

    dow_stats = (
        df.groupby("Day_of_Week", as_index=False)
        .agg(
            avg_volume=("Traffic Volume", "mean"),
            avg_speed=("Average Speed", "mean"),
            avg_congestion=("Congestion Level", "mean"),
            total_incidents=("Incident Reports", "sum"),
        )
        .round(2)
    )
    dow_stats["Day_of_Week"] = pd.Categorical(dow_stats["Day_of_Week"], categories=WEEKDAY_ORDER, ordered=True)
    dow_stats = dow_stats.sort_values("Day_of_Week")
    dow_stats["Day_of_Week"] = dow_stats["Day_of_Week"].astype(str)

    day_type_stats = (
        df.groupby("Day_Type", as_index=False)
        .agg(
            avg_volume=("Traffic Volume", "mean"),
            avg_speed=("Average Speed", "mean"),
            avg_congestion=("Congestion Level", "mean"),
            avg_tti=("Travel Time Index", "mean"),
            records=("Traffic Volume", "count"),
        )
        .round(2)
    )

    top_peak_days = (
        df.sort_values("Traffic Volume", ascending=False)
        .head(12)[["Date", "Area Name", "Road/Intersection Name", "Traffic Volume", "Average Speed", "Congestion Level", "Weather Conditions"]]
        .copy()
    )
    top_peak_days["Date"] = top_peak_days["Date"].dt.strftime("%Y-%m-%d")

    return {
        "empty": False,
        "granularity_note": "Dataset provides daily observations (YYYY-MM-DD) without hour-of-day timestamps; peak analysis reflects peak dates, day-of-week patterns, and weekday vs. weekend comparisons.",
        "dow_stats": dow_stats.to_dict(orient="records"),
        "day_type_stats": day_type_stats.to_dict(orient="records"),
        "top_peak_days": top_peak_days.to_dict(orient="records"),
    }


def get_trends_data(df: pd.DataFrame) -> dict:
    """Module 4b: Daily, Weekly, and Monthly traffic trends."""
    if df.empty:
        return _empty_response()

    daily = (
        df.groupby("Date", as_index=False)
        .agg(
            avg_volume=("Traffic Volume", "mean"),
            avg_speed=("Average Speed", "mean"),
            avg_congestion=("Congestion Level", "mean"),
        )
        .sort_values("Date")
        .round(2)
    )
    daily["Date"] = daily["Date"].dt.strftime("%Y-%m-%d")

    weekly_df = df.set_index("Date").resample("W").agg({
        "Traffic Volume": "mean",
        "Average Speed": "mean",
        "Congestion Level": "mean",
    }).dropna().reset_index().round(2)
    weekly_df["Week"] = weekly_df["Date"].dt.strftime("%Y-%m-%d")

    monthly = (
        df.groupby("Year_Month", as_index=False)
        .agg(
            avg_volume=("Traffic Volume", "mean"),
            avg_speed=("Average Speed", "mean"),
            avg_congestion=("Congestion Level", "mean"),
            total_incidents=("Incident Reports", "sum"),
        )
        .sort_values("Year_Month")
        .round(2)
    )

    return {
        "empty": False,
        "daily": daily.to_dict(orient="records"),
        "weekly": weekly_df[["Week", "Traffic Volume", "Average Speed", "Congestion Level"]].rename(
            columns={"Traffic Volume": "avg_volume", "Average Speed": "avg_speed", "Congestion Level": "avg_congestion"}
        ).to_dict(orient="records"),
        "monthly": monthly.to_dict(orient="records"),
    }


def get_congestion_data(df: pd.DataFrame) -> dict:
    """Module 5: Congestion severity breakdown, capacity utilization, and incident impact."""
    if df.empty:
        return _empty_response()

    cat_order = ["Low", "Moderate", "High", "Severe"]
    cat_counts = (
        df["Congestion_Category"]
        .value_counts()
        .reindex(cat_order, fill_value=0)
        .reset_index()
    )
    cat_counts.columns = ["category", "count"]

    # Sample up to 800 points deterministically for smooth scatter rendering
    sample_df = df.iloc[:: max(1, len(df) // 800)].copy()
    scatter_points = sample_df[[
        "Area Name",
        "Road/Intersection Name",
        "Traffic Volume",
        "Average Speed",
        "Congestion Level",
        "Travel Time Index",
        "Road Capacity Utilization",
    ]].round(2).to_dict(orient="records")

    incident_impact = (
        df.groupby("Incident Reports", as_index=False)
        .agg(
            avg_congestion=("Congestion Level", "mean"),
            avg_speed=("Average Speed", "mean"),
            records=("Traffic Volume", "count"),
        )
        .round(2)
        .sort_values("Incident Reports")
    )

    return {
        "empty": False,
        "category_counts": cat_counts.to_dict(orient="records"),
        "scatter_points": scatter_points,
        "incident_impact": incident_impact.to_dict(orient="records"),
    }


def get_transportation_data(df: pd.DataFrame) -> dict:
    """Module 6: Public transport, parking, pedestrian/cyclist, signal compliance, weather & roadwork."""
    if df.empty:
        return _empty_response()

    area_transport = (
        df.groupby("Area Name", as_index=False)
        .agg(
            public_transport=("Public Transport Usage", "mean"),
            parking_usage=("Parking Usage", "mean"),
            signal_compliance=("Traffic Signal Compliance", "mean"),
            pedestrian_cyclist=("Pedestrian and Cyclist Count", "mean"),
            env_impact=("Environmental Impact", "mean"),
        )
        .round(2)
        .sort_values("public_transport", ascending=False)
    )

    weather_stats = (
        df.groupby("Weather Conditions", as_index=False)
        .agg(
            avg_volume=("Traffic Volume", "mean"),
            avg_speed=("Average Speed", "mean"),
            avg_congestion=("Congestion Level", "mean"),
            total_incidents=("Incident Reports", "sum"),
            records=("Traffic Volume", "count"),
        )
        .round(2)
        .sort_values("avg_congestion", ascending=False)
    )

    roadwork_stats = (
        df.groupby("Roadwork and Construction Activity", as_index=False)
        .agg(
            avg_volume=("Traffic Volume", "mean"),
            avg_speed=("Average Speed", "mean"),
            avg_congestion=("Congestion Level", "mean"),
            avg_tti=("Travel Time Index", "mean"),
            records=("Traffic Volume", "count"),
        )
        .round(2)
    )

    return {
        "empty": False,
        "area_transport": area_transport.to_dict(orient="records"),
        "weather_stats": weather_stats.to_dict(orient="records"),
        "roadwork_stats": roadwork_stats.to_dict(orient="records"),
    }


def get_map_data(df: pd.DataFrame) -> dict:
    """Module 7: Geographical markers and heatmap points for Bengaluru intersections."""
    if df.empty:
        return {"empty": False, "center": BENGALURU_CENTER, "markers": [], "heatmap": []}

    grouped = (
        df.groupby(["Area Name", "Road/Intersection Name", "Latitude", "Longitude"], as_index=False)
        .agg(
            avg_volume=("Traffic Volume", "mean"),
            avg_speed=("Average Speed", "mean"),
            avg_congestion=("Congestion Level", "mean"),
            avg_tti=("Travel Time Index", "mean"),
            avg_capacity=("Road Capacity Utilization", "mean"),
            public_transport=("Public Transport Usage", "mean"),
            parking_usage=("Parking Usage", "mean"),
            total_incidents=("Incident Reports", "sum"),
            records=("Traffic Volume", "count"),
        )
        .round(2)
        .sort_values("avg_congestion", ascending=False)
    )

    markers = []
    heatmap = []
    for _, row in grouped.iterrows():
        cong = float(row["avg_congestion"])
        if cong >= 85:
            severity = "Severe"
            color = "#ef4444"
        elif cong >= 70:
            severity = "High"
            color = "#f97316"
        elif cong >= 45:
            severity = "Moderate"
            color = "#eab308"
        else:
            severity = "Low"
            color = "#22c55e"

        item = row.to_dict()
        item["severity"] = severity
        item["color"] = color
        markers.append(item)
        heatmap.append([float(row["Latitude"]), float(row["Longitude"]), round(cong / 100.0, 3)])

    return {
        "empty": False,
        "center": BENGALURU_CENTER,
        "markers": markers,
        "heatmap": heatmap,
    }
