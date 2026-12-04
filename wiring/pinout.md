# One station per kiln

Use 3.3 V logic on both hosts. Power the host through its rated 5 V input. Power down before wiring. Keep signal cables away from igniters and motor drives.

| Instrument terminal | Pi physical pin | BCM signal |
|---|---|---|
| Both MAX31855K CLK | 23 | GPIO11 SCLK |
| Both MAX31855K DO | 21 | GPIO9 MISO |
| Core / afterburner CS | 29 / 31 | GPIO5 / GPIO6 |
| HX711 DOUT / PD_SCK | 11 / 13 | GPIO17 / GPIO27 |
| DS3231 SDA / SCL | 3 / 5 | GPIO2 / GPIO3 |
| All module supplies / returns | 1 or 17 / common ground e.g. 6 | 3V3 / GND |

Connect each ungrounded probe to its own K+ and K− terminals using the marked polarity. Keep both converters in an ambient-temperature compartment away from the hot shell. Connect the bridge excitation to E+/E− and signal pair to A+/A− by the cell datasheet. Select 10 samples/s on the HX711. Use a single-rail board whose analog supply matches the overlay. Record the board revision and bridge rating.

On a Pi OS build with SPI, I²C, the HX711 IIO kernel driver and device-tree compiler, run from the repository root:

    dtc -@ -I dts -O dtb -o hx711.dtbo wiring/hx711-overlay.dts
    sudo install -m 644 hx711.dtbo /boot/firmware/overlays/

Enable these lines in the active boot config and reboot:

    dtparam=spi=on
    dtparam=i2c_arm=on
    dtoverlay=i2c-rtc,ds3231
    dtoverlay=hx711

Inspect /sys/bus/iio/devices/iio:device*/name and the channel attributes in the matching directory. Use channel A (voltage channel 0). Confirm motion on that channel with a known load. Check the RTC with hwclock --show --utc and compare system UTC after an offline cold boot. Record the difference. Verify the measurement account can read the IIO attribute and open SPI/GPIO.
