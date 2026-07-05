"""Pytest fixtures for nudgy tests."""

import pytest
import numpy as np
from nudgy.hal.mock.camera import MockCamera


@pytest.fixture
def mock_camera() -> MockCamera:
    """Create a mock camera with synthetic test frames."""
    cam = MockCamera(width=640, height=480, fps=30)
    cam.open()
    yield cam
    cam.close()


@pytest.fixture
def mock_display():
    """Create a mock OLED display."""
    from nudgy.hal.mock.oled import MockDisplay
    return MockDisplay(width=128, height=64)


@pytest.fixture
def blank_frame() -> np.ndarray:
    """Create a blank 640x480 BGR frame."""
    return np.zeros((480, 640, 3), dtype=np.uint8)


@pytest.fixture
def sample_frame_with_face() -> np.ndarray:
    """
    Create a synthetic frame with a simple "face" pattern.
    This is a light rectangle on dark background that MediaPipe
    has a reasonable chance of detecting as a face.
    """
    import cv2
    frame = np.zeros((480, 640, 3), dtype=np.uint8)
    # Skin-colored rectangle in the center
    cv2.rectangle(frame, (220, 120), (420, 400), (180, 140, 100), -1)
    # Darker "eyes"
    cv2.circle(frame, (280, 200), 15, (50, 50, 50), -1)
    cv2.circle(frame, (360, 200), 15, (50, 50, 50), -1)
    return frame
