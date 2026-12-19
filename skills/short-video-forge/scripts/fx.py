"""Shared drawing helpers for short-video-forge (used by render.py and covers.py).

Everything works on float32 RGB frames in 0..1 and on premultiplied RGBA "layers" (h, w, 4).
Design rules baked in (learned the hard way on real TikTok/Reels work):
  * captions have NO box behind them: white text + a tight shadow + a wide soft shadow
  * accent words are accent-colored with a thin white stroke so they survive busy backgrounds
  * one accent color only
"""
import math
import os
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
BUNDLED = os.path.join(HERE, "..", "fonts")

WHITE = (255, 255, 255)
ACCENT = (230, 36, 58)       # caption accent / price
ACCENT2 = (228, 31, 47)      # strokes: hand-drawn circles, stamps, badges, pulse ring

# ---------- fonts ----------
_CANDIDATES = {
    # regular-bold UI text (end-card kicker etc.)
    "bold": [
        "/System/Library/Fonts/ヒラギノ角ゴシック W6.ttc",
        "/System/Library/Fonts/Hiragino Sans GB.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/noto-cjk/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/google-noto-cjk/NotoSansCJK-Bold.ttc",
        "C:/Windows/Fonts/YuGothB.ttc",
        "C:/Windows/Fonts/msyhbd.ttc",
    ],
    # heavy caption text
    "heavy": [
        "/System/Library/Fonts/ヒラギノ角ゴシック W8.ttc",
        "/System/Library/Fonts/ヒラギノ角ゴシック W6.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/noto-cjk/NotoSansCJK-Black.ttc",
        "C:/Windows/Fonts/YuGothB.ttc",
        "C:/Windows/Fonts/msyhbd.ttc",
    ],
    # big display type (prices, hooks, badges). Dela Gothic One is bundled (SIL OFL 1.1).
    "display": [os.path.join(BUNDLED, "DelaGothicOne-Regular.ttf")],
    # extra fallbacks tried per text when the chosen font lacks a glyph (e.g. Simplified Chinese with a Japanese font)
    "fallback": [
        "/System/Library/Fonts/Hiragino Sans GB.ttc#2",          # W6 (index 0 is the thin W3)
        "/System/Library/Fonts/STHeiti Medium.ttc#1",            # Heiti SC
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc#2",  # SC face in the usual Noto CJK collection order
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc#2",
        "/usr/share/fonts/noto-cjk/NotoSansCJK-Bold.ttc#2",
        "C:/Windows/Fonts/msyhbd.ttc",
    ],
    # handwriting for "this one?" labels and end-card arrows; optional (e.g. 851チカラヨワク or Klee One), falls back to heavy
    "hand": [
        os.path.expanduser("~/Library/Fonts/851CHIKARA-YOWAKU_002.ttf"),
        "/usr/share/fonts/truetype/klee/KleeOne-SemiBold.ttf",
    ],
}
FONTS = {}


def _split(spec):
    """'path' or 'path#index' (face index inside a .ttc collection) -> (path, index)"""
    if spec and "#" in spec:
        path, _, idx = spec.rpartition("#")
        if idx.isdigit():
            return path, int(idx)
    return spec, 0


def _exists(spec):
    return bool(spec) and os.path.isfile(_split(spec)[0])


def _truetype(spec, size):
    path, idx = _split(spec)
    return ImageFont.truetype(path, size, index=idx)


def setup_fonts(overrides=None):
    """Resolve font paths. `overrides` maps bold/heavy/display/hand -> path or 'path#index' (already resolved by the
    caller). A font the user names explicitly must exist; auto-detected ones fall back quietly."""
    overrides = overrides or {}
    for key, p in overrides.items():
        if key not in ("bold", "heavy", "display", "hand"):
            sys.exit(f"short-video-forge: unknown FONTS key {key!r} (use bold/heavy/display/hand)")
        if p and not _exists(p):
            sys.exit(f"short-video-forge: font not found: FONTS[{key!r}] = {p}")
    for key in ("bold", "heavy", "display", "hand"):
        env = os.environ.get(f"SVF_FONT_{key.upper()}")
        if env and not _exists(env):
            sys.exit(f"short-video-forge: font not found: SVF_FONT_{key.upper()} = {env}")
        cands = [overrides.get(key), env] + _CANDIDATES[key]
        FONTS[key] = next((p for p in cands if _exists(p)), None)
    if not FONTS["heavy"]:
        FONTS["heavy"] = FONTS["bold"]
    if not FONTS["bold"]:
        FONTS["bold"] = FONTS["heavy"]
    if not FONTS["heavy"]:
        sys.exit("short-video-forge: no CJK-capable bold font found. Set FONTS = dict(heavy=..., bold=...) in the "
                 "timeline or SVF_FONT_HEAVY / SVF_FONT_BOLD (Noto Sans CJK works everywhere).")
    if not FONTS["display"]:
        FONTS["display"] = FONTS["heavy"]
    if not FONTS["hand"]:
        FONTS["hand"] = FONTS["heavy"]
    return FONTS


_TOFU = {}
_WARNED = set()


_SKIP_CATS = ("Cf", "Mn", "Me", "Cc", "Zs")


def clean(text):
    """Drop invisible format characters (zero-width space, joiners, variation selectors, BOM) that fonts draw as boxes."""
    import unicodedata
    return "".join(ch for ch in text if ch == "\n" or not (unicodedata.category(ch) in ("Cf", "Cc") or 0xFE00 <= ord(ch) <= 0xFE0F))


def _missing(spec, text):
    """Characters of `text` that render as the font's .notdef box (or not at all).
    Invisible/combining characters (zero-width space, variation selectors, …) are ignored."""
    import unicodedata

    def glyph(f, ch):
        im = Image.new("L", (64, 64), 0)
        ImageDraw.Draw(im).text((4, 4), ch, font=f, fill=255)
        return im.tobytes()
    if spec not in _TOFU:
        f = _truetype(spec, 48)
        _TOFU[spec] = (f, glyph(f, "\U0010fffd"))
    f, tofu = _TOFU[spec]
    out = []
    for ch in set(text):
        if ord(ch) < 0x80 or unicodedata.category(ch) in _SKIP_CATS or 0xFE00 <= ord(ch) <= 0xFE0F:
            continue
        m = glyph(f, ch)
        if m == tofu or not any(m):
            out.append(ch)
    return out


def font(key, size, text=None):
    """Font for `key`. With `text`, falls back (display -> heavy -> bold -> CJK fallbacks) to the font that covers the
    most characters, and warns once about characters no installed candidate has — instead of silent tofu boxes."""
    if not text:
        return _truetype(FONTS[key], size)
    chain = [FONTS[key]] + [FONTS[k] for k in ("heavy", "bold") if k != key] + _CANDIDATES["fallback"]
    best, best_miss, seen = None, None, []
    for p in chain:
        if _exists(p) and p not in seen:
            seen.append(p)
            miss = set(_missing(p, text))
            if not miss:
                return _truetype(p, size)
            if best_miss is None or len(miss) < len(best_miss):
                best, best_miss = p, miss
    nowhere = set.intersection(*[set(_missing(p, text)) for p in seen]) if seen else set()
    if nowhere and (key, frozenset(nowhere)) not in _WARNED:
        _WARNED.add((key, frozenset(nowhere)))
        print(f"warning: no installed font has these characters: {''.join(sorted(nowhere))} — set FONTS in the timeline",
              file=sys.stderr)
    return _truetype(best or FONTS[key], size)


def _color(c):
    if isinstance(c, str):
        c = c.lstrip("#")
        if len(c) == 3:
            c = "".join(ch * 2 for ch in c)
        return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))
    return tuple(c)


def set_colors(accent=None, accent2=None):
    global ACCENT, ACCENT2
    if accent:
        ACCENT = _color(accent)
    if accent2:
        ACCENT2 = _color(accent2)
    elif accent:
        ACCENT2 = _color(accent)


# ---------- easing ----------
def ease(p):
    p = min(1, max(0, p)); return 0.5 - 0.5 * math.cos(math.pi * p)


def eo(p):
    """exponential ease-out"""
    p = min(1, max(0, p)); return 1 - 2 ** (-10 * p) if p < 1 else 1.0


def back(p, k=1.5):
    """ease-out with a little overshoot"""
    p = min(1, max(0, p)) - 1; return 1 + (k + 1) * p ** 3 + k * p ** 2


# ---------- layers & compositing ----------
def pil_to_pm(im):
    """PIL image -> premultiplied float32 RGBA (h, w, 4), 0..1"""
    a = np.asarray(im.convert("RGBA"), dtype=np.float32) / 255
    a[..., :3] *= a[..., 3:4]
    return a


def over(dst, pm, x, y, alpha=1.0):
    """Composite layer `pm` onto frame `dst` with its top-left at (x, y)."""
    H, W = dst.shape[:2]
    h, w = pm.shape[:2]
    x0, y0 = int(round(x)), int(round(y))
    sx0, sy0 = max(0, -x0), max(0, -y0)
    dx0, dy0 = max(0, x0), max(0, y0)
    dx1, dy1 = min(W, x0 + w), min(H, y0 + h)
    if dx1 <= dx0 or dy1 <= dy0 or alpha <= 0:
        return
    s = pm[sy0:sy0 + dy1 - dy0, sx0:sx0 + dx1 - dx0]
    a = s[..., 3:4] * alpha
    dst[dy0:dy1, dx0:dx1] = dst[dy0:dy1, dx0:dx1] * (1 - a) + s[..., :3] * alpha


def over_c(dst, pm, cx, cy, scale=1.0, alpha=1.0, angle=0.0):
    """Composite centered at (cx, cy), optionally scaled / rotated (degrees, counter-clockwise)."""
    if scale != 1.0 or angle:
        h, w = pm.shape[:2]
        M = cv2.getRotationMatrix2D((w / 2, h / 2), angle, scale)
        ca, sa = abs(math.cos(math.radians(angle))), abs(math.sin(math.radians(angle)))
        nw, nh = int((w * ca + h * sa) * scale + 4), int((w * sa + h * ca) * scale + 4)
        M[0, 2] += nw / 2 - w / 2; M[1, 2] += nh / 2 - h / 2
        pm = cv2.warpAffine(pm, M, (nw, nh), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
    h, w = pm.shape[:2]
    over(dst, pm, cx - w / 2, cy - h / 2, alpha)


def with_shadow(pm, dy=16, blur=22, strength=0.28, pad=60):
    """Add a soft drop shadow under a layer (returns a new layer, `pad` larger on each side)."""
    h, w = pm.shape[:2]
    out = np.zeros((h + pad * 2, w + pad * 2, 4), np.float32)
    a = np.zeros((h + pad * 2, w + pad * 2), np.float32)
    a[pad + dy:pad + dy + h, pad:pad + w] = pm[..., 3]
    a = cv2.GaussianBlur(a, (0, 0), blur) * strength
    out[..., 3] = a
    sub = out[pad:pad + h, pad:pad + w]
    sub[...] = pm + sub * (1 - pm[..., 3:4])
    return out


def text_shadow(pm, pad=48):
    """Shadow for box-less text: a tight dark layer + a wide soft halo. Readable on bright footage without a thick outline."""
    h, w = pm.shape[:2]
    out = np.zeros((h + pad * 2, w + pad * 2, 4), np.float32)
    a = np.zeros((h + pad * 2, w + pad * 2), np.float32)
    a[pad:pad + h, pad:pad + w] = pm[..., 3]
    s1 = np.roll(cv2.GaussianBlur(a, (0, 0), 2.5), 3, axis=0) * 0.80
    s2 = np.roll(cv2.GaussianBlur(a, (0, 0), 14), 6, axis=0) * 0.60
    out[..., 3] = np.clip(np.maximum(s1, s2), 0, 0.92)
    sub = out[pad:pad + h, pad:pad + w]
    sub[...] = pm + sub * (1 - pm[..., 3:4])
    return out


def soft_blur(fr, sigma):
    """Large-radius blur done at 1/4 size (fast)."""
    H, W = fr.shape[:2]
    small = cv2.resize(fr, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    small = cv2.GaussianBlur(small, (0, 0), max(0.5, sigma / 4))
    return cv2.resize(small, (W, H), interpolation=cv2.INTER_LINEAR)


def mblur(fr, k, horiz=True):
    """Directional motion blur."""
    k = max(3, int(k) | 1)
    ker = np.zeros((k, k), np.float32)
    if horiz:
        ker[k // 2, :] = 1 / k
    else:
        ker[:, k // 2] = 1 / k
    return cv2.filter2D(fr, -1, ker)


# ---------- text ----------
def runs(line, accents):
    """Split a line into [(text, is_accent)]."""
    if isinstance(accents, str):
        accents = [accents]
    out, i = [], 0
    while i < len(line):
        hit = next((r for r in sorted(accents, key=len, reverse=True) if r and line.startswith(r, i)), None)
        if hit:
            out.append((hit, True)); i += len(hit)
        else:
            if out and not out[-1][1]:
                out[-1] = (out[-1][0] + line[i], False)
            else:
                out.append((line[i], False))
            i += 1
    return out


def text_block(text, size, accents=(), font_key="heavy", fill=WHITE, lead=1.2):
    """Multi-line centered caption; words in `accents` are drawn in the accent color with a thin white stroke."""
    if isinstance(accents, str):
        accents = (accents,)
    text = clean(text)
    lines = text.split("\n")
    f = font(font_key, size, text)
    asc, desc = f.getmetrics()
    lh = int(size * lead)
    sw = max(2, int(size * 0.05))
    ws = [int(f.getlength(ln)) for ln in lines]
    bw, bh = max(ws) + 8 + sw * 2, lh * (len(lines) - 1) + asc + desc + 8 + sw * 2
    im = Image.new("RGBA", (bw, bh), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for i, (ln, w) in enumerate(zip(lines, ws)):
        x, y = (bw - w) / 2, 4 + sw + i * lh
        for seg, acc in runs(ln, list(accents)):
            if acc:
                d.text((x, y), seg, font=f, fill=ACCENT, stroke_width=sw, stroke_fill=WHITE)
            else:
                d.text((x, y), seg, font=f, fill=_color(fill))
            x += f.getlength(seg)
    return text_shadow(pil_to_pm(im))


def text_pm(txt, font_key, size, fill=WHITE, stroke=0, stroke_fill=WHITE):
    """Tight single-line text layer (no shadow)."""
    txt = clean(txt)
    f = font(font_key, size, txt)
    d0 = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    bb = d0.textbbox((0, 0), txt, font=f, stroke_width=stroke)
    m = 10
    im = Image.new("RGBA", (bb[2] - bb[0] + m * 2, bb[3] - bb[1] + m * 2), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((m - bb[0], m - bb[1]), txt, font=f, fill=_color(fill), stroke_width=stroke, stroke_fill=stroke_fill)
    return pil_to_pm(im)


def num_badge(txt, size=118):
    """Numbered badge: accent rounded block + white display type (the block is colored, never a white box)."""
    f = font("display", size, txt)
    d0 = ImageDraw.Draw(Image.new("RGBA", (10, 10))); bb = d0.textbbox((0, 0), txt, font=f)
    pw, ph = int(size * 0.39), int(size * 0.22)
    w, h = bb[2] - bb[0] + pw * 2, bb[3] - bb[1] + ph * 2
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w - 1, h - 1), radius=int(size * 0.29), fill=ACCENT2)
    d.text((pw - bb[0], ph - bb[1]), txt, font=f, fill=WHITE)
    return with_shadow(pil_to_pm(im), dy=12, blur=18, strength=0.45, pad=50)


def word_pm(txt, size, fill):
    """Big colored word in display type, thin white stroke, soft shadow."""
    sw = max(4, int(size * 0.045))
    return text_shadow(text_pm(txt, "display", size, fill=fill, stroke=sw), pad=60)


def make_price(main, suffix, max_w):
    """Price slam: big accent `main` (e.g. "1円", "$1") + white `suffix`.
    Short suffixes sit to the right (bottom-aligned), long ones go on a second line. No card behind it."""
    suffix = suffix or ""
    f1 = font("display", 400, main)
    f2 = font("heavy", 124 if len(suffix) <= 2 else 132, suffix)
    d0 = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    b1 = d0.textbbox((0, 0), main, font=f1)
    b2 = d0.textbbox((0, 0), suffix or " ", font=f2)
    w1, h1 = b1[2] - b1[0], b1[3] - b1[1]; w2, h2 = b2[2] - b2[0], b2[3] - b2[1]
    m, gap = 20, 22
    if not suffix:
        bw, bh = m * 2 + w1, m * 2 + h1
        p1, p2 = (m, m), None
    elif len(suffix) <= 2:
        bw, bh = m * 2 + w1 + gap + w2, m * 2 + h1
        p1, p2 = (m, m), (m + w1 + gap, m + h1 - h2)
    else:
        bw, bh = m * 2 + max(w1, w2), m * 2 + h1 + 36 + h2
        p1, p2 = ((bw - w1) / 2, m), ((bw - w2) / 2, m + h1 + 36)
    im = Image.new("RGBA", (int(bw), int(bh)), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.text((p1[0] - b1[0], p1[1] - b1[1]), main, font=f1, fill=ACCENT, stroke_width=12, stroke_fill=WHITE)
    if p2:
        d.text((p2[0] - b2[0], p2[1] - b2[1]), suffix, font=f2, fill=WHITE)
    pm = text_shadow(pil_to_pm(im), pad=60)
    if pm.shape[1] > max_w:
        sc = max_w / pm.shape[1]
        pm = cv2.resize(pm, (int(pm.shape[1] * sc), int(pm.shape[0] * sc)), interpolation=cv2.INTER_AREA)
    return pm


def make_stamp(txt, size=118):
    """Rubber stamp: double ellipse + text in accent ink, with uneven ink."""
    f = font("display", size, txt)
    d0 = ImageDraw.Draw(Image.new("RGBA", (10, 10))); bb = d0.textbbox((0, 0), txt, font=f)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    w, h = tw + 150, th + 150
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse((6, 6, w - 6, h - 6), outline=ACCENT2, width=16)
    d.ellipse((30, 30, w - 30, h - 30), outline=ACCENT2, width=6)
    d.text(((w - tw) / 2 - bb[0], (h - th) / 2 - bb[1]), txt, font=f, fill=ACCENT2)
    a = np.asarray(im, np.float32) / 255
    g = np.random.default_rng(3)
    noise = cv2.GaussianBlur(g.random((h, w)).astype(np.float32), (0, 0), 2.2)
    a[..., 3] *= np.clip((noise - 0.30) * 4.0, 0.55, 1.0)
    a[..., :3] *= a[..., 3:4]
    return with_shadow(a, dy=6, blur=10, strength=0.35, pad=40)


def pause_icon():
    """Two white rounded bars with a soft shadow (no white plate)."""
    im = Image.new("RGBA", (220, 260), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for x in (30, 130):
        d.rounded_rectangle((x, 20, x + 60, 240), radius=18, fill=WHITE)
    return with_shadow(pil_to_pm(im), dy=10, blur=18, strength=0.5, pad=50)


def logo_pm(path, width):
    im = Image.open(path).convert("RGBA")
    return pil_to_pm(im.resize((width, int(im.height * width / im.width)), Image.LANCZOS))


# ---------- hand-drawn marks ----------
def hand_ellipse_pts(cx, cy, rx, ry, ang, progress=1.0, n=90):
    """Points of a hand-drawn loop: overshoots ~10% so start and end don't meet, slightly wobbly."""
    th0 = math.radians(200)
    th = th0 + np.linspace(0, 2 * math.pi * 1.10 * progress, n)
    r = 1 + 0.05 * np.sin(th * 1.7 + 0.6) + 0.07 * (th - th0) / (2 * math.pi)
    x, y = rx * r * np.cos(th), ry * r * np.sin(th)
    a = math.radians(ang)
    return np.stack([cx + x * math.cos(a) - y * math.sin(a), cy + x * math.sin(a) + y * math.cos(a)], 1).astype(np.int32)


def marker_stroke(fr, pts, width=13, fade=1.0, closed=False):
    """Draw a marker stroke: white edge + accent core + soft shadow."""
    H, W = fr.shape[:2]
    edge = np.zeros((H, W), np.float32); core = np.zeros((H, W), np.float32)
    cv2.polylines(edge, [pts], closed, 1.0, width + 9, lineType=cv2.LINE_AA)
    cv2.polylines(core, [pts], closed, 1.0, width, lineType=cv2.LINE_AA)
    edge *= fade; core *= fade
    sh = np.roll(cv2.GaussianBlur(edge, (0, 0), 7), 5, axis=0) * 0.45
    fr[:] = fr * (1 - sh[..., None])
    fr[:] = fr * (1 - edge[..., None]) + edge[..., None]
    fr[:] = fr * (1 - core[..., None]) + np.array(ACCENT2, np.float32) / 255 * core[..., None]


# ---------- footage helpers ----------
def crop_fill(img, w, h, z=1.0, cx=0.5, cy=0.5):
    """Cover-fit `img` into w x h, zoom `z`, centered on (cx, cy) in 0..1."""
    s = max(w / img.shape[1], h / img.shape[0]) * max(1.0, z)      # z < 1 would expose mirrored borders
    cw, ch = w / s, h / s
    x0 = min(max(cx * img.shape[1] - cw / 2, 0), img.shape[1] - cw)
    y0 = min(max(cy * img.shape[0] - ch / 2, 0), img.shape[0] - ch)
    M = np.array([[s, 0, -x0 * s], [0, s, -y0 * s]])
    return cv2.warpAffine(img, M, (w, h), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT)


IMAGE_EXT = (".jpg", ".jpeg", ".png", ".webp", ".bmp")


def resolve_media(folder, name):
    """Find `name` in `folder`: exact file, or name + a video/image extension."""
    p = os.path.join(folder, name)
    if os.path.isfile(p):
        return p
    for ext in (".mp4", ".mov", ".MOV", ".m4v") + IMAGE_EXT + tuple(e.upper() for e in IMAGE_EXT):
        if os.path.isfile(p + ext):
            return p + ext
    sys.exit(f"short-video-forge: media not found: {p}(.mp4/.jpg/...)")


def load_image(path):
    im = cv2.imread(path, cv2.IMREAD_COLOR)
    if im is None:
        sys.exit(f"short-video-forge: cannot read image {path}")
    return cv2.cvtColor(im, cv2.COLOR_BGR2RGB).astype(np.float32) / 255


def grab(path, t, fps=None):
    """One frame of a video at second `t` (or the image itself), float RGB."""
    if path.lower().endswith(IMAGE_EXT):
        return load_image(path)
    cap = cv2.VideoCapture(path)
    fps = fps or cap.get(cv2.CAP_PROP_FPS) or 30
    cap.set(cv2.CAP_PROP_POS_FRAMES, int(round(t * fps)))
    ok, f = cap.read(); cap.release()
    if not ok:
        sys.exit(f"short-video-forge: cannot read frame {t}s of {path}")
    return cv2.cvtColor(f, cv2.COLOR_BGR2RGB).astype(np.float32) / 255
