"""Heltec WiFi LoRa 32 V4 display configuration."""

import machine
from time import sleep_ms

from lib.display.ssd1306 import SSD1306


_MH_DISPLAY_ADDRESS = const(0x3c)
_MH_DISPLAY_HEIGHT = const(64)
_MH_DISPLAY_I2C_ID = const(1)
_MH_DISPLAY_RESET = const(21)
_MH_DISPLAY_SCL = const(18)
_MH_DISPLAY_SDA = const(17)
_MH_DISPLAY_VEXT = const(36)
_MH_DISPLAY_WIDTH = const(128)


class Display(SSD1306):
    """Main graphics class for the Heltec's monochrome OLED."""

    draw_overlays = False
    overlay_callbacks = []

    def __new__(cls, **kwargs):  # noqa: ARG003, D102
        if not hasattr(cls, "instance"):
            cls.instance = super().__new__(cls)
        return cls.instance

    def __init__(self, *, use_tiny_buf=False, **kwargs):
        """Initialize the OLED and its switched power rail."""
        if hasattr(self, "fbuf"):
            print("WARNING: Display re-initialized.")

        self.display_power = machine.Pin(
            _MH_DISPLAY_VEXT,
            machine.Pin.OUT,
            value=0,
        )
        sleep_ms(10)

        i2c = machine.I2C(
            _MH_DISPLAY_I2C_ID,
            scl=machine.Pin(_MH_DISPLAY_SCL),
            sda=machine.Pin(_MH_DISPLAY_SDA),
            freq=400_000,
        )
        super().__init__(
            i2c,
            _MH_DISPLAY_WIDTH,
            _MH_DISPLAY_HEIGHT,
            address=_MH_DISPLAY_ADDRESS,
            reset=machine.Pin(_MH_DISPLAY_RESET, machine.Pin.OUT),
            use_tiny_buf=use_tiny_buf,
            **kwargs,
        )
        Display.draw_overlays = True

    def _draw_overlays(self):
        """Call each registered overlay callback."""
        for callback in Display.overlay_callbacks:
            callback(self)

    def show(self):
        """Render overlays and update the OLED."""
        if Display.draw_overlays:
            self._draw_overlays()
            Display.draw_overlays = False
        super().show()
