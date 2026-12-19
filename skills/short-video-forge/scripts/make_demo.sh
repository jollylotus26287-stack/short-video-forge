#!/usr/bin/env bash
# Build synthetic demo assets so the examples run without any real footage:
#   <example_dir>/clips/clip01..07.mp4  (abstract moving patterns, 1080x1920 60 fps, 4 s each)
#   <example_dir>/voice.wav             (macOS `say`, or espeak-ng; silent if neither exists)
# Usage: make_demo.sh <example_dir> <voice: en|ja>
# Note: system voices are for demos; check your OS voice license before using them in commercial videos.
set -uo pipefail
HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
DIR=${1:?usage: make_demo.sh <example_dir> <en|ja>}; LANG_=${2:-en}
FONT="$HERE/../fonts/DelaGothicOne-Regular.ttf"
mkdir -p "$DIR/clips" || exit 1
SRCS=(
  "gradients=s=1080x1920:r=60:c0=0x1d3557:c1=0xe63946:c2=0xf1faee:n=3:speed=0.02"
  "gradients=s=1080x1920:r=60:c0=0x2a9d8f:c1=0xe9c46a:c2=0xf4a261:n=3:speed=0.03:type=radial"
  "mandelbrot=s=1080x1920:r=60"
  "gradients=s=1080x1920:r=60:c0=0x6a4c93:c1=0x1982c4:c2=0x8ac926:n=3:speed=0.025:type=circular"
  "testsrc2=s=1080x1920:r=60"
  "gradients=s=1080x1920:r=60:c0=0xff595e:c1=0xffca3a:n=2:speed=0.04:type=spiral"
  "gradients=s=1080x1920:r=60:c0=0x14213d:c1=0xfca311:c2=0xe5e5e5:n=3:speed=0.02:type=linear"
)
TMPD=$(mktemp -d) || exit 1; trap 'rm -rf "$TMPD"' EXIT
cp "$FONT" "$TMPD/font.ttf" || { echo "bundled font missing: $FONT" >&2; exit 1; }   # a quote-free path for drawtext
for i in "${!SRCS[@]}"; do
  n=$(printf "%02d" $((i + 1)))
  out="$DIR/clips/clip$n.mp4"
  [ -s "$out" ] && continue
  if ffmpeg -nostdin -v error -y -f lavfi -i "${SRCS[$i]}" -t 4 \
      -vf "drawtext=fontfile=$TMPD/font.ttf:text='CLIP $n':fontsize=150:fontcolor=white@0.85:x=(w-tw)/2:y=h*0.12:shadowx=4:shadowy=4,format=yuv420p" \
      -c:v libx264 -preset veryfast -crf 20 "$TMPD/clip.mp4"; then
    mv "$TMPD/clip.mp4" "$out" || exit 1; echo "ok $out"
  else
    echo "failed to make $out (needs ffmpeg with lavfi gradients/mandelbrot/testsrc2 and drawtext)" >&2; exit 1
  fi
done
TEXT_FILE="$DIR/script.txt"
if [ ! -s "$DIR/voice.wav" ]; then
  if [ "$(uname)" = Darwin ] && command -v say >/dev/null; then
    V=Samantha; [ "$LANG_" = ja ] && V=Kyoko
    say -v '?' | grep -q "^$V " || { echo "macOS voice $V is not installed (System Settings > Accessibility > Spoken Content)" >&2; exit 1; }
    say -v "$V" -f "$TEXT_FILE" -o "$TMPD/voice.aiff" && ffmpeg -nostdin -v error -y -i "$TMPD/voice.aiff" -ar 48000 -ac 1 "$TMPD/voice.wav" || exit 1
  elif command -v espeak-ng >/dev/null; then
    V=en; [ "$LANG_" = ja ] && V=ja
    espeak-ng -v "$V" -f "$TEXT_FILE" -w "$TMPD/voice.wav" || exit 1
  else
    echo "no TTS found: using silence (render without narration)" >&2
    ffmpeg -nostdin -v error -y -f lavfi -i anullsrc=r=48000:cl=mono -t 8 "$TMPD/voice.wav" || exit 1
  fi
  mv "$TMPD/voice.wav" "$DIR/voice.wav" || exit 1; echo "ok $DIR/voice.wav"
fi
