"""
PID Controller — generic proportional-integral-derivative controller.

Used for:
- Smooth servo tracking (face → pan/tilt angles)
- Any control loop that needs damped response.
"""

from dataclasses import dataclass


@dataclass
class PIDConfig:
    """PID tuning parameters."""
    kp: float = 1.0    # Proportional gain
    ki: float = 0.0    # Integral gain
    kd: float = 0.1    # Derivative gain
    output_min: float = -90.0
    output_max: float = 90.0
    integral_max: float = 30.0  # Anti-windup clamp


class PID:
    """
    Discrete PID controller with anti-windup clamping.

    Usage:
        pid = PID(PIDConfig(kp=0.8, ki=0.01, kd=0.2))
        ...
        output = pid.update(setpoint=0.0, measurement=sensor_value, dt=0.05)
    """

    def __init__(self, config: PIDConfig = PIDConfig()):
        self.cfg = config
        self._integral = 0.0
        self._prev_error = 0.0
        self._first = True

    def update(
        self,
        setpoint: float,
        measurement: float,
        dt: float = 0.05,
    ) -> float:
        """
        Compute control output.

        Args:
            setpoint: Desired value.
            measurement: Current measured value.
            dt: Time step in seconds.

        Returns:
            Control output clamped to [output_min, output_max].
        """
        error = setpoint - measurement

        # Proportional
        p = self.cfg.kp * error

        # Integral with anti-windup
        if not self._first:
            self._integral += error * dt
            self._integral = max(
                -self.cfg.integral_max,
                min(self.cfg.integral_max, self._integral)
            )
        i = self.cfg.ki * self._integral

        # Derivative
        d = 0.0
        if not self._first:
            derivative = (error - self._prev_error) / max(dt, 0.001)
            d = self.cfg.kd * derivative

        self._prev_error = error
        self._first = False

        output = p + i + d
        return max(self.cfg.output_min, min(self.cfg.output_max, output))

    def reset(self) -> None:
        """Reset internal state."""
        self._integral = 0.0
        self._prev_error = 0.0
        self._first = True
