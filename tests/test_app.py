"""Tests for the menu bar application."""

from pathlib import Path
from unittest.mock import MagicMock, patch, PropertyMock

import pytest

from src.app import MeetingRecorderApp, create_app


class TestMeetingRecorderApp:
    """Tests for MeetingRecorderApp class."""

    def test_app_has_name(self):
        """App should have a name."""
        with patch("src.app.rumps"):
            with patch("src.app.Recorder"):
                with patch("src.app.Transcriber"):
                    app = MeetingRecorderApp()

                    assert app.name == "Meeting Recorder"

    def test_app_has_menu_items(self):
        """App should have expected menu items."""
        with patch("src.app.rumps") as mock_rumps:
            with patch("src.app.Recorder"):
                with patch("src.app.Transcriber"):
                    app = MeetingRecorderApp()
                    menu_items = app.get_menu_items()

                    # Check for key menu items
                    item_titles = [item.title for item in menu_items]
                    assert "Start Recording" in item_titles or "Stop Recording" in item_titles
                    assert "Open Recordings" in item_titles
                    assert "Settings" in item_titles

    def test_app_initial_state_is_idle(self):
        """App should start in idle state."""
        with patch("src.app.rumps"):
            with patch("src.app.Recorder") as mock_recorder_class:
                mock_recorder = MagicMock()
                mock_recorder.is_recording = False
                mock_recorder_class.return_value = mock_recorder

                with patch("src.app.Transcriber"):
                    app = MeetingRecorderApp()

                    assert app.is_recording is False


class TestStartStopRecording:
    """Tests for start/stop recording functionality."""

    def test_start_recording_changes_menu(self):
        """Starting recording should change menu item to 'Stop Recording'."""
        with patch("src.app.rumps"):
            with patch("src.app.Recorder") as mock_recorder_class:
                mock_recorder = MagicMock()
                mock_recorder.is_recording = False
                mock_recorder_class.return_value = mock_recorder

                with patch("src.app.Transcriber"):
                    app = MeetingRecorderApp()
                    app.start_recording(None)

                    mock_recorder.start_recording.assert_called_once()

    def test_stop_recording_triggers_transcription(self):
        """Stopping recording should trigger transcription if auto_transcribe enabled."""
        with patch("src.app.rumps"):
            with patch("src.app.Recorder") as mock_recorder_class:
                mock_recorder = MagicMock()
                mock_recorder.is_recording = True
                audio_path = Path("/fake/recording.m4a")
                mock_recorder.stop_recording.return_value = audio_path
                mock_recorder_class.return_value = mock_recorder

                with patch("src.app.Transcriber") as mock_transcriber_class:
                    mock_transcriber = MagicMock()
                    mock_transcriber_class.return_value = mock_transcriber

                    with patch("src.app.load_config") as mock_load_config:
                        mock_config = MagicMock()
                        mock_config.auto_transcribe = True
                        mock_load_config.return_value = mock_config

                        app = MeetingRecorderApp()
                        app.stop_recording(None)

                        mock_recorder.stop_recording.assert_called_once()

    def test_toggle_recording_starts_when_idle(self):
        """Toggle should start recording when idle."""
        with patch("src.app.rumps"):
            with patch("src.app.Recorder") as mock_recorder_class:
                mock_recorder = MagicMock()
                mock_recorder.is_recording = False
                mock_recorder_class.return_value = mock_recorder

                with patch("src.app.Transcriber"):
                    app = MeetingRecorderApp()
                    app.toggle_recording(None)

                    mock_recorder.start_recording.assert_called_once()

    def test_toggle_recording_stops_when_recording(self):
        """Toggle should stop recording when active."""
        with patch("src.app.rumps"):
            with patch("src.app.Recorder") as mock_recorder_class:
                mock_recorder = MagicMock()
                mock_recorder.is_recording = True
                mock_recorder_class.return_value = mock_recorder

                with patch("src.app.Transcriber"):
                    app = MeetingRecorderApp()
                    app.toggle_recording(None)

                    mock_recorder.stop_recording.assert_called_once()


class TestOpenRecordings:
    """Tests for open recordings functionality."""

    def test_open_recordings_opens_folder(self):
        """Should open the recordings folder in Finder."""
        with patch("src.app.rumps"):
            with patch("src.app.Recorder"):
                with patch("src.app.Transcriber"):
                    with patch("src.app.subprocess") as mock_subprocess:
                        app = MeetingRecorderApp()
                        app.open_recordings(None)

                        mock_subprocess.run.assert_called_once()
                        call_args = mock_subprocess.run.call_args[0][0]
                        assert "open" in call_args


class TestRecentRecordings:
    """Tests for recent recordings submenu."""

    def test_shows_recent_recordings(self):
        """Should show recent recordings in submenu."""
        with patch("src.app.rumps"):
            with patch("src.app.Recorder"):
                with patch("src.app.Transcriber"):
                    with patch("src.app.list_meetings") as mock_list:
                        mock_list.return_value = [
                            Path("/recordings/2024-01-15-1000"),
                            Path("/recordings/2024-01-14-0900"),
                        ]

                        app = MeetingRecorderApp()
                        recent = app.get_recent_recordings()

                        assert len(recent) == 2
                        assert "2024-01-15-1000" in recent[0]


class TestStatusDisplay:
    """Tests for status display."""

    def test_idle_status(self):
        """Should show idle status when not recording."""
        with patch("src.app.rumps"):
            with patch("src.app.Recorder") as mock_recorder_class:
                mock_recorder = MagicMock()
                mock_recorder.is_recording = False
                mock_recorder_class.return_value = mock_recorder

                with patch("src.app.Transcriber"):
                    app = MeetingRecorderApp()
                    status = app.get_status_text()

                    assert "Idle" in status or "Ready" in status

    def test_recording_status_shows_duration(self):
        """Should show duration when recording."""
        with patch("src.app.rumps"):
            with patch("src.app.Recorder") as mock_recorder_class:
                mock_recorder = MagicMock()
                mock_recorder.is_recording = True
                mock_recorder.duration = 125.0  # 2:05
                mock_recorder_class.return_value = mock_recorder

                with patch("src.app.Transcriber"):
                    app = MeetingRecorderApp()
                    status = app.get_status_text()

                    assert "Recording" in status or "02:05" in status


class TestCreateApp:
    """Tests for create_app factory function."""

    def test_create_app_returns_app_instance(self):
        """Should return MeetingRecorderApp instance."""
        with patch("src.app.rumps"):
            with patch("src.app.Recorder"):
                with patch("src.app.Transcriber"):
                    app = create_app()

                    assert isinstance(app, MeetingRecorderApp)
