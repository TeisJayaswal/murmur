"""Tests for the config module."""

import json
from pathlib import Path

import pytest

from src.config import (
    Config,
    load_config,
    save_config,
    get_default_config,
    DEFAULT_HOTKEY,
    DEFAULT_WHISPER_MODEL,
    VALID_WHISPER_MODELS,
)


class TestDefaultConfig:
    """Tests for default configuration."""

    def test_get_default_config_returns_config(self):
        """Should return a Config instance with defaults."""
        config = get_default_config()

        assert isinstance(config, Config)
        assert config.hotkey == DEFAULT_HOTKEY
        assert config.whisper_model == DEFAULT_WHISPER_MODEL

    def test_default_hotkey_is_cmd_shift_r(self):
        """Default hotkey should be cmd+shift+r."""
        assert DEFAULT_HOTKEY == "cmd+shift+r"

    def test_default_whisper_model_is_large_v3(self):
        """Default Whisper model should be large-v3."""
        assert DEFAULT_WHISPER_MODEL == "large-v3"

    def test_default_auto_transcribe_is_true(self):
        """Auto-transcribe should be enabled by default."""
        config = get_default_config()
        assert config.auto_transcribe is True

    def test_default_auto_analyze_is_false(self):
        """Auto-analyze should be disabled by default."""
        config = get_default_config()
        assert config.auto_analyze is False


class TestLoadConfig:
    """Tests for load_config function."""

    def test_loads_config_from_file(self, sample_config):
        """Should load configuration from JSON file."""
        config = load_config(sample_config.parent)

        assert config.hotkey == "cmd+shift+r"
        assert config.whisper_model == "base"
        assert config.auto_transcribe is True
        assert config.auto_analyze is False

    def test_returns_defaults_when_file_missing(self, config_dir):
        """Should return defaults when config file doesn't exist."""
        config = load_config(config_dir)

        assert config.hotkey == DEFAULT_HOTKEY
        assert config.whisper_model == DEFAULT_WHISPER_MODEL

    def test_returns_defaults_when_directory_missing(self, temp_dir):
        """Should return defaults when config directory doesn't exist."""
        missing_dir = temp_dir / "nonexistent"
        config = load_config(missing_dir)

        assert config.hotkey == DEFAULT_HOTKEY
        assert config.whisper_model == DEFAULT_WHISPER_MODEL

    def test_handles_partial_config_file(self, config_dir):
        """Should use defaults for missing keys in config file."""
        # Write partial config
        config_file = config_dir / "config.json"
        config_file.write_text(json.dumps({"hotkey": "cmd+shift+m"}))

        config = load_config(config_dir)

        assert config.hotkey == "cmd+shift+m"  # Custom value
        assert config.whisper_model == DEFAULT_WHISPER_MODEL  # Default

    def test_handles_invalid_json(self, config_dir):
        """Should return defaults when config file is invalid JSON."""
        config_file = config_dir / "config.json"
        config_file.write_text("not valid json {{{")

        config = load_config(config_dir)

        assert config.hotkey == DEFAULT_HOTKEY


class TestSaveConfig:
    """Tests for save_config function."""

    def test_saves_config_to_file(self, config_dir):
        """Should save configuration to JSON file."""
        config = Config(
            hotkey="cmd+shift+m",
            whisper_model="small",
            output_dir=str(config_dir / "recordings"),
            auto_transcribe=False,
            auto_analyze=True,
            enable_diarization=True,
            num_speakers=3,
        )

        save_config(config, config_dir)

        # Verify file was created
        config_file = config_dir / "config.json"
        assert config_file.exists()

        # Verify content
        saved = json.loads(config_file.read_text())
        assert saved["hotkey"] == "cmd+shift+m"
        assert saved["whisper_model"] == "small"
        assert saved["auto_transcribe"] is False
        assert saved["auto_analyze"] is True
        assert saved["enable_diarization"] is True
        assert saved["num_speakers"] == 3

    def test_creates_directory_if_missing(self, temp_dir):
        """Should create config directory if it doesn't exist."""
        new_config_dir = temp_dir / ".meetingrecorder"
        config = get_default_config()

        save_config(config, new_config_dir)

        assert new_config_dir.exists()
        assert (new_config_dir / "config.json").exists()

    def test_overwrites_existing_config(self, sample_config):
        """Should overwrite existing config file."""
        new_config = Config(
            hotkey="ctrl+alt+r",
            whisper_model="large",
            output_dir="/new/path",
            auto_transcribe=True,
            auto_analyze=True,
            enable_diarization=False,
            num_speakers=None,
        )

        save_config(new_config, sample_config.parent)

        loaded = load_config(sample_config.parent)
        assert loaded.hotkey == "ctrl+alt+r"
        assert loaded.whisper_model == "large"


class TestConfigClass:
    """Tests for Config dataclass."""

    def test_config_has_all_fields(self):
        """Config should have all required fields."""
        config = Config(
            hotkey="cmd+shift+r",
            whisper_model="base",
            output_dir="~/MeetingRecorder",
            auto_transcribe=True,
            auto_analyze=False,
            enable_diarization=False,
            num_speakers=None,
        )

        assert hasattr(config, "hotkey")
        assert hasattr(config, "whisper_model")
        assert hasattr(config, "output_dir")
        assert hasattr(config, "auto_transcribe")
        assert hasattr(config, "auto_analyze")
        assert hasattr(config, "enable_diarization")
        assert hasattr(config, "num_speakers")

    def test_config_to_dict(self):
        """Config should be convertible to dict."""
        config = Config(
            hotkey="cmd+shift+r",
            whisper_model="base",
            output_dir="~/MeetingRecorder",
            auto_transcribe=True,
            auto_analyze=False,
            enable_diarization=True,
            num_speakers=2,
        )

        d = config.to_dict()

        assert d["hotkey"] == "cmd+shift+r"
        assert d["whisper_model"] == "base"
        assert d["output_dir"] == "~/MeetingRecorder"
        assert d["enable_diarization"] is True
        assert d["num_speakers"] == 2

    def test_config_from_dict(self):
        """Config should be creatable from dict."""
        d = {
            "hotkey": "cmd+alt+m",
            "whisper_model": "medium",
            "output_dir": "/custom/path",
            "auto_transcribe": False,
            "auto_analyze": True,
        }

        config = Config.from_dict(d)

        assert config.hotkey == "cmd+alt+m"
        assert config.whisper_model == "medium"
        assert config.output_dir == "/custom/path"


class TestValidWhisperModels:
    """Tests for Whisper model validation."""

    def test_valid_models_include_expected(self):
        """Should include all standard Whisper model sizes."""
        expected = {"tiny", "base", "small", "medium", "large"}
        assert expected.issubset(VALID_WHISPER_MODELS)

    def test_config_validates_whisper_model(self):
        """Config should validate whisper model on creation."""
        # Valid model should work
        config = Config(
            hotkey="cmd+shift+r",
            whisper_model="small",
            output_dir="~/test",
            auto_transcribe=True,
            auto_analyze=False,
            enable_diarization=False,
            num_speakers=None,
        )
        assert config.whisper_model == "small"

    def test_config_rejects_invalid_whisper_model(self):
        """Config should raise error for invalid model."""
        with pytest.raises(ValueError):
            Config(
                hotkey="cmd+shift+r",
                whisper_model="invalid_model",
                output_dir="~/test",
                auto_transcribe=True,
                auto_analyze=False,
                enable_diarization=False,
                num_speakers=None,
            )
