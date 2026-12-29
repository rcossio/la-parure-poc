#!/usr/bin/env bash
# Generate docs/audio/ from the input, then commit and push it.
set -euo pipefail
cd "$(dirname "$0")"
if ! command -v ffmpeg >/dev/null; then
  sudo apt-get update -qq || true
  sudo apt-get install -y -qq ffmpeg
fi
command -v uv >/dev/null || python3 -m pip install --user -q uv || python3 -m pip install --user --break-system-packages -q uv
export PATH="$HOME/.local/bin:$PATH"
uv run --no-project --python 3.13 --with-requirements requirements.txt build.py --takes 10
git add docs/audio
git diff --cached --quiet -- docs/audio && { echo "Audio unchanged"; exit 0; }
git commit -q -m "Add generated audio" -- docs/audio
git push -q
echo "Audio pushed"
