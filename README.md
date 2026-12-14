# PyroEye

Record two temperatures and a scale reading at one kiln. Carry the batch ID from residue intake to the plot where the char is mixed into soil. The two-kiln build uses two identical station layouts and a separate log at each kiln.

[Parts and quantities](BOM.csv) · [Internal plate](enclosure/plate.scad) · [Pinout and setup](wiring/pinout.md) · [Offline logger](software/logger.py) · [Reference check](tests/check_reference.py) · [Field protocol](protocols/field_protocol.md) · [Virtual build](sim/README.md)

## Run a bench replay

    python3 software/logger.py record demo.jsonl --demo --kiln bench --batch demo --count 3 --interval 1
    python3 software/logger.py verify demo.jsonl

The first row carries a low-core flag. Each line is a complete JSON record. CSV is a derived view. Keep the JSONL as the original.

## Run a station

Install Python 3 and stage the platform GPIO/SPI backend, adafruit-blinka and adafruit-circuitpython-max31855 for the host before taking it offline. Fit the overlay and check the RTC using the wiring guide. The reference build uses MAX31855K. A MAX31856 board requires its own driver, MOSI wiring and a new bench check.

Use the unloaded mean count as zero. Divide the difference between loaded and unloaded mean counts by the reference mass in kg to obtain the signed span. Record the calibration sheet. Substitute those values and the actual IIO path below. Start with a new filename every time.

    python3 software/logger.py record K01-B017-01.jsonl --kiln K01 --batch B017 --interval 5 --raw /sys/bus/iio/devices/iio:device0/in_voltage0_raw --zero 8123000 --span 20100

Stop with Ctrl+C. Keep the final row count and hash with the witness. Verify against that independent copy before exporting.

    python3 software/logger.py verify K01-B017-01.jsonl --head "$WITNESSED_HASH"
    python3 software/logger.py csv K01-B017-01.jsonl --head "$WITNESSED_HASH" > export.csv

Check the export exit status before using the CSV. The verifier reports an error for altered rows, a broken link, a partial final line or a head mismatch. Preserve damaged originals. Start a new segment and document the gap. Each segment begins with 64 zeroes as prev_hash. Compute SHA-256 over the UTF-8 JSON object without record_hash, with sorted keys, compact separators and ASCII escaping as in logger.py.

## Build status and cost

Prototype design. Verify both probe channels, the scale, the clock and power-loss recovery on the assembled station. BOM figures are planning estimates per unit in USD. The field build covers two kilns logging at the same time. Supply an existing platform foundation, approved kiln ports, phone with offline GPS, calibration equipment and lab access. Confirm capacity before weighing full bags. Freight, taxes and labour are outside the estimate.

## License

- Software: MIT, see [LICENSE](LICENSE).
- Hardware design (the enclosure in [enclosure/](enclosure/), the wiring in [wiring/](wiring/) and the parts list, [BOM.csv](BOM.csv)): CERN Open Hardware Licence Version 2, Permissive (CERN-OHL-P-2.0), see [LICENSE-HARDWARE.txt](LICENSE-HARDWARE.txt).
- Documentation (this README and the other written guides, protocols and data sheets): Creative Commons Attribution 4.0 (CC BY 4.0), see [LICENSE-DOCS.txt](LICENSE-DOCS.txt).

## 3D-printable parts

OpenSCAD source and STL files are in [`enclosure/`](enclosure/). [Turn them in 3D](https://oasisagritech.org/designs/pyroeye/). CAD only: not yet sliced, printed or fit-checked.
