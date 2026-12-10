import numpy as np
import pytest

from ceng645.stats import ci_halfwidth, jain


def test_jain_equal_shares_is_one():
    assert jain(np.full(10, 2.5)) == pytest.approx(1.0)


def test_jain_one_user_takes_all_is_one_over_n():
    assert jain(np.array([4.0, 0, 0, 0])) == pytest.approx(0.25)


def test_ci_matches_textbook_value():
    # n = 4, s = 1.2910, t(0.975, 3) = 3.1824 -> 3.1824 * 1.2910 / 2
    assert ci_halfwidth(np.array([1.0, 2, 3, 4])) == pytest.approx(2.0543, abs=1e-3)


def test_ci_of_constant_or_single_sample_is_zero():
    assert ci_halfwidth(np.array([3.0, 3, 3])) == 0.0
    assert ci_halfwidth(np.array([3.0])) == 0.0
