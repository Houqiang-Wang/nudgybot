"""
Real Camera — OpenCV-based camera capture for actual hardware.
"""

import threading
import numpy as np
from nudgy.hal.base import CameraInterface


class RealCamera(CameraInterface):
    """OpenCV camera with configurable resolution/FPS and thread-safe access."""

    def __init__(self, device_index: int = 0, width: int = 640, height: int = 480, fps: int = 30):
        self._device_index = device_index
        self._width = width
        self._height = height
        self._fps = fps
        self._cap = None
        self._lock = threading.Lock()

    # ------------------------------------------------------------------
    # CameraInterface implementation
    # ------------------------------------------------------------------

    def open(self) -> None:
        """Open the camera device and configure resolution / FPS."""
        import cv2
        with self._lock:
            if self._cap is not None:
                return  # already opened
            self._cap = cv2.VideoCapture(self._device_index)
            if not self._cap.isOpened():
                self._cap = None
                raise RuntimeError(
                    f"Failed to open camera device {self._device_index}"
                )
            self._cap.set(cv2.CAP_PROP_FRAME_WIDTH, self._width)
            self._cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self._height)
            self._cap.set(cv2.CAP_PROP_FPS, self._fps)

    def read(self) -> np.ndarray | None:
        """Capture a single frame (CameraInterface). Returns BGR array or None."""
        return self.get_frame()

    def close(self) -> None:
        """Release the camera device."""
        with self._lock:
            if self._cap is not None:
                self._cap.release()
                self._cap = None

    @property
    def is_opened(self) -> bool:
        """Whether the camera is currently open."""
        with self._lock:
            return self._cap is not None and self._cap.isOpened()

    # ------------------------------------------------------------------
    # Convenience
    # ------------------------------------------------------------------

    def get_frame(self) -> np.ndarray | None:
        """Return the latest BGR frame (None on failure or not opened)."""
        with self._lock:
            if self._cap is None or not self._cap.isOpened():
                return None
            ret, frame = self._cap.read()
        if not ret or frame is None:
            return None
        return frame

    def get_resolution(self) -> tuple[int, int]:
        """
        Return the actual capture resolution as (width, height).

        If the camera is opened, reads from the capture device;
        otherwise returns the configured defaults.
        """
        import cv2

        with self._lock:
            if self._cap is not None and self._cap.isOpened():
                w = int(self._cap.get(cv2.CAP_PROP_FRAME_WIDTH))
                h = int(self._cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
                return (w, h)
        return (self._width, self._height)

    def get_fps(self) -> float:
        """
        Return the actual capture FPS.

        If the camera is opened, reads from the capture device;
        otherwise returns the configured default.
        """
        import cv2

        with self._lock:
            if self._cap is not None and self._cap.isOpened():
                return self._cap.get(cv2.CAP_PROP_FPS)
        return float(self._fps)
