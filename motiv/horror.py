"""Nobody Leaves cinematic horror Shorts: one standalone story JSON -> 1080x1920 MP4 with voice, captions, music, sfx.
Story JSON: {"title", "voice", "segments": [{"text", "scene", "event", "label"?, "phone"?: {"from", "msgs": [["in"|"out", text]]}}]}
Scenes: room, phone, door, hallway, road, bedroom, house, mirror, stairs.   Events per scene: see EVENTS.
usage: python horror.py story.json voice_dir out.mp4 [--still SEG:T out.png]
voice_dir holds s0.mp3, s1.mp3 ... (one per segment)."""
import json, math, os, subprocess, sys, wave
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
import core as C
from core import (W, H, FPS, rgb, vgrad, rect, line, fill_poly, light, cone, lit, glow, u8, VIG, textimg, paste, stick,
                  FB, FSB, FXB, WHITE, eyes, SIT, pose)

EVENTS = {
    "room": ["none", "flicker", "dark", "eyes"],
    "phone": ["none"],
    "door": ["none", "knock", "eyes", "handle"],
    "hallway": ["none", "lights_out", "figure"],
    "road": ["none", "lights_out", "figure"],
    "bedroom": ["none", "closet", "figure", "eyes"],
    "house": ["none", "lights_out", "figure", "eyes"],
    "mirror": ["none", "smile", "flicker"],
    "stairs": ["none", "flicker", "eyes", "figure"],
}
CAP_Y = {"room": 880, "phone": 1640, "door": 330, "hallway": 1640, "road": 1640, "bedroom": 760, "house": 1700,
         "mirror": 1440, "stairs": 1640}
rng = np.random.default_rng(5)
CACHE = {}
def cached(key, fn):
    if key not in CACHE: CACHE[key] = fn()
    return CACHE[key]

def flick(t, seed, p=0.3):
    r = np.random.default_rng(int(t * 30) + seed * 997).random()
    return 1.0 if r > p else 0.2

# ---------------- room (classroom with desk lamp) ----------------
def room(t, d, ev):
    on, off, desk = cached("room", C.build_class)
    k = t / d
    if ev == "flicker": f = flick(t, 3)
    elif ev == "dark": f = 1.0 if k < 0.35 else (flick(t, 4) if k < 0.6 else 0.0)
    else: f = 1.0
    fr = cv2.addWeighted(on, f, off, 1 - f, 0) if f < 1 else on.copy()
    if ev == "dark" and k >= 0.6: fr = (fr * 0.3).astype(np.uint8)
    P_ = pose(SIT); P_["head"] = (540, 1250 + 4 * math.sin(t * 1.3))
    base = fr.copy(); stick(fr, P_, col=WHITE if f > 0.5 else (90, 90, 100)); fr[desk] = base[desk]
    if ev in ("eyes", "dark"): eyes(fr, 860, 1000, 46, 11, float(np.clip((k - 0.45) / 0.2, 0, 1)))
    return C.camera(fr, k, 0.07 if ev == "none" else 0.12, 540, 1300)

# ---------------- phone ----------------
def bubble(text, out):
    f = ImageFont.truetype(FSB, 34); maxw = 520
    words, lines, cur = text.split(), [], ""
    for w_ in words:
        tst = (cur + " " + w_).strip()
        if f.getlength(tst) > maxw and cur: lines.append(cur); cur = w_
        else: cur = tst
    lines.append(cur)
    w = int(max(f.getlength(l) for l in lines)) + 52; h = 44 * len(lines) + 34
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); dr = ImageDraw.Draw(im)
    dr.rounded_rectangle((0, 0, w - 1, h - 1), 28, fill=((40, 110, 230) if out else (64, 70, 86)) + (255,))
    for i, l in enumerate(lines): dr.text((26, 16 + i * 44), l, font=f, fill=(245, 245, 250, 255))
    return np.array(im).astype(np.float32) / 255

def phone_bg():
    alb = vgrad((26, 24, 40), (14, 12, 22)); rect(alb, 60, 200, 300, 560, (50, 64, 104), 0.5)
    g = glow([(light(540, 900, 560, 640, 1.3), (110, 150, 230), 0.55), (light(160, 380, 260, 300, 1.6), (90, 120, 200), 0.25)])
    return u8((lit(alb, 0.9, []) + g) * VIG)

def phone(t, d, ev, seg):
    fr = cached("phone", phone_bg).copy()
    face = (170, 186, 222)
    Pp = {"head": (540, 400), "neck": (540, 540), "hip": (540, 1300), "le": (210, 1300), "lh": (300, 1200), "re": (870, 1300), "rh": (780, 1200)}
    stick(fr, Pp, 1.0, col=face, head_r=125, th=34)
    x0, y0, x1, y1 = 300, 640, 780, 1500
    cv2.rectangle(fr, (x0 - 14, y0 - 14), (x1 + 14, y1 + 14), (8, 8, 8), -1, cv2.LINE_AA)
    cv2.rectangle(fr, (x0, y0), (x1, y1), rgb((20, 24, 34)), -1, cv2.LINE_AA)
    for hx in (300, 780): cv2.circle(fr, (hx, 1200), 40, rgb(face), -1, cv2.LINE_AA); cv2.circle(fr, (hx, 1200), 40, (10, 10, 14), 5, cv2.LINE_AA)
    ph = seg.get("phone") or {}
    paste(fr, cached(("ph_from", ph.get("from", "")), lambda: textimg(ph.get("from", "Unknown"), 32, FSB, (180, 190, 210), shadow=False)), 540, 700)
    msgs = ph.get("msgs", [])[-5:]
    n_show = len(msgs) - 1 if len(msgs) > 1 and t < 0.6 else len(msgs)
    y = 770
    for i, (who, txt) in enumerate(msgs[:n_show]):
        b = cached(("bub", who, txt), lambda: bubble(txt, who == "out"))
        bh, bw = b.shape[:2]
        cx = (x1 - 30 - bw / 2) if who == "out" else (x0 + 30 + bw / 2)
        paste(fr, b, cx, y + bh / 2); y += bh + 18
    return C.camera(fr, t / d, 0.05, 540, 1000)

# ---------------- door ----------------
def door(t, d, ev):
    fr = cached("door", C.build_door).copy(); k = t / d
    if ev == "knock":
        for kt in (0.2, 0.45, 0.7, 1.3, 1.55):
            if 0 <= t - kt < 0.12: fr = np.roll(fr, int(6 * math.sin((t - kt) * 160)), axis=1)
    if ev == "handle":
        a = 0.6 * math.sin(min(1, k * 1.6) * math.pi / 2) * (1 if k < 0.85 else 0)
        cv2.line(fr, (735, 1180), (int(735 - 70 * math.cos(a)), int(1180 + 70 * math.sin(a))), rgb((170, 170, 180)), 16, cv2.LINE_AA)
    if ev == "eyes": eyes(fr, 540, 700, 52, 13, float(np.clip((k - 0.3) / 0.2, 0, 1)))
    Pp = {"head": (190, 1560), "neck": (190, 1700), "hip": (190, 2100), "le": (60, 1880), "re": (320, 1880)}
    stick(fr, Pp, 1.0, head_r=120, th=38, col=(150, 150, 168))
    return C.camera(fr, k, 0.08 if ev != "eyes" else 0.16, 540, 760)

# ---------------- corridor: hallway / road ----------------
VP = (540, 860); ZS = [0.18, 0.28, 0.42, 0.62, 0.92]
def PP(X, Y, s): return (VP[0] + X * s, VP[1] + Y * s)
def build_corr(theme, n_on):
    if theme == "hallway":
        alb = vgrad((30, 28, 40), (24, 22, 30)); s0, s1 = 0.08, 1.6
        fill_poly(alb, [PP(-520, 820, s0), PP(520, 820, s0), PP(520, 820, s1), PP(-520, 820, s1)], (54, 48, 52))
        fill_poly(alb, [PP(-520, -620, s0), PP(520, -620, s0), PP(520, -620, s1), PP(-520, -620, s1)], (26, 24, 32))
        for sx in (-1, 1):
            fill_poly(alb, [PP(520 * sx, -620, s0), PP(520 * sx, 820, s0), PP(520 * sx, 820, s1), PP(520 * sx, -620, s1)], (40, 40, 58))
            for k in range(26):
                s = 0.1 * 1.13 ** k
                if s > 1.6: break
                line(alb, PP(520 * sx, -200, s), PP(520 * sx, 760, s), (28, 28, 42), max(2, int(6 * s)))
        rect(alb, VP[0] - 44, VP[1] - 52, VP[0] + 44, VP[1] + 66, (14, 12, 16))
        warm = (255, 236, 200)
    else:  # road through the woods at night
        alb = vgrad((16, 18, 34), (30, 30, 46), 0, VP[1]); s0, s1 = 0.06, 1.8
        alb[VP[1]:] = vgrad((20, 20, 24), (36, 34, 38), VP[1], H)[VP[1]:]
        fill_poly(alb, [PP(-360, 820, s0), PP(360, 820, s0), PP(360, 820, s1), PP(-360, 820, s1)], (44, 44, 50))
        for k in range(14):
            s = 0.08 * 1.25 ** k
            if s > 1.8: break
            fill_poly(alb, [PP(-8, 820, s), PP(8, 820, s), PP(8, 820, s * 1.08), PP(-8, 820, s * 1.08)], (170, 160, 110))
        for sx in (-1, 1):
            for k in range(22):
                s = 0.08 * 1.17 ** k
                if s > 1.8: break
                x = 470 * sx + sx * 90 * ((k * 7) % 3)
                fill_poly(alb, [PP(x - 60, 820, s), PP(x, -900, s), PP(x + 60, 820, s)], (14, 20, 22))
        cv2.circle(alb, (860, 260), 46, (0.75, 0.78, 0.85), -1, cv2.LINE_AA)
        warm = (255, 210, 150)
    lights, gl = [], []
    for i, s in enumerate(ZS):
        fx = PP(0 if theme == "hallway" else 300, -620, s)
        if theme == "road": line(alb, PP(330, 820, s), PP(330, -620, s), (40, 40, 46), max(2, int(10 * s)))
        rect(alb, fx[0] - 120 * s, fx[1], fx[0] + 120 * s, fx[1] + 18 * s, (70, 70, 80))
        if i < 5 - n_on: continue
        pool = light(fx[0], PP(0, 820, s)[1], 560 * s, 170 * s, 1.0)
        cn = cone((fx[0], fx[1]), fx[0] - 470 * s, fx[0] + 470 * s, PP(0, 820, s)[1], 40 * s + 10)
        lights += [(pool, warm, 1.6), (cn, warm, 0.55)]
        gl += [(light(fx[0], fx[1] + 10 * s, 260 * s, 60 * s, 1.5), (255, 240, 210), 1.0), (cn, warm, 0.10)]
    amb = 0.30 if theme == "hallway" else 0.45
    extra = [] if theme == "hallway" else [(light(860, 260, 300, 300, 1.4), (120, 140, 200), 0.4)]
    return u8(lit(alb, amb, lights + extra) + glow(gl + [(light(860, 260, 90, 90, 1.5), (200, 210, 240), 0.6)] if theme == "road" else gl + []))

def figure_at(fr, s, sx=0):
    feet = PP(sx, 820, s); h = 1500 * s; cx = feet[0] + 60 * s
    body = {"head": (cx, feet[1] - h), "neck": (cx, feet[1] - h * 0.86), "hip": (cx, feet[1] - h * 0.45),
            "le": (cx - 110 * s, feet[1] - h * 0.6), "lh": (cx - 130 * s, feet[1] - h * 0.32), "re": (cx + 110 * s, feet[1] - h * 0.6),
            "rh": (cx + 130 * s, feet[1] - h * 0.32), "lk": (cx - 50 * s, feet[1] - h * 0.22), "lf": (cx - 60 * s, feet[1]),
            "rk": (cx + 50 * s, feet[1] - h * 0.22), "rf": (cx + 60 * s, feet[1])}
    stick(fr, body, s * 1.4, col=(34, 32, 40), outline=(14, 12, 18), head_r=60, th=20)
    eyes(fr, cx, feet[1] - h + 6 * s, 44 * s, 11 * s + 2, 1.0)

def corridor(theme, t, d, ev):
    k = t / d
    if ev == "lights_out":
        offs = [d * (0.1 + 0.18 * i) for i in range(5)]
        n = 5 - sum(1 for x in offs if t >= x)
        fr = cached((theme, n), lambda: build_corr(theme, n)).copy()
        if n > 0 and any(0 < x - t < 0.5 for x in offs) and flick(t, n) < 1:
            fr = cv2.addWeighted(fr, 0.6, cached((theme, n - 1), lambda: build_corr(theme, n - 1)), 0.4, 0)
        if n < 5: figure_at(fr, ZS[4 - n] * 0.98 if n > 0 else 0.5)
    else:
        fr = cached((theme, 5), lambda: build_corr(theme, 5)).copy()
        if ev == "figure": figure_at(fr, 0.28 + 0.1 * k)
    if theme == "hallway":
        Pp = {"head": (170, 1640), "neck": (170, 1780), "hip": (170, 2150), "le": (40, 1950), "re": (300, 1950)}
        stick(fr, Pp, 1.0, head_r=110, th=36, col=(120, 120, 136))
    else:   # car dashboard + wheel (you are driving)
        cv2.rectangle(fr, (0, 1560), (W, H), rgb((12, 12, 16)), -1)
        cv2.ellipse(fr, (300, 1640), (230, 160), 0, 180, 360, rgb((30, 30, 36)), 36, cv2.LINE_AA)
    return C.camera(fr, k, 0.10, 540, 860)

# ---------------- bedroom ----------------
def build_bedroom(lamp):
    alb = vgrad((36, 34, 58), (24, 22, 36), 0, 1500); alb[1500:] = vgrad((40, 32, 32), (26, 22, 24), 1500, H)[1500:]
    rect(alb, 160, 520, 480, 940, (16, 14, 24)); rect(alb, 176, 536, 464, 924, (40, 54, 98))      # window
    line(alb, (320, 536), (320, 924), (16, 14, 24), 12); line(alb, (176, 730), (464, 730), (16, 14, 24), 12)
    rect(alb, 700, 560, 1000, 1500, (22, 16, 14)); rect(alb, 714, 574, 986, 1500, (64, 46, 36))        # closet
    rect(alb, 80, 1330, 900, 1420, (70, 60, 84)); rect(alb, 80, 1420, 900, 1480, (44, 36, 46))         # bed
    rect(alb, 60, 1180, 100, 1480, (50, 40, 40)); rect(alb, 100, 1290, 290, 1340, (200, 200, 210))     # headboard, pillow
    rect(alb, 900, 1260, 980, 1480, (60, 46, 40))                                                    # nightstand
    moon = cone((320, 730), 160, 760, 1450, 90); win = light(320, 730, 220, 260, 1.2)
    L = [(moon, (100, 130, 210), 0.8), (win, (100, 130, 210), 0.8)]
    G = [(win, (90, 120, 200), 0.12)]
    if lamp:
        lp = light(940, 1200, 420, 340, 1.3); L.append((lp, (255, 190, 120), 1.2)); G.append((light(940, 1215, 60, 60, 1.8), (255, 220, 160), 0.8))
        fill_poly(alb, [(910, 1180), (970, 1180), (985, 1250), (895, 1250)], (180, 150, 110))
    return u8((lit(alb, 0.46, L) + glow(G)) * VIG)

def bedroom(t, d, ev):
    k = t / d
    fr = cached(("bed", ev != "figure"), lambda: build_bedroom(ev != "figure")).copy()
    if ev == "closet":
        gap = int(10 + 120 * np.clip((k - 0.2) / 0.6, 0, 1))
        cv2.rectangle(fr, (714, 574), (714 + gap, 1500), (6, 6, 8), -1)
        eyes(fr, 714 + gap * 0.5, 900, 30, 9, float(np.clip((k - 0.55) / 0.2, 0, 1)))
    # you, lying in bed under the blanket, head on the pillow
    stick(fr, {"head": (220, 1265), "neck": (270, 1290), "hip": (520, 1300), "lk": (680, 1300), "lf": (840, 1305)}, 0.9, head_r=40, th=16)
    cv2.rectangle(fr, (300, 1270), (880, 1345), rgb((120, 96, 150)), -1, cv2.LINE_AA)
    if ev in ("eyes", "figure"):
        a = float(np.clip((k - 0.3) / 0.25, 0, 1))
        if ev == "figure":
            s = 0.62; feet = (820, 1500); h = 1500 * s
            body = {"head": (feet[0], feet[1] - h), "neck": (feet[0], feet[1] - h * .86), "hip": (feet[0], feet[1] - h * .45),
                    "le": (feet[0] - 70, feet[1] - h * .6), "lh": (feet[0] - 80, feet[1] - h * .3), "re": (feet[0] + 70, feet[1] - h * .6),
                    "rh": (feet[0] + 80, feet[1] - h * .3), "lf": (feet[0] - 40, feet[1]), "rf": (feet[0] + 40, feet[1])}
            ov = fr.copy(); stick(ov, body, 0.85, col=(30, 28, 36), outline=(10, 10, 14), head_r=46, th=18)
            fr[:] = cv2.addWeighted(fr, 1 - a, ov, a, 0); eyes(fr, feet[0], feet[1] - h + 4, 32, 9, a)
        else:
            eyes(fr, 600, 1475, 34, 9, a)          # under the bed
    return C.camera(fr, k, 0.08, 540, 1200)

# ---------------- house exterior ----------------
WINS = [(300, 1010), (520, 1010), (740, 1010), (300, 1240), (740, 1240)]
def build_house(n_on):
    alb = vgrad((14, 16, 36), (34, 32, 56), 0, 1450); alb[1450:] = vgrad((24, 30, 26), (14, 18, 16), 1450, H)[1450:]
    cv2.circle(alb, (850, 330), 60, (0.82, 0.84, 0.9), -1, cv2.LINE_AA)
    fill_poly(alb, [(160, 900), (540, 620), (920, 900)], (26, 22, 30)); rect(alb, 200, 900, 880, 1450, (40, 34, 44))
    rect(alb, 470, 1200, 610, 1450, (24, 18, 18))
    for sx in (60, 1000):
        fill_poly(alb, [(sx - 90, 1460), (sx, 760), (sx + 90, 1460)], (10, 16, 14))
    L = [(light(850, 330, 700, 700, 1.4), (120, 140, 200), 0.5)]; G = [(light(850, 330, 140, 140, 1.5), (200, 210, 240), 0.7)]
    for i, (x, y) in enumerate(WINS):
        on = i < n_on
        rect(alb, x - 60, y - 75, x + 60, y + 75, (255, 200, 120) if on else (14, 14, 20))
        line(alb, (x, y - 75), (x, y + 75), (40, 34, 44), 8); line(alb, (x - 60, y), (x + 60, y), (40, 34, 44), 8)
        if on: G.append((light(x, y, 150, 170, 1.4), (255, 190, 110), 0.5))
    return u8((lit(alb, 0.55, L) + glow(G)) * VIG)

def house(t, d, ev):
    k = t / d
    if ev == "lights_out":
        n = 5 - min(5, int(k * 6.2))
        fr = cached(("house", n), lambda: build_house(n)).copy()
        if n == 0: eyes(fr, 740, 1010, 30, 9, float(np.clip((k - 0.85) / 0.1, 0, 1)))
    else:
        fr = cached(("house", 5 if ev != "eyes" else 4), lambda: build_house(5 if ev != "eyes" else 4)).copy()
        if ev == "eyes": eyes(fr, 740, 1240, 30, 9, float(np.clip((k - 0.3) / 0.2, 0, 1)))
        if ev == "figure":
            a = float(np.clip((k - 0.2) / 0.3, 0, 1)); feet = (540, 1640); h = 520
            body = {"head": (540, feet[1] - h), "neck": (540, feet[1] - h * .86), "hip": (540, feet[1] - h * .45),
                    "le": (490, feet[1] - h * .6), "lh": (480, feet[1] - h * .3), "re": (590, feet[1] - h * .6), "rh": (600, feet[1] - h * .3),
                    "lf": (515, feet[1]), "rf": (565, feet[1])}
            ov = fr.copy(); stick(ov, body, 0.8, col=(24, 22, 28), outline=(8, 8, 10), head_r=40, th=16)
            fr[:] = cv2.addWeighted(fr, 1 - a, ov, a, 0); eyes(fr, 540, feet[1] - h + 4, 28, 8, a)
    return C.camera(fr, k, 0.08, 540, 1150)

# ---------------- mirror ----------------
def build_mirror(on):
    alb = vgrad((52, 56, 66), (36, 38, 46))
    for y in range(0, H, 90): line(alb, (0, y), (W, y), (44, 46, 54), 3)
    for x in range(0, W, 90): line(alb, (x, 0), (x, H), (44, 46, 54), 3)
    rect(alb, 180, 380, 900, 1240, (20, 20, 26)); rect(alb, 200, 400, 880, 1220, (40, 46, 60))
    rect(alb, 150, 1300, 930, 1380, (200, 200, 208)); rect(alb, 420, 1380, 660, 1700, (150, 150, 160))
    L = [(light(540, 300, 700, 600, 1.2), (255, 230, 190), 1.2 if on else 0.0)]
    G = [(light(540, 330, 200, 50, 1.4), (255, 240, 210), 0.8 if on else 0.0)]
    rect(alb, 380, 315, 700, 340, (230, 230, 220))
    return u8((lit(alb, 0.45 if on else 0.18, L) + glow(G)) * VIG)

def mirror(t, d, ev):
    k = t / d; on = not (ev == "flicker" and flick(t, 7, 0.4) < 1)
    fr = cached(("mirror", on), lambda: build_mirror(on)).copy()
    sway = 12 * math.sin(t * 1.6)
    tilt = 0 if ev != "smile" else 30 * float(np.clip((k - 0.35) / 0.3, 0, 1))
    refl = {"head": (540 + tilt, 760), "neck": (540, 870), "hip": (540, 1300), "le": (440, 1000), "lh": (420, 1200), "re": (640, 1000), "rh": (660, 1200)}
    ov = fr.copy(); stick(ov, refl, 1.0, col=(150, 156, 176), head_r=90, th=30)
    m = np.zeros(fr.shape[:2], bool); m[400:1220, 200:880] = True; fr[m] = cv2.addWeighted(fr, 0.25, ov, 0.75, 0)[m]
    if ev == "smile":
        a = float(np.clip((k - 0.35) / 0.25, 0, 1))
        eyes(fr, 540 + tilt, 745, 50, 12, a)
        if a > 0: cv2.ellipse(fr, (int(540 + tilt), 790), (40, 18), 0, 10, 170, (20, 20, 24), 6, cv2.LINE_AA)
    you = {"head": (540 + sway * 0.2, 1650), "neck": (540, 1800), "hip": (540, 2200), "le": (380, 1980), "re": (700, 1980)}
    stick(fr, you, 1.0, head_r=130, th=40, col=(140, 140, 156))
    return C.camera(fr, k, 0.08, 540, 820)

# ---------------- basement stairs ----------------
def build_stairs(on):
    alb = vgrad((30, 28, 34), (8, 8, 10)); vp = (540, 1160)
    for i in range(12):
        s0 = 1.0 - i * 0.075; s1 = s0 - 0.075
        y0 = vp[1] + 760 * s0; y1 = vp[1] + 760 * s1
        fill_poly(alb, [(vp[0] - 420 * s0, y0), (vp[0] + 420 * s0, y0), (vp[0] + 420 * s1, y1), (vp[0] - 420 * s1, y1)],
                  (70 - i * 4, 60 - i * 4, 54 - i * 4))
        line(alb, (vp[0] - 420 * s1, y1), (vp[0] + 420 * s1, y1), (24, 20, 18), 4)
    for sx in (-1, 1):
        xe = W if sx > 0 else 0
        fill_poly(alb, [(vp[0] + sx * 430, H), (vp[0] + sx * 140, vp[1] + 20), (vp[0] + sx * 140, 0), (xe, 0), (xe, H)], (36, 32, 36))
    rect(alb, vp[0] - 140, vp[1] - 40, vp[0] + 140, vp[1] + 30, (4, 4, 6))
    line(alb, (540, 0), (540, 330), (20, 20, 20), 4)
    L = [(cone((540, 350), 120, 960, 1900, 80), (255, 210, 150), 1.4 if on else 0.0), (light(540, 360, 400, 400, 1.3), (255, 210, 150), 0.8 if on else 0)]
    G = [(light(540, 352, 50, 50, 1.6), (255, 230, 180), 1.2 if on else 0.05)]
    img = lit(alb, 0.32 if on else 0.12, L) + glow(G)
    out = u8(img * VIG); cv2.circle(out, (540, 352), 18, rgb((255, 240, 200) if on else (60, 56, 50)), -1, cv2.LINE_AA)
    return out

def stairs(t, d, ev):
    k = t / d; on = not (ev == "flicker" and flick(t, 11, 0.4) < 1)
    fr = cached(("stairs", on), lambda: build_stairs(on)).copy()
    if ev in ("eyes", "figure"):
        a = float(np.clip((k - 0.25) / 0.25, 0, 1))
        y = 1150 if ev == "eyes" else 1150 + 300 * float(np.clip((k - 0.4) / 0.6, 0, 1))
        eyes(fr, 540, y, 34 + (y - 1150) * 0.05, 9 + (y - 1150) * 0.012, a)
    return C.camera(fr, k, 0.10 if ev == "none" else 0.18, 540, 1150)

SCENES = {"room": room, "door": door, "bedroom": bedroom, "house": house, "mirror": mirror, "stairs": stairs,
          "hallway": lambda t, d, ev: corridor("hallway", t, d, ev), "road": lambda t, d, ev: corridor("road", t, d, ev)}

def draw(seg, t, d):
    sc = seg.get("scene", "room"); ev = seg.get("event", "none")
    if sc == "phone": return phone(t, d, ev, seg)
    return SCENES.get(sc, room)(t, d, ev)

# ---------------- audio ----------------
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
SR = 44100
def load_mp3(p):
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", p, "-f", "s16le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768

def mix(path, total, segs, starts, durs, voices):
    import haudio as A
    n = int((total + 0.5) * SR); bed = np.zeros(n); fx = np.zeros(n); vo = np.zeros(n)
    A.add(bed, A.drone(total), 0); A.add(bed, A.piano(total - 2.5, 0.6), 0)
    for s, t0, d, v in zip(segs, starts, durs, voices):
        A.add(vo, v, t0 + 0.12); ev = s.get("event", "none"); sc = s.get("scene")
        if sc == "phone": A.add(fx, A.ding(), t0 + 0.55)
        if ev == "knock":
            for kt in (0.2, 0.45, 0.7, 1.3, 1.55): A.add(fx, A.knock(), t0 + kt)
        if ev == "lights_out":
            for i in range(5): A.add(fx, A.clunk(), t0 + d * (0.1 + 0.18 * i))
        if ev in ("eyes", "figure", "smile", "closet", "dark"): A.add(fx, A.heartbeat(max(1.0, d * 0.6)), t0 + d * 0.35)
        if ev in ("handle", "closet"): A.add(fx, A.creak(1.4), t0 + d * 0.25)
        if ev == "flicker": A.add(fx, A.buzz(d), t0)
    A.add(fx, A.riser(1.2), total - 2.4 - 1.2); A.add(fx, A.hit(), total - 2.4)
    import voicefirst as VF   # 26 Dec (owner): the voice clearly over music and effects
    m = VF.under(vo, bed * 0.8, SR, *VF.MUSIC) + VF.under(vo, fx, SR, *VF.FX, win=.15) + vo
    m = m[:int(total * SR)]; m = m / max(1e-6, np.abs(m).max()) * 0.89
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((m * 32767).astype(np.int16).tobytes())

# ---------------- main ----------------
END = 2.4
def main():
    story = json.load(open(sys.argv[1])); vdir = sys.argv[2]; out = sys.argv[3]
    segs = story["segments"]
    voices = [load_mp3(f"{vdir}/s{i}.mp3") for i in range(len(segs))]
    durs = [len(v) / SR + 0.35 for v in voices]
    starts = list(np.cumsum([0] + durs[:-1])); total = sum(durs) + END
    caps = [textimg(s["text"], 54, FB, maxw=900) for s in segs]
    labels = {i: textimg(s["label"], 40, FB, spacing=6) for i, s in enumerate(segs) if s.get("label")}
    title = textimg("NOBODY LEAVES", 96, FXB, spacing=10); fol = textimg("FOLLOW FOR MORE", 42, FB, (200, 200, 210), spacing=8)
    if "--still" in sys.argv:
        i = sys.argv.index("--still"); a, b = sys.argv[i + 1].split(":"); si = int(a)
        fr = draw(segs[si], float(b), durs[si]); paste(fr, caps[si], 540, CAP_Y.get(segs[si].get("scene"), 1640)); cv2.imwrite(sys.argv[i + 2], fr); return
    tmp = out + ".v.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-maxrate", "9M", "-bufsize", "18M", "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE)
    for fi in range(int(total * FPS)):
        tg = fi / FPS
        if tg >= total - END:
            fr = np.zeros((H, W, 3), np.uint8); te = tg - (total - END)
            paste(fr, title, 540, 900, float(np.clip(te / 0.15, 0, 1))); paste(fr, fol, 540, 1030, float(np.clip((te - 0.5) / 0.4, 0, 1)))
        else:
            si = int(np.searchsorted(starts, tg, side="right") - 1); s = segs[si]; t = tg - starts[si]; d = durs[si]
            fr = draw(s, t, d); C.grain(fr, fi)
            prev = segs[si - 1]["scene"] if si else None; nxt = segs[si + 1]["scene"] if si + 1 < len(segs) else "END"
            fade = 1.0
            if prev != s["scene"]: fade = min(fade, t / 0.2)
            if nxt != s["scene"] and nxt != "END": fade = min(fade, (d - t) / 0.2)
            if si == 0: fade = min(1.0, t / 0.3)
            if fade < 1: fr = (fr * max(0.0, fade)).astype(np.uint8)
            if si in labels: paste(fr, labels[si], 540, 210, float(np.clip(min((t - 0.2) / 0.3, (2.8 - t) / 0.3), 0, 1)))
            paste(fr, caps[si], 540, CAP_Y.get(s["scene"], 1640), float(np.clip(min((t - 0.05) / 0.12, (d - t) / 0.12), 0, 1)))
        p.stdin.write(fr.tobytes())
    p.stdin.close(); p.wait()
    mix(out + ".wav", total, segs, starts, durs, voices)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", tmp, "-i", out + ".wav", "-c:v", "copy", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "48000", "-c:a", "aac", "-b:a", "192k", "-shortest", out], check=True)
    os.remove(tmp); os.remove(out + ".wav"); print("done", out, round(total, 1))

if __name__ == "__main__":
    main()
