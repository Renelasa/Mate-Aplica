from argparse import ArgumentParser
from pathlib import Path
from zipfile import ZipFile

import pandas as pd


# Saverio Vito, Air Quality (2008), UCI Machine Learning Repository.
# https://doi.org/10.24432/C59K5F
UCI_CSV = "https://archive.ics.uci.edu/static/public/360/data.csv"
OUTPUT = Path(__file__).with_name("air_quality_limpio.csv")


def load_air_quality(archive: Path | None) -> tuple[pd.DataFrame, str]:
    if archive is None:
        # El CSV del API de UCI usa mes/día/año y horas con dos puntos.
        return pd.read_csv(UCI_CSV), "%m/%d/%Y %H:%M:%S"

    with ZipFile(archive) as source, source.open("AirQualityUCI.csv") as csv:
        return pd.read_csv(csv, sep=";", decimal=","), "%d/%m/%Y %H.%M.%S"


def clean_air_quality(raw: pd.DataFrame, datetime_format: str) -> pd.DataFrame:
    empty_export_columns = [
        column
        for column in raw.columns
        if column.startswith("Unnamed:") and raw[column].isna().all()
    ]
    data = raw.drop(columns=empty_export_columns).dropna(how="all")
    datetime_text = data["Date"].str.strip() + " " + data["Time"].str.strip()
    timestamp = pd.to_datetime(datetime_text, format=datetime_format)
    if timestamp.isna().any():
        raise ValueError("Hay registros con fecha u hora faltante.")

    measurements = data.drop(columns=["Date", "Time"]).apply(pd.to_numeric)
    measurements = measurements.replace(-200, float("nan")).convert_dtypes()
    measurements.insert(0, "timestamp", timestamp)
    return measurements.drop_duplicates().sort_values(
        "timestamp", kind="stable", ignore_index=True
    )


def main() -> None:
    parser = ArgumentParser(description="Limpia las mediciones de Air Quality (UCI).")
    parser.add_argument("--zip", type=Path, help="Ruta al ZIP original de UCI.")
    args = parser.parse_args()

    raw, datetime_format = load_air_quality(args.zip)
    clean = clean_air_quality(raw, datetime_format)
    clean.to_csv(OUTPUT, index=False, date_format="%Y-%m-%d %H:%M:%S")
    missing = clean.drop(columns="timestamp").isna().sum().sum()
    print(f"{len(clean)} registros y {missing} mediciones faltantes en {OUTPUT.name}")


if __name__ == "__main__":
    main()
