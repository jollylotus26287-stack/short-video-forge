# Narration

## Engines

**ElevenLabs (web app)** — the best-sounding option tried for Japanese short-form.
- Settings that worked for a calm, warm Japanese voice: model *Eleven v4*, stability 50 %, similarity 75 %,
  MP3 44.1 kHz. Pick one voice and keep it across a series.
- Each generation returns two takes; take 1 is usually fine. Listen anyway.
- ~200 Japanese characters cost ~90–100 credits (2026).
- If you drive the web app with a browser agent: the text box is a rich-text editor (click inside, select all, insert
  text); generate with ⌘/Ctrl+Enter; the newest takes' download buttons are the only ones on the page — older takes are
  in the History panel. Clicking a second download in a row can trigger the browser's "allow multiple downloads"
  prompt. Anything already typed in the text box is lost when you replace it, so copy it out first and restore it after.
- The UI changes often; re-check selectors rather than trusting old ones.

**macOS `say`** — free, offline, good enough for drafts and demos: `say -v Kyoko -f script.txt -o v.aiff`
(`-v Samantha` for English). **espeak-ng** on Linux. Check the voice license before using system voices in
commercial videos.

## Write the script for the voice, not for the screen

- Numbers and prices: write them as they must be read. 「1円」→「いちえん」, "$1" → "one dollar". Captions still show 1円 / $1.
- Acronyms: spell them in kana / words (SNS →「エスエヌエス」, URL →「ユーアールエル」).
- Dates: write the reading (3月3日 →「さんがつみっか」) if the engine stumbles.
- Short sentences. One breath per caption.

## Clean up

```bash
ffmpeg -i take1.mp3 -ar 48000 -ac 1 -af loudnorm=I=-16:TP=-1.5 voice.wav
```

`audio.py` also speeds narration by `TEMPO` (1.06 default — TTS is a touch slow for short-form) and shifts it by `LEAD`.

## Check it says what the script says

```bash
python3 scripts/words.py voice.wav ja script.txt
```

Compare the transcript with the script. Harmless differences: kana↔kanji, acronyms returned as letters, numbers as
digits, punctuation. Real problems: skipped words, wrong readings (a misread word comes back as nonsense; 「いちえん」 from a weak
voice may come back as "1F" or "1L" — listen to decide), cut-off endings. Regenerate those lines. Run it again on the final mix to make sure music and SFX
did not bury the voice.

## Timing

- `python3 scripts/voice_times.py voice.wav` → spoken spans via `silencedetect` (−38 dB, 0.18 s gaps). Good for sentence
  boundaries and caption in/out points.
- `python3 scripts/words.py voice.wav <lang>` → word starts/ends. Use them for the exact frame a word lands (price slam on 「いちえん」, a circle on
  「これ？」). Whisper word times are good to about ±0.05 s; nudge by looking at the contact sheet.
- Put the times as comments at the top of the timeline file so the next edit does not need to re-measure.
