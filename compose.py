"""Khufia Ghar: frames + voice lines -> final Short.
Burns Urdu captions, adds a title hook and a subscribe end card, mixes an original
procedural music bed (no copyrighted audio). Output: work/final.mp4
Usage: python compose.py work frames_dir"""
import json, os, sys, wave, glob, subprocess, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import arabic_reshaper
from bidi.algorithm import get_display

W, H = 720, 1280
work = sys.argv[1] if len(sys.argv) > 1 else "work"
fdir = sys.argv[2] if len(sys.argv) > 2 else "frames"
shots = json.load(open(f"{work}/shots.json"))
meta = json.load(open(f"{work}/meta.json"))
FPS = shots.get("fps", 24)
S = shots["shots"]
SR = 24000

FONTS = ["/usr/share/fonts/truetype/noto/NotoNaskhArabic-Bold.ttf", "/usr/share/fonts/truetype/freefont/FreeSerifBold.ttf",
         "/usr/share/fonts/opentype/noto/NotoNaskhArabic-Bold.ttf"]
FONT = next(f for f in FONTS if os.path.exists(f))
print("font", FONT)
NAMES = {"A": "گڈو", "B": "چاچا بھولا", "N": ""}
COL = {"A": (120, 190, 255), "B": (255, 120, 110), "N": (255, 225, 90)}


def load(path):
    im = Image.open(path).convert("RGBA")
    return im if im.size == (W, H) else im.resize((W, H), Image.LANCZOS)


from PIL import features
RAQM = features.check("raqm")  # Pillow with raqm shapes and orders Urdu itself


def ur(t):
    return t if RAQM else get_display(arabic_reshaper.reshape(t))


def wrap(text, font, maxw, d):
    words, lines, cur = text.split(), [], []
    for w in words:
        test = " ".join(cur + [w])
        if cur and d.textlength(ur(test), font=font) > maxw:
            lines.append(" ".join(cur)); cur = [w]
        else:
            cur.append(w)
    if cur:
        lines.append(" ".join(cur))
    return lines


def caption(text, spk):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype(FONT, 46)
    lines = wrap(text, f, W - 90, d)
    lh = 70
    y = 960 - (len(lines) - 1) * lh // 2
    name = NAMES.get(spk, "")
    if name:
        fn = ImageFont.truetype(FONT, 34)
        t = ur(name)
        tw = d.textlength(t, font=fn)
        d.rounded_rectangle([W / 2 - tw / 2 - 18, y - 78, W / 2 + tw / 2 + 18, y - 24], 14, fill=(*COL[spk], 235))
        d.text((W / 2, y - 51), t, font=fn, fill=(15, 15, 20), anchor="mm")
    for ln in lines:
        d.text((W / 2, y), ur(ln), font=f, fill=(255, 255, 255) if spk != "N" else (255, 236, 150),
               anchor="mm", stroke_width=5, stroke_fill=(0, 0, 0))
        y += lh
    return img


def title_card(text):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype(FONT, 54)
    lines = wrap(text, f, W - 100, d)
    y = 170
    h = len(lines) * 78 + 30
    d.rounded_rectangle([30, y - 55, W - 30, y - 55 + h], 26, fill=(10, 10, 14, 200), outline=(255, 200, 60, 255), width=4)
    for ln in lines:
        d.text((W / 2, y), ur(ln), font=f, fill=(255, 210, 70), anchor="mm", stroke_width=3, stroke_fill=(0, 0, 0))
        y += 78
    return img


def end_card():
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype(FONT, 50)
    f2 = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 34)
    d.rounded_rectangle([110, 520, W - 110, 650], 40, fill=(220, 20, 30, 240))
    d.text((W / 2, 585), ur("سبسکرائب کریں"), font=f, fill="white", anchor="mm")
    d.text((W / 2, 700), "@khufiaghar", font=f2, fill="white", anchor="mm", stroke_width=3, stroke_fill="black")
    return img


# --- timeline (must match scene.py: n = max(int(dur*FPS), FPS))
starts, f = [], 1
for s in S:
    n = max(int(s["dur"] * FPS), FPS)
    starts.append((f, f + n - 1)); f += n
total = f - 1
END = int(1.6 * FPS)  # end card frames appended (last frame frozen)
print("frames", total, "+ end", END)

caps = [caption(s["line"], s.get("speaker", "N")) for s in S]
tcard = title_card(meta.get("title_ur") or "")
ecard = end_card()
os.makedirs(f"{work}/out", exist_ok=True)
files = sorted(glob.glob(f"{fdir}/f_*.*"))
EXT = files[0].rsplit(".", 1)[1]
assert len(files) >= total, (len(files), total)
k = 0
last = None
for i, (a, b) in enumerate(starts):
    for fr in range(a, b + 1):
        im = load(f"{fdir}/f_{fr:04d}.{EXT}")
        if fr <= int(2.6 * FPS):
            im.alpha_composite(tcard)
        im.alpha_composite(caps[i])
        k += 1
        im.convert("RGB").save(f"{work}/out/{k:05d}.jpg", quality=92)
        last = load(f"{fdir}/f_{fr:04d}.{EXT}")
dark = Image.new("RGBA", (W, H), (0, 0, 0, 140))
for j in range(END):
    im = last.copy(); im.alpha_composite(dark); im.alpha_composite(ecard)
    k += 1
    im.convert("RGB").save(f"{work}/out/{k:05d}.jpg", quality=92)
dur = k / FPS

# --- audio: voice lines at shot starts + procedural music bed + small stings
voice = np.zeros(int(dur * SR) + SR, np.float32)
for i, s in enumerate(S):
    with wave.open(s["audio"]) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
        r = w.getframerate()
    if r != SR:
        x = np.interp(np.arange(0, len(x), r / SR), np.arange(len(x)), x).astype(np.float32)
    st = int(((starts[i][0] - 1) / FPS + 0.12) * SR)
    voice[st:st + len(x)] += x[:len(voice) - st]

t = np.arange(len(voice)) / SR
rng = np.random.default_rng(7)
bed = np.zeros_like(voice)
roots = [55.0, 58.27, 49.0, 51.91]  # A1, Bb1, G1, Ab1: a slow, uneasy progression
seg = 4.0
for j in range(int(dur / seg) + 2):
    r0 = roots[j % len(roots)]
    m = (t >= j * seg) & (t < (j + 1) * seg + 0.5)
    env = np.clip(np.minimum(t - j * seg, (j + 1) * seg + 0.5 - t) / 0.8, 0, 1)
    tone = sum(np.sin(2 * np.pi * r0 * h * t + h) / h for h in (1, 2, 3, 4.01, 6))
    bed += m * env * tone * 0.06
noise = rng.standard_normal(len(t)).astype(np.float32)
noise = np.convolve(noise, np.ones(400) / 400, "same")
bed += noise * 0.15 * (0.6 + 0.4 * np.sin(2 * np.pi * 0.07 * t))
for i, s in enumerate(S):  # heartbeat on dark shots, quick rising sting on flicker shots
    a = (starts[i][0] - 1) / FPS; b = starts[i][1] / FPS
    if s.get("light") == "dark":
        for bt in np.arange(a, b, 0.85):
            for o, g in ((0, 1.0), (0.18, 0.7)):
                m = (t >= bt + o) & (t < bt + o + 0.12)
                bed[m] += g * 0.35 * np.sin(2 * np.pi * 48 * (t[m] - bt - o)) * np.exp(-(t[m] - bt - o) * 30)
    if s.get("light") == "flicker":
        m = (t >= a) & (t < a + 0.6)
        bed[m] += 0.12 * np.sin(2 * np.pi * (300 + 900 * (t[m] - a)) * (t[m] - a)) * (1 - (t[m] - a) / 0.6)
# duck the music under the voice
envv = np.convolve(np.abs(voice), np.ones(2400) / 2400, "same")
duck = 1 - 0.6 * np.clip(envv / 0.05, 0, 1)
mix = voice * 1.0 + bed * duck * 0.9
mix = mix / max(1e-6, np.max(np.abs(mix))) * 0.92
with wave.open(f"{work}/mix.wav", "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((mix[:int(dur * SR)] * 32767).astype(np.int16).tobytes())

subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", f"{work}/out/%05d.jpg", "-i", f"{work}/mix.wav",
                "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", "-r", "30",
                "-c:a", "aac", "-b:a", "160k", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-shortest", "-movflags", "+faststart",
                f"{work}/final.mp4"], check=True)
print("final", round(dur, 1), "sec", os.path.getsize(f"{work}/final.mp4") // 1024, "KB")
