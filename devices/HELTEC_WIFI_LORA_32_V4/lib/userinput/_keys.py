"""Single-button input driver for the Heltec WiFi LoRa 32 V4."""

from machine import Pin
import time


_BUTTON_PIN = const(0)
_DEBOUNCE_MS = const(30)
_LONG_PRESS_MS = const(600)

MOD_KEYS = const(())
ALWAYS_NEW_KEYS = const(())


class Keys:
    """Turn short and long BOOT-button presses into MicroHydra actions."""

    main_action = "G0"
    secondary_action = "G0"
    aux_action = "G0"

    ext_dir_dict = {"DOWN": "RIGHT"}

    def __init__(self, **kwargs):  # noqa: ARG002
        self.button = Pin(_BUTTON_PIN, Pin.IN, Pin.PULL_UP)
        self.press_start = None
        self.key_state = []

    @staticmethod
    def ext_dir_keys(keylist):
        """Map the single button's downward movement to launcher next."""
        for index, key in enumerate(keylist):
            if key in Keys.ext_dir_dict:
                keylist[index] = Keys.ext_dir_dict[key]
        return keylist

    def get_pressed_keys(self, *, force_fn=False, force_shift=False):  # noqa: ARG002
        """Emit DOWN on a short press and G0 on a long press."""
        if self.button.value() == 0:
            if self.press_start is None:
                self.press_start = time.ticks_ms()
            self.key_state = []
            return self.key_state

        if self.press_start is None:
            self.key_state = []
            return self.key_state

        duration = time.ticks_diff(time.ticks_ms(), self.press_start)
        self.press_start = None
        if duration < _DEBOUNCE_MS:
            self.key_state = []
        elif duration >= _LONG_PRESS_MS:
            self.key_state = ["G0"]
        else:
            self.key_state = ["DOWN"]
        return self.key_state
