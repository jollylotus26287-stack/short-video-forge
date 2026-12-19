# short-video-forge

[English](README.md) · [简体中文](README.zh-CN.md) · **日本語**

縦型ショート動画（TikTok / Reels / Shorts）をコードで編集するためのエージェント用 skill です。すべてのフレームを
Python で合成して ffmpeg に渡すので、予告動画を何本も作るときもタイムラインファイルを数枚書くだけで済みます。
実際のライブコマース予告で作って使ってきたもので、ドキュメントのルールは実際のフィードバックから来ています。

![プレビュー](docs/contact_sheet_ja.jpg)

## 収録 skill

| Skill | 内容 | ライセンス |
| --- | --- | --- |
| [`short-video-forge`](skills/short-video-forge/SKILL.md) | 一連のワークフローとスクリプト：台本 → TTS ナレーション（whisper で読み間違いを確認）→ 素材の下準備（iPhone の HDR を SDR に）→ フレーム合成（カットのパンチイン、9 種類のトランジション、座布団なしのテロップ、価格のドン、手書きの丸、スタンプ、実際のアイコン位置を指すエンドカード）→ 自動生成の著作権フリー BGM と効果音・ナレーションに合わせたダッキング → 6 種類の異なるレイアウトのサムネイル → 投稿文。トーク動画（口播）の編集メモと DaVinci Resolve のスクリプト API メモ付き。 | MIT |
| [`rea-video`](skills/rea-video/SKILL.md) | 参考動画をカットごとに分解（実写 / AI / 3D / テンプレ、字幕、音、リズム）し、再現プランを出す。作者 [JuneYaooo](https://github.com/JuneYaooo/rea-video)、無改変で同梱。 | Apache-2.0 |
| [`hypit`](skills/hypit/SKILL.md) | Hypit で生成素材を使って動画を演出・制作する。作者 [Hypit.AI](https://github.com/hypit-ai/hypit)、無改変で同梱。 | Hypit ライセンス（Apache 2.0 ＋追加条件。第三者通知を参照） |

## インストール

[skills CLI](https://github.com/vercel-labs/skills)（Claude Code、Codex などに対応）：

```bash
npx skills add jollylotus26287-stack/short-video-forge                      # 3 つともインストール
npx skills add jollylotus26287-stack/short-video-forge --skill short-video-forge
```

または `skills/` から必要なフォルダを `~/.claude/skills/`（Claude Code）や各エージェントの skill フォルダにコピーしてください。

`short-video-forge` に必要なもの：PATH 上の ffmpeg/ffprobe、Python 3.10 以上（numpy・opencv-python-headless・Pillow）、
日本語対応の太字フォント（macOS と Noto Sans CJK は自動検出。簡体字中国語はタイムラインの `FONTS` で中国語フォントを指定）。任意：`mlx-whisper` または `openai-whisper`。

## 試す

```bash
git clone https://github.com/jollylotus26287-stack/short-video-forge.git
cd short-video-forge/skills/short-video-forge
python3 -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt
cd scripts
./make_demo.sh ../examples/ja_live_teaser ja             # デモ用の合成素材 + システム音声のナレーション
E=../examples/ja_live_teaser
TL=$E/timeline.py python audio.py $E/voice.wav $E/out/audio
TL=$E/timeline.py python render.py x $E/out/sheet.jpg --preview 0.5,2,4,6,8
TL=$E/timeline.py python render.py $E/out/audio/mix_full.wav $E/out/teaser.mp4
TL=$E/timeline.py python covers.py $E/out/covers
```

英語版のサンプルは `examples/demo_en`（`make_demo.sh ../examples/demo_en en`）。

あとはエージェントに頼むだけです。例：「./footage の素材で 10 秒の予告を 3 本、日本語ナレーション、素材の使い回しなし、サムネイルと投稿文も。」

![サムネイル](docs/covers.jpg)

## ライセンス

本リポジトリ独自のコードとドキュメントは MIT。同梱のサードパーティ skill はそれぞれのライセンスに従います。Dela Gothic One は SIL OFL 1.1。
詳しくは [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) を参照してください。
