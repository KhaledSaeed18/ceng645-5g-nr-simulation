"""Read Simu5G result files through opp_scavetool into tidy tables."""
from __future__ import annotations

import subprocess
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from .settings import RAW_RESULTS

SCALARS = (
    '(module=~"*.ue[*].cellularNic.nrPhy" AND (name=~"averageCqiDl:mean" OR name=~"distance:mean"))'
    ' OR (module=~"*.ue[*].cellularNic.nrChannelModel[0]" AND name=~"rcvdSinrDl:mean")'
    ' OR (module=~"*.gnb.cellularNic.mac" AND name=~"avgServedBlocksDl:mean")'
)
VECTORS = (
    '(module=~"*.server.app[*]" AND name=~"cbrGeneratedBytes:vector")'
    ' OR (module=~"*.ue[*].app[0]" AND name=~"cbrFrameDelay:vector")'
)


@dataclass
class RunData:
    """Everything the analysis needs from one simulation run."""

    config: str
    seed: int
    n_ue: int
    scheduler: str
    send_times: dict[int, np.ndarray]       # UE index -> send time of every packet (s)
    rx_times: dict[int, np.ndarray]         # UE index -> receive time of every packet (s)
    delays: dict[int, np.ndarray]           # UE index -> one-way delay of every packet (s)
    radio: pd.DataFrame                     # per UE: distance_m, cqi, sinr_db
    served_rb: float                        # mean DL resource blocks allocated per slot


def _scavetool(files: list[Path], filter_: str, out: Path) -> pd.DataFrame:
    if not out.exists() or out.stat().st_mtime < max(f.stat().st_mtime for f in files):
        subprocess.run(
            ["opp_scavetool", "export", "-F", "CSV-R", "-o", str(out), "-f", filter_,
             *map(str, files)],
            check=True, stdout=subprocess.DEVNULL,
        )
    return pd.read_csv(out, low_memory=False)


def _index(module: str) -> int:
    return int(module.split("[", 1)[1].split("]", 1)[0])


def _array(cell: object) -> np.ndarray:
    return np.array(str(cell).split(), dtype=float) if isinstance(cell, str) else np.array([])


def load(config: str) -> list[RunData]:
    folder = RAW_RESULTS / config
    sca, vec = sorted(folder.glob("*.sca")), sorted(folder.glob("*.vec"))
    if not sca:
        raise FileNotFoundError(f"no results in {folder}; run simulation/run.sh {config} first")
    scalars = _scavetool(sca, SCALARS, folder / "export-scalars.csv")
    vectors = _scavetool(vec, VECTORS, folder / "export-vectors.csv")

    attrs = scalars[scalars.type.isin(["runattr", "itervar"])]
    attrs = attrs.pivot_table(index="run", columns="attrname", values="attrvalue", aggfunc="first")
    runs = []
    for run, a in attrs.iterrows():
        s = scalars[(scalars.run == run) & (scalars.type == "scalar")]
        v = vectors[(vectors.run == run) & (vectors.type == "vector")]
        ue = s[s.module.str.contains(r"\.ue\[")].assign(ue=lambda d: d.module.map(_index))
        radio = ue.pivot_table(index="ue", columns="name", values="value", aggfunc="first").rename(
            columns={"distance:mean": "distance_m", "averageCqiDl:mean": "cqi",
                     "rcvdSinrDl:mean": "sinr_db"})
        sent = v[v.name == "cbrGeneratedBytes:vector"]
        rcvd = v[v.name == "cbrFrameDelay:vector"]
        n_ue = len(sent)
        runs.append(RunData(
            config=config,
            seed=int(a["repetition"]),
            n_ue=n_ue,
            scheduler=str(a.get("scheduler", '"MAXCI"')).strip('"'),
            send_times={_index(m): _array(t)
                        for m, t in zip(sent.module, sent.vectime, strict=True)},
            rx_times={_index(m): _array(t)
                      for m, t in zip(rcvd.module, rcvd.vectime, strict=True)},
            delays={_index(m): _array(d)
                    for m, d in zip(rcvd.module, rcvd.vecvalue, strict=True)},
            radio=radio.reindex(range(n_ue)),
            served_rb=float(s[s.name == "avgServedBlocksDl:mean"].value.iloc[0]),
        ))
    return sorted(runs, key=lambda r: (r.n_ue, r.scheduler, r.seed))
