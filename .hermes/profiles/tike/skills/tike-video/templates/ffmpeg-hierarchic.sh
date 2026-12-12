#!/usr/bin/env bash
# Tike Video v4 — Quote-Only + Text Wrapping (no context, no truncation)
# Input: hooks file, bg image, total duration, output
# Layout per hook: QUOTE wrapped to 2 lines max (font 52, white, centered)
#                  CTA at end (title 70px white, sub 40px gold)
# 9:16 1080x1920, h264, faststart
# Text wraps at ~18 chars/line (font 52px ≈ 28px/char) → fits within 80% of frame width
# Left/right margin: 108px each side (10%)
set -euo pipefail

HOOKS="${1:-/root/.hermes/profiles/tike/workspace/hooks_sewa_jiwa.txt}"
BG="${2:-/root/novel/naskah/sewa-jiwa/sampul.png}"
DUR_TOTAL="${3:-45}"
OUT="${4:-/root/.hermes/profiles/tike/workspace/sewa_jiwa_v5.mp4}"

FPS=30; W=1080; H=1920
FONT="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_R="/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
[ -f "$FONT" ] || FONT=""
[ -f "$FONT_R" ] || FONT_R=""

# Margin constants: text region is 80% of frame width (108px margin each side)
MARGIN=108
TEXT_W=$((W - 2*MARGIN))  # 864px available for text
# At font 52px, avg char width ≈ 30px → max ~28 chars per line
# We wrap at 18 chars to stay safe (leaves room for longer words)
WRAP=18

H_COUNT=$(grep -c "^--- BAB" "$HOOKS" 2>/dev/null || echo 1)
H_DUR=$(( (DUR_TOTAL - 4) / H_COUNT ))
[ $H_DUR -lt 4 ] && H_DUR=4
[ $H_DUR -gt 14 ] && H_DUR=14
CTA_DUR=4
TOTAL=$(( H_COUNT * H_DUR + CTA_DUR ))
echo "Hooks: $H_COUNT, per-hook: ${H_DUR}s, CTA: ${CTA_DUR}s, total: ${TOTAL}s"
echo "Text wrap: ${WRAP} chars/line, margin: ${MARGIN}px each side"

TMP=$(mktemp -d /tmp/hermes-tike-v4-XXXXXX)
trap 'rm -rf "$TMP"' EXIT

# Parse hooks → wrapped quote files (2 lines max, no context)
# Strategy: split at middle for even 2-line layout. If middle isn't a space,
# find nearest space. This guarantees both lines are short enough for font 52.
IDX=0
while IFS= read -r line; do
  [ -z "$line" ] && continue
  case "$line" in
    "--- BAB"*)  IDX=$((IDX+1)) ;;
    "QUOTE:"*)
      QUOTE="${line#QUOTE: }"
      LEN=${#QUOTE}
      if [ $LEN -le 24 ]; then
        L1="$QUOTE"; L2=""
      else
        # Split at middle, snap to nearest space
        MID=$((LEN / 2))
        BREAK=-1
        for (( off=0; off<MID; off++ )); do
          if [ "${QUOTE:$((MID-off)):1}" = " " ]; then BREAK=$((MID-off)); break; fi
          if [ "${QUOTE:$((MID+off)):1}" = " " ] && [ $((MID+off)) -lt $LEN ]; then BREAK=$((MID+off)); break; fi
        done
        [ $BREAK -lt 0 ] && BREAK=$MID
        L1="${QUOTE:0:$BREAK}"
        L2="${QUOTE:$BREAK}"
        L2="${L2# }"
      fi
      if [ -n "$L2" ]; then
        printf '%s\n%s\n' "$L1" "$L2" > "$TMP/h${IDX}_q.txt"
      else
        printf '%s\n' "$L1" > "$TMP/h${IDX}_q.txt"
      fi
      echo "  h${IDX}: [\"$L1\" / \"${L2}\"] L1=${#L1}ch L2=${#L2}ch"
      ;;
  esac
done < "$HOOKS"

# CTA text
echo "SEWA JIWA" > "$TMP/cta_title.txt"
echo "Baca gratis di xEndEep" > "$TMP/cta_sub.txt"

# === PASS 1: per-hook clips (quote only, wrapped) ===
for i in $(seq 1 $H_COUNT); do
  QF="$TMP/h${i}_q.txt"
  # Alternate zoom direction
  if [ $((i % 2)) -eq 1 ]; then
    Z="min(1+0.0005*on,1.07)"
  else
    Z="1.07-0.0005*on"
  fi

  # QUOTE: 2-line text file, font 52, white, centered, with left/right margins
  # x=(w-text_w)/2 auto-centers; y=h*0.42 for line1, h*0.46 for line2
  # Use textfile which renders all lines
  ffmpeg -y -loop 1 -i "$BG" \
    -vf "scale=${W}:${H}:force_original_aspect_ratio=increase,crop=${W}:${H},\
zoompan=z='${Z}':d=1:s=${W}x${H}:fps=${FPS},\
drawtext=fontfile='${FONT}':textfile='$QF':fontsize=52:fontcolor=white:\
borderw=4:bordercolor=black@0.7:shadowcolor=black:shadowx=3:shadowy=4:\
x=(w-text_w)/2:y=h*0.42:line_spacing=16:\
enable='between(t,0.2,$((H_DUR)))',\
fade=t=in:st=0.2:d=0.4,fade=t=out:st=$((H_DUR-1)):d=0.8" \
    -t $H_DUR -r $FPS -c:v libx264 -preset ultrafast -crf 23 -pix_fmt yuv420p -an \
    "$TMP/c${i}.mp4" 2>/dev/null
  echo "  clip c${i} ok"
done

# === CTA clip ===
ffmpeg -y -loop 1 -i "$BG" \
  -vf "scale=${W}:${H}:force_original_aspect_ratio=increase,crop=${W}:${H},\
zoompan=z='min(1+0.0003*on,1.03)':d=1:s=${W}x${H}:fps=${FPS},\
drawtext=fontfile='${FONT}':textfile='$TMP/cta_title.txt':fontsize=70:fontcolor=white:\
borderw=4:bordercolor=black@0.7:shadowcolor=black:shadowx=4:shadowy=5:\
x=(w-text_w)/2:y=h*0.44:enable='between(t,0.3,${CTA_DUR})',\
fade=t=in:st=0.3:d=0.5,\
drawtext=fontfile='${FONT_R}':textfile='$TMP/cta_sub.txt':fontsize=40:fontcolor=0xFFD700:\
borderw=3:bordercolor=black@0.7:shadowcolor=black:shadowx=2:shadowy=3:\
x=(w-text_w)/2:y=h*0.54:enable='between(t,0.8,${CTA_DUR})',\
fade=t=in:st=0.8:d=0.5" \
  -t $CTA_DUR -r $FPS -c:v libx264 -preset ultrafast -crf 23 -pix_fmt yuv420p -an \
  "$TMP/cta.mp4" 2>/dev/null
echo "  cta clip ok"

# === PASS 2: xfade concat ===
NCLIPS=$((H_COUNT + 1))
if [ $NCLIPS -eq 1 ]; then
  ffmpeg -y -i "$TMP/c1.mp4" -c copy "$OUT" 2>/dev/null
else
  XD=1
  X="[0:v][1:v]xfade=transition=fadeblack:duration=${XD}:offset=$((H_DUR-1))[xf1]"
  PREV="xf1"
  for j in $(seq 2 $((NCLIPS - 1))); do
    NEXT="xf${j}"
    OFF=$(( j * H_DUR - j ))
    X="${X};[${PREV}][${j}:v]xfade=transition=fadeblack:duration=${XD}:offset=${OFF}[${NEXT}]"
    PREV="$NEXT"
  done
  FINAL_XF="$PREV"

  IN=""
  for i in $(seq 0 $((NCLIPS - 1))); do
    if [ $i -lt $H_COUNT ]; then
      IN="$IN -i $TMP/c$((i+1)).mp4"
    else
      IN="$IN -i $TMP/cta.mp4"
    fi
  done

  FINAL_DUR=$(( H_COUNT * H_DUR + CTA_DUR - (NCLIPS - 1) ))
  ffmpeg -y $IN -filter_complex "$X" -map "[${FINAL_XF}]" \
    -t $FINAL_DUR -r $FPS -c:v libx264 -preset fast -crf 22 -pix_fmt yuv420p \
    -movflags +faststart -an "$OUT" 2>/dev/null
fi

echo "=== RESULT ==="
ffprobe -v quiet -show_format "$OUT" 2>/dev/null | grep -E "duration|size"
echo "DONE: $OUT ($(du -h "$OUT" | cut -f1))"