#!/usr/bin/env bash
# Idempotent environment setup for Solo Kitchen pipeline. Run: bash pipeline/setup.sh
set -e
C="${SK_CACHE:-$HOME/.cache/sk}"; mkdir -p "$C/fonts" "$C/whisper"
command -v ffmpeg >/dev/null || (apt-get update -qq && apt-get install -y -qq ffmpeg)
pip install --break-system-packages -q kokoro-onnx soundfile faster-whisper scipy pillow numpy 2>&1 | grep -v -i warn || true
[ -s "$C/kokoro.onnx" ] || curl -sL --max-time 400 -o "$C/kokoro.onnx" https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx
[ -s "$C/voices.bin" ] || curl -sL --max-time 200 -o "$C/voices.bin" https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin
for f in lilitaone/LilitaOne-Regular.ttf bebasneue/BebasNeue-Regular.ttf anton/Anton-Regular.ttf poppins/Poppins-ExtraBold.ttf poppins/Poppins-SemiBold.ttf poppins/Poppins-Black.ttf; do
  n=$(basename $f); [ -s "$C/fonts/$n" ] || curl -sL --max-time 60 -o "$C/fonts/$n" "https://raw.githubusercontent.com/google/fonts/main/ofl/$f"
done
for f in PlayfairDisplay PlayfairDisplay-Italic; do
  [ -s "$C/fonts/$f-VF.ttf" ] || curl -sL --max-time 60 -o "$C/fonts/$f-VF.ttf" "https://raw.githubusercontent.com/google/fonts/main/ofl/playfairdisplay/$f%5Bwght%5D.ttf"
done
python3 -c "import kokoro_onnx, faster_whisper, PIL, scipy; print('setup ok')"
ls -la "$C" "$C/fonts" | grep -E "onnx|bin|ttf"
