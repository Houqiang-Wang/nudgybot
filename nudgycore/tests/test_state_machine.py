"""Tests for Brain state machine."""

import pytest
import time
from nudgy.brain.state_machine import Brain, BrainConfig, State


class TestBrain:
    """Unit tests for the behavioral state machine."""

    def test_initial_state_is_idle(self):
        """Brain starts in IDLE state."""
        brain = Brain()
        assert brain.state.current == State.IDLE
        assert brain.state.face_count == 0

    def test_face_detected_switches_to_tracking(self):
        """One face should trigger TRACKING state."""
        brain = Brain()
        brain.update(face_count=1, primary_face=(0.5, 0.5))
        assert brain.state.current == State.TRACKING
        assert brain.should_track() is True

    def test_multiple_faces_triggers_surprised(self):
        """Multiple faces should trigger SURPRISED state."""
        brain = Brain(BrainConfig(surprised_min_faces=2))
        brain.update(face_count=3, primary_face=(0.5, 0.5))
        assert brain.state.current == State.SURPRISED

    def test_face_lost_switches_to_searching(self):
        """Losing a face during TRACKING should switch to SEARCHING."""
        brain = Brain()
        brain.update(face_count=1, primary_face=(0.5, 0.5))
        assert brain.state.current == State.TRACKING

        brain.update(face_count=0)
        assert brain.state.current == State.SEARCHING
        assert brain.should_scan() is True

    def test_searching_timeout_falls_back_to_idle(self):
        """After search timeout, state should return to IDLE."""
        brain = Brain(BrainConfig(face_lost_timeout=0.01, search_timeout=0.01))
        brain.update(face_count=1, primary_face=(0.5, 0.5))
        brain.update(face_count=0)
        assert brain.state.current == State.SEARCHING

        time.sleep(0.02)
        brain.update(face_count=0)
        assert brain.state.current == State.IDLE

    def test_expression_name_mapping(self):
        """Each state should have a valid expression name."""
        brain = Brain()
        valid = {"idle", "smile", "looking", "surprised", "thinking"}
        brain.update(face_count=0)
        assert brain.expression_name() in valid

        brain.update(face_count=1, primary_face=(0.5, 0.5))
        assert brain.expression_name() == "smile"

        brain.update(face_count=0)
        assert brain.expression_name() == "looking"

        brain.update(face_count=3, primary_face=(0.5, 0.5))
        assert brain.expression_name() == "surprised"

    def test_should_track_requires_face_position(self):
        """should_track() returns False when no face position."""
        brain = Brain()
        brain.update(face_count=1, primary_face=None)
        assert brain.should_track() is False

    def test_voice_events_override_visual(self):
        """Voice events should take priority over visual state."""
        brain = Brain()
        brain.update(face_count=1, primary_face=(0.5, 0.5))
        assert brain.state.current == State.TRACKING

        # Wake word should override
        brain.update(voice_event="wake")
        assert brain.state.current == State.LISTENING
