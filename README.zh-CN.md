# short-video-forge

[English](README.md) · **简体中文** · [日本語](README.ja.md)

用代码剪竖屏短视频（TikTok / Reels / Shorts）的 Agent skill。每一帧都在 Python 里合成、交给 ffmpeg 编码，
一批预告片只是几个时间线文件，不用在剪辑软件里一条条拖。这套做法是在真实的直播带货预告里做出来、用出来的，文档里的规则都来自真实的修改意见。

![预览](docs/contact_sheet_ja.jpg)

## 仓库里的 skill

| Skill | 做什么 | 许可证 |
| --- | --- | --- |
| [`short-video-forge`](skills/short-video-forge/SKILL.md) | 整套流程和脚本：写台本 → TTS 配音并用 whisper 核对 → 素材预处理（iPhone HDR 转 SDR）→ 逐帧合成（切镜冲击缩放、9 种转场、无底色字幕、价格砸字、手画圈、印章、指向平台真实头像的结尾板）→ 程序生成的免版权配乐和音效、人声侧链压低 → 六种不同版式的封面 → 视频简介。另附口播视频剪辑笔记和达芬奇（DaVinci Resolve）脚本接口笔记。 | MIT |
| [`rea-video`](skills/rea-video/SKILL.md) | 逐镜头拆解参考视频（实拍 / AI / 3D / 模板、字幕、音频、节奏），给出复刻方案。作者 [JuneYaooo](https://github.com/JuneYaooo/rea-video)，原样收录。 | Apache-2.0 |
| [`hypit`](skills/hypit/SKILL.md) | 用 Hypit 以生成式素材导演、制作视频。作者 [Hypit.AI](https://github.com/hypit-ai/hypit)，原样收录。 | Hypit 许可证（Apache 2.0 加附加条件，见第三方声明） |

## 安装

用 [skills 命令行](https://github.com/vercel-labs/skills)（Claude Code、Codex 等都能用）：

```bash
npx skills add jollylotus26287-stack/short-video-forge                      # 三个都装
npx skills add jollylotus26287-stack/short-video-forge --skill short-video-forge
```

也可以把 `skills/` 下需要的文件夹复制到 `~/.claude/skills/`（Claude Code）或你所用 Agent 的 skill 目录。

`short-video-forge` 需要：PATH 上有 ffmpeg/ffprobe；Python 3.10+，装 numpy、opencv-python-headless、Pillow；一款支持中日文的粗体字（macOS 和装了 Noto Sans CJK 的系统会自动找到）。
简体中文要注意：自带的 Dela Gothic One 和日文黑体缺很多简体字。脚本会逐段换成有这些字的字体，缺字时给出警告；想要统一的效果，请在时间线的 `FONTS` 里把 heavy、bold、display 都指定成中文字体。可选：`mlx-whisper` 或 `openai-whisper`。

## 试一下

```bash
git clone https://github.com/jollylotus26287-stack/short-video-forge.git
cd short-video-forge/skills/short-video-forge
python3 -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt
cd scripts
./make_demo.sh ../examples/ja_live_teaser ja             # 合成演示素材 + 系统语音配音
E=../examples/ja_live_teaser
TL=$E/timeline.py python audio.py $E/voice.wav $E/out/audio
TL=$E/timeline.py python render.py x $E/out/sheet.jpg --preview 0.5,2,4,6,8
TL=$E/timeline.py python render.py $E/out/audio/mix_full.wav $E/out/teaser.mp4
TL=$E/timeline.py python covers.py $E/out/covers
```

英文版示例在 `examples/demo_en`（用法相同，`make_demo.sh ../examples/demo_en en`）。

之后直接对 Agent 说就行，例如：「用 ./footage 里的素材剪三条 10 秒预告，日语配音，素材不要重复，封面和简介一起给我。」

![封面](docs/covers.jpg)

## 许可证

本仓库自己的代码和文档用 MIT。收录的第三方 skill 保留各自的许可证；Dela Gothic One 字体是 SIL OFL 1.1。详见
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。
