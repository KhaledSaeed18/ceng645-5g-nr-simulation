import numpy as np
import pytest

from ceng645.settings import Scenario
from ceng645.theory import efficiency, peak_cell_rate_mbps, rb_demand

SC = Scenario(sim_time_s=30, warmup_s=5, num_rb=51, numerology=1, packet_bytes=1250,
              interval_s=0.01, replications=10)


def test_efficiency_hits_table_values_and_interpolates():
    assert efficiency(np.array([15.0]))[0] == pytest.approx(5.5547)
    assert efficiency(np.array([1.5]))[0] == pytest.approx((0.1523 + 0.2344) / 2)


def test_peak_rate_of_the_carrier():
    # 5.5547 bit/RE x 168 RE x 51 RB x 2000 slot/s
    assert peak_cell_rate_mbps(SC) == pytest.approx(95.18, rel=1e-3)


def test_rb_demand_of_one_mbps_at_top_cqi():
    assert rb_demand(np.array([15.0]), SC)[0] == pytest.approx(1e6 / 2000 / (5.5547 * 168))
