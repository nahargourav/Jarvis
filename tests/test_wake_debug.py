"""
DEBUG: Wake word - check prediction output format
"""
import sys, os, time
os.environ["PYTHONIOENCODING"] = "utf-8"
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import pyaudio
import numpy as np

print("=" * 60)
print("  WAKE WORD DEBUG v2 - Checking prediction format")
print("=" * 60)

from openwakeword.model import Model as OWWModel
model = OWWModel(wakeword_models=["hey_jarvis"], inference_framework="onnx")

# Debug: Show ALL model attributes
print(f"\n  model.models keys: {list(model.models.keys())}")
print(f"  model.prediction_buffer keys: {list(model.prediction_buffer.keys())}")
print(f"  model.prediction_buffer type: {type(model.prediction_buffer)}")

# Check if prediction_buffer has different structure
for key, val in model.prediction_buffer.items():
    print(f"  buffer['{key}'] = {type(val)} len={len(val) if hasattr(val,'__len__') else 'N/A'}")

# Open mic on device 1
pa = pyaudio.PyAudio()
stream = pa.open(format=pyaudio.paInt16, channels=1, rate=16000,
                 input=True, input_device_index=1, frames_per_buffer=1280)

print("\n  Recording 5 seconds... Say 'Hey Jarvis'!")

# Collect predictions for 5 seconds
all_scores = {}
for i in range(int(16000 / 1280 * 5)):
    audio = stream.read(1280, exception_on_overflow=False)
    data = np.frombuffer(audio, dtype=np.int16)
    
    # Get the raw prediction result
    result = model.predict(data)
    
    # On first iteration, inspect everything
    if i == 0:
        print(f"\n  predict() returned: {result}")
        print(f"  predict() type: {type(result)}")
        print(f"  prediction_buffer keys after 1st predict: {list(model.prediction_buffer.keys())}")
        for key, val in model.prediction_buffer.items():
            print(f"    buffer['{key}'] = type={type(val)}, val={val}")
    
    # Track all scores from all keys
    if isinstance(result, dict):
        for key, score in result.items():
            if key not in all_scores:
                all_scores[key] = []
            all_scores[key].append(float(score) if not isinstance(score, (list, np.ndarray)) else float(score[-1]) if len(score) > 0 else 0.0)

stream.stop_stream()
stream.close()
pa.terminate()

print(f"\n  After 5 seconds:")
print(f"  prediction_buffer keys: {list(model.prediction_buffer.keys())}")
for key, val in model.prediction_buffer.items():
    if hasattr(val, '__len__') and len(val) > 0:
        scores_list = list(val) if not isinstance(val, list) else val
        max_score = max(scores_list) if scores_list else 0
        print(f"    buffer['{key}']: {len(scores_list)} entries, max={max_score:.6f}")

print(f"\n  predict() return value scores:")
for key, scores in all_scores.items():
    print(f"    '{key}': max={max(scores):.6f}, last={scores[-1]:.6f}")

print("\n" + "=" * 60)
