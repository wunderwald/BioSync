"""
Reading and writing the tables BioSync works with, as xlsx files or as CSV files.

A CSV file is read as a workbook with a single sheet, CSV_SHEET, so that everything after reading is the same for
both formats. Tables are written as one xlsx file with a sheet per table, or as one CSV file per table.
"""
import csv
import io
import os
import re
from itertools import combinations, zip_longest

import math

import numpy as np
from openpyxl import Workbook, load_workbook

# Excel's limits
MAX_ROWS = 1048576
MAX_COLUMNS = 16384

# the file formats BioSync reads and writes
XLSX, CSV = 'xlsx', 'csv'
FILE_FORMATS = (XLSX, CSV)

# The one sheet of a CSV file. Excel doesn't allow brackets in sheet names, so it can't be the name of a real sheet.
CSV_SHEET = '[CSV]'

# lines looked at to tell how a CSV file separates its values
CSV_SAMPLE_LINES = 50

def typed_cell(value):
    """
    The value to store in a cell of a table that programs read: numbers as numbers, booleans as TRUE/FALSE,
    text as text, and nothing, NaN or infinity as an empty cell, which pandas and R read as missing.
    """
    if isinstance(value, np.generic):
        value = value.item()
    if value is None or isinstance(value, bool) or isinstance(value, str):
        return value
    if isinstance(value, (int, float)):
        return value if math.isfinite(value) else None
    return str(value)


def matrix_table(matrix: dict):
    """
    A matrix as a table for write_tables: 'title', 'corner' (the top left cell), 'row_labels', 'column_labels'
    and 'rows'. Its row labels become the first column.
    """
    return {
        'title': matrix['title'],
        'columns': [matrix['corner'], *matrix['column_labels']],
        'rows': [[label, *row] for label, row in zip(matrix['row_labels'], matrix['rows'])],
    }


def write_tables(output_path: str, sheets: list, file_format: str = XLSX):
    """
    Write tables so that each can be read in one call. Each sheet is a dict with 'title', 'columns' (the first row)
    and 'rows'. Cells are written as typed_cell says.
    As xlsx, they are the sheets of one file, read with pandas.read_excel(path, sheet_name=title). As CSV, each is a
    file of its own, see csv_table_path. Returns the paths of the written files.
    """
    if file_format == CSV:
        return [_write_csv_table(csv_table_path(output_path, table['title']), table) for table in sheets]
    wb = Workbook()
    wb.remove(wb.active)
    for table in sheets:
        if len(table['rows']) + 1 > MAX_ROWS or len(table['columns']) > MAX_COLUMNS:
            raise ValueError(f"Too much data for an Excel sheet: {len(table['rows'])} rows, "
                             f"{len(table['columns'])} columns in '{table['title']}'.")
        sheet = wb.create_sheet(table['title'])
        sheet.append([typed_cell(column) for column in table['columns']])
        for row in table['rows']:
            sheet.append([typed_cell(value) for value in row])
    wb.save(output_path)
    return [output_path]


def output_base(output_path: str):
    """The path without an .xlsx or .csv extension, which is where the names of CSV tables start."""
    output_path = os.fspath(output_path)
    root, extension = os.path.splitext(output_path)
    return root if extension.lower() in ('.xlsx', '.csv') else output_path


def csv_table_path(output_path: str, title: str):
    """Where a table of an export to output_path goes as CSV: <name>_<table title>.csv, next to it."""
    return f"{output_base(output_path)}_{title}.csv"


def existing_csv_tables(output_path: str):
    """
    The files in output_path's folder that look like CSV tables of an export to it, such as an earlier export with
    the same name, which a new one would overwrite.
    """
    folder, base = os.path.split(output_base(output_path))
    pattern = re.compile(rf"^{re.escape(base)}_[a-z_]+\.csv$")
    try:
        names = os.listdir(folder or '.')
    except OSError:
        return []
    return sorted(os.path.join(folder, name) for name in names if pattern.match(name))


def _csv_cell(value):
    """A cell as typed_cell says, with TRUE/FALSE for booleans, which pandas and R read as booleans."""
    value = typed_cell(value)
    if isinstance(value, bool):
        return 'TRUE' if value else 'FALSE'
    return value        # None is written as an empty field


def _write_csv_table(path: str, table: dict):
    """
    One table as CSV in UTF-8, with commas between values and a decimal point, which programs read by default.
    Numbers are written with all their digits.
    """
    with open(path, 'w', newline='', encoding='utf-8') as file:
        writer = csv.writer(file)
        writer.writerow([_csv_cell(column) for column in table['columns']])
        writer.writerows([_csv_cell(value) for value in row] for row in table['rows'])
    return path


def file_format_of(path: str):
    return CSV if os.fspath(path).lower().endswith('.csv') else XLSX


def read_table_file(input_path: str):
    """Read an xlsx or CSV file, by its extension, as read_xlsx and read_csv do."""
    return read_csv(input_path) if file_format_of(input_path) == CSV else read_xlsx(input_path)


def _decode(raw: bytes):
    """CSV files are UTF-8, or from older Excel versions on Windows, Windows-1252."""
    try:
        return raw.decode('utf-8-sig')
    except UnicodeDecodeError:
        return raw.decode('cp1252', errors='replace')


def csv_style(lines: list):
    """
    How a CSV file separates its values, from its first lines: (delimiter, decimal_comma).
    The separator is the one on the most lines, outside quotes, preferring tabs, then semicolons, then commas, so
    that a semicolon in a text doesn't count. With tabs or semicolons, a comma in a number is a decimal comma, as
    Excel writes CSV files in many languages. With commas, there is one exception: if every line but the first, the
    headers, has a comma, the file is one column of numbers with decimal commas.
    """
    # quoted text can have any character, so only what is outside quotes counts
    sample = [re.sub(r'"[^"]*"', '', line) for line in lines[:CSV_SAMPLE_LINES] if line.strip()]
    lines_with = {delimiter: sum(delimiter in line for line in sample) for delimiter in ('\t', ';', ',')}
    delimiter = max(lines_with, key=lines_with.get)      # the first of equals
    if lines_with[delimiter] == 0:
        return ',', False       # one column
    if delimiter != ',':
        return delimiter, True
    if len(sample) > 1 and lines_with[','] == len(sample) - 1 and ',' not in sample[0]:
        return '\t', True      # one column: a delimiter the file doesn't have
    return ',', False


def csv_cell(text: str, decimal_comma: bool = False):
    """A CSV field's value: a number if it is one, nothing if it is empty, otherwise the text."""
    text = text.strip()
    if not text:
        return None
    number_text = text.replace(',', '.') if decimal_comma else text
    try:
        number = float(number_text)
    except ValueError:
        return text
    if not math.isfinite(number):       # "nan" or "inf" aren't values BioSync can use, as in xlsx files
        return text
    return int(number) if number.is_integer() and not any(c in number_text for c in '.eE') else number


def read_csv(input_path: str):
    """
    Read a CSV file as a workbook with one sheet, CSV_SHEET, as read_xlsx does: numbers become numbers, empty fields
    nothing. How values are separated is found as csv_style says.
    """
    with open(input_path, 'rb') as file:
        text = _decode(file.read())
    delimiter, decimal_comma = csv_style(text.splitlines()[:CSV_SAMPLE_LINES])
    # read as a whole, so that a quoted value keeps its line breaks
    reader = csv.reader(io.StringIO(text, newline=''), delimiter=delimiter)
    return {CSV_SHEET: [tuple(csv_cell(field, decimal_comma) for field in row) for row in reader]}


def read_xlsx(input_path: str):
    """
    Read the values of all sheets in an xlsx file. Cells with formulas give the value Excel last calculated.
    Args:
        input_path (str): The file path where the Excel file is saved.
    Returns:
        workbook (dict): Sheet names in file order, each with a list of its rows
    """
    wb = load_workbook(input_path, read_only=True, data_only=True)
    try:
        workbook = {}
        for sheet in wb.worksheets:
            sheet.reset_dimensions()  # the size stored in the file can be wrong, which would cut off data
            workbook[sheet.title] = list(sheet.iter_rows(values_only=True))
    finally:
        wb.close()
    return workbook

def read_sheet_names(input_path: str):
    if file_format_of(input_path) == CSV:
        return [CSV_SHEET] if os.path.isfile(input_path) else None
    try:
        wb = load_workbook(input_path, read_only=True)
    except Exception:
        return None  # an unreadable file can't be part of a pair
    sheet_names = wb.sheetnames
    wb.close()
    return sheet_names

def choose_dyad_files(directory: str, file_names: list):
    """
    Choose the two files of a dyad from a folder's files, which are the result of utils.list_dyad_files.
    With more than two files, this is the first pair with the same sheets, as those are probably the same kind of
    recording. If there is no such pair, it is the first two files.
    Args:
        directory (str): The path to the dyad folder.
        file_names (list): At least two file names, in their fixed order.
    Returns:
        file_a (str), file_b (str), sheets_match (bool): sheets_match is False if the first two files were a fallback
    """
    if len(file_names) == 2:
        return file_names[0], file_names[1], True
    sheet_names = {name: read_sheet_names(os.path.join(directory, name)) for name in file_names}
    for name_a, name_b in combinations(file_names, 2):
        if sheet_names[name_a] is not None and sheet_names[name_a] == sheet_names[name_b]:
            return name_a, name_b, True
    return file_names[0], file_names[1], False

def get_sheet_names(workbook: dict):
    """
    Get the names of the sheets in the workbook.
    Args:
        workbook (dict): Result of read_xlsx
    Returns:
        sheet_names (list): List of sheet names
    """
    sheet_names = list(workbook)
    return sheet_names

def _unique_column_name(name: str, columns: dict):
    if name not in columns:
        return name
    count = 2
    while f"{name} ({count})" in columns:
        count += 1
    return f"{name} ({count})"

def get_columns(workbook: dict, sheet_name: str, headers: bool=True):
    """
    Get the columns from the sheet in the workbook.
    Args:
        workbook (dict): Result of read_xlsx
        sheet_name (str): The name of the sheet
        headers (bool): If True, the first row is considered as headers. Default is True.
    Returns:
        columns (dict): A dictionary where keys are column names and values are lists of data. Columns without
            data are left out, and repeated names get a suffix, such as "IBI (2)".
    """
    columns = {}
    for index, column in enumerate(zip_longest(*workbook[sheet_name])):
        # skip empty columns
        if all(value is None for value in column):
            continue

        # create header-data pairs, 
        if headers:
            column_name = f"Column_{index+1}" if column[0] is None else f"{column[0]}"
            column_data = list(column[1:])
        else:
            column_name = f"Column_{index+1}"
            column_data = list(column)

        # remove trailing None values
        while column_data and column_data[-1] is None:
            column_data = column_data[:-1]

        # skip columns with only a header
        if not column_data:
            continue

        # add to the dictionary
        columns[_unique_column_name(column_name, columns)] = column_data
    return columns