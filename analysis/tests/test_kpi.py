import numpy as np
import pandas as pd
import pytest

from ceng645 import kpi
from ceng645.export import RunData
from ceng645.settings import Scenario

SC = Scenario(sim_time_s=30, warmup_s=5, num_rb=51, numerology=1, packet_bytes=1250,
              interval_s=0.01, replications=10)


def _run(delay_s: float, drop_every: int = 0, stop_s: float = np.inf) -> RunData:
    """One UE, one packet every 10 ms, constant delay, optionally every k-th packet lost,
    and nothing sent after stop_s delivered (a queue that never drains)."""
    sent = np.arange(0.5, 30, 0.01)
    keep = sent < stop_s
    if drop_every:
        keep[::drop_every] = False
    rx = sent[keep] + delay_s
    rx_in_time = rx < 30
    return RunData(config="Baseline", seed=0, n_ue=1, scheduler="MAXCI",
                   send_times={0: sent}, rx_times={0: rx[rx_in_time]},
                   delays={0: np.full(rx_in_time.sum(), delay_s)},
                   radio=pd.DataFrame({"distance_m": [100.0], "cqi": [12.0], "sinr_db": [15.0]}),
                   served_rb=10.2)


def test_lossless_flow_delivers_the_offered_rate():
    ue = kpi.per_ue(_run(0.004), SC).iloc[0]
    assert ue.throughput_mbps == pytest.approx(SC.demand_mbps, rel=0.01)
    assert ue.delay_ms == pytest.approx(4.0)
    assert ue.plr_pct == pytest.approx(0.0)


def test_loss_ratio_counts_dropped_packets():
    ue = kpi.per_ue(_run(0.004, drop_every=10), SC).iloc[0]
    assert ue.plr_pct == pytest.approx(10.0, abs=0.2)
    assert ue.packets_queued_at_end == 0


def test_loss_is_split_into_dropped_and_still_queued():
    # Every 10th packet dropped; nothing sent after 19 s delivered. The loss window (5-29 s)
    # holds about 2400 packets: 140 dropped before 19 s, about 1000 sent after the last
    # delivered one (18.99 s).
    run = kpi.per_run(kpi.per_ue(_run(0.004, drop_every=10, stop_s=19), SC), SC).iloc[0]
    assert run.plr_queued_pct == pytest.approx(100 * 1000 / 2400, abs=0.1)
    assert run.plr_dropped_pct == pytest.approx(100 * 140 / 2400, abs=0.1)
    assert run.plr_dropped_pct + run.plr_queued_pct == pytest.approx(run.plr_pct)


def test_packets_in_flight_at_the_end_are_not_counted_as_lost():
    ue = kpi.per_ue(_run(0.8), SC).iloc[0]
    assert ue.plr_pct == pytest.approx(0.0)


def test_cell_kpis_and_rb_utilisation():
    run = kpi.per_run(kpi.per_ue(_run(0.004), SC), SC).iloc[0]
    assert run.rb_utilisation_pct == pytest.approx(20.0)
    assert run.jain_index == pytest.approx(1.0)


def test_paired_difference_is_taken_seed_by_seed():
    seeds = range(4)
    run = pd.DataFrame({
        "config": "V2B_Scheduler", "n_ue": 30,
        "scheduler": ["MAXCI"] * 4 + ["PF"] * 4,
        "seed": [*seeds, *seeds],
        # A large spread between seeds, but PF is always exactly 1 below Max C/I.
        "cell_throughput_mbps": [10.0, 20.0, 30.0, 40.0, 9.0, 19.0, 29.0, 39.0],
    })
    row = kpi.paired(run).set_index("kpi").loc["cell_throughput_mbps"]
    assert row.difference == pytest.approx(-1.0)
    assert row.difference_ci95 == pytest.approx(0.0)
    assert row.seeds_other_lower == 4


def test_paired_comparison_needs_the_same_seeds():
    run = pd.DataFrame({"config": "V2B_Scheduler", "n_ue": 30, "scheduler": ["MAXCI", "PF"],
                        "seed": [0, 1], "cell_throughput_mbps": [10.0, 9.0]})
    with pytest.raises(ValueError):
        kpi.paired(run)
