"""Synth sound for the Nobody Leaves style test: drone + sad piano motif + sfx (+ voice)."""
import subprocess, wave
import numpy as np

SR = 44100
rng = np.random.default_rng(3)

def env(n, a=0.01, r=None):
    e = np.ones(n); na = max(1, int(a * SR)); e[:na] = np.linspace(0, 1, na)
    if r: nr = min(n, int(r * SR)); e[-nr:] *= np.linspace(1, 0, nr)
    return e

def lp(x, k):
    """simple one-pole lowpass (k 0..1, small = darker)."""
    y = np.zeros_like(x); acc = 0.0
    for i in range(0, len(x), 1):
        acc += k * (x[i] - acc); y[i] = acc
    return y

def lp_fast(x, cutoff):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    X *= 1 / (1 + (f / cutoff) ** 4); return np.fft.irfft(X, len(x))

def add(buf, x, t):
    i = int(t * SR)
    if i >= len(buf): return
    n = min(len(x), len(buf) - i); buf[i:i + n] += x[:n]

def tone(f, d, decay=3.0, vol=0.2, harm=(1, .5, .25, .12)):
    t = np.arange(int(d * SR)) / SR
    s = sum(h * np.sin(2 * np.pi * f * (k + 1) * t) for k, h in enumerate(harm))
    return s * np.exp(-decay * t) * vol * env(len(t), 0.005, 0.05)

def drone(d):
    t = np.arange(int(d * SR)) / SR
    s = 0.5 * np.sin(2 * np.pi * 55 * t) + 0.35 * np.sin(2 * np.pi * 55.6 * t) + 0.25 * np.sin(2 * np.pi * 82.4 * t + 1)
    s += 0.12 * np.sin(2 * np.pi * 164.8 * t) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.13 * t))
    n = lp_fast(rng.normal(0, 1, len(t)), 300) * 0.25
    return (s + n) * 0.12 * env(len(t), 1.5, 1.0) * (0.8 + 0.2 * np.sin(2 * np.pi * 0.07 * t))

def knock():
    t = np.arange(int(0.25 * SR)) / SR
    s = np.sin(2 * np.pi * 95 * t) * np.exp(-28 * t) + 0.6 * lp_fast(rng.normal(0, 1, len(t)), 900) * np.exp(-45 * t)
    return s * 0.75

def ding():
    a = tone(1318.5, 0.9, 6, 0.10, (1, .3)); b = tone(1975.5, 0.9, 8, 0.05, (1,)); return a + b

def clunk():
    t = np.arange(int(0.6 * SR)) / SR
    s = 0.7 * lp_fast(rng.normal(0, 1, len(t)), 2500) * np.exp(-60 * t) + np.sin(2 * np.pi * 60 * t) * np.exp(-9 * t) * 0.5
    return s * 0.6

def heartbeat(d, bpm=72):
    buf = np.zeros(int(d * SR)); per = 60 / bpm
    for k in np.arange(0, d, per):
        for off, v in ((0, 1.0), (0.22, 0.7)):
            t = np.arange(int(0.18 * SR)) / SR
            add(buf, np.sin(2 * np.pi * 48 * t) * np.exp(-22 * t) * v * 0.7, k + off)
    return buf

def buzz(d):
    t = np.arange(int(d * SR)) / SR
    s = np.sign(np.sin(2 * np.pi * 120 * t)) * 0.05 * (rng.random(len(t)) > 0.3)
    return lp_fast(s, 1800)

def hit():
    t = np.arange(int(2.5 * SR)) / SR
    s = np.sin(2 * np.pi * 40 * t * (1 - 0.3 * t / 2.5)) * np.exp(-1.6 * t) + 0.5 * lp_fast(rng.normal(0, 1, len(t)), 600) * np.exp(-3 * t)
    return s * 0.9

def riser(d):
    t = np.arange(int(d * SR)) / SR
    n = lp_fast(rng.normal(0, 1, len(t)), 3000) * (t / d) ** 2
    return n * 0.25

def piano(total, vol):
    """slow sad motif in A minor, one note every ~1.1 s, chords every bar."""
    buf = np.zeros(int(total * SR))
    notes = [440.0, 523.25, 659.25, 587.33, 523.25, 493.88, 440.0, 392.0]
    bass = [110.0, 87.31, 130.81, 98.0]
    t, i = 0.6, 0
    while t < total - 3:
        add(buf, tone(notes[i % 8], 2.4, 1.8, 0.09 * vol), t)
        if i % 4 == 0: add(buf, tone(bass[(i // 4) % 4], 4.5, 0.8, 0.10 * vol, (1, .4, .1)), t)
        t += 1.1; i += 1
    return buf

def load_voice(path):
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", path, "-f", "s16le", "-ac", "1", "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768

def mix(out, total, mode, starts, S, ev, voice_at, vlen, vdir):
    n = int(total * SR) + SR; mus = np.zeros(n); fx = np.zeros(n); vo = np.zeros(n)
    names = [a for a, _ in S]; st = dict(zip(names, starts)); du = dict(S)
    tend = st["title"]
    add(mus, drone(tend + 0.2), 0)
    add(mus, piano(tend, 1.0 if mode == "music" else 0.55), 0)
    add(fx, ding(), st["phone"] + 0.5); add(fx, ding(), st["phone"] + du["phone"] - 1.9)
    for k in ev["knocks"]: add(fx, knock(), st["door"] + k)
    for k in ev["offs"]: add(fx, clunk(), st["hall"] + k)
    add(fx, heartbeat(du["hall"] - 3.0), st["hall"] + 3.0)
    add(fx, buzz(1.7), st["last"] + du["last"] - 3.0)
    add(fx, riser(1.2), tend - 1.2); add(fx, hit(), tend)
    if mode == "voice":
        for i, a in enumerate(voice_at): add(vo, load_voice(f"{vdir}/l{i}.mp3") * 1.0, a)
        duck = np.convolve((np.abs(vo) > 0.02).astype(float), np.ones(SR // 5) / (SR // 5), "same")
        mus *= 1 - 0.45 * np.clip(duck * 3, 0, 1)
    m = mus * (1.0 if mode == "music" else 0.8) + fx + vo
    m = m[:int(total * SR)]
    m = m / max(1e-6, np.abs(m).max()) * 0.89
    with wave.open(out, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((m * 32767).astype(np.int16).tobytes())

def creak(d=1.4):
    t = np.arange(int(d * SR)) / SR
    f = 180 + 60 * np.sin(2 * np.pi * 1.3 * t) + 40 * rng.normal(0, 1, len(t)).cumsum() / np.sqrt(len(t))
    s = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * (rng.random(len(t)) > 0.5)
    return lp_fast(s, 1400) * 0.25 * env(len(t), 0.1, 0.3)
