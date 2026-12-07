# Why you should never put your bowl in the middle of the microwave (3d-116): "The middle of your microwave turntable is the one spot that never moves."
# Sets (1 unit = 1 cm): (K) a generic countertop microwave at real size on a kitchen counter at x = 0 (top, door and right side fall away = rigid; glass
#   turntable, bowl of soup whose surface tiles show the heat they really collect from a fixed standing-wave pattern I = sin^2(kx) sin^2(ky) as the plate
#   turns; hot/cold blobs, wave beads, path rings, ruler, spoon, bacteria dots); (S) a turntable-free oven with a spinning stirrer fan at x = 1000.
#   Generic parts, no brand, no numerals, no people.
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
random.seed(116)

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
def every(t0, t1, step):
    out, t = [], t0
    while t <= t1 + 1e-6: out.append(round(t, 3)); t += step
    return out
def ramp(v):
    v = clamp01(v); stops = [(0.0, (0.10, 0.35, 1.0)), (0.35, (0.55, 0.30, 0.85)), (0.7, (1.0, 0.32, 0.10)), (1.0, (1.0, 0.75, 0.25))]
    for (a, ca), (b, cb) in zip(stops, stops[1:]):
        if v <= b: u = (v - a) / (b - a); return tuple(ca[i] + (cb[i] - ca[i]) * u for i in range(3))
    return stops[-1][1]

# ---------- materials ----------
M_BACK = mat("StudioBack", (0.03, 0.035, 0.045), 0.8)[0]
M_GRAN = pbr("granite_tile", 1.0, 0.1, "Counter")
M_TILE = pbr("interior_tiles", 2.0, 0.15, "Backsplash")
M_CAB = pbr("fine_grained_wood", 1.0, 0.2, "Cabinet")
M_WALL = pbr("painted_plaster_wall", 1.0, 0.2, "Wall")
M_BODY = mat("MWBody", (0.08, 0.08, 0.09), 0.35, 0.6)[0]
M_PANEL = mat("MWPanel", (0.03, 0.03, 0.035), 0.25)[0]
M_CAVITY = mat("MWCavity", (0.42, 0.42, 0.41), 0.45, 0.3)[0]
M_MICA = mat("Mica", (0.75, 0.62, 0.40), 0.6)[0]
M_DGLASS, _ = glass("DoorGlass", (0.75, 0.75, 0.76), 0.08)
M_PLATE, _ = glass("Turntable", (0.92, 0.95, 0.97), 0.05)
M_RING_ = mat("RollerRing", (0.15, 0.15, 0.16), 0.5)[0]
M_BOWL = mat("BowlCeramic", (0.93, 0.92, 0.88), 0.25)[0]
M_BTN = mat("Buttons", (0.25, 0.25, 0.27), 0.4)[0]
M_HOTB, B_HOTB = emat("HotBlob", (1.0, 0.22, 0.06), 1.6)
M_COLDB, B_COLDB = emat("ColdBlob", (0.05, 0.30, 1.0), 1.4)
M_WAVE, _ = emat("WaveBead", CYAN, 5.0)
M_PATH, _ = emat("PathRing", GOLD, 4.0)
M_PIN, _ = emat("CentrePin", GOLD, 6.0)
M_RULER = mat("Ruler", (0.95, 0.85, 0.45), 0.4, emit_rgb=GOLD)[0]
M_SPOON = mat("Spoon", (0.85, 0.85, 0.87), 0.15, 1.0)[0]
M_GERM, _ = emat("Germ", (0.35, 1.0, 0.45), 3.0)
M_STEAM, _ = emat("Steam", (1.0, 1.0, 1.0), 0.5)
M_FAN = mat("StirrerFan", (0.80, 0.80, 0.82), 0.25, 1.0)[0]
M_CRUMB = mat("Crumb", (0.55, 0.42, 0.25), 0.8)[0]
M_LAMP, B_LAMP = emat("CavityLamp", (1.0, 0.9, 0.7), 0.0)
c = cue

# =====================================================================================================
# (K) kitchen + microwave (cavity centre at (0, 0, Z0))
# =====================================================================================================
Z0 = 92.0                                   # counter top
box("KCounter", -140, 140, -40, 32, 88, 92, M_GRAN, bevel=0.3); box("KCab", -138, 138, -36, 30, 10, 88, M_CAB, bevel=0.4)
box("KWall", -200, 200, 32, 34, 0, 260, M_WALL); box("KSplash", -140, 140, 31.4, 32, 92, 150, M_TILE)
box("KUpper", -140, 140, 0, 32, 160, 235, M_CAB, bevel=0.4)
box("KFloor", -300, 300, -300, 34, -2, 0, M_BACK)
CRUMB = sphere("Crumb", 0.12, M_CRUMB, (0, 0, -500), sub=1)
fx.scatter(bpy.data.objects["KCounter"], CRUMB, density=0.002, scale_min=0.5, scale_max=1.8, seed=3)
# microwave: outside 52 x 40 x 30 (x -26..26, y -20..20, z Z0..Z0+30); cavity x -18..16, y -16..18, z Z0+2..Z0+24
CX0, CX1, CY0, CY1, CZ0, CZ1 = -18, 16, -16, 18, Z0 + 2, Z0 + 24
box("MWBottom", -26, 26, -20, 20, Z0, Z0 + 2, M_BODY)
box("MWBack", -26, 26, 18, 20, Z0, Z0 + 30, M_BODY)
box("MWLeft", -26, -18, -20, 20, Z0, Z0 + 30, M_BODY)
box("MWCavB", CX0, CX1, 17.6, 18, CZ0, CZ1, M_CAVITY); box("MWCavL", CX0, CX0 + 0.4, CY0, CY1, CZ0, CZ1, M_CAVITY)
box("MWCavF", CX0, CX1, CY0, CY1, CZ0, CZ0 + 0.3, M_CAVITY)
box("MWMica", CX1 - 0.6, CX1 - 0.2, -2, 6, Z0 + 14, Z0 + 21, M_MICA)
# shells that fall away at the reveal (rigid)
SH_TOP = box("MWTop", -26, 26, -20, 18, Z0 + 28, Z0 + 30, M_BODY, bevel=0.3)
SH_RIGHT = box("MWRight", 16, 26, -20, 18, Z0, Z0 + 28, M_BODY, bevel=0.3)
def door_frame(name):
    bm = bmesh.new()
    for b in ((-26, -22, Z0 + 1, Z0 + 29), (12, 16, Z0 + 1, Z0 + 29), (-22, 12, Z0 + 1, Z0 + 5), (-22, 12, Z0 + 25, Z0 + 29)):
        add_box(bm, b[0], b[1], -21.5, -20, b[2], b[3])
    return mesh_obj(name, bm, M_PANEL)
SH_DOOR = door_frame("MWDoor")
DGL = box("MWDoorGlass", -22, 12, -21.7, -21.4, Z0 + 5, Z0 + 25, M_DGLASS)
box("MWPanelStrip", 16.5, 25.5, -20.6, -20.1, Z0 + 3, Z0 + 27, M_PANEL)
for k in range(6): box(f"MWKey{k}", 18.5 + 3.2 * (k % 2), 21 + 3.2 * (k % 2), -20.9, -20.6, Z0 + 8 + 4 * (k // 2), Z0 + 10.5 + 4 * (k // 2), M_BTN)
SHELLS = [SH_TOP, SH_RIGHT, SH_DOOR]
T_REV = c("inside") - 0.05
for o in SHELLS: set_origin(o)
bpy.context.view_layer.update(); DGL.parent = SH_DOOR; DGL.matrix_parent_inverse = SH_DOOR.matrix_world.inverted()
KICK = {"MWTop": Vector((-6, 20, 22)), "MWRight": Vector((34, -14, 6)), "MWDoor": Vector((-8, -34, 4))}
for o in SHELLS:
    p0 = o.location.copy()
    key(o, "location", 1, p0); key(o, "location", F(T_REV), p0); key(o, "location", F(T_REV + 0.35), p0 + KICK[o.name])
fx.rigid(SHELLS, passive=[bpy.data.objects["KCounter"], bpy.data.objects["KFloor"]], mass=1.5, friction=0.6, bounce=0.15)
for o in SHELLS:
    try:
        o.rigid_body.kinematic = True; o.keyframe_insert("rigid_body.kinematic", frame=1)
        o.keyframe_insert("rigid_body.kinematic", frame=F(T_REV + 0.35))
        o.rigid_body.kinematic = False; o.keyframe_insert("rigid_body.kinematic", frame=F(T_REV + 0.38)); linearize(o)
    except Exception as e: print("[fx] shell kinematic key skipped", e)
W_CTA = c("where5") - 0.15
SHB = [box(f"{o.name}Back", *b, M_BODY if o is not SH_DOOR else M_PANEL, bevel=0.3) for o, b in ((SH_TOP, (-26, 26, -20, 18, Z0 + 28, Z0 + 30)), (SH_RIGHT, (16, 26, -20, 18, Z0, Z0 + 28)))]
SHB += [door_frame("MWDoorBack"), box("MWDoorGlassBack", -22, 12, -21.7, -21.4, Z0 + 5, Z0 + 25, M_DGLASS)]
for o in SHB: windows(o, [(W_CTA, DUR)])
for o in SHELLS: windows(o, [(0, W_CTA)])
LAMP = point("MWLamp", (CX0 + 3, CY1 - 3, CZ1 - 3), 0, (1.0, 0.88, 0.7), 2)[1]
for t_, v in [(0, 450), (DUR, 450)]: LAMP.energy = v; LAMP.keyframe_insert("energy", frame=F(t_))
# turntable + bowl
TCX, TCY, TZ = -1.0, 1.0, Z0 + 3.2
TT = empty("TTRoot", (TCX, TCY, TZ))
cyl("TTPlate", 13.5, 0.6, (0, 0, 0), M_PLATE, TT, seg=64)
torus("TTRoller", 8.0, 0.5, M_RING_).location = (TCX, TCY, TZ - 0.8)
cyl("TTCoupler", 1.4, 1.2, (TCX, TCY, TZ - 0.9), M_RING_, seg=16)
SPIN = [(0, 7.6, 1.57), (7.6, 29.3, 1.0), (29.3, 33.9, 0.0), (33.9, 55.0, 1.57), (55.0, 65.9, 0.0), (65.9, W_CTA, 0.0), (W_CTA, DUR + 1, 0.8)]
def omega(t):
    for a, b, w in SPIN:
        if a <= t < b: return w
    return 0.0
TH = [0.0]
for t in TS[1:]: TH.append(TH[-1] + omega(t) / FPS)
TT.rotation_mode = "XYZ"; bake(TT, "rotation_euler", 2, TH)
pin = cyl("TTPin", 0.35, 3.0, (0, 0, 1.6), M_PIN, TT, seg=12)
BOWL = empty("BowlRoot", (0, 0, 0.3), TT)
lathe("Bowl", [(0.01, 0), (4.5, 0), (5.2, 0.6), (8.4, 6.6), (8.0, 6.8), (4.8, 1.0), (0.01, 1.0)], M_BOWL, parent=BOWL, seg=48)
# bowl position on the plate (local): centre, slides to the edge at "push", back to centre for the bacteria beat, edge again for the CTA
EDGE = Vector((5.0, 0, 0))
BPOS = PW([(0, (0, 0, 0.3)), (c("push") - 0.05, (0, 0, 0.3)), (c("edge") + 0.3, (EDGE.x, 0, 0.3)), (c("that3") - 0.3, (EDGE.x, 0, 0.3)), (c("that3") - 0.25, (0, 0, 0.3)),
           (W_CTA - 0.05, (0, 0, 0.3)), (W_CTA, (EDGE.x, 0, 0.3)), (DUR, (EDGE.x, 0, 0.3))])
bake_loc(BOWL, BPOS)
W_BOWL = [(0, c("inside") + 0.6), (c("thats2") - 0.2, DUR)]
windows(BOWL, W_BOWL); windows(pin, [(0, c("inside") + 0.6), (c("but") - 0.2, c("so"))])
# the standing-wave field (fixed in the cavity, not turning): I = sin^2(k x) sin^2(k y), k = pi / 6 cm, centred on the plate axis
KW = math.pi / 6.0
def field(x, y, ph=(0.0, 0.0)): return (math.sin(KW * (x - TCX) + ph[0]) ** 2) * (math.sin(KW * (y - TCY) + ph[1]) ** 2)
# soup tiles: heat collected per tile, recomputed every frame from its world position
TILE = 1.15; tiles = []
for i in range(-6, 7):
    for j in range(-6, 7):
        u, v = i * TILE, j * TILE
        if u * u + v * v <= 6.9 ** 2: tiles.append((u, v))
H_SC = [("A", 0.0, 7.6, True, 2.2), ("B", c("thats2") - 0.2, c("the7"), True, 1.3), ("C", c("the7"), c("so"), True, 2.6), ("D", c("edge") + 0.3, c("then"), True, 1.1)]
STIR = (c("stir") - 0.1, c("spots3"))
heat = {k: [] for k in range(len(tiles))}
Hs = [0.0] * len(tiles); scen = None; Hsave_C = None
bowl_world = []
for fi, t in enumerate(TS):
    th = TH[fi]; bp = BPOS(t); ca, sa = math.cos(th), math.sin(th)
    active = next((s for s in H_SC if s[1] <= t < s[2]), None)
    if active and active[0] != scen:
        if scen == "C": Hsave_C = list(Hs)
        Hs = [0.0] * len(tiles); scen = active[0]
    for k, (u, v) in enumerate(tiles):
        lx, ly = bp[0] + u, bp[1] + v
        wx, wy = TCX + ca * lx - sa * ly, TCY + sa * lx + ca * ly
        if active and active[3]: Hs[k] += field(wx, wy) / FPS / active[4]
    if STIR[0] <= t < STIR[1]:
        m = sum(Hs) / len(Hs); a = clamp01((t - STIR[0]) / 2.0)
        Hs = [h + (m - h) * a * 0.25 for h in Hs]
    if t >= c("that3") - 0.25 and t < W_CTA and Hsave_C is not None: vals = Hsave_C
    else: vals = Hs
    for k in range(len(tiles)): heat[k].append(min(1.0, vals[k]))
    bowl_world.append(Vector((TCX + ca * bp[0] - sa * bp[1], TCY + sa * bp[0] + ca * bp[1], TZ + 0.3)))
for k, (u, v) in enumerate(tiles):
    m_, b_ = emat(f"SoupM{k}", ramp(0), 1.5)
    o = box(f"Soup{k}", u - TILE / 2 + 0.04, u + TILE / 2 - 0.04, v - TILE / 2 + 0.04, v + TILE / 2 - 0.04, 4.6, 4.9, m_, BOWL)
    last = None
    for fi in range(0, len(TS), 6):
        val = round(heat[k][fi], 2)
        if last is None or abs(val - last) > 0.015: ecolor_keys(b_, [(TS[fi], ramp(val))]); last = val
    ecolor_keys(b_, [(DUR, ramp(heat[k][-1]))])
# fixed blobs: hot spots (red) and cold spots (blue) at food height
BLOBS = []
W_BLOB = [(c("they") - 0.1, c("thats2") - 0.2), (c("but") - 0.2, c("so") + 0.6)]
for i in range(-3, 3):
    for j in range(-3, 3):
        x, y = TCX + 3 + 6 * i, TCY + 3 + 6 * j
        if CX0 + 1 < x < CX1 - 1 and CY0 + 1 < y < CY1 - 1:
            o = sphere(f"HotBlob{i}_{j}", 1.4, M_HOTB, (x, y, TZ + 6.2), sub=2); windows(o, W_BLOB); BLOBS.append(o)
for i in range(-3, 4):
    for j in range(-3, 4):
        x, y = TCX + 6 * i, TCY + 6 * j
        if CX0 + 1 < x < CX1 - 1 and CY0 + 1 < y < CY1 - 1:
            o = sphere(f"ColdBlob{i}_{j}", 0.8, M_COLDB, (x, y, TZ + 6.2), sub=2); windows(o, W_BLOB); BLOBS.append(o)
for o in BLOBS:
    s0 = o.scale.copy()
    bake_scale(o, lambda t: (lambda s: (s, s, s))(max(0.01, ease((t - c("lock")) / 0.6)) * (1 + (0.15 * math.sin(9 * t) if c("stack") <= t < c("all") + 0.3 else 0))))
glow(B_HOTB, [(0, 1.6), (c("stack") - 0.1, 1.6), (c("stack") + 0.3, 4.0), (c("all") + 0.3, 4.0), (c("those"), 1.6), (DUR, 1.6)])
glow(B_COLDB, [(0, 1.4), (c("cancel") - 0.1, 1.4), (c("cancel") + 0.3, 3.0), (c("all") + 0.3, 3.0), (c("those"), 1.4), (DUR, 1.4)])
# waves bouncing off the walls from the waveguide cover
rnd = random.Random(5)
for w in range(7):
    pts = [(CX1 - 0.8, rnd.uniform(0, 4), Z0 + rnd.uniform(15, 20))]
    for b in range(7):
        pts.append((rnd.choice([CX0 + 0.8, CX1 - 0.8]) if b % 2 == 0 else rnd.uniform(CX0 + 2, CX1 - 2), rnd.choice([CY0 + 0.8, CY1 - 0.8]) if b % 2 == 1 else rnd.uniform(CY0 + 2, CY1 - 2), rnd.uniform(CZ0 + 2, CZ1 - 1)))
    beads(f"Wave{w}_", pts, 5, 0.45, M_WAVE, [(c("microwaves") - 0.1, c("they") + 0.8)], 70.0)
# ruler between two hot spots
RUL = box("Ruler", TCX + 3, TCX + 9, TCY - 3.6, TCY - 2.4, TZ + 7.4, TZ + 7.7, M_RULER)
for k in range(7): box(f"RulerTick{k}", TCX + 3 + k - 0.05, TCX + 3 + k + 0.05, TCY - 3.6, TCY - 3.0, TZ + 7.7, TZ + 7.8, M_PIN)
windows(RUL, [(c("few") - 0.2, c("thats2") - 0.2)])
for k in range(7): windows(bpy.data.objects[f"RulerTick{k}"], [(c("few") - 0.2, c("thats2") - 0.2)])
# path rings (merry-go-round): points at radius 2, 4, 6 trace circles; at "center" the rings shrink to a dot
for k, R in enumerate((2.0, 4.0, 6.0)):
    o = torus(f"PathRing{k}", R, 0.07, M_PATH); o.location = (TCX, TCY, TZ + 5.4)
    windows(o, [(c("carries") - 0.1, c("so"))])
    bake_scale(o, PW([(0, (1, 1, 1)), (c("center") - 0.2, (1, 1, 1)), (c("travel") + 0.2, (0.03, 0.03, 1)), (DUR, (0.03, 0.03, 1))]))
# spoon (stir) + steam + bacteria
SPN = empty("SpoonRoot", (0, 0, 0))
lathe("SpoonBowl", [(0.01, 0), (1.6, 0.3), (1.8, 0.8), (0.01, 0.9)], M_SPOON, parent=SPN, seg=20)
curve_obj("SpoonHandle", [(0, 0, 0.8), (0, 0, 14)], 0.35, M_SPOON, SPN)
windows(SPN, [(c("stir") - 0.15, c("and10") + 0.3)])
def spoon_loc(t):
    fi = max(0, min(len(TS) - 1, int(round(t * FPS)))); bw = bowl_world[fi]; a = 9 * (t - c("stir"))
    return bw + Vector((3.2 * math.cos(a), 3.2 * math.sin(a), 3.0))
bake_loc(SPN, spoon_loc)
SPN.rotation_mode = "XYZ"; SPN.rotation_euler = (math.radians(-18), math.radians(10), 0)
STM = sphere("SteamEmit", 3.0, M_STEAM, (0, 0, -400), sub=1)
bake_loc(STM, lambda t: bowl_world[max(0, min(len(TS) - 1, int(round(t * FPS))))] + Vector((0, 0, 5.5)))
fx.particles(STM, "dust", F(c("edge") + 1.0), F(c("that3") - 0.3), count=120)
STM.show_instancer_for_render = False; STM.show_instancer_for_viewport = False
for k in range(16):
    a = 2 * math.pi * k / 16; r_ = random.uniform(0.3, 2.2)
    o = sphere(f"Germ{k}", random.uniform(0.18, 0.3), M_GERM, sub=1); windows(o, [(c("harmful") - 0.15, c("some") - 0.1)])
    bake_loc(o, lambda t, a=a, r_=r_: Vector((TCX + r_ * math.cos(a + 0.6 * math.sin(2 * t + a)), TCY + r_ * math.sin(a + 0.6 * math.sin(2 * t + a)), TZ + 5.3)))

# =====================================================================================================
# (S) a turntable-free oven with a stirrer fan; the blob pattern drifts
# =====================================================================================================
SX = 1000.0
box("SBackdrop", SX - 300, SX + 300, 120, 124, 0, 300, M_BACK); box("SFloor", SX - 300, SX + 300, -200, 120, 86, 88, M_BACK)
box("SCavB", SX + CX0, SX + CX1, 17.6, 18, CZ0, CZ1, M_CAVITY); box("SCavL", SX + CX0, SX + CX0 + 0.4, CY0, CY1, CZ0, CZ1, M_CAVITY)
box("SCavF", SX + CX0, SX + CX1, CY0, CY1, CZ0 - 2, CZ0 + 0.3, M_CAVITY); box("SCavR", SX + CX1 - 0.4, SX + CX1, CY0, CY1, CZ0, CZ1, M_CAVITY)
box("SBody", SX - 26, SX + 26, -20, 20, Z0 - 2, Z0, M_BODY)
FAN = empty("SFan", (SX - 1, 1, CZ1 - 1.2))
cyl("SFanHub", 1.2, 1.2, (0, 0, 0), M_FAN, FAN, seg=16)
for k in range(5):
    b = box(f"SFanBlade{k}", 0.8, 9, -1.6, 1.6, -0.15, 0.15, M_FAN, FAN); b.rotation_euler = (math.radians(18), 0, math.radians(72 * k))
FAN.rotation_mode = "XYZ"; bake(FAN, "rotation_euler", 2, [6.0 * t for t in TS])
PH = lambda t: (1.6 * math.sin(1.7 * t), 1.6 * math.cos(1.3 * t))
for i in range(-3, 3):
    for j in range(-3, 3):
        x0, y0 = SX + TCX + 3 + 6 * i, TCY + 3 + 6 * j
        if CX0 + 1 < x0 - SX < CX1 - 1 and CY0 + 1 < y0 < CY1 - 1:
            o = sphere(f"SBlob{i}_{j}", 1.4, M_HOTB, (x0, y0, TZ + 6.2), sub=2); windows(o, [(c("some") - 0.2, W_CTA)])
            bake_loc(o, lambda t, x0=x0, y0=y0: Vector((x0 + 3.0 * math.sin(1.7 * t + 0.3 * y0), y0 + 3.0 * math.cos(1.3 * t + 0.3 * x0), TZ + 6.2)))

# =====================================================================================================
# world + lights
# =====================================================================================================
fx.hdri("interior", strength=0.6, show_background=False)
area("KKey", (-90, -160, 200), 160, 6.0e4, (1.0, 0.94, 0.86), (0, 0, Z0 + 10))
area("KFill", (110, -140, 140), 120, 2.5e4, (0.75, 0.85, 1.0), (0, 0, Z0 + 10))
KTOP = area("KTop", (0, -20, Z0 + 90), 60, 1.6e4, (1.0, 0.97, 0.92), (0, 0, Z0))[0]
try: KTOP.visible_glossy = False
except Exception as e: print("[fx] KTop glossy flag skipped", e)
area("SKey", (SX - 90, -160, 200), 160, 6.0e4, (1.0, 0.94, 0.86), (SX, 0, Z0 + 10)); area("SRim", (SX + 120, 100, 160), 120, 2.5e4, (0.7, 0.82, 1.0), (SX, 0, Z0 + 10))
fx.glare(threshold=1.0, strength=0.35, size=7)

# =====================================================================================================
# camera
# =====================================================================================================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
TGT = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(TGT)
tc_ = cam.constraints.new("TRACK_TO"); tc_.target = TGT; tc_.track_axis = "TRACK_NEGATIVE_Z"; tc_.up_axis = "UP_Y"
cam_d.clip_start = 0.3; cam_d.clip_end = 80000
ZT = TZ + 5
def bw_at(t): return bowl_world[max(0, min(len(TS) - 1, int(round(t * FPS))))]
SHOTS = [
    (0.0, (55, -120, Z0 + 55), (0, 0, Z0 + 12), 30),                                          # hook: the lit microwave on the counter
    (c("and") - 0.15, (8, -62, Z0 + 26), (0, 0, Z0 + 8), 34),
    (c("and") - 0.15, (TCX + 3, -50, Z0 + 30), (TCX, TCY, ZT), 32, "cut"),                    # through the door glass: bowl dead centre, gold pin
    (c("inside") - 0.15, (TCX + 2, -42, Z0 + 28), (TCX, TCY, ZT), 34),
    (c("inside") - 0.15, (40, -95, Z0 + 55), (0, 0, Z0 + 10), 30, "cut"),                     # reveal: shells fall
    (c("microwaves") - 0.2, (30, -80, Z0 + 48), (0, 0, Z0 + 12), 30),
    (c("microwaves") - 0.2, (-28, -52, Z0 + 46), (0, 2, Z0 + 13), 30, "cut"),                 # waves bounce
    (c("they") - 0.2, (-24, -46, Z0 + 44), (0, 2, Z0 + 13), 30),
    (c("they") - 0.2, (TCX, -10, Z0 + 62), (TCX, TCY, ZT), 30, "cut"),                        # top-down: the pattern locks
    (c("where2") - 0.2, (TCX, -8, Z0 + 58), (TCX, TCY, ZT), 30),
    (c("where2") - 0.2, (24, -40, Z0 + 38), (TCX, TCY, ZT), 30, "cut"),                       # oblique: hot + cold
    (c("those") - 0.2, (20, -36, Z0 + 36), (TCX, TCY, ZT), 30),
    (c("those") - 0.2, (TCX + 6, -9, Z0 + 40), (TCX + 6, TCY - 3, ZT), 34, "cut"),            # ruler close
    (c("thats2") - 0.2, (TCX + 6, -8, Z0 + 38), (TCX + 6, TCY - 3, ZT), 34),
    (c("thats2") - 0.2, (TCX, -6, Z0 + 52), (TCX, TCY, ZT), 32, "cut"),                       # static plate: patchwork
    (c("the7") - 0.2, (TCX, -5, Z0 + 50), (TCX, TCY, ZT), 32),
    (c("the7") - 0.2, (TCX + 4, -40, Z0 + 46), (TCX, TCY, ZT), 30, "cut"),                    # it turns: path rings
    (c("but") - 0.2, (TCX + 2, -34, Z0 + 44), (TCX, TCY, ZT), 30),
    (c("but") - 0.2, (TCX, -5, Z0 + 40), (TCX, TCY, ZT), 34, "cut"),                          # the centre: no travel
    (c("so") - 0.2, (TCX, -4, Z0 + 38), (TCX, TCY, ZT), 34),
    (c("so") - 0.2, (TCX, -8, Z0 + 62), (TCX, TCY, ZT), 30, "cut"),                           # push to the edge
    (c("then") - 0.2, (TCX, -7, Z0 + 60), (TCX, TCY, ZT), 30),
]
bs = bw_at(c("stir"))
SHOTS += [
    (c("then") - 0.2, tuple(bs + Vector((6, -26, 26))), tuple(bs + Vector((0, 0, 4))), 34, "cut"),   # stir + stand
    (c("that3") - 0.3, tuple(bs + Vector((5, -24, 24))), tuple(bs + Vector((0, 0, 4))), 34),
    (c("that3") - 0.3, (TCX + 2, -16, Z0 + 30), (TCX, TCY, ZT), 38, "cut"),                   # bacteria in the cold middle
    (c("some") - 0.2, (TCX + 1, -14, Z0 + 28), (TCX, TCY, ZT), 38),
    (c("some") - 0.2, (SX + 26, -60, Z0 + 44), (SX, 0, Z0 + 14), 30, "cut"),                  # stirrer oven
    (W_CTA, (SX + 20, -54, Z0 + 40), (SX, 0, Z0 + 14), 30),
    (W_CTA, (45, -105, Z0 + 48), (0, 0, Z0 + 12), 30, "cut"),                                 # CTA pull-out
    (DUR, (62, -150, Z0 + 58), (0, 0, Z0 + 14), 30),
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
bake_scalar(cam_d, "dof.aperture_fstop", [max(5.6, min(22.0, 0.12 * (cl - ct).length)) for cl, ct in zip(cam_loc, cam_tgt)])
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
else: fx.bake_rigid(max(1, F(T_REV) - 3), F(c("they")) + 2)
print("[fx] fluid not used: the soup's heat map is computed from the standing-wave pattern (no flowing liquid to simulate)")

# ================= export =================
AP = {"k_center": (TCX, TCY, TZ + 4.9), "k_mw": (0, -21, Z0 + 30), "k_plate": (TCX + 12, TCY - 6, TZ + 0.3), "k_hot": (TCX + 3, TCY - 3, TZ + 7.6), "k_cold": (TCX + 6, TCY - 6, TZ + 7.0),
      "k_mica": (CX1 - 0.6, 2, Z0 + 21), "s_fan": (SX + 6, 1, CZ1 - 1.2)}
anchors = {k: [] for k in AP}
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr)
    for k, p_ in AP.items():
        p = world_to_camera_view(scene, cam, Vector(p_))
        anchors[k].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
anchors["k_bowl"] = []
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr); p = world_to_camera_view(scene, cam, bowl_world[fr - 1] + Vector((0, -7, 7)))
    anchors["k_bowl"].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4], "shells_fall": round(T_REV, 3), "lock": round(c("lock"), 3), "plate_stop": round(c("thats2") - 0.2, 3),
          "plate_go": round(c("the7"), 3), "rings_shrink": round(c("center") - 0.2, 3), "bowl_slide": round(c("push"), 3), "stir": round(c("stir"), 3),
          "germs": round(c("harmful") - 0.15, 3), "fan": round(c("some") - 0.2, 3), "cta": round(W_CTA, 3)}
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
