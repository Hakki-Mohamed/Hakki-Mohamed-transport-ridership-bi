from __future__ import annotations

import argparse
from pathlib import Path
import pandas as pd


def clean_mode_csv(input_path: Path) -> pd.DataFrame:
    df = pd.read_csv(input_path)

    # Normalisation des noms de colonnes
    df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]

    # Colonnes attendues (souvent présentes)
    # calendar_year, calendar_month, mode, average_daily_ridership
    rename_map = {
        "calendar_year": "year",
        "calendar_month": "month",
        "average_daily_ridership": "avg_daily_ridership",
    }
    df = df.rename(columns=rename_map)

    # Nettoyage texte
    if "mode" in df.columns:
        df["mode"] = df["mode"].astype(str).str.strip()
    else:
        raise ValueError("Colonne 'mode' introuvable dans le fichier mode.")

    # Types
    df["year"] = pd.to_numeric(df["year"], errors="coerce")
    df["month"] = pd.to_numeric(df["month"], errors="coerce")
    df["avg_daily_ridership"] = pd.to_numeric(df["avg_daily_ridership"], errors="coerce")

    # Construit une date de référence mensuelle (1er jour du mois)
    df["date_month"] = pd.to_datetime(
        df["year"].astype("Int64").astype(str) + "-" + df["month"].astype("Int64").astype(str) + "-01",
        errors="coerce",
    )

    # Ajout ville + grain
    df["city"] = "Philadelphia"
    df["grain"] = "monthly_avg_daily"

    # Garde uniquement l’essentiel
    keep = ["city", "date_month", "year", "month", "mode", "avg_daily_ridership", "grain"]
    df = df[keep].dropna(subset=["date_month", "avg_daily_ridership", "mode"])

    # Doublons
    df = df.drop_duplicates(subset=["city", "date_month", "mode"])

    return df.sort_values(["date_month", "mode"]).reset_index(drop=True)


def clean_route_csv(input_path: Path) -> pd.DataFrame:
    df = pd.read_csv(input_path)

    df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]

    rename_map = {
        "calendar_year": "year",
        "calendar_month": "month",
        "average_daily_ridership": "avg_daily_ridership",
    }
    df = df.rename(columns=rename_map)

    # Route
    if "route" in df.columns:
        df["route"] = df["route"].astype(str).str.strip()
    else:
        raise ValueError("Colonne 'route' introuvable dans le fichier route.")

    # Types
    df["year"] = pd.to_numeric(df["year"], errors="coerce")
    df["month"] = pd.to_numeric(df["month"], errors="coerce")
    df["avg_daily_ridership"] = pd.to_numeric(df["avg_daily_ridership"], errors="coerce")

    df["date_month"] = pd.to_datetime(
        df["year"].astype("Int64").astype(str) + "-" + df["month"].astype("Int64").astype(str) + "-01",
        errors="coerce",
    )

    df["city"] = "Philadelphia"
    df["grain"] = "monthly_avg_daily"

    keep = ["city", "date_month", "year", "month", "route", "avg_daily_ridership", "grain"]
    df = df[keep].dropna(subset=["date_month", "avg_daily_ridership", "route"])

    df = df.drop_duplicates(subset=["city", "date_month", "route"])

    return df.sort_values(["date_month", "route"]).reset_index(drop=True)


def main():
    parser = argparse.ArgumentParser(description="Clean and standardize Philadelphia ridership CSVs.")
    parser.add_argument(
        "--input_dir",
        type=str,
        default="data_raw/philadelphia/csv",
        help="Dossier contenant les CSV Philadelphie",
    )
    parser.add_argument(
        "--output_dir",
        type=str,
        default="data_processed",
        help="Dossier de sortie des CSV propres",
    )
    args = parser.parse_args()

    input_dir = Path(args.input_dir)
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    # Cherche les fichiers automatiquement
    mode_files = list(input_dir.glob("*By_Mode*.csv")) + list(input_dir.glob("*by_mode*.csv"))
    route_files = list(input_dir.glob("*By_Route*.csv")) + list(input_dir.glob("*by_route*.csv"))

    if not mode_files:
        raise FileNotFoundError("Fichier 'By_Mode' introuvable dans data_raw/philadelphia/csv/")
    if not route_files:
        raise FileNotFoundError("Fichier 'By_Route' introuvable dans data_raw/philadelphia/csv/")

    mode_path = mode_files[0]
    route_path = route_files[0]

    print("Lecture mode :", mode_path.name)
    df_mode = clean_mode_csv(mode_path)
    out_mode = output_dir / "phl_ridership_by_mode_monthly.csv"
    df_mode.to_csv(out_mode, index=False, encoding="utf-8")
    print("✅ Export :", out_mode, f"({len(df_mode):,} lignes)")

    print("\nLecture route :", route_path.name)
    df_route = clean_route_csv(route_path)
    out_route = output_dir / "phl_ridership_by_route_monthly.csv"
    df_route.to_csv(out_route, index=False, encoding="utf-8")
    print("✅ Export :", out_route, f"({len(df_route):,} lignes)")


if __name__ == "__main__":
    main()
