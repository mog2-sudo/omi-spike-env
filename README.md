# omi-spike-env

Frozen, verified Python environment image for the Omi conversation
pipeline spike (WhisperX + pyannote + SpeechBrain speaker pipeline).

## Contents policy

**Environment only** (owner decision, 2026-12-17):

- public base image (`pytorch/pytorch:2.4.1-cuda12.1-cudnn9-runtime`,
  pinned by digest in the Dockerfile)
- version-pinned public packages (`constraints.txt`: 120 effective pins;
  `requirements-main11.txt`: the 11 main pins)
- `ffmpeg` + `libsndfile1` from apt

Never baked into the image: project code, models (gated models such as
pyannote are not redistributable), voiceprints, audio, secrets. Those
keep travelling with the run bundle, exactly as before.

## Build & verification

GitHub Actions (`.github/workflows/build.yml`) builds the image and,
as a Dockerfile step, runs `verify.py`:

- pinned-version assertions (main 11, ctranslate2 re-pinned to 4.6.3,
  numpy / typing-extensions replacements)
- imports of all key modules
- CPU smokes: torch matmul, silero-vad over silence, soundfile WAV
  roundtrip; ffmpeg presence
- `pip check` must report **only** the allowed lines: the one
  dependency conflict (whisperx 3.3.1 requires ctranslate2<4.5.0;
  4.6.3 is installed by design, env-spec Phase 3b) and the exact line
  `ninja 1.11.1.1 is not supported on this platform`, which is a
  pre-existing artifact of the untouched base image (proven by the
  base image's own pre-install `pip check` recorded on a real
  instance, 2026-12-17; ninja is not touched by this image)

If verification fails, the build fails and nothing is published.

Install order follows `env-spec-fixed` (rev3): one single pip
resolution under the constraints, then `pip install --no-deps
ctranslate2==4.6.3` as the final re-pin.

## Tag & digest discipline

- Tag `v1-20261217` is **immutable by rule**: never re-point it.
  Any change to Dockerfile / constraints / pins ships under a new tag.
- Consumers must verify the resolved digest against the recorded
  digest in the spike records (day1217 report / env-freeze memo).
