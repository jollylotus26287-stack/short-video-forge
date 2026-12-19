# Style rules

Learned from real posts and real feedback. Each one was a correction at some point.

## Captions and on-screen text

- **No box behind captions.** No white plates, no pill backgrounds. White text with a tight shadow plus a wide soft
  shadow (`text_shadow`) reads on almost anything.
- **Accent words** (the price, "now", the product word) in the accent color with a thin white stroke.
- **Bright footage** (white shelves, white bags): don't add a box — darken a soft gradient band behind the lower
  caption (`SCRIM = 0.3`).
- **One accent color.** Red/coral for prices and CTAs. Extra colors only for a reason (e.g. the colored word *is*
  the product color: "BLUE!" in blue).
- Display type (Dela Gothic One) for hooks, prices, badges; a heavy gothic for captions; handwriting only for
  human marks ("this?", "tap here!"). The handwriting font is optional (851チカラヨワク or Klee One work; set
  `FONTS["hand"]`), otherwise the heavy font is used.
- Simplified Chinese: Japanese gothic and Dela Gothic One lack many simplified characters. The scripts fall back per
  text to a font that has them (Hiragino Sans GB, Noto Sans CJK, …) and warn if none does; for a consistent look set
  `FONTS = dict(heavy=..., bold=..., display=...)` to a Chinese font.

## "Looks AI-made" — avoid

Generic white cards, gradient rings, pill buttons, fake profile cards, fake "Follow" buttons and drawn heart counters
read as template / AI output. Instead:
- Point at the platform's **real** UI: the end card draws a hand-made arrow to where TikTok shows the creator avatar and
  pulses a ring there.
- Use hand-drawn marks (loops, arrows, stamps) with a slightly wobbly stroke.
- When asked to redesign a UI element, offer several genuinely different directions, not five variants of one card.

## Pacing

- **No fade-in at the start.** Platforms use the first frame as the default cover; a black first frame is a black cover.
- Hook text on screen from frame 0 (captions with `a=0` appear fully on the first frame, no animation). Cut on words. A cut every 0.6–1.5 s for teasers.
- Punch-in on cuts (+7 %, 0.22 s) gives energy for free; slow pushes inside shots keep stills alive.
- End card ≈1.8–1.9 s after the last word.
- Freeze + music stop + pause icon is a strong "stop scrolling" beat; use once.

## Content

- **No brand names** in voice, captions or post copy when selling second-hand / clearance goods: some platforms flag
  it. Products on screen do not need blurring.
- **No internal data** in public copy: view counts, retention, "comeback" talk. That is for reports, not captions.
- **No unverifiable claims** ("50% off", "all unused", "100% authentic"). Use what you can stand behind
  ("starts at 1円", "the price is up to you").
- **No dates** unless the user insists: a dated teaser expires. "Live now" end cards must go out after the stream starts.
- AI-generated stills or clips: tell the user to switch on the platform's AI-generated label.

## Footage

- iPhone HDR (HLG) footage looks grey and flat untreated → `prep.sh` (hable tone-map + small contrast/saturation lift).
- Material reuse across a batch: when the user says "don't repeat footage", allocate clips (and source ranges) up
  front and write the allocation into the project README.
- Short on material: 60 fps → 0.45–0.6× slow motion, freezes, a triptych opener from unused frames.

## Delivery

- Two versions per video: with synthesized music, and without (to add licensed music in-app).
- Specs: 1080×1920, 30 fps, H.264 CRF 18, AAC 192k, −14 LUFS integrated via one fixed gain + limiter (not
  single-pass `loudnorm`, which pumps up silence).
- A project README that says how to regenerate each file. People come back weeks later for "the same, but…".
