"""Tests for PID controller."""

import pytest
from nudgy.control.pid import PID, PIDConfig


class TestPID:
    """Unit tests for the PID controller."""

    def test_proportional_only(self):
        """P-only controller: output should be kp * error."""
        pid = PID(PIDConfig(kp=2.0, ki=0.0, kd=0.0))
        output = pid.update(setpoint=10.0, measurement=0.0, dt=0.1)
        assert output == pytest.approx(20.0)

    def test_convergence(self):
        """Controller should drive measurement toward setpoint."""
        pid = PID(PIDConfig(kp=0.8, ki=0.05, kd=0.3))
        measurement = 0.0
        setpoint = 100.0
        for _ in range(300):
            output = pid.update(setpoint, measurement, dt=0.05)
            measurement += output * 0.02  # Simple integrator plant
        assert abs(measurement - setpoint) < 5.0

    def test_output_clamped(self):
        """Output should respect min/max bounds."""
        pid = PID(PIDConfig(kp=100.0, output_min=-30.0, output_max=30.0))
        output = pid.update(setpoint=10.0, measurement=0.0, dt=0.1)
        assert output == 30.0

    def test_reset(self):
        """Reset should clear integral and derivative state."""
        pid = PID(PIDConfig(kp=1.0, ki=1.0, kd=0.0))
        pid.update(setpoint=10.0, measurement=0.0, dt=0.1)
        pid.update(setpoint=10.0, measurement=0.0, dt=0.1)
        pid.reset()
        # After reset, output should be purely proportional (no integral)
        output = pid.update(setpoint=5.0, measurement=0.0, dt=0.1)
        assert output == pytest.approx(5.0)

    def test_zero_dt_handled(self):
        """Zero dt should not cause division by zero."""
        pid = PID(PIDConfig(kp=1.0, kd=0.5))
        output = pid.update(setpoint=1.0, measurement=0.0, dt=0.0)
        # Should not raise, just skip derivative
        assert output is not None

    def test_no_windup(self):
        """Integral term should be clamped (anti-windup)."""
        pid = PID(PIDConfig(kp=0.0, ki=10.0, kd=0.0, integral_max=5.0))
        for _ in range(100):
            output = pid.update(setpoint=100.0, measurement=0.0, dt=0.1)
        assert abs(output) <= pid.cfg.integral_max * pid.cfg.ki + 0.01
