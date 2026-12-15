"""Nobody Leaves: frames + voice -> final vertical part.
Word-by-word captions (speaker colour), PART hook at the start, cliffhanger end card, grain + vignette,
original dark score and horror sound effects made in code (no downloaded audio).
usage: python compose.py story.json work_dir frames_dir   -> work_dir/final.mp4 + work_dir/thumb.jpg"""
import glob, json, math, os, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

story = json.load(open(sys.argv[1]))
work, fdir = sys.argv[2], sys.argv[3]
tim = json.load(open(f"{work}/timing.json"))
FPS = tim.get("fps", 24)
W, H = 720, 1280
SR = 44100
segs, T = story["segments"], tim["segments"]
cast = story["cast"]


def font(size, bold=True):
    for p in ("nobody/fonts/Poppins-ExtraBold.ttf", "fonts/Poppins-ExtraBold.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


F_CAP, F_NAME, F_BIG, F_MID = font(52), font(26), font(96), font(40)
POV = story.get("style") == "pov"
F_SMALL = font(24)


def time_card(tc):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.text((34, 70), tc.get("t", ""), font=font(34), fill=(255, 255, 255), stroke_width=4, stroke_fill=(0, 0, 0))
    d.text((36, 116), tc.get("s", ""), font=F_SMALL, fill=(255, 225, 120), stroke_width=3, stroke_fill=(0, 0, 0))
    return img


def wrap_px(d, text, f, maxw):
    out, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if cur and d.textlength(t, font=f) > maxw:
            out.append(cur); cur = w
        else:
            cur = t
    if cur:
        out.append(cur)
    return out


def phone_img(ph, nshow):
    """a phone held in two cartoon hands, showing a chat"""
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = 175, 360, 545, 1060
    skin, dark = (236, 190, 150), (170, 120, 90)
    for cx in (x0 + 10, x1 - 10):  # palms and wrists behind the phone
        d.ellipse([cx - 120, 900, cx + 120, 1230], fill=skin, outline=dark, width=4)
        d.rectangle([cx - 95, 1100, cx + 95, H], fill=(60, 62, 80))
    d.rounded_rectangle([x0 - 10, y0 - 10, x1 + 10, y1 + 10], 52, fill=(18, 18, 22))
    d.rounded_rectangle([x0, y0, x1, y1], 44, fill=(14, 15, 22))
    d.rounded_rectangle([W / 2 - 50, y0 + 12, W / 2 + 50, y0 + 34], 11, fill=(0, 0, 0))
    d.text((x0 + 30, y0 + 22), ph.get("clock", "3:58"), font=font(20), fill=(235, 235, 240), anchor="lm")
    d.ellipse([x0 + 24, y0 + 56, x0 + 70, y0 + 102], fill=(230, 90, 140))
    d.text((x0 + 47, y0 + 79), ph["from"][0], font=font(24), fill="white", anchor="mm")
    d.text((x0 + 84, y0 + 66), ph["from"], font=font(26), fill="white")
    d.text((x0 + 84, y0 + 96), "Active now", font=font(16), fill=(140, 220, 150))
    d.line([x0 + 16, y0 + 118, x1 - 16, y0 + 118], fill=(45, 45, 55), width=2)
    fm = font(23)
    y = y0 + 140
    for side, txt in ph["msgs"][:nshow]:
        lines = wrap_px(d, txt, fm, 230)
        bw = max(d.textlength(l, font=fm) for l in lines) + 30
        bh = 32 * len(lines) + 18
        if side == "in":
            bx = x0 + 22; col = (52, 53, 64); tc = (240, 240, 245)
        else:
            bx = x1 - 22 - bw; col = (40, 110, 240); tc = (255, 255, 255)
        d.rounded_rectangle([bx, y, bx + bw, y + bh], 18, fill=col)
        for k, l in enumerate(lines):
            d.text((bx + 15, y + 9 + 32 * k), l, font=fm, fill=tc)
        y += bh + 12
    d.rounded_rectangle([x0 + 20, y1 - 70, x1 - 20, y1 - 26], 22, fill=(32, 33, 42))
    d.text((x0 + 42, y1 - 48), "Message", font=font(20), fill=(120, 120, 135), anchor="lm")
    for sx, cx in ((-1, x0 + 6), (1, x1 - 6)):  # thumbs over the phone edge
        th = Image.new("RGBA", (80, 190), (0, 0, 0, 0))
        ImageDraw.Draw(th).rounded_rectangle([4, 4, 76, 186], 36, fill=skin, outline=dark, width=4)
        th = th.rotate(-sx * 28, expand=True, resample=Image.BICUBIC)
        img.alpha_composite(th, (int(cx - th.width / 2 - sx * 10), 830))
    return img


def tag_img(text):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    tw = d.textlength(text, font=F_SMALL)
    d.rounded_rectangle([W / 2 - tw / 2 - 16, 812, W / 2 + tw / 2 + 16, 852], 8, fill=(10, 10, 14, 230), outline=(255, 255, 255), width=2)
    d.text((W / 2, 832), text, font=F_SMALL, fill=(255, 255, 255), anchor="mm")
    return img

# ---------------- timeline (must match scene.py)
starts, f = [], 1
for s in T:
    n = max(int((s["dur"] + s["pause"]) * FPS), FPS)
    starts.append((f, f + n - 1)); f += n
total = f - 1
END = int(2.6 * FPS)
files = sorted(glob.glob(f"{fdir}/f_*.jpg"))
assert len(files) >= total, (len(files), total)
print("frames", total, "+end", END)


def chunks(words, maxn=4):
    """group word timings into short caption chunks (<= maxn words, break at punctuation)."""
    out, cur = [], []
    for w in words:
        cur.append(w)
        if len(cur) >= maxn or w["w"][-1:] in ".,?!…":
            out.append(cur); cur = []
    if cur:
        out.append(cur)
    return out


def cap_img(chunk, active, spk, ybase=905):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    col = tuple(cast[spk]["color"])
    words = [w["w"] if POV else w["w"].upper() for w in chunk]
    sp = d.textlength(" ", font=F_CAP)
    widths = [d.textlength(w, font=F_CAP) for w in words]
    lines, cur, cw = [], [], 0
    for i, w in enumerate(words):
        if cur and cw + sp + widths[i] > W - 80:
            lines.append(cur); cur, cw = [], 0
        cw += (sp if cur else 0) + widths[i]; cur.append(i)
    lines.append(cur)
    y = ybase - (len(lines) - 1) * 34
    if spk != "N" and not POV:
        name = spk if spk != "PA" else "SCHOOL SPEAKER"
        tw = d.textlength(name, font=F_NAME)
        d.rounded_rectangle([W / 2 - tw / 2 - 16, y - 78, W / 2 + tw / 2 + 16, y - 38], 12, fill=(*col, 235))
        d.text((W / 2, y - 58), name, font=F_NAME, fill=(12, 12, 16), anchor="mm")
    for ln in lines:
        lw = sum(widths[i] for i in ln) + sp * (len(ln) - 1)
        x = W / 2 - lw / 2
        for i in ln:
            on = i == active
            fill = (255, 230, 60) if on and spk == "N" else (col if on else (255, 255, 255))
            d.text((x, y), words[i], font=F_CAP, fill=fill, anchor="lm", stroke_width=6, stroke_fill=(0, 0, 0))
            x += widths[i] + sp
        y += 68
    return img


def hook_card():
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.text((W / 2, 170), story.get("series", ""), font=F_MID, fill=(255, 255, 255), anchor="mm", stroke_width=5, stroke_fill=(0, 0, 0))
    d.rounded_rectangle([W / 2 - 150, 205, W / 2 + 150, 300], 18, fill=(200, 16, 24, 240))
    d.text((W / 2, 253), f"PART {story['part']}", font=font(64), fill=(255, 255, 255), anchor="mm")
    return img


def end_card(k):
    if POV:
        img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        a = min(255, int(255 * k / 8))
        d.text((W / 2, 600), f"PART {story['part'] + 1}?", font=F_BIG, fill=(220, 24, 30, a), anchor="mm", stroke_width=6, stroke_fill=(0, 0, 0, a))
        d.text((W / 2, 700), "FOLLOW FOR THE NEXT PART", font=F_MID, fill=(255, 255, 255, a), anchor="mm", stroke_width=4, stroke_fill=(0, 0, 0, a))
        return img
    return end_card_plain(k)


def end_card_plain(k):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    a = min(255, int(255 * k / 8))
    d.text((W / 2, 560), "TO BE", font=F_BIG, fill=(255, 255, 255, a), anchor="mm", stroke_width=6, stroke_fill=(0, 0, 0, a))
    d.text((W / 2, 665), "CONTINUED", font=F_BIG, fill=(220, 24, 30, a), anchor="mm", stroke_width=6, stroke_fill=(0, 0, 0, a))
    d.rounded_rectangle([W / 2 - 230, 760, W / 2 + 230, 840], 20, fill=(255, 255, 255, a))
    d.text((W / 2, 800), f"PART {story['part'] + 1} TOMORROW", font=F_MID, fill=(15, 15, 18, a), anchor="mm")
    d.text((W / 2, 900), "FOLLOW SO YOU DON'T MISS IT", font=F_NAME, fill=(255, 255, 255, a), anchor="mm", stroke_width=3, stroke_fill=(0, 0, 0, a))
    return img


# vignette + grain
yy, xx = np.mgrid[0:H, 0:W]
r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
VIG = np.clip((r - 0.55) / 0.75, 0, 1) ** 1.6
rng = np.random.default_rng(3)
GRAIN = [rng.normal(0, 3.0, (H // 2, W // 2, 1)).repeat(2, 0).repeat(2, 1).astype(np.float32) for _ in range(6)]  # few fixed grain frames: cheaper + smaller file


def finish(im, dark=False):
    a = np.asarray(im.convert("RGB"), np.float32)
    v = VIG * (0.75 if dark else 0.5)
    a *= (1 - v)[..., None]
    a += GRAIN[rng.integers(0, len(GRAIN))]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def load(fr):
    im = Image.open(f"{fdir}/f_{fr:04d}.jpg").convert("RGB")
    return im.resize((W, H), Image.LANCZOS) if im.size != (W, H) else im


os.makedirs(f"{work}/out", exist_ok=True)
hook = hook_card()
k = 0
seg_t0 = [(a - 1) / FPS for a, b in starts]
for i, (a, b) in enumerate(starts):
    s, tm = segs[i], T[i]
    groups = chunks(tm["words"], 3 if POV else 4)
    ph = s.get("phone"); prev_n = len(segs[i - 1].get("phone", {}).get("msgs", [])) if i and segs[i - 1].get("phone") else 0
    tcard = time_card(s["time"]) if s.get("time") else None
    tagim = tag_img(s["tag"]) if s.get("tag") else None
    pcache = {}
    dark = s.get("light") == "dark"
    cache = {}
    for fr in range(a, b + 1):
        t = (fr - a) / FPS - 0.12
        im = finish(load(fr), dark).convert("RGBA")
        # punch-in shake on the hit at the very end
        if "hit" in s.get("sfx", []) and fr > b - FPS * 1.2:
            sc = 1.06
            im = im.resize((int(W * sc), int(H * sc))).crop((int(W * (sc - 1) / 2), int(H * (sc - 1) / 2), int(W * (sc - 1) / 2) + W, int(H * (sc - 1) / 2) + H))
        if ph:
            ns = min(len(ph["msgs"]), prev_n + max(0, int(((fr - a) / FPS - 0.3) / 1.1) + 1))
            if ns not in pcache:
                pcache[ns] = phone_img(ph, ns)
            im.alpha_composite(pcache[ns])
        if tcard:
            im.alpha_composite(tcard)
        if tagim:
            im.alpha_composite(tagim)
        if fr <= int(2.8 * FPS) and not POV:
            im.alpha_composite(hook)
        gi, wi = None, None
        for g_i, g in enumerate(groups):
            if t >= g[0]["t"] - 0.05:
                gi = g_i
        if gi is not None:
            g = groups[gi]
            if t <= g[-1]["t"] + g[-1]["d"] + 0.45 or gi == len(groups) - 1 and t < tm["dur"] + 0.1:
                wi = max(j for j, w in enumerate(g) if t >= w["t"] - 0.05)
                ck = (gi, wi)
                if ck not in cache:
                    cache[ck] = cap_img(g, wi, s["who"], 1170 if ph else 905)
                im.alpha_composite(cache[ck])
        k += 1
        im.convert("RGB").save(f"{work}/out/{k:05d}.jpg", quality=90)
last = finish(load(total), True).convert("RGBA")
black = Image.new("RGBA", (W, H), (0, 0, 0, 150))
for j in range(END):
    im = last.copy(); im.alpha_composite(black); im.alpha_composite(end_card(j))
    k += 1
    im.convert("RGB").save(f"{work}/out/{k:05d}.jpg", quality=90)
dur = k / FPS

# ---------------- thumbnail (frame from the hallway figure shot)
fig_i = next((i for i, s in enumerate(segs) if s.get("cam") == "hall_long"), len(segs) // 2)
th = finish(load((starts[fig_i][0] + starts[fig_i][1]) // 2), True).convert("RGBA")
d = ImageDraw.Draw(th)
d.text((W / 2, 200), "NOBODY", font=font(120), fill=(255, 255, 255), anchor="mm", stroke_width=8, stroke_fill=(0, 0, 0))
d.text((W / 2, 320), "LEAVES", font=font(120), fill=(220, 24, 30), anchor="mm", stroke_width=8, stroke_fill=(0, 0, 0))
d.rounded_rectangle([W / 2 - 150, 1080, W / 2 + 150, 1170], 18, fill=(200, 16, 24, 240))
d.text((W / 2, 1125), f"PART {story['part']}", font=font(60), fill="white", anchor="mm")
th.convert("RGB").save(f"{work}/thumb.jpg", quality=92)

# ---------------- audio
N = int(dur * SR) + SR
voice = np.zeros(N, np.float32); fx = np.zeros(N, np.float32)
tt = np.arange(N) / SR


def add(buf, x, at):
    i = int(at * SR)
    if 0 <= i < len(buf):
        buf[i:i + len(x)] += x[:len(buf) - i]


def env(n, a=0.005, rel=None):
    e = np.ones(n, np.float32)
    na = max(1, int(a * SR)); e[:na] = np.linspace(0, 1, na)
    if rel:
        nr = min(n, int(rel * SR)); e[-nr:] *= np.linspace(1, 0, nr)
    return e


def noise(n, smooth=1):
    x = rng.standard_normal(n).astype(np.float32)
    if smooth > 1:
        x = np.convolve(x, np.ones(smooth) / smooth, "same")
    return x


def sine(f, d, decay=0.0, vol=0.3):
    t = np.arange(int(d * SR)) / SR
    return (np.sin(2 * np.pi * f * t) * np.exp(-t * decay) * vol).astype(np.float32)


def clock_ticks(d):
    out = np.zeros(int(d * SR), np.float32)
    for j in range(int(d)):
        click = noise(int(0.02 * SR)) * np.exp(-np.arange(int(0.02 * SR)) / SR * 300) * 0.25
        out[int(j * SR):int(j * SR) + len(click)] += click[:len(out) - int(j * SR)]
    return out


def door_close():
    n = int(0.5 * SR); t = np.arange(n) / SR
    thud = np.sin(2 * np.pi * 70 * t) * np.exp(-t * 14) * 0.7 + noise(n, 30) * np.exp(-t * 25) * 0.8
    latch = np.concatenate([np.zeros(int(0.12 * SR)), noise(int(0.03 * SR)) * 0.3])
    thud[:len(latch)] += latch
    return thud.astype(np.float32)


def bell(d=2.2):
    t = np.arange(int(d * SR)) / SR
    tone = sum(np.sin(2 * np.pi * f * t) * g for f, g in ((880, 0.5), (1320, 0.25), (2210, 0.15)))
    am = (np.sin(2 * np.pi * 28 * t) > 0).astype(np.float32) * 0.7 + 0.3  # electric school bell rattle
    return (tone * am * np.exp(-t * 0.8) * 0.25 * env(len(t), 0.01, 0.3)).astype(np.float32)


def rattle(d):
    out = np.zeros(int(d * SR), np.float32)
    j = 0.25
    while j < d - 0.3:
        n = int(0.09 * SR); t = np.arange(n) / SR
        hit = (noise(n, 4) * 0.5 + np.sin(2 * np.pi * 180 * t) * 0.4) * np.exp(-t * 40)
        add(out, hit.astype(np.float32), j); j += 0.375
    return out


def pa_crackle(d=0.7):
    n = int(d * SR)
    x = noise(n) * (rng.random(n) < 0.08) * 0.35 + sine(60, d, 0, 0.08)
    return (x * env(n, 0.01, 0.2)).astype(np.float32)


def power_down(d=1.6):
    t = np.arange(int(d * SR)) / SR
    f = 120 * np.exp(-t * 1.6) + 25
    ph = 2 * np.pi * np.cumsum(f) / SR
    return (np.sign(np.sin(ph)) * 0.18 * np.exp(-t * 1.2) + noise(len(t), 50) * 0.3 * np.exp(-t * 2)).astype(np.float32)


def drone(d):
    t = np.arange(int(d * SR)) / SR
    x = sum(np.sin(2 * np.pi * f * t + p) for f, p in ((41.2, 0), (41.9, 1), (61.7, 2), (82.4, 0.5)))
    return (x * 0.09 * env(len(t), 1.2, 1.0) + noise(len(t), 200) * 0.25 * env(len(t), 1.0, 1.0)).astype(np.float32)


def creak(d=1.4):
    t = np.arange(int(d * SR)) / SR
    f = 300 + 180 * np.sin(2 * np.pi * 0.6 * t) + 40 * rng.standard_normal(len(t)).cumsum() / SR
    ph = 2 * np.pi * np.cumsum(f) / SR
    pulses = (np.sin(2 * np.pi * 34 * t) > 0.6).astype(np.float32)
    return (np.sin(ph) * pulses * 0.14 * env(len(t), 0.2, 0.3)).astype(np.float32)


def hit():
    n = int(2.5 * SR); t = np.arange(n) / SR
    boom = np.sin(2 * np.pi * (55 * np.exp(-t * 0.6)) * t) * np.exp(-t * 1.6) * 0.9
    scrape = noise(n, 3) * np.exp(-t * 2.2) * 0.25
    stab = sum(np.sin(2 * np.pi * f * t) for f in (311, 330, 466)) * np.exp(-t * 1.4) * 0.08
    return (boom + scrape + stab).astype(np.float32)


def riser(d=1.5):
    t = np.arange(int(d * SR)) / SR
    return (noise(len(t), 6) * (t / d) ** 2 * 0.35).astype(np.float32)


for i, s in enumerate(segs):
    t0 = seg_t0[i]
    with wave.open(T[i]["audio"]) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
        if w.getframerate() != SR:
            x = np.interp(np.arange(0, len(x), w.getframerate() / SR), np.arange(len(x)), x).astype(np.float32)
    add(voice, x, t0 + 0.12)
    seg_d = (starts[i][1] - starts[i][0] + 1) / FPS
    for sfx in s.get("sfx", []):
        if sfx == "clock":
            add(fx, clock_ticks(seg_d), t0)
        elif sfx == "door_close":
            add(fx, door_close(), t0 + seg_d * 0.85)
        elif sfx == "bell":
            add(fx, bell(), t0 + seg_d * 0.42)
        elif sfx == "rattle":
            add(fx, rattle(seg_d), t0)
        elif sfx == "pa":
            add(fx, pa_crackle(), t0)
        elif sfx == "power_down":
            kw = next((w for w in T[i]["words"] if w["w"].lower().startswith("out")), None)
            add(fx, power_down(), t0 + (kw["t"] if kw else 1.0))
        elif sfx == "drone":
            add(fx, drone(seg_d + 1), t0)
        elif sfx == "handle":
            add(fx, creak(), t0 + seg_d * 0.55)
        elif sfx == "buzz":
            for kq in range(3):
                n_ = int(0.32 * SR); t_ = np.arange(n_) / SR
                add(fx, (np.sign(np.sin(2 * np.pi * 165 * t_)) * 0.10 * env(n_, 0.01, 0.05)).astype(np.float32), t0 + 0.15 + kq * 0.45)
        elif sfx == "ding":
            ph_ = s.get("phone") or {"msgs": []}
            pn_ = len(segs[i - 1].get("phone", {}).get("msgs", [])) if i and segs[i - 1].get("phone") else 0
            for kq in range(max(1, len(ph_["msgs"]) - pn_)):
                add(fx, np.concatenate([sine(1046, 0.08, 18, 0.16), sine(1568, 0.35, 9, 0.16)]), t0 + 0.3 + kq * 1.1)
        elif sfx == "knock":
            for kq, dt in enumerate((0.0, 0.32, 0.64, 1.5, 1.82)):
                n_ = int(0.2 * SR); t_ = np.arange(n_) / SR
                k_ = (np.sin(2 * np.pi * 90 * t_) * np.exp(-t_ * 32) + noise(n_, 3) * np.exp(-t_ * 70) * 0.35) * 0.9
                add(fx, k_.astype(np.float32), t0 + 0.5 + dt)
        elif sfx == "hit":
            add(fx, riser(), t0 + seg_d - 2.6); add(fx, hit(), t0 + seg_d - 1.1)

# score: low pad that darkens with the lights + a slow heartbeat in the dark
pad = np.zeros(N, np.float32)
roots = [55.0, 51.91, 58.27, 49.0]
for i, s in enumerate(segs):
    a, b = seg_t0[i], seg_t0[i] + (starts[i][1] - starts[i][0] + 1) / FPS
    m = (tt >= a) & (tt < b + 0.4)
    r0 = roots[i % 4]
    lvl = {"day": 0.035, "evening": 0.05, "flicker": 0.06, "dark": 0.075}[s.get("light", "day")]
    if POV and s.get("light") in ("day", "evening", "flicker"):
        motif = [76, 79, 83, 82, 79, 76, 75, 71]
        for q, bt in enumerate(np.arange(a + 0.2, b, 0.62)):
            fq = 440 * 2 ** ((motif[(int(bt / 0.62)) % len(motif)] - 69) / 12)
            nb = int(1.2 * SR); tb = np.arange(nb) / SR
            tone_b = (np.sin(2 * np.pi * fq * tb) + 0.3 * np.sin(2 * np.pi * fq * 2.01 * tb)) * np.exp(-tb * 3.2) * 0.05
            i0 = int(bt * SR); fx[i0:i0 + nb] += tone_b[:max(0, len(fx) - i0)].astype(np.float32)
    x = tt[m]
    tone = sum(np.sin(2 * np.pi * r0 * h * x + h) / h for h in (1, 2, 3.01, 4.5))
    pad[m] += (tone * lvl).astype(np.float32)
    if s.get("light") == "dark":
        for bt in np.arange(a, b, 0.9):
            for o, g in ((0, 1.0), (0.2, 0.65)):
                mm = (tt >= bt + o) & (tt < bt + o + 0.14)
                pad[mm] += (g * 0.32 * np.sin(2 * np.pi * 50 * (tt[mm] - bt - o)) * np.exp(-(tt[mm] - bt - o) * 28)).astype(np.float32)
pad = np.convolve(pad, np.ones(800) / 800, "same").astype(np.float32) * 6 + noise(N, 400) * 0.6 * 0.1
env_v = np.convolve(np.abs(voice), np.ones(4410) / 4410, "same")
duck = 1 - 0.55 * np.clip(env_v / 0.04, 0, 1)
mix = voice * 1.0 + fx * 0.9 + pad * duck * 0.8
mix = mix[:int(dur * SR)]
mix = mix / max(1e-6, np.abs(mix).max()) * 0.92
with wave.open(f"{work}/mix.wav", "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((mix * 32767).astype(np.int16).tobytes())
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", f"{work}/out/%05d.jpg", "-i", f"{work}/mix.wav",
                "-vf", "scale=1080:1920:flags=lanczos", "-c:v", "libx264", "-preset", "medium", "-crf", "23", "-maxrate", "5M", "-bufsize", "10M", "-pix_fmt", "yuv420p",
                "-r", "30", "-c:a", "aac", "-b:a", "192k", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-shortest", "-movflags", "+faststart",
                f"{work}/final.mp4"], check=True)
print("final", round(dur, 1), "s", os.path.getsize(f"{work}/final.mp4") // 1024, "KB")
