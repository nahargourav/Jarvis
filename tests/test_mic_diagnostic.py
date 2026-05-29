"""
Microphone & Wake Word Diagnostic Tool
Tests each component independently to find what's broken.
"""
import sys
import os
sys.path.insert(0, ".")
os.environ["PYTHONIOENCODING"] = "utf-8"

print("=" * 60)
print("  JARVIS DIAGNOSTIC — Mic & Wake Word Test")
print("=" * 60)

# ─── TEST 1: Can we list audio devices? ───
print("\n[TEST 1] Audio Devices:")
try:
    import pyaudio
    pa = pyaudio.PyAudio()
    default_input = pa.get_default_input_device_info()
    print(f"  Default input device: {default_input['name']}")
    print(f"  Index: {default_input['index']}")
    print(f"  Max channels: {default_input['maxInputChannels']}")
    print(f"  Sample rate: {default_input['defaultSampleRate']}")
    
    print("\n  All input devices:")
    for i in range(pa.get_device_count()):
        info = pa.get_device_info_by_index(i)
        if info['maxInputChannels'] > 0:
            print(f"    [{i}] {info['name']} (channels={info['maxInputChannels']})")
    pa.terminate()
    print("  [PASS] Audio devices found")
except Exception as e:
    print(f"  [FAIL] {e}")

# ─── TEST 2: Can we record audio? ───
print("\n[TEST 2] Microphone Recording (3 seconds):")
print("  Speak something NOW...")
try:
    import pyaudio
    import numpy as np
    
    pa = pyaudio.PyAudio()
    stream = pa.open(
        format=pyaudio.paInt16,
        channels=1,
        rate=16000,
        input=True,
        frames_per_buffer=1280,
    )
    
    chunks = []
    for i in range(int(16000 / 1280 * 3)):  # 3 seconds
        data = stream.read(1280, exception_on_overflow=False)
        chunks.append(data)
    
    stream.stop_stream()
    stream.close()
    pa.terminate()
    
    # Check if audio has any energy (not silence)
    audio_bytes = b"".join(chunks)
    audio = np.frombuffer(audio_bytes, dtype=np.int16)
    max_amplitude = np.max(np.abs(audio))
    rms = np.sqrt(np.mean(audio.astype(np.float32) ** 2))
    
    print(f"  Recorded {len(audio)} samples ({len(audio)/16000:.1f}s)")
    print(f"  Max amplitude: {max_amplitude} (should be > 100 if mic is working)")
    print(f"  RMS energy: {rms:.1f} (should be > 50 if you spoke)")
    
    if max_amplitude < 50:
        print("  [FAIL] Mic seems silent! Check Windows audio settings.")
        print("  >> Go to Settings > System > Sound > Input and check your mic")
    elif max_amplitude < 500:
        print("  [WARN] Very low audio level. Mic may be too quiet.")
    else:
        print("  [PASS] Microphone is capturing audio!")
        
except Exception as e:
    print(f"  [FAIL] {e}")
    import traceback
    traceback.print_exc()

# ─── TEST 3: OpenWakeWord model loading ───
print("\n[TEST 3] OpenWakeWord Model Loading:")
try:
    from openwakeword.model import Model as OWWModel
    print("  Loading 'hey_jarvis' model...")
    model = OWWModel(wakeword_models=["hey_jarvis"], inference_framework="onnx")
    print(f"  Models loaded: {list(model.prediction_buffer.keys())}")
    print("  [PASS] Wake word model loaded")
except Exception as e:
    print(f"  [FAIL] {e}")
    import traceback
    traceback.print_exc()
    print("\n  Trying alternative model names...")
    try:
        model = OWWModel(inference_framework="onnx")
        print(f"  Default models available: {list(model.prediction_buffer.keys())}")
        print("  [INFO] Use one of these model names in settings.yaml")
    except Exception as e2:
        print(f"  [FAIL] {e2}")

# ─── TEST 4: Live wake word test ───
print("\n[TEST 4] Live Wake Word Detection (10 seconds):")
print("  Say 'Hey Jarvis' now! (listening for 10 seconds...)")
try:
    import pyaudio
    import numpy as np
    from openwakeword.model import Model as OWWModel
    import time
    
    # Try loading with different model names
    model = None
    for model_name in [["hey_jarvis"], ["alexa"], []]:
        try:
            if model_name:
                model = OWWModel(wakeword_models=model_name, inference_framework="onnx")
            else:
                model = OWWModel(inference_framework="onnx")
            models_loaded = list(model.prediction_buffer.keys())
            print(f"  Using models: {models_loaded}")
            break
        except Exception:
            continue
    
    if model is None:
        print("  [FAIL] Could not load any wake word model")
    else:
        pa = pyaudio.PyAudio()
        stream = pa.open(
            format=pyaudio.paInt16,
            channels=1,
            rate=16000,
            input=True,
            frames_per_buffer=1280,
        )
        
        start = time.time()
        detected = False
        
        while time.time() - start < 10:
            audio_bytes = stream.read(1280, exception_on_overflow=False)
            audio_data = np.frombuffer(audio_bytes, dtype=np.int16)
            
            prediction = model.predict(audio_data)
            
            for model_name in model.prediction_buffer:
                scores = model.prediction_buffer[model_name]
                if scores and len(scores) > 0:
                    score = scores[-1]
                    if score > 0.1:  # Show any non-trivial score
                        print(f"  Score for '{model_name}': {score:.4f}"
                              f" {'<< DETECTED!' if score > 0.5 else ''}")
                    if score > 0.5:
                        detected = True
            
            elapsed = time.time() - start
            # Print a dot every 2 seconds to show it's alive
            if int(elapsed) % 2 == 0 and int(elapsed) > 0:
                remaining = 10 - int(elapsed)
                if remaining > 0:
                    sys.stdout.write(f"\r  Listening... {remaining}s remaining ")
                    sys.stdout.flush()
        
        stream.stop_stream()
        stream.close()
        pa.terminate()
        
        print()
        if detected:
            print("  [PASS] Wake word detected!")
        else:
            print("  [WARN] No wake word detected in 10 seconds.")
            print("  This could mean:")
            print("    - You didn't say 'Hey Jarvis' clearly enough")
            print("    - The model name doesn't match (try 'alexa' to test)")
            print("    - Mic volume is too low")
            print("    - Background noise is interfering")

except Exception as e:
    print(f"  [FAIL] {e}")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 60)
print("  Diagnostic complete!")
print("=" * 60)
