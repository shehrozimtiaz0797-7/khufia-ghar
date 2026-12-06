"""Voice + original music bed + sound effects -> final.mp4 (all audio generated in code, no copyrighted sounds).
Usage: python mix.py story.json timing.json video.mp4 final.mp4"""
import json, sys, wave, subprocess
import numpy as np

story = json.load(open(sys.argv[1])); timing = json.load(open(sys.argv[2]))
video, out = sys.argv[3], sys.argv[4]
SR = 44100
segs, t = [], 0.0
for s, tm in zip(story["segments"], timing["segments"]):
    dur = tm["dur"] + s.get("pause", 0.25)
    segs.append((s, tm, t)); t += dur
total = t + 2.5
N = int(total * SR) + SR
voice = np.zeros(N, np.float32); fx = np.zeros(N, np.float32)
rng = np.random.default_rng(1)


def add(buf, x, at):
    i = int(at * SR)
    if i < 0 or i >= len(buf):
        return
    buf[i:i + len(x)] += x[:len(buf) - i]


def tone(f, dur, decay=8.0, vol=0.3):
    tt = np.arange(int(dur * SR)) / SR
    return (np.sin(2 * np.pi * f * tt) * np.exp(-tt * decay) * vol).astype(np.float32)


def kaching():
    return np.concatenate([tone(1320, 0.09, 20, 0.25), tone(1760, 0.35, 9, 0.3)])


def whoosh(dur=0.45):
    n = int(dur * SR)
    x = rng.standard_normal(n).astype(np.float32)
    k = np.linspace(40, 4, n).astype(int)
    y = np.array([x[max(0, i - k[i]):i + 1].mean() for i in range(0, n)], np.float32)
    env = np.sin(np.linspace(0, np.pi, n)) ** 2
    return y * env * 0.5


def knock():
    out = []
    for _ in range(3):
        tt = np.arange(int(0.18 * SR)) / SR
        out.append((np.sin(2 * np.pi * 95 * tt) * np.exp(-tt * 35) + rng.standard_normal(len(tt)) * np.exp(-tt * 60) * 0.3).astype(np.float32) * 0.8)
        out.append(np.zeros(int(0.12 * SR), np.float32))
    return np.concatenate(out)


WH = whoosh()
prev_cam = None
for s, tm, t0 in segs:
    with wave.open(tm["audio"]) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    add(voice, x, t0)
    cam = s.get("cam", "wide")
    if prev_cam is not None and cam != prev_cam:
        add(fx, WH * 0.6, t0 - 0.15)
    prev_cam = cam
    for ev in s.get("events", []):
        if ev["type"] == "spend":
            add(fx, kaching(), t0 + 0.4)
        if ev["type"] == "step":
            add(fx, tone(880, 0.25, 12, 0.18), t0)
    if "knock" in s["text"].lower():
        kw = next((w for w in tm["words"] if "knock" in w["w"].lower()), None)
        add(fx, knock(), t0 + (kw["t"] + 0.3 if kw else 1.0))
    if (s.get("overlay") or {}).get("type") == "choice":
        add(fx, tone(660, 0.3, 6, 0.2), t0 + 0.2); add(fx, tone(990, 0.5, 5, 0.2), t0 + 0.35)

# music: soft pulsing minor arpeggio, darker after "night" kicks in
tt = np.arange(N) / SR
bpm = 96; beat = 60 / bpm
notes = [57, 60, 64, 60, 55, 59, 62, 59, 53, 57, 60, 57, 52, 55, 59, 55]  # Am, G, F, Em (MIDI)
music = np.zeros(N, np.float32)
for i in range(int(total / (beat / 2)) + 1):
    m = notes[i % len(notes)]
    f = 440 * 2 ** ((m - 69) / 12)
    add(music, tone(f, beat * 0.9, 5, 0.09), i * beat / 2); add(music, tone(f * 2, beat * 0.5, 9, 0.03), i * beat / 2)
bass = np.zeros(N, np.float32)
for i in range(int(total / (beat * 4)) + 1):
    m = notes[(i * 4) % len(notes)] - 24
    add(bass, tone(440 * 2 ** ((m - 69) / 12), beat * 4, 1.2, 0.12), i * beat * 4)
music += bass
env = np.convolve(np.abs(voice), np.ones(4410) / 4410, "same")
music *= 1 - 0.55 * np.clip(env / 0.04, 0, 1)
mix = voice * 1.0 + fx * 0.8 + music * 0.8
mix = mix[:int(total * SR)]
mix = mix / max(1e-6, np.abs(mix).max()) * 0.9
with wave.open("mix.wav", "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype(np.int16).tobytes())
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", video, "-i", "mix.wav", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-shortest", "-movflags", "+faststart", out], check=True)
print("mixed", round(total, 1), "s")
