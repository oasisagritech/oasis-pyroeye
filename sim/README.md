# PyroEye virtual build

Tests the station before any part is bought. Two parts:

1. **Logger emulation.** `software/logger.py` runs unchanged. The Blinka `board` and `digitalio`
   modules and the `adafruit_max31855` driver are replaced by stand-ins (`sim/fake_hw`) that read a
   modelled kiln; the HX711 IIO attribute is a real file rewritten before each read; and the
   logger's clock is virtual, so an hour of 5-second logging runs in under a second. File writing,
   flags and the hash chain are the logger's own code.
2. **Temperature Monte Carlo** (`sim/kiln_mc.py`). The protocol's reference check at 450 °C and the
   step-5 coverage review, with type K probe and MAX31855 tolerances.

Nothing here is measured. Kiln behaviour and part tolerances are assumptions.

    python -m pytest -q          # tests/ and sim/ (sim needs numpy)
    python sim/kiln_mc.py        # about a second

## What it found (2026-12-08)

**Logger: no faults.** Over an emulated hour at 5 s it wrote 720 rows that verify. An open
thermocouple gives `core_fault` (and no false `core_below_450`), a missing scale channel gives
`scale_fault`, a read that hangs for 12 s marks the next row `gap`, a 30 s clock jump marks
`clock_step`, a write cut short by a power loss is caught as an incomplete line with the earlier
rows intact, and an edited reading breaks the chain at that row. One kiln writes about 0.34 MB an
hour, so the 32 GB card holds decades of 12-hour days.

**1. The protocol's example 3 °C tolerance is tighter than the parts.** A class 2 type K probe
may be ±3.4 °C at 450 °C and the MAX31855 ±2 °C, before the dry block's own error. With every part
within its specification, the check (three repeats, `tests/check_reference.py 450 3 …`) passed:

| Tolerance | Class 2 probe (BOM) | Class 1 probe | A channel 8 °C off passes |
| --- | --- | --- | --- |
| 3 °C | 69% | 82% | 6% |
| 4 °C | 85% | 94% | 15% |
| 5 °C | 94% | 100% | 26% |
| 6 °C | 99% | 100% | 41% |

Either specify class 1 probes and register a 5 °C tolerance (all good channels pass, three in four
channels 8 °C off fail), or keep class 2, record each channel's offset at the check and apply it.
Registering 3 °C with the BOM's parts will reject about a third of good channels.

**2. The MAX31855 converts with a straight line; type K is not straight.** Compared with the NIST
table, a perfect probe reads 2.7 °C low at 400 °C, 1.4 °C low at 450 °C and 6.2 °C high at 750 °C.
The 450 °C check catches the error at the core threshold, but the afterburner channel, which runs
hotter, reads several degrees high. The Adafruit driver also offers a NIST-corrected reading
(`temperature_NIST`); checking it against the dry block at 450 °C and near 700 °C on the bench
would show whether to switch.

**3. Five-second readings measure covered time well.** Against a 1-second truth over an operating
hour with charging dips, the step-5 covered time was within about 1% (2% with an unchecked
in-specification channel). Dips below 450 °C shorter than the cadence were missed 18–29% of the
time, which the protocol already says ("values between samples are unknown").

## Assumptions

| Item | Value | Basis |
| --- | --- | --- |
| Probe | type K class 2: ±2.5 °C or ±0.75% (class 1: ±1.5 °C or ±0.4%) | IEC 60584 |
| Converter | ±2 °C, 0.25 °C steps, fixed 41.276 µV/°C | MAX31855 datasheet |
| Dry block | ±0.5 °C at its setting | assumed |
| Kiln hour | core 452–520 °C with slow wander and 2–5 charging dips of 15–40 °C lasting 20–120 s | assumed |
