# BioSync
by [Moritz Wunderwald](mailto:code@moritzwunderwald.de), Ilanit Gordon, Markus Tünte, Stefanie Höhl 2025-2026

[![DOI](https://zenodo.org/badge/917213362.svg)](https://doi.org/10.5281/zenodo.24318412)

Interactive visual toolbox for windowed cross-correlation analysis, optimized for IBI and EDA biosignal data. Load dyad recordings, tune parameters, inspect results, and export or batch-process datasets.

## Using BioSync

Detailed instruction on installation, running, building and updating BioSync are provided here: **[app/README.md](app/README.md)**.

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