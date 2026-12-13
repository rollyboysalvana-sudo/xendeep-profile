#!/usr/bin/env bash
# Tike Video v6c — Centered (semua tulisan RATA TENGAH)
# Beda dari v5/v6:
#   - Block teks quote = VERTIKAL CENTER di tengah frame (horizontal center jg),
#     bukan nempel di bawah. Rumus: TOP = (H - NLINES*FSZ - (NLINES-1)*LINE_SP)/2
#   - CTA (title + sub) jg di-vertikal-center sebagai satu blok di tengah frame
#   - Autofit wrap multi-line (WRAP char/baris, auto-shrink font 30-52px)
#   - Quote-only (ga ada context), margin kiri-kanan 108px
# 9:16 1080x1920, h264, faststart
set -euo pipefail

HOOKS="${1:-/root/.hermes/profiles/tike/workspace/hooks_sewa_jiwa.txt}"
BG="${2:-/root/novel/naskah/sewa-jiwa/sampul.png}"
DUR_TOTAL="${3:-48}"
OUT="${4:-/root/.hermes/profiles/tike/workspace/sewa_jiwa_v6c_centered.mp4}"

FPS=30; W=1080; H=1920
# HOOK (kata kunci) = Righteous, CTA/sub = Bungee (OFL free, unik)
FONT="/root/.hermes/profiles/tike/fonts/righteous.ttf"
FONT_R="/root/.hermes/profiles/tike/fonts/bungee.ttf"
FALLBACK="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
[ -f "$FONT" ] || FONT="$FALLBACK"
[ -f "$FONT_R" ] || FONT_R="$FALLBACK"

MARGIN=108; TEXT_W=$((W - 2*MARGIN))   # 864
WRAP=24; FS_MAX=52; FS_MIN=30
LS=10                                   # line spacing (px) antar baris

H_COUNT=$(grep -c "^--- BAB" "$HOOKS" 2>/dev/null || echo 1)
H_DUR=$(( (DUR_TOTAL - 4) / H_COUNT ))
[ $H_DUR -lt 4 ] && H_DUR=4
[ $H_DUR -gt 14 ] && H_DUR=14
CTA_DUR=4
TOTAL=$(( H_COUNT * H_DUR + CTA_DUR ))
echo "Hooks: $H_COUNT, per-hook: ${H_DUR}s, CTA: ${CTA_DUR}s, total: ${TOTAL}s"
echo "Mode: CENTERED — blok teks vertikal + horizontal center di tengah frame"

TMP=$(mktemp -d /tmp/hermes-tike-v6c-XXXXXX)
trap 'rm -rf "$TMP"' EXIT

# === parse hooks → multi-line wrapped quote + font per hook (autofit) ===
IDX=0
while IFS= read -r line; do
  [ -z "$line" ] && continue
  case "$line" in
    "--- BAB"*)  IDX=$((IDX+1)) ;;
    "QUOTE:"*)
      QUOTE="${line#QUOTE: }"
      : > "$TMP/h${IDX}_q.txt"
      FSF="$TMP/h${IDX}_fs.txt"; echo "$FS_MAX" > "$FSF"
      CUR=""; MAXLEN=0
      for WORD in $QUOTE; do
        L=${#WORD}
        if [ -z "$CUR" ]; then
          CUR="$WORD"
        elif [ $(( ${#CUR} + 1 + L )) -le $WRAP ]; then
          CUR="$CUR $WORD"
        else
          printf '%s\n' "$CUR" >> "$TMP/h${IDX}_q.txt"
          CUR="$WORD"
        fi
        [ ${#CUR} -gt $MAXLEN ] && MAXLEN=${#CUR}
      done
      [ -n "$CUR" ] && printf '%s\n' "$CUR" >> "$TMP/h${IDX}_q.txt"
      NLINES=$(grep -c . "$TMP/h${IDX}_q.txt")
      # HOOK lebih besar: FS_MAX 52->64 (user: font besar)
      if [ $MAXLEN -gt $WRAP ]; then
        FS=$(( 64 * WRAP / MAXLEN ))
        [ $FS -lt 40 ] && FS=40
        [ $FS -gt 64 ] && FS=64
      else
        FS=64
      fi
      echo "$FS" > "$FSF"
      echo "  h${IDX}: ${NLINES} baris, maxlen=${MAXLEN}, font=${FS}px"
      ;;
  esac
done < "$HOOKS"

# CTA text
echo "SEWA JIWA" > "$TMP/cta_title.txt"
echo "xEndEep" > "$TMP/cta_sub.txt"

# === PASS 1: per-hook clips — blok quote VERTIKAL CENTER ===
for i in $(seq 1 $H_COUNT); do
  QF="$TMP/h${i}_q.txt"
  FSZ=$(cat "$TMP/h${i}_fs.txt")
  NLINES=$(grep -c . "$QF")
  # tinggi blok = NLINES*FSZ + (NLINES-1)*LS
  BLOCKH=$(( NLINES * FSZ + (NLINES - 1) * LS ))
  TOP=$(( (H - BLOCKH) / 2 ))
  [ $TOP -lt 120 ] && TOP=120
  if [ $((i % 2)) -eq 1 ]; then Z="min(1+0.0005*on,1.07)"; else Z="1.07-0.0005*on"; fi
  ffmpeg -y -loop 1 -i "$BG" \
    -vf "scale=${W}:${H}:force_original_aspect_ratio=increase,crop=${W}:${H},\
zoompan=z='${Z}':d=1:s=${W}x${H}:fps=${FPS},\
drawtext=fontfile='${FONT}':textfile='${QF}':fontsize=${FSZ}:fontcolor=white:\
borderw=6:bordercolor=red:shadowcolor=black@0.6:shadowx=2:shadowy=3:\
x=(w-text_w)/2:y=${TOP}:line_spacing=${LS}:\
enable='between(t,0.2,${H_DUR})',\
fade=t=in:st=0.2:d=0.4,fade=t=out:st=$((H_DUR-1)):d=0.8" \
    -t $H_DUR -r $FPS -c:v libx264 -preset ultrafast -crf 23 -pix_fmt yuv420p -an \
    "$TMP/c${i}.mp4" 2>/dev/null
  echo "  clip c${i} ok (${NLINES}L, ${FSZ}px, top=${TOP}px)"
done

# === CTA clip — blok (title+sub) VERTIKAL CENTER ===
# title 70px + spacing 24 + sub 40px  => blok ~134px
CTA_BLOCK=$(( 70 + 24 + 40 ))
CTA_TOP=$(( (H - CTA_BLOCK) / 2 ))
CTA_TITLE_Y=$CTA_TOP
CTA_SUB_Y=$(( CTA_TOP + 70 + 24 ))
ffmpeg -y -loop 1 -i "$BG" \
  -vf "scale=${W}:${H}:force_original_aspect_ratio=increase,crop=${W}:${H},\
zoompan=z='min(1+0.0003*on,1.03)':d=1:s=${W}x${H}:fps=${FPS},\
drawtext=fontfile='${FONT}':textfile='${TMP}/cta_title.txt':fontsize=70:fontcolor=white:\
borderw=4:bordercolor=black@0.7:shadowcolor=black:shadowx=4:shadowy=5:\
x=(w-text_w)/2:y=${CTA_TITLE_Y}:enable='between(t,0.3,${CTA_DUR})',\
fade=t=in:st=0.3:d=0.5,\
drawtext=fontfile='${FONT_R}':textfile='${TMP}/cta_sub.txt':fontsize=40:fontcolor=0xFFD700:\
borderw=3:bordercolor=black@0.7:shadowcolor=black:shadowx=2:shadowy=3:\
x=(w-text_w)/2:y=${CTA_SUB_Y}:enable='between(t,0.8,${CTA_DUR})',\
fade=t=in:st=0.8:d=0.5" \
  -t $CTA_DUR -r $FPS -c:v libx264 -preset ultrafast -crf 23 -pix_fmt yuv420p -an \
  "$TMP/cta.mp4" 2>/dev/null
echo "  cta clip ok (blok center, title y=${CTA_TITLE_Y}, sub y=${CTA_SUB_Y})"

# === PASS 2: xfade concat ===
NCLIPS=$((H_COUNT + 1))
if [ $NCLIPS -eq 1 ]; then
  ffmpeg -y -i "$TMP/c1.mp4" -c copy "$OUT" 2>/dev/null
else
  XD=1
  X="[0:v][1:v]xfade=transition=dissolve:duration=${XD}:offset=$((H_DUR-1))[xf1]"
  PREV="xf1"
  for j in $(seq 2 $((NCLIPS - 1))); do
    NEXT="xf${j}"
    OFF=$(( j * H_DUR - j ))
    X="${X};[${PREV}][${j}:v]xfade=transition=dissolve:duration=${XD}:offset=${OFF}[${NEXT}]"
    PREV="${NEXT}"
  done
  FINAL_XF="${PREV}"
  IN=""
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
