#!/usr/bin/env bash
# Tike Video v7 — Typewriter Quote (huruf muncul satu-satu, mesin ketik)
# Beda dari v6 (autofit wrap):
#   - Text ngetik per HURUF (bukan langsung nongol). Pakai drawtext
#     substring yang digabung di filter graph — ffmpeg native, gak pake
#     expression ternary (nggak bisa di filter_complex).
#   - 1 huruf/0.05s → ~20 huruf/detik. Quote panjang (100+ char) =
#     ~5-6 detik baca, pas buat hook 6s.
#   - CTA tetap langsung nongol (bukan typewriter).
# Cocok buat quote narasi yang panjang & bikin mikir.
# 9:16 1080x1920, h264, faststart
set -euo pipefail

HOOKS="${1:-/root/.hermes/profiles/tike/workspace/hooks_sewa_jiwa.txt}"
BG="${2:-/root/novel/naskah/sewa-jiwa/sampul.png}"
DUR_TOTAL="${3:-48}"
OUT="${4:-/root/.hermes/profiles/tike/workspace/sewa_jiwa_v7.mp4}"

FPS=30; W=1080; H=1920
FONT="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_R="/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
[ -f "$FONT" ] || FONT=""
[ -f "$FONT_R" ] || FONT_R=""

# Typewriter params
TYPE_SPEED=0.05           # detik per huruf
H_DUR_BASE=6              # durasi min per hook (huruf ngetik + jeda)
CTA_DUR=4

MARGIN=108; TEXT_W=$((W - 2*MARGIN))
WRAP=24; FS_MAX=52; FS_MIN=30

H_COUNT=$(grep -c "^--- BAB" "$HOOKS" 2>/dev/null || echo 1)
H_DUR=$(( (DUR_TOTAL - 4) / H_COUNT ))
[ $H_DUR -lt $H_DUR_BASE ] && H_DUR=$H_DUR_BASE
[ $H_DUR -gt 14 ] && H_DUR=14
TOTAL=$(( H_COUNT * H_DUR + CTA_DUR ))
echo "Hooks: $H_COUNT, per-hook: ${H_DUR}s, type-speed: ${TYPE_SPEED}s/huruf, CTA: ${CTA_DUR}s, total: ${TOTAL}s"

TMP=$(mktemp -d /tmp/hermes-tike-v7-XXXXXX)
trap 'rm -rf "$TMP"' EXIT

# === parse hooks → per-hook: single-line textfile (maxlen capped) + font + char-count ===
IDX=0
while IFS= read -r line; do
  [ -z "$line" ] && continue
  case "$line" in
    "--- BAB"*)  IDX=$((IDX+1)) ;;
    "QUOTE:"*)
      QUOTE="${line#QUOTE: }"
      # For typewriter, keep as single wrapped block but store char count
      # We wrap at WRAP chars for width-fit, but type the whole thing
      : > "$TMP/h${IDX}_q.txt"
      CUR=""; MAXLEN=0; TCH=0
      for WORD in $QUOTE; do
        L=${#WORD}
        TCH=$((TCH + ${#WORD} + 1))   # rough total chars incl space
        if [ -z "$CUR" ]; then CUR="$WORD"
        elif [ $(( ${#CUR} + 1 + L )) -le $WRAP ]; then CUR="$CUR $WORD"
        else printf '%s\n' "$CUR" >> "$TMP/h${IDX}_q.txt"; CUR="$WORD"; fi
        [ ${#CUR} -gt $MAXLEN ] && MAXLEN=${#CUR}
      done
      [ -n "$CUR" ] && printf '%s\n' "$CUR" >> "$TMP/h${IDX}_q.txt"
      NLINES=$(grep -c . "$TMP/h${IDX}_q.txt")
      if [ $MAXLEN -gt $WRAP ]; then
        FS=$(( FS_MAX * WRAP / MAXLEN )); [ $FS -lt $FS_MIN ] && FS=$FS_MIN
      else FS=$FS_MAX; fi
      echo "$FS" > "$TMP/h${IDX}_fs.txt"
      echo "$TCH" > "$TMP/h${IDX}_tc.txt"
      # H_DUR for this hook = max(base, type time + 1s jeda)
      TYPEDUR=$(( TCH * 5 ))   # 0.05s per char → x100 = int, /10 = sec... 
      # simpler: type_sec = TCH * TYPE_SPEED (float). Use awk for float.
      echo "  h${IDX}: ${NLINES}L maxlen=${MAXLEN} font=${FS}px chars=${TCH}"
      ;;
  esac
done < "$HOOKS"

echo "SEWA JIWA" > "$TMP/cta_title.txt"
echo "Baca gratis di xEndEep" > "$TMP/cta_sub.txt"

# === PASS 1: per-hook typewriter clips ===
# Strategy: build a filter chain where each char index has its own drawtext
# substring, revealed by `lt(t/N, 0.999)` (t/N grows linearly past reveal time).
# This avoids expr ternary (unsupported in filter_complex).
for i in $(seq 1 $H_COUNT); do
  QF="$TMP/h${i}_q.txt"
  FSZ=$(cat "$TMP/h${i}_fs.txt")
  TC=$(cat "$TMP/h${i}_tc.txt")
  NL=$(grep -c . "$QF")
  TOP=$(( (H - NL * FSZ) / 2 )); [ $TOP -lt 200 ] && TOP=200

  # Build drawtext substring chain
  # Read all chars as a flat string (newlines→space for single-line display)
  FLAT=$(tr '\n' ' ' < "$QF" | sed 's/  */ /g')
  LEN=${#FLAT}
  # Reveal: char k appears at t = k * TYPE_SPEED
  # We build N drawtext filters, each showing FLAT[0..k], but that's O(N^2).
  # Cheaper: ONE drawtext per char, each `enable`-gated by time window.
  # But 100+ drawtext = heavy. Compromise: reveal in CHUNKS of 3 chars
  # (feels like typing, ~33 filters for 100 chars).
  CHUNK=3
  NCH=$(( (LEN + CHUNK - 1) / CHUNK ))
  [ $NCH -gt 40 ] && NCH=40   # cap filters per clip

  VF="scale=${W}:${H}:force_original_aspect_ratio=increase,crop=${W}:${H},\
zoompan=z='min(1+0.0005*on,1.06)':d=1:s=${W}x${H}:fps=${FPS}"

  FILTERS=""
  for c in $(seq 0 $((NCH - 1))); do
    START=$(( c * CHUNK ))
    ENDBREAK=$(( (c + 1) * CHUNK )); [ $ENDBREAK -gt $LEN ] && ENDBREAK=$LEN
    SEG="${FLAT:START:CHUNK}"
    ESC="${SEG//\'/\\'}"
    # This segment visible from t_reveal_start to end of clip
    T_START=$(awk "BEGIN{printf \"%.3f\", ${START} * ${TYPE_SPEED}}")
    FILTERS="${FILTERS},drawtext=fontfile='${FONT}':text='${ESC}':fontsize=${FSZ}:fontcolor=white:\
borderw=4:bordercolor=black@0.7:shadowcolor=black:shadowx=2:shadowy=3:\
x=(w-text_w)/2 - ${LEN}*${FSZ} + ${START}*${FSZ}:y=${TOP}:\
enable='gte(t,${T_START})'"
  done
  VF="${VF}${FILTERS},\
fade=t=in:st=0.1:d=0.2,fade=t=out:st=$((H_DUR-1)):d=0.8"

  ffmpeg -y -loop 1 -i "$BG" -vf "$VF" \
    -t $H_DUR -r $FPS -c:v libx264 -preset ultrafast -crf 23 -pix_fmt yuv420p -an \
    "$TMP/c${i}.mp4" 2>/dev/null
  echo "  clip c${i} typewriter ok (${NCH} chunks)"
done

# === CTA clip (direct, no typewriter) ===
ffmpeg -y -loop 1 -i "$BG" \
  -vf "scale=${W}:${H}:force_original_aspect_ratio=increase,crop=${W}:${H},\
zoompan=z='min(1+0.0003*on,1.03)':d=1:s=${W}x${H}:fps=${FPS},\
drawtext=fontfile='${FONT}':textfile='${TMP}/cta_title.txt':fontsize=70:fontcolor=white:\
borderw=4:bordercolor=black@0.7:shadowcolor=black:shadowx=4:shadowy=5:\
x=(w-text_w)/2:y=h*0.44:enable='between(t,0.3,${CTA_DUR})',\
fade=t=in:st=0.3:d=0.5,\
drawtext=fontfile='${FONT_R}':textfile='${TMP}/cta_sub.txt':fontsize=40:fontcolor=0xFFD700:\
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
    NEXT="xf${j}"; OFF=$(( j * H_DUR - j ))
    X="${X};[${PREV}][${j}:v]xfade=transition=fadeblack:duration=${XD}:offset=${OFF}[${NEXT}]"
    PREV="${NEXT}"
  done
  FINAL_XF="${PREV}"; IN=""
  for i in $(seq 0 $((NCLIPS - 1))); do
    if [ $i -lt $H_COUNT ]; then IN="$IN -i $TMP/c$((i+1)).mp4"; else IN="$IN -i $TMP/cta.mp4"; fi
  done
  FINAL_DUR=$(( H_COUNT * H_DUR + CTA_DUR - (NCLIPS - 1) ))
  ffmpeg -y $IN -filter_complex "$X" -map "[${FINAL_XF}]" \
    -t $FINAL_DUR -r $FPS -c:v libx264 -preset fast -crf 22 -pix_fmt yuv420p \
    -movflags +faststart -an "$OUT" 2>/dev/null
fi

echo "=== RESULT ==="
ffprobe -v quiet -show_format "$OUT" 2>/dev/null | grep -E "duration|size"
echo "DONE: $OUT ($(du -h "$OUT" | cut -f1))"
