"""
Face Detector — MediaPipe-based face detection.
Pure logic, no ROS or hardware dependencies. Testable on Windows.
"""

from dataclasses import dataclass
from typing import List, Optional
import numpy as np

try:
    import mediapipe as mp
    HAS_MEDIAPIPE = True
except ImportError:
    HAS_MEDIAPIPE = False
    mp = None


@dataclass
class FaceBox:
    """Normalized face bounding box. All coordinates are [0, 1]."""
    cx: float      # Center x
    cy: float      # Center y
    width: float   # Box width
    height: float  # Box height
    confidence: float

    @property
    def area(self) -> float:
        return self.width * self.height


class FaceDetector:
    """
    MediaPipe face detector wrapper.

    Uses model_selection=0 for close-range faces (<2m).
    Switch to model_selection=1 for distant faces (slower).
    """

    def __init__(
        self,
        min_confidence: float = 0.5,
        model_selection: int = 0,
    ):
        if not HAS_MEDIAPIPE:
            raise ImportError(
                "mediapipe is required. Install with: pip install mediapipe"
            )
        self._min_confidence = min_confidence
        self._detector = mp.solutions.face_detection.FaceDetection(
            model_selection=model_selection,
            min_detection_confidence=min_confidence,
        )

    def detect(self, frame: np.ndarray) -> List[FaceBox]:
        """
        Detect faces in a BGR frame.

        Args:
            frame: BGR image as numpy array (H, W, 3).

        Returns:
            List of FaceBox objects sorted by confidence (highest first).
        """
        rgb = self._to_rgb(frame)
        h, w = frame.shape[:2]
        results = self._detector.process(rgb)

        faces: List[FaceBox] = []
        if results.detections:
            for det in results.detections:
                bbox = det.location_data.relative_bounding_box
                faces.append(FaceBox(
                    cx=bbox.xmin + bbox.width / 2,
                    cy=bbox.ymin + bbox.height / 2,
                    width=bbox.width,
                    height=bbox.height,
                    confidence=det.score[0],
                ))

        # Sort by confidence descending
        faces.sort(key=lambda f: f.confidence, reverse=True)
        return faces

    def get_primary_face(self, frame: np.ndarray) -> Optional[FaceBox]:
        """Return the most confident face, or None."""
        faces = self.detect(frame)
        return faces[0] if faces else None

    @staticmethod
    def _to_rgb(frame: np.ndarray) -> np.ndarray:
        """Convert BGR to RGB."""
        import cv2
        return cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

    def close(self) -> None:
        self._detector.close()
