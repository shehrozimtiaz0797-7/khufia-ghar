"""Mux picture + narration + simple sound design, burn word-by-word captions.
python blocky/finish.py out
"""
import json, subprocess, sys, wave
import numpy as np
import importlib, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
story = importlib.import_module(os.environ.get("STORY", "story"))

D = sys.argv[1]
T = json.load(open(f"{D}/timing.json"))
SR = 48000
total = T["total"]
n = int(total * SR) + SR


def ts(t):
    h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"


# ---------- captions (one word at a time, pop-in)
ass = ["[Script Info]", "ScriptType: v4.00+", "PlayResX: 1080", "PlayResY: 1920", "",
       "[V4+ Styles]",
       "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, "
       "Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
       "Style: W,Poppins ExtraBold,138,&H00FFFFFF,&H00FFFFFF,&H00101010,&H78000000,1,0,0,0,100,100,0,0,1,10,5,5,40,40,0,1",
       "", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
KEY = getattr(story, "KEYWORDS", {"b7", "down", "neighbors", "still", "me", "smiled", "five", "new", "button", "turned", "two"})
words = [w for s in T["shots"] for w in s["words"]]
for i, (a, b, w) in enumerate(words):
    end = words[i + 1][0] if i + 1 < len(words) and words[i + 1][0] - a < 1.2 else b + 0.25
    clean = w.strip(".,!?").lower()
    colr = "\\c&H00D7FF&" if clean in KEY else ""
    txt = "{\\pos(540,1250)\\fscx80\\fscy80\\t(0,90,\\fscx108\\fscy108)\\t(90,160,\\fscx100\\fscy100)" + colr + "}" + clean
    ass.append(f"Dialogue: 0,{ts(a)},{ts(end)},W,,0,0,0,,{txt}")
open(f"{D}/cap.ass", "w").write("\n".join(ass) + "\n")

# ---------- sound design (made with math: no outside music)
rng = np.random.default_rng(3)
t = np.arange(n) / SR
bed = np.zeros(n)


def at(shot):
    for s in T["shots"]:
        if s["id"] == shot:
            return s["start"], s["dur"]


def add(i0, sig):
    i0 = max(0, i0); L = min(len(sig), n - i0)
    if L > 0:
        bed[i0:i0 + L] += sig[:L]


def ev(kind, st):
    i0 = int(st * SR)
    if kind == "drone":
        drone = (0.5 * np.sin(2 * np.pi * 55 * t) + 0.35 * np.sin(2 * np.pi * 82.4 * t + 0.5)
                 + 0.2 * np.sin(2 * np.pi * 110.7 * t)) * (0.75 + 0.25 * np.sin(2 * np.pi * 0.23 * t))
        bed[:] += 0.07 * drone * np.clip((t - st) / 2.5, 0, 1)
    elif kind == "musicbox":
        for k, f in enumerate([659.3, 587.3, 523.3, 493.9, 523.3, 440.0, 415.3]):
            L = int(1.6 * SR); tt = np.arange(L) / SR
            tone = (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(2 * np.pi * 2 * f * tt)) * np.exp(-tt * 3)
            add(i0 + int((0.3 + k * 0.62) * SR), 0.08 * tone)
    elif kind == "ding":
        L = int(1.5 * SR); tt = np.arange(L) / SR; t2 = np.clip(tt - 0.25, 0, None)
        add(i0, 0.12 * (np.sin(2 * np.pi * 1318.5 * tt) * np.exp(-tt * 4) + 0.7 * np.sin(2 * np.pi * 1046.5 * t2) * np.exp(-t2 * 4) * (tt > 0.25)))
    elif kind == "click":
        L = int(0.06 * SR); add(i0, 0.3 * rng.standard_normal(L) * np.exp(-np.arange(L) / (0.01 * SR)))
    elif kind in ("slide", "rumble"):
        L = int(1.6 * SR); w = rng.standard_normal(L); w = np.convolve(w, np.ones(60) / 60, "same")
        add(i0, 0.25 * w * np.hanning(L))
    elif kind == "sting":
        L = int(2.8 * SR); tt = np.arange(L) / SR
        s = (np.sin(2 * np.pi * 61.7 * tt) + 0.6 * np.sin(2 * np.pi * 92.5 * tt) + 0.5 * np.sin(2 * np.pi * 130.8 * tt * (1 + 0.02 * tt))
             + 0.35 * rng.standard_normal(L) * np.exp(-tt * 5)) * np.exp(-tt * 1.1)
        add(i0, 0.22 * s)
    elif kind == "buzz":
        L = int(1.3 * SR); tt = np.arange(L) / SR
        gate = ((tt % 0.45) < 0.28).astype(float)
        add(i0, 0.16 * np.sign(np.sin(2 * np.pi * 150 * tt)) * gate * np.exp(-tt * 0.5) * 0.6)
    elif kind == "knock":
        L = int(0.35 * SR); tt = np.arange(L) / SR
        s = (np.sin(2 * np.pi * 95 * tt) + 0.5 * np.sin(2 * np.pi * 180 * tt)) * np.exp(-tt * 28) + 0.3 * rng.standard_normal(L) * np.exp(-tt * 90)
        add(i0, 0.55 * s)
    elif kind == "slam":
        L = int(0.8 * SR); tt = np.arange(L) / SR
        add(i0, 0.5 * (np.sin(2 * np.pi * 60 * tt) * np.exp(-tt * 9) + 0.4 * rng.standard_normal(L) * np.exp(-tt * 40)))
    elif kind == "heartbeat":
        for k in range(8):
            for d, a in ((0.0, 1.0), (0.22, 0.7)):
                L = int(0.25 * SR); tt = np.arange(L) / SR
                add(i0 + int((k * 0.78 + d) * SR), 0.35 * a * np.sin(2 * np.pi * 48 * tt) * np.exp(-tt * 18))


EVENTS = getattr(story, "SFX", [("elev_in", 0.0, "drone"), ("ext_intro", 0.0, "musicbox"), ("elev_in", 0.0, "ding"),
                                ("press", 0.5, "click"), ("drop", 0.0, "rumble"), ("doors_open", 0.0, "ding"),
                                ("doors_open", 0.1, "slide"), ("reveal", 0.0, "sting"), ("ending", 0.66, "slide")])
for shot, frac, kind in EVENTS:
    s0, d0 = at(shot)
    ev(kind, s0 + d0 * frac)

bed = np.clip(bed, -1, 1)
with wave.open(f"{D}/sfx.wav", "wb") as wf:
    wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(SR)
    wf.writeframes((bed * 32767).astype(np.int16).tobytes())

cmd = ["ffmpeg", "-v", "error", "-y", "-i", f"{D}/picture.mp4", "-i", f"{D}/voice.wav", "-i", f"{D}/sfx.wav",
       "-filter_complex",
       "[1:a]highpass=f=70,acompressor=threshold=-18dB:ratio=3:attack=5:release=120,volume=1.35[v];"
       "[v][2:a]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[a];"
       f"[0:v]scale=1080:1920:flags=lanczos,subtitles={D}/cap.ass:fontsdir=fonts[vv]",
       "-map", "[vv]", "-map", "[a]", "-c:v", "libx264", "-preset", "medium", "-crf", "19",
       "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
       "-shortest", f"{D}/final.mp4"]
subprocess.run(cmd, check=True)
print("final ok")
