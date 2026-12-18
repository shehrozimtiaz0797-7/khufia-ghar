"""Nobody Leaves - cinematic stickman style test (dark, lit scenes, glow, grain).
usage: python render.py voice|music out.mp4 [--still SCENE:T out.png]"""
import math, os, subprocess, sys, wave
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
HERE = os.path.dirname(os.path.abspath(__file__))
FB = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
FSB = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"
FXB = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"
rng = np.random.default_rng(7)

# ---------------- helpers ----------------
def rgb(c): return (c[2], c[1], c[0])            # to BGR

def canvas(c):
    a = np.zeros((H, W, 3), np.float32); a[:] = np.array(rgb(c), np.float32) / 255; return a

def vgrad(top, bot, y0=0, y1=H):
    a = np.zeros((H, W, 3), np.float32)
    t = np.clip((np.arange(H) - y0) / max(1, y1 - y0), 0, 1)[:, None, None]
    a[:] = (np.array(rgb(top)) * (1 - t) + np.array(rgb(bot)) * t) / 255
    return a

def fill_poly(img, pts, c, alpha=1.0):
    m = np.zeros((H, W), np.uint8); cv2.fillPoly(m, [np.int32(pts)], 255, cv2.LINE_AA)
    m = (m.astype(np.float32) / 255 * alpha)[..., None]
    img[:] = img * (1 - m) + np.array(rgb(c), np.float32) / 255 * m

def rect(img, x0, y0, x1, y1, c, alpha=1.0): fill_poly(img, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], c, alpha)

def line(img, p, q, c, th, alpha=1.0):
    m = np.zeros((H, W), np.uint8); cv2.line(m, (int(p[0]), int(p[1])), (int(q[0]), int(q[1])), 255, th, cv2.LINE_AA)
    m = (m.astype(np.float32) / 255 * alpha)[..., None]
    img[:] = img * (1 - m) + np.array(rgb(c), np.float32) / 255 * m

def light(cx, cy, rx, ry=None, power=1.6):
    """radial light field 0..1 (computed at quarter size)."""
    ry = ry or rx; h, w = H // 4, W // 4
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.sqrt(((x * 4 - cx) / rx) ** 2 + ((y * 4 - cy) / ry) ** 2)
    f = np.clip(1 - d, 0, 1) ** power
    return cv2.resize(f, (W, H), interpolation=cv2.INTER_LINEAR)

def cone(top, x0b, x1b, yb, softness=60):
    m = np.zeros((H // 4, W // 4), np.float32)
    cv2.fillPoly(m, [np.int32(np.array([top, (x0b, yb), (x1b, yb)]) / 4)], 1.0, cv2.LINE_AA)
    m = cv2.GaussianBlur(m, (0, 0), softness / 4)
    ys = np.linspace(0, 1, H // 4)[:, None]
    fall = np.clip(1 - (ys * H - top[1]) / max(1, yb - top[1]) * 0.75, 0.15, 1)
    return cv2.resize(m * fall, (W, H))

def lit(albedo, ambient, lights):
    """lights: list of (field, color rgb 0..255, strength). returns float img."""
    L = np.ones((H, W, 3), np.float32) * ambient
    for f, c, s in lights: L += f[..., None] * (np.array(rgb(c), np.float32) / 255) * s
    return albedo * L

def glow(fields):
    """additive glow (bloom-like) from fields list -> float."""
    g = np.zeros((H, W, 3), np.float32)
    for f, c, s in fields: g += f[..., None] * (np.array(rgb(c), np.float32) / 255) * s
    return g

def u8(f): return np.clip(f * 255, 0, 255).astype(np.uint8)

def vignette(strength=0.75):
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.sqrt(((x - W / 2) / (W * 0.62)) ** 2 + ((y - H / 2) / (H * 0.58)) ** 2)
    v = np.clip(1 - strength * np.clip(d - 0.35, 0, 1) ** 1.4, 0, 1)
    return v[..., None]
VIG = vignette()

def textimg(s, size, font=FB, fill=(240, 240, 245), spacing=0, shadow=True, maxw=960):
    f = ImageFont.truetype(font, size)
    words, lines, cur = s.split(), [], ""
    for wd in words:
        tst = (cur + " " + wd).strip()
        if f.getlength(tst) + spacing * len(tst) > maxw and cur: lines.append(cur); cur = wd
        else: cur = tst
    lines.append(cur)
    lh = int(size * 1.25); tw = int(max(f.getlength(l) + spacing * len(l) for l in lines)) + 40
    im = Image.new("RGBA", (tw, lh * len(lines) + 30), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for i, l in enumerate(lines):
        lw = f.getlength(l) + spacing * len(l); x = (tw - lw) / 2; y = 10 + i * lh
        for ch in l:
            if shadow: d.text((x + 3, y + 4), ch, font=f, fill=(0, 0, 0, 170))
            d.text((x, y), ch, font=f, fill=fill + (255,)); x += f.getlength(ch) + spacing
    a = np.array(im).astype(np.float32) / 255
    if shadow:
        sh = cv2.GaussianBlur(a[..., 3], (0, 0), 6) * 0.55; a[..., 3] = np.maximum(a[..., 3], sh)
    return a

def paste(fr, ti, cx, cy, alpha=1.0):
    """fr uint8 BGR; ti float RGBA (rgb order)."""
    h, w = ti.shape[:2]; x0, y0 = int(cx - w / 2), int(cy - h / 2)
    xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
    if xa >= xb or ya >= yb: return
    t = ti[ya - y0:yb - y0, xa - x0:xb - x0]; a = t[..., 3:4] * alpha
    reg = fr[ya:yb, xa:xb].astype(np.float32)
    fr[ya:yb, xa:xb] = (reg * (1 - a) + t[..., 2::-1] * 255 * a).astype(np.uint8)

# ---------------- stickman ----------------
WHITE = (236, 236, 242)
def stick(fr, P, scale=1.0, col=WHITE, outline=(10, 10, 14), head_r=36, th=15, eyes=None):
    """P: dict of joints (screen px). draws on uint8 BGR frame in place."""
    t = max(2, int(th * scale)); hr = int(head_r * scale); o = max(2, int(5 * scale))
    segs = [("neck", "hip"), ("neck", "le"), ("le", "lh"), ("neck", "re"), ("re", "rh"),
            ("hip", "lk"), ("lk", "lf"), ("hip", "rk"), ("rk", "rf")]
    ip = lambda k: (int(P[k][0]), int(P[k][1]))
    for a, b in segs:
        if a in P and b in P: cv2.line(fr, ip(a), ip(b), rgb(outline), t + 2 * o, cv2.LINE_AA)
    cv2.circle(fr, ip("head"), hr + o, rgb(outline), -1, cv2.LINE_AA)
    for a, b in segs:
        if a in P and b in P: cv2.line(fr, ip(a), ip(b), rgb(col), t, cv2.LINE_AA)
    cv2.circle(fr, ip("head"), hr, rgb(col), -1, cv2.LINE_AA)

def pose(base, dx=0, dy=0, s=1.0):
    return {k: (dx + v[0] * s, dy + v[1] * s) for k, v in base.items()}

# ---------------- scenes ----------------
class Scene:
    def __init__(s, dur, label=None, cap=None): s.dur, s.label, s.cap = dur, label, cap

# ---- S1 classroom wide ----
def build_class():
    alb = vgrad((44, 38, 64), (30, 26, 44), 0, 1100)
    # floor
    fl = vgrad((46, 34, 30), (60, 44, 36), 1100, H); alb[1100:] = fl[1100:]
    vp = (540, 640)
    for i in range(-9, 10):
        xb = 540 + i * 170; line(alb, (540 + i * 40, 1100), (540 + (xb - 540) * 2.2, H), (36, 26, 22), 4, 0.8)
    for y in (1180, 1290, 1430, 1620, 1880): line(alb, (0, y), (W, y), (38, 28, 24), 3, 0.5)
    rect(alb, 0, 1090, W, 1106, (24, 20, 30))
    # window left
    rect(alb, 80, 360, 370, 780, (18, 16, 28)); rect(alb, 96, 376, 354, 764, (52, 70, 118))
    line(alb, (225, 376), (225, 764), (18, 16, 28), 12); line(alb, (96, 570), (354, 570), (18, 16, 28), 12)
    # board + clock
    rect(alb, 440, 420, 990, 740, (20, 22, 26)); rect(alb, 455, 435, 975, 725, (34, 48, 44))
    rect(alb, 440, 740, 990, 756, (60, 48, 40))
    cv2.circle(alb, (715, 300), 70, (0.06, 0.06, 0.08), -1, cv2.LINE_AA)
    cv2.circle(alb, (715, 300), 60, (0.86, 0.85, 0.82), -1, cv2.LINE_AA)
    for k in range(12):
        a = k / 12 * 2 * math.pi
        cv2.line(alb, (int(715 + 50 * math.sin(a)), int(300 - 50 * math.cos(a))),
                 (int(715 + 56 * math.sin(a)), int(300 - 56 * math.cos(a))), (0.1, 0.1, 0.12), 4, cv2.LINE_AA)
    cv2.line(alb, (715, 300), (715 + 26, 300 + 15), (0.08, 0.08, 0.1), 7, cv2.LINE_AA)   # hour 4
    cv2.line(alb, (715, 300), (715, 300 - 44), (0.08, 0.08, 0.1), 5, cv2.LINE_AA)       # minute 12
    # bookshelf right
    rect(alb, 1000, 600, 1080, 1090, (34, 26, 30))
    for y in (700, 820, 940):
        rect(alb, 1000, y, 1080, y + 10, (24, 18, 20))
        for j in range(5): rect(alb, 1005 + j * 15, y - 70 + (j % 2) * 15, 1016 + j * 15, y, [(90, 40, 40), (40, 60, 90), (70, 70, 40)][j % 3])
    # empty desks (back rows)
    for (cx, cy, s) in [(250, 1150, .6), (540, 1150, .6), (830, 1150, .6), (130, 1280, .8), (950, 1280, .8)]:
        rect(alb, cx - 120 * s, cy, cx + 120 * s, cy + 22 * s, (70, 52, 40))
        line(alb, (cx - 100 * s, cy + 20 * s), (cx - 100 * s, cy + 110 * s), (40, 30, 26), int(10 * s))
        line(alb, (cx + 100 * s, cy + 20 * s), (cx + 100 * s, cy + 110 * s), (40, 30, 26), int(10 * s))
        rect(alb, cx - 60 * s, cy - 90 * s, cx + 60 * s, cy - 70 * s, (50, 38, 32))  # chair back
    # main desk
    rect(alb, 300, 1440, 800, 1480, (96, 70, 50)); rect(alb, 310, 1480, 790, 1500, (60, 44, 34))
    line(alb, (340, 1490), (340, 1760), (50, 38, 30), 16); line(alb, (760, 1490), (760, 1760), (50, 38, 30), 16)
    # lamp
    line(alb, (380, 1440), (380, 1330), (40, 40, 46), 10); line(alb, (380, 1330), (440, 1290), (40, 40, 46), 10)
    fill_poly(alb, [(420, 1270), (500, 1300), (470, 1340), (410, 1300)], (60, 60, 70))
    # lighting
    moon = cone((225, 560), 120, 520, 1500, 90)
    lamp = light(470, 1380, 520, 380, 1.4)
    win = light(225, 570, 220, 260, 1.2)
    on = lit(alb, 0.42, [(moon, (90, 120, 200), 0.6), (win, (100, 130, 210), 0.9), (lamp, (255, 180, 110), 1.6)])
    on += glow([(light(462, 1318, 70, 70, 2.0), (255, 210, 150), 0.9), (win, (90, 120, 200), 0.12)])
    off = lit(alb, 0.32, [(moon, (90, 120, 200), 0.6), (win, (100, 130, 210), 0.9)]) + glow([(win, (90, 120, 200), 0.12)])
    m = np.zeros((H, W), np.uint8)
    cv2.rectangle(m, (300, 1436), (800, 1500), 255, -1)
    cv2.line(m, (380, 1440), (380, 1330), 255, 12); cv2.line(m, (380, 1330), (440, 1290), 255, 12)
    cv2.fillPoly(m, [np.int32([(420, 1270), (500, 1300), (470, 1340), (410, 1300)])], 255)
    return u8(on * VIG), u8(off * VIG), m > 0

SIT = {"head": (540, 1250), "neck": (540, 1296), "hip": (540, 1440), "le": (470, 1390), "lh": (470, 1440),
       "re": (610, 1390), "rh": (610, 1440), "lk": (470, 1530), "lf": (465, 1700), "rk": (610, 1530), "rf": (615, 1700)}

# ---- S2 phone close ----
def build_phone():
    alb = vgrad((26, 24, 40), (14, 12, 22))
    # far bokeh of classroom window
    rect(alb, 60, 200, 300, 560, (50, 64, 104), 0.5)
    base = lit(alb, 0.9, [])
    g = glow([(light(540, 900, 560, 640, 1.3), (110, 150, 230), 0.55), (light(160, 380, 260, 300, 1.6), (90, 120, 200), 0.25)])
    return u8((base + g) * VIG)

def draw_phone(fr, t, nb):
    face = (170, 186, 222)
    P = {"head": (540, 470), "neck": (540, 610), "hip": (540, 1300), "le": (250, 1250), "lh": (350, 1150),
         "re": (830, 1250), "rh": (730, 1150)}
    stick(fr, P, 1.0, col=face, head_r=135, th=36)
    x0, y0, x1, y1 = 350, 740, 730, 1380
    cv2.rectangle(fr, (x0 - 12, y0 - 12), (x1 + 12, y1 + 12), (8, 8, 8), -1, cv2.LINE_AA)
    cv2.rectangle(fr, (x0, y0), (x1, y1), rgb((22, 26, 36)), -1, cv2.LINE_AA)
    for hx in (350, 730): cv2.circle(fr, (hx, 1150), 40, rgb(face), -1, cv2.LINE_AA); cv2.circle(fr, (hx, 1150), 40, (10, 10, 14), 5, cv2.LINE_AA)
    paste(fr, T["maya"], 540, 815)
    if nb >= 1: paste(fr, T["b1"], 540, 930)
    if nb >= 2: paste(fr, T["b2"], 540, 1040)

def bubble(text, col=(64, 70, 86)):
    f = ImageFont.truetype(FSB, 28); w = int(f.getlength(text)) + 48
    im = Image.new("RGBA", (w, 84), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w - 1, 70), 30, fill=col + (255,)); d.text((24, 18), text, font=f, fill=(240, 240, 245, 255))
    return np.array(im).astype(np.float32) / 255

# ---- S3 door ----
def build_door():
    alb = vgrad((40, 36, 56), (26, 22, 34))
    rect(alb, 0, 1760, W, H, (40, 32, 30))
    rect(alb, 280, 420, 800, 1780, (22, 16, 14))                   # frame
    rect(alb, 300, 440, 780, 1770, (82, 56, 40))                   # door
    for (a, b) in [(340, 960), (340, 1360)]: rect(alb, a, b, 740, b + 360, (70, 48, 34))
    rect(alb, 455, 560, 625, 880, (16, 12, 12)); rect(alb, 470, 575, 610, 865, (22, 30, 46))   # window
    cv2.circle(alb, (735, 1180), 20, (0.55, 0.55, 0.6), -1, cv2.LINE_AA)
    under = light(540, 1772, 300, 26, 1.2)
    win = light(540, 720, 120, 190, 1.2)
    on = lit(alb, 0.42, [(under, (255, 220, 170), 1.2), (win, (120, 150, 210), 0.6), (light(540, 1500, 900, 600, 1.5), (90, 100, 150), 0.35)])
    on += glow([(under, (255, 220, 160), 0.8), (win, (110, 140, 200), 0.18)])
    return u8(on * VIG)

def eyes(fr, cx, cy, sep, r, a=1.0, col=(235, 240, 255)):
    if a <= 0: return
    ov = fr.copy()
    for dx in (-sep / 2, sep / 2):
        cv2.ellipse(ov, (int(cx + dx), int(cy)), (int(r * 1.25), int(r)), 0, 0, 360, rgb(col), -1, cv2.LINE_AA)
    g = cv2.GaussianBlur(cv2.resize(ov.astype(np.float32) - fr.astype(np.float32), (W // 4, H // 4)), (0, 0), 3)
    g = cv2.resize(np.clip(g, 0, 255), (W, H))
    out = cv2.addWeighted(fr, 1 - a, ov, a, 0); out = cv2.add(out, (g * 0.9 * a).astype(np.uint8))
    fr[:] = out

# ---- S4 hallway (through window) ----
VP = (540, 860)
ZS = [0.18, 0.28, 0.42, 0.62, 0.92]          # light scales far -> near
def P(X, Y, s): return (VP[0] + X * s, VP[1] + Y * s)
def build_hall(n_on):
    alb = vgrad((30, 28, 40), (24, 22, 30))
    s0, s1 = 0.08, 1.6
    fill_poly(alb, [P(-520, 820, s0), P(520, 820, s0), P(520, 820, s1), P(-520, 820, s1)], (54, 48, 52))    # floor
    fill_poly(alb, [P(-520, -620, s0), P(520, -620, s0), P(520, -620, s1), P(-520, -620, s1)], (26, 24, 32)) # ceiling
    for sx in (-1, 1):
        fill_poly(alb, [P(520 * sx, -620, s0), P(520 * sx, 820, s0), P(520 * sx, 820, s1), P(520 * sx, -620, s1)], (40, 40, 58))
        for k in range(26):                                           # lockers
            s = 0.1 * 1.13 ** k
            if s > 1.6: break
            line(alb, P(520 * sx, -200, s), P(520 * sx, 760, s), (28, 28, 42), max(2, int(6 * s)))
        fill_poly(alb, [P(520 * sx, -200, s0), P(520 * sx, -200, s1), P(520 * sx, -230, s1), P(520 * sx, -230, s0)], (24, 24, 36))
    rect(alb, VP[0] - 44, VP[1] - 52, VP[0] + 44, VP[1] + 66, (14, 12, 16))     # far door (exit)
    for k in range(14):                                                 # floor tiles
        s = 0.1 * 1.2 ** k
        if s > 1.6: break
        line(alb, P(-520, 820, s), P(520, 820, s), (44, 40, 44), max(1, int(4 * s)), 0.7)
    lights, gl = [], []
    for i, s in enumerate(ZS):
        fx = P(0, -620, s)
        rect(alb, fx[0] - 120 * s, fx[1], fx[0] + 120 * s, fx[1] + 18 * s, (70, 70, 80))
        if i < 5 - n_on: continue                                       # far lights go out first
        pool = light(VP[0], P(0, 820, s)[1], 560 * s, 170 * s, 1.0)
        cn = cone((fx[0], fx[1]), fx[0] - 470 * s, fx[0] + 470 * s, P(0, 820, s)[1], 40 * s + 10)
        lights += [(pool, (255, 236, 200), 1.6), (cn, (255, 236, 200), 0.55)]
        gl += [(light(fx[0], fx[1] + 10 * s, 260 * s, 60 * s, 1.5), (255, 240, 210), 1.0), (cn, (255, 236, 200), 0.10)]
    img = lit(alb, 0.30, lights) + glow(gl)
    return u8(img)

def frame_overlay():
    """POV through the door's small window: dark wood frame around an opening."""
    m = np.zeros((H, W, 4), np.float32)
    m[..., :3] = np.array(rgb((34, 24, 20))) / 255
    m[..., 3] = 1
    m[250:1560, 150:930, 3] = 0
    cv2.rectangle(m, (150, 250), (930, 1560), (0.05, 0.04, 0.04, 1), 26, cv2.LINE_AA)
    # glass reflection streaks
    gl = np.zeros((H, W), np.float32)
    cv2.line(gl, (260, 1500), (700, 300), 1, 60, cv2.LINE_AA); cv2.line(gl, (420, 1520), (860, 330), 1, 18, cv2.LINE_AA)
    gl = cv2.GaussianBlur(gl, (0, 0), 14) * 0.06; gl[m[..., 3] > 0] = 0
    return m, gl

# ---------------- build all ----------------
def build(mode):
    global T
    vlen = [3.96, 3.48, 2.78, 4.73, 3.17, 3.24]
    S = [("class", 0.5 + vlen[0] + 0.7), ("phone", vlen[1] + 1.5), ("door", vlen[2] + 2.0),
         ("hall", vlen[3] + vlen[4] + 1.9), ("last", vlen[5] + 2.8), ("title", 2.6)]
    T = {"maya": textimg("Maya", 34, FSB, (170, 180, 200), shadow=False),
         "b1": bubble("DO NOT open the door."), "b2": bubble("that's not me knocking.", (150, 40, 50)),
         "title": textimg("NOBODY LEAVES", 96, FXB, spacing=10), "p2": textimg("PART 2  →", 44, FB, (200, 200, 210), spacing=8)}
    labels = {"class": "4:00 PM  ·  DETENTION", "phone": None, "door": "KNOCK.  KNOCK.", "hall": "THE LIGHTS ARE GOING OUT",
              "last": "THE LAST LIGHT"}
    caps = ["Detention ended an hour ago. Nobody came to let you out.",
            "Then your best friend texts you. Do not open the door.",
            "Someone knocks. In her voice.",
            "Through the little window, you watch the hallway lights go out. One by one.",
            "And every time one goes dark, it gets closer.",
            "Now the only light left in the whole school, is yours."]
    for k, v in labels.items():
        if v: T["L_" + k] = textimg(v, 42, FB, spacing=7)
    for i, c in enumerate(caps): T[f"C{i}"] = textimg(c, 54, FB, maxw=900)
    return S, vlen, caps

CL_ON = CL_OFF = DESK = PH = DOOR = None; HALL = {}; OVL = None
def prep():
    global CL_ON, CL_OFF, DESK, PH, DOOR, OVL
    CL_ON, CL_OFF, DESK = build_class(); PH = build_phone(); DOOR = build_door()
    for n in range(6): HALL[n] = build_hall(n)
    OVL = frame_overlay()

def camera(fr, k, zoom=0.05, cx=540, cy=960):
    s = 1 + zoom * k
    M = np.float32([[s, 0, cx * (1 - s)], [0, s, cy * (1 - s)]])
    return cv2.warpAffine(fr, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)

GRAIN = [np.clip(cv2.resize(rng.normal(0, 9, (H // 2, W // 2)).astype(np.float32), (W, H)), -40, 40) for _ in range(6)]
def grain(fr, i):
    g = GRAIN[i % 6]
    fr[:] = np.clip(fr.astype(np.int16) + g[..., None].astype(np.int16), 0, 255).astype(np.uint8)

def flick(t, seed):  # 0..1 flicker
    r = np.random.default_rng(int(t * 30) + seed * 1000).random()
    return 1.0 if r > 0.25 else 0.25

def render_scene(name, t, d, mode, ev):
    k = t / d
    if name == "class":
        P_ = pose(SIT); P_["head"] = (540, 1250 + 4 * math.sin(t * 1.3))
        fr = CL_ON.copy()
        stick(fr, P_); fr[DESK] = CL_ON[DESK]; fr = camera(fr, k, 0.07, 540, 1350)
    elif name == "phone":
        fr = PH.copy(); nb = 1 if t > 0.5 else 0
        if t > d - 1.9: nb = 2
        draw_phone(fr, t, nb); fr = camera(fr, k, 0.05, 540, 1100)
    elif name == "door":
        fr = DOOR.copy()
        sh = 0
        for kt in ev["knocks"]:
            if 0 <= t - kt < 0.12: sh = 6 * math.sin((t - kt) * 160)
        if sh: fr = np.roll(fr, int(sh), axis=1)
        ea = np.clip((t - (d - 2.2)) / 0.4, 0, 1)
        eyes(fr, 540, 700, 52, 13, ea)
        # you, from behind (bottom-left)
        P_ = {"head": (190, 1560), "neck": (190, 1700), "hip": (190, 2100), "le": (60, 1880), "re": (320, 1880)}
        stick(fr, P_, 1.0, head_r=120, th=38, col=(150, 150, 168))
        fr = camera(fr, k, 0.08, 540, 760)
    elif name == "hall":
        tl = ev["offs"]; n = 5 - sum(1 for x in tl if t >= x)
        fr = HALL[n].copy()
        # flicker the next light to go out
        if n > 0 and any(0 < x - t < 0.6 for x in tl) and flick(t, n) < 1: fr = cv2.addWeighted(fr, 0.6, HALL[n - 1], 0.4, 0)
        if n < 5:
            s = (ZS[4 - n] * 0.98 if n > 0 else 0.5)                                  # stands where the last light died
            feet = P(0, 820, s)
            h = 1500 * s; cx = feet[0] + 60 * s
            body = {"head": (cx, feet[1] - h), "neck": (cx, feet[1] - h * 0.86), "hip": (cx, feet[1] - h * 0.45),
                    "le": (cx - 110 * s, feet[1] - h * 0.6), "lh": (cx - 130 * s, feet[1] - h * 0.32),
                    "re": (cx + 110 * s, feet[1] - h * 0.6), "rh": (cx + 130 * s, feet[1] - h * 0.32),
                    "lk": (cx - 50 * s, feet[1] - h * 0.22), "lf": (cx - 60 * s, feet[1]), "rk": (cx + 50 * s, feet[1] - h * 0.22), "rf": (cx + 60 * s, feet[1])}
            stick(fr, body, s * 1.4, col=(34, 32, 40), outline=(14, 12, 18), head_r=60, th=20)
            eyes(fr, cx, feet[1] - h + 6 * s, 44 * s, 11 * s + 2, 1.0)
        fr = camera(fr, k, 0.10, 540, 860)
        m, gl = OVL
        a = m[..., 3:4]; fr = (fr.astype(np.float32) * (1 - a) + m[..., :3] * 255 * a).astype(np.uint8)
        fr = cv2.add(fr, u8(np.repeat(gl[..., None], 3, 2)))
    elif name == "last":
        dead = t > d - 1.3
        f = 1.0 if t < d - 3.0 else (0.0 if dead else flick(t, 9))
        fr = cv2.addWeighted(CL_ON, f, CL_OFF, 1 - f, 0) if f < 1 else CL_ON.copy()
        if dead: fr = (fr * 0.25).astype(np.uint8)
        P_ = pose(SIT); P_["head"] = (548, 1246)
        base = fr.copy(); stick(fr, P_, col=WHITE if not dead else (60, 60, 70)); fr[DESK] = base[DESK]
        ea = np.clip((t - (d - 2.6)) / 0.6, 0, 1)
        eyes(fr, 820, 1010, 46, 11, ea)
        fr = camera(fr, k, 0.16, 560, 1260)
    else:  # title
        fr = np.zeros((H, W, 3), np.uint8)
        a = np.clip(t / 0.15, 0, 1); paste(fr, T["title"], 540, 900, a)
        paste(fr, T["p2"], 540, 1030, np.clip((t - 0.6) / 0.4, 0, 1))
    return fr

def main():
    mode, out = sys.argv[1], sys.argv[2]
    S, vlen, caps = build(mode); prep()
    starts = np.cumsum([0] + [d for _, d in S])
    total = starts[-1]
    # events
    door_i = [n for n, _ in S].index("door"); hall_i = [n for n, _ in S].index("hall")
    ev = {"knocks": [0.35, 0.65, 0.95, 1.6, 1.9], "offs": [0.6, 1.9, 3.3, 5.4, 6.9]}
    voice_at = [0.5, starts[1] + 0.3, starts[2] + 0.35, starts[3] + 0.2, starts[3] + 0.2 + vlen[3] + 0.3, starts[4] + 0.3]
    still = None
    if "--still" in sys.argv:
        i = sys.argv.index("--still"); sc, tt = sys.argv[i + 1].split(":"); still = (int(sc), float(tt), sys.argv[i + 2])
    if still:
        fr = render_scene(S[still[0]][0], still[1], S[still[0]][1], mode, ev); cv2.imwrite(still[2], fr); return
    tmp = out + ".video.mp4"
    if os.path.exists(tmp): nfr = 0
    else: nfr = int(total * FPS)
    p = None if nfr == 0 else subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS),
                          "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE)
    for fi in range(nfr):
        tg = fi / FPS; si = int(np.searchsorted(starts, tg, side="right") - 1); si = min(si, len(S) - 1)
        name, d = S[si]; t = tg - starts[si]
        fr = render_scene(name, t, d, mode, ev)
        if name != "title": grain(fr, fi)
        # dips between scenes
        fade = min(1, t / 0.25, (d - t) / 0.25) if name not in ("title",) else 1
        if name == "last" and t > d - 0.3: fade = 1      # hard cut to title
        if fade < 1: fr = (fr * max(0, fade)).astype(np.uint8)
        # text
        if name != "title":
            if mode == "music":
                key = "L_" + name
                if key in T: paste(fr, T[key], 540, 210, np.clip(min((t - 0.3) / 0.4, (d - 0.3 - t) / 0.3), 0, 1))
            else:
                if name == "class": paste(fr, T["L_class"], 540, 210, np.clip(min((t - 0.3) / 0.4, (d - 0.3 - t) / 0.3), 0, 1))
                for ci in range(6):
                    a0 = voice_at[ci]; a1 = a0 + vlen[ci] - 0.25
                    if a0 - 0.05 <= tg <= a1 + 0.15:
                        paste(fr, T[f"C{ci}"], 540, 880 if name in ("class", "last") else 1700, np.clip(min((tg - a0 + 0.05) / 0.15, (a1 + 0.15 - tg) / 0.15), 0, 1))
        p.stdin.write(fr.tobytes())
        if fi % 150 == 0: print(f"{fi}/{nfr}", flush=True)
    if p: p.stdin.close(); p.wait()
    # audio
    import audio
    wav = out + ".wav"
    audio.mix(wav, total, mode, starts, S, ev, voice_at, vlen, os.path.join(HERE, "voice"))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", tmp, "-i", wav, "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", out], check=True)
    os.remove(tmp); os.remove(wav); print("done", out, total)

if __name__ == "__main__":
    main()
