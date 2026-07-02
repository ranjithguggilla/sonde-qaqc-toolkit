"""Command-line interface for sonde-qaqc-toolkit.

    sonde-qaqc -c config.yaml run    input.csv     # full QC + report
    sonde-qaqc -c config.yaml qc     input.csv     # flags + cleaned CSV only
    sonde-qaqc -c config.yaml report input.csv     # report + plots only

The `run` command is what you normally want; the others exist so the
pipeline stages can be demonstrated (and tested) independently.
"""

from __future__ import annotations

import json
from pathlib import Path

import click

from . import __version__, io, qc
from .report import flag_summary, make_plots, write_markdown_report
from .utils import ensure_dir, get_logger, load_config

log = get_logger()


@click.group()
@click.version_option(__version__)
@click.option("-c", "--config", "config_path", default="config.yaml",
              show_default=True, help="Path to the YAML config file.")
@click.pass_context
def cli(ctx, config_path):
    """QARTOD-style quality control for estuarine water-quality sonde data."""
    ctx.ensure_object(dict)
    ctx.obj["cfg"] = load_config(config_path)


def _flag_and_clean(cfg, input_csv):
    df = io.load_sonde_csv(input_csv, cfg)
    aggregate, per_test, gaps = qc.run_qc(df, cfg)
    cleaned = qc.apply_flags(df, aggregate)
    return df, cleaned, aggregate, per_test, gaps


@cli.command()
@click.argument("input_csv", type=click.Path(exists=True))
@click.pass_context
def qc_cmd(ctx, input_csv):
    """Flag data and write cleaned_dataset.csv + qc_flags.csv."""
    cfg = ctx.obj["cfg"]
    out_dir = ensure_dir(cfg["output"]["dir"])
    _, cleaned, aggregate, _, _ = _flag_and_clean(cfg, input_csv)
    io.write_outputs(cleaned, aggregate, out_dir)


@cli.command()
@click.argument("input_csv", type=click.Path(exists=True))
@click.pass_context
def report(ctx, input_csv):
    """Write the quality report and the three plots."""
    cfg = ctx.obj["cfg"]
    out_dir = ensure_dir(cfg["output"]["dir"])
    df, _, aggregate, _, gaps = _flag_and_clean(cfg, input_csv)
    summary = flag_summary(aggregate)
    write_markdown_report(cfg, summary, gaps, out_dir,
                          (df.index.min(), df.index.max()))
    make_plots(df, aggregate, cfg, out_dir)


@cli.command()
@click.argument("input_csv", type=click.Path(exists=True))
@click.pass_context
def run(ctx, input_csv):
    """Run the full pipeline: QC + cleaned CSV + report + plots."""
    cfg = ctx.obj["cfg"]
    out_dir = ensure_dir(cfg["output"]["dir"])

    df, cleaned, aggregate, _, gaps = _flag_and_clean(cfg, input_csv)
    io.write_outputs(cleaned, aggregate, out_dir)

    summary = flag_summary(aggregate)
    write_markdown_report(cfg, summary, gaps, out_dir,
                          (df.index.min(), df.index.max()))
    make_plots(df, aggregate, cfg, out_dir)

    # A compact machine-readable run summary, mirroring the flagship toolkit.
    run_summary = {
        "station": cfg["station"]["code"],
        "n_rows": int(len(df)),
        "record_start": str(df.index.min()),
        "record_end": str(df.index.max()),
        "parameters": summary.to_dict(orient="records"),
        "n_gaps": int(len(gaps)),
    }
    (Path(out_dir) / "qc_run_summary.json").write_text(
        json.dumps(run_summary, indent=2), encoding="utf-8"
    )
    log.info("Done. Outputs in ./%s", cfg["output"]["dir"])


# click uses the function name; expose `qc_cmd` as the `qc` subcommand.
cli.add_command(qc_cmd, name="qc")


if __name__ == "__main__":
    cli()
