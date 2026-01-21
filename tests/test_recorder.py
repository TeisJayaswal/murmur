"""Tests for the recorder module."""

from pathlib import Path
from unittest.mock import MagicMock, patch, PropertyMock

import pytest

from src.recorder import (
    Recorder,
    RecordingState,
    RecordingError,
)


class TestRecordingState:
    """Tests for RecordingState enum."""

    def test_has_expected_states(self):
        """Should have idle, recording, and processing states."""
        assert hasattr(RecordingState, "IDLE")
        assert hasattr(RecordingState, "RECORDING")
        assert hasattr(RecordingState, "PROCESSING")

    def test_states_are_distinct(self):
        """All states should be distinct values."""
        states = [RecordingState.IDLE, RecordingState.RECORDING, RecordingState.PROCESSING]
        assert len(set(states)) == 3


class TestRecorderInit:
    """Tests for Recorder initialization."""

    def test_init_with_output_dir(self, recordings_dir):
        """Should initialize with specified output directory."""
        with patch("src.recorder.ScreenCaptureKit", create=True):
            recorder = Recorder(output_dir=recordings_dir)

            assert recorder.output_dir == recordings_dir

    def test_init_state_is_idle(self, recordings_dir):
        """Should start in IDLE state."""
        with patch("src.recorder.ScreenCaptureKit", create=True):
            recorder = Recorder(output_dir=recordings_dir)

            assert recorder.state == RecordingState.IDLE

    def test_is_recording_false_initially(self, recordings_dir):
        """is_recording should be False initially."""
        with patch("src.recorder.ScreenCaptureKit", create=True):
            recorder = Recorder(output_dir=recordings_dir)

            assert recorder.is_recording is False


class TestRecorderStartStop:
    """Tests for start/stop recording."""

    def test_start_recording_changes_state(self, recordings_dir):
        """Starting recording should change state to RECORDING."""
        with patch("src.recorder.ScreenCaptureKit", create=True) as mock_sck:
            mock_stream = MagicMock()
            mock_sck.SCStream.return_value = mock_stream

            recorder = Recorder(output_dir=recordings_dir)
            recorder.start_recording()

            assert recorder.state == RecordingState.RECORDING
            assert recorder.is_recording is True

    def test_start_recording_creates_meeting_folder(self, recordings_dir):
        """Should create a new meeting folder when starting."""
        with patch("src.recorder.ScreenCaptureKit", create=True) as mock_sck:
            mock_stream = MagicMock()
            mock_sck.SCStream.return_value = mock_stream

            recorder = Recorder(output_dir=recordings_dir)
            recorder.start_recording()

            assert recorder.current_meeting_folder is not None
            assert recorder.current_meeting_folder.exists()
            assert recorder.current_meeting_folder.parent == recordings_dir

    def test_stop_recording_changes_state_to_processing(self, recordings_dir):
        """Stopping should change state to PROCESSING then IDLE."""
        with patch("src.recorder.ScreenCaptureKit", create=True) as mock_sck:
            mock_stream = MagicMock()
            mock_sck.SCStream.return_value = mock_stream

            recorder = Recorder(output_dir=recordings_dir)
            recorder.start_recording()
            audio_path = recorder.stop_recording()

            # Should end in IDLE
            assert recorder.state == RecordingState.IDLE
            assert recorder.is_recording is False

    def test_stop_recording_returns_audio_path(self, recordings_dir):
        """Stopping should return path to recorded audio file."""
        with patch("src.recorder.ScreenCaptureKit", create=True) as mock_sck:
            mock_stream = MagicMock()
            mock_sck.SCStream.return_value = mock_stream

            recorder = Recorder(output_dir=recordings_dir)
            recorder.start_recording()
            audio_path = recorder.stop_recording()

            assert audio_path is not None
            assert audio_path.suffix == ".m4a"

    def test_stop_without_start_raises_error(self, recordings_dir):
        """Stopping without starting should raise error."""
        with patch("src.recorder.ScreenCaptureKit", create=True):
            recorder = Recorder(output_dir=recordings_dir)

            with pytest.raises(RecordingError):
                recorder.stop_recording()

    def test_start_while_recording_raises_error(self, recordings_dir):
        """Starting while already recording should raise error."""
        with patch("src.recorder.ScreenCaptureKit", create=True) as mock_sck:
            mock_stream = MagicMock()
            mock_sck.SCStream.return_value = mock_stream

            recorder = Recorder(output_dir=recordings_dir)
            recorder.start_recording()

            with pytest.raises(RecordingError):
                recorder.start_recording()


class TestRecorderDuration:
    """Tests for recording duration tracking."""

    def test_duration_zero_when_idle(self, recordings_dir):
        """Duration should be 0 when not recording."""
        with patch("src.recorder.ScreenCaptureKit", create=True):
            recorder = Recorder(output_dir=recordings_dir)

            assert recorder.duration == 0.0

    def test_duration_increases_while_recording(self, recordings_dir):
        """Duration should increase while recording."""
        with patch("src.recorder.ScreenCaptureKit", create=True) as mock_sck:
            mock_stream = MagicMock()
            mock_sck.SCStream.return_value = mock_stream

            with patch("src.recorder.time") as mock_time:
                mock_time.time.side_effect = [100.0, 105.0]  # start, check

                recorder = Recorder(output_dir=recordings_dir)
                recorder.start_recording()
                duration = recorder.duration

                assert duration == 5.0


class TestRecorderCallbacks:
    """Tests for recorder callbacks."""

    def test_on_state_change_callback(self, recordings_dir):
        """Should call on_state_change when state changes."""
        with patch("src.recorder.ScreenCaptureKit", create=True) as mock_sck:
            mock_stream = MagicMock()
            mock_sck.SCStream.return_value = mock_stream

            callback = MagicMock()
            recorder = Recorder(output_dir=recordings_dir)
            recorder.on_state_change = callback

            recorder.start_recording()

            callback.assert_called_with(RecordingState.RECORDING)

    def test_on_error_callback(self, recordings_dir):
        """Should call on_error when an error occurs."""
        with patch("src.recorder.subprocess.Popen") as mock_popen:
            # Simulate an error during capture setup
            mock_popen.side_effect = Exception("Test error")

            callback = MagicMock()
            recorder = Recorder(output_dir=recordings_dir)
            recorder.on_error = callback

            with pytest.raises(RecordingError):
                recorder.start_recording()

            callback.assert_called()


class TestRecorderToggle:
    """Tests for toggle functionality."""

    def test_toggle_starts_when_idle(self, recordings_dir):
        """Toggle should start recording when idle."""
        with patch("src.recorder.ScreenCaptureKit", create=True) as mock_sck:
            mock_stream = MagicMock()
            mock_sck.SCStream.return_value = mock_stream

            recorder = Recorder(output_dir=recordings_dir)
            recorder.toggle()

            assert recorder.state == RecordingState.RECORDING

    def test_toggle_stops_when_recording(self, recordings_dir):
        """Toggle should stop recording when recording."""
        with patch("src.recorder.ScreenCaptureKit", create=True) as mock_sck:
            mock_stream = MagicMock()
            mock_sck.SCStream.return_value = mock_stream

            recorder = Recorder(output_dir=recordings_dir)
            recorder.start_recording()
            recorder.toggle()

            assert recorder.state == RecordingState.IDLE


class TestRecordingError:
    """Tests for RecordingError exception."""

    def test_recording_error_is_exception(self):
        """RecordingError should be an Exception subclass."""
        error = RecordingError("Test error")

        assert isinstance(error, Exception)
        assert str(error) == "Test error"
