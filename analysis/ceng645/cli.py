"""Command line: python -m ceng645 [kpis | figures | all]."""
from __future__ import annotations

import argparse

import pandas as pd

from . import figures, kpi
from .export import load
from .settings import EXPERIMENTS, RESULTS, scenario

CSV = {"float_format": "%.6g", "index": False}


def compute() -> dict[str, pd.DataFrame]:
    sc = scenario()
    runs = [r for exp in EXPERIMENTS for r in load(exp)]
    ue = pd.concat([kpi.per_ue(r, sc) for r in runs], ignore_index=True)
    run = kpi.per_run(ue, sc)
    tables = {
        "per_ue": ue.drop(columns=["delay_sum_ms", "delay_samples", "served_rb"]),
        "per_run": run,
        "summary": kpi.summary(run),
        "timeseries": kpi.timeseries(runs, sc),
        "ci_convergence": kpi.ci_convergence(
            run, ("cell_throughput_mbps", "delay_ms", "plr_pct", "rb_utilisation_pct")),
        "v2b_paired": kpi.paired(run),
    }
    RESULTS.mkdir(exist_ok=True)
    for name, table in tables.items():
        table.to_csv(RESULTS / f"{name}.csv", **CSV)
    return tables | {"ue_full": ue}


def read() -> dict[str, pd.DataFrame]:
    tables = {n: pd.read_csv(RESULTS / f"{n}.csv")
              for n in ("per_ue", "per_run", "summary", "timeseries", "ci_convergence",
                        "v2b_paired")}
    return tables | {"ue_full": tables["per_ue"].assign(served_rb=_served_rb(tables))}


def _served_rb(t: dict[str, pd.DataFrame]) -> pd.Series:
    run = t["per_run"].set_index(["config", "n_ue", "scheduler", "seed"]).rb_utilisation_pct
    keys = t["per_ue"].set_index(["config", "n_ue", "scheduler", "seed"]).index
    return (run.reindex(keys) * scenario().num_rb / 100).to_numpy()


def draw(t: dict[str, pd.DataFrame]) -> list[str]:
    return figures.render_all(sc=scenario(), ue=t["ue_full"], summary=t["summary"],
                              ts=t["timeseries"], conv=t["ci_convergence"])


def main() -> None:
    parser = argparse.ArgumentParser(prog="ceng645", description=__doc__)
    parser.add_argument("step", choices=["kpis", "figures", "all"], nargs="?", default="all")
    step = parser.parse_args().step
    tables = compute() if step in ("kpis", "all") else read()
    if step in ("figures", "all"):
        print("figures:", ", ".join(draw(tables)))
    s = tables["summary"]
    cols = ["config", "n_ue", "scheduler", "cell_throughput_mbps", "ue_throughput_mbps",
            "delay_ms", "plr_pct", "rb_utilisation_pct", "jain_index"]
    print(s[cols].round(3).to_string(index=False))
