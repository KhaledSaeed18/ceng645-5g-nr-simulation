"""First-order capacity model, to check the simulated saturation against theory.

Each UE needs demand / (spectral efficiency x resource elements per RB) resource blocks per
second. The efficiency comes from its mean reported CQI through the 4-bit CQI table
(3GPP TS 38.214, Table 5.2.2.1-2). Summed over the UEs and divided by the RBs the carrier
offers per second, this predicts the resource-block utilisation. Above 100 % the cell cannot
carry the offered load.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .settings import Scenario

# Spectral efficiency (bit per resource element) for CQI 0..15.
CQI_EFFICIENCY = np.array([
    0.0, 0.1523, 0.2344, 0.3770, 0.6016, 0.8770, 1.1758, 1.4766,
    1.9141, 2.4063, 2.7305, 3.3223, 3.9023, 4.5234, 5.1152, 5.5547,
])
SUBCARRIERS_PER_RB = 12
SYMBOLS_PER_SLOT = 14


def efficiency(cqi: np.ndarray) -> np.ndarray:
    """Efficiency at a (fractional) mean CQI, interpolated between table entries."""
    return np.interp(np.clip(cqi, 0, 15), np.arange(16), CQI_EFFICIENCY)


def rb_demand(cqi: np.ndarray, sc: Scenario, overhead: float = 0.0) -> np.ndarray:
    """Resource blocks per slot each UE needs to carry its offered rate."""
    bits_per_rb = efficiency(cqi) * SUBCARRIERS_PER_RB * SYMBOLS_PER_SLOT * (1 - overhead)
    with np.errstate(divide="ignore"):
        return sc.demand_mbps * 1e6 / sc.slots_per_s / bits_per_rb


def predicted_utilisation(ue: pd.DataFrame, sc: Scenario, overhead: float = 0.0) -> pd.DataFrame:
    """Predicted against simulated RB utilisation, per run."""
    ue = ue.assign(rb_needed=rb_demand(ue.cqi.to_numpy(), sc, overhead))
    out = (ue.groupby(["config", "n_ue", "scheduler", "seed"])
             .agg(predicted_pct=("rb_needed", "sum"), served_rb=("served_rb", "first"))
             .reset_index())
    out["predicted_pct"] *= 100 / sc.num_rb
    out["simulated_pct"] = 100 * out.pop("served_rb") / sc.num_rb
    return out


def peak_cell_rate_mbps(sc: Scenario, overhead: float = 0.0) -> float:
    """Cell rate with every RB at the highest CQI: an upper bound."""
    return (CQI_EFFICIENCY[-1] * SUBCARRIERS_PER_RB * SYMBOLS_PER_SLOT * (1 - overhead)
            * sc.num_rb * sc.slots_per_s / 1e6)
