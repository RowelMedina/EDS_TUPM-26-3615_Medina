from pathlib import Path
import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
TABLES_DIR = BASE_DIR / "outputs" / "tables"

FILE_MAP = {
    "daily": "2026-12-05T04-41-00.547Z-daily.csv",
    "channel_measurements": "2026-12-05T04-41-00.547Z-channel-measurements.csv",
    "monitoring_locations": "2026-12-05T04-41-00.547Z-monitoring-locations.csv",
    "combined_metadata": "2026-12-05T04-41-00.547Z-combined-metadata.csv",
    "time_series_metadata": "2026-12-05T04-41-00.547Z-time-series-metadata.csv",
}


def _find_source_csv(key: str, filename: str, tables_dir: Path) -> Path | None:
    candidates = [
        tables_dir / f"cleaned_{filename}",
        DATA_DIR / filename,
        BASE_DIR / filename,
    ]
    for path in candidates:
        if path.exists():
            return path
    return None


def _metric_row(dataset: str, col: str, label: str, series: pd.Series) -> dict | None:
    s = pd.to_numeric(series, errors="coerce").dropna()
    if s.empty:
        return None
    q1 = float(s.quantile(0.25))
    q3 = float(s.quantile(0.75))
    return {
        "dataset": dataset,
        "column": col,
        "label": label,
        "count": int(s.count()),
        "missing_count": int(series.isna().sum()),
        "mean": round(float(s.mean()), 4),
        "median": round(float(s.median()), 4),
        "std": round(float(s.std(ddof=1)), 4) if len(s) > 1 else np.nan,
        "variance": round(float(s.var(ddof=1)), 4) if len(s) > 1 else np.nan,
        "min": round(float(s.min()), 4),
        "max": round(float(s.max()), 4),
        "range": round(float(s.max() - s.min()), 4),
        "q1": round(q1, 4),
        "q3": round(q3, 4),
        "iqr": round(q3 - q1, 4),
    }


def generate_stats_tables(tables_dir: Path = TABLES_DIR) -> dict[str, pd.DataFrame]:
    tables_dir.mkdir(parents=True, exist_ok=True)
    outputs: dict[str, pd.DataFrame] = {}
    loaded: dict[str, pd.DataFrame] = {}
    summary_rows: list[dict] = []

    for key, fname in FILE_MAP.items():
        src = _find_source_csv(key, fname, tables_dir)
        if src is None:
            continue
        df = pd.read_csv(src, low_memory=False)
        loaded[key] = df
        summary_rows.append({
            "dataset_key": key,
            "source_file": src.name,
            "raw_rows": int(df.shape[0]),
            "raw_columns": int(df.shape[1]),
            "duplicate_rows": int(df.duplicated().sum()),
            "total_missing_cells": int(df.isna().sum().sum()),
            "missing_pct_overall": round(float(df.isna().mean().mean() * 100), 2),
        })

    if summary_rows:
        cleaning_df = pd.DataFrame(summary_rows)
        cleaning_df.to_csv(tables_dir / "cleaning_summary.csv", index=False)
        outputs["cleaning_summary.csv"] = cleaning_df

    metric_specs = [
        ("daily", "value", "Daily Temperature (degC)"),
        ("channel_measurements", "channel_flow", "Channel Flow (ft^3/s)"),
        ("channel_measurements", "channel_area", "Channel Area (ft^2)"),
        ("channel_measurements", "channel_width", "Channel Width (ft)"),
        ("channel_measurements", "channel_velocity", "Channel Velocity (ft/s)"),
        ("monitoring_locations", "drainage_area", "Drainage Area (sq mi)"),
        ("monitoring_locations", "altitude", "Altitude (ft)"),
        ("monitoring_locations", "y", "Latitude (deg)"),
        ("monitoring_locations", "x", "Longitude (deg)"),
    ]
    desc_rows = []
    for ds_key, col, label in metric_specs:
        if ds_key in loaded and col in loaded[ds_key].columns:
            row = _metric_row(ds_key, col, label, loaded[ds_key][col])
            if row:
                desc_rows.append(row)

    if desc_rows:
        desc_df = pd.DataFrame(desc_rows)
        desc_df.to_csv(tables_dir / "descriptive_stats.csv", index=False)
        outputs["descriptive_stats.csv"] = desc_df

    if "daily" in loaded:
        daily = loaded["daily"]
        daily_sum = (
            daily.groupby(["statistic_id", "approval_status", "unit_of_measure"], dropna=False)["value"]
            .agg(count="count", mean="mean", median="median", std="std", min="min", max="max")
            .reset_index()
        )
        for c in ["mean", "median", "std", "min", "max"]:
            daily_sum[c] = daily_sum[c].round(4)
        daily_sum.to_csv(tables_dir / "daily_summary.csv", index=False)
        outputs["daily_summary.csv"] = daily_sum

    if "channel_measurements" in loaded:
        ch = loaded["channel_measurements"]
        ch_sum = (
            ch.groupby(["measurement_type", "channel_flow_unit"], dropna=False)
            .agg(
                records=("id", "count"),
                flow_mean=("channel_flow", "mean"),
                flow_median=("channel_flow", "median"),
                velocity_mean=("channel_velocity", "mean"),
                width_mean=("channel_width", "mean"),
            )
            .reset_index()
        )
        for c in ["flow_mean", "flow_median", "velocity_mean", "width_mean"]:
            ch_sum[c] = ch_sum[c].round(4)
        ch_sum.to_csv(tables_dir / "channel_measurements_summary.csv", index=False)
        outputs["channel_measurements_summary.csv"] = ch_sum

    if "monitoring_locations" in loaded:
        loc = loaded["monitoring_locations"]
        loc_sum = (
            loc.groupby(["site_type", "county_name"], dropna=False)
            .agg(
                locations=("id", "count"),
                drainage_area_mean=("drainage_area", "mean"),
                drainage_area_median=("drainage_area", "median"),
                altitude_mean=("altitude", "mean"),
            )
            .reset_index()
            .sort_values("locations", ascending=False)
        )
        for c in ["drainage_area_mean", "drainage_area_median", "altitude_mean"]:
            loc_sum[c] = loc_sum[c].round(4)
        loc_sum.to_csv(tables_dir / "monitoring_locations_summary.csv", index=False)
        outputs["monitoring_locations_summary.csv"] = loc_sum

    return outputs


if __name__ == "__main__":
    res = generate_stats_tables()
    for name, tbl in res.items():
        print(f"Saved {name}: {tbl.shape[0]} rows x {tbl.shape[1]} cols")