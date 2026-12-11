"""Key performance indicators, from packet traces to per-UE, per-run and summary tables.

Measurement window: from the end of the warm-up to the end of the run.

- Throughput: application bytes received in the window, divided by its length.
- Delay: mean one-way delay (server to UE application) of the packets received in the window.
- Packet loss ratio: share of the packets sent in the window (minus the last GRACE_S seconds,
  which may still be in flight) that never reach the UE application. It is split in two:
  delivery to a UE is in order, so a missing packet sent before the last delivered one was
  dropped, and one sent after it was still queued when the run stopped.
- Radio: mean downlink SINR and CQI per UE; resource-block utilisation of the cell
  (mean allocated downlink RBs per slot over the RBs of the carrier).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .export import RunData
from .settings import GRACE_S, Scenario
from .stats import ci_halfwidth, jain

KEYS = ["config", "n_ue", "scheduler"]


def per_ue(run: RunData, sc: Scenario) -> pd.DataFrame:
    t0, t1 = sc.warmup_s, sc.sim_time_s
    rows = []
    for i in range(run.n_ue):
        sent = run.send_times.get(i, np.array([]))
        rx = run.rx_times.get(i, np.array([]))
        delay = run.delays.get(i, np.array([]))
        in_window = rx >= t0
        loss_window = lambda t: (t >= t0) & (t <= t1 - GRACE_S)  # noqa: E731
        n_sent = int(loss_window(sent).sum())
        rx_sent = rx - delay
        n_rcvd = int(loss_window(rx_sent).sum())
        # Send time of the last delivered packet; the margin absorbs rounding in rx - delay.
        last = rx_sent.max() + 1e-6 if len(rx_sent) else -np.inf
        n_queued = int((loss_window(sent) & (sent > last)).sum())
        rows.append({
            "config": run.config, "n_ue": run.n_ue, "scheduler": run.scheduler,
            "seed": run.seed, "ue": i,
            "distance_m": run.radio.at[i, "distance_m"],
            "sinr_db": run.radio.at[i, "sinr_db"],
            "cqi": run.radio.at[i, "cqi"],
            "throughput_mbps": in_window.sum() * sc.packet_bytes * 8 / sc.window_s / 1e6,
            "delay_ms": 1e3 * delay[in_window].mean() if in_window.any() else np.nan,
            "plr_pct": 100 * (1 - n_rcvd / n_sent) if n_sent else np.nan,
            "packets_sent": n_sent,
            "packets_received": n_rcvd,
            "packets_queued_at_end": n_queued,
            "delay_samples": int(in_window.sum()),
            "delay_sum_ms": 1e3 * delay[in_window].sum(),
            "served_rb": run.served_rb,
        })
    return pd.DataFrame(rows)


def _cell(g: pd.DataFrame, sc: Scenario) -> pd.Series:
    """Cell-level KPIs of one run. Centre and edge are the nearest and farthest third of UEs."""
    g = g.sort_values("distance_m")
    third = max(1, len(g) // 3)
    centre, edge = g.head(third), g.tail(third)

    def delay(d: pd.DataFrame) -> float:
        return d.delay_sum_ms.sum() / max(1, d.delay_samples.sum())

    def plr(d: pd.DataFrame) -> float:
        return 100 * (1 - d.packets_received.sum() / d.packets_sent.sum())

    def queued(d: pd.DataFrame) -> float:
        return 100 * d.packets_queued_at_end.sum() / d.packets_sent.sum()

    return pd.Series({
        "cell_throughput_mbps": g.throughput_mbps.sum(),
        "ue_throughput_mbps": g.throughput_mbps.mean(),
        "centre_throughput_mbps": centre.throughput_mbps.mean(),
        "edge_throughput_mbps": edge.throughput_mbps.mean(),
        "satisfied_pct": 100 * (g.throughput_mbps >= 0.95 * sc.demand_mbps).mean(),
        "jain_index": jain(g.throughput_mbps.to_numpy()),
        "delay_ms": delay(g),
        "centre_delay_ms": delay(centre),
        "edge_delay_ms": delay(edge),
        "plr_pct": plr(g),
        "plr_dropped_pct": plr(g) - queued(g),
        "plr_queued_pct": queued(g),
        "centre_plr_pct": plr(centre),
        "edge_plr_pct": plr(edge),
        "rb_utilisation_pct": 100 * g.served_rb.iloc[0] / sc.num_rb,
        "sinr_db": g.sinr_db.mean(),
        "cqi": g.cqi.mean(),
    })


def per_run(ue: pd.DataFrame, sc: Scenario) -> pd.DataFrame:
    return (ue.groupby([*KEYS, "seed"])
              .apply(_cell, sc, include_groups=False)
              .reset_index())


def summary(run: pd.DataFrame) -> pd.DataFrame:
    """Mean, 95 % confidence half-width, minimum and maximum over replications."""
    kpis = [c for c in run.columns if c not in (*KEYS, "seed")]
    rows = []
    for key, g in run.groupby(KEYS, sort=False):
        row = dict(zip(KEYS, key, strict=True), replications=len(g))
        for k in kpis:
            x = g[k].to_numpy(float)
            row |= {k: np.nanmean(x), f"{k}_ci95": ci_halfwidth(x),
                    f"{k}_min": np.nanmin(x), f"{k}_max": np.nanmax(x)}
        rows.append(row)
    return pd.DataFrame(rows)


def timeseries(runs: list[RunData], sc: Scenario, bin_s: float = 1.0) -> pd.DataFrame:
    """Cell throughput and mean delay per time bin over the whole run (warm-up included)."""
    edges = np.arange(0.0, sc.sim_time_s + bin_s / 2, bin_s)
    rows = []
    for run in runs:
        rx = np.concatenate([run.rx_times.get(i, []) for i in range(run.n_ue)])
        delay = np.concatenate([run.delays.get(i, []) for i in range(run.n_ue)])
        count, _ = np.histogram(rx, edges)
        delay_sum, _ = np.histogram(rx, edges, weights=delay)
        for t, c, d in zip(edges[:-1], count, delay_sum, strict=True):
            rows.append({"config": run.config, "n_ue": run.n_ue, "scheduler": run.scheduler,
                         "seed": run.seed, "t_s": t + bin_s / 2,
                         "cell_throughput_mbps": c * sc.packet_bytes * 8 / bin_s / 1e6,
                         "delay_ms": 1e3 * d / c if c else np.nan})
    ts = pd.DataFrame(rows)
    return (ts.groupby([*KEYS, "t_s"])
              .agg(cell_throughput_mbps=("cell_throughput_mbps", "mean"),
                   cell_throughput_ci95=("cell_throughput_mbps", ci_halfwidth),
                   delay_ms=("delay_ms", "mean"),
                   delay_ci95=("delay_ms", ci_halfwidth))
              .reset_index())


def ci_convergence(run: pd.DataFrame, kpis: tuple[str, ...]) -> pd.DataFrame:
    """Relative 95 % CI half-width when only the first n replications are used."""
    rows = []
    for key, g in run.groupby(KEYS, sort=False):
        g = g.sort_values("seed")
        for n in range(2, len(g) + 1):
            for k in kpis:
                x = g[k].to_numpy(float)[:n]
                mean = np.nanmean(x)
                rel = 100 * ci_halfwidth(x) / abs(mean) if mean else np.nan
                rows.append(dict(zip(KEYS, key, strict=True), replications=n, kpi=k,
                                 ci95_rel_pct=rel))
    return pd.DataFrame(rows)


def paired(run: pd.DataFrame, config: str = "V2B_Scheduler", by: str = "scheduler",
           base: str = "MAXCI", other: str = "PF") -> pd.DataFrame:
    """Seed-by-seed difference (other minus base) of every KPI between two variants of one
    experiment. Both variants run with the same seeds, so their UEs start and move identically;
    the per-seed difference removes that shared variation (a paired comparison)."""
    g = run[run.config == config]
    kpis = [c for c in g.columns if c not in (*KEYS, "seed")]
    a = g[g[by] == base].set_index("seed").sort_index()[kpis]
    b = g[g[by] == other].set_index("seed").sort_index()[kpis]
    if not a.index.equals(b.index):
        raise ValueError(f"{base} and {other} were not run with the same seeds")
    rows = []
    for k in kpis:
        d = (b[k] - a[k]).to_numpy(float)
        rows.append({"config": config, "kpi": k, "base": base, "other": other,
                     "base_mean": a[k].mean(), "other_mean": b[k].mean(),
                     "difference": np.nanmean(d), "difference_ci95": ci_halfwidth(d),
                     "seeds": len(d), "seeds_other_lower": int((d < 0).sum())})
    return pd.DataFrame(rows)
