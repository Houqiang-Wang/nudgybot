"""
Brain — hierarchical state machine for robot head behavior.

States:
    IDLE      — No face, relaxed. Expression: idle blink.
    TRACKING  — Face detected, following. Expression: smile.
    SEARCHING — Face lost, scanning. Expression: looking around.
    SURPRISED — Multiple faces detected. Expression: surprised.
    LISTENING — Voice input active. Expression: neutral+ears.
    THINKING  — Processing LLM request. Expression: thinking.
    SPEAKING  — Outputting TTS response. Expression: dynamic.

Transitions are time-based (timeouts) and event-based (face count changes).
"""

from enum import Enum, auto
from dataclasses import dataclass, field
from typing import Optional
import time


class State(Enum):
    IDLE = auto()
    TRACKING = auto()
    SEARCHING = auto()
    SURPRISED = auto()
    LISTENING = auto()
    THINKING = auto()
    SPEAKING = auto()


@dataclass
class BrainConfig:
    """Timing and threshold configuration."""
    face_lost_timeout: float = 3.0     # Seconds before switching to SEARCHING
    search_timeout: float = 5.0        # Seconds before falling back to IDLE
    surprised_min_faces: int = 2       # Min faces to trigger SURPRISED
    center_tolerance: float = 0.05     # Face position dead zone


@dataclass
class BrainState:
    """Mutable state tracked by the brain."""
    current: State = State.IDLE
    face_count: int = 0
    primary_face_pos: Optional[tuple[float, float]] = None  # (cx, cy) in [0,1]
    face_lost_at: Optional[float] = None
    search_started_at: Optional[float] = None
    # Conversation fields (for AI integration)
    conversation_active: bool = False
    robot_text: str = ""


class Brain:
    """
    Robot head behavior arbiter.

    Decides what the head should do based on perception input.
    Pure logic — no hardware, no ROS. Testable on Windows.
    """

    def __init__(self, config: BrainConfig = BrainConfig()):
        self.cfg = config
        self.state = BrainState()

    def update(
        self,
        face_count: int = 0,
        primary_face: Optional[tuple[float, float]] = None,
        voice_event: Optional[str] = None,
    ) -> BrainState:
        """
        Update the state machine with new sensor data.

        Args:
            face_count: Number of faces detected.
            primary_face: (cx, cy) of the primary face in [0, 1].
            voice_event: 'wake', 'speaking', 'done', or None.

        Returns:
            Updated BrainState.
        """
        now = time.time()
        old_state = self.state.current

        # ── Handle voice events (override visual) ──
        if voice_event == "wake":
            self.state.current = State.LISTENING
            self.state.conversation_active = True
        elif voice_event == "done":
            self.state.current = State.SPEAKING
        elif voice_event == "silence" and self.state.current == State.SPEAKING:
            self.state.current = State.IDLE
            self.state.conversation_active = False

        # ── If in conversation mode, don't override with visual ──
        if self.state.current in (State.LISTENING, State.THINKING, State.SPEAKING):
            self.state.face_count = face_count
            self.state.primary_face_pos = primary_face
            return self.state

        # ── Visual state transitions ──
        if face_count >= self.cfg.surprised_min_faces:
            self.state.current = State.SURPRISED
            self.state.face_lost_at = None
            self.state.search_started_at = None

        elif face_count == 1:
            self.state.current = State.TRACKING
            self.state.face_lost_at = None
            self.state.search_started_at = None

        elif face_count == 0:
            if old_state in (State.TRACKING, State.SURPRISED):
                self.state.face_lost_at = now
                self.state.current = State.SEARCHING
                self.state.search_started_at = now
            elif old_state == State.SEARCHING:
                if self.state.search_started_at:
                    if now - self.state.search_started_at > self.cfg.search_timeout:
                        self.state.current = State.IDLE
            else:
                self.state.current = State.IDLE

        # Update face data
        self.state.face_count = face_count
        self.state.primary_face_pos = primary_face

        return self.state

    def should_track(self) -> bool:
        """Whether the pan/tilt should actively track a face."""
        return (
            self.state.current == State.TRACKING
            and self.state.primary_face_pos is not None
        )

    def should_scan(self) -> bool:
        """Whether the pan/tilt should execute a search pattern."""
        return self.state.current == State.SEARCHING

    def expression_name(self) -> str:
        """Get the expression name for the display."""
        mapping = {
            State.IDLE: "idle",
            State.TRACKING: "smile",
            State.SEARCHING: "looking",
            State.SURPRISED: "surprised",
            State.LISTENING: "idle",      # Could add "listening" expression
            State.THINKING: "thinking",
            State.SPEAKING: "smile",
        }
        return mapping.get(self.state.current, "idle")
