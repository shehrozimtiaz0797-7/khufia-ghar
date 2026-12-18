"""'One Plank A Day' - the shortcut jumps and falls, you build the bridge one plank a day.
usage: python v2_bridge.py out.mp4 [--still T out.png]"""
import math, os, subprocess, sys
import numpy as np, cv2
import core as R
from core import W, H, FPS, rgb, vgrad, rect, line, fill_poly, light, lit, glow, u8, paste, stick, FXB
import epic
from v1_start import standing, tx, fade

TOTAL = 32.0
TOP = 1250                      # cliff top
LX1, RX0 = 390, 730             # left cliff edge, right cliff edge
NP = 9; PW = (RX0 - LX1) / NP    # planks

def build_bg(glow_k):
    alb = vgrad((30, 28, 52), (14, 12, 24))
    # far mountains
    fill_poly(alb, [(0, 1050), (180, 860), (330, 980), (520, 820), (720, 990), (900, 880), (1080, 1000), (1080, 1300), (0, 1300)], (38, 36, 62))
    # cliffs
    fill_poly(alb, [(0, TOP), (LX1, TOP), (LX1 - 20, 1500), (LX1 - 70, H), (0, H)], (58, 52, 66))
    fill_poly(alb, [(RX0, TOP), (W, TOP), (W, H), (RX0 + 60, H), (RX0 + 20, 1520)], (58, 52, 66))
    rect(alb, 0, TOP, LX1, TOP + 10, (96, 90, 108)); rect(alb, RX0, TOP, W, TOP + 10, (96, 90, 108))
    # flag on the right cliff
    line(alb, (860, TOP), (860, TOP - 230), (200, 196, 210), 8)
    fill_poly(alb, [(864, TOP - 230), (940, TOP - 205), (864, TOP - 180)], (230, 170, 60))
    dream = light(860, TOP - 150, 420, 420, 1.3)
    fog = light(555, 1900, 700, 380, 1.2)
    img = lit(alb, 0.7, [(dream, (255, 220, 150), 0.9 + 0.9 * glow_k), (fog, (90, 110, 180), 0.5)])
    img += glow([(light(890, TOP - 200, 170, 170, 1.4), (255, 225, 160), 0.5 + 0.7 * glow_k), (fog, (80, 100, 170), 0.10)])
    return u8(img * R.VIG)

BG = {}
def bg(k):
    q = round(k * 10) / 10
    if q not in BG: BG[q] = build_bg(q)
    return BG[q]

def plank_time(i): return 10.4 + i * 1.45          # plank i lands at this time

def you_x(t):
    edge = LX1 - 40
    if t < 10.0: return 170, False
    if t < 10.6: return 170 + (edge - 170) * (t - 10.0) / 0.6, True
    for i in range(NP):
        a = plank_time(i) + 0.1
        if t < a: return edge + i * PW, False
        if t < a + 0.7: return edge + i * PW + PW * (t - a) / 0.7, True
    end = edge + NP * PW
    if t < 24.0: return end, False
    if t < 26.0: return end + (810 - end) * (t - 24.0) / 2.0, True
    return 810, False

def frame(t):
    gk = float(np.clip((t - 23.5) / 3.0, 0, 1))
    fr = bg(gk).copy()
    # planks
    for i in range(NP):
        tp = plank_time(i)
        if t < tp - 0.35: continue
        k = float(np.clip((t - (tp - 0.35)) / 0.35, 0, 1))
        x0 = LX1 + i * PW; y = TOP - 60 * (1 - k)
        cv2.rectangle(fr, (int(x0 + 2), int(y)), (int(x0 + PW - 2), int(y + 18)), rgb((150, 110, 70)), -1, cv2.LINE_AA)
        cv2.rectangle(fr, (int(x0 + 2), int(y)), (int(x0 + PW - 2), int(y + 18)), rgb((70, 48, 30)), 3, cv2.LINE_AA)
    # SHORTCUT: runs, jumps, falls
    if t < 9.5:
        if t < 4.2: P = standing(280, TOP, h=270)
        elif t < 5.4: P = standing(280 + (t - 4.2) / 1.2 * 90, TOP, h=270, walk=t * 12, lean=0.4)
        else:
            u = t - 5.4; x = 370 + 230 * u; y = TOP - 260 * u + 520 * u * u
            P = standing(x, y, h=270, walk=t * 10, lean=0.2, arms_up=float(np.clip(u, 0, 1)))
        stick(fr, P, 0.8, col=(150, 150, 166), head_r=30, th=13)
        hx, hy = P["head"]
        paste(fr, tx("shortcut", "SHORTCUT"), hx, hy - 66, fade(t, 3.0, 6.6))
    # YOU
    x, walking = you_x(t)
    nxt = next((plank_time(i) for i in range(NP) if plank_time(i) > t), None)
    crouch = nxt is not None and t > 10.4 - 0.6 and nxt - 0.55 < t < nxt
    P = standing(x, TOP, h=230 if crouch else 270, walk=(t * 8 if walking else None), lean=0.6 if crouch else 0.1,
                 arms_up=float(np.clip((t - 26.2) / 0.6, 0, 1)))
    stick(fr, P, 0.8, head_r=30, th=13)
    hx, hy = P["head"]
    paste(fr, tx("you", "YOU"), hx, hy - 66, fade(t, 0.6, 4.5) + fade(t, 10.5, 14.0))
    paste(fr, tx("dream", "DREAM", 44), 850, TOP - 300, fade(t, 1.0, 9.0) + fade(t, 23.8, 27.0))
    paste(fr, tx("q", "THE FAST WAY?", 46), 540, 640, fade(t, 3.6, 8.6))
    paste(fr, tx("plank", "ONE PLANK A DAY", 46), 540, 640, fade(t, 10.2, 22.8))
    if 10.4 <= t < 24:
        day = 1 + int((t - 10.4) / (NP * 1.45) * 99)
        paste(fr, tx(f"d{day}", f"DAY {day}", 40), 540, 720, 1.0)
    # camera
    k = float(np.clip((t - 10) / 14, 0, 1)); k = k * k * (3 - 2 * k)
    z = 1.14 + 0.04 * min(t, 10) / 10 + 0.10 * k; cx = 540 + 30 * k; cy = 1120
    M = np.float32([[z, 0, W / 2 - cx * z], [0, z, H / 2 - cy * z]])
    fr = cv2.warpAffine(fr, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    if t > 27.4:
        a = float(np.clip((t - 27.4) / 0.6, 0, 1)); fr = (fr * (1 - 0.65 * a)).astype(np.uint8)
        paste(fr, tx("e1", "SMALL STEPS.", 80, FXB, 6), 540, 880, a)
        paste(fr, tx("e2", "EVERY DAY.", 80, FXB, 6), 540, 985, float(np.clip((t - 27.9) / 0.5, 0, 1)))
    if t < 0.6: fr = (fr * (t / 0.6)).astype(np.uint8)
    return fr

def music(out):
    epic.write_style(out, "uplift", total=TOTAL, brk=(7.4, 10.0), drop=10.4, end=27.4, semis=0, bpm=118, seed=21, build_from=3.0)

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
