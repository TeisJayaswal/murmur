"""Menu bar application for Meeting Recorder."""

import subprocess
import threading
from pathlib import Path
from typing import Callable, Optional

# Import conditionally for testing
try:
    import rumps
except ImportError:
    rumps = None  # type: ignore

from .config import load_config, get_config_dir, Config
from .recorder import Recorder, RecordingState
from .storage import list_meetings, get_recordings_dir
from .transcriber import Transcriber, format_timestamp


class MenuItem:
    """Simple menu item representation for testing."""

    def __init__(self, title: str, callback: Optional[Callable] = None):
        self.title = title
        self.callback = callback


class MeetingRecorderApp:
    """Menu bar application for recording and transcribing meetings."""

    def __init__(self, recordings_dir: Optional[Path] = None):
        """Initialize the menu bar app.

        Args:
            recordings_dir: Directory for recordings (default: ./recordings)
        """
        self.name = "Meeting Recorder"
        self.recordings_dir = recordings_dir or get_recordings_dir()
        self.config = load_config(get_config_dir())

        # Initialize recorder
        self.recorder = Recorder(output_dir=self.recordings_dir)
        self.recorder.on_state_change = self._on_state_change

        # Initialize transcriber (lazy loaded)
        self._transcriber: Optional[Transcriber] = None

        # Menu items
        self._record_menu_item = None
        self._status_menu_item = None

        # Set up rumps app if available
        if rumps:
            self._setup_rumps_app()

    def _setup_rumps_app(self) -> None:
        """Set up the rumps menu bar application."""
        icon_path = self._get_icon_path()
        self._app = rumps.App(
            self.name,
            icon=icon_path,
            title="🎙" if not icon_path else None,  # Show emoji if no icon
            quit_button=None,  # We'll add our own
        )

        # Build menu
        self._record_menu_item = rumps.MenuItem("Start Recording", callback=self.toggle_recording)
        self._status_menu_item = rumps.MenuItem("Status: Ready")
        self._status_menu_item.set_callback(None)  # Not clickable

        self._app.menu = [
            self._record_menu_item,
            None,  # Separator
            self._status_menu_item,
            None,
            rumps.MenuItem("Open Recordings", callback=self.open_recordings),
            self._build_recent_menu(),
            None,
            rumps.MenuItem("Settings", callback=self.open_settings),
            None,
            rumps.MenuItem("Quit", callback=self.quit_app),
        ]

    def _get_icon_path(self) -> Optional[str]:
        """Get path to menu bar icon."""
        icon_path = Path(__file__).parent.parent / "resources" / "icon.png"
        if icon_path.exists():
            return str(icon_path)
        return None

    def _build_recent_menu(self) -> "rumps.MenuItem":
        """Build the recent recordings submenu."""
        recent_menu = rumps.MenuItem("Recent Recordings")
        meetings = list_meetings(self.recordings_dir)[:5]

        if meetings:
            for meeting in meetings:
                item = rumps.MenuItem(meeting.name, callback=self._open_meeting(meeting))
                recent_menu.add(item)
        else:
            item = rumps.MenuItem("No recordings yet")
            item.set_callback(None)
            recent_menu.add(item)

        return recent_menu

    def _open_meeting(self, meeting_path: Path) -> Callable:
        """Create callback to open a specific meeting folder."""

        def callback(_):
            subprocess.run(["open", str(meeting_path)])

        return callback

    @property
    def is_recording(self) -> bool:
        """Check if currently recording."""
        return self.recorder.is_recording

    @property
    def transcriber(self) -> Transcriber:
        """Lazy-load the transcriber."""
        if self._transcriber is None:
            self._transcriber = Transcriber(model_name=self.config.whisper_model)
        return self._transcriber

    def get_menu_items(self) -> list[MenuItem]:
        """Get list of menu items (for testing)."""
        items = [
            MenuItem("Stop Recording" if self.is_recording else "Start Recording"),
            MenuItem("Open Recordings"),
            MenuItem("Recent Recordings"),
            MenuItem("Settings"),
            MenuItem("Quit"),
        ]
        return items

    def get_status_text(self) -> str:
        """Get current status text."""
        if self.is_recording:
            duration = format_timestamp(self.recorder.duration)
            return f"Recording: {duration}"
        return "Status: Ready"

    def get_recent_recordings(self) -> list[str]:
        """Get list of recent recording names."""
        meetings = list_meetings(self.recordings_dir)[:5]
        return [m.name for m in meetings]

    def _on_state_change(self, state: RecordingState) -> None:
        """Handle recording state changes."""
        if rumps and self._record_menu_item:
            if state == RecordingState.RECORDING:
                self._record_menu_item.title = "Stop Recording"
                self._update_status()
                self._start_status_timer()
            elif state == RecordingState.IDLE:
                self._record_menu_item.title = "Start Recording"
                self._update_status()
                self._stop_status_timer()
            elif state == RecordingState.PROCESSING:
                self._record_menu_item.title = "Processing..."

    def _update_status(self) -> None:
        """Update the status menu item."""
        if rumps and self._status_menu_item:
            self._status_menu_item.title = self.get_status_text()

    def _start_status_timer(self) -> None:
        """Start timer to update status during recording."""
        if not rumps:
            return
        # Use rumps timer (runs on main thread, safe for UI updates)
        self._timer = rumps.Timer(self._timer_callback, 1)
        self._timer.start()

    def _timer_callback(self, _) -> None:
        """Timer callback to update status."""
        if self.is_recording:
            self._update_status()
            # Update menu bar title to show duration
            duration = format_timestamp(self.recorder.duration)
            self._app.title = f"🔴 {duration}"
        else:
            self._timer.stop()
            self._app.title = "🎙"

    def _stop_status_timer(self) -> None:
        """Stop the status update timer."""
        if hasattr(self, '_timer') and self._timer:
            self._timer.stop()
        if rumps:
            self._app.title = "🎙"

    def toggle_recording(self, _) -> None:
        """Toggle recording on/off."""
        if self.is_recording:
            self.stop_recording(_)
        else:
            self.start_recording(_)

    def start_recording(self, _) -> None:
        """Start recording."""
        try:
            self.recorder.start_recording()
            # Update UI immediately - access menu item through app menu
            if self._app and "Start Recording" in self._app.menu:
                self._app.menu["Start Recording"].title = "Stop Recording"
            if self._app:
                self._app.title = "🔴"
            self._start_status_timer()
            if rumps:
                rumps.notification(
                    title="Meeting Recorder",
                    subtitle="Recording started",
                    message="Click the menu bar icon to stop recording.",
                )
        except Exception as e:
            if rumps:
                rumps.notification(
                    title="Meeting Recorder",
                    subtitle="Error",
                    message=str(e),
                )

    def stop_recording(self, _) -> None:
        """Stop recording and optionally transcribe."""
        try:
            # Update UI immediately - access menu item through app menu
            self._stop_status_timer()
            if self._app and "Stop Recording" in self._app.menu:
                self._app.menu["Stop Recording"].title = "Start Recording"
            if self._app:
                self._app.title = "🎙"

            audio_path = self.recorder.stop_recording()

            if rumps:
                rumps.notification(
                    title="Meeting Recorder",
                    subtitle="Recording saved",
                    message=f"Saved to {audio_path.parent.name}",
                )

            # Auto-transcribe if enabled
            if self.config.auto_transcribe:
                self._transcribe_async(audio_path)

        except Exception as e:
            if rumps:
                rumps.notification(
                    title="Meeting Recorder",
                    subtitle="Error",
                    message=str(e),
                )

    def _transcribe_async(self, audio_path: Path) -> None:
        """Transcribe audio in background thread."""

        def transcribe():
            try:
                transcript_path = audio_path.parent / "transcript.txt"
                self.transcriber.transcribe_file(audio_path, transcript_path)

                if rumps:
                    rumps.notification(
                        title="Meeting Recorder",
                        subtitle="Transcription complete",
                        message=f"Saved to {transcript_path.name}",
                    )
            except Exception as e:
                if rumps:
                    rumps.notification(
                        title="Meeting Recorder",
                        subtitle="Transcription failed",
                        message=str(e),
                    )

        thread = threading.Thread(target=transcribe, daemon=True)
        thread.start()

    def open_recordings(self, _) -> None:
        """Open the recordings folder in Finder."""
        subprocess.run(["open", str(self.recordings_dir)])

    def open_settings(self, _) -> None:
        """Open settings (shows config file location for now)."""
        config_dir = get_config_dir()
        config_dir.mkdir(parents=True, exist_ok=True)
        subprocess.run(["open", str(config_dir)])

    def quit_app(self, _) -> None:
        """Quit the application."""
        if self.is_recording:
            self.stop_recording(_)
        if rumps:
            rumps.quit_application()

    def run(self) -> None:
        """Run the menu bar application."""
        if rumps:
            self._app.run()
        else:
            print("rumps not available - running in test mode")


def create_app(recordings_dir: Optional[Path] = None) -> MeetingRecorderApp:
    """Create and return a MeetingRecorderApp instance.

    Args:
        recordings_dir: Optional recordings directory

    Returns:
        Configured MeetingRecorderApp instance
    """
    return MeetingRecorderApp(recordings_dir=recordings_dir)


def main() -> None:
    """Main entry point."""
    app = create_app()
    app.run()


if __name__ == "__main__":
    main()
