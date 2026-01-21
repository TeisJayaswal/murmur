"""Transcriber module using faster-whisper for local transcription."""

from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Optional

# Import conditionally to allow tests to mock
try:
    from faster_whisper import WhisperModel
except ImportError:
    WhisperModel = None  # type: ignore


@dataclass
class TranscriptSegment:
    """A segment of transcribed text with timestamps."""

    start: float  # Start time in seconds
    end: float  # End time in seconds
    text: str  # Transcribed text

    def format(self) -> str:
        """Format segment as timestamped line.

        Returns:
            String in format: [HH:MM:SS] text
        """
        timestamp = format_timestamp(self.start)
        return f"[{timestamp}] {self.text}"


def format_timestamp(seconds: float) -> str:
    """Format seconds as HH:MM:SS.

    Args:
        seconds: Time in seconds

    Returns:
        Formatted timestamp string
    """
    total_seconds = int(seconds)
    hours = total_seconds // 3600
    minutes = (total_seconds % 3600) // 60
    secs = total_seconds % 60
    return f"{hours:02d}:{minutes:02d}:{secs:02d}"


def format_transcript(segments: list[TranscriptSegment]) -> str:
    """Format list of segments into full transcript text.

    Args:
        segments: List of TranscriptSegment objects

    Returns:
        Formatted transcript string with timestamps
    """
    if not segments:
        return ""
    return "\n".join(segment.format() for segment in segments)


class Transcriber:
    """Whisper-based audio transcription."""

    def __init__(self, model_name: str = "base", device: str = "cpu", compute_type: str = "int8"):
        """Initialize transcriber.

        Args:
            model_name: Whisper model size (tiny, base, small, medium, large)
            device: Compute device (cpu, cuda, auto)
            compute_type: Computation type (int8, float16, float32)
        """
        self.model_name = model_name
        self.device = device
        self.compute_type = compute_type
        self._model: Optional["WhisperModel"] = None

    def _load_model(self) -> "WhisperModel":
        """Lazily load the Whisper model.

        Returns:
            Loaded WhisperModel instance
        """
        if self._model is None:
            self._model = WhisperModel(
                self.model_name,
                device=self.device,
                compute_type=self.compute_type,
            )
        return self._model

    def transcribe(
        self,
        audio_path: Path,
        progress_callback: Optional[Callable[[str], None]] = None,
    ) -> list[TranscriptSegment]:
        """Transcribe audio file to text segments.

        Args:
            audio_path: Path to audio file
            progress_callback: Optional callback for progress updates

        Returns:
            List of TranscriptSegment objects
        """
        model = self._load_model()

        if progress_callback:
            progress_callback("Starting transcription...")

        segments_iter, info = model.transcribe(
            str(audio_path),
            beam_size=5,
            vad_filter=True,
        )

        segments = []
        for segment in segments_iter:
            segments.append(
                TranscriptSegment(
                    start=segment.start,
                    end=segment.end,
                    text=segment.text.strip(),
                )
            )

            if progress_callback:
                progress_callback(f"Transcribed {format_timestamp(segment.end)}")

        if progress_callback:
            progress_callback("Transcription complete")

        return segments

    def transcribe_file(
        self,
        audio_path: Path,
        output_path: Path,
        progress_callback: Optional[Callable[[str], None]] = None,
    ) -> Path:
        """Transcribe audio file and save to text file.

        Args:
            audio_path: Path to audio file
            output_path: Path to save transcript
            progress_callback: Optional callback for progress updates

        Returns:
            Path to saved transcript file
        """
        segments = self.transcribe(audio_path, progress_callback)
        transcript = format_transcript(segments)

        output_path.write_text(transcript, encoding="utf-8")
        return output_path


def transcribe_audio(
    audio_path: Path,
    output_path: Optional[Path] = None,
    model_name: str = "base",
    progress_callback: Optional[Callable[[str], None]] = None,
) -> str:
    """Convenience function to transcribe audio.

    Args:
        audio_path: Path to audio file
        output_path: Optional path to save transcript
        model_name: Whisper model size
        progress_callback: Optional callback for progress updates

    Returns:
        Transcript text
    """
    transcriber = Transcriber(model_name=model_name)
    segments = transcriber.transcribe(audio_path, progress_callback)
    transcript = format_transcript(segments)

    if output_path:
        output_path.write_text(transcript, encoding="utf-8")

    return transcript
