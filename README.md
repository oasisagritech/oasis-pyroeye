# PyroEye

**Prototype (TRL 2)** · bench validation pending. This is the stage shown on [oasisagritech.org](https://oasisagritech.org/products/pyroeye/).

Record two temperatures and a scale reading at one kiln. Carry the batch ID from residue intake to the plot where the char is mixed into soil. The two-kiln build uses two identical station layouts and a separate log at each kiln.

[Parts and quantities](BOM.csv) · [Internal plate](enclosure/plate.scad) · [Pinout and setup](wiring/pinout.md) · [Offline logger](software/logger.py) · [Reference check](tests/check_reference.py) · [Pass/fail limits](protocols/limits.md) · [Install and auto-start](deploy/install.sh) · [Field protocol](protocols/field_protocol.md) · [Virtual build](sim/README.md)

## Safety first

Biochar kilns are very hot and give off carbon monoxide, a gas you cannot see or smell. PyroEye is a prototype that has not been built or tested on a kiln.

- Fire the kiln outdoors only, never in a building, tent or pit. Keep a carbon monoxide alarm where people work.
- Wear heat-resistant gloves, eye protection and closed shoes. Keep children and animals away.
- Fit thermocouples only while the kiln is cold. Never open, drill or probe a port during firing unless the kiln maker says it is safe.
- Weigh char only after it is quenched and fully cold. Char that looks cold can still hold embers.
- Keep the electronics, cables, power supply and scale away from heat, sparks, quench water and walkways.
- If anyone feels dizzy, sick or has a headache, stop, move to fresh air and get medical help.
- Follow local fire rules and permits.

This list is not complete. Ask someone who runs kilns to check your set-up before the first firing.

## Run a bench replay

    python3 software/logger.py record demo.jsonl --demo --kiln bench --batch demo --count 3 --interval 1
    python3 software/logger.py verify demo.jsonl

The first row carries a low-core flag. Each line is a complete JSON record. CSV is a derived view. Keep the JSONL as the original.

## Run a station

Wire the station as in the [wiring guide](wiring/pinout.md), then, with internet for the first boot, run `sudo ./deploy/install.sh` from the repository root. It enables SPI, I²C, the DS3231 clock and the HX711 driver, installs adafruit-blinka and adafruit-circuitpython-max31855, and installs the `pyroeye` systemd service, which starts at boot and restarts after a crash (`Restart=on-failure`). Each start writes a new file in `/var/lib/pyroeye/`, named by kiln, batch and UTC time, and the service waits while the clock reads before 2026 (`software/clockcheck.py`). Put the kiln, batch and calibration in `/etc/pyroeye/station.env` and run `sudo systemctl restart pyroeye` for each new batch; `sudo systemctl stop pyroeye` ends a run cleanly. To log by hand instead: The reference build uses MAX31855K. A MAX31856 board requires its own driver, MOSI wiring and a new bench check.

Use the unloaded mean count as zero. Divide the difference between loaded and unloaded mean counts by the reference mass in kg to obtain the signed span. Record the calibration sheet. Substitute those values and the actual IIO path below. Start with a new filename every time.

    python3 software/logger.py record K01-B017-01.jsonl --kiln K01 --batch B017 --interval 5 --raw /sys/bus/iio/devices/iio:device0/in_voltage0_raw --zero 8123000 --span 20100

Stop with Ctrl+C. Keep the final row count and hash with the witness. Verify against that independent copy before exporting.

    python3 software/logger.py verify K01-B017-01.jsonl --head "$WITNESSED_HASH"
    python3 software/logger.py csv K01-B017-01.jsonl --head "$WITNESSED_HASH" > export.csv

Check the station against the [pass/fail limits](protocols/limits.md) before its first batch; `python3 software/check_run.py FILE` checks the bench hour. Check the export exit status before using the CSV. The verifier reports an error for altered rows, a broken link, a partial final line or a head mismatch. Preserve damaged originals. Start a new segment and document the gap. Each segment begins with 64 zeroes as prev_hash. Compute SHA-256 over the UTF-8 JSON object without record_hash, with sorted keys, compact separators and ASCII escaping as in logger.py.

## Build status and cost

Prototype design. Verify both probe channels, the scale, the clock and power-loss recovery on the assembled station against the [limits](protocols/limits.md). BOM.csv gives the exact part numbers and US supplier prices in USD (checked December 2026): about **$390–475 for one kiln** and **$880–1,060 for two**. The class 1 Omega probes are most of it. Prices are planning estimates. The field build covers two kilns logging at the same time. Supply an existing platform foundation, approved kiln ports, phone with offline GPS, calibration equipment and lab access. Confirm capacity before weighing full bags. Freight, taxes and labour are outside the estimate.

## Cite

Haddad H. (2026). PyroEye v0.2.0 [Software]. Oasis Agritech. https://doi.org/10.5281/zenodo.24847325

This DOI always resolves to the latest archived version.

## Use of AI

Much of this repository (code, designs and documentation) was produced with generative AI tools, including Anthropic's Claude, OpenAI Codex and Google Gemini, under the direction of the author. Check anything here before you rely on it. See [AI-USE.md](.github/AI-USE.md) and [how generative AI was used](https://oasisagritech.org/pricing/#ai).

[`okh.toml`](okh.toml) lists where the parts list, build instructions and design files are, in the machine-readable Open Know-How format, so that open hardware search engines and reviewers (for example under DIN SPEC 3105) can find them.

## License

- Software: MIT, see [LICENSE](LICENSE).
- Hardware design (the enclosure in [enclosure/](enclosure/), the wiring in [wiring/](wiring/) and the parts list, [BOM.csv](BOM.csv)): CERN Open Hardware Licence Version 2, Permissive (CERN-OHL-P-2.0), see [LICENSE-HARDWARE.txt](LICENSE-HARDWARE.txt).
- Documentation (this README and the other written guides, protocols and data sheets): Creative Commons Attribution 4.0 (CC BY 4.0), see [LICENSE-DOCS.txt](LICENSE-DOCS.txt).

The [`LICENSES/`](LICENSES/) folder and [`REUSE.toml`](REUSE.toml) record which licence covers each file, in the machine-readable [REUSE](https://reuse.software/) format. Security problems: see [SECURITY.md](.github/SECURITY.md). Contributions: see [CONTRIBUTING.md](.github/CONTRIBUTING.md).

## 3D-printable parts

OpenSCAD source and STL files are in [`enclosure/`](enclosure/). [Turn them in 3D](https://oasisagritech.org/designs/pyroeye/). CAD only: not yet sliced, printed or fit-checked.
