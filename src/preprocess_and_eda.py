"""Stage 5: Data cleaning, feature engineering, exploratory data analysis, and static chart generation."""

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

from src.locations import INTERSECTION_COORDINATES

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DATA_PATH = BASE_DIR / "data" / "raw" / "Banglore_traffic_Dataset.csv"
PROCESSED_DATA_PATH = BASE_DIR / "data" / "processed" / "bengaluru_traffic_cleaned.csv"
EDA_SUMMARY_PATH = BASE_DIR / "data" / "processed" / "eda_summary.json"
CHARTS_DIR = BASE_DIR / "static" / "charts"


def classify_congestion(level: float) -> str:
    """Categorize congestion percentage into standard severity bands."""
    if level < 40:
        return "Low"
    if level < 70:
        return "Moderate"
    if level < 90:
        return "High"
    return "Severe"


def preprocess_dataset(raw_path: Path = RAW_DATA_PATH, out_path: Path = PROCESSED_DATA_PATH) -> tuple[pd.DataFrame, dict]:
    """Load, clean, enrich, and save the Bengaluru traffic dataset."""
    df_raw = pd.read_csv(raw_path)
    raw_rows = len(df_raw)
    missing_before = int(df_raw.isnull().sum().sum())
    duplicates_before = int(df_raw.duplicated().sum())

    df = df_raw.drop_duplicates().copy()
    # Strip string columns for consistency
    for col in ["Area Name", "Road/Intersection Name", "Weather Conditions", "Roadwork and Construction Activity"]:
        df[col] = df[col].astype(str).str.strip()

    # Parse dates and drop any invalid dates if present
    df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
    df = df.dropna(subset=["Date"]).sort_values("Date").reset_index(drop=True)

    # Handle any numeric missing values with group median if they ever occur
    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    for col in numeric_cols:
        if df[col].isnull().any():
            df[col] = df[col].fillna(df[col].median())

    # Feature engineering strictly from existing Date & Congestion Level columns
    df["Year"] = df["Date"].dt.year
    df["Month"] = df["Date"].dt.month
    df["Month_Name"] = df["Date"].dt.strftime("%b")
    df["Year_Month"] = df["Date"].dt.strftime("%Y-%m")
    df["Day_of_Week"] = df["Date"].dt.day_name()
    df["Day_Num"] = df["Date"].dt.dayofweek
    df["Is_Weekend"] = df["Day_Num"].isin([5, 6])
    df["Day_Type"] = np.where(df["Is_Weekend"], "Weekend", "Weekday")
    df["Congestion_Category"] = df["Congestion Level"].apply(classify_congestion)

    # Attach accurate Bengaluru coordinates
    df["Latitude"] = df.apply(
        lambda r: INTERSECTION_COORDINATES[(r["Area Name"], r["Road/Intersection Name"])]["lat"],
        axis=1,
    )
    df["Longitude"] = df.apply(
        lambda r: INTERSECTION_COORDINATES[(r["Area Name"], r["Road/Intersection Name"])]["lng"],
        axis=1,
    )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out_path, index=False)

    eda_summary = {
        "raw_rows": raw_rows,
        "cleaned_rows": int(len(df)),
        "columns_count": int(df.shape[1]),
        "missing_values_before": missing_before,
        "missing_values_after": int(df.isnull().sum().sum()),
        "duplicates_removed": duplicates_before,
        "date_min": df["Date"].min().strftime("%Y-%m-%d"),
        "date_max": df["Date"].max().strftime("%Y-%m-%d"),
        "areas": sorted(df["Area Name"].unique().tolist()),
        "intersections_count": int(df["Road/Intersection Name"].nunique()),
        "avg_traffic_volume": round(float(df["Traffic Volume"].mean()), 2),
        "avg_speed_kmh": round(float(df["Average Speed"].mean()), 2),
        "avg_congestion_level": round(float(df["Congestion Level"].mean()), 2),
        "total_incidents": int(df["Incident Reports"].sum()),
    }

    with open(EDA_SUMMARY_PATH, "w", encoding="utf-8") as f:
        json.dump(eda_summary, f, indent=2)

    return df, eda_summary


def generate_static_charts(df: pd.DataFrame, charts_dir: Path = CHARTS_DIR) -> list[str]:
    """Generate publication-quality Matplotlib and Seaborn static analytical charts."""
    charts_dir.mkdir(parents=True, exist_ok=True)
    sns.set_theme(style="whitegrid", palette="viridis")
    generated = []

    # 1. Area-wise Average Traffic Volume & Congestion
    fig, ax1 = plt.subplots(figsize=(10, 5.5), dpi=150)
    area_stats = (
        df.groupby("Area Name", as_index=False)
        .agg({"Traffic Volume": "mean", "Congestion Level": "mean"})
        .sort_values("Traffic Volume", ascending=False)
    )
    bars = sns.barplot(data=area_stats, x="Area Name", y="Traffic Volume", hue="Area Name", palette="crest", legend=False, ax=ax1)
    ax1.set_title("Bengaluru Area-Wise Average Traffic Volume & Congestion Level", fontsize=13, fontweight="bold", pad=12)
    ax1.set_xlabel("Bengaluru Area", fontsize=10)
    ax1.set_ylabel("Avg Daily Traffic Volume (Vehicles)", fontsize=10, color="#1d4ed8")
    plt.xticks(rotation=25, ha="right")

    ax2 = ax1.twinx()
    ax2.plot(range(len(area_stats)), area_stats["Congestion Level"], color="#ef4444", marker="o", linewidth=2.2, label="Avg Congestion (%)")
    ax2.set_ylabel("Avg Congestion Level (%)", fontsize=10, color="#ef4444")
    ax2.set_ylim(0, 110)
    ax2.grid(False)
    fig.tight_layout()
    p1 = charts_dir / "area_traffic_congestion.png"
    fig.savefig(p1)
    plt.close(fig)
    generated.append(p1.name)

    # 2. Correlation Heatmap of Key Traffic Indicators
    corr_cols = [
        "Traffic Volume",
        "Average Speed",
        "Travel Time Index",
        "Congestion Level",
        "Road Capacity Utilization",
        "Incident Reports",
        "Environmental Impact",
        "Public Transport Usage",
        "Parking Usage",
        "Pedestrian and Cyclist Count",
    ]
    corr_matrix = df[corr_cols].corr()
    fig, ax = plt.subplots(figsize=(10.5, 8), dpi=150)
    sns.heatmap(corr_matrix, annot=True, fmt=".2f", cmap="RdYlBu_r", center=0, linewidths=0.5, square=True, ax=ax)
    ax.set_title("Correlation Matrix of Bengaluru Traffic & Transportation Indicators", fontsize=13, fontweight="bold", pad=12)
    plt.xticks(rotation=35, ha="right", fontsize=8.5)
    plt.yticks(fontsize=8.5)
    fig.tight_layout()
    p2 = charts_dir / "correlation_heatmap.png"
    fig.savefig(p2)
    plt.close(fig)
    generated.append(p2.name)

    # 3. Weather & Roadwork Impact on Average Speed
    fig, ax = plt.subplots(figsize=(10, 5.5), dpi=150)
    sns.boxplot(
        data=df,
        x="Weather Conditions",
        y="Average Speed",
        hue="Roadwork and Construction Activity",
        palette={"No": "#0ea5e9", "Yes": "#f97316"},
        ax=ax,
    )
    ax.set_title("Average Vehicle Speed by Weather Conditions & Roadwork Activity", fontsize=13, fontweight="bold", pad=12)
    ax.set_xlabel("Weather Conditions", fontsize=10)
    ax.set_ylabel("Average Speed (km/h)", fontsize=10)
    ax.legend(title="Roadwork Active")
    fig.tight_layout()
    p3 = charts_dir / "weather_roadwork_impact.png"
    fig.savefig(p3)
    plt.close(fig)
    generated.append(p3.name)

    # 4. Monthly Traffic Volume Trajectory
    monthly = df.groupby("Year_Month", as_index=False)["Traffic Volume"].mean()
    fig, ax = plt.subplots(figsize=(11, 5), dpi=150)
    sns.lineplot(data=monthly, x="Year_Month", y="Traffic Volume", marker="o", color="#6366f1", linewidth=2.2, ax=ax)
    ax.fill_between(range(len(monthly)), monthly["Traffic Volume"], color="#6366f1", alpha=0.12)
    ax.set_title("Monthly Average Traffic Volume Trend (Jan 2022 – Aug 2024)", fontsize=13, fontweight="bold", pad=12)
    ax.set_xlabel("Year-Month", fontsize=10)
    ax.set_ylabel("Mean Traffic Volume", fontsize=10)
    plt.xticks(rotation=45, ha="right", fontsize=8)
    fig.tight_layout()
    p4 = charts_dir / "monthly_trend_seaborn.png"
    fig.savefig(p4)
    plt.close(fig)
    generated.append(p4.name)

    return generated


if __name__ == "__main__":
    cleaned_df, summary = preprocess_dataset()
    charts = generate_static_charts(cleaned_df)
    print("EDA_SUMMARY:", json.dumps(summary, indent=2))
    print("CHARTS_GENERATED:", charts)
