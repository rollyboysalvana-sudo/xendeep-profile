#!/usr/bin/env bash
# Ken Burns motion-text video maker untuk konten TikTok novel.
# Input: background image (sampul/screenshot), text overlay (quote/scene), durasi
# Output: MP4 9:16 (1080x1920), durasi 30-90 detik
set -euo pipefail

# Args
BG_IMG="${1:-/root/novel/naskah/sewa-jiwa/sampul.png}"
TEXT_FILE="${2:-}"
DURATION="${3:-45}"
OUT="${4:-/root/.hermes/profiles/tike/workspace/video_$$(date +%s).mp4}"

# Buat text file kalau belum ada
if [ -z "$TEXT_FILE" ] || [ ! -f "$TEXT_FILE" ]; then
  TEXT_FILE="/tmp/tike_text_$$.txt"
  echo "Sewa Jiwa — Novel dark xuanhuan Nusantara" > "$TEXT_FILE"
  echo "Bab 1 gratis di xEndEep" >> "$TEXT_FILE"
fi

# Ken Burns: zoom 1.0 → 1.15, 9:16 = 1080x1920
W=1080; H=1920
FPS=30
TOTAL_FRAMES=$((DURATION * FPS))

ffmpeg -y -loop 1 -i "$BG_IMG" \
  -filter_complex "
    scale=${W}:${H}:force_original_aspect_ratio=increase,crop=${W}:${H},
    zoompan=z='min(1+0.0008*on,1.15)':d=${TOTAL_FRAMES}:s=${W}x${H}:fps=${FPS},
    drawtext=textfile='$TEXT_FILE':fontsize=42:fontcolor=white:borderw=3:bordercolor=black:
    x=(w-text_w)/2:y=h*0.65:shadowcolor=black:shadowx=2:shadowy=2,
    fade=t=out:st=$((DURATION-3)):d=3
  " \
  -t "$DURATION" \
  -c:v libx264 -preset fast -crf 23 \
  -pix_fmt yuv420p \
  -an \
  "$OUT" 2>&1 | grep -E "frame=|error|Output" || true

echo "DONE: $OUT ($(du -h "$OUT" | cut -f1))"
