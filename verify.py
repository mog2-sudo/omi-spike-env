#!/usr/bin/env python3
"""Build-time verification for the frozen env image.

Fails (exit 1) unless ALL of the following hold:
- pinned versions match (main 11 + ctranslate2 4.6.3 after re-pin
  + numpy / typing-extensions, the two approved replacements),
- every key module imports,
- small CPU smokes pass (torch matmul, silero-vad over silence,
  soundfile WAV roundtrip via libsndfile),
- the ffmpeg binary exists,
- `pip check` reports ONLY the allowed lines:
  * the single dependency conflict: whisperx 3.3.1 requires
    ctranslate2<4.5.0 while 4.6.3 is installed (the re-pin is
    deliberate, env-spec Phase 3b), and
  * the exact line "ninja 1.11.1.1 is not supported on this platform",
    a pre-existing artifact of the base image itself: the untouched
    base image's own pre-install `pip check` (recorded on a real
    instance, env-record/pip-check-pre.txt, 2026-12-17) contains this
    line and nothing else. ninja is not installed or modified by this
    image's install steps.
"""
import importlib
import importlib.metadata as md
import io
import shutil
import subprocess
import sys

EXPECTED = {
    "whisperx": "3.3.1",
    "pyannote-audio": "3.3.2",
    "speechbrain": "1.1.1",
    "silero-vad": "6.3",
    "soundfile": "0.14.0",
    "numpy": "1.26.4",
    "torch": "2.4.1",
    "torchaudio": "2.4.1",
    "torchvision": "0.19.1",
    "transformers": "4.48.3",
    "huggingface-hub": "0.25.2",
    "ctranslate2": "4.6.3",
    "typing-extensions": "4.16.0",
    "faster-whisper": "1.1.0",
}

IMPORTS = [
    "torch", "torchaudio", "torchvision", "whisperx",
    "pyannote.audio", "speechbrain", "silero_vad", "soundfile",
    "transformers", "huggingface_hub", "ctranslate2",
    "faster_whisper", "numpy", "scipy", "onnxruntime",
]


def fail(msg):
    print(f"VERIFY FAIL: {msg}", flush=True)
    sys.exit(1)


for name, want in EXPECTED.items():
    try:
        got = md.version(name)
    except md.PackageNotFoundError:
        fail(f"{name}: not installed (want {want})")
    # torch family in the base image may carry a +cu121 local suffix
    if got != want and got.split("+")[0] != want:
        fail(f"{name}: want {want}, got {got}")
    print(f"version ok: {name}=={got}")

for mod in IMPORTS:
    importlib.import_module(mod)
    print(f"import ok: {mod}")

if not shutil.which("ffmpeg"):
    fail("ffmpeg not found")
print(f"ffmpeg ok: {shutil.which('ffmpeg')}")

# --- CPU smokes -------------------------------------------------------
import numpy as np
import torch

x = torch.randn(3, 3)
assert torch.isfinite(x @ x).all()
print("smoke ok: torch matmul (cpu)")

from silero_vad import load_silero_vad, get_speech_timestamps

_vad = load_silero_vad()
_ts = get_speech_timestamps(
    np.zeros(16000, dtype=np.float32), _vad, sampling_rate=16000)
assert _ts == [], f"silero smoke: expected no speech in silence, got {_ts}"
print("smoke ok: silero-vad on silence")

import soundfile as sf

_buf = io.BytesIO()
sf.write(_buf, np.zeros(1600, dtype=np.float32), 16000, format="WAV")
_buf.seek(0)
_data, _sr = sf.read(_buf, dtype="float32")
assert _sr == 16000 and len(_data) == 1600
print("smoke ok: soundfile wav roundtrip")

# --- pip check: only the single allowed conflict ----------------------
out = subprocess.run([sys.executable, "-m", "pip", "check"],
                     capture_output=True, text=True)
lines = [l.strip() for l in out.stdout.splitlines() if l.strip()]


BASE_IMAGE_ARTIFACT = "ninja 1.11.1.1 is not supported on this platform"


def allowed(line):
    if line == BASE_IMAGE_ARTIFACT:
        return True
    return ("whisperx" in line and "ctranslate2" in line
            and "4.5.0" in line and "4.6.3" in line)


bad = [l for l in lines if not allowed(l)]
if bad:
    fail(f"pip check unexpected lines: {bad}")
print(f"pip check ok (allowed lines only: {len(lines) - len(bad)})")
print("VERIFY ALL OK")
