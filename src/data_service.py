"""Data loading and filtering service for the Bengaluru Traffic Analytics dashboard."""

from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
PROCESSED_DATA_PATH = BASE_DIR / "data" / "processed" / "bengaluru_traffic_cleaned.csv"

_CACHED_DF: pd.DataFrame | None = None


def load_data() -> pd.DataFrame:
    """Load the cleaned dataset once and cache it in memory."""
    global _CACHED_DF
    if _CACHED_DF is None:
        df = pd.read_csv(PROCESSED_DATA_PATH, parse_dates=["Date"])
        _CACHED_DF = df
    return _CACHED_DF


def get_filter_options() -> dict:
    """Return available filter values and date bounds from the dataset."""
    df = load_data()
    return {
        "date_min": df["Date"].min().strftime("%Y-%m-%d"),
        "date_max": df["Date"].max().strftime("%Y-%m-%d"),
        "areas": sorted(df["Area Name"].unique().tolist()),
        "roads": sorted(df["Road/Intersection Name"].unique().tolist()),
        "weathers": sorted(df["Weather Conditions"].unique().tolist()),
        "roadworks": sorted(df["Roadwork and Construction Activity"].unique().tolist()),
        "total_records": int(len(df)),
    }


def filter_dataframe(
    start_date: str | None = None,
    end_date: str | None = None,
    area: str | None = None,
    road: str | None = None,
    weather: str | None = None,
    roadwork: str | None = None,
) -> pd.DataFrame:
    """Apply optional query filters to the cleaned traffic dataframe."""
    df = load_data()
    mask = pd.Series(True, index=df.index)

    if start_date:
        mask &= df["Date"] >= pd.to_datetime(start_date)
    if end_date:
        mask &= df["Date"] <= pd.to_datetime(end_date)
    if area and area != "All":
        mask &= df["Area Name"] == area
    if road and road != "All":
        mask &= df["Road/Intersection Name"] == road
    if weather and weather != "All":
        mask &= df["Weather Conditions"] == weather
    if roadwork and roadwork != "All":
        mask &= df["Roadwork and Construction Activity"] == roadwork

    return df.loc[mask].copy()
