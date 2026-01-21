"""Shared pytest fixtures for Meeting Recorder tests."""

import os
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

import pytest


@pytest.fixture
def temp_dir():
    """Create a temporary directory for test files."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.fixture
def recordings_dir(temp_dir):
    """Create a temporary recordings directory structure."""
    recordings = temp_dir / "recordings"
    recordings.mkdir()
    return recordings


@pytest.fixture
def sample_meeting_folder(recordings_dir):
    """Create a sample meeting folder with transcript."""
    meeting_name = "2024-01-15-1000"
    meeting_dir = recordings_dir / meeting_name
    meeting_dir.mkdir()

    # Create sample transcript
    transcript = meeting_dir / "transcript.txt"
    transcript.write_text(
        "[00:00:00] Alice: Good morning everyone, let's get started.\n"
        "[00:00:05] Bob: Hi Alice. I have updates on the backend migration.\n"
        "[00:00:12] Alice: Great, please go ahead.\n"
        "[00:00:15] Bob: We're about 80% complete. Should finish by Friday.\n"
        "[00:00:25] Charlie: I can help with testing once it's ready.\n"
        "[00:00:32] Alice: Perfect. Bob, can you document the API changes?\n"
        "[00:00:38] Bob: Sure, I'll have that done by end of day Thursday.\n"
        "[00:00:45] Alice: Charlie, please follow up with finance on the budget.\n"
        "[00:00:52] Charlie: Will do. I'll send an email today.\n"
        "[00:01:00] Alice: Great, let's reconvene Thursday for the design review.\n"
    )

    return meeting_dir


@pytest.fixture
def sample_audio_file(sample_meeting_folder):
    """Create a dummy audio file in the meeting folder."""
    audio_file = sample_meeting_folder / "recording.m4a"
    # Write some dummy bytes to simulate an audio file
    audio_file.write_bytes(b"fake audio content for testing")
    return audio_file


@pytest.fixture
def old_meeting_folder(recordings_dir):
    """Create a meeting folder with old files (>7 days)."""
    # Create folder with old date
    old_date = datetime.now() - timedelta(days=10)
    meeting_name = old_date.strftime("%Y-%m-%d-%H%M")
    meeting_dir = recordings_dir / meeting_name
    meeting_dir.mkdir()

    # Create files
    audio_file = meeting_dir / "recording.m4a"
    audio_file.write_bytes(b"old audio content")

    transcript = meeting_dir / "transcript.txt"
    transcript.write_text("Old meeting transcript")

    summary = meeting_dir / "summary.md"
    summary.write_text("# Old Meeting Summary\n\nSome summary content.")

    # Set old modification times
    old_timestamp = old_date.timestamp()
    os.utime(audio_file, (old_timestamp, old_timestamp))
    os.utime(transcript, (old_timestamp, old_timestamp))
    os.utime(summary, (old_timestamp, old_timestamp))

    return meeting_dir


@pytest.fixture
def config_dir(temp_dir):
    """Create a temporary config directory."""
    config = temp_dir / ".meetingrecorder"
    config.mkdir()
    return config


@pytest.fixture
def sample_config(config_dir):
    """Create a sample config file."""
    import json

    config_file = config_dir / "config.json"
    config_data = {
        "hotkey": "cmd+shift+r",
        "whisper_model": "base",
        "output_dir": str(config_dir.parent / "MeetingRecorder"),
        "auto_transcribe": True,
        "auto_analyze": False,
    }
    config_file.write_text(json.dumps(config_data, indent=2))
    return config_file
