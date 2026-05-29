"""
LIVE TRANSCRIPTION TEST
Records 4 seconds of audio, transcribes it, repeats.
Shows exactly what Whisper hears from your mic.

Press Ctrl+C to stop.
"""
import sys
import os
os.environ["PYTHONIOENCODING"] = "utf-8"
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import pyaudio
import numpy as np
import time

print("=" * 60)
print("  LIVE TRANSCRIPTION — What does Whisper hear?")
print("=" * 60)

# Load Whisper
print("\n  Loading Whisper model (may take 30s on first run)...")
from faster_whisper import WhisperModel
whisper = WhisperModel("base", device="cpu", compute_type="int8")
print("  Whisper loaded!\n")

# Open mic
pa = pyaudio.PyAudio()
info = pa.get_default_input_device_info()
print(f"  Mic: {info['name']}")

stream = pa.open(
    format=pyaudio.paInt16,
    channels=1,
    rate=16000,
    input=True,
    frames_per_buffer=1280,
)

print("\n" + "=" * 60)
print("  SPEAK NOW! Everything you say will be transcribed.")
print("  Each round records 4 seconds then shows the text.")
print("  Press Ctrl+C to stop.")
print("=" * 60 + "\n")

round_num = 0

try:
    while True:
        round_num += 1
        
        # Record 4 seconds
        print(f"  [{round_num}] Recording 4 seconds... SPEAK!", end="", flush=True)
        
        chunks = []
        for i in range(int(16000 / 1280 * 4)):  # 4 seconds
            data = stream.read(1280, exception_on_overflow=False)
            chunks.append(data)
        
        # Convert to float32
        audio_bytes = b"".join(chunks)
        audio = np.frombuffer(audio_bytes, dtype=np.int16).astype(np.float32) / 32768.0
        
        # Check if there was any audio
        peak = np.max(np.abs(audio))
        rms = np.sqrt(np.mean(audio ** 2))
        
        print(f" (peak={peak:.4f}, rms={rms:.4f})")
        
        if peak < 0.005:
            print(f"         -> [SILENCE - mic peak too low]\n")
            continue
        
        # Transcribe
        start = time.perf_counter()
        segments, seg_info = whisper.transcribe(
            audio,
            language="en",
            beam_size=1,
            vad_filter=True,
            vad_parameters=dict(min_silence_duration_ms=500),
            no_speech_threshold=0.6,
        )
        
        texts = [seg.text.strip() for seg in segments if seg.text.strip()]
        elapsed = time.perf_counter() - start
        
        if texts:
            full_text = " ".join(texts)
            print(f"         -> HEARD: \"{full_text}\"")
            print(f"            ({elapsed:.1f}s to transcribe)\n")
        else:
            print(f"         -> [No speech detected by Whisper]\n")

except KeyboardInterrupt:
    print("\n\n  Stopped!")
finally:
    stream.stop_stream()
    stream.close()
    pa.terminate()
