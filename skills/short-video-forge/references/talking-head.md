# Talking-head (presenter) videos

When the footage is someone speaking to camera, the voice is the original sound, not TTS, and the edit follows the
speech. The compositor ideas still apply (captions, top bar, end info, covers), but the cut list comes from a
transcript.

## Ask first: how much editing?

Two very different deliverables — ask which one, or make both:

- **Edited**: pauses removed, jump cuts hidden, B-roll inserted.
- **Untouched**: no cuts inside the take, no zoom, no crop, original frame rate; only trim junk at the start and end.
  People ask for this when the presenter's delivery is the point. Scale the full frame to 1080×1920 only if the
  aspect ratio already matches; never crop.

Either way, always remove: slate talk and countdowns ("3, 2, 1", "OK, go", "はい" before the first line), noises
before the first word, and anything after the presenter is done (walking out of frame, "OK?" to the camera person).
Check the whole transcript for these, not just the start. Keep lines said to the audience ("bye!").

## Cut list from the transcript

1. Transcribe the original with word timestamps (`scripts/words.py original.mp4 <lang>`).
2. Write a cut list: kept ranges in source seconds, per range an optional start/end zoom, inserted B-roll ranges
   (picture only — the voice keeps running underneath), caption lines with highlight words.
3. Remove dead air at the start and long pauses between sentences; leave ~0.1–0.15 s of air so speech doesn't sound
   chopped.
4. **Hide jump cuts** by changing the zoom across the cut (e.g. 1.00 → 1.08). Decode at ~1.2× the output size so a
   push-in stays sharp.
5. Re-transcribe the finished mix and compare with the original transcript: nothing important cut, no doubled words.

## Look

- Subtle captions for presenters: white heavy gothic + a thin dark outline + soft shadow, highlight words (dates,
  times, the offer) in one accent color, a 0.12 s fade, **no bounce or slam** — the person is the energy. Still no
  white box behind captions.
- A persistent top bar (logo + one line of key info, e.g. date and time) works well for announcements; use the logo's
  own colors for the bar.
- End: after the last line, softly darken the lower third and show the key info (date / time / "OPEN!") for ~1.5 s
  instead of a generic "bye" caption.
- Light grade at most. Phone footage that is already SDR doesn't need `prep.sh` tone mapping.

## Sound

- Voice chain that works on phone audio: `highpass=f=85,afftdn=nf=-32,acompressor=threshold=-22dB:ratio=2.5:attack=8:release=120:makeup=2`.
- Music under speech: soft, no drums (plucks, bells, soft bass, shaker), ~12 dB below the voice, ducked further while
  talking.
- **Loudness: one fixed gain to −14 LUFS + a limiter.** Don't use ffmpeg `loudnorm` in single-pass dynamic mode: it
  pushes room noise and music up by tens of dB wherever nobody is talking (openings with B-roll are the worst).
  Measure integrated loudness first (`loudnorm=print_format=json` or `ebur128`), then `volume=<gain>dB,alimiter`.
  `render.py` does this for you.

## Covers and copy

Same rules as `covers-and-copy.md`. The shop's own name may appear in captions and copy (it's yours); product brand
names still shouldn't.
