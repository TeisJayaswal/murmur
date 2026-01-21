"""Tests for the transcriber module."""

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from src.transcriber import (
    Transcriber,
    TranscriptSegment,
    format_timestamp,
    format_transcript,
)


class TestFormatTimestamp:
    """Tests for format_timestamp function."""

    def test_formats_seconds_to_hms(self):
        """Should format seconds to HH:MM:SS."""
        assert format_timestamp(0) == "00:00:00"
        assert format_timestamp(61) == "00:01:01"
        assert format_timestamp(3661) == "01:01:01"

    def test_handles_fractional_seconds(self):
        """Should handle fractional seconds."""
        assert format_timestamp(1.5) == "00:00:01"
        assert format_timestamp(90.7) == "00:01:30"

    def test_handles_large_values(self):
        """Should handle hours-long meetings."""
        assert format_timestamp(7200) == "02:00:00"  # 2 hours
        assert format_timestamp(36000) == "10:00:00"  # 10 hours


class TestTranscriptSegment:
    """Tests for TranscriptSegment dataclass."""

    def test_segment_has_required_fields(self):
        """Segment should have start, end, and text."""
        segment = TranscriptSegment(start=0.0, end=5.0, text="Hello world")

        assert segment.start == 0.0
        assert segment.end == 5.0
        assert segment.text == "Hello world"

    def test_segment_format(self):
        """Segment should format to timestamped string."""
        segment = TranscriptSegment(start=0.0, end=5.0, text="Hello world")

        formatted = segment.format()

        assert formatted == "[00:00:00] Hello world"

    def test_segment_format_with_later_timestamp(self):
        """Should format segment with non-zero start time."""
        segment = TranscriptSegment(start=125.5, end=130.0, text="Meeting point")

        formatted = segment.format()

        assert formatted == "[00:02:05] Meeting point"


class TestFormatTranscript:
    """Tests for format_transcript function."""

    def test_formats_segments_to_string(self):
        """Should join formatted segments with newlines."""
        segments = [
            TranscriptSegment(start=0.0, end=5.0, text="Hello everyone"),
            TranscriptSegment(start=5.0, end=10.0, text="Let's begin"),
        ]

        result = format_transcript(segments)

        assert "[00:00:00] Hello everyone" in result
        assert "[00:00:05] Let's begin" in result

    def test_handles_empty_segments(self):
        """Should handle empty segment list."""
        result = format_transcript([])

        assert result == ""


class TestTranscriber:
    """Tests for Transcriber class."""

    def test_init_with_model_name(self):
        """Should initialize with specified model name."""
        with patch("src.transcriber.WhisperModel") as mock_model:
            transcriber = Transcriber(model_name="small")

            assert transcriber.model_name == "small"

    def test_init_with_default_model(self):
        """Should use 'base' model by default."""
        with patch("src.transcriber.WhisperModel") as mock_model:
            transcriber = Transcriber()

            assert transcriber.model_name == "base"

    def test_transcribe_returns_segments(self):
        """Should return list of TranscriptSegment objects."""
        mock_segments = [
            MagicMock(start=0.0, end=5.0, text=" Hello world"),
            MagicMock(start=5.0, end=10.0, text=" Goodbye world"),
        ]
        mock_info = MagicMock()

        with patch("src.transcriber.WhisperModel") as mock_model_class:
            mock_model = MagicMock()
            mock_model.transcribe.return_value = (mock_segments, mock_info)
            mock_model_class.return_value = mock_model

            transcriber = Transcriber()
            segments = transcriber.transcribe(Path("/fake/audio.m4a"))

            assert len(segments) == 2
            assert isinstance(segments[0], TranscriptSegment)
            assert segments[0].text == "Hello world"  # Stripped
            assert segments[1].text == "Goodbye world"

    def test_transcribe_strips_whitespace(self):
        """Should strip leading/trailing whitespace from text."""
        mock_segments = [
            MagicMock(start=0.0, end=5.0, text="  Messy text  "),
        ]
        mock_info = MagicMock()

        with patch("src.transcriber.WhisperModel") as mock_model_class:
            mock_model = MagicMock()
            mock_model.transcribe.return_value = (mock_segments, mock_info)
            mock_model_class.return_value = mock_model

            transcriber = Transcriber()
            segments = transcriber.transcribe(Path("/fake/audio.m4a"))

            assert segments[0].text == "Messy text"

    def test_transcribe_with_callback(self):
        """Should call progress callback during transcription."""
        mock_segments = [
            MagicMock(start=0.0, end=5.0, text="Text"),
        ]
        mock_info = MagicMock()

        with patch("src.transcriber.WhisperModel") as mock_model_class:
            mock_model = MagicMock()
            mock_model.transcribe.return_value = (mock_segments, mock_info)
            mock_model_class.return_value = mock_model

            callback = MagicMock()
            transcriber = Transcriber()
            transcriber.transcribe(Path("/fake/audio.m4a"), progress_callback=callback)

            # Callback should be called at least once
            assert callback.called

    def test_transcribe_file_saves_to_file(self, sample_audio_file, sample_meeting_folder):
        """Should save transcript to file when output path provided."""
        mock_segments = [
            MagicMock(start=0.0, end=5.0, text=" Hello"),
            MagicMock(start=5.0, end=10.0, text=" World"),
        ]
        mock_info = MagicMock()

        with patch("src.transcriber.WhisperModel") as mock_model_class:
            mock_model = MagicMock()
            mock_model.transcribe.return_value = (mock_segments, mock_info)
            mock_model_class.return_value = mock_model

            transcriber = Transcriber()
            output_path = sample_meeting_folder / "new_transcript.txt"
            result = transcriber.transcribe_file(sample_audio_file, output_path)

            assert output_path.exists()
            content = output_path.read_text()
            assert "[00:00:00] Hello" in content
            assert "[00:00:05] World" in content

    def test_transcribe_file_returns_path(self, sample_audio_file, sample_meeting_folder):
        """Should return the path to saved transcript."""
        mock_segments = [MagicMock(start=0.0, end=5.0, text=" Test")]
        mock_info = MagicMock()

        with patch("src.transcriber.WhisperModel") as mock_model_class:
            mock_model = MagicMock()
            mock_model.transcribe.return_value = (mock_segments, mock_info)
            mock_model_class.return_value = mock_model

            transcriber = Transcriber()
            output_path = sample_meeting_folder / "output.txt"
            result = transcriber.transcribe_file(sample_audio_file, output_path)

            assert result == output_path


class TestTranscriberLazyLoading:
    """Tests for lazy model loading."""

    def test_model_not_loaded_on_init(self):
        """Model should not be loaded during __init__."""
        with patch("src.transcriber.WhisperModel") as mock_model_class:
            transcriber = Transcriber(model_name="base")

            # Model class should not be instantiated yet
            mock_model_class.assert_not_called()

    def test_model_loaded_on_first_transcribe(self):
        """Model should be loaded on first transcription."""
        mock_segments = [MagicMock(start=0.0, end=1.0, text=" Test")]
        mock_info = MagicMock()

        with patch("src.transcriber.WhisperModel") as mock_model_class:
            mock_model = MagicMock()
            mock_model.transcribe.return_value = (mock_segments, mock_info)
            mock_model_class.return_value = mock_model

            transcriber = Transcriber()

            # First call should load model
            transcriber.transcribe(Path("/fake/audio.m4a"))
            assert mock_model_class.call_count == 1

            # Second call should reuse model
            transcriber.transcribe(Path("/fake/audio2.m4a"))
            assert mock_model_class.call_count == 1
