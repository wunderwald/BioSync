"""
Converts an xlsx file, such as a BioSync result, to CSV files: one per sheet.

    python utils/xlsx_to_csv.py BioSync_wcc_dyad1.xlsx

For a file with the sheets "metadata" and "windows", this writes BioSync_wcc_dyad1_metadata.csv and
BioSync_wcc_dyad1_windows.csv next to it. A file with one sheet gives one CSV file with the file's own name.

The CSV files have commas between values and a decimal point (1.5). Empty cells stay empty, and TRUE/FALSE are
written as True/False.

Needs openpyxl, which BioSync installs.
"""
import argparse
import csv
from pathlib import Path

from openpyxl import load_workbook


def xlsx_to_csv(xlsx_path):
    xlsx_path = Path(xlsx_path)
    workbook = load_workbook(xlsx_path, read_only=True, data_only=True)     # formulas give their last value
    written = []
    for sheet in workbook.worksheets:
        name = xlsx_path.stem if len(workbook.worksheets) == 1 else f"{xlsx_path.stem}_{sheet.title}"
        csv_path = xlsx_path.with_name(f"{name}.csv")
        with open(csv_path, "w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerows(sheet.iter_rows(values_only=True))    # an empty cell (None) becomes an empty field
        written.append(csv_path)
    workbook.close()
    return written


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("xlsx_file")
    args = parser.parse_args()
    for path in xlsx_to_csv(args.xlsx_file):
        print(f"Wrote {path}")
