"""Generate a synthetic year of 15-minute sonde data for one estuary station.

The signal is physically plausible for a Texas Gulf-coast estuary
(Mission-Aransas): a seasonal temperature cycle, a tidal salinity
oscillation, dissolved oxygen that drops at night and in summer, and
event-driven turbidity/chlorophyll. On top of that we inject the exact
data problems this toolkit is meant to catch, each documented below, so a
reviewer can verify the QC engine flags them.

Run:
    python sample_data/generate_samples.py
Produces:
    sample_data/raw_sonde.csv

NOTE: This is simulated data for portfolio/testing use. It is modeled on
the structure of NERR SWMP exports but is NOT real observational data.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

RNG = np.random.default_rng(42)  # fixed seed -> reproducible sample file
START = "2024-01-01 00:00"
PERIODS = 4 * 24 * 366  # 15-min cadence, one leap year
FREQ = "15min"


def _seasonal(t_days, mean, amp, phase_days):
    """Annual sinusoid."""
    return mean + amp * np.sin(2 * np.pi * (t_days - phase_days) / 365.25)


def _diurnal(t_days, amp, phase_hours):
    """Daily sinusoid (t_days is fractional days)."""
    return amp * np.sin(2 * np.pi * (t_days * 24 - phase_hours) / 24.0)


def build_clean_signal(index) -> pd.DataFrame:
    t = (index - index[0]).total_seconds().to_numpy() / 86400.0  # days

    temp = _seasonal(t, 23, 8, 120) + _diurnal(t, 1.0, 15) + RNG.normal(0, 0.3, len(t))
    # Tidal salinity: two constituents + slow seasonal freshening after "rain".
    sal = 28 + 4 * np.sin(2 * np.pi * t / 0.52) + _seasonal(t, 0, 3, 250) \
        + RNG.normal(0, 0.4, len(t))
    sal = np.clip(sal, 0, None)
    # DO: higher when cold, daily photosynthesis bump, summer sag.
    do = 8.5 - 0.12 * (temp - 20) + _diurnal(t, 1.2, 9) + RNG.normal(0, 0.25, len(t))
    do = np.clip(do, 0, None)
    ph = 8.05 + _diurnal(t, 0.08, 9) + RNG.normal(0, 0.02, len(t))
    turb = np.clip(6 + RNG.normal(0, 2, len(t)), 0, None)
    chl = np.clip(5 + 2 * np.sin(2 * np.pi * t / 0.52) + RNG.normal(0, 1.2, len(t)),
                  0, None)

    return pd.DataFrame(
        {"temp_c": temp, "sal_psu": sal, "do_mgl": do,
         "ph": ph, "turb_ntu": turb, "chl_ugl": chl},
        index=index,
    )


def inject_issues(df: pd.DataFrame) -> pd.DataFrame:
    """Insert documented, catchable data-quality problems."""
    df = df.copy()
    n = len(df)

    # ISSUE 1 — Out-of-range spikes (biofouling / debris on the turbidity optic).
    #   Expect: gross-range FAIL (turb > 1000 NTU operational) + spike FAIL.
    spike_idx = RNG.choice(n, size=15, replace=False)
    df.iloc[spike_idx, df.columns.get_loc("turb_ntu")] = RNG.uniform(1200, 2500, 15)

    # ISSUE 2 — Impossible salinity values (probe out of water at low tide).
    #   Expect: gross-range FAIL (negative) or SUSPECT (> 40 PSU).
    df.iloc[RNG.choice(n, size=8, replace=False), df.columns.get_loc("sal_psu")] = -1.5
    df.iloc[RNG.choice(n, size=6, replace=False), df.columns.get_loc("sal_psu")] = 45.0

    # ISSUE 3 — Flat line / stuck DO sensor for a 6-hour window (24 samples).
    #   Expect: flat-line FAIL.
    start = 4 * 24 * 100  # ~day 100
    df.iloc[start:start + 24, df.columns.get_loc("do_mgl")] = 6.42

    # ISSUE 4 — Summer hypoxia event (real signal, should stay PASS but be
    #   visible in the report as low DO). Not an error — tests domain literacy.
    hyp = slice(4 * 24 * 210, 4 * 24 * 214)
    df.iloc[hyp, df.columns.get_loc("do_mgl")] = np.clip(
        df.iloc[hyp, df.columns.get_loc("do_mgl")].to_numpy() - 6.5, 0.3, None
    )

    # ISSUE 5 — pH sensor drift then a single wild reading.
    df.iloc[RNG.choice(n, size=4, replace=False), df.columns.get_loc("ph")] = 13.2

    # ISSUE 6 — Text tokens in a numeric column (instrument error string).
    #   Expect: coerced to NaN on load -> MISSING.
    df["do_mgl"] = df["do_mgl"].astype(object)
    df.iloc[RNG.choice(n, size=10, replace=False), df.columns.get_loc("do_mgl")] = "ERR"

    return df


def main():
    out = Path(__file__).resolve().parent / "raw_sonde.csv"
    index = pd.date_range(START, periods=PERIODS, freq=FREQ, tz="UTC")
    clean = build_clean_signal(index)
    dirty = inject_issues(clean)

    # ISSUE 7 — Reporting gap: drop ~2 days of records (sonde retrieved for
    #   calibration). Expect: gap test logs one multi-hour gap.
    gap = slice(4 * 24 * 305, 4 * 24 * 307)
    dirty = dirty.drop(dirty.index[gap])

    dirty.index.name = "datetime_utc"
    dirty = dirty.round(3)
    dirty.to_csv(out)
    print(f"Wrote {len(dirty):,} rows -> {out}")
    print("Injected issues: out-of-range spikes, impossible salinity, stuck DO "
          "sensor, summer hypoxia, pH drift, text tokens, and a 2-day gap.")


if __name__ == "__main__":
    main()
