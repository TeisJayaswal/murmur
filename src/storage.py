"""Storage module for managing meeting recordings and files."""

import os
import re
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional

# Audio file extensions to manage
AUDIO_EXTENSIONS = {".m4a", ".wav", ".mp3", ".webm", ".ogg", ".aac", ".flac"}

# Pattern for meeting folder names: YYYY-MM-DD-HHMM
MEETING_FOLDER_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}-\d{4}$")


def create_meeting_folder(recordings_dir: Path) -> Path:
    """Create a new meeting folder with timestamp name.

    Args:
        recordings_dir: Base directory for recordings

    Returns:
        Path to the created meeting folder
    """
    timestamp = datetime.now().strftime("%Y-%m-%d-%H%M")
    folder = recordings_dir / timestamp

    # Handle collision by adding suffix
    if folder.exists():
        suffix = 1
        while (recordings_dir / f"{timestamp}-{suffix}").exists():
            suffix += 1
        folder = recordings_dir / f"{timestamp}-{suffix}"

    folder.mkdir(parents=True, exist_ok=True)
    return folder


def get_latest_meeting(recordings_dir: Path) -> Optional[Path]:
    """Get the most recently modified meeting folder.

    Args:
        recordings_dir: Base directory for recordings

    Returns:
        Path to the latest meeting folder, or None if no meetings exist
    """
    meetings = list_meetings(recordings_dir)
    if not meetings:
        return None

    # Sort by modification time, most recent first
    meetings.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    return meetings[0]


def list_meetings(recordings_dir: Path) -> list[Path]:
    """List all meeting folders sorted by name (newest first).

    Args:
        recordings_dir: Base directory for recordings

    Returns:
        List of meeting folder paths, sorted by name descending
    """
    if not recordings_dir.exists():
        return []

    meetings = []
    for item in recordings_dir.iterdir():
        if item.is_dir() and MEETING_FOLDER_PATTERN.match(item.name):
            meetings.append(item)

    # Sort by name descending (newest date first)
    meetings.sort(key=lambda p: p.name, reverse=True)
    return meetings


def find_old_audio_files(recordings_dir: Path, days: int = 7) -> list[Path]:
    """Find audio files older than specified number of days.

    Args:
        recordings_dir: Base directory for recordings
        days: Age threshold in days (default: 7)

    Returns:
        List of audio file paths that are older than threshold
    """
    threshold = datetime.now() - timedelta(days=days)
    threshold_timestamp = threshold.timestamp()

    old_files = []

    for meeting in list_meetings(recordings_dir):
        for item in meeting.iterdir():
            if item.is_file() and item.suffix.lower() in AUDIO_EXTENSIONS:
                if item.stat().st_mtime < threshold_timestamp:
                    old_files.append(item)

    return old_files


def get_meeting_files(meeting_folder: Path) -> dict[str, Optional[Path]]:
    """Get all files in a meeting folder organized by type.

    Args:
        meeting_folder: Path to a meeting folder

    Returns:
        Dictionary with keys: 'transcript', 'audio', 'summary'
        Values are file paths or None if not found
    """
    result: dict[str, Optional[Path]] = {
        "transcript": None,
        "audio": None,
        "summary": None,
    }

    if not meeting_folder.exists():
        return result

    for item in meeting_folder.iterdir():
        if not item.is_file():
            continue

        if item.name == "transcript.txt":
            result["transcript"] = item
        elif item.name == "summary.md":
            result["summary"] = item
        elif item.suffix.lower() in AUDIO_EXTENSIONS:
            result["audio"] = item

    return result


def delete_audio_file(file_path: Path) -> bool:
    """Safely delete an audio file.

    Args:
        file_path: Path to the audio file to delete

    Returns:
        True if file was deleted, False otherwise
    """
    # Safety check: only delete audio files
    if file_path.suffix.lower() not in AUDIO_EXTENSIONS:
        return False

    if not file_path.exists():
        return False

    try:
        file_path.unlink()
        return True
    except OSError:
        return False


def get_recordings_dir(base_dir: Optional[Path] = None) -> Path:
    """Get the recordings directory path.

    Args:
        base_dir: Optional base directory. If not provided, uses current directory.

    Returns:
        Path to the recordings directory
    """
    if base_dir is None:
        base_dir = Path.cwd()

    recordings_dir = base_dir / "recordings"
    recordings_dir.mkdir(parents=True, exist_ok=True)
    return recordings_dir


def save_transcript(meeting_folder: Path, transcript: str) -> Path:
    """Save transcript text to a meeting folder.

    Args:
        meeting_folder: Path to the meeting folder
        transcript: Transcript text content

    Returns:
        Path to the saved transcript file
    """
    transcript_path = meeting_folder / "transcript.txt"
    transcript_path.write_text(transcript, encoding="utf-8")
    return transcript_path


def save_summary(meeting_folder: Path, summary: str) -> Path:
    """Save summary markdown to a meeting folder.

    Args:
        meeting_folder: Path to the meeting folder
        summary: Summary markdown content

    Returns:
        Path to the saved summary file
    """
    summary_path = meeting_folder / "summary.md"
    summary_path.write_text(summary, encoding="utf-8")
    return summary_path
