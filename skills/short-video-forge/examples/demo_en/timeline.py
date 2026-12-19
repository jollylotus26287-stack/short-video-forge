# Demo: "Which one do you want?" — hand-drawn circles, price slam, end card pointing at the real avatar.
# Narration (macOS `say -v Samantha`), word times from scripts/words.py (narration seconds):
#   Which one do you want? 0.00–1.20 | This one? 1.36–2.02 | This one? 2.18–2.86 | Or this one? 3.02–3.82 (this 3.26)
#   Everything starts at 4.04–5.18 | $1 5.18–5.62 | Tap in now 5.98–6.76
# Another TTS voice will shift these: re-run words.py / voice_times.py and update the numbers.
from tlbase import *

CLIP_DIR = "clips"
END = round(T(6.76) + 1.9, 2)
BPM, KEY = 140, 2

SHOTS = [
    dict(clip="clip01", t0=0.00,    src=0.2, sp=1.0, z=(1.12, 1.02), punch=0),   # no punch on frame 0 (it is the default cover)
    dict(clip="clip02", t0=T(1.30), src=0.5),
    dict(clip="clip03", t0=T(2.12), src=0.5),
    dict(clip="clip04", t0=T(2.98), src=0.3, sp=0.8, z=(1.02, 1.16)),
    dict(clip="clip05", t0=T(3.24), src=1.0),
    dict(clip="clip06", t0=T(4.00), src=0.8, sp=1.2),
    dict(clip="clip07", t0=T(5.10), src=0.3, sp=0.55, z=(1.04, 1.16)),
]
TRANS = {1: ("whipR", 0.20), 2: ("dissolve", 0.20), 3: ("flash", 0.14), 4: ("slideL", 0.26), 5: ("glitch", 0.18)}

CAPS = [
    dict(a=0.00, b=1.30, text="Which one\ndo you want?", style="hook", accent=["want?"]),
    dict(a=3.02, b=3.24, text="Or...", style="main"),
    dict(a=4.04, b=5.15, text="Everything starts at", style="main"),
    dict(a=5.98, b=None, text="Tap in now!", style="main", accent=["now!"]),
]
finish(SHOTS, CAPS, END)

PRICE = (T(5.18), T(5.98) - 0.05)
PRICE_TEXT, PRICE_SUFFIX = "$1", "START"
CONFETTI = (T(5.00), T(5.98))
ENDCARD = T(5.98) - 0.05
ENDCARD_TEXT = dict(kicker="WE ARE", title="LIVE!", sub="Everything\nstarts at $1", sub_accent=("$1",), hand="tap here!")

CIRCLE_LABEL = "this?"
CIRCLES = [   # t = when it starts drawing (must fall inside the shot it belongs to); pixels; lx/ly/lang = handwritten label
    dict(t=T(1.36) - 0.04, cx=545, cy=975, rx=420, ry=230, ang=-7, lx=300, ly=560, lang=-8),
    dict(t=T(2.18) - 0.04, cx=500, cy=1130, rx=440, ry=300, ang=-14, lx=730, ly=590, lang=7),
    dict(t=T(3.26), cx=610, cy=1110, rx=460, ry=180, ang=-3, lx=320, ly=1420, lang=-6),
]

SFX = [   # (video seconds, synth name or file in SFX_DIR, gain)
    (0.00, "whoosh", 0.8),
    (T(1.30) - 0.05, "swish", 1.0), (CIRCLES[0]["t"], "pop", 1.2),
    (T(2.12) - 0.05, "swish", 1.0), (CIRCLES[1]["t"], "pop", 1.2),
    (T(2.98) - 0.10, "whoosh", 0.8), (CIRCLES[2]["t"], "pop", 1.2),
    (T(4.00) - 0.05, "swish", 1.0), (T(5.10) - 0.05, "swish", 1.0),
    (T(5.18) - 0.45, "riser", 1.0), (T(5.18) - 0.02, "chaching", 0.9),
    (ENDCARD - 0.12, "whoosh", 1.0), (ENDCARD + 0.20, "pop", 1.0),
]

# Three covers, three different layouts.
COVERS = [
    dict(name="cover_1_sticker", layout="sticker", bg=("clip02", 1.0), title=[("WHICH", 250), ("ONE?", 250)],
         tagline="live now", sticker=("everything", "$1", "start")),
    dict(name="cover_2_grid", layout="grid", cells=[("clip01", 1.0), ("clip04", 1.0), ("clip06", 1.0), ("clip07", 1.0)],
         circle=(812, 560, 150, 268, -8), label=("this?", 560, 380), headline="Which one?", pre="all", price="$1", suffix="start"),
    dict(name="cover_3_split", layout="split", bg=("clip05", 1.5, 1.1, 0.5, 0.4), lines=["Open it,", "open it!"],
         price="$1", suffix="START"),
]
