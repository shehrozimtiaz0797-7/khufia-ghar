"""'Protect Your Focus' - distractions pull you away from the goal; you flip the phone and go deep.
usage: python v3_focus.py out.mp4 [--still T out.png]"""
import math, os, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
import core as R
from core import W, H, FPS, rgb, vgrad, rect, line, fill_poly, light, cone, lit, glow, u8, paste, stick, FXB, FB, FSB
import epic
from v1_start import tx, fade

TOTAL = 32.0
FLOOR = 1560

def build_bg(lamp_k, room_k):
    alb = vgrad((36, 32, 56), (22, 20, 34), 0, FLOOR)
    alb[FLOOR:] = vgrad((40, 34, 40), (24, 20, 26), FLOOR, H)[FLOOR:]
    # window with city lights
    rect(alb, 90, 620, 400, 1000, (16, 14, 24)); rect(alb, 104, 634, 386, 986, (30, 34, 66))
    for i in range(26):
        x = 110 + (i * 53) % 270; y = 800 + (i * 37) % 180
        rect(alb, x, y, x + 8, y + 12, (200, 170, 90), 0.6)
    # desk + chair
    rect(alb, 420, 1300, 940, 1330, (100, 72, 52)); rect(alb, 440, 1330, 460, 1560, (60, 44, 34)); rect(alb, 900, 1330, 920, 1560, (60, 44, 34))
    rect(alb, 250, 1360, 400, 1380, (50, 44, 52)); rect(alb, 380, 1180, 398, 1380, (50, 44, 52)); rect(alb, 318, 1380, 332, 1560, (44, 38, 46))
    # laptop
    fill_poly(alb, [(540, 1296), (720, 1296), (735, 1304), (525, 1304)], (70, 72, 84))
    fill_poly(alb, [(560, 1296), (690, 1296), (720, 1150), (590, 1150)], (40, 42, 54))
    # lamp
    line(alb, (860, 1300), (860, 1160), (40, 40, 46), 10); line(alb, (860, 1160), (800, 1110), (40, 40, 46), 10)
    fill_poly(alb, [(760, 1100), (840, 1090), (830, 1140), (770, 1140)], (60, 60, 70))
    lamp = light(800, 1250, 560, 420, 1.3); scr = light(650, 1220, 260, 220, 1.4)
    win = light(245, 810, 260, 300, 1.2)
    L = [(win, (90, 110, 200), 0.5 * room_k), (lamp, (255, 200, 130), 0.6 + 1.2 * lamp_k), (scr, (130, 170, 255), 0.7)]
    img = lit(alb, 0.30 + 0.35 * room_k, L) + glow([(light(800, 1135, 80, 60, 1.5), (255, 220, 160), 0.5 + 0.8 * lamp_k),
                                                   (light(640, 1220, 90, 110, 1.6), (120, 160, 255), 0.35)])
    return u8(img * R.VIG)

BG = {}
def bg(a, b):
    key = (round(a * 5) / 5, round(b * 5) / 5)
    if key not in BG: BG[key] = build_bg(*key)
    return BG[key]

def sitter(t, look=0.0, typing=True):
    ty = 8 * math.sin(t * 22) if typing else 0
    hx = 380 - 60 * look
    return {"head": (hx + 20, 1080), "neck": (392 - 10 * look, 1125), "hip": (372, 1345),
            "le": (470, 1250 + ty * 0.3), "lh": (560, 1286 + ty), "re": (455, 1260 - ty * 0.3), "rh": (545, 1290 - ty),
            "lk": (500, 1350), "lf": (505, 1555), "rk": (490, 1356), "rf": (480, 1555)}

DIST = [("PHONE", 6.0, (230, 860)), ("JUST 5 MINUTES", 7.6, (770, 840)), ("WHAT IF I FAIL?", 9.2, (300, 760)), ("LATER", 10.8, (800, 1000))]

def bubble_img(s):
    f = ImageFont.truetype(FB, 36); w = int(f.getlength(s)) + 60
    im = Image.new("RGBA", (w + 40, 120), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((20, 20, w + 19, 99), 40, fill=(150, 40, 60, 235)); d.text((50, 38), s, font=f, fill=(255, 240, 240, 255))
    a = np.array(im).astype(np.float32) / 255
    return a
BUB = {}

def progress(t):
    if t < 6: return 0.22 * t / 6
    if t < 15: return max(0.08, 0.22 - 0.016 * (t - 6))
    if t < 17.5: return 0.08
    return min(1.0, 0.08 + 0.92 * ((t - 17.5) / 9.5) ** 1.3)

def bar(fr, p, glow_k):
    x0, x1, y0, y1 = 240, 840, 470, 510
    cv2.rectangle(fr, (x0 - 4, y0 - 4), (x1 + 4, y1 + 4), (20, 18, 24), -1, cv2.LINE_AA)
    cv2.rectangle(fr, (x0, y0), (x1, y1), rgb((50, 48, 60)), -1, cv2.LINE_AA)
    xe = int(x0 + (x1 - x0) * p)
    if xe > x0:
        col = (255, 200, 90) if p < 0.999 else (255, 240, 200)
        cv2.rectangle(fr, (x0, y0), (xe, y1), rgb(col), -1, cv2.LINE_AA)
        if glow_k > 0:
            g = np.zeros((H // 4, W // 4, 3), np.float32)
            cv2.rectangle(g, (x0 // 4, y0 // 4), (xe // 4, y1 // 4), tuple(float(c) / 255 * glow_k for c in rgb(col)), -1)
            g = cv2.resize(cv2.GaussianBlur(g, (0, 0), 6), (W, H)); fr[:] = cv2.add(fr, u8(g))
    paste(fr, tx("goal", "YOUR GOAL", 40), 540, 410, 1.0)
    paste(fr, tx(f"p{int(p * 100)}", f"{int(p * 100)}%", 40), 540, 570, 1.0)

def frame(t):
    lamp_k = float(np.clip((t - 17.0) / 1.0, 0, 1)); room_k = 1 - float(np.clip((t - 17.0) / 1.5, 0, 1)) * 0.8
    fr = bg(lamp_k, room_k).copy()
    # phone on desk (buzzing until flipped at 15.3)
    flipped = t >= 15.3
    buzz = 0 if flipped else (4 * math.sin(t * 90) if 6 <= t < 15.3 and int(t * 2) % 2 == 0 else 0)
    px, py = 820 + int(buzz), 1286
    if not flipped:
        cv2.rectangle(fr, (px - 34, py - 12), (px + 34, py + 4), rgb((20, 20, 26)), -1, cv2.LINE_AA)
        if t >= 6:
            cv2.rectangle(fr, (px - 28, py - 10), (px + 28, py), rgb((140, 190, 255)), -1, cv2.LINE_AA)
            g = light(px, py - 20, 160, 120, 1.6); fr[:] = cv2.add(fr, u8(np.dstack([g * 0.35, g * 0.25, g * 0.12])))
    else:
        cv2.rectangle(fr, (px - 34, py - 10), (px + 34, py + 4), rgb((14, 14, 18)), -1, cv2.LINE_AA)
    # distractions
    look = 0.0
    for i, (s, t0, (bx, by)) in enumerate(DIST):
        if t < t0: continue
        if s not in BUB: BUB[s] = bubble_img(s)
        pop = 16.4 + i * 0.25
        if t > pop + 0.25: continue
        a = float(np.clip((t - t0) / 0.4, 0, 1))
        if t > pop: a = 1 - (t - pop) / 0.25
        dx = 18 * math.sin(t * 1.7 + i); dy = 14 * math.cos(t * 1.3 + i)
        paste(fr, BUB[s], bx + dx, by + dy, a)
        if t0 < t < t0 + 1.4: look = max(look, 1 - abs(t - t0 - 0.7) / 0.7)
    typing = not (6 <= t < 15.3) or (int(t * 1.3) % 3 == 0)
    if 14.6 <= t < 15.4: look = 0.0
    stick(fr, sitter(t, look, typing), 0.85, head_r=34, th=14)
    bar(fr, progress(t), 1.0 if t > 17.5 else 0.0)
    paste(fr, tx("dw", "DEEP WORK", 44), 540, 680, fade(t, 18.0, 26.5))
    paste(fr, tx("no", "NO.", 60, FXB, 6), 560, 680, fade(t, 15.2, 16.9, 0.15))
    paste(fr, tx("you", "YOU"), 400, 1000, fade(t, 0.6, 5.0))
    # camera
    if t < 17: z = 1.0 + 0.06 * t / 17
    else: z = 1.06 + 0.08 * float(np.clip((t - 17) / 10, 0, 1))
    if 15.3 <= t < 15.5: z += 0.02 * math.sin((t - 15.3) * 60)
    cx, cy = 560, 1000
    M = np.float32([[z, 0, W / 2 - cx * z], [0, z, H / 2 - cy * z]])
    fr = cv2.warpAffine(fr, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    if 27.0 <= t < 27.5:                                  # 100% flash
        a = 1 - (t - 27.0) / 0.5; fr = cv2.addWeighted(fr, 1 - 0.6 * a, np.full_like(fr, 255), 0.6 * a, 0)
    if t > 28.0:
        a = float(np.clip((t - 28.0) / 0.6, 0, 1)); fr = (fr * (1 - 0.65 * a)).astype(np.uint8)
        paste(fr, tx("e1", "PROTECT", 84, FXB, 6), 540, 880, a)
        paste(fr, tx("e2", "YOUR FOCUS.", 84, FXB, 6), 540, 990, float(np.clip((t - 28.5) / 0.5, 0, 1)))
    if t < 0.6: fr = (fr * (t / 0.6)).astype(np.uint8)
    return fr

def music(out):
    epic.write_style(out, "trap", total=TOTAL, brk=(12.0, 16.6), drop=17.0, end=28.0, semis=0, bpm=140, seed=31, build_from=5.0)

def main():
    out = sys.argv[1]
    if "--still" in sys.argv:
        i = sys.argv.index("--still"); cv2.imwrite(sys.argv[i + 2], frame(float(sys.argv[i + 1]))); return
    tmp = out + ".v.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS),
                          "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-maxrate", "9M", "-bufsize", "18M", "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE)
    for fi in range(int(TOTAL * FPS)):
        fr = frame(fi / FPS); R.grain(fr, fi); p.stdin.write(fr.tobytes())
    p.stdin.close(); p.wait()
    music(out + ".wav")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", tmp, "-i", out + ".wav", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", out], check=True)
    os.remove(tmp); os.remove(out + ".wav"); print("done")

if __name__ == "__main__":
    main()
