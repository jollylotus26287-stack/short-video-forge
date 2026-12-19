# short-video-forge

**English** · [简体中文](README.zh-CN.md) · [日本語](README.ja.md)

Agent skills for making vertical short videos (TikTok / Reels / Shorts) with code. Every frame is composited in
Python and piped to ffmpeg, so a batch of teaser variants is a few timeline files instead of hours in an editor.
Built and used on real live-commerce teasers; the rules in the docs come from real feedback.

![contact sheet](docs/contact_sheet_en.jpg)

## Skills in this repo

| Skill | What it does | License |
| --- | --- | --- |
| [`short-video-forge`](skills/short-video-forge/SKILL.md) | The workflow and scripts: script → TTS narration checked by whisper → footage prep (iPhone HDR → SDR) → frame compositor (punch-in cuts, 9 transitions, box-less captions, price slam, hand-drawn circles, stamp, end card pointing at the real avatar) → procedural royalty-free music + SFX with ducking → covers in six distinct layouts → post copy. Plus notes for talking-head (presenter) edits and DaVinci Resolve scripting. | MIT |
| [`rea-video`](skills/rea-video/SKILL.md) | Reverse-engineer a reference video shot by shot (real / AI / 3D / template, subtitles, audio, rhythm) and plan a remake. By [JuneYaooo](https://github.com/JuneYaooo/rea-video), bundled unchanged. | Apache-2.0 |
| [`hypit`](skills/hypit/SKILL.md) | Direct and produce videos with generated media using Hypit. By [Hypit.AI](https://github.com/hypit-ai/hypit), bundled unchanged. | Hypit license (Apache 2.0 + extra conditions, see notices) |

## Install

With the [skills CLI](https://github.com/vercel-labs/skills) (Claude Code, Codex and other agents):

```bash
npx skills add jollylotus26287-stack/short-video-forge                      # all three
npx skills add jollylotus26287-stack/short-video-forge --skill short-video-forge
```

Or copy the folders you want from `skills/` into `~/.claude/skills/` (Claude Code) or your agent's skills folder.

Requirements for `short-video-forge`: ffmpeg/ffprobe on PATH, Python 3.10+ with numpy, opencv-python-headless and
Pillow, and a CJK bold font (found automatically on macOS and with Noto Sans CJK; for Simplified Chinese set `FONTS`
in the timeline). Optional: `mlx-whisper` or `openai-whisper`.

## Try it

```bash
git clone https://github.com/jollylotus26287-stack/short-video-forge.git
cd short-video-forge/skills/short-video-forge
python3 -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt
cd scripts
./make_demo.sh ../examples/demo_en en                    # synthetic clips + system TTS narration
E=../examples/demo_en
TL=$E/timeline.py python audio.py $E/voice.wav $E/out/audio
TL=$E/timeline.py python render.py x $E/out/sheet.jpg --preview 0.5,2,4,5.5,7
TL=$E/timeline.py python render.py $E/out/audio/mix_full.wav $E/out/demo.mp4
TL=$E/timeline.py python covers.py $E/out/covers
```

`examples/ja_live_teaser` is the same in Japanese (macOS `say -v Kyoko`).

Then just ask your agent: *"Cut three 10-second teasers from the clips in ./footage, Japanese voice-over, don't reuse
footage, give me covers and captions."*

![covers](docs/covers.jpg)

## Licenses

Own code and docs: MIT. Bundled third-party skills keep their licenses; Dela Gothic One is SIL OFL 1.1. See
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
