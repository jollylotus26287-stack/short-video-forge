"""Frame-by-frame compositor for vertical short videos: footage (video or photos) with punch-in cuts and transitions,
box-less captions, a price slam with confetti, hand-drawn circles, stamp, pause icon, blur, and an end card that points
at the platform's real avatar. Frames are piped to ffmpeg and muxed with the mixed audio track.

Usage:
  TL=path/to/timeline.py python render.py <mix.wav> <out.mp4>
  TL=path/to/timeline.py python render.py x <sheet.jpg> --preview 0.5,2,4.8     # contact sheet of chosen seconds

Every effect is an optional field in the timeline (see references/timeline.md); leave it out and it is not drawn.
"""
import math
import os
import subprocess
import sys

import cv2
import numpy as np

from fx import (WHITE, back, ease, eo, font, grab, hand_ellipse_pts, logo_pm, make_price, make_stamp, marker_stroke,
                mblur, num_badge, over, over_c, pause_icon, resolve_media, setup_fonts, set_colors, soft_blur,
                text_block, text_pm, text_shadow, with_shadow, word_pm, IMAGE_EXT, load_image)
import fx
from tlbase import load_timeline, rel

if len(sys.argv) < 3:
    sys.exit(__doc__)
tl = load_timeline()
SHOTS, END = tl.SHOTS, tl.END
CAPS = getattr(tl, "CAPS", [])
if any("t1" not in s for s in SHOTS) or any("t0" not in c for c in CAPS):
    from tlbase import finish
    finish(SHOTS, CAPS, END)                             # the timeline forgot finish(); it is idempotent
TRANS = getattr(tl, "TRANS", {})
FPS, W, H, SRC_FPS = tl.FPS, tl.W, tl.H, tl.SRC_FPS
if (W, H) != (1080, 1920):
    sys.exit("short-video-forge: layouts are designed for 1080x1920; render at that size and scale down with ffmpeg if needed")
CLIP_DIR = rel(tl, getattr(tl, "CLIP_DIR", "clips"))
PRICE = getattr(tl, "PRICE", None)                 # (t0, t1) video seconds
PRICE_TEXT = getattr(tl, "PRICE_TEXT", "$1")
PRICE_SUFFIX = getattr(tl, "PRICE_SUFFIX", "START")
CONFETTI = getattr(tl, "CONFETTI", None)           # (t0, t1)
ENDCARD = getattr(tl, "ENDCARD", None)             # start time of the end card
ENDCARD_TEXT = dict(kicker="NOW", title="LIVE!", sub="Tap the avatar\nto join", sub_accent=("avatar",),
                    hand="tap here!")
ENDCARD_TEXT.update(getattr(tl, "ENDCARD_TEXT", {}))
AVATAR = getattr(tl, "AVATAR", (985, 1035))        # where the platform draws the creator avatar (TikTok, 1080x1920)
CIRCLES = getattr(tl, "CIRCLES", [])
CIRCLE_LABEL = getattr(tl, "CIRCLE_LABEL", "this?")
STAMP = getattr(tl, "STAMP", None)                 # dict(t, t_end, text, x, y, ang)
BLURS = getattr(tl, "BLURS", [])                   # [(t0, t1, strength)]
PAUSE = getattr(tl, "PAUSE", None)                 # (t0, t1)
SCRIM = getattr(tl, "SCRIM", 0.0)                  # darken the band behind lower captions (0 = off)
LOGO = rel(tl, getattr(tl, "LOGO", None))
CAP_Y = getattr(tl, "CAP_Y", 0.735)                # default y of "main" captions (fraction of height)
CAP_SIZE = getattr(tl, "CAP_SIZE", 72)

setup_fonts({k: rel(tl, v) for k, v in (getattr(tl, "FONTS", None) or {}).items()})
set_colors(getattr(tl, "ACCENT", None), getattr(tl, "ACCENT2", None))

AUDIO, OUT = sys.argv[1], sys.argv[2]
PREVIEW = None
if "--preview" in sys.argv:
    try:
        PREVIEW = [float(x) for x in sys.argv[sys.argv.index("--preview") + 1].split(",")]
    except (IndexError, ValueError):
        sys.exit("short-video-forge: --preview needs seconds, e.g. --preview 0.5,2,4")
rng = np.random.default_rng(42)


# ---------- footage ----------
class Clip:
    """Sequential frame reader (render time only moves forward); reopens on backward / far seeks. Photos are static."""

    def __init__(self, name):
        self.path = resolve_media(CLIP_DIR, name)
        self.still = self.path.lower().endswith(IMAGE_EXT)
        if self.still:
            img = load_image(self.path)
            self.img = fx.crop_fill(img, W, H)
            self.n = 1
            return
        cap = cv2.VideoCapture(self.path)
        self.n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        self.fps = cap.get(cv2.CAP_PROP_FPS) or SRC_FPS        # each clip's own frame rate (prepared footage: 60)
        cap.release()
        self.cap, self.pos, self.raw, self.cache = None, -1, None, {}

    def at(self, sec):
        return self.frame(int(round(sec * (self.fps if not self.still else 1))))

    def frame(self, idx):
        if self.still:
            return self.img
        idx = max(0, min(self.n - 1, idx))
        if idx in self.cache:
            return self.cache[idx]
        if self.cap is None or idx < self.pos or idx > self.pos + 120:
            if self.cap is not None:
                self.cap.release()
            self.cap = cv2.VideoCapture(self.path)
            if idx > 0:
                self.cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
            self.pos = idx - 1
        while self.pos < idx:
            ok, f = self.cap.read()
            if not ok:                                   # past the end: hold the last frame
                break
            self.pos += 1; self.raw = f
        if self.raw is None:
            sys.exit(f"short-video-forge: cannot decode {self.path}")
        im = cv2.cvtColor(self.raw, cv2.COLOR_BGR2RGB).astype(np.float32) / 255
        if im.shape[:2] != (H, W):                       # unprepared footage: cover-fit
            im = fx.crop_fill(im, W, H)
        self.cache[idx] = im
        _LRU.append((self, idx))
        while len(_LRU) > _LRU_MAX:                      # global budget (~25 MB per 1080x1920 float frame)
            c, k = _LRU.pop(0)
            c.cache.pop(k, None)
        return im


_clips = {}
_LRU, _LRU_MAX = [], 12


def clip(name):
    if name not in _clips:
        _clips[name] = Clip(name)
    return _clips[name]


for i, s in enumerate(SHOTS):
    if "z" in s and (len(s["z"]) != 2 or min(s["z"]) < 1.0):
        sys.exit(f"short-video-forge: SHOTS[{i}]['z'] must be (start, end) zooms >= 1.0")
    if s.get("sp", 1.0) < 0:
        sys.exit(f"short-video-forge: SHOTS[{i}]['sp'] must be >= 0")
for s in SHOTS:
    if "tri" in s:
        s["_tri"] = [(clip(c), src) for c, src in s["tri"]]
    else:
        s["_clip"] = clip(s["clip"])
        s.setdefault("src", 0.0); s.setdefault("sp", 1.0)
        s.setdefault("z", (1.04, 1.10)); s.setdefault("c", (0.5, 0.5))


def tri_frame(s, local):
    """Triptych: three frozen vertical strips settle in one after another (frame 0 is already full, never black)."""
    fr = np.zeros((H, W, 3), np.float32)
    pw = W // 3
    for i, (c, src) in enumerate(s["_tri"]):
        img = c.at(src)
        k = eo((local - 0.12 * i) / 0.30)
        z = (1.10 - 0.06 * ease(local / 2.5)) * (1 + 0.30 * (1 - k))
        strip = cv2.resize(img, (int(W * z), int(H * z)), interpolation=cv2.INTER_AREA)
        x0 = (strip.shape[1] - pw) // 2; y0 = (strip.shape[0] - H) // 2
        fr[:, i * pw:(i + 1) * pw] = strip[y0:y0 + H, x0:x0 + pw] * (0.75 + 0.25 * k)
    for i in (1, 2):
        fr[:, i * pw - 4:i * pw + 4] *= 0.15
    return fr


def shot_base(s, t, angle=0.0, zoom=1.0, dx=0.0, dy=0.0):
    local = t - s["t0"]
    if "_tri" in s:
        return tri_frame(s, local)
    src_t = max(s["src"], s["src"] + local * s["sp"])   # transitions start before t0: never show frames before `src`
    if "until" in s:                                     # freeze at `until` seconds of the source
        src_t = min(src_t, s["until"])
    img = s["_clip"].at(src_t)
    p = ease(local / max(0.01, s["t1"] - s["t0"]))
    z = max(1.0, (s["z"][0] + (s["z"][1] - s["z"][0]) * p) * zoom)   # z < 1 would expose mirrored borders
    if s.get("punch", 1) and local >= 0:                 # punch-in on the cut
        z *= 1 + 0.07 * (1 - eo(local / 0.22))
    cx, cy = s["c"][0] * W, s["c"][1] * H
    hw, hh = W / z / 2, H / z / 2
    cx = min(max(cx, hw), W - hw); cy = min(max(cy, hh), H - hh)
    M = np.array([[z, 0, W / 2 - z * cx], [0, z, H / 2 - z * cy]], dtype=np.float64)
    if angle:
        R = cv2.getRotationMatrix2D((W / 2, H / 2), angle, 1.0)
        M = R @ np.vstack([M, [0, 0, 1]])
    M[0, 2] += dx; M[1, 2] += dy
    sc = s.get("scroll")
    if sc and local < sc + 0.25:                         # feed-scroll entrance that slams to a stop at `scroll` s
        u = local / sc
        off = H * 1.6 * (1 - eo(u)) if u < 1 else -26 * math.sin((local - sc) / 0.25 * math.pi) * (1 - (local - sc) / 0.25)
        M[1, 2] += off
        fr = cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
        return mblur(fr, 5 + 140 * (1 - eo(u)) if u < 1 else 3, horiz=False)
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


# ---------- captions ----------
CAP_L = []
for c in CAPS:
    acc = c.get("accent", c.get("red", ()))
    st = c.get("style", "main")
    if st == "hook":                                     # big opener
        pm = text_block(c["text"], c.get("size", 112), acc, font_key="display" if c.get("font") == "display" else "heavy",
                        fill=c.get("fill", WHITE))
        cy = H * c.get("y", 0.60)
    elif st == "num":                                    # numbered badge
        pm, cy = num_badge(c["text"], c.get("size", 118)), H * c.get("y", 0.20)
    elif st == "word":                                   # big colored word
        pm, cy = word_pm(c["text"], c.get("size", 190), c.get("fill", WHITE)), H * c.get("y", 0.50)
    else:                                                # lower caption
        pm = text_block(c["text"], c.get("size", CAP_SIZE), acc, font_key="display" if c.get("font") == "display" else "heavy",
                        fill=c.get("fill", WHITE))
        cy = H * c.get("y", CAP_Y)
    max_w = W + 60                                       # layers carry ~48-60 px of shadow padding on each side
    if pm.shape[1] > max_w:                              # too long for the frame: scale down (and warn — better to break the line)
        k = max_w / pm.shape[1]
        pm = cv2.resize(pm, (int(pm.shape[1] * k), int(pm.shape[0] * k)), interpolation=cv2.INTER_AREA)
        print(f"warning: caption {c['text']!r} is wider than the frame; scaled to {k:.0%} (consider a line break)", file=sys.stderr)
    CAP_L.append((c, st, pm, cy))

_YY = np.arange(H, dtype=np.float32)


def captions(fr, t):
    if SCRIM:                                            # soft gradient darkening behind the lower caption (not a box)
        for c, st, pm, cy in CAP_L:
            if st == "main" and c["t0"] <= t < c["t1"] and cy > H * 0.5:
                a = min(1, (t - c["t0"]) / 0.12 if c["t0"] > 0 else 1, (c["t1"] - t) / 0.08 if c["t1"] < END else 1)
                g = SCRIM * a * np.exp(-((_YY - cy) / 150) ** 2)
                fr *= (1 - g)[:, None, None]
                break
    for c, st, pm, cy in CAP_L:
        if not (c["t0"] <= t < c["t1"]):
            continue
        age = t - c["t0"] if c["t0"] > 0 else 9.0      # frame-0 captions are fully there from the first frame
        k = eo(age / 0.35)
        a = min(1, age / 0.10, (c["t1"] - t) / 0.08 if c["t1"] < END else 1)
        if st in ("hook", "word"):                       # slam down from 1.25x
            sc = 1.25 - 0.25 * eo(age / 0.22)
            over_c(fr, pm, W * c.get("x", 0.5), cy, scale=sc, alpha=a, angle=c.get("ang", 0))
        elif st == "num":                                # bounce in from the left
            k2 = back(age / 0.30, 2.2)
            over_c(fr, pm, W * c.get("x", 0.27) - 260 * (1 - k2), cy, alpha=a, angle=c.get("ang", -4))
        else:                                            # rise in
            over_c(fr, pm, W * c.get("x", 0.5), cy + 26 * (1 - k), scale=0.96 + 0.04 * k, alpha=a, angle=c.get("ang", 0))


# ---------- price slam ----------
PRICE_PM = make_price(PRICE_TEXT, PRICE_SUFFIX, W + 60) if PRICE else None


def price_layer(fr, t):
    """Drops from 1.9x to 1x in 0.16 s, white flash + shake on landing; background dims while it shows."""
    if not PRICE:
        return
    age = t - PRICE[0]
    if age < 0 or t >= PRICE[1]:
        return
    a = min(1, age / 0.05, (PRICE[1] - t) / 0.10)
    fr *= 1 - 0.38 * a
    land = 0.16
    if age < land:
        sc = 1.9 - 0.9 * eo(age / land)
        shake_x = shake_r = 0.0
    else:
        u = age - land
        sc = 1.0 + 0.035 * math.exp(-u * 9) * math.cos(u * 30)
        shake_x = 14 * math.exp(-u * 10) * math.sin(u * 75)
        shake_r = 1.6 * math.exp(-u * 10) * math.sin(u * 60)
    over_c(fr, PRICE_PM, W / 2 + shake_x, H * 0.44, scale=sc, alpha=a, angle=-2.5 + shake_r)
    if land <= age < land + 0.09:
        fr[:] = fr + (1 - fr) * 0.45 * (1 - (age - land) / 0.09)


# ---------- end card: point at the REAL avatar instead of drawing a fake profile card / button ----------
if ENDCARD is not None:
    E = ENDCARD_TEXT
    END_LOGO = with_shadow(logo_pm(LOGO, 400), dy=10, blur=16, strength=0.45, pad=40) if LOGO else None
    def _fitw(pm, w):                                    # left column must stay clear of the avatar ring on the right
        if pm is None or pm.shape[1] <= w:
            return pm
        k = w / pm.shape[1]
        return cv2.resize(pm, (int(pm.shape[1] * k), int(pm.shape[0] * k)), interpolation=cv2.INTER_AREA)
    _COL = AVATAR[0] - 150                               # usable width of the left column (incl. shadow padding)
    END_KICK = _fitw(text_shadow(text_pm(E["kicker"], "bold", 64)), _COL) if E.get("kicker") else None
    END_BIG = _fitw(text_shadow(text_pm(E["title"], "display", 156)), _COL) if E.get("title") else None
    END_SUB = _fitw(text_block(E["sub"], 64, E.get("sub_accent", ())), _COL) if E.get("sub") else None
    END_HAND = _fitw(text_shadow(text_pm(E["hand"], "hand", 78)), 560) if E.get("hand") else None
    _top = 210 if END_LOGO is not None else 420


def endcard_layer(fr, t):
    if ENDCARD is None:
        return
    age = t - ENDCARD
    if age < 0:
        return
    k = eo(age / 0.5)                                    # left column slides in, staggered
    if END_LOGO is not None:
        over(fr, END_LOGO, 40 - 60 * (1 - k), _top, k)
    if END_KICK is not None:
        over(fr, END_KICK, 70 - 80 * (1 - eo((age - 0.08) / 0.5)), 640, eo((age - 0.08) / 0.3))
    if END_BIG is not None:
        over(fr, END_BIG, 40 - 100 * (1 - eo((age - 0.14) / 0.5)), 715, eo((age - 0.14) / 0.3))
    if END_SUB is not None:
        over(fr, END_SUB, 20 - 80 * (1 - eo((age - 0.22) / 0.5)), 930, eo((age - 0.22) / 0.3))
    AV_X, AV_Y = AVATAR
    u = min(1, max(0, (age - 0.45) / 0.5))               # hand-drawn arrow, one stroke in 0.5 s
    if u > 0:
        P0, P1, P2 = np.array([560, 1255.0]), np.array([860, 1300.0]), np.array([AV_X - 70, AV_Y + 55.0])
        ts = np.linspace(0, u, 60)
        pts = np.array([(1 - q) ** 2 * P0 + 2 * (1 - q) * q * P1 + q ** 2 * P2 + np.array([0, 3 * math.sin(q * 19)]) for q in ts], np.int32)
        lay = np.zeros((H, W), np.float32)
        cv2.polylines(lay, [pts], False, 1.0, 11, lineType=cv2.LINE_AA)
        if u >= 1:
            tip = pts[-1].astype(np.float32); dirv = tip - pts[-6]; dirv /= np.linalg.norm(dirv) + 1e-6
            nrm = np.array([-dirv[1], dirv[0]])
            for sg in (1, -1):
                q = tip - dirv * 46 + nrm * 30 * sg
                cv2.line(lay, tuple(tip.astype(int)), tuple(q.astype(int)), 1.0, 11, lineType=cv2.LINE_AA)
        sh = np.roll(cv2.GaussianBlur(lay, (0, 0), 6), 4, axis=0) * 0.5
        fr[:] = fr * (1 - sh[..., None])
        fr[:] = fr * (1 - lay[..., None]) + lay[..., None]
    if END_HAND is not None:
        over_c(fr, END_HAND, 470, 1235, angle=6, alpha=eo((age - 0.55) / 0.3))
    if age > 0.9:                                        # pulsing ring on the real avatar
        for ph in (0, 0.45):
            v = ((age - 0.9 + ph) % 0.9) / 0.9
            lay = np.zeros((H, W), np.float32)
            cv2.circle(lay, (int(AV_X), int(AV_Y)), int(70 + 60 * eo(v)), 1.0, 7, lineType=cv2.LINE_AA)
            m = lay[..., None] * 0.8 * (1 - v)
            fr[:] = fr * (1 - m) + np.array(fx.ACCENT2, np.float32) / 255 * m


# ---------- hand-drawn circles + label ----------
KORE = text_shadow(text_pm(CIRCLE_LABEL, "hand", 150), pad=50) if CIRCLES and CIRCLE_LABEL else None
for c in CIRCLES:                                        # a circle disappears when its shot ends
    c.setdefault("t_end", next((s["t1"] for s in SHOTS if s["t0"] <= c["t"] < s["t1"]), END))


def circles_layer(fr, t):
    for c in CIRCLES:
        age = t - c["t"]
        if age < 0 or t >= c["t_end"]:
            continue
        fade = min(1, (c["t_end"] - t) / 0.12)
        pts = hand_ellipse_pts(c["cx"], c["cy"], c["rx"], c["ry"], c.get("ang", 0), progress=eo(age / 0.30))
        marker_stroke(fr, pts, 13, fade)
        k = (age - 0.10) / 0.28
        if k > 0 and KORE is not None and "lx" in c:
            over_c(fr, KORE, c["lx"], c["ly"], scale=0.6 + 0.4 * back(k, 2.0), alpha=min(1, k * 3) * fade, angle=c.get("lang", 0))


# ---------- stamp / pause / blur ----------
STAMP_PM = make_stamp(STAMP["text"]) if STAMP else None
if STAMP:
    STAMP.setdefault("t_end", next((s["t1"] for s in SHOTS if s["t0"] <= STAMP["t"] < s["t1"]), END))


def stamp_layer(fr, t):
    if not STAMP:
        return
    age = t - STAMP["t"]
    if age < 0 or t >= STAMP["t_end"]:
        return
    land = 0.12
    sc, a = (2.2 - 1.2 * eo(age / land), min(1, age / 0.04)) if age < land else (1.0, 1.0)
    fade = min(1, (STAMP["t_end"] - t) / 0.10)
    over_c(fr, STAMP_PM, STAMP.get("x", W / 2), STAMP.get("y", H * 0.5), scale=sc, alpha=a * fade, angle=STAMP.get("ang", -12))


PAUSE_PM = pause_icon() if PAUSE else None


def pause_layer(fr, t):
    if not PAUSE or not (PAUSE[0] <= t < PAUSE[1]):
        return
    age = t - PAUSE[0]
    a = min(1, (PAUSE[1] - t) / 0.10)
    over_c(fr, PAUSE_PM, W / 2, H * 0.26, scale=0.5 + 0.5 * back(age / 0.25, 2.5), alpha=a)


def blur_amount(t):
    """BLURS entries: (t0, t1, strength[, ramp_s]). Default ramp 0.25 s (the frame visibly goes blurry);
    use ramp 0 to be blurred from the first frame. Not a privacy tool: frames before t0 are sharp."""
    for b in BLURS:
        t0, t1, sg = b[:3]
        ramp = b[3] if len(b) > 3 else 0.25
        if t0 <= t < t1:
            return sg * (eo((t - t0) / ramp) if ramp > 0 else 1.0) * min(1, (t1 - t) / 0.08)
    return 0


# ---------- confetti ----------
CONF_COLS = [fx.ACCENT, (255, 255, 255), (247, 205, 96), (255, 140, 160)]
CONF = [dict(x=rng.uniform(0, W), y=rng.uniform(-H, H * 0.3), v=rng.uniform(260, 480), sw=rng.uniform(15, 50), f=rng.uniform(0.8, 2.0),
             ph=rng.uniform(0, 6.3), rot=rng.uniform(-6, 6), w=rng.uniform(12, 22), h=rng.uniform(6, 10), c=CONF_COLS[rng.integers(4)])
        for _ in range(70)]
BURST_P = [dict(a=rng.uniform(0, 2 * np.pi), v=rng.uniform(700, 1400), w=rng.uniform(12, 22), h=rng.uniform(6, 10),
                rot=rng.uniform(-10, 10), c=CONF_COLS[rng.integers(4)]) for _ in range(80)]


def quad(cx, cy, w, h, ang, flip):
    w = w * (0.25 + 0.75 * abs(flip))
    ca, sa = math.cos(ang), math.sin(ang)
    pts = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
    return np.array([[cx + x * ca - y * sa, cy + x * sa + y * ca] for x, y in pts], dtype=np.int32)


def confetti(fr, t):
    if not CONFETTI or not (CONFETTI[0] <= t <= CONFETTI[1]):
        return
    age = t - CONFETTI[0]
    if min(1, (CONFETTI[1] - t) / 0.3) < 0.5:
        return
    for p in CONF:
        y = p["y"] + p["v"] * age
        if y > H + 50:
            continue
        x = p["x"] + p["sw"] * math.sin(p["ph"] + age * p["f"] * 2 * math.pi)
        cv2.fillConvexPoly(fr, quad(x, y, p["w"], p["h"], p["rot"] * age, math.cos(p["ph"] + age * 5)), tuple(c / 255 for c in p["c"]), lineType=cv2.LINE_AA)
    a = t - (PRICE[0] if PRICE else CONFETTI[0])
    if 0 <= a <= 1.2:                                    # burst from the price
        for p in BURST_P:
            x = W / 2 + math.cos(p["a"]) * p["v"] * a
            y = H * 0.43 + math.sin(p["a"]) * p["v"] * a + 1000 * a * a
            cv2.fillConvexPoly(fr, quad(x, y, p["w"], p["h"], p["rot"] * a, math.cos(a * 9 + p["a"])), tuple(c / 255 for c in p["c"]), lineType=cv2.LINE_AA)


# ---------- transitions ----------
def split_open(A, Bs, t, q):
    """The outgoing frame opens from the middle like box flaps, revealing the next shot."""
    u = ease(q) ** 1.3
    fr = shot_base(Bs, t, zoom=1.06 - 0.06 * u)
    a = shot_base(A, t)
    off = int(u * W / 2 * 1.08)
    half = W // 2
    if off < half:
        fr[:, :half - off] = a[:, off:half] * (1 - 0.25 * u)
        fr[:, half + off:] = a[:, half:W - off] * (1 - 0.25 * u)
        for x0, sgn in ((half - off, 1), (half + off, -1)):
            for i in range(28):
                x = x0 + sgn * i
                if 0 <= x < W:
                    fr[:, x] *= 1 - 0.45 * (1 - i / 28) * (1 - u * 0.5)
    return fr


_KINDS = {"cut", "dissolve", "flash", "slideU", "slideL", "glitch", "whipR", "whipL", "split"}
for _j, (_k, _d) in TRANS.items():
    if not (isinstance(_j, int) and 0 <= _j < len(SHOTS) - 1):
        sys.exit(f"short-video-forge: TRANS key {_j!r} must be a shot index 0..{len(SHOTS) - 2} (transition from shot i to i+1)")
    if _k not in _KINDS:
        sys.exit(f"short-video-forge: unknown transition {_k!r} at TRANS[{_j}] (use {', '.join(sorted(_KINDS))})")


def base_frame(t):
    idx = max([i for i, s in enumerate(SHOTS) if s["t0"] <= t + 1e-6], default=0)
    for j, (kind, d) in TRANS.items():
        if d <= 0 or kind == "cut" or j + 1 >= len(SHOTS):
            continue
        A, Bs = SHOTS[j], SHOTS[j + 1]
        B = Bs["t0"]
        if kind == "split":                              # starts at the cut point
            if B <= t < B + d:
                return split_open(A, Bs, t, (t - B) / d)
            continue
        if B - d / 2 <= t < B + d / 2:
            q = (t - (B - d / 2)) / d
            if kind == "dissolve":
                return shot_base(A, t) * (1 - ease(q)) + shot_base(Bs, t) * ease(q)
            if kind == "flash":
                fr = shot_base(A if q < 0.5 else Bs, t)
                w = 1 - abs(q - 0.5) * 2
                return fr * (1 - 0.85 * w) + 0.85 * w
            if kind == "slideU":                         # next shot pushes up from below
                u = ease(q); a = shot_base(A, t); b = shot_base(Bs, t)
                off = int(H * u); fr = np.empty_like(a)
                fr[:H - off] = a[off:]; fr[H - off:] = b[:off]
                return mblur(fr, 3 + 60 * (1 - abs(q - 0.5) * 2), horiz=False)
            if kind == "slideL":                         # card flip to the left, with a dark seam
                u = ease(q); a = shot_base(A, t); b = shot_base(Bs, t)
                off = int(W * u); fr = np.empty_like(a)
                fr[:, :W - off] = a[:, off:]; fr[:, W - off:] = b[:, :off]
                if 0 < off < W:
                    fr[:, max(0, W - off - 6):W - off] *= 0.2
                return mblur(fr, 3 + 60 * (1 - abs(q - 0.5) * 2))
            if kind == "glitch":                         # RGB split + jittered slices
                fr = shot_base(A if q < 0.5 else Bs, t).copy()
                w = 1 - abs(q - 0.5) * 2
                g = np.random.default_rng(int(t * 1000))
                sh = int(40 * w)
                fr[..., 0] = np.roll(fr[..., 0], sh, axis=1); fr[..., 2] = np.roll(fr[..., 2], -sh, axis=1)
                for _ in range(int(10 * w) + 1):
                    y0 = int(g.integers(0, H - 60)); hh = int(g.integers(20, 160))
                    fr[y0:y0 + hh] = np.roll(fr[y0:y0 + hh], int(g.integers(-120, 120) * w), axis=1)
                return fr * (1 + 0.08 * w)
            if kind in ("whipR", "whipL"):               # whip pan; whipR = next shot comes in from the right
                sg = 1 if kind == "whipR" else -1
                if q < 0.5:
                    u = ease(q * 2); fr = shot_base(A, t, angle=8 * u * sg, dx=-W * 0.7 * u * sg)
                else:
                    u = ease((1 - q) * 2); fr = shot_base(Bs, t, angle=-8 * u * sg, dx=W * 0.7 * u * sg)
                return mblur(fr, 5 + 120 * (1 - abs(q - 0.5) * 2))
    return shot_base(SHOTS[idx], t)


def render(t):
    fr = base_frame(t).astype(np.float32)
    b = blur_amount(t)
    if b > 0:
        fr = soft_blur(fr, 1 + b) * (1 - 0.38 * min(1, b / 20))
    if ENDCARD is not None and t >= ENDCARD:              # end card: last shot blurs and dims
        k = eo((t - ENDCARD) / 0.35)
        fr = soft_blur(fr, 1 + 22 * k) * (1 - 0.32 * k)
    circles_layer(fr, t)
    stamp_layer(fr, t)
    pause_layer(fr, t)
    confetti(fr, t)
    endcard_layer(fr, t)
    price_layer(fr, t)
    captions(fr, t)            # no fade-in at t=0: platforms use the first frame as the default cover
    return np.clip(fr * 255, 0, 255).astype(np.uint8)


if __name__ == "__main__":
    if PREVIEW:
        tiles = []
        for t in PREVIEW:
            im = cv2.resize(render(t), (270, 480), interpolation=cv2.INTER_AREA)
            cv2.putText(im, f"{t:.2f}", (8, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
            tiles.append(im)
        rows = [np.hstack(tiles[i:i + 8] + [np.zeros_like(tiles[0])] * (8 - len(tiles[i:i + 8]))) for i in range(0, len(tiles), 8)]
        os.makedirs(os.path.dirname(os.path.abspath(OUT)), exist_ok=True)
        if not cv2.imwrite(OUT, cv2.cvtColor(np.vstack(rows), cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 85]):
            sys.exit(f"short-video-forge: could not write {OUT}")
        print("preview", OUT)
        sys.exit(0)

    if not os.path.isfile(AUDIO):
        sys.exit(f"short-video-forge: audio not found: {AUDIO} (run audio.py first)")
    pr = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=duration:format=duration",
                         "-of", "default=nw=1:nk=1", AUDIO], capture_output=True, text=True)
    vals = [float(v) for v in pr.stdout.split() if v.replace(".", "", 1).isdigit()]
    if pr.returncode != 0 or not vals:
        sys.exit(f"short-video-forge: {AUDIO} has no readable audio stream")
    adur = min(vals)
    if adur < END - 0.05:
        sys.exit(f"short-video-forge: audio is {adur:.2f}s but END is {END:.2f}s — re-run audio.py after changing the timeline")
    if adur > END + 0.10:
        sys.exit(f"short-video-forge: audio is {adur:.2f}s but END is {END:.2f}s — re-run audio.py after changing the timeline")
    # Loudness: one fixed gain to -14 LUFS + a peak limiter. Not loudnorm's single-pass dynamic mode, which pumps up
    # room noise and music wherever nobody is talking (openings, end cards, no-music versions).
    import json
    lm = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-i", AUDIO, "-af", "loudnorm=I=-14:TP=-1.0:print_format=json",
                         "-f", "null", "-"], capture_output=True, text=True).stderr
    try:
        gain = -14.0 - float(json.loads(lm[lm.rindex("{"):lm.rindex("}") + 1])["input_i"])
    except (ValueError, KeyError):
        gain = 0.0                                       # silent track (-inf) or unreadable: leave the level alone
    gain = max(-30.0, min(30.0, gain))
    os.makedirs(os.path.dirname(os.path.abspath(OUT)), exist_ok=True)
    root, ext = os.path.splitext(OUT)
    part = f"{root}.part{ext or '.mp4'}"                 # finished file appears only when the render succeeded
    n = int(round(END * FPS))
    ff = subprocess.Popen(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-i", AUDIO, "-map", "0:v:0", "-map", "1:a:0",
                           "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
                           "-c:a", "aac", "-b:a", "192k", "-af", f"volume={gain:.2f}dB,alimiter=limit=0.89:level=0", "-ar", "48000",
                           "-movflags", "+faststart", "-t", f"{n / FPS:.3f}", "-f", "mp4", part], stdin=subprocess.PIPE)
    ok = False
    try:
        for i in range(n):
            ff.stdin.write(render(i / FPS).tobytes())
            if i % 150 == 0:
                print(f"{i}/{n}", flush=True)
        ff.stdin.close()
        ok = ff.wait() == 0
    except BrokenPipeError:
        ff.wait()
    finally:
        if not ok:
            ff.kill(); ff.wait()
            if os.path.exists(part):
                os.remove(part)
    if not ok:
        sys.exit("short-video-forge: render failed (see the error above); no output written")
    os.replace(part, OUT)
    print("done", OUT)
