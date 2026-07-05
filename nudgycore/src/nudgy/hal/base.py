"""
nudgycore HAL — Hardware Abstraction Layer
Hardware Abstraction Layer (HAL)

All hardware interfaces are defined here as abstract base classes.
Real implementations go in hal/real/, mock implementations in hal/mock/.
"""

from __future__ import annotations
from abc import ABC, abstractmethod
from typing import Optional, Tuple, Callable, TYPE_CHECKING
import numpy as np

if TYPE_CHECKING:
    from PIL import Image


class CameraInterface(ABC):
    """Abstract camera interface."""

    @abstractmethod
    def open(self) -> None:
        """Open the camera device."""
        ...

    @abstractmethod
    def read(self) -> Optional[np.ndarray]:
        """Capture a single frame. Returns BGR numpy array or None."""
        ...

    @abstractmethod
    def close(self) -> None:
        """Release the camera."""
        ...

    @property
    @abstractmethod
    def is_opened(self) -> bool:
        """Whether the camera is currently open."""
        ...


class DisplayInterface(ABC):
    """Abstract display interface (OLED, LCD, etc.)."""

    @abstractmethod
    def show(self, image: "Image.Image") -> None:
        """Display a PIL Image on the screen."""
        ...

    @abstractmethod
    def clear(self) -> None:
        """Clear the display."""
        ...

    @property
    @abstractmethod
    def width(self) -> int:
        """Display width in pixels."""
        ...

    @property
    @abstractmethod
    def height(self) -> int:
        """Display height in pixels."""
        ...


class ServoInterface(ABC):
    """Abstract servo interface for pan/tilt control."""

    @abstractmethod
    def set_angle(self, angle_deg: float) -> None:
        """Set servo angle in degrees."""
        ...

    @abstractmethod
    def get_angle(self) -> float:
        """Get current servo angle in degrees."""
        ...

    @abstractmethod
    def detach(self) -> None:
        """Release the servo (stop sending PWM)."""
        ...


class MicrophoneInterface(ABC):
    """Abstract microphone interface for voice capture."""

    @abstractmethod
    def start(self, callback: Callable[[bytes], None]) -> None:
        """Start capturing audio. Callback receives raw audio chunks."""
        ...

    @abstractmethod
    def stop(self) -> None:
        """Stop capturing audio."""
        ...

    @property
    @abstractmethod
    def is_active(self) -> bool:
        """Whether the microphone is currently capturing."""
        ...


class SpeakerInterface(ABC):
    """Abstract speaker interface for audio output."""

    @abstractmethod
    def play(self, audio_data: bytes, fmt: str = "mp3") -> None:
        """Play audio data (MP3 bytes, WAV bytes, etc.)."""
        ...

    @abstractmethod
    def stop(self) -> None:
        """Stop current playback."""
        ...

    @property
    @abstractmethod
    def is_playing(self) -> bool:
        """Whether audio is currently playing."""
        ...
