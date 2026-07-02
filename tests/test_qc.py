"""Unit tests for the QC engine. Each test targets one QARTOD rule with a
tiny hand-built series so the expected flags are obvious."""

import numpy as np
import pandas as pd

from sonde_qaqc import flags, qc


def _idx(n):
    return pd.date_range("2024-01-01", periods=n, freq="15min", tz="UTC")


def test_gross_range_fail_and_suspect():
    s = pd.Series([10, 45, -3, 20], index=_idx(4))  # operational 0-35, sensor -5-50
    out = qc.gross_range_test(s, sensor_range=[-5, 50], operational_range=[0, 35])
    assert out.tolist() == [flags.PASS, flags.SUSPECT, flags.SUSPECT, flags.PASS]

    s2 = pd.Series([10, 60, -10, 20], index=_idx(4))  # 60 and -10 exceed sensor range
    out2 = qc.gross_range_test(s2, sensor_range=[-5, 50], operational_range=[0, 35])
    assert out2.tolist() == [flags.PASS, flags.FAIL, flags.FAIL, flags.PASS]


def test_gross_range_missing():
    s = pd.Series([10, np.nan, 20], index=_idx(3))
    out = qc.gross_range_test(s, [-5, 50], [0, 35])
    assert out.iloc[1] == flags.MISSING


def test_spike_detects_single_outlier():
    s = pd.Series([10, 10, 40, 10, 10], index=_idx(5))
    out = qc.spike_test(s, spike_suspect=5, spike_fail=20)
    assert out.iloc[2] == flags.FAIL          # 40 vs neighbour avg 10 -> spike 30
    assert out.iloc[0] == flags.NOT_EVAL      # endpoints cannot be tested
    assert out.iloc[4] == flags.NOT_EVAL


def test_rate_of_change():
    s = pd.Series([10, 10.5, 25, 25.2], index=_idx(4))
    out = qc.rate_of_change_test(s, rate_suspect=5)
    assert out.iloc[2] == flags.SUSPECT       # jump of 14.5 > 5
    assert out.iloc[1] == flags.PASS


def test_flatline_flags_stuck_sensor():
    s = pd.Series([1, 2, 5, 5, 5, 5, 5, 5], index=_idx(8))
    out = qc.flatline_test(s, tolerance=1e-4, suspect_count=3, fail_count=6)
    assert out.iloc[2] == flags.PASS          # run length 1
    assert out.iloc[4] == flags.SUSPECT       # run length 3
    assert out.iloc[7] == flags.FAIL          # run length 6


def test_aggregate_severity_order():
    assert flags.aggregate([flags.PASS, flags.SUSPECT, flags.FAIL]) == flags.FAIL
    assert flags.aggregate([flags.PASS, flags.SUSPECT]) == flags.SUSPECT
    assert flags.aggregate([flags.PASS, flags.NOT_EVAL]) == flags.PASS
    assert flags.aggregate([flags.MISSING, flags.FAIL]) == flags.MISSING


def test_gap_report_finds_gap():
    idx = list(_idx(4)) + [pd.Timestamp("2024-01-02", tz="UTC")]
    index = pd.DatetimeIndex(idx)
    gaps = qc.gap_report(index, expected_minutes=15, max_gap_minutes=60)
    assert len(gaps) == 1
    assert gaps.iloc[0]["duration_hours"] > 1


def test_apply_flags_nans_only_fails():
    idx = _idx(3)
    df = pd.DataFrame({"do_mgl": [5.0, 6.0, 7.0]}, index=idx)
    agg = pd.DataFrame({"do_mgl": [flags.PASS, flags.FAIL, flags.SUSPECT]}, index=idx)
    cleaned = qc.apply_flags(df, agg)
    assert np.isnan(cleaned["do_mgl"].iloc[1])       # FAIL -> NaN
    assert cleaned["do_mgl"].iloc[2] == 7.0          # SUSPECT kept
