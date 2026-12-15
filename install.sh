#!/bin/bash
# Installs the video-studio tools into a fresh session. Safe to run more than once.
# Big AI models download on first use (Whisper 1.6 GB from Hugging Face, rembg 179 MB from GitHub).
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
export DEBIAN_FRONTEND=noninteractive
pip3 install -q --no-deps catt-tashkeel
pip3 install -q onnxruntime tqdm mido
# Real-ESRGAN needs Vulkan: use the CPU driver (llvmpipe)
apt-get install -y -qq --no-install-recommends mesa-vulkan-drivers libvulkan1 libgomp1 >/dev/null
if [ ! -x /opt/realesrgan/realesrgan-ncnn-vulkan ]; then
  mkdir -p /opt/realesrgan
  curl -sL -o /tmp/resr.zip https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.5.0/realesrgan-ncnn-vulkan-20220424-ubuntu.zip
  unzip -qo /tmp/resr.zip -d /opt/realesrgan && chmod +x /opt/realesrgan/realesrgan-ncnn-vulkan && rm /tmp/resr.zip
fi
# separate Python environments: rembg needs Pillow 13, moviepy needs Pillow < 12
[ -x /opt/rembg/bin/rembg ] || { python3 -m venv /opt/rembg && /opt/rembg/bin/pip install -q "rembg[cpu,cli]"; }
[ -x /opt/whisper/bin/python ] && /opt/whisper/bin/python -c "import faster_whisper" 2>/dev/null || \
  { python3 -m venv /opt/whisper && /opt/whisper/bin/pip install -q faster-whisper; }
find "$HERE/bin" -maxdepth 1 -type f -exec chmod +x {} +
for f in "$HERE/bin/"*; do if [ -f "$f" ]; then ln -sf "$f" "/usr/local/bin/$(basename "$f")"; fi; done
# diacritization model (from GitHub releases)
tashkeel "مرحبا" >/dev/null 2>&1 || echo "note: tashkeel model download failed; it will retry on first use"
# Arabic pronunciation engine (CAMeL Tools + CATT + phoneme checker), ~2 GB
bash "$HERE/nutq/models.sh" || echo "note: nutq models failed to download; arvoice falls back to tashkeel"
echo "video-studio tools installed"
