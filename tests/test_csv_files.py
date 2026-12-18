"""
CSV files instead of xlsx: read as a workbook with one sheet, and written as one CSV file per table. Analyses give
the same results from either format.
"""
import csv
import math
import os

import numpy as np
import pytest

import batch_processing
import callbacks
import gui_updates
import surrogates
import utils
import xlsx
from export import export_surrogate_result, export_wxcorr_data
from helpers import FakeWidget, batch_params, export_params, read_csv_rows, read_metadata, read_notes, read_table, \
    write_csv_copies, write_dyad
from measures import MEAN_R


def _columns(tmp_path, content, encoding="utf-8"):
    path = tmp_path / "f.csv"
    path.write_bytes(content.encode(encoding))
    return xlsx.get_columns(xlsx.read_csv(str(path)), xlsx.CSV_SHEET)


# ---------------------------------------------------------------------------
# READING
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("content, columns", [
    ("a,b\n1,2.5\n3,4.5\n", {"a": [1, 3], "b": [2.5, 4.5]}),
    ("a;b\n1;2,5\n3;4,5\n", {"a": [1, 3], "b": [2.5, 4.5]}),           # as Excel saves CSV in many languages
    ("a;b\n1;2.5\n", {"a": [1], "b": [2.5]}),
    ("a\tb\n1\t2,5\n", {"a": [1], "b": [2.5]}),
    ("a\n0.5\n1.5\n", {"a": [0.5, 1.5]}),
    ("IBI\n812,5\n790,25\n", {"IBI": [812.5, 790.25]}),                # one column with decimal commas
    ("a,b\n1,\n2,3\n", {"a": [1, 2], "b": [None, 3]}),
    ("a\n1\n2\n\n\n", {"a": [1, 2]}),                                 # blank lines at the end
    ('"time, s",IBI\n0,800\n', {"time, s": [0], "IBI": [800]}),
    ("a,b\r\n1,2\r\n", {"a": [1], "b": [2]}),                         # Windows line ends
    ('a,b\n"two\nlines",2\n', {"a": ["two\nlines"], "b": [2]}),
    ('a,note\n1,"x; y"\n2,z\n', {"a": [1, 2], "note": ["x; y", "z"]}),     # separators inside quotes don't count
    ('"a; b"\n1,5\n', {"a; b": [1.5]}),
    ("a,note\n1,x; y\n2,z\n3,w\n", {"a": [1, 2, 3], "note": ["x; y", "z", "w"]}),     # unquoted, as csv writes it
    ("time, s;IBI\n0;800,5\n", {"time, s": [0], "IBI": [800.5]}),
])
def test_csv_styles(tmp_path, content, columns):
    assert _columns(tmp_path, content) == columns


def test_utf8_with_bom_and_windows_encoding(tmp_path):
    assert _columns(tmp_path, "\ufeffGröße;b\n1;2\n") == {"Größe": [1], "b": [2]}
    assert _columns(tmp_path, "Größe;b\n1;2\n", encoding="cp1252") == {"Größe": [1], "b": [2]}


@pytest.mark.parametrize("text, decimal_comma, value", [
    ("812", False, 812), ("812.0", False, 812.0), ("0.1", False, 0.1), ("1e3", False, 1000.0), (" 7 ", False, 7),
    ("-2,5", True, -2.5), ("", False, None), ("  ", False, None), ("abc", False, "abc"), ("nan", False, "nan"),
    ("inf", False, "inf"), ("1,5", False, "1,5"),
])
def test_csv_cell(text, decimal_comma, value):
    cell = xlsx.csv_cell(text, decimal_comma)
    assert cell == value and type(cell) is type(value)


def test_text_in_a_column_makes_it_unusable_as_in_xlsx(tmp_path):
    assert not utils.is_numeric_array(_columns(tmp_path, "a\n1\nNaN\n2\n")["a"])
    assert not utils.is_numeric_array(_columns(tmp_path, "a\n1\n\n2\n")["a"])     # an empty line inside the data


def test_csv_and_xlsx_dyads_give_the_same_columns(tmp_path):
    write_dyad(tmp_path / "d")
    write_csv_copies(tmp_path)
    for name in ("P1", "P2"):
        from_xlsx = xlsx.read_xlsx(str(tmp_path / "d" / f"{name}.xlsx"))
        from_csv = xlsx.read_table_file(str(tmp_path / "d" / f"{name}.csv"))
        assert xlsx.get_columns(from_csv, xlsx.CSV_SHEET) == xlsx.get_columns(from_xlsx, "Sheet")


def test_a_csv_file_has_one_sheet(tmp_path):
    (tmp_path / "f.csv").write_text("a\n1\n")
    assert xlsx.read_sheet_names(str(tmp_path / "f.csv")) == [xlsx.CSV_SHEET]
    assert xlsx.read_sheet_names(str(tmp_path / "missing.csv")) is None


def test_dyad_files_are_listed_by_format(tmp_path):
    for name in ("P1.xlsx", "P2.xlsx", "P1.csv", "p2.CSV", "notes.txt", ".P3.csv", "BioSync_wcc_d_metadata.csv"):
        (tmp_path / name).write_text("x")
    assert utils.list_dyad_files(str(tmp_path), xlsx.CSV) == ["P1.csv", "p2.CSV"]
    assert utils.list_dyad_files(str(tmp_path), xlsx.XLSX) == ["P1.xlsx", "P2.xlsx"]
    assert utils.list_dyad_files(str(tmp_path)) == ["P1.xlsx", "P2.xlsx"]


# ---------------------------------------------------------------------------
# WRITING
# ---------------------------------------------------------------------------

TABLES = [{'title': 'metadata', 'columns': ['name', 'value'], 'rows': [['n', 1]]},
          {'title': 'windows', 'columns': ['a', 'b'], 'rows': [[1.5, None]]}]


def test_one_csv_file_per_table(tmp_path):
    written = xlsx.write_tables(str(tmp_path / "BioSync_wcc_d.csv"), TABLES, xlsx.CSV)
    assert written == [str(tmp_path / "BioSync_wcc_d_metadata.csv"), str(tmp_path / "BioSync_wcc_d_windows.csv")]
    assert sorted(os.listdir(tmp_path)) == ["BioSync_wcc_d_metadata.csv", "BioSync_wcc_d_windows.csv"]
    assert read_csv_rows(written[1]) == [["a", "b"], ["1.5", ""]]


def test_xlsx_is_one_file(tmp_path):
    assert xlsx.write_tables(str(tmp_path / "r.xlsx"), TABLES) == [str(tmp_path / "r.xlsx")]
    assert os.listdir(tmp_path) == ["r.xlsx"]


def test_csv_cells_are_typed_for_programs(tmp_path):
    values = [1, 0.1 + 0.2, True, False, None, math.nan, math.inf, "text, with comma", np.float64(2.5), np.int64(3)]
    path, = xlsx.write_tables(str(tmp_path / "r"), [{'title': 't', 'columns': list("abcdefghij"), 'rows': [values]}],
                              xlsx.CSV)
    assert read_csv_rows(path)[1] == ["1", "0.30000000000000004", "TRUE", "FALSE", "", "", "", "text, with comma",
                                      "2.5", "3"]


def test_numbers_keep_all_their_digits(tmp_path):
    values = list(np.random.default_rng(0).normal(size=20))
    path, = xlsx.write_tables(str(tmp_path / "r"), [{'title': 't', 'columns': ['x'], 'rows': [[v] for v in values]}],
                              xlsx.CSV)
    assert xlsx.get_columns(xlsx.read_csv(path), xlsx.CSV_SHEET)["x"] == values


def test_methods_text_keeps_its_letters(tmp_path):
    export_wxcorr_data(str(tmp_path / "r.csv"), export_params(), xlsx.CSV)
    with open(tmp_path / "r_methods_text.csv", encoding="utf-8") as file:
        assert "Tünte" in next(csv.reader(file))[0]


@pytest.mark.parametrize("path, base", [
    ("out/BioSync_wcc_d1.csv", "out/BioSync_wcc_d1"), ("out/BioSync_wcc_d1.XLSX", "out/BioSync_wcc_d1"),
    ("out/BioSync_wcc_dyad_1.2", "out/BioSync_wcc_dyad_1.2"), ("out/r.txt", "out/r.txt"),
])
def test_csv_tables_are_named_after_the_file_without_its_extension(path, base):
    assert xlsx.output_base(path) == base
    assert xlsx.csv_table_path(path, "windows") == f"{base}_windows.csv"


def test_earlier_csv_tables_are_found(tmp_path):
    for name in ("r_metadata.csv", "r_dfa_per_lag.csv", "r.csv", "r_notes.txt", "other_metadata.csv",
                 "r_Notes.csv", "rr_metadata.csv"):
        (tmp_path / name).write_text("x")
    found = xlsx.existing_csv_tables(str(tmp_path / "r.csv"))
    assert [os.path.basename(path) for path in found] == ["r_dfa_per_lag.csv", "r_metadata.csv"]


def test_metadata_of_csv_input_has_no_sheet(tmp_path):
    params = export_params(selected_sheet=xlsx.CSV_SHEET, input_file_a='/data/dyad/a.csv')
    export_wxcorr_data(str(tmp_path / "r.xlsx"), params)
    assert read_metadata(tmp_path / "r.xlsx")['sheet'] is None
    assert read_notes(tmp_path / "r.xlsx")['sheet'] == "CSV files have no sheets"
    assert read_metadata(tmp_path / "r.xlsx")['file_a'] == "a.csv"


# ---------------------------------------------------------------------------
# BATCH AND SURROGATES: the same results from either format
# ---------------------------------------------------------------------------

def _csv_table(path):
    """A CSV table as read_table gives an xlsx sheet, with TRUE/FALSE as booleans."""
    rows = [[{'TRUE': True, 'FALSE': False}.get(cell, cell) for cell in row]
            for row in xlsx.read_csv(str(path))[xlsx.CSV_SHEET]]
    return list(rows[0]), [list(row) for row in rows[1:]]


def _approx(rows):
    return [[pytest.approx(cell, rel=1e-14) if isinstance(cell, float) else cell for cell in row] for row in rows]


@pytest.fixture
def dyads(tmp_path):
    for index in range(3):
        write_dyad(tmp_path / "in" / f"d{index}", seed=index)
    write_csv_copies(tmp_path / "in")
    return tmp_path / "in"


@pytest.mark.parametrize("windowed", [True, False])
def test_batch_gives_the_same_tables_from_and_as_csv(dyads, tmp_path, windowed):
    (tmp_path / "x").mkdir()
    (tmp_path / "c").mkdir()
    from_xlsx = batch_processing.batch_process(batch_params(dyads, tmp_path / "x", checkbox_windowed_xcorr=windowed))
    from_csv = batch_processing.batch_process(batch_params(
        dyads, tmp_path / "c", checkbox_windowed_xcorr=windowed,
        input_format=xlsx.CSV, export_format=xlsx.CSV, selected_sheet=xlsx.CSV_SHEET,
    ))
    analysis = utils.WINDOWED if windowed else utils.STANDARD
    assert from_xlsx['processed'] == from_csv['processed'] == ["d0", "d1", "d2"]
    assert from_csv['summary_file'] == f"BioSync_{analysis}_summary_dyads.csv"

    xlsx_files = sorted(os.listdir(tmp_path / "x"))
    csv_files = sorted(os.listdir(tmp_path / "c"))
    assert [name for name in csv_files if name.endswith(".png")] == [name for name in xlsx_files if name.endswith(".png")]
    for xlsx_name in (name for name in xlsx_files if name.endswith(".xlsx")):
        sheets = xlsx.read_sheet_names(str(tmp_path / "x" / xlsx_name))
        stem = xlsx_name[:-len(".xlsx")]
        assert sorted(f"{stem}_{sheet}.csv" for sheet in sheets) == sorted(
            name for name in csv_files if name.startswith(f"{stem}_") and name[len(stem) + 1:-4] in sheets)
        for sheet in sheets:
            if sheet == 'metadata':
                continue        # names the files and the sheet, which differ
            columns, rows = read_table(tmp_path / "x" / xlsx_name, sheet)
            if sheet == 'dyads':        # the batch summary names each dyad's files
                rows = [[cell.replace(".xlsx", ".csv") if isinstance(cell, str) else cell for cell in row]
                        for row in rows]
            # openpyxl writes 16 significant digits and CSV files all of them, so the last digit can differ
            assert _csv_table(tmp_path / "c" / f"{stem}_{sheet}.csv") == (columns, _approx(rows)), f"{xlsx_name} {sheet}"


def test_batch_reads_only_files_of_the_chosen_format(tmp_path):
    write_dyad(tmp_path / "in" / "d0")
    (tmp_path / "out").mkdir()
    summary = batch_processing.batch_process(batch_params(tmp_path / "in", tmp_path / "out", input_format=xlsx.CSV,
                                                          selected_sheet=xlsx.CSV_SHEET))
    assert summary['failed'] == [("d0", "needs 2 csv files, found 0")]


def test_earlier_csv_results_count_as_results_of_a_batch(tmp_path):
    for name in ("BioSync_wcc_d0_windows.csv", "BioSync_wcc_summary_dyads.csv", "BioSync_surrogates_in_metadata.csv",
                 "data.csv"):
        (tmp_path / name).write_text("x")
    assert batch_processing.find_result_files(str(tmp_path)) == ["BioSync_wcc_d0_windows.csv",
                                                                   "BioSync_wcc_summary_dyads.csv"]


@pytest.mark.parametrize("method, n", [(surrogates.BLOCKS, 20), (surrogates.REPAIRED, 5), (surrogates.WELCH, 6)])
def test_surrogates_give_the_same_result_from_csv(dyads, method, n):
    def run(**overrides):
        params = batch_params(dyads, "", **overrides)
        return surrogates.surrogate_analysis(method, params, str(dyads), n, 7, MEAN_R, block_length=100)
    from_xlsx = run()
    from_csv = run(input_format=xlsx.CSV, selected_sheet=xlsx.CSV_SHEET)
    assert from_csv.real_values == from_xlsx.real_values
    assert list(from_csv.null_values) == list(from_xlsx.null_values)
    assert from_csv.p_value == from_xlsx.p_value or (math.isnan(from_csv.p_value) and math.isnan(from_xlsx.p_value))
    assert from_csv.failures == from_xlsx.failures == []


def test_surrogate_folder_overview_counts_files_of_the_format(dyads, tmp_path):
    write_dyad(tmp_path / "in" / "only_xlsx", seed=9)
    assert surrogates.folder_overview(str(dyads))['n_dyads'] == 4
    assert surrogates.folder_overview(str(dyads), xlsx.CSV)['n_dyads'] == 3


def test_surrogate_result_as_csv(dyads, tmp_path):
    params = batch_params(dyads, "", input_format=xlsx.CSV, selected_sheet=xlsx.CSV_SHEET)
    result = surrogates.surrogate_analysis(surrogates.BLOCKS, params, str(dyads), 10, 1, MEAN_R, block_length=100)
    export_surrogate_result(str(tmp_path / "BioSync_surrogates_in.csv"), params, str(dyads), result, xlsx.CSV)
    assert sorted(name for name in os.listdir(tmp_path) if name.endswith(".csv")) == [
        f"BioSync_surrogates_in_{table}.csv"
        for table in ("dyads", "metadata", "methods_text", "shuffled_versions", "skipped", "surrogate_sets")]
    metadata = {row[0]: row[1] for row in read_csv_rows(tmp_path / "BioSync_surrogates_in_metadata.csv")[1:]}
    assert metadata['sheet'] == "" and metadata['p_value'] == repr(result.p_value)


def test_welch_group_averages_as_csv(dyads, tmp_path):
    params = batch_params(dyads, "", input_format=xlsx.CSV, selected_sheet=xlsx.CSV_SHEET)
    result = surrogates.surrogate_analysis(surrogates.WELCH, params, str(dyads), 6, 1, MEAN_R)
    export_surrogate_result(str(tmp_path / "w.csv"), params, str(dyads), result, xlsx.CSV)
    names = os.listdir(tmp_path)
    assert {"w_avg_real_pairs_windows.csv", "w_avg_random_pairs_windows.csv", "w_avg_real_pairs.png"} <= set(names)
    assert not any(name.endswith(".xlsx") for name in names)


# ---------------------------------------------------------------------------
# THE APP: switching the format, and asking before writing over CSV files
# ---------------------------------------------------------------------------

@pytest.fixture
def loaded(fake_state, tmp_path, monkeypatch):
    """A dyad folder with xlsx and CSV files, loaded as xlsx."""
    write_dyad(tmp_path / "d")
    write_csv_copies(tmp_path)
    fake_state.val_input_format.set(xlsx.XLSX)
    fake_state.val_selected_dyad_dir.set(str(tmp_path / "d"))
    fake_state.val_selected_file_a.set(str(tmp_path / "d" / "P1.xlsx"))
    fake_state.val_random_pair_input_folder.set('')
    fake_state.messages = []
    monkeypatch.setattr(callbacks.messagebox, "showwarning", lambda title, text: fake_state.messages.append(text))
    monkeypatch.setattr(callbacks, "show_loaded_workbooks", lambda: None)
    monkeypatch.setattr(callbacks, "update_surrogate_plan", lambda: None)
    monkeypatch.setattr(callbacks.state, "PARAMS_CHANGED", lambda: None)
    fake_state.errors = []
    monkeypatch.setattr(callbacks, "set_invalid_data", lambda reason: fake_state.errors.append(reason))
    return fake_state


def test_switching_the_format_loads_the_folder_again(loaded, tmp_path):
    loaded.val_input_format.set(xlsx.CSV)
    callbacks.on_input_format_change()
    assert loaded.val_selected_file_a.get() == str(tmp_path / "d" / "P1.csv")
    assert loaded.val_selected_file_b.get() == str(tmp_path / "d" / "P2.csv")
    assert list(callbacks.state.dat_workbook_data["workbook_a"]) == [xlsx.CSV_SHEET]
    assert loaded.errors == [] and loaded.messages == []


def test_switching_to_a_format_the_folder_lacks_unloads_it(loaded, tmp_path):
    for name in ("P1.csv", "P2.csv"):
        os.remove(tmp_path / "d" / name)
    loaded.val_input_format.set(xlsx.CSV)
    callbacks.on_input_format_change()
    assert loaded.val_selected_dyad_dir.get() == str(tmp_path / "d")
    assert (loaded.val_selected_file_a.get(), loaded.val_selected_file_b.get()) == ('', '')
    assert callbacks.state.dat_workbook_data["workbook_a"] is None
    assert loaded.errors == ["Found 0 csv files in d. A dyad folder needs two."]


def test_switching_the_format_without_a_folder_loads_nothing(loaded):
    loaded.val_selected_dyad_dir.set('')
    loaded.val_input_format.set(xlsx.CSV)
    callbacks.on_input_format_change()
    assert loaded.errors == [] and loaded.val_selected_file_a.get() == str(loaded.val_selected_file_a.get())


def test_batch_and_surrogates_read_the_format_of_input_data(fake_state):
    fake_state.val_input_format.set(xlsx.CSV)
    fake_state.val_batch_export_format.set(xlsx.XLSX)
    params = callbacks._analysis_params()
    assert (params['input_format'], params['export_format']) == (xlsx.CSV, xlsx.XLSX)
    fake_state.val_input_format.set('')       # as before the switch existed
    assert callbacks._analysis_params()['input_format'] == xlsx.XLSX


def test_the_export_format_of_a_batch_doesnt_make_a_surrogate_result_out_of_date():
    params = batch_params("in", "out")
    settings = callbacks.surrogate_settings({**params, 'export_format': xlsx.CSV}, None, "in")
    assert settings == callbacks.surrogate_settings({**params, 'export_format': xlsx.XLSX}, None, "in")
    assert settings != callbacks.surrogate_settings({**params, 'input_format': xlsx.CSV}, None, "in")


class _Questions(list):
    answer = True


@pytest.fixture
def save_dialog(monkeypatch, tmp_path):
    asked = _Questions()
    monkeypatch.setattr(callbacks.filedialog, "asksaveasfilename", lambda **kwargs: str(tmp_path / "r.csv"))
    monkeypatch.setattr(callbacks.messagebox, "askyesno", lambda title, text: asked.append(text) or asked.answer)
    return asked


def test_csv_export_doesnt_ask_without_earlier_files(save_dialog, tmp_path):
    assert callbacks._ask_export_path("r", xlsx.CSV) == str(tmp_path / "r.csv")
    assert save_dialog == []


@pytest.mark.parametrize("answer", [True, False])
def test_csv_export_asks_before_writing_over_earlier_files(save_dialog, tmp_path, answer):
    (tmp_path / "r_metadata.csv").write_text("x")
    save_dialog.answer = answer
    assert callbacks._ask_export_path("r", xlsx.CSV) == (str(tmp_path / "r.csv") if answer else None)
    assert "1 CSV file named r_....csv" in save_dialog[0]


def test_csv_export_of_the_loaded_dyad(fake_state, monkeypatch, tmp_path):
    monkeypatch.setattr(callbacks, "_ask_export_path", lambda name, file_format: str(tmp_path / "r.csv"))
    monkeypatch.setattr(callbacks.corr_plot, "flush_update", lambda: None)
    monkeypatch.setattr(callbacks, "_while_exporting", lambda kind, write: (written.append(kind), write()))
    monkeypatch.setattr(callbacks, "_export_params", lambda: {k: v for k, v in export_params().items()
                                                              if k != 'wxcorr'})
    callbacks.state.dat_correlation_data.update(wxcorr=export_params()['wxcorr'], dfa_windows=None,
                                                stationarity_windows=None)
    fake_state.val_checkbox_windowed_xcorr.set(True)
    written = []
    callbacks.export_data(xlsx.CSV)
    assert written == ["csv"]
    assert "r_windows.csv" in os.listdir(tmp_path) and "r.csv" not in os.listdir(tmp_path)


@pytest.mark.parametrize("file_format, shown", [(xlsx.XLSX, True), (xlsx.CSV, False)])
def test_sheet_choice_is_hidden_for_csv(fake_state, monkeypatch, file_format, shown):
    widgets = {'label_select_sheet': FakeWidget(), 'dropdown_select_sheet': FakeWidget()}
    monkeypatch.setattr(gui_updates, "_w", widgets)
    fake_state.val_input_format.set(file_format)
    gui_updates.update_sheet_choice_visibility()
    assert {widget.visible for widget in widgets.values()} == {shown}


def test_no_common_column_in_csv_files_names_no_sheet(fake_state, monkeypatch):
    errors = []
    monkeypatch.setattr(callbacks, "set_invalid_data", errors.append)
    monkeypatch.setitem(callbacks.state.dat_workbook_data, "workbook_a", {xlsx.CSV_SHEET: [("a",), (1,)]})
    monkeypatch.setitem(callbacks.state.dat_workbook_data, "workbook_b", {xlsx.CSV_SHEET: [("b",), (1,)]})
    fake_state.val_selected_sheet.set(xlsx.CSV_SHEET)
    fake_state.val_selected_column.set('- None -')
    callbacks.preprocess_data()
    assert errors == ["The two files have no column with the same name."]
