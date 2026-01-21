import sys
import subprocess

def check_import(module_name):
    try:
        __import__(module_name)
        print(f"[OK] {module_name}")
        return True
    except ImportError as e:
        print(f"[FAIL] {module_name}: {e}")
        return False

print("Checking Python Environment...")
print(f"Python: {sys.version}")

modules = ["torch", "torchaudio", "speechbrain", "numpy", "soundfile", "fastapi"]
all_ok = True

for m in modules:
    if not check_import(m):
        all_ok = False

if all_ok:
    print("\nAll dependencies currently installed!")
    print("Trying to load LanguageDetector (this may trigger model download)...")
    try:
        from lang_detector import get_detector
        det = get_detector()
        print("LanguageDetector loaded successfully!")
    except Exception as e:
        print(f"FAILED to load LanguageDetector: {e}")
else:
    print("\nSome dependencies are missing.")
    print("Try running: pip install -r backend/requirements.txt")

input("\nPress Enter to exit...")
