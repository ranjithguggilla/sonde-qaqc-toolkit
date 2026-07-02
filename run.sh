#!/usr/bin/env bash
# ---------------------------------------------------------------------------
# One-command demo: generate sample data, run the full QC pipeline, and
# print where the outputs landed. Safe to run repeatedly.
# ---------------------------------------------------------------------------
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$HERE"

CONFIG="config.yaml"
INPUT="sample_data/raw_sonde.csv"

echo "==> [1/3] Generating synthetic sonde dataset"
if [ ! -f "$INPUT" ]; then
  python sample_data/generate_samples.py
else
  echo "    $INPUT already exists — skipping (delete it to regenerate)."
fi

echo "==> [2/3] Running QC pipeline"
if command -v sonde-qaqc >/dev/null 2>&1; then
  sonde-qaqc -c "$CONFIG" run "$INPUT"
else
  python -m sonde_qaqc -c "$CONFIG" run "$INPUT"
fi

echo "==> [3/3] Done. Outputs:"
ls -1 output/

echo
echo "Open output/DATA_QUALITY_REPORT.md for the QC summary."
