"""
The methods text: a paragraph for papers in the last sheet of every exported xlsx file. It describes the settings,
never the results, and cites the software by its DOI, without a version.
"""
import dataclasses
import os

import openpyxl
import pytest

import batch_processing
import export
import surrogates
from helpers import batch_params, export_params, write_dyad
from measures import MEAN_ABS_R_MAX, MEAN_R, R_AT_LAG_0
from methods_text import (
    CITATION_IN_TEXT, METHODS_SHEET, REFERENCE, _number, correlation_text, surrogate_text,
)

DOI = "https://doi.org/10.5281/zenodo.24318412"


def _config(**overrides):
    settings = dict(window_size=150, step_size=75, max_lag=30, lag_filter_min=-30, lag_filter_max=30, max_lag_sxc=150)
    return dataclasses.replace(export_params()['config'], **{**settings, **overrides})


def _text(path):
    """The methods text of an exported file, checking that it is the only cell of the last sheet."""
    workbook = openpyxl.load_workbook(path)
    assert workbook.sheetnames[-1] == METHODS_SHEET
    rows = list(workbook[METHODS_SHEET].iter_rows(values_only=True))
    assert len(rows) == 1 and len(rows[0]) == 1, "one single cell"
    return rows[0][0]


# ---------------------------------------------------------------------------
# WORDING OF THE SETTINGS
# ---------------------------------------------------------------------------

def test_windowed_text_of_the_default_settings():
    assert correlation_text(_config()) == (
        f"Interpersonal physiological synchrony was computed with windowed cross-correlation in BioSync "
        f"({CITATION_IN_TEXT}). Interbeat interval series were resampled to 5 Hz by cubic spline interpolation and "
        "restricted to the time span covered by both recordings. Cross-correlations were computed in windows of 150 "
        "samples (30 s), moved in steps of 75 samples (15 s; 50% overlap), at lags from −30 to +30 samples "
        "(±6 s); positive lags indicate that person A leads person B. Within each window, both signals were "
        "z-standardised before correlating. For each window, the peak correlation (r_max, the correlation with the "
        "largest absolute value) and its lag (τ_max) were extracted. The correlations of each window were Fisher "
        "z-transformed (|r| limited to 0.999) to compute their mean and variance. Windows in which a signal did not "
        "vary were excluded."
    )


@pytest.mark.parametrize("overrides, rate, present, absent", [
    ({'signal_type': 'fixed-rate'}, 2, ["Signals were recorded at 2 Hz and cut to the length of the shorter recording.",
                                        "windows of 150 samples (75 s)"], ["Interbeat", "resampled"]),
    ({'signal_type': 'fixed-rate'}, 0, ["Signals were recorded at a fixed sampling rate", "windows of 150 samples, "],
     [" s)", " s;", "±"]),
    ({'use_lag_filter': True, 'lag_filter_min': 40, 'lag_filter_max': 0}, 0,
     ["at lags from 0 to +40 samples (0 to 8 s)"], ["−30"]),
    ({'use_lag_filter': True, 'lag_filter_min': -10, 'lag_filter_max': -2}, 0,
     ["at lags from −10 to −2 samples (−2 to −0.4 s)"], []),
    ({'absolute': True}, 0, ["Absolute correlation values were used."], []),
    ({'average_windows': True}, 0, ["Correlations were averaged across lags within each window."], ["r_max", "τ_max"]),
    ({'step_size': 150}, 0, ["steps of 150 samples (30 s; no overlap)"], ["% overlap"]),
    ({'step_size': 100}, 0, ["(20 s; 33% overlap)"], []),
    ({'standardised': True}, 0, [], ["standardised signals", "z-scored"]),     # doesn't change correlations
])
def test_each_setting_is_described(overrides, rate, present, absent):
    text = correlation_text(_config(**overrides), rate)
    for part in present:
        assert part in text
    for part in absent:
        assert part not in text


def test_standard_text():
    text = correlation_text(_config(windowed=False, absolute_sxc=True))
    assert "computed with cross-correlation in BioSync" in text
    assert ("Cross-correlation was computed over the whole recording at lags from −150 to +150 samples (±30 s)"
            in text)
    assert "Absolute correlation values were used." in text
    assert "window" not in text


@pytest.mark.parametrize("batch, group_average", [(False, False), (True, False), (True, True), (False, True)])
def test_batch_and_group_average_sentences(batch, group_average):
    text = correlation_text(_config(), batch=batch, group_average=group_average)
    assert ("using BioSync's batch processing" in text) == batch
    assert ("For the group average, windows were averaged by position" in text) == group_average


@pytest.mark.parametrize("value, text", [(30, "30"), (37.5, "37.5"), (6.0, "6"), (0.4, "0.4"), (-2, "−2"),
                                         (120, "120"), (1234.5, "1234"), (100 / 3, "33.3")])
def test_numbers_are_written_as_in_a_paper(value, text):
    assert _number(value) == text


def _result(method, measure=MEAN_R, side=surrogates.TWO_SIDED, n=1000):
    return surrogates.SurrogateResult(
        method=method, measure=measure, side=side, seed=7, dyad_names=[], real_values=[], real_value=0,
        null_values=[], p_value=0.0123, n_surrogates=n, n_sets_possible=1, failures=[], block_length=150)


def test_shuffled_blocks_text():
    text = surrogate_text(_config(), 0, _result(surrogates.BLOCKS))
    assert "For each dyad, 1,000 surrogates were created by cutting partner B's signal into blocks of 150 samples (30 s)" in text
    assert "mean correlation over all windows and lags (mean r)" in text
    assert "two-sided (twice the smaller one-sided p-value, at most 1)" in text
    assert text.endswith("The random seed was 7.")


def test_repaired_text_is_one_sided_for_r_max():
    text = surrogate_text(_config(), 0, _result(surrogates.REPAIRED, MEAN_ABS_R_MAX, surrogates.GREATER))
    assert "A total of 1,000 surrogate sets were drawn" in text
    assert "mean absolute peak correlation over windows (mean |r_max|)" in text
    assert "one-sided (observed greater than surrogates)" in text


def test_welch_text():
    text = surrogate_text(_config(), 0, _result(surrogates.WELCH, n=100))
    assert "compared with that of 100 random pairs of people from different dyads, drawn with replacement, using Welch's t-test (two-sided)" in text
    assert "proportion of surrogates" not in text


def test_measures_of_standard_correlation():
    assert "correlation at lag 0 (r at lag 0)" in surrogate_text(
        _config(windowed=False), 0, _result(surrogates.BLOCKS, R_AT_LAG_0))


def test_software_is_cited_by_its_doi_without_a_version():
    assert DOI in CITATION_IN_TEXT and DOI in REFERENCE
    for text in (correlation_text(_config()), REFERENCE):
        assert "ersion" not in text and "v1." not in text


# ---------------------------------------------------------------------------
# IN EVERY EXPORT
# ---------------------------------------------------------------------------

@pytest.fixture
def batch_run(tmp_path):
    input_dir, output_dir = tmp_path / "in", tmp_path / "out"
    output_dir.mkdir()
    for index in range(2):
        write_dyad(input_dir / f"dyad{index}", seed=index)
    params = batch_params(input_dir, output_dir)
    batch_processing.batch_process(params)
    return params, input_dir, output_dir


def test_batch_files_have_the_text_with_what_batch_did(batch_run):
    _, _, output_dir = batch_run
    dyad, summary, group = (_text(output_dir / f"BioSync_wcc_{name}.xlsx")
                            for name in ("dyad0", "summary", "group-average"))
    assert "batch processing" not in dyad      # the same file as an export from the app
    assert "batch processing" in summary and "For the group average" not in summary
    assert "batch processing" in group and "For the group average" in group
    for text in (dyad, summary, group):
        assert text.endswith(f"Reference: {REFERENCE}")


def test_text_describes_settings_not_results(tmp_path):
    """Two data sets analysed with the same settings give the same text."""
    texts = []
    for seed in (0, 1):
        input_dir, output_dir = tmp_path / f"in{seed}", tmp_path / f"out{seed}"
        output_dir.mkdir()
        write_dyad(input_dir / "dyad", seed=seed)
        batch_processing.batch_process(batch_params(input_dir, output_dir))
        texts.append(_text(output_dir / "BioSync_wcc_dyad.xlsx"))
    assert texts[0] == texts[1]


def test_standard_export_has_the_text(tmp_path):
    path = tmp_path / "f.xlsx"
    export.export_sxcorr_data(str(path), export_params(windowed=False))
    assert "over the whole recording" in _text(path)


@pytest.mark.parametrize("method, words", [
    (surrogates.BLOCKS, "blocks of 300 samples"),
    (surrogates.REPAIRED, "surrogate sets were drawn"),
    (surrogates.WELCH, "Welch's t-test"),
])
def test_surrogate_exports_have_both_paragraphs_and_no_results(batch_run, tmp_path, method, words):
    params, input_dir, _ = batch_run
    result = surrogates.surrogate_analysis(method, params, str(input_dir), 20, 3, MEAN_R, block_length=300)
    path = tmp_path / "surrogates.xlsx"
    export.export_surrogate_result(str(path), params, str(input_dir), result)
    text = _text(path)
    correlation, test, reference = text.split("\n\n")
    assert correlation.startswith("Interpersonal physiological synchrony was computed with windowed cross-correlation")
    assert words in test and "The random seed was 3." in test
    assert reference == f"Reference: {REFERENCE}"
    assert f"{result.p_value:.3f}" not in text and "p = " not in text


def test_welch_group_averages_have_the_text(batch_run, tmp_path):
    params, input_dir, _ = batch_run
    result = surrogates.surrogate_analysis(surrogates.WELCH, params, str(input_dir), 10, 3, MEAN_R)
    export.export_surrogate_result(str(tmp_path / "w.xlsx"), params, str(input_dir), result)
    text = _text(tmp_path / "w_avg_real_pairs.xlsx")
    assert "For the group average" in text and "batch processing" not in text
