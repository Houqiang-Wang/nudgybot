"""
Real hardware drivers.

All drivers use lazy imports — importing this module will not fail
when hardware dependencies are missing.  Errors are raised only when
calling open() on a driver without the required libraries.
"""

from nudgy.hal.real.oled import ST7789Display
from nudgy.hal.real.camera import RealCamera
from nudgy.hal.real.microphone import RealMicrophone

__all__ = [
    "ST7789Display",
    "RealCamera",
    "RealMicrophone",
]
