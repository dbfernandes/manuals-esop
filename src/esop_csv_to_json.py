import csv
import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
INPUT_FILE = PROJECT_ROOT / "manuals.csv"
OUTPUT_FILE = PROJECT_ROOT / "manuals.json"

IGNORED_FAMILIES = {"WO SPARE", "FORMULÁRIOS & DOC GERAL", "IQC", "TESTE"}


def csv_to_json(input_file: str, output_file: str) -> None:
    result = []

    with open(input_file, encoding="utf-8") as f:
        reader = csv.DictReader(f, delimiter=";")
        for row in reader:
            if row["PRODUCTFAMILY"] in IGNORED_FAMILIES:
                continue
            result.append({
                "productFamily": row["PRODUCTFAMILY"],
                "productName": row["PRODUCTNAME"],
                "manualCategory": row["MANUALCATEGORY"],
                "manualTitle": row["MANUALTITLE"],
                "manualURL": row["MANUALURL"],
                "manualSequence": row["MANUALSEQUENCE"],
            })

    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    print(f"{len(result)} entradas exportadas para {output_file}")


if __name__ == "__main__":
    csv_to_json(INPUT_FILE, OUTPUT_FILE)
