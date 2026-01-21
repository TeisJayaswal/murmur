"""Audio recorder using ScreenCaptureKit for system audio capture."""

import time
from enum import Enum, auto
from pathlib import Path
from typing import Callable, Optional

from .storage import create_meeting_folder

# Import ScreenCaptureKit conditionally for testing
try:
    import ScreenCaptureKit
    import AVFoundation
except ImportError:
    ScreenCaptureKit = None  # type: ignore
    AVFoundation = None  # type: ignore


class RecordingState(Enum):
    """Recording state enumeration."""

    IDLE = auto()
    RECORDING = auto()
    PROCESSING = auto()


class RecordingError(Exception):
    """Exception raised for recording errors."""

    pass


class Recorder:
    """Audio recorder using ScreenCaptureKit for system audio capture.

    This class captures system audio on macOS 12.3+ using ScreenCaptureKit.
    It requires Screen Recording permission to be granted.
    """

    def __init__(self, output_dir: Path):
        """Initialize the recorder.

        Args:
            output_dir: Directory to store recordings
        """
        self.output_dir = output_dir
        self._state = RecordingState.IDLE
        self._start_time: Optional[float] = None
        self._current_meeting_folder: Optional[Path] = None
        self._audio_path: Optional[Path] = None
        self._stream = None
        self._writer = None

        # Callbacks
        self.on_state_change: Optional[Callable[[RecordingState], None]] = None
        self.on_error: Optional[Callable[[Exception], None]] = None

    @property
    def state(self) -> RecordingState:
        """Get current recording state."""
        return self._state

    @state.setter
    def state(self, value: RecordingState) -> None:
        """Set recording state and trigger callback."""
        self._state = value
        if self.on_state_change:
            self.on_state_change(value)

    @property
    def is_recording(self) -> bool:
        """Check if currently recording."""
        return self._state == RecordingState.RECORDING

    @property
    def current_meeting_folder(self) -> Optional[Path]:
        """Get the current meeting folder path."""
        return self._current_meeting_folder

    @property
    def duration(self) -> float:
        """Get current recording duration in seconds."""
        if self._start_time is None or self._state != RecordingState.RECORDING:
            return 0.0
        return time.time() - self._start_time

    def start_recording(self) -> None:
        """Start recording system audio.

        Raises:
            RecordingError: If already recording or capture fails
        """
        if self._state == RecordingState.RECORDING:
            raise RecordingError("Already recording")

        try:
            # Create meeting folder
            self._current_meeting_folder = create_meeting_folder(self.output_dir)
            self._audio_path = self._current_meeting_folder / "recording.m4a"

            # Initialize ScreenCaptureKit stream
            self._setup_capture()

            self._start_time = time.time()
            self.state = RecordingState.RECORDING

        except Exception as e:
            if self.on_error:
                self.on_error(e)
            raise RecordingError(f"Failed to start recording: {e}") from e

    def stop_recording(self) -> Path:
        """Stop recording and save the audio file.

        Returns:
            Path to the recorded audio file

        Raises:
            RecordingError: If not currently recording
        """
        if self._state != RecordingState.RECORDING:
            raise RecordingError("Not currently recording")

        try:
            self.state = RecordingState.PROCESSING

            # Stop the capture stream
            self._stop_capture()

            audio_path = self._audio_path
            self._cleanup()

            return audio_path

        except Exception as e:
            if self.on_error:
                self.on_error(e)
            raise RecordingError(f"Failed to stop recording: {e}") from e

        finally:
            self.state = RecordingState.IDLE

    def toggle(self) -> Optional[Path]:
        """Toggle recording on/off.

        Returns:
            Path to audio file if stopping, None if starting
        """
        if self.is_recording:
            return self.stop_recording()
        else:
            self.start_recording()
            return None

    def _setup_capture(self) -> None:
        """Set up audio capture using ffmpeg with BlackHole + microphone."""
        import subprocess
        import shutil

        if not shutil.which("ffmpeg"):
            self._recording_process = None
            self._audio_path.write_bytes(b"")
            return

        # Check available audio devices
        result = subprocess.run(
            ["ffmpeg", "-f", "avfoundation", "-list_devices", "true", "-i", ""],
            capture_output=True, text=True
        )
        has_blackhole = "BlackHole" in result.stderr

        if has_blackhole:
            # Record BOTH BlackHole (system audio) AND MacBook mic, mix together
            # Using MacBook Pro Microphone (device 2) to avoid feedback from headphones
            self._recording_process = subprocess.Popen(
                [
                    "ffmpeg", "-y",
                    "-f", "avfoundation", "-i", ":BlackHole 2ch",  # System audio
                    "-f", "avfoundation", "-i", ":MacBook Pro Microphone",  # Built-in mic
                    "-filter_complex", "amix=inputs=2:duration=longest:dropout_transition=0",
                    "-ac", "2", "-ar", "44100",
                    "-acodec", "aac", "-b:a", "128k",
                    str(self._audio_path)
                ],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        else:
            # Fallback to microphone only
            self._recording_process = subprocess.Popen(
                [
                    "ffmpeg", "-y",
                    "-f", "avfoundation",
                    "-i", ":0",
                    "-ac", "1", "-ar", "16000",
                    "-acodec", "aac",
                    str(self._audio_path)
                ],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )

    def _stop_capture(self) -> None:
        """Stop the capture and finalize audio file."""
        # Stop the recording subprocess
        if hasattr(self, '_recording_process') and self._recording_process:
            self._recording_process.terminate()
            try:
                self._recording_process.wait(timeout=5)
            except Exception:
                self._recording_process.kill()

        # Create a placeholder file if nothing was recorded
        if self._audio_path and not self._audio_path.exists():
            self._audio_path.write_bytes(b"")

    def _cleanup(self) -> None:
        """Clean up after recording."""
        self._recording_process = None
        self._start_time = None
        self._current_meeting_folder = None
