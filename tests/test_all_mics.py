"""Test ALL microphone devices to find which one works."""
import sys, os, time
os.environ["PYTHONIOENCODING"] = "utf-8"
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import pyaudio
import numpy as np

print("=" * 60)
print("  TESTING ALL MICROPHONES - Speak continuously!")
print("=" * 60)

pa = pyaudio.PyAudio()
working = []

for i in range(pa.get_device_count()):
    info = pa.get_device_info_by_index(i)
    if info['maxInputChannels'] <= 0:
        continue
    
    name = info['name']
    print(f"\n  [{i}] {name} (ch={info['maxInputChannels']})")
    
    try:
        stream = pa.open(format=pyaudio.paInt16, channels=1, rate=16000,
                         input=True, input_device_index=i, frames_per_buffer=1280)
        
        max_peak = 0
        max_rms = 0
        for _ in range(int(16000 / 1280 * 2)):
            data = stream.read(1280, exception_on_overflow=False)
            audio = np.frombuffer(data, dtype=np.int16)
            peak = int(np.max(np.abs(audio)))
            rms = np.sqrt(np.mean(audio.astype(np.float32) ** 2))
            max_peak = max(max_peak, peak)
            max_rms = max(max_rms, rms)
        
        stream.stop_stream()
        stream.close()
        
        if max_peak > 50:
            print(f"      >>> HAS AUDIO! Peak={max_peak}, RMS={max_rms:.0f}")
            working.append((i, name, max_peak, max_rms))
        else:
            print(f"      -- silent. Peak={max_peak}")
    except Exception as e:
        print(f"      XX error: {e}")

pa.terminate()

print("\n" + "=" * 60)
if working:
    working.sort(key=lambda x: x[2], reverse=True)
    print("  WORKING MICS:")
    for dev_id, name, peak, rms in working:
        print(f"    [{dev_id}] {name} (peak={peak}, rms={rms:.0f})")
    best = working[0]
    print(f"\n  >>> USE DEVICE [{best[0]}]: {best[1]}")
    print(f"\n  Add to config/settings.yaml under audio:")
    print(f"    input_device: {best[0]}")
else:
    print("  NO WORKING MICS! Check Windows Sound Settings.")
print("=" * 60)
