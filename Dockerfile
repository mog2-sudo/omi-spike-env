# Frozen environment image for the Omi conversation-pipeline spike.
#
# Contents policy (owner decision, 2026-12-17): ENVIRONMENT ONLY.
#   - public base image + version-pinned public packages
#   - NO project code, NO models (gated or otherwise), NO voiceprints,
#     NO audio, NO secrets. Those keep travelling via the run bundle.
#
# Base image is pinned by digest (linux/amd64), recorded 2026-12-17
# from Docker Hub for pytorch/pytorch:2.4.1-cuda12.1-cudnn9-runtime.
FROM pytorch/pytorch:2.4.1-cuda12.1-cudnn9-runtime@sha256:ac7c098a81512e719afa5d2d497f812d7db3498f340a4b819c69cb7b3b257126

ENV PIP_NO_CACHE_DIR=1 \
    PYTHONUNBUFFERED=1

# ffmpeg: audio decoding for the pipeline. libsndfile1: soundfile backend.
RUN apt-get update \
 && apt-get install -y --no-install-recommends ffmpeg libsndfile1 \
 && rm -rf /var/lib/apt/lists/*

COPY constraints.txt requirements-main11.txt /opt/env-freeze/

# Install order follows env-spec-fixed (rev3):
#   1) one single resolution for the whole set, driven by the main-11
#      requirements under the effective constraints (120 pins, incl.
#      ctranslate2==4.4.0 as the provisional pin)
#   2) ctranslate2 alone re-pinned to 4.6.3 with --no-deps (cuDNN 9 build)
RUN python -m pip install \
      -c /opt/env-freeze/constraints.txt \
      -r /opt/env-freeze/requirements-main11.txt
RUN python -m pip install --no-deps ctranslate2==4.6.3

# Build-time verification gate: if this fails, the build fails and
# nothing is published.
COPY verify.py /opt/env-freeze/verify.py
RUN python /opt/env-freeze/verify.py
