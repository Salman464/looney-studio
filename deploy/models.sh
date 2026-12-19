#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
mkdir -p work/whisper-tiny
kokoro=https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0
whisper=https://huggingface.co/Systran/faster-whisper-tiny/resolve/d90ca5fe260221311c53c58e660288d3deb8d356
while read -r digest file; do
  if echo "$digest  $file" | sha256sum -c - >/dev/null 2>&1; then continue; fi
  case "$file" in
    work/kokoro.onnx) url=$kokoro/kokoro-v1.0.onnx ;;
    work/voices.bin) url=$kokoro/voices-v1.0.bin ;;
    work/whisper-tiny/*) url=$whisper/${file##*/} ;;
    *) exit 1 ;;
  esac
  curl -fsSL --retry 3 "$url" -o "$file.part"
  echo "$digest  $file.part" | sha256sum -c -
  mv "$file.part" "$file"
done < deploy/models.sha256
sha256sum -c deploy/models.sha256
