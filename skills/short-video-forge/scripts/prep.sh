#!/usr/bin/env bash
# Prepare footage for render.py: vertical 1080x1920, 60 fps, SDR, no audio.
#   * HDR phone footage (iPhone HLG / PQ) looks washed-out grey if used as-is: tone-map with hable, then a light
#     contrast/saturation lift (compared hable / mobius / hable+eq on real footage; hable+eq won).
#   * SDR footage is only scaled and center-cropped to fill the frame.
#   * Rotation metadata is honored by ffmpeg's autorotate.
# Usage: prep.sh <input_dir> <output_dir> [width height fps]
# Already converted files are skipped. Each file is written to a temp name first, so a failed or interrupted
# conversion never leaves a file that a re-run would skip. Images are not touched (render.py reads JPG/PNG directly).
set -uo pipefail
SRC=${1:?usage: prep.sh <input_dir> <output_dir> [width height fps]}; OUT=${2:?output dir}
W=${3:-1080}; H=${4:-1920}; FPS=${5:-60}
[ -d "$SRC" ] || { echo "input dir not found: $SRC" >&2; exit 1; }
command -v ffmpeg >/dev/null && command -v ffprobe >/dev/null || { echo "ffmpeg and ffprobe must be on PATH" >&2; exit 1; }
mkdir -p "$OUT" || exit 1
TMPD=$(mktemp -d "$OUT/.prep.XXXXXX") || { echo "cannot create a temp dir in $OUT" >&2; exit 1; }
trap 'rm -rf "$TMPD"' EXIT
trap 'echo "interrupted" >&2; exit 130' INT TERM
FIT="scale=${W}:${H}:force_original_aspect_ratio=increase:flags=lanczos,crop=${W}:${H},setsar=1,fps=${FPS}"
shopt -s nullglob nocaseglob
fail=0; done_n=0; seen=$'\n'                        # bash 3.2 compatible (macOS): newline-separated base names
for f in "$SRC"/*.mov "$SRC"/*.mp4 "$SRC"/*.m4v; do
  b=$(basename "${f%.*}")
  key=$(printf '%s' "$b" | tr '[:upper:]' '[:lower:]')   # macOS file systems are case-insensitive
  case "$seen" in *$'\n'"$key"$'\n'*)
    echo "skip $f: another input has the same base name '$b' (output would collide)" >&2; fail=$((fail + 1)); continue ;;
  esac
  seen="$seen$key"$'\n'
  done_n=$((done_n + 1))
  [ -s "$OUT/$b.mp4" ] && continue
  if ! trc=$(ffprobe -v error -select_streams v:0 -show_entries stream=color_transfer -of csv=p=0 "$f"); then
    echo "fail $f: ffprobe could not read it" >&2; fail=$((fail + 1)); continue
  fi
  case "$trc" in
    arib-std-b67|smpte2084)
      # HDR phone footage is BT.2020 limited range; tag it explicitly because some exports tag only the transfer,
      # which breaks zscale ("no path between colorspaces")
      VF="setparams=color_primaries=bt2020:colorspace=bt2020nc:range=tv,zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv420p,eq=contrast=1.08:saturation=1.15:gamma=0.97,${FIT}" ;;
    *)
      VF="${FIT},format=yuv420p" ;;
  esac
  tmp="$TMPD/$b.mp4"
  ffmpeg -nostdin -v error -y -abort_on empty_output -i "$f" -an -vf "$VF" -c:v libx264 -preset fast -crf 15 -pix_fmt yuv420p "$tmp"
  rc=$?
  [ $rc -eq 255 ] && { echo "interrupted" >&2; exit 130; }
  if [ $rc -eq 0 ] && [ -s "$tmp" ] && mv "$tmp" "$OUT/$b.mp4"; then
    case "$trc" in arib-std-b67|smpte2084) echo "ok $b (HDR $trc -> SDR)" ;; *) echo "ok $b" ;; esac
  else
    rm -f "$tmp"; echo "fail $f" >&2; fail=$((fail + 1))
  fi
done
[ "$done_n" -gt 0 ] || [ "$fail" -gt 0 ] || { echo "no .mov/.mp4/.m4v files in $SRC" >&2; exit 1; }
[ "$fail" -eq 0 ] || { echo "$fail file(s) failed" >&2; exit 1; }
