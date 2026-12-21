"""Mux picture + narration + simple sound design, burn word-by-word captions.
python blocky/finish.py out
"""
import json, subprocess, sys, wave
import numpy as np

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
KEY = {"b7", "down", "neighbors", "still", "me", "smiled", "five", "new", "button", "turned", "two"}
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


# low uneasy drone from the elevator onward
s2, _ = at("elev_in")
drone = (0.5 * np.sin(2 * np.pi * 55 * t) + 0.35 * np.sin(2 * np.pi * 82.4 * t + 0.5)
         + 0.2 * np.sin(2 * np.pi * 110.7 * t)) * (0.75 + 0.25 * np.sin(2 * np.pi * 0.23 * t))
env = np.clip((t - s2) / 2.5, 0, 1)
bed += 0.07 * drone * env
# soft music box-ish notes in the intro
s1, d1 = at("ext_intro")
notes = [659.3, 587.3, 523.3, 493.9, 523.3, 440.0]
for k, f in enumerate(notes):
    st = s1 + 0.3 + k * d1 / len(notes)
    i0 = int(st * SR); L = int(1.6 * SR)
    tt = np.arange(L) / SR
    tone = (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(2 * np.pi * 2 * f * tt)) * np.exp(-tt * 3)
    bed[i0:i0 + L] += 0.08 * tone[: max(0, min(L, n - i0))]
# elevator ding at the start of shot 2 and when the doors open
for shot in ("elev_in", "doors_open"):
    st, _ = at(shot)
    i0 = int((st + 0.05) * SR); L = int(1.5 * SR); tt = np.arange(L) / SR
    ding = (np.sin(2 * np.pi * 1318.5 * tt) * np.exp(-tt * 4) + 0.7 * np.sin(2 * np.pi * 1046.5 * np.clip(tt - 0.25, 0, None)) * np.exp(-np.clip(tt - 0.25, 0, None) * 4) * (tt > 0.25))
    bed[i0:i0 + L] += 0.12 * ding
# button click
st, dd = at("press")
i0 = int((st + dd * 0.5) * SR); L = int(0.06 * SR)
bed[i0:i0 + L] += 0.3 * rng.standard_normal(L) * np.exp(-np.arange(L) / (0.01 * SR))
# falling rumble
st, dd = at("drop")
i0, i1 = int(st * SR), int((st + dd) * SR)
noise = np.cumsum(rng.standard_normal(i1 - i0)); noise -= np.convolve(noise, np.ones(400) / 400, "same")
noise /= (np.abs(noise).max() + 1e-9)
ramp = np.linspace(0.3, 1.0, i1 - i0)
bed[i0:i1] += 0.25 * noise * ramp * (1 + 0.3 * np.sin(2 * np.pi * 9 * np.arange(i1 - i0) / SR))
# door slide + stinger on "It was me"
st, dd = at("doors_open")
i0 = int((st + dd * 0.08) * SR); L = int(dd * 0.37 * SR)
w = rng.standard_normal(L); w = np.convolve(w, np.ones(60) / 60, "same")
bed[i0:i0 + L] += 0.25 * w * np.hanning(L)
st, dd = at("reveal")
i0 = int(st * SR); L = int(2.5 * SR); tt = np.arange(L) / SR
sting = (np.sin(2 * np.pi * 61.7 * tt) + 0.6 * np.sin(2 * np.pi * 92.5 * tt) + 0.4 * np.sin(2 * np.pi * 130.8 * tt)
         + 0.3 * rng.standard_normal(L) * np.exp(-tt * 6)) * np.exp(-tt * 1.2)
bed[i0:i0 + min(L, n - i0)] += 0.2 * sting[: min(L, n - i0)]
# doors closing at the end
st, dd = at("ending")
i0 = int((st + dd * 0.66) * SR); L = int(dd * 0.2 * SR)
w = rng.standard_normal(L); w = np.convolve(w, np.ones(60) / 60, "same")
bed[i0:i0 + L] += 0.25 * w * np.hanning(L)
i0 = int((st + dd * 0.86) * SR); L = int(0.25 * SR)
bed[i0:i0 + L] += 0.35 * np.sin(2 * np.pi * 70 * np.arange(L) / SR) * np.exp(-np.arange(L) / (0.05 * SR))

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
