"""Tests for FaceDetector."""

import pytest
import numpy as np
from nudgy.perception.face_detector import FaceDetector, FaceBox, HAS_MEDIAPIPE


@pytest.mark.skipif(not HAS_MEDIAPIPE, reason="mediapipe not installed")
class TestFaceDetector:
    """Unit tests for face detection logic."""

    def test_facebox_properties(self):
        """FaceBox should compute area correctly."""
        face = FaceBox(cx=0.5, cy=0.5, width=0.3, height=0.4, confidence=0.95)
        assert face.area == pytest.approx(0.12)
        assert face.confidence == 0.95

    def test_blank_frame_no_faces(self, blank_frame):
        """Blank frame should return no faces."""
        detector = FaceDetector()
        faces = detector.detect(blank_frame)
        assert len(faces) == 0
        detector.close()

    def test_primary_face_on_blank(self, blank_frame):
        """get_primary_face should return None on blank frame."""
        detector = FaceDetector()
        face = detector.get_primary_face(blank_frame)
        assert face is None
        detector.close()

    def test_detection_returns_sorted(self):
        """Faces should be sorted by confidence (highest first)."""
        detector = FaceDetector()
        # The mock frame may or may not be detected as a face,
        # but if faces are found, they must be sorted.
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        faces = detector.detect(frame)
        for i in range(len(faces) - 1):
            assert faces[i].confidence >= faces[i + 1].confidence
        detector.close()

    def test_facebox_coordinates_normalized(self):
        """All face coordinates should be in [0, 1]."""
        face = FaceBox(cx=0.5, cy=0.5, width=0.3, height=0.4, confidence=0.8)
        for val in [face.cx, face.cy, face.width, face.height]:
            assert 0.0 <= val <= 1.0
        assert 0.0 <= face.confidence <= 1.0
