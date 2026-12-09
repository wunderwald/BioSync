# BioSync: App
by [Moritz Wunderwald](mailto:code@moritzwunderwald.de), Ilanit Gordon, Markus Tünte, Stefanie Höhl 2025-2026

[![DOI](https://zenodo.org/badge/917213362.svg)](https://doi.org/10.5281/zenodo.24318412)

Interactive visual toolbox for windowed cross-correlation analysis, optimized for IBI and EDA biosignal data. Load dyad recordings, tune parameters, inspect results, and export or batch-process datasets.

---

## Installing the release

The easiest way to use BioSync is a ready-built release: no Python or code needed. Download it from the [Releases page](https://github.com/wunderwald/BioSync/releases), under **Assets** of the newest release:

| System | File |
|---|---|
| macOS (Apple silicon: M1 or newer) | `BioSync-<version>-macOS-AppleSilicon.zip` |
| Windows (64-bit) | `BioSync-<version>-Windows-x64.zip` |
| Linux (64-bit) | `BioSync-<version>-Linux-x64.tar.gz` |

There is no release for Intel Macs (check under **Apple menu → About This Mac → Chip**). On an Intel Mac, [build the app yourself](#building-a-standalone-app).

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

### Updating the release

Download the new release and replace the old app or folder with it. On macOS, the new version has to be allowed once again, as above.

---

## Running and building from source

Only needed to change the code, to run the newest unreleased version, or on a system without a release (such as an Intel Mac).

### Requirements

- **Python 3.11.9 from python.org** ([macOS](https://www.python.org/ftp/python/3.11.9/python-3.11.9-macos11.pkg), [Windows](https://www.python.org/ftp/python/3.11.9/python-3.11.9-amd64.exe)). On Windows, tick **Add python.exe to PATH** in the installer.
  - On macOS, Python before 3.11.7 includes Tk 8.6.12, which makes the window ignore clicks until its title bar is clicked ([python/cpython#110218](https://github.com/python/cpython/issues/110218)).
  - Newer Python versions haven't been tested, and Python from Homebrew or the Microsoft Store doesn't work reliably.
- Optional, for an easy start: [GitHub Desktop](https://desktop.github.com/download/) to download and update the code, and [VS Code](https://code.visualstudio.com/Download) to run it.

The commands below use `python3.11` on macOS. On Windows, use `py -3.11` instead.

### Getting the code

Clone `https://github.com/wunderwald/BioSync`, for example in GitHub Desktop with **Add → Clone Repository…**, then open the folder in VS Code.

### Installing the packages

In a terminal (in VS Code: **Terminal → New Terminal**):

```bash
cd app
python3.11 -m pip install -r requirements.txt
```

Using a virtual environment is optional but recommended to keep dependencies isolated:

```bash
cd app
python3.11 -m venv .venv

# activate (macOS / Linux)
source .venv/bin/activate

# activate (Windows)
.venv\Scripts\activate

python -m pip install -r requirements.txt
```

The environment only needs to be created once. On subsequent sessions, just re-run the `activate` line before launching the app.

### Running

Open `app/app.py` in VS Code and click the play button, or from inside `app/`:

```bash
python3.11 app.py
```

If VS Code reports a missing module, check the Python version shown at the bottom right when `app.py` is open, and choose Python 3.11.

### Building a standalone app

BioSync ships a `build.py` script that runs PyInstaller with `BioSync.spec`. From inside the `app/` directory:

```bash
python3.11 -m pip install -r requirements-build.txt
python3.11 build.py
```

The build doesn't ask anything. The result is in `app/dist/`:

- **macOS:** `BioSync.app`. An app built on your own Mac opens without the warning described under [macOS](#macos). A copy sent to another Mac, e.g. by AirDrop or download, gets the warning there and has to be allowed in the same way.
- **Windows:** the folder `BioSync`, with `BioSync.exe` inside. Keep the whole folder together.
- **Linux:** the folder `BioSync`, with the program `BioSync` inside.

A Windows app has to be built on Windows, a Linux app on Linux, and a macOS app on a Mac. The app runs only on the kind of Mac it was built on: Apple silicon or Intel. The releases are built the same way by `.github/workflows/release.yml`. If the build warns about Tk, the Python used is too old, and the app would ignore clicks. Files the app loads at runtime, such as the theme, are listed in `datas` in `BioSync.spec`.

### Updating the code

Pull the newest version, for example with **Fetch origin** and **Pull origin** in GitHub Desktop. Then run the installation command again, because the required packages may have changed, and rebuild a built app.

---

## Signal properties

The **Signal Properties** section of the Correlation tab describes the signals, under two headings: **Stationarity** (a KPSS test) and **Persistence** (DFA).

**KPSS** tests whether a signal varies around a constant mean. Its null hypothesis is "stationary", so p < 0.05 says a signal isn't. It tests the signal as it is correlated (resampled for event-based data):

- **Windowed cross-correlation:** each window, as the correlation cuts it. The tab shows how many windows of each person have p ≥ 0.05, so that window sizes can be compared: windows short enough to be stationary are what windowed cross-correlation assumes.
- **Standard cross-correlation:** the whole signal, which standard cross-correlation assumes to be stationary.

p is read from the table of Kwiatkowski et al. (1992), so it lies between 0.01 and 0.10, and the number of lags is chosen from the data; the values are those of `statsmodels.tsa.stattools.kpss(x, regression='c', nlags='auto')`. Two limits: p ≥ 0.05 doesn't show that a window is stationary, only that the test found no evidence against it, and very smooth signals such as EDA fail more often than they should. In simulations of stationary signals that each keep 95% of the previous sample, only about half of the windows pass. The exports have the shares of stationary windows, or the p of each whole signal, in their `metadata` sheet, and the p of each window in `windows`.

**DFA** (detrended fluctuation analysis) measures how long fluctuations persist, as an exponent α:

- **DFA α of the input data:** each person's signal. For event-based data, the original intervals, as resampling raises α.
- **DFA α of the correlations over time:** the series of windowed correlations, which is about the dyad. It needs windows that don't overlap, and long recordings.

Each α is named after what it says (Hardstone et al., 2012): below 0.4 *anti-persistent*, 0.4 to 0.6 *no memory, like white noise*, 0.6 to 1 *persistent*, above 1 *drift, like a random walk* (no longer stationary). An estimate is never exactly 0.5, so the band around it is a choice; the limits are `NO_MEMORY_RANGE` and `DRIFT_ABOVE` in `analysis.py`. On the test data, all 66 EDA signals drift (α 1.19 to 2.02); of 60 IBI signals, 48 are persistent, 6 have no memory and 6 drift (α 0.42 to 1.18).

## Output files

Every file BioSync writes is called `BioSync_<analysis>_<dyad or folder>`: `wcc` for windowed and `scc` for standard cross-correlation, `surrogates` for the Surrogates tab. Batch writes an xlsx and a PNG for each dyad, a summary of all dyads, and `BioSync_wcc_group-average` for windowed correlation. A dyad folder called `summary` or `group-average` would have its files replaced by these, and batch warns about it. Files starting with `BioSync_` are never read as a person's recording.

A correlation file has one table per sheet, with column names in the first row, so that each can be read in one call, e.g. `pandas.read_excel(path, sheet_name="windows")`:

| Sheet | Content |
|---|---|
| `metadata` | `name`, `value` and `note` of each setting and single result: files, sheet, column, data type, sampling rate, settings in samples, DFA α (its category in `note`), KPSS |
| `windows` | windowed: one row per window: `window`, `start_index`, `center_index`, `r_max`, `tau_max`, `avg_z_transformed_corr`, `var_z_transformed_corr`, `kpss_p_a`, `kpss_p_b` |
| `correlations` | windowed: windows × lags, rows labelled with the window's start index and columns with the lag in samples. Standard: `lag`, `correlation` |
| `signals` | `sample`, `signal_a`, `signal_b`, as they were correlated (z-scored if "standardise" is on) |
| `dfa_per_lag` | windowed: `lag`, `alpha` of the correlations over time, empty when DFA over time isn't available |

Batch also writes **`BioSync_<wcc|scc>_summary.xlsx`**, to compare dyads without opening each file:

- `dyads`: one row per dyad folder: `dyad`, `status` (`ok` or `failed`), `note` (why it failed, or e.g. which files were used), `file_a`, `file_b`, then the dyad's values. Windowed: `windows`, `mean_r`, `mean_abs_r`, `mean_abs_r_max`, `mean_r_at_lag_0` (the measures of the Surrogates tab), DFA α and the KPSS shares. Standard: `r_max` and `tau_max` (the largest correlation with its sign, and its lag), `mean_r`, `mean_abs_r`, `mean_r_at_lag_0`, DFA α and the KPSS p.
- `metadata`: the settings of the run, and how many dyads were processed and failed.
- `columns`: what each column means, and why a column is empty, e.g. `mean_abs_r_max` with "average windows".

The group average has `metadata`, `windows` (without KPSS) and `correlations`.

An export of the **Surrogates** tab (`BioSync_surrogates_<folder>.xlsx`) has the same kind of tables:

| Sheet | Content |
|---|---|
| `metadata` | method, measure, sides, p (and t for Welch), the `summary` sentence, the means, the correlation settings, seed and counts |
| `surrogate_sets` | shuffled blocks and re-paired people: `set`, `value` of each surrogate set |
| `dyads` | `dyad`, `value`; shuffled blocks also each dyad's own `p_value`, the range of its shuffled versions and `block_orders_possible` |
| `shuffled_versions` | shuffled blocks: the value of every shuffled version, one column per dyad |
| `random_pairs` | re-paired people and Welch: `pair`, `file_a`, `file_b`, `value` of each random pair (Welch: in the order drawn, repeats included) |
| `files_left_out` | re-paired people and Welch: recordings that couldn't be in a random pair, and why |
| `skipped` | dyads or pairs without a value, and why |

Sheets a method has are always there, empty when there is nothing to list. Welch with windowed correlation also writes the group averages of the real dyads and the random pairs next to the file (`…_avg_real_pairs`, `…_avg_random_pairs`). Numbers are numbers, settings are TRUE/FALSE, and a value that's missing is an empty cell, with the reason in `note`. Lags and windows are in samples; `sampling_rate_hz` converts them to seconds when it is known.

**Methods text.** The last sheet of every exported xlsx file, `methods_text`, holds a single cell with a paragraph for the methods section of a paper. It describes what BioSync did with the settings of that export: preprocessing, window, step and lag settings (in samples, and in seconds when the sampling rate is known), what was extracted per window, and for surrogate tests the method, measure, number of surrogates, sides and seed. It never contains results, so files analysed with the same settings have the same text. It cites the software by its Zenodo DOI, which always points to the latest version, and ends with the full reference. The text is built in `methods_text.py`; the citation is in its `CITATION_IN_TEXT` and `REFERENCE`.

## Surrogate analysis

The **Surrogates** tab tests whether the real dyads in a folder are more coupled than surrogates, in which coupling can't exist. It uses the settings of the Input Data and Correlation tabs. Each surrogate gives the same number as a real dyad, and p is the share of surrogates at least as extreme as the real value, counting the real value as one of them: `p = (1 + surrogates at least as extreme) / (surrogates + 1)`. So p is never 0, and with 1000 surrogates it can't go below 0.001 (0.002 two-sided).

### Methods

| Method | Surrogates | Question | Result |
|---|---|---|---|
| **Shuffled blocks** (default) | Partner B's signal cut into blocks of the block length (default: the window size) and put in a random order. Leftover samples stay at the end. | Does the moment-to-moment timing between these two people matter? | p for each dyad, and for the group |
| **Re-paired people** | Sets of pairs of people from different dyads, each as large as the real group | Are partners more in sync than strangers recorded in the same setting? | p for the group |
| **Welch's t-test** | Random pairs drawn with replacement, compared with the real dyads by a t-test | As in earlier versions | p for the group |

- **Shuffled blocks** break the time course that all participants share, such as reactions to the same task at the same moments, or the same slow drift, so they count it as coupling. Longer blocks keep more of it and make the test stricter: the block length changes the result and has to be reported. A dyad needs at least 5 blocks. The p-values of single dyads aren't corrected for testing many dyads: with 33 dyads, 1 or 2 are expected below 0.05 by chance.
- **Re-paired people** keep that shared time course in the surrogates, so they don't count it as coupling. With few dyads only few different sets exist, and the app warns when that limits p.
- **Welch's t-test** is only there to repeat results of earlier versions. It treats every random pair as independent, but the same people appear again and again, so its p isn't exact: in simulations it found coupling in 2% to 8% of groups without any, depending on the data.

### Measures

One number per dyad, pair or surrogate:

- **mean r** (default): the average correlation over all windows and lags.
- **mean |r|**: the average correlation over all windows and lags, without its sign, so that positive and negative coupling don't cancel out. Strangers also have a mean |r| above 0, which the surrogates share. Not available with "average windows", which averages the signed correlations first.
- **mean |r_max|**: the strongest correlation at any lag in each window, without its sign, averaged over the windows. It is high even for strangers, which the surrogates share, so the comparison is fair, but it can be less sensitive. Not available with "average windows".
- **mean r at lag 0**: the correlation without delay, averaged over the windows. Not available with "average windows", or when the lag filter leaves out lag 0.

### One-sided or two-sided

The app decides this from the measure and settings, so it can't be chosen after seeing the result:

- **One-sided (real higher):** mean |r| and mean |r_max|, and every measure when "absolute correlation values" is on, because coupling can only make these values higher.
- **Two-sided:** mean r and mean r at lag 0 of signed correlations, because coupling can also be negative. p is twice the smaller one-sided p, at most 1. Welch's t-test is always two-sided.

### Results

Before a run, the tab says in one sentence what will be tested, in red what stops the run, and in orange what will limit the result. A run doesn't write anything: the plot area of the tab shows the result until the next run. If settings change, the result stays and is marked as coming from the earlier settings. The Export section below the run saves the last result with the settings it was run with: **Export XLSX** writes the result as tables (see "Output files"), and **Export PNG** saves the figure. Report the method, the measure, the sides, the number of surrogates, the seed, the block length for shuffled blocks, and p: the `summary` row of the export's `metadata` has them in one sentence.

---

## Developer reference

How the code is organised and tested, for changing or extending BioSync: **[DEVELOPER.md](DEVELOPER.md)**.
