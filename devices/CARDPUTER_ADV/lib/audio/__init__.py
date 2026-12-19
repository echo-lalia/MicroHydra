"""MicroHydra audio module for the Cardputer ADV.

The ADV's speaker is driven through an ES8311 codec, which needs to be configured over I2C
(after the I2S clocks have started) before any sound comes out.
"""

from machine import I2C

from .i2ssound import I2SSound


_I2S_SCK = 41
_I2S_WS = 43
_I2S_SD = 42

_ES8311_ADDR = 0x18
_ES8311_SPEAKER_INIT = (
    (0x00, 0x80),
    (0x01, 0xB5),
    (0x02, 0x18),
    (0x0D, 0x01),
    (0x12, 0x00),
    (0x13, 0x10),
    (0x32, 0xBF),
    (0x37, 0x08),
)


class Audio(I2SSound):
    """General wrapper for specific sound module."""

    def __new__(cls, **kwargs):  # noqa: ARG003, D102
        if not hasattr(cls, 'instance'):
            cls.instance = super().__new__(cls)
        return cls.instance

    def __init__(self, buf_size=2048, rate=16000, channels=4):
        """Create the Audio object and configure the ES8311 codec.

        Args: (Passed to driver module)
            buf_size: The buffer size to use
            rate: The sample rate for the audio
            channels: The number of simultaneous audio channels
        """
        super().__init__(
            buf_size=buf_size,
            rate=rate,
            channels=channels,
            sck=_I2S_SCK,
            ws=_I2S_WS,
            sd=_I2S_SD,
            )
        self._init_codec()

    def _init_codec(self):
        """Program the ES8311 for speaker output."""
        i2c = I2C()
        try:
            for reg, val in _ES8311_SPEAKER_INIT:
                i2c.writeto_mem(_ES8311_ADDR, reg, bytes((val,)))
        except OSError as e:
            print(f"ES8311 init failed: {e}")
