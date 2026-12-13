# Why your floor squeaks (3d-91): "That squeak in your floor is a nail sliding up and down in its hole."
# Stations: (H) hallway at the origin, real scale: oak plank floor, plywood subfloor, 2x10 joists (16 in on centre) cut open along the front edge,
#   plaster wall with a snowy window, a floor register, dark crawlspace; (X) the squeak spot at 4x, cut in half through the nail, at x = XX:
#   one joist, the subfloor sheet + finish boards (rig moves up/down), a smooth nail fixed in the joist, the gap, gold "step" sole pad (no person),
#   cyan squeak rings, red rub glow, blue moisture beads, a second nail that backs out, the shim, a screw with glowing threads, wood chips (rigid);
# (N) a generic old wooden corridor at x = NX (dark planks on beams, paper-panel walls, warm lanterns; not a replica of a real building), its
#   under-floor cut open at the front: a metal clamp riding on a nail in the beam; (F) the joist from BELOW at 2x, x = FX: the gap, a shim with a
#   gold glue bead tapped in, concrete crawlspace floor with grit (scatter). Illustrative, gaps exaggerated. No brand, no numerals, no people. 1 unit = 1 cm.
# Run from the episode folder:
#   blender -b -y -P build_scene.py -- --save scene.blend [--stills f1,f2 --pct 25 --samples 8 --out checks] [--anim --out frames] [--cpu] [--no-rigid-bake]
import bpy, bmesh, json, math, os, random, sys
from mathutils import Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
arg = lambda n, d=None: ARGS[ARGS.index(n) + 1] if n in ARGS else d
HERE = os.path.dirname(os.path.abspath(__file__))
WORDS = json.load(open(os.path.join(HERE, "assets", "vo", "audio_meta.json"), encoding="utf-8"))["scenes"][0]["words"]
FPS, VO = 30, 0.30
DUR = round(WORDS[-1]["end"] + VO + 1.0, 2)      # CTA ending (19-20 Nov): question + "Tell me in the comments.", then ~1 s fade
FRAMES = int(round(DUR * FPS))
F = lambda t: max(1, int(round(t * FPS)) + 1)
random.seed(91)

# ---------- word cues: every word is a cue: "nail", "nail2", ... (n-th occurrence), same names in timeline.json ----------
norm = lambda s: "".join(ch for ch in s.lower() if ch.isalnum())
C, _cnt = {}, {}
for w in WORDS:
    n = norm(w["text"]); _cnt[n] = _cnt.get(n, 0) + 1
    C[n if _cnt[n] == 1 else f"{n}{_cnt[n]}"] = round(VO + w["start"], 3)
C["end"] = DUR
def cue(name): return C[name]

bpy.ops.wm.read_factory_settings(use_empty=True)
sys.path.insert(0, os.path.join(HERE, "..", "..", "pipeline3d"))
import fx
EXT = fx.extensions()          # BoltFactory etc. on the laptop; only warnings in the cloud
scene = bpy.context.scene
prefs = bpy.context.preferences.edit
scene.gravity = (0.0, 0.0, -981.0)               # cm/s^2

def key(owner, path, frame, value=None, interp="BEZIER", index=-1):
    prefs.keyframe_new_interpolation_type = interp
    if value is not None:
        if index >= 0: getattr(owner, path)[index] = value
        else: setattr(owner, path, value)
    owner.keyframe_insert(path, frame=frame, index=index)
def vis(obj, frame, hidden):
    for o in [obj] + list(obj.children_recursive):
        key(o, "hide_render", frame, hidden, "CONSTANT"); key(o, "hide_viewport", frame, hidden, "CONSTANT")
def windows(obj, wins):
    """Visible only inside the given (t0, t1) windows."""
    vis(obj, 1, True)
    for t0, t1 in wins:
        if t0 <= 0: vis(obj, 1, False)
        else: vis(obj, F(t0), False)
        if t1 < DUR: vis(obj, F(t1), True)
def _fcs(owner):
    ad = owner.animation_data; act = ad.action
    try: return act.fcurves
    except AttributeError:
        from bpy_extras import anim_utils
        return anim_utils.action_get_channelbag_for_slot(act, ad.action_slot).fcurves
def bake(owner, path, index, values):
    owner.keyframe_insert(path, index=index, frame=1)
    fc = _fcs(owner).find(path, index=index)
    fc.keyframe_points.clear(); fc.keyframe_points.add(len(values)); co = []
    for i, v in enumerate(values): co += [i + 1, v]
    fc.keyframe_points.foreach_set("co", co); fc.keyframe_points.foreach_set("interpolation", [1] * len(values)); fc.update()
def bake_scalar(owner, path, values):
    owner.keyframe_insert(path, frame=1)
    fcs = _fcs(owner); fc = fcs.find(path) or fcs.find(path, index=0)
    fc.keyframe_points.clear(); fc.keyframe_points.add(len(values)); co = []
    for i, v in enumerate(values): co += [i + 1, v]
    fc.keyframe_points.foreach_set("co", co); fc.keyframe_points.foreach_set("interpolation", [1] * len(values)); fc.update()
TS = [(fr - 1) / FPS for fr in range(1, FRAMES + 1)]
def bake_loc(o, fn):
    vals = [fn(t) for t in TS]
    for ax in range(3): bake(o, "location", ax, [v[ax] for v in vals])
def bake_scale(o, fn):
    vals = [fn(t) for t in TS]
    for ax in range(3): bake(o, "scale", ax, [v[ax] for v in vals])
def zrot(o, fn): o.rotation_mode = "XYZ"; bake(o, "rotation_euler", 2, [fn(t) for t in TS])
CL = bpy.data.collections.new("Set"); scene.collection.children.link(CL)

# ---------- easing (all clamped) ----------
def clamp01(x): return max(0.0, min(1.0, x))
def ease(p): p = clamp01(p); return p * p * (3 - 2 * p)
def PW(keys):
    keys = [(t_, Vector(v) if isinstance(v, (tuple, list)) else v) for t_, v in keys]
    def f(t):
        if t <= keys[0][0]: return keys[0][1]
        for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
            if t <= t1: return v0 + (v1 - v0) * ease((t - t0) / (t1 - t0)) if t1 > t0 else v1
        return keys[-1][1]
    return f
def pop(t, t0, d=0.25):
    p = (t - t0) / d
    if p <= 0: return 0.0
    if p >= 1.6: return 1.0
    if p <= 1: return 1.12 * ease(p)
    return 1.12 - 0.12 * ease((p - 1) / 0.6)

# ---------- materials ----------
def new_mat(name):
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    return m, m.node_tree, next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
def mat(name, rgb, rough=0.5, metallic=0.0, emit_rgb=(1.0, 0.74, 0.27), alpha=1.0):
    m, nt, b = new_mat(name)
    b.inputs["Base Color"].default_value = (*rgb, 1); b.inputs["Metallic"].default_value = metallic; b.inputs["Roughness"].default_value = rough
    b.inputs["Emission Color"].default_value = (*emit_rgb, 1); b.inputs["Emission Strength"].default_value = 0.0
    if alpha < 1.0: b.inputs["Alpha"].default_value = alpha
    return m, b
def emat(name, rgb, s):
    m, b = mat(name, (0.02, 0.02, 0.02), emit_rgb=rgb); b.inputs["Emission Strength"].default_value = s; return m, b
def glow(bsdf, keys):
    inp = bsdf.inputs["Emission Strength"]
    for t, v in keys: inp.default_value = v; inp.keyframe_insert("default_value", frame=F(t))
def pbr(tex, scale_per_m, dirt, name, bright=1.0):
    return fx.pbr(tex, scale=scale_per_m * 0.01, dirt=dirt, name=name, bright=bright)   # scene unit = cm
def linearize(idb):
    ad = getattr(idb, "animation_data", None)
    if not ad or not ad.action: return
    for fc in _fcs(idb):
        for kp in fc.keyframe_points: kp.interpolation = "LINEAR"
def linearize_all():
    for m_ in bpy.data.materials:
        if m_.node_tree: linearize(m_.node_tree)
    for l_ in bpy.data.lights: linearize(l_)

GOLD = (0.98, 0.74, 0.27); CYAN = (0.30, 0.92, 1.0); RED = (1.0, 0.30, 0.24); GREEN = (0.35, 1.0, 0.45); BLUE = (0.35, 0.65, 1.0); ORANGE = (1.0, 0.5, 0.18)
M_OAK = pbr("wood_floor", 1.0, 0.25, "Oak")                    # finish floor (real scale)
M_OAKX = pbr("wood_floor", 4.0, 0.25, "OakX")                  # same boards at 4x (texture scaled with the model)
M_PLY = pbr("plywood", 1.0, 0.3, "Ply")
M_PLYX = pbr("plywood", 4.0, 0.3, "PlyX"); M_PLYF = pbr("plywood", 2.0, 0.35, "PlyF")
M_JOIST = pbr("rough_wood", 1.0, 0.35, "Joist"); M_JOISTX = pbr("rough_wood", 4.0, 0.35, "JoistX"); M_JOISTF = pbr("rough_wood", 2.0, 0.4, "JoistF")
M_WALL = pbr("painted_plaster_wall", 1.0, 0.15, "Plaster")
M_CONC = pbr("concrete_floor_02", 1.0, 0.4, "Concrete")
M_OLD = pbr("dark_wooden_planks", 1.0, 0.35, "OldPlanks"); M_OLDX = pbr("dark_wooden_planks", 1.0, 0.4, "OldBeam")
M_BASE = mat("Baseboard", (0.92, 0.91, 0.88), 0.35)[0]
M_DARK = mat("Void", (0.012, 0.012, 0.014), 0.9)[0]
M_BACK = mat("StudioBack", (0.035, 0.04, 0.05), 0.8)[0]
M_HOLE = mat("HoleDark", (0.02, 0.015, 0.01), 0.9)[0]
M_STEEL, B_STEEL = mat("NailSteel", (0.62, 0.63, 0.66), 0.32, 1.0, emit_rgb=RED)
M_STEEL2, B_STEEL2 = mat("NailSteel2", (0.62, 0.63, 0.66), 0.32, 1.0, emit_rgb=RED)
M_SCREW, B_SCREW = mat("ScrewZinc", (0.80, 0.70, 0.40), 0.3, 1.0, emit_rgb=GOLD)
M_CLAMP, B_CLAMP = mat("ClampIron", (0.18, 0.17, 0.16), 0.55, 1.0, emit_rgb=CYAN)
M_PAD, B_PAD = mat("StepPad", (0.98, 0.74, 0.27), 0.35, emit_rgb=GOLD, alpha=0.85)
B_PAD.inputs["Emission Strength"].default_value = 0.5
M_RING, B_RING = emat("SqueakRing", CYAN, 6.0)
M_REDRING, _ = emat("RedRing", RED, 6.0)
M_BEAD, _ = emat("Moisture", BLUE, 4.0)
M_WARM, _ = emat("WarmAir", ORANGE, 4.0)
M_GLUE, B_GLUE = mat("Glue", (0.95, 0.80, 0.35), 0.25, emit_rgb=GOLD); B_GLUE.inputs["Emission Strength"].default_value = 0.6
M_SHIM = pbr("rough_wood", 2.0, 0.1, "Shim", bright=1.4)
M_SKY, _ = emat("WinterSky", (0.36, 0.45, 0.62), 1.4)
M_PAPER, _ = emat("PaperPanel", (1.0, 0.86, 0.62), 0.9)
M_LANTERN, _ = emat("Lantern", (1.0, 0.62, 0.28), 8.0)
M_GRILLE = mat("Register", (0.75, 0.75, 0.73), 0.4, 1.0)[0]

# ---------- geometry helpers ----------
def mesh_obj(name, bm, mats, parent=None):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for m_ in (mats if isinstance(mats, (list, tuple)) else [mats]):
        if m_: me.materials.append(m_)
    o = bpy.data.objects.new(name, me); CL.objects.link(o)
    if parent: o.parent = parent; o.matrix_parent_inverse = Matrix.Identity(4)
    return o
def add_box(bm, x0, x1, y0, y1, z0, z1):
    (x0, x1), (y0, y1), (z0, z1) = sorted((x0, x1)), sorted((y0, y1)), sorted((z0, z1))
    r = bmesh.ops.create_cube(bm, size=1.0); vs = r["verts"]
    bmesh.ops.scale(bm, verts=vs, vec=(x1 - x0, y1 - y0, z1 - z0))
    bmesh.ops.translate(bm, verts=vs, vec=((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)); return vs
def box(name, x0, x1, y0, y1, z0, z1, m_, parent=None, bevel=0.0):
    bm = bmesh.new(); add_box(bm, x0, x1, y0, y1, z0, z1)
    if bevel: bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, profile=0.5, affect="EDGES")
    return mesh_obj(name, bm, m_, parent)
def cyl(name, r, depth, center, m_, parent=None, seg=24, r2=None, axis="Z"):
    bm = bmesh.new()
    res = bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=depth); vs = res["verts"]
    if axis == "X": bmesh.ops.rotate(bm, verts=vs, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(90), 3, "Y"))
    if axis == "Y": bmesh.ops.rotate(bm, verts=vs, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(90), 3, "X"))
    bmesh.ops.translate(bm, verts=vs, vec=center)
    o = mesh_obj(name, bm, m_, parent)
    try: o.data.shade_smooth()
    except Exception: pass
    return o
def empty(name, loc=(0, 0, 0), parent=None):
    o = bpy.data.objects.new(name, None); CL.objects.link(o); o.location = loc
    if parent: o.parent = parent; o.matrix_parent_inverse = Matrix.Identity(4)
    return o
def torus(name, R, r, m_, segU=48, segV=10):
    bm = bmesh.new()
    rings = [[bm.verts.new(((R + r * math.cos(2 * math.pi * k / segV)) * math.cos(2 * math.pi * i / segU),
                            (R + r * math.cos(2 * math.pi * k / segV)) * math.sin(2 * math.pi * i / segU), r * math.sin(2 * math.pi * k / segV)))
              for k in range(segV)] for i in range(segU)]
    for i in range(segU):
        a, b = rings[i], rings[(i + 1) % segU]
        for k in range(segV): bm.faces.new([a[k], a[(k + 1) % segV], b[(k + 1) % segV], b[k]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = mesh_obj(name, bm, m_)
    try: o.data.shade_smooth()
    except Exception: pass
    return o
def sphere(name, r, m_, loc=(0, 0, 0), sub=2):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    o = mesh_obj(name, bm, m_); o.location = loc
    try: o.data.shade_smooth()
    except Exception: pass
    return o
def curve_obj(name, pts, r, m_, parent=None):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = r; cu.bevel_resolution = 3
    sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1)
    for p_, q in zip(sp.points, pts): p_.co = (*q, 1)
    o = bpy.data.objects.new(name, cu); CL.objects.link(o); cu.materials.append(m_)
    if parent: o.parent = parent; o.matrix_parent_inverse = Matrix.Identity(4)
    return o
def sole(name, length, width, th, m_):
    """Stylised shoe-sole pad (rounded outline), lying flat, centred at the origin. A 'step' marker, not a person."""
    n = 40; pts = []
    for i in range(n):
        a = 2 * math.pi * i / n; x = 0.5 * length * math.cos(a)
        wf = 0.5 * width * (1.0 if x > 0 else 0.78) * (0.85 + 0.15 * math.cos(2 * a))
        pts.append((x, wf * math.sin(a)))
    bm = bmesh.new(); bot = [bm.verts.new((x, y, 0)) for x, y in pts]; top = [bm.verts.new((x, y, th)) for x, y in pts]
    bm.faces.new(bot[::-1]); bm.faces.new(top)
    for i in range(n): bm.faces.new([bot[i], bot[(i + 1) % n], top[(i + 1) % n], top[i]])
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=th * 0.3, segments=2, profile=0.5, affect="EDGES")
    o = mesh_obj(name, bm, m_)
    try: o.data.shade_smooth()
    except Exception: pass
    return o
def wedge(name, x0, x1, y0, y1, z0, h_thick, m_, parent=None):
    """Shim: thick end at x1 (height h_thick), thin end at x0 (0.15 h)."""
    bm = bmesh.new(); h0 = 0.15 * h_thick
    v = [bm.verts.new(p) for p in [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z0 + h0), (x1, y0, z0 + h_thick), (x1, y1, z0 + h_thick), (x0, y1, z0 + h0)]]
    for f in [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]: bm.faces.new([v[i] for i in f])
    return mesh_obj(name, bm, m_, parent)
def area(name, loc, size, energy, rgb=(1, 1, 1), target=None):
    d_ = bpy.data.lights.new(name, "AREA"); d_.size = size; d_.energy = energy; d_.color = rgb
    o = bpy.data.objects.new(name, d_); scene.collection.objects.link(o); o.location = loc
    if target: o.rotation_euler = (Vector(target) - o.location).to_track_quat("-Z", "Y").to_euler()
    return o, d_
def point(name, loc, energy, rgb=(1, 1, 1), radius=2.0):
    d_ = bpy.data.lights.new(name, "POINT"); d_.energy = energy; d_.color = rgb; d_.shadow_soft_size = radius
    o = bpy.data.objects.new(name, d_); scene.collection.objects.link(o); o.location = loc; return o, d_
def ring_burst(name, loc, times, R0=2.0, R1=26.0, dur=0.55, m_=M_RING, axis="Y", r=0.35):
    """One ring per time: expands R0 -> R1 and fades (shrinks the tube) over dur. axis = ring normal."""
    out = []
    for k, t0 in enumerate(times):
        o = torus(f"{name}{k}", 1.0, 0.035, m_); o.location = loc            # thin tube: the ring is scaled up as a whole
        if axis == "Y": o.rotation_euler = (math.radians(90), 0, 0)
        if axis == "X": o.rotation_euler = (0, math.radians(90), 0)
        windows(o, [(t0, t0 + dur)])
        bake_scale(o, lambda t, t0=t0: (lambda p: (R0 + (R1 - R0) * p, R0 + (R1 - R0) * p, max(0.05, 1 - p)))(clamp01((t - t0) / dur)))
        out.append(o)
    return out
def drift_beads(name, n, box_, rise, m_, t0, t1, r=0.6, seed=0):
    rnd = random.Random(seed); out = []
    me_ = None
    for k in range(n):
        x0, x1, y0, y1, z0, z1 = box_
        p0 = Vector((rnd.uniform(x0, x1), rnd.uniform(y0, y1), rnd.uniform(z0, z1)))
        ph = rnd.uniform(0, 1); per = rnd.uniform(1.0, 1.6)
        o = sphere(f"{name}{k}", r * rnd.uniform(0.7, 1.2), m_, sub=1)
        windows(o, [(t0, t1)])
        bake_loc(o, lambda t, p0=p0, ph=ph, per=per: p0 + Vector((0.3 * math.sin(3 * t + ph * 6), 0, rise * (((t - t0) / per + ph) % 1.0))))
        out.append(o)
    return out

# =====================================================================================================
# (H) hallway at the origin, real scale. Floor top z = 0. Joists run along y (front cut at y = -100).
# =====================================================================================================
FIN_T, SUB_T, J_H, J_W = 1.9, 1.9, 23.5, 3.8          # 3/4 in oak, 3/4 in plywood, 2x10 joist (actual 1.5 x 9.25 in)
Z_SUB = -FIN_T; Z_J = -FIN_T - SUB_T
H_FIN = empty("HFinishRig")                           # finish boards lift away on "subfloor" (4.9-5.6), back before the next H shot
PLANK_W = 12.7
for i in range(int(400 / PLANK_W)):
    y0 = -100 + i * PLANK_W; xs = [-200]
    x = -200 + random.uniform(40, 140)
    while x < 200: xs.append(x); x += random.uniform(90, 180)
    xs.append(200)
    for j, (a, b) in enumerate(zip(xs, xs[1:])):
        o = box(f"HPlank{i}_{j}", a + 0.1, b - 0.1, y0 + 0.08, y0 + PLANK_W - 0.08, Z_SUB, 0.0 + random.uniform(-0.05, 0.05), M_OAK, H_FIN, bevel=0.15)
SQK = None                                                     # the squeaky board = the row-11 plank under x = 14 (dips under the pad)
for nm in [n for n in bpy.data.objects.keys() if n.startswith("HPlank11_")]:
    o = bpy.data.objects[nm]; xs_ = [v.co.x for v in o.data.vertices]
    if min(xs_) < 14 < max(xs_): SQK = o
PAD_Y = -100 + 11 * PLANK_W + PLANK_W / 2
bake_loc(H_FIN, PW([(0, (0, 0, 0)), (cue("boards"), (0, 0, 0)), (cue("subfloor") - 0.2, (0, 0, 7.0)), (cue("as") - 0.4, (0, 0, 7.0)), (cue("as") - 0.05, (0, 0, 0))]))
for i, x0 in enumerate(range(-200, 200, 122)):                # plywood sheets (4 ft) with a seam
    box(f"HSub{i}", x0 + 0.15, min(200, x0 + 122) - 0.15, -100, 300, Z_J, Z_SUB, M_PLY)
J_X = [-162.4 + 40.6 * k for k in range(9)]
for k, xj in enumerate(J_X): box(f"HJoist{k}", xj - J_W / 2, xj + J_W / 2, -100, 300, Z_J - J_H, Z_J, M_JOIST, bevel=0.2)
box("HRim", -200, 200, 296, 300, Z_J - J_H, Z_J, M_JOIST)
box("HCrawl", -260, 260, -140, 320, -95, -90, M_CONC)
box("HFrontVoid", -400, 400, -102, -101, -200, Z_J - J_H - 2, M_DARK)          # dark below the joists in the cut face
box("HWall", -220, 220, 300, 312, 0, 260, M_WALL)
box("HBaseboard", -220, 220, 298.6, 300, 0, 9.5, M_BASE, bevel=0.3)
box("HWinFrameL", 36, 40, 297, 300, 90, 214, M_BASE); box("HWinFrameR", 140, 144, 297, 300, 90, 214, M_BASE)
box("HWinFrameB", 36, 144, 296, 300, 86, 90, M_BASE); box("HWinFrameT", 36, 144, 297, 300, 214, 218, M_BASE)
box("HWinMullion", 88, 92, 298, 300, 90, 214, M_BASE)
WALL = bpy.data.objects["HWall"]
cut_ = box("HWinCut", 40, 140, 280, 330, 90, 214, M_DARK); cut_.hide_render = True; cut_.hide_viewport = True
bo = WALL.modifiers.new("Window", "BOOLEAN"); bo.object = cut_; bo.operation = "DIFFERENCE"
box("HOutsideSky", -100, 300, 420, 422, -50, 400, M_SKY)
SNOWE = box("HSnowEmitter", -40, 240, 330, 400, 260, 262, M_SKY)
pm_snow = fx.particles(SNOWE, "dust", -150, FRAMES, count=1600)                 # snow outside the window
if pm_snow:
    ps = pm_snow.particle_system.settings; ps.normal_factor = -0.4; ps.lifetime = 140; ps.particle_size = 1.8; ps.effector_weights.gravity = 0.06
    ps.instance_object.data.materials[0] = emat("Snow", (1, 1, 1), 4.0)[0]
SNOWE.show_instancer_for_render = False; SNOWE.show_instancer_for_viewport = False
box("HRegister", -100, -70, 255, 265, -0.2, 0.25, M_GRILLE)
for k in range(6): box(f"HRegSlat{k}", -99, -71, 256 + 1.5 * k, 256.6 + 1.5 * k, 0.25, 0.5, M_DARK)
T_W0, T_W1 = cue("winter") - 0.6, cue("air") + 0.2
drift_beads("HWarm", 22, (-98, -72, 256, 264, 1, 40), 70, M_WARM, T_W0, T_W1, r=0.9, seed=3)
H_PAD = sole("HPad", 27, 10, 1.0, M_PAD)
H_TL = [(0.0, 6.0), (0.25, 0.0), (1.25, 0.0), (1.55, 5.0), (1.8, 0.0), (2.5, 0.0)]     # pad height above the board (hook)
H_PRESS = lambda t: (1.0 - clamp01(PW(H_TL)(t) / 1.0)) if t < 2.5 else 0.0
H_PAD.location = (14, PAD_Y, 0.15); bake_loc(H_PAD, lambda t: Vector((14, PAD_Y, 0.15 + PW(H_TL)(t) - 0.5 * H_PRESS(t))))
windows(H_PAD, [(0.0, 2.45)])
bake_loc(SQK, lambda t: Vector((0, 0, -0.5 * H_PRESS(t))))
ring_burst("HRing", (14, PAD_Y, 0.6), [0.3, 0.55, 1.85], R0=2, R1=30, dur=0.6, axis="Z", r=0.25)

# =====================================================================================================
# (X) the squeak spot at 4x, cut in half through the nail (the cut face is the plane y = 0, camera at -y).
# =====================================================================================================
XX = 1000.0
S4 = 4.0
XJW, XJH, XST, XFT = J_W * S4, 98.0, SUB_T * S4, FIN_T * S4
NAIL_X = -3.0; NAIL2_X = 3.6
# gap (unpressed) and press (0..1) over time
T_GAP_OPEN = (cue("gap") - 0.2, cue("joist") + 0.1)
GAP = PW([(0, 2.0), (cue("under") + 0.1, 2.0), (cue("under") + 0.2, 0.0),   # hook reset just after the cut (was 4.8/4.9 s; 13 Dec: promise line moved "Under")
          (T_GAP_OPEN[0], 0.0), (T_GAP_OPEN[1], 2.0), (cue("shrinks2"), 2.0), (cue("grow") + 0.1, 3.2), (DUR, 3.2)])
def press_fn(t):
    ev_ = [(2.55, 2.85, 3.05, 3.35), (3.45, 3.75, 3.95, 4.25),                                      # hook: two slides
           (cue("bends"), cue("gap2"), cue("springs"), cue("springs") + 0.35),                        # the slow step
           (cue("wood2"), cue("wood2") + 0.2, cue("wood2") + 0.55, cue("wood2") + 0.75),
           (cue("every"), cue("every") + 0.2, cue("every") + 0.55, cue("every") + 0.75),
           (cue("squeak2") - 0.1, cue("squeak2") + 0.1, cue("squeak2") + 0.6, cue("squeak2") + 0.8)]
    if t >= cue("winter"): return 0.0                          # from the winter beat on the sheet rests up (shim later holds it)
    for a, b, c, d in ev_:
        if a <= t < b: return ease((t - a) / (b - a))
        if b <= t < c: return 1.0
        if c <= t < d: return 1.0 - ease((t - c) / (d - c))
    return 0.0
PRESS_EV = [2.55, 3.45, cue("bends"), cue("wood2"), cue("every"), cue("squeak2") - 0.1]
X_RIG = empty("XSheetRig", (XX, 0, 0))
bake_loc(X_RIG, lambda t: Vector((XX, 0, -GAP(t) * press_fn(t))))
box("XSub", -170, 170, 0, 160, 0, XST, M_PLYX, X_RIG, bevel=0.4)
X_FIN = empty("XFinRig", (0, 0, 0), X_RIG)
for i, (a, b) in enumerate([(-170, -96), (-96, -12), (-12, 70), (70, 170)]):
    box(f"XFin{i}", a + 0.3, b - 0.3, 0, 160, XST, XST + XFT, M_OAKX, X_FIN, bevel=0.6)
T_FIN_OFF = cue("then") + 0.05
bake_loc(X_FIN, PW([(0, (0, 0, 0)), (T_FIN_OFF, (0, 0, 0)), (T_FIN_OFF + 0.5, (0, 60, 300)), (DUR, (0, 60, 300))]))
box("XSubHole", NAIL_X - 1.05, NAIL_X + 1.05, -0.06, 0.4, 0, XST - 3.5, M_HOLE, X_RIG)          # the hole in the sheet (dark slot on the cut face)
box("XSubRecess", NAIL_X - 2.2, NAIL_X + 2.2, -0.06, 0.4, XST - 3.5, XST, M_HOLE, X_RIG)         # countersink pocket above the head
X_JOIST = box("XJoist", -XJW / 2, XJW / 2, 0, 160, -XJH, 0, M_JOISTX, bevel=0.5)
X_JOIST.location = (XX, 0, 0)
for v in X_JOIST.data.vertices: v.co.z += XJH                 # origin at the joist bottom: scale z = shrink from the top
X_JOIST.location = (XX, 0, -XJH)
bake_scale(X_JOIST, lambda t: (1, 1, (XJH - GAP(t)) / XJH))
box("XJoistHole", NAIL_X - 1.05, NAIL_X + 1.05, -0.06, 0.4, XJH - 24.0, XJH - 0.1, M_HOLE, X_JOIST)
box("XBack", XX - 600, XX + 600, 200, 204, -400, 400, M_BACK)
box("XFloorStudio", XX - 400, XX + 400, -300, 200, -XJH - 3, -XJH, M_BACK)
X_NAIL = empty("XNail", (XX + NAIL_X, 0, 0))
cyl("XNailShank", 0.8, 27.0, (0, 0, -24.0 + 13.5), M_STEEL, X_NAIL, seg=20)
cyl("XNailTip", 0.8, 2.0, (0, 0, -25.0), M_STEEL, X_NAIL, seg=20, r2=0.05)
cyl("XNailHead", 1.9, 0.6, (0, 0, XST - 3.5 + 0.3), M_STEEL, X_NAIL, seg=28)
# rub glow: red while the sheet slides along the shank
def speed(t, dt=1 / 30): return abs(GAP(t) * press_fn(t) - GAP(t - dt) * press_fn(t - dt)) / dt
RUB = [(t, min(6.0, 1.6 * speed(t))) for t in TS[::2]]
glow(B_STEEL, RUB)
SQUEAK_T = [2.6, 3.5, cue("closes"), cue("rubs"), cue("wood2") + 0.05, cue("every") + 0.05, cue("squeak2")]
ring_burst("XRing", (XX + NAIL_X, -1.5, XST * 0.4), SQUEAK_T, R0=3, R1=60, dur=0.7, r=0.6)
ring_burst("XRingB", (XX + NAIL_X, -1.5, XST * 0.4), [cue("squeak2") + 0.15, cue("squeak2") + 0.3], R0=3, R1=90, dur=0.8, r=0.9)
# dust puff from the gap when the sheet slams down
DUSTE = box("XDustEmitter", XX - 40, XX + 40, -2, 2, -1.0, 0.0, M_DARK)
pm_dust = fx.particles(DUSTE, "dust", F(cue("closes")) - 2, F(cue("squeak2")) + 4, count=160)
if pm_dust:
    ps = pm_dust.particle_system.settings; ps.normal_factor = 6; ps.lifetime = 40; ps.particle_size = 0.35; ps.effector_weights.gravity = 0.15
DUSTE.show_instancer_for_render = False; DUSTE.show_instancer_for_viewport = False
# moisture leaves the wood (dries out / winter)
drift_beads("XDry", 26, (XX - 160, XX + 160, -3, -1, -60, XST + XFT), 45, M_BEAD, cue("dries") - 0.1, cue("gap") + 0.4, r=0.9, seed=7)
drift_beads("XDryW", 30, (XX - 160, XX + 160, -3, -1, -60, XST + XFT), 45, M_BEAD, cue("air") + 0.1, cue("grow") + 0.6, r=0.9, seed=8)
# the step pad on the floor at 4x
X_PAD = sole("XPad", 108, 40, 4.0, M_PAD)
pad_up = PW([(0, 30.0), (2.4, 30.0), (2.5, 0.0), (cue("under") - 0.3, 0.0),
             (cue("now") - 0.1, 60.0), (cue("step") + 0.05, 60.0), (cue("on") + 0.05, 0.0), (cue("lift"), 0.0), (cue("foot") + 0.1, 40.0), (cue("wood2") - 0.25, 40.0),
             (cue("wood2") - 0.02, 0.0), (cue("wood2") + 0.55, 0.0), (cue("wood2") + 0.8, 25.0), (cue("every") - 0.22, 25.0), (cue("every") - 0.02, 0.0),
             (cue("every") + 0.55, 0.0), (cue("every") + 0.8, 25.0), (cue("squeak2") - 0.3, 25.0), (cue("squeak2") - 0.1, 0.0), (cue("squeak2") + 0.6, 0.0), (cue("squeak2") + 0.9, 40.0),
             (cue("so3") - 0.3, 40.0), (cue("sheet5"), 0.0), (cue("ride") + 0.2, 0.0), (cue("down3") + 0.1, 25.0), (cue("no") - 0.05, 0.0), (cue("no2") - 0.1, 0.0),
             (cue("no2") + 0.2, 25.0), (cue("no3") - 0.05, 0.0), (DUR, 0.0)])
X_PAD.location = (XX + 22, -14, 0)
bake_loc(X_PAD, lambda t: Vector((XX + 22, -14, XST + XFT + (60 if t >= T_FIN_OFF else 0) * 0 + (-XFT if t >= T_FIN_OFF + 0.5 else 0) - GAP(t) * press_fn(t) + pad_up(t))))
windows(X_PAD, [(2.4, cue("under") + 0.05), (cue("now") - 0.1, cue("and6") - 0.05), (cue("so3") - 0.35, DUR)])
# B7: another nail is hammered in, then works loose
X_NAIL2 = empty("XNail2", (XX + NAIL2_X, 0, 0))
cyl("XNail2Shank", 0.8, 27.0, (0, 0, -24.0 + 13.5), M_STEEL2, X_NAIL2, seg=20)
cyl("XNail2Tip", 0.8, 2.0, (0, 0, -25.0), M_STEEL2, X_NAIL2, seg=20, r2=0.05)
cyl("XNail2Head", 1.9, 0.6, (0, 0, XST + XFT + 0.3), M_STEEL2, X_NAIL2, seg=28)
TN = cue("another")
N2Z = PW([(0, 22.0), (TN - 0.05, 22.0), (TN + 0.05, 12.0), (TN + 0.2, 12.0), (TN + 0.3, 5.0), (TN + 0.45, 5.0), (TN + 0.55, 0.0), (cue("loose") - 0.15, 0.0), (cue("again") + 0.3, 6.0), (DUR, 6.0)])
bake_loc(X_NAIL2, lambda t: Vector((XX + NAIL2_X, 0, N2Z(t))))
windows(X_NAIL2, [(cue("not") - 0.1, cue("first") - 0.2)])
glow(B_STEEL2, [(0, 0.0), (cue("loose") - 0.2, 0.0), (cue("loose"), 4.0), (cue("again") + 0.4, 4.0), (cue("first"), 0.0)])
ring_burst("XRedX", (XX + NAIL2_X, -3, XST + XFT + 4), [TN + 0.05, TN + 0.3, TN + 0.55], R0=2, R1=22, dur=0.4, m_=M_REDRING, r=0.5)
# B9: shim in the gap, the screw drives in, chips fall (rigid)
X_SHIM = wedge("XShim", XX - XJW / 2 - 6, XX + XJW / 2 + 22, 0, 40, -3.2, 3.2, M_SHIM)
windows(X_SHIM, [(cue("then") - 0.3, DUR)])
box("XShimGlue", XX - XJW / 2 - 6, XX + XJW / 2 + 22, -0.4, 0.0, -3.2, -2.6, M_GLUE).parent = None
windows(bpy.data.objects["XShimGlue"], [(cue("then") - 0.3, DUR)])
X_SCREW = empty("XScrew", (XX + NAIL2_X, 0, 0))
cyl("XScrewShank", 0.75, 30.0, (0, 0, -15.0), M_SCREW, X_SCREW, seg=20)
cyl("XScrewTip", 0.75, 2.6, (0, 0, -31.3), M_SCREW, X_SCREW, seg=20, r2=0.05)
cyl("XScrewHead", 2.0, 1.2, (0, 0, 0.6), M_SCREW, X_SCREW, seg=28, r2=1.2)
turns = 9; hp = [(1.25 * math.cos(2 * math.pi * turns * i / 216), 1.25 * math.sin(2 * math.pi * turns * i / 216), -29.0 + 27.0 * i / 216) for i in range(217)]
curve_obj("XScrewThread", hp, 0.35, M_SCREW, X_SCREW)
T_S0, T_S1 = cue("screw") + 0.1, cue("joist2") + 0.15
SZ = PW([(0, XST + 40.0), (cue("then") - 0.3, XST + 40.0), (T_S0, XST + 31.0), (T_S1, XST), (DUR, XST)])
bake_loc(X_SCREW, lambda t: Vector((XX + NAIL2_X, 0, SZ(t))))
zrot(X_SCREW, lambda t: -2 * math.pi * 6 * ease((t - T_S0) / (T_S1 - T_S0)))
windows(X_SCREW, [(cue("then") - 0.3, DUR)])
glow(B_SCREW, [(0, 0.0), (cue("threads") - 0.1, 0.0), (cue("threads") + 0.15, 3.0), (cue("hold2") + 0.4, 3.0), (cue("so3"), 0.6), (cue("no3"), 0.6), (cue("no3") + 0.2, 2.5), (DUR, 2.5)])
B_SCREW.inputs["Emission Color"].default_value = (*GOLD, 1)
CHIPS = []
for k in range(7):
    o = box(f"XChip{k}", -0.9, 0.9, -0.5, 0.5, -0.25, 0.25, M_SHIM)
    o.location = (XX + NAIL2_X + random.uniform(-2, 2), random.uniform(-6, -1), XST + 3 + 1.2 * k); o.rotation_euler = (random.uniform(0, 3), random.uniform(0, 3), 0)
    CHIPS.append(o)
    windows(o, [(T_S0 + 0.3, DUR)])
XSUB = bpy.data.objects["XSub"]
fx.rigid(CHIPS, passive=[XSUB], mass=0.002, friction=0.6, bounce=0.2)
T_CHIP = T_S0 + 0.35
for o in CHIPS:
    try:
        o.rigid_body.kinematic = True; o.keyframe_insert("rigid_body.kinematic", frame=1)
        o.rigid_body.kinematic = False; o.keyframe_insert("rigid_body.kinematic", frame=F(T_CHIP)); linearize(o)
    except Exception as e: print("[fx] chip kinematic key skipped", e)

# =====================================================================================================
# (N) a generic old wooden corridor at x = NX (raised plank floor on beams, paper-panel walls, lanterns). Front cut at y = -100.
# =====================================================================================================
NX = 2000.0
NZ = 45.0                                                     # floor top
N_BOARDS = []
for k in range(26):
    y0 = -100 + k * 24
    o = box(f"NBoard{k}", NX - 100, NX + 100, y0 + 0.2, y0 + 23.8, NZ - 3, NZ, M_OLD, bevel=0.2); N_BOARDS.append((o, y0 + 12))
for k, xb in enumerate((-70, 0, 70)): box(f"NBeam{k}", NX + xb - 6, NX + xb + 6, -100, 540, 18, NZ - 3, M_OLDX, bevel=0.4)   # beams run along y, boards across them
for sx in (-1, 1):
    box(f"NSill{sx}", NX + sx * 104 - 4, NX + sx * 104 + 4, -100, 540, 0, NZ + 6, M_OLDX)
    for k in range(9):
        y0 = -100 + 70 * k
        box(f"NPanel{sx}{k}", NX + sx * 106 - 1, NX + sx * 106 + 1, y0 + 4, y0 + 66, NZ + 6, NZ + 186, M_PAPER)
        box(f"NPost{sx}{k}", NX + sx * 106 - 3, NX + sx * 106 + 3, y0, y0 + 4, NZ, NZ + 200, M_OLDX)
        for g in range(1, 6): box(f"NGrid{sx}{k}{g}", NX + sx * 104.5 - 0.6, NX + sx * 104.5 + 0.6, y0 + 4, y0 + 66, NZ + 6 + 30 * g, NZ + 7.5 + 30 * g, M_OLDX)
    box(f"NTopBeam{sx}", NX + sx * 106 - 4, NX + sx * 106 + 4, -100, 540, NZ + 186, NZ + 200, M_OLDX)
box("NCeil", NX - 120, NX + 120, -100, 540, NZ + 200, NZ + 204, M_OLDX)
box("NEndWall", NX - 120, NX + 120, 540, 544, 0, NZ + 204, M_PAPER)
box("NGround", NX - 300, NX + 300, -300, 600, -2, 0, M_CONC)
box("NFrontVoid", NX - 300, NX + 300, -102, -101, -60, 17.5, M_DARK)
for k, y in enumerate((80, 260, 440)):
    cyl(f"NLantern{k}", 6, 16, (NX - 88, y, NZ + 150), M_LANTERN, seg=16)
    point(f"NLanternL{k}", (NX - 80, y, NZ + 150), 9000.0, (1.0, 0.6, 0.3), radius=6)
# invisible walker: boards dip one after another, a chirp ring at each
T_WALK0 = cue("castle") - 0.2
STEP_T = [T_WALK0 + 0.45 * k for k in range(13)]
def n_dip(k_board, t):
    d = 0.0
    for i, ts in enumerate(STEP_T):
        kb = 2 + i                                            # board under step i
        if kb == k_board: d = max(d, 1.0 - clamp01(abs(t - ts - 0.15) / 0.3))
    return d
for kb, (o, yc) in enumerate(N_BOARDS[:16]):
    bake_loc(o, lambda t, kb=kb: Vector((0, 0, -0.8 * n_dip(kb, t))))
chirp_t = []
for i, ts in enumerate(STEP_T):
    if cue("chirping") - 0.3 <= ts <= cue("intruder"):
        chirp_t.append(ts + 0.12)
        ring_burst(f"NChirp{i}_", (NX + 20, -100 + (2 + i) * 24 + 12, NZ + 1), [ts + 0.12], R0=3, R1=55, dur=0.6, axis="Z", r=0.6)
ALARM = point("NAlarmLight", (NX, 200, NZ + 120), 0.0, RED, radius=40)[1]
for t_, v in [(0, 0.0), (cue("alarm") - 0.1, 0.0), (cue("alarm") + 0.1, 6.0e4), (cue("alarm") + 0.45, 1.0e4), (cue("alarm") + 0.7, 5.0e4), (cue("the14") + 0.2, 0.0)]:
    ALARM.energy = v; ALARM.keyframe_insert("energy", frame=F(t_))
# under-floor detail at the front cut (front board k = 0..1): clamp on the board underside, nail in the beam
T_CL0 = cue("metal") - 0.3
CL_DIPS = [cue("clamps"), cue("nails"), cue("boards2"), cue("same")]
def cl_dip(t): return max([0.0] + [1.0 - clamp01(abs(t - c_ - 0.15) / 0.28) for c_ in CL_DIPS])
NB0 = N_BOARDS[0][0]
N_CL = empty("NClampRig", (NX, -100, NZ - 3))
bake_loc(N_CL, lambda t: Vector((NX, -100, NZ - 3 - 0.8 * max(n_dip(0, t), cl_dip(t)))))
bake_loc(NB0, lambda t: Vector((0, 0, -0.8 * max(n_dip(0, t), cl_dip(t)))))
N_CL.location = (NX + 12, -100, NZ - 3)
bake_loc(N_CL, lambda t: Vector((NX + 12, -100, NZ - 3 - 0.8 * max(n_dip(0, t), cl_dip(t)))))
box("NClampTop", -6, 6, 0.0, 5, -1.0, 0, M_CLAMP, N_CL)                 # plate under the board
box("NClampLeg", -4.6, -3.0, 0.0, 5, -17, -1.0, M_CLAMP, N_CL)          # leg hanging beside the beam, a slot in it
box("NClampSlot", -4.65, -2.95, -0.06, 0.25, -14.5, -4.5, M_HOLE, N_CL)
N_NAIL = empty("NNail", (NX + 3, -99.5, 33.0))                          # nail driven into the side of the beam, through the slot
cyl("NNailShank", 0.55, 12, (0, 0, 0), M_STEEL, N_NAIL, seg=16, axis="X")
cyl("NNailHead", 1.4, 0.5, (6.2, 0, 0), M_STEEL, N_NAIL, seg=20, axis="X")
ring_burst("NClampRing", (NX + 9, -101.5, 33.0), [c_ + 0.12 for c_ in CL_DIPS], R0=2, R1=16, dur=0.55, r=0.4)
glow(B_CLAMP, [(0, 0.0), (T_CL0, 0.0), (cue("clamps"), 0.35), (cue("same") + 0.6, 0.35), (cue("same") + 0.9, 0.0)])

# =====================================================================================================
# (F) the joist from below at 2x, x = FX: subfloor underside, the gap, the shim tapped in with a glue bead. Concrete floor + grit (scatter).
# =====================================================================================================
FX_ = 3000.0
S2 = 2.0
FZ = 150.0                                                    # subfloor underside
FGAP = 2.6
box("FSub", FX_ - 200, FX_ + 200, -200, 200, FZ, FZ + SUB_T * S2, M_PLYF)
for k, xo in enumerate((-81.2, 0.0, 81.2)):
    g = FGAP if xo == 0 else 0.0
    box(f"FJoist{k}", FX_ + xo - J_W, FX_ + xo + J_W, -200, 200, FZ - J_H * S2, FZ - g, M_JOISTF, bevel=0.3)
box("FFloor", FX_ - 300, FX_ + 300, -300, 300, -2, 0, M_CONC)
for k in range(5): cyl(f"FPier{k}", 6, FZ - J_H * S2, (FX_ - 81.2 + 81.2 * (k % 3), -120 + 120 * (k // 3) + 60, (FZ - J_H * S2) / 2), M_CONC, seg=12)
GRIT = sphere("FGritDot", 0.45, M_CONC, (0, 0, -900), sub=1)
fx.scatter(bpy.data.objects["FFloor"], GRIT, density=0.004, scale_min=0.5, scale_max=1.6, seed=9)
F_SHIM = empty("FShimRig", (FX_, 0, 0))
wedge("FShim", -8, 26, -9, 9, FZ - FGAP, FGAP, M_SHIM, F_SHIM)
box("FGlue", -8, 26, -9.6, -9.0, FZ - FGAP + 0.1, FZ - FGAP + 0.9, M_GLUE, F_SHIM)
TT = [cue("tapped"), cue("into"), cue("gap3")]
SHX = PW([(0, 70.0), (cue("shim") - 0.2, 70.0), (cue("glue") + 0.2, 22.0), (TT[0] - 0.05, 22.0), (TT[0] + 0.07, 12.0), (TT[1] - 0.05, 12.0), (TT[1] + 0.07, 5.0),
          (TT[2] - 0.05, 5.0), (TT[2] + 0.07, 0.0), (DUR, 0.0)])
bake_loc(F_SHIM, lambda t: Vector((FX_ + SHX(t), 0, 0)))
ring_burst("FTap", (FX_ + 28, 0, FZ - FGAP / 2), [t_ + 0.05 for t_ in TT], R0=2, R1=18, dur=0.35, m_=M_RING, axis="X", r=0.35)

# =====================================================================================================
# world + lights
# =====================================================================================================
fx.hdri("interior", strength=0.35, show_background=False)
area("HWindowLight", (90, 380, 160), 120, 2.4e5, (0.78, 0.86, 1.0), (40, 40, 0))
area("HCeil", (0, 120, 240), 220, 1.2e5, (1.0, 0.88, 0.72), (0, 100, 0))
area("HFrontFill", (60, -260, 40), 160, 2.5e5, (1.0, 0.93, 0.85), (0, -100, -12))
area("XKey", (XX - 260, -380, 220), 300, 5.5e5, (1.0, 0.94, 0.86), (XX, 0, 0))
area("XFill", (XX + 320, -260, 40), 260, 2.2e5, (0.75, 0.85, 1.0), (XX, 0, -10))
area("XRim", (XX, 150, 160), 260, 1.6e5, (0.9, 0.95, 1.0), (XX, 0, 0))
area("NFill", (NX + 60, -260, 120), 200, 6.0e4, (1.0, 0.8, 0.6), (NX, 0, NZ))
area("NUnder", (NX + 80, -220, 0), 120, 3.0e4, (1.0, 0.85, 0.7), (NX, -100, NZ - 12))
point("FWorkLight", (FX_ + 40, -50, FZ - 45), 3.0e5, (1.0, 0.82, 0.6), radius=8)
area("FFill", (FX_ + 120, -160, 40), 200, 3.0e5, (0.75, 0.85, 1.0), (FX_, 0, FZ))
fx.glare(threshold=1.0, strength=0.35, size=7)

# =====================================================================================================
# camera (shots: (t, loc, target, lens[, "cut"]))
# =====================================================================================================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
TGT = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(TGT)
tc_ = cam.constraints.new("TRACK_TO"); tc_.target = TGT; tc_.track_axis = "TRACK_NEGATIVE_Z"; tc_.up_axis = "UP_Y"
cam_d.clip_start = 0.5; cam_d.clip_end = 60000
c = cue
SHOTS = [
    (0.0, (-16, -14, 13), (14, 45, 0), 30),                                                   # hook: low over the floor, the pad steps
    (2.4, (-22, -22, 16), (14, 45, 0), 30),
    (2.4, (XX + 10, -150, 30), (XX - 2, 0, 0), 30, "cut"),                                    # X: the sheet slides on the nail
    (c("under") - 0.3, (XX + 10, -128, 26), (XX - 2, 0, 0), 30),
    (c("under") - 0.3, (40, -190, 30), (0, -60, -6), 30, "cut"),                             # H section: the cut edge
    (c("subfloor") + 0.4, (30, -150, 8), (0, -100, -6), 30),
    (c("joists"), (25, -145, -14), (0, -100, -14), 28),
    (c("as") - 0.3, (20, -150, -20), (0, -100, -16), 28),
    (c("as") - 0.3, (XX + 5, -170, 10), (XX, 0, -10), 30, "cut"),                             # X: dries, shrinks, the gap opens
    (c("gap") - 0.1, (XX + 0, -125, 4), (XX - 2, 0, -2), 30),
    (c("now") - 0.3, (XX - 8, -118, 4), (XX - 2, 0, -1), 30),
    (c("now") - 0.3, (XX + 120, -330, 120), (XX + 10, 0, 10), 30, "cut"),                     # X wide: the pad lands
    (c("bends") - 0.2, (XX + 40, -170, 30), (XX, 0, 0), 30),
    (c("rubs") - 0.2, (XX + 0, -95, 4), (XX - 3, 0, 0), 32),                                  # close on the nail
    (c("lift"), (XX + 20, -160, 30), (XX, 0, 4), 30),
    (c("thats") - 0.3, (XX - 40, -210, 40), (XX, 0, 4), 30),
    (c("and6") - 0.3, (XX - 50, -230, 45), (XX, 0, 4), 30),
    (c("and6") - 0.3, (-70, 90, 50), (80, 300, 120), 24, "cut"),                             # H winter: window + snow
    (c("heat") - 0.1, (-150, 150, 40), (-85, 260, 15), 30),                                   # the register blows warm air
    (c("air") - 0.15, (-150, 150, 40), (-85, 260, 15), 30),
    (c("air") - 0.15, (XX + 10, -180, 10), (XX, 0, -6), 30, "cut"),                           # X: drier, the gap grows
    (c("theres") - 0.3, (XX + 0, -130, 2), (XX - 2, 0, -3), 30),
    (c("theres") - 0.3, (NX - 20, -240, NZ + 70), (NX, 300, NZ + 40), 24, "cut"),             # N: walk-in down the corridor
    (c("legend") - 0.2, (NX - 10, -60, NZ + 90), (NX, 300, NZ + 30), 24),
    (c("the14") - 0.1, (NX + 10, -50, NZ + 80), (NX, 300, NZ), 24),
    (c("metal") - 0.3, (NX + 30, -150, 36), (NX + 6, -100, 33), 30, "cut"),                  # N under-floor: the clamp on the nail
    (c("same") - 0.2, (NX + 22, -128, 35), (NX + 6, -100, 33), 32),
    (c("hallway") - 0.2, (NX + 22, -128, 35), (NX + 6, -100, 33), 32),
    (c("hallway") - 0.2, (-40, -60, 40), (14, 40, 0), 28, "cut"),                            # H: back to the hallway floor
    (c("not") - 0.3, (-30, -40, 30), (14, 40, 0), 28),
    (c("not") - 0.3, (XX + 40, -150, 30), (XX + 3, 0, 8), 30, "cut"),                         # X: another nail, it works loose
    (c("first") - 0.3, (XX + 30, -130, 26), (XX + 3, 0, 8), 30),
    (c("first") - 0.3, (FX_ + 95, -95, FZ - 50), (FX_ + 6, 0, FZ - 6), 28, "cut"),           # F from below: the gap, the shim
    (c("tapped") - 0.2, (FX_ + 50, -50, FZ - 22), (FX_ + 4, 0, FZ - 3), 30),
    (c("then") - 0.3, (FX_ + 60, -62, FZ - 26), (FX_ + 4, 0, FZ - 3), 28),
    (c("then") - 0.3, (XX + 30, -160, 40), (XX + 3, 0, 5), 30, "cut"),                         # X: the screw drives in
    (c("threads") - 0.2, (XX + 12, -95, 4), (XX + 4, 0, -4), 32),
    (c("so3") - 0.3, (XX + 45, -165, 32), (XX + 8, 0, 4), 30),
    (c("thats2") - 0.3, (XX + 60, -200, 40), (XX + 8, 0, 4), 30),
    (c("thats2") - 0.3, (-60, -70, 32), (30, 200, 20), 26, "cut"),                             # CTA: the hallway, snow outside, slow pull back
    (DUR, (-80, -110, 45), (30, 220, 30), 26),
]
SHOTS.sort(key=lambda s: s[0])
cam_loc, cam_tgt, cam_lens = [], [], []
for t in TS:
    k = max(i for i, s in enumerate(SHOTS) if s[0] <= t + 1e-6)
    l0, g0, n0 = Vector(SHOTS[k][1]), Vector(SHOTS[k][2]), SHOTS[k][3]
    if k + 1 < len(SHOTS) and not (len(SHOTS[k + 1]) > 4 and SHOTS[k + 1][4] == "cut"):
        t0_, t1 = SHOTS[k][0], SHOTS[k + 1][0]
        u = ease((t - t0_) / (t1 - t0_)) if t1 > t0_ else 1.0
        l0, g0, n0 = l0.lerp(Vector(SHOTS[k + 1][1]), u), g0.lerp(Vector(SHOTS[k + 1][2]), u), n0 + (SHOTS[k + 1][3] - n0) * u
    cam_loc.append(l0); cam_tgt.append(g0); cam_lens.append(n0)
for ax in range(3):
    bake(cam, "location", ax, [v[ax] for v in cam_loc]); bake(TGT, "location", ax, [v[ax] for v in cam_tgt])
bake_scalar(cam_d, "lens", cam_lens)
cam_d.dof.use_dof = True; cam_d.dof.focus_object = TGT
bake_scalar(cam_d, "dof.aperture_fstop", [max(5.6, min(22.0, 0.08 * (cl - ct).length)) for cl, ct in zip(cam_loc, cam_tgt)])
for o_ in scene.objects:
    if o_.type == "LIGHT":
        try: o_.visible_camera = False
        except Exception: pass

# ================= render settings =================
fx.engine("cycles")
r = scene.render
use_gpu = False
if "--cpu" not in ARGS:
    cp = bpy.context.preferences.addons["cycles"].preferences
    for dev in ("OPTIX", "CUDA"):
        try:
            cp.compute_device_type = dev; cp.get_devices()
            if any(d.type == dev for d in cp.devices): use_gpu = True; break
        except Exception: continue
    if use_gpu:
        for d in cp.devices: d.use = d.type == cp.compute_device_type
scene.cycles.device = "GPU" if use_gpu else "CPU"
if not use_gpu:
    try: r.compositor_device = "CPU"
    except Exception: pass
print("Cycles device:", scene.cycles.device)
scene.cycles.samples = int(arg("--samples", "24")); scene.cycles.use_adaptive_sampling = True; scene.cycles.adaptive_threshold = 0.03
scene.cycles.use_denoising = True
try: scene.cycles.denoiser = "OPTIX" if use_gpu else "OPENIMAGEDENOISE"
except Exception: pass
scene.cycles.max_bounces = 8; scene.cycles.transmission_bounces = 8; scene.cycles.transparent_max_bounces = 16; scene.cycles.volume_bounces = 0
scene.cycles.caustics_reflective = False; scene.cycles.caustics_refractive = False
r.use_persistent_data = True
r.resolution_x, r.resolution_y, r.resolution_percentage = 1080, 1920, 100
r.fps = FPS; scene.frame_start, scene.frame_end = 1, FRAMES
r.use_motion_blur = False
r.image_settings.file_format = "PNG"
scene.view_settings.view_transform = "AgX"
try: scene.view_settings.look = "AgX - Medium High Contrast"
except Exception: pass
scene.view_settings.exposure = float(arg("--exposure", "0.0"))
prefs.keyframe_new_interpolation_type = "BEZIER"

linearize_all()
# ================= simulations =================
if "--no-rigid-bake" in ARGS: print("[fx] bake_rigid deferred")
else: fx.bake_rigid(max(1, F(T_CHIP) - 3), FRAMES)
print("[fx] fluid not used: no liquid in the story (moisture and warm air are keyed beads)")

# ================= export =================
AP = {"h_board": (14, PAD_Y, 0.3), "h_finish": (25, -100, -0.9 + 7.0), "h_finish0": (-20, -100, -0.9), "h_subfloor": (5, -100, Z_J + SUB_T / 2), "h_joist": (J_X[4], -100, Z_J - J_H / 2),
      "h_window": (90, 298, 150), "h_register": (-85, 260, 1),
      "x_nail": (XX + NAIL_X, -1, -14), "x_gap": (XX + 6, -1, -1.0), "x_sheet": (XX - 80, -1, XST / 2), "x_joist": (XX, -1, -50), "x_nail2": (XX + NAIL2_X, -1, XST + XFT + 6),
      "x_screw": (XX + NAIL2_X, -1, -12), "x_shim": (XX + 18, -1, -1.6), "x_pad": (XX + 22, -14, XST + XFT + 2),
      "n_floor": (NX, 200, NZ), "n_clamp": (NX + 8.2, -101, 30), "n_nail": (NX + 9.5, -100, 33), "f_shim": (FX_ + 10, -9, FZ - 1.3), "f_gap": (FX_ - 3, -30, FZ - 1.3)}
anchors = {k: [] for k in AP}
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr)
    for k, p_ in AP.items():
        p = world_to_camera_view(scene, cam, Vector(p_))
        anchors[k].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4], "h_steps": [0.25, 1.8], "x_press": [round(x, 3) for x in PRESS_EV],
          "x_squeak": [round(x, 3) for x in SQUEAK_T], "pad_land": [2.5, round(c("on") + 0.05, 3), round(c("sheet5"), 3), round(c("no") - 0.05, 3), round(c("no3") - 0.05, 3)],
          "nail2_taps": [round(TN + 0.05, 3), round(TN + 0.3, 3), round(TN + 0.55, 3)], "shim_taps": [round(x + 0.05, 3) for x in TT],
          "screw": [round(T_S0, 3), round(T_S1, 3)], "chips": round(T_CHIP, 3), "chirps": [round(x, 3) for x in chirp_t], "clamp": [round(x + 0.12, 3) for x in CL_DIPS],
          "alarm": round(c("alarm") + 0.1, 3), "fin_off": round(T_FIN_OFF, 3)}
json.dump({"fps": FPS, "frames": FRAMES, "duration": DUR, "vo_offset": VO, "cues": C, "events": events, "anchors": anchors},
          open(os.path.join(HERE, "timeline.json"), "w"))
print("EVENTS", events, "DUR", DUR, "FRAMES", FRAMES)
save = arg("--save")
if save: bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(save))
out = arg("--out", os.path.join(HERE, "checks"))
if not os.path.isabs(out): out = os.path.join(HERE, out)
fx.upgrade(os.path.join(HERE, "upgrade.json"))
if "--stills" in ARGS:
    os.makedirs(out, exist_ok=True)
    r.resolution_percentage = int(arg("--pct", "25"))
    import time
    for fr in [int(x) for x in arg("--stills").split(",")]:
        scene.frame_set(fr); r.filepath = os.path.join(out, f"still_{fr:04d}.png")
        t0 = time.time(); bpy.ops.render.render(write_still=True); print("STILL", fr, round(time.time() - t0, 1))
if "--anim" in ARGS:
    if "--range" in ARGS: scene.frame_start, scene.frame_end = [int(x) for x in arg("--range").split(",")]
    r.filepath = os.path.join(out, "f_"); bpy.ops.render.render(animation=True)
