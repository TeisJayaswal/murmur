"""Tests for the transcriber module."""

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from src.transcriber import (
    Transcriber,
    TranscriptSegment,
    _is_hallucinated_segment,
    format_timestamp,
    format_transcript,
)


class TestFormatTimestamp:
    """Tests for format_timestamp function."""

    def test_formats_seconds_to_hms(self):
        assert format_timestamp(0) == "00:00:00"
        assert format_timestamp(61) == "00:01:01"
        assert format_timestamp(3661) == "01:01:01"

    def test_handles_fractional_seconds(self):
        assert format_timestamp(1.5) == "00:00:01"
        assert format_timestamp(90.7) == "00:01:30"

    def test_handles_large_values(self):
        assert format_timestamp(7200) == "02:00:00"
        assert format_timestamp(36000) == "10:00:00"


class TestTranscriptSegment:
    """Tests for TranscriptSegment dataclass."""

    def test_segment_has_required_fields(self):
        segment = TranscriptSegment(start=0.0, end=5.0, text="Hello world")
        assert segment.start == 0.0
        assert segment.end == 5.0
        assert segment.text == "Hello world"

    def test_segment_format(self):
        segment = TranscriptSegment(start=0.0, end=5.0, text="Hello world")
        assert segment.format() == "[00:00:00] Hello world"

    def test_segment_format_with_later_timestamp(self):
        segment = TranscriptSegment(start=125.5, end=130.0, text="Meeting point")
        assert segment.format() == "[00:02:05] Meeting point"

    def test_segment_format_with_speaker(self):
        segment = TranscriptSegment(
            start=0.0, end=5.0, text="Hello world", speaker="SPEAKER_0"
        )
        assert segment.format() == "[00:00:00] SPEAKER_0: Hello world"

    def test_segment_format_without_speaker(self):
        segment = TranscriptSegment(start=0.0, end=5.0, text="Hello world", speaker=None)
        assert segment.format() == "[00:00:00] Hello world"


class TestFormatTranscript:
    """Tests for format_transcript function."""

    def test_formats_segments_to_string(self):
        segments = [
            TranscriptSegment(start=0.0, end=5.0, text="Hello everyone"),
            TranscriptSegment(start=5.0, end=10.0, text="Let's begin"),
        ]
        result = format_transcript(segments)
        assert "[00:00:00] Hello everyone" in result
        assert "[00:00:05] Let's begin" in result

    def test_handles_empty_segments(self):
        assert format_transcript([]) == ""


class TestHallucinationFilter:
    """Tests for _is_hallucinated_segment heuristic."""

    def test_empty_is_hallucination(self):
        assert _is_hallucinated_segment("")
        assert _is_hallucinated_segment("   ")

    def test_pure_punctuation_is_hallucination(self):
        assert _is_hallucinated_segment(".")
        assert _is_hallucinated_segment("...")
        assert _is_hallucinated_segment("!")
        assert _is_hallucinated_segment(". .")

    def test_real_speech_is_kept(self):
        assert not _is_hallucinated_segment("Yeah.")
        assert not _is_hallucinated_segment("Sure.")
        assert not _is_hallucinated_segment("Thank you.")  # could be real
        assert not _is_hallucinated_segment("Hello world")


class TestTranscriber:
    """Tests for Transcriber class. mlx_whisper is mocked in all cases."""

    def _mock_mlx(self, segments):
        """Return a MagicMock that emulates mlx_whisper.transcribe's return dict."""
        return {"segments": segments, "text": " ".join(s["text"] for s in segments), "language": "en"}

    def test_init_with_model_name(self):
        transcriber = Transcriber(model_name="small")
        assert transcriber.model_name == "small"

    def test_init_with_default_model(self):
        transcriber = Transcriber()
        assert transcriber.model_name == "large-v3"

    def test_repo_maps_known_models(self):
        assert Transcriber(model_name="large-v3")._repo() == "mlx-community/whisper-large-v3-mlx"
        assert Transcriber(model_name="base")._repo() == "mlx-community/whisper-base-mlx"

    def test_transcribe_returns_segments(self):
        mlx_return = self._mock_mlx([
            {"start": 0.0, "end": 5.0, "text": " Hello world"},
            {"start": 5.0, "end": 10.0, "text": " Goodbye world"},
        ])
        with patch("src.transcriber._preprocess_audio", return_value=Path("/tmp/mono.wav")), \
             patch("src.transcriber.Path.unlink"), \
             patch("src.transcriber.mlx_whisper") as mock_mlx:
            mock_mlx.transcribe.return_value = mlx_return

            segments = Transcriber().transcribe(Path("/fake/audio.m4a"))

        assert len(segments) == 2
        assert isinstance(segments[0], TranscriptSegment)
        assert segments[0].text == "Hello world"
        assert segments[1].text == "Goodbye world"

    def test_transcribe_strips_whitespace(self):
        mlx_return = self._mock_mlx([
            {"start": 0.0, "end": 5.0, "text": "  Messy text  "},
        ])
        with patch("src.transcriber._preprocess_audio", return_value=Path("/tmp/mono.wav")), \
             patch("src.transcriber.Path.unlink"), \
             patch("src.transcriber.mlx_whisper") as mock_mlx:
            mock_mlx.transcribe.return_value = mlx_return
            segments = Transcriber().transcribe(Path("/fake/audio.m4a"))
        assert segments[0].text == "Messy text"

    def test_transcribe_filters_hallucinations(self):
        mlx_return = self._mock_mlx([
            {"start": 0.0, "end": 5.0, "text": " Real speech"},
            {"start": 5.0, "end": 6.0, "text": " ."},
            {"start": 6.0, "end": 8.0, "text": "   "},
            {"start": 8.0, "end": 10.0, "text": " More speech"},
        ])
        with patch("src.transcriber._preprocess_audio", return_value=Path("/tmp/mono.wav")), \
             patch("src.transcriber.Path.unlink"), \
             patch("src.transcriber.mlx_whisper") as mock_mlx:
            mock_mlx.transcribe.return_value = mlx_return
            segments = Transcriber().transcribe(Path("/fake/audio.m4a"))
        assert len(segments) == 2
        assert segments[0].text == "Real speech"
        assert segments[1].text == "More speech"

    def test_transcribe_with_callback(self):
        mlx_return = self._mock_mlx([
            {"start": 0.0, "end": 5.0, "text": "Text"},
        ])
        with patch("src.transcriber._preprocess_audio", return_value=Path("/tmp/mono.wav")), \
             patch("src.transcriber.Path.unlink"), \
             patch("src.transcriber.mlx_whisper") as mock_mlx:
            mock_mlx.transcribe.return_value = mlx_return
            callback = MagicMock()
            Transcriber().transcribe(Path("/fake/audio.m4a"), progress_callback=callback)
        assert callback.called

    def test_transcribe_calls_preprocess_and_cleans_up(self):
        """Verify mono preprocessing runs and temp file is cleaned up."""
        mlx_return = self._mock_mlx([
            {"start": 0.0, "end": 5.0, "text": "Text"},
        ])
        mono = MagicMock(spec=Path)
        with patch("src.transcriber._preprocess_audio", return_value=mono) as mock_prep, \
             patch("src.transcriber.mlx_whisper") as mock_mlx:
            mock_mlx.transcribe.return_value = mlx_return
            Transcriber().transcribe(Path("/fake/audio.m4a"))

        mock_prep.assert_called_once()
        mono.unlink.assert_called_once_with(missing_ok=True)

    def test_transcribe_uses_english_and_disables_conditioning(self):
        """Verify anti-hallucination defaults are passed to mlx_whisper."""
        mlx_return = self._mock_mlx([
            {"start": 0.0, "end": 5.0, "text": "hi"},
        ])
        with patch("src.transcriber._preprocess_audio", return_value=Path("/tmp/mono.wav")), \
             patch("src.transcriber.Path.unlink"), \
             patch("src.transcriber.mlx_whisper") as mock_mlx:
            mock_mlx.transcribe.return_value = mlx_return
            Transcriber().transcribe(Path("/fake/audio.m4a"))

        _, kwargs = mock_mlx.transcribe.call_args
        assert kwargs["language"] == "en"
        assert kwargs["condition_on_previous_text"] is False

    def test_transcribe_file_saves_to_file(self, sample_audio_file, sample_meeting_folder):
        mlx_return = self._mock_mlx([
            {"start": 0.0, "end": 5.0, "text": " Hello"},
            {"start": 5.0, "end": 10.0, "text": " World"},
        ])
        with patch("src.transcriber._preprocess_audio", return_value=Path("/tmp/mono.wav")), \
             patch("src.transcriber.Path.unlink"), \
             patch("src.transcriber.mlx_whisper") as mock_mlx:
            mock_mlx.transcribe.return_value = mlx_return

            output_path = sample_meeting_folder / "new_transcript.txt"
            Transcriber().transcribe_file(sample_audio_file, output_path)

        assert output_path.exists()
        content = output_path.read_text()
        assert "[00:00:00] Hello" in content
        assert "[00:00:05] World" in content

    def test_transcribe_file_returns_path(self, sample_audio_file, sample_meeting_folder):
        mlx_return = self._mock_mlx([
            {"start": 0.0, "end": 5.0, "text": " Test"},
        ])
        with patch("src.transcriber._preprocess_audio", return_value=Path("/tmp/mono.wav")), \
             patch("src.transcriber.Path.unlink"), \
             patch("src.transcriber.mlx_whisper") as mock_mlx:
            mock_mlx.transcribe.return_value = mlx_return

            output_path = sample_meeting_folder / "output.txt"
            result = Transcriber().transcribe_file(sample_audio_file, output_path)

        assert result == output_path

    def test_raises_if_mlx_whisper_not_installed(self):
        with patch("src.transcriber.mlx_whisper", None):
            with pytest.raises(RuntimeError, match="mlx-whisper is not installed"):
                Transcriber().transcribe(Path("/fake/audio.m4a"))
