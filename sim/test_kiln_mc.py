"""Checks on the PyroEye temperature Monte Carlo."""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kiln_mc  # noqa: E402


def test_linear_conversion_matches_the_nist_table_errors():
    assert kiln_mc.max31855_linear(450) - 450 == pytest.approx(-1.4, abs=0.1)
    assert kiln_mc.max31855_linear(750) - 750 == pytest.approx(6.2, abs=0.1)


def test_a_3_degree_tolerance_fails_many_in_specification_channels():
    rng = np.random.default_rng(1)
    assert kiln_mc.reference_check_pass(rng, 3.0, 4000) < 0.8
    assert kiln_mc.reference_check_pass(rng, 6.0, 4000) > 0.95


def test_class_1_probes_make_a_5_degree_tolerance_safe_and_still_catch_8_degrees():
    rng = np.random.default_rng(2)
    assert kiln_mc.reference_check_pass(rng, 5.0, 4000, probe_u=kiln_mc.probe_class1_u) > 0.98
    assert kiln_mc.reference_check_pass(rng, 5.0, 4000, extra_offset_c=8.0) < 0.35


def test_five_second_cadence_measures_covered_time_closely():
    r = kiln_mc.coverage_error(np.random.default_rng(3), 30, 0.0)
    assert r["covered_mean_abs_error_pct"] < 5
    assert r["dips_below_450_not_seen"] > 0, "brief dips between samples are unknown, as the protocol says"
