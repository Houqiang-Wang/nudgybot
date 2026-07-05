"""
Face Tracker — converts face detections into smooth servo commands.

Uses two PID loops (pan + tilt) to keep the primary face centered.
"""

from dataclasses import dataclass
from typing import Optional

from nudgy.control.pid import PID, PIDConfig
from nudgy.perception.face_detector import FaceBox


@dataclass
class TrackerConfig:
    """Camera FOV and angular limits for the pan/tilt mechanism."""
    fov_h: float = 60.0       # Horizontal field of view (degrees)
    fov_v: float = 45.0       # Vertical field of view (degrees)
    pan: PIDConfig = PIDConfig(kp=0.4, ki=0.01, kd=0.15, output_min=-80.0, output_max=80.0)
    tilt: PIDConfig = PIDConfig(kp=0.35, ki=0.01, kd=0.12, output_min=-60.0, output_max=40.0)


class FaceTracker:
    """
    Tracks a face by driving pan/tilt servos to centre the bounding box.

    Usage:
        tracker = FaceTracker(TrackerConfig())
        ...
        face = detector.get_primary_face(frame)
        pan_deg, tilt_deg = tracker.update(face, dt=0.05)
        servo_pan.write(pan_deg)
        servo_tilt.write(tilt_deg)
    """

    def __init__(self, config: TrackerConfig = TrackerConfig()):
        self.cfg = config
        self._pan = PID(config.pan)
        self._tilt = PID(config.tilt)

    def update(self, face: Optional[FaceBox], dt: float = 0.05) -> tuple[float, float]:
        """Return (pan_deg, tilt_deg). Zeroes servos when no face is seen."""
        if face is None:
            self._pan.reset()
            self._tilt.reset()
            return (0.0, 0.0)

        px_err = (face.cx - 0.5) * self.cfg.fov_h   # +pan = face is to the right
        ty_err = (face.cy - 0.5) * self.cfg.fov_v   # +tilt = face is below centre

        pan_deg = self._pan.update(setpoint=0.0, measurement=px_err, dt=dt)
        tilt_deg = self._tilt.update(setpoint=0.0, measurement=ty_err, dt=dt)
        return (pan_deg, tilt_deg)
