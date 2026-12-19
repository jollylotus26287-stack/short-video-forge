"""Cover (thumbnail) generator: 1080x1920 covers in six distinct layouts + a profile-grid preview.

Rules (from real posting):
  * Keep everything important inside the centered 3:4 area (y 240..1680): profile grids only show that crop.
  * Leave the lower-left corner empty: the platform overlays the view count there.
  * Covers in one batch must use DIFFERENT layouts, not the same layout with a new photo and title.

Usage:
  TL=path/to/timeline.py python covers.py <out_dir>

The timeline defines COVERS = [dict(name=..., layout=..., ...)]; image sources are (clip, second[, zoom, cx, cy]).
Layouts and their fields (all text optional unless noted):
  sticker : bg, title=[(text, size), ...], tagline, sticker=(top, main, bottom)
  grid    : cells=[4 sources], circle=(cx, cy, rx, ry, angle), label=(text, x, y), headline, pre, price, suffix
  split   : bg, lines=[text, text], price (white on the accent block), suffix
  stamp   : bg, pre, question, price, stamp
  bands   : bg, kicker, headline, accent=[words], rows=[(source, num, word, (r,g,b), blur)], pre, price, suffix
  pause   : bg, top, mid, price, suffix
"""
import math
import os
import sys

import cv2
import numpy as np

from fx import (WHITE, crop_fill, grab, hand_ellipse_pts, logo_pm, make_stamp, marker_stroke, num_badge, over, over_c,
                pause_icon, resolve_media, set_colors, setup_fonts, text_block, text_pm, text_shadow, with_shadow, word_pm)
import fx
from tlbase import load_timeline, rel

if len(sys.argv) < 2:
    sys.exit(__doc__)
tl = load_timeline()
W, H = tl.W, tl.H
if (W, H) != (1080, 1920):
    sys.exit("short-video-forge: cover layouts are designed for 1080x1920")
CLIP_DIR = rel(tl, getattr(tl, "CLIP_DIR", "clips"))
LOGO = rel(tl, getattr(tl, "LOGO", None))
setup_fonts({k: rel(tl, v) for k, v in (getattr(tl, "FONTS", None) or {}).items()})
set_colors(getattr(tl, "ACCENT", None), getattr(tl, "ACCENT2", None))
SAFE_T, SAFE_B = 240, 1680
LOGO_S = with_shadow(logo_pm(LOGO, 230), dy=8, blur=14, strength=0.45, pad=36) if LOGO else None


def src(spec, w=W, h=H):
    """(clip, t[, z, cx, cy]) -> cover-fitted float RGB w x h"""
    name, t, *rest = spec
    z, cx, cy = (list(rest) + [1.0, 0.5, 0.5][len(rest):])[:3]
    return crop_fill(grab(resolve_media(CLIP_DIR, name), t), w, h, z=z, cx=cx, cy=cy)


def sh(pm, pad=60):
    return text_shadow(pm, pad=pad)


def shade_y(fr, stops):
    """Darken by height: stops = [(y, brightness), ...]"""
    ys = np.arange(fr.shape[0], dtype=np.float32)
    k = np.interp(ys, [s[0] for s in stops], [s[1] for s in stops]).astype(np.float32)
    fr *= k[:, None, None]


def logo(fr):
    if LOGO_S is not None:
        over(fr, LOGO_S, 30, SAFE_T + 4)


def fit(pm, max_w):
    """Scale a layer down so it is at most max_w wide."""
    if pm.shape[1] <= max_w:
        return pm
    k = max_w / pm.shape[1]
    return cv2.resize(pm, (int(pm.shape[1] * k), int(pm.shape[0] * k)), interpolation=cv2.INTER_AREA)


def fit_at(pm, cx, margin=20):
    """Scale a layer so that, centered at x=cx, it stays inside the frame (layers carry ~60 px shadow padding)."""
    return fit(pm, 2 * min(cx, W - cx) - 2 * margin + 120)


def price_combo(fr, c, cy, size=380, pre_size=92, suf_size=96, angle=-4, max_w=W - 60):
    """pre (small, above-left) + big accent price + suffix (small, right, near the baseline), laid out by real widths."""
    price = sh(text_pm(c["price"], "display", size, fill=fx.ACCENT, stroke=max(4, int(size * 0.034))), pad=70) if c.get("price") else None
    suf = sh(text_pm(c["suffix"], "heavy", suf_size)) if c.get("suffix") else None
    pw = price.shape[1] - 140 if price is not None else 0
    sw_ = suf.shape[1] - 120 if suf is not None else 0
    gap = 10 if suf is not None else 0
    total = pw + gap + sw_
    k = min(1.0, max_w / max(1, total))
    x0 = W / 2 - total * k / 2
    if price is not None:
        over_c(fr, price, x0 + pw * k / 2, cy, scale=k, angle=angle)
    if suf is not None:
        over_c(fr, suf, x0 + (pw + gap + sw_ / 2) * k, cy + size * 0.30 * k, scale=k, angle=angle)
    if c.get("pre"):
        pre = fit(sh(text_pm(c["pre"], "heavy", max(24, int(pre_size * max(k, 0.6))))), W - 40)
        px = min(max(pre.shape[1] / 2 - 40, x0 + (pre.shape[1] / 2 - 60)), W - pre.shape[1] / 2 + 40)
        price_h = (price.shape[0] - 140) * k if price is not None else 0
        over_c(fr, pre, px, cy - price_h / 2 - pre.shape[0] / 2 + 50, angle=angle)


def cover_sticker(c):
    fr = src(c["bg"]) * 0.86
    xs = np.linspace(0, 1, W, dtype=np.float32)[None, :, None]
    ys = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    fr *= 1 - 0.42 * np.exp(-(((xs - 0.15) / 0.55) ** 2 + ((ys - 0.33) / 0.20) ** 2))   # darken behind the title
    logo(fr)
    y = 470
    for text, size in c.get("title", []):
        pm = fit(sh(text_pm(text, "display", size)), W - 20); over(fr, pm, 0, y); y += int(pm.shape[0] * 0.80)
    if c.get("tagline"):
        over(fr, fit(sh(text_pm(c["tagline"], "heavy", 84, fill=fx.ACCENT, stroke=5)), W - 60), 40, y + 10)
    if not c.get("sticker") or not any(c["sticker"]):
        return fr
    top, main, bottom = (list(c["sticker"]) + ["", "", ""])[:3]
    d, ang = 560, 10
    S = d + 80
    from PIL import Image, ImageDraw
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0)); dr = ImageDraw.Draw(im)
    cc, r = S / 2, d / 2
    dr.ellipse((cc - r, cc - r, cc + r, cc + r), fill=WHITE)
    dr.ellipse((cc - r + 14, cc - r + 14, cc + r - 14, cc + r - 14), fill=fx.ACCENT2)
    rr = r - 34
    dr.ellipse((cc - rr, cc - rr, cc + rr, cc + rr), outline=(255, 255, 255, 170), width=4)

    def put(txt, key, size, cy_):
        if not txt:
            return
        f = fx.font(key, size, txt); bb = dr.textbbox((0, 0), txt, font=f)
        dy = max(abs(cy_ - cc - (bb[1] - bb[3]) / 2), abs(cy_ - cc + (bb[1] - bb[3]) / 2))   # farthest text edge from center
        chord = 2 * math.sqrt(max(1.0, (rr - 8) ** 2 - dy ** 2))                              # usable width at that height
        if bb[2] - bb[0] > chord * 0.92:                  # shrink to fit inside the circle
            f = fx.font(key, max(10, int(size * chord * 0.92 / (bb[2] - bb[0]))), txt); bb = dr.textbbox((0, 0), txt, font=f)
        dr.text((cc - (bb[0] + bb[2]) / 2, cy_ - (bb[1] + bb[3]) / 2), txt, font=f, fill=WHITE)
    put(top, "heavy", 62, cc - r * 0.50)
    put(main, "display", 236, cc + r * 0.02)
    put(bottom, "heavy", 84, cc + r * 0.56)
    over_c(fr, with_shadow(fx.pil_to_pm(im), dy=18, blur=26, strength=0.55, pad=60), 760, 1330, angle=ang)
    return fr


def cover_grid(c):
    g = 14
    cw, ch = (W - g) // 2, (H - g) // 2
    fr = np.ones((H, W, 3), np.float32)
    for i, s in enumerate(c["cells"][:4]):
        x0, y0 = (i % 2) * (cw + g), (i // 2) * (ch + g)
        fr[y0:y0 + ch, x0:x0 + cw] = src(s, cw, ch)
    shade_y(fr, [(0, 0.55), (420, 0.80), (760, 0.95), (900, 0.70), (1020, 0.70), (1180, 0.95), (1250, 0.85), (1650, 0.45), (H, 0.40)])
    logo(fr)
    if c.get("circle"):
        cx, cy, rx, ry, ang = c["circle"]
        marker_stroke(fr, hand_ellipse_pts(cx, cy, rx, ry, ang, n=120), 13)
    if c.get("label"):
        txt, lx, ly = c["label"]
        over_c(fr, fit(sh(text_pm(txt, "hand", 140), pad=50), W - 80), lx, ly, angle=-8)
    if c.get("headline"):
        over_c(fr, fit(sh(text_pm(c["headline"], "display", 128)), W - 40), W / 2, 960)
    price_combo(fr, c, 1440)
    return fr


def cover_split(c):
    fr = src(c["bg"])
    shade_y(fr, [(0, 0.55), (300, 0.70), (900, 0.80), (1150, 0.70)])
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    edge_y = 1150 - 110 * xx / W                          # diagonal cut, low left / high right
    m = np.clip(yy - edge_y, 0, 1)[..., None]
    block = np.array(fx.ACCENT2, np.float32) / 255 * (1 - 0.22 * np.clip((yy - 1100) / 820, 0, 1))[..., None]
    sd = np.clip(1 - (yy - edge_y) / 40, 0, 1) * (yy > edge_y)
    fr[:] = fr * (1 - m) + block * m
    fr *= (1 - 0.30 * sd)[..., None]
    line = np.clip(1 - np.abs(yy - edge_y) / 4, 0, 1)[..., None]
    fr[:] = fr * (1 - line) + line
    logo(fr)
    for (txt, x, y, ang) in zip(c.get("lines", []), (400, 620), (600, 830), (5, -4)):
        pm = sh(text_pm(txt, "display", 150))
        if pm.shape[1] > 2 * min(x, W - x) + 60:          # too wide for its anchor: center it instead
            x = W / 2
        over_c(fr, fit_at(pm, x), x, y, angle=ang)
    if c.get("price"):
        pm = with_shadow(text_pm(c["price"], "display", 420), dy=14, blur=20, strength=0.45, pad=60)
        px = 610 if pm.shape[1] <= 2 * (W - 610) + 60 else W / 2
        over_c(fr, fit_at(pm, px), px, 1340)
    if c.get("suffix"):
        over_c(fr, fit(with_shadow(text_pm(c["suffix"], "heavy", 112), dy=8, blur=12, strength=0.4, pad=40), W - 40), W / 2, 1580)
    return fr


def cover_stamp(c):
    fr = src(c["bg"])
    shade_y(fr, [(0, 0.55), (420, 0.62), (760, 0.70), (1200, 0.78), (1700, 0.70), (H, 0.6)])
    logo(fr)
    if c.get("pre"):
        over_c(fr, fit(sh(text_pm(c["pre"], "heavy", 86)), W - 40), W / 2, 500)
    if c.get("question"):
        over_c(fr, fit(sh(text_pm(c["question"], "display", 160)), W - 40), W / 2, 650, angle=-3)
    if c.get("price"):
        over_c(fr, fit(sh(text_pm(c["price"], "display", 470, fill=fx.ACCENT, stroke=15), pad=70), W - 40), 500, 1080, angle=-3)
    if c.get("stamp"):
        st = make_stamp(c["stamp"])
        over_c(fr, st, 620 if st.shape[1] < 900 else W / 2, 1390, scale=min(1.08, (W - 40) / st.shape[1]), angle=-13)
    return fr


def _band(img, w, h, r=30):
    m = np.zeros((h, w), np.uint8)
    cv2.rectangle(m, (r, 0), (w - r, h), 255, -1); cv2.rectangle(m, (0, r), (w, h - r), 255, -1)
    for x, y in ((r, r), (w - r, r), (r, h - r), (w - r, h - r)):
        cv2.circle(m, (x, y), r, 255, -1, lineType=cv2.LINE_AA)
    a = cv2.GaussianBlur(m, (0, 0), 0.8).astype(np.float32)[..., None] / 255
    return np.concatenate([img * a, a], 2)


def cover_bands(c):
    fr = cv2.GaussianBlur(src(c["bg"]), (0, 0), 30) * 0.40
    logo(fr)
    if c.get("kicker"):
        over_c(fr, fit(sh(text_pm(c["kicker"], "heavy", 72)), W - 220), W / 2 + 90, 330)
    if c.get("headline"):
        over_c(fr, fit(text_block(c["headline"], 150, c.get("accent", ()), font_key="display"), W - 160), W / 2 + 60, 470)
    bw, bh, y0, gap = 960, 235, 575, 20
    for i, (s, num, word, col, blur) in enumerate(c.get("rows", [])[:3]):
        img = src(s, bw, bh)
        if blur:
            img = cv2.GaussianBlur(img, (0, 0), blur)
        y = y0 + i * (bh + gap)
        over(fr, with_shadow(_band(img, bw, bh), dy=10, blur=16, strength=0.5, pad=40), 20, y - 40)
        badge = num_badge(num)
        over_c(fr, badge, max(95, badge.shape[1] / 2 - 30), y + bh / 2, angle=-4)
        over_c(fr, fit(word_pm(word, 104, col), 760), 640, y + bh / 2, angle=-3)
    price_combo(fr, c, 1490, size=250, pre_size=78, suf_size=84, angle=-3)
    return fr


def cover_pause(c):
    fr = src(c["bg"])
    fr = (fr * 0.55 + fr.mean(2, keepdims=True) * 0.45) * 0.50     # half-desaturated and dimmed: "paused"
    logo(fr)
    if c.get("top"):
        over_c(fr, fit(sh(text_pm(c["top"], "display", 116)), W - 40), W / 2, 500)
    over_c(fr, pause_icon(), W / 2, 820, scale=1.45)
    if c.get("mid"):
        over_c(fr, fit(sh(text_pm(c["mid"], "heavy", 80)), W - 40), W / 2, 1100)
    price_combo(fr, dict(price=c.get("price"), suffix=c.get("suffix")), 1360, size=400, suf_size=110, angle=-3)
    return fr


LAYOUTS = dict(sticker=cover_sticker, grid=cover_grid, split=cover_split, stamp=cover_stamp, bands=cover_bands, pause=cover_pause)


def grid_preview(ims, cols=3):
    """Profile grid: each cover cropped to its centered 3:4 area, newest first."""
    tiles = [cv2.resize(im[SAFE_T:SAFE_B], (360, 480), interpolation=cv2.INTER_AREA) for im in ims]
    while len(tiles) % cols:
        tiles.append(np.full((480, 360, 3), 255, np.uint8))
    gap_v = np.full((480, 4, 3), 255, np.uint8)
    rows = []
    for i in range(0, len(tiles), cols):
        row = [tiles[i]]
        for t_ in tiles[i + 1:i + cols]:
            row += [gap_v, t_]
        rows.append(np.hstack(row))
    out = [rows[0]]
    for r in rows[1:]:
        out += [np.full((4, r.shape[1], 3), 255, np.uint8), r]
    return np.vstack(out)


if __name__ == "__main__":
    outdir = sys.argv[1]
    os.makedirs(outdir, exist_ok=True)
    covers = getattr(tl, "COVERS", [])
    if not covers:
        sys.exit("short-video-forge: the timeline has no COVERS list")
    for i, c in enumerate(covers):
        if c.get("layout") not in LAYOUTS or not c.get("name"):
            sys.exit(f"short-video-forge: COVERS[{i}] needs name and layout ({', '.join(LAYOUTS)})")
    layouts = [c["layout"] for c in covers]
    if len(set(layouts)) < len(layouts):
        print("warning: covers in this batch reuse a layout — vary the layout, not just the photo", file=sys.stderr)
    ims = []
    for c in covers:
        if c.get("layout") not in LAYOUTS:
            sys.exit(f"short-video-forge: unknown cover layout {c.get('layout')!r} (use {', '.join(LAYOUTS)})")
        im = np.clip(LAYOUTS[c["layout"]](c) * 255, 0, 255).astype(np.uint8)
        dst = os.path.join(outdir, c["name"] + ".jpg")
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        if not cv2.imwrite(dst, cv2.cvtColor(im, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 95]):
            sys.exit(f"short-video-forge: could not write {dst}")
        ims.append(im)
    if not cv2.imwrite(os.path.join(outdir, "profile_grid_preview.jpg"), cv2.cvtColor(grid_preview(ims[::-1]), cv2.COLOR_RGB2BGR),
                       [cv2.IMWRITE_JPEG_QUALITY, 92]):
        sys.exit("short-video-forge: could not write the profile grid preview")
    print("ok", len(ims), "covers ->", outdir)
