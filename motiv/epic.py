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


# ---------------- style 2: uplifting / hopeful (major key, claps, plucks, four-on-the-floor) ----------------
def pluck(f, d=0.5, vol=0.1):
    t = T(d); s = sum(a * np.sin(2 * np.pi * f * h * t) * np.exp(-t * (9 + 4 * h)) for h, a in ((1, 1), (2, .6), (3, .35), (4, .2)))
    return s * vol * adsr(len(t), 0.002, 0.05, 1, 0.03)

def clap(vol=0.35):
    t = T(0.35); n = fft_filter(rng.normal(0, 1, len(t)), lo=900, hi=7000)
    e = np.exp(-t * 18); e[:int(0.012 * SR)] *= 1.6; e[int(0.008 * SR):int(0.016 * SR)] *= 0.4
    return n * e * vol

def hat(vol=0.08, open_=False):
    t = T(0.25 if open_ else 0.06); return fft_filter(rng.normal(0, 1, len(t)), lo=7000) * np.exp(-t * (14 if open_ else 70)) * vol

def make_uplift(total=32.0, brk=(7.4, 10.0), drop=10.4, end=27.4, semis=0, bpm=118.0, seed=21, build_from=3.0):
    global rng
    rng = np.random.default_rng(seed)
    beat = 60 / bpm; bar = 4 * beat; m = 2 ** (semis / 12)
    # D major: D - A - Bm - G (I-V-vi-IV)
    ch = [(293.66, 369.99, 440.0), (220.0, 277.18, 329.63), (246.94, 293.66, 369.99), (196.0, 246.94, 293.66)]
    root = [73.42, 55.0, 61.74, 49.0]
    mel = [[587.33, 739.99, 880.0, 739.99, 659.25, 587.33, 659.25, 739.99], [554.37, 659.25, 880.0, 659.25, 554.37, 493.88, 554.37, 659.25],
           [587.33, 739.99, 987.77, 880.0, 739.99, 659.25, 587.33, 493.88], [493.88, 587.33, 739.99, 587.33, 493.88, 440.0, 493.88, 587.33]]
    ch = [tuple(f * m for f in c) for c in ch]; root = [f * m for f in root]; mel = [[f * m for f in r] for r in mel]
    n = int((total + 1) * SR); mus = np.zeros(n); drm = np.zeros(n)
    for b in range(int(total / bar) + 2):
        t0 = b * bar; c = b % 4
        if t0 >= end + 0.5: break
        brk_ = brk[0] <= t0 < brk[1]; full = t0 >= drop - 0.01; build = build_from <= t0 < brk[0]
        # bright piano chords on every beat (quarter stabs) / held in intro & break
        if full or build:
            for i in range(4):
                tt = t0 + i * beat
                if tt < end:
                    for f in ch[c]: add(mus, piano(f * 2, 0.9, 0.05 if full else 0.035), tt)
        else:
            for f in ch[c]: add(mus, piano(f * 2, 3.0, 0.07), t0)
        # pluck melody (8ths)
        if not brk_:
            for i in range(8):
                tt = t0 + i * beat / 2
                if tt < end: add(mus, pluck(mel[c][i], 0.5, 0.08 if full else 0.06), tt)
        # bass
        if full:
            for i in range(8):
                tt = t0 + i * beat / 2
                if tt < end and i % 2 == 1:
                    s = fft_filter(supersaw(root[c] * 2, beat / 2 * 0.9, 0.006, 3), hi=700); add(mus, s * adsr(len(s), 0.005, 0.1, 0.7, 0.05) * 0.12, tt)
        else:
            add(mus, piano(root[c] * 2, 3.5, 0.18), t0)
        # pad
        add(mus, strings(list(ch[c]), bar + 0.3, 0.03 if not full else 0.045, 2600, 0.4), t0)
        # drums: claps on 2 & 4 in build, four-on-the-floor + claps + hats in full
        for i in range(4):
            tt = t0 + i * beat
            if tt >= end: continue
            if full:
                add(drm, kick(0.85), tt); add(drm, hat(0.09, True), tt + beat / 2)
                if i % 2: add(drm, clap(0.4), tt)
            elif build and i % 2: add(drm, clap(0.28), tt)
        if full and c == 0 and t0 < end: add(drm, crash(0.15), t0)
    k = 0
    while drop - 1.5 + k * beat / 4 < drop:
        add(drm, clap(0.08 + 0.25 * k / 6), drop - 1.5 + k * beat / 4); k += 1
    add(mus, riser(2.0, 0.18), drop - 2.0); add(drm, crash(0.28), drop); add(drm, kick(1.0), drop)
    add(drm, boom(0.7), end); add(drm, crash(0.32), end)
    for f in ch[0]: add(mus, piano(f * 2, 3.5, 0.12), end)
    add(mus, strings([ch[0][0], ch[0][1], ch[0][2], ch[0][0] * 2], 3.6, 0.08, 4000, 0.05), end)
    out = reverb(mus, 1.8, 0.25) + reverb(drm, 0.8, 0.10)
    return finish(out, total)

# ---------------- style 3: intense / dark trap-cinematic (808, hats rolls, low brass) ----------------
def sub808(f, d, vol=0.5):
    t = T(d); ff = f * (1 + 0.5 * np.exp(-t * 30))
    s = np.tanh(2.2 * np.sin(2 * np.pi * np.cumsum(ff) / SR)) * adsr(len(t), 0.003, 0.2, 0.8, 0.15)
    return s * vol

def brass(freqs, d, vol=0.06):
    s = sum(supersaw(f, d, 0.004, 3) for f in freqs); s = fft_filter(s, lo=60, hi=1100, order=3)
    return s * adsr(len(s), 0.06, 0.3, 0.7, 0.25) * vol

def make_trap(total=32.0, brk=(12.0, 16.6), drop=17.0, end=28.0, semis=0, bpm=140.0, seed=31, build_from=5.0):
    global rng
    rng = np.random.default_rng(seed)
    beat = 60 / bpm; bar = 4 * beat; m = 2 ** (semis / 12)
    # E minor: Em - C - G - D  (i - VI - III - VII), half-time feel
    ch = [(164.81, 196.0, 246.94), (130.81, 164.81, 196.0), (196.0, 246.94, 293.66), (146.83, 185.0, 220.0)]
    root = [41.2, 32.7, 49.0, 36.71]
    bell = [[659.25, 0, 783.99, 659.25, 0, 987.77, 880.0, 0], [523.25, 0, 659.25, 523.25, 0, 783.99, 659.25, 0],
            [587.33, 0, 783.99, 587.33, 0, 987.77, 880.0, 0], [587.33, 0, 739.99, 587.33, 0, 880.0, 739.99, 0]]
    ch = [tuple(f * m for f in c) for c in ch]; root = [f * m for f in root]; bell = [[f * m for f in r] for r in bell]
    n = int((total + 1) * SR); mus = np.zeros(n); drm = np.zeros(n)
    bar2 = 2 * bar   # one chord per 2 bars
    for b in range(int(total / bar2) + 2):
        t0 = b * bar2; c = b % 4
        if t0 >= end + 0.5: break
        brk_ = brk[0] <= t0 < brk[1]; full = t0 >= drop - 0.01; build = build_from <= t0 < brk[0]
        add(mus, strings(list(ch[c]), bar2 + 0.3, 0.04 if not full else 0.05, 1800, 0.8), t0)
        # dark bell motif (8ths over 2 bars at half speed)
        if not brk_:
            for i in range(16):
                f = bell[c][i % 8]; tt = t0 + i * beat / 2
                if f and tt < end: add(mus, pluck(f, 0.7, 0.05) + piano(f, 0.7, 0.03), tt)
        if full:
            add(mus, brass([f / 2 for f in ch[c]] + [ch[c][0]], bar2, 0.05), t0)
            # 808 on 1, the "and" of 2, and 3 of bar 2
            for off in (0, 1.5, 4, 6.5):
                tt = t0 + off * beat
                if tt < end: add(mus, sub808(root[c] * 2, beat * 1.4, 0.4), tt)
        elif build:
            add(mus, sub808(root[c] * 2, bar, 0.22), t0)
        for bb in range(2):
            tb = t0 + bb * bar
            if tb >= end: continue
            if full:
                add(drm, kick(0.9), tb); add(drm, snare(0.5), tb + 2 * beat); add(drm, clap(0.25), tb + 2 * beat)
                if bb == 1: add(drm, kick(0.7), tb + 2.75 * beat)
                for i in range(16):                      # hats in 16ths with rolls at the end of every 2nd bar
                    tt = tb + i * beat / 4
                    if tt >= end: continue
                    if bb == 1 and i >= 12:
                        for r in range(3): add(drm, hat(0.06), tt + r * beat / 12)
                    elif i % 2 == 0: add(drm, hat(0.07 if i % 4 else 0.09), tt)
            elif build:
                for i in range(8):
                    tt = tb + i * beat / 2
                    if tt < end: add(drm, hat(0.05), tt)
    k = 0
    while drop - 1.3 + k * beat / 4 < drop:
        add(drm, snare(0.06 + 0.3 * k / 8), drop - 1.3 + k * beat / 4); k += 1
    add(mus, riser(2.2, 0.22), drop - 2.2); add(drm, boom(1.0), drop); add(drm, crash(0.25), drop)
    add(drm, boom(1.0), end); add(drm, crash(0.3), end)
    add(mus, brass([ch[0][0] / 2, ch[0][0], ch[0][1], ch[0][2]], 3.5, 0.09), end)
    out = reverb(mus, 2.0, 0.22) + reverb(drm, 0.7, 0.08)
    return finish(out, total)

def finish(out, total):
    out = out[:int(total * SR)]
    out *= np.clip(np.arange(len(out)) / (0.3 * SR), 0, 1)
    fo = int(1.2 * SR); out[-fo:] *= np.linspace(1, 0, fo)
    return np.tanh(out / np.abs(out).max() * 1.6) / np.tanh(1.6) * 0.89

def write_style(path, style, **kw):
    y = {"epic": make, "uplift": make_uplift, "trap": make_trap}[style](**kw)
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((y * 32767).astype(np.int16).tobytes())


# ---------------- style 4: emotional piano (solo piano that grows into strings, no drums until the end) ----------------
def make_piano(total=30.0, brk=(15.0, 17.0), drop=17.5, end=27.0, semis=0, bpm=76.0, seed=41, build_from=7.0):
    global rng
    rng = np.random.default_rng(seed)
    beat = 60 / bpm; bar = 4 * beat; m = 2 ** (semis / 12)
    # F major / D minor: Dm - Bb - F - C
    ch = [(293.66, 349.23, 440.0), (233.08, 293.66, 349.23), (349.23, 440.0, 523.25), (261.63, 329.63, 392.0)]
    root = [73.42, 58.27, 87.31, 65.41]
    ch = [tuple(f * m for f in c) for c in ch]; root = [f * m for f in root]
    n = int((total + 1) * SR); mus = np.zeros(n); drm = np.zeros(n)
    for b in range(int(total / bar) + 2):
        t0 = b * bar; c = b % 4
        if t0 >= end + 0.3: break
        full = t0 >= drop - 0.01; build = build_from <= t0 < brk[0]; br = brk[0] <= t0 < brk[1]
        add(mus, piano(root[c], 4.0, 0.22), t0); add(mus, piano(root[c] * 2, 4.0, 0.12), t0)
        pat = [0, 1, 2, 1, 0, 2, 1, 2] if not full else [0, 1, 2, 1, 2, 1, 0, 2]
        for i in range(8):
            tt = t0 + i * beat / 2
            if tt >= end or (br and i % 2): continue
            add(mus, piano(ch[c][pat[i]] * (2 if full and i % 4 == 0 else 1), 2.0, 0.10), tt)
        if build or full: add(mus, strings([f / 2 for f in ch[c]] + list(ch[c]), bar + 0.4, 0.04 if build else 0.07, 2400, 1.0), t0)
        if full:
            add(mus, piano(ch[c][2] * 2, 2.5, 0.12), t0); add(mus, piano(ch[c][1] * 2, 2.5, 0.10), t0 + 2 * beat)
            add(drm, tom(70, 0.5), t0); add(drm, tom(70, 0.35), t0 + 2.5 * beat)
    add(mus, riser(2.0, 0.12), drop - 2.0); add(drm, boom(0.6), drop)
    add(drm, boom(0.8), end); add(mus, strings([ch[0][0] / 2] + list(ch[0]), 3.5, 0.1, 3000, 0.05), end)
    for f in ch[0]: add(mus, piano(f, 3.5, 0.14), end)
    return finish(reverb(mus, 2.8, 0.38) + reverb(drm, 1.5, 0.2), total)

# ---------------- style 5: battle march (taiko drums, staccato strings, low horns) ----------------
def make_march(total=30.0, brk=(14.0, 16.5), drop=17.0, end=27.0, semis=0, bpm=92.0, seed=51, build_from=4.0):
    global rng
    rng = np.random.default_rng(seed)
    beat = 60 / bpm; bar = 4 * beat; m = 2 ** (semis / 12)
    # C minor: Cm - Ab - Eb - Bb
    ch = [(130.81, 155.56, 196.0), (103.83, 130.81, 155.56), (155.56, 196.0, 233.08), (116.54, 146.83, 174.61)]
    root = [65.41, 51.91, 77.78, 58.27]
    ch = [tuple(f * m for f in c) for c in ch]; root = [f * m for f in root]
    n = int((total + 1) * SR); mus = np.zeros(n); drm = np.zeros(n)
    for b in range(int(total / bar) + 2):
        t0 = b * bar; c = b % 4
        if t0 >= end + 0.3: break
        full = t0 >= drop - 0.01; build = build_from <= t0 < brk[0]; br = brk[0] <= t0 < brk[1]
        # staccato strings: 8ths, accent pattern
        if not br:
            for i in range(8):
                tt = t0 + i * beat / 2
                if tt >= end: continue
                s = fft_filter(supersaw(ch[c][0] * (2 if i in (3, 6) else 1), 0.16, 0.008, 5), lo=120, hi=2600 if full else 1600)
                add(mus, s * adsr(len(s), 0.004, 0.05, 0.5, 0.05) * (0.09 if i in (0, 3, 6) else 0.05), tt)
        add(mus, strings([root[c] * 2, ch[c][0], ch[c][2]], bar + 0.3, 0.03 if not full else 0.05, 1500, 0.5), t0)
        if full: add(mus, brass([root[c] * 2, ch[c][0], ch[c][1], ch[c][2]], bar, 0.06), t0)
        # taiko pattern
        if build or full:
            for off, v in ((0, 1.0), (1.5, 0.6), (2, 0.9), (3, 0.6), (3.5, 0.7)):
                tt = t0 + off * beat
                if tt < end: add(drm, tom(62 if off in (0, 2) else 95, 0.7 * v * (1 if full else 0.6)), tt)
            if full:
                add(drm, snare(0.3), t0 + beat); add(drm, snare(0.3), t0 + 3 * beat)
                if c == 0: add(drm, crash(0.18), t0)
        elif not br:
            add(drm, tom(62, 0.35), t0)
    k = 0
    while drop - 1.6 + k * beat / 4 < drop:
        add(drm, tom(100, 0.15 + 0.45 * k / 8), drop - 1.6 + k * beat / 4); k += 1
    add(drm, boom(1.0), drop); add(drm, crash(0.3), drop); add(drm, boom(1.0), end); add(drm, crash(0.32), end)
    add(mus, brass([root[0] * 2, ch[0][0], ch[0][1], ch[0][2]], 3.5, 0.1), end)
    return finish(reverb(mus, 2.2, 0.3) + reverb(drm, 1.4, 0.18), total)

# ---------------- style 6: synth drive (arpeggiator, four-on-the-floor, 80s synthwave feel) ----------------
def make_synth(total=30.0, brk=(14.0, 16.0), drop=16.4, end=27.0, semis=0, bpm=112.0, seed=61, build_from=4.0):
    global rng
    rng = np.random.default_rng(seed)
    beat = 60 / bpm; bar = 4 * beat; m = 2 ** (semis / 12)
    # A minor: Am - F - G - Em
    ch = [(220.0, 261.63, 329.63), (174.61, 220.0, 261.63), (196.0, 246.94, 293.66), (164.81, 196.0, 246.94)]
    root = [55.0, 43.65, 49.0, 41.2]
    ch = [tuple(f * m for f in c) for c in ch]; root = [f * m for f in root]
    n = int((total + 1) * SR); mus = np.zeros(n); drm = np.zeros(n)
    for b in range(int(total / bar) + 2):
        t0 = b * bar; c = b % 4
        if t0 >= end + 0.3: break
        full = t0 >= drop - 0.01; build = build_from <= t0 < brk[0]; br = brk[0] <= t0 < brk[1]
        arp = [ch[c][0], ch[c][1], ch[c][2], ch[c][1] * 2, ch[c][2], ch[c][1], ch[c][0] * 2, ch[c][2]]
        for i in range(16):
            tt = t0 + i * beat / 4
            if tt >= end or (br and i % 4): continue
            s = fft_filter(saw(arp[i % 8] * 2, T(beat / 4 * 0.8)), hi=2200 if full else 1200, order=2)
            add(mus, s * adsr(len(s), 0.003, 0.06, 0.4, 0.03) * 0.05, tt)
        add(mus, strings(list(ch[c]), bar + 0.3, 0.035 if not full else 0.055, 3000, 0.3), t0)
        if build or full:
            for i in range(8):
                tt = t0 + i * beat / 2
                if tt < end:
                    s = fft_filter(saw(root[c] * 2, T(beat / 2 * 0.85)), hi=500, order=2); add(mus, s * adsr(len(s), 0.003, 0.1, 0.7, 0.04) * 0.14, tt)
        for i in range(4):
            tt = t0 + i * beat
            if tt >= end: continue
            if full:
                add(drm, kick(0.9), tt); add(drm, hat(0.08, True), tt + beat / 2)
                if i % 2: add(drm, snare(0.42), tt)
            elif build:
                add(drm, kick(0.5), tt)
        if full and c == 0 and t0 < end: add(drm, crash(0.15), t0)
    add(mus, riser(2.0, 0.2), drop - 2.0); add(drm, crash(0.28), drop); add(drm, boom(0.8), end); add(drm, crash(0.3), end)
    add(mus, strings([ch[0][0] / 2] + list(ch[0]), 3.5, 0.09, 3500, 0.05), end)
    return finish(reverb(mus, 1.6, 0.25) + reverb(drm, 0.8, 0.1), total)

STYLES = {"epic": make, "uplift": make_uplift, "trap": make_trap, "piano": make_piano, "march": make_march, "synth": make_synth}

def write_style(path, style, **kw):
    y = STYLES[style](**kw)
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((y * 32767).astype(np.int16).tobytes())
