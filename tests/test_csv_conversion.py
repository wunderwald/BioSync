"""
The demo scripts utils/csv_to_xlsx.py and utils/xlsx_to_csv.py, for users who work with CSV files: converted
recordings must be readable by BioSync, and BioSync's results must come out as one CSV file per sheet.
"""
import csv
import importlib.util
import subprocess
import sys
from pathlib import Path

import numpy as np
import openpyxl
import pytest

import batch_processing
import export
from helpers import batch_params, export_params, read_metadata

UTILS = Path(__file__).parents[1] / "utils"


def _load(name):
    spec = importlib.util.spec_from_file_location(name, UTILS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


csv_to_xlsx = _load("csv_to_xlsx")
xlsx_to_csv = _load("xlsx_to_csv")


def _rows(path, sheet=None):
    workbook = openpyxl.load_workbook(path)
    return list((workbook[sheet] if sheet else workbook.active).iter_rows(values_only=True))


# ---------------------------------------------------------------------------
# CSV TO XLSX
# ---------------------------------------------------------------------------

def test_numbers_become_numbers_and_the_header_stays_text(tmp_path):
    (tmp_path / "a.csv").write_text("IBI_ms,note\n0,start\n474,\n766.5,x\n")
    written = csv_to_xlsx.csv_to_xlsx(tmp_path / "a.csv", sheet="IBI Series")
    assert written == tmp_path / "a.xlsx"
    assert openpyxl.load_workbook(written).sheetnames == ["IBI Series"]
    assert _rows(written) == [("IBI_ms", "note"), (0, "start"), (474, None), (766.5, "x")]


def test_semicolons_and_decimal_commas(tmp_path):
    (tmp_path / "a.csv").write_text("Time;Mean SC\n0;1,25\n0,5;1,5\n", encoding="utf-8")
    assert _rows(csv_to_xlsx.csv_to_xlsx(tmp_path / "a.csv")) == [("Time", "Mean SC"), (0, 1.25), (0.5, 1.5)]


def test_one_column_and_excel_byte_order_mark(tmp_path):
    (tmp_path / "a.csv").write_bytes("﻿IBI_ms\r\n0\r\n812\r\n".encode("utf-8"))
    assert _rows(csv_to_xlsx.csv_to_xlsx(tmp_path / "a.csv")) == [("IBI_ms",), (0,), (812,)]


@pytest.mark.parametrize("value", ["nan", "inf", "-", "1.2.3"])
def test_values_that_are_no_finite_numbers_stay_text(value):
    assert csv_to_xlsx.number_or_text(value, decimal_comma=False) == value


def test_converted_recordings_run_through_biosync(tmp_path):
    rng = np.random.default_rng(0)
    beats = 800 + np.cumsum(rng.normal(0, 5, 600))
    dyad = tmp_path / "in" / "dyad1"
    dyad.mkdir(parents=True)
    for person, noise in (("A", 0), ("B", 1)):
        values = [0] + list(beats + rng.normal(0, 10, 600) * noise) + [0]
        with open(dyad / f"HRV_{person}.csv", "w", newline="") as file:
            csv.writer(file).writerows([["IBI_ms"], *[[f"{value:.1f}"] for value in values]])
        csv_to_xlsx.csv_to_xlsx(dyad / f"HRV_{person}.csv", sheet="IBI Series")
    (tmp_path / "out").mkdir()
    params = batch_params(tmp_path / "in", tmp_path / "out")
    params.update(selected_sheet="IBI Series", selected_column_a="IBI_ms", selected_column_b="IBI_ms")
    summary = batch_processing.batch_process(params)
    assert summary['processed'] == ["dyad1"] and summary['failed'] == []


def test_command_line(tmp_path):
    (tmp_path / "a.csv").write_text("x\n1\n")
    result = subprocess.run([sys.executable, str(UTILS / "csv_to_xlsx.py"), str(tmp_path / "a.csv"), "--sheet", "S"],
                            capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    assert openpyxl.load_workbook(tmp_path / "a.xlsx").sheetnames == ["S"]


# ---------------------------------------------------------------------------
# XLSX TO CSV
# ---------------------------------------------------------------------------

def test_a_biosync_result_gives_one_csv_per_sheet(tmp_path):
    path = tmp_path / "BioSync_wcc_dyad1.xlsx"
    export.export_wxcorr_data(str(path), export_params())
    written = xlsx_to_csv.xlsx_to_csv(path)
    sheets = openpyxl.load_workbook(path).sheetnames
    assert [p.name for p in written] == [f"BioSync_wcc_dyad1_{sheet}.csv" for sheet in sheets]
    with open(tmp_path / "BioSync_wcc_dyad1_metadata.csv", newline="") as file:
        metadata = {row[0]: row[1] for row in list(csv.reader(file))[1:]}
    assert metadata['window_size_samples'] == str(read_metadata(path)['window_size_samples'])
    assert metadata['lag_filter_min_samples'] == ""         # an empty cell stays empty
    assert metadata['standardised'] == "False"


def test_one_sheet_keeps_the_file_name_and_round_trips(tmp_path):
    (tmp_path / "a.csv").write_text("IBI_ms,x\n0,1.5\n474,\n")
    xlsx_path = csv_to_xlsx.csv_to_xlsx(tmp_path / "a.csv")
    (tmp_path / "a.csv").rename(tmp_path / "original.csv")
    assert xlsx_to_csv.xlsx_to_csv(xlsx_path) == [tmp_path / "a.csv"]
    assert (tmp_path / "a.csv").read_text().splitlines() == ["IBI_ms,x", "0,1.5", "474,"]
