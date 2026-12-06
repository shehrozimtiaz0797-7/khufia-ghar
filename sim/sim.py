"""Flat 2D "simulation story" Short renderer (original art, all drawn in code).
Input: story.json (segments + events) and timing.json (per segment audio duration + word times).
Output: raw RGB frames piped to ffmpeg -> video.mp4 (silent); audio is mixed separately.
Usage: python sim.py story.json timing.json out.mp4 [--preview N]"""
import json, math, random, subprocess, sys, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OW, OH, FPS = 720, 1280, 30
WW, WH = 1600, 2844            # world units (wide shot shows all of it)
WS = 1.25                      # world image pixels per unit
SS = 2                         # supersampling when drawing the world

FONT_PATHS = ["fonts/Poppins-ExtraBold.ttf", "fonts/Poppins-Bold.ttf", "/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]
FONT = next(p for p in FONT_PATHS if os.path.exists(p))
_fc = {}
def font(sz):
    if sz not in _fc:
        _fc[sz] = ImageFont.truetype(FONT, sz)
    return _fc[sz]

# palette (flat, slightly muted like explainer cartoons)
C = dict(sky_top=(58, 74, 104), sky_bot=(112, 132, 160), night_top=(14, 18, 34), night_bot=(34, 42, 70),
         city=(78, 92, 118), dirt=(74, 58, 46), dirt2=(62, 48, 38), rock=(52, 44, 40), grass=(92, 150, 70),
         wall=(236, 222, 196), wall_dark=(200, 182, 150), roof=(150, 70, 52), floor=(120, 86, 60), room=(64, 70, 84),
         room2=(52, 58, 70), concrete=(150, 150, 150), win=(150, 200, 230), snow=(240, 246, 252), water=(60, 120, 190),
         pipe=(110, 170, 220), red=(220, 56, 56), yellow=(245, 196, 40), green=(70, 190, 110), orange=(240, 140, 40),
         purple=(160, 90, 220), wood=(150, 96, 52), dark=(30, 30, 36), white=(255, 255, 255))


def lerp(a, b, t):
    return a + (b - a) * t


def lerpc(a, b, t):
    return tuple(int(lerp(x, y, t)) for x, y in zip(a, b))


def ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


# ------------------------------------------------------------------ world (static per state)
class World:
    def __init__(self):
        self.k = WS * SS

    def P(self, x, y):
        return (x * self.k, y * self.k)

    def R(self, x0, y0, x1, y1):
        return [x0 * self.k, y0 * self.k, x1 * self.k, y1 * self.k]

    def draw(self, st):
        k = self.k
        im = Image.new("RGB", (int(WW * k), int(WH * k)), C["dirt"])
        d = ImageDraw.Draw(im)
        night = st.get("night", 0.0)
        # sky gradient
        top = lerpc(C["sky_top"], C["night_top"], night); bot = lerpc(C["sky_bot"], C["night_bot"], night)
        heat = max(st.get("heat", 0.0), st.get("fire", 0.0) * 0.8)
        if heat:
            top = lerpc(top, (200, 90, 40), heat); bot = lerpc(bot, (250, 170, 70), heat)
        ash = st.get("ash", 0.0)
        if ash:
            top = lerpc(top, (90, 88, 86), ash); bot = lerpc(bot, (140, 136, 130), ash)
        for i in range(0, 1100, 10):
            d.rectangle(self.R(0, i, WW, i + 10), fill=lerpc(top, bot, i / 1100))
        # city skyline far away
        rnd = random.Random(4)
        x = 0
        while x < WW:
            w = rnd.randint(50, 110); h = rnd.randint(120, 380)
            d.rectangle(self.R(x, 1060 - h, x + w - 6, 1060), fill=lerpc(C["city"], (30, 34, 50), night))
            for wy in range(1060 - h + 20, 1050, 34):
                for wx in range(x + 10, x + w - 16, 22):
                    if rnd.random() < (0.25 + 0.4 * night):
                        d.rectangle(self.R(wx, wy, wx + 8, wy + 12), fill=(255, 214, 120) if night > 0.3 else (190, 200, 220))
            x += w
        if night > 0.4:
            for i in range(60):
                sx, sy = rnd.randint(0, WW), rnd.randint(0, 600)
                d.ellipse(self.R(sx, sy, sx + 3, sy + 3), fill=(220, 220, 255))
        # ground layers
        d.rectangle(self.R(0, 1100, WW, WH), fill=C["dirt"])
        for i in range(260):
            sx, sy = rnd.randint(0, WW), rnd.randint(1160, WH)
            r = rnd.randint(4, 12)
            d.ellipse(self.R(sx, sy, sx + r, sy + r * 0.7), fill=C["dirt2"])
        d.rectangle(self.R(0, 2300, WW, WH), fill=C["rock"])
        d.rectangle(self.R(0, 2520, WW, WH), fill=C["water"] if st.get("well") else (46, 70, 96))
        for i in range(0, WW, 40):  # little water waves
            d.arc(self.R(i, 2510, i + 40, 2530), 0, 180, fill=(110, 170, 230), width=int(3 * k))
        snow = st.get("snow", 0.0)
        d.rectangle(self.R(0, 1092, WW, 1104), fill=C["grass"] if snow < 0.05 else C["snow"])
        # basement (concrete box)
        d.rectangle(self.R(330, 1110, 1270, 1580), fill=C["concrete"])
        d.rectangle(self.R(350, 1130, 1250, 1560), fill=C["room2"])
        d.rectangle(self.R(350, 1530, 1250, 1560), fill=(90, 90, 96))
        # house walls (cut-away)
        d.rectangle(self.R(420, 640, 1180, 1100), fill=C["wall_dark"])
        d.rectangle(self.R(440, 660, 1160, 1090), fill=C["room"])
        d.rectangle(self.R(440, 1070, 1160, 1100), fill=C["floor"])
        d.rectangle(self.R(440, 860, 1160, 880), fill=C["floor"])  # upper floor slab
        # roof
        d.polygon([self.P(380, 650), self.P(800, 380), self.P(1220, 650)], fill=C["roof"])
        d.polygon([self.P(440, 640), self.P(800, 420), self.P(1160, 640)], fill=lerpc(C["roof"], (0, 0, 0), 0.25))
        # windows (in the side walls)
        for wx in (420, 1160):
            d.rectangle(self.R(wx - 6, 930, wx + 26, 1030), fill=C["win"] if not st.get("insulation") else (120, 170, 210))
            if st.get("insulation"):
                for o in (4, 12, 20):
                    d.line(self.R(wx + o - 6, 930, wx + o - 6, 1030), fill=(60, 110, 160), width=int(2 * k))
        # stairs to basement
        for i in range(8):  # staircase down to the basement
            d.rectangle(self.R(1235 - i * 12, 1100 + i * 54, 1250, 1154 + i * 54), fill=C["wood"])
            d.line(self.R(1235 - i * 12, 1100 + i * 54, 1250, 1100 + i * 54), fill=(110, 66, 34), width=int(3 * k))
        # door (front, right side) as a gap in the wall
        d.rectangle(self.R(1160, 960, 1180, 1090), fill=(120, 72, 44))
        # ---- props by step
        if st.get("insulation"):
            for (x0, x1) in ((420, 440), (1160, 1180)):
                for yy in range(660, 1090, 16):
                    d.rectangle(self.R(x0, yy, x1, yy + 10), fill=C["yellow"])
            for yy in range(500, 640, 14):
                pass
            d.polygon([self.P(440, 640), self.P(800, 420), self.P(1160, 640), self.P(1130, 640), self.P(800, 440), self.P(470, 640)], fill=C["yellow"])
        if st.get("stove"):
            d.rectangle(self.R(400, 1410, 520, 1530), fill=C["dark"])
            d.rectangle(self.R(420, 1440, 500, 1500), fill=C["orange"])
            d.polygon([self.P(430, 1500), self.P(445, 1460), self.P(460, 1490), self.P(472, 1450), self.P(490, 1500)], fill=C["yellow"])
            d.rectangle(self.R(450, 640, 470, 1410), fill=(80, 80, 86))  # chimney pipe through the house
            d.rectangle(self.R(445, 470, 475, 640), fill=(80, 80, 86))
        if st.get("wood"):
            for row in range(9):
                for col in range(6):
                    cx, cy = 560 + col * 34 + (row % 2) * 17, 1520 - row * 32
                    d.ellipse(self.R(cx, cy - 15, cx + 32, cy + 15), fill=C["wood"], outline=(110, 66, 34), width=int(3 * k))
                    d.ellipse(self.R(cx + 10, cy - 5, cx + 22, cy + 5), fill=(196, 150, 96))
        if st.get("pipe_broken") is not None:
            # old water line from the street, frozen and cracked
            d.rectangle(self.R(1180, 1150, WW, 1170), fill=C["pipe"])
            if st.get("pipe_broken"):
                for cx in (1300, 1450):
                    d.line(self.R(cx - 14, 1140, cx + 14, 1180), fill=C["red"], width=int(6 * k))
                    d.line(self.R(cx + 14, 1140, cx - 14, 1180), fill=C["red"], width=int(6 * k))
        if st.get("well"):
            d.rectangle(self.R(780, 1560, 820, 2530), fill=C["pipe"])
            d.rectangle(self.R(760, 1490, 840, 1560), fill=(70, 110, 160))  # pump
            d.ellipse(self.R(785, 1505, 815, 1535), fill=C["white"])
            for yy in range(1580, 2500, 40):  # heating cable zig-zag
                d.line(self.R(776, yy, 824, yy + 20), fill=C["orange"], width=int(4 * k))
                d.line(self.R(824, yy + 20, 776, yy + 40), fill=C["orange"], width=int(4 * k))
        if st.get("food"):
            for sh in range(4):
                y = 1240 + sh * 70
                d.rectangle(self.R(860, y + 52, 1010, y + 58), fill=C["wood"])
                for c in range(7):
                    col = [C["red"], C["green"], C["yellow"], C["orange"], (90, 140, 220)][(sh * 7 + c) % 5]
                    d.rectangle(self.R(864 + c * 21, y + 22, 880 + c * 21, y + 52), fill=col)
                    d.rectangle(self.R(864 + c * 21, y + 32, 880 + c * 21, y + 38), fill=C["white"])
        if st.get("garden"):
            for i in range(3):
                x0 = 470 + i * 110
                d.rectangle(self.R(x0, 820, x0 + 90, 860), fill=C["wood"])
                for p in range(5):
                    px = x0 + 8 + p * 17
                    d.polygon([self.P(px, 820), self.P(px + 7, 790), self.P(px + 14, 820)], fill=C["green"])
                d.rectangle(self.R(x0 + 10, 690, x0 + 80, 700), fill=(60, 60, 70))
                d.polygon([self.P(x0 + 10, 700), self.P(x0 + 80, 700), self.P(x0 + 100, 790), self.P(x0 - 10, 790)], fill=(*C["purple"],))
        if st.get("battery"):
            for i in range(4):
                for j in range(3):
                    x0, y0 = 1030 + j * 48, 1250 + i * 70
                    if x0 > 1130:
                        continue
                    d.rectangle(self.R(x0, y0, x0 + 40, y0 + 60), fill=(40, 46, 52))
                    for b in range(3):
                        d.rectangle(self.R(x0 + 8, y0 + 10 + b * 15, x0 + 32, y0 + 20 + b * 15), fill=C["green"])
        if st.get("turbine_pole"):
            d.rectangle(self.R(792, 150, 808, 420), fill=(200, 200, 205))
        if st.get("fun"):
            # bookshelf + projector screen on the upper floor
            d.rectangle(self.R(800, 700, 1140, 850), fill=(245, 245, 245))
            d.rectangle(self.R(810, 710, 1130, 840), fill=(70, 110, 170))
            d.polygon([self.P(860, 830), self.P(940, 740), self.P(1000, 800), self.P(1060, 760), self.P(1120, 830)], fill=(90, 160, 90))
            d.ellipse(self.R(1060, 725, 1100, 765), fill=C["yellow"])
            for c in range(8):
                for r in range(2):
                    d.rectangle(self.R(1050 + c * 13, 960 + r * 50, 1060 + c * 13, 1000 + r * 50), fill=[C["red"], C["yellow"], C["green"], (90, 140, 220)][(c + r) % 4])
            d.rectangle(self.R(1040, 1002, 1158, 1008), fill=C["wood"]); d.rectangle(self.R(1040, 1052, 1158, 1058), fill=C["wood"])
        if st.get("boards"):  # planks over windows and door
            for wx in (420, 1160):
                for o in (940, 975, 1010):
                    d.rectangle(self.R(wx - 18, o, wx + 38, o + 16), fill=(170, 116, 64), outline=(110, 70, 34), width=int(2 * k))
            for o in (980, 1030):
                d.rectangle(self.R(1150, o, 1196, o + 14), fill=(170, 116, 64))
        if st.get("sandbags"):
            for side in ((250, 405), (1195, 1350)):
                for row in range(3):
                    for i in range(int((side[1] - side[0]) // 40)):
                        bx = side[0] + i * 40 + (row % 2) * 20
                        if bx + 40 > side[1] + 10:
                            continue
                        d.rounded_rectangle(self.R(bx, 1072 - row * 26, bx + 40, 1098 - row * 26), int(10 * k), fill=(196, 176, 120), outline=(140, 120, 70), width=int(2 * k))
        if st.get("fence"):
            for side in ((40, 300), (1300, 1560)):
                d.rectangle(self.R(side[0], 1000, side[1], 1010), fill=(90, 90, 96))
                d.rectangle(self.R(side[0], 1050, side[1], 1060), fill=(90, 90, 96))
                for fx in range(side[0], side[1] + 1, 26):
                    d.rectangle(self.R(fx, 970, fx + 8, 1100), fill=(70, 70, 76))
                    d.polygon([self.P(fx - 3, 972), self.P(fx + 4, 955), self.P(fx + 11, 972)], fill=(70, 70, 76))
        if st.get("tanks"):
            for i in range(3):
                x0 = 565 + i * 72
                d.rounded_rectangle(self.R(x0, 1330, x0 + 62, 1530), int(16 * k), fill=(60, 130, 210), outline=(30, 80, 150), width=int(3 * k))
                d.rectangle(self.R(x0 + 6, 1380, x0 + 56, 1388), fill=(30, 80, 150)); d.rectangle(self.R(x0 + 6, 1460, x0 + 56, 1468), fill=(30, 80, 150))
        if st.get("generator"):
            d.rounded_rectangle(self.R(580, 1420, 760, 1530), int(10 * k), fill=(240, 190, 30), outline=(150, 110, 10), width=int(3 * k))
            d.rectangle(self.R(600, 1440, 690, 1500), fill=(60, 60, 66))
            for gy in range(1446, 1496, 10):
                d.line(self.R(605, gy, 685, gy), fill=(120, 120, 126), width=int(2 * k))
            d.ellipse(self.R(705, 1450, 740, 1485), fill=(220, 50, 50))
            d.rectangle(self.R(740, 1135, 752, 1420), fill=(90, 90, 96))  # exhaust pipe up to the surface
            d.rectangle(self.R(735, 1060, 757, 1135), fill=(90, 90, 96))
        if st.get("solar"):
            for i in range(4):
                t0 = 0.12 + i * 0.2
                ax, ay = lerp(380, 800, t0), lerp(650, 380, t0)
                bx, by = lerp(380, 800, t0 + 0.17), lerp(650, 380, t0 + 0.17)
                d.polygon([self.P(ax, ay - 6), self.P(bx, by - 6), self.P(bx + 6, by - 34), self.P(ax + 6, ay - 34)], fill=(40, 70, 140), outline=(200, 210, 230))
        if st.get("antenna"):
            d.rectangle(self.R(1000, 300, 1008, 520), fill=(180, 180, 186))
            for yy in (320, 360, 400):
                d.line(self.R(975, yy, 1033, yy), fill=(180, 180, 186), width=int(4 * k))
            d.ellipse(self.R(996, 290, 1012, 306), fill=C["red"])
            d.rectangle(self.R(600, 1030, 680, 1070), fill=(60, 60, 66)); d.ellipse(self.R(610, 1038, 630, 1058), fill=(150, 150, 150))
        if st.get("cameras"):
            for (cx, cy, dr) in ((400, 700, -1), (1200, 700, 1), (400, 1150, -1), (1200, 1150, 1)):
                d.rectangle(self.R(cx - 12, cy, cx + 12, cy + 18), fill=(230, 230, 235))
                d.polygon([self.P(cx, cy + 4), self.P(cx + dr * 40, cy - 4), self.P(cx + dr * 40, cy + 22), self.P(cx, cy + 14)], fill=(230, 230, 235))
                d.ellipse(self.R(cx + dr * 36 - 4, cy + 5, cx + dr * 36 + 4, cy + 13), fill=C["red"])
        if st.get("first_aid"):
            d.rectangle(self.R(390, 1240, 520, 1380), fill=(245, 245, 245), outline=(180, 180, 180), width=int(3 * k))
            d.rectangle(self.R(440, 1270, 470, 1350), fill=C["red"]); d.rectangle(self.R(415, 1295, 495, 1325), fill=C["red"])
        if st.get("safe_door"):
            d.rounded_rectangle(self.R(1030, 1300, 1140, 1530), int(8 * k), fill=(120, 126, 136), outline=(70, 74, 84), width=int(5 * k))
            d.ellipse(self.R(1060, 1380, 1110, 1430), outline=(60, 60, 66), width=int(6 * k))
            for a in range(0, 360, 60):
                d.line(self.R(1085, 1405, 1085 + 25 * math.cos(math.radians(a)), 1405 + 25 * math.sin(math.radians(a))), fill=(60, 60, 66), width=int(4 * k))
        if st.get("ac"):
            for (x0, y0) in ((330, 700), (1190, 700)):
                d.rectangle(self.R(x0, y0, x0 + 80, y0 + 60), fill=(230, 232, 236), outline=(160, 160, 166), width=int(2 * k))
                d.ellipse(self.R(x0 + 12, y0 + 8, x0 + 56, y0 + 52), outline=(120, 120, 126), width=int(3 * k))
        flood = st.get("flood", 0.0)
        if flood > 0.01:
            fy = 1100 - flood * 260
            for (x0, x1) in ((0, 420), (1180, WW)):
                d.rectangle(self.R(x0, fy, x1, 1100), fill=(70, 130, 200))
                for wx in range(int(x0), int(x1), 50):
                    d.arc(self.R(wx, fy - 10, wx + 50, fy + 10), 0, 180, fill=(150, 200, 240), width=int(3 * k))
            if flood > 0.6 and not st.get("sandbags"):  # water got into the basement
                d.rectangle(self.R(350, 1560 - (flood - 0.6) * 300, 1250, 1560), fill=(70, 130, 200))
        # snow on the ground + roof
        if snow > 0.01:
            h = 10 + snow * 140
            d.rectangle(self.R(0, 1100 - h, 420, 1104), fill=C["snow"])
            d.rectangle(self.R(1180, 1100 - h, WW, 1104), fill=C["snow"])
            d.polygon([self.P(380, 650), self.P(800, 380), self.P(1220, 650), self.P(1220, 650 - snow * 30), self.P(800, 380 - snow * 30), self.P(380, 650 - snow * 30)], fill=C["snow"])
        return im.resize((int(WW * WS), int(WH * WS)), Image.LANCZOS)


PROPS = ["insulation", "stove", "wood", "pipe_broken", "well", "food", "garden", "battery", "turbine_pole", "fun", "boards", "sandbags",
         "fence", "tanks", "generator", "solar", "antenna", "cameras", "first_aid", "safe_door", "ac"]
MODS = ["snow", "night", "heat", "flood", "ash", "fire"]  # 0..1, drawn into the world
DYN = ["rain", "zombies", "ufo", "lightning", "swarm"]  # drawn per frame
WORLD_KEYS = PROPS + MODS


# ------------------------------------------------------------------ characters (sprites)
def person_sprite(shirt, skin=(240, 200, 160), hair=(60, 40, 30), h=150, old=False, child=False, blink=False):
    s = 4
    W, H = int(70 * s), int(h * s)
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    hr = 24 * s if not child else 20 * s
    cx = W // 2
    body_top = hr * 2
    legs = int(H * 0.28)
    d.rounded_rectangle([cx - 24 * s, body_top - 4 * s, cx + 24 * s, H - legs], 10 * s, fill=shirt)
    d.rectangle([cx - 18 * s, H - legs, cx - 4 * s, H - 4 * s], fill=(60, 66, 90))
    d.rectangle([cx + 4 * s, H - legs, cx + 18 * s, H - 4 * s], fill=(60, 66, 90))
    d.rectangle([cx - 20 * s, H - 8 * s, cx - 2 * s, H], fill=(30, 30, 30)); d.rectangle([cx + 2 * s, H - 8 * s, cx + 20 * s, H], fill=(30, 30, 30))
    d.ellipse([cx - hr, 0, cx + hr, hr * 2], fill=skin)
    if old:
        d.chord([cx - hr, -2 * s, cx + hr, hr * 1.2], 180, 360, fill=(220, 220, 220))
    else:
        d.chord([cx - hr, -4 * s, cx + hr, hr * 1.3], 180, 360, fill=hair)
    ey = hr * 1.05
    for ex in (-9 * s, 9 * s):
        if blink:
            d.line([cx + ex - 5 * s, ey, cx + ex + 5 * s, ey], fill=(20, 20, 20), width=3 * s)
        else:
            d.ellipse([cx + ex - 6 * s, ey - 6 * s, cx + ex + 6 * s, ey + 6 * s], fill=C["white"])
            d.ellipse([cx + ex - 3 * s, ey - 3 * s, cx + ex + 3 * s, ey + 3 * s], fill=(20, 20, 20))
    if old:
        d.ellipse([cx - 16 * s, ey - 8 * s, cx - 2 * s, ey + 8 * s], outline=(40, 40, 40), width=2 * s)
        d.ellipse([cx + 2 * s, ey - 8 * s, cx + 16 * s, ey + 8 * s], outline=(40, 40, 40), width=2 * s)
    d.arc([cx - 8 * s, ey + 4 * s, cx + 8 * s, ey + 14 * s], 20, 160, fill=(120, 50, 40), width=2 * s)
    return im


_zs = {}
def zombie_sprite(v):
    if v not in _zs:
        shirts = [(110, 90, 80), (80, 100, 120), (120, 110, 70)]
        im = person_sprite(shirts[v], skin=(140, 190, 120), hair=(50, 60, 40), h=150 + v * 6)
        d = ImageDraw.Draw(im)
        cx = im.width // 2
        d.rectangle([cx + 20 * 4, 70 * 4, cx + 60 * 4, 80 * 4], fill=(140, 190, 120)) if False else None
        # outstretched arms
        d.rounded_rectangle([cx - 4, 64 * 4, im.width - 2, 74 * 4], 12, fill=shirts[v])
        _zs[v] = im
    return _zs[v]


FAMILY = [  # x, y(feet) in world units, sprite args
    (560, 1070, dict(shirt=(240, 140, 50), h=160)),
    (650, 1070, dict(shirt=(60, 170, 160), hair=(120, 70, 40), h=150)),
    (735, 1070, dict(shirt=(70, 120, 200), h=105, child=True)),
    (820, 1070, dict(shirt=(110, 120, 80), h=150, old=True)),
]
_sprites = {}
def sprite(i, blink):
    key = (i, blink)
    if key not in _sprites:
        _sprites[key] = person_sprite(blink=blink, **FAMILY[i][2])
    return _sprites[key]


# ------------------------------------------------------------------ HUD + captions
def hud_box(d, x, y, w, h, label, value, col, txtcol=(255, 255, 255)):
    d.rounded_rectangle([x, y, x + w, y + h], 10, fill=(20, 20, 24), outline=col, width=3)
    d.text((x + 12, y + 8), label, font=font(15), fill=col)
    d.text((x + 12, y + 26), value, font=font(30), fill=txtcol)


def money(v):
    return "$" + f"{int(v):,}".replace(",", " ")


def caption(img, words, keys):
    d = ImageDraw.Draw(img)
    txt = " ".join(words).upper()
    f = font(54)
    # wrap into max 2 lines
    lines, cur = [], ""
    for w in words:
        t = (cur + " " + w.upper()).strip()
        if d.textlength(t, font=f) > OW - 80 and cur:
            lines.append(cur); cur = w.upper()
        else:
            cur = t
    lines.append(cur)
    y = 1010 - (len(lines) - 1) * 32
    for ln in lines:
        tw = d.textlength(ln, font=f)
        x = (OW - tw) / 2
        for w in ln.split(" "):
            col = keys.get(w.strip(".,!?:").lower(), (255, 255, 255))
            d.text((x + 3, y + 4), w, font=f, fill=(0, 0, 0))
            d.text((x, y), w, font=f, fill=col, stroke_width=3, stroke_fill=(0, 0, 0))
            x += d.textlength(w + " ", font=f)
        y += 64


# ------------------------------------------------------------------ timeline
CAMS = {"wide": (800, 1422, 1600), "house": (800, 900, 1000), "living": (760, 960, 760), "basement": (800, 1380, 900),
        "roof": (800, 520, 900), "well": (800, 1950, 1100), "pipe": (1250, 1150, 800), "garden": (650, 820, 700), "door": (1050, 1000, 700)}


def build(story, timing):
    segs = []
    t = 0.0
    for s, tm in zip(story["segments"], timing["segments"]):
        dur = tm["dur"] + s.get("pause", 0.25)
        segs.append(dict(seg=s, t0=t, t1=t + dur, words=tm["words"]))
        t += dur
    return segs, t


def render(story_path, timing_path, out, preview=None):
    story = json.load(open(story_path)); timing = json.load(open(timing_path))
    segs, total = build(story, timing)
    keys = {k.lower(): tuple(v) for k, v in story.get("keywords", {}).items()}
    world = World()
    # state timeline: apply events cumulatively at segment starts
    states, st = [], dict(days=story["days"], budget=story["budget"], snow=0.0, night=0.0, step=None, checked=[])
    spends = []
    for sg in segs:
        for ev in sg["seg"].get("events", []):
            ty = ev["type"]
            if ty == "set":
                st.update(ev["values"])
            elif ty == "spend":
                spends.append((sg["t0"] + 0.4, st["budget"], st["budget"] - ev["amount"], ev["amount"]))
                st["budget"] -= ev["amount"]
            elif ty == "days":
                st["days_from"] = st["days"]; st["days"] = ev["value"]
            elif ty == "step":
                if st.get("step") is not None:
                    st["checked"] = st["checked"] + [st["step"]]
                st["step"] = ev["n"]
        states.append(dict(st))
    world_cache = {}
    def wkey(s):
        return json.dumps({k: s.get(k) for k in WORLD_KEYS}, sort_keys=True)

    frames = int(total * FPS) + int(2.5 * FPS)
    ff = None
    if not preview:
        ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{OW}x{OH}", "-r", str(FPS), "-i", "-",
                               "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    flakes = [(random.random() * WW, random.random() * 1100, random.uniform(2, 5), random.uniform(30, 70)) for _ in range(220)]
    checklist = story["steps"]
    pick = None
    if preview:
        pick = set(int((sg["t0"] + sg["t1"]) / 2 * FPS) for sg in segs) | {frames - 10}
    cam_prev = CAMS["wide"]
    for fi in range(frames):
        if pick is not None and fi not in pick:
            continue
        t = fi / FPS
        si = max(0, min(len(segs) - 1, next((i for i, sg in enumerate(segs) if sg["t0"] <= t < sg["t1"]), len(segs) - 1)))
        sg = segs[si]; s = states[si]
        k = wkey(s)
        if k not in world_cache:
            world_cache[k] = world.draw(s)
        wimg = world_cache[k]
        # camera: ease from previous segment's camera
        c1 = CAMS[sg["seg"].get("cam", "wide")]
        c0 = CAMS[segs[si - 1]["seg"].get("cam", "wide")] if si > 0 else c1
        e = ease((t - sg["t0"]) / 0.7)
        cx, cy, cw = (lerp(a, b, e) for a, b in zip(c0, c1))
        cw *= 1 - 0.03 * ((t - sg["t0"]) / max(0.1, sg["t1"] - sg["t0"]))  # slow push-in
        cw = min(cw, WW, WH * OW / OH - 1)
        ch = cw * OH / OW
        x0, y0 = cx - cw / 2, cy - ch / 2
        x0 = max(0, min(WW - cw, x0)); y0 = max(0, min(WH - ch, y0))
        frame = wimg.resize((OW, OH), Image.BILINEAR, box=(x0 * WS, y0 * WS, (x0 + cw) * WS, (y0 + ch) * WS)).convert("RGBA")
        sc = OW / cw
        def W2S(wx, wy):
            return ((wx - x0) * sc, (wy - y0) * sc)

        def indoors(wx, wy):  # keep weather out of the cut-away house
            return 400 < wx < 1200 and wy > 400 + abs(wx - 800) * 0.64 - 40 and wy < 1110
        d = ImageDraw.Draw(frame)
        # turbine blades (dynamic)
        if s.get("turbine_pole"):
            hx, hy = W2S(800, 150)
            for b in range(3):
                a = t * 5 + b * 2 * math.pi / 3
                ex, ey = hx + math.cos(a) * 110 * sc, hy + math.sin(a) * 110 * sc
                d.line([hx, hy, ex, ey], fill=(235, 235, 240), width=max(2, int(12 * sc)))
            d.ellipse([hx - 10 * sc, hy - 10 * sc, hx + 10 * sc, hy + 10 * sc], fill=(150, 150, 160))
        # family
        if s.get("family"):
            for i, (fx, fy, _) in enumerate(FAMILY):
                blink = (int(t * 10) + i * 7) % 37 == 0
                sp = sprite(i, blink)
                bob = math.sin(t * 3 + i) * 1.5
                w = max(1, int(sp.width / 4 * sc)); h = max(1, int(sp.height / 4 * sc))
                px, py = W2S(fx, fy)
                frame.alpha_composite(sp.resize((w, h), Image.LANCZOS), (int(px - w / 2), int(py - h + bob)))
        # falling snow
        if s.get("snow", 0) > 0.01:
            dens = min(1.0, s["snow"] * 1.5)
            for j, (fx, fy, r, sp_) in enumerate(flakes):
                if j > len(flakes) * dens:
                    break
                wy = (fy + t * sp_) % 1100
                wx = (fx + math.sin(t + j) * 20) % WW
                if indoors(wx, wy):
                    continue
                px, py = W2S(wx, wy)
                if 0 <= px < OW and 0 <= py < OH:
                    rr = r * sc + 1
                    d.ellipse([px - rr, py - rr, px + rr, py + rr], fill=(250, 252, 255, 220))
        if s.get("rain"):
            rr = random.Random(int(t * 30))
            for j in range(int(140 * min(1, s["rain"]))):
                wx, wy = rr.random() * WW, rr.random() * 1100
                if indoors(wx, wy):
                    continue
                px, py = W2S(wx, wy)
                d.line([px, py, px - 6 * sc, py + 40 * sc], fill=(170, 200, 240, 180), width=max(1, int(3 * sc)))
        if s.get("zombies"):
            n = int(s["zombies"])
            for j in range(n):
                side = j % 2
                zx = (60 + (j // 2) * 70 + math.sin(t * 0.8 + j) * 15) if side == 0 else (1540 - (j // 2) * 70 - math.sin(t * 0.8 + j) * 15)
                sp = zombie_sprite(j % 3)
                w = max(1, int(sp.width / 4 * sc)); h = max(1, int(sp.height / 4 * sc))
                px, py = W2S(zx, 1100 - (s.get("flood", 0) * 0))
                frame.alpha_composite(sp.resize((w, h), Image.LANCZOS), (int(px - w / 2), int(py - h + math.sin(t * 4 + j) * 2)))
        if s.get("ufo"):
            ux, uy = W2S(800 + math.sin(t * 0.7) * 300, 170 + math.sin(t * 1.3) * 20)
            beam = Image.new("RGBA", (OW, OH), (0, 0, 0, 0)); bd = ImageDraw.Draw(beam)
            bd.polygon([(ux - 30 * sc, uy), (ux + 30 * sc, uy), (ux + 160 * sc, uy + 700 * sc), (ux - 160 * sc, uy + 700 * sc)], fill=(160, 255, 170, 60))
            frame.alpha_composite(beam)
            d.ellipse([ux - 120 * sc, uy - 25 * sc, ux + 120 * sc, uy + 25 * sc], fill=(150, 156, 170))
            d.ellipse([ux - 55 * sc, uy - 60 * sc, ux + 55 * sc, uy - 5 * sc], fill=(140, 220, 255))
            for j in range(5):
                lx = ux - 90 * sc + j * 45 * sc
                d.ellipse([lx - 7 * sc, uy - 4 * sc, lx + 7 * sc, uy + 10 * sc], fill=(255, 220, 80) if (int(t * 6) + j) % 2 else (255, 120, 80))
        if s.get("fire", 0) > 0.01:
            fr_ = s["fire"]
            for side in ((0, 400), (1200, WW)):
                for j in range(int((side[1] - side[0]) / 36)):
                    fx = side[0] + j * 36 + 18
                    hh = (60 + 120 * fr_) * (0.7 + 0.3 * math.sin(t * 9 + j * 1.7))
                    bx, by = W2S(fx, 1100)
                    d.polygon([(bx - 22 * sc, by), (bx, by - hh * sc), (bx + 22 * sc, by)], fill=(240, 120, 30))
                    d.polygon([(bx - 12 * sc, by), (bx, by - hh * 0.6 * sc), (bx + 12 * sc, by)], fill=(255, 210, 60))
        if s.get("swarm", 0) > 0.01:
            rr = random.Random(7)
            for j in range(int(400 * s["swarm"])):
                bx0, by0 = rr.random() * WW, rr.random() * 900
                wx = (bx0 + t * (60 + rr.random() * 60)) % WW
                wy = by0 + math.sin(t * 3 + j) * 25
                if indoors(wx, wy):
                    continue
                px, py = W2S(wx, wy)
                if 0 <= px < OW and 0 <= py < OH:
                    q = max(1.5, 4 * sc)
                    d.ellipse([px - q, py - q * 0.6, px + q, py + q * 0.6], fill=(30, 26, 20))
        if s.get("ash", 0) > 0.01:
            for j, (fx, fy, r, sp_) in enumerate(flakes[:int(len(flakes) * s["ash"])]):
                wy = (fy + t * sp_ * 0.6) % 1100
                ax_ = (fx + math.sin(t * 0.7 + j) * 30) % WW
                if indoors(ax_, wy):
                    continue
                px, py = W2S(ax_, wy)
                if 0 <= px < OW and 0 <= py < OH:
                    rr_ = r * sc + 1
                    d.ellipse([px - rr_, py - rr_, px + rr_, py + rr_], fill=(120, 116, 112, 200))
        if s.get("lightning") and (int(t * 10) % 37) in (0, 2):
            frame.alpha_composite(Image.new("RGBA", (OW, OH), (255, 255, 255, 120)))
        # vignette-ish bottom shade for captions
        shade = Image.new("RGBA", (OW, 360), (0, 0, 0, 0)); sd = ImageDraw.Draw(shade)
        for i in range(360):
            sd.line([0, i, OW, i], fill=(0, 0, 0, int(150 * i / 360)))
        frame.alpha_composite(shade, (0, OH - 360))
        # HUD: days + budget (animated numbers)
        days = s["days"]
        if "days_from" in s and t - sg["t0"] < 1.0:
            days = round(lerp(s["days_from"], s["days"], ease(t - sg["t0"])))
        budget = s["budget"]; pop = None
        for (ts, b0, b1, amt) in spends:
            if ts <= t < ts + 1.0:
                budget = lerp(b0, b1, ease((t - ts) / 0.8)); pop = (amt, t - ts)
            elif ts > t:
                budget = max(budget, b0) if False else budget
        hud_box(d, 22, 26, 150, 70, story.get("days_label", "UNTIL WINTER"), f"{days} DAYS", C["red"])
        hud_box(d, OW - 222, 26, 200, 70, "BUDGET", money(budget), C["yellow"])
        if pop:
            a = int(255 * (1 - pop[1]))
            d.text((OW - 200, 104 + pop[1] * 18), "-" + money(pop[0]), font=font(26), fill=(255, 70, 70, max(0, a)), stroke_width=2, stroke_fill=(0, 0, 0, max(0, a)))
        # step badge + checklist note
        if s.get("step") is not None and not (sg["seg"].get("overlay") or {}).get("type") == "choice":
            lab = f"STEP {s['step'] + 1}: {checklist[s['step']]}"
            tw = d.textlength(lab, font=font(20))
            d.rounded_rectangle([OW / 2 - tw / 2 - 14, 34, OW / 2 + tw / 2 + 14, 70], 8, fill=(250, 250, 250))
            d.text((OW / 2, 52), lab, font=font(20), fill=(200, 40, 40), anchor="mm")
        final = (sg["seg"].get("overlay") or {}).get("type") == "choice"
        if s.get("show_list") and not final:
            nx, ny = 26, 110
            d.rectangle([nx, ny, nx + 150, ny + 34 + 26 * len(checklist)], fill=(252, 246, 220))
            d.text((nx + 10, ny + 8), story.get("list_title", "THE PLAN"), font=font(16), fill=(200, 40, 40))
            for i, item in enumerate(checklist):
                yy = ny + 34 + i * 26
                done = i in s.get("checked", [])
                d.text((nx + 12, yy), f"{i + 1}. {item}", font=font(16), fill=(60, 60, 60) if not done else (150, 150, 150))
                if done:
                    d.line([nx + 10, yy + 11, nx + 140, yy + 11], fill=(200, 40, 40), width=3)
        # special overlays
        ov = sg["seg"].get("overlay")
        if ov and ov["type"] == "clock":
            d.rounded_rectangle([OW / 2 - 130, 300, OW / 2 + 130, 760], 34, fill=(16, 16, 20), outline=(70, 70, 80), width=6)
            d.text((OW / 2, 440), ov["text"], font=font(88), fill=(255, 255, 255), anchor="mm")
            d.text((OW / 2, 520), ov.get("sub", ""), font=font(22), fill=(160, 160, 170), anchor="mm")
        if ov and ov["type"] == "choice":
            for i, (lab, col) in enumerate(ov["options"]):
                bx = OW / 2 - 290 + i * 300
                d.rounded_rectangle([bx, 230, bx + 280, 320], 16, fill=tuple(col), outline=(255, 255, 255), width=4)
                fs_ = 40
                while fs_ > 18 and d.textlength(lab, font=font(fs_)) > 250:
                    fs_ -= 2
                d.text((bx + 140, 275), lab, font=font(fs_), fill=(255, 255, 255), anchor="mm", stroke_width=2, stroke_fill=(0, 0, 0))
            d.rounded_rectangle([OW / 2 - 110, 345, OW / 2 + 110, 385], 20, fill=(230, 30, 40))
            d.text((OW / 2, 365), "+ SUBSCRIBE", font=font(20), fill=(255, 255, 255), anchor="mm")
            if ov.get("next"):
                d.text((OW / 2, 415), ov["next"], font=font(20), fill=(255, 255, 255), anchor="mm", stroke_width=2, stroke_fill=(0, 0, 0))
        # captions: the word group around the current spoken word
        ws = sg["words"]
        if ws:
            lt = t - sg["t0"]
            cur = max(0, sum(1 for w in ws if w["t"] <= lt) - 1)
            g0 = (cur // 3) * 3
            group = [w["w"] for w in ws[g0:g0 + 3]]
            if lt < ws[-1]["t"] + ws[-1].get("d", 0.4) + 0.3:
                caption(frame, group, keys)
        rgb = frame.convert("RGB")
        if preview:
            os.makedirs(preview, exist_ok=True)
            rgb.save(f"{preview}/p{fi:05d}.jpg", quality=88)
        else:
            ff.stdin.write(rgb.tobytes())
    if ff:
        ff.stdin.close(); ff.wait()
    return total


if __name__ == "__main__":
    a = sys.argv[1:]
    pv = a[a.index("--preview") + 1] if "--preview" in a else None
    print("total", render(a[0], a[1], a[2] if len(a) > 2 else "video.mp4", pv))
