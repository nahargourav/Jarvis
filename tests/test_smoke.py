"""Quick smoke test for all Jarvis Phase 1 modules."""
import sys
import os
os.environ["PYTHONIOENCODING"] = "utf-8"
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, ".")

print("=" * 50)
print("  JARVIS V-01 — Module Import Test")
print("=" * 50)

# Core modules
from src.core.event_bus import EventBus
from src.core.state_machine import StateMachine, State
from src.core.config_manager import ConfigManager
from src.core.safety_sandbox import SafetySandbox
from src.core.performance_tracker import PerformanceTracker
from src.core.resource_monitor import ResourceMonitor
print("[OK] Core modules imported")

# Audio modules
from src.audio.wake_word import WakeWordDetector
from src.audio.audio_capture import AudioCapture
from src.audio.audio_player import AudioPlayer
print("[OK] Audio modules imported")

# STT modules
from src.stt.whisper_local import WhisperLocalSTT
from src.stt.stt_manager import STTManager
print("[OK] STT modules imported")

# NLU modules
from src.nlu.intent_classifier import IntentClassifier
from src.nlu.entity_extractor import EntityExtractor
from src.nlu.nlu_manager import NLUManager
print("[OK] NLU modules imported")

# TTS modules
from src.tts.edge_tts_engine import EdgeTTSEngine
from src.tts.tts_manager import TTSManager
print("[OK] TTS modules imported")

# Context modules
from src.context.hot_cache import HotCache
from src.context.context_manager import ContextManager
print("[OK] Context modules imported")

# Test config loading
config = ConfigManager()
print(f"\n[OK] Config loaded: {config.get('jarvis.name')} v{config.get('jarvis.version')}")
print(f"[OK] Commands loaded: {len(config.commands)} intents")

# Test safety sandbox
sb = SafetySandbox()
print(f"[OK] Safety: open_application = {sb.classify_intent('open_application')}")
print(f"[OK] Safety: shutdown = {sb.classify_intent('shutdown')}")
print(f"[OK] Safety: unknown_cmd = {sb.classify_intent('unknown_cmd')}")

# Test intent classifier
classifier = IntentClassifier(config.commands)
result = classifier.classify("open chrome")
print(f"\n[OK] Intent test: 'open chrome' → {result['intent']} (confidence={result['confidence']})")
result = classifier.classify("volume up")
print(f"[OK] Intent test: 'volume up' → {result['intent']} (confidence={result['confidence']})")
result = classifier.classify("what time is it")
print(f"[OK] Intent test: 'what time is it' → {result['intent']} (confidence={result['confidence']})")
result = classifier.classify("set volume to 50")
print(f"[OK] Intent test: 'set volume to 50' → {result['intent']} entities={result['entities']}")
result = classifier.classify("shut down")
print(f"[OK] Intent test: 'shut down' → {result['intent']} tier={result['tier']}")

# Test hot cache
cache = HotCache()
cache.add_exchange("open chrome", "open_application", {"app_name": "chrome"})
ref = cache.get_ref("last_app")
print(f"\n[OK] Hot cache: last_app = {ref}")

# Test resource monitor
rm = ResourceMonitor(EventBus())
status = rm.get_status()
print(f"\n[OK] Resource monitor: RAM={status['own_ram_mb']}MB, CPU={status['own_cpu_percent']}%")

# Test performance tracker
pt = PerformanceTracker()
summary = pt.get_summary()
print(f"[OK] Perf tracker: uptime={summary['uptime_human']}")

print("\n" + "=" * 50)
print("  ALL TESTS PASSED! ✅")
print("=" * 50)
