# Why sidewalks have lines cut in them (3d-113): "The lines in your sidewalk are there to make it crack."
# Sets (1 unit = 1 cm): (S) a suburban sidewalk at x = 0, cut open at the front (y = -60): 4 in slab (10 cm) on a gravel base on soil,
#   square panels 120 cm with sawcut joints, a hero joint at x = 0 with the hidden crack under it, a driveway slab (300 cm panels) at x 560..860,
#   lawn behind; (P) a fresh slab at x = 1500: wet -> dries (water beads leave) -> shrinks, the ground holds it (friction arrows), tension arrows,
#   later a saw cuts a groove a quarter deep and the slab snaps under the groove; (T) squeeze vs pull test at x = 3000;
#   (U) an unjointed slab at x = 4500: a random crack wanders, one side lifts (trip lip), water runs in, chips spall (rigid body);
#   (K) square vs long skinny panel at x = 6000; (L) "too late" slab at x = 7500: a crack is already there, the saw cuts beside it, nothing happens.
# Shrinkage and the lip are exaggerated (not to scale). Generic, no people, no brands, no numerals.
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
DUR = round(WORDS[-1]["end"] + VO + 1.0, 2)      # open loop + spoken FOLLOW line (Rizky 10 Dec), then ~1 s fade
FRAMES = int(round(DUR * FPS))
F = lambda t: max(1, int(round(t * FPS)) + 1)
random.seed(113)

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
M_RING, B_RING = emat("Ring", CYAN, 6.0)
M_REDRING, _ = emat("RedRing", RED, 6.0)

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

def path_pt(pts, s):
    """Point at arc-length fraction s (0..1) along a polyline."""
    seg = [(pts[i + 1] - pts[i]).length for i in range(len(pts) - 1)]; L = sum(seg); d = clamp01(s) * L
    for i, l_ in enumerate(seg):
        if d <= l_ or i == len(seg) - 1: return pts[i].lerp(pts[i + 1], (d / l_) if l_ else 0)
        d -= l_
def beads(name, pts, n, r, m_, wins, speed, once=False):
    """n beads moving along pts at `speed` units/s, visible in wins. once=True: a single train that runs through and stops at the end."""
    pts = [Vector(p) for p in pts]; L = sum((pts[i + 1] - pts[i]).length for i in range(len(pts) - 1)); out = []
    for k in range(n):
        o = sphere(f"{name}{k}", r, m_, sub=1); windows(o, wins); t0 = wins[0][0]
        if once: fn = lambda t, k=k: path_pt(pts, clamp01((t - t0) * speed / L - k * 0.06))
        else: fn = lambda t, k=k: path_pt(pts, ((t - t0) * speed / L + k / n) % 1.0)
        bake_loc(o, fn); out.append(o)
    return out
def wire(name, pts, r, m_):
    return curve_obj(name, [tuple(p) for p in pts], r, m_)

# ---------- episode helpers ----------
def bsdf_of(m_): return next(n for n in m_.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
def color_keys(b, keys):
    for t_, rgb in keys: b.inputs["Base Color"].default_value = (*rgb, 1); b.inputs["Base Color"].keyframe_insert("default_value", frame=F(t_))
def glass(name, tint=(1, 1, 1), rough=0.05, ior=1.5):
    m, b = mat(name, tint, rough)
    b.inputs["Transmission Weight"].default_value = 1.0; b.inputs["IOR"].default_value = ior
    return m, b
def lathe(name, prof, m_, a0=0.0, a1=2 * math.pi, seg=48, parent=None, smooth=True):
    """Solid of revolution of the closed (r, z) polygon `prof` around Z from angle a0 to a1. A partial sweep gets flat caps (the cut faces)."""
    full = abs(a1 - a0) >= 2 * math.pi - 1e-6
    nr = seg if full else seg + 1
    bm = bmesh.new(); rings = []
    for i in range(nr):
        a = a0 + (a1 - a0) * i / seg
        rings.append([bm.verts.new((max(r, 0.01) * math.cos(a), max(r, 0.01) * math.sin(a), z)) for r, z in prof])
    n = len(prof)
    for i in range(nr if full else nr - 1):
        A, B = rings[i], rings[(i + 1) % nr]
        for j in range(n):
            try:
                f = bm.faces.new([A[j], B[j], B[(j + 1) % n], A[(j + 1) % n]]); f.smooth = smooth
            except ValueError: pass
    if not full:
        for ring in (rings[0], rings[-1][::-1]):
            try:
                f = bm.faces.new(ring); f.smooth = False
                for e in f.edges: e.smooth = False
            except ValueError: pass
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.001)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_obj(name, bm, m_, parent)
def set_origin(o, p=None):
    """Move the object origin to p (world) or to its bounding-box centre, keeping the mesh where it is (needed before scaling parts)."""
    me = o.data
    if p is None:
        vs = [v.co for v in me.vertices]; c_ = Vector((sum(v.x for v in vs) / len(vs), sum(v.y for v in vs) / len(vs), sum(v.z for v in vs) / len(vs)))
    else: c_ = Vector(p) - o.location
    me.transform(Matrix.Translation(-c_)); o.location = o.location + c_
    return o
def ring_pts(cx, cy, z, R, n, a0=0.0):
    return [(cx + R * math.cos(a0 + 2 * math.pi * k / n), cy + R * math.sin(a0 + 2 * math.pi * k / n), z) for k in range(n)]
def ecolor_keys(b, keys):
    for t_, rgb in keys: b.inputs["Emission Color"].default_value = (*rgb, 1); b.inputs["Emission Color"].keyframe_insert("default_value", frame=F(t_))
def cone_at(name, base, direction, r, length, m_, parent=None, seg=10):
    bm = bmesh.new(); res = bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=0.0, depth=length); vs = res["verts"]
    bmesh.ops.translate(bm, verts=vs, vec=(0, 0, length / 2))
    rot = Vector((0, 0, 1)).rotation_difference(Vector(direction).normalized()).to_matrix()
    bmesh.ops.rotate(bm, verts=vs, cent=(0, 0, 0), matrix=rot); bmesh.ops.translate(bm, verts=vs, vec=base)
    o = mesh_obj(name, bm, m_, parent)
    try: o.data.shade_smooth()
    except Exception: pass
    return o

c = cue
# =====================================================================================================
# materials
# =====================================================================================================
M_CON = pbr("concrete_floor_02", 1.6, 0.35, "Concrete")                       # broom-finished walk, weathered
M_DRIVE = pbr("concrete_floor_02", 1.2, 0.45, "DriveConcrete")
M_GRAVEL = pbr("gravel_floor", 3.0, 0.3, "Gravel")
M_SOIL = pbr("brown_mud_02", 1.5, 0.3, "Soil")
M_LAWN = pbr("aerial_grass_rock", 1.0, 0.2, "Lawn")
M_GROOVE, _ = mat("Groove", (0.035, 0.033, 0.03), 0.9)
M_CRACK, _ = mat("CrackDark", (0.02, 0.02, 0.02), 0.9)
M_STEEL, _ = mat("Steel", (0.62, 0.63, 0.66), 0.28, metallic=1.0)
M_BLADE, _ = mat("Blade", (0.5, 0.52, 0.55), 0.35, metallic=1.0)
M_GRASS, _ = mat("GrassBlade", (0.08, 0.22, 0.05), 0.7)
M_PEB, _ = mat("Pebble", (0.11, 0.1, 0.09), 0.8)
M_WATER, B_WATER = mat("Water", (0.45, 0.75, 1.0), 0.05, emit_rgb=BLUE); B_WATER.inputs["Emission Strength"].default_value = 1.5
M_REDC, B_REDC = emat("CrackRed", RED, 0.0)
M_GOLDJ, B_GOLDJ = emat("JointGold", GOLD, 0.0)
M_CYANA, _ = emat("ArrowCyan", CYAN, 4.0)
M_REDA, _ = emat("ArrowRed", RED, 4.0)
M_GREENA, _ = emat("ArrowGreen", GREEN, 4.0)
M_GOLDD, _ = emat("DimGold", GOLD, 5.0)
# wet -> dry concrete on set P (own material so the colour/roughness can be keyed)
M_WET, B_WET = mat("WetFilm", (0.05, 0.05, 0.05), 0.12)

def harrow(name, base, direction, L, r, m_):
    """Arrow from base along direction, length L, shaft radius r."""
    d = Vector(direction).normalized(); root = empty(name + "Root", base)
    bm = bmesh.new(); res = bmesh.ops.create_cone(bm, cap_ends=True, segments=14, radius1=r, radius2=r, depth=L * 0.7); vs = res["verts"]
    bmesh.ops.translate(bm, verts=vs, vec=(0, 0, L * 0.35))
    res2 = bmesh.ops.create_cone(bm, cap_ends=True, segments=14, radius1=r * 2.3, radius2=0.0, depth=L * 0.3)
    bmesh.ops.translate(bm, verts=res2["verts"], vec=(0, 0, L * 0.85))
    rot = Vector((0, 0, 1)).rotation_difference(d).to_matrix()
    bmesh.ops.rotate(bm, verts=list(bm.verts), cent=(0, 0, 0), matrix=rot)
    mesh_obj(name, bm, m_, root); return root
def grow_in(o, t0, d=0.3):
    windows(o, [(t0, DUR)]); bake_scale(o, lambda t: (lambda s: (s, s, s))(max(0.01, pop(t, t0, d))))
def jag(p0, p1, n, amp, perp, seed, zamp=0.0):
    rnd = random.Random(seed); p0, p1 = Vector(p0), Vector(p1); perp = Vector(perp); pts = []
    for i in range(n + 1):
        u = i / n; q = p0.lerp(p1, u)
        if 0 < i < n: q = q + perp * rnd.uniform(-amp, amp) + Vector((0, 0, rnd.uniform(-zamp, zamp)))
        pts.append(tuple(q))
    return pts
def crack(name, pts, r, m_, t0, dur):
    o = curve_obj(name, pts, r, m_); cu = o.data
    key(cu, "bevel_factor_end", 1, 0.0, "LINEAR"); key(cu, "bevel_factor_end", F(t0), 0.0, "LINEAR"); key(cu, "bevel_factor_end", F(t0 + dur), 1.0, "LINEAR")
    windows(o, [(t0, DUR)]); return o
def lawn_strip(name, x0, x1, y0, y1, z):
    o = box(name, x0, x1, y0, y1, z - 2, z, M_LAWN); return o

TUFT = cone_at("TuftProto", (0, 0, 0), (0, 0, 1), 0.35, 5.0, M_GRASS, seg=5)
PEB = sphere("PebbleProto", 0.45, M_PEB, sub=1)

# =====================================================================================================
# (S) sidewalk + driveway at x = 0
# =====================================================================================================
SX0, SX1, PAN = -480, 480, 120
SL = box("SSlab", SX0, SX1, -60, 60, -10, 0, M_CON, bevel=0.4)
box("SBase", SX0 - 40, SX1 + 420, -60, 60, -20, -10, M_GRAVEL)
box("SSoil", SX0 - 260, SX1 + 640, -60, 420, -90, -20, M_SOIL)
box("SSoilBack", SX0 - 260, SX1 + 640, 60, 420, -20, -2, M_SOIL)
LAWN = lawn_strip("SLawnBack", SX0 - 260, 540, 60, 420, -1.0)
LAWN_F = lawn_strip("SLawnSide", SX0 - 260, SX0, -60, 60, -1.0)
fx.scatter(LAWN, TUFT, density=0.05, scale_min=0.7, scale_max=1.6, seed=3)
S_JOINTS = [SX0 + PAN * k for k in range(1, 8)]          # -360 ... 360, hero joint x = 0
S_GLOW = []
for k, xj in enumerate(S_JOINTS):
    box(f"SJoint{k}", xj - 0.35, xj + 0.35, -60.05, 60.05, -2.6, 0.06, M_GROOVE)
    g = box(f"SJointGlow{k}", xj - 0.25, xj + 0.25, -60.1, 60.1, 0.07, 0.12, M_GOLDJ); S_GLOW.append(g)
glow(B_GOLDJ, [(0, 0.0), (c("decide") - 0.1, 0.0), (c("where") + 0.2, 7.0), (c("keep") + 0.6, 7.0), (c("useless"), 0.0),
               (c("spacing") - 0.1, 0.0), (c("spacing") + 0.3, 6.0), (c("because") - 0.1, 6.0), (c("because") + 0.3, 0.0)])
# hero hidden crack under the joint at x = 0, on the cut face (y = -60) and along the groove floor
S_CRK = crack("SCrackFace", jag((0, -60.25, -2.6), (0, -60.25, -10.2), 7, 0.45, (1, 0, 0), 11), 0.16, M_REDC, c("crack") - 0.35, 0.4)
S_CRK2 = crack("SCrackFloor", jag((0, -60.0, -2.62), (0, 60.0, -2.62), 22, 0.18, (1, 0, 0), 12), 0.12, M_REDC, c("crack") - 0.35, 0.5)
glow(B_REDC, [(0, 0.0), (c("crack") - 0.35, 0.0), (c("crack"), 9.0), (c("concrete") + 0.3, 9.0), (c("so") + 0.2, 1.5),
              (c("jagged") - 0.1, 1.5), (c("jagged") + 0.2, 8.0), (DUR, 8.0)])
# driveway: 300 cm panels (square), joints in both directions
DX0, DX1 = 560, 860
box("DSlab", DX0, DX1, -60, 540, -10, 0, M_DRIVE, bevel=0.4)
for k, yj in enumerate([240]):
    box(f"DJointY{k}", DX0 - 0.1, DX1 + 0.1, yj - 0.35, yj + 0.35, -2.6, 0.06, M_GROOVE)
box("DJointEdge", DX0 - 0.6, DX0 + 0.1, -60, 540, -10, 0.06, M_GROOVE)   # isolation line at the walk
DIM = []
for k, (a, b_) in enumerate([((DX1 + 18, -60, 2), (DX1 + 18, 240, 2))]):
    DIM.append(curve_obj(f"DDim{k}", [a, b_], 0.9, M_GOLDD))
    for p_ in (a, b_): DIM.append(box(f"DDimTick{k}{p_[1]}", p_[0] - 8, p_[0] + 8, p_[1] - 0.6, p_[1] + 0.6, 1.5, 3, M_GOLDD))
for o in DIM: o.hide_render = True; o.hide_viewport = True   # numbers no longer spoken (phrase cut): no dimension
# a few kerb/street hints behind: the road edge
box("SKerb", SX0 - 260, SX1 + 640, -75, -60, -20, 12, M_CON)   # hidden behind the cut plane? keep below camera view only for wide shots
bpy.data.objects["SKerb"].hide_render = True

# =====================================================================================================
# (P) fresh slab at x = 1500: dries, shrinks, held by the ground, then sawcut + snap
# =====================================================================================================
PX = 1500; PL = 150
box("PBase", PX - 260, PX + 260, -60, 60, -20, -10, M_GRAVEL)
box("PSoil", PX - 260, PX + 260, -60, 160, -80, -20, M_SOIL)
lawn_strip("PLawn", PX - 260, PX + 260, 60, 160, -1.0)
PEBS = box("PPebHost", PX - 250, PX + 250, -60.6, -60.0, -19.6, -10.4, M_GRAVEL)
fx.scatter(PEBS, PEB, density=0.12, scale_min=0.5, scale_max=1.1, seed=5)
PW_ = box("PSlab", PX - PL, PX + PL, -60, 60, -10, 0, M_CON, bevel=0.3)
FILM = box("PWetFilm", PX - PL - 0.05, PX + PL + 0.05, -60.06, 60.05, -10.0, 0.06, M_WET)
set_origin(PW_, (PX, 0, -10))
T_SHR = c("shrinks")
bake_scale(PW_, lambda t: (1.0 - 0.04 * ease((t - T_SHR + 0.3) / 0.9), 1.0, 1.0 - 0.02 * ease((t - T_SHR + 0.3) / 0.9)))
# wet -> dry: dark glossy -> grey matte
FILM.parent = PW_; FILM.matrix_parent_inverse = PW_.matrix_world.inverted()
for t_, al in [(0, 0.88), (c("dries") - 0.2, 0.88), (c("shrinks") + 0.2, 0.0)]:
    B_WET.inputs["Alpha"].default_value = al; B_WET.inputs["Alpha"].keyframe_insert("default_value", frame=F(t_))
windows(FILM, [(0, c("shrinks") + 0.3)])
drift_beads("PVapor", 34, (PX - PL + 10, PX + PL - 10, -50, 50, 0.5, 2), 45, M_WATER, c("water") - 0.2, c("shrinks") + 0.6, r=1.1, seed=7)
# shrink arrows (cyan, inward) on top, friction arrows (gold) at the base pointing outward, tension arrows (red) inside the slab face
SHR = [harrow("PShrinkL", (PX - PL - 40, -62, 14), (1, 0, 0), 32, 2.2, M_CYANA), harrow("PShrinkR", (PX + PL + 40, -62, 14), (-1, 0, 0), 32, 2.2, M_CYANA)]
for o in SHR: windows(o, [(c("shrinks") - 0.15, c("but") + 0.3)])
FRI = []
for k, xs in enumerate((-120, -60, 60, 120)):
    s_ = 1 if xs > 0 else -1
    o = harrow(f"PFric{k}", (PX + xs - s_ * 14, -63, -12.5), (s_, 0, 0), 26, 1.6, M_GOLDD); FRI.append(o)
    windows(o, [(c("grabs") - 0.1 + 0.08 * k, c("concrete3"))])
TEN = []
for k, xs in enumerate((-70, 70)):
    s_ = 1 if xs > 0 else -1
    o = harrow(f"PTen{k}", (PX + xs - s_ * 30, -63, -5), (s_, 0, 0), 60, 2.4, M_REDA); TEN.append(o)
    windows(o, [(c("pulled") - 0.1, c("concrete3"))])
# sawcut later: the slab is swapped for two halves at the snap
T_CUT0, T_CUT1 = c("cut"), c("first") + 0.2
BLADE_R = 30
BLADE = cyl("PBlade", BLADE_R, 0.5, (0, 0, 0), M_BLADE, seg=64, axis="X")
HUB = cyl("PBladeHub", 6, 2.4, (0, 0, 0), M_STEEL, seg=24, axis="X"); HUB.parent = BLADE; HUB.matrix_parent_inverse = Matrix.Identity(4)
GUARD = lathe("PGuard", [(BLADE_R + 1.5, -1.6), (BLADE_R + 3, -1.6), (BLADE_R + 3, 1.6), (BLADE_R + 1.5, 1.6)], M_STEEL, 0.15 * math.pi, 1.0 * math.pi, seg=32)
GUARD.rotation_euler = (0, math.radians(90), 0); GUARD.parent = BLADE; GUARD.matrix_parent_inverse = Matrix.Identity(4)
windows(BLADE, [(T_CUT0 - 0.5, c("when2"))])
ZB_ = -2.5 + BLADE_R        # blade centre height so the cut is 2.5 cm deep (a quarter of 10 cm)
bake_loc(BLADE, PW([(T_CUT0 - 0.5, (PX, -110, ZB_ + 20)), (T_CUT0, (PX, -75, ZB_)), (T_CUT1, (PX, 75, ZB_)), (c("when2"), (PX, 110, ZB_ + 20))]))
bake(BLADE, "rotation_euler", 0, [-(t * 40.0) for t in TS])
PG = box("PGroove", PX - 0.4, PX + 0.4, -60.05, 60.05, -2.6, 0.06, M_GROOVE); set_origin(PG, (PX, -60.05, -1.3))
windows(PG, [(T_CUT0, DUR)])
bake_scale(PG, lambda t: (1, max(0.01, clamp01((t - T_CUT0) / (T_CUT1 - T_CUT0))), 1))
DUST = empty("PDustEmit", (PX, -60, 1))
DUST_M = sphere("PDustHost", 2.0, M_GROOVE, (PX, -60, 1), sub=1); DUST_M.hide_render = True
bake_loc(DUST_M, PW([(T_CUT0, (PX, -60, 1)), (T_CUT1, (PX, 60, 1))]))
fx.particles(DUST_M, "dust", F(T_CUT0), F(T_CUT1))
# snap: whole slab -> two halves that part by 0.5 cm, crack down from the groove bottom
T_SNAP = c("snaps")
windows(PW_, [(0, T_SNAP)])
HL = box("PHalfL", PX - PL * 0.96, PX - 0.02, -60, 60, -10, -0.2 + 0.0, M_CON); HR = box("PHalfR", PX + 0.02, PX + PL * 0.96, -60, 60, -10, -0.2, M_CON)
for o, s_ in ((HL, -1), (HR, 1)):
    windows(o, [(T_SNAP, DUR)]); bake_loc(o, lambda t, s_=s_: (s_ * 0.5 * ease((t - T_SNAP) / 0.25), 0, 0))
PGH = [box("PGrooveL", PX - 0.42, PX - 0.02, -60.05, 60.05, -2.6, 0.06, M_GROOVE), box("PGrooveR", PX + 0.02, PX + 0.42, -60.05, 60.05, -2.6, 0.06, M_GROOVE)]
for o in PGH: windows(o, [(T_SNAP, DUR)])
P_CRK = crack("PCrackFace", jag((PX, -60.3, -2.6), (PX, -60.3, -10.3), 8, 0.35, (1, 0, 0), 21), 0.18, M_REDC, T_SNAP - 0.05, 0.3)
PG_GLOW = box("PGrooveGlow", PX - 0.18, PX + 0.18, -60.4, -60.32, -10.2, -2.6, emat("SnapGlow", RED, 0.0)[0])
glow(bsdf_of(PG_GLOW.data.materials[0]), [(0, 0), (T_SNAP - 0.05, 0), (T_SNAP + 0.1, 6.0), (T_SNAP + 1.2, 1.5), (c("spacing"), 1.5)])

# =====================================================================================================
# (T) squeeze vs pull test at x = 3000
# =====================================================================================================
TX = 3000
box("TFloor", TX - 300, TX + 300, -200, 200, -42, -40, mat("LabFloor", (0.06, 0.065, 0.07), 0.35)[0])
SQ = cyl("TSqueezeSpec", 8, 20, (TX - 55, 0, -30), M_CON, seg=40)
PLB = cyl("TPlateB", 14, 3, (TX - 55, 0, -41.5), M_STEEL, seg=40)
PLT = cyl("TPlateT", 14, 3, (TX - 55, 0, 0), M_STEEL, seg=40)
bake_loc(PLT, PW([(c("massive") - 0.3, (0, 0, 14)), (c("squeeze") - 0.05, (0, 0, 0)), (c("but2"), (0, 0, -0.3)), (c("pulling"), (0, 0, 14))]))
for k, s_ in enumerate((-1, 1)):
    a = harrow(f"TSqArrow{k}", (TX - 55, 0, (-30 + s_ * 52)), (0, 0, -s_), 22, 2.2, M_GREENA); windows(a, [(c("squeeze") - 0.1, c("pulling"))])
# pull specimen (prism) between two grips, snaps on "stretch"
T_SN = c("stretch") + 0.1
PRL = box("TPullL", -24, 0, -6, 6, -6, 6, M_CON, bevel=0.3); PRR = box("TPullR", 0, 24, -6, 6, -6, 6, M_CON, bevel=0.3)
GL = box("TGripL", -36, -22, -9, 9, -9, 9, M_STEEL, bevel=0.6); GR = box("TGripR", 22, 36, -9, 9, -9, 9, M_STEEL, bevel=0.6)
for o, s_ in ((PRL, -1), (PRR, 1), (GL, -1), (GR, 1)):
    o.location = (TX + 55, 0, -22)
    bake_loc(o, lambda t, s_=s_: (TX + 55 + s_ * (0.6 * ease((t - c("pulling")) / (T_SN - c("pulling"))) + 9.0 * ease((t - T_SN) / 0.35)), 0, -22))
for k, s_ in enumerate((-1, 1)):
    a = harrow(f"TPullArrow{k}", (TX + 55 + s_ * 40, 0, -22), (s_, 0, 0), 24, 2.2, M_REDA); windows(a, [(c("pulling") - 0.1, c("without"))])
T_CRK = crack("TPullCrack", jag((TX + 55, -6.3, -16), (TX + 55, -6.3, -28), 6, 0.6, (1, 0, 0), 31), 0.25, M_REDC, c("stretch") - 0.4, 0.45)
windows(T_CRK, [(c("stretch") - 0.4, T_SN)])

# =====================================================================================================
# (U) unjointed slab at x = 4500: random crack, lip, water, spalled chips
# =====================================================================================================
UX = 4500; UL = 240
box("UBase", UX - UL - 40, UX + UL + 40, -60, 60, -20, -10, M_GRAVEL)
box("USoil", UX - UL - 200, UX + UL + 200, -60, 300, -80, -20, M_SOIL)
UL_LAWN = lawn_strip("ULawn", UX - UL - 200, UX + UL + 200, 60, 300, -1.0)
fx.scatter(UL_LAWN, TUFT, density=0.05, scale_min=0.7, scale_max=1.5, seed=9)
CR_PTS = jag((UX - 30, -60, 0.08), (UX + 40, 60, 0.08), 16, 9.0, (1, 0, 0), 41)
def prism(name, poly, z0, z1, m_):
    bm = bmesh.new(); vb = [bm.verts.new((x, y, z0)) for x, y in poly]; vt = [bm.verts.new((x, y, z1)) for x, y in poly]; n = len(poly)
    bm.faces.new(vb[::-1]); bm.faces.new(vt)
    for i in range(n): bm.faces.new([vb[i], vb[(i + 1) % n], vt[(i + 1) % n], vt[i]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bmesh.ops.triangulate(bm, faces=bm.faces, quad_method="BEAUTY", ngon_method="EAR_CLIP")
    return mesh_obj(name, bm, m_)
SEAM = [(p[0], p[1]) for p in CR_PTS]
UA = prism("USlabLeft", [(UX - UL, -60)] + SEAM + [(UX - UL, 60)], -10, 0, M_CON)
UB = prism("USlabRight", SEAM + [(UX + UL, 60), (UX + UL, -60)], -10, 0, M_CON)
U_CRK = crack("UCrack", CR_PTS, 0.55, M_REDC, c("jagged") - 0.05, 0.9)
U_BR = [crack(f"UCrackBr{k}", jag(CR_PTS[i], (CR_PTS[i][0] + dx, CR_PTS[i][1] + dy, 0.08), 5, 3.0, (1, 0, 0), 50 + k), 0.3, M_REDC, c("cracks") + 0.1 * k, 0.6)
        for k, (i, dx, dy) in enumerate([(4, -60, 22), (9, 70, -10), (12, -40, 30)])]
# lip: the right part lifts 1.2 cm at "catch"; the crack + its branches on the right ride with it
LIFT = lambda t: 1.2 * ease((t - c("catch") + 0.05) / 0.3)
bake_loc(UB, lambda t: (0, 0, LIFT(t)))
bake_loc(U_CRK, lambda t: (0, 0, 0.6 * LIFT(t)))
for k, o in enumerate(U_BR):
    if k == 1: bake_loc(o, lambda t: (0, 0, LIFT(t)))
drift_beads("UWater", 26, (UX - 40, UX + 40, -50, 50, -9, 0), -10, M_WATER, c("water3") - 0.1, c("so3"), r=0.9, seed=13)
CHIPS = []
rnd = random.Random(17)
for k in range(10):
    p0 = Vector(CR_PTS[2 + k % 12]) + Vector((rnd.uniform(-3, 3), 0, 1.8))
    o = box(f"UChip{k}", -1.2, 1.2, -0.9, 0.9, -0.6, 0.6, M_CON); o.location = p0; o.rotation_euler = (rnd.uniform(0, 3), rnd.uniform(0, 3), 0)
    CHIPS.append(o)
fx.rigid(CHIPS, passive=[UA], mass=0.05, friction=0.7, bounce=0.2)
UBASE = bpy.data.objects["UBase"]
for o in CHIPS:
    windows(o, [(c("catch") - 0.1, c("so3"))])
    try:
        o.rigid_body.kinematic = True; o.keyframe_insert("rigid_body.kinematic", frame=1); o.keyframe_insert("rigid_body.kinematic", frame=F(c("catch")))
        o.rigid_body.kinematic = False; o.keyframe_insert("rigid_body.kinematic", frame=F(c("catch")) + 1); linearize(o)
    except Exception as e: print("[fx] chip kinematic key skipped", e)

# =====================================================================================================
# (K) square vs long skinny panel at x = 6000
# =====================================================================================================
KX = 6000
box("KGround", KX - 400, KX + 400, -150, 300, -22, -10, M_GRAVEL)
lawn_strip("KLawn", KX - 400, KX + 400, -150, 300, -0.6)
KSOIL = box("KSoilFront", KX - 400, KX + 400, -151, -150, -80, -22, M_SOIL)
KS = box("KSquare", KX - 200, KX - 80, -60, 60, -10, 0, M_CON, bevel=0.3)
KL = box("KSkinny", KX - 40, KX + 320, -45, 45, -10, 0, M_CON, bevel=0.3)
K_OK = [box(f"KOk{k}", *b_, M_GOLDD) for k, b_ in enumerate([(KX - 202, KX - 78, -62, -60, 0, 0.6), (KX - 202, KX - 78, 60, 62, 0, 0.6),
                                                          (KX - 202, KX - 200, -62, 62, 0, 0.6), (KX - 80, KX - 78, -62, 62, 0, 0.6)])]
for o in K_OK: windows(o, [(c("square") - 0.1, DUR)])
K_CRK = crack("KCrack", jag((KX + 140, -45.2, 0.08), (KX + 145, 45.2, 0.08), 10, 3.0, (1, 0, 0), 61), 0.5, M_REDC, c("crack3") - 0.15, 0.5)

# =====================================================================================================
# (L) too late: a crack already there, the saw cuts beside it at x = 7500
# =====================================================================================================
LX = 7500
box("LBase", LX - 220, LX + 220, -60, 60, -20, -10, M_GRAVEL)
box("LSoil", LX - 300, LX + 300, -60, 260, -80, -20, M_SOIL)
LL = lawn_strip("LLawn", LX - 300, LX + 300, 60, 260, -1.0)
fx.scatter(LL, TUFT, density=0.05, scale_min=0.7, scale_max=1.5, seed=19)
box("LSlab", LX - 200, LX + 200, -60, 60, -10, 0, M_CON, bevel=0.3)
L_CRK = crack("LCrack", jag((LX + 45, -60, 0.08), (LX - 20, 60, 0.08), 14, 6.0, (1, 0, 0), 71), 0.5, M_REDC, c("starts") - 0.1, 0.8)
LB = cyl("LBlade", BLADE_R, 0.5, (0, 0, 0), M_BLADE, seg=64, axis="X")
LH = cyl("LBladeHub", 6, 2.4, (0, 0, 0), M_STEEL, seg=24, axis="X"); LH.parent = LB; LH.matrix_parent_inverse = Matrix.Identity(4)
T_LC0, T_LC1 = c("beats") - 0.1, c("groove2") + 0.1
windows(LB, [(c("saw") - 0.3, c("follow"))])
bake_loc(LB, PW([(c("saw") - 0.3, (LX - 80, -120, ZB_ + 25)), (T_LC0, (LX - 80, -75, ZB_)), (T_LC1, (LX - 80, 75, ZB_)), (c("nothing"), (LX - 80, 110, ZB_ + 20))]))
bake(LB, "rotation_euler", 0, [-(t * 40.0) for t in TS])
LG = box("LGroove", LX - 80.4, LX - 79.6, -60.05, 60.05, -2.6, 0.06, M_GROOVE); set_origin(LG, (LX - 80, -60.05, -1.3))
windows(LG, [(T_LC0, DUR)]); bake_scale(LG, lambda t: (1, max(0.01, clamp01((t - T_LC0) / (T_LC1 - T_LC0))), 1))

# =====================================================================================================
# world + lights
# =====================================================================================================
fx.hdri("sunset", strength=0.45, show_background=False)   # background off: the bundled HDRI shows a plaza with people
sun_d = bpy.data.lights.new("Sun", "SUN"); sun_d.energy = 3.0; sun_d.color = (1.0, 0.86, 0.68); sun_d.angle = math.radians(3)
sun = bpy.data.objects.new("Sun", sun_d); scene.collection.objects.link(sun); sun.rotation_euler = (math.radians(58), math.radians(-18), math.radians(-35))
for nm, cx in (("S", 0), ("P", PX), ("T", TX), ("U", UX), ("K", KX), ("L", LX)):
    area(nm + "Key", (cx - 260, -420, 200), 320, 2.4e5, (1.0, 0.95, 0.88), (cx - 20, -40, -10))
    area(nm + "Fill", (cx + 320, -360, 40), 260, 9.0e4, (0.75, 0.85, 1.0), (cx, -40, -20))
fx.glare(threshold=1.0, strength=0.35, size=7)

# =====================================================================================================
# camera (shots: (t, loc, target, lens[, "cut"]))
# =====================================================================================================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
TGT = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(TGT)
tc_ = cam.constraints.new("TRACK_TO"); tc_.target = TGT; tc_.track_axis = "TRACK_NEGATIVE_Z"; tc_.up_axis = "UP_Y"
cam_d.clip_start = 0.5; cam_d.clip_end = 80000
W_CTA = c("follow") - 0.3
SHOTS = [
    (0.0, (-260, -330, 70), (-20, 0, -4), 30),                                           # hook: low along the walk to the hero joint
    (c("crack") - 0.4, (-55, -125, 12), (0, -40, -5), 40),                               # the crack lights up under the groove
    (c("concrete") - 0.1, (-30, -110, 8), (0, -30, -5), 42),
    (c("so") - 0.15, (-420, -340, 140), (60, 40, -5), 28, "cut"),                        # every joint glows: builders decide where
    (c("keep") - 0.1, (-300, -420, 300), (200, 80, 0), 26),                              # pull up: the whole street front
    (c("fresh") - 0.15, (PX - 120, -330, 110), (PX, 0, -5), 32, "cut"),                  # P: wet slab
    (c("shrinks") - 0.3, (PX - 40, -420, 70), (PX, 0, -6), 30),
    (c("but") - 0.1, (PX - 30, -470, 20), (PX, -40, -12), 30, "cut"),                     # section: ground holds it
    (c("inside") - 0.1, (PX - 10, -430, 5), (PX, -40, -10), 30),
    (c("concrete3") - 0.15, (TX - 10, -260, 10), (TX - 10, 0, -18), 30, "cut"),          # T: squeeze vs pull
    (c("pulling") - 0.1, (TX + 40, -180, 0), (TX + 50, 0, -20), 34),
    (c("something") - 0.1, (TX + 55, -140, -10), (TX + 55, 0, -22), 38),
    (c("without") - 0.15, (UX - 160, -380, 210), (UX, 0, -5), 28, "cut"),               # U: random crack
    (c("catch") - 0.2, (UX - 30, -130, 22), (UX, -20, 0), 36, "cut"),                    # the lip
    (c("water3") - 0.2, (UX - 10, -150, 40), (UX, -10, -2), 34),
    (c("so3") - 0.15, (PX - 140, -260, 80), (PX, -20, -5), 30, "cut"),                   # P: sawcut
    (c("quarter") - 0.2, (PX - 30, -130, 6), (PX, -60, -4), 40, "cut"),                  # a quarter deep, section
    (c("that3") - 0.1, (PX - 20, -120, 4), (PX, -60, -5), 42),
    (c("when2") - 0.15, (PX - 14, -95, 0), (PX, -60, -6), 46, "cut"),                    # snap under the groove
    (c("see") , (PX - 22, -110, 4), (PX, -60, -6), 44),
    (c("spacing") - 0.1, (-60, -330, 620), (60, 30, 0), 24, "cut"),                    # aerial: square panels + driveway
    (c("panels") - 0.1, (KX + 60, -430, 560), (KX + 60, 0, 0), 22, "cut"),               # K: square vs skinny
    (c("middle") + 0.2, (KX + 60, -400, 520), (KX + 60, 0, 0), 22),
    (c("now") - 0.1, (LX - 150, -340, 200), (LX - 20, 0, -5), 28, "cut"),                # L: too late
    (c("saw2") - 0.3, (LX - 120, -260, 140), (LX - 30, 0, -5), 30),
    (c("nothing") + 0.2, (LX - 100, -230, 120), (LX - 30, 0, -5), 32),
    (W_CTA, (-380, -460, 170), (40, 60, -5), 28, "cut"),                                 # CTA: the finished walk in the low sun
    (DUR, (-520, -620, 260), (60, 80, 0), 26),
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
        try: o_.visible_camera = False; o_.visible_transmission = False; o_.visible_glossy = False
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
else: fx.bake_rigid(max(1, F(c("catch")) - 3), min(FRAMES, F(c("so3")) + 2))
print("[fx] fluid not used: the only water is a thin trickle into a crack and evaporating beads; a Mantaflow liquid would not read at this scale")

# ---------- export cues (hero_from_scene.py stops here) ----------
# ================= export =================
AP = {"s_joint": (0, -30, 0.2), "s_crack": (0, -60.4, -7), "s_base": (-200, -60.4, -15), "s_drive": (DX1 + 18, 90, 2),
      "p_slab": (PX - 100, -60.4, -5), "p_base": (PX + 60, -60.4, -15), "p_groove": (PX, -60.4, -1.3), "p_crack": (PX, -60.4, -8),
      "t_squeeze": (TX - 55, -8, -30), "t_pull": (TX + 55, -6, -22), "u_crack": (UX + 10, -20, 0.2), "u_lip": (UX - 20, -60.4, 0.8),
      "k_square": (KX - 140, -60, 0.3), "k_skinny": (KX + 220, -45, 0.3), "l_crack": (LX + 30, -30, 0.2), "l_groove": (LX - 80, -40, 0.2)}
anchors = {k: [] for k in AP}
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr)
    for k, p_ in AP.items():
        p = world_to_camera_view(scene, cam, Vector(p_))
        anchors[k].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4], "hook_crack": round(c("crack") - 0.35, 3), "joints_glow": round(c("where"), 3),
          "dry": round(c("dries"), 3), "shrink": round(T_SHR, 3), "grab": round(c("grabs"), 3), "squeeze": round(c("squeeze"), 3), "snap_test": round(T_SN, 3),
          "random_crack": round(c("jagged"), 3), "lip": round(c("catch"), 3), "water": round(c("water3"), 3), "saw_in": round(T_CUT0, 3), "saw_out": round(T_CUT1, 3),
          "snap": round(T_SNAP, 3), "skinny_crack": round(c("crack3"), 3), "late_crack": round(c("starts"), 3), "late_saw": [round(T_LC0, 3), round(T_LC1, 3)],
          "cta": round(W_CTA, 3)}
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
