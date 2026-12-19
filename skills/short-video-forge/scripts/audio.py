"""Mix a short video's soundtrack: procedural royalty-free music + synthesized (or file) sound effects + narration,
with sidechain ducking. Writes mix_full.wav, mix_no_bgm.wav (for platform music) and bgm_only.wav.

Usage:
  TL=path/to/timeline.py python audio.py <narration audio | -> <out_dir>

Timeline fields used: TEMPO, LEAD, END, SFX = [(video_seconds, name, gain)], optional BPM, KEY, BGM_MUTE, SFX_DIR.
SFX names: ding pop whoosh swish chaching riser glitch box stamp stop, or an audio file name inside SFX_DIR.
"""
import os
import subprocess
import sys
import wave

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tlbase import load_timeline, rel

if len(sys.argv) < 3:
    sys.exit(__doc__)
_tl = load_timeline()
TEMPO, LEAD, END, SFX = _tl.TEMPO, _tl.LEAD, _tl.END, getattr(_tl, "SFX", [])
SFX_DIR = rel(_tl, getattr(_tl, "SFX_DIR", "."))

SR = 48000
rng = np.random.default_rng(7)
N = int(END * SR)


def read_wav(p):
    with wave.open(p) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
        if w.getnchannels() == 2:
            x = x.reshape(-1, 2).mean(1)
        assert w.getframerate() == SR
    return x


def write_wav(p, x):
    x = np.clip(x, -1, 1)
    if x.ndim == 1:
        x = np.stack([x, x], 1)
    with wave.open(p, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((x * 32767).astype(np.int16).tobytes())


def env(n, a=0.002, d=0.2):
    t = np.arange(n) / SR
    e = np.exp(-t / d)
    na = max(1, int(a * SR))
    e[:na] *= np.linspace(0, 1, na)
    return e


# frequency-domain filters (numpy only; 2nd-order Butterworth magnitude response)
def _filt(x, gain_fn):
    n = len(x); X = np.fft.rfft(x, 2 * n)
    f = np.fft.rfftfreq(2 * n, 1 / SR)
    return np.fft.irfft(X * gain_fn(np.maximum(f, 1e-3)), 2 * n)[:n]


def hp(x, fc):
    return _filt(x, lambda f: 1 / np.sqrt(1 + (fc / f) ** 4))


def lp(x, fc):
    return _filt(x, lambda f: 1 / np.sqrt(1 + (f / fc) ** 4))


def bp(x, f1, f2):
    return _filt(x, lambda f: 1 / np.sqrt(1 + (f1 / f) ** 4) / np.sqrt(1 + (f / f2) ** 4))


KEY = getattr(_tl, "KEY", 0)


def midi(n):
    return 440 * 2 ** ((n + KEY - 69) / 12)


def add(buf, sig, t):
    i = int(t * SR)
    if i >= len(buf) or i + len(sig) <= 0:
        return
    j = min(len(buf), i + len(sig))
    buf[max(0, i):j] += sig[max(0, -i):j - i]


# ---------- procedural BGM: F major (transposed by KEY), F-C-Dm-Bb, tempo = timeline BPM. Royalty-free by construction. ----------
BPM = getattr(_tl, "BPM", 128)
beat = 60 / BPM
bgm = np.zeros(N)
L = np.zeros(N); R = np.zeros(N)

def kick():
    n = int(0.22 * SR); t = np.arange(n) / SR
    f = 45 + 110 * np.exp(-t / 0.03)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.001, 0.09) * 0.9

def clap():
    n = int(0.18 * SR)
    x = bp(rng.standard_normal(n), 900, 4000) * env(n, 0.001, 0.05)
    return x * 0.45

def hat():
    n = int(0.05 * SR)
    return hp(rng.standard_normal(n), 7000) * env(n, 0.0005, 0.012) * 0.22

def pluck(freqs, dur=0.22, amp=0.12):
    n = int(dur * SR); t = np.arange(n) / SR
    x = sum(np.sin(2 * np.pi * f * t) + 0.35 * np.sin(4 * np.pi * f * t) + 0.12 * np.sin(6 * np.pi * f * t) for f in freqs)
    return x * env(n, 0.003, 0.09) * amp / len(freqs)

def bass(f, dur):
    n = int(dur * SR); t = np.arange(n) / SR
    x = np.sin(2 * np.pi * f * t) + 0.5 * np.sin(4 * np.pi * f * t) + 0.25 * np.sin(6 * np.pi * f * t)
    e = np.minimum(1, np.arange(n) / (0.005 * SR)) * np.exp(-t / (dur * 0.9))
    return lp(x * e, 900) * 0.32

def bell(f, dur=0.5, amp=0.09):
    n = int(dur * SR); t = np.arange(n) / SR
    x = np.sin(2 * np.pi * f * t) + 0.4 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t / 0.05)
    return x * env(n, 0.002, 0.18) * amp

# chords: (root MIDI, triad)
chords = [(53, [65, 69, 72]), (48, [64, 67, 72]), (50, [62, 65, 69]), (46, [62, 65, 70])]
melody = [77, 76, 74, 72, 74, 76, 77, 81, 79, 77, 76, 74, 72, 74, 72, 69]  # one note per beat, loops with the chords
pluck_pat = [0, 0.5, 1.5, 2, 2.5, 3.5]   # syncopated pluck positions within a bar (beats)

bar = 4 * beat
nbars = int(np.ceil(END / bar)) + 1
for b in range(nbars):
    t0 = b * bar
    root, tri = chords[b % 4]
    intro = b == 0
    for k in range(4):
        tb = t0 + k * beat
        if not intro:
            add(bgm, kick(), tb)
        if k in (1, 3):
            add(bgm, clap(), tb)
        add(bgm, hat(), tb + beat / 2)
        if not intro:
            add(bgm, bass(midi(root), beat * 0.45), tb)
            add(bgm, bass(midi(root + 12), beat * 0.4), tb + beat / 2)
    for p in pluck_pat:
        sig = pluck([midi(n) for n in tri])
        add(L, sig * 0.9, t0 + p * beat); add(R, sig * 0.6, t0 + p * beat + 0.012)
    if b % 2 == 1:
        for k in range(4):
            m = melody[(b * 4 + k) % len(melody)]
            add(L, bell(midi(m)) * 0.6, t0 + k * beat); add(R, bell(midi(m)), t0 + k * beat)

# 1 s fade-out at the end
fade = np.ones(N); nf = min(N, int(1.0 * SR)); fade[N - nf:] = np.linspace(1, 0, nf)
for m0, m1 in getattr(_tl, "BGM_MUTE", []):          # mute the music here (30 ms ramps, no clicks) — e.g. a freeze-frame gag
    i0, i1, r = max(0, min(N, int(m0 * SR))), max(0, min(N, int(m1 * SR))), int(0.03 * SR)
    if i1 <= i0:
        continue
    fade[i0:i1] = 0
    fade[max(0, i0 - r):i0] *= np.linspace(1, 0, i0 - max(0, i0 - r))
    fade[i1:i1 + r] *= np.linspace(0, 1, len(fade[i1:i1 + r]))
bgmL = (bgm + L) * fade; bgmR = (bgm + R) * fade

# ---------- sound effects (synthesized) ----------
sfx = np.zeros(N)

def s_ding():
    return bell(midi(96), 0.6, 0.5) + bell(midi(91), 0.6, 0.3)

def s_pop():
    n = int(0.12 * SR); t = np.arange(n) / SR
    f = 300 + 900 * np.exp(-t / 0.02)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.001, 0.04) * 0.5

def s_whoosh(dur=0.35):
    n = int(dur * SR); t = np.arange(n) / SR
    x = rng.standard_normal(n)
    e = np.sin(np.pi * t / dur) ** 2
    lo = bp(x, 400, 2500) * (1 - t / dur) + bp(x, 1500, 7000) * (t / dur)
    return lo * e * 0.35

def s_swish():
    return s_whoosh(0.22) * 0.55

def s_chaching():
    out = np.zeros(int(0.9 * SR))
    hit = bp(rng.standard_normal(int(0.08 * SR)), 2000, 8000) * env(int(0.08 * SR), 0.0005, 0.02) * 0.6
    out[:len(hit)] += hit
    for i, m in enumerate([88, 93, 96, 100]):
        s = bell(midi(m), 0.6, 0.28)
        k = int((0.04 + i * 0.045) * SR); out[k:k + len(s)] += s[:len(out) - k]
    return out

def s_riser():
    dur = 0.45; n = int(dur * SR); t = np.arange(n) / SR
    f = 300 + 2500 * (t / dur) ** 2
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.15 + bp(rng.standard_normal(n), 2000, 9000) * 0.25
    return x * (t / dur) ** 1.5

def s_glitch():
    out = np.zeros(int(0.3 * SR))
    for k in range(5):
        n = int(0.025 * SR); s = bp(rng.standard_normal(n), 1500, 6000) * 0.4
        i = int(k * 0.055 * SR); out[i:i + n] += s
    return out

def s_box():
    """cardboard flaps opening: low thump + a little cardboard rub"""
    n = int(0.25 * SR); t = np.arange(n) / SR
    f = 70 + 90 * np.exp(-t / 0.025)
    thump = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.001, 0.07) * 0.9
    rub = bp(rng.standard_normal(n), 300, 2500) * env(n, 0.004, 0.05) * 0.35
    return thump + rub + np.concatenate([np.zeros(int(0.03 * SR)), s_whoosh(0.22)[:n - int(0.03 * SR)]]) * 0.5


def s_stamp():
    """rubber stamp: short low thump + paper slap"""
    n = int(0.2 * SR); t = np.arange(n) / SR
    f = 90 + 160 * np.exp(-t / 0.015)
    thump = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.0005, 0.05) * 1.0
    slap = bp(rng.standard_normal(n), 800, 5000) * env(n, 0.0005, 0.018) * 0.7
    return thump + slap


def s_stop():
    """tape stop: falling pitch hum + a little noise, 0.4 s"""
    dur = 0.4; n = int(dur * SR); t = np.arange(n) / SR
    f = 420 * (1 - t / dur) ** 2 + 30
    x = (np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.4 * np.sin(4 * np.pi * np.cumsum(f) / SR)) * 0.35
    x += bp(rng.standard_normal(n), 200, 2000) * 0.08
    return x * (1 - t / dur) * np.minimum(1, t / 0.005)


def load_mp3(name):
    """an audio file from SFX_DIR (or an absolute path) -> 48 kHz mono"""
    path = name if os.path.isabs(os.path.expanduser(name)) else os.path.join(SFX_DIR, name)
    path = os.path.expanduser(path)
    if not os.path.isfile(path):
        sys.exit(f"short-video-forge: SFX {name!r} is neither a synth ({', '.join(SFXF)}) nor a file ({path})")
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True)
    if r.returncode != 0:
        sys.exit(f"short-video-forge: cannot decode SFX {path}:\n{r.stderr.decode(errors='replace')}")
    return np.frombuffer(r.stdout, dtype=np.float32).astype(np.float64)


SFXF = dict(ding=s_ding, pop=s_pop, whoosh=s_whoosh, swish=s_swish, chaching=s_chaching, riser=s_riser, glitch=s_glitch, box=s_box,
            stamp=s_stamp, stop=s_stop)
for t, k, g in SFX:
    if k in SFXF:
        add(sfx, SFXF[k]() * g, t)
    else:                                            # any audio file ffmpeg can decode
        add(sfx, load_mp3(k) * g * 1.1, t)          # library SFX are typically around -17 LUFS; compensates the global 0.55 below

# ---------- narration ----------
voice_src, outdir = sys.argv[1], sys.argv[2]
os.makedirs(outdir, exist_ok=True)
voice = np.zeros(N)
if voice_src != "-":
    vtmp = os.path.join(outdir, "voice_tempo.wav")      # intermediate: narration after atempo
    r = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", voice_src, "-af", f"atempo={TEMPO}", "-ar", str(SR), "-ac", "1", vtmp],
                       capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f"short-video-forge: cannot read narration {voice_src}:\n{r.stderr}")
    v = read_wav(vtmp)
    add(voice, v, LEAD)
    over_s = LEAD + len(v) / SR - END
    if over_s > 0.05:
        print(f"warning: narration runs {over_s:.2f}s past END ({END}s) and is cut off — raise END", file=sys.stderr)
else:
    v = np.zeros(SR)

# duck the music under the voice (sidechain)
k = min(N, int(0.08 * SR))
ve = np.convolve(np.abs(voice), np.ones(k) / k, mode="same")[:N]
ve = ve / (ve.max() + 1e-9)
duck = 1 - 0.55 * np.clip(ve * 3, 0, 1)

def rms(x):
    return np.sqrt(np.mean(x ** 2)) + 1e-12

# voice to -16 dB RMS, music to -23 dB (then ducked)
_on = fade > 0.5                                    # level the music on the part that actually plays
bgm_gain = 10 ** (-23 / 20) / rms(((bgmL + bgmR) / 2)[_on] if _on.any() else (bgm + L))
if np.abs(v).max() > 0:
    voice = voice * (10 ** (-16 / 20) / rms(v))
sfx = sfx * 0.55

mixL = voice + sfx + bgmL * bgm_gain * duck
mixR = voice + sfx + bgmR * bgm_gain * duck
peak = max(np.abs(mixL).max(), np.abs(mixR).max())
g = 0.89 / peak if peak > 0.89 else 1.0
write_wav(os.path.join(outdir, "mix_full.wav"), np.stack([mixL * g, mixR * g], 1))
# version without music: add licensed music inside the TikTok / Reels app instead
nob = voice + sfx
write_wav(os.path.join(outdir, "mix_no_bgm.wav"), nob * min(1, 0.89 / (np.abs(nob).max() + 1e-9)))
bo = np.stack([bgmL, bgmR], 1) * bgm_gain * 1.6
write_wav(os.path.join(outdir, "bgm_only.wav"), bo * min(1, 0.89 / (np.abs(bo).max() + 1e-9)))
print("ok", END, "s")
