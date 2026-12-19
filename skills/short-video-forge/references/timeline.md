# Timeline reference

A timeline is a Python file. It starts with `from tlbase import *` and defines the fields below. `render.py`,
`audio.py` and `covers.py` all read the same file (`TL=path/to/timeline.py`). Relative paths (`CLIP_DIR`, `SFX_DIR`,
`LOGO`, `FONTS`, SFX file names) are resolved against the timeline's folder. Only `SHOTS` and `END` are required.
Positions: caption `x`/`y` are fractions of the frame; everything else (`CIRCLES`, `STAMP`, `AVATAR`) is in pixels of
the 1080×1920 frame.

## Clocks

- **Narration time**: seconds in the raw TTS file — what `words.py` / `voice_times.py` print.
- **Video time**: seconds in the final video. `T(x) = LEAD + x / TEMPO`.

Captions use narration time (`a`, `b`). Shots, effects and SFX use video time — write them as `T(narration_s)` so they
stay locked to the voice. Change speed or lead-in with `TEMPO, LEAD = configure(tempo=1.0, lead=0.3)` right after the
import (defaults: `TEMPO=1.06`, `LEAD=0.20`). Assigning `TEMPO = ...` directly is rejected, because `T()` would keep
the old value. A caption with `a=0` starts at frame 0 (not at `LEAD`) and is fully visible on the first frame.

Call `finish(SHOTS, CAPS, END)` after defining shots and captions (`finish(SHOTS, [], END)` without captions); it fills
`t1` on shots and `t0`/`t1` on captions. If you forget it, `render.py` calls it for you.

## Global

| Field | Default | Meaning |
| --- | --- | --- |
| `END` | required | video length (s). Usually `T(last_word_end) + 1.8..1.9` for the end card |
| `W, H` | 1080, 1920 | fixed: layouts are designed for this size (scale the MP4 down afterwards if needed) |
| `FPS` | 30 | output frame rate |
| `SRC_FPS` | 60 | fallback when a clip's own frame rate can't be read (each clip's real fps is used) |
| `CLIP_DIR` | `"clips"` | folder with footage; shot `clip` names may omit the extension |
| `FONTS` | auto | `dict(heavy=, bold=, display=, hand=)` font paths; `"file.ttc#2"` picks face 2 of a collection; a named font must exist. Env: `SVF_FONT_HEAVY` etc. |
| `ACCENT`, `ACCENT2` | red | `(r, g, b)` or `"#e6243a"`; accent for captions/price; stroke color for circles, stamps, badges |
| `LOGO` | none | transparent PNG for the end card and covers |
| `CAP_Y`, `CAP_SIZE` | 0.735, 72 | default position / size of `main` captions |
| `SCRIM` | 0 | 0.2–0.35 darkens a soft band behind lower captions (white text on bright footage) |

## SHOTS

List of dicts, in order. `t0` is video time.

| Key | Meaning |
| --- | --- |
| `clip` | file name in `CLIP_DIR`: video, or JPG/PNG/WebP/BMP photo (convert HEIC first) |
| `t0` | start (video s). The first shot starts at 0 |
| `src` | where to start in the source (s), default 0. Frames before `src` are never shown, even during transitions |
| `sp` | playback speed (0.45–0.6 = slow motion from 60 fps source), default 1 |
| `until` | freeze when the source reaches this second |
| `z` | `(start_zoom, end_zoom)` slow push/pull over the shot, each ≥ 1.0, default `(1.04, 1.10)` |
| `c` | `(x, y)` zoom center in 0..1, default `(0.5, 0.5)` |
| `punch` | 0 disables the punch-in on the cut (do this on the first shot: frame 0 is the default cover) |
| `scroll` | feed-scroll entrance that stops hard after this many seconds |
| `tri` | `[(clip, src_s), (clip, src_s), (clip, src_s)]` frozen triptych instead of `clip` |

## TRANS

`{shot_index: (kind, duration_s)}` — the transition from shot *i* to *i+1*, centered on the cut
(`split` starts at the cut). Kinds: `cut`, `dissolve`, `flash`, `whipR` (next comes from the right), `whipL`,
`slideU` (next pushes up), `slideL` (card flip left), `glitch`, `split` (opens like box flaps). Unknown kinds are an error.
Typical durations: flash 0.14–0.16, whip 0.20, slide 0.24–0.26, split 0.30.

## CAPS

Optional (no captions = leave it out or `CAPS = []`).

| Key | Styles | Meaning |
| --- | --- | --- |
| `a`, `b` | all | narration-time start/end; `b=None` = until the end; `a=0` = from frame 0 |
| `text` | all | `\n` for line breaks (`num` / `word`: one line) |
| `style` | — | `main` (lower caption, rises in; default), `hook` (big, slams from 1.25×), `num` (accent badge, bounces in from the left), `word` (big colored word, display font) |
| `accent` | main, hook | substrings drawn in the accent color with a thin white stroke (longest match wins) |
| `x`, `y` | all | position as a fraction of W / H (defaults: main y=`CAP_Y`, hook 0.60, num x=0.27 y=0.20, word 0.50) |
| `size` | all | px (defaults: main `CAP_SIZE`=72, hook 112, num 118, word 190) |
| `font` | main, hook | `"display"` to use the display font |
| `fill` | main, hook, word | text color |
| `ang` | all | rotation in degrees |

## Effects

| Field | Shape | Notes |
| --- | --- | --- |
| `PRICE` | `(t0, t1)` | price slam: drops from 1.9×, white flash, shake, background dims |
| `PRICE_TEXT`, `PRICE_SUFFIX` | `"$1"`, `"START"` | e.g. `"1円"`, `"から"`; suffix ≤2 chars sits right, longer goes below, `""` for none |
| `CONFETTI` | `(t0, t1)` | falling confetti + a burst from the price |
| `CIRCLES` | `[dict(t, cx, cy, rx, ry, ang, lx, ly, lang)]` | pixels. Loop drawn in 0.3 s; vanishes when the shot containing `t` ends (or at `t_end`), so `t` must be inside the right shot; label at `lx, ly` |
| `CIRCLE_LABEL` | `"this?"` | handwritten label text (`""` for none) |
| `STAMP` | `dict(t, text, x, y, ang, t_end)` | pixels. Rubber stamp slams in; `t_end` defaults to the end of its shot |
| `PAUSE` | `(t0, t1)` | pause icon pops (pair with a freeze and `BGM_MUTE`) |
| `BLURS` | `[(t0, t1, strength[, ramp_s])]` | blur the frame (≈26 = "secret item"). Ramps in over 0.25 s by default (visible "goes blurry" moment); `ramp_s=0` = blurred from its first frame. Frames before `t0` stay sharp — not a privacy tool |
| `ENDCARD` | `t0` | last shot blurs and dims; left column slides in; hand-drawn arrow to the avatar; pulsing ring |
| `ENDCARD_TEXT` | `dict(kicker, title, sub, sub_accent, hand)` | defaults are English (`NOW` / `LIVE!` / `Tap the avatar\nto join` / `tap here!`) — set every key for other languages; `""` skips a line |
| `AVATAR` | `(985, 1035)` | where TikTok draws the creator avatar on a 1080×1920 frame |

## Audio

| Field | Meaning |
| --- | --- |
| `SFX` | `[(video_s, name, gain)]`; synth names `ding pop whoosh swish chaching riser glitch box stamp stop`; any other name is an audio file (mp3/wav/aiff/…) in `SFX_DIR` or an absolute path |
| `SFX_DIR` | folder of SFX files (default: the timeline's folder) |
| `BPM`, `KEY` | music tempo and transpose (semitones). Vary per video |
| `BGM_MUTE` | `[(t0, t1)]` music drops out (freeze-frame gag) |

`audio.py <narration | -> <out_dir>`: `-` = no narration. A narration longer than `END` is cut and a warning is printed.
Outputs: `mix_full.wav`, `mix_no_bgm.wav`, `bgm_only.wav`, and the intermediate `voice_tempo.wav`.
`render.py` requires the audio to match `END` (±0.1 s) — re-run `audio.py` after changing the timeline.

Habit: put a `swish` 0.05 s before each cut, a `pop` on each circle/badge, a `riser` 0.45 s before the price and a
cash/金額 sound on it, a `whoosh` + `pop` on the end card.

## COVERS

See `covers.py` docstring for each layout's fields. Image sources are `(clip, second[, zoom, cx, cy])`.
