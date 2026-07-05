"""
ST7789V2 SPI Display Driver — Real HAL implementation.
For Raspberry Pi 5 with ZJY169S0800TG01 module (240×280 RGB LCD).

Hardware:
  - Chip: ST7789V2
  - Resolution: 240×280 physical (native 240×320, 40 rows cropped)
  - SPI 0: /dev/spidev0.0, mode=3 (CPOL=1, CPHA=1), 16 MHz
  - GPIO (gpiochip4): DC=24, RST=25, BLK=27
  - CS uses hardware CE0 (not manually controlled)
  - Y offset: 20 (40 unused rows split 20 top / 20 bottom)
  - MADCTL: always 0x00 (no register rotation)
  - Software rotation: PIL Image.rotate(90, expand=True)
  - Color: RGB565 (COLMOD=0x05, 16-bit), INVON required

Usage:
    disp = ST7789Display()
    disp.open()
    img = Image.new("RGB", (280, 240), "black")
    # ... draw on img ...
    disp.show(img)
"""

from __future__ import annotations

import time
import numpy as np
from PIL import Image

from nudgy.hal.base import DisplayInterface

# ── ST7789V2 Register Commands ────────────────────────────────────────

_CMD_NOP     = 0x00
_CMD_SWRESET = 0x01
_CMD_SLPIN   = 0x10
_CMD_SLPOUT  = 0x11
_CMD_INVOFF  = 0x20
_CMD_INVON   = 0x21
_CMD_DISPOFF = 0x28
_CMD_DISPON  = 0x29
_CMD_CASET   = 0x2A  # Column address set
_CMD_RASET   = 0x2B  # Row address set
_CMD_RAMWR   = 0x2C  # Memory write
_CMD_MADCTL  = 0x36  # Memory data access control
_CMD_COLMOD  = 0x3A  # Interface pixel format
_CMD_PORCH   = 0xB2  # Porch control
_CMD_GATE    = 0xB7  # Gate control
_CMD_VCOMS   = 0xBB  # VCOMS setting
_CMD_VDV     = 0xC2  # VDV setting
_CMD_VRH     = 0xC3  # VRH setting
_CMD_VD      = 0xC4  # VD setting
_CMD_FRAME   = 0xC6  # Frame rate
_CMD_POWER   = 0xD0  # Power control
_CMD_GAMMA_P = 0xE0  # Positive gamma correction
_CMD_GAMMA_N = 0xE1  # Negative gamma correction

# ── Display geometry ──────────────────────────────────────────────────

_DISPLAY_W = 240
_DISPLAY_H = 280
_CANVAS_W  = 280  # pre-rotation landscape canvas width
_CANVAS_H  = 240  # pre-rotation landscape canvas height

# Y offset: 40 unused rows split equally top/bottom
_Y_OFFSET = 20

# Y range on physical display: y=20 through y=299 (280 rows)
_RASET_START = _Y_OFFSET
_RASET_END   = _Y_OFFSET + _DISPLAY_H - 1  # 299

# SPI chunk size for data transfer
_SPI_CHUNK = 4096


class ST7789Display(DisplayInterface):
    """
    ST7789V2 SPI display driver for ZJY169S0800TG01 module on Raspberry Pi 5.

    All hardware dependencies (spidev, gpiod) are imported lazily so the
    module can be imported without physical hardware attached.
    """

    def __init__(
        self,
        rotation_deg: int = 90,
        y_offset: int = _Y_OFFSET,
        spi_device: int = 0,
        spi_channel: int = 0,
        spi_speed_hz: int = 16_000_000,
        dc_pin: int = 24,
        rst_pin: int = 25,
        bl_pin: int | None = 27,
        width: int = _DISPLAY_W,
        height: int = _DISPLAY_H,
        invert: bool = True,
    ) -> None:
        """
        Args:
            rotation_deg: PIL rotation degrees applied to image before sending.
                          Default 90° rotates 280×240 canvas → 240×280 display.
            y_offset: Row offset on the ST7789 native 320-row space.
            spi_device: SPI bus device index.
            spi_channel: SPI chip-select channel.
            spi_speed_hz: SPI clock speed in Hz.
            dc_pin: Data/Command GPIO pin (BCM numbering).
            rst_pin: Reset GPIO pin (BCM numbering).
            bl_pin: Backlight GPIO pin (BCM numbering), or None.
            width: Physical display width in pixels (after rotation).
            height: Physical display height in pixels (after rotation).
            invert: Whether to send INVON (True for this module).
        """
        self._rotation_deg = rotation_deg
        self._y_offset = y_offset
        self._spi_device = spi_device
        self._spi_channel = spi_channel
        self._spi_speed = spi_speed_hz
        self._dc_pin = dc_pin
        self._rst_pin = rst_pin
        self._bl_pin = bl_pin
        self._width = width
        self._height = height
        self._invert = invert

        # Hardware handles — set in open()
        self._spi: object | None = None
        self._gpio_req: object | None = None
        self._gpio_chip: object | None = None
        self._opened = False

    # ── Public API (DisplayInterface) ─────────────────────────────────

    def open(self) -> None:
        """Initialize SPI bus, GPIO lines, and send ST7789 init sequence."""
        import spidev
        import gpiod
        from gpiod.line import Direction, Value

        # ── GPIO via gpiod v2 chardev API ──
        self._gpio_chip = gpiod.Chip("/dev/gpiochip4")

        gpio_lines: dict[int, object] = {
            self._dc_pin: gpiod.LineSettings(
                direction=Direction.OUTPUT,
                output_value=Value.INACTIVE,
            ),
            self._rst_pin: gpiod.LineSettings(
                direction=Direction.OUTPUT,
                output_value=Value.ACTIVE,
            ),
        }
        if self._bl_pin is not None:
            gpio_lines[self._bl_pin] = gpiod.LineSettings(
                direction=Direction.OUTPUT,
                output_value=Value.ACTIVE,
            )

        self._gpio_req = self._gpio_chip.request_lines(
            config=gpio_lines,
            consumer="nudgy",
        )

        # ── Hardware reset ──
        self._hardware_reset()

        # ── SPI bus ──
        self._spi = spidev.SpiDev()
        self._spi.open(self._spi_device, self._spi_channel)
        self._spi.max_speed_hz = self._spi_speed
        self._spi.mode = 3  # CPOL=1, CPHA=1

        # ── ST7789V2 init sequence ──
        self._init_display()
        self._opened = True

    def show(self, image: Image.Image) -> None:
        """
        Display a PIL Image on the LCD.

        The image is resized to the canvas size (280×240 landscape),
        software-rotated 90°, converted to RGB565, and transferred via SPI.
        """
        if not self._opened:
            raise RuntimeError("Display not opened. Call open() first.")

        # Resize to canvas
        if image.size != (_CANVAS_W, _CANVAS_H):
            image = image.resize((_CANVAS_W, _CANVAS_H), Image.LANCZOS)

        # Software rotation: landscape 280×240 → portrait 240×280
        if self._rotation_deg != 0:
            image = image.rotate(self._rotation_deg, expand=True)

        # Ensure RGB mode
        if image.mode != "RGB":
            image = image.convert("RGB")

        # Convert to RGB565 and send
        pixels = self._image_to_rgb565(image)
        self._set_window(0, 0, self._width - 1, self._height - 1)
        self._write_data(pixels)

    def clear(self) -> None:
        """Fill the display with black."""
        img = Image.new("RGB", (_CANVAS_W, _CANVAS_H), "black")
        self.show(img)

    def close(self) -> None:
        """Send display-off / sleep-in, then release SPI and GPIO."""
        from gpiod.line import Value

        if self._spi is not None:
            try:
                self._write_command(_CMD_DISPOFF)
                self._write_command(_CMD_SLPIN)
            except Exception:
                pass
            self._spi.close()
            self._spi = None

        if self._bl_pin is not None and self._gpio_req is not None:
            try:
                self._gpio_req.set_value(self._bl_pin, Value.INACTIVE)
            except Exception:
                pass

        self._gpio_req = None
        self._gpio_chip = None
        self._opened = False

    # ── Properties ───────────────────────────────────────────────────

    @property
    def width(self) -> int:
        return self._width

    @property
    def height(self) -> int:
        return self._height

    @property
    def is_opened(self) -> bool:
        return self._opened

    # ── Private: GPIO helpers ───────────────────────────────────────

    def _gpio_write(self, pin: int, value: int) -> None:
        """Set a GPIO line value (0 or 1)."""
        from gpiod.line import Value

        if self._gpio_req is None:
            return
        self._gpio_req.set_value(pin, Value.ACTIVE if value else Value.INACTIVE)

    # ── Private: Hardware reset ─────────────────────────────────────

    def _hardware_reset(self) -> None:
        """Pulse RST low for 10 ms, then wait 150 ms for the controller."""
        from gpiod.line import Value

        self._gpio_req.set_value(self._rst_pin, Value.INACTIVE)
        time.sleep(0.01)
        self._gpio_req.set_value(self._rst_pin, Value.ACTIVE)
        time.sleep(0.15)

    # ── Private: SPI I/O ────────────────────────────────────────────

    def _write_command(self, cmd: int) -> None:
        """Send a command byte (DC=0)."""
        self._gpio_write(self._dc_pin, 0)
        self._spi.xfer2([cmd])

    def _write_data(self, data: bytes | list[int]) -> None:
        """Send data bytes (DC=1), chunked to avoid SPI buffer overflow."""
        self._gpio_write(self._dc_pin, 1)
        if isinstance(data, list):
            data = bytes(data)
        for i in range(0, len(data), _SPI_CHUNK):
            chunk = data[i : i + _SPI_CHUNK]
            self._spi.xfer2(list(chunk))

    # ── Private: Window / addressing ─────────────────────────────────

    def _set_window(self, x0: int, y0: int, x1: int, y1: int) -> None:
        """
        Set the column/row address window for subsequent RAM writes.

        X coordinates: 0..239 (no offset — physical columns).
        Y coordinates: 0..279 mapped to physical rows _Y_OFFSET.._Y_OFFSET+279.
        """
        xs = x0
        xe = x1
        ys = y0 + self._y_offset
        ye = y1 + self._y_offset

        self._write_command(_CMD_CASET)
        self._write_data([xs >> 8, xs & 0xFF, xe >> 8, xe & 0xFF])

        self._write_command(_CMD_RASET)
        self._write_data([ys >> 8, ys & 0xFF, ye >> 8, ye & 0xFF])

        self._write_command(_CMD_RAMWR)

    # ── Private: RGB565 conversion ──────────────────────────────────

    @staticmethod
    def _image_to_rgb565(image: Image.Image) -> bytes:
        """
        Convert a PIL RGB Image to RGB565 big-endian bytes.

        Uses numpy vectorized operations for performance:
            R: 5 bits (MSB)
            G: 6 bits
            B: 5 bits (LSB)
        """
        arr = np.array(image, dtype=np.uint16)
        r = (arr[:, :, 0] >> 3) & 0x1F
        g = (arr[:, :, 1] >> 2) & 0x3F
        b = (arr[:, :, 2] >> 3) & 0x1F
        rgb565 = (r << 11) | (g << 5) | b
        return rgb565.astype(">u2").tobytes()

    # ── Private: Verified init sequence ─────────────────────────────

    def _init_display(self) -> None:
        """
        Send the verified ST7789V2 initialization command sequence.

        Sequence order is critical — do not reorder without re-verifying
        on hardware.  Each sleep has been validated for the ZJY169S0800TG01
        module.
        """
        # Software reset
        self._write_command(_CMD_SWRESET)   # 0x01
        time.sleep(0.150)

        # Sleep out
        self._write_command(_CMD_SLPOUT)    # 0x11
        time.sleep(0.150)

        # Color mode: 16-bit/pixel RGB565
        self._write_command(_CMD_COLMOD)    # 0x3A
        self._write_data([0x05])

        # Memory access control: no rotation
        self._write_command(_CMD_MADCTL)    # 0x36
        self._write_data([0x00])

        # Porch control
        self._write_command(_CMD_PORCH)     # 0xB2
        self._write_data([0x0C, 0x0C, 0x00, 0x33, 0x33])

        # Gate control
        self._write_command(_CMD_GATE)      # 0xB7
        self._write_data([0x35])

        # VCOMS
        self._write_command(_CMD_VCOMS)     # 0xBB
        self._write_data([0x2B])

        # VDV
        self._write_command(_CMD_VDV)       # 0xC2
        self._write_data([0x01, 0xFF])

        # VRH
        self._write_command(_CMD_VRH)       # 0xC3
        self._write_data([0x11])

        # VD
        self._write_command(_CMD_VD)        # 0xC4
        self._write_data([0x20])

        # Frame rate
        self._write_command(_CMD_FRAME)     # 0xC6
        self._write_data([0x0F])

        # Power control
        self._write_command(_CMD_POWER)     # 0xD0
        self._write_data([0xA4, 0xA1])

        # Positive gamma correction
        self._write_command(_CMD_GAMMA_P)   # 0xE0
        self._write_data([
            0xD0, 0x04, 0x0D, 0x11, 0x13, 0x2B, 0x3F,
            0x54, 0x4C, 0x18, 0x0D, 0x0B, 0x1F, 0x23,
        ])

        # Negative gamma correction
        self._write_command(_CMD_GAMMA_N)   # 0xE1
        self._write_data([
            0xD0, 0x04, 0x0C, 0x11, 0x13, 0x2C, 0x3F,
            0x44, 0x51, 0x2F, 0x1F, 0x1F, 0x20, 0x23,
        ])

        # Inversion on (required for this module)
        if self._invert:
            self._write_command(_CMD_INVON)     # 0x21
        else:
            self._write_command(_CMD_INVOFF)    # 0x20

        # Display on
        self._write_command(_CMD_DISPON)    # 0x29
        time.sleep(0.200)
