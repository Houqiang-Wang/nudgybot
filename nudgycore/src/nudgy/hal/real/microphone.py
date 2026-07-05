"""
Real Microphone — sounddevice-based audio capture for actual hardware.

Implements the MicrophoneInterface from nudgy.hal.base.
Supports both blocking record() calls and non-blocking streaming via
start() / stop().
"""

from __future__ import annotations

import threading
from typing import Callable

import numpy as np

from nudgy.hal.base import MicrophoneInterface


class RealMicrophone(MicrophoneInterface):
    """
    sounddevice-based microphone capture.

    Hardware dependencies (sounddevice) are imported lazily so the module
    can be imported without a physical mic attached.

    Usage — blocking record:
        mic = RealMicrophone()
        audio: np.ndarray = mic.record(3.0)   # 3 seconds, int16 samples

    Usage — streaming callback:
        mic = RealMicrophone()
        mic.start(lambda chunk: process(chunk))
        time.sleep(10)
        mic.stop()
    """

    def __init__(
        self,
        samplerate: int = 16000,
        channels: int = 1,
        device: int | None = 0,
        blocksize: int = 0,
    ) -> None:
        """
        Args:
            samplerate: Sample rate in Hz (default 16000).
            channels: Number of input channels (default 1, mono).
            device: Input device index, or None for system default.
            blocksize: Frames per callback block (0 = let PortAudio choose).
        """
        self._samplerate = samplerate
        self._channels = channels
        self._device = device
        self._blocksize = blocksize

        self._stream: object | None = None
        self._callback: Callable[[bytes], None] | None = None
        self._lock = threading.Lock()
        self._active = False

    # ── Blocking record ──────────────────────────────────────────────

    def record(self, duration_sec: float) -> np.ndarray:
        """
        Record audio for a fixed duration.

        Args:
            duration_sec: Recording length in seconds.

        Returns:
            numpy.ndarray of dtype int16, shape (n_samples,).
            Mono audio at the configured sample rate.
        """
        import sounddevice as sd

        n_frames = int(duration_sec * self._samplerate)
        recording = sd.rec(
            frames=n_frames,
            samplerate=self._samplerate,
            channels=self._channels,
            dtype="int16",
            device=self._device,
            blocking=False,
        )
        sd.wait()  # Block until recording completes
        # Return as 1-D array (squeeze channels dimension for mono)
        return recording.squeeze()

    # ── Streaming (MicrophoneInterface) ─────────────────────────────

    def start(self, callback: Callable[[bytes], None]) -> None:
        """
        Start streaming audio capture.

        The callback receives raw audio chunks (bytes, int16 little-endian).
        Runs in a background PortAudio thread.

        Args:
            callback: Called with each audio chunk as raw bytes.
        """
        import sounddevice as sd

        with self._lock:
            if self._active:
                raise RuntimeError("Microphone is already capturing.")

            self._callback = callback
            self._stream = sd.InputStream(
                samplerate=self._samplerate,
                channels=self._channels,
                dtype="int16",
                device=self._device,
                blocksize=self._blocksize,
                callback=self._audio_callback,
            )
            self._stream.start()
            self._active = True

    def stop(self) -> None:
        """Stop streaming audio capture."""
        with self._lock:
            if self._stream is not None:
                self._stream.stop()
                self._stream.close()
                self._stream = None
            self._callback = None
            self._active = False

    @property
    def is_active(self) -> bool:
        """Whether the microphone is currently streaming."""
        return self._active

    # ── Internal ────────────────────────────────────────────────────

    def _audio_callback(
        self,
        indata: np.ndarray,
        frames: int,
        time_info: object,
        status: int,
    ) -> None:
        """
        PortAudio callback: convert int16 ndarray → raw bytes and forward.
        """
        if status:
            # Log or ignore xrun / overflow flags
            pass
        if self._callback is not None:
            self._callback(indata.tobytes())

    def __del__(self) -> None:
        """Best-effort cleanup on GC."""
        try:
            self.stop()
        except Exception:
            pass
