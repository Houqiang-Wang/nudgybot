"""
Mock Camera — returns synthetic test frames for development without hardware.
"""

import time
import numpy as np
from nudgy.hal.base import CameraInterface


class MockCamera(CameraInterface):
    """Generates synthetic video frames (color bars + moving circle)."""

    def __init__(self, width: int = 640, height: int = 480, fps: int = 30):
        self._width = width
        self._height = height
        self._fps = fps
        self._opened = False
        self._frame_count = 0

    def open(self) -> None:
        self._opened = True

    def read(self) -> np.ndarray | None:
        if not self._opened:
            return None
        self._frame_count += 1
        return self._generate_frame()

    def _generate_frame(self) -> np.ndarray:
        """Generate a synthetic test frame with color bars and moving circle."""
        frame = np.zeros((self._height, self._width, 3), dtype=np.uint8)

        # Color bars across the top
        bar_w = self._width // 4
        colors = [
            (255, 0, 0),    # Blue (BGR)
            (0, 255, 0),    # Green
            (0, 0, 255),    # Red
            (255, 255, 0),  # Cyan
        ]
        for i, color in enumerate(colors):
            x_start = i * bar_w
            x_end = (i + 1) * bar_w
            frame[0:40, x_start:x_end] = color

        # Moving circle (simulates a "face" for tracking tests)
        t = self._frame_count / self._fps
        cx = int(self._width / 2 + 100 * np.sin(t * 0.5))
        cy = int(self._height / 2 + 60 * np.cos(t * 0.3))
        radius = 50
        cv2 = __import__("cv2")
        cv2.circle(frame, (cx, cy), radius, (200, 200, 200), -1)
        cv2.circle(frame, (cx, cy), radius, (255, 255, 255), 2)

        return frame

    def close(self) -> None:
        self._opened = False

    @property
    def is_opened(self) -> bool:
        return self._opened
