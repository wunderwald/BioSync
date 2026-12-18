"""
A methods paragraph for papers: what BioSync did, built from the settings of an export, never from its results.
Every export has it as its last table (METHODS_SHEET), in a single cell, ready to paste: the last sheet of an xlsx
file, or a CSV file of its own.
"""
from measures import MEAN_ABS_R, MEAN_ABS_R_MAX, MEAN_R, R_AT_LAG_0
from signal_processing import EVENT_BASED_SAMPLING_RATE_HZ
from surrogates import BLOCKS, GREATER, REPAIRED, WELCH

METHODS_SHEET = 'methods_text'

# The software's Zenodo concept DOI, which always points to the latest version. Authors as in CITATION.cff.
CITATION_IN_TEXT = "Wunderwald et al., 2026; https://doi.org/10.5281/zenodo.24318412"
REFERENCE = ("Wunderwald, M., Tünte, M., Höhl, S., & Gordon, I. (2026). BioSync [Computer software]. Zenodo. "
             "https://doi.org/10.5281/zenodo.24318412")

MINUS = "−"


def _number(value):
    """A number as a paper writes it: no trailing zeros, at most three significant digits below 100."""
    text = f"{value:.0f}" if abs(value) >= 100 else f"{value:.3g}"
    return text.replace("-", MINUS)


def _signed(samples):
    return f"+{samples}" if samples > 0 else str(samples).replace("-", MINUS)


def _rate(config, sampling_rate):
    """The sampling rate in Hz, or None if it isn't known."""
    return EVENT_BASED_SAMPLING_RATE_HZ if config.signal_type == 'event-based' else (sampling_rate or None)


def _duration(samples, rate):
    """' (30 s)' for a known rate, '' otherwise."""
    return f" ({_number(samples / rate)} s)" if rate else ""


def _lags(low, high, rate):
    """'from −30 to +30 samples (±6 s)', or with a lag filter e.g. 'from 0 to +40 samples (0 to 8 s)'."""
    text = f"from {_signed(low)} to {_signed(high)} samples"
    if not rate:
        return text
    if low == -high:
        return f"{text} (±{_number(high / rate)} s)"
    return f"{text} ({_number(low / rate)} to {_number(high / rate)} s)"


def _data_sentence(config, rate):
    if config.signal_type == 'event-based':
        return (f"Interbeat interval series were resampled to {EVENT_BASED_SAMPLING_RATE_HZ} Hz by cubic spline "
                "interpolation and restricted to the time span covered by both recordings.")
    recorded = f"at {_number(rate)} Hz" if rate else "at a fixed sampling rate"
    return f"Signals were recorded {recorded} and cut to the length of the shorter recording."


def correlation_text(config, sampling_rate=0, batch=False, group_average=False):
    """
    The methods paragraph of a correlation analysis. config is an analysis.AnalysisConfig; sampling_rate is the
    fixed rate the app knows (0 if it doesn't). batch says the dyads were processed by batch, and group_average
    that the file is a group average.
    """
    rate = _rate(config, sampling_rate)
    analysis = "windowed cross-correlation" if config.windowed else "cross-correlation"
    sentences = [
        f"Interpersonal physiological synchrony was computed with {analysis} in BioSync ({CITATION_IN_TEXT}).",
        _data_sentence(config, rate),
    ]
    if config.windowed:
        window, step = config.window_size, config.step_size
        overlap = 100 * (window - step) / window
        overlap_text = "no overlap" if overlap <= 0 else f"{overlap:.0f}% overlap"
        if config.use_lag_filter:
            low, high = sorted((config.lag_filter_min, config.lag_filter_max))
        else:
            low, high = -config.max_lag, config.max_lag
        step_duration = f"{_number(step / rate)} s; " if rate else ""
        sentences.append(
            f"Cross-correlations were computed in windows of {window} samples{_duration(window, rate)}, moved in "
            f"steps of {step} samples ({step_duration}{overlap_text}), at lags {_lags(low, high, rate)}; positive "
            "lags indicate that person A leads person B."
        )
        sentences.append("Within each window, both signals were z-standardised before correlating.")
        if config.absolute:
            sentences.append("Absolute correlation values were used.")
        if config.average_windows:
            sentences.append("Correlations were averaged across lags within each window.")
        else:
            sentences.append("For each window, the peak correlation (r_max, the correlation with the largest "
                             "absolute value) and its lag (τ_max) were extracted.")
        sentences.append("The correlations of each window were Fisher z-transformed (|r| limited to 0.999) to "
                         "compute their mean and variance. Windows in which a signal did not vary were excluded.")
    else:
        sentences.append(
            f"Cross-correlation was computed over the whole recording at lags "
            f"{_lags(-config.max_lag_sxc, config.max_lag_sxc, rate)}; positive lags indicate that person A leads "
            "person B."
        )
        if config.absolute_sxc:
            sentences.append("Absolute correlation values were used.")
    if batch:
        sentences.append("This was done for each dyad of the data set using BioSync's batch processing.")
    if group_average:
        sentences.append("For the group average, windows were averaged by position, up to the number of windows "
                         "of the shortest dyad.")
    return " ".join(sentences)


def _measure(measure, windowed):
    if windowed:
        return {
            MEAN_R: "mean correlation over all windows and lags (mean r)",
            MEAN_ABS_R: "mean absolute correlation over all windows and lags (mean |r|)",
            MEAN_ABS_R_MAX: "mean absolute peak correlation over windows (mean |r_max|)",
            R_AT_LAG_0: "mean correlation at lag 0 over windows (mean r at lag 0)",
        }[measure]
    return {
        MEAN_R: "mean correlation over all lags (mean r)",
        MEAN_ABS_R: "mean absolute correlation over all lags (mean |r|)",
        MEAN_ABS_R_MAX: "absolute peak correlation (|r_max|)",
        R_AT_LAG_0: "correlation at lag 0 (r at lag 0)",
    }[measure]


def _sides(side):
    if side == GREATER:
        return "one-sided (observed greater than surrogates)"
    return "two-sided (twice the smaller one-sided p-value, at most 1)"


def surrogate_text(config, sampling_rate, result):
    """The paragraph on a surrogate test, a surrogates.SurrogateResult, run with the settings in config."""
    measure = _measure(result.measure, config.windowed)
    p_values = ("p-values were the proportion of surrogates at least as extreme as the observed value, counting the "
                f"observed value as one of them, and were {_sides(result.side)}.")
    seed = f"The random seed was {result.seed}."
    if result.method == BLOCKS:
        rate = _rate(config, sampling_rate)
        return " ".join([
            "Synchrony was tested against surrogate data.",
            f"For each dyad, {result.n_surrogates:,} surrogates were created by cutting partner B's signal into "
            f"blocks of {result.block_length} samples{_duration(result.block_length, rate)} and shuffling their "
            "order; the original order was excluded, and samples left over were kept at the end.",
            f"The test statistic was the {measure} of each dyad and, for the group, its mean across dyads, compared "
            "with the mean across dyads of their surrogates.",
            p_values, seed,
        ])
    if result.method == REPAIRED:
        return " ".join([
            "Synchrony was tested against surrogate data.",
            f"A total of {result.n_surrogates:,} surrogate sets were drawn, each consisting of as many pseudo-dyads as there were "
            "real dyads, formed from people of different dyads; every possible pair was analysed once, with roles A "
            "and B assigned at random.",
            f"The test statistic was the {measure}, averaged across dyads.",
            p_values, seed,
        ])
    if result.method == WELCH:
        return " ".join([
            f"The {measure} of the real dyads was compared with that of {result.n_surrogates:,} random pairs of "
            "people from different dyads, drawn with replacement, using Welch's t-test (two-sided).",
            seed,
        ])
    raise ValueError(f"unknown method '{result.method}'")


def methods_sheet(*paragraphs):
    """The sheet with the text: its paragraphs and the software reference, in cell A1."""
    return {'title': METHODS_SHEET, 'columns': ["\n\n".join([*paragraphs, f"Reference: {REFERENCE}"])], 'rows': []}
