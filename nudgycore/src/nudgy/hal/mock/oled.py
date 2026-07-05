"""
Mock Display — logs images to console/file for development without hardware.
"""

from __future__ import annotations
from typing import TYPE_CHECKING
from nudgy.hal.base import DisplayInterface

if TYPE_CHECKING:
    from PIL import Image


class MockDisplay(DisplayInterface):
    """Fake display that logs frame info instead of driving real hardware."""

    def __init__(self, width: int = 128, height: int = 64):
        self._width = width
        self._height = height
        self._last_image: Image.Image | None = None
        self._frame_count = 0

    def show(self, image: "Image.Image") -> None:
        self._last_image = image.copy()
        self._frame_count += 1

    def clear(self) -> None:
        self._last_image = None

    @property
    def width(self) -> int:
        return self._width

    @property
    def height(self) -> int:
        return self._height

    @property
    def last_image(self) -> "Image.Image | None":
        return self._last_image

    @property
    def frame_count(self) -> int:
        return self._frame_count
