# 例：ライブ配信の予告 — スライド／ウィップ、スタンプ、「1円から」、字幕帯の暗幕 SCRIM、日本語のエンドカード。
# ナレーション（macOS `say -v Kyoko`）の単語時刻（words.py、原音の秒）：
#   おすすめ 0.00–0.48 | まとめて紹介 0.48–1.86 | 上も 2.04–2.48 | 下も 2.48–2.92 | 気になる物ばっかり 2.92–4.54
#   ぜんぶ 4.68–5.08 | ライブで 5.08–5.66 | いちえんから 5.66–6.54 | 待ってるね 6.76–7.44
# TTS tip: write numbers the way they must be read (「いちえん」, not「1円」); captions still show 1円.
from tlbase import *

CLIP_DIR = "clips"
END = round(T(7.44) + 1.9, 2)
BPM, KEY = 128, 0
SCRIM = 0.30                       # bright footage: darken the band behind lower captions (gradient, not a box)

SHOTS = [
    dict(clip="clip05", t0=0.00,    src=0.2, z=(1.12, 1.02), punch=0),
    dict(clip="clip02", t0=T(1.98), src=0.5),            # 上も：pushes up from below
    dict(clip="clip03", t0=T(2.44), src=0.5),            # 下も
    dict(clip="clip04", t0=T(2.88), src=0.3, sp=0.8),
    dict(clip="clip06", t0=T(4.62), src=0.5),
    dict(clip="clip07", t0=T(5.60), src=0.3, sp=0.55, z=(1.04, 1.16)),
]
TRANS = {0: ("slideU", 0.24), 1: ("slideU", 0.24), 2: ("whipR", 0.20), 3: ("split", 0.30), 4: ("flash", 0.14)}

CAPS = [
    dict(a=0.00, b=1.95, text="おすすめ", style="hook", y=0.36, size=100),
    dict(a=0.48, b=1.95, text="まとめて紹介！", style="hook", font="display", accent=["紹介"], y=0.46, size=140),
    dict(a=2.04, b=2.88, text="上も、下も", style="main"),
    dict(a=2.92, b=4.60, text="気になる物ばっかり！", style="main", accent=["気になる"]),
    dict(a=5.08, b=5.60, text="ライブで…", style="main"),
    dict(a=6.76, b=None, text="待ってるね！", style="main", accent=["待ってる"]),
]
finish(SHOTS, CAPS, END)

STAMP = dict(t=T(4.68), t_end=T(5.08) + 0.4, text="ぜんぶ！", x=620, y=900, ang=-12)   # x, y in pixels
PRICE = (T(5.66), T(6.76) - 0.05)
PRICE_TEXT, PRICE_SUFFIX = "1円", "から"
CONFETTI = (T(5.50), T(6.76))
ENDCARD = T(6.76) - 0.05
ENDCARD_TEXT = dict(kicker="ただいま", title="配信中！", sub="気になる物\nぜんぶ1円から", sub_accent=("1円",), hand="アイコンをタップ")
# LOGO = "logo.png"                # optional: transparent PNG shown on the end card and covers

SFX = [
    (0.00, "whoosh", 0.8),
    (T(1.98) - 0.10, "whoosh", 1.0), (T(2.44) - 0.10, "whoosh", 1.0),
    (T(2.88) - 0.05, "swish", 1.0), (T(4.62), "box", 1.0), (T(4.68), "stamp", 1.0),
    (T(5.60) - 0.05, "swish", 1.0), (T(5.66) - 0.45, "riser", 1.0), (T(5.66) - 0.02, "chaching", 0.9),
    (ENDCARD - 0.12, "whoosh", 1.0), (ENDCARD + 0.20, "pop", 1.0),
]

# Three covers, three different layouts.
COVERS = [
    dict(name="cover_1_stamp", layout="stamp", bg=("clip02", 1.0), pre="今夜の目玉", question="どれにする？",
         price="1円", stamp="早い者勝ち"),
    dict(name="cover_2_bands", layout="bands", bg=("clip04", 1.0), kicker="今日の注目", headline="3点セレクト", accent=["3点"],
         rows=[(("clip01", 1.0), "1", "あお", (80, 160, 255), 0), (("clip03", 1.0), "2", "きいろ", (255, 214, 0), 0),
               (("clip06", 1.0), "3", "？？？", (255, 255, 255), 14)],
         pre="どれも", price="1円", suffix="から"),
    dict(name="cover_3_pause", layout="pause", bg=("clip07", 2.0), top="見逃し注意！", mid="このあとライブ", price="1円", suffix="から"),
]
