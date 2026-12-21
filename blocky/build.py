"""Blocky 3D story test (Blender 4.2, Workbench engine).
blender -b -P blocky/build.py -- out/timing.json MODE OUTDIR
MODE = stills (one PNG per shot) | full (H.264 video without audio)
All shapes are simple boxes (original blocky characters, no outside assets).
"""
import bpy, bmesh, sys, json, math, random
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
TIMING, MODE, OUTDIR = argv[0], argv[1], argv[2]
PART, NPARTS = (int(argv[3]), int(argv[4])) if len(argv) > 4 else (0, 1)
T = json.load(open(TIMING))
FPS = T["fps"]
SH = {s["id"]: s for s in T["shots"]}

random.seed(7)
EX = -200.0          # exterior set lives far away on x
MATS = {}

# ------------------------------------------------------------------ helpers
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
scene = bpy.context.scene
col = scene.collection


def mat(c, kind=None, emit=0.0, unique=False):
    c = tuple(round(v, 3) for v in c)
    k = (c, kind, emit)
    if k in MATS and not unique:
        return MATS[k]
    m = bpy.data.materials.new("m%d" % len(MATS))
    m.diffuse_color = (c[0], c[1], c[2], 1.0)
    m.use_nodes = True
    nt = m.node_tree
    bs = nt.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value = (c[0], c[1], c[2], 1)
    bs.inputs["Roughness"].default_value = 0.55
    if kind == "metal":
        bs.inputs["Metallic"].default_value = 0.75
        bs.inputs["Roughness"].default_value = 0.32
    if kind in ("noise", "tile", "rough"):
        tc = nt.nodes.new("ShaderNodeTexCoord")
        if kind == "tile":
            tx = nt.nodes.new("ShaderNodeTexChecker")
            tx.inputs["Scale"].default_value = 1.0
            tx.inputs["Color1"].default_value = (c[0], c[1], c[2], 1)
            tx.inputs["Color2"].default_value = (c[0] * 0.78, c[1] * 0.78, c[2] * 0.78, 1)
            nt.links.new(tc.outputs["Object"], tx.inputs["Vector"])
            nt.links.new(tx.outputs["Color"], bs.inputs["Base Color"])
        else:
            nz = nt.nodes.new("ShaderNodeTexNoise")
            nz.inputs["Scale"].default_value = 3.0 if kind == "noise" else 9.0
            nz.inputs["Detail"].default_value = 6.0
            ramp = nt.nodes.new("ShaderNodeValToRGB")
            ramp.color_ramp.elements[0].color = (c[0] * 0.72, c[1] * 0.72, c[2] * 0.72, 1)
            ramp.color_ramp.elements[1].color = (min(1, c[0] * 1.12), min(1, c[1] * 1.12), min(1, c[2] * 1.12), 1)
            nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
            nt.links.new(nz.outputs["Fac"], ramp.inputs["Fac"])
            nt.links.new(ramp.outputs["Color"], bs.inputs["Base Color"])
    if emit > 0:
        bs.inputs["Emission Color"].default_value = (c[0], c[1], c[2], 1)
        bs.inputs["Emission Strength"].default_value = emit
    MATS[k] = m
    return m


def empty(name, loc=(0, 0, 0), parent=None):
    e = bpy.data.objects.new(name, None)
    e.empty_display_size = 0.2
    col.objects.link(e)
    e.parent = parent
    e.location = loc
    return e


def box(name, size, loc, color, parent=None, bevel=0.0, shadow=True, kind=None, emit=0.0, unique=False):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= size[0]; v.co.y *= size[1]; v.co.z *= size[2]
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me)
    col.objects.link(o)
    o.parent = parent
    o.location = loc
    o.data.materials.append(mat(color, kind, emit, unique))
    if bevel > 0:
        b = o.modifiers.new("bev", "BEVEL")
        b.width = bevel; b.segments = 3; b.limit_method = "NONE"
    o.display.show_shadows = shadow
    return o


def text(name, body, loc, rot, size, color, parent=None, emit=0.0):
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = body; cu.align_x = "CENTER"; cu.align_y = "CENTER"
    cu.size = size; cu.extrude = 0.004
    o = bpy.data.objects.new(name, cu)
    col.objects.link(o)
    o.parent = parent; o.location = loc; o.rotation_euler = rot
    o.data.materials.append(mat(color, None, emit))
    o.display.show_shadows = False
    return o


def light(name, kind, loc, power, color=(1, 1, 1), size=1.0, rot=(0, 0, 0), size_y=None):
    ld = bpy.data.lights.new(name, kind)
    ld.energy = power
    ld.color = color
    if kind == "AREA":
        ld.shape = "RECTANGLE"
        ld.size = size
        ld.size_y = size_y or size
    elif kind in ("POINT", "SPOT"):
        ld.shadow_soft_size = size
    elif kind == "SUN":
        ld.angle = math.radians(size)
    o = bpy.data.objects.new(name, ld)
    col.objects.link(o)
    o.location = loc
    o.rotation_euler = rot
    return o


def key(o, path, f, val, interp="BEZIER"):
    setattr(o, path, val) if not isinstance(val, (tuple, list)) else None
    if isinstance(val, (tuple, list)):
        getattr(o, path)[:] = val
    o.keyframe_insert(path, frame=f)
    ad = o.animation_data
    if ad and ad.action:
        for fc in ad.action.fcurves:
            if fc.data_path == path:
                for kp in fc.keyframe_points:
                    if abs(kp.co.x - f) < 0.01:
                        kp.interpolation = interp


def show(o, f, on):
    for p in ("hide_render", "hide_viewport"):
        setattr(o, p, not on)
        o.keyframe_insert(p, frame=f)


def fr(shot, frac=0.0):
    s = SH[shot]
    return int(round((s["start"] + s["dur"] * frac) * FPS)) + 1


def fend(shot):
    s = SH[shot]
    return int(round((s["start"] + s["dur"]) * FPS))

# ------------------------------------------------------------------ character
SKIN = (0.97, 0.80, 0.60)


class Char:
    def __init__(self, name, shirt, pants, hair, skin=SKIN, loc=(0, 0, 0), rot=0.0, long_hair=False):
        self.root = r = empty(name, loc)
        r.rotation_euler = (0, 0, rot)
        dark = tuple(c * 0.55 for c in pants)
        self.legs, self.arms = [], []
        for sx in (-1, 1):
            p = empty(name + "_hip", (0.25 * sx, 0, 1.0), r)
            box(name + "_leg", (0.48, 0.48, 0.92), (0, 0, -0.5), pants, p, 0.04)
            box(name + "_shoe", (0.5, 0.52, 0.14), (0, -0.01, -0.93), dark, p, 0.03)
            self.legs.append(p)
        box(name + "_torso", (1.0, 0.52, 1.0), (0, 0, 1.5), shirt, r, 0.05)
        for sx in (-1, 1):
            p = empty(name + "_sh", (0.76 * sx, 0, 1.92), r)
            box(name + "_arm", (0.48, 0.48, 0.96), (0, 0, -0.44), shirt, p, 0.05)
            box(name + "_hand", (0.46, 0.46, 0.2), (0, 0, -1.0), skin, p, 0.05)
            self.arms.append(p)
        # self.arms[0] = right arm (x<0 when facing -y)
        self.head = h = empty(name + "_neck", (0, 0, 2.0), r)
        box(name + "_head", (0.66, 0.62, 0.62), (0, 0, 0.34), skin, h, 0.13)
        box(name + "_hairtop", (0.72, 0.68, 0.16), (0, 0.01, 0.68), hair, h, 0.05)
        box(name + "_hairback", (0.72, 0.16, 0.5 if long_hair else 0.42), (0, 0.27, 0.45 if not long_hair else 0.3), hair, h, 0.04)
        box(name + "_fringe", (0.72, 0.1, 0.12), (0, -0.29, 0.59), hair, h, 0.03)
        if long_hair:
            for sx in (-1, 1):
                box(name + "_side", (0.1, 0.6, 0.6), (0.34 * sx, 0.02, 0.3), hair, h, 0.03)
        self.eyes, self.pupils, self.brows = [], [], []
        for sx in (-1, 1):
            ep = empty(name + "_eye", (0.13 * sx, -0.315, 0.39), h)
            box(name + "_eyew", (0.13, 0.02, 0.17), (0, 0, 0), (1, 1, 1), ep)
            self.pupils.append(box(name + "_pupil", (0.075, 0.02, 0.1), (0, -0.011, -0.02), (0.03, 0.03, 0.05), ep))
            self.brows.append(box(name + "_brow", (0.15, 0.02, 0.035), (0.13 * sx, -0.316, 0.51), tuple(c * 0.6 for c in hair), h))
            self.eyes.append(ep)
        mouth_c = (0.35, 0.1, 0.1)
        self.m_n = box(name + "_mn", (0.17, 0.02, 0.035), (0, -0.316, 0.2), mouth_c, h)
        self.m_o = box(name + "_mo", (0.1, 0.02, 0.12), (0, -0.316, 0.2), mouth_c, h)
        sm = empty(name + "_ms", (0, 0, 0), h)
        box(name + "_ms1", (0.2, 0.02, 0.035), (0, -0.316, 0.18), mouth_c, sm)
        box(name + "_ms2", (0.04, 0.02, 0.07), (0.11, -0.316, 0.21), mouth_c, sm)
        box(name + "_ms3", (0.04, 0.02, 0.07), (-0.11, -0.316, 0.21), mouth_c, sm)
        self.m_s = sm
        self.face(1, "n")

    def blinks(self, f0, f1):
        f = f0 + random.randint(10, 40)
        while f < f1:
            for e in self.eyes:
                key(e, "scale", f - 1, (1, 1, 1))
                key(e, "scale", f + 1, (1, 1, 0.08))
                key(e, "scale", f + 3, (1, 1, 1))
            f += random.randint(60, 120)

    def scared(self, f, on=True):
        for i, b in enumerate(self.brows):
            sx = -1 if i == 0 else 1
            key(b, "location", f, (0.13 * sx, -0.316, 0.56 if on else 0.51), "CONSTANT")
            key(b, "rotation_euler", f, (0, (0.25 if on else 0) * sx, 0), "CONSTANT")
        for p in self.pupils:
            key(p, "scale", f, (0.6, 1, 0.6) if on else (1, 1, 1), "CONSTANT")

    def face(self, f, kind):
        show(self.m_n, f, kind == "n")
        show(self.m_o, f, kind == "o")
        for c in self.m_s.children:
            show(c, f, kind == "s")

    def place(self, f, loc, rot):
        key(self.root, "location", f, loc, "CONSTANT")
        key(self.root, "rotation_euler", f, (0, 0, rot), "CONSTANT")

    def walk(self, f0, f1, p0, p1, rot, step=14):
        key(self.root, "location", f0, p0, "LINEAR")
        key(self.root, "location", f1, p1, "LINEAR")
        key(self.root, "rotation_euler", f0, (0, 0, rot), "CONSTANT")
        f, s = f0, 1
        while f <= f1:
            for i, p in enumerate(self.legs):
                key(p, "rotation_euler", f, (0.45 * s * (1 if i else -1), 0, 0))
            for i, p in enumerate(self.arms):
                key(p, "rotation_euler", f, (-0.4 * s * (1 if i else -1), 0, 0))
            f += step // 2; s = -s
        for p in self.legs + self.arms:
            key(p, "rotation_euler", f1 + 3, (0, 0, 0))


# ------------------------------------------------------------------ elevator + room (x≈0)
STEEL = (0.55, 0.57, 0.6)
box("el_floor", (2.8, 2.6, 0.1), (0, 0, -0.05), (0.2, 0.2, 0.22), shadow=False, kind="rough")
box("el_back", (2.8, 0.1, 3.4), (0, -1.3, 1.7), STEEL, shadow=False, kind="metal")
box("el_left", (0.1, 2.6, 3.4), (-1.4, 0, 1.7), STEEL, shadow=False, kind="metal")
box("el_right", (0.1, 2.6, 3.4), (1.4, 0, 1.7), STEEL, shadow=False, kind="metal")
box("el_ceil", (2.8, 2.6, 0.1), (0, 0, 3.4), (0.75, 0.75, 0.72), shadow=False)
box("el_light", (1.4, 0.8, 0.04), (0, 0, 3.34), (1, 0.95, 0.85), shadow=False, emit=6)
box("el_rail", (0.06, 2.4, 0.08), (-1.33, 0, 1.0), (0.85, 0.85, 0.88), kind="metal")
box("el_rail2", (2.6, 0.06, 0.08), (0, -1.23, 1.0), (0.85, 0.85, 0.88), kind="metal")
box("el_frontL", (0.6, 0.12, 3.4), (-1.1, 1.3, 1.7), STEEL, shadow=False, kind="metal")
box("el_frontR", (0.6, 0.12, 3.4), (1.1, 1.3, 1.7), STEEL, shadow=False, kind="metal")
box("el_frontT", (1.6, 0.12, 0.5), (0, 1.3, 3.15), STEEL, shadow=False, kind="metal")
doorL = box("el_doorL", (0.82, 0.08, 2.9), (-0.41, 1.25, 1.45), (0.68, 0.7, 0.73), bevel=0.01, shadow=False, kind="metal")
doorR = box("el_doorR", (0.82, 0.08, 2.9), (0.41, 1.25, 1.45), (0.68, 0.7, 0.73), bevel=0.01, shadow=False, kind="metal")
# button panel on the right wall (faces -x)
PX = 1.33
box("panel", (0.05, 0.42, 1.2), (PX, 0.55, 1.55), (0.18, 0.18, 0.2), shadow=False)
TROT = (math.radians(90), 0, math.radians(-90))
btns = {}
for i, lab in enumerate(["5", "4", "3", "2", "1"]):
    z = 2.0 - i * 0.18
    btns[lab] = box("btn" + lab, (0.04, 0.12, 0.12), (PX - 0.03, 0.62, z), (0.8, 0.8, 0.82), bevel=0.02, emit=0.4)
    text("lab" + lab, lab, (PX - 0.03, 0.45, z), TROT, 0.11, (0.95, 0.95, 0.95), emit=1.0)
b7 = box("btnB7", (0.05, 0.14, 0.14), (PX - 0.04, 0.62, 1.04), (1.0, 0.45, 0.08), bevel=0.02, emit=8)
text("labB7", "B7", (PX - 0.03, 0.42, 1.04), TROT, 0.12, (1.0, 0.2, 0.1), emit=6)
# floor display above door (inside)
box("disp", (0.6, 0.04, 0.22), (0, 1.22, 3.0), (0.05, 0.05, 0.05), shadow=False)
disp = text("disp_t", "1", (0, 1.19, 3.0), (math.radians(90), 0, 0), 0.17, (1, 0.2, 0.1), emit=8)

# room beyond the doors (y > 1.3)
WALL = (0.58, 0.63, 0.57)
box("rm_floor", (24, 24, 0.1), (0, 13.3, -0.05), (0.34, 0.36, 0.34), shadow=False, kind="tile")
box("rm_back", (24, 0.2, 7), (0, 25.3, 3.5), WALL, shadow=False, kind="noise")
box("rm_left", (0.2, 24, 7), (-12, 13.3, 3.5), WALL, shadow=False, kind="noise")
box("rm_right", (0.2, 24, 7), (12, 13.3, 3.5), WALL, shadow=False, kind="noise")
box("rm_frontL", (11.2, 0.2, 7), (-6.4, 1.42, 3.5), (0.6, 0.64, 0.6), shadow=False, kind="noise")
box("rm_frontR", (11.2, 0.2, 7), (6.4, 1.42, 3.5), (0.6, 0.64, 0.6), shadow=False, kind="noise")
box("rm_frontT", (1.6, 0.2, 4.1), (0, 1.42, 4.95), (0.6, 0.64, 0.6), shadow=False, kind="noise")
box("rm_ceil", (24, 24, 0.2), (0, 13.3, 7.0), (0.3, 0.32, 0.31), shadow=False)
box("rm_stripe", (24, 0.05, 0.5), (0, 1.3, 0.25), (0.75, 0.62, 0.1), shadow=False, kind="rough")
LAMPS = []
for yy in (5, 11, 17, 23):
    for xx in (-6, 0, 6):
        if (xx, yy) == (0, 5):
            FLICK = box("rm_lamp_f", (2.6, 0.35, 0.08), (xx, yy, 6.86), (0.85, 1, 0.9), shadow=False, emit=10, unique=True)
        else:
            box("rm_lamp", (2.6, 0.35, 0.08), (xx, yy, 6.86), (0.85, 1, 0.9), shadow=False, emit=10)
        LAMPS.append(light("rm_l", "AREA", (xx, yy, 6.7), 160, (0.8, 1.0, 0.88), 2.4, size_y=0.5))
for xx in (-8, 8):
    for yy in (8, 16):
        box("rm_pillar", (0.9, 0.9, 7), (xx, yy, 3.5), (0.42, 0.46, 0.43), bevel=0.04, kind="noise")
box("rm_pipe", (0.25, 24, 0.25), (-11.6, 13.3, 5.6), (0.5, 0.3, 0.2))
box("rm_pipe2", (0.25, 24, 0.25), (11.6, 13.3, 5.2), (0.5, 0.3, 0.2))
text("rm_sign", "B7", (0, 1.3, 4.6), (math.radians(90), 0, math.radians(180)), 0.9, (0.9, 0.15, 0.1), emit=3)
text("rm_exit", "EXIT", (-6, 1.3, 5.6), (math.radians(90), 0, math.radians(180)), 0.4, (0.2, 1.0, 0.3), emit=5)
light("el_l", "AREA", (0, 0, 3.3), 90, (1, 0.93, 0.82), 1.3, size_y=0.7)

# ------------------------------------------------------------------ characters
LEO = dict(shirt=(0.95, 0.48, 0.12), pants=(0.16, 0.24, 0.52), hair=(0.32, 0.18, 0.08))
leo = Char("leo", **LEO)
copy = Char("copy", **LEO)
SHIRTS = [(0.2, 0.6, 0.3), (0.75, 0.15, 0.2), (0.3, 0.45, 0.85), (0.9, 0.8, 0.3), (0.55, 0.3, 0.65),
          (0.9, 0.9, 0.9), (0.2, 0.2, 0.22), (0.95, 0.55, 0.7), (0.35, 0.7, 0.75), (0.6, 0.45, 0.3),
          (0.85, 0.35, 0.15), (0.25, 0.35, 0.3)]
HAIRS = [(0.1, 0.08, 0.06), (0.32, 0.18, 0.08), (0.85, 0.7, 0.3), (0.55, 0.25, 0.1), (0.6, 0.6, 0.6)]
PANTS = [(0.16, 0.24, 0.52), (0.25, 0.25, 0.28), (0.4, 0.3, 0.2), (0.12, 0.12, 0.14)]
i = 0
for yy in (6.6, 9.2, 11.8):
    for xx in (-4.6, -1.6, 1.6, 4.6):
        Char("nb%d" % i, SHIRTS[i], random.choice(PANTS), random.choice(HAIRS),
             loc=(xx + random.uniform(-0.3, 0.3), yy, 0), rot=math.pi, long_hair=(i % 3 == 1))
        i += 1

# ------------------------------------------------------------------ exterior cutaway (x≈EX)
GRASS, DIRT = (0.35, 0.68, 0.25), (0.45, 0.3, 0.18)
box("ex_grass", (40, 14, 0.8), (EX, 0, -0.4), GRASS, bevel=0.05, kind="rough")
box("ex_dirt", (40, 14, 90), (EX, 0, -45.8), DIRT, shadow=False, kind="noise")
for k in range(1, 13):
    box("ex_band", (40, 0.05, 1.2), (EX, -7.03, -6.5 * k), (0.4, 0.26, 0.15), shadow=False)
for k in range(60):
    s = random.uniform(0.3, 0.9)
    box("ex_rock", (s * 1.3, 0.1, s), (EX + random.uniform(-19, 19), -7.06, random.uniform(-60, -2)),
        random.choice([(0.5, 0.48, 0.45), (0.4, 0.38, 0.36), (0.55, 0.42, 0.3)]), shadow=False)
# building
box("bld", (10, 7, 11), (EX, 0, 5.5), (0.9, 0.84, 0.74), bevel=0.05, kind="noise")
box("bld_roof", (10.6, 7.6, 0.5), (EX, 0, 11.25), (0.45, 0.25, 0.2), bevel=0.05)
for fl in range(5):
    for wx in (-3.4, -1.2, 1.2, 3.4):
        lit = random.random() < 0.55
        box("win", (1.2, 0.1, 1.1), (EX + wx, -3.52, 1.4 + fl * 2.05), (1.0, 0.78, 0.45) if lit else (0.12, 0.16, 0.25), bevel=0.02, emit=3.5 if lit else 0)
box("bld_door", (1.6, 0.12, 1.9), (EX, -3.55, 0.95), (0.45, 0.3, 0.2))
for tx in (-14, -9, 9, 14):
    box("trunk", (0.6, 0.6, 2.4), (EX + tx, -2, 1.2), (0.45, 0.3, 0.18))
    box("crown", (2.6, 2.6, 2.6), (EX + tx, -2, 3.4), (0.25, 0.6, 0.25), bevel=0.2)
for lx in (-8.0, 8.0):
    box("post", (0.2, 0.2, 4.2), (EX + lx, -5.0, 2.1), (0.15, 0.15, 0.17), kind="metal")
    box("bulb", (0.6, 0.4, 0.25), (EX + lx, -5.0, 4.3), (1, 0.85, 0.55), emit=12)
    light("post_l", "POINT", (EX + lx, -5.0, 3.9), 400, (1, 0.8, 0.5), 0.3)
box("moon", (3, 0.5, 3), (EX - 9, 40, 22), (0.95, 0.95, 1.0), bevel=0.3, emit=6)
light("moon_sun", "SUN", (EX, 0, 30), 0.9, (0.6, 0.7, 1.0), 2.0, rot=(math.radians(50), 0, math.radians(-25)))
light("fill", "AREA", (EX, -24, -10), 9000, (0.55, 0.65, 1.0), 30, rot=(math.radians(90), 0, 0), size_y=40)
# shaft (cut open, in front of the dirt face)
SX = EX + 3.0
box("shaft", (1.6, 0.2, 40), (SX, -7.1, -19.8), (0.13, 0.13, 0.15), shadow=False, kind="rough")
for kk in range(20):
    box("shaft_lt", (0.18, 0.05, 0.08), (SX - 0.6, -7.22, -1.5 - kk * 2), (1, 0.4, 0.2), emit=4)
box("shaft_l", (0.08, 0.22, 40), (SX - 0.84, -7.12, -19.8), (0.6, 0.6, 0.62), shadow=False)
box("shaft_r", (0.08, 0.22, 40), (SX + 0.84, -7.12, -19.8), (0.6, 0.6, 0.62), shadow=False)
# hidden room at the bottom
box("hid_room", (12, 0.2, 5), (EX + 1, -7.1, -38.5), (0.75, 0.95, 0.8), shadow=False, emit=1.6)
light("hid_l", "POINT", (EX + 1, -9.5, -38.5), 900, (0.75, 1.0, 0.8), 1.5)
box("hid_floor", (12, 0.3, 0.3), (EX + 1, -7.2, -41.0), (0.3, 0.3, 0.3), shadow=False)
for k in range(9):
    cx = EX - 3.5 + k * 1.1
    box("tiny_body", (0.5, 0.1, 0.8), (cx, -7.25, -40.2), SHIRTS[k], shadow=False)
    box("tiny_head", (0.34, 0.1, 0.34), (cx, -7.25, -39.6), SKIN, shadow=False)
car = box("car", (1.3, 0.25, 1.6), (SX, -7.22, 0.85), (0.8, 0.8, 0.84), bevel=0.04, shadow=False, kind="metal")
carwin = box("carwin", (0.8, 0.06, 0.7), (0, -0.14, 0.2), (1, 0.92, 0.7), car, emit=6)
carl = light("car_l", "POINT", (0, -1.2, 0), 120, (1, 0.9, 0.7), 0.4); carl.parent = car
text("car_dot", "o", (SX, -7.36, 0.95), (math.radians(90), 0, 0), 0.5, (1, 0.35, 0.2))
car_dot = bpy.data.objects["car_dot"]; car_dot.parent = car; car_dot.location = (0, -0.14, 0.1)

# ------------------------------------------------------------------ world / render
world = bpy.data.worlds.get("World") or bpy.data.worlds.new("World")
scene.world = world
SKY, DARK = (0.42, 0.66, 0.95), (0.03, 0.035, 0.04)

R = scene.render
R.engine = "CYCLES"
R.resolution_x, R.resolution_y, R.resolution_percentage = 1080, 1920, 100
R.fps = FPS
cy = scene.cycles
cy.device = "CPU"
cy.samples = int(__import__("os").environ.get("SAMPLES", "40"))
cy.use_adaptive_sampling = True
cy.adaptive_threshold = 0.04
cy.use_denoising = True
try:
    cy.denoiser = "OPENIMAGEDENOISE"
except Exception:
    pass
cy.max_bounces = 4
cy.diffuse_bounces = 3
cy.glossy_bounces = 2
cy.transmission_bounces = 0
cy.volume_bounces = 0
cy.transparent_max_bounces = 2
cy.caustics_reflective = False
cy.caustics_refractive = False
cy.sample_clamp_indirect = 4.0
R.use_persistent_data = True
R.use_motion_blur = True
R.motion_blur_shutter = 0.45
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (0.012, 0.018, 0.045, 1)
bg.inputs["Strength"].default_value = 1.0
scene.view_settings.view_transform = "AgX"
for lk in ("AgX - Medium High Contrast", "Medium High Contrast", "AgX - Base Contrast"):
    try:
        scene.view_settings.look = lk
        break
    except Exception:
        pass
print("look", scene.view_settings.look, flush=True)
scene.view_settings.exposure = 0.3

# ------------------------------------------------------------------ cameras / shots
cams = {}


def cam(shot, lens, keys, shake=0.0):
    c = bpy.data.objects.new("cam_" + shot, bpy.data.cameras.new("cam_" + shot))
    col.objects.link(c)
    c.data.lens = lens
    c.data.clip_start = 0.05
    c.data.clip_end = 400
    tgt = empty("tgt_" + shot)
    tr = c.constraints.new("TRACK_TO"); tr.target = tgt
    tr.track_axis = "TRACK_NEGATIVE_Z"; tr.up_axis = "UP_Y"
    for frac, loc, look in keys:
        f = fr(shot, frac)
        key(c, "location", f, loc)
        key(tgt, "location", f, look)
    if shake:
        f0, f1 = fr(shot, keys[0][0]), fend(shot)
        pass
    m = scene.timeline_markers.new(shot, frame=fr(shot))
    m.camera = c
    cams[shot] = c
    return c


def wcolor(f, c):
    pass


# 1 exterior intro
cam("ext_intro", 35, [(0.0, (EX + 1, -30, 9), (EX + 1, 0, 8)), (1.0, (EX + 2, -27, 0.5), (EX + 2, 0, -1))])
wcolor(fr("ext_intro"), SKY)

# 2 inside the elevator
wcolor(fr("elev_in"), DARK)
cam("elev_in", 17, [(0.0, (-1.2, -1.2, 2.85), (0.8, 0.9, 1.35)), (1.0, (-1.1, -1.1, 2.75), (0.85, 0.8, 1.25))])
leo.place(fr("elev_in"), (0.05, 0.5, 0), math.pi)
key(leo.head, "rotation_euler", fr("elev_in"), (0, 0, 0))
key(leo.head, "rotation_euler", fr("elev_in", 0.5), (0, 0, -0.55))
key(doorL, "location", fr("elev_in"), (-0.41, 1.25, 1.45), "CONSTANT")
key(doorR, "location", fr("elev_in"), (0.41, 1.25, 1.45), "CONSTANT")

# 3 press B7
cam("press", 30, [(0.0, (0.98, -1.18, 1.95), (1.3, 0.5, 1.2)), (1.0, (1.02, -0.95, 1.7), (1.3, 0.58, 1.1))])
leo.place(fr("press"), (0.42, -0.14, 0), math.pi / 2)
key(leo.head, "rotation_euler", fr("press"), (0, 0, 0), "CONSTANT")
la = leo.arms[1]
key(la, "rotation_euler", fr("press"), (0, 0, 0))
key(la, "rotation_euler", fr("press", 0.5), (-0.95, 0, 0))
key(la, "rotation_euler", fr("press", 0.62), (-0.98, 0, 0))
key(b7, "location", fr("press", 0.5), (PX - 0.04, 0.62, 1.04))
key(b7, "location", fr("press", 0.62), (PX + 0.0, 0.62, 1.04))
key(la, "rotation_euler", fend("press"), (-0.98, 0, 0))

# 4 the drop (exterior cutaway)
wcolor(fr("drop"), SKY)
k0, k1 = fr("drop"), fend("drop")
key(car, "location", 1, (SX, -7.22, 0.85), "CONSTANT")
key(car, "location", k0, (SX, -7.22, 0.85))
key(car, "location", k1 - 4, (SX, -7.22, -38.9))
dk = []
for j in range(9):
    frac = j / 8
    z = 0.85 + (-39.7) * (frac ** 1.6)
    dk.append((frac, (SX - 1.5, -24, z + 3.2), (SX - 1.0, 0, z - 0.5)))
cam("drop", 35, dk)

# 5 doors open onto B7
wcolor(fr("doors_open"), DARK)
leo.place(fr("doors_open"), (-0.6, -0.15, 0), math.pi)
key(leo.arms[1], "rotation_euler", fr("doors_open"), (0, 0, 0), "CONSTANT")
key(leo.head, "rotation_euler", fr("doors_open"), (0, 0, 0), "CONSTANT")
cam("doors_open", 26, [(0.0, (0.35, -1.05, 2.3), (0.1, 8, 1.9)), (1.0, (0.3, -0.6, 2.25), (0.1, 8, 1.8))])
key(doorL, "location", fr("doors_open", 0.08), (-0.41, 1.25, 1.45))
key(doorR, "location", fr("doors_open", 0.08), (0.41, 1.25, 1.45))
key(doorL, "location", fr("doors_open", 0.45), (-1.2, 1.25, 1.45))
key(doorR, "location", fr("doors_open", 0.45), (1.2, 1.25, 1.45))
copy.place(fr("doors_open"), (0.0, 4.4, 0), math.pi)
copy.place(1, (0.0, 4.4, 0), math.pi)
key(disp, "location", 1, (0, 1.19, 3.0), "CONSTANT")

# 6 one of them turns around
cam("turn", 40, [(0.0, (0.5, 1.0, 2.3), (0.0, 4.4, 1.9)), (1.0, (0.45, 1.8, 2.3), (0.0, 4.4, 2.0))])
key(copy.root, "rotation_euler", fr("turn", 0.15), (0, 0, math.pi))
key(copy.root, "rotation_euler", fr("turn", 0.8), (0, 0, 0.0))
leo.place(fr("turn"), (-0.6, -0.15, 0), math.pi)

# 7 it was me
cam("reveal", 40, [(0.0, (0.0, 2.45, 2.4), (0.0, 4.4, 2.3)), (1.0, (0.0, 2.8, 2.38), (0.0, 4.4, 2.32))])
copy.face(fr("reveal", 0.45), "s")
copy.face(1, "n")
copy.face(fr("reveal", 0.45), "s")

# 8 the copy takes the elevator
f8 = fr("ending")
leo.place(f8, (-1.5, 3.1, 0), 0.35)
leo.face(f8, "o")
leo.face(1, "n")
leo.face(f8, "o")
cam("ending", 24, [(0.0, (1.3, 5.9, 2.7), (-0.2, 1.3, 1.6)), (1.0, (1.1, 5.4, 2.55), (-0.2, 1.3, 1.6))])
copy.walk(fr("ending", 0.04), fr("ending", 0.42), (0.0, 4.4, 0), (0.0, 0.2, 0), 0.0)
key(copy.root, "rotation_euler", fr("ending", 0.44), (0, 0, 0.0))
key(copy.root, "rotation_euler", fr("ending", 0.56), (0, 0, math.pi))
key(leo.head, "rotation_euler", fr("ending", 0.1), (0, 0, 0.3))
key(leo.head, "rotation_euler", fr("ending", 0.45), (0, 0, -0.2))
key(doorL, "location", fr("ending", 0.66), (-1.2, 1.25, 1.45))
key(doorR, "location", fr("ending", 0.66), (1.2, 1.25, 1.45))
key(doorL, "location", fr("ending", 0.86), (-0.41, 1.25, 1.45))
key(doorR, "location", fr("ending", 0.86), (0.41, 1.25, 1.45))

scene.frame_start = 1
scene.frame_end = int(round(T["total"] * FPS))

# ---- polish: handheld camera, depth of field, blinking, scared faces, flicker
SHAKE = {"drop": 0.10, "press": 0.012, "reveal": 0.006, "turn": 0.01}
for sid, c in cams.items():
    ad = c.animation_data
    if ad and ad.action:
        for fc in ad.action.fcurves:
            if fc.data_path == "location":
                m = fc.modifiers.new("NOISE")
                m.scale = 9 if sid == "drop" else 45
                m.strength = SHAKE.get(sid, 0.025)
                m.phase = random.uniform(0, 100)
for sid, tgt_obj, fst in (("reveal", copy.head, 2.0), ("turn", copy.head, 2.8), ("press", b7, 2.2), ("elev_in", leo.head, 4.0)):
    cd = cams[sid].data
    cd.dof.use_dof = True
    cd.dof.focus_object = tgt_obj
    cd.dof.aperture_fstop = fst
F_END = scene.frame_end
leo.blinks(1, F_END)
copy.blinks(1, fr("turn", 0.9))   # the copy stops blinking once it has turned...
leo.scared(1, False)
leo.scared(fr("drop"), True)
leo.scared(fr("doors_open"), False)
leo.scared(fr("ending"), True)
copy.scared(1, False)
# one tube light flickers while the copy turns and in the ending
fl = FLICK.data.materials[0].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
fl_light = LAMPS[1]
f = fr("turn")
while f < F_END:
    on = random.random() > 0.35
    fl.default_value = 10 if on else 0.3
    fl.keyframe_insert("default_value", frame=f)
    fl_light.data.energy = 160 if on else 5
    fl_light.data.keyframe_insert("energy", frame=f)
    f += random.randint(2, 9)
for anim in (FLICK.data.materials[0].node_tree.animation_data, fl_light.data.animation_data):
    if anim and anim.action:
        for fc in anim.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = "CONSTANT"
scene.camera = cams["ext_intro"]

# ------------------------------------------------------------------ render
if MODE == "stills":
    R.image_settings.file_format = "PNG"
    only = [x for x in __import__("os").environ.get("ONLY", "").split(",") if x]
    for si, s in enumerate(T["shots"]):
        if only and s["id"] not in only:
            continue
        if si % NPARTS != PART:
            continue
        for frac in (0.2, 0.75):
            f = fr(s["id"], frac)
            scene.frame_set(f)
            scene.camera = cams[s["id"]]
            R.filepath = f"{OUTDIR}/{s['id']}_{int(frac*100):02d}.png"
            bpy.ops.render.render(write_still=True)
            print("still", s["id"], f, flush=True)
else:
    R.image_settings.file_format = "FFMPEG"
    R.ffmpeg.format = "MPEG4"
    R.ffmpeg.codec = "H264"
    R.ffmpeg.constant_rate_factor = "HIGH"
    R.ffmpeg.ffmpeg_preset = "GOOD"
    F = scene.frame_end
    per = -(-F // NPARTS)
    scene.frame_start = 1 + PART * per
    scene.frame_end = min(F, (PART + 1) * per)
    R.filepath = f"{OUTDIR}/p{PART}_"
    print("frames", scene.frame_start, scene.frame_end, flush=True)
    bpy.ops.render.render(animation=True)
print("done", flush=True)
