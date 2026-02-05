from __future__ import annotations

import argparse
from pathlib import Path
import pandas as pd


def aggregate_by_route_monthly(input_csv: Path) -> pd.DataFrame:
    df = pd.read_csv(input_csv, parse_dates=["date"])

    # Sécurité typage
    df["rides"] = pd.to_numeric(df["rides"], errors="coerce")
    df = df.dropna(subset=["date", "rides", "route"])

    # Création grain mensuel
    df["year"] = df["date"].dt.year
    df["month"] = df["date"].dt.month
    df["date_month"] = pd.to_datetime(
        df["year"].astype(str) + "-" + df["month"].astype(str) + "-01"
    )

    # Agrégation mensuelle par route
    monthly = (
        df.groupby(["date_month", "year", "month", "route"], as_index=False)
        .agg(monthly_ridership=("rides", "sum"))
    )

    # Métadonnées BI
    monthly["city"] = "Chicago"
    monthly["grain"] = "monthly_sum"

    # Ordre des colonnes
    cols = [
        "city",
        "date_month",
        "year",
        "month",
        "route",
        "monthly_ridership",
        "grain",
    ]
    return monthly[cols].sort_values(["date_month", "route"]).reset_index(drop=True)


def aggregate_by_mode_monthly(route_monthly_df: pd.DataFrame) -> pd.DataFrame:
    # Mapping simple route -> mode (CTA)
    # Règle pragmatique pour le projet :
    # Routes numériques → Bus
    # Routes non numériques → Rail
    df = route_monthly_df.copy()

    df["mode"] = df["route"].apply(
        lambda x: "Bus" if str(x).isdigit() else "Rail"
    )

    monthly_mode = (
        df.groupby(["city", "date_month", "year", "month", "mode"], as_index=False)
        .agg(monthly_ridership=("monthly_ridership", "sum"))
    )

    monthly_mode["grain"] = "monthly_sum"

    cols = [
        "city",
        "date_month",
        "year",
        "month",
        "mode",
        "monthly_ridership",
        "grain",
    ]
    return monthly_mode.sort_values(["date_month", "mode"]).reset_index(drop=True)


def main():
    parser = argparse.ArgumentParser(description="Aggregate Chicago CTA daily data to monthly level.")
    parser.add_argument(
        "--input_csv",
        type=str,
        default="data_processed/cta_ridership_by_route.csv",
        help="CSV daily CTA par route",
    )
    parser.add_argument(
        "--output_dir",
        type=str,
        default="data_processed",
        help="Dossier de sortie",
    )
    args = parser.parse_args()

    input_csv = Path(args.input_csv)
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    print("🔹 Agrégation mensuelle par route (Chicago)")
    df_route_monthly = aggregate_by_route_monthly(input_csv)
    out_route = output_dir / "cta_ridership_by_route_monthly.csv"
    df_route_monthly.to_csv(out_route, index=False, encoding="utf-8")
    print(f"✅ Export : {out_route} ({len(df_route_monthly):,} lignes)")

    print("\n🔹 Agrégation mensuelle par mode (Chicago)")
    df_mode_monthly = aggregate_by_mode_monthly(df_route_monthly)
    out_mode = output_dir / "cta_ridership_by_mode_monthly.csv"
    df_mode_monthly.to_csv(out_mode, index=False, encoding="utf-8")
    print(f"✅ Export : {out_mode} ({len(df_mode_monthly):,} lignes)")


if __name__ == "__main__":
    main()
