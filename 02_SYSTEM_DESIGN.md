# Jarvis V-01 — System Design & Implementation Guide

> **Version:** 1.0
> **Date:** May 29, 2026
> **Target:** Windows 11 | Python 3.11+ | Hybrid Architecture
> **Hardware:** Intel i5-12450H / 8GB RAM / GTX 1650 4GB / 512GB NVMe

---

## Table of Contents

1. [System Architecture Overview](#1-system-architecture-overview)
2. [Project Structure](#2-project-structure)
3. [Phase 1: Core Voice Pipeline](#3-phase-1-core-voice-pipeline)
4. [Phase 2: System Control Engine](#4-phase-2-system-control-engine)
5. [Phase 3: Context Awareness](#5-phase-3-context-awareness)
6. [Phase 4: Intelligence Layer (NLU + LLM)](#6-phase-4-intelligence-layer)
7. [Phase 5: Text-to-Speech Response](#7-phase-5-text-to-speech-response)
8. [Phase 6: Plugin & Extension System](#8-phase-6-plugin--extension-system)
9. [Phase 7: Memory & Learning](#9-phase-7-memory--learning)
10. [Phase 8: UI & System Tray](#10-phase-8-ui--system-tray)
11. [Resource Management](#11-resource-management)
12. [Security & Safety](#12-security--safety)
13. [Configuration System](#13-configuration-system)
14. [Testing Strategy](#14-testing-strategy)
15. [Deployment & Auto-Start](#15-deployment--auto-start)
16. [API Keys & Services Setup](#16-api-keys--services-setup)
17. [Step-by-Step Build Guide](#17-step-by-step-build-guide)

---

## 1. System Architecture Overview

### 1.1 High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                        JARVIS V-01                                  │
│                                                                     │
│  ┌──────────┐    ┌──────────┐    ┌──────────┐    ┌──────────┐      │
│  │  AUDIO   │───▶│   STT    │───▶│   NLU    │───▶│ EXECUTOR │      │
│  │ CAPTURE  │    │ (Whisper)│    │ (Intent  │    │ (System  │      │
│  │          │    │          │    │  Parser) │    │ Control) │      │
│  └──────────┘    └──────────┘    └──────────┘    └──────────┘      │
│       ▲                               │               │            │
│       │                               ▼               ▼            │
│  ┌──────────┐    ┌──────────┐    ┌──────────┐    ┌──────────┐      │
│  │  WAKE    │    │   TTS    │◀───│ RESPONSE │◀───│ CONTEXT  │      │
│  │  WORD    │    │ (Edge /  │    │ GENERATOR│    │ MANAGER  │      │
│  │ DETECTOR │    │  Piper)  │    │          │    │          │      │
│  └──────────┘    └──────────┘    └──────────┘    └──────────┘      │
│                                                       │            │
│                                                       ▼            │
│                                                  ┌──────────┐      │
│                                                  │  MEMORY  │      │
│                                                  │ (SQLite) │      │
│                                                  └──────────┘      │
└─────────────────────────────────────────────────────────────────────┘
```

### 1.2 Data Flow

```
User speaks "Hey Jarvis"
    │
    ▼
Wake Word Detector (always listening, ~15MB, <1% CPU)
    │
    ▼
Audio Capture begins (records until silence detected)
    │
    ▼
Speech-to-Text (Whisper tiny/base, transcribes audio → text)
    │
    ▼
Intent Classification (local rule-based → cloud LLM fallback)
    │
    ├── Simple command? → Direct execution (open app, change volume, etc.)
    │
    └── Complex command? → Send to LLM with context → Parse response → Execute
    │
    ▼
Execution Engine (performs the action via Windows APIs)
    │
    ▼
Response Generator (creates confirmation message)
    │
    ▼
Text-to-Speech (speaks the response)
    │
    ▼
Return to Wake Word listening
```

### 1.3 Thread Architecture

```
Main Thread
    │
    ├── Thread 1: Wake Word Detector (always running, low priority)
    │
    ├── Thread 2: Audio Capture (activated on wake, records command)
    │
    ├── Thread 3: Context Monitor (periodic system state polling, every 5s)
    │
    ├── AsyncIO Event Loop: Command processing pipeline
    │       ├── STT processing
    │       ├── NLU / LLM calls
    │       ├── Command execution
    │       └── TTS playback
    │
    └── Thread 4: System Tray UI (optional, pystray)
```

### 1.4 State Machine

```
┌─────────┐   wake word    ┌───────────┐   silence    ┌────────────┐
│  IDLE   │ ──────────────▶│ LISTENING │ ────────────▶│ PROCESSING │
│(wake    │                │ (capture  │              │ (STT→NLU→  │
│ word on)│                │  audio)   │              │  Execute)  │
└─────────┘                └───────────┘              └────────────┘
     ▲                                                      │
     │                    ┌────────────┐                     │
     └────────────────────│ RESPONDING │◀────────────────────┘
                          │ (TTS reply)│
                          └────────────┘
```

---

## 2. Project Structure

```
Jarvis_V-01/
│
├── 01_FEASIBILITY_ANALYSIS.md        # Feasibility document
├── 02_SYSTEM_DESIGN.md               # This document
│
├── config/
│   ├── settings.yaml                 # Main configuration
│   ├── commands.yaml                 # Command definitions & aliases
│   ├── apps.yaml                     # Application paths & shortcuts
│   └── .env                          # API keys (gitignored)
│
├── src/
│   ├── __init__.py
│   ├── main.py                       # Entry point, orchestrator
│   │
│   ├── core/
│   │   ├── __init__.py
│   │   ├── state_machine.py          # Application states (IDLE, LISTENING, etc.)
│   │   ├── event_bus.py              # Inter-module communication
│   │   ├── config_manager.py         # YAML config loader
│   │   ├── resource_monitor.py       # RAM/CPU self-monitoring
│   │   ├── performance_tracker.py    # Real-time perf tracking & dashboard
│   │   └── safety_sandbox.py         # OS protection & command whitelist
│   │
│   ├── audio/
│   │   ├── __init__.py
│   │   ├── wake_word.py              # Porcupine/OpenWakeWord integration
│   │   ├── audio_capture.py          # Microphone recording with VAD
│   │   ├── audio_player.py           # Audio playback for TTS output
│   │   └── noise_filter.py           # Basic noise reduction
│   │
│   ├── stt/
│   │   ├── __init__.py
│   │   ├── whisper_local.py          # Local Whisper (tiny/base) STT
│   │   ├── cloud_stt.py             # Cloud STT fallback (Deepgram/Google)
│   │   └── stt_manager.py           # STT strategy selector
│   │
│   ├── nlu/
│   │   ├── __init__.py
│   │   ├── intent_classifier.py     # Rule-based intent parsing
│   │   ├── entity_extractor.py      # Extract entities (app names, file paths, etc.)
│   │   ├── llm_client.py            # Cloud LLM integration (Gemini/OpenAI)
│   │   └── nlu_manager.py           # NLU pipeline orchestrator
│   │
│   ├── executor/
│   │   ├── __init__.py
│   │   ├── command_registry.py      # Maps intents → handler functions
│   │   ├── app_launcher.py          # Open/close applications
│   │   ├── file_manager.py          # File operations (open, read, write, search)
│   │   ├── system_settings.py       # Volume, brightness, WiFi, Bluetooth, etc.
│   │   ├── window_manager.py        # Minimize, maximize, switch windows
│   │   ├── process_manager.py       # List, kill processes
│   │   ├── web_search.py            # Web search and results
│   │   ├── keyboard_mouse.py        # Input automation
│   │   ├── clipboard_manager.py     # Clipboard operations
│   │   └── power_manager.py         # Shutdown, restart, sleep, lock
│   │
│   ├── tts/
│   │   ├── __init__.py
│   │   ├── edge_tts_engine.py       # Microsoft Edge TTS (cloud, free)
│   │   ├── piper_engine.py          # Piper TTS (local, offline)
│   │   └── tts_manager.py           # TTS strategy selector
│   │
│   ├── context/
│   │   ├── __init__.py
│   │   ├── system_context.py        # Current system state (processes, windows, etc.)
│   │   ├── user_context.py          # User preferences, history
│   │   ├── session_context.py       # Current session conversation memory
│   │   ├── context_manager.py       # Aggregates all context
│   │   ├── hot_cache.py             # Sub-ms pronoun resolution & active refs
│   │   ├── warm_index.py            # In-memory indexed recent history
│   │   └── context_builder.py       # Minimal context packing for LLM
│   │
│   ├── memory/
│   │   ├── __init__.py
│   │   ├── database.py              # SQLite database manager
│   │   ├── command_history.py       # Log of past commands
│   │   └── learning.py              # Pattern recognition from history
│   │
│   ├── plugins/
│   │   ├── __init__.py
│   │   ├── plugin_loader.py         # Dynamic plugin loading
│   │   ├── email_plugin.py          # Email integration
│   │   ├── calendar_plugin.py       # Calendar integration
│   │   ├── music_plugin.py          # Music control (Spotify, etc.)
│   │   └── notes_plugin.py          # Quick note-taking
│   │
│   └── ui/
│       ├── __init__.py
│       ├── system_tray.py           # System tray icon and menu
│       └── notification.py          # Windows toast notifications
│
├── models/                          # Local model files (gitignored)
│   ├── whisper/                     # Whisper model weights
│   └── wake_word/                   # Wake word model files
│
├── data/
│   ├── jarvis.db                    # SQLite database
│   └── logs/                        # Application logs
│
├── tests/
│   ├── test_intent_classifier.py
│   ├── test_app_launcher.py
│   ├── test_system_settings.py
│   └── test_context.py
│
├── scripts/
│   ├── setup.py                     # First-time setup script
│   ├── install_models.py            # Download required models
│   └── benchmark.py                 # Performance benchmarking
│
├── pyproject.toml                   # Project dependencies
├── .env.example                     # API key template
├── .gitignore
└── README.md
```

---

## 3. Phase 1: Core Voice Pipeline

This is the foundation — get audio in, text out, response back.

### 3.1 Wake Word Detection

**Purpose:** Continuously listen for the activation phrase ("Hey Jarvis" or "Jarvis") without consuming significant resources.

**Technology Choice: OpenWakeWord (recommended) or Porcupine**

| Feature | OpenWakeWord | Porcupine |
|---------|-------------|-----------|
| Cost | Free, open-source | Free tier (limited), paid for custom |
| Custom wake words | Yes (train your own) | Paid feature |
| RAM | ~20-30MB | ~15MB |
| Accuracy | Good | Excellent |
| Offline | Yes | Yes |

**Implementation Guide:**

```python
# src/audio/wake_word.py — Conceptual Structure

"""
Wake Word Detector Module

Responsibilities:
1. Open a low-quality audio stream (16kHz, mono, 512-frame chunks)
2. Feed audio frames to the wake word engine continuously
3. When wake word is detected, emit an event via the event bus
4. Run in a dedicated thread with low priority

Key Design Decisions:
- Use 16kHz sample rate (minimum for speech, saves CPU)
- Use 512-frame chunks for low latency detection
- Set thread priority to BELOW_NORMAL to minimize system impact
- Implement sensitivity adjustment (configurable 0.0 - 1.0)
- Add cooldown period after detection (prevent double-triggers)

Dependencies:
- openwakeword (pip install openwakeword)
- pyaudio (pip install pyaudio)
- numpy

Configuration (settings.yaml):
  wake_word:
    engine: "openwakeword"  # or "porcupine"
    model: "hey_jarvis"     # custom trained model name
    sensitivity: 0.5        # 0.0 (strict) to 1.0 (loose)
    cooldown_seconds: 2     # prevent rapid re-triggers
    sample_rate: 16000
    frame_length: 512

Performance Target:
- CPU: < 1% idle
- RAM: < 30MB
- Latency: < 100ms from speaking to detection
"""

# The detector should:
# 1. Initialize audio stream with PyAudio
# 2. Load the wake word model
# 3. In a loop: read audio frames → feed to model → check detection
# 4. On detection: emit "wake_word_detected" event
# 5. Enter cooldown period
# 6. Resume listening
```

**Training a Custom Wake Word (OpenWakeWord):**

1. Record 50+ samples of you saying "Hey Jarvis" in different conditions
2. Use OpenWakeWord's training notebook to fine-tune
3. Export the `.onnx` model to `models/wake_word/`
4. Or use a pre-trained close match and adjust sensitivity

### 3.2 Audio Capture with Voice Activity Detection (VAD)

**Purpose:** After wake word triggers, capture the user's command until they stop speaking.

```python
# src/audio/audio_capture.py — Conceptual Structure

"""
Audio Capture Module with Voice Activity Detection

Responsibilities:
1. Start recording when triggered by wake word event
2. Use WebRTC VAD or energy-based detection to find speech boundaries
3. Stop recording after silence threshold (e.g., 1.5 seconds of silence)
4. Return the captured audio as a numpy array or WAV bytes
5. Handle maximum recording duration (timeout after 30 seconds)

Key Design Decisions:
- Use webrtcvad for robust voice activity detection
- Record at 16kHz mono (sufficient for STT, saves memory)
- Buffer audio in chunks, not as a growing array (memory efficient)
- Implement pre-roll buffer (capture 0.3s before wake word for context)
- Add visual/audio feedback when listening starts/stops

Dependencies:
- pyaudio
- webrtcvad (pip install webrtcvad-wheels)  # wheels version for Windows
- numpy

Configuration (settings.yaml):
  audio_capture:
    sample_rate: 16000
    channels: 1
    chunk_size: 480           # 30ms at 16kHz (required by webrtcvad)
    vad_aggressiveness: 2     # 0-3, higher = more aggressive filtering
    silence_threshold: 1.5    # seconds of silence before stopping
    max_duration: 30          # maximum recording time in seconds
    pre_roll_duration: 0.3    # seconds of audio to keep before wake word

Audio Pipeline:
  Microphone → PyAudio Stream → VAD Filter → Audio Buffer → WAV Bytes

State Flow:
  WAITING → RECORDING (speech detected) → SILENCE_DETECTED → 
  TIMEOUT (silence_threshold) → DONE (return audio)
"""
```

### 3.3 Speech-to-Text (STT)

**Purpose:** Convert captured audio to text.

**Primary: Whisper (local) | Fallback: Cloud STT**

```python
# src/stt/whisper_local.py — Conceptual Structure

"""
Local Whisper STT Engine

Responsibilities:
1. Load Whisper model (tiny or base) on first use
2. Transcribe audio numpy array to text
3. Unload model after idle timeout (save RAM)
4. Support GPU acceleration if available

Model Size Comparison:
┌──────────┬──────────┬──────────┬───────────┬────────────┐
│  Model   │  Params  │  VRAM    │  RAM      │  Speed     │
├──────────┼──────────┼──────────┼───────────┼────────────┤
│  tiny    │  39M     │  ~1GB   │  ~75MB    │  ~1s       │
│  base    │  74M     │  ~1GB   │  ~150MB   │  ~2s       │
│  small   │  244M    │  ~2GB   │  ~500MB   │  ~4s       │
│  medium  │  769M    │  ~5GB   │  ~1.5GB   │  ~8s       │
└──────────┴──────────┴──────────┴───────────┴────────────┘

Recommendation: Use 'tiny' for speed, 'base' for accuracy.
Both are well within your RAM/VRAM budget.

Key Design Decisions:
- Use faster-whisper (CTranslate2 backend) for 2-4x speedup
- Lazy-load model (don't keep in memory when not needed)
- Set auto-unload timer (unload after 60s of inactivity)
- Use GPU (CUDA) when available, fall back to CPU
- Use beam_size=1 for speed (greedy decoding)
- Set language="en" to skip language detection (faster)

Dependencies:
- faster-whisper (pip install faster-whisper)
  - This uses CTranslate2, much faster than OpenAI's whisper
- torch (only if using GPU, optional)

Configuration (settings.yaml):
  stt:
    engine: "whisper_local"     # or "cloud"
    model_size: "base"          # tiny, base, small
    device: "auto"              # auto, cpu, cuda
    compute_type: "int8"        # int8 (fast, less RAM) or float16
    language: "en"
    beam_size: 1                # 1 = greedy (fast), 5 = beam search (accurate)
    auto_unload_seconds: 60     # unload model after idle
    
Performance Targets:
- Transcription time: < 2 seconds for 10-second audio
- RAM during transcription: +75-150MB (then released)
- Word Error Rate: < 10% in quiet environment
"""
```

```python
# src/stt/stt_manager.py — Conceptual Structure

"""
STT Manager — Strategy Pattern

Selects the appropriate STT engine based on:
1. Configuration preference
2. Network availability (if cloud preferred but offline → fallback to local)
3. Audio length (very long audio → cloud may be better)

Flow:
  Audio bytes → STT Manager → Select engine → Transcribe → Return text

The manager should:
1. Try primary engine first
2. On failure, fall back to secondary
3. Log transcription confidence scores
4. Cache recent transcriptions in session
"""
```

---

## 4. Phase 2: System Control Engine

This is where Jarvis becomes useful — actually controlling your laptop.

### 4.1 Command Registry

**Purpose:** Central mapping of intents to handler functions.

```python
# src/executor/command_registry.py — Conceptual Structure

"""
Command Registry

A centralized registry that maps intent names to handler functions.
Supports dynamic registration (plugins can add commands at runtime).

Architecture:
  Intent name (string) → Handler function → Result

Example Registry:
┌──────────────────────┬──────────────────────────────┐
│ Intent               │ Handler                      │
├──────────────────────┼──────────────────────────────┤
│ open_application     │ app_launcher.open_app()      │
│ close_application    │ app_launcher.close_app()     │
│ increase_volume      │ system_settings.volume_up()  │
│ decrease_volume      │ system_settings.volume_down()│
│ set_volume           │ system_settings.set_volume() │
│ increase_brightness  │ system_settings.brightness() │
│ open_file            │ file_manager.open_file()     │
│ search_file          │ file_manager.search_file()   │
│ screenshot           │ system_settings.screenshot() │
│ lock_screen          │ power_manager.lock()         │
│ shutdown             │ power_manager.shutdown()     │
│ minimize_window      │ window_manager.minimize()    │
│ switch_window        │ window_manager.switch_to()   │
│ type_text            │ keyboard_mouse.type_text()   │
│ web_search           │ web_search.search()          │
│ system_status        │ system_context.get_status()  │
│ list_processes       │ process_manager.list()       │
│ kill_process         │ process_manager.kill()       │
└──────────────────────┴──────────────────────────────┘

Design:
- Use a decorator pattern for registration:
  @register_command("open_application", aliases=["launch", "start", "run"])
  async def open_app(entities: dict) -> CommandResult:
      ...
- Support command categories for organization
- Support confirmation_required flag for dangerous commands
"""
```

### 4.2 Application Launcher

```python
# src/executor/app_launcher.py — Conceptual Structure

"""
Application Launcher

Responsibilities:
1. Open applications by name (fuzzy matching to find correct executable)
2. Close applications gracefully (ask to save) or forcefully
3. Maintain a registry of known applications and their paths

Application Discovery Strategy (in priority order):
1. Check user-defined apps.yaml first
2. Check Start Menu shortcuts (*.lnk files)
3. Check common install paths (Program Files, AppData, etc.)
4. Check Windows App Paths registry
5. Use 'where' command as last resort

apps.yaml format:
  applications:
    chrome:
      name: "Google Chrome"
      path: "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe"
      aliases: ["browser", "google", "chrome"]
    vscode:
      name: "Visual Studio Code"  
      path: "C:\\Users\\goura\\AppData\\Local\\Programs\\Microsoft VS Code\\Code.exe"
      aliases: ["code", "vs code", "visual studio"]
    notepad:
      name: "Notepad"
      path: "notepad.exe"  # System PATH
      aliases: ["text editor", "notepad"]

Fuzzy Matching:
- Use rapidfuzz library for fuzzy string matching
- Threshold: 70% match score
- Example: "open chrome" → matches "Google Chrome" at 85%
- Example: "open vs code" → matches "Visual Studio Code" at 90%

Opening Logic:
  1. Parse app name from entities
  2. Fuzzy match against known apps (apps.yaml + discovered apps)
  3. If match found → os.startfile() or subprocess.Popen()
  4. If not found → "I don't know that application. Would you like me to search?"
  5. Verify app actually opened (check process list after 2s)

Closing Logic:
  1. Find process by name in psutil
  2. Try graceful close first (WM_CLOSE via win32gui)
  3. If still running after 5s → offer force kill
  4. For dangerous apps (unsaved work), always ask for confirmation
"""
```

### 4.3 System Settings Control

```python
# src/executor/system_settings.py — Conceptual Structure

"""
System Settings Controller

Handles volume, brightness, WiFi, Bluetooth, display settings, etc.
Uses Windows-specific APIs and CLI tools.

╔═══════════════════════════════════════════════════════════════╗
║ VOLUME CONTROL                                                ║
╠═══════════════════════════════════════════════════════════════╣
║ Library: pycaw (Python Core Audio Windows)                    ║
║ pip install pycaw                                             ║
║                                                               ║
║ Operations:                                                   ║
║   - Get current volume (0-100)                                ║
║   - Set absolute volume ("set volume to 50")                  ║
║   - Relative volume ("increase volume", "volume up")          ║
║   - Mute/unmute                                               ║
║   - Per-application volume (advanced)                         ║
║                                                               ║
║ Implementation:                                               ║
║   from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume║
║   devices = AudioUtilities.GetSpeakers()                      ║
║   interface = devices.Activate(IAudioEndpointVolume._iid_,    ║
║                                CLSCTX_ALL, None)              ║
║   volume = interface.QueryInterface(IAudioEndpointVolume)     ║
║   volume.SetMasterVolumeLevelScalar(0.5, None)  # 50%        ║
╚═══════════════════════════════════════════════════════════════╝

╔═══════════════════════════════════════════════════════════════╗
║ BRIGHTNESS CONTROL                                            ║
╠═══════════════════════════════════════════════════════════════╣
║ Library: screen_brightness_control                            ║
║ pip install screen-brightness-control                         ║
║                                                               ║
║ Operations:                                                   ║
║   - Get current brightness                                    ║
║   - Set brightness (0-100)                                    ║
║   - Relative adjustment ("increase brightness by 20%")        ║
║                                                               ║
║ Implementation:                                               ║
║   import screen_brightness_control as sbc                     ║
║   sbc.set_brightness(70)           # Set to 70%              ║
║   sbc.set_brightness('+10')        # Increase by 10%         ║
║   current = sbc.get_brightness()   # Get current value       ║
╚═══════════════════════════════════════════════════════════════╝

╔═══════════════════════════════════════════════════════════════╗
║ WIFI CONTROL                                                  ║
╠═══════════════════════════════════════════════════════════════╣
║ Method: netsh CLI commands via subprocess                     ║
║                                                               ║
║ Operations:                                                   ║
║   - Enable/disable WiFi interface                             ║
║   - Show current connection status                            ║
║   - List available networks                                   ║
║   - Connect to a specific network                             ║
║                                                               ║
║ Commands:                                                     ║
║   netsh wlan show interfaces           # Current status       ║
║   netsh wlan show networks             # Available networks   ║
║   netsh interface set interface         # Enable/disable      ║
║     "Wi-Fi" enable/disable                                    ║
║   netsh wlan connect name="NetworkName" # Connect             ║
║                                                               ║
║ Note: Some operations require Administrator privileges.       ║
║ Jarvis should detect and request elevation when needed.       ║
╚═══════════════════════════════════════════════════════════════╝

╔═══════════════════════════════════════════════════════════════╗
║ BLUETOOTH CONTROL                                             ║
╠═══════════════════════════════════════════════════════════════╣
║ Method: PowerShell commands via subprocess                    ║
║                                                               ║
║ Operations:                                                   ║
║   - Enable/disable Bluetooth radio                            ║
║   - List paired devices                                       ║
║                                                               ║
║ PowerShell Commands:                                          ║
║   # Toggle Bluetooth                                          ║
║   Get-PnpDevice | Where-Object {                              ║
║     $_.Class -eq "Bluetooth"                                  ║
║   } | Enable-PnpDevice / Disable-PnpDevice                   ║
╚═══════════════════════════════════════════════════════════════╝

╔═══════════════════════════════════════════════════════════════╗
║ SCREENSHOT                                                    ║
╠═══════════════════════════════════════════════════════════════╣
║ Library: mss (fast) or Pillow                                 ║
║ pip install mss                                               ║
║                                                               ║
║ Operations:                                                   ║
║   - Full screen capture                                       ║
║   - Active window capture                                     ║
║   - Region capture (if specified)                             ║
║   - Save to user-specified or default location                ║
║                                                               ║
║ Implementation:                                               ║
║   import mss                                                  ║
║   with mss.mss() as sct:                                      ║
║       sct.shot(output="screenshot.png")                       ║
╚═══════════════════════════════════════════════════════════════╝

Additional Settings:
- Display scaling / resolution → subprocess: displayswitch.exe
- Night light → Registry edit (HKCU\Software\Microsoft\Windows\...)
- Do Not Disturb → Focus Assist via PowerShell
- Power plan → powercfg CLI
- Taskbar auto-hide → Registry edit
"""
```

### 4.4 File Manager

```python
# src/executor/file_manager.py — Conceptual Structure

"""
File Manager

Handles file operations: open, read, write, search, navigate, organize.

Operations:
┌─────────────────────────────────────────────────────────────────┐
│ Command Example              │ Action                          │
├─────────────────────────────────────────────────────────────────┤
│ "Open my resume"             │ Search for resume files, open   │
│ "Read the last log file"     │ Find recent log, read content   │
│ "Create a file called notes" │ Create new file                 │
│ "Find all PDFs on desktop"   │ Search Desktop for *.pdf        │
│ "Delete temp files"          │ Find and delete temp files      │
│ "Move this to Documents"     │ Move active file to Documents   │
│ "What files did I open today"│ Check recent files              │
└─────────────────────────────────────────────────────────────────┘

File Search Strategy:
1. Quick search: Common directories first (Desktop, Documents, Downloads)
2. Indexed search: Windows Search API (via COM interface)
3. Deep search: os.walk() with glob patterns (slow, last resort)
4. Fuzzy matching on filenames for ambiguous queries

Reading Files:
- Text files: Read and speak content (with summarization for long files)
- PDFs: Use PyMuPDF (fitz) to extract text
- DOCX: Use python-docx
- Images: Describe using file metadata
- Code files: Read with syntax awareness

Safety:
- NEVER delete files without explicit confirmation
- Always confirm before overwriting
- Maintain a "trash" directory instead of permanent delete
- Log all file operations in command history

Dependencies:
- PyMuPDF (pip install PyMuPDF) — PDF reading
- python-docx — DOCX reading
- rapidfuzz — fuzzy filename matching
- pathlib — path operations
"""
```

### 4.5 Window Manager

```python
# src/executor/window_manager.py — Conceptual Structure

"""
Window Manager

Controls application windows: minimize, maximize, switch, arrange, close.

Library: pygetwindow + win32gui (ctypes/pywin32)

Operations:
- List all open windows (with titles)
- Switch to a specific window by title (fuzzy match)
- Minimize / maximize / restore current or specific window
- Minimize all windows ("show desktop")
- Snap windows (left half, right half)
- Close a specific window
- Get active/foreground window info

Implementation Approach:
  import pygetwindow as gw
  import win32gui, win32con
  
  # Get all windows
  windows = gw.getAllWindows()
  
  # Switch to window
  target = gw.getWindowsWithTitle("Chrome")[0]
  target.activate()
  
  # Minimize current
  active = gw.getActiveWindow()
  active.minimize()
  
  # Snap to left half
  import ctypes
  user32 = ctypes.windll.user32
  screen_w = user32.GetSystemMetrics(0)
  screen_h = user32.GetSystemMetrics(1)
  target.moveTo(0, 0)
  target.resizeTo(screen_w // 2, screen_h)

Context Integration:
- "Minimize this" → uses active window context
- "Switch to Chrome" → fuzzy match against open windows
- "Close the other window" → context-aware, needs to know which is "other"

Dependencies:
- pygetwindow (pip install pygetwindow)
- pywin32 (pip install pywin32)
"""
```

### 4.6 Power Manager

```python
# src/executor/power_manager.py — Conceptual Structure

"""
Power Manager

Handles shutdown, restart, sleep, hibernate, lock screen.

⚠️ ALL POWER COMMANDS REQUIRE EXPLICIT CONFIRMATION ⚠️

Commands:
┌──────────────────────┬─────────────────────────────────────┐
│ "Lock my computer"   │ rundll32 user32.dll,LockWorkStation │
│ "Shut down"          │ shutdown /s /t 0                    │
│ "Restart"            │ shutdown /r /t 0                    │
│ "Sleep"              │ rundll32 powrprof.dll,SetSuspendSt. │
│ "Hibernate"          │ shutdown /h                          │
│ "Cancel shutdown"    │ shutdown /a                          │
│ "Shut down in 30min" │ shutdown /s /t 1800                 │
│ "Battery status"     │ psutil.sensors_battery()            │
└──────────────────────┴─────────────────────────────────────┘

Safety Measures:
1. Double confirmation for shutdown/restart ("Are you sure?")
2. Warn about unsaved work (check for common unsaved-work indicators)
3. Provide countdown and cancellation option
4. Log the command before execution
"""
```

---

## 4B. Efficient Context Memory System

Instead of searching the entire command history / conversation every time the LLM needs context, we use a **tiered indexed memory** system. This is critical for both performance (don't waste tokens sending irrelevant context) and cost (fewer tokens = cheaper API calls).

### 4B.1 The Problem with Full-Context Search

```
❌ NAIVE APPROACH (what we want to avoid):
   User says "close it"
   → Search ALL 500 command history entries to find what "it" refers to
   → Send ALL recent context (10KB+) to the LLM
   → Slow, expensive, and most of the context is irrelevant

✅ OUR APPROACH (indexed tiered memory):
   User says "close it"
   → Check HOT CACHE (last 3 exchanges, in-memory, <1ms)
   → "it" resolves to "Chrome" instantly from hot cache
   → No LLM call needed at all
   → Total cost: 0 tokens, 0 API calls, <1ms
```

### 4B.2 Three-Tier Memory Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    MEMORY TIERS                             │
│                                                             │
│  ┌───────────────────────────────────────────┐              │
│  │  🔥 HOT CACHE (In-Memory, <1ms)           │              │
│  │  • Last 5 exchanges (user text + result)  │   ~1 KB      │
│  │  • Active references ("it", "this", etc.) │              │
│  │  • Current system snapshot                │              │
│  │  • Updated after EVERY command            │              │
│  └───────────────────┬───────────────────────┘              │
│                      │ overflow / age-out                   │
│                      ▼                                      │
│  ┌───────────────────────────────────────────┐              │
│  │  🟡 WARM INDEX (In-Memory Dict, <5ms)     │              │
│  │  • Last 50 commands (intent + entities)   │   ~10 KB     │
│  │  • Indexed by: intent, app_name, time     │              │
│  │  • Frequency counters per intent          │              │
│  │  • Recent file paths accessed             │              │
│  │  • App open/close timestamps              │              │
│  │  • Updated every 10 seconds               │              │
│  └───────────────────┬───────────────────────┘              │
│                      │ overflow / age-out                   │
│                      ▼                                      │
│  ┌───────────────────────────────────────────┐              │
│  │  🧊 COLD STORAGE (SQLite, <50ms)          │              │
│  │  • Full command history (thousands)       │   ~5 MB      │
│  │  • Learned patterns and preferences       │              │
│  │  • Daily/weekly aggregates                │              │
│  │  • Indexed with SQL for fast queries      │              │
│  │  • Only queried for explicit lookups      │              │
│  └───────────────────────────────────────────┘              │
└─────────────────────────────────────────────────────────────┘
```

### 4B.3 Hot Cache — Instant Context

```python
# src/context/hot_cache.py — Conceptual Structure

"""
Hot Cache — Sub-Millisecond Context Retrieval

A tiny, always-updated in-memory structure that resolves 90%+ of
context needs without touching the database or the LLM.

Data Structure (Python dict, ~1KB total):

hot_cache = {
    # Last 5 exchanges — enough for pronoun resolution
    "exchanges": [
        {
            "user_text": "open chrome",
            "intent": "open_application",
            "entities": {"app_name": "chrome"},
            "result": "success",
            "timestamp": 1717000000,
            "referenced_objects": ["chrome"]
        },
        # ... up to 5
    ],
    
    # Active references — what pronouns point to RIGHT NOW
    "refs": {
        "last_app": "chrome",
        "last_file": None,
        "last_window": "Google Chrome - New Tab",
        "last_path": None,
        "last_action": "open_application",
        "last_target": "chrome",        # generic "it/this/that"
    },
    
    # Current system snapshot (refreshed every 5 seconds)
    "system": {
        "active_window": "Google Chrome - New Tab",
        "active_process": "chrome.exe",
        "volume": 65,
        "brightness": 80,
        "battery": 67,
        "charging": True,
        "wifi": "HomeNetwork",
        "time": "4:35 PM",
        "top_3_processes": ["chrome (450MB)", "vscode (380MB)", "spotify (120MB)"]
    }
}

Pronoun Resolution Algorithm:
  Input: user_text
  1. Check for pronouns: "it", "this", "that", "the app", "the file", etc.
  2. Map to hot_cache["refs"]:
     - "it" / "that"  → refs["last_target"]
     - "this"         → refs["last_app"] or system["active_window"]
     - "the app"      → refs["last_app"]
     - "the file"     → refs["last_file"]
     - "there"        → refs["last_path"]
  3. Return resolved entity
  4. If can't resolve → DON'T guess, ask user: "What do you mean by 'it'?"

Why 5 exchanges?
  - 5 is enough for 99% of pronoun resolution
  - Costs ~1KB of RAM (negligible)
  - Lookup is O(1) dict access, not search
  - No serialization/deserialization needed
"""
```

### 4B.4 Warm Index — Recent History with Fast Lookup

```python
# src/context/warm_index.py — Conceptual Structure

"""
Warm Index — Recent Command Index with O(1) Lookups

For questions like "what did I open today?" or "have I used Excel recently?"
we don't want to query the SQLite database. The warm index keeps the last
50 commands in memory, indexed by multiple keys for instant retrieval.

Data Structure:

warm_index = {
    # Index 1: By intent (what commands were run recently?)
    "by_intent": {
        "open_application": [
            {"app": "chrome", "time": "4:30 PM", "ago": "5 min"},
            {"app": "vscode", "time": "4:25 PM", "ago": "10 min"},
        ],
        "volume_control": [
            {"value": 65, "direction": "up", "time": "4:28 PM"},
        ],
    },
    
    # Index 2: By app name (when was each app last used?)
    "by_app": {
        "chrome": {"last_opened": "4:30 PM", "last_closed": None, "status": "running"},
        "vscode": {"last_opened": "4:25 PM", "last_closed": None, "status": "running"},
        "spotify": {"last_opened": "3:00 PM", "last_closed": "4:00 PM", "status": "closed"},
    },
    
    # Index 3: By file path (recently accessed files)
    "recent_files": [
        {"path": "C:\\Users\\goura\\Documents\\resume.pdf", "action": "read", "time": "4:20 PM"},
        {"path": "E:\\Projects\\main.py", "action": "open", "time": "4:15 PM"},
    ],
    
    # Index 4: Frequency counter (most used commands)
    "frequency": {
        "open_application:chrome": 12,
        "volume_control:up": 8,
        "open_application:vscode": 6,
    },
    
    # Index 5: Time-bucketed (what happened in last hour?)
    "timeline": [
        {"time": "4:30 PM", "action": "Opened Chrome"},
        {"time": "4:28 PM", "action": "Volume set to 65%"},
        {"time": "4:25 PM", "action": "Opened VS Code"},
        # ... last 50 actions
    ]
}

Queries this handles (no DB, no LLM needed):
  "What did I open today?"       → by_intent["open_application"]
  "Is Chrome running?"           → by_app["chrome"]["status"]
  "What was my last file?"       → recent_files[0]
  "What's my most used app?"     → frequency (sorted)
  "What did I do 10 minutes ago?" → timeline (time filter)

Memory: ~10KB for 50 commands (negligible)
Lookup: O(1) for dict access, O(n) for timeline scan (n=50, instant)

Overflow policy:
  When warm index exceeds 50 entries:
  - Remove oldest entries
  - They're already persisted in cold storage (SQLite)
  - No data is ever lost
"""
```

### 4B.5 Context Builder — What Gets Sent to the LLM

```python
# src/context/context_builder.py — Conceptual Structure

"""
Context Builder — Minimal, Relevant Context for LLM

When a command DOES need the cloud LLM, we don't dump everything.
Instead, we build a MINIMAL context packet with only what's relevant.

Context Building Strategy:

1. ALWAYS INCLUDE (~200 tokens, always relevant):
   - Current system snapshot from hot cache
   - Last 3 exchanges from hot cache
   - Current active references (what "it"/"this" refers to)

2. CONDITIONALLY INCLUDE (only if query seems related):
   - Recent app history (if query mentions apps)
   - Recent file history (if query mentions files)
   - Frequency data (if query asks about patterns)
   - Timeline (if query asks about past actions)

3. RARELY INCLUDE (only for explicit history queries):
   - Cold storage query results
   - Pattern analysis results
   - User preferences

Relevance Detection (simple keyword matching, no ML needed):
  user_text contains "app"/"open"/"close"  → include by_app index
  user_text contains "file"/"document"      → include recent_files
  user_text contains "today"/"earlier"       → include timeline
  user_text contains "usually"/"often"       → include frequency
  user_text contains "history"/"past"        → query cold storage

Result: LLM prompt is typically 300-500 tokens of context, not 5000+.
This means:
  - Faster LLM response (less to process)
  - Cheaper (fewer input tokens)
  - More accurate (less noise for the LLM to filter through)
  - Lower latency (smaller payload over network)

Token Budget:
  ┌────────────────────────────────────┐
  │ Component         │ ~Tokens       │
  ├────────────────────────────────────┤
  │ System prompt     │ ~150          │
  │ System snapshot   │ ~80           │
  │ Last 3 exchanges  │ ~100          │
  │ Active refs       │ ~30           │
  │ Conditional ctx   │ ~50-200       │
  │ User command      │ ~20           │
  ├────────────────────────────────────┤
  │ TOTAL             │ ~400-600      │
  └────────────────────────────────────┘
  
  Compare to naive: sending last 50 commands = ~3000-5000 tokens
  Savings: 80-90% fewer tokens per LLM call
"""
```

### 4B.6 Memory System Configuration

```yaml
# Added to config/settings.yaml

memory:
  hot_cache:
    max_exchanges: 5              # Exchanges kept in hot memory
    ref_decay_seconds: 300        # Refs expire after 5 min of no use
    system_refresh_seconds: 5     # System snapshot refresh interval
    
  warm_index:
    max_entries: 50               # Commands kept in warm index
    max_recent_files: 20          # Recent files tracked
    max_frequency_entries: 30     # Top N frequent commands
    flush_to_cold_seconds: 300    # Sync to SQLite every 5 min
    
  cold_storage:
    database_path: "data/jarvis.db"
    max_history_entries: 10000    # Total commands stored
    auto_vacuum: true             # Keep DB file size small
    query_timeout_ms: 100         # Max time for a cold query
    
  context_builder:
    always_include_exchanges: 3   # Exchanges always sent to LLM
    max_conditional_tokens: 200   # Cap on conditional context
    max_total_tokens: 600         # Hard cap on total context
```

---

## 5. Phase 3: Context Awareness

This makes Jarvis intelligent about what you're doing.

### 5.1 System Context

```python
# src/context/system_context.py — Conceptual Structure

"""
System Context Provider

Continuously monitors and provides system state information.
Runs as a background poller (every 5 seconds) with in-memory cache.

Data Collected:
┌────────────────────────────────────────────────────────────────┐
│ Category          │ Data Points                                │
├────────────────────────────────────────────────────────────────┤
│ Active Window     │ Title, process name, PID, window rect      │
│ Running Processes │ Top 20 by CPU/RAM, process names, PIDs     │
│ System Resources  │ CPU %, RAM %, disk %, battery %, temp      │
│ Network           │ Connected WiFi name, IP, upload/download   │
│ Audio             │ Current volume, muted state, active device │
│ Display           │ Brightness, resolution, connected monitors │
│ Clipboard         │ Last copied text (first 200 chars)         │
│ Time              │ Current time, uptime, time zone             │
│ Recent Files      │ Last 10 accessed files (from Windows API)  │
│ USB Devices       │ Connected USB devices                      │
└────────────────────────────────────────────────────────────────┘

Design:
- Poll every 5 seconds (configurable)
- Cache results in memory (dict)
- Use psutil for process and system info
- Use win32gui for active window
- Only collect what's configured (conserve resources)
- Provide context as a formatted string for LLM injection

Context Format for LLM:
  "Current System State:
   - Active Window: Visual Studio Code - main.py
   - Top Processes: Chrome (450MB), VSCode (380MB), Spotify (120MB)
   - CPU: 23%, RAM: 78% (6.1/7.8 GB)
   - Battery: 67%, Charging
   - WiFi: HomeNetwork (45 Mbps)
   - Volume: 65%, Brightness: 80%
   - Last copied: 'def calculate_total():...'
   - Time: 4:30 PM, Wednesday"

This enables context-aware commands like:
- "Close the heaviest app" → knows Chrome is using most RAM
- "What am I working on?" → knows active window is VSCode with main.py
- "Is my battery OK?" → knows battery level and charging state
- "Paste what I just copied" → knows clipboard content
"""
```

### 5.2 Session Context (Conversation Memory)

```python
# src/context/session_context.py — Conceptual Structure

"""
Session Context — Short-Term Conversation Memory

Maintains context within a single Jarvis session for multi-turn conversations.

Example Multi-Turn:
  User: "Open Chrome"
  Jarvis: "Chrome is open."
  User: "Now open YouTube in it"          ← Knows "it" = Chrome
  Jarvis: "Opening YouTube in Chrome."
  User: "Make it full screen"              ← Knows "it" = Chrome window
  Jarvis: "Chrome is now full screen."

Implementation:
- Store last N exchanges (default: 10)
- Each exchange: {user_text, intent, entities, result, timestamp}
- Resolve pronouns using recent context:
  - "it" → last mentioned application/file/window
  - "that" → last action result
  - "there" → last mentioned location/path
  - "this" → currently active window/file
  
- Session resets on:
  - Explicit "forget" command
  - After 10 minutes of inactivity
  - On Jarvis restart

Data Structure:
  session = {
    "exchanges": [
      {
        "timestamp": "2026-05-29T16:30:00",
        "user_text": "Open Chrome",
        "intent": "open_application",
        "entities": {"app_name": "chrome"},
        "result": "success",
        "referenced_objects": ["chrome"]
      },
      ...
    ],
    "active_references": {
      "last_app": "chrome",
      "last_file": null,
      "last_window": "Google Chrome",
      "last_action": "open_application"
    }
  }

Memory Budget: < 1MB (text-only, last 10 exchanges)
"""
```

---

## 6. Phase 4: Intelligence Layer (NLU + LLM)

The brain of Jarvis — understanding what the user wants.

### 6.1 Two-Tier NLU Architecture

```
User Text ──▶ Tier 1: Local Intent Classifier (fast, free, offline)
                 │
                 ├── Matched? → Execute immediately (<100ms)
                 │
                 └── Not matched? → Tier 2: Cloud LLM (smart, ~1-2s)
                                       │
                                       └── Parse LLM response → Execute
```

### 6.2 Tier 1: Local Intent Classifier

```python
# src/nlu/intent_classifier.py — Conceptual Structure

"""
Rule-Based Intent Classifier (Tier 1 — Local, Instant)

Uses pattern matching and keyword extraction to handle common commands
without any API call. Handles ~80% of typical commands.

Pattern Matching Strategy:
1. Normalize text (lowercase, remove filler words)
2. Match against regex patterns for each intent
3. Extract entities (app name, file name, value, etc.)
4. Return intent + entities + confidence score

Pattern Registry (defined in commands.yaml):

  open_application:
    patterns:
      - "open {app_name}"
      - "launch {app_name}"
      - "start {app_name}"
      - "run {app_name}"
    examples:
      - "open chrome"
      - "launch visual studio code"
      - "start spotify"
    
  close_application:
    patterns:
      - "close {app_name}"
      - "quit {app_name}"
      - "exit {app_name}"
      - "kill {app_name}"
    
  volume_control:
    patterns:
      - "set volume to {value}"
      - "volume {direction}"          # up/down
      - "increase volume"
      - "decrease volume"
      - "mute"
      - "unmute"
      - "volume {value} percent"
    
  brightness_control:
    patterns:
      - "set brightness to {value}"
      - "brightness {direction}"
      - "increase brightness"
      - "decrease brightness"
    
  search_web:
    patterns:
      - "search for {query}"
      - "google {query}"
      - "look up {query}"
      - "search {query}"
    
  system_info:
    patterns:
      - "battery status"
      - "how much battery"
      - "system status"
      - "what time is it"
      - "what's the time"
    
  file_operations:
    patterns:
      - "open file {file_name}"
      - "find {file_name}"
      - "search for file {file_name}"
      - "create file {file_name}"
      - "read {file_name}"
    
  window_management:
    patterns:
      - "minimize {target}"
      - "maximize {target}"
      - "switch to {app_name}"
      - "show desktop"
      - "minimize all"
    
  power_commands:
    patterns:
      - "lock screen"
      - "lock computer"
      - "shutdown"
      - "shut down"
      - "restart"
      - "sleep"
      - "hibernate"

Entity Extraction:
  - {app_name}: fuzzy matched against known apps list
  - {value}: numeric extraction (regex: \d+)
  - {direction}: "up"/"down"/"increase"/"decrease"
  - {file_name}: everything after keyword, fuzzy matched against recent files
  - {query}: everything after search keyword
  - {target}: "this", "all", or specific window title

Confidence Scoring:
  - Exact pattern match: 0.95
  - Fuzzy pattern match (>80%): 0.7-0.9
  - Partial match: 0.4-0.6
  - No match: 0.0

Threshold: If confidence < 0.6, escalate to Tier 2 (LLM)

Performance: < 10ms per classification (pure Python, no ML model)
"""
```

### 6.3 Tier 2: Cloud LLM Integration

```python
# src/nlu/llm_client.py — Conceptual Structure

"""
Cloud LLM Client (Tier 2 — Smart, for complex commands)

Used when the local intent classifier can't handle the command.
Sends the user's text + system context to a cloud LLM and parses
the structured response.

Supported LLMs (in preference order):
1. Google Gemini (generous free tier, fast)
2. OpenAI GPT-4o-mini (cheap, very capable)
3. Anthropic Claude (excellent instruction following)
4. Groq (ultra-fast inference, free tier)

System Prompt for Jarvis LLM:
  '''
  You are Jarvis, an AI assistant that controls a Windows laptop.
  Given a user command and the current system state, respond with
  a JSON object containing the action to take.
  
  Available actions:
  - open_app: {app_name: str}
  - close_app: {app_name: str}
  - set_volume: {value: int}  # 0-100
  - set_brightness: {value: int}  # 0-100
  - open_file: {path: str}
  - search_file: {query: str, location: str}
  - web_search: {query: str}
  - type_text: {text: str}
  - key_press: {keys: str}  # e.g., "ctrl+c"
  - minimize_window: {target: str}
  - maximize_window: {target: str}
  - switch_window: {target: str}
  - screenshot: {}
  - lock_screen: {}
  - shutdown: {delay_seconds: int}
  - restart: {}
  - sleep: {}
  - read_file: {path: str}
  - clipboard_copy: {text: str}
  - clipboard_paste: {}
  - multi_step: {steps: [action1, action2, ...]}
  - speak: {text: str}  # just respond verbally
  - unknown: {message: str}  # can't understand
  
  Current system state will be provided.
  Always respond with valid JSON. For multi-step commands, use multi_step.
  '''

Example Complex Commands → LLM Responses:
  
  "Play some music on YouTube"
  → {
      "action": "multi_step",
      "steps": [
        {"action": "open_app", "app_name": "chrome"},
        {"action": "web_search", "query": "youtube.com"},
        {"action": "speak", "text": "Opening YouTube for music"}
      ]
    }
  
  "Find my resume and email it to John"
  → {
      "action": "multi_step", 
      "steps": [
        {"action": "search_file", "query": "resume", "location": "Documents"},
        {"action": "speak", "text": "I found your resume. 
         Email integration is not yet configured."}
      ]
    }
  
  "What's the heaviest app running?"
  → Uses system context to check process list
  → {"action": "speak", "text": "Chrome is using the most memory at 450MB."}

Rate Limiting & Caching:
- Cache identical queries for 5 minutes
- Rate limit: max 30 requests/minute
- Track monthly usage to stay within free tiers
- Graceful fallback to local classifier if API is down

Dependencies:
- google-generativeai (pip install google-generativeai) — for Gemini
- openai (pip install openai) — for OpenAI/compatible APIs
- httpx — for raw HTTP calls to any API

Configuration (.env):
  GEMINI_API_KEY=your_key_here
  OPENAI_API_KEY=your_key_here  # optional
  LLM_PROVIDER=gemini            # gemini, openai, groq
  LLM_MODEL=gemini-2.0-flash     # fast and capable
  LLM_MAX_TOKENS=256
  LLM_TEMPERATURE=0.1            # low temperature for deterministic commands
"""
```

### 6.4 Entity Extractor

```python
# src/nlu/entity_extractor.py — Conceptual Structure

"""
Entity Extractor

Pulls structured data from user commands:
- Application names → fuzzy matched against known apps
- File names/paths → pattern detection + fuzzy search
- Numbers → regex extraction
- Time expressions → "in 5 minutes", "at 3pm", "tomorrow"
- Directions → "up", "down", "left", "right"
- Relative references → "this", "that", "it", "the other one"

Uses a combination of:
1. Regex patterns for structured data (numbers, times)
2. rapidfuzz for fuzzy name matching
3. Session context for pronoun resolution
4. spaCy (optional, heavier) for advanced NER

Keeping it lightweight: Start with regex + rapidfuzz only.
Add spaCy only if accuracy is insufficient.
"""
```

---

## 7. Phase 5: Text-to-Speech Response

### 7.1 TTS Architecture

```python
# src/tts/tts_manager.py — Conceptual Structure

"""
TTS Manager — Gives Jarvis a Voice

Strategy:
1. Primary: Edge TTS (cloud, free, incredibly natural voices)
2. Fallback: Piper TTS (local, offline, decent quality)

Edge TTS:
- Uses Microsoft's neural TTS engine (same as Edge browser read-aloud)
- Completely free, no API key needed
- Excellent voice quality (near-human)
- Requires internet
- Latency: ~300-500ms for short phrases
- Library: edge-tts (pip install edge-tts)

Recommended Voices:
  - en-US-GuyNeural       (male, professional — Jarvis-like!)
  - en-US-ChristopherNeural (male, warm)
  - en-US-JennyNeural     (female, clear)
  - en-GB-RyanNeural      (male, British — very Jarvis!)
  
Piper TTS (Offline Fallback):
- Open-source, runs locally
- ~50-100MB for model
- Good quality, not quite as natural
- Zero latency dependency on internet
- Library: piper-tts

Audio Playback:
- Use sounddevice or pygame.mixer for audio playback
- Support interrupt (user speaks while Jarvis is talking → stop TTS)
- Audio queue for back-to-back responses

Implementation Flow:
  Response text → TTS engine → Audio bytes → Audio player → Speaker

Configuration (settings.yaml):
  tts:
    primary_engine: "edge_tts"
    fallback_engine: "piper"
    voice: "en-GB-RyanNeural"       # British male = Jarvis vibes
    rate: "+10%"                     # Slightly faster than normal
    volume: "+0%"                    # Normal volume
    pitch: "+0Hz"                    # Normal pitch
    
Audio Output:
  output:
    device: "default"               # or specific device name
    sample_rate: 22050
    interrupt_on_wake: true          # stop speaking if user says wake word
"""
```

---

## 8. Phase 6: Plugin & Extension System

### 8.1 Plugin Architecture

```python
# src/plugins/plugin_loader.py — Conceptual Structure

"""
Plugin System — Extensible Command Architecture

Allows adding new capabilities without modifying core code.

Plugin Structure:
  plugins/
  ├── email_plugin.py
  ├── spotify_plugin.py
  └── custom_plugin.py

Each plugin must implement:
  class MyPlugin:
      name = "my_plugin"
      description = "What it does"
      version = "1.0"
      
      commands = {
          "intent_name": {
              "patterns": ["pattern1 {entity}", "pattern2"],
              "handler": "method_name",
              "description": "What this command does",
              "confirmation_required": False
          }
      }
      
      def setup(self, jarvis_context):
          '''Called when plugin loads. Receives reference to core systems.'''
          pass
      
      async def method_name(self, entities: dict) -> CommandResult:
          '''Handler for the command.'''
          pass
      
      def teardown(self):
          '''Called when plugin unloads.'''
          pass

Plugin Loading:
  1. Scan plugins/ directory for .py files
  2. Import each module
  3. Find classes implementing the plugin interface
  4. Register their commands with the command registry
  5. Call setup() with jarvis context

Built-in Plugins to Create:
  ┌────────────────────┬──────────────────────────────────────┐
  │ Plugin             │ Features                             │
  ├────────────────────┼──────────────────────────────────────┤
  │ email_plugin       │ Read/send emails (IMAP/SMTP)         │
  │ calendar_plugin    │ Check schedule, create events         │
  │ music_plugin       │ Control Spotify/system media          │
  │ notes_plugin       │ Quick note taking, reading notes      │
  │ weather_plugin     │ Current weather via free API          │
  │ reminder_plugin    │ Set timed reminders                   │
  │ calculator_plugin  │ Math calculations                     │
  │ dictionary_plugin  │ Word definitions, translations        │
  │ news_plugin        │ Headlines from RSS/API                │
  └────────────────────┴──────────────────────────────────────┘
"""
```

---

## 9. Phase 7: Memory & Learning

### 9.1 Database Schema

```sql
-- data/jarvis.db — SQLite Schema

-- Command History: Every command Jarvis processes
CREATE TABLE command_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    user_text TEXT NOT NULL,              -- Raw transcribed text
    intent TEXT,                          -- Classified intent
    entities TEXT,                        -- JSON of extracted entities
    confidence REAL,                      -- Classification confidence
    tier_used TEXT,                       -- "local" or "cloud"
    execution_result TEXT,               -- "success", "failure", "cancelled"
    execution_time_ms INTEGER,           -- How long execution took
    error_message TEXT                   -- If failed, why
);

-- Application Usage: Track which apps user opens most
CREATE TABLE app_usage (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    app_name TEXT NOT NULL,
    action TEXT NOT NULL,                 -- "open", "close", "switch_to"
    duration_seconds INTEGER             -- How long app was used (if tracked)
);

-- User Preferences: Learned preferences
CREATE TABLE user_preferences (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    learned_from TEXT,                   -- "explicit" or "inferred"
    confidence REAL DEFAULT 1.0,
    last_updated DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Frequently Used Commands: For quick-access optimization
CREATE VIEW frequent_commands AS
SELECT 
    intent,
    entities,
    COUNT(*) as usage_count,
    MAX(timestamp) as last_used
FROM command_history
WHERE execution_result = 'success'
GROUP BY intent, entities
ORDER BY usage_count DESC
LIMIT 50;

-- Time-based Patterns: What user does at certain times
CREATE VIEW time_patterns AS
SELECT 
    strftime('%H', timestamp) as hour,
    intent,
    entities,
    COUNT(*) as frequency
FROM command_history
WHERE execution_result = 'success'
GROUP BY hour, intent, entities
HAVING frequency > 3
ORDER BY hour, frequency DESC;
```

### 9.2 Learning Module

```python
# src/memory/learning.py — Conceptual Structure

"""
Learning Module — Pattern Recognition

Analyzes command history to learn user patterns and provide proactive suggestions.

Learning Capabilities:
1. Frequently used commands → Create shortcuts
2. Time-based patterns → "You usually open Chrome around this time"
3. Command sequences → Detect common multi-step workflows
4. App association → "When you open VSCode, you usually also open Terminal"
5. Error correction → Learn from user corrections

Example Learned Patterns:
  - User opens Chrome + Spotify every morning at 9 AM
  - User always adjusts volume to 40% when connecting headphones
  - User searches for files in Documents folder 80% of the time
  - After opening VSCode, user usually opens terminal within 2 minutes

Proactive Suggestions (Future):
  "Good morning! Would you like me to open Chrome and Spotify 
   like you usually do?"
  
Implementation:
  - Query SQLite views for patterns
  - Run pattern analysis on startup and every hour
  - Store detected patterns in user_preferences table
  - Suggest (don't auto-execute) learned patterns

Privacy:
  - All data stored locally in SQLite
  - User can clear history anytime: "Jarvis, forget everything"
  - Option to disable learning entirely in settings
"""
```

---

## 10. Phase 8: UI & System Tray

### 10.1 System Tray Icon

```python
# src/ui/system_tray.py — Conceptual Structure

"""
System Tray Icon — Minimal, Non-Intrusive UI

Jarvis lives in the system tray (bottom-right icon area).
No heavy GUI — just a tray icon with a right-click menu.

Library: pystray (pip install pystray)

Tray Menu:
  ┌────────────────────────┐
  │ 🟢 Jarvis - Listening  │  ← Status indicator
  ├────────────────────────┤
  │ 🎤 Toggle Listening    │
  │ ⚙️ Settings            │  → Opens settings.yaml in editor
  │ 📊 System Status       │  → Shows tooltip with stats
  │ 📜 Command History     │  → Opens log viewer
  │ 🔇 Mute Responses      │  → Toggle TTS
  │ ─────────────────────  │
  │ ❌ Quit Jarvis         │
  └────────────────────────┘

Status Icons:
  🟢 Green  = Idle, listening for wake word
  🔵 Blue   = Actively listening to command
  🟡 Yellow = Processing command
  🔴 Red    = Error / microphone unavailable
  ⚫ Gray   = Paused / muted

Windows Toast Notifications:
  - Use win10toast or plyer for native Windows notifications
  - Show notifications for:
    - Command confirmation (optional, configurable)
    - Errors and failures
    - Long-running task completion
    - Proactive suggestions
"""
```

---

## 11. Resource Management & Performance Tracking

### 11.1 Memory Management Strategy

```python
# src/core/resource_monitor.py — Conceptual Structure

"""
Resource Monitor — Keeping Jarvis Lightweight

The #1 priority: Don't slow down the user's laptop.

Strategies:
1. LAZY LOADING
   - Don't load Whisper model until first command
   - Don't load TTS engine until first response
   - Don't load plugins until first relevant command
   
2. AGGRESSIVE UNLOADING
   - Unload Whisper model after 60s of inactivity
   - Unload TTS engine after 30s of silence
   - Use gc.collect() after unloading
   - Use del + gc.collect() for large objects
   
3. SELF-MONITORING
   - Track own process memory (psutil.Process().memory_info())
   - If own RAM > 400MB, trigger cleanup
   - If system RAM < 500MB free, enter low-memory mode:
     a. Unload all optional models
     b. Switch to cloud-only STT/TTS
     c. Reduce context polling frequency
     d. Warn user
   
4. PROCESS PRIORITY
   - Set Jarvis process to BELOW_NORMAL priority
   - Prevent Jarvis from competing with user's active apps
   - Use: psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)

5. STARTUP OPTIMIZATION
   - Only load: wake word detector + event bus + config
   - Everything else loads on first use
   - Target: < 3 second startup, < 80MB initial RAM

Memory Budget:
┌──────────────────────────────────────────────────────────┐
│ Component              │ Load    │ Active  │ Idle/Unload │
├──────────────────────────────────────────────────────────┤
│ Python + Core          │ Always  │ 80MB    │ 80MB        │
│ Wake Word              │ Always  │ 25MB    │ 25MB        │
│ Audio Capture          │ On wake │ 10MB    │ 0MB         │
│ Whisper STT            │ On use  │ 150MB   │ 0MB (unload)│
│ Edge TTS               │ On use  │ 5MB     │ 0MB         │
│ Piper TTS              │ Fallback│ 100MB   │ 0MB (unload)│
│ Context Monitor        │ Always  │ 15MB    │ 15MB        │
│ SQLite + Cache         │ Always  │ 10MB    │ 10MB        │
│ Plugins (loaded)       │ On use  │ 5-20MB  │ 0MB         │
├──────────────────────────────────────────────────────────┤
│ TOTAL (idle)           │         │         │ ~130MB      │
│ TOTAL (active command) │         │ ~300MB  │             │
│ TOTAL (peak)           │         │ ~400MB  │             │
└──────────────────────────────────────────────────────────┘
"""
```

### 11.2 Real-Time Resource Consumption Tracker

**Purpose:** Track, log, and expose Jarvis's own resource consumption at all times so you can monitor performance, detect regressions, and optimize.

```python
# src/core/performance_tracker.py — Conceptual Structure

"""
Performance Tracker — Live Resource Consumption Monitoring

This module runs alongside Jarvis and continuously tracks:
- Per-component RAM usage
- Per-component CPU usage  
- Per-command latency breakdown
- Cumulative session statistics
- System impact (how much Jarvis is affecting overall system)

═══════════════════════════════════════════════════════════════
  WHAT IT TRACKS (sampled every 2 seconds)
═══════════════════════════════════════════════════════════════

1. PROCESS-LEVEL METRICS (via psutil.Process())
   - RSS (Resident Set Size) — actual RAM used
   - VMS (Virtual Memory Size) — total virtual memory
   - CPU percent (own process)
   - Thread count
   - Open file handles
   - I/O read/write bytes

2. PER-COMMAND METRICS (instrumented via decorators)
   Every command execution records:
   ┌──────────────────────────────────────────────────────┐
   │ Metric              │ Example Value                  │
   ├──────────────────────────────────────────────────────┤
   │ command_id           │ "cmd_20260529_163045_001"      │
   │ user_text            │ "open chrome"                  │
   │ timestamp            │ 2026-05-29T16:30:45            │
   │ wake_to_listen_ms    │ 85                             │
   │ audio_capture_ms     │ 2340                           │
   │ stt_engine           │ "whisper_base"                 │
   │ stt_latency_ms       │ 1450                           │
   │ stt_confidence       │ 0.92                           │
   │ nlu_tier             │ "local" or "cloud_llm"         │
   │ nlu_latency_ms       │ 8 (local) or 1200 (cloud)      │
   │ execution_latency_ms │ 340                            │
   │ tts_latency_ms       │ 680                            │
   │ total_latency_ms     │ 4903                           │
   │ ram_before_mb        │ 135                            │
   │ ram_peak_mb          │ 312                            │
   │ ram_after_mb         │ 142                            │
   │ cpu_peak_percent     │ 18.5                           │
   │ gpu_used             │ true                           │
   │ gpu_vram_mb          │ 890                            │
   └──────────────────────────────────────────────────────┘

3. SESSION AGGREGATE STATS
   - Session uptime
   - Total commands processed
   - Average response time
   - Peak RAM usage
   - Average idle RAM
   - Commands per hour
   - Cloud API calls made (and cost estimate)
   - Error count and error rate

4. SYSTEM IMPACT METRICS
   - System total RAM and Jarvis percentage
   - System CPU and Jarvis percentage  
   - Comparison: system responsiveness with/without Jarvis

═══════════════════════════════════════════════════════════════
  HOW IT WORKS
═══════════════════════════════════════════════════════════════

A. Background Sampler Thread:
   - Runs every 2 seconds
   - Captures: RAM, CPU, thread count, I/O
   - Stores in a circular buffer (last 1800 samples = 1 hour)
   - Writes to SQLite every 60 seconds (batch insert)

B. Command Instrumentation (Decorator Pattern):
   @track_performance
   async def execute_command(intent, entities):
       ...  # The decorator wraps this and records all timings
   
   The decorator:
   1. Records RAM before execution
   2. Starts a high-resolution timer
   3. Runs the command
   4. Records RAM after and peak during
   5. Logs everything to the perf_metrics table

C. Performance Dashboard (CLI + File):
   - `python -m src.core.performance_tracker --dashboard`
   - Prints live dashboard to console:
   
   ╔══════════════════════════════════════════════════════╗
   ║          JARVIS V-01 PERFORMANCE DASHBOARD          ║
   ╠══════════════════════════════════════════════════════╣
   ║ Uptime: 3h 42m │ Commands: 47 │ Errors: 1 (2.1%)   ║
   ╠══════════════════════════════════════════════════════╣
   ║ RAM                                                 ║
   ║  Current:  142 MB  │ Peak: 385 MB │ Avg Idle: 138 MB║
   ║  Budget:   400 MB  │ Status: ✅ WITHIN BUDGET       ║
   ║  ████████░░░░░░░░░░░░ 35.5% of budget               ║
   ╠══════════════════════════════════════════════════════╣
   ║ CPU                                                 ║
   ║  Current:  0.8%    │ Peak: 22.1%  │ Avg: 1.2%       ║
   ║  Budget:   15%     │ Status: ✅ WITHIN BUDGET       ║
   ╠══════════════════════════════════════════════════════╣
   ║ LATENCY (last 10 commands)                          ║
   ║  Avg Total:    1.8s   │ Avg STT:  1.2s              ║
   ║  Avg NLU:      0.01s  │ Avg TTS:  0.5s              ║
   ║  Fastest:      0.4s   │ Slowest:  4.2s              ║
   ╠══════════════════════════════════════════════════════╣
   ║ CLOUD API USAGE                                     ║
   ║  LLM Calls: 12 │ STT Calls: 3 │ Est. Cost: $0.00   ║
   ╠══════════════════════════════════════════════════════╣
   ║ LOADED MODULES                                      ║
   ║  ● Wake Word (25MB)  ● Context (15MB)               ║
   ║  ○ Whisper (unloaded) ○ Piper (unloaded)            ║
   ╚══════════════════════════════════════════════════════╝

D. Performance Log File:
   - Writes daily summary to data/logs/perf_YYYY-MM-DD.json
   - JSON format for easy parsing and charting
   - Includes hourly breakdowns
   - Auto-rotates (keep last 30 days)

E. Voice-Queryable:
   - "Hey Jarvis, how's your performance?"
   - "Hey Jarvis, how much RAM are you using?"
   - "Hey Jarvis, what was your average response time today?"
   → Reads from tracker and speaks the answer

═══════════════════════════════════════════════════════════════
  DATABASE TABLE
═══════════════════════════════════════════════════════════════

CREATE TABLE perf_samples (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    ram_rss_mb REAL,
    ram_vms_mb REAL,
    cpu_percent REAL,
    thread_count INTEGER,
    io_read_bytes INTEGER,
    io_write_bytes INTEGER,
    system_ram_free_mb REAL,
    system_cpu_percent REAL
);

CREATE TABLE perf_commands (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    command_id TEXT UNIQUE,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    user_text TEXT,
    intent TEXT,
    wake_to_listen_ms INTEGER,
    audio_capture_ms INTEGER,
    stt_engine TEXT,
    stt_latency_ms INTEGER,
    stt_confidence REAL,
    nlu_tier TEXT,
    nlu_latency_ms INTEGER,
    execution_latency_ms INTEGER,
    tts_latency_ms INTEGER,
    total_latency_ms INTEGER,
    ram_before_mb REAL,
    ram_peak_mb REAL,
    ram_after_mb REAL,
    cpu_peak_percent REAL,
    gpu_used BOOLEAN DEFAULT FALSE,
    gpu_vram_mb REAL,
    success BOOLEAN DEFAULT TRUE,
    error_message TEXT
);

-- Daily summary view
CREATE VIEW daily_performance AS
SELECT
    DATE(timestamp) as date,
    COUNT(*) as total_commands,
    AVG(total_latency_ms) as avg_latency_ms,
    MAX(ram_peak_mb) as peak_ram_mb,
    AVG(ram_before_mb) as avg_idle_ram_mb,
    SUM(CASE WHEN nlu_tier = 'cloud_llm' THEN 1 ELSE 0 END) as cloud_calls,
    SUM(CASE WHEN success = 0 THEN 1 ELSE 0 END) as errors,
    AVG(stt_latency_ms) as avg_stt_ms,
    AVG(tts_latency_ms) as avg_tts_ms
FROM perf_commands
GROUP BY DATE(timestamp);

═══════════════════════════════════════════════════════════════
  ALERTING
═══════════════════════════════════════════════════════════════

The tracker fires alerts (via event bus) when:
- RAM exceeds 80% of budget (320MB) → WARNING
- RAM exceeds 100% of budget (400MB) → CRITICAL → trigger cleanup
- CPU sustained > 10% for 30+ seconds → WARNING
- Command latency > 5 seconds → WARNING
- Memory leak detected (RAM trend upward over 30 min) → WARNING
- Error rate > 10% in last 20 commands → WARNING

Alert actions:
- Log to file
- Windows toast notification
- Speak alert if configured
- Auto-trigger cleanup for RAM alerts
"""
```

### 11.3 Performance Tracking Configuration

```yaml
# Added to config/settings.yaml

performance:
  enabled: true
  sample_interval_seconds: 2        # How often to sample process metrics
  db_flush_interval_seconds: 60     # How often to write samples to SQLite
  circular_buffer_size: 1800        # Samples to keep in memory (1 hour at 2s)
  log_daily_summary: true           # Write daily JSON summary
  log_retention_days: 30            # Auto-delete old perf logs
  command_instrumentation: true     # Track per-command latency breakdown
  
  alerts:
    ram_warning_percent: 80         # % of budget (400MB) 
    ram_critical_percent: 100
    cpu_warning_sustained: 10       # % CPU sustained for 30s
    latency_warning_ms: 5000        # Single command warning
    error_rate_warning: 0.10        # 10% error rate
    notify_voice: false             # Speak alerts aloud
    notify_toast: true              # Windows toast notification
    
  dashboard:
    refresh_rate_seconds: 1         # CLI dashboard refresh
    show_on_startup: false          # Auto-open dashboard on start
```

---

## 12. Security, Safety & OS Protection

### 12.1 Core Safety Philosophy

**Jarvis MUST NOT be able to damage the operating system, corrupt user data, or execute arbitrary code.** This is enforced at the architecture level, not just by "being careful."

### 12.2 Strict Command Whitelist Architecture

```python
# src/core/safety_sandbox.py — Conceptual Structure

"""
Safety Sandbox — OS Protection Layer

Design Principle: WHITELIST, NOT BLACKLIST.

Jarvis does NOT have a general "run any command" capability.
Instead, every system operation goes through a sandboxed executor
that ONLY permits pre-defined, audited operations.

═══════════════════════════════════════════════════════════════
  ARCHITECTURE: No Raw Shell Access
═══════════════════════════════════════════════════════════════

CRITICAL RULE:
  Jarvis NEVER calls subprocess.run() with user-provided strings.
  Jarvis NEVER calls os.system().
  Jarvis NEVER calls eval() or exec().
  Jarvis NEVER constructs shell commands from user input.

Instead, every action is a pre-written Python function that uses
target-specific APIs (not shell commands) wherever possible:

  ┌──────────────────────────────────────────────────────────┐
  │ WRONG (vulnerable):                                      │
  │   subprocess.run(f"taskkill /IM {user_input}")           │
  │   os.system(f"shutdown /s /t {user_input}")              │
  │   eval(user_text)                                        │
  │                                                          │
  │ RIGHT (safe):                                            │
  │   psutil.Process(pid).terminate()  # API, not shell      │
  │   os.startfile(validated_path)     # OS API              │
  │   volume.SetMasterVolumeLevelScalar(clamped_value)       │
  └──────────────────────────────────────────────────────────┘

═══════════════════════════════════════════════════════════════
  THE WHITELIST: Every Permitted Operation
═══════════════════════════════════════════════════════════════

Tier 🟢 SAFE (execute immediately, no confirmation):
  ┌──────────────────────────────────────────────────────────┐
  │ Action              │ Implementation        │ Risk      │
  ├──────────────────────────────────────────────────────────┤
  │ Open application    │ os.startfile()         │ None      │
  │ Adjust volume       │ pycaw COM API          │ None      │
  │ Adjust brightness   │ WMI / sbc library      │ None      │
  │ Get system status   │ psutil (read-only)     │ None      │
  │ Read file content   │ open(path, 'r')        │ None      │
  │ Take screenshot     │ mss library            │ None      │
  │ Switch window       │ win32gui API           │ None      │
  │ Minimize/maximize   │ pygetwindow API        │ None      │
  │ Get time/date       │ datetime module        │ None      │
  │ Web search          │ HTTP GET to search API │ None      │
  │ Read clipboard      │ win32clipboard (read)  │ None      │
  │ List processes      │ psutil (read-only)     │ None      │
  │ Battery status      │ psutil (read-only)     │ None      │
  │ Network status      │ psutil (read-only)     │ None      │
  └──────────────────────────────────────────────────────────┘

Tier 🟡 CAUTION (verbal confirmation required):
  ┌──────────────────────────────────────────────────────────┐
  │ Action              │ Implementation        │ Risk      │
  ├──────────────────────────────────────────────────────────┤
  │ Close application   │ WM_CLOSE message       │ Data loss │
  │ Write to file       │ open(path, 'w')        │ Overwrite │
  │ Create file         │ open(path, 'x')        │ Low       │
  │ Send email          │ SMTP (plugin)          │ Medium    │
  │ Toggle WiFi         │ netsh (pre-built cmd)  │ Medium    │
  │ Toggle Bluetooth    │ PowerShell (pre-built) │ Medium    │
  │ Kill process        │ psutil.terminate()     │ Data loss │
  │ Type text           │ pyautogui.write()      │ Medium    │
  │ Key combination     │ pyautogui.hotkey()     │ Medium    │
  │ Write clipboard     │ pyperclip.copy()       │ Low       │
  │ Lock screen         │ LockWorkStation API    │ Low       │
  └──────────────────────────────────────────────────────────┘

Tier 🔴 DANGEROUS (double verbal confirmation: "Are you sure?"):
  ┌──────────────────────────────────────────────────────────┐
  │ Action              │ Implementation        │ Risk      │
  ├──────────────────────────────────────────────────────────┤
  │ Delete file         │ send2trash (recycle)   │ Data loss │
  │ Shutdown            │ ExitWindowsEx API      │ High      │
  │ Restart             │ ExitWindowsEx API      │ High      │
  │ Sleep / Hibernate   │ SetSuspendState API    │ Medium    │
  │ Clear history       │ SQLite DELETE          │ Medium    │
  │ Move files          │ shutil.move()          │ Medium    │
  │ Rename files        │ os.rename()            │ Medium    │
  └──────────────────────────────────────────────────────────┘

Tier ⛔ PERMANENTLY BLOCKED (not implemented, cannot be triggered):
  ┌──────────────────────────────────────────────────────────┐
  │ Action                          │ Why                   │
  ├──────────────────────────────────────────────────────────┤
  │ subprocess.run(user_string)     │ Arbitrary code exec   │
  │ os.system(anything)             │ Shell injection risk  │
  │ eval() / exec()                 │ Code injection        │
  │ Registry edit (winreg)          │ OS corruption risk    │
  │ Format / diskpart               │ Destructive, no undo  │
  │ Service start/stop              │ System stability      │
  │ Driver install/remove           │ Hardware risk         │
  │ User account management         │ Security boundary     │
  │ Firewall rule changes           │ Security boundary     │
  │ Disable Windows Defender        │ Security boundary     │
  │ Task Scheduler modification     │ Persistence attack    │
  │ Download and run executables    │ Malware vector        │
  │ PowerShell -ExecutionPolicy     │ Security bypass       │
  │ pip install (from user input)   │ Supply chain attack   │
  │ Environment variable changes    │ System-wide impact    │
  │ Startup folder modification     │ Persistence attack    │
  │ hosts file modification         │ Network hijacking     │
  │ Certificate store changes       │ Trust boundary        │
  └──────────────────────────────────────────────────────────┘

═══════════════════════════════════════════════════════════════
  INPUT VALIDATION & SANITIZATION
═══════════════════════════════════════════════════════════════

Every entity extracted from user speech goes through validation:

1. PATH VALIDATION:
   - Resolve to absolute path, then check:
   - Must be under user home directory (C:\Users\goura\)
   - Must NOT be in Windows, System32, Program Files, etc.
   - Must NOT contain path traversal (..\..\)
   - Must NOT target .exe, .bat, .cmd, .ps1, .vbs, .reg files
     for write/delete operations
   - Block UNC paths (\\server\share)
   - Block registry paths (HKLM:, HKCU:)

   ALLOWED directories for write/delete:
     C:\Users\goura\Desktop\
     C:\Users\goura\Documents\
     C:\Users\goura\Downloads\
     C:\Users\goura\Pictures\
     C:\Users\goura\Videos\
     C:\Users\goura\Music\
     E:\Projects\   (workspace)
     # Additional user-configured paths in settings.yaml

2. APP NAME VALIDATION:
   - Only launch apps from the known apps registry (apps.yaml)
   - Or apps discovered in Start Menu / Program Files
   - NEVER execute a raw path provided by voice input
   - Fuzzy match must exceed 70% confidence

3. NUMERIC VALIDATION:
   - Volume: clamp to 0-100
   - Brightness: clamp to 0-100
   - Timeout values: clamp to 0-3600 seconds
   - Never pass unclamped values to system APIs

4. TEXT VALIDATION (for typing/clipboard):
   - Max length: 1000 characters
   - Strip any control characters
   - No script injection (<script>, etc.)

═══════════════════════════════════════════════════════════════
  SUBPROCESS RULES (for the few cases where subprocess is needed)
═══════════════════════════════════════════════════════════════

Some operations (WiFi, Bluetooth) genuinely need subprocess.
Strict rules for those:

1. Commands are HARDCODED, never constructed from user input:
   ALLOWED_SUBPROCESS_COMMANDS = {
       "wifi_status":    ["netsh", "wlan", "show", "interfaces"],
       "wifi_list":      ["netsh", "wlan", "show", "networks"],
       "wifi_enable":    ["netsh", "interface", "set", "interface",
                          "Wi-Fi", "admin=enable"],
       "wifi_disable":   ["netsh", "interface", "set", "interface",
                          "Wi-Fi", "admin=disable"],
   }

2. NEVER use shell=True
3. NEVER interpolate user input into command arrays
4. Set timeout on all subprocess calls (max 10 seconds)
5. Capture and validate output, never display raw output to user
6. All subprocess commands are enumerated in safety_sandbox.py
   and nowhere else in the codebase

═══════════════════════════════════════════════════════════════
  LLM OUTPUT SAFETY
═══════════════════════════════════════════════════════════════

When the cloud LLM returns a command to execute:
1. Parse the JSON response
2. Validate that the "action" field is in the KNOWN_ACTIONS set
3. Validate all entity values through the same sanitization pipeline
4. If the LLM suggests an action not in the whitelist → REJECT
5. If the LLM returns raw shell commands → REJECT and log as anomaly
6. The LLM can NEVER introduce new action types at runtime

The LLM's response is treated as UNTRUSTED INPUT, same as voice input.
It must pass through the same validation pipeline.

═══════════════════════════════════════════════════════════════
  AUDIT LOG
═══════════════════════════════════════════════════════════════

Every action (including blocked ones) is logged:

CREATE TABLE safety_audit_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    action TEXT NOT NULL,
    tier TEXT NOT NULL,           -- 'safe', 'caution', 'dangerous', 'blocked'
    user_text TEXT,               -- Original voice command
    entities TEXT,                -- JSON of extracted entities
    validated BOOLEAN,            -- Did it pass validation?
    executed BOOLEAN,             -- Was it actually executed?
    blocked_reason TEXT,          -- If blocked, why?
    confirmation_given BOOLEAN    -- Did user confirm? (for caution/dangerous)
);

This creates a complete audit trail. If something goes wrong,
you can trace exactly what happened and why.
"""
```

### 12.3 Safety Configuration

```yaml
# Added to config/settings.yaml

safety:
  # Confirmation settings
  confirm_caution_actions: true       # Require verbal "yes" for 🟡 tier
  confirm_dangerous_actions: true     # Require "yes I'm sure" for 🔴 tier
  confirmation_timeout_seconds: 10    # Cancel if no confirmation in 10s
  
  # Path restrictions
  allowed_write_directories:          # Only these dirs allow write/delete
    - "C:\\Users\\goura\\Desktop"
    - "C:\\Users\\goura\\Documents"
    - "C:\\Users\\goura\\Downloads"
    - "C:\\Users\\goura\\Pictures"
    - "C:\\Users\\goura\\Videos"
    - "C:\\Users\\goura\\Music"
    - "E:\\Projects"
  
  blocked_file_extensions:            # Cannot write/delete these types
    - ".exe"
    - ".bat"
    - ".cmd"
    - ".ps1"
    - ".vbs"
    - ".reg"
    - ".sys"
    - ".dll"
    - ".msi"
  
  # File deletion safety
  use_recycle_bin: true               # send2trash, never permanent delete
  
  # LLM safety
  trust_llm_actions: false            # Always validate LLM output
  log_rejected_actions: true          # Log all blocked attempts
  
  # Emergency stop
  panic_phrase: "stop everything"     # Immediately halt all operations
  
  # Rate limiting (prevent runaway commands)
  max_commands_per_minute: 15
  max_dangerous_per_hour: 5
```

### 12.4 API Key Security

```
- Store all API keys in .env file (never in code)
- .env is gitignored
- Keys loaded via python-dotenv
- Never log API keys
- Never send API keys to LLM context
- Rotate keys if exposed
```

### 12.5 Audio Privacy

```
- Audio is processed and immediately discarded
- No audio recordings are saved to disk (unless explicitly requested)
- Transcribed text is logged only if settings.privacy.log_commands = true
- Wake word detection does NOT record — it only analyzes audio frames
- All processing happens locally unless cloud STT is selected
```

---

## 13. Configuration System

### 13.1 Main Configuration (settings.yaml)

```yaml
# config/settings.yaml

jarvis:
  name: "Jarvis"
  version: "1.0"
  language: "en"

wake_word:
  engine: "openwakeword"          # openwakeword, porcupine
  sensitivity: 0.5                # 0.0 (strict) to 1.0 (loose)
  cooldown_seconds: 2
  custom_model_path: null         # Path to custom wake word model

audio:
  sample_rate: 16000
  channels: 1
  chunk_size: 480
  vad_aggressiveness: 2           # 0-3
  silence_threshold_seconds: 1.5
  max_recording_seconds: 30
  input_device: null              # null = default, or device index/name
  output_device: null             

stt:
  primary_engine: "whisper_local"  # whisper_local, deepgram, google
  fallback_engine: "deepgram"
  whisper:
    model_size: "base"             # tiny, base, small
    device: "auto"                 # auto, cpu, cuda
    compute_type: "int8"           # int8, float16, float32
    language: "en"
    beam_size: 1
  cloud:
    provider: "deepgram"
    model: "nova-2"

nlu:
  local_confidence_threshold: 0.6  # Below this → use LLM
  llm:
    provider: "gemini"             # gemini, openai, groq
    model: "gemini-2.0-flash"
    max_tokens: 256
    temperature: 0.1
    timeout_seconds: 10
    max_retries: 2

tts:
  primary_engine: "edge_tts"       # edge_tts, piper
  fallback_engine: "piper"
  edge_tts:
    voice: "en-GB-RyanNeural"
    rate: "+10%"
    volume: "+0%"
    pitch: "+0Hz"
  piper:
    model: "en_US-lessac-medium"
    speaker_id: 0

context:
  polling_interval_seconds: 5
  max_clipboard_length: 200
  track_active_window: true
  track_processes: true
  track_system_resources: true

memory:
  database_path: "data/jarvis.db"
  max_history_entries: 10000
  session_memory_size: 10           # Last N exchanges
  session_timeout_minutes: 10
  enable_learning: true

resources:
  max_ram_mb: 400                   # Trigger cleanup above this
  min_system_free_ram_mb: 500       # Enter low-memory mode below this
  process_priority: "below_normal"  # below_normal, normal
  auto_unload_seconds: 60           # Unload models after inactivity

ui:
  system_tray: true
  notifications: true
  notification_duration_seconds: 3
  startup_greeting: true
  startup_sound: false

privacy:
  log_commands: true                # Log transcribed text to DB
  log_audio: false                  # Never save audio files
  send_context_to_llm: true        # Send system state to cloud LLM
  analytics: false                  # No telemetry

safety:
  confirm_close_apps: true
  confirm_file_write: true
  confirm_file_delete: true         # Double confirmation
  confirm_power_commands: true      # Double confirmation
  blocked_commands: ["format", "diskpart", "reg delete"]
  
logging:
  level: "INFO"                     # DEBUG, INFO, WARNING, ERROR
  file: "data/logs/jarvis.log"
  max_file_size_mb: 10
  backup_count: 3
```

---

## 14. Testing Strategy

### 14.1 Test Plan

```
┌────────────────────────────────────────────────────────────────┐
│ Test Category         │ What to Test                           │
├────────────────────────────────────────────────────────────────┤
│ Unit Tests            │                                        │
│  - Intent Classifier  │ All patterns match correctly           │
│  - Entity Extractor   │ Extracts app names, numbers, etc.      │
│  - Command Registry   │ Intents map to correct handlers        │
│  - App Launcher       │ Fuzzy matching works                   │
│  - System Settings    │ Volume/brightness values clamped 0-100 │
│  - Safety Classifier  │ Dangerous commands get flagged         │
│                       │                                        │
│ Integration Tests     │                                        │
│  - STT Pipeline       │ Audio bytes → text works               │
│  - NLU Pipeline       │ Text → intent + entities works         │
│  - Execution Pipeline │ Intent → system action works           │
│  - TTS Pipeline       │ Text → audio playback works            │
│  - Full Pipeline      │ Wake → Listen → Process → Respond      │
│                       │                                        │
│ Performance Tests     │                                        │
│  - Memory footprint   │ Idle < 150MB, Active < 400MB           │
│  - CPU usage          │ Idle < 1%, Active < 15%                │
│  - Response latency   │ Local < 500ms, Cloud < 3s              │
│  - Startup time       │ < 3 seconds                            │
│                       │                                        │
│ Stress Tests          │                                        │
│  - Rapid commands     │ 10 commands in 30 seconds              │
│  - Long sessions      │ Run for 8+ hours, check for leaks     │
│  - Low memory         │ System at 90% RAM usage                │
│  - No internet        │ Graceful fallback to offline mode      │
│                       │                                        │
│ Manual Tests          │                                        │
│  - Various accents    │ STT accuracy with your voice           │
│  - Noisy environment  │ Wake word and STT in noise             │
│  - Multi-step         │ Complex command chains                 │
│  - Context awareness  │ Pronoun resolution ("close it")        │
└────────────────────────────────────────────────────────────────┘
```

### 14.2 Benchmarking Script

```python
# scripts/benchmark.py — What to Measure

"""
Benchmark Script

Run this periodically to ensure Jarvis stays within performance budget.

Measurements:
1. Startup time (cold start to wake-word-ready)
2. Wake word detection latency (audio frame to event)
3. STT transcription time (audio to text)
4. Intent classification time (text to intent)
5. LLM response time (text to structured response)
6. TTS generation time (text to audio)
7. Full pipeline time (wake to response)
8. Idle memory usage
9. Peak memory usage during command
10. CPU usage during idle / active

Output: Table with all measurements + pass/fail against budget
"""
```

---

## 15. Deployment & Auto-Start

### 15.1 Installation Script

```python
# scripts/setup.py — First-Time Setup

"""
Setup Script Flow:
1. Check Python version (>= 3.11)
2. Create virtual environment
3. Install dependencies from pyproject.toml
4. Download Whisper model (tiny/base)
5. Download wake word model
6. Download Piper TTS model (if offline mode wanted)
7. Create config directory with default settings
8. Create data directory and SQLite database
9. Test microphone access
10. Test audio playback
11. Prompt for API keys (Gemini, optional others)
12. Create .env file
13. Run quick self-test
14. Create Start Menu shortcut (optional)
15. Set up auto-start (optional)
"""
```

### 15.2 Auto-Start Configuration

```
Method 1: Windows Task Scheduler (Recommended)
  - Create a scheduled task that runs on user login
  - Set to run with lowest privileges
  - Set to "Start in" the project directory
  - Command: pythonw.exe src/main.py (pythonw = no console window)

Method 2: Startup Folder Shortcut
  - Create .lnk shortcut in shell:startup
  - Points to: pythonw.exe <project_path>/src/main.py

Method 3: Windows Service (Advanced)
  - Use NSSM (Non-Sucking Service Manager)
  - Runs as a background service
  - Auto-restart on crash
  - More complex to set up
  
Recommended: Method 1 (Task Scheduler) for reliability + easy management.

PowerShell to create scheduled task:
  $action = New-ScheduledTaskAction `
    -Execute "pythonw.exe" `
    -Argument "E:\Projects\Jarvis_V-01\src\main.py" `
    -WorkingDirectory "E:\Projects\Jarvis_V-01"
  
  $trigger = New-ScheduledTaskTrigger -AtLogOn
  $settings = New-ScheduledTaskSettingsSet `
    -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries
  
  Register-ScheduledTask `
    -TaskName "Jarvis V-01" `
    -Action $action `
    -Trigger $trigger `
    -Settings $settings `
    -Description "Jarvis Voice Assistant"
```

---

## 16. API Keys & Services Setup

### 16.1 Required API Keys

```
╔══════════════════════════════════════════════════════════════╗
║ Service          │ Required │ Free Tier        │ Setup URL  ║
╠══════════════════════════════════════════════════════════════╣
║ Google Gemini    │ Yes*     │ 60 req/min       │ [1]        ║
║ Picovoice       │ Optional │ Limited           │ [2]        ║
║ Deepgram        │ Optional │ $200 free credit  │ [3]        ║
║ OpenAI          │ Optional │ Paid only         │ [4]        ║
║ Groq            │ Optional │ Very generous free │ [5]       ║
╚══════════════════════════════════════════════════════════════╝

* Only if using cloud LLM (recommended). Not needed for pure offline mode.

[1] https://aistudio.google.com/app/apikey
[2] https://console.picovoice.ai/
[3] https://console.deepgram.com/
[4] https://platform.openai.com/api-keys
[5] https://console.groq.com/keys

Note: With Gemini free tier + Edge TTS (free) + local Whisper,
you can run Jarvis at $0/month for typical personal use.
```

### 16.2 .env File Template

```bash
# config/.env

# === LLM Provider (Required for cloud intelligence) ===
GEMINI_API_KEY=your_gemini_api_key_here

# === Alternative LLM Providers (Optional) ===
OPENAI_API_KEY=
GROQ_API_KEY=

# === Speech-to-Text (Optional, for cloud STT) ===
DEEPGRAM_API_KEY=

# === Wake Word (Optional, for Porcupine) ===
PICOVOICE_API_KEY=

# === Email Plugin (Optional) ===
EMAIL_ADDRESS=
EMAIL_PASSWORD=
IMAP_SERVER=
SMTP_SERVER=
```

---

## 17. Step-by-Step Build Guide

### Overview of Build Order

```
Week 1-2: Phase 1 — Get the voice pipeline working
Week 2-3: Phase 2 — Add system control commands
Week 3-4: Phase 3 — Add context awareness
Week 4-5: Phase 4 — Add LLM intelligence
Week 5-6: Phase 5 — Polish, optimize, test
Week 6+:  Phase 6 — Advanced features, plugins
```

---

### 🔨 STEP 1: Project Setup (Day 1)

```
Actions:
  1. Create project directory structure (as shown in Section 2)
  2. Initialize git repository
  3. Create pyproject.toml with dependencies
  4. Create virtual environment: python -m venv .venv
  5. Activate: .venv\Scripts\activate
  6. Install dependencies: pip install -e .
  7. Create config/settings.yaml with defaults
  8. Create .env with API keys
  9. Create .gitignore (include .env, models/, data/, .venv/)
  10. Test: python -c "import pyaudio; print('Audio OK')"
```

**pyproject.toml dependencies:**

```toml
[project]
name = "jarvis-v01"
version = "0.1.0"
requires-python = ">=3.11"

dependencies = [
    # Audio
    "pyaudio>=0.2.14",
    "webrtcvad-wheels>=2.0.11",       # VAD for speech detection
    "sounddevice>=0.4.6",             # Audio playback
    "numpy>=1.24.0",
    
    # Wake Word
    "openwakeword>=0.6.0",
    
    # Speech-to-Text
    "faster-whisper>=1.0.0",          # Local STT
    
    # Text-to-Speech
    "edge-tts>=6.1.0",               # Cloud TTS (free)
    
    # NLU / LLM
    "google-generativeai>=0.5.0",     # Gemini
    "rapidfuzz>=3.0.0",               # Fuzzy matching
    
    # System Control
    "psutil>=5.9.0",                  # Process/system info
    "pyautogui>=0.9.54",             # Keyboard/mouse automation
    "pygetwindow>=0.0.9",            # Window management
    "pycaw>=20230407",               # Audio/volume control
    "screen-brightness-control>=0.22",
    "pyperclip>=1.8.2",              # Clipboard
    
    # UI
    "pystray>=0.19.0",               # System tray
    "Pillow>=10.0.0",                # Image handling (tray icon)
    
    # Config & Utils
    "pyyaml>=6.0",                   # YAML config
    "python-dotenv>=1.0.0",          # .env loading
    
    # Windows-specific
    "pywin32>=306",                  # Win32 API access
    "comtypes>=1.3.0",              # COM interface (audio)
]

[project.optional-dependencies]
dev = [
    "pytest>=7.0",
    "pytest-asyncio>=0.21",
]
```

---

### 🔨 STEP 2: Core Architecture (Day 1-2)

**Build the event bus and state machine first — everything hangs off these.**

```
Files to create:
  src/__init__.py
  src/main.py              — Entry point, wires everything together
  src/core/__init__.py
  src/core/event_bus.py    — Pub/sub for inter-module communication
  src/core/state_machine.py — IDLE → LISTENING → PROCESSING → RESPONDING
  src/core/config_manager.py — Load settings.yaml + .env

Event Bus Design:
  - Simple publish/subscribe pattern
  - Events: "wake_word_detected", "audio_captured", "text_transcribed",
            "intent_classified", "command_executed", "response_ready"
  - Each module subscribes to events it cares about
  - Modules emit events when they complete their work
  
  Example flow:
    wake_word.py emits "wake_word_detected"
    → audio_capture.py hears it, starts recording
    → emits "audio_captured" with audio data
    → stt_manager.py hears it, transcribes
    → emits "text_transcribed" with text
    → nlu_manager.py hears it, classifies intent
    → emits "intent_classified" with intent + entities
    → command_registry.py hears it, executes
    → emits "command_executed" with result
    → tts_manager.py hears it, speaks response

State Machine:
  IDLE ──(wake_word_detected)──▶ LISTENING
  LISTENING ──(audio_captured)──▶ PROCESSING
  PROCESSING ──(command_executed)──▶ RESPONDING
  RESPONDING ──(response_spoken)──▶ IDLE
  
  Any state ──(error)──▶ ERROR ──(auto)──▶ IDLE
  Any state ──(cancel)──▶ IDLE
```

---

### 🔨 STEP 3: Wake Word Detection (Day 2-3)

```
Files to create:
  src/audio/__init__.py
  src/audio/wake_word.py

Steps:
  1. Install openwakeword: pip install openwakeword
  2. Test with default model (it includes "hey jarvis" detection!)
  3. Create WakeWordDetector class:
     - __init__: Load model, configure sensitivity
     - start(): Begin listening in background thread
     - stop(): Stop listening, clean up resources
     - _listen_loop(): Main detection loop (runs in thread)
     - On detection: emit "wake_word_detected" via event bus
  4. Add audio feedback (beep sound) when wake word detected
  5. Test in isolation: run wake_word.py directly, speak "hey jarvis"
  
Validation:
  - Detects "hey jarvis" within 1 second
  - Does not trigger on normal conversation
  - CPU usage stays < 2% while listening
  - RAM usage < 30MB
```

---

### 🔨 STEP 4: Audio Capture with VAD (Day 3-4)

```
Files to create:
  src/audio/audio_capture.py
  src/audio/audio_player.py

Steps:
  1. Create AudioCapture class:
     - Listens to "wake_word_detected" event
     - Opens PyAudio stream at 16kHz mono
     - Uses webrtcvad to detect speech vs silence
     - Records until silence_threshold exceeded
     - Emits "audio_captured" with numpy audio array
  2. Create AudioPlayer class:
     - Plays audio bytes through speakers
     - Support for interrupt (stop playback on new wake word)
  3. Test: Trigger wake word → speak a command → verify audio captured
  
Validation:
  - Captures clear audio of spoken command
  - Stops recording after 1.5s of silence
  - Doesn't clip the beginning or end of speech
  - Handles microphone errors gracefully
```

---

### 🔨 STEP 5: Speech-to-Text (Day 4-5)

```
Files to create:
  src/stt/__init__.py
  src/stt/whisper_local.py
  src/stt/stt_manager.py

Steps:
  1. Install faster-whisper: pip install faster-whisper
  2. First run will download the model (~75MB for tiny, ~150MB for base)
  3. Create WhisperLocalSTT class:
     - lazy_load(): Load model only on first transcription
     - transcribe(audio_array) → str: Convert audio to text
     - unload(): Free model from memory
     - Auto-unload timer (60s inactivity)
  4. Create STTManager:
     - Listens to "audio_captured" event
     - Sends to appropriate engine
     - Emits "text_transcribed" with text
  5. Test: Speak various commands, verify transcription accuracy
  
Validation:
  - "Open Chrome" transcribes correctly
  - "Set volume to 50 percent" transcribes correctly
  - Model loads in < 3 seconds
  - Transcription takes < 2 seconds for 5-second audio
  - Model unloads after timeout, RAM returns to baseline
```

---

### 🔨 STEP 6: Intent Classification (Day 5-7)

```
Files to create:
  src/nlu/__init__.py
  src/nlu/intent_classifier.py
  src/nlu/entity_extractor.py
  src/nlu/nlu_manager.py
  config/commands.yaml

Steps:
  1. Define command patterns in commands.yaml
  2. Create IntentClassifier:
     - Load patterns from YAML
     - classify(text) → (intent, entities, confidence)
     - Pattern matching with regex + fuzzy matching
  3. Create EntityExtractor:
     - Extract app names, file names, numbers, directions
     - Fuzzy match against known entities
  4. Create NLUManager:
     - Listens to "text_transcribed" event
     - Runs local classification first
     - If confidence < threshold → call LLM
     - Emits "intent_classified" with intent + entities
  5. Write unit tests for all common command patterns
  
Test cases to verify:
  "open chrome"          → intent: open_application, app: chrome
  "close spotify"        → intent: close_application, app: spotify
  "volume up"            → intent: volume_control, direction: up
  "set brightness to 70" → intent: brightness_control, value: 70
  "what time is it"      → intent: system_info, query: time
  "search for my resume" → intent: file_search, query: resume
  "minimize this"        → intent: window_management, action: minimize
  "shut down"            → intent: power_command, action: shutdown
```

---

### 🔨 STEP 7: Command Execution (Day 7-10)

```
Files to create:
  src/executor/__init__.py
  src/executor/command_registry.py
  src/executor/app_launcher.py
  src/executor/system_settings.py
  src/executor/file_manager.py
  src/executor/window_manager.py
  src/executor/process_manager.py
  src/executor/power_manager.py
  src/executor/keyboard_mouse.py
  src/executor/clipboard_manager.py
  config/apps.yaml

Steps:
  1. Create CommandRegistry (maps intents to handlers)
  2. Build each executor module one at a time:
     a. app_launcher.py — Start with this, most common use case
     b. system_settings.py — Volume and brightness
     c. window_manager.py — Minimize, maximize, switch
     d. file_manager.py — Open, search files
     e. process_manager.py — List, kill processes
     f. power_manager.py — Lock, shutdown (with safety)
     g. keyboard_mouse.py — Type text, key combos
     h. clipboard_manager.py — Copy, paste
  3. Test each module in isolation before integrating
  4. Integrate with command registry
  5. Test full pipeline: speak → transcribe → classify → execute
  
Testing priority:
  1. "Open Chrome" → Chrome opens ✓
  2. "Volume up" → Volume increases ✓
  3. "What apps are running" → Lists processes ✓
  4. "Minimize this" → Active window minimizes ✓
  5. "Lock the screen" → Screen locks ✓
```

---

### 🔨 STEP 8: Text-to-Speech (Day 10-11)

```
Files to create:
  src/tts/__init__.py
  src/tts/edge_tts_engine.py
  src/tts/tts_manager.py

Steps:
  1. Install edge-tts: pip install edge-tts
  2. Test voice selection: edge-tts --list-voices
  3. Create EdgeTTSEngine:
     - speak(text) → Generate audio → Play through speakers
     - Async operation (edge-tts is async)
     - Cache common phrases for instant playback
  4. Create TTSManager:
     - Listens to "command_executed" event
     - Generates appropriate response text
     - Speaks through selected engine
     - Supports interruption
  5. Wire into main pipeline
  6. Test full loop: "Hey Jarvis, open Chrome" → Opens Chrome → "Chrome is now open"
  
Validation:
  - Voice sounds natural (en-GB-RyanNeural recommended)
  - Response plays within 1 second of command completion
  - Can be interrupted by new wake word
  - No audio glitches or cutoffs
```

---

### 🔨 STEP 9: LLM Integration (Day 11-13)

```
Files to create:
  src/nlu/llm_client.py

Steps:
  1. Get Gemini API key from https://aistudio.google.com/app/apikey
  2. Create LLMClient:
     - System prompt with available actions (JSON schema)
     - send_command(text, context) → structured JSON response
     - Parse LLM response → intent + entities
     - Handle errors, timeouts, rate limits
  3. Integrate with NLUManager as Tier 2 fallback
  4. Build context injection (system state → LLM prompt)
  5. Test complex commands:
     - "What's using the most memory?" → checks processes, answers
     - "Play music on YouTube" → multi-step: open Chrome + navigate
     - "Is it late?" → checks time, gives contextual answer
  
Validation:
  - Complex commands get correct structured response
  - Stays within free tier limits
  - Fallback works when API is down
  - Response time < 3 seconds
```

---

### 🔨 STEP 10: Context System (Day 13-14)

```
Files to create:
  src/context/__init__.py
  src/context/system_context.py
  src/context/session_context.py
  src/context/context_manager.py

Steps:
  1. Create SystemContext:
     - Background polling every 5 seconds
     - Gather: active window, processes, resources, network, audio
     - Cache in dict, provide as formatted string
  2. Create SessionContext:
     - Track conversation exchanges
     - Resolve pronouns ("it", "this", "that")
  3. Create ContextManager:
     - Aggregates system + session context
     - Provides context to NLU and LLM
  4. Test context-aware commands:
     - "What am I working on?" → reads active window
     - "Close it" → closes last mentioned app
     - "Is my battery OK?" → checks battery
  
Validation:
  - Context updates every 5 seconds without lag
  - Context string is accurate and current
  - Pronoun resolution works for last 3 exchanges
  - RAM overhead < 20MB for context system
```

---

### 🔨 STEP 11: Memory & Database (Day 14-15)

```
Files to create:
  src/memory/__init__.py
  src/memory/database.py
  src/memory/command_history.py

Steps:
  1. Create SQLite database with schema from Section 9.1
  2. Create Database class (connection pooling, async-safe)
  3. Create CommandHistory:
     - Log every command processed
     - Query recent commands
     - Generate usage statistics
  4. Wire logging into main pipeline
  5. Test: Run several commands, verify they appear in history
  
Validation:
  - All commands logged correctly
  - Database queries return in < 10ms
  - Database file size stays reasonable (< 10MB for 10K entries)
```

---

### 🔨 STEP 12: System Tray & UI (Day 15-16)

```
Files to create:
  src/ui/__init__.py
  src/ui/system_tray.py
  src/ui/notification.py

Steps:
  1. Create system tray icon with pystray
  2. Design icon states (green=idle, blue=listening, yellow=processing)
  3. Create right-click menu (toggle listening, settings, quit)
  4. Integrate with state machine (icon changes with state)
  5. Add Windows toast notifications for important events
  6. Test: Run Jarvis → appears in system tray → right-click works
  
Validation:
  - Icon appears in system tray
  - Icon changes color based on state
  - Menu items work correctly
  - Quit actually stops all threads cleanly
```

---

### 🔨 STEP 13: Resource Optimization (Day 16-17)

```
Files to create:
  src/core/resource_monitor.py
  scripts/benchmark.py

Steps:
  1. Create ResourceMonitor:
     - Track own process memory/CPU
     - Implement cleanup triggers
     - Implement low-memory mode
  2. Add lazy loading to all heavy modules
  3. Add auto-unload timers
  4. Set process priority to BELOW_NORMAL
  5. Run benchmark script
  6. Profile memory usage with tracemalloc
  7. Fix any memory leaks
  
Validation:
  - Idle RAM < 150MB ✓
  - Peak RAM < 400MB ✓
  - Idle CPU < 1% ✓
  - No memory growth over 1-hour test ✓
  - System responsiveness unaffected ✓
```

---

### 🔨 STEP 14: Testing & Polish (Day 17-20)

```
Steps:
  1. Write unit tests for intent classifier (20+ test cases)
  2. Write integration tests for full pipeline
  3. Test all system control commands manually
  4. Test error handling:
     - Microphone disconnected
     - No internet (cloud fallback to local)
     - Invalid commands
     - Rapid-fire commands
  5. Test 8-hour continuous run (memory leaks, stability)
  6. Fix all discovered bugs
  7. Add graceful error messages for all failure modes
  8. Polish TTS responses (natural, concise, helpful)
  
Definition of Done:
  □ All 20+ voice commands work reliably
  □ System stays under RAM/CPU budget
  □ Runs stable for 8+ hours
  □ Handles errors gracefully (no crashes)
  □ Voice responses sound natural
  □ Context awareness works for 3+ turn conversations
```

---

### 🔨 STEP 15: Auto-Start & Distribution (Day 20+)

```
Steps:
  1. Create setup.py script for first-time installation
  2. Create Task Scheduler entry for auto-start
  3. Test cold boot → Jarvis auto-starts → wake word works
  4. Create README.md with:
     - Quick start guide
     - Configuration documentation
     - Troubleshooting guide
     - Command reference
  5. Optional: Package with PyInstaller for single .exe distribution
  
Final Validation:
  □ Restart laptop → Jarvis starts automatically
  □ "Hey Jarvis, open Chrome" works within 30 seconds of boot
  □ System tray icon visible and functional
  □ Laptop remains responsive during normal use
```

---

## Summary: Key Design Principles

1. **Local-first, cloud-smart** — Do everything you can locally, use cloud only for intelligence
2. **Lazy loading** — Don't load what you don't need right now
3. **Aggressive cleanup** — Unload models when not in use
4. **Event-driven** — Modules communicate via events, not direct calls
5. **Fail gracefully** — Every failure has a fallback and a user-friendly message
6. **Safety first** — Destructive actions always require confirmation
7. **Privacy by default** — No audio saved, minimal cloud data sent
8. **Modular & extensible** — Plugin system for easy feature addition
9. **Self-aware** — Jarvis monitors its own resource usage
10. **Configuration over code** — Most behavior controlled via YAML config

---

> **Next Step:** Start building! Begin with Step 1 (project setup) and follow the guide sequentially. Each step builds on the previous one. Don't skip ahead — get each piece working before moving to the next.
