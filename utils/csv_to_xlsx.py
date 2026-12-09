"""
Converts a CSV file to an xlsx file that BioSync can read.

    python utils/csv_to_xlsx.py recording.csv
    python utils/csv_to_xlsx.py recording.csv --sheet "IBI Series"

The xlsx file is written next to the CSV file, with the same name. BioSync reads one sheet and one column, which
must have the same names in both files of a dyad, so give both files the same --sheet name.

Numbers are stored as numbers, which BioSync needs. Both common CSV styles work: values separated by commas with
a decimal point (1.5), and values separated by semicolons with a decimal comma (1,5), as Excel saves CSV files in
many languages. A file with a single column and decimal commas can't be told apart from two columns: open it in a
spreadsheet program and save it as xlsx instead.

Needs openpyxl, which BioSync installs.
"""
import argparse
import csv
import math
from pathlib import Path

from openpyxl import Workbook


def number_or_text(value, decimal_comma):
    """A cell's value: a number if it is one, otherwise the text as it is."""
    text = value.strip()
    if decimal_comma:
        text = text.replace(",", ".")
    try:
        number = float(text)
    except ValueError:
        return value
    if not math.isfinite(number):       # "nan" or "inf": Excel has no such numbers
        return value
    return int(number) if number.is_integer() and "." not in text else number


def csv_to_xlsx(csv_path, xlsx_path=None, sheet="Sheet1"):
    csv_path = Path(csv_path)
    xlsx_path = Path(xlsx_path) if xlsx_path else csv_path.with_suffix(".xlsx")
    with open(csv_path, newline="", encoding="utf-8-sig") as file:      # utf-8-sig also reads Excel's CSV files
        try:
            dialect = csv.Sniffer().sniff(file.read(4096), delimiters=",;\t")
        except csv.Error:       # one column: nothing separates values
            dialect = csv.excel
        file.seek(0)
        rows = list(csv.reader(file, dialect))

    workbook = Workbook()
    workbook.active.title = sheet
    decimal_comma = dialect.delimiter == ";"
    for row in rows:
        workbook.active.append([number_or_text(value, decimal_comma) for value in row])
    workbook.save(xlsx_path)
    return xlsx_path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("csv_file")
    parser.add_argument("xlsx_file", nargs="?", help="where to write it (default: next to the CSV file)")
    parser.add_argument("--sheet", default="Sheet1", help="the sheet's name (default: Sheet1)")
    args = parser.parse_args()
    print(f"Wrote {csv_to_xlsx(args.csv_file, args.xlsx_file, args.sheet)}")
