# sonde-qaqc-toolkit

[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Tests](https://img.shields.io/badge/tests-8%20passing-brightgreen.svg)]()

A small Python tool that checks water-quality sensor data for bad readings and
cleans it up automatically.

Sensors that sit in a bay for months (measuring temperature, salinity, oxygen,
pH, turbidity, chlorophyll) record a value every 15 minutes. Over a year that is
about 35,000 rows for a single station. Sensors get dirty, drift, freeze on one
value, or briefly leave the water, and those bad readings are easy to miss in a
spreadsheet but they ruin any analysis you do later. This tool finds them, marks
them, and writes out a clean file plus a short report explaining what it found.

I built it to learn how automated data quality control actually works on real
environmental sensor data, using the flagging scheme (QARTOD) that ocean
monitoring programs use.

## What it looks like

Dissolved oxygen over a year, with each point coloured by its quality flag.
Green is good, yellow is questionable, red failed. The dashed line is the level
below which the water is considered low on oxygen.

![Dissolved oxygen over time](docs/screenshots/plot_do_timeseries.png)

Turbidity for the same station, with the suspicious spikes highlighted.

![Turbidity with flagged points](docs/screenshots/plot_turbidity_flags.png)

## How to run it

```bash
pip install -e ".[dev]"

# Do everything at once: make example data, run the checks, write the outputs
./run.sh
```

You can also run the steps yourself:

```bash
python sample_data/generate_samples.py                       # make an example file
sonde-qaqc -c config.yaml run    sample_data/raw_sonde.csv   # run all checks
sonde-qaqc -c config.yaml qc     sample_data/raw_sonde.csv   # just clean + flag
sonde-qaqc -c config.yaml report sample_data/raw_sonde.csv   # just the report + plots
```

## What you get

Everything lands in an `output/` folder:

| File | What it is |
|------|------------|
| `cleaned_dataset.csv` | Your data with failed readings replaced by blanks, safe to use |
| `qc_flags.csv` | The full quality flag for every reading, so nothing is hidden |
| `DATA_QUALITY_REPORT.md` | A short summary: how many readings passed, were flagged, or went missing, plus any gaps in the record |
| `qc_run_summary.json` | The same summary in a machine-readable form |
| Three plots | Oxygen over time, temperature vs. salinity, and turbidity with flags |

A real report from the example data is saved at
[`docs/sample_DATA_QUALITY_REPORT.md`](docs/sample_DATA_QUALITY_REPORT.md).

## The checks it runs

Each reading gets one of five flags: pass, suspect, fail, missing, or
not-evaluated. Five checks decide the flag:

- **Range check.** Every reading has a sensor range (what the probe can
  physically produce) and an operational range (what is normal for this site).
  Outside the sensor range fails. Inside the sensor range but outside the normal
  range is marked suspect.
- **Spike check.** Compares a reading to its two neighbours. A single value that
  jumps far away from both is a spike, usually from debris or noise.
- **Rate-of-change check.** Flags a jump between two readings that is too big to
  be real.
- **Flat-line check.** Catches a sensor stuck on the same value for too long.
  This one matters because a stuck value is often inside the normal range, so
  the other checks miss it.
- **Gap check.** Notes any stretch where the sensor stopped reporting.

Failed values are blanked out in the clean file. Suspect values are kept, since
a person should decide what to do with them. Full details are in
[`docs/METHODS.md`](docs/METHODS.md).

All the thresholds live in [`config.yaml`](config.yaml), so you can point this at
a different station or instrument by editing numbers, no code changes needed.

## The example data

`sample_data/generate_samples.py` builds a realistic year of readings for one
estuary station and deliberately breaks it in seven ways: out-of-range spikes,
an impossible salinity value, a stuck oxygen sensor, a summer low-oxygen event,
pH drift, stray text in a number column, and a two-day gap. Running the tool on
it, all seven problems get caught, which is an easy way to see that the checks
work. The data is simulated for testing, not real observations.

## Project layout

```
sonde-qaqc-toolkit/
├── sonde_qaqc/          # the code
│   ├── flags.py         # the five flag values and how they combine
│   ├── qc.py            # the five checks
│   ├── io.py            # reading and writing files
│   ├── report.py        # the report and plots
│   └── __main__.py      # the command-line tool
├── sample_data/         # the example-data generator
├── tests/               # 8 tests, one per check
├── config.yaml          # all the thresholds
└── docs/                # methods write-up and a sample report
```

## Built with

Python, pandas, NumPy, matplotlib. Tests with pytest.

## Notes

The thresholds here are fixed numbers. A natural next step is to make them vary
by season. The spike check only looks at immediate neighbours, so a run of bad
points in a row can slip through. These are automated screens, not a replacement
for someone reviewing the flagged data.

## License

MIT. See [LICENSE](LICENSE).

## Author

Ranjith Guggilla
