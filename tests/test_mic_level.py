"""
Quick Mic Level Test — Shows real-time audio level bar.
Run this, speak, and verify the bar moves.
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
print("  MIC LEVEL TEST - Speak and watch the bar move!")
print("  Press Ctrl+C to stop")
print("=" * 60)

pa = pyaudio.PyAudio()

# Show default device
info = pa.get_default_input_device_info()
print(f"\n  Using: {info['name']}")
print(f"  If this is wrong, check Windows Sound Settings\n")

stream = pa.open(
    format=pyaudio.paInt16,
    channels=1,
    rate=16000,
    input=True,
    frames_per_buffer=1280,
)

print("  Listening... speak now!\n")

try:
    while True:
        data = stream.read(1280, exception_on_overflow=False)
        audio = np.frombuffer(data, dtype=np.int16)
        rms = np.sqrt(np.mean(audio.astype(np.float32) ** 2))
        peak = np.max(np.abs(audio))
        
        # Create visual bar (0-50 chars)
        bar_len = min(50, int(rms / 100))
        bar = "#" * bar_len + " " * (50 - bar_len)
        
        # Color hint
        if rms < 50:
            level = "SILENT"
        elif rms < 200:
            level = "LOW   "
        elif rms < 1000:
            level = "GOOD  "
        else:
            level = "LOUD  "
        
        sys.stdout.write(f"\r  [{bar}] RMS:{rms:6.0f} Peak:{peak:5d} {level}")
        sys.stdout.flush()
        
except KeyboardInterrupt:
    print("\n\n  Stopped!")
finally:
    stream.stop_stream()
    stream.close()
    pa.terminate()

print("\n  If the bar barely moved, increase mic volume in:")
print("  Settings > System > Sound > Input > Volume slider")
print("=" * 60)
