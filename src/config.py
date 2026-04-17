"""Configuration module for Meeting Recorder."""

import json
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any, Optional

# Default values
DEFAULT_HOTKEY = "cmd+shift+r"
DEFAULT_WHISPER_MODEL = "large-v3"
DEFAULT_OUTPUT_DIR = "~/MeetingRecorder"

# Valid Whisper model sizes
VALID_WHISPER_MODELS = {"tiny", "base", "small", "medium", "large", "large-v2", "large-v3"}

# Config file name
CONFIG_FILE_NAME = "config.json"


@dataclass
class Config:
    """Configuration settings for Meeting Recorder."""

    hotkey: str
    whisper_model: str
    output_dir: str
    auto_transcribe: bool
    auto_analyze: bool
    enable_diarization: bool  # Whether to identify speakers in transcripts
    num_speakers: Optional[int]  # Number of speakers (None for auto-detect)

    def __post_init__(self):
        """Validate configuration after initialization."""
        if self.whisper_model not in VALID_WHISPER_MODELS:
            raise ValueError(
                f"Invalid whisper model: {self.whisper_model}. "
                f"Valid options: {', '.join(sorted(VALID_WHISPER_MODELS))}"
            )

    def to_dict(self) -> dict[str, Any]:
        """Convert config to dictionary.

        Returns:
            Dictionary representation of the config
        """
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Config":
        """Create Config from dictionary.

        Args:
            data: Dictionary with config values

        Returns:
            Config instance
        """
        return cls(
            hotkey=data.get("hotkey", DEFAULT_HOTKEY),
            whisper_model=data.get("whisper_model", DEFAULT_WHISPER_MODEL),
            output_dir=data.get("output_dir", DEFAULT_OUTPUT_DIR),
            auto_transcribe=data.get("auto_transcribe", True),
            auto_analyze=data.get("auto_analyze", False),
            enable_diarization=data.get("enable_diarization", False),
            num_speakers=data.get("num_speakers", None),
        )


def get_default_config() -> Config:
    """Get configuration with default values.

    Returns:
        Config instance with default settings
    """
    return Config(
        hotkey=DEFAULT_HOTKEY,
        whisper_model=DEFAULT_WHISPER_MODEL,
        output_dir=DEFAULT_OUTPUT_DIR,
        auto_transcribe=True,
        auto_analyze=False,
        enable_diarization=False,
        num_speakers=None,
    )


def load_config(config_dir: Path) -> Config:
    """Load configuration from file.

    Args:
        config_dir: Directory containing config.json

    Returns:
        Config instance (defaults if file missing or invalid)
    """
    config_file = config_dir / CONFIG_FILE_NAME

    if not config_file.exists():
        return get_default_config()

    try:
        data = json.loads(config_file.read_text(encoding="utf-8"))
        return Config.from_dict(data)
    except (json.JSONDecodeError, ValueError):
        return get_default_config()


def save_config(config: Config, config_dir: Path) -> None:
    """Save configuration to file.

    Args:
        config: Config instance to save
        config_dir: Directory to save config.json in
    """
    config_dir.mkdir(parents=True, exist_ok=True)
    config_file = config_dir / CONFIG_FILE_NAME

    config_file.write_text(
        json.dumps(config.to_dict(), indent=2),
        encoding="utf-8",
    )


def get_config_dir() -> Path:
    """Get the default config directory path.

    Returns:
        Path to ~/.meetingrecorder/
    """
    return Path.home() / ".meetingrecorder"
