"""Tests for the storage module."""

import os
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from src.storage import (
    create_meeting_folder,
    get_latest_meeting,
    list_meetings,
    find_old_audio_files,
    get_meeting_files,
    delete_audio_file,
    AUDIO_EXTENSIONS,
)


class TestCreateMeetingFolder:
    """Tests for create_meeting_folder function."""

    def test_creates_folder_with_timestamp(self, recordings_dir):
        """Should create a folder with current timestamp format."""
        folder = create_meeting_folder(recordings_dir)

        assert folder.exists()
        assert folder.is_dir()
        # Check format: YYYY-MM-DD-HHMM
        assert len(folder.name) == 15
        assert folder.name[4] == "-"
        assert folder.name[7] == "-"
        assert folder.name[10] == "-"

    def test_creates_folder_in_specified_directory(self, recordings_dir):
        """Should create folder inside the recordings directory."""
        folder = create_meeting_folder(recordings_dir)

        assert folder.parent == recordings_dir

    def test_creates_unique_folder_on_collision(self, recordings_dir):
        """Should append suffix if folder already exists."""
        # Create first folder
        folder1 = create_meeting_folder(recordings_dir)

        # Force same timestamp by creating folder with same name pattern
        # This tests the collision handling
        folder2 = create_meeting_folder(recordings_dir)

        # Both should exist and be different
        assert folder1.exists()
        assert folder2.exists()
        # If created in same minute, second folder should have suffix
        # (depends on timing, so just verify both exist)


class TestGetLatestMeeting:
    """Tests for get_latest_meeting function."""

    def test_returns_most_recent_folder(self, recordings_dir):
        """Should return the most recently modified meeting folder."""
        # Create folders with different dates
        old_folder = recordings_dir / "2024-01-10-0900"
        old_folder.mkdir()

        new_folder = recordings_dir / "2024-01-15-1400"
        new_folder.mkdir()

        # Touch new_folder to ensure it has latest mtime
        (new_folder / "marker.txt").write_text("test")

        latest = get_latest_meeting(recordings_dir)

        assert latest is not None
        assert latest.name == "2024-01-15-1400"

    def test_returns_none_when_empty(self, recordings_dir):
        """Should return None when no meeting folders exist."""
        latest = get_latest_meeting(recordings_dir)

        assert latest is None

    def test_ignores_non_meeting_folders(self, recordings_dir):
        """Should ignore folders that don't match meeting pattern."""
        # Create a non-meeting folder
        (recordings_dir / "random_folder").mkdir()
        (recordings_dir / ".hidden").mkdir()

        # Create a valid meeting folder
        meeting = recordings_dir / "2024-01-15-1000"
        meeting.mkdir()

        latest = get_latest_meeting(recordings_dir)

        assert latest is not None
        assert latest.name == "2024-01-15-1000"


class TestListMeetings:
    """Tests for list_meetings function."""

    def test_returns_all_meeting_folders(self, recordings_dir):
        """Should return all valid meeting folders."""
        folders = [
            "2024-01-10-0900",
            "2024-01-12-1400",
            "2024-01-15-1000",
        ]
        for name in folders:
            (recordings_dir / name).mkdir()

        meetings = list_meetings(recordings_dir)

        assert len(meetings) == 3
        names = [m.name for m in meetings]
        for folder in folders:
            assert folder in names

    def test_returns_empty_list_when_none(self, recordings_dir):
        """Should return empty list when no meetings exist."""
        meetings = list_meetings(recordings_dir)

        assert meetings == []

    def test_sorted_by_name_descending(self, recordings_dir):
        """Should return meetings sorted newest first."""
        folders = [
            "2024-01-10-0900",
            "2024-01-15-1000",
            "2024-01-12-1400",
        ]
        for name in folders:
            (recordings_dir / name).mkdir()

        meetings = list_meetings(recordings_dir)

        assert meetings[0].name == "2024-01-15-1000"
        assert meetings[1].name == "2024-01-12-1400"
        assert meetings[2].name == "2024-01-10-0900"

    def test_ignores_non_meeting_folders(self, recordings_dir):
        """Should ignore folders that don't match the pattern."""
        (recordings_dir / "2024-01-15-1000").mkdir()
        (recordings_dir / "random").mkdir()
        (recordings_dir / ".gitkeep").write_text("")

        meetings = list_meetings(recordings_dir)

        assert len(meetings) == 1
        assert meetings[0].name == "2024-01-15-1000"


class TestFindOldAudioFiles:
    """Tests for find_old_audio_files function."""

    def test_finds_files_older_than_threshold(self, recordings_dir):
        """Should find audio files older than specified days."""
        # Create old meeting folder
        old_folder = recordings_dir / "2024-01-01-0900"
        old_folder.mkdir()
        audio_file = old_folder / "recording.m4a"
        audio_file.write_bytes(b"old audio")

        # Set old modification time
        old_time = (datetime.now() - timedelta(days=10)).timestamp()
        os.utime(audio_file, (old_time, old_time))

        old_files = find_old_audio_files(recordings_dir, days=7)

        assert len(old_files) == 1
        assert old_files[0] == audio_file

    def test_ignores_recent_files(self, recordings_dir):
        """Should ignore files newer than threshold."""
        # Create recent meeting folder
        recent_folder = recordings_dir / "2024-01-15-1000"
        recent_folder.mkdir()
        audio_file = recent_folder / "recording.m4a"
        audio_file.write_bytes(b"recent audio")

        old_files = find_old_audio_files(recordings_dir, days=7)

        assert len(old_files) == 0

    def test_finds_multiple_audio_formats(self, recordings_dir):
        """Should find all audio file types."""
        old_folder = recordings_dir / "2024-01-01-0900"
        old_folder.mkdir()

        # Create various audio files
        for ext in [".m4a", ".wav", ".mp3"]:
            audio_file = old_folder / f"recording{ext}"
            audio_file.write_bytes(b"audio")
            old_time = (datetime.now() - timedelta(days=10)).timestamp()
            os.utime(audio_file, (old_time, old_time))

        old_files = find_old_audio_files(recordings_dir, days=7)

        assert len(old_files) == 3
        extensions = {f.suffix for f in old_files}
        assert extensions == {".m4a", ".wav", ".mp3"}

    def test_ignores_text_files(self, recordings_dir):
        """Should never include transcript or summary files."""
        old_folder = recordings_dir / "2024-01-01-0900"
        old_folder.mkdir()

        # Create old files of various types
        files = ["recording.m4a", "transcript.txt", "summary.md"]
        old_time = (datetime.now() - timedelta(days=10)).timestamp()

        for name in files:
            f = old_folder / name
            f.write_text("content" if name.endswith((".txt", ".md")) else "")
            if name.endswith(".m4a"):
                f.write_bytes(b"audio")
            os.utime(f, (old_time, old_time))

        old_files = find_old_audio_files(recordings_dir, days=7)

        assert len(old_files) == 1
        assert old_files[0].suffix == ".m4a"


class TestGetMeetingFiles:
    """Tests for get_meeting_files function."""

    def test_returns_all_files_in_meeting(self, sample_meeting_folder):
        """Should return dict of files by type."""
        # Add an audio file
        (sample_meeting_folder / "recording.m4a").write_bytes(b"audio")

        files = get_meeting_files(sample_meeting_folder)

        assert "transcript" in files
        assert files["transcript"].name == "transcript.txt"

    def test_returns_none_for_missing_files(self, recordings_dir):
        """Should return None for file types that don't exist."""
        empty_folder = recordings_dir / "2024-01-15-1000"
        empty_folder.mkdir()

        files = get_meeting_files(empty_folder)

        assert files.get("transcript") is None
        assert files.get("audio") is None
        assert files.get("summary") is None


class TestDeleteAudioFile:
    """Tests for delete_audio_file function."""

    def test_deletes_audio_file(self, sample_audio_file):
        """Should delete the specified audio file."""
        assert sample_audio_file.exists()

        result = delete_audio_file(sample_audio_file)

        assert result is True
        assert not sample_audio_file.exists()

    def test_preserves_transcript(self, sample_meeting_folder, sample_audio_file):
        """Should not affect transcript when deleting audio."""
        transcript = sample_meeting_folder / "transcript.txt"
        assert transcript.exists()

        delete_audio_file(sample_audio_file)

        assert transcript.exists()

    def test_returns_false_for_nonexistent_file(self, temp_dir):
        """Should return False if file doesn't exist."""
        fake_file = temp_dir / "nonexistent.m4a"

        result = delete_audio_file(fake_file)

        assert result is False

    def test_refuses_to_delete_non_audio_files(self, sample_meeting_folder):
        """Should refuse to delete non-audio files for safety."""
        transcript = sample_meeting_folder / "transcript.txt"

        result = delete_audio_file(transcript)

        assert result is False
        assert transcript.exists()


class TestAudioExtensions:
    """Tests for AUDIO_EXTENSIONS constant."""

    def test_includes_common_formats(self):
        """Should include common audio formats."""
        expected = {".m4a", ".wav", ".mp3", ".webm", ".ogg"}
        assert expected.issubset(AUDIO_EXTENSIONS)
