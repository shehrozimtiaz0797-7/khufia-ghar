"""Nobody Leaves: cartoon 3D school set + characters built from code in Blender (no downloaded assets),
animated from the story + voice timing. Run:
  blender -b -P scene.py -- story.json timing.json out_dir [--preview] [--range a b]
Each story segment is one shot; its length = voice + pause. Vertical 9:16, rendered 540x960 (upscaled in compose).
"""
import bpy, math, json, sys, os, random
from mathutils import Vector, Euler

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
STORY = json.load(open(argv[0]))
TIMING = json.load(open(argv[1]))
OUT = argv[2] if len(argv) > 2 else "frames"
PREVIEW = "--preview" in argv
RANGE = None
if "--range" in argv:
    k = argv.index("--range"); RANGE = (int(argv[k + 1]), int(argv[k + 2]))
SAMPLES = 10
if "--samples" in argv:
    SAMPLES = int(argv[argv.index("--samples") + 1])
os.makedirs(OUT, exist_ok=True)
random.seed(11)
FPS = TIMING.get("fps", 24)

scn = bpy.context.scene
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
scn.render.engine = "CYCLES"
scn.cycles.device = "CPU"
scn.cycles.samples = 6 if PREVIEW else SAMPLES
scn.cycles.use_denoising = True
try:
    scn.cycles.denoiser = "OPENIMAGEDENOISE"
except Exception:
    pass
scn.cycles.max_bounces = 3
scn.cycles.diffuse_bounces = 2
scn.cycles.glossy_bounces = 1
scn.cycles.transparent_max_bounces = 2
scn.render.resolution_x, scn.render.resolution_y = 720, 1280
scn.render.resolution_percentage = 75
scn.render.fps = FPS
for vt in ("AgX", "Filmic", "Standard"):
    try:
        scn.view_settings.view_transform = vt
        break
    except Exception:
        pass
for lk in ("AgX - Punchy", "AgX - Medium High Contrast", "Medium High Contrast"):
    try:
        scn.view_settings.look = lk
        break
    except Exception:
        pass
world = bpy.data.worlds.new("w"); scn.world = world
world.use_nodes = True
BG = world.node_tree.nodes["Background"]
BG.inputs[0].default_value = (0.35, 0.42, 0.62, 1)
BG.inputs[1].default_value = 0.25


# ---------------------------------------------------------------- materials and shapes
def mat(name, color, rough=0.7, emit=None, noise=None):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    if emit:
        key = "Emission Color" if "Emission Color" in b.inputs else "Emission"
        b.inputs[key].default_value = (*emit[0], 1)
        b.inputs["Emission Strength"].default_value = emit[1]
    if noise:
        tex = nt.nodes.new("ShaderNodeTexNoise")
        tex.inputs["Scale"].default_value = noise[0]
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].color = (*[c * noise[1] for c in color], 1)
        ramp.color_ramp.elements[1].color = (*color, 1)
        nt.links.new(tex.outputs["Fac"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    return m


def emis(m):
    return m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]


def box(name, loc, size, m, parent=None, bevel=0.0, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(location=loc, rotation=rot)
    o = bpy.context.object
    o.name = name
    o.scale = (size[0] / 2, size[1] / 2, size[2] / 2)
    bpy.ops.object.transform_apply(scale=True)
    if bevel:
        bv = o.modifiers.new("b", "BEVEL"); bv.width = bevel; bv.segments = 3
    o.data.materials.append(m)
    if parent:
        o.parent = parent
    return o


def cyl(name, loc, r, depth, m, rot=(0, 0, 0), parent=None, verts=24):
    bpy.ops.mesh.primitive_cylinder_add(location=loc, radius=r, depth=depth, rotation=rot, vertices=verts)
    o = bpy.context.object; o.name = name; o.data.materials.append(m)
    bpy.ops.object.shade_smooth()
    if parent:
        o.parent = parent
    return o


def sphere(name, loc, r, m, parent=None, scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(location=loc, radius=r, segments=32, ring_count=16)
    o = bpy.context.object; o.name = name; o.scale = scale; o.data.materials.append(m)
    bpy.ops.object.shade_smooth()
    if parent:
        o.parent = parent
    return o


def torus(name, loc, r1, r2, m, parent=None, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_torus_add(location=loc, major_radius=r1, minor_radius=r2, rotation=rot, major_segments=32, minor_segments=8)
    o = bpy.context.object; o.name = name; o.data.materials.append(m)
    bpy.ops.object.shade_smooth()
    if parent:
        o.parent = parent
    return o


def empty(name, loc, parent=None):
    o = bpy.data.objects.new(name, None)
    scn.collection.objects.link(o)
    o.location = loc
    if parent:
        o.parent = parent
    return o


def text(body, loc, size, m, rot=(math.pi / 2, 0, 0), parent=None):
    bpy.ops.object.text_add(location=loc, rotation=rot)
    o = bpy.context.object
    o.data.body = body
    o.data.size = size
    o.data.align_x = "CENTER"
    o.data.extrude = 0.004
    o.data.materials.append(m)
    if parent:
        o.parent = parent
    return o


def key(o, path, f, val):
    setattr(o, path, val)
    o.keyframe_insert(data_path=path, frame=f)


# ---------------------------------------------------------------- the classroom (x -4.5..4.5, y -3.5..4.5) + hallway (x 4.5..7.3)
M = {
    "floor": mat("floor", (0.62, 0.66, 0.72), 0.55, noise=(18, 0.9)),
    "wall": mat("wall", (0.86, 0.82, 0.70), 0.9, noise=(9, 0.95)),
    "wall_low": mat("wall_low", (0.38, 0.52, 0.62), 0.8),
    "board": mat("board", (0.10, 0.28, 0.20), 0.9, noise=(6, 0.8)),
    "chalk": mat("chalk", (0.95, 0.95, 0.92), 0.9, emit=((0.9, 0.9, 0.85), 0.25)),
    "wood": mat("wood", (0.62, 0.42, 0.24), 0.6, noise=(5, 0.8)),
    "metal": mat("metal", (0.25, 0.27, 0.30), 0.4),
    "chair": mat("chair", (0.20, 0.38, 0.75), 0.5),
    "door": mat("door", (0.58, 0.40, 0.24), 0.6, noise=(4, 0.8)),
    "white": mat("white", (0.95, 0.95, 0.93), 0.5),
    "black": mat("black", (0.02, 0.02, 0.025), 0.6),
    "locker": mat("locker", (0.22, 0.36, 0.62), 0.45),
    "hall_floor": mat("hall_floor", (0.55, 0.55, 0.58), 0.35, noise=(12, 0.85)),
    "panel": mat("panel", (1, 1, 1), 0.3, emit=((1.0, 0.97, 0.9), 6.0)),
    "hall_panel": mat("hall_panel", (1, 1, 1), 0.3, emit=((0.95, 0.97, 1.0), 6.0)),
    "window": mat("window", (0.5, 0.65, 0.9), 0.1, emit=((0.55, 0.7, 1.0), 2.0)),
    "door_glass": mat("door_glass", (0.3, 0.35, 0.4), 0.1, emit=((0.6, 0.65, 0.7), 0.6)),
    "exit": mat("exit", (0.9, 0.05, 0.05), 0.3, emit=((1.0, 0.05, 0.03), 8.0)),
    "exit_txt": mat("exit_txt", (1, 1, 1), 0.3, emit=((1.0, 0.9, 0.9), 6.0)),
    "clockface": mat("clockface", (0.97, 0.97, 0.95), 0.4),
}
box("floor", (0, 0.5, -0.05), (9.0, 8.0, 0.1), M["floor"])
box("ceiling", (0, 0.5, 3.05), (9.0, 8.0, 0.1), M["white"])
box("back_wall", (0, 4.5, 1.5), (9.0, 0.15, 3.0), M["wall"])
box("back_wall_low", (0, 4.42, 0.45), (9.0, 0.02, 0.9), M["wall_low"])
box("left_wall", (-4.5, 0.5, 1.5), (0.15, 8.0, 3.0), M["wall"])
box("left_wall_low", (-4.42, 0.5, 0.45), (0.02, 8.0, 0.9), M["wall_low"])
# right wall with the door gap (door at y 2.1..3.1)
box("right_wall_a", (4.5, -0.75, 1.5), (0.15, 5.5, 3.0), M["wall"])
box("right_wall_b", (4.5, 3.8, 1.5), (0.15, 1.4, 3.0), M["wall"])
box("right_wall_top", (4.5, 2.6, 2.6), (0.15, 1.0, 0.8), M["wall"])
box("right_wall_low", (4.42, -0.75, 0.45), (0.02, 5.5, 0.9), M["wall_low"])
for i, wy in enumerate((-1.6, 1.4)):
    box(f"window{i}", (-4.43, wy, 1.75), (0.02, 1.6, 1.2), M["window"])
    box(f"window_bar{i}", (-4.41, wy, 1.75), (0.03, 0.05, 1.2), M["white"])
    box(f"window_bar_h{i}", (-4.41, wy, 1.75), (0.03, 1.6, 0.05), M["white"])
box("rear_wall", (0, -3.5, 1.5), (9.0, 0.15, 3.0), M["wall"])
box("rear_wall_low", (0, -3.42, 0.45), (9.0, 0.02, 0.9), M["wall_low"])
box("cork", (-1.0, -3.41, 1.7), (2.6, 0.03, 1.1), mat("cork", (0.6, 0.42, 0.25), 0.9, noise=(30, 0.8)))
for i, (px, c) in enumerate(((-1.8, (0.9, 0.3, 0.3)), (-1.1, (0.3, 0.6, 0.9)), (-0.3, (0.95, 0.85, 0.3)))):
    box(f"poster{i}", (px, -3.39, 1.75), (0.45, 0.01, 0.6), mat(f"poster{i}", c, 0.8))
box("cabinet", (2.6, -3.15, 0.6), (1.6, 0.5, 1.2), M["locker"], bevel=0.01)
# chalkboard + text
box("board", (0, 4.42, 1.65), (3.8, 0.04, 1.25), M["board"])
box("board_frame", (0, 4.43, 1.0), (3.9, 0.08, 0.06), M["wood"])
text("DETENTION", (0, 4.39, 1.85), 0.32, M["chalk"])
text("3:00 - 4:00   NO TALKING", (0, 4.39, 1.42), 0.17, M["chalk"])
# clock above the board, right side (hands on pivots)
clk = empty("clock", (2.9, 4.41, 2.4))
cyl("clock_face", (0, 0, 0), 0.26, 0.04, M["clockface"], rot=(math.pi / 2, 0, 0), parent=clk, verts=40)
torus("clock_rim", (0, -0.02, 0), 0.27, 0.025, M["black"], parent=clk, rot=(math.pi / 2, 0, 0))
for i in range(12):
    a = i / 12 * 2 * math.pi
    box(f"tick{i}", (math.sin(a) * 0.21, -0.025, math.cos(a) * 0.21), (0.015, 0.01, 0.05), M["black"], parent=clk,
        rot=(0, a, 0))
hour = empty("hour_hand", (0, -0.03, 0), clk)
box("hour_bar", (0, 0, 0.06), (0.025, 0.01, 0.13), M["black"], parent=hour)
minute = empty("minute_hand", (0, -0.035, 0), clk)
box("minute_bar", (0, 0, 0.09), (0.016, 0.01, 0.19), M["black"], parent=minute)


def set_clock(f, hh, mm):
    key(minute, "rotation_euler", f, Euler((0, math.radians(mm * 6), 0)))
    key(hour, "rotation_euler", f, Euler((0, math.radians((hh % 12) * 30 + mm * 0.5), 0)))


# teacher desk
box("t_desk_top", (-2.4, 3.3, 0.78), (1.6, 0.8, 0.06), M["wood"], bevel=0.01)
box("t_desk_body", (-2.4, 3.55, 0.4), (1.6, 0.3, 0.76), M["wood"])
box("t_desk_book", (-2.6, 3.2, 0.84), (0.35, 0.25, 0.06), mat("book", (0.7, 0.15, 0.15), 0.6))
# student desks + chairs (4 x 3)
DESKS = []
for cx in (-2.4, -0.8, 0.8, 2.4):
    for cy in (1.6, 0.1, -1.4):
        box("desk", (cx, cy, 0.72), (1.0, 0.6, 0.05), M["wood"], bevel=0.01)
        for dx in (-0.45, 0.45):
            box("desk_leg", (cx + dx, cy, 0.36), (0.04, 0.5, 0.72), M["metal"])
        box("seat", (cx, cy - 0.58, 0.45), (0.46, 0.42, 0.05), M["chair"], bevel=0.01)
        box("seat_back", (cx, cy - 0.8, 0.72), (0.46, 0.04, 0.42), M["chair"], bevel=0.01)
        for dx in (-0.2, 0.2):
            for dy in (-0.75, -0.4):
                box("seat_leg", (cx + dx, cy + dy, 0.22), (0.03, 0.03, 0.45), M["metal"])
        DESKS.append((cx, cy))
for i, px in enumerate((-2.0, 2.0)):
    for py in (-0.8, 2.6):
        box(f"panel{i}{py}", (px, py, 2.99), (1.2, 0.6, 0.02), M["panel"])
# door on a hinge at (4.5, 2.1); swings into the hallway; small window + handle on a pivot
door_hinge = empty("door_hinge", (4.5, 2.1, 0))
box("door", (0.0, 0.5, 1.05), (0.06, 0.98, 2.1), M["door"], parent=door_hinge, bevel=0.01)
box("door_window", (-0.035, 0.5, 1.6), (0.01, 0.3, 0.45), M["door_glass"], parent=door_hinge)
box("door_window_o", (0.035, 0.5, 1.6), (0.01, 0.3, 0.45), M["door_glass"], parent=door_hinge)
handle = empty("handle", (-0.06, 0.85, 1.0), door_hinge)
box("handle_bar", (0, -0.07, 0), (0.04, 0.16, 0.03), M["metal"], parent=handle)
cyl("handle_rose", (0, 0, 0), 0.035, 0.03, M["metal"], rot=(0, math.pi / 2, 0), parent=handle)
for y in (2.06, 3.14):
    box("door_frame", (4.47, y, 1.08), (0.18, 0.06, 2.16), M["white"])
box("door_frame_t", (4.47, 2.6, 2.17), (0.18, 1.14, 0.06), M["white"])
# exit sign above the door (inside)
box("exit_box", (4.4, 2.6, 2.45), (0.06, 0.55, 0.2), M["exit"])
text("EXIT", (4.36, 2.6, 2.41), 0.11, M["exit_txt"], rot=(math.pi / 2, 0, -math.pi / 2))

# hallway outside: x 4.6..7.3, y -6..20
box("hall_floor", (5.95, 7.0, -0.05), (2.8, 26.0, 0.1), M["hall_floor"])
box("hall_ceiling", (5.95, 7.0, 3.05), (2.8, 26.0, 0.1), M["white"])
box("hall_wall_r", (7.35, 7.0, 1.5), (0.15, 26.0, 3.0), M["wall"])
box("hall_end", (5.95, 20.0, 1.5), (2.8, 0.15, 3.0), M["wall"])
box("hall_far_door_l", (5.5, 19.9, 1.05), (0.85, 0.06, 2.1), M["metal"])
box("hall_far_door_r", (6.4, 19.9, 1.05), (0.85, 0.06, 2.1), M["metal"])
box("hall_exit", (5.95, 19.88, 2.4), (0.6, 0.06, 0.22), M["exit"])
text("EXIT", (5.95, 19.84, 2.36), 0.12, M["exit_txt"], rot=(math.pi / 2, 0, math.pi))
for side_x, rot in ((7.25, -math.pi / 2), (4.65, math.pi / 2)):
    for j in range(36):
        y = -4.5 + j * 0.62
        if side_x < 5 and 1.9 < y < 3.4:
            continue  # the classroom door
        box("locker", (side_x, y, 0.95), (0.3, 0.58, 1.9), M["locker"], bevel=0.008)
        box("locker_vent", (side_x + (-0.16 if side_x > 6 else 0.16), y, 1.65), (0.01, 0.3, 0.12), M["metal"])
for j in range(7):
    box("hall_panel", (5.95, -2 + j * 3.4, 2.99), (0.8, 1.4, 0.02), M["hall_panel"])

# ---------------------------------------------------------------- lights
def area(name, loc, size, energy, color, rot=(0, 0, 0)):
    bpy.ops.object.light_add(type="AREA", location=loc, rotation=rot)
    o = bpy.context.object; o.name = name; o.data.size = size; o.data.energy = energy; o.data.color = color
    return o


def point(name, loc, energy, color, soft=0.2):
    bpy.ops.object.light_add(type="POINT", location=loc)
    o = bpy.context.object; o.name = name; o.data.energy = energy; o.data.color = color; o.data.shadow_soft_size = soft
    return o


L = {
    "ceil": area("ceil", (0, 0.6, 2.9), 6.0, 900, (1.0, 0.95, 0.86)),
    "win": area("win", (-4.2, 0.0, 1.8), 3.0, 250, (0.75, 0.85, 1.0), rot=(0, math.radians(90), 0)),
    "fill": area("fill", (0, -3.2, 2.2), 6.0, 160, (0.8, 0.85, 1.0), rot=(math.radians(75), 0, 0)),
    "hall": area("hall", (5.95, 8.0, 2.9), 4.0, 900, (0.95, 0.97, 1.0)),
    "exit_in": point("exit_in", (4.1, 2.6, 2.3), 0, (1.0, 0.08, 0.05), 0.3),
    "exit_far": point("exit_far", (5.95, 19.4, 2.2), 0, (1.0, 0.08, 0.05), 0.3),
    "fig_rim": point("fig_rim", (5.95, 16.0, 2.4), 0, (1.0, 0.1, 0.06), 0.4),
    "moon": area("moon", (-4.0, 0.5, 2.0), 3.0, 0, (0.35, 0.45, 1.0), rot=(0, math.radians(90), 0)),
}
MODES = {  # light energies + emission strengths
    "day": dict(fig_rim=0, ceil=900, win=250, fill=160, hall=900, exit_in=0, exit_far=0, moon=0, panel=6, hall_panel=6, window=2.0, bg=0.25),
    "evening": dict(fig_rim=0, ceil=520, win=120, fill=110, hall=600, exit_in=8, exit_far=10, moon=0, panel=4, hall_panel=4, window=0.8, bg=0.12),
    "flicker": dict(fig_rim=0, ceil=520, win=60, fill=80, hall=500, exit_in=20, exit_far=20, moon=20, panel=4, hall_panel=3, window=0.4, bg=0.08),
    "dark": dict(fig_rim=45, ceil=0, win=0, fill=14, hall=0, exit_in=60, exit_far=70, moon=70, panel=0, hall_panel=0, window=0.25, bg=0.03),
}
WINDOW_COLOR = {"day": (0.55, 0.7, 1.0), "evening": (1.0, 0.55, 0.3), "flicker": (0.25, 0.3, 0.6), "dark": (0.15, 0.2, 0.5)}


def set_light(f, mode):
    v = MODES[mode]
    for k, o in L.items():
        key(o.data, "energy", f, v[k])
    for k in ("panel", "hall_panel", "window"):
        s = emis(M[k]); s.default_value = v[k]; s.keyframe_insert("default_value", frame=f)
    BG.inputs[1].default_value = v["bg"]; BG.inputs[1].keyframe_insert("default_value", frame=f)
    wc = M["window"].node_tree.nodes["Principled BSDF"]
    ck = "Emission Color" if "Emission Color" in wc.inputs else "Emission"
    wc.inputs[ck].default_value = (*WINDOW_COLOR[mode], 1); wc.inputs[ck].keyframe_insert("default_value", frame=f)


def flicker(f0, f1):
    f = f0
    while f < f1:
        on = random.random() < 0.55
        for k, val in (("ceil", 520 if on else 15), ("hall", 500 if on else 10)):
            key(L[k].data, "energy", f, val)
        s = emis(M["panel"]); s.default_value = 4 if on else 0.1; s.keyframe_insert("default_value", frame=f)
        f += random.randint(2, 7)


# ---------------------------------------------------------------- characters: cartoon people built from shapes
SKINS = {"dark": (0.36, 0.22, 0.14), "light": (0.95, 0.78, 0.66), "tan": (0.86, 0.64, 0.48)}


def make_person(name, skin, top, legs, hair, style="short", glasses=False, mustache=False, scale=1.0, faceless=False):
    SK = mat(f"skin_{name}", SKINS.get(skin, skin), 0.6)
    TOP = mat(f"top_{name}", top, 0.75)
    LEG = mat(f"leg_{name}", legs, 0.75)
    HAIR = mat(f"hair_{name}", hair, 0.85)
    SHOE = mat("shoe", (0.12, 0.12, 0.14), 0.6)
    root = empty(f"{name}_root", (0, 0, 0))
    root.scale = (scale, scale, scale)
    hips = empty(f"{name}_hips", (0, 0, 0.95), root)
    box(f"{name}_pelvis", (0, 0, 0), (0.36, 0.22, 0.2), LEG, hips, 0.06)
    chest = empty(f"{name}_chest", (0, 0, 0.1), hips)
    box(f"{name}_torso", (0, 0, 0.3), (0.46, 0.28, 0.55), TOP, chest, 0.1)
    neck = empty(f"{name}_neck", (0, 0, 0.6), chest)
    cyl(f"{name}_neckc", (0, 0, 0.04), 0.06, 0.1, SK if not faceless else TOP, parent=neck)
    head = empty(f"{name}_head", (0, 0, 0.1), neck)
    sphere(f"{name}_skull", (0, 0, 0.2), 0.23, SK if not faceless else TOP, head, scale=(1, 0.95, 1.05))
    eyes, mouth = [], None
    if not faceless:
        for ex in (-0.085, 0.085):
            e = empty(f"{name}_eyep", (ex, -0.19, 0.24), head)
            sphere(f"{name}_eyew", (0, 0, 0), 0.075, mat("eyewhite", (0.98, 0.98, 0.98), 0.3), e, scale=(1, 0.55, 1.12))
            sphere(f"{name}_pupil", (0, -0.035, 0), 0.034, mat("pupil", (0.02, 0.02, 0.02), 0.2), e, scale=(1, 0.5, 1.1))
            eyes.append(e)
        mouth = sphere(f"{name}_mouth", (0, -0.215, 0.09), 0.035, mat("mouth", (0.25, 0.05, 0.06), 0.6), head, scale=(1.4, 0.4, 0.35))
        sphere(f"{name}_nose", (0, -0.235, 0.17), 0.028, SK, head)
        if glasses:
            G = mat("glasses", (0.08, 0.08, 0.1), 0.4)
            for ex in (-0.085, 0.085):
                torus(f"{name}_glass", (ex, -0.215, 0.24), 0.085, 0.012, G, parent=head, rot=(math.pi / 2, 0, 0))
            box(f"{name}_bridge", (0, -0.22, 0.25), (0.04, 0.01, 0.015), G, parent=head)
        if mustache:
            sphere(f"{name}_must", (0, -0.225, 0.125), 0.05, HAIR, head, scale=(1.6, 0.5, 0.45))
    # hair
    if style == "curly":
        sphere(f"{name}_hair", (0, 0.02, 0.29), 0.235, HAIR, head, scale=(1.02, 1.0, 0.72))
        for a in range(10):
            ang = a / 10 * 2 * math.pi
            sphere(f"{name}_curl", (math.sin(ang) * 0.17, 0.04 + math.cos(ang) * 0.13, 0.38), 0.07, HAIR, head)
    elif style == "bun":
        sphere(f"{name}_hair", (0, 0.03, 0.27), 0.245, HAIR, head, scale=(1.03, 1.02, 0.78))
        sphere(f"{name}_bun", (0, 0.1, 0.5), 0.1, HAIR, head)
        sphere(f"{name}_hairback", (0, 0.12, 0.12), 0.2, HAIR, head, scale=(1.05, 0.6, 0.9))
    elif style == "short":
        sphere(f"{name}_hair", (0, 0.03, 0.28), 0.24, HAIR, head, scale=(1.02, 1.0, 0.7))
    parts = {"root": root, "hips": hips, "chest": chest, "neck": neck, "head": head, "eyes": eyes, "mouth": mouth, "scale": scale}
    for side, sx in (("L", -1), ("R", 1)):
        sh = empty(f"{name}_sh{side}", (sx * 0.29, 0, 0.5), chest)
        sphere(f"{name}_shj", (0, 0, 0), 0.08, TOP, sh)
        cyl(f"{name}_uarm", (0, 0, -0.17), 0.07, 0.32, TOP, parent=sh)
        el = empty(f"{name}_el{side}", (0, 0, -0.33), sh)
        cyl(f"{name}_farm", (0, 0, -0.14), 0.062, 0.27, TOP, parent=el)
        sphere(f"{name}_hand", (0, 0, -0.31), 0.07, SK if not faceless else TOP, el, scale=(0.85, 0.7, 1.05))
        hp = empty(f"{name}_hip{side}", (sx * 0.1, 0, -0.06), hips)
        cyl(f"{name}_thigh", (0, 0, -0.22), 0.085, 0.42, LEG, parent=hp)
        kn = empty(f"{name}_kn{side}", (0, 0, -0.43), hp)
        cyl(f"{name}_shin", (0, 0, -0.2), 0.075, 0.38, LEG, parent=kn)
        box(f"{name}_foot", (0, -0.07, -0.42), (0.13, 0.28, 0.1), SHOE, kn, 0.03)
        parts[f"sh{side}"], parts[f"el{side}"], parts[f"hip{side}"], parts[f"kn{side}"] = sh, el, hp, kn
    return parts


CAST = {
    "NOAH": make_person("NOAH", "dark", (0.82, 0.12, 0.12), (0.18, 0.25, 0.45), (0.05, 0.04, 0.04), "curly", scale=0.78),
    "MAYA": make_person("MAYA", "light", (0.95, 0.72, 0.15), (0.2, 0.2, 0.3), (0.45, 0.2, 0.1), "bun", glasses=True, scale=0.76),
    "HARLOW": make_person("HARLOW", "tan", (0.42, 0.30, 0.20), (0.2, 0.2, 0.22), (0.6, 0.6, 0.6), "short", mustache=True, scale=1.0),
    "FIGURE": make_person("FIGURE", (0.01, 0.01, 0.01), (0.01, 0.01, 0.012), (0.01, 0.01, 0.012), (0.01, 0.01, 0.01), "none",
                          scale=1.35, faceless=True),
}
# where everyone is (x, y, facing degrees: 0 = faces -y, 180 = faces +y, 90 = faces +x)
STATE = {
    "NOAH": {"pos": (0.8, -0.48), "face": 180, "sit": True},
    "MAYA": {"pos": (-0.8, -0.48), "face": 180, "sit": True},
    "HARLOW": {"pos": (0.6, 3.5), "face": 0, "sit": False},
    "FIGURE": {"pos": (5.95, 14.5), "face": 0, "sit": False},
}
for n, st in STATE.items():
    r = CAST[n]["root"]
    r.location = (*st["pos"], 0); r.rotation_euler = Euler((0, 0, math.radians(st["face"])))
for ex in (-0.075, 0.075):
    sphere("FIGURE_eye", (ex, -0.2, 0.24), 0.026, mat("fig_eye", (1, 1, 1), 0.2, emit=((1.0, 0.95, 0.85), 18.0)), CAST["FIGURE"]["head"],
           scale=(1.3, 0.5, 0.7))
CAST["FIGURE"]["root"].location = (5.95, 40, 0)  # off stage until its shot
STYLE = STORY.get("style", "")
if STYLE == "pov":
    # first-person: "you" are the student, nobody else in the room
    for nm in ("NOAH", "MAYA", "HARLOW"):
        STATE[nm]["pos"] = (5.95, 60.0); STATE[nm]["sit"] = False
        CAST[nm]["root"].location = (5.95, 60.0, 0)
    # flat cartoon look like 2D animation: matte materials + ink outlines
    for m in bpy.data.materials:
        if m.use_nodes and "Principled BSDF" in m.node_tree.nodes:
            b = m.node_tree.nodes["Principled BSDF"]
            b.inputs["Roughness"].default_value = 1.0
            for k in ("Specular IOR Level", "Specular"):
                if k in b.inputs:
                    b.inputs[k].default_value = 0.0
    g = M["door_glass"].node_tree.nodes["Principled BSDF"]
    g.inputs["Alpha"].default_value = 0.12
    g.inputs["Emission Strength"].default_value = 0.0
    try:
        M["door_glass"].blend_method = "BLEND"
    except Exception:
        pass
    scn.render.use_freestyle = True
    scn.render.line_thickness_mode = "ABSOLUTE"
    scn.render.line_thickness = 1.6
    vl = scn.view_layers[0]
    vl.use_freestyle = True
    fs = vl.freestyle_settings
    ls = fs.linesets[0] if len(fs.linesets) else fs.linesets.new("ink")
    ls.select_by_visibility = True
    ls.select_by_edge_types = True
    ls.select_silhouette = True; ls.select_border = True; ls.select_crease = True
    ls.linestyle.color = (0.05, 0.05, 0.08)
    ls.linestyle.thickness = 1.6
    # things on "your" desk
    box("pov_paper", (0.75, 0.0, 0.752), (0.42, 0.55, 0.004), M["white"], rot=(0, 0, 0.12))
    box("pov_pencil", (1.05, -0.05, 0.76), (0.012, 0.3, 0.012), mat("pencil", (0.95, 0.75, 0.15), 0.8), rot=(0, 0, -0.4))
    box("pov_slip", (0.5, 0.2, 0.756), (0.2, 0.14, 0.004), mat("slip", (1.0, 0.55, 0.6), 0.9), rot=(0, 0, -0.2))
    L["fig_rim"].location = (6.4, 2.6, 2.2)
    L["fig_rim"].data.color = (0.55, 0.65, 1.0)
    MODES["dark"].update(exit_in=10, exit_far=20, moon=130, fill=35, fig_rim=60)
    MODES["flicker"].update(exit_in=6)
    emis(bpy.data.materials["fig_eye"]).default_value = 7.0


def pose(p, f, **a):
    def rot(o, x=0, y=0, z=0):
        key(o, "rotation_euler", f, Euler((math.radians(x), math.radians(y), math.radians(z))))
    rot(p["shL"], *a.get("shL", (0, -6, 0))); rot(p["shR"], *a.get("shR", (0, 6, 0)))
    rot(p["elL"], *a.get("elL", (12, 0, 0))); rot(p["elR"], *a.get("elR", (12, 0, 0)))
    rot(p["hipL"], *a.get("hipL", (0, 0, 0))); rot(p["hipR"], *a.get("hipR", (0, 0, 0)))
    rot(p["knL"], *a.get("knL", (0, 0, 0))); rot(p["knR"], *a.get("knR", (0, 0, 0)))
    rot(p["chest"], *a.get("chest", (0, 0, 0))); rot(p["head"], *a.get("head", (0, 0, 0)))
    key(p["hips"], "location", f, Vector((0, 0, 0.95 + a.get("lift", 0))))


SIT = dict(hipL=(-88, 0, 0), hipR=(-88, 0, 0), knL=(88, 0, 0), knR=(88, 0, 0), lift=-0.47,
           shL=(-35, -5, 0), shR=(-35, 5, 0), elL=(-45, 0, 0), elR=(-45, 0, 0))


def merge(base, **extra):
    d = dict(base); d.update(extra); return d


def eyes(p, f, s):
    for e in p["eyes"]:
        key(e, "scale", f, Vector((s, s, s)))


def blink(p, f0, f1):
    f = f0 + random.randint(10, 40)
    while f < f1 - 4:
        for e in p["eyes"]:
            key(e, "scale", f - 1, Vector(e.scale[:]))
            sc = e.scale[0]
            key(e, "scale", f, Vector((sc, sc, 0.1)))
            key(e, "scale", f + 2, Vector((sc, sc, sc)))
        f += random.randint(55, 95)


def talk(p, f0, f1):
    if not p.get("mouth"):
        return
    m = p["mouth"]
    f = f0
    while f < f1:
        key(m, "scale", f, Vector((1.4, 0.4, random.choice([0.25, 0.7, 1.1, 0.5]))))
        f += 3
    key(m, "scale", f1, Vector((1.4, 0.4, 0.35)))


def place(n, f, pos=None, face=None):
    st = STATE[n]; r = CAST[n]["root"]
    if pos is not None:
        st["pos"] = pos
    if face is not None:
        st["face"] = face
    key(r, "location", f, Vector((*st["pos"], 0)))
    key(r, "rotation_euler", f, Euler((0, 0, math.radians(st["face"]))))


def walk(n, f0, f1, target, run=False):
    p = CAST[n]; r = p["root"]; st = STATE[n]
    start = Vector((*st["pos"], 0)); end = Vector((target[0], target[1], 0))
    d = end - start
    ang = math.degrees(math.atan2(d.x, -d.y)) if d.length > 0.01 else st["face"]
    # shortest turn
    while ang - st["face"] > 180:
        ang -= 360
    while ang - st["face"] < -180:
        ang += 360
    key(r, "rotation_euler", f0, Euler((0, 0, math.radians(st["face"]))))
    key(r, "rotation_euler", min(f0 + 6, f1), Euler((0, 0, math.radians(ang))))
    key(r, "location", f0, start)
    key(r, "location", f1, end)
    step = FPS // 4 if run else FPS // 3
    amp = 38 if run else 24
    i = 0
    for f in range(f0, f1 + 1, step):
        s = 1 if i % 2 == 0 else -1
        pose(p, f, hipL=(s * amp, 0, 0), hipR=(-s * amp, 0, 0), knL=(max(0, s) * amp * 1.2, 0, 0), knR=(max(0, -s) * amp * 1.2, 0, 0),
             shL=(-s * amp * 0.8, -6, 0), shR=(s * amp * 0.8, 6, 0), elL=(-25, 0, 0), elR=(-25, 0, 0),
             chest=(6 if run else 2, 0, 0), lift=0.02 * (i % 2))
        i += 1
    pose(p, f1)
    st["pos"], st["face"], st["sit"] = (target[0], target[1]), ang, False


def idle(n, f0, f1, base=None):
    p = CAST[n]
    base = base or (SIT if STATE[n]["sit"] else {})
    t = f0
    while t <= f1:
        b = math.sin(t / FPS * 2.2) * 2
        pose(p, int(t), **merge(base, chest=(b, 0, 0), head=(-b * 0.5, 0, math.sin(t / FPS * 0.7) * 5)))
        t += FPS // 2


def look(n, f0, f1):
    p = CAST[n]; base = SIT if STATE[n]["sit"] else {}
    seq = [(0, 0, 45), (5, 0, -40), (-8, 0, 0)]
    pose(p, f0, **base)
    for i, h in enumerate(seq):
        pose(p, f0 + (f1 - f0) * (i + 1) // (len(seq) + 1), **merge(base, head=h))
    pose(p, f1, **base)


def scared(n, f0, f1):
    p = CAST[n]; base = SIT if STATE[n]["sit"] else {}
    eyes(p, f0, 1.0); eyes(p, f0 + 5, 1.35)
    up = merge(base, shL=(-115, -25, 0), shR=(-115, 25, 0), elL=(-95, 0, 0), elR=(-95, 0, 0), chest=(-10, 0, 0), head=(-8, 0, 0))
    pose(p, f0, **base); pose(p, f0 + 5, **up)
    f = f0 + 8
    while f < f1:
        j = 3 if (f // 2) % 2 else -3
        pose(p, f, **merge(up, chest=(-10, 0, j), head=(-8, 0, j * 1.5)))
        f += 3
    eyes(p, f1, 1.35)


def point_at(n, f0, f1):
    p = CAST[n]; base = SIT if STATE[n]["sit"] else {}
    pose(p, f0, **base)
    arm = merge(base, shR=(-88, 12, 0), elR=(0, 0, 0), head=(0, 0, -8))
    pose(p, f0 + 6, **arm); pose(p, f1, **arm)


def reach_shake(n, f0, f1):
    p = CAST[n]
    pose(p, f0)
    f = f0 + 6
    while f < f1:
        j = 6 if (f // 3) % 2 else -6
        pose(p, f, shR=(-80, 0, 0), elR=(-15 + j, 0, 0), shL=(-60, 0, 0), elL=(-30, 0, 0), chest=(6, 0, j * 0.5))
        f += 3


def stand_up(n, f0):
    p = CAST[n]
    pose(p, f0, **SIT)
    pose(p, f0 + 8, chest=(10, 0, 0))
    STATE[n]["sit"] = False


def set_door(f, deg):
    key(door_hinge, "rotation_euler", f, Euler((0, 0, math.radians(deg))))


def set_handle(f, deg):
    key(handle, "rotation_euler", f, Euler((math.radians(deg), 0, 0)))


# ---------------------------------------------------------------- cameras
cam_data = bpy.data.cameras.new("cam"); cam_data.lens = 24
cam = bpy.data.objects.new("cam", cam_data); scn.collection.objects.link(cam); scn.camera = cam
cam_data.clip_start = 0.05


def aim(loc, target, f, lens):
    cam.location = Vector(loc)
    d = Vector(target) - Vector(loc)
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_euler", frame=f)
    cam_data.lens = lens; cam_data.keyframe_insert("lens", frame=f)


def head_pos(n):
    st = STATE[n]; s = CAST[n]["scale"]
    h = (1.42 if st["sit"] else 1.86) * s
    return Vector((st["pos"][0], st["pos"][1], h))


def face_cam(n, dist, side=0.15, up=0.02, lens=32):
    st = STATE[n]; a = math.radians(st["face"])
    fw = Vector((math.sin(a), -math.cos(a), 0)); sd = Vector((math.cos(a), math.sin(a), 0))
    hp = head_pos(n)
    return hp + fw * dist + sd * side + Vector((0, 0, up)), hp - Vector((0, 0, 0.04)), lens


def shot_cam(kind, f0, f1):
    push = 0.12  # slow push-in on every shot
    if kind == "class_wide":
        a, t, lens = Vector((-3.7, -3.2, 2.5)), Vector((0.6, 1.8, 0.9)), 16
    elif kind == "class_wide2":
        a, t, lens = Vector((3.8, -3.2, 2.4)), Vector((-0.6, 1.8, 0.9)), 16
    elif kind == "harlow_med":
        a, t, lens = Vector((0.4, 0.9, 1.5)), head_pos("HARLOW") - Vector((0, 0, 0.35)), 22
    elif kind == "class_door":
        a, t, lens = Vector((-1.0, -2.4, 1.7)), Vector((4.3, 2.6, 1.1)), 20
    elif kind == "clock":
        a, t, lens = Vector((2.9, 2.9, 2.35)), Vector((2.9, 4.41, 2.4)), 40
    elif kind == "door_over":
        a, t, lens = Vector((2.6, 1.2, 1.5)), Vector((4.5, 2.7, 1.15)), 22
    elif kind == "hall_long":
        a, t, lens = Vector((5.95, 2.0, 1.5)), Vector((5.95, 18.0, 1.45)), 28
    elif kind == "hall_empty_door":
        a, t, lens = Vector((3.4, 1.7, 1.25)), Vector((4.45, 2.95, 1.0)), 30
    elif kind == "both_close":
        mid = (head_pos("NOAH") + head_pos("MAYA")) / 2
        fa = math.radians((STATE["NOAH"]["face"] + STATE["MAYA"]["face"]) / 2)
        fw = Vector((math.sin(fa), -math.cos(fa), 0))
        a, t, lens = mid + fw * 1.7 + Vector((0, 0, 0.1)), mid - Vector((0, 0, 0.08)), 22
    elif kind == "pov_desk":
        a, t, lens = Vector((0.8, -0.42, 1.12)), Vector((0.2, 4.4, 1.1)), 14
    elif kind == "pov_phone":
        a, t, lens = Vector((0.8, -0.42, 1.15)), Vector((0.8, 0.4, 0.6)), 16
    elif kind == "pov_door":
        a, t, lens = Vector((0.8, -0.42, 1.12)), Vector((4.5, 2.6, 1.25)), 16
    elif kind == "door_window":
        a, t, lens = Vector((2.7, 1.55, 1.45)), Vector((4.5, 2.6, 1.6)), 22
    elif kind == "door_window_close":
        a, t, lens = Vector((3.75, 2.25, 1.6)), Vector((4.5, 2.6, 1.62)), 28
    elif kind == "window":
        a, t, lens = Vector((-1.6, -1.2, 1.6)), Vector((-4.2, 1.6, 1.2)), 20
    elif kind.endswith("_close") or kind.endswith("_med"):
        n = kind.split("_")[0].upper()
        dist = 0.95 if kind.endswith("_close") else 1.9
        a, t, lens = face_cam(n, dist, lens=30 if kind.endswith("_close") else 24)
    else:
        a, t, lens = Vector((-3.7, -3.2, 2.5)), Vector((0.6, 1.8, 0.9)), 16
    b = a + (t - a).normalized() * push * (1 if (t - a).length > 1.2 else 0.3)
    aim(a, t, f0, lens); aim(b, t, f1, lens)


# ---------------------------------------------------------------- timeline
segs = STORY["segments"]; tim = TIMING["segments"]
f = 1
marks = []
set_clock(1, 3, 52)
set_door(1, 0); set_handle(1, 0)
for i, (s, tm) in enumerate(zip(segs, tim)):
    n = max(int((tm["dur"] + tm["pause"]) * FPS), FPS)
    f0, f1 = f, f + n - 1
    acts = s.get("acts", {})
    light = s.get("light", "day")
    set_light(f0, light)
    if light == "flicker":
        flicker(f0, f1)
    # everyone not acting idles in place
    for name in ("NOAH", "MAYA", "HARLOW"):
        place(name, f0)
    for name, deg in s.get("face", {}).items():
        place(name, f0, face=deg)
    for name in ("NOAH", "MAYA", "HARLOW"):
        act = acts.get(name)
        if act in (None, "sit", "stand", "board"):
            if act == "stand" and STATE[name]["sit"]:
                stand_up(name, f0)
            idle(name, f0, f1)
        elif act == "sit_look" or act == "look":
            look(name, f0, f1)
        elif act == "point":
            point_at(name, f0, f1)
        elif act == "scared":
            scared(name, f0, f1)
        elif act == "leave":
            mid = f0 + (f1 - f0) * 55 // 100
            walk(name, f0, mid, (4.0, 2.6))
            set_door(mid, 0); set_door(mid + 8, -85)
            walk(name, mid + 4, f1 - 14, (5.8, 2.9))
            set_door(f1 - 12, -85); set_door(f1 - 4, 0)
            place(name, f1, pos=(5.95, 60.0))  # gone
        elif act == "path":
            pa = s["paths"][name]
            g0 = f0 + int(n * pa.get("start", 0))
            g1 = f0 + int(n * pa.get("frac", 1.0)) - 1
            if STATE[name]["sit"]:
                stand_up(name, f0 if g0 - f0 < 8 else g0 - 8)
                g0 = max(g0, f0 + 8)
            idle(name, f0, g0) if g0 > f0 + 2 else None
            pts = pa["pts"]
            cur = Vector((*STATE[name]["pos"], 0)); lens = []
            for q in pts:
                lens.append((Vector((q[0], q[1], 0)) - cur).length); cur = Vector((q[0], q[1], 0))
            tot = max(1e-3, sum(lens)); g = g0
            for q, ln in zip(pts, lens):
                gn = g + max(6, int((g1 - g0) * ln / tot))
                walk(name, g, gn, (q[0], q[1]), run=pa.get("run", True))
                g = gn
            if "face" in pa:
                place(name, g + 4, face=pa["face"])
            if pa.get("then") == "push":
                reach_shake(name, g + 4, f1)
            elif g + 4 < f1:
                idle(name, g + 4, f1)
        elif act == "rattle":
            place(name, f0, pos=(3.85, 2.6), face=90)
            reach_shake(name, f0, f1)
            g = f0 + 6
            while g < f1 - 4:
                set_handle(g, 0); set_handle(g + 2, 35); set_handle(g + 4, 0)
                set_door(g, 0); set_door(g + 2, -1.5); set_door(g + 4, 0)
                g += 9
        if name in ("NOAH", "MAYA") and CAST[name]["eyes"]:
            blink(CAST[name], f0, f1)
    if s["who"] in CAST:
        talk(CAST[s["who"]], f0 + 2, f0 + int(tm["dur"] * FPS))
    fig = CAST["FIGURE"]
    if acts.get("FIGURE") == "window":
        r = fig["root"]
        key(r, "location", f0, Vector((4.78, 2.6, -1.0)))
        key(r, "rotation_euler", f0, Euler((0, 0, math.radians(270))))
        idle("FIGURE", f0, f1, base={})
    elif acts.get("FIGURE") == "stand":
        place("FIGURE", f0, pos=(5.95, 14.5), face=0)
        idle("FIGURE", f0, f1, base={})
    else:
        key(fig["root"], "location", f0, Vector((5.95, 60.0, 0)))
    if acts.get("DOOR") == "handle":
        h0 = f0 + int((f1 - f0) * 0.55)
        set_handle(f0, 0); set_handle(h0, 0); set_handle(f1, 45)
    if s.get("clock"):
        set_clock(f0, *s["clock"]); set_clock(f1, *s["clock"])
    elif s.get("cam") == "clock":
        set_clock(f0, 3, 59); set_clock(f0 + int(n * 0.45), 3, 59); set_clock(f0 + int(n * 0.45) + 1, 4, 0)
    scn.frame_set(f1)
    shot_cam(s.get("cam", "class_wide"), f0, f1)
    marks.append((f0, f1))
    f = f1 + 1
scn.frame_start, scn.frame_end = 1, f - 1
_fa = CAST["FIGURE"]["root"].animation_data
for fc in (_fa.action.fcurves if _fa and _fa.action else []):
    for kp in fc.keyframe_points:
        kp.interpolation = "CONSTANT"  # it appears/disappears at cuts, never slides
for o in list(L.values()):
    ad = o.data.animation_data
    if ad and ad.action:
        for fc in ad.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = "CONSTANT"
json.dump({"fps": FPS, "shots": marks}, open(os.path.join(OUT, "marks.json"), "w"))

if PREVIEW:
    for i, (a, b) in enumerate(marks):
        scn.frame_set(int(a + (b - a) * 0.7))
        scn.render.filepath = os.path.join(OUT, f"shot_{i:02d}.png")
        bpy.ops.render.render(write_still=True)
else:
    if RANGE:
        scn.frame_start, scn.frame_end = max(RANGE[0], 1), min(RANGE[1], f - 1)
    scn.render.use_persistent_data = True
    scn.cycles.use_adaptive_sampling = True
    scn.render.image_settings.file_format = "JPEG"
    scn.render.image_settings.quality = 94
    scn.render.filepath = os.path.join(OUT, "f_####")
    bpy.ops.render.render(animation=True)
print("DONE frames", scn.frame_start, scn.frame_end)
