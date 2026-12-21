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


# ------------------------------------------------------------------ world / render
world = bpy.data.worlds.get("World") or bpy.data.worlds.new("World")
scene.world = world
SKY, DARK = (0.42, 0.66, 0.95), (0.03, 0.035, 0.04)

R = scene.render
R.engine = "CYCLES"
R.resolution_x, R.resolution_y, R.resolution_percentage = 720, 1280, 100
R.fps = FPS
cy = scene.cycles
cy.device = "CPU"
cy.samples = int(__import__("os").environ.get("SAMPLES", "14"))
cy.use_adaptive_sampling = True
cy.adaptive_threshold = 0.04
cy.use_denoising = True
try:
    cy.denoiser = "OPENIMAGEDENOISE"
except Exception:
    pass
cy.max_bounces = 3
cy.diffuse_bounces = 2
cy.glossy_bounces = 2
cy.transmission_bounces = 0
cy.volume_bounces = 0
cy.transparent_max_bounces = 2
cy.caustics_reflective = False
cy.caustics_refractive = False
cy.sample_clamp_indirect = 4.0
R.use_persistent_data = True
R.use_motion_blur = False
R.motion_blur_shutter = 0.45
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (0.012, 0.018, 0.045, 1)
bg.inputs["Strength"].default_value = 1.0
scene.view_settings.view_transform = "AgX"
for lk in ("AgX - Punchy", "Punchy", "AgX - Medium High Contrast"):
    try:
        scene.view_settings.look = lk
        break
    except Exception:
        pass
print("look", scene.view_settings.look, flush=True)
scene.view_settings.exposure = 0.0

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



# ================================================================== HORROR #1 SETS
HX, BX, SX2, PX2 = -200.0, 0.0, 200.0, 400.0   # exterior, bedroom, stairs, phone close-up

# ------------------------------------------------------------------ exterior: house at night
box("hx_ground", (60, 60, 0.4), (HX, 0, -0.2), (0.16, 0.3, 0.14), kind="rough")
box("hx_path", (1.6, 8, 0.42), (HX, -7, -0.18), (0.4, 0.38, 0.36), kind="rough")
box("hx_house", (10, 7, 6.2), (HX, 0, 3.1), (0.72, 0.68, 0.62), bevel=0.05, kind="noise")
for sx in (-1, 1):
    r = box("hx_roof", (5.9, 7.8, 0.35), (HX + 2.45 * sx, 0, 7.35), (0.28, 0.14, 0.12), bevel=0.04, kind="rough")
    r.rotation_euler = (0, math.radians(35 * sx), 0)
box("hx_gable", (7.0, 6.6, 0.1), (HX, 0, 6.3), (0.72, 0.68, 0.62))
box("hx_door", (1.4, 0.15, 2.3), (HX - 2.5, -3.55, 1.15), (0.3, 0.16, 0.1), bevel=0.02)
box("hx_porch", (0.4, 0.3, 0.25), (HX - 2.5, -3.6, 2.6), (1, 0.75, 0.4), emit=3)
for wx, wz, lit in ((1.0, 1.6, False), (3.4, 1.6, False), (-3.4, 4.5, False), (-1.0, 4.5, False), (2.4, 4.5, True)):
    box("hx_win", (1.5, 0.12, 1.3), (HX + wx, -3.52, wz), (1, 0.72, 0.35) if lit else (0.04, 0.05, 0.08), bevel=0.02, emit=5 if lit else 0)
    box("hx_sill", (1.7, 0.25, 0.12), (HX + wx, -3.6, wz - 0.72), (0.85, 0.85, 0.85))
light("hx_win_l", "POINT", (HX + 2.4, -4.6, 4.5), 120, (1, 0.7, 0.35), 0.6)
light("hx_porch_l", "POINT", (HX - 2.5, -4.3, 2.4), 80, (1, 0.75, 0.4), 0.3)
for tx, tz in ((-9, 0), (-13, 0), (9, 0), (14, 0), (-7, 9), (8, 10)):
    h = random.uniform(3.5, 5)
    box("hx_trunk", (0.5, 0.5, h), (HX + tx, -2 + tz, h / 2), (0.18, 0.12, 0.08))
    box("hx_crown", (2.8, 2.8, 2.8), (HX + tx, -2 + tz, h + 1.0), (0.07, 0.16, 0.08), bevel=0.25, kind="noise")
for fx in range(-8, 9):
    box("hx_fence", (0.15, 0.15, 1.0), (HX + fx * 1.0, -9.5, 0.5), (0.5, 0.48, 0.45))
box("hx_rail", (17, 0.1, 0.12), (HX, -9.5, 0.8), (0.5, 0.48, 0.45))
box("hx_moon", (3, 0.5, 3), (HX - 6, 45, 19), (0.95, 0.95, 1.0), bevel=0.3, emit=8)
light("hx_moon_sun", "SUN", (HX, 0, 30), 0.5, (0.55, 0.65, 1.0), 1.5, rot=(math.radians(55), 0, math.radians(-30)))
light("hx_fill", "AREA", (HX, -25, 6), 2500, (0.45, 0.55, 1.0), 20, rot=(math.radians(80), 0, 0), size_y=12)

# ------------------------------------------------------------------ bedroom (x≈0)
BW = (0.36, 0.42, 0.52)          # blue-grey walls
box("bd_floor", (5, 6.4, 0.1), (BX, 0.7, -0.05), (0.42, 0.28, 0.17), kind="noise")
box("bd_wall_b", (5, 0.1, 3), (BX, -2.55, 1.5), BW, kind="noise")
box("bd_wall_l", (0.1, 5, 3), (BX - 2.55, 0, 1.5), BW, kind="noise")
box("bd_wall_r", (0.1, 5, 3), (BX + 2.55, 0, 1.5), BW, kind="noise")
box("bd_wall_fL", (3.3, 0.1, 3), (BX - 0.9, 2.55, 1.5), BW, kind="noise")
box("bd_wall_fR", (0.85, 0.1, 3), (BX + 2.1, 2.55, 1.5), BW, kind="noise")
box("bd_wall_fT", (0.95, 0.1, 0.9), (BX + 1.2, 2.55, 2.55), BW, kind="noise")
box("bd_ceil", (5.2, 5.2, 0.1), (BX, 0, 3.0), (0.6, 0.6, 0.62))
door = box("bd_door", (0.9, 0.07, 2.04), (BX + 1.2, 2.52, 1.08), (0.55, 0.36, 0.22), bevel=0.015, kind="noise")
box("bd_knob", (0.08, 0.1, 0.08), (BX + 0.85, 2.46, 1.0), (0.8, 0.7, 0.3), kind="metal")
box("bd_frame", (1.1, 0.14, 0.1), (BX + 1.2, 2.5, 2.12), (0.8, 0.78, 0.75))
# hallway behind the door: warm light leaks under the door
box("hw_floor", (3, 2, 0.1), (BX + 1.2, 3.6, -0.05), (0.42, 0.28, 0.17))
box("hw_back", (3, 0.1, 3), (BX + 1.2, 4.6, 1.5), (0.4, 0.35, 0.3))
box("hw_ceil", (3, 2.2, 0.1), (BX + 1.2, 3.6, 3.0), (0.4, 0.35, 0.3))
box("hw_l", (0.1, 2.2, 3), (BX - 0.3, 3.6, 1.5), (0.4, 0.35, 0.3))
box("hw_r", (0.1, 2.2, 3), (BX + 2.7, 3.6, 1.5), (0.4, 0.35, 0.3))
light("hw_light", "AREA", (BX + 1.2, 3.4, 0.6), 160, (1, 0.7, 0.4), 1.0, rot=(math.radians(-90), 0, 0))
feet = [box("feet", (0.32, 0.5, 0.18), (BX + 1.02 + 0.36 * k, 2.95, -50), (0.05, 0.05, 0.05)) for k in range(2)]
# bed, nightstand, desk, rug, posters, window
box("bed_frame", (1.3, 2.4, 0.35), (BX - 1.8, -1.2, 0.18), (0.3, 0.2, 0.14), bevel=0.03)
box("bed_matt", (1.2, 2.3, 0.22), (BX - 1.8, -1.2, 0.46), (0.9, 0.9, 0.88), bevel=0.05)
box("bed_head", (1.3, 0.12, 1.0), (BX - 1.8, -2.42, 0.5), (0.3, 0.2, 0.14), bevel=0.03)
box("pillow", (0.9, 0.4, 0.16), (BX - 1.8, -2.05, 0.64), (0.85, 0.88, 0.95), bevel=0.06)
box("blanket", (1.34, 1.5, 0.42), (BX - 1.8, -0.5, 0.74), (0.2, 0.32, 0.6), bevel=0.06, kind="rough")
box("stand", (0.6, 0.5, 0.6), (BX - 0.85, -2.15, 0.3), (0.3, 0.2, 0.14), bevel=0.03)
box("clock", (0.3, 0.12, 0.16), (BX - 0.85, -2.1, 0.68), (0.05, 0.05, 0.05))
text("clock_t", "2:00", (BX - 0.85, -2.17, 0.68), (math.radians(90), 0, 0), 0.1, (1, 0.15, 0.1), emit=6)
box("desk", (1.4, 0.7, 0.08), (BX + 1.7, -2.1, 0.8), (0.5, 0.36, 0.24), bevel=0.02)
for lx in (-0.6, 0.6):
    box("desk_leg", (0.08, 0.6, 0.78), (BX + 1.7 + lx, -2.1, 0.39), (0.4, 0.28, 0.18))
box("monitor", (0.7, 0.06, 0.45), (BX + 1.7, -2.3, 1.15), (0.05, 0.05, 0.06), bevel=0.02)
box("rug", (2.0, 1.4, 0.02), (BX + 0.4, 0.4, 0.01), (0.55, 0.15, 0.15), kind="rough")
box("poster1", (0.8, 0.03, 1.1), (BX + 0.2, -2.49, 1.8), (0.85, 0.6, 0.2))
box("poster2", (0.03, 0.9, 0.7), (BX + 2.49, -0.6, 1.9), (0.2, 0.55, 0.7))
box("window", (0.05, 1.2, 1.1), (BX - 2.49, 1.2, 1.7), (0.35, 0.45, 0.8), emit=1.2)
box("win_bar", (0.06, 0.06, 1.1), (BX - 2.47, 1.2, 1.7), (0.8, 0.8, 0.8))
box("win_bar2", (0.06, 1.2, 0.06), (BX - 2.47, 1.2, 1.7), (0.8, 0.8, 0.8))
light("moonlight", "AREA", (BX - 2.3, 1.2, 1.7), 60, (0.5, 0.62, 1.0), 1.1, rot=(0, math.radians(-90), 0))
light("room_dim", "POINT", (BX, 0, 2.7), 12, (0.6, 0.7, 1.0), 1.0)

# ------------------------------------------------------------------ stairs (x≈200), descending toward -y
box("st_top", (2.0, 3.0, 0.1), (SX2, 1.2, -0.05), (0.42, 0.28, 0.17), kind="noise")
for i in range(12):
    box("step", (1.6, 0.38, 0.27), (SX2, -0.15 - i * 0.36, -0.13 - i * 0.27), (0.38, 0.25, 0.16), bevel=0.02)
box("st_wl", (0.1, 12, 7), (SX2 - 0.85, -3.5, -0.3), (0.42, 0.38, 0.34), kind="noise")
box("st_wr", (0.1, 12, 7), (SX2 + 0.85, -3.5, -0.3), (0.42, 0.38, 0.34), kind="noise")
box("st_rail", (0.08, 4.5, 0.08), (SX2 + 0.75, -2.0, 0.3), (0.3, 0.2, 0.14))
r = bpy.data.objects[-1] if False else None
box("st_bottom", (6, 6, 0.1), (SX2, -7.0, -3.35), (0.3, 0.2, 0.13), kind="noise")
box("st_ceil", (2, 14, 0.1), (SX2, -3.5, 3.0), (0.4, 0.37, 0.33))
box("st_back", (6, 0.1, 6), (SX2, -9.5, -0.3), (0.25, 0.22, 0.2), kind="noise")
box("st_bwl", (0.1, 6, 6), (SX2 - 3, -7, -0.3), (0.3, 0.27, 0.24))
box("st_bwr", (0.1, 6, 6), (SX2 + 3, -7, -0.3), (0.3, 0.27, 0.24))
box("st_win", (1.2, 0.05, 1.4), (SX2 + 1.6, -9.44, -1.2), (0.35, 0.45, 0.8), emit=0.8)
light("st_moon", "AREA", (SX2 + 1.6, -9.2, -1.2), 160, (0.5, 0.6, 1.0), 1.2, rot=(math.radians(90), 0, 0))
box("st_bulb", (0.25, 0.25, 0.12), (SX2, 1.0, 2.9), (1, 0.75, 0.45), emit=6)
light("st_bulb_l", "POINT", (SX2, 1.0, 2.7), 110, (1, 0.72, 0.42), 0.2)
light("st_fill", "POINT", (SX2, -3.8, -1.2), 25, (0.55, 0.65, 1.0), 0.8)
box("bag", (0.5, 0.35, 0.5), (SX2 - 0.5, -5.4, -3.05), (0.75, 0.62, 0.42), bevel=0.04)

# ------------------------------------------------------------------ phone close-up (x≈400)
box("ph_body", (0.82, 0.1, 1.62), (PX2, 0, 1.5), (0.04, 0.04, 0.05), bevel=0.06)
box("ph_screen", (0.74, 0.02, 1.5), (PX2, -0.055, 1.5), (0.05, 0.06, 0.1), emit=1.0)
text("ph_name", "Mom", (PX2, -0.07, 2.1), (math.radians(90), 0, 0), 0.09, (1, 1, 1), emit=3)
box("ph_bar", (0.74, 0.012, 0.16), (PX2, -0.068, 2.1), (0.12, 0.13, 0.18), emit=1.0)
text("ph_time", "2:07 AM", (PX2, -0.07, 2.2), (math.radians(90), 0, 0), 0.05, (0.8, 0.8, 0.8), emit=2)
bub1 = empty("bub1", (PX2, -0.075, -50))
box("b1", (0.68, 0.012, 0.2), (0, 0, 0), (0.25, 0.27, 0.32), bub1, emit=1.4)
text("b1t", "I'm still at work.\nDon't go downstairs.", (0, -0.008, 0), (math.radians(90), 0, 0), 0.048, (1, 1, 1), bub1, emit=3)
bub2 = empty("bub2", (PX2, -0.075, -50))
box("b2", (0.68, 0.012, 0.2), (0, 0, 0), (0.25, 0.27, 0.32), bub2, emit=1.4)
text("b2t", "I'm home, sweetie.\nWhy is the door locked?", (0, -0.008, 0), (math.radians(90), 0, 0), 0.048, (1, 1, 1), bub2, emit=3)
for sx in (-1, 1):
    box("ph_hand", (0.22, 0.3, 0.75), (PX2 + 0.47 * sx, 0.05, 1.2), (0.86, 0.66, 0.5), bevel=0.08)
for k in range(7):
    box("bokeh", (0.3, 0.05, 0.3), (PX2 + random.uniform(-3, 3), 7, random.uniform(0, 4)),
        random.choice([(1, 0.6, 0.3), (0.4, 0.5, 1.0)]), emit=4)
light("ph_fill", "POINT", (PX2, -1.2, 1.6), 6, (0.6, 0.7, 1.0), 0.5)

# ------------------------------------------------------------------ characters
kid = Char("kid", shirt=(0.16, 0.42, 0.3), pants=(0.3, 0.3, 0.34), hair=(0.07, 0.05, 0.04))
thing = Char("thing", shirt=(0.72, 0.32, 0.48), pants=(0.12, 0.1, 0.12), hair=(0.04, 0.035, 0.035),
             skin=(0.55, 0.56, 0.54), long_hair=True)
thing.root.scale = (1.0, 1.0, 1.42)
for a in thing.arms:
    a.scale = (1, 1, 1.55)
glow = mat((1, 1, 1), None, 9)
black = mat((0.0, 0.0, 0.0))
for e in thing.eyes:
    for c in e.children:
        c.data.materials[0] = glow if c in thing.pupils else black
for p in thing.pupils:
    p.scale = (0.75, 1, 0.75)
for b in thing.brows:
    b.scale = (0.01, 0.01, 0.01)
for c in thing.m_s.children:
    c.data.materials[0] = mat((0.95, 0.95, 0.9), None, 2.5)
thing.m_s.scale = (1.9, 1, 1.3)
thing.face(1, "s")
thing.head.rotation_euler = (0, 0.28, 0)
light("thing_eyes", "POINT", (0, -0.5, 0.4), 3, (1, 1, 1), 0.1).parent = thing.head
# phone in the kid's hands (glows on his face)
kphone = box("kphone", (0.3, 0.04, 0.5), (0, -0.8, 1.45), (0.04, 0.04, 0.05), kid.root, bevel=0.02)
box("kscreen", (0.26, 0.01, 0.44), (0, 0.025, 0), (0.6, 0.75, 1.0), kphone, emit=2.5)
light("kphone_l", "POINT", (0, 0.35, 0.15), 6, (0.6, 0.75, 1.0), 0.1).parent = kphone

# ------------------------------------------------------------------ shots
# 1 house exterior, slow push toward the one lit window
cam("ext_house", 30, [(0.0, (HX - 1, -24, 3.2), (HX + 1.2, 0, 4.0)), (1.0, (HX + 0.5, -15.5, 4.2), (HX + 2.0, -3.5, 4.5))])

# 2 bedroom: kid sitting up in bed with his phone
kid.place(fr("bed"), (BX - 1.8, -1.45, -0.3), math.pi)
for l in kid.legs:
    key(l, "rotation_euler", fr("bed"), (-math.pi / 2, 0, 0), "CONSTANT")
for a in kid.arms:
    key(a, "rotation_euler", fr("bed"), (-1.05, 0, 0), "CONSTANT")
key(kid.head, "rotation_euler", fr("bed"), (0.15, 0, 0))
key(kid.head, "rotation_euler", fr("bed", 0.55), (0.15, 0, 0))
key(kid.head, "rotation_euler", fr("bed", 0.75), (0, 0, -0.55))
kid.face(fr("bed", 0.6), "o")
cam("bed", 34, [(0.0, (BX - 0.3, 1.9, 2.3), (BX - 1.8, -1.4, 1.75)), (1.0, (BX - 0.6, 1.5, 2.2), (BX - 1.8, -1.45, 1.85))])

# 3 the stairs, empty, the voice calls from below
thing.place(1, (SX2, -6.3, -200), math.pi)
cam("stairs_empty", 24, [(0.0, (SX2 + 0.1, 0.9, 1.55), (SX2, -6.0, -2.4)), (1.0, (SX2 + 0.05, 0.6, 1.5), (SX2, -6.2, -2.6))])

# 4 phone text 1
key(bub1, "location", fr("phone1"), (PX2, -0.075, -50), "CONSTANT")
key(bub1, "location", fr("phone1", 0.42), (PX2, -0.075, 1.75), "CONSTANT")
cam("phone1", 50, [(0.0, (PX2, -2.3, 1.6), (PX2, 0, 1.6)), (1.0, (PX2, -1.95, 1.7), (PX2, 0, 1.75))])

# 5 the thing at the bottom of the stairs
thing.place(fr("stairs_thing"), (SX2, -6.3, -3.3), math.pi)
cam("stairs_thing", 24, [(0.0, (SX2 + 0.05, 0.6, 1.5), (SX2, -6.2, -2.6)), (1.0, (SX2, 0.1, 1.35), (SX2, -6.3, -1.8))])

# 6 close: way too tall
cam("thing_close", 30, [(0.0, (SX2 + 0.35, -3.1, -2.2), (SX2, -6.3, -0.3)), (1.0, (SX2 + 0.3, -3.5, -2.1), (SX2, -6.3, -0.15))])
key(thing.head, "rotation_euler", fr("thing_close", 0.2), (0, 0.28, 0))
key(thing.head, "rotation_euler", fr("thing_close", 0.7), (0, -0.2, 0))

# 7 back in the room, back against the locked door
kid.place(fr("run_lock"), (BX + 1.2, 2.05, 0), 0.0)
for l in kid.legs:
    key(l, "rotation_euler", fr("run_lock"), (0, 0, 0), "CONSTANT")
for a in kid.arms:
    key(a, "rotation_euler", fr("run_lock"), (-1.0, 0, 0), "CONSTANT")
key(kid.head, "rotation_euler", fr("run_lock"), (0, 0, 0), "CONSTANT")
kid.face(fr("run_lock"), "o")
kid.scared(1, False)
kid.scared(fr("run_lock"), True)
kphone.hide_render = False
for k in range(0, 12):
    f = fr("run_lock", k / 12)
    key(kid.root, "scale", f, (1, 1, 1.0 if k % 2 else 1.015))
cam("run_lock", 30, [(0.0, (BX - 0.9, -1.0, 2.0), (BX + 1.2, 2.0, 1.85)), (1.0, (BX - 0.5, -0.5, 1.95), (BX + 1.2, 2.0, 1.95))])

# 8 knock knock knock (low on the door, light under it, feet appear)
for k, ft in enumerate(feet):
    key(ft, "location", fr("knock"), (BX + 1.02 + 0.36 * k, 2.95, 0.09), "CONSTANT")
for frac in (0.22, 0.36, 0.50):
    key(door, "rotation_euler", fr("knock", frac) - 1, (0, 0, 0))
    key(door, "rotation_euler", fr("knock", frac) + 1, (0.012, 0, 0))
    key(door, "rotation_euler", fr("knock", frac) + 4, (0, 0, 0))
kid.place(fr("knock"), (BX - 0.6, 1.0, 0), math.radians(-150))
cam("knock", 24, [(0.0, (BX + 0.75, 0.6, 0.42), (BX + 1.2, 2.5, 0.35)), (1.0, (BX + 0.85, 0.95, 0.4), (BX + 1.2, 2.5, 0.35))])

# 9 phone text 2
key(bub1, "location", fr("phone2"), (PX2, -0.075, 1.75), "CONSTANT")
key(bub2, "location", fr("phone2"), (PX2, -0.075, -50), "CONSTANT")
key(bub2, "location", fr("phone2", 0.3), (PX2, -0.075, 1.48), "CONSTANT")
cam("phone2", 50, [(0.0, (PX2, -2.1, 1.65), (PX2, 0, 1.65)), (1.0, (PX2, -1.75, 1.6), (PX2, 0, 1.55))])

scene.frame_start = 1
scene.frame_end = int(round(T["total"] * FPS))
F_END = scene.frame_end

SHAKE = {"run_lock": 0.02, "knock": 0.012, "thing_close": 0.03}
for sid, c in cams.items():
    ad = c.animation_data
    if ad and ad.action:
        for fc in ad.action.fcurves:
            if fc.data_path == "location":
                m = fc.modifiers.new("NOISE")
                m.scale = 40
                m.strength = SHAKE.get(sid, 0.015)
                m.phase = random.uniform(0, 100)
for sid, tgt_obj, fst in (("bed", kid.head, 2.4), ("phone1", bub1, 2.0), ("phone2", bub2, 2.0), ("run_lock", kid.head, 2.4), ("knock", door, 2.0)):
    cd = cams[sid].data
    cd.dof.use_dof = True
    cd.dof.focus_object = tgt_obj
    cd.dof.aperture_fstop = fst
kid.blinks(1, F_END)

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
