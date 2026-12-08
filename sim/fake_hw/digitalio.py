"""Stand-in for Adafruit Blinka digitalio."""


class DigitalInOut:
    def __init__(self, pin):
        self.pin = pin
