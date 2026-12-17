#!/usr/bin/env bash
# Installs the PyroEye station on Raspberry Pi OS Bookworm (Pi 4 or Zero 2 W).
# Run from the repository root: sudo ./deploy/install.sh
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Run with sudo"; exit 1; }
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
CFG=/boot/firmware/config.txt

apt-get update
apt-get install -y python3-venv device-tree-compiler i2c-tools

# SPI for the two MAX31855K, I2C and the DS3231 clock, and the HX711 kernel driver (wiring/pinout.md)
for line in "dtparam=spi=on" "dtparam=i2c_arm=on" "dtoverlay=i2c-rtc,ds3231" "dtoverlay=hx711"; do
  grep -qx "$line" "$CFG" || echo "$line" >> "$CFG"
done
dtc -@ -I dts -O dtb -o /boot/firmware/overlays/hx711.dtbo "$ROOT/wiring/hx711-overlay.dts"
apt-get purge -y fake-hwclock || true
sed -i '/^if \[ -e \/run\/systemd\/system \] ; then/,/^fi/s/^/#/' /lib/udev/hwclock-set 2>/dev/null || true

id pyroeye >/dev/null 2>&1 || useradd --system --groups spi,i2c,gpio --create-home pyroeye
mkdir -p /opt/pyroeye/software /opt/pyroeye/deploy /etc/pyroeye /var/lib/pyroeye
cp "$ROOT"/software/*.py /opt/pyroeye/software/
cp "$ROOT"/deploy/run_station.sh /opt/pyroeye/deploy/
chmod 755 /opt/pyroeye/deploy/run_station.sh
[ -f /etc/pyroeye/station.env ] || cp "$ROOT"/deploy/station.example.env /etc/pyroeye/station.env
python3 -m venv /opt/pyroeye/venv
/opt/pyroeye/venv/bin/pip install adafruit-blinka adafruit-circuitpython-max31855
chown -R pyroeye:pyroeye /var/lib/pyroeye

cp "$ROOT"/deploy/pyroeye.service /etc/systemd/system/
systemctl daemon-reload
systemctl enable pyroeye

echo "Installed. Next:"
echo "  1. sudo nano /etc/pyroeye/station.env   (kiln, batch, IIO path, zero and span from the calibration sheet)"
echo "  2. sudo reboot                          (loads SPI, I2C, the clock and the HX711 driver; logging starts)"
echo "  3. python3 /opt/pyroeye/software/clockcheck.py and journalctl -u pyroeye -f"
