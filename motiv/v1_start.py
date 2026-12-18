"""Simply-Animated-like test: 'Start Before You're Ready' (original idea). Music only + concept labels.
usage: python motivate.py out.mp4 [--still T out.png]"""
import math, os, subprocess, sys, wave
import numpy as np, cv2
import core as R
from core import W, H, FPS, rgb, vgrad, rect, line, fill_poly, light, cone, lit, glow, u8, VIG, textimg, paste, stick, FB, FXB
import epic

TOTAL = 34.0
FLOOR = 1560
NST = 18
def step_top(k): return FLOOR - (k + 1) * 52
def step_x(k): return 400 + k * 30 + 15

def build_bg(top_light):
    alb = vgrad((34, 30, 54), (22, 20, 34), 0, FLOOR)
    alb[FLOOR:] = vgrad((40, 34, 40), (26, 22, 28), FLOOR, H)[FLOOR:]
    for k in range(NST):                                     # stairs block
        x0 = 400 + k * 30; y = step_top(k)
        rect(alb, x0, y, W, y + 52, (62, 60, 78)); rect(alb, x0, y, W, y + 7, (104, 102, 124))
    rect(alb, 400 + NST * 30, step_top(NST - 1) - 1, W, step_top(NST - 1) + 7, (120, 118, 140))
    # couch
    rect(alb, 70, 1400, 370, 1560, (92, 52, 46)); rect(alb, 60, 1330, 380, 1420, (110, 62, 54))
    rect(alb, 40, 1380, 95, 1560, (84, 46, 40)); rect(alb, 345, 1380, 400, 1560, (84, 46, 40))
    # calendar on wall
    rect(alb, 150, 860, 300, 1030, (210, 206, 200)); rect(alb, 150, 860, 300, 900, (150, 46, 46))
    lamp_top = light(960, 420, 520, 520, 1.3)
    couch = light(220, 1430, 360, 260, 1.4)
    L = [(couch, (120, 150, 255), 0.7), (light(540, 1000, 1100, 1300, 1.6), (90, 90, 150), 0.25)]
    G = []
    if top_light > 0:
        L.append((lamp_top, (255, 230, 180), 1.6 * top_light))
        G += [(light(960, 420, 200, 200, 1.4), (255, 240, 210), 1.1 * top_light), (lamp_top, (255, 220, 170), 0.25 * top_light)]
    img = lit(alb, 0.72, L) + glow(G)
    return u8(img * R.VIG)

def standing(x, yf, h=310, walk=None, lean=0.0, arms_up=0.0):
    hip = (x + lean * 20, yf - h * 0.47); neck = (x + lean * 45, yf - h * 0.80); head = (x + lean * 55, yf - h * 0.92)
    sw = math.sin(walk) if walk is not None else 0.0
    lf = (x - 40 * sw, yf); rf = (x + 40 * sw, yf)
    lk = ((hip[0] + lf[0]) / 2 + 12, (hip[1] + yf) / 2 - (8 if sw > 0 else 0))
    rk = ((hip[0] + rf[0]) / 2 + 12, (hip[1] + yf) / 2 - (8 if sw < 0 else 0))
    le = (neck[0] - 30 + 25 * sw, neck[1] + 70 - 40 * arms_up); re = (neck[0] + 30 - 25 * sw, neck[1] + 70 - 40 * arms_up)
    lh = (le[0] - 5 + 20 * sw, le[1] + 70 - 160 * arms_up); rh = (re[0] + 5 - 20 * sw, re[1] + 70 - 160 * arms_up)
    return {"head": head, "neck": neck, "hip": hip, "lk": lk, "lf": lf, "rk": rk, "rf": rf, "le": le, "lh": lh, "re": re, "rh": rh}

def sitting(look_up=0.0):
    return {"head": (220 + 6 * look_up, 1266 - 14 * look_up), "neck": (220, 1306), "hip": (220, 1430), "le": (172, 1366), "lh": (186, 1426),
            "re": (268, 1366), "rh": (254, 1426), "lk": (150, 1448), "lf": (165, 1556), "rk": (290, 1448), "rf": (275, 1556)}

def lerp_pose(a, b, k): return {j: (a[j][0] * (1 - k) + b[j][0] * k, a[j][1] * (1 - k) + b[j][1] * k) for j in a}

def climb_pose(p):
    """p = float step position (-1 = floor before stairs). back foot on step k, other foot swings k-1 -> k+1."""
    k = math.floor(p); f = p - k
    def foot(i): return (step_x(i), step_top(i)) if i >= 0 else (step_x(i) - 30 * (-i), FLOOR)
    a, b0, b1 = foot(k), foot(k - 1), foot(k + 1)
    sw = (b0[0] * (1 - f) + b1[0] * f, b0[1] * (1 - f) + b1[1] * f - 30 * math.sin(math.pi * f))
    x = (a[0] + sw[0]) / 2; yf = min(a[1], sw[1]) + 10
    P = standing(x, yf + 12, walk=f * math.pi * 2, lean=0.35)
    hip = P["hip"]
    feet = (a, sw) if k % 2 == 0 else (sw, a)
    P["lf"], P["rf"] = feet
    for kn, ft in (("lk", feet[0]), ("rk", feet[1])):
        P[kn] = ((hip[0] + ft[0]) / 2 + 22, (hip[1] + ft[1]) / 2 - 10)
    return P

def climber_p(t):   # 'HIM' climbs steadily from 5.5 to 16 s
    if t < 3.5: return None
    if t < 5.6: return ("walk", -60 + (t - 3.5) / 2.1 * 480)
    return ("climb", min(NST - 1, -1 + (t - 5.6) / 10.4 * NST))

def you_state(t):
    if t < 20.8: return ("sit", min(1, max(0, (t - 18.5) / 1.2)))
    if t < 22.0: return ("rise", (t - 20.8) / 1.2)
    if t < 23.4: return ("walk", 220 + (t - 22.0) / 1.4 * 200)
    return ("climb", -1 + (t - 23.4) / 8.0 * 8.5)

BG = {}
def bg(top):
    q = round(top * 10) / 10
    if q not in BG: BG[q] = build_bg(q)
    return BG[q]

TX = {}
def tx(key, s, size=40, font=FB, spacing=6):
    if key not in TX: TX[key] = textimg(s, size, font, spacing=spacing)
    return TX[key]

def fade(t, a, b, r=0.35): return float(np.clip(min((t - a) / r, (b - t) / r), 0, 1))

def frame(t):
    top = 0.25 + 0.75 * np.clip((t - 13.5) / 3.0, 0, 1)
    fr = bg(top).copy()
    # TV flicker on couch while sitting
    if t < 21:
        fl = 0.5 + 0.5 * math.sin(t * 9.3) * math.sin(t * 3.1)
        fr = cv2.add(fr, (np.array(rgb((10, 14, 30))) * fl).astype(np.uint8))
    # calendar
    day = 1 if t < 5.6 else min(365, int(1 + (t - 5.6) / 10.4 * 364))
    d = tx(f"d{day}", f"DAY {day}", 36, FXB, 2)
    paste(fr, d, 225, 965, 1.0)
    # HIM
    c = climber_p(t)
    if c:
        P = standing(c[1], FLOOR, walk=t * 7) if c[0] == "walk" else climb_pose(c[1])
        if c[0] == "climb" and c[1] >= NST - 1.01:
            P = standing(step_x(NST - 1) + 45, step_top(NST - 1), arms_up=np.clip((t - 16.3) / 0.6, 0, 1))
        stick(fr, P, 0.85, col=(214, 214, 226), head_r=30, th=13)
    # YOU
    s = you_state(t)
    if s[0] == "sit": P = sitting(s[1])
    elif s[0] == "rise": P = lerp_pose(sitting(1), standing(230, FLOOR), s[1])
    elif s[0] == "walk": P = standing(s[1], FLOOR, walk=t * 6)
    else: P = climb_pose(max(-1, s[1]))
    stick(fr, P, 0.85, head_r=30, th=13)
    # labels (concept words near things, like the reference style)
    hx, hy = P["head"]
    paste(fr, tx("you", "YOU"), hx, hy - 70, fade(t, 0.6, 5.0) + fade(t, 21.5, 30.5))
    paste(fr, tx("comfort", "COMFORT"), 220, 1480, fade(t, 1.2, 7.0) if s[0] == "sit" else 0)
    if c:
        Q = standing(c[1], FLOOR) if c[0] == "walk" else climb_pose(min(c[1], NST - 1))
        paste(fr, tx("him", "DISCIPLINE"), Q["head"][0], Q["head"][1] - 70, fade(t, 4.0, 12.5))
    paste(fr, tx("year", "1 YEAR LATER", 46), 540, 220, fade(t, 16.3, 19.8))
    paste(fr, tx("wait", "STILL WAITING FOR MOTIVATION", 40), 540, 300, fade(t, 18.0, 21.6))
    paste(fr, tx("day1", "DAY 1", 40), 540, 220, fade(t, 23.4, 29.0))
    # camera: slow push, then follow you up the stairs
    if t < 22: z, cy, cx = 1.0 + 0.04 * t / 22, 1000, 540
    else:
        k = np.clip((t - 22) / 9, 0, 1); k = k * k * (3 - 2 * k)
        z, cx, cy = 1.04 + 0.30 * k, 540 + 120 * k, 1000 - 250 * k
    M = np.float32([[z, 0, W / 2 - cx * z], [0, z, H / 2 - cy * z]])
    fr = cv2.warpAffine(fr, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    # end card
    if t > 30.6:
        a = np.clip((t - 30.6) / 0.6, 0, 1)
        fr = (fr * (1 - 0.65 * a)).astype(np.uint8)
        paste(fr, tx("end1", "START BEFORE", 78, R.FXB, 6), 540, 880, a)
        paste(fr, tx("end2", "YOU'RE READY.", 78, R.FXB, 6), 540, 980, np.clip((t - 31.1) / 0.5, 0, 1))
    if t < 0.6: fr = (fr * (t / 0.6)).astype(np.uint8)
    return fr

def music(out):
    epic.write(out, total=TOTAL, brk=(16.3, 21.0), drop=23.4, end=30.6, semis=0, bpm=100, seed=11)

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
