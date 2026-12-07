from pathlib import Path
import pandas as pd

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
OUTPUT_DIR = Path(__file__).resolve().parent.parent / "outputs"


def _normalize_text_and_nulls(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out.columns = [str(col).strip() for col in out.columns]

    text_cols = out.select_dtypes(include=["object", "string"]).columns
    for col in text_cols:
        out[col] = (
            out[col]
            .astype("string")
            .str.strip()
            .replace({"": pd.NA, "NA": pd.NA, "N/A": pd.NA, "null": pd.NA, "None": pd.NA})
        )

    # Drop columns that have zero non-null values across the entire table
    out = out.dropna(axis=1, how="all")
    return out


def _parse_datetime_columns(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    likely_date_cols = [
        col for col in out.columns
        if any(token in col.lower() for token in ("date", "time", "begin", "end", "modified"))
    ]
    for col in likely_date_cols:
        parsed = pd.to_datetime(out[col], errors="coerce", utc=True)
        # Only replace if at least one valid timestamp was parsed
        if parsed.notna().any():
            out[col] = parsed
    return out


def clean_tabular_file(csv_path: Path) -> pd.DataFrame:
    df = pd.read_csv(csv_path, low_memory=False)
    df = _normalize_text_and_nulls(df)
    df = _parse_datetime_columns(df)
    df = df.drop_duplicates().reset_index(drop=True)
    return df


def clean_daily_series(csv_path: Path, value_cols: list[str] | None = None) -> pd.DataFrame:
    df = clean_tabular_file(csv_path)

    # Identify date/timestamp column if present
    date_col = next(
        (col for col in df.columns if pd.api.types.is_datetime64_any_dtype(df[col])),
        None,
    )

    # Convert likely numeric value columns cleanly
    candidate_cols = value_cols or [
        col for col in df.columns
        if col != date_col and any(k in col.lower() for k in ("value", "result", "measure", "temp", "flow", "level"))
    ]
    for col in candidate_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    if date_col:
        df = df.dropna(subset=[date_col]).sort_values(date_col).reset_index(drop=True)

    return df


def run_all_cleaning(data_dir: Path = DATA_DIR, output_dir: Path = OUTPUT_DIR) -> dict[str, pd.DataFrame]:
    output_dir.mkdir(parents=True, exist_ok=True)
    cleaned_datasets: dict[str, pd.DataFrame] = {}

    for csv_file in sorted(data_dir.glob("*.csv")):
        if "daily" in csv_file.stem.lower():
            cleaned = clean_daily_series(csv_file)
        else:
            cleaned = clean_tabular_file(csv_file)

        cleaned_datasets[csv_file.name] = cleaned
        cleaned.to_csv(output_dir / f"cleaned_{csv_file.name}", index=False)

    return cleaned_datasets


if __name__ == "__main__":
    results = run_all_cleaning()
    for name, frame in results.items():
        print(f"{name}: {frame.shape[0]} rows, {frame.shape[1]} cols")