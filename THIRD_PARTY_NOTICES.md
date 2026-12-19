# Third-party notices

The MIT license in `LICENSE` applies to everything in this repository **except** the paths below, which are
third-party material redistributed unchanged under their own licenses.

| Path | Upstream | Version | License |
| --- | --- | --- | --- |
| `skills/rea-video/` | [JuneYaooo/rea-video](https://github.com/JuneYaooo/rea-video) (`skills/rea-video`) | commit `951275620a906f2aa16bd071af1c50aecc89be0d` | Apache License 2.0 — `skills/rea-video/LICENSE`, `skills/rea-video/NOTICE` |
| `skills/hypit/` | [hypit-ai/hypit](https://github.com/hypit-ai/hypit) (`skills/hypit`) | commit `c9e204415253734f522aac392c40fc944ffd2812` | Hypit Open Source License (Apache 2.0 with extra conditions) — `skills/hypit/LICENSE` |
| `skills/short-video-forge/fonts/DelaGothicOne-Regular.ttf` | [syakuzen/DelaGothic](https://github.com/syakuzen/DelaGothic) via Google Fonts | Google Fonts release (Copyright 2020 The Dela Gothic Project Authors) | SIL Open Font License 1.1 — `skills/short-video-forge/fonts/OFL.txt` |

Notes
- The skill folders are copied file-for-file from the upstream `skills/<name>/` directories at the commits above.
  Each folder's `LICENSE` (and `NOTICE` for rea-video) is copied from the upstream repository root.
- `rea-video` needs its own command-line tool for decomposition; see `skills/rea-video/references/setup.md`. Its docs
  refer to `docs/` and `scripts/` in the upstream repository, which are not included here. Its tool list contains
  the upstream author's sponsor links, kept as published.
- `hypit` needs the Hypit executable; see the upstream repository. Its license allows commercial use for your own
  organization (including client work). Without written permission from Hypit.AI you may not operate it as a
  multi-tenant service or offer its functionality to third parties as a hosted, managed or SaaS offering, and you
  may not sell or bundle it for commercial gain; redistributions must keep the same license. Read
  `skills/hypit/LICENSE` for the exact terms.
- Not included: an `mlx-whisper` skill used alongside these tools, because its source has no license. The
  transcription steps it covered are written from scratch in `skills/short-video-forge/scripts/words.py` and
  `skills/short-video-forge/references/narration.md`.
