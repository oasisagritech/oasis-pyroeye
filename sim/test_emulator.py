"""Run the unchanged software/logger.py against modelled hardware (sim/emulate.py).

    python -m pytest -q sim
"""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import emulate  # noqa: E402


@pytest.fixture
def scenario(tmp_path):
    return emulate.Scenario(tmp_path / "in_voltage0_raw")


def rows(logger, path):
    return list(logger.verified(path))


def test_an_hour_at_five_seconds_verifies(scenario, tmp_path):
    path = tmp_path / "K01-B001-01.jsonl"
    scenario.stop_at = 3600
    lg = emulate.record(path, scenario)
    r = rows(lg, path)
    assert len(r) == 720
    assert r[0]["flags"] == ["segment_start"] and all(x["flags"] == [] for x in r[1:])
    assert r[5]["scale_kg"] == pytest.approx(12.5) and r[5]["core_C"] == 520.0
    # storage: one hour of one kiln, for sizing the card
    assert path.stat().st_size < 600_000


def test_core_below_450_is_flagged_and_steps_are_a_quarter_degree(scenario, tmp_path):
    scenario.core = lambda t: 449.9                   # the chip reports 450.00: not flagged
    path = tmp_path / "a.jsonl"
    r = rows(emulate.record(path, scenario, count=2), path)
    assert r[1]["core_C"] == 450.0 and "core_below_450" not in r[1]["flags"]
    scenario.core = lambda t: 449.8
    path2 = tmp_path / "b.jsonl"
    r2 = rows(emulate.record(path2, scenario, count=2), path2)
    assert r2[1]["core_C"] == 449.75 and "core_below_450" in r2[1]["flags"]


def test_open_thermocouple_is_a_fault_not_a_crash(scenario, tmp_path):
    scenario.unplugged = {"core"}
    path = tmp_path / "a.jsonl"
    r = rows(emulate.record(path, scenario, count=3), path)
    assert all(x["core_C"] is None and "core_fault" in x["flags"] for x in r)
    assert all("core_below_450" not in x["flags"] for x in r)
    assert all(x["afterburner_C"] == 700.0 for x in r)


def test_missing_scale_channel_is_a_fault(scenario, tmp_path):
    scenario.scale_missing = True
    path = tmp_path / "a.jsonl"
    r = rows(emulate.record(path, scenario, count=2), path)
    assert all(x["scale_kg"] is None and "scale_fault" in x["flags"] for x in r)


def test_a_hung_read_is_flagged_as_a_gap_on_the_next_row(scenario, tmp_path):
    scenario.read_delay = lambda t: 12.0 if 20 <= t < 21 else 0.0
    path = tmp_path / "a.jsonl"
    r = rows(emulate.record(path, scenario, count=8), path)
    gaps = [x["seq"] for x in r if "gap" in x["flags"]]
    assert gaps == [6]


def test_a_clock_step_is_flagged(scenario, tmp_path):
    path = tmp_path / "a.jsonl"
    original = emulate.VirtualTime.time

    def stepping(self):
        return original(self) + (30 if self.s.now >= 12 else 0)

    emulate.VirtualTime.time = stepping
    try:
        r = rows(emulate.record(path, scenario, count=5), path)
    finally:
        emulate.VirtualTime.time = original
    assert [x["seq"] for x in r if "clock_step" in x["flags"]] == [4]


def test_power_cut_mid_line_is_detected_and_earlier_rows_survive(scenario, tmp_path):
    path = tmp_path / "a.jsonl"
    lg = emulate.record(path, scenario, count=10)
    data = path.read_bytes()
    path.write_bytes(data[:-40])                      # the last write was cut short
    with pytest.raises(ValueError, match="incomplete line 10"):
        rows(lg, path)
    good = tmp_path / "recovered.jsonl"
    good.write_bytes(data[:data[:-40].rfind(b"\n") + 1])
    assert len(rows(lg, good)) == 9


def test_an_edited_reading_breaks_the_chain(scenario, tmp_path):
    path = tmp_path / "a.jsonl"
    lg = emulate.record(path, scenario, count=4)
    lines = path.read_text().splitlines(keepends=True)
    row = json.loads(lines[1])
    row["core_C"] = 600.0
    lines[1] = json.dumps(row, sort_keys=True, separators=(",", ":")) + "\n"
    path.write_text("".join(lines))
    with pytest.raises(ValueError, match="chain mismatch at row 2"):
        rows(lg, path)
