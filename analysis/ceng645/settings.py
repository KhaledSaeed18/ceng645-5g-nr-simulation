"""Paths and scenario constants.

The scenario constants are read from the simulation's own ini files, so the analysis can
never disagree with what was simulated.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from functools import cache
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SIMULATION = REPO / "simulation"
RAW_RESULTS = SIMULATION / "results"
RESULTS = REPO / "results"
FIGURES = REPO / "figures"

EXPERIMENTS = ("Baseline", "V1_UserLoad", "V2B_Scheduler")

# Packets sent in the last GRACE_S seconds may still be in flight when the run stops,
# so they are left out of the loss count.
GRACE_S = 1.0

_QUANTITY = re.compile(r"^\s*([0-9.]+)\s*([a-zA-Z]*)\s*$")
_UNITS = {"": 1.0, "s": 1.0, "ms": 1e-3, "B": 1.0, "MHz": 1e6, "GHz": 1e9}


def _value(text: str) -> float:
    m = _QUANTITY.match(text.split("#")[0])
    if not m:
        raise ValueError(f"not a plain quantity: {text!r}")
    number, unit = m.groups()
    return float(number) * _UNITS[unit]


def _ini_entries(path: Path) -> dict[str, str]:
    """Key/value pairs of an ini file, first occurrence wins (as in OMNeT++)."""
    entries: dict[str, str] = {}
    for line in path.read_text().splitlines():
        line = line.split("#", 1)[0].strip()
        if "=" in line and not line.startswith(("[", "include")):
            key, value = (s.strip() for s in line.split("=", 1))
            entries.setdefault(key, value)
    return entries


@dataclass(frozen=True)
class Scenario:
    sim_time_s: float
    warmup_s: float
    num_rb: int
    numerology: int
    packet_bytes: float
    interval_s: float
    replications: int

    @property
    def window_s(self) -> float:
        """Length of the measurement window (after warm-up)."""
        return self.sim_time_s - self.warmup_s

    @property
    def demand_mbps(self) -> float:
        """Offered application rate per UE."""
        return self.packet_bytes * 8 / self.interval_s / 1e6

    @property
    def slots_per_s(self) -> float:
        return 1000.0 * 2**self.numerology


@cache
def scenario() -> Scenario:
    main = _ini_entries(SIMULATION / "omnetpp.ini")
    radio = _ini_entries(SIMULATION / "params" / "radio.ini")
    traffic = _ini_entries(SIMULATION / "params" / "traffic.ini")
    carrier = "*.carrierAggregation.componentCarrier[0]."
    return Scenario(
        sim_time_s=_value(main["sim-time-limit"]),
        warmup_s=_value(main["warmup-period"]),
        num_rb=int(_value(radio[carrier + "numBands"])),
        numerology=int(_value(radio[carrier + "numerologyIndex"])),
        packet_bytes=_value(traffic["*.server.app[*].packetSize"]),
        interval_s=_value(traffic["*.server.app[*].sampling_time"]),
        replications=int(_value(main["repeat"])),
    )
