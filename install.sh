#!/bin/bash
# Installs the video-studio tools into a fresh session. Safe to run more than once.
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
pip3 install -q --no-deps catt-tashkeel
pip3 install -q onnxruntime tqdm mido
ln -sf "$HERE/bin/arvoice" /usr/local/bin/arvoice
ln -sf "$HERE/bin/tashkeel" /usr/local/bin/tashkeel
chmod +x "$HERE/bin/"*
# download the diacritization model once (from GitHub releases)
tashkeel "مرحبا" >/dev/null 2>&1 || echo "note: tashkeel model download failed; it will retry on first use"
echo "video-studio tools installed"
