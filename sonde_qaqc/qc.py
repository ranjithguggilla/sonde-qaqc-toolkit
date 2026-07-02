"""The QC engine: QARTOD-style tests applied per parameter.

Each test takes a single parameter's time series and returns a Series of
integer flags (see ``flags.py``). ``run_qc`` orchestrates all of them and
returns (1) a table of aggregate flags per parameter and (2) a per-test
breakdown used by the report layer.

Implemented tests (a practical subset of the IOOS QARTOD water-quality
manual):
    * Gross range   — sensor range (FAIL) and operational range (SUSPECT)
    * Spike         — deviation from the average of the two neighbours
    * Rate of change— change between consecutive samples
    * Flat line     — sensor stuck on one value for N samples
    * Gap           — reporting gaps longer than a threshold (dataset-level)
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from . import flags


def gross_range_test(series: pd.Series, sensor_range, operational_range) -> pd.Series:
    """FAIL outside the sensor range, SUSPECT outside the operational range."""
    smin, smax = sensor_range
    omin, omax = operational_range
    out = pd.Series(flags.PASS, index=series.index, dtype="int64")
    out[(series < omin) | (series > omax)] = flags.SUSPECT
    out[(series < smin) | (series > smax)] = flags.FAIL
    out[series.isna()] = flags.MISSING
    return out


def spike_test(series: pd.Series, spike_suspect: float, spike_fail: float) -> pd.Series:
    """Compare each point to the mean of its immediate neighbours."""
    prev = series.shift(1)
    nxt = series.shift(-1)
    neighbour_avg = (prev + nxt) / 2.0
    spike = (series - neighbour_avg).abs()

    out = pd.Series(flags.PASS, index=series.index, dtype="int64")
    out[spike > spike_suspect] = flags.SUSPECT
    out[spike > spike_fail] = flags.FAIL
    # End points and missing values cannot be spike-tested.
    out[neighbour_avg.isna()] = flags.NOT_EVAL
    out[series.isna()] = flags.MISSING
    return out


def rate_of_change_test(series: pd.Series, rate_suspect: float) -> pd.Series:
    """SUSPECT when the jump from the previous sample is implausibly large."""
    delta = series.diff().abs()
    out = pd.Series(flags.PASS, index=series.index, dtype="int64")
    out[delta > rate_suspect] = flags.SUSPECT
    out[delta.isna()] = flags.NOT_EVAL
    out[series.isna()] = flags.MISSING
    return out


def flatline_test(series: pd.Series, tolerance: float,
                  suspect_count: int, fail_count: int) -> pd.Series:
    """Flag runs where the sensor repeats (nearly) the same value.

    A stuck probe is a classic real-world failure that range checks miss
    entirely, because the repeated value is often perfectly in range.
    """
    out = pd.Series(flags.PASS, index=series.index, dtype="int64")
    # Length of the current run of ~equal values, counting back from each point.
    run = np.ones(len(series), dtype=int)
    values = series.to_numpy()
    for i in range(1, len(values)):
        if (not np.isnan(values[i]) and not np.isnan(values[i - 1])
                and abs(values[i] - values[i - 1]) <= tolerance):
            run[i] = run[i - 1] + 1
    run_s = pd.Series(run, index=series.index)
    out[run_s >= suspect_count] = flags.SUSPECT
    out[run_s >= fail_count] = flags.FAIL
    out[series.isna()] = flags.MISSING
    return out


def gap_report(index: pd.DatetimeIndex, expected_minutes: int,
               max_gap_minutes: int) -> pd.DataFrame:
    """Return a table of reporting gaps longer than the threshold."""
    deltas = index.to_series().diff().dropna()
    gap_mask = deltas > pd.Timedelta(minutes=max_gap_minutes)
    gaps = []
    for end_ts, gap in deltas[gap_mask].items():
        start_ts = end_ts - gap
        missing = int(gap / pd.Timedelta(minutes=expected_minutes)) - 1
        gaps.append(
            {
                "gap_start": start_ts,
                "gap_end": end_ts,
                "duration_hours": round(gap.total_seconds() / 3600, 2),
                "missing_samples_est": max(missing, 0),
            }
        )
    return pd.DataFrame(gaps)


def run_qc(df: pd.DataFrame, cfg: dict):
    """Run every configured test on every parameter.

    Returns
    -------
    aggregate : DataFrame of primary flags, one column per parameter.
    per_test  : dict[param -> DataFrame] of individual test flags.
    gaps      : DataFrame of reporting gaps.
    """
    qc_cfg = cfg["qc"]
    fl = cfg.get("flatline", {})
    aggregate = pd.DataFrame(index=df.index)
    per_test: dict[str, pd.DataFrame] = {}

    for param, thresholds in qc_cfg.items():
        if param not in df.columns:
            continue
        s = df[param]
        tests = pd.DataFrame(index=df.index)
        tests["gross_range"] = gross_range_test(
            s, thresholds["sensor_range"], thresholds["operational_range"]
        )
        tests["spike"] = spike_test(
            s, thresholds["spike_suspect"], thresholds["spike_fail"]
        )
        tests["rate_of_change"] = rate_of_change_test(s, thresholds["rate_suspect"])
        tests["flatline"] = flatline_test(
            s,
            fl.get("tolerance", 0.0001),
            fl.get("suspect_count", 5),
            fl.get("fail_count", 12),
        )
        # Roll the four tests into one primary flag per timestamp.
        aggregate[param] = tests.apply(
            lambda row: flags.aggregate(list(row.values)), axis=1
        )
        per_test[param] = tests

    gap_cfg = cfg.get("gap", {})
    gaps = gap_report(
        df.index,
        cfg["station"].get("sample_interval_minutes", 15),
        gap_cfg.get("max_gap_minutes", 60),
    )
    return aggregate, per_test, gaps


def apply_flags(df: pd.DataFrame, aggregate: pd.DataFrame) -> pd.DataFrame:
    """Return a cleaned copy of df with FAIL-flagged values set to NaN."""
    cleaned = df.copy()
    for param in aggregate.columns:
        cleaned.loc[aggregate[param] == flags.FAIL, param] = np.nan
    return cleaned
