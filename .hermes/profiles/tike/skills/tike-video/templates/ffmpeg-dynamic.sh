#!/usr/bin/env bash
# Tike Video v2 — Per-Hook + Xfade Concat (misterius dark, 9:16)
set -euo pipefail

HOOKS="${1:-/root/.hermes/profiles/tike/workspace/hooks_sewa_jiwa.txt}"
BG="${2:-/root/novel/naskah/sewa-jiwa/sampul.png}"
DUR_TOTAL="${3:-42}"
OUT="${4:-/root/.hermes/profiles/tike/workspace/sewa_jiwa_v2.mp4}"
FPS=30; W=1080; H=1920
FONT="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
[ -f "$FONT" ] || FONT=""

H_COUNT=$(grep -c "^--- BAB" "$HOOKS" 2>/dev/null || echo 1)
H_DUR=$((DUR_TOTAL / H_COUNT))
[ $H_DUR -lt 4 ] && H_DUR=4
[ $H_DUR -gt 12 ] && H_DUR=12
TOTAL=$((H_COUNT * H_DUR))
echo "Hooks: $H_COUNT, per-hook: ${H_DUR}s, total: ${TOTAL}s"

TMP=$(mktemp -d /tmp/hermes-tike-XXXXXX)
trap 'rm -rf "$TMP"' EXIT

# Parse hooks → h1.txt, h2.txt, ...
IDX=0
while IFS= read -r line; do
  [ -z "$line" ] && continue
  case "$line" in
    "--- BAB"*)  IDX=$((IDX+1)); echo -n "" > "$TMP/h${IDX}.txt" ;;
    "QUOTE:"*)   echo "${line#QUOTE: }" >> "$TMP/h${IDX}.txt" ;;
    "CONTEXT:"*) echo "${line#CONTEXT: }" >> "$TMP/h${IDX}.txt" ;;
  esac
done < "$HOOKS"

# === PASS 1: per-hook clips (alternating zoom direction) ===
for i in $(seq 1 $H_COUNT); do
  if [ $((i % 2)) -eq 1 ]; then
    Z="min(1+0.0006*on,1.08)"
  else
    Z="1.08-0.0006*on"
  fi
  ffmpeg -y -loop 1 -i "$BG" \
    -vf "scale=${W}:${H}:force_original_aspect_ratio=increase,crop=${W}:${H},
    zoompan=z='${Z}':d=1:s=${W}x${H}:fps=${FPS},
    drawtext=fontfile='${FONT}':textfile='$TMP/h${i}.txt':fontsize=44:fontcolor=white:
    borderw=3:bordercolor=black@0.6:shadowcolor=black:shadowx=3:shadowy=4:
    x=(w-text_w)/2:y=h*0.55,
    fade=t=in:st=0:d=0.5,fade=t=out:st=$((H_DUR-1)):d=1" \
    -t $H_DUR -r $FPS -c:v libx264 -preset ultrafast -crf 23 -pix_fmt yuv420p -an \
    "$TMP/c${i}.mp4" 2>/dev/null
  echo "  c${i} ok"
done

# === PASS 2: xfade concat ===
if [ $H_COUNT -eq 1 ]; then
  ffmpeg -y -i "$TMP/c1.mp4" -c copy "$OUT" 2>/dev/null
else
  # Build xfade chain
  X="[0:v][1:v]xfade=transition=fadeblack:duration=1:offset=$((H_DUR-1))[xf1]"
  PREV="xf1"
  for j in $(seq 2 $((H_COUNT - 1))); do
    NEXT="xf${j}"
    OFF=$(( j * H_DUR - j ))  # integer-safe offset
    X="${X};[${PREV}][${j}:v]xfade=transition=fadeblack:duration=1:offset=${OFF}[${NEXT}]"
    PREV="$NEXT"
  done
  FINAL_XF="${PREV}"

  # Build inputs
  IN=""
  for i in $(seq 0 $((H_COUNT - 1))); do
    IN="${IN} -i $TMP/c$((i+1)).mp4"
  done

  FINAL_DUR=$((H_COUNT * H_DUR - (H_COUNT - 1)))  # subtract xfade overlaps
  ffmpeg -y $IN -filter_complex "$X" -map "[${FINAL_XF}]" \
    -t $FINAL_DUR -r $FPS -c:v libx264 -preset fast -crf 22 -pix_fmt yuv420p \
    -movflags +faststart -an "$OUT" 2>/dev/null
fi

echo "=== RESULT ==="
ffprobe -v quiet -show_format "$OUT" 2>/dev/null | grep -E "duration|size"
echo "DONE: $OUT ($(du -h "$OUT" | cut -f1))"
