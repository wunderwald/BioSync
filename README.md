# BioSync
by [Moritz Wunderwald](mailto:code@moritzwunderwald.de), Ilanit Gordon, Markus Tünte, Stefanie Höhl 2025-2026

[![DOI](https://zenodo.org/badge/917213362.svg)](https://doi.org/10.5281/zenodo.24318412)

Interactive visual toolbox for windowed cross-correlation analysis, optimized for IBI and EDA biosignal data. Load dyad recordings, tune parameters, inspect results, and export or batch-process datasets.

## Getting started

### 1. Install BioSync

Download the app for your system from the **[Releases page](https://github.com/wunderwald/BioSync/releases)**, under **Assets** of the newest release. No Python or programming is needed:

| System | File |
|---|---|
| macOS 11 (Big Sur) or newer, Apple silicon (M1 or newer) | `BioSync-<version>-macOS-AppleSilicon.zip` |
| Windows, 64-bit | `BioSync-<version>-Windows-x64.zip` |
| Linux, 64-bit (Ubuntu 22.04 or newer) | `BioSync-<version>-Linux-x64.tar.gz` |

The apps aren't signed, so macOS and Windows warn the first time they're opened. [How to open them anyway](app/README.md#installing-the-release). On an Intel Mac or another system, [run BioSync from source](app/README.md#running-and-building-from-source).

### 2. Try it with the example data

Download this repository (green **Code** button → **Download ZIP**) and unzip it. The folder `simulated_data/dyads_simulated` holds three simulated dyads of interbeat intervals (IBI):

| Folder | What was simulated |
|---|---|
| `ex1_drifting_coupling` | the partners drift into synchrony without delay in the middle of the recording, and out of it again |
| `ex2_leader_follower` | in the same segment, person B follows person A by 4 seconds |
| `ex3_no_coupling` | no coupling at all |

1. **Input Data tab:** click **Choose Dyad Folder** and pick `ex1_drifting_coupling`. Select the sheet **IBI Series** and the column **IBI_ms**. BioSync recognises the data as event-based and resamples it to 5 Hz. Both signals appear in the plot.
2. **Correlation tab:** the heatmap shows the correlation of the two signals for each window (horizontal) and lag (vertical). With the default settings (windows of 30 s, moved by 15 s, lags up to ±6 s), a band appears at lag 0 in the middle of the recording: the simulated synchrony. Change the settings and watch the plots update. Load `ex2_leader_follower` to see the band move to a positive lag, where A leads B.
3. **Export & Batch tab:** **Export XLSX** and **Export Plots** save the result of the loaded dyad. For **batch processing**, select `dyads_simulated` as input folder and any empty folder as output folder: BioSync analyses every dyad with the current settings and writes a summary with one row per dyad.
4. **Surrogates tab:** select `dyads_simulated` and click **Run surrogate analysis**. BioSync tests whether each dyad is more coupled than versions of itself with partner B's signal cut into blocks and shuffled.

### 3. Prepare your own data

BioSync reads one folder per dyad, with one Excel file (`.xlsx`) per person:

```
my_study/
├── dyad_01/
│   ├── dyad_01_mother.xlsx    ← person A (first in alphabetical order)
│   └── dyad_01_child.xlsx     ← person B
├── dyad_02/
│   └── ...
```

- **Same sheet and column in both files:** both files of a dyad need a sheet and a column of the same name, which you choose in the app from dropdowns. Use the same names for all dyads if you want to batch-process them.
- **Order:** the file that comes first in alphabetical order is person A.
- **Numbers only:** the column must contain only numbers, without empty cells. Handle missing values before loading.
- **More files:** if a folder holds more than two files, BioSync uses the first two with the same sheets and says which. Files whose name starts with `BioSync_`, such as results, are ignored.
- **Header row:** a column name in the first row is optional; untick **columns have headers** if there is none.

**Event-based data,** such as IBI, has one interval per row, in milliseconds. BioSync reads the first value as the time from the start of the recording to the first beat, and the last value as the time from the last beat to the end of the recording, so neither is used as an interval. If your data has no such values, start and end the column with a 0.

**Fixed-rate data,** such as EDA, has one value per sample, recorded at the same rate for both people and starting at the same moment. If the sheet has a time column next to the data, BioSync reads the sampling rate from it; otherwise you can enter the rate, so that parameters are also shown in seconds.

**Converting your files:**
- **CSV:** the [CSV scripts](#working-with-csv-files) convert CSV files to xlsx and back.
- **Group recordings:** `utils/group_to_dyads.py` turns recordings of groups (one folder per person, one file per condition) into one folder for every possible pair and condition. Set the paths at the top of the script.

## Using BioSync

Detailed instruction on installation, running, building and updating BioSync are provided here: **[app/README.md](app/README.md)**.

To change or extend the code: **[app/DEVELOPER.md](app/DEVELOPER.md)** (code structure, tests, design notes).

## Citing BioSync

If you use BioSync in your research, please cite it:

>Wunderwald, M., Gordon, I., Tünte, M., & Höhl, S. (2026). BioSync (Version v1.0.1) [Computer software]. Zenodo. https://doi.org/10.5281/zenodo.24318412

That DOI always points to the latest version. To cite the exact version you used, pick it from the version list on the [Zenodo record](https://doi.org/10.5281/zenodo.24318412). GitHub's "Cite this repository" button gives APA and BibTeX formats.

---

## Project Structure

```
BioSync/
├── app/              # Main application 
├── simulated_data/   # Jupyter notebook generating dyadic IBI test data
└── utils/            # helper scripts: group_to_dyads.py, csv_to_xlsx.py, xlsx_to_csv.py
```

## Working with CSV files

BioSync reads and writes xlsx files. Two small scripts in `utils/` convert to and from CSV, using the same Python environment as the app:

```bash
python utils/csv_to_xlsx.py recording.csv --sheet "IBI Series"   # recording.xlsx, readable by BioSync
python utils/xlsx_to_csv.py BioSync_wcc_dyad1.xlsx               # one CSV file per sheet of a result
```

Give both recordings of a dyad the same `--sheet` name, as BioSync reads the same sheet and column from both. Comma- and semicolon-separated files both work, the latter with decimal commas as Excel saves them in many languages.