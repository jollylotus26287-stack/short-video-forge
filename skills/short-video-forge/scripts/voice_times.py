#!/usr/bin/env python3
"""Find spoken segments in a narration file (narration-time seconds) with ffmpeg silencedetect.
Use the printed start/end times in your timeline's T(...) calls; refine single words with whisper word timestamps.

Usage: python voice_times.py <narration audio> [noise_dB=-38] [min_silence_s=0.18]
"""
import re
import subprocess
import sys

if len(sys.argv) < 2:
    sys.exit(__doc__)
path = sys.argv[1]
db = sys.argv[2] if len(sys.argv) > 2 else "-38"
gap = sys.argv[3] if len(sys.argv) > 3 else "0.18"
float(db), float(gap)                                    # fail early on bad numbers
r = subprocess.run(["ffmpeg", "-hide_banner", "-nostdin", "-i", path, "-af", f"silencedetect=noise={db}dB:d={gap}", "-f", "null", "-"],
                   capture_output=True, text=True)
err = r.stderr
if r.returncode != 0:
    sys.exit(err[-800:])
if "Audio:" not in err:
    sys.exit(f"{path} has no audio stream")
m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", err)
if not m:
    sys.exit(err[-500:])
dur = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))
starts = [max(0.0, float(x)) for x in re.findall(r"silence_start: (-?[\d.]+)", err)]
ends = [max(0.0, float(x)) for x in re.findall(r"silence_end: (-?[\d.]+)", err)]
# speech = gaps between silences
edges = [0.0]
for s, e in zip(starts, ends + [dur] * (len(starts) - len(ends))):
    edges += [s, e]
edges.append(dur)
segs = [(a, b) for a, b in zip(edges[0::2], edges[1::2]) if b - a > 0.05]
for i, (a, b) in enumerate(segs, 1):
    print(f"{i:2d}  {a:6.2f} – {b:6.2f}   ({b - a:.2f}s)")
print(f"duration {dur:.2f}s")
