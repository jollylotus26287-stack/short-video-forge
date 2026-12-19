#!/usr/bin/env python3
"""Word-level timestamps + transcript check for a narration file, using mlx-whisper (Apple Silicon) or openai-whisper.

Usage: python words.py <narration audio> [language, e.g. ja/en/zh] [script.txt]
Prints every word with start/end (narration seconds). With a script file, also prints the transcript next to the
script so you can confirm nothing was skipped or misread. Expect harmless differences: kana written as kanji,
spelled-out acronyms ("ディーエム") coming back as letters ("DM"), numbers as digits, punctuation.
"""
import sys

if len(sys.argv) < 2:
    sys.exit(__doc__)
path = sys.argv[1]
lang = sys.argv[2] if len(sys.argv) > 2 else None
script = open(sys.argv[3], encoding="utf-8").read().strip() if len(sys.argv) > 3 else None
try:
    import mlx_whisper
    r = mlx_whisper.transcribe(path, path_or_hf_repo="mlx-community/whisper-large-v3-turbo", language=lang, word_timestamps=True)
except ImportError:
    try:
        import whisper                                   # pip install openai-whisper
    except ImportError:
        sys.exit("install mlx-whisper (Apple Silicon) or openai-whisper:  pip install mlx-whisper  /  pip install openai-whisper")
    r = whisper.load_model("turbo").transcribe(path, language=lang, word_timestamps=True)
for seg in r["segments"]:
    for w in seg.get("words", []):
        print(f"{w['start']:6.2f} – {w['end']:6.2f}  {w['word'].strip()}")
print("\ntranscript:", r["text"].strip())
if script:
    print("script:    ", script)
