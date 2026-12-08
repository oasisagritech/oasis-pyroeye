"""Stand-in for adafruit_max31855: each chip select reads its channel from the running scenario.

Like the real driver, .temperature returns degrees C in 0.25 degC steps and raises RuntimeError
when the chip reports an open or shorted thermocouple.
"""
SCENARIO = None          # set by sim/emulate.py
CHANNEL = {"D5": "core", "D6": "afterburner"}


class MAX31855:
    def __init__(self, spi, cs):
        self.channel = CHANNEL[cs.pin]

    @property
    def temperature(self):
        value = SCENARIO.thermocouple(self.channel)
        if value is None:
            raise RuntimeError("thermocouple not connected")
        return round(value * 4) / 4
