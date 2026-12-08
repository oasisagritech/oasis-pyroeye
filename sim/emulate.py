"""Run the unchanged software/logger.py against modelled hardware on a virtual clock.

The Blinka board/digitalio modules and the MAX31855 driver are replaced by stand-ins in
sim/fake_hw; the HX711 IIO attribute is a real file that the scenario rewrites before each read;
time.sleep, time.monotonic and time.time are replaced so a one-hour run takes a fraction of a
second. Everything else, including file writing and the hash chain, is the logger's own code.
"""
import argparse
import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOGGER = HERE.parent / "software" / "logger.py"
sys.path.insert(0, str(HERE / "fake_hw"))
import adafruit_max31855  # noqa: E402  (the stand-in)


def load_logger():
    spec = importlib.util.spec_from_file_location("pyroeye_logger", LOGGER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Scenario:
    """A kiln run as seen by the station. Override the methods to inject faults."""

    def __init__(self, raw_path: Path, core=lambda t: 520.0, burner=lambda t: 700.0,
                 counts=lambda t: 8_000_000 + 20_000 * 12.5):
        self.raw_path, self.core, self.burner, self.counts = raw_path, core, burner, counts
        self.now = 0.0               # virtual monotonic seconds
        self.wall_offset = 1.8e9     # virtual UTC epoch seconds at monotonic 0
        self.read_delay = lambda t: 0.0   # extra seconds a sensor read takes (SPI hang, slow card)
        self.stop_at = None          # virtual time at which Ctrl+C arrives
        self.unplugged = set()       # channels whose thermocouple is open
        self.scale_missing = False

    # --- what the drivers see ---
    def thermocouple(self, channel):
        self.now += self.read_delay(self.now)
        if channel in self.unplugged:
            return None
        return (self.core if channel == "core" else self.burner)(self.now)

    def refresh_raw(self):
        if self.scale_missing:
            self.raw_path.unlink(missing_ok=True)
        else:
            self.raw_path.write_text(f"{int(self.counts(self.now))}\n")


class VirtualTime:
    """Replaces the time module inside the logger."""

    def __init__(self, scenario: Scenario):
        self.s = scenario

    def monotonic(self):
        return self.s.now

    def time(self):
        return self.s.wall_offset + self.s.now

    def sleep(self, seconds):
        self.s.now += max(0.0, seconds)
        if self.s.stop_at is not None and self.s.now >= self.s.stop_at:
            raise KeyboardInterrupt
        self.s.refresh_raw()


def record(path: Path, scenario: Scenario, interval=5.0, count=None, zero=8_000_000, span=20_000,
           kiln="K01", batch="B001"):
    """Run the logger's own record command against the scenario. Returns the logger module."""
    logger = load_logger()
    adafruit_max31855.SCENARIO = scenario
    logger.time = VirtualTime(scenario)
    scenario.refresh_raw()
    args = argparse.Namespace(file=path, kiln=kiln, batch=batch, demo=False, raw=scenario.raw_path,
                              zero=zero, span=span, interval=interval, count=count)
    logger.run(args)
    return logger
