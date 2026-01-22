# Murmur

A macOS menu bar app that quietly records your meetings, transcribes them locally with Whisper, and generates AI summaries.

**Features:**
- 🎙️ **One-click recording** from menu bar
- 🔊 **Captures system audio** (meeting participants) + your microphone
- 🤖 **Local transcription** using Whisper (free, offline, private)
- 📝 **AI summaries** via Claude Code

---

## Quick Start

```bash
# 1. Clone and install
git clone https://github.com/TeisJayaswal/murmur.git
cd murmur
pip3 install -r requirements.txt

# 2. Install system dependencies
brew install ffmpeg
brew install blackhole-2ch  # Requires password, then REBOOT

# 3. Configure audio (see detailed steps below)

# 4. Run the app
python3 -m src.app
```

---

## Detailed Setup Guide

### Step 1: Install Python Dependencies

```bash
cd meeting-recorder
pip3 install -r requirements.txt
```

This installs:
- `rumps` - Menu bar app framework
- `faster-whisper` - Local speech-to-text (runs on your Mac, free)
- `pyobjc` frameworks - macOS integration

### Step 2: Install FFmpeg

FFmpeg handles the audio recording.

```bash
brew install ffmpeg
```

### Step 3: Install BlackHole (for System Audio)

BlackHole is a free virtual audio driver that lets you capture system audio (what you hear from Zoom, Meet, etc.).

```bash
brew install blackhole-2ch
```

⚠️ **Important:** You'll be prompted for your password. After installation, **you must reboot your Mac** for BlackHole to be available.

### Step 4: Configure Multi-Output Device

This step routes audio to BOTH your headphones/speakers AND BlackHole (so we can record it).

1. **Open Audio MIDI Setup:**
   ```bash
   open -a "Audio MIDI Setup"
   ```

2. **Create Multi-Output Device:**
   - Click the **+** button (bottom-left corner)
   - Select **"Create Multi-Output Device"**

3. **Configure the device:**
   - ✅ Check **BlackHole 2ch**
   - ✅ Check your output device (e.g., **MacBook Pro Speakers** or **Your Headphones**)
   - Make sure your headphones/speakers are listed **FIRST** (drag to reorder if needed)

   It should look like this:
   ```
   ☑ MacBook Pro Speakers (or your headphones)
   ☑ BlackHole 2ch
   ```

4. **Set as default output:**
   - Right-click on "Multi-Output Device"
   - Select **"Use This Device For Sound Output"**

   Alternatively: System Settings → Sound → Output → Select "Multi-Output Device"

### Step 5: Verify Audio Setup

Run this to confirm BlackHole is available:

```bash
ffmpeg -f avfoundation -list_devices true -i "" 2>&1 | grep -E "BlackHole|Microphone"
```

You should see:
```
[AVFoundation indev] [0] BlackHole 2ch
[AVFoundation indev] [1] MacBook Pro Microphone
```

### Step 6: Run the App

```bash
python3 -m src.app
```

Look for the **🎙️ microphone emoji** in your menu bar (top-right of screen).

---

## Usage

### Recording a Meeting

1. Click **🎙️** in the menu bar
2. Click **"Start Recording"**
3. The icon changes to **🔴** with a timer
4. Have your meeting (Zoom, Google Meet, FaceTime, etc.)
5. Click **🔴** → **"Stop Recording"**
6. Recording is saved and automatically transcribed

### Finding Your Recordings

Recordings are saved to `recordings/` folder:

```
recordings/
└── 2024-01-15-1000/
    ├── recording.m4a    # Audio file
    ├── transcript.txt   # Auto-generated transcript
    └── summary.md       # AI summary (after running /analyze-meeting)
```

Or click **"Open Recordings"** in the menu bar app.

### Analyzing Meetings with Claude

After recording, use Claude Code to generate summaries:

```bash
cd meeting-recorder
claude
```

Then run:
```
/analyze-meeting recordings/2024-01-15-1000/
```

This generates a `summary.md` with:
- Executive summary
- Key discussion points
- Action items with owners
- Decisions made
- Open questions

### Cleaning Up Old Recordings

To delete old audio files (keeping transcripts):

```
/cleanup-recordings
```

---

## Troubleshooting

### "BlackHole not found" or no system audio

1. Make sure you rebooted after installing BlackHole
2. Check that Multi-Output Device is set as your sound output
3. Verify BlackHole appears in: `ffmpeg -f avfoundation -list_devices true -i ""`

### Audio feedback/screeching

This happens if your headphones' microphone picks up the audio output. The app uses your **MacBook's built-in microphone** by default to avoid this. If you're using external speakers, feedback may occur.

### Recording works but no system audio captured

Make sure your system output is set to "Multi-Output Device", not directly to your headphones/speakers.

System Settings → Sound → Output → **Multi-Output Device**

### App doesn't appear in menu bar

The app shows a 🎙️ emoji in the menu bar. If you have many menu bar icons, it might be hidden. Try closing other menu bar apps.

### Transcription is slow

The default Whisper model is "base" which balances speed and accuracy. For faster (less accurate) transcription:

Edit `~/.meetingrecorder/config.json`:
```json
{
    "whisper_model": "tiny"
}
```

Models (slowest to fastest): `large` → `medium` → `small` → `base` → `tiny`

### "Permission denied" errors

The app needs **Microphone** permission. Go to:
System Settings → Privacy & Security → Microphone → Enable for Terminal/Python

---

## Configuration

Settings are stored in `~/.meetingrecorder/config.json`:

```json
{
    "hotkey": "cmd+shift+r",
    "whisper_model": "base",
    "auto_transcribe": true,
    "auto_analyze": false
}
```

| Option | Default | Description |
|--------|---------|-------------|
| `whisper_model` | `base` | Whisper model size: `tiny`, `base`, `small`, `medium`, `large` |
| `auto_transcribe` | `true` | Automatically transcribe after recording |
| `auto_analyze` | `false` | Automatically run AI analysis after transcription |

---

## How It Works

```
┌─────────────────────────────────────────────────────────────┐
│                    Your Mac                                  │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│   Zoom/Meet/etc  ──→  Multi-Output Device  ──┬──→ Headphones│
│                                              │               │
│                                              └──→ BlackHole  │
│                                                      │       │
│   Your voice ──→ MacBook Microphone ──┐              │       │
│                                       │              │       │
│                                       ▼              ▼       │
│                                    ┌─────────────────────┐   │
│                                    │   FFmpeg (mixing)   │   │
│                                    └──────────┬──────────┘   │
│                                               │              │
│                                               ▼              │
│                                    ┌─────────────────────┐   │
│                                    │   recording.m4a     │   │
│                                    └──────────┬──────────┘   │
│                                               │              │
│                                               ▼              │
│                                    ┌─────────────────────┐   │
│                                    │  Whisper (local)    │   │
│                                    └──────────┬──────────┘   │
│                                               │              │
│                                               ▼              │
│                                    ┌─────────────────────┐   │
│                                    │   transcript.txt    │   │
│                                    └─────────────────────┘   │
│                                                              │
└─────────────────────────────────────────────────────────────┘

              Then optionally: /analyze-meeting
                               │
                               ▼
                    ┌─────────────────────┐
                    │   Claude (AI)       │
                    └──────────┬──────────┘
                               │
                               ▼
                    ┌─────────────────────┐
                    │    summary.md       │
                    └─────────────────────┘
```

---

## Development

### Running Tests

```bash
pip3 install -r requirements-dev.txt
pytest
```

### Project Structure

```
meeting-recorder/
├── .claude/commands/        # Claude Code slash commands
│   ├── analyze-meeting.md   # /analyze-meeting command
│   └── cleanup-recordings.md
├── src/
│   ├── app.py              # Menu bar application
│   ├── recorder.py         # Audio capture (FFmpeg + BlackHole)
│   ├── transcriber.py      # Whisper transcription
│   ├── storage.py          # File management
│   └── config.py           # Configuration
├── tests/                  # Test suite (87 tests)
├── recordings/             # Your recordings (gitignored)
├── requirements.txt
└── README.md
```

---

## Privacy

- **All transcription is local** - audio never leaves your Mac
- **No cloud services** for recording or transcription
- **AI analysis** (optional) uses Claude via Claude Code
- Recordings are stored locally in the `recordings/` folder

---

## Requirements

- **macOS 12.3+** (for audio APIs)
- **Python 3.10+**
- **~2GB disk space** (for Whisper model, downloaded on first use)

---

## License

MIT License
