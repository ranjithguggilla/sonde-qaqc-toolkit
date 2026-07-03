# sonde-qaqc-toolkit

[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![QARTOD](https://img.shields.io/badge/QC-QARTOD-orange.svg)]()
[![Tests](https://img.shields.io/badge/tests-8%20passing-brightgreen.svg)]()

Automated **QARTOD-style quality control** for estuarine water-quality sonde
data. Takes a raw multiparameter sonde file (temperature, salinity, dissolved
oxygen, pH, turbidity, chlorophyll) and produces a **cleaned, QA/QC-flagged
dataset**, a **data-quality report**, and diagnostic plots — using the same
1 / 3 / 4 / 9 flag convention as the **NERR System-Wide Monitoring Program (SWMP)**.

![DO time series](docs/screenshots/plot_do_timeseries.png)

![Turbidity with flagged points](docs/screenshots/plot_turbidity_flags.png)

**Problem:** A season of 15-minute sonde readings is ~35,000 rows per station.
Sensors foul, drift, get stuck, and briefly leave the water — producing bad
values that are invisible in a spreadsheet and poisonous to any downstream
analysis. Hand-checking is slow and inconsistent.

**Solution:** This toolkit applies documented, configurable QC tests to every
parameter, rolls them into one primary flag per reading, sets failed values to
`NaN`, and writes a report an analyst (or a data repository) can trust — in one
command.

## Pipeline

```
raw_sonde.csv → load & coerce → QC tests (per parameter) → aggregate flags
   → cleaned_dataset.csv + qc_flags.csv → DATA_QUALITY_REPORT.md + plots
```

| QC test | What it catches | Flag on failure |
|---------|-----------------|-----------------|
| **Gross range** | Physically impossible values (probe out of water, sensor fault) | FAIL outside sensor range; SUSPECT outside site range |
| **Spike** | Single-point outliers (debris, electrical noise) | SUSPECT / FAIL by deviation from neighbours |
| **Rate of change** | Implausibly fast jumps between samples | SUSPECT |
| **Flat line** | A stuck sensor repeating one value | SUSPECT / FAIL by run length |
| **Gap** | Stretches where the sonde stopped reporting | Logged in the report |

Flag values follow **IOOS QARTOD**: `1 = pass`, `3 = suspect`, `4 = fail`,
`9 = missing`.

## Quick start

```bash
# Install
pip install -e ".[dev]"

# One command: generate sample data, run QC, write outputs
./run.sh

# …or step by step
python sample_data/generate_samples.py                       # make raw_sonde.csv
sonde-qaqc -c config.yaml run    sample_data/raw_sonde.csv    # full pipeline
sonde-qaqc -c config.yaml qc     sample_data/raw_sonde.csv    # flags + cleaned CSV only
sonde-qaqc -c config.yaml report sample_data/raw_sonde.csv    # report + plots only
```

## Outputs

```
output/
├── cleaned_dataset.csv        # raw values, FAIL-flagged points set to NaN
├── qc_flags.csv               # parallel table of integer QC flags (full traceability)
├── DATA_QUALITY_REPORT.md     # flag summary per parameter + gap table + method
├── qc_run_summary.json        # machine-readable run summary
├── plot_do_timeseries.png     # DO over time, coloured by QC flag (+ hypoxia line)
├── plot_temp_salinity.png     # temperature–salinity relationship
└── plot_turbidity_flags.png   # turbidity with flagged points highlighted
```

See [`docs/sample_DATA_QUALITY_REPORT.md`](docs/sample_DATA_QUALITY_REPORT.md)
for a real report produced from the bundled sample data.

## Configuration

All thresholds live in [`config.yaml`](config.yaml) — station metadata, per-parameter
sensor/operational ranges, spike and rate limits, and flat-line/gap settings.
Re-tuning the pipeline for a different station or instrument means editing
numbers, not code.

## Sample data

`sample_data/generate_samples.py` builds a physically plausible year of
15-minute data for a synthetic Gulf Coast estuary station (seasonal temperature,
tidal salinity, diel dissolved oxygen) and injects **seven documented data
problems** — out-of-range spikes, impossible salinity, a stuck DO sensor, a
summer hypoxia event, pH drift, text tokens, and a two-day reporting gap — so
you can verify the QC engine flags exactly what it should. *(Simulated data,
modeled on NERR SWMP export structure; not real observations.)*

## Testing

```bash
pytest -v            # 8 unit tests, one per QC rule
ruff check .         # lint
```

## Requirements

- Python 3.10+
- pandas, numpy, matplotlib, pyyaml, click

## Standards & references

- **IOOS QARTOD** — Quality Assurance/Quality Control of Real-Time Oceanographic Data
- **NERR CDMO / SWMP** — flag scheme and export structure
- Designed to feed cleaned, flagged data into repository submission workflows
  (see companion project `ocean-curation-pipeline-toolkit`).

## License

MIT — see [LICENSE](LICENSE)

## Author

**Ranjith Guggilla**
