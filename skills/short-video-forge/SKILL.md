---
name: short-video-forge
description: Make vertical short videos (TikTok, Reels, Shorts) end to end with code - script, TTS narration checked by whisper, footage prep (iPhone HDR to SDR), a Python frame compositor with punchy cuts, transitions, box-less captions, price slam, hand-drawn circles, stamp and an end card that points at the real avatar, procedural royalty-free music and SFX with ducking, covers in distinct layouts, and post copy. Also DaVinci Resolve scripting notes. Use when asked to edit, cut, remix or batch-produce short promo / teaser / announcement videos, make covers or thumbnails for them, or turn a reference video into a remake plan. 剪辑短视频 / 混剪 / 预告片 / 封面 / ショート動画 / 予告動画 / サムネイル.
---

# short-video-forge

You are editing short vertical videos with code: every frame is composited in Python and piped to ffmpeg, so a batch
of variants is a few timeline files, not hours in an editor. This skill is the workflow plus the scripts.

Sibling skills in this repo: `rea-video` (tear down a reference video), `hypit` (generate media / author with Hypit).
Use them when the job calls for it; this skill does not depend on them.

## Requirements

- `ffmpeg` and `ffprobe` on PATH (with `zscale` for HDR footage and `drawtext` for the demo).
- Python 3.10+ with `numpy`, `opencv-python-headless`, `Pillow` (`pip install -r requirements.txt`).
- A CJK-capable bold font. macOS (Hiragino) and Noto Sans CJK are found automatically; otherwise set `FONTS` in the
  timeline or `SVF_FONT_HEAVY` / `SVF_FONT_BOLD` / `SVF_FONT_DISPLAY` / `SVF_FONT_HAND`. Dela Gothic One (display
  type, Japanese + Latin) is bundled under SIL OFL 1.1. For Simplified Chinese set all of `heavy`, `bold`, `display`
  to a Chinese font (the scripts fall back per text and warn about missing glyphs, but a set font looks consistent).
- Optional: `mlx-whisper` (Apple Silicon) or `openai-whisper` for word timestamps and narration checks.

Scripts live in `scripts/`; run them from anywhere, pointing `TL` at a timeline file.

## Workflow

1. **Brief.** Length (9–15 s for teasers), platform, language, the one action you want (tap the live, follow, buy).
   Ask what must NOT appear: brand names some platforms flag, internal metrics, unverifiable claims
   ("50% off", "all unused"). Read `references/style-rules.md` before writing copy.
2. **Reference (optional).** If the user gives a reference video, decompose it with the `rea-video` skill first and
   borrow structure and rhythm, not assets.
3. **Script.** Hook in the first second, one idea per beat, CTA last. Several videos from the same footage: give each a
   different angle (tour / "which one?" / unboxing / "really?" / numbered list / "stop scrolling"), and offer the user
   2–3 script options to pick from when they have not specified copy.
4. **Narration.** TTS (ElevenLabs, macOS `say`, any engine) → 48 kHz WAV. Then `python3 scripts/words.py voice.wav <lang> script.txt`
   to confirm nothing was skipped or misread, and to get word times. `python3 scripts/voice_times.py voice.wav` gives sentence spans.
   Details and engine quirks: `references/narration.md`.
5. **Footage.** `scripts/prep.sh <raw_dir> <clips_dir>` → 1080×1920, 60 fps, SDR. iPhone footage is HLG HDR and looks
   grey if used raw; prep tone-maps it. Photos (JPG/PNG/WebP; convert HEIC first) can be used directly as shots.
   If each video must use different footage, plan the allocation first (which clip, which seconds, for which video) and
   keep source ranges non-overlapping; stretch short material with 0.45–0.6× slow motion (60 fps source) and freezes.
6. **Timeline.** One Python file per video: shots, transitions, captions, effects, SFX, covers. Schema with every
   field: `references/timeline.md`. Start from `examples/demo_en/timeline.py` or `examples/ja_live_teaser/timeline.py`.
7. **Audio.** `TL=t.py python3 scripts/audio.py voice.wav out/audio` (use `-` instead of a file for no narration) → `mix_full.wav`, `mix_no_bgm.wav`, `bgm_only.wav`.
   Music is synthesized (royalty-free by construction); give each video its own `BPM` / `KEY`. Deliver the no-music
   version too: on TikTok the user can add licensed music in-app.
8. **Preview, then render.** `TL=t.py python3 scripts/render.py x sheet.jpg --preview 0,1.2,2.5,...` makes a contact
   sheet in seconds; look at it (hook, each effect, price, end card) before the full render:
   `TL=t.py python3 scripts/render.py out/audio/mix_full.wav out/video.mp4` (1080×1920, 30 fps, −14 LUFS).
   Re-run `audio.py` whenever `END` changes; `render.py` refuses audio shorter than the video.
9. **Verify.** Pull frames from the MP4 and look at them; re-run `words.py` on the final mix to make sure SFX did not
   bury the voice; check loudness with `ffmpeg -i out.mp4 -af ebur128 -f null -`.
10. **Covers + copy.** `TL=t.py python3 scripts/covers.py out/covers` and a post caption per video. Rules in
    `references/covers-and-copy.md`: important content inside the centered 3:4, different layout per video,
    check `profile_grid_preview.jpg`.
11. **Deliver.** Final MP4s, no-music versions, covers, captions (with a translation if the team needs one), and a
    README in the project folder that says how to regenerate everything. Note anything time-sensitive (an end card
    that says "live now" must be posted after the stream starts).

## Effects available (all optional timeline fields)

Punch-in on cuts, slow push/pull per shot, freeze (`until`), feed-scroll entrance (`scroll`), triptych opener (`tri`);
transitions `cut dissolve flash whipR whipL slideU slideL glitch split`; captions `hook main num word` with accent
words; `PRICE` slam with confetti burst; `CIRCLES` hand-drawn loops with a handwritten label; `STAMP`; `PAUSE` icon;
`BLURS` (hide the "secret" item); `SCRIM` for captions on bright footage; `ENDCARD` that points at the platform's real
avatar position with a pulsing ring (no fake profile card or button). SFX synths: `ding pop whoosh swish chaching
riser glitch box stamp stop`, or any audio file ffmpeg can decode. Output size is fixed at 1080×1920 (layouts are
designed for it); scale down afterwards if needed.

## Other routes

- **Talking-head / presenter footage** (original voice, cut by transcript, or delivered untouched):
  `references/talking-head.md`.
- **DaVinci Resolve** (when the user wants an editable project, color grading with LUTs, or Fusion titles):
  `references/davinci-resolve.md` — what the scripting API can and cannot do, and the traps.
- **Generated media** (no footage): `hypit` skill, or an image model for stills fed into the same timeline as photo
  shots. Label AI-generated content where the platform asks for it.

## Files

| Path | What |
| --- | --- |
| `scripts/render.py` | frame compositor → MP4 / contact sheet |
| `scripts/audio.py` | music + SFX + narration mix |
| `scripts/covers.py` | six cover layouts + profile grid preview |
| `scripts/prep.sh` | footage → vertical SDR 60 fps |
| `scripts/words.py`, `scripts/voice_times.py` | word / sentence timing, narration check |
| `scripts/make_demo.sh` | synthetic clips + system-TTS narration for the examples |
| `scripts/fx.py`, `scripts/tlbase.py` | shared drawing helpers, timeline helpers |
| `references/timeline.md` | every timeline field |
| `references/narration.md` | TTS, phonetic spelling, whisper check, timing |
| `references/style-rules.md` | caption / UI / pacing rules learned from real posts |
| `references/covers-and-copy.md` | covers, captions, what not to write |
| `references/davinci-resolve.md` | Resolve scripting API notes |
| `references/talking-head.md` | presenter videos: transcript cut lists, hidden jump cuts, voice chain, loudness |
