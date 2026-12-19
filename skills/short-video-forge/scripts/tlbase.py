"""Timeline helpers. A timeline file does `from tlbase import *`, then defines SHOTS / TRANS / CAPS / ... (see references/timeline.md).

Two clocks:
  * narration time: seconds in the raw TTS file (what whisper / silencedetect report)
  * video time:     seconds in the finished video = LEAD + narration_time / TEMPO
Write caption and effect times in narration time via T(...), so re-timing the voice never means re-typing numbers.
"""
import importlib.util
import os
import sys

TEMPO = 1.06     # narration is sped up by this factor (atempo) — TTS is usually a touch slow for short-form
LEAD = 0.20      # narration starts this many seconds into the video
FPS = 30
W, H = 1080, 1920
SRC_FPS = 60     # frame rate of prepared footage (prep.sh outputs 60 fps)


def configure(tempo=None, lead=None):
    """Change TEMPO / LEAD for this timeline. Use as:  TEMPO, LEAD = configure(tempo=1.0, lead=0.3)"""
    global TEMPO, LEAD
    if tempo is not None and not 0.5 <= tempo <= 2.0:
        sys.exit("short-video-forge: tempo must be between 0.5 and 2.0")
    if tempo is not None:
        TEMPO = tempo
    if lead is not None:
        LEAD = lead
    return TEMPO, LEAD


def T(v, tempo=None, lead=None):
    """narration time -> video time"""
    return round((LEAD if lead is None else lead) + v / (TEMPO if tempo is None else tempo), 3)


def finish(shots, caps, end):
    """Fill in derived fields. Shots: t1 = next shot's t0 (last one runs to `end`).
    Captions: `a`/`b` are narration seconds -> t0/t1 video seconds (b=None runs to the end)."""
    for i, s in enumerate(shots):
        s["t1"] = shots[i + 1]["t0"] if i + 1 < len(shots) else end
    for c in caps:
        c["t0"] = 0.0 if c["a"] <= 0 else T(c["a"])        # a=0 means "on screen from frame 0" (frame 0 is the default cover)
        c["t1"] = end if c.get("b") is None else T(c["b"])


def load_timeline(spec=None):
    """Load a timeline module from a file path (or a module name on sys.path).
    `spec` defaults to the TL environment variable. Relative paths inside the timeline (CLIP_DIR, SFX_DIR, LOGO, FONTS,
    SFX files) are resolved against the timeline file's folder (tl._dir)."""
    spec = spec or os.environ.get("TL")
    if not spec:
        sys.exit("short-video-forge: set TL=path/to/timeline.py")
    if spec.endswith(".py") and not os.path.exists(spec):
        sys.exit(f"short-video-forge: timeline not found: {spec}")
    here = os.path.dirname(os.path.abspath(__file__))
    if here not in sys.path:
        sys.path.insert(0, here)
    if os.path.exists(spec):
        path = os.path.abspath(spec)
        name = os.path.splitext(os.path.basename(path))[0]
        mod_spec = importlib.util.spec_from_file_location(name, path)
        tl = importlib.util.module_from_spec(mod_spec)
        mod_spec.loader.exec_module(tl)
        tl._dir = os.path.dirname(path)
    else:
        tl = importlib.import_module(spec)
        tl._dir = os.path.dirname(os.path.abspath(tl.__file__))
    me = sys.modules[__name__]
    if getattr(tl, "TEMPO", TEMPO) != me.TEMPO or getattr(tl, "LEAD", LEAD) != me.LEAD:
        sys.exit("short-video-forge: the timeline's TEMPO/LEAD differ from the ones T() uses (assigned directly, or configure() "
                 "called without taking its result). Write  TEMPO, LEAD = configure(tempo=..., lead=...)  right after the import.")
    for k in ("SHOTS", "END"):
        if not hasattr(tl, k):
            sys.exit(f"short-video-forge: the timeline must define {k}")
    return tl


def rel(tl, p):
    """Resolve a path from a timeline relative to the timeline's folder (~ expanded)."""
    if not p:
        return None
    p = os.path.expanduser(p)
    return p if os.path.isabs(p) else os.path.normpath(os.path.join(tl._dir, p))
