"""Transcriber module using mlx-whisper for Apple Silicon native transcription.

Uses MLX large-v3 by default for maximum quality. Audio is downmixed to mono
before transcription to avoid dead-channel hallucinations. `condition_on_previous_text`
is disabled to prevent Whisper's well-known repetition-loop failure mode on
low-confidence / silent spans.
"""

import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Optional

try:
    import mlx_whisper
except ImportError:
    mlx_whisper = None  # type: ignore

try:
    from .diarizer import Diarizer, SpeakerSegment, get_speaker_at_time
except ImportError:
    Diarizer = None  # type: ignore
    SpeakerSegment = None  # type: ignore
    get_speaker_at_time = None  # type: ignore


# Map friendly model names to mlx-community HF repos.
_MLX_REPO_MAP = {
    "tiny": "mlx-community/whisper-tiny-mlx",
    "base": "mlx-community/whisper-base-mlx",
    "small": "mlx-community/whisper-small-mlx",
    "medium": "mlx-community/whisper-medium-mlx",
    "large": "mlx-community/whisper-large-v3-mlx",
    "large-v2": "mlx-community/whisper-large-v2-mlx",
    "large-v3": "mlx-community/whisper-large-v3-mlx",
}


@dataclass
class TranscriptSegment:
    """A segment of transcribed text with timestamps."""

    start: float
    end: float
    text: str
    speaker: Optional[str] = None

    def format(self) -> str:
        timestamp = format_timestamp(self.start)
        if self.speaker:
            return f"[{timestamp}] {self.speaker}: {self.text}"
        return f"[{timestamp}] {self.text}"


def format_timestamp(seconds: float) -> str:
    total_seconds = int(seconds)
    hours = total_seconds // 3600
    minutes = (total_seconds % 3600) // 60
    secs = total_seconds % 60
    return f"{hours:02d}:{minutes:02d}:{secs:02d}"


def format_transcript(segments: list[TranscriptSegment]) -> str:
    if not segments:
        return ""
    return "\n".join(segment.format() for segment in segments)


def _is_hallucinated_segment(text: str) -> bool:
    """Filter segments that are almost certainly Whisper hallucinations.

    Conservative: only drops text that is empty or pure punctuation. Real
    single-word replies ("Yeah.", "Sure.") are kept because dropping them
    would lose conversational content.
    """
    stripped = text.strip()
    if not stripped:
        return True
    # Only punctuation / dots
    return all(c in ".,!?…·-– " for c in stripped)


def _preprocess_audio(audio_path: Path) -> Path:
    """Downmix to mono 16kHz WAV for Whisper. Returns a temp file path.

    Stereo recordings where one channel is silent (e.g. system-audio-only
    capture with a dead mic channel) cause Whisper to hallucinate on the
    empty channel. Downmixing to mono eliminates that failure mode.
    """
    tmp = Path(tempfile.mkstemp(suffix=".wav", prefix="murmur_mono_")[1])
    subprocess.run(
        [
            "ffmpeg", "-y", "-loglevel", "error",
            "-i", str(audio_path),
            "-ac", "1", "-ar", "16000",
            str(tmp),
        ],
        check=True,
    )
    return tmp


class Transcriber:
    """mlx-whisper based audio transcription (Apple Silicon only)."""

    def __init__(self, model_name: str = "large-v3"):
        """Initialize transcriber.

        Args:
            model_name: Whisper model size (tiny, base, small, medium, large, large-v2, large-v3)
        """
        self.model_name = model_name

    def _repo(self) -> str:
        return _MLX_REPO_MAP.get(
            self.model_name, f"mlx-community/whisper-{self.model_name}-mlx"
        )

    def transcribe(
        self,
        audio_path: Path,
        progress_callback: Optional[Callable[[str], None]] = None,
        enable_diarization: bool = False,
        num_speakers: Optional[int] = None,
    ) -> list[TranscriptSegment]:
        """Transcribe audio file to text segments.

        Args:
            audio_path: Path to audio file
            progress_callback: Optional callback for progress updates
            enable_diarization: Whether to identify speakers
            num_speakers: Number of speakers (None to auto-detect)

        Returns:
            List of TranscriptSegment objects
        """
        if mlx_whisper is None:
            raise RuntimeError(
                "mlx-whisper is not installed. Install with: pip install mlx-whisper"
            )

        speaker_segments: list["SpeakerSegment"] = []
        if enable_diarization:
            if Diarizer is None:
                if progress_callback:
                    progress_callback(
                        "Warning: simple-diarizer not installed, skipping speaker identification"
                    )
            else:
                if progress_callback:
                    progress_callback("Running speaker diarization...")
                diarizer = Diarizer()
                speaker_segments = diarizer.diarize(
                    audio_path,
                    num_speakers=num_speakers,
                    progress_callback=progress_callback,
                )

        if progress_callback:
            progress_callback("Preprocessing audio (mono downmix)...")
        mono_path = _preprocess_audio(audio_path)

        try:
            if progress_callback:
                progress_callback(f"Starting transcription ({self.model_name})...")

            result = mlx_whisper.transcribe(
                str(mono_path),
                path_or_hf_repo=self._repo(),
                language="en",
                condition_on_previous_text=False,
                verbose=False,
            )

            segments: list[TranscriptSegment] = []
            for seg in result["segments"]:
                text = seg["text"].strip()
                if _is_hallucinated_segment(text):
                    continue

                speaker = None
                if speaker_segments and get_speaker_at_time:
                    speaker = get_speaker_at_time(
                        speaker_segments, seg["start"], seg["end"]
                    )
                    if speaker == "UNKNOWN":
                        speaker = None

                segments.append(
                    TranscriptSegment(
                        start=float(seg["start"]),
                        end=float(seg["end"]),
                        text=text,
                        speaker=speaker,
                    )
                )

            if progress_callback:
                progress_callback("Transcription complete")

            return segments
        finally:
            mono_path.unlink(missing_ok=True)

    def transcribe_file(
        self,
        audio_path: Path,
        output_path: Path,
        progress_callback: Optional[Callable[[str], None]] = None,
        enable_diarization: bool = False,
        num_speakers: Optional[int] = None,
    ) -> Path:
        """Transcribe audio file and save transcript to disk."""
        segments = self.transcribe(
            audio_path,
            progress_callback,
            enable_diarization=enable_diarization,
            num_speakers=num_speakers,
        )
        transcript = format_transcript(segments)
        output_path.write_text(transcript, encoding="utf-8")
        return output_path


def transcribe_audio(
    audio_path: Path,
    output_path: Optional[Path] = None,
    model_name: str = "large-v3",
    progress_callback: Optional[Callable[[str], None]] = None,
    enable_diarization: bool = False,
    num_speakers: Optional[int] = None,
) -> str:
    """Convenience function to transcribe audio."""
    transcriber = Transcriber(model_name=model_name)
    segments = transcriber.transcribe(
        audio_path,
        progress_callback,
        enable_diarization=enable_diarization,
        num_speakers=num_speakers,
    )
    transcript = format_transcript(segments)

    if output_path:
        output_path.write_text(transcript, encoding="utf-8")

    return transcript
