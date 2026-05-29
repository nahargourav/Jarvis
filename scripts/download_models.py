"""Check and download OpenWakeWord models."""
import os
import openwakeword
models_dir = os.path.join(os.path.dirname(openwakeword.__file__), "resources", "models")
print(f"Models dir: {models_dir}")
print(f"Exists: {os.path.exists(models_dir)}")
if os.path.exists(models_dir):
    files = os.listdir(models_dir)
    print(f"Files ({len(files)}): {files}")
else:
    print("Creating models dir...")
    os.makedirs(models_dir, exist_ok=True)

# Download default models
print("\nDownloading models...")
from openwakeword.utils import download_models
download_models()

# Check again
files = os.listdir(models_dir)
print(f"\nAfter download ({len(files)} files):")
for f in sorted(files):
    size = os.path.getsize(os.path.join(models_dir, f))
    print(f"  {f} ({size/1024:.0f} KB)")
