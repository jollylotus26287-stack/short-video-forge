# Covers and post copy

## Covers

- Size 1080×1920. Everything important inside the **centered 3:4 area (y 240–1680)** — profile grids show only that.
- Keep the **lower-left corner empty**: TikTok overlays the view count there.
- **Different layout for every cover in a batch.** Changing only the photo and the title makes a profile grid look
  like one video posted three times — users notice. `covers.py` has six layouts and warns when a batch repeats one:
  - `sticker` — full-bleed photo, big title top-left, round accent sticker with the price
  - `grid` — four product tiles, a hand-drawn loop + "this?", headline, big price
  - `split` — photo on top, diagonal accent block below with the price in white
  - `stamp` — full-bleed photo, huge price, rubber stamp across it
  - `bands` — dark blurred background, three numbered product bands (third one blurred: "secret?")
  - `pause` — desaturated, dimmed frame, big pause icon ("wait!")
- Pick cover images from the footage that video actually uses.
- Watch for big logos on products in cover crops; swap the item if a brand name would sit next to the headline.
- Check `profile_grid_preview.jpg`: newest first, the way the profile will look after posting.

## Post caption

- First line = hook, the same promise as the video. Then 1–2 short lines, then a CTA, then 3–6 hashtags.
- Same content rules as the video: no brand names, no internal metrics, no unverifiable claims, no expiring dates.
- If the team works in several languages, give the caption in the posting language and a translation underneath, in a
  file the user can copy from (one section per video).

## Deliverables checklist

- [ ] final MP4 + no-music MP4 per video
      (`render.py out/audio/mix_full.wav video.mp4` and `render.py out/audio/mix_no_bgm.wav video_no_music.mp4`)
- [ ] cover per video (+ profile grid preview)
- [ ] post caption per video (+ translation)
- [ ] project README: script, timings, footage allocation, how to regenerate
- [ ] notes on anything time-sensitive (live-now end cards, dates)
