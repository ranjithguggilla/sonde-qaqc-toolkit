# Methods - sonde-qaqc-toolkit

This document explains the quality-control logic in enough detail that the
results are reproducible and defensible. The tests are a practical subset of
the **IOOS QARTOD** manuals for in-situ water-quality sensors, chosen because
they are the checks that matter most for estuarine sonde deployments and are
the same ones the **NERR SWMP** program automates.

## 1. Flag scheme

Every reading of every parameter receives an integer flag:

| Flag | Meaning | Action |
|------|---------|--------|
| 1 | Pass | Use as-is |
| 2 | Not evaluated | Test not applicable (e.g. series endpoints) |
| 3 | Suspect | Review before use |
| 4 | Fail | Do not use; set to `NaN` in the cleaned file |
| 9 | Missing | No observation (NaN, or a non-numeric token) |

Four per-parameter tests run independently, then aggregate to one **primary
flag** using a *most-severe-wins* rule (fail > suspect > pass). If any test
reports *missing*, the reading is missing.

## 2. The tests

### 2.1 Gross range
Two nested ranges per parameter:
- **Sensor range** - the physical limits of the probe. Outside to **fail**
  (the value is impossible, e.g. negative salinity when the sonde is out of
  water at low tide).
- **Operational range** - the values realistically expected at *this* site.
  Outside sensor-but-inside to still fail; inside sensor but outside
  operational to **suspect** (possible but unusual; worth a human look).

### 2.2 Spike
Compares each point to the mean of its two immediate neighbours. Large
deviation to suspect or fail by threshold. Catches single-sample outliers from
debris, bubbles, or electrical noise that fall *within* the gross range and so
survive the range test. Series endpoints have no two neighbours and are
*not evaluated*.

### 2.3 Rate of change
Flags an implausibly large change from the previous sample. Complements the
spike test: a spike is a there-and-back excursion; a rate-of-change failure is
a sustained jump.

### 2.4 Flat line
Tracks the run length of (near-)identical consecutive values. A long run means
a stuck or frozen sensor - a failure mode range and spike tests miss entirely,
because a stuck value is usually perfectly in range. Suspect and fail
thresholds are run-length counts.

### 2.5 Gap (dataset level)
Not a per-point flag. Scans the time index for gaps longer than a threshold
and reports each one with duration and an estimate of missing samples, so a
reviewer knows where the record is incomplete.

## 3. From flags to a clean file

- `qc_flags.csv` preserves the full integer flags for every parameter - nothing
  is thrown away, so the QC is fully auditable.
- `cleaned_dataset.csv` keeps the original values but overwrites anything
  flagged **fail** with `NaN`, so it is safe to hand directly to an analyst.
  Suspect values are deliberately *kept* - the reviewer decides.

## 4. Tuning

Every threshold is in `config.yaml`. Recommended workflow for a new station:
1. Set sensor ranges from the manufacturer's spec sheet.
2. Set operational ranges from historical percentiles at the site (e.g. 1st-99th).
3. Run once, inspect `DATA_QUALITY_REPORT.md`, adjust spike/rate limits so the
   flagged fraction matches expert judgement of the record.

## 5. Limitations

- Thresholds are static; a climatology- or season-aware range test would be a
  natural extension.
- The spike test uses immediate neighbours only; a windowed median absolute
  deviation would be more robust to clustered bad points.
- These are automated *screening* checks, not a substitute for expert review of
  suspect data.
