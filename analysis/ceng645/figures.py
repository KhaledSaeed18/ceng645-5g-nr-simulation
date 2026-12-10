"""Figures for the report, slides and README. One function per figure."""
from __future__ import annotations

from collections.abc import Callable

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.axes import Axes
from matplotlib.figure import Figure

from . import style
from .settings import FIGURES, Scenario
from .style import CM, FULL_WIDTH, HALF_WIDTH, LOAD, SCHEDULER

REGISTRY: dict[str, Callable[..., Figure]] = {}


def figure(func: Callable[..., Figure]) -> Callable[..., Figure]:
    REGISTRY[func.__name__] = func
    return func


def save(fig: Figure, name: str) -> None:
    FIGURES.mkdir(exist_ok=True)
    for ext in ("pdf", "png"):
        fig.savefig(FIGURES / f"{name}.{ext}", metadata={"Creator": None, "Producer": None}
                    if ext == "pdf" else None)
    plt.close(fig)


def _errorbar(ax: Axes, x, s: pd.DataFrame, kpi: str, series: style.Series, **kw) -> None:
    ax.errorbar(x, s[kpi], yerr=s[f"{kpi}_ci95"], color=series.color, marker=series.marker,
                label=series.label, **kw)


def _bars(ax: Axes, s: pd.DataFrame, kpi: str) -> None:
    order = ["MAXCI", "PF"]
    s = s.set_index("scheduler").loc[order]
    for i, sched in enumerate(order):
        ser = SCHEDULER[sched]
        ax.bar(i, s.at[sched, kpi], 0.6, yerr=s.at[sched, f"{kpi}_ci95"], color=ser.color,
               error_kw={"ecolor": style.INK, "elinewidth": 0.8})
    ax.set_xticks(range(len(order)), [SCHEDULER[k].label for k in order])
    ax.grid(axis="x", visible=False)


def _panel_label(ax: Axes, text: str) -> None:
    ax.set_title(text, loc="left", pad=6)


# --------------------------------------------------------------------------- scenario

@figure
def topology(sc: Scenario, **_) -> Figure:
    """Serving cell, measurement area and the six interfering neighbours."""
    fig, ax = plt.subplots(figsize=(HALF_WIDTH * 1.25, HALF_WIDTH * 1.25))
    ax.add_patch(plt.Rectangle((0, 0), 1000, 1000, facecolor=style.BAND, edgecolor=style.LINE,
                               linewidth=0.8, zorder=0))
    angles = np.deg2rad(np.arange(0, 360, 60))
    nx, ny = 500 + 1000 * np.cos(angles), 500 + 1000 * np.sin(angles)
    ax.scatter(nx, ny, marker="^", s=40, color=style.NEUTRAL, zorder=3,
               label="Interfering neighbour cell")
    for x, y in zip(nx, ny, strict=True):
        ax.plot([500, x], [500, y], color=style.LINE, lw=0.6, ls=(0, (3, 3)), zorder=1)
    rng = np.random.default_rng(1)
    ue = rng.uniform(0, 1000, (15, 2))
    ax.scatter(ue[:, 0], ue[:, 1], s=9, color=style.MOSS, zorder=3, label="UE (example draw)")
    ax.scatter([500], [500], marker="^", s=70, color=style.TERRACOTTA, zorder=4,
               label="Serving gNB")
    ax.annotate("1000 m", xy=(1000, 1010), xytext=(500, 1060), ha="center", va="bottom",
                color=style.MUTED, fontsize=7)
    ax.set(xlim=(-650, 1650), ylim=(-520, 1520), aspect="equal")
    ax.set_xlabel("x (m)")
    ax.set_ylabel("y (m)")
    ax.grid(False)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.16), ncol=1)
    return fig


# --------------------------------------------------------------------------- baseline

@figure
def baseline_radio(ue: pd.DataFrame, sc: Scenario, **_) -> Figure:
    """Per-UE SINR, CQI and throughput against distance (baseline, every replication)."""
    u = ue[ue.config == "Baseline"]
    fig, axes = plt.subplots(1, 3, figsize=(FULL_WIDTH, 5.2 * CM))
    panels = [("sinr_db", "Mean DL SINR (dB)"), ("cqi", "Mean DL CQI"),
              ("throughput_mbps", "Throughput (Mbit/s)")]
    for ax, (col, label) in zip(axes, panels, strict=True):
        ax.scatter(u.distance_m, u[col], s=6, color=style.TERRACOTTA, alpha=0.55, linewidths=0)
        ax.set_xlabel("Distance to gNB (m)")
        ax.set_ylabel(label)
    axes[2].axhline(sc.demand_mbps, color=style.NEUTRAL, ls="--", lw=0.9)
    axes[2].text(axes[2].get_xlim()[1], sc.demand_mbps, "demand ", ha="right", va="bottom",
                 color=style.MUTED, fontsize=7)
    fig.tight_layout(w_pad=1.5)
    return fig


# --------------------------------------------------------------------------- V1

@figure
def v1_user_load(summary: pd.DataFrame, sc: Scenario, **_) -> Figure:
    """Throughput, delay, loss and RB utilisation against the number of UEs."""
    s = summary[summary.config == "V1_UserLoad"].sort_values("n_ue")
    n = s.n_ue.to_numpy()
    main = LOAD[15]
    fig, ax = plt.subplots(2, 2, figsize=(FULL_WIDTH, 11 * CM))

    a = ax[0, 0]
    a.plot(n, n * sc.demand_mbps, color=style.NEUTRAL, ls="--", lw=0.9, label="Offered load")
    _errorbar(a, n, s, "cell_throughput_mbps", style.Series("Delivered", main.color, "o"))
    a.set(ylabel="Cell throughput (Mbit/s)")
    _panel_label(a, "(a) Cell throughput")
    a.legend()

    a = ax[0, 1]
    _errorbar(a, n, s, "centre_throughput_mbps", style.Series("Centre UEs", style.MOSS, "s"))
    _errorbar(a, n, s, "ue_throughput_mbps", style.Series("All UEs", style.TERRACOTTA, "o"))
    _errorbar(a, n, s, "edge_throughput_mbps", style.Series("Edge UEs", style.OCHRE, "^"))
    a.axhline(sc.demand_mbps, color=style.NEUTRAL, ls="--", lw=0.9)
    a.set(ylabel="Per-UE throughput (Mbit/s)", ylim=(0, sc.demand_mbps * 1.15))
    _panel_label(a, "(b) Per-UE throughput")
    a.legend(loc="lower left")

    a = ax[1, 0]
    _errorbar(a, n, s, "delay_ms", style.Series("All UEs", style.TERRACOTTA, "o"))
    a.set(ylabel="Mean delay (ms, log scale)", yscale="log")
    _panel_label(a, "(c) End-to-end delay")

    a = ax[1, 1]
    _errorbar(a, n, s, "edge_plr_pct", style.Series("Loss, edge UEs", style.OCHRE, "^"))
    _errorbar(a, n, s, "plr_pct", style.Series("Loss, all UEs", style.TERRACOTTA, "o"))
    _errorbar(a, n, s, "rb_utilisation_pct",
              style.Series("RB utilisation", style.MOSS, "s"), ls=(0, (4, 2)))
    # Headroom above 100 % keeps the legend clear of the data.
    a.set(ylabel="Percent (%)", ylim=(0, 128), yticks=range(0, 101, 20))
    _panel_label(a, "(d) Packet loss and RB utilisation")
    a.legend(loc="upper left")

    for a in ax.flat:
        a.set_xticks(n)
        a.set_xlabel("Number of UEs")
    fig.tight_layout(h_pad=1.6, w_pad=1.8)
    return fig


@figure
def v1_capacity_check(ue: pd.DataFrame, sc: Scenario, **_) -> Figure:
    """Predicted (CQI table) against simulated RB utilisation, per replication."""
    from .theory import predicted_utilisation

    p = predicted_utilisation(ue[ue.config == "V1_UserLoad"], sc)
    fig, ax = plt.subplots(figsize=(HALF_WIDTH, HALF_WIDTH))
    lim = max(110, p.predicted_pct.max() * 1.05)
    ax.plot([0, 100], [0, 100], color=style.NEUTRAL, ls="--", lw=0.9)
    ax.axvline(100, color=style.LINE, lw=0.8)
    ax.text(98, 4, "demand = capacity", rotation=90, ha="right", va="bottom",
            color=style.MUTED, fontsize="small")
    for n, g in p.groupby("n_ue"):
        ser = LOAD[n]
        ax.scatter(g.predicted_pct, g.simulated_pct, s=14, color=ser.color, marker=ser.marker,
                   label=ser.label, linewidths=0)
    ax.set(xlim=(0, lim), ylim=(0, 105), xlabel="Predicted RB utilisation (%)",
           ylabel="Simulated RB utilisation (%)")
    ax.legend(loc="upper left")
    return fig


# --------------------------------------------------------------------------- V2-B

@figure
def v2b_scheduler(summary: pd.DataFrame, sc: Scenario, **_) -> Figure:
    """MaxCI against Proportional Fair at N = 30."""
    s = summary[summary.config == "V2B_Scheduler"]
    fig, ax = plt.subplots(2, 3, figsize=(FULL_WIDTH, 10 * CM))
    panels = [
        ("cell_throughput_mbps", "Mbit/s", "(a) Cell throughput", False),
        ("edge_throughput_mbps", "Mbit/s", "(b) Edge-UE throughput", False),
        ("jain_index", "Index", "(c) Jain fairness", False),
        ("delay_ms", "ms (log scale)", "(d) End-to-end delay", True),
        ("plr_pct", "%", "(e) Packet loss", False),
        ("rb_utilisation_pct", "%", "(f) RB utilisation", False),
    ]
    for a, (kpi, ylabel, title, log) in zip(ax.flat, panels, strict=True):
        _bars(a, s, kpi)
        a.set_ylabel(ylabel)
        if log:
            a.set_yscale("log")
        _panel_label(a, title)
    ax[0, 0].axhline(30 * sc.demand_mbps, color=style.NEUTRAL, ls="--", lw=0.9)
    ax[0, 2].set_ylim(0, 1)
    ax[1, 2].set_ylim(0, 100)
    fig.tight_layout(h_pad=1.6, w_pad=1.6)
    return fig


@figure
def v2b_distance(ue: pd.DataFrame, sc: Scenario, **_) -> Figure:
    """Per-UE throughput against distance for both schedulers (every replication)."""
    u = ue[ue.config == "V2B_Scheduler"]
    fig, ax = plt.subplots(figsize=(FULL_WIDTH * 0.62, 6 * CM))
    for sched in ("MAXCI", "PF"):
        ser = SCHEDULER[sched]
        g = u[u.scheduler == sched]
        ax.scatter(g.distance_m, g.throughput_mbps, s=8, color=ser.color, marker=ser.marker,
                   alpha=0.55, linewidths=0, label=ser.label)
    ax.axhline(sc.demand_mbps, color=style.NEUTRAL, ls="--", lw=0.9)
    top = max(sc.demand_mbps * 1.15, u.throughput_mbps.max() * 1.05)
    ax.set(xlabel="Distance to gNB (m)", ylabel="Throughput (Mbit/s)", ylim=(0, top))
    ax.legend(loc="lower left", markerscale=1.6)
    return fig


# --------------------------------------------------------------------------- method

@figure
def warmup(ts: pd.DataFrame, sc: Scenario, **_) -> Figure:
    """Cell throughput over time: the transient ends well inside the warm-up period."""
    t = ts[ts.config == "V1_UserLoad"]
    fig, ax = plt.subplots(figsize=(FULL_WIDTH * 0.62, 6 * CM))
    ax.axvspan(0, sc.warmup_s, color=style.BAND, lw=0)
    ax.text(sc.warmup_s / 2, 0.97, "warm-up", transform=ax.get_xaxis_transform(), ha="center",
            va="top", color=style.MUTED, fontsize=7)
    for n, g in t.groupby("n_ue"):
        ser = LOAD[n]
        ax.plot(g.t_s, g.cell_throughput_mbps, color=ser.color, label=ser.label)
        ax.fill_between(g.t_s, g.cell_throughput_mbps - g.cell_throughput_ci95,
                        g.cell_throughput_mbps + g.cell_throughput_ci95, color=ser.color,
                        alpha=0.15, lw=0)
    ax.set(xlabel="Simulation time (s)", ylabel="Cell throughput (Mbit/s)",
           xlim=(0, sc.sim_time_s), ylim=(0, None))
    ax.legend(loc="center right")
    return fig


@figure
def ci_convergence(conv: pd.DataFrame, **_) -> Figure:
    """Relative CI half-width of cell throughput as replications are added."""
    c = conv[(conv.config == "V1_UserLoad") & (conv.kpi == "cell_throughput_mbps")]
    fig, ax = plt.subplots(figsize=(HALF_WIDTH, HALF_WIDTH * 0.8))
    for n, g in c.groupby("n_ue"):
        ser = LOAD[n]
        ax.plot(g.replications, g.ci95_rel_pct, color=ser.color, marker=ser.marker,
                label=ser.label)
    ax.set(xlabel="Replications", ylabel="95 % CI half-width (% of mean)", ylim=(0, None))
    ax.set_xticks(sorted(c.replications.unique()))
    ax.legend()
    return fig


def render_all(**data) -> list[str]:
    style.apply()
    names = []
    for name, func in REGISTRY.items():
        save(func(**data), name)
        names.append(name)
    return names
