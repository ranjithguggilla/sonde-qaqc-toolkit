"""Reading the raw sonde file and writing the cleaned outputs."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from .utils import get_logger

log = get_logger()


def load_sonde_csv(path: str | Path, cfg: dict) -> pd.DataFrame:
    """Load a raw sonde CSV into a time-indexed DataFrame.

    The timestamp column named in the config becomes a parsed, sorted,
    UTC DatetimeIndex. Parameter columns are coerced to numeric so that
    stray text tokens (a common real-world artifact) become NaN rather
    than crashing the pipeline.
    """
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Input file not found: {path}")

    ts_col = cfg["input"]["timestamp_col"]
    df = pd.read_csv(path)

    if ts_col not in df.columns:
        raise ValueError(
            f"Timestamp column '{ts_col}' not in file. Found: {list(df.columns)}"
        )

    df[ts_col] = pd.to_datetime(df[ts_col], errors="coerce", utc=True)
    df = df.dropna(subset=[ts_col]).set_index(ts_col).sort_index()

    for param in cfg["input"]["parameters"]:
        if param in df.columns:
            df[param] = pd.to_numeric(df[param], errors="coerce")
        else:
            log.warning("Parameter '%s' not found in file - skipping.", param)

    log.info("Loaded %d rows from %s (%s to %s)", len(df), path.name,
             df.index.min(), df.index.max())
    return df


def write_outputs(cleaned: pd.DataFrame, flags: pd.DataFrame, out_dir: Path) -> dict:
    """Write the cleaned dataset and the flag table to CSV.

    `cleaned` keeps the raw values but overwrites anything flagged FAIL
    with NaN, so the file is safe to hand straight to an analyst.
    `flags` is the parallel table of integer QC flags for full traceability.
    """
    out_dir = Path(out_dir)
    cleaned_path = out_dir / "cleaned_dataset.csv"
    flags_path = out_dir / "qc_flags.csv"

    cleaned.to_csv(cleaned_path)
    flags.to_csv(flags_path)

    log.info("Wrote cleaned dataset -> %s", cleaned_path)
    log.info("Wrote QC flag table  -> %s", flags_path)
    return {"cleaned": str(cleaned_path), "flags": str(flags_path)}
