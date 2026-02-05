from __future__ import annotations

import argparse
from pathlib import Path
import xml.etree.ElementTree as ET
import pandas as pd


def extract_records_from_rdf(rdf_path: Path) -> list[dict]:
    """
    Parse un fichier RDF/XML CTA (Socrata) et extrait:
    route, date, daytype, rides
    """
    records = []

    # On utilise iterparse pour éviter de charger tout le fichier en mémoire
    context = ET.iterparse(rdf_path, events=("end",))

    # Tags attendus (on match "endswith" pour ignorer les namespaces)
    for event, elem in context:
        # Chaque enregistrement est dans <rdf:Description> ... </rdf:Description>
        if elem.tag.endswith("Description"):
            row = {"route": None, "date": None, "daytype": None, "rides": None}

            for child in elem:
                tag = child.tag
                text = (child.text or "").strip()

                if tag.endswith("route"):
                    row["route"] = text
                elif tag.endswith("date"):
                    row["date"] = text
                elif tag.endswith("daytype"):
                    row["daytype"] = text
                elif tag.endswith("rides"):
                    row["rides"] = text

            # On garde seulement les lignes complètes
            if all(row.values()):
                records.append(row)

            # Libère la mémoire
            elem.clear()

    return records


def main():
    parser = argparse.ArgumentParser(description="Convert CTA Ridership RDF files to a clean CSV.")
    parser.add_argument(
        "--input_dir",
        type=str,
        default="data_raw/chicago/rdf",
        help="Dossier contenant les fichiers .rdf",
    )
    parser.add_argument(
        "--output_csv",
        type=str,
        default="data_processed/cta_ridership_by_route.csv",
        help="Chemin du CSV final à générer",
    )
    args = parser.parse_args()

    input_dir = Path(args.input_dir)
    output_csv = Path(args.output_csv)

    if not input_dir.exists():
        raise FileNotFoundError(f"Dossier introuvable: {input_dir}")

    rdf_files = sorted(input_dir.glob("*.rdf"))
    if not rdf_files:
        raise FileNotFoundError(f"Aucun fichier .rdf trouvé dans: {input_dir}")

    output_csv.parent.mkdir(parents=True, exist_ok=True)

    all_records = []
    for i, rdf_file in enumerate(rdf_files, start=1):
        print(f"[{i}/{len(rdf_files)}] Lecture: {rdf_file.name}")
        recs = extract_records_from_rdf(rdf_file)
        print(f"    -> {len(recs):,} lignes extraites")
        all_records.extend(recs)

    df = pd.DataFrame(all_records)

    # Nettoyage + typage
    df["route"] = df["route"].astype(str).str.strip()
    df["daytype"] = df["daytype"].astype(str).str.strip()

    # date: "YYYY-MM-DDTHH:MM:SS" -> datetime
    df["date"] = pd.to_datetime(df["date"], errors="coerce")

    # rides: integer
    df["rides"] = pd.to_numeric(df["rides"], errors="coerce")

    # Drop si conversion échoue
    df = df.dropna(subset=["date", "rides"])

    # Colonnes utiles supplémentaires
    df["year"] = df["date"].dt.year
    df["month"] = df["date"].dt.month

    # Doublons
    df = df.drop_duplicates(subset=["route", "date", "daytype"])

    # Tri
    df = df.sort_values(["date", "route"]).reset_index(drop=True)

    df.to_csv(output_csv, index=False, encoding="utf-8")
    print("\n✅ Terminé ! CSV généré :", output_csv)
    print("✅ Taille :", f"{len(df):,}", "lignes")
    print("✅ Colonnes :", list(df.columns))


if __name__ == "__main__":
    main()
