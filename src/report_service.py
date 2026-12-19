"""Report generation service for downloadable CSV and analytical summary reports."""

from datetime import datetime
import pandas as pd


def generate_markdown_report(df: pd.DataFrame, filters: dict) -> str:
    """Create a comprehensive Markdown analytical report from the filtered dataset."""
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    if df.empty:
        return f"# Bengaluru Traffic & Transportation Analysis Report\n\nGenerated: {now_str}\n\nNo records match the selected filters."

    top_area = df.groupby("Area Name")["Traffic Volume"].mean().idxmax()
    top_area_vol = df.groupby("Area Name")["Traffic Volume"].mean().max()
    most_congested_area = df.groupby("Area Name")["Congestion Level"].mean().idxmax()
    most_congested_val = df.groupby("Area Name")["Congestion Level"].mean().max()
    top_road = df.groupby("Road/Intersection Name")["Traffic Volume"].mean().idxmax()
    top_road_vol = df.groupby("Road/Intersection Name")["Traffic Volume"].mean().max()

    area_table = (
        df.groupby("Area Name")
        .agg(
            Records=("Traffic Volume", "count"),
            Avg_Volume=("Traffic Volume", "mean"),
            Avg_Speed=("Average Speed", "mean"),
            Avg_Congestion=("Congestion Level", "mean"),
            Total_Incidents=("Incident Reports", "sum"),
        )
        .round(2)
        .sort_values("Avg_Volume", ascending=False)
    )

    lines = [
        "# Bengaluru Traffic & Transportation Analysis Report",
        f"**Generated:** {now_str}",
        f"**Date Range:** {df['Date'].min().strftime('%Y-%m-%d')} to {df['Date'].max().strftime('%Y-%m-%d')}",
        f"**Active Filters:** Area={filters.get('area', 'All')}, Road={filters.get('road', 'All')}, Weather={filters.get('weather', 'All')}, Roadwork={filters.get('roadwork', 'All')}",
        "",
        "## 1. Executive Summary",
        f"- **Total Records Analyzed:** {len(df):,}",
        f"- **Average Daily Traffic Volume:** {df['Traffic Volume'].mean():,.2f} vehicles",
        f"- **Average Vehicle Speed:** {df['Average Speed'].mean():.2f} km/h",
        f"- **Average Congestion Level:** {df['Congestion Level'].mean():.2f}%",
        f"- **Average Travel Time Index:** {df['Travel Time Index'].mean():.3f}",
        f"- **Average Road Capacity Utilization:** {df['Road Capacity Utilization'].mean():.2f}%",
        f"- **Total Incident Reports:** {int(df['Incident Reports'].sum()):,}",
        "",
        "## 2. Key Hotspots",
        f"- **Highest-Volume Area:** {top_area} ({top_area_vol:,.2f} avg vehicles/day)",
        f"- **Most Congested Area:** {most_congested_area} ({most_congested_val:.2f}% avg congestion)",
        f"- **Busiest Intersection/Road:** {top_road} ({top_road_vol:,.2f} avg vehicles/day)",
        "",
        "## 3. Area-Wise Performance Breakdown",
        "| Area Name | Records | Avg Volume | Avg Speed (km/h) | Avg Congestion (%) | Total Incidents |",
        "|---|---:|---:|---:|---:|---:|",
    ]

    for area_name, row in area_table.iterrows():
        lines.append(
            f"| {area_name} | {int(row['Records']):,} | {row['Avg_Volume']:,.2f} | "
            f"{row['Avg_Speed']:.2f} | {row['Avg_Congestion']:.2f} | {int(row['Total_Incidents']):,} |"
        )

    lines.extend([
        "",
        "## 4. Transportation & Environmental Indicators",
        f"- **Avg Public Transport Usage:** {df['Public Transport Usage'].mean():.2f}%",
        f"- **Avg Traffic Signal Compliance:** {df['Traffic Signal Compliance'].mean():.2f}%",
        f"- **Avg Parking Usage:** {df['Parking Usage'].mean():.2f}%",
        f"- **Avg Pedestrian & Cyclist Count:** {df['Pedestrian and Cyclist Count'].mean():.2f}",
        f"- **Avg Environmental Impact Index:** {df['Environmental Impact'].mean():.2f}",
    ])

    return "\n".join(lines)
