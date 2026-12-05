"""Khufia Ghar: builds a 3D house + original "dummy" characters in Blender from code (no downloaded assets)
and renders a shot list. Run: blender -b -P scene.py -- shots.json out_dir [--preview]

shots.json = {"fps": 24, "mood": "mystery|horror|comedy", "shots": [
  {"dur": 3.2, "cam": "wide|medium|close|low|top|over", "who": "A", "act": "walk|look|scared|laugh|fall|push_painting|
   open_door|search_wall|run|sit|idle|point", "to": "door|painting|stairs|window|sofa|center", "light": "normal|dark|flicker"}]}
Each shot becomes a camera cut. Characters keep their position between shots.
"""
import bpy, math, json, sys, os, random
from mathutils import Vector, Euler

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SHOTS = json.load(open(argv[0])) if argv and argv[0].endswith(".json") else None
OUT = argv[1] if len(argv) > 1 else "out"
PREVIEW = "--preview" in argv
RANGE = None
if "--range" in argv:
    k = argv.index("--range"); RANGE = (int(argv[k + 1]), int(argv[k + 2]))
os.makedirs(OUT, exist_ok=True)
random.seed(3)

# ---------------------------------------------------------------- scene / render
scn = bpy.context.scene
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
scn.render.engine = "CYCLES"
scn.cycles.device = "CPU"
scn.cycles.samples = 8 if PREVIEW else 20
scn.cycles.use_denoising = True
try:
    scn.cycles.denoiser = "OPENIMAGEDENOISE"
except Exception:
    pass
scn.cycles.max_bounces = 4
scn.cycles.diffuse_bounces = 2
scn.cycles.glossy_bounces = 1
scn.cycles.transparent_max_bounces = 2
scn.render.resolution_x, scn.render.resolution_y = 720, 1280
scn.render.resolution_percentage = 100
scn.render.image_settings.file_format = "PNG"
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
world = bpy.data.worlds.new("w") ; scn.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.65, 0.8, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.12


def mat(name, color, rough=0.6, metal=0.0, emit=None, noise=None):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit:
        key = "Emission Color" if "Emission Color" in b.inputs else "Emission"
        b.inputs[key].default_value = (*emit[0], 1)
        b.inputs["Emission Strength"].default_value = emit[1]
    if noise:  # wood / plaster variation
        tex = nt.nodes.new("ShaderNodeTexNoise")
        tex.inputs["Scale"].default_value = noise[0]
        if "Detail" in tex.inputs:
            tex.inputs["Detail"].default_value = 6
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].color = (*[c * noise[1] for c in color], 1)
        ramp.color_ramp.elements[1].color = (*color, 1)
        if len(noise) > 2:  # stretched = wood grain
            mp = nt.nodes.new("ShaderNodeMapping")
            tc = nt.nodes.new("ShaderNodeTexCoord")
            mp.inputs["Scale"].default_value = noise[2]
            nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
            nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
        nt.links.new(tex.outputs["Fac"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    return m


def box(name, loc, size, m, parent=None, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(location=loc)
    o = bpy.context.object
    o.name = name
    o.scale = (size[0] / 2, size[1] / 2, size[2] / 2)
    bpy.ops.object.transform_apply(scale=True)
    if bevel:
        bv = o.modifiers.new("b", "BEVEL"); bv.width = bevel; bv.segments = 2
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


def empty(name, loc, parent=None):
    o = bpy.data.objects.new(name, None)
    scn.collection.objects.link(o)
    o.location = loc
    if parent:
        o.parent = parent
    return o

# ---------------------------------------------------------------- the house (one big room + stairs + hidden passage)
W, D, H = 7.0, 6.0, 3.0      # room: x -3.5..3.5, y -3..3, z 0..3 ; camera side is -y (front wall left open)
M = {
    "floor": mat("floor", (0.42, 0.22, 0.10), 0.45, noise=(3.0, 0.65, (1, 12, 1))),
    "wall": mat("wall", (0.72, 0.62, 0.48), 0.9, noise=(8.0, 0.92)),
    "wall2": mat("wall2", (0.30, 0.45, 0.55), 0.9, noise=(8.0, 0.92)),
    "wood": mat("wood", (0.36, 0.17, 0.07), 0.5, noise=(4.0, 0.6, (1, 10, 1))),
    "trim": mat("trim", (0.93, 0.93, 0.9), 0.4),
    "rug": mat("rug", (0.72, 0.28, 0.18), 0.95, noise=(25, 0.75)),
    "gold": mat("gold", (0.85, 0.62, 0.22), 0.3, 0.9),
    "dark": mat("dark", (0.01, 0.01, 0.012), 1.0),
    "door": mat("door", (0.15, 0.38, 0.62), 0.45),
    "sofa": mat("sofa", (0.25, 0.32, 0.20), 0.9, noise=(30, 0.85)),
    "glass": mat("glass", (0.8, 0.9, 1.0), 0.05, emit=((0.75, 0.85, 1.0), 2.5)),
    "canvas": mat("canvas", (0.55, 0.42, 0.25), 0.8, noise=(5, 0.4)),
    "stone": mat("stone", (0.32, 0.30, 0.28), 0.95, noise=(12, 0.5)),
}
box("floor", (0, 0, -0.05), (W, D, 0.1), M["floor"])
box("back_wall_l", ((-W / 2 - 1.1) / 2, D / 2, H / 2), (W / 2 - 1.1, 0.15, H), M["wall"])
box("back_wall_r", ((W / 2 - 0.1) / 2, D / 2, H / 2), (W / 2 + 0.1, 0.15, H), M["wall"])
box("back_wall_top", (-0.6, D / 2, (2.0 + H) / 2), (1.0, 0.15, H - 2.0), M["wall"])
box("left_wall", (-W / 2, 0, H / 2), (0.15, D, H), M["wall2"])
box("right_wall_a", (W / 2, 1.5, H / 2), (0.15, 3.0, H), M["wall"])
box("right_wall_b", (W / 2, -2.2, H / 2), (0.15, 1.6, H), M["wall"])
box("ceiling", (0, 0, H + 0.05), (W, D, 0.1), M["trim"])
box("skirting", (0, D / 2 - 0.09, 0.06), (W, 0.03, 0.12), M["trim"])
box("rug", (0.2, 0.2, 0.005), (2.6, 1.8, 0.01), M["rug"])
# window on the left wall (glowing glass = daylight)
box("window_glass", (-W / 2 + 0.08, 0.8, 1.7), (0.02, 1.2, 1.0), M["glass"])
for z in (1.18, 2.22):
    box("window_trim", (-W / 2 + 0.1, 0.8, z), (0.05, 1.3, 0.06), M["trim"])
box("window_bar", (-W / 2 + 0.1, 0.8, 1.7), (0.04, 0.05, 1.0), M["trim"])
# front door on the back wall (opens on a hinge)
door_hinge = empty("door_hinge", (2.0, D / 2 - 0.1, 0))
door = box("door", (0.45, 0, 1.05), (0.9, 0.06, 2.1), M["door"], parent=door_hinge, bevel=0.01)
cyl("door_knob", (0.8, -0.06, 1.0), 0.04, 0.08, M["gold"], rot=(math.pi / 2, 0, 0), parent=door_hinge)
box("door_frame_l", (1.97, D / 2 - 0.1, 1.08), (0.08, 0.1, 2.2), M["trim"])
box("door_frame_r", (2.93, D / 2 - 0.1, 1.08), (0.08, 0.1, 2.2), M["trim"])
box("door_frame_t", (2.45, D / 2 - 0.1, 2.2), (1.04, 0.1, 0.08), M["trim"])
box("door_outside", (2.45, D / 2 + 0.3, 1.05), (0.9, 0.05, 2.1), mat("outside", (0.6, 0.75, 0.9), emit=((0.7, 0.8, 1.0), 1.5)))
# stairs along the back-left
for i in range(10):
    box(f"step{i}", (-2.9, 2.4 - i * 0.28 * 0 + 0, 0.1 + i * 0.27), (1.0, 0.34, 0.2), M["wood"]).location.y = 2.6 - i * 0.30
box("stair_rail", (-2.35, 1.2, 1.9), (0.05, 3.1, 0.05), M["wood"]).rotation_euler.x = math.atan2(2.7, 3.0)
# hidden passage behind the painting: dark hole in the back wall + a stone tunnel
box("passage_hole_dark", (-0.6, D / 2 + 3.1, 1.0), (1.2, 0.05, 2.0), M["dark"])
box("tunnel_floor", (-0.6, D / 2 + 1.6, 0.0), (1.4, 3.2, 0.1), M["stone"])
for tx in (-1.35, 0.15):
    box("tunnel_wall", (tx, D / 2 + 1.6, 1.0), (0.12, 3.2, 2.0), M["stone"])
box("tunnel_roof", (-0.6, D / 2 + 1.6, 2.05), (1.6, 3.2, 0.1), M["stone"])
box("tunnel_end", (-0.6, D / 2 + 3.2, 1.0), (1.6, 0.1, 2.0), M["stone"])
# the painting swings open on a hinge at its left edge
paint_hinge = empty("paint_hinge", (-1.1, D / 2 - 0.12, 1.0))
box("frame", (0.5, 0, 0), (1.1, 0.06, 2.06), M["gold"], parent=paint_hinge, bevel=0.02)
pic = box("picture", (0.5, -0.035, 0), (0.94, 0.01, 1.9), M["canvas"], parent=paint_hinge)
# a simple "old man" portrait on the canvas: head + beard blobs (original, not from any show)
sphere("portrait_head", (0.5, -0.05, 0.4), 0.22, mat("skin_p", (0.85, 0.68, 0.48), 0.7), parent=paint_hinge, scale=(1, 0.25, 1.15))
sphere("portrait_beard", (0.5, -0.05, 0.02), 0.24, mat("beard", (0.85, 0.83, 0.78), 0.9), parent=paint_hinge, scale=(1, 0.2, 1.3))
for ex in (0.43, 0.57):
    sphere("portrait_eye", (ex, -0.1, 0.46), 0.028, M["dark"], parent=paint_hinge)
# furniture
box("sofa_base", (1.6, -0.6, 0.25), (1.8, 0.8, 0.5), M["sofa"], bevel=0.05)
box("sofa_back", (1.6, -0.2, 0.65), (1.8, 0.2, 0.8), M["sofa"], bevel=0.05)
box("table", (0.2, 0.3, 0.42), (1.0, 0.6, 0.06), M["wood"], bevel=0.01)
for dx in (-0.42, 0.42):
    for dy in (-0.25, 0.25):
        box("leg", (0.2 + dx, 0.3 + dy, 0.2), (0.05, 0.05, 0.4), M["wood"])
cyl("lamp_pole", (3.0, 2.4, 0.8), 0.03, 1.6, M["gold"])
lampshade = cyl("lampshade", (3.0, 2.4, 1.65), 0.22, 0.3, mat("shade", (1.0, 0.85, 0.6), emit=((1.0, 0.75, 0.4), 3.0)), verts=32)

# ---------------------------------------------------------------- lights
bpy.ops.object.light_add(type="AREA", location=(0, -1.0, H - 0.05))
ceil_light = bpy.context.object; ceil_light.data.size = 3.0; ceil_light.data.energy = 380; ceil_light.data.color = (1.0, 0.93, 0.82)
bpy.ops.object.light_add(type="AREA", location=(-W / 2 + 0.4, 0.8, 1.7), rotation=(0, math.radians(90), 0))
win_light = bpy.context.object; win_light.data.size = 1.2; win_light.data.energy = 160; win_light.data.color = (0.8, 0.88, 1.0)
bpy.ops.object.light_add(type="POINT", location=(3.0, 2.3, 1.6))
lamp = bpy.context.object; lamp.data.energy = 120; lamp.data.color = (1.0, 0.7, 0.4); lamp.data.shadow_soft_size = 0.3
bpy.ops.object.light_add(type="AREA", location=(0, -4.5, 2.2), rotation=(math.radians(70), 0, 0))
fill = bpy.context.object; fill.data.size = 4; fill.data.energy = 110

bpy.ops.object.light_add(type="POINT", location=(-0.6, D / 2 + 2.6, 1.7))
tl = bpy.context.object; tl.data.energy = 40; tl.data.color = (0.5, 1.0, 0.6)

# ---------------------------------------------------------------- characters: original "dummy" figures built from shapes
SKIN = mat("dummy_skin", (0.93, 0.76, 0.52), 0.55)
MARK = mat("mark_y", (0.95, 0.78, 0.1), 0.5)


def make_dummy(name, suit, hat=None):
    S = mat(f"suit_{name}", suit, 0.5)
    J = mat(f"joint_{name}", tuple(c * 0.35 for c in suit), 0.6)
    root = empty(f"{name}_root", (0, 0, 0))
    hips = empty(f"{name}_hips", (0, 0, 0.95), root)
    box(f"{name}_pelvis", (0, 0, 0), (0.34, 0.2, 0.18), S, hips, 0.05)
    chest = empty(f"{name}_chest", (0, 0, 0.1), hips)
    box(f"{name}_torso", (0, 0, 0.3), (0.42, 0.24, 0.5), S, chest, 0.07)
    box(f"{name}_belt", (0, -0.005, 0.08), (0.43, 0.245, 0.06), MARK, chest)
    neck = empty(f"{name}_neck", (0, 0, 0.6), chest)
    cyl(f"{name}_neckc", (0, 0, 0.05), 0.05, 0.1, J, parent=neck)
    head = empty(f"{name}_head", (0, 0, 0.12), neck)
    sphere(f"{name}_skull", (0, 0, 0.14), 0.16, SKIN, head, scale=(0.95, 0.95, 1.18))
    # crash-test style target marks on the cheeks (generic symbol) + simple eyes
    for sx in (-1, 1):
        cyl(f"{name}_mark", (sx * 0.14, -0.06, 0.13), 0.035, 0.01, MARK, rot=(math.pi / 2, 0, sx * 0.6), parent=head)
    eyes = []
    for ex in (-0.055, 0.055):
        eyes.append(sphere(f"{name}_eye", (ex, -0.145, 0.19), 0.028, mat("eye", (0.02, 0.02, 0.02), 0.2), head))
    if hat:
        cyl(f"{name}_hat", (0, 0, 0.33), 0.13, 0.08, mat(f"hat_{name}", hat, 0.6), parent=head)
        cyl(f"{name}_brim", (0, -0.04, 0.29), 0.17, 0.02, mat(f"hat_{name}", hat, 0.6), parent=head)
    parts = {"root": root, "hips": hips, "chest": chest, "neck": neck, "head": head, "eyes": eyes}
    for side, sx in (("L", -1), ("R", 1)):
        sh = empty(f"{name}_sh{side}", (sx * 0.27, 0, 0.52), chest)
        sphere(f"{name}_shj", (0, 0, 0), 0.07, J, sh)
        cyl(f"{name}_uarm", (0, 0, -0.17), 0.055, 0.3, S, parent=sh)
        el = empty(f"{name}_el{side}", (0, 0, -0.33), sh)
        sphere(f"{name}_elj", (0, 0, 0), 0.055, J, el)
        cyl(f"{name}_farm", (0, 0, -0.15), 0.05, 0.27, S, parent=el)
        sphere(f"{name}_hand", (0, 0, -0.31), 0.06, SKIN, el, scale=(0.8, 0.6, 1.1))
        hp = empty(f"{name}_hip{side}", (sx * 0.1, 0, -0.06), hips)
        sphere(f"{name}_hipj", (0, 0, 0), 0.075, J, hp)
        cyl(f"{name}_thigh", (0, 0, -0.22), 0.07, 0.38, S, parent=hp)
        kn = empty(f"{name}_kn{side}", (0, 0, -0.43), hp)
        sphere(f"{name}_knj", (0, 0, 0), 0.065, J, kn)
        cyl(f"{name}_shin", (0, 0, -0.2), 0.06, 0.36, S, parent=kn)
        box(f"{name}_foot", (0, -0.06, -0.42), (0.11, 0.24, 0.08), J, kn, 0.02)
        parts[f"sh{side}"], parts[f"el{side}"], parts[f"hip{side}"], parts[f"kn{side}"] = sh, el, hp, kn
    return parts


CAST = {"A": make_dummy("A", (0.12, 0.33, 0.78)), "B": make_dummy("B", (0.75, 0.2, 0.16), hat=(0.1, 0.1, 0.12))}
SPOTS = {"center": (0.2, -0.6), "door": (2.45, 2.2), "painting": (-0.6, 2.35), "stairs": (-2.3, 1.6),
         "window": (-2.7, 0.8), "sofa": (1.6, -1.1), "table": (0.2, -0.4), "tunnel": (-0.6, 4.6)}
CAST["A"]["root"].location = (0.2, -0.8, 0)
CAST["B"]["root"].location = (1.9, -1.4, 0)
CAST["B"]["root"].rotation_euler.z = math.radians(30)

# ---------------------------------------------------------------- animation helpers (keyframes on pivots)
FPS = (SHOTS or {}).get("fps", 24)
scn.render.fps = FPS


def key(o, path, f, val):
    setattr(o, path, val)
    o.keyframe_insert(data_path=path, frame=f)


def pose(p, f, **a):
    """Rotations in degrees: shL/shR (x swing, y side), elL/elR, hipL/hipR, knL/knR, chest, neck, head (x,z)."""
    def rot(o, x=0, y=0, z=0):
        key(o, "rotation_euler", f, Euler((math.radians(x), math.radians(y), math.radians(z))))
    rot(p["shL"], *a.get("shL", (0, -8, 0))); rot(p["shR"], *a.get("shR", (0, 8, 0)))
    rot(p["elL"], *a.get("elL", (10, 0, 0))); rot(p["elR"], *a.get("elR", (10, 0, 0)))
    rot(p["hipL"], *a.get("hipL", (0, 0, 0))); rot(p["hipR"], *a.get("hipR", (0, 0, 0)))
    rot(p["knL"], *a.get("knL", (0, 0, 0))); rot(p["knR"], *a.get("knR", (0, 0, 0)))
    rot(p["chest"], *a.get("chest", (0, 0, 0))); rot(p["head"], *a.get("head", (0, 0, 0)))
    key(p["hips"], "location", f, Vector((0, 0, 0.95 + a.get("lift", 0))))


def idle(p, f0, f1):
    t = f0
    while t <= f1:
        b = math.sin(t / FPS * 2.5) * 2
        pose(p, int(t), chest=(b, 0, 0), head=(-b, 0, math.sin(t / FPS) * 6), lift=0.005 * math.sin(t / FPS * 2.5))
        t += FPS // 2


def walk(p, f0, f1, target, run=False):
    r = p["root"]
    start = Vector(r.location[:]); end = Vector((target[0], target[1], 0))
    d = end - start
    ang = math.atan2(d.x, -d.y) if d.length > 0.01 else r.rotation_euler.z
    key(r, "rotation_euler", f0, Euler((0, 0, r.rotation_euler.z)))
    key(r, "rotation_euler", min(f0 + 6, f1), Euler((0, 0, ang)))
    key(r, "location", f0, start)
    key(r, "location", f1, end)
    step = (FPS // 4) if run else (FPS // 3)
    amp = 40 if run else 25
    i = 0
    for f in range(f0, f1 + 1, step):
        s = 1 if i % 2 == 0 else -1
        pose(p, f, hipL=(s * amp, 0, 0), hipR=(-s * amp, 0, 0), knL=(-max(0, -s) * amp, 0, 0), knR=(-max(0, s) * amp, 0, 0),
             shL=(-s * amp * 0.8, -8, 0), shR=(s * amp * 0.8, 8, 0), elL=(30 if run else 15, 0, 0), elR=(30 if run else 15, 0, 0),
             chest=(8 if run else 3, 0, 0), lift=0.03 * (i % 2))
        i += 1
    pose(p, f1, chest=(0, 0, 0))
    r.location = end


def look_around(p, f0, f1):
    pose(p, f0)
    seq = [(0, 0, 50), (-10, 0, -50), (15, 0, 0), (0, 0, 30)]
    n = len(seq)
    for i, h in enumerate(seq):
        pose(p, f0 + (f1 - f0) * (i + 1) // (n + 1), head=h, chest=(0, 0, h[2] * 0.3))
    pose(p, f1)


def scared(p, f0, f1):
    pose(p, f0)
    pose(p, f0 + 4, shL=(-120, -30, 0), shR=(-120, 30, 0), elL=(-90, 0, 0), elR=(-90, 0, 0), chest=(-15, 0, 0), head=(-20, 0, 0), lift=0.12)
    f = f0 + 8
    while f < f1:  # shiver
        j = 4 if (f // 2) % 2 else -4
        pose(p, f, shL=(-120 + j, -30, 0), shR=(-120 - j, 30, 0), elL=(-90, 0, 0), elR=(-90, 0, 0), chest=(-10, 0, j), head=(-15, 0, j * 2), knL=(-20, 0, 0), knR=(-20, 0, 0), lift=-0.05)
        f += 3


def laugh(p, f0, f1):
    f = f0
    while f < f1:
        j = 12 if (f // 4) % 2 else -2
        pose(p, f, chest=(-j, 0, 0), head=(-j * 1.5, 0, 0), shL=(-20, -20, 0), shR=(-20, 20, 0), elL=(-100, 0, 0), elR=(-100, 0, 0))
        f += 4


def fall(p, f0, f1):
    r = p["root"]
    key(r, "rotation_euler", f0, Euler((0, 0, r.rotation_euler.z)))
    key(r, "rotation_euler", f0 + 10, Euler((math.radians(-85), 0, r.rotation_euler.z)))
    key(r, "location", f0, Vector(r.location[:]))
    key(r, "location", f0 + 10, Vector((r.location.x, r.location.y, 0.15)))
    pose(p, f0 + 10, shL=(-160, -40, 0), shR=(-160, 40, 0), hipL=(20, 0, 0), knL=(-30, 0, 0))
    key(r, "rotation_euler", f1, Euler((math.radians(-85), 0, r.rotation_euler.z)))
    key(r, "rotation_euler", f1 + 1, Euler((0, 0, r.rotation_euler.z)))  # stand up again for the next shot
    key(r, "location", f1 + 1, Vector((r.location.x, r.location.y, 0)))


def reach(p, f0, f1, arm="R"):
    pose(p, f0)
    pose(p, f0 + (f1 - f0) // 3, **{f"sh{arm}": (-95, 0, 0), f"el{arm}": (-10, 0, 0)}, chest=(5, 0, 0))
    pose(p, f1, **{f"sh{arm}": (-95, 0, 0), f"el{arm}": (-10, 0, 0)}, chest=(5, 0, 0))


def point(p, f0, f1):
    pose(p, f0)
    pose(p, f0 + 6, shR=(-90, 20, 0), elR=(0, 0, 0), head=(0, 0, -10))
    pose(p, f1, shR=(-90, 20, 0), elR=(0, 0, 0), head=(0, 0, -10))


def face(p, f, target):
    r = p["root"]
    d = Vector((target[0], target[1], 0)) - Vector((r.location.x, r.location.y, 0))
    key(r, "rotation_euler", f, Euler((0, 0, math.atan2(d.x, -d.y))))


def open_thing(hinge, f0, f1, deg):
    key(hinge, "rotation_euler", f0, Euler((0, 0, 0)))
    key(hinge, "rotation_euler", f1, Euler((0, 0, math.radians(deg))))

# ---------------------------------------------------------------- cameras
cam_data = bpy.data.cameras.new("cam"); cam_data.lens = 28
cam = bpy.data.objects.new("cam", cam_data); scn.collection.objects.link(cam); scn.camera = cam
cam_data.dof.use_dof = False


def aim(loc, target, f, lens=28):
    cam.location = Vector(loc)
    direction = Vector(target) - Vector(loc)
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_euler", frame=f)
    cam_data.lens = lens; cam_data.keyframe_insert("lens", frame=f)


def shot_camera(kind, who, f0, f1):
    r = who["root"]
    x, y = r.location.x, r.location.y
    z = r.rotation_euler.z
    fw = Vector((math.sin(z), -math.cos(z), 0))      # where the face looks
    sd = Vector((math.cos(z), math.sin(z), 0))
    P = Vector((x, y, 0))
    def C(v):  # keep the camera inside the room
        return (max(-3.3, min(3.3, v.x)), max(-5.5, min(2.8, v.y)), v.z)
    if kind == "wide":
        a = (x * 0.3, -5.2, 2.4); b = (x * 0.3 + 0.3, -4.9, 2.3); t = (x * 0.5, y * 0.6 + 0.6, 1.2); lens = 24
    elif kind == "close":
        a = C(P + fw * 1.05 + sd * 0.25 + Vector((0, 0, 1.62))); b = C(P + fw * 0.9 + sd * 0.2 + Vector((0, 0, 1.6))); t = (x, y, 1.55); lens = 40
    elif kind == "low":
        a = C(P + fw * 1.7 + sd * 0.8 + Vector((0, 0, 0.35))); b = C(P + fw * 1.6 + sd * 0.7 + Vector((0, 0, 0.4))); t = (x, y, 1.2); lens = 22
    elif kind == "top":
        a = C(P + fw * 1.4 + sd * 0.5 + Vector((0, 0, 2.85))); b = C(P + fw * 1.2 + sd * 0.45 + Vector((0, 0, 2.8))); t = (x, y, 0.8); lens = 22
    elif kind == "over":
        a = C(P - fw * 0.9 + sd * 0.45 + Vector((0, 0, 1.8))); b = C(P - fw * 0.8 + sd * 0.4 + Vector((0, 0, 1.78))); t = tuple(P + fw * 2.5 + Vector((0, 0, 1.3))); lens = 28
    else:  # medium
        a = C(P + fw * 2.3 + sd * 0.6 + Vector((0, 0, 1.55))); b = C(P + fw * 2.1 + sd * 0.45 + Vector((0, 0, 1.55))); t = (x, y, 1.2); lens = 32
    aim(a, t, f0, lens); aim(b, t, f1, lens)


def lights(kind, f0, f1):
    def setk(l, f, e):
        l.data.energy = e; l.data.keyframe_insert("energy", frame=f)
    base = {"ceil": 380, "win": 160, "lamp": 120, "fill": 110}
    if kind == "dark":
        vals = {"ceil": 15, "win": 25, "lamp": 140, "fill": 30}
    else:
        vals = base
    for f in (f0, f1):
        setk(ceil_light, f, vals["ceil"]); setk(win_light, f, vals["win"]); setk(lamp, f, vals["lamp"]); setk(fill, f, vals["fill"])
    if kind == "flicker":
        f = f0
        while f < f1:
            setk(ceil_light, f, random.choice([380, 10, 250, 5])); f += random.randint(2, 6)
    for o in (ceil_light, win_light, lamp, fill):
        for fc in (o.data.animation_data.action.fcurves if o.data.animation_data else []):
            for k in fc.keyframe_points:
                k.interpolation = "CONSTANT"

# ---------------------------------------------------------------- build the timeline from the shot list
if not SHOTS:
    SHOTS = {"fps": FPS, "shots": [
        {"dur": 3, "cam": "wide", "who": "A", "act": "walk", "to": "painting", "light": "normal"},
        {"dur": 2.5, "cam": "close", "who": "A", "act": "look", "light": "normal"},
        {"dur": 3, "cam": "over", "who": "A", "act": "push_painting", "light": "dark"},
        {"dur": 2.5, "cam": "medium", "who": "B", "act": "laugh", "light": "flicker"}]}
FPS = SHOTS.get("fps", FPS); scn.render.fps = FPS
f = 1
marks = []
STATE = {"open": False}
for s in SHOTS["shots"]:
    p = CAST.get(s.get("who", "A"), CAST["A"])
    n = max(int(s.get("dur", 3) * FPS), FPS)
    f0, f1 = f, f + n - 1
    act = s.get("act", "idle"); to = SPOTS.get(s.get("to", ""), None)
    other = CAST["B" if p is CAST["A"] else "A"]
    idle(other, f0, f1)
    if act in ("walk", "run") and to:
        if s.get("to") == "tunnel":
            if not STATE["open"]:
                open_thing(paint_hinge, f0, f0 + 10, -80); STATE["open"] = True
            mid = f0 + (f1 - f0) // 2
            walk(p, f0, mid, (-0.6, 2.2), run=act == "run")
            walk(p, mid, f1 - 2, (-0.6, 4.3), run=act == "run")
        else:
            tgt = (to[0], to[1] - 0.55)
            if p["root"].location.y > 3.0:  # come back out of the tunnel first
                mid = f0 + (f1 - f0) // 2
                walk(p, f0, mid, (-0.6, 2.2), run=act == "run")
                walk(p, mid, f1 - 2, tgt, run=act == "run")
            else:
                walk(p, f0, f1 - 2, tgt, run=act == "run")
    elif act == "look":
        look_around(p, f0, f1)
    elif act == "scared":
        scared(p, f0, f1)
    elif act == "laugh":
        laugh(p, f0, f1)
    elif act == "fall":
        fall(p, f0, f1)
    elif act == "point":
        point(p, f0, f1)
    elif act in ("push_painting", "open_door", "search_wall"):
        tgt = {"push_painting": "painting", "open_door": "door", "search_wall": "painting"}[act]
        face(p, f0, SPOTS[tgt]); reach(p, f0, f1)
        if act == "push_painting" and not STATE["open"]:
            open_thing(paint_hinge, f0 + n // 3, f1, -80); STATE["open"] = True
        elif act == "open_door":
            open_thing(door_hinge, f0 + n // 3, f1, 85)
    else:
        idle(p, f0, f1)
    scn.frame_set(f1)
    shot_camera(s.get("cam", "medium"), p, f0, f1)
    lights(s.get("light", "normal"), f0, f1)
    marks.append((f0, f1))
    f = f1 + 1
scn.frame_start, scn.frame_end = 1, f - 1
# camera cuts: constant interpolation between the end key of one shot and the start of the next
for fc in (cam.animation_data.action.fcurves if cam.animation_data else []):
    for k in fc.keyframe_points:
        k.interpolation = "LINEAR"

if PREVIEW:  # one still from the middle of every shot
    for i, (a, b) in enumerate(marks):
        scn.frame_set((a + b) // 2)
        scn.render.filepath = os.path.join(OUT, f"shot_{i:02d}.png")
        bpy.ops.render.render(write_still=True)
elif "--info" in argv:
    pass
else:
    if RANGE:
        scn.frame_start, scn.frame_end = max(RANGE[0], 1), min(RANGE[1], f - 1)
    scn.render.resolution_percentage = 75  # 540x960, upscaled in compose
    scn.render.use_persistent_data = True
    scn.cycles.use_adaptive_sampling = True
    scn.cycles.max_bounces = 3
    scn.render.image_settings.file_format = "JPEG"
    scn.render.image_settings.quality = 94
    scn.render.filepath = os.path.join(OUT, "f_####")
    bpy.ops.render.render(animation=True)
print("DONE frames", scn.frame_start, scn.frame_end)
