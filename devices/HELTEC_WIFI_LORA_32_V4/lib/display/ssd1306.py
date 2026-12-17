"""SSD1306 I2C display driver using MicroHydra's shared drawing API."""

import framebuf
from time import sleep_ms

from font.utf8_8x8 import utf8
from lib.display.displaycore import DisplayCore


class _FontReader:
    """Provide the seek/read interface used by DisplayCore in file builds."""

    def __init__(self, data):
        self.data = data
        self.offset = 0

    def seek(self, offset):
        self.offset = offset

    def read(self, size):
        data = self.data[self.offset:self.offset + size]
        self.offset += size
        return data


class SSD1306(DisplayCore):
    """Draw MicroHydra's RGB565 framebuffer on a monochrome SSD1306."""

    def __init__(
            self,
            i2c,
            width,
            height,
            *,
            address=0x3c,
            reset=None,
            use_tiny_buf=False,
            **kwargs):
        """Initialize the I2C OLED and its monochrome transfer buffer."""
        self.i2c = i2c
        self.address = address

        if reset is not None:
            reset.value(1)
            sleep_ms(1)
            reset.value(0)
            sleep_ms(10)
            reset.value(1)
            sleep_ms(10)

        super().__init__(
            width,
            height,
            use_tiny_buf=use_tiny_buf,
            needs_swap=False,
            **kwargs,
        )

        self.utf8_font = _FontReader(utf8)
        self.oled_buffer = bytearray(width * height // 8)
        self.oled_framebuf = framebuf.FrameBuffer(
            self.oled_buffer,
            width,
            height,
            framebuf.MONO_VLSB,
        )
        self._data = bytearray(len(self.oled_buffer) + 1)
        self._data[0] = 0x40

        self._write_commands((
            0xae,       # Display off
            0xd5, 0x80, # Clock
            0xa8, 0x3f, # Multiplex ratio
            0xd3, 0x00, # Display offset
            0x40,       # Start line
            0x8d, 0x14, # Charge pump
            0x20, 0x00, # Horizontal addressing mode
            0xa1,       # Segment remap
            0xc8,       # COM scan direction
            0xda, 0x12, # COM pins
            0x81, 0x7f, # Contrast
            0xd9, 0xf1, # Pre-charge period
            0xdb, 0x40, # VCOM detect
            0xa4,       # Follow RAM contents
            0xa6,       # Normal display
            0xaf,       # Display on
        ))

        self.fill(0)
        self.show()
        self.set_brightness(self.config["brightness"])

    def _write_commands(self, commands):
        """Send a sequence of SSD1306 command bytes."""
        self.i2c.writeto(self.address, b"\x00" + bytes(commands))

    @staticmethod
    def _is_lit(color):
        """Convert an RGB565 pixel to a monochrome OLED pixel."""
        red = ((color >> 11) & 0x1f) * 255 // 31
        green = ((color >> 5) & 0x3f) * 255 // 63
        blue = (color & 0x1f) * 255 // 31
        return (red * 299 + green * 587 + blue * 114) // 1000 >= 128

    def set_brightness(self, brightness):
        """Map MicroHydra's 0-10 brightness setting to OLED contrast."""
        brightness = max(0, min(10, int(brightness)))
        contrast = (brightness * 255) // 10
        self._write_commands((0x81, contrast))

    def show(self):
        """Convert changed rows and transmit the OLED framebuffer."""
        y_min, y_max = self.reset_show_y()
        if y_min >= y_max:
            return

        palette = self.palette.buf
        for y in range(y_min, y_max):
            for x in range(self.width):
                color = self.fbuf.pixel(x, y)
                if self.use_tiny_buf:
                    color_index = color & 0x0f
                    color = palette[color_index * 2] | (palette[color_index * 2 + 1] << 8)
                self.oled_framebuf.pixel(x, y, int(self._is_lit(color)))

        self._data[1:] = self.oled_buffer
        self.i2c.writeto(self.address, self._data)
