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

The apps aren't signed, so macOS and Windows warn the first time they're opened: see [Installing BioSync](#installing-biosync) for how to open them anyway. There is no release for Intel Macs (check under **Apple menu → About This Mac → Chip**); on an Intel Mac or another system, [run BioSync from source](docs/user-guide.md#running-and-building-from-source).

### 2. Try it with the example data

Download this repository (green **Code** button → **Download ZIP**) and unzip it. The folder `simulated_data/dyads_simulated` holds three simulated dyads of interbeat intervals (IBI):

| Folder | What was simulated |
|---|---|
| `ex1_drifting_coupling` | the partners drift into synchrony without delay in the middle of the recording, and out of it again |
| `ex2_leader_follower` | in the same segment, person B follows person A by 4 seconds |
| `ex3_no_coupling` | no coupling at all |

1. **Input Data tab:** click **Choose Dyad Folder** and pick `ex1_drifting_coupling`. Select the sheet **IBI Series** and the column **IBI_ms**. BioSync recognises the data as event-based and resamples it to 5 Hz. Both signals appear in the plot.
2. **Correlation tab:** the heatmap shows the correlation of the two signals for each window (horizontal) and lag (vertical). With the default settings (windows of 30 s, moved by 15 s, lags up to ±6 s), a band appears at lag 0 in the middle of the recording: the simulated synchrony. Change the settings and watch the plots update. Load `ex2_leader_follower` to see the band move to a positive lag, where A leads B.
3. **Export & Batch tab:** **XLSX**, **CSV** and **Plots** save the result of the loaded dyad. For **batch processing**, select `dyads_simulated` as input folder and any empty folder as output folder: BioSync analyses every dyad with the current settings and writes a summary with one row per dyad.
4. **Surrogates tab:** select `dyads_simulated` and click **Run surrogate analysis**. BioSync tests whether each dyad is more coupled than versions of itself with partner B's signal cut into blocks and shuffled.

### 3. Prepare your own data

BioSync reads one folder per dyad, with one file per person: Excel (`.xlsx`) or CSV (`.csv`), as set by the **XLSX | CSV** switch above **Choose Dyad Folder** (see [Working with CSV files](#working-with-csv-files)):

```
my_study/
├── dyad_01/
│   ├── dyad_01_mother.xlsx    ← person A (first in alphabetical order)
│   └── dyad_01_child.xlsx     ← person B
├── dyad_02/
│   └── ...
```

- **Same sheet and column in both files:** both files of a dyad need a sheet and a column of the same name, which you choose in the app from dropdowns. CSV files have no sheets, only columns. Use the same names for all dyads if you want to batch-process them.
- **Order:** the file that comes first in alphabetical order is person A.
- **Numbers only:** the column must contain only numbers, without empty cells. Handle missing values before loading.
- **More files:** if a folder holds more than two files, BioSync uses the first two with the same sheets and says which. Files whose name starts with `BioSync_`, such as results, are ignored.
- **Header row:** a column name in the first row is optional; untick **columns have headers** if there is none.

**Event-based data,** such as IBI, has one interval per row, in milliseconds. BioSync reads the first value as the time from the start of the recording to the first beat, and the last value as the time from the last beat to the end of the recording, so neither is used as an interval. If your data has no such values, start and end the column with a 0.

**Fixed-rate data,** such as EDA, has one value per sample, recorded at the same rate for both people and starting at the same moment. If the sheet has a time column next to the data, BioSync reads the sampling rate from it; otherwise you can enter the rate, so that parameters are also shown in seconds.

**Converting your files:**
- **Group recordings:** `utils/group_to_dyads.py` turns recordings of groups (one folder per person, one file per condition) into one folder for every possible pair and condition. Set the paths at the top of the script.

## Installing BioSync

Download the file for your system as described in [Getting started](#1-install-biosync), then:

### macOS

1. Unzip the download by double-clicking it (Safari may already have done that).
2. Drag `BioSync.app` into **Applications**.

BioSync isn't signed with a paid Apple developer certificate, so macOS blocks it the first time it is opened, with a warning like *"BioSync" Not Opened: Apple could not verify "BioSync" is free of malware*. This doesn't mean anything is wrong with the app. To allow it, once:

1. Double-click BioSync, and close the warning with **Done** (not **Move to Trash**).
2. Open **System Settings → Privacy & Security** and scroll down to **Security**. Next to the message about BioSync, click **Open Anyway**. The button is only there for about an hour after step 1.
3. Confirm with **Open Anyway** and your password or Touch ID.

From then on, BioSync opens normally. On macOS 14 (Sonoma) and earlier, there's a shortcut: right-click the app, choose **Open**, then **Open** again.

If macOS instead says *"BioSync" is damaged and can't be opened. You should move it to the Trash.*, the app isn't damaged either: macOS says this about some downloaded apps without a signature. Remove the "downloaded from the internet" mark in **Terminal** (in Applications → Utilities), then open BioSync normally:

```bash
xattr -dr com.apple.quarantine /Applications/BioSync.app
```

### Windows

1. Right-click the download and choose **Extract All…**. BioSync doesn't run from inside the zip.
2. Open the extracted `BioSync` folder and double-click `BioSync.exe`. Keep the whole folder together: the exe needs the files next to it. For a desktop shortcut, right-click `BioSync.exe` → **Send to → Desktop (create shortcut)** (on Windows 11, under **Show more options**).

The first time, Windows may show *Windows protected your PC*, because the app isn't signed. Click **More info**, then **Run anyway**.

### Linux

```bash
tar -xzf BioSync-<version>-Linux-x64.tar.gz
./BioSync/BioSync
```

The release is built on Ubuntu 22.04 and needs a distribution at least that recent.

### Updating

Download the new release and replace the old app or folder with it. On macOS, the new version has to be allowed once again, as above.

## Documentation

- **[User guide](docs/user-guide.md):** running and building BioSync from source, and what BioSync computes and exports: signal properties (stationarity, persistence), output files, surrogate analysis.
- **[Developer guide](docs/developer-guide.md):** to change or extend the code: code structure, tests, design notes.

## Citing BioSync

If you use BioSync in your research, please cite it:

>Wunderwald, M., Gordon, I., Tünte, M., & Höhl, S. (2026). BioSync (Version v1.0.1) [Computer software]. Zenodo. https://doi.org/10.5281/zenodo.24318412

That DOI always points to the latest version. To cite the exact version you used, pick it from the version list on the [Zenodo record](https://doi.org/10.5281/zenodo.24318412). GitHub's "Cite this repository" button gives APA and BibTeX formats.

---

## Project Structure

```
BioSync/
├── app/              # Main application 
├── docs/             # user guide and developer guide
├── simulated_data/   # example dyads (dyads_simulated) and the notebook that simulated them
└── utils/            # helper scripts: group_to_dyads.py, csv_to_xlsx.py, xlsx_to_csv.py
```

## Working with CSV files

BioSync reads and writes CSV files as well as xlsx files:

- **Reading:** set the switch above **Choose Dyad Folder** on the Input Data tab to **CSV**. Batch processing and the surrogate analysis then read CSV files too. Values can be separated by commas, with a decimal point (`1.5`), or by semicolons or tabs, with a decimal comma (`1,5`), as Excel saves CSV files in many languages. A file with a single column of decimal commas needs a header row. Files can be UTF-8 or Windows-1252 encoded.
- **Writing:** the **CSV** buttons, and **Save tables as CSV** for batch processing, write one CSV file per table, named `<name>_<table>.csv`, such as `BioSync_wcc_dyad1_windows.csv`. They use commas, a decimal point and UTF-8, which R and pandas read by default. Plots are PNG files either way.

Two small scripts in `utils/` convert single files, using the same Python environment as the app:

```bash
python utils/csv_to_xlsx.py recording.csv --sheet "IBI Series"   # recording.xlsx
python utils/xlsx_to_csv.py BioSync_wcc_dyad1.xlsx               # one CSV file per sheet
```