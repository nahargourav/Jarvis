"""
Live Wake Word + Transcription Test
Shows real-time wake word scores AND transcribes what you say.

Press Ctrl+C to stop.
"""
import sys
import os
os.environ["PYTHONIOENCODING"] = "utf-8"
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, ".")

import pyaudio
import numpy as np
import time

print("=" * 60)
print("  JARVIS — Wake Word + Transcription Test")
print("=" * 60)

# ─── Step 1: Load wake word model ───
print("\n[1] Loading wake word model...")
from openwakeword.model import Model as OWWModel
from openwakeword.utils import download_models

oww_dir = os.path.join(os.path.dirname(__import__("openwakeword").__file__), "resources", "models")
model_file = os.path.join(oww_dir, "hey_jarvis_v0.1.onnx")
if not os.path.exists(model_file):
    print("    Downloading models...")
    download_models()

model = OWWModel(wakeword_models=["hey_jarvis"], inference_framework="onnx")
model_keys = list(model.prediction_buffer.keys())
print(f"    Models loaded: {model_keys}")

# ─── Step 2: Load Whisper ───
print("\n[2] Loading Whisper model (first time takes ~30s)...")
from faster_whisper import WhisperModel
whisper = WhisperModel("base", device="cpu", compute_type="int8")
print("    Whisper loaded!")

# ─── Step 3: Open mic ───
print("\n[3] Opening microphone...")
pa = pyaudio.PyAudio()
info = pa.get_default_input_device_info()
print(f"    Device: {info['name']}")

stream = pa.open(
    format=pyaudio.paInt16,
    channels=1,
    rate=16000,
    input=True,
    frames_per_buffer=1280,
)

print("\n" + "=" * 60)
print("  LISTENING! Say 'Hey Jarvis' and watch the scores.")
print("  Every 3 seconds, Whisper will transcribe what it heard.")
print("  Press Ctrl+C to stop.")
print("=" * 60 + "\n")

# ─── Step 4: Listen and detect ───
audio_buffer = []
last_transcribe_time = time.time()
TRANSCRIBE_INTERVAL = 3  # seconds

try:
    while True:
        # Read audio chunk
        audio_bytes = stream.read(1280, exception_on_overflow=False)
        audio_data = np.frombuffer(audio_bytes, dtype=np.int16)

        # Store for Whisper transcription
        audio_buffer.append(audio_bytes)

        # Get audio level
        rms = np.sqrt(np.mean(audio_data.astype(np.float32) ** 2))

        # Wake word prediction
        prediction = model.predict(audio_data)

        # Show scores for all models
        for name in model_keys:
            scores = model.prediction_buffer.get(name, [])
            if scores:
                score = scores[-1]
                bar_len = min(30, int(score * 60))
                bar = "#" * bar_len + " " * (30 - bar_len)

                status = ""
                if score > 0.5:
                    status = " <<<< WAKE WORD DETECTED!"
                    model.reset()
                elif score > 0.3:
                    status = " << close!"
                elif score > 0.1:
                    status = " < maybe"

                sys.stdout.write(
                    f"\r  [{bar}] {name}: {score:.4f} | "
                    f"mic: {rms:6.0f}{status}        "
                )
                sys.stdout.flush()

        # Every N seconds, transcribe the accumulated audio
        now = time.time()
        if now - last_transcribe_time >= TRANSCRIBE_INTERVAL and audio_buffer:
            # Combine and convert
            all_audio = b"".join(audio_buffer)
            audio_float = np.frombuffer(all_audio, dtype=np.int16).astype(np.float32) / 32768.0

            # Transcribe
            segments, info_result = whisper.transcribe(
                audio_float,
                language="en",
                beam_size=1,
                vad_filter=True,
                no_speech_threshold=0.6,
            )
            text_parts = [seg.text.strip() for seg in segments if seg.text.strip()]
            text = " ".join(text_parts)

            if text:
                print(f"\n  >> Whisper heard: \"{text}\"")

            audio_buffer.clear()
            last_transcribe_time = now

except KeyboardInterrupt:
    print("\n\n  Stopped!")
finally:
    stream.stop_stream()
    stream.close()
    pa.terminate()

print("\n  RESULTS:")
print("  - If wake word score never goes above 0.1: model isn't recognizing your voice")
print("  - If Whisper shows your words: STT is working, wake word is the problem")
print("  - Try saying 'Hey Jarvis' clearly and slowly")
print("=" * 60)
