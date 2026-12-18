"""Original cinematic motivational track (synth): sad piano intro -> pulse build -> break -> epic drums + strings.
usage: python epic.py out.wav [total_seconds]"""
import sys, wave
import numpy as np

SR = 44100
rng = np.random.default_rng(11)
BPM = 100.0; BEAT = 60 / BPM; BAR = 4 * BEAT

def T(d): return np.arange(int(d * SR)) / SR

def add(buf, x, t, v=1.0):
    i = int(t * SR)
    if i >= len(buf) or i < 0: return
    n = min(len(x), len(buf) - i); buf[i:i + n] += x[:n] * v

def fft_filter(x, lo=None, hi=None, order=4):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR) + 1e-6
    g = np.ones_like(f)
    if hi: g *= 1 / np.sqrt(1 + (f / hi) ** (2 * order))
    if lo: g *= 1 / np.sqrt(1 + (lo / f) ** (2 * order))
    return np.fft.irfft(X * g, len(x))

def adsr(n, a, d, s, r):
    e = np.full(n, s, float); na, nd, nr = int(a * SR), int(d * SR), int(r * SR)
    na = min(na, n); e[:na] = np.linspace(0, 1, na)
    nd = min(nd, n - na); e[na:na + nd] = np.linspace(1, s, nd)
    nr = min(nr, n); e[-nr:] *= np.linspace(1, 0, nr)
    return e

def saw(f, t, ph=0.0): return 2 * ((f * t + ph) % 1) - 1

def supersaw(f, d, det=0.012, voices=5):
    t = T(d); s = sum(saw(f * (1 + det * (k - voices // 2) / voices), t, rng.random()) for k in range(voices)) / voices
    return s

def piano(f, d=2.5, vol=0.18):
    t = T(d)
    s = sum(a * np.sin(2 * np.pi * f * h * t) * np.exp(-t * (1.6 + h * 0.9)) for h, a in ((1, 1), (2, .45), (3, .2), (4, .1)))
    return s * vol * adsr(len(t), 0.004, 0.1, 1, 0.08)

def strings(freqs, d, vol=0.06, bright=2400, att=0.6):
    s = sum(supersaw(f, d) for f in freqs)
    s = fft_filter(s, lo=90, hi=bright, order=2)
    return s * adsr(len(s), att, 0.3, 0.9, 0.6) * vol

def kick(vol=0.9):
    t = T(0.45); f = 50 + 110 * np.exp(-t * 30)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 7) * vol

def tom(f0=90, vol=0.6):
    t = T(0.6); f = f0 * (1 + 0.6 * np.exp(-t * 18))
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 6) + fft_filter(rng.normal(0, 1, len(t)), hi=1500) * 0.15 * np.exp(-t * 20)) * vol

def snare(vol=0.4):
    t = T(0.3); n = fft_filter(rng.normal(0, 1, len(t)), lo=1200, hi=9000) * np.exp(-t * 16)
    return (n + 0.4 * np.sin(2 * np.pi * 190 * t) * np.exp(-t * 25)) * vol

def crash(vol=0.25):
    t = T(3.0); return fft_filter(rng.normal(0, 1, len(t)), lo=5000) * np.exp(-t * 1.4) * vol

def boom(vol=1.0):
    t = T(3.5); f = 32 + 60 * np.exp(-t * 4)
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 1.2) + fft_filter(rng.normal(0, 1, len(t)), hi=500) * 0.4 * np.exp(-t * 2.5)) * vol

def riser(d, vol=0.3):
    t = T(d); n = rng.normal(0, 1, len(t)); out = np.zeros_like(n)
    for k in range(8):
        seg = slice(int(len(t) * k / 8), int(len(t) * (k + 1) / 8))
        out[seg] = fft_filter(n[seg], lo=300 + 600 * k, hi=1500 + 1500 * k)
    return out * (t / d) ** 2 * vol

def reverb(x, secs=2.2, mix=0.28):
    n = int(secs * SR); ir = rng.normal(0, 1, n) * np.exp(-np.arange(n) / SR * 3.2); ir[0] = 0
    ir = fft_filter(ir, lo=200, hi=6000); ir /= np.sqrt((ir ** 2).sum())
    L = len(x) + n; y = np.fft.irfft(np.fft.rfft(x, L) * np.fft.rfft(ir, L), L)[:len(x)]
    return x * (1 - mix) + y * mix * 0.9

# A minor epic: Am - F - C - G
CH0 = [(220.0, 261.63, 329.63), (174.61, 220.0, 261.63), (261.63, 329.63, 392.0), (196.0, 246.94, 293.66)]
ROOT0 = [55.0, 43.65, 65.41, 49.0]
ARP0 = [[440, 523.25, 659.25, 523.25], [349.23, 440, 523.25, 440], [523.25, 659.25, 783.99, 659.25], [392, 493.88, 587.33, 493.88]]

def make(total=34.0, brk=(16.3, 21.0), drop=23.4, end=30.6, semis=0, bpm=100.0, seed=11, build_from=6.0):
    global BPM, BEAT, BAR, CH, ROOT, ARP, rng
    rng = np.random.default_rng(seed)
    BPM = bpm; BEAT = 60 / BPM; BAR = 4 * BEAT
    m = 2 ** (semis / 12)
    CH = [tuple(f * m for f in c) for c in CH0]; ROOT = [f * m for f in ROOT0]; ARP = [[f * m for f in a] for a in ARP0]
    n = int((total + 1) * SR); mus = np.zeros(n); drm = np.zeros(n)
    nb = int(total / BAR) + 2
    for b in range(nb):
        t0 = b * BAR; c = b % 4
        if t0 >= end + 0.5: break
        in_break = brk[0] <= t0 < brk[1]
        epic = t0 >= drop - 0.01
        build = build_from <= t0 < brk[0]
        # piano ostinato (8ths)
        for i in range(8):
            tt = t0 + i * BEAT / 2
            if tt >= end: break
            if in_break and i % 2: continue
            f = ARP[c][i % 4] * (0.5 if in_break else 1)
            add(mus, piano(f, 2.2, 0.12 if not epic else 0.10), tt)
        # bass / low piano
        add(mus, piano(ROOT[c] * 2, 3.5, 0.22), t0)
        # strings pad
        if not in_break or True:
            vol = 0.035 if t0 < build_from else (0.05 if build else (0.03 if in_break else 0.075))
            br = 1400 if not epic else 3200
            add(mus, strings([f * (1 if not epic else 1) for f in CH[c]] + ([CH[c][0] * 2] if epic else []), BAR + 0.4, vol, br, 0.5), t0)
        # pulse low strings (16ths) in build + epic
        if build or epic:
            for i in range(16):
                tt = t0 + i * BEAT / 4
                if tt >= end: break
                s = fft_filter(supersaw(ROOT[c] * 2, BEAT / 4 * 0.9), hi=900 if build else 1600, order=2)
                add(mus, s * adsr(len(s), 0.005, 0.05, 0.6, 0.03) * (0.05 if build else 0.07), tt)
        # drums
        if build:
            add(drm, kick(0.55), t0); add(drm, kick(0.45), t0 + 2 * BEAT)
        if epic and t0 < end:
            for i, (kind, off) in enumerate([("k", 0), ("t", 1.5), ("k", 2), ("s", 1), ("s", 3), ("t", 3.5), ("t", 3.75)]):
                tt = t0 + off * BEAT
                if tt >= end: continue
                add(drm, {"k": kick(1.0), "t": tom(85 if off < 3 else 110, 0.6), "s": snare(0.45)}[kind], tt)
            if c == 0: add(drm, crash(0.18), t0)
    # transitions
    add(drm, snare(0.0), 0)
    k = 0
    while drop - 1.6 + k * BEAT / 4 < drop:                     # snare roll into the drop
        add(drm, snare(0.12 + 0.3 * k / 8), drop - 1.6 + k * BEAT / 4); k += 1
    add(mus, riser(2.4, 0.22), drop - 2.4)
    add(drm, boom(0.9), drop); add(drm, crash(0.3), drop)
    add(drm, boom(1.0), end); add(drm, crash(0.35), end)
    add(mus, strings([CH[0][0], CH[0][1], CH[0][2], 440.0, 110.0], 3.6, 0.1, 3600, 0.05), end)
    add(mus, piano(440, 3.5, 0.25), end); add(mus, piano(220, 3.5, 0.25), end)
    out = reverb(mus, 2.4, 0.32) + reverb(drm, 1.2, 0.15)
    out = out[:int(total * SR)]
    out *= np.clip(np.arange(len(out)) / (0.4 * SR), 0, 1)
    fo = int(1.2 * SR); out[-fo:] *= np.linspace(1, 0, fo)
    out = np.tanh(out / np.abs(out).max() * 1.6) / np.tanh(1.6) * 0.89
    return out

if __name__ == "__main__":
    total = float(sys.argv[2]) if len(sys.argv) > 2 else 34.0
    y = make(total)
    with wave.open(sys.argv[1], "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((y * 32767).astype(np.int16).tobytes())
    print("ok", len(y) / SR)


def write(path, **kw):
    y = make(**kw)
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((y * 32767).astype(np.int16).tobytes())
