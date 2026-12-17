# Pass/fail limits

Set before any station is built: these are acceptance limits, not results. A station that fails
any line is not used for a batch until it is fixed and the failed check is repeated. Record each
result, the reference used and its certificate number on the calibration sheet.

| # | Check | How | Pass when |
|---|---|---|---|
| 1 | Core and afterburner channels at 450 °C | Dry block at 450 °C, three readings per channel: `python3 tests/check_reference.py 450 5 r1 r2 r3` | every reading within **±5 °C** of the block (class 1 probes, as in BOM.csv) |
| 2 | Afterburner channel near 700 °C | Dry block at 700 °C, three readings | within **±8 °C**; the MAX31855 reads type K high here (sim/README.md), so record the offset |
| 3 | Open probe | Unplug each probe in turn while logging | the next row carries `core_fault` or `afterburner_fault`, and no `core_below_450` |
| 4 | Scale zero and span | Zero, then reference loads at about 10 %, 50 % and 90 % of the largest bag, on and off | every reading within **±0.1 kg or ±0.5 % of the load**, whichever is larger; back to zero within 0.1 kg after unloading |
| 5 | Scale repeatability | The same reference load placed three times | spread **≤ 0.1 kg** |
| 6 | Clock | Compare `date -u` and `sudo hwclock --show --utc` with an independent clock before and after the run | both within **±2 s** of the independent clock, and drift **≤ 2 s per day** |
| 7 | Bench hour | Log one hour at 5 s, then `python3 software/check_run.py FILE` | chain verifies, **≥ 99 %** of rows have all three readings, **0** `gap` and **0** `clock_step` rows |
| 8 | Power-loss recovery | Cut power during logging, restore it | the service restarts within **2 minutes** in a new file, and the earlier file verifies up to its last complete line |

Check 7 is automated by `software/check_run.py` (exit code 0 = pass); checks 1 and 2 by
`tests/check_reference.py`. The others are read off the log and the calibration sheet.

The ±5 °C limit at 450 °C follows the virtual build (sim/README.md): with class 1 probes every
in-specification channel passes, and three in four channels 8 °C off fail. With class 2 probes
about one good channel in sixteen would fail at ±5 °C; record and apply each channel's offset
instead.
