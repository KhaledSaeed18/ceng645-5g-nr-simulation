"""One visual style for every figure: palette, fonts and sizes."""
from __future__ import annotations

from dataclasses import dataclass

import matplotlib as mpl
from matplotlib import font_manager

TERRACOTTA = "#B65F40"
TERRACOTTA_DARK = "#8E4630"
MOSS = "#3F6049"
OCHRE = "#D3A94F"
NEUTRAL = "#A39890"
BAND = "#F6ECE6"
LINE = "#E2CFC3"
GRID = "#EEE6E0"
INK = "#2A2522"
MUTED = "#6F655E"

CM = 1 / 2.54
FULL_WIDTH = 16 * CM
HALF_WIDTH = 7.8 * CM


@dataclass(frozen=True)
class Series:
    label: str
    color: str
    marker: str


# The same scenario always has the same colour and marker, in every figure.
LOAD = {5: Series("N = 5", MOSS, "s"), 15: Series("N = 15", TERRACOTTA, "o"),
        30: Series("N = 30", OCHRE, "^")}
SCHEDULER = {"MAXCI": Series("Max C/I", TERRACOTTA, "o"), "PF": Series("PF", MOSS, "s")}

FONT_FAMILIES = ("IBM Plex Sans", "DejaVu Sans")


def _font() -> str:
    available = {f.name for f in font_manager.fontManager.ttflist}
    return next(f for f in FONT_FAMILIES if f in available or f == FONT_FAMILIES[-1])


def apply() -> None:
    mpl.use("Agg")
    mpl.rcParams.update({
        "font.family": _font(),
        "font.size": 8.5,
        "axes.labelsize": 8.5,
        "axes.titlesize": 8.5,
        "axes.titleweight": "medium",
        "axes.titlelocation": "left",
        "xtick.labelsize": 7.5,
        "ytick.labelsize": 7.5,
        "legend.fontsize": 7.5,
        "legend.frameon": False,
        "text.color": INK,
        "axes.labelcolor": INK,
        "axes.edgecolor": MUTED,
        "axes.linewidth": 0.6,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "axes.grid.axis": "y",
        "axes.axisbelow": True,
        "grid.color": GRID,
        "grid.linewidth": 0.6,
        "xtick.color": MUTED,
        "ytick.color": MUTED,
        "xtick.major.width": 0.6,
        "ytick.major.width": 0.6,
        "lines.linewidth": 1.4,
        "lines.markersize": 4.5,
        "errorbar.capsize": 2.5,
        "figure.dpi": 150,
        "savefig.dpi": 300,
        "savefig.bbox": "tight",
        "savefig.pad_inches": 0.03,
        "pdf.fonttype": 42,
        "svg.fonttype": "none",
    })
