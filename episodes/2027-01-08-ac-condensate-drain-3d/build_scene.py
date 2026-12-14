# Why water drips from a white pipe outside your house (3d-128): "That white pipe dripping outside your house is pulling water out of the air you breathe."
# Sets (1 unit = 1 cm): (E) house exterior at x = 0 (siding wall + window, primary drain stub near the foundation, backup line over the window, condenser);
#   (A) attic cutaway at x = 3000 (air handler with the front cut away: blower, A-coil, coil pan, primary drain + U-trap, ceiling + room below;
#   the backup system (auxiliary pan, secondary line, float switch) appears on "backup"); (T) big clear U-trap macro at x = 6000 (water seal,
#   fan suction blocked, algae + dust clog, vinegar clears it); (S) studio at x = 8000 (sweating cold soda can, gallon jugs filling).
# Generic, no brands, no people, no numerals in 3D. Drop sizes and slime are exaggerated.
# Run from the episode folder:
#   blender -b -y -P build_scene.py -- --save scene.blend [--stills f1,f2 --pct 25 --samples 8 --out checks] [--anim --out frames] [--cpu] [--no-rigid-bake]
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
random.seed(128)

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


c = cue
# =====================================================================================================
# materials
# =====================================================================================================
M_SIDING = pbr("weathered_plank_siding", 1.2, 0.35, "Siding", bright=1.1)
M_FOUND = pbr("concrete_floor_worn_001", 1.5, 0.4, "Foundation", bright=1.4)
M_GRASS = pbr("leafy_grass", 1.0, 0.1, "Grass", bright=1.8)
M_PLY = pbr("plywood", 1.5, 0.3, "Plywood")
M_DRYWALL = pbr("painted_plaster_wall", 1.0, 0.15, "Drywall", bright=1.1)
M_FRAME = pbr("fine_grained_wood", 1.5, 0.3, "Framing", bright=1.2)
M_CAB = pbr("metal_plate", 1.5, 0.25, "Cabinet", bright=1.3)
M_PVC, B_PVC = mat("PVC", (0.92, 0.92, 0.9), 0.35, emit_rgb=GOLD)
M_PVC2, B_PVC2 = mat("PVC2", (0.92, 0.92, 0.9), 0.35, emit_rgb=GOLD)
M_TRIM, _ = mat("Trim", (0.9, 0.9, 0.88), 0.4)
M_WINGLASS, _ = glass("WindowGlass", tint=(0.8, 0.88, 0.95), rough=0.02)
M_MULCH, _ = mat("Mulch", (0.16, 0.08, 0.04), 0.95)
M_UNIT, _ = mat("Condenser", (0.55, 0.57, 0.58), 0.35, metallic=0.6)
M_GRILLE, _ = mat("Grille", (0.05, 0.05, 0.05), 0.6, metallic=0.5)
M_FIN, B_FIN = mat("CoilFins", (0.72, 0.74, 0.76), 0.3, metallic=0.8, emit_rgb=CYAN)
M_COPPER, _ = mat("Copper", (0.85, 0.45, 0.25), 0.3, metallic=1.0)
M_BLOWER, _ = mat("Blower", (0.12, 0.12, 0.13), 0.4, metallic=0.6)
M_INSUL, _ = mat("Insulation", (0.85, 0.72, 0.4), 0.95)
M_WATER, B_WATER = mat("WaterBead", (0.45, 0.75, 1.0), 0.05, emit_rgb=BLUE); B_WATER.inputs["Emission Strength"].default_value = 2.0
M_HUMID, _ = emat("HumidAir", CYAN, 3.0)
M_POOL, B_POOL = mat("PanWater", (0.3, 0.6, 0.9), 0.05, emit_rgb=BLUE); B_POOL.inputs["Emission Strength"].default_value = 0.8
B_POOL.inputs["Transmission Weight"].default_value = 0.6
M_STAIN, _ = mat("Stain", (0.32, 0.24, 0.13), 0.8)
M_SLIME, B_SLIME = mat("Algae", (0.12, 0.38, 0.05), 0.5, emit_rgb=GREEN); B_SLIME.inputs["Emission Strength"].default_value = 1.2
M_DUSTSPECK, _ = mat("DustSpeck", (0.35, 0.33, 0.3), 0.9)
M_VINEGAR, _ = emat("Vinegar", (1.0, 0.92, 0.55), 2.5)
M_TUBE, B_TUBE = glass("ClearPVC", tint=(0.95, 0.97, 1.0), rough=0.08, ior=1.45)
M_CAN, _ = mat("SodaCan", (0.55, 0.06, 0.05), 0.25, metallic=0.9)
M_CANTOP, _ = mat("CanTop", (0.75, 0.76, 0.78), 0.25, metallic=1.0)
M_JUG, _ = glass("Jug", tint=(0.95, 0.97, 1.0), rough=0.15, ior=1.45)
M_TABLE, _ = mat("Table", (0.05, 0.05, 0.055), 0.35)
M_BACK, _ = mat("Backdrop", (0.012, 0.013, 0.016), 0.9)
M_LEDRED, B_LED = emat("LED", RED, 0.0)
M_GOLDR, _ = emat("GoldRing", GOLD, 6.0)
M_REDA, _ = emat("ArrowRed", RED, 4.0)
M_GRASSB, _ = mat("GrassBlade", (0.08, 0.22, 0.05), 0.7)
def no_shadow(o):
    try: o.visible_shadow = False
    except Exception: pass
    return o
def grow_shrink(o, t0, t1, d=0.35, s1=0.15, d2=1.2):
    """pop in at t0, shrink to s1 from t1 over d2."""
    windows(o, [(t0, DUR)]); bake_scale(o, lambda t: (lambda s: (s, s, s))(max(0.01, pop(t, t0, d) * (1 - (1 - s1) * ease((t - t1) / d2)))))
def drips(name, top, bottom, wins, n=4, speed=260.0, r=0.9):
    return beads(name, [top, bottom], n, r, M_WATER, wins, speed)
def pipe(name, pts, r, m_): return curve_obj(name, [tuple(p) for p in pts], r, m_)
def arc(cx, cz, R, a0, a1, n=10, y=0.0):
    return [(cx + R * math.cos(math.radians(a0 + (a1 - a0) * k / n)), y, cz + R * math.sin(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]

# =====================================================================================================
# (E) house exterior at x = 0: wall face at y = 60
# =====================================================================================================
EGROUND = box("EGround", -700, 700, -500, 400, -12, 0, M_GRASS)
box("EMulch", -520, 520, 0, 60, 0, 2.5, M_MULCH)
box("EFoundation", -520, 520, 60, 85, 0, 62, M_FOUND, bevel=0.5)
box("EWall", -520, 520, 60, 85, 62, 335, M_SIDING)
box("EFascia", -540, 540, 15, 85, 335, 350, M_TRIM, bevel=0.5)
box("ESoffit", -540, 540, 15, 85, 333, 336, M_TRIM)
for nm, b_ in (("EWinL", (-96, -88, 54, 61, 134, 286)), ("EWinR", (88, 96, 54, 61, 134, 286)), ("EWinT", (-96, 96, 54, 61, 280, 288)), ("EWinMid", (-96, 96, 55, 60, 206, 210))):
    box(nm, *b_, M_TRIM, bevel=0.4)
box("ESill", -104, 104, 46, 62, 128, 136, M_TRIM, bevel=0.6)
box("EGlass", -88, 88, 58, 59, 136, 280, M_WINGLASS)
box("EWinDark", -88, 88, 61, 62, 136, 280, mat("Interior", (0.02, 0.02, 0.025), 0.6)[0])
# primary drain stub near the foundation (x = 200) + backup line over the window (x = 0)
P_STUB = [(200, 64, 72), (200, 44, 72), (200, 41, 70), (200, 40, 66), (200, 40, 50)]
pipe("EStub", P_STUB, 1.7, M_PVC)
drips("EStubDrip", (200, 40, 48), (200, 40, 2), [(0.0, c("your2") - 0.1), (c("then2") - 0.1, c("but") - 0.1)], n=4, speed=300.0)
ring_burst("EStubSplash", (200, 40, 3), [0.6, 1.5, 2.4, 3.3, 4.2, c("drips2"), c("drips2") + 0.9], R0=1, R1=10, dur=0.5, m_=M_RING, axis="Z")
WET = cyl("EWetPatch", 14, 0.4, (200, 38, 2.7), mat("WetMulch", (0.05, 0.03, 0.02), 0.15)[0], seg=32); WET.scale = (1.3, 0.8, 1)
P_BACKUP = [(0, 64, 304), (0, 54, 304), (0, 51, 302), (0, 50, 298), (0, 50, 292)]
pipe("EBackupStub", P_BACKUP, 1.7, M_PVC2)
drips("EBackupDrip", (0, 50, 290), (0, 50, 137), [(c("drip2") - 0.2, c("a11") - 0.1)], n=4, speed=320.0)
ring_burst("EBackupWarn", (0, 49, 292), [c("one"), c("wrong") - 0.1], R0=2, R1=26, dur=0.6, m_=M_REDRING, axis="Y")
ring_burst("EBackupSplash", (0, 50, 137), [c("drips3") + 0.1 * k for k in range(0, 24, 6)], R0=1, R1=12, dur=0.5, m_=M_RING, axis="Z")
glow(B_PVC2, [(0, 0.0), (c("backup2") - 0.1, 0.0), (c("backup2") + 0.2, 3.0), (c("if"), 0.8)])
# condenser (generic outdoor unit) + its copper lines
box("ECondenser", 290, 380, -40, 50, 2, 84, M_UNIT, bevel=1.5)
cyl("ECondenserGrille", 38, 1.0, (335, 5, 84.5), M_GRILLE, seg=40)
pipe("ELineSet", [(300, 50, 40), (300, 64, 40), (300, 64, 120)], 1.2, M_COPPER)
TUFT = cone_at("TuftProto", (0, 0, 0), (0, 0, 1), 0.4, 6.0, M_GRASSB, seg=5)
fx.scatter(EGROUND, TUFT, density=0.008, scale_min=0.6, scale_max=1.4, seed=3)
SKY = box("ESky", -4000, 4000, 2500, 2510, -500, 3500, mat("SkyTmp", (0, 0, 0), 1.0)[0])
try:
    sm = bpy.data.materials.new("Sky"); sm.use_nodes = True; nt = sm.node_tree; N = nt.nodes; N.clear(); L = nt.links
    tc = N.new("ShaderNodeTexCoord"); sep = N.new("ShaderNodeSeparateXYZ"); ramp = N.new("ShaderNodeValToRGB"); em = N.new("ShaderNodeEmission"); out = N.new("ShaderNodeOutputMaterial")
    L.new(tc.outputs["Generated"], sep.inputs[0]); L.new(sep.outputs["Z"], ramp.inputs["Fac"])
    ramp.color_ramp.elements[0].position = 0.1; ramp.color_ramp.elements[0].color = (0.85, 0.9, 1.0, 1)
    ramp.color_ramp.elements[1].position = 0.6; ramp.color_ramp.elements[1].color = (0.25, 0.5, 0.9, 1)
    L.new(ramp.outputs["Color"], em.inputs["Color"]); em.inputs["Strength"].default_value = 1.0; L.new(em.outputs[0], out.inputs["Surface"])
    SKY.data.materials.clear(); SKY.data.materials.append(sm); no_shadow(SKY)
except Exception as e: print("[scene] sky skipped", e)

# =====================================================================================================
# (A) attic cutaway at x = 3000: ceiling at z = 0, room below, air handler on the attic floor
# =====================================================================================================
AX = 3000
box("ACeiling", AX - 320, AX + 320, -160, 160, -2, 0, M_DRYWALL)
for k in range(17): box(f"AJoist{k}", AX - 320 + 40 * k, AX - 316 + 40 * k, -160, 160, 0, 14, M_FRAME)
INS = box("AInsulation", AX - 320, AX + 320, -160, 160, 0, 12, M_INSUL)
box("APlatform", AX - 150, AX + 150, -90, 90, 14, 16, M_PLY)
for k in range(9): box(f"ARafter{k}", AX - 320 + 80 * k, AX - 314 + 80 * k, 120, 135, 14, 260, M_FRAME)
box("ARoofDeck", AX - 330, AX + 330, 136, 140, 14, 270, M_PLY)
box("AGable", AX + 290, AX + 300, -160, 160, 0, 260, M_PLY)
box("ARoomFloor", AX - 400, AX + 400, -300, 160, -264, -260, M_FRAME)
box("ARoomWall", AX - 400, AX + 400, 150, 160, -260, -2, M_DRYWALL)
# air handler: back + sides + top + bottom (front cut away)
for nm, b_ in (("ACabBack", (AX - 52, AX + 52, 38, 40, 22, 182)), ("ACabL", (AX - 52, AX - 50, -40, 40, 22, 182)), ("ACabR", (AX + 50, AX + 52, -40, 40, 22, 182)),
               ("ACabTop", (AX - 52, AX + 52, -40, 40, 180, 182)), ("ACabBot", (AX - 52, AX + 52, -40, 40, 22, 24))):
    box(nm, *b_, M_CAB)
box("ADuctTop", AX - 40, AX + 40, -30, 30, 182, 230, M_CAB)
# blower (spins while the AC runs)
BLW = empty("ABlower", (AX, 0, 52))
cyl("ABlowerHub", 6, 60, (0, 0, 0), M_BLOWER, parent=BLW, seg=20, axis="Y")
for k in range(10):
    a = 2 * math.pi * k / 10
    bl = box(f"ABlade{k}", -1, 1, -30, 30, 6, 22, M_BLOWER, parent=BLW); bl.rotation_euler = (0, a, 0)
RUN_OFF = c("off")
BLW.rotation_mode = "XYZ"; ang = 0.0; angs = []
for t in TS:
    w = 14.0 * (1 - ease((t - RUN_OFF) / 0.8)); ang += w / FPS; angs.append(ang)
bake(BLW, "rotation_euler", 1, angs)
# A-coil: two slanted fin slabs with copper tubes
COILS = []
for side, sx in (("L", -1), ("R", 1)):
    o = box(f"ACoil{side}", -3, 3, -35, 35, -36, 36, M_FIN); o.location = (AX + sx * 25, 0, 120); o.rotation_euler = (0, sx * -math.radians(33.7) * -1 if False else -sx * math.radians(33.7), 0)
    COILS.append(o)
    for k in range(7):
        u = -30 + 10 * k; px = AX + sx * 25 + (-sx) * u * math.sin(math.radians(33.7)) * -1; pz = 120 + u * math.cos(math.radians(33.7))
        cyl(f"ATube{side}{k}", 1.1, 72, (AX + sx * (25 - u * math.sin(math.radians(33.7))), 0, pz), M_COPPER, seg=10, axis="Y")
glow(B_FIN, [(0, 0.3), (c("colder") - 0.1, 0.3), (c("colder") + 0.4, 2.2), (c("humid"), 1.0), (c("off"), 1.0), (c("off") + 0.6, 0.0)])
# droplets condensing on the coil face (y = -36)
rnd = random.Random(5); DROPS = []
for k in range(46):
    side = 1 if k % 2 else -1; u = rnd.uniform(-32, 32)
    p = (AX + side * (25 - u * math.sin(math.radians(33.7))) - side * 3.5 * math.cos(math.radians(33.7)), -36 + rnd.uniform(-0.5, 0), 120 + u * math.cos(math.radians(33.7)) + rnd.uniform(-2, 2))
    o = sphere(f"ADrop{k}", rnd.uniform(0.8, 1.5), M_WATER, p, sub=1); grow_in(o, c("turns") + 0.06 * k * 0.5, 0.4); DROPS.append(o)
# humid air through the coil (cyan beads) while it runs
AIR_WINS = [(c("your2") - 0.1, c("keep") - 0.1), (c("inside") - 0.1, c("like") - 0.1), (c("it4") - 0.1, c("near") - 0.1), (c("water6") - 0.1, c("it6") - 0.2), (c("so2") - 0.1, c("off") + 0.3)]
for k, sx in enumerate((-1, 1, -1, 1)):
    beads(f"AHumid{k}", [(AX + sx * (8 + 6 * k), -20 + 8 * k, 70), (AX + sx * 34, -20 + 8 * k, 110), (AX + sx * 12, -20 + 8 * k, 160), (AX + sx * 6, -20 + 8 * k, 228)], 9, 1.5, M_HUMID, AIR_WINS, 90.0)
# coil pan + its water
for nm, b_ in (("APanBase", (AX - 50, AX + 50, -38, 38, 82, 84)), ("APanF", (AX - 50, AX + 50, -38, -36, 82, 91)), ("APanB", (AX - 50, AX + 50, 36, 38, 82, 91)),
               ("APanL", (AX - 50, AX - 48, -38, 38, 82, 91)), ("APanR", (AX + 48, AX + 50, -38, 38, 82, 91))):
    box(nm, *b_, M_CAB)
PANW = box("APanWater", AX - 48, AX + 48, -36, 36, 84, 85, M_POOL); set_origin(PANW, (AX, 0, 84))
T_BACK0, T_BACK1 = c("backs") - 0.1, c("fills") + 0.5
bake_scale(PANW, lambda t: (1, 1, 1 + 5.8 * ease((t - T_BACK0) / (T_BACK1 - T_BACK0)) * (1 - ease((t - c("a11")) / 2.0))))
drips("ACoilDrip", (AX - 25, -30, 92), (AX - 25, -30, 85), [(c("it4") - 0.1, c("near") - 0.1)], n=3, speed=60.0, r=1.0)
drips("ACoilDrip2", (AX + 25, -30, 92), (AX + 25, -30, 85), [(c("it4"), c("near") - 0.1)], n=3, speed=60.0, r=1.0)
# primary drain + U-trap through the gable
TRAP_PTS = [(AX + 50, 0, 86), (AX + 75, 0, 86), (AX + 75, 0, 64)] + arc(AX + 87, 64, 12, 180, 360, 10) + [(AX + 99, 0, 74), (AX + 120, 0, 74), (AX + 300, 0, 70)]
pipe("ADrain", TRAP_PTS, 1.7, M_PVC)
beads("ADrainFlow", TRAP_PTS[1:], 10, 0.9, M_WATER, [(c("then") - 0.1, c("near") - 0.1)], 70.0)
CLOGA = [sphere(f"AClog{k}", 1.4, M_SLIME, (AX + 87 + 9 * math.cos(math.radians(220 + 25 * k)), 0, 64 + 9 * math.sin(math.radians(220 + 25 * k))), sub=1) for k in range(5)]
for k, o in enumerate(CLOGA): grow_shrink(o, c("algae") + 0.2 * k, c("a11"))
# overflow -> attic floor -> ceiling stain -> drips into the room below (no backup system yet)
beads("AOverflow", [(AX + 30, -38, 91), (AX + 30, -44, 86), (AX + 30, -44, 17)], 10, 1.2, M_WATER, [(c("fills") + 0.2, c("so2"))], 140.0)
STAIN = cyl("AStain", 30, 0.4, (AX + 30, -44, -2.3), M_STAIN, seg=40); set_origin(STAIN, (AX + 30, -44, -2.3))
windows(STAIN, [(c("and4") - 0.1, c("so2"))]); bake_scale(STAIN, lambda t: (lambda s: (s, s, 1))(max(0.02, ease((t - c("and4") + 0.1) / 1.6))))
drips("ARoomDrip", (AX + 30, -44, -4), (AX + 30, -44, -259), [(c("pour") - 0.1, c("so2"))], n=5, speed=420.0, r=1.3)
CHUNKS = []
for k in range(6):
    o = box(f"ADrywallBit{k}", -2.5, 2.5, -2.0, 2.0, -0.6, 0.6, M_DRYWALL); o.location = (AX + 30 + rnd.uniform(-10, 10), -44 + rnd.uniform(-8, 8), -3.5); CHUNKS.append(o)
fx.rigid(CHUNKS, passive=[bpy.data.objects["ARoomFloor"]], mass=0.05, friction=0.6, bounce=0.3)
for o in CHUNKS:
    windows(o, [(c("pour") - 0.3, c("so2"))])
    try:
        o.rigid_body.kinematic = True; o.keyframe_insert("rigid_body.kinematic", frame=1); o.keyframe_insert("rigid_body.kinematic", frame=F(c("ceiling")))
        o.rigid_body.kinematic = False; o.keyframe_insert("rigid_body.kinematic", frame=F(c("ceiling")) + 1); linearize(o)
    except Exception as e: print("[fx] chunk kinematic key skipped", e)
PD = box("ADustEmitter", AX - 40, AX + 40, -30, 30, 60, 61, M_CAB); PD.hide_render = False
PM = fx.particles(PD, "dust", F(c("with")), F(c("water6")), count=500)
try:
    ps = PM.particle_system.settings; ps.particle_size = 0.5; ps.normal_factor = 20.0; ps.effector_weights.gravity = 0.0; ps.lifetime = 40
except Exception as e: print("[fx] dust tune skipped", e)
# the backup system (appears on "backup"): auxiliary pan, secondary line, float switch
T_BK = c("backup") - 0.1
for nm, b_ in (("AAuxBase", (AX - 70, AX + 70, -62, 62, 16, 17)), ("AAuxF", (AX - 70, AX + 70, -62, -60, 16, 22)), ("AAuxB", (AX - 70, AX + 70, 60, 62, 16, 22)),
               ("AAuxL", (AX - 70, AX - 68, -62, 62, 16, 22)), ("AAuxR", (AX + 68, AX + 70, -62, 62, 16, 22))):
    o = box(nm, *b_, M_CAB); grow_in(o, T_BK, 0.35)
SEC = pipe("ASecondary", [(AX + 70, -50, 19), (AX + 300, -50, 18)], 1.6, M_PVC2); windows(SEC, [(T_BK + 0.3, DUR)])
AUXW = box("AAuxWater", AX - 68, AX + 68, -60, 60, 17, 18, M_POOL); set_origin(AUXW, (AX, 0, 17))
windows(AUXW, [(c("pan3") - 0.1, c("heres"))]); bake_scale(AUXW, lambda t: (1, 1, 1 + 2.5 * ease((t - c("pan3")) / 2.5)))
FSW = box("AFloatBody", AX + 54, AX + 64, -58, -50, 22, 34, M_TRIM, bevel=0.4); grow_in(FSW, c("float") - 0.15, 0.3)
FLT = cyl("AFloat", 2.2, 2.0, (AX + 59, -54, 18.5), M_TRIM, seg=16); set_origin(FLT, (AX + 59, -54, 18.5)); windows(FLT, [(c("float") - 0.15, DUR)])
bake_loc(FLT, lambda t: Vector((AX + 59, -54, 18.5)) + Vector((0, 0, 3.0 * ease((t - c("switch")) / 0.8))))
LED = sphere("AFloatLED", 0.9, M_LEDRED, (AX + 59, -58.3, 31), sub=1); windows(LED, [(c("float") - 0.15, DUR)])
glow(B_LED, [(0, 0.0), (c("shuts") - 0.05, 0.0), (c("shuts") + 0.1, 8.0)])
ring_burst("ABackupRing", (AX, -63, 19), [c("backup")], R0=6, R1=90, dur=0.7, m_=M_GOLDR)
ring_burst("AOffRing", (AX + 59, -59, 31), [c("off") - 0.05], R0=2, R1=30, dur=0.6, m_=M_REDRING)

# =====================================================================================================
# (T) big clear U-trap macro at x = 6000
# =====================================================================================================
TX = 6000
box("TBack", TX - 900, TX + 900, 300, 305, -300, 600, M_BACK)
box("TTable", TX - 300, TX + 300, -150, 150, -32, -28, M_TABLE)
U = [(TX - 100, 0, 110), (TX - 100, 0, 30)] + arc(TX - 75, 30, 25, 180, 360, 14)[1:] + [(TX - 50, 0, 72), (TX - 40, 0, 74)] + [(TX + 140, 0, 70)]
UW = [(TX - 100, 0, 70), (TX - 100, 0, 30)] + arc(TX - 75, 30, 25, 180, 360, 14)[1:] + [(TX - 50, 0, 70)]
TUBE = pipe("TTube", U, 7.0, M_TUBE)
pipe("TWaterSeal", UW, 5.6, M_POOL)
box("TCleanoutCap", TX - 108, TX - 92, -8, 8, 110, 116, M_TRIM, bevel=0.6)
T_FLOW = [(c("near") - 0.1, c("fan")), (c("but") - 0.1, c("clogs"))]
beads("TFlow", [(TX - 100, 0, 108), (TX - 100, 0, 72)] + UW[1:] + [(TX - 40, 0, 72), (TX + 140, 0, 69)], 16, 1.6, M_WATER, T_FLOW, 55.0)
SUCK = harrow("TSuck", (TX - 100, -2, 76), (0, 0, 1), 34, 1.6, M_REDA); windows(SUCK, [(c("fan") - 0.05, c("then2") - 0.1)])
bake_loc(SUCK, lambda t: Vector((TX - 100, -2, 76)) + Vector((0, 0, 4 * math.sin(10 * t))))
ring_burst("TSealRing", (TX - 100, -9, 70), [c("cant"), c("suck") + 0.2], R0=3, R1=30, dur=0.55, m_=M_REDRING)
ALGAE = []
for k in range(24):
    p = path_pt([Vector(q) for q in UW[1:] + [(TX - 40, 0, 72), (TX + 120, 0, 70)]], k / 23)
    o = sphere(f"TAlgae{k}", rnd.uniform(3.2, 5.0), M_SLIME, (p.x, p.y + rnd.uniform(-2, 2), p.z - 2.0), sub=2); o.scale = (1.3, 1, 0.9)
    grow_shrink(o, c("algae") - 0.2 + 0.08 * k, c("vinegar") + 0.3); ALGAE.append(o)
for k in range(30):
    p = path_pt([Vector(q) for q in UW[1:] + [(TX + 100, 0, 70)]], rnd.random())
    o = sphere(f"TDust{k}", rnd.uniform(0.5, 1.0), M_DUSTSPECK, (p.x + rnd.uniform(-3, 3), rnd.uniform(-3, 3), p.z + rnd.uniform(-3, 2)), sub=1)
    grow_shrink(o, c("dust") + 0.03 * k, c("vinegar") + 0.3)
BACKUPCOL = cyl("TBackupColumn", 5.6, 30, (TX - 100, 0, 85), M_POOL, seg=24); set_origin(BACKUPCOL, (TX - 100, 0, 70))
windows(BACKUPCOL, [(c("clogs"), c("cleanout") + 1.0)]); bake_scale(BACKUPCOL, lambda t: (1, 1, max(0.02, ease((t - c("clogs")) / 1.2) * (1 - ease((t - c("clear")) / 1.0)))))
beads("TVinegar", [(TX - 100, 0, 125), (TX - 100, 0, 60)] + UW[2:], 14, 1.3, M_VINEGAR, [(c("vinegar") - 0.1, c("follow") - 0.3)], 60.0)

# =====================================================================================================
# (S) studio at x = 8000: sweating soda can + gallon jugs
# =====================================================================================================
SX = 8000
box("SBack", SX - 600, SX + 600, 200, 205, -200, 400, M_BACK)
box("STable", SX - 200, SX + 200, -100, 100, -3, 0, M_TABLE)
cyl("SCan", 3.3, 12, (SX, 0, 6), M_CAN, seg=48)
cyl("SCanTop", 2.9, 0.6, (SX, 0, 12.2), M_CANTOP, seg=48)
for k in range(70):
    a = math.radians(rnd.uniform(200, 340)); z = rnd.uniform(1, 11.5)
    o = sphere(f"SBead{k}", rnd.uniform(0.18, 0.4), M_WATER, (SX + 3.35 * math.cos(a), 3.35 * math.sin(a), z), sub=1)
    grow_in(o, c("like") + 0.025 * k, 0.4)
JUGS = []
for k in range(3):
    x = SX + 30 + 20 * k
    cyl(f"SJug{k}", 8, 26, (x, 0, 13), M_JUG, seg=36); cyl(f"SJugCap{k}", 2.2, 3, (x, 0, 27.5), M_TRIM, seg=20)
    w = cyl(f"SJugWater{k}", 7.4, 24, (x, 0, 12.5), M_POOL, seg=36); set_origin(w, (x, 0, 0.5))
    t0 = c("several") - 0.3 + 0.35 * k
    windows(w, [(t0, DUR)]); bake_scale(w, lambda t, t0=t0: (1, 1, max(0.02, ease((t - t0) / 1.1)))); JUGS.append(w)

# =====================================================================================================
# world + lights
# =====================================================================================================
fx.hdri("forest", strength=0.6, show_background=False)
sun_d = bpy.data.lights.new("Sun", "SUN"); sun_d.energy = 3.5; sun_d.color = (1.0, 0.93, 0.82); sun_d.angle = math.radians(2)
sun = bpy.data.objects.new("Sun", sun_d); scene.collection.objects.link(sun); sun.rotation_euler = (math.radians(50), math.radians(15), math.radians(-25))
area("AKey", (AX - 250, -380, 260), 260, 1.4e5, (1.0, 0.9, 0.75), (AX, 0, 90))
area("AFill", (AX + 280, -300, 120), 200, 5.0e4, (0.75, 0.85, 1.0), (AX, 0, 90))
area("ARoomKey", (AX - 200, -280, -120), 220, 8.0e4, (1.0, 0.95, 0.88), (AX + 30, -44, -60))
for nm, cx, cz in (("T", TX, 60), ("S", SX, 8)):
    area(nm + "Key", (cx - 220, -300, 200), 220, 1.2e5, (1.0, 0.95, 0.88), (cx, 0, cz))
    area(nm + "Fill", (cx + 260, -260, 60), 200, 4.0e4, (0.75, 0.85, 1.0), (cx, 0, cz))
    area(nm + "Rim", (cx + 40, 200, 220), 150, 4.0e4, (1.0, 0.85, 0.65), (cx, 0, cz))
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
    (0.0, (150, -150, 75), (200, 40, 45), 34),                                             # hook: the dripping white pipe
    (c("breathe"), (185, -85, 55), (200, 40, 42), 40),
    (c("your2") - 0.1, (AX - 330, -470, 160), (AX + 20, 0, 100), 26, "cut"),               # the attic unit wrings water out
    (c("keep") - 0.1, (-90, -330, 260), (0, 50, 270), 32, "cut"),                           # open loop: the pipe over the window
    (c("inside") - 0.1, (AX - 60, -230, 140), (AX, 0, 120), 34, "cut"),                     # coil below the dew point
    (c("humid") - 0.1, (AX - 30, -150, 128), (AX - 10, -30, 122), 42),
    (c("like") - 0.1, (SX - 14, -55, 12), (SX, 0, 6), 50, "cut"),                           # sweating soda can
    (c("on2") - 0.1, (SX + 50, -170, 40), (SX + 50, 0, 14), 34, "cut"),                     # gallons
    (c("it4") - 0.1, (AX - 30, -170, 100), (AX, 0, 88), 38, "cut"),                         # into the pan
    (c("then") - 0.1, (AX + 40, -190, 95), (AX + 80, 0, 75), 34),
    (c("near") - 0.1, (TX - 60, -330, 90), (TX - 40, 0, 60), 32, "cut"),                    # the trap macro
    (c("fan") - 0.1, (TX - 110, -230, 90), (TX - 90, 0, 75), 36),
    (c("then2") - 0.1, (250, -190, 70), (200, 40, 40), 36, "cut"),                          # out through the wall
    (c("but") - 0.1, (TX - 40, -300, 70), (TX - 40, 0, 45), 34, "cut"),                     # algae + dust clog
    (c("clogs") - 0.2, (TX - 90, -260, 80), (TX - 80, 0, 60), 36),
    (c("water6") - 0.1, (AX - 120, -300, 120), (AX + 10, 0, 80), 30, "cut"),                # pan backs up and overflows
    (c("it6") - 0.2, (AX - 70, -170, -210), (AX + 30, -44, -2), 24, "cut"),               # below: stain + drips through the ceiling
    (c("so2") - 0.1, (AX - 240, -420, 100), (AX + 30, 0, 32), 28, "cut"),                   # the backup system
    (c("float") - 0.1, (AX + 20, -200, 55), (AX + 59, -55, 26), 36),
    (c("heres") - 0.1, (-120, -420, 230), (0, 50, 235), 30, "cut"),                          # the warning drip over the window
    (c("if") - 0.1, (-70, -340, 215), (0, 50, 225), 32),
    (c("a11") - 0.1, (TX - 150, -300, 110), (TX - 70, 0, 70), 32, "cut"),                   # vinegar clears it
    (W_CTA, (-320, -650, 210), (40, 60, 170), 26, "cut"),                                   # CTA: the house wall
    (DUR, (-480, -900, 260), (40, 60, 170), 24),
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
else: fx.bake_rigid(max(1, F(c("ceiling")) - 3), min(FRAMES, F(c("so2")) + 2))
print("[fx] fluid not used: the condensate is drops, a thin pan layer and a trap seal; a Mantaflow liquid would not read at this scale")

# ---------- export cues (hero_from_scene.py stops here) ----------
# ================= export =================
AP = {"e_stub": (200, 40, 50), "e_backup": (0, 50, 296), "e_window": (90, 58, 240), "e_unit": (335, -40, 84),
      "a_unit": (AX + 52, -40, 150), "a_coil": (AX - 30, -37, 130), "a_drops": (AX + 22, -37, 110), "a_pan": (AX + 40, -38, 88), "a_trap": (AX + 87, -2, 52),
      "a_stain": (AX + 30, -44, -3), "a_aux": (AX - 40, -62, 22), "a_sec": (AX + 120, -50, 19), "a_float": (AX + 64, -58, 30),
      "t_seal": (TX - 100, -8, 60), "t_algae": (TX - 75, -8, 6), "t_cleanout": (TX - 100, -8, 113),
      "s_can": (SX + 3.4, -1, 10), "s_jug": (SX + 70, -8, 26)}
anchors = {k: [] for k in AP}
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr)
    for k, p_ in AP.items():
        p = world_to_camera_view(scene, cam, Vector(p_))
        anchors[k].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4], "warn": [round(c("one"), 3), round(c("wrong") - 0.1, 3)], "coil_cold": round(c("colder"), 3),
          "condense": round(c("turns"), 3), "can": round(c("like"), 3), "jugs": round(c("several") - 0.3, 3), "pan_drip": round(c("it4"), 3), "trap": round(c("ushaped"), 3),
          "suck": round(c("fan") - 0.05, 3), "algae": round(c("algae"), 3), "clog": round(c("clogs"), 3), "backup_rise": [round(T_BACK0, 3), round(T_BACK1, 3)],
          "overflow": round(c("fills") + 0.2, 3), "stain": round(c("and4"), 3), "pour": round(c("pour"), 3), "ceiling": round(c("ceiling"), 3),
          "backup_sys": round(c("backup"), 3), "float": round(c("switch"), 3), "off": round(c("off"), 3), "backup_drip": round(c("drip2") - 0.2, 3),
          "vinegar": round(c("vinegar") - 0.1, 3), "clear": round(c("clear"), 3), "cta": round(W_CTA, 3)}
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
