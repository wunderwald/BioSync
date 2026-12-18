# BioSync: Developer guide

How the code is organised, tested and started, for changing or extending BioSync. To install and use the app, see the [README](../README.md) and the [user guide](user-guide.md).

## Tests

From the repository root, with the virtual environment active:

```bash
pip install -r app/requirements-dev.txt
pytest
```

Tests run on every core (`pytest-xdist`, set in `pytest.ini`), and all of them take about 40 seconds. While working, run only what you need:

| Command | Runs |
|---|---|
| `pytest -m "not slow"` | everything except the surrogate simulation and the real-window check (about 20 seconds) |
| `pytest tests/test_dfa.py` | one file; each `tests/test_*.py` covers one part of the app |
| `pytest -k stationarity` | tests whose name contains a word |
| `pytest --lf` | only the tests that failed last time |
| `pytest -x` | stops at the first failure |
| `pytest -n 0` | one test after another, e.g. to read `print` output or use a debugger; also a bit faster for a single file |

Run all of them before a commit. Figures are saved at a low resolution in the tests (`plot.PNG_DPI`), as writing them at 300 dpi took most of the time of every test that runs a batch.

`tests/surrogate_simulation.py` checks the surrogate tests on simulated dyads with known coupling. The test suite runs a small version; the full run takes about half an hour: `python tests/surrogate_simulation.py --groups 200`.

## Entry point

**`app.py`** (~80 lines) — orchestrator only. Creates the CTk window, then calls into the modules below in order:
`state` → `validation` → `callbacks` → `layout` → `gui_updates` → `corr_plot` → `mainloop`.

## App modules

| Module | Responsibility |
|---|---|
| `state.py` | All `tk.Var` declarations and data containers (`dat_workbook_data`, `dat_physiological_data`, `dat_correlation_data`, `dat_plot_data`). Also holds the `PARAMS_CHANGED()` trigger and `analysis_config()`. Initialised via `init_state()` after the CTk window exists. |
| `validation.py` | Pure input-validation logic — `check_window_size`, `check_max_lag`, `check_lag_filter`, etc. No widget references; reads/writes only from `state`. |
| `callbacks.py` | All user-event handlers: entry/checkbox/dropdown `on_*` callbacks, file pickers, XLSX and CSV data loading (and loading again when the format switch changes), signal pre-processing, export handlers, batch processing, and random-pair analysis. Widget references needed for dropdown updates are injected via `register_dropdowns()` / `register_tabview()` after the layout is built. |
| `layout.py` | Builds every widget across the four tabs (Input Data, Correlation, Export & Batch, Surrogates) inside a single `build_layout()` call. Returns a dict of widget references consumed by `gui_updates` and `corr_plot`. |
| `gui_updates.py` | Reactive layer — functions that update widget appearance (border colours, error labels, show/hide panels, button enable/disable) in response to state-variable changes. Registered as `trace_add` callbacks via `setup_traces()`. Widget references are injected via `register_widgets()`. |
| `corr_plot.py` | Runs windowed or standard cross-correlation + DFA + KPSS when `PARAMS_CHANGED` events change their settings, updates the matplotlib figure (on the Surrogates tab: the last surrogate result, marked when its settings have changed since), and refreshes the canvas. Separated into `_update_wxcorr_data`, `_update_sxcorr_data`, `update_plot`, `update_canvas`, and the top-level `UPDATE()` loop, which `schedule_update()` runs and `flush_update()` runs early. |

## Processing modules

| Module | Responsibility |
|---|---|
| `analysis.py` | `AnalysisConfig` and `analyze_dyad`: the pipeline shared by the GUI, batch and surrogate tests, so that they can't give different results. |
| `signal_processing.py` | Resampling and alignment of raw IBI / EDA signals (`preprocess_dyad`). |
| `cross_correlation.py` | `windowed_cross_correlation` and `standard_cross_correlation` algorithms. The windowed one computes many windows at once, and a test checks that it matches the original window-by-window computation exactly. |
| `measures.py` | The number each dyad contributes to a random-pair or surrogate test: mean r, mean \|r\|, mean \|r_max\| or mean r at lag 0 (`dyad_measure`), and which settings rule one out (`measure_problem`). |
| `surrogates.py` | Tests that compare real dyads with surrogates, in which coupling can't exist. `surrogate_analysis` runs any of the three methods and returns a `SurrogateResult`: re-paired people (`repaired_pair_test`), shuffled blocks of partner B's signal (`block_shuffle_test`, which also gives a p-value for each dyad), and random pairs with Welch's t-test (`welch_random_pair_test`, the test of earlier versions, which draws pairs exactly as they did). Each reads every recording once, and leaves files without the selected sheet out of random pairs. It also has what the Surrogates tab shows before a run (`plan_summary`, `choice_problem`, `folder_overview`). |
| `stationarity.py` | KPSS test of level stationarity (`kpss_p_values`, `window_p_values`), and what the Correlation tab shows (`signal_stationarity`, `format_stationarity`). Vectorised over windows; the same values as statsmodels, which isn't a dependency. |
| `dfa.py` | Detrended Fluctuation Analysis — `dfa`, `dfa_wxcorr`, `dfa_wxcorr_window_averages`. `analysis.py` decides which series it runs on. |
| `plot.py` | Matplotlib figure factories for preprocessing preview, windowed xcorr, and standard xcorr plots, and for surrogate test results (`plot_surrogate_result`). |
| `methods_text.py` | The methods paragraph in the `methods_text` sheet of every export (`correlation_text`, `surrogate_text`), built from the settings only, and the software citation. |
| `export.py` | Writes result files, as xlsx or CSV: correlation results of a dyad and the group average as one table per sheet (`export_wxcorr_data`, `export_sxcorr_data`, `export_avg_wxcorr_data`, see [Output files](user-guide.md#output-files)), and surrogate tests, also as tables (`export_surrogate_result`; `export_surrogate_figure` saves the result figure as PNG). Always exports raw (non-sigmoid) correlation values. |
| `batch_processing.py` | Iterates a folder of dyads, runs the full analysis pipeline on each, and saves per-dyad tables (xlsx or CSV, `export_format`) + PNG output (`BioSync_wcc_<dyad>`, `BioSync_scc_<dyad>`) and the group average (`BioSync_wcc_group-average`). Finds the results of earlier runs, also under the names of earlier versions. |
| `xlsx.py` | Reading and writing tables as xlsx (openpyxl) or CSV. `read_xlsx` returns the values of all sheets and closes the file; `read_csv` returns a CSV file as a workbook with the single sheet `CSV_SHEET`, so that everything after reading is the same for both formats (`csv_style` finds the separator and decimal comma, `csv_cell` makes numbers numbers); `read_table_file` picks by extension. `write_tables` writes one table per sheet, or per CSV file (`<name>_<table>.csv`), with typed cells (`typed_cell`: numbers, TRUE/FALSE, text, and empty cells for missing values). |
| `utils.py` | Small helpers (`is_numeric_array`, `count_subdirectories`, `resource_path`, …), and the names of output files: `output_name` gives `BioSync_<analysis>_<subject>`, and `list_dyad_files` lists the files of one format in a dyad folder and skips such files. |

## Initialization order

```
tk theme (no window needed)
  └─ app = tk.CTk()
       └─ state.init_state()          # tk.Vars require a live window
            └─ validation.make_validator(app)
            └─ validation.make_signed_validator(app)
            └─ callbacks.setup_traces()
                 └─ layout.build_layout()   # creates all widgets; injects refs into callbacks
                      └─ gui_updates.register_widgets() + setup_traces()
                           └─ corr_plot.setup()   # creates matplotlib canvas
                                └─ UPDATE() + mainloop()
```

## Key design notes

- **Late-registration pattern**: `callbacks.py` and `gui_updates.py` hold `_dropdowns` / `_widgets` dicts that are populated by `layout.py` after widgets are created. This avoids circular imports while keeping logic decoupled from widget construction.
- **Background jobs**: batch processing and surrogate analysis run on another thread through `callbacks._start_job`. Tk only works on the main thread, so a job gets a copy of the settings up front, must not use `state` or any widget, and reports progress through a queue.
- **Sigmoid is display-only and hidden**: the sigmoid-scaled view affected only the on-screen plot, and its checkbox is hidden for now (`subgroup_sigmoid` in `layout.py` is built but not placed), so the plot shows raw values. All XLSX exports always contain raw correlation values.
- **Single update trigger**: `state.PARAMS_CHANGED()` increments `val_UPDATE_COUNT`, which schedules `corr_plot.UPDATE()` via a single `trace_add`, so repeated changes run it once. Typing passes `debounce=True` to wait 250 ms for a pause. Everything re-renders from one place. Anything that reads the results straight after a change has to call `corr_plot.flush_update()` first.
