# Why Roman concrete outlasts ours (3d-125): "Roman concrete heals its own cracks."
# Sets (1 unit = 1 cm): (H) Roman harbor pier at x = 0 standing in the sea, cut open at the front (y = -150) with the sea section;
#   (M) modern reinforced seawall at x = 1500 (rebar grid inside, rust swells, cracks, spalls); (B) hero block of Roman concrete at x = 3000
#   (cut face: grey ash matrix, tuff aggregate, white lime clasts; crack runs into a clast, water dissolves it, calcite crystals seal the gap);
#   (K) hot-mix trough at x = 4500 (lime + water + volcanic ash, volcano silhouette behind; quicklime heats, steam); (L) lab test at x = 6000
#   (two cracked cylinders with water running through: with quicklime it seals, without it keeps leaking).
# Crack widths, crystal sizes and swelling are exaggerated (not to scale). Generic, no people, no brands, no numerals in 3D.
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
random.seed(125)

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
M_ROMAN = pbr("rough_concrete", 0.8, 0.5, "RomanPier", bright=0.85)                   # weathered Roman marine concrete (tuff-rich conglomerate look)
M_RBLOCK = pbr("rough_concrete", 2.0, 0.3, "RomanBlock", bright=0.9)    # hero block + lab cylinders
M_MODERN = pbr("concrete_wall_008", 0.7, 0.45, "ModernConcrete")
M_SAND = pbr("gravelly_sand", 2.5, 0.2, "Seabed", bright=1.3)
M_WOOD = pbr("rough_wood", 1.5, 0.35, "TroughWood")
M_MIX = pbr("sandstone_cracks", 2.0, 0.3, "AshMortar", bright=0.8)
B_MIX = bsdf_of(M_MIX); B_MIX.inputs["Emission Color"].default_value = (1.0, 0.42, 0.12, 1); B_MIX.inputs["Emission Strength"].default_value = 0.0
M_SEA, B_SEA = glass("Sea", tint=(0.55, 0.82, 0.86), rough=0.04, ior=1.33)
M_TUFF, _ = mat("Tuff", (0.33, 0.17, 0.11), 0.85)
M_PUMICE, _ = mat("Pumice", (0.52, 0.5, 0.45), 0.9)
M_CLAST, B_CLAST = mat("LimeClast", (0.93, 0.92, 0.88), 0.6, emit_rgb=GOLD)
M_LIME, _ = mat("LimeChunk", (0.95, 0.95, 0.92), 0.7)
M_ASH, _ = mat("Ash", (0.28, 0.25, 0.24), 0.95)
M_CALC, B_CALC = mat("Calcite", (0.97, 0.97, 1.0), 0.15, emit_rgb=(0.85, 0.95, 1.0)); B_CALC.inputs["Emission Strength"].default_value = 1.6
M_PLATE, B_PLATE = mat("SeaCrystal", (0.7, 0.95, 1.0), 0.2, emit_rgb=CYAN); B_PLATE.inputs["Emission Strength"].default_value = 3.0
M_CRACK, _ = mat("CrackDark", (0.015, 0.013, 0.012), 0.9)
M_REDC, B_REDC = emat("CrackRed", RED, 3.0)
M_WATER, B_WATER = mat("WaterBead", (0.45, 0.75, 1.0), 0.05, emit_rgb=BLUE); B_WATER.inputs["Emission Strength"].default_value = 2.0
M_CAWATER, B_CAWATER = emat("CalciumWater", CYAN, 3.0)
M_STEEL, B_STEEL = mat("Rebar", (0.42, 0.43, 0.45), 0.35, metallic=1.0, emit_rgb=ORANGE)
M_GREENR, _ = emat("GreenRing", GREEN, 6.0)
M_GOLDR, _ = emat("GoldRing", GOLD, 6.0)
M_ORANGER, _ = emat("RustRing", ORANGE, 5.0)
M_BACK, _ = mat("Backdrop", (0.012, 0.013, 0.016), 0.9)
M_PLATE_LAB, _ = mat("LabPlate", (0.07, 0.075, 0.08), 0.3, metallic=0.3)
M_DISH, B_DISH = glass("Dish", tint=(0.9, 0.95, 1.0), rough=0.1)
M_VOLC, B_VOLC = mat("Volcano", (0.05, 0.045, 0.045), 0.9, emit_rgb=(1.0, 0.3, 0.08))

def rock(name, r, m_, loc, sq=(1, 1, 1), seed=0, sub=1):
    """Irregular stone: icosphere with jittered verts, squashed by sq."""
    rnd = random.Random(seed); bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    for v in bm.verts: v.co = Vector((v.co.x * sq[0], v.co.y * sq[1], v.co.z * sq[2])) * rnd.uniform(0.8, 1.15)
    o = mesh_obj(name, bm, m_); o.location = loc; o.rotation_euler = (rnd.uniform(0, 3), rnd.uniform(0, 3), rnd.uniform(0, 3))
    return o
def crystal_line(name, pts, n, t0, t1, size, face_y_dir=-1, seed=0, m_=None):
    """n small calcite crystals along polyline pts, each grows (pop) in a stagger from t0 to t1."""
    rnd = random.Random(seed); P = [Vector(p) for p in pts]; out = []
    for k in range(n):
        q = path_pt(P, (k + rnd.uniform(0.1, 0.9)) / n)
        d = Vector((rnd.uniform(-0.6, 0.6), face_y_dir * rnd.uniform(0.3, 1.0), rnd.uniform(-0.6, 0.6)))
        o = cone_at(f"{name}{k}", (0, 0, 0), d, size * rnd.uniform(0.35, 0.6), size * rnd.uniform(1.2, 2.2), m_ or M_CALC, seg=6)
        o.location = q; tk = t0 + (t1 - t0) * k / max(1, n - 1) + rnd.uniform(-0.1, 0.1)
        grow_in(o, max(0.0, tk), 0.35); out.append(o)
    return out
def backdrop(name, cx, y=320, w=1800, h=1200, z0=-300):
    o = box(name, cx - w / 2, cx + w / 2, y, y + 5, z0, z0 + h, M_BACK)
    try: o.visible_shadow = False
    except Exception: pass
    return o

# =====================================================================================================
# (H) Roman harbor pier in the sea at x = 0 (sea section cut at y = -150)
# =====================================================================================================
SEA = box("HSea", -3000, 2400, -150, 3000, -400, 0, M_SEA)
try: SEA.visible_shadow = False
except Exception: pass
SEABED = box("HSeabed", -3000, 2400, -150, 3000, -470, -400, M_SAND)
PIER = box("HPier", -150, 150, -150.6, 150, -400, 120, M_ROMAN, bevel=2.0)
box("HPier2", 520, 760, 650, 900, -400, 95, M_ROMAN, bevel=2.0)                    # a second pier and a breakwater for context
box("HBreak", -1400, -500, 1100, 1300, -400, 70, M_ROMAN, bevel=2.0)
# aggregate + lime clasts on the pier's cut face (y = -150.6), below and above the waterline
rnd = random.Random(7)
for k in range(70):
    x, z = rnd.uniform(-140, 140), rnd.uniform(-390, 110)
    if rnd.random() < 0.75: rock(f"HAgg{k}", rnd.uniform(4, 10), M_TUFF if rnd.random() < 0.6 else M_PUMICE, (x, -150.6, z), (1, 0.35, 0.8), seed=k)
    else: sphere(f"HClast{k}", rnd.uniform(1.5, 3.2), M_CLAST, (x, -150.4, z), sub=1)
SEAROCK = rock("HSeaRockProto", 6, M_TUFF, (0, 0, -2000), (1, 1, 0.6), seed=3)
SEABED_TOP = box("HSeabedTop", -1200, 1200, -150, 1500, -401, -400, M_SAND)
fx.scatter(SEABED_TOP, SEAROCK, density=0.0006, scale_min=0.5, scale_max=2.2, seed=11)
# waves: animated bump on the sea surface
try:
    nt = M_SEA.node_tree; N = nt.nodes; L = nt.links
    tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); nz = N.new("ShaderNodeTexNoise"); bp = N.new("ShaderNodeBump")
    nz.inputs["Scale"].default_value = 0.012; nz.inputs["Detail"].default_value = 6.0; bp.inputs["Strength"].default_value = 0.35
    L.new(tc.outputs["Object"], mp.inputs["Vector"]); L.new(mp.outputs["Vector"], nz.inputs["Vector"]); L.new(nz.outputs["Fac"], bp.inputs["Height"])
    L.new(bp.outputs["Normal"], B_SEA.inputs["Normal"])
    mp.inputs["Location"].default_value[0] = 0.0; mp.inputs["Location"].keyframe_insert("default_value", index=0, frame=1)
    mp.inputs["Location"].default_value[0] = 0.25 * DUR; mp.inputs["Location"].keyframe_insert("default_value", index=0, frame=FRAMES)
except Exception as e: print("[scene] waves skipped", e)
# deep-water colour: absorption volume in both sea boxes (light only travels a few metres)
try:
    nt = M_SEA.node_tree; va = nt.nodes.new("ShaderNodeVolumeAbsorption"); va.inputs["Color"].default_value = (0.25, 0.62, 0.66, 1); va.inputs["Density"].default_value = 0.002
    nt.links.new(va.outputs[0], next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL").inputs["Volume"])
except Exception as e: print("[scene] sea volume skipped", e)
# underwater tint plate in front of the pier's cut face (reads as looking through sea water)
M_UWT, B_UWT = mat("UnderwaterTint", (0.06, 0.32, 0.4), 0.2, emit_rgb=(0.1, 0.45, 0.55)); B_UWT.inputs["Alpha"].default_value = 0.17; B_UWT.inputs["Emission Strength"].default_value = 0.15
UWT = box("HUnderwaterTint", -420, 420, -160, -159.6, -400, -1, M_UWT)
try: UWT.visible_shadow = False
except Exception: pass
# sky card behind the harbor + seawall (emission gradient: warm horizon -> blue), no shadows
SKY = box("HSky", -9000, 9000, 3000, 3010, -500, 4000, mat("SkyTmp", (0, 0, 0), 1.0)[0])
try:
    sm = bpy.data.materials.new("Sky"); sm.use_nodes = True; nt = sm.node_tree; N = nt.nodes; N.clear(); L = nt.links
    tc = N.new("ShaderNodeTexCoord"); sep = N.new("ShaderNodeSeparateXYZ"); ramp = N.new("ShaderNodeValToRGB"); em = N.new("ShaderNodeEmission"); out = N.new("ShaderNodeOutputMaterial")
    L.new(tc.outputs["Generated"], sep.inputs[0]); L.new(sep.outputs["Z"], ramp.inputs["Fac"])
    ramp.color_ramp.elements[0].position = 0.1; ramp.color_ramp.elements[0].color = (1.0, 0.62, 0.36, 1)
    ramp.color_ramp.elements[1].position = 0.45; ramp.color_ramp.elements[1].color = (0.16, 0.34, 0.68, 1)
    L.new(ramp.outputs["Color"], em.inputs["Color"]); em.inputs["Strength"].default_value = 1.1; L.new(em.outputs[0], out.inputs["Surface"])
    SKY.data.materials.clear(); SKY.data.materials.append(sm); SKY.visible_shadow = False
except Exception as e: print("[scene] sky skipped", e)

# seawater soaking into the pier face (52-60 s) + platy crystals growing in the pores
T_SOAK0, T_SOAK1 = c("seawater2") - 0.1, c("modern3") - 0.2
rnd = random.Random(21)
for k in range(22):
    x, z = rnd.uniform(-120, 120), rnd.uniform(-330, -60)
    beads(f"HSoak{k}", [(x + rnd.uniform(-10, 10), -185, z + rnd.uniform(-10, 10)), (x, -151.5, z)], 1, 1.4, M_WATER, [(T_SOAK0 + 0.03 * k, c("new") + 0.4)], 22.0, once=True)
PLATES = []
for k in range(46):
    x, z = rnd.uniform(-125, 125), rnd.uniform(-340, -50)
    o = box(f"HPlate{k}", -4.5, 4.5, -0.9, 0.9, -0.4, 0.4, M_PLATE); o.location = (x, -151.4, z); o.rotation_euler = (0, rnd.uniform(0, 3.14), 0)
    tk = c("crystals2") + (c("together") - c("crystals2")) * k / 45; grow_in(o, tk, 0.3); PLATES.append(o)
glow(B_PLATE, [(0, 3.0), (c("lock") - 0.05, 3.0), (c("lock") + 0.25, 8.0), (c("together") + 0.6, 3.5)])
ring_burst("HLockRing", (0, -152, -200), [c("lock")], R0=10, R1=150, dur=0.7, m_=M_GOLDR)
ring_burst("HStandRing", (0, -152, 120), [c("roman3") + 0.1], R0=10, R1=200, dur=0.8, m_=M_GOLDR, axis="Z")

# =====================================================================================================
# (M) modern reinforced seawall at x = 1500 (own sea box)
# =====================================================================================================
MX = -6000
MSEA = box("MSea", MX - 650, MX + 650, -100, 500, -400, 0, M_SEA)
try: MSEA.visible_shadow = False
except Exception: pass
box("MSeabed", MX - 650, MX + 650, -100, 500, -470, -400, M_SAND)
MBODY = box("MWallBody", MX - 150, MX + 150, -80, 80, -400, 150, M_MODERN, bevel=1.0)
# rebar grid just behind the cover (cover = 20 cm in front of the body)
BARS_V, BARS_H = [], []
for k in range(11):
    x = MX - 130 + 26 * k
    o = cyl(f"MBarV{k}", 1.6, 530, (x, -88, -125), M_STEEL, seg=10); set_origin(o, (x, -88, -125)); BARS_V.append(o)
for k in range(20):
    z = -380 + 26 * k
    o = cyl(f"MBarH{k}", 1.6, 290, (MX, -91.4, z), M_STEEL, seg=10, axis="X"); set_origin(o, (MX, -91.4, z)); BARS_H.append(o)
T_STEEL, T_RUST, T_SWELL0, T_SWELL1, T_SPLIT = c("steel") - 0.3, c("rusts"), c("rust"), c("steel3") + 0.3, c("splits")
SW = lambda t: 1.0 + 0.9 * ease((t - T_SWELL0) / (T_SWELL1 - T_SWELL0))
for o in BARS_V: bake_scale(o, lambda t: (SW(t), SW(t), 1))
for o in BARS_H: bake_scale(o, lambda t: (1, SW(t), SW(t)))
color_keys(B_STEEL, [(0, (0.42, 0.43, 0.45)), (T_RUST - 0.2, (0.42, 0.43, 0.45)), (T_RUST + 0.6, (0.42, 0.16, 0.06))])
B_STEEL.inputs["Metallic"].default_value = 1.0; B_STEEL.inputs["Metallic"].keyframe_insert("default_value", frame=F(T_RUST - 0.2))
B_STEEL.inputs["Metallic"].default_value = 0.2; B_STEEL.inputs["Metallic"].keyframe_insert("default_value", frame=F(T_RUST + 0.6))
glow(B_STEEL, [(0, 0.0), (T_STEEL, 0.0), (T_STEEL + 0.25, 1.8), (T_STEEL + 1.0, 0.0), (T_RUST, 0.0), (T_RUST + 0.4, 0.8), (T_SPLIT + 1.0, 0.3)])
# cover concrete: left half is the cutaway (hidden from the reveal on), right half is a grid of chunks that splits off at "splits"
COVER_FULL = box("MCoverFull", MX - 150, MX + 150, -100.6, -80, -400, 150, M_MODERN, bevel=1.0)
windows(COVER_FULL, [(0, T_STEEL)])
CRL = box("MCoverRightLow", MX, MX + 150, -100.6, -80, -400, -60, M_MODERN, bevel=1.0)
windows(CRL, [(T_STEEL, DUR)])
CHUNKS = []
rnd = random.Random(31)
for i in range(3):
    for j in range(5):
        x0, z0 = MX + 50 * i, -60 + 42 * j
        o = box(f"MChunk{i}{j}", x0 + 0.05, x0 + 49.95, -100.6, -80, z0 + 0.05, z0 + 41.95, M_MODERN, bevel=0.3); set_origin(o)
        p0 = o.location.copy(); tk = T_SPLIT + 0.06 * (i * 5 + j) % 0.6 + rnd.uniform(0, 0.15)
        dv = Vector((rnd.uniform(-8, 8), -rnd.uniform(25, 55), rnd.uniform(-5, 10)))
        bake_loc(o, lambda t, p0=p0, tk=tk, dv=dv: p0 + dv * ease((t - tk) / 0.5) + Vector((0, 0, -120 * clamp01((t - tk - 0.3) / 1.2) ** 2)))
        rx = rnd.uniform(-0.8, 0.8)
        o.rotation_mode = "XYZ"; bake(o, "rotation_euler", 0, [rx * ease((t - tk) / 0.8) for t in TS])
        windows(o, [(T_STEEL, c("roman3"))]); CHUNKS.append(o)
# red cracks spreading from the swollen bars across the right cover just before it splits
for k in range(6):
    z = -40 + 38 * k
    crack(f"MSplitCrack{k}", jag((MX + 4, -101, z), (MX + 146, -101, z + rnd.uniform(-8, 8)), 9, 4, (0, 0, 1), 60 + k), 0.7, M_REDC, T_SPLIT - 0.45 + 0.04 * k, 0.4)
# water reaching the steel (63-65 s): beads travel through the cover crack zone to the bars
for k in range(10):
    z = rnd.uniform(-30, 120); x = MX - rnd.uniform(20, 130)
    beads(f"MWater{k}", [(x, -140, z + 20), (x, -101, z), (x, -90, z - 2)], 1, 1.3, M_WATER, [(c("water5") - 0.15 + 0.05 * k, T_RUST + 0.4)], 45.0, once=True)
for k, x in enumerate([MX - 78, MX - 26, MX + 26]):
    ring_burst(f"MRustRing{k}", (x, -96, 40 + 30 * k), [T_SWELL0 + 0.15 * k], R0=2, R1=30, dur=0.6, m_=M_ORANGER)
# the "crumble" beat (8.3-11.6 s): cracks on the intact wall + 8 spalled pieces fall into the sea (rigid body)
for k in range(4):
    z = 40 + 25 * k
    oc = crack(f"MOldCrack{k}", jag((MX - 140 + 30 * k, -101, 150), (MX - 120 + 50 * k, -101, z - 60), 7, 6, (1, 0, 0), 80 + k), 0.6, M_REDC, c("crumble") - 0.5 + 0.12 * k, 0.5)
    windows(oc, [(c("crumble") - 0.5 + 0.12 * k, c("stick"))])
SPALLS = []
for k in range(8):
    o = rock(f"MSpall{k}", rnd.uniform(4, 7), M_MODERN, (MX - 130 + 34 * k, -104, 140 - rnd.uniform(0, 30)), (1, 0.5, 0.8), seed=90 + k)
    SPALLS.append(o)
fx.rigid(SPALLS, passive=[MBODY], mass=0.4, friction=0.6, bounce=0.1)
for o in SPALLS:
    windows(o, [(0, c("stick"))])
    try:
        o.rigid_body.kinematic = True; o.keyframe_insert("rigid_body.kinematic", frame=1); o.keyframe_insert("rigid_body.kinematic", frame=F(c("crumble")))
        o.rigid_body.kinematic = False; o.keyframe_insert("rigid_body.kinematic", frame=F(c("crumble")) + 1); linearize(o)
    except Exception as e: print("[fx] spall kinematic key skipped", e)
ring_burst("MScanRing", (MX, -102, 40), [c("thing") - 0.1, c("hides") - 0.1], R0=10, R1=170, dur=0.8, m_=M_RING)

# =====================================================================================================
# (B) hero block of Roman concrete at x = 3000: cut face y = -40
# =====================================================================================================
BX = 3000
backdrop("BBack", BX, y=500)
box("BPlinth", BX - 140, BX + 140, -70, 70, -82, -60, M_PLATE_LAB, bevel=1.0)
BLOCK = box("BBlock", BX - 100, BX + 100, -40, 40, -60, 60, M_RBLOCK, bevel=1.2)
rnd = random.Random(41)
B_CLASTS = []
for k in range(55):
    x, z = rnd.uniform(-95, 95), rnd.uniform(-55, 55)
    if abs(x - 20) < 9 and abs(z - 5) < 9: continue                  # keep the main clast clear
    if rnd.random() < 0.7: rock(f"BAgg{k}", rnd.uniform(2.5, 6.5), M_TUFF if rnd.random() < 0.55 else M_PUMICE, (BX + x, -40.2, z), (1, 0.3, 0.8), seed=200 + k)
    else: B_CLASTS.append(sphere(f"BClast{k}", rnd.uniform(1.0, 2.4), M_CLAST, (BX + x, -40.1, z), sub=1))
CL0 = sphere("BClastMain", 5.0, M_CLAST, (BX + 20, -40.0, 5), sub=2); CL0.scale = (1, 0.45, 0.85)
glow(B_CLAST, [(0, 0.0), (c("white") - 0.1, 0.0), (c("lumps") + 0.1, 2.5), (c("secret") + 0.4, 0.6), (c("lumps2") - 0.1, 0.6), (c("lumps2") + 0.2, 2.0), (c("years2"), 0.3), (c("lump") - 0.1, 0.3), (c("lump") + 0.2, 2.5), (c("dissolves"), 0.5)])
# hook crack (left, already healing in the first 3 s)
HC = jag((BX - 45, -40.5, 60), (BX - 52, -40.5, -20), 14, 2.4, (1, 0, 0), 5)
crack("BHookCrackDark", HC, 0.7, M_CRACK, 0.0, 0.01)
HCR = crack("BHookCrackRed", HC, 0.75, M_REDC, 0.0, 0.01)
windows(HCR, [(0, c("cracks") + 0.4)])
crystal_line("BHookXtal", HC, 34, c("heals") - 0.5, c("cracks") + 0.2, 2.2, seed=6)
ring_burst("BHookRing", (BX - 48, -41, 20), [c("cracks") + 0.3], R0=4, R1=60, dur=0.6, m_=M_GOLDR)
# main crack (33.8-45.3 s): runs down from the top into the main clast
MC = jag((BX + 30, -40.5, 60), (BX + 20, -40.5, 6), 9, 2.5, (1, 0, 0), 9) + jag((BX + 20, -40.5, 4), (BX + 12, -40.5, -40), 7, 2.5, (1, 0, 0), 10)[1:]
T_CR0, T_CR1 = c("crack") - 0.1, c("lump") + 0.1
crack("BMainCrackDark", MC, 0.8, M_CRACK, T_CR0, T_CR1 - T_CR0)
MCR = crack("BMainCrackRed", MC, 0.85, M_REDC, T_CR0, T_CR1 - T_CR0)
windows(MCR, [(T_CR0, c("sealed") + 0.3)])
bake_scale(CL0, lambda t: (lambda s: (s, 0.45 * s, 0.85 * s))(1.0 - 0.75 * ease((t - c("dissolves")) / 1.3)))
beads("BWater", MC, 14, 0.9, M_WATER, [(c("water3") - 0.1, c("that3"))], 16.0)
beads("BCaWater", MC, 16, 0.95, M_CAWATER, [(c("that3"), c("grow") + 0.3)], 12.0)
crystal_line("BMainXtal", MC, 72, c("crystals") - 0.2, c("sealed"), 2.2, seed=12)
ring_burst("BSealRing", (BX + 20, -41, 5), [c("sealed") + 0.05], R0=4, R1=70, dur=0.7, m_=M_GOLDR)
ring_burst("BClastRing", (BX + 20, -41, 5), [c("lump") + 0.05], R0=3, R1=30, dur=0.55, m_=M_REDRING)

# =====================================================================================================
# (K) hot-mix trough at x = 4500 (16-20 s ingredients, 26.6-33.7 s quicklime heat)
# =====================================================================================================
KX = 4500
box("KGround", KX - 900, KX + 900, -400, 2000, -22, -20, M_SAND)
for nm, b_ in (("KTF", (-130, 130, -70, -62, -20, 45)), ("KTB", (-130, 130, 62, 70, -20, 45)), ("KTL", (-130, -122, -70, 70, -20, 45)),
               ("KTR", (122, 130, -70, 70, -20, 45)), ("KTBot", (-130, 130, -70, 70, -20, -12))):
    box(nm, KX + b_[0], KX + b_[1], b_[2], b_[3], b_[4], b_[5], M_WOOD, bevel=0.8)
MIX = box("KMix", KX - 122, KX + 122, -62, 62, -12, 28, M_MIX)
KSTEAM = box("KSteamEmitter", KX - 110, KX + 110, -50, 50, 28.5, 29, M_MIX); KSTEAM.hide_render = False
PM = fx.particles(KSTEAM, "dust", F(c("water2")), F(c("years2")), count=1400)
try:
    ps = PM.particle_system.settings; ps.particle_size = 2.2; ps.size_random = 0.7; ps.normal_factor = 35.0; ps.effector_weights.gravity = 0.0; ps.lifetime = 45
    sm_ = bpy.data.materials.get("fx_dust"); bs_ = sm_.node_tree.nodes.get("Principled BSDF"); bs_.inputs["Base Color"].default_value = (0.9, 0.9, 0.92, 1)
    bs_.inputs["Alpha"].default_value = 0.35; bs_.inputs["Emission Color"].default_value = (1, 0.8, 0.6, 1); bs_.inputs["Emission Strength"].default_value = 0.3
except Exception as e: print("[fx] steam tune skipped", e)
glow(B_MIX, [(0, 0.0), (c("water2") - 0.05, 0.0), (c("water2") + 0.8, 2.6), (c("heat") + 0.3, 3.2), (c("dissolved") + 0.4, 1.2), (c("years2") + 0.3, 0.0)])
K_MIXCL = [sphere(f"KMixClast{k}", random.Random(k).uniform(2.5, 4.0), M_CLAST, (KX - 100 + 22 * k, -30 + 13 * (k % 4), 28.5), sub=1) for k in range(10)]
for k, o in enumerate(K_MIXCL): o.scale = (1, 1, 0.55); windows(o, [(c("heat") - 0.2, DUR)])
ring_burst("KLumpRing", (KX, 0, 30), [c("lumps2")], R0=10, R1=140, dur=0.7, m_=M_GOLDR, axis="Z")
def drop_chunks(name, n, t0, m_, seed, r=(4, 8), spread=90):
    rnd_ = random.Random(seed); out = []
    for k in range(n):
        p1 = Vector((KX + rnd_.uniform(-spread, spread), rnd_.uniform(-45, 45), 30)); p0 = p1 + Vector((0, 0, 220 + rnd_.uniform(0, 80)))
        o = rock(f"{name}{k}", rnd_.uniform(*r), m_, tuple(p0), (1, 1, 0.8), seed=seed + k); tk = t0 + 0.05 * k
        bake_loc(o, lambda t, p0=p0, p1=p1, tk=tk: p0.lerp(p1, clamp01((t - tk) / 0.45) ** 2))
        windows(o, [(tk - 0.02, c("inside2") - 0.2)] if name == "KLime" else [(tk - 0.02, c("that") + 0.1)]); out.append(o)
    return out
drop_chunks("KLime", 9, c("lime") - 0.15, M_LIME, 300)
drop_chunks("KQuick", 10, c("quicklime") - 0.2, M_LIME, 400)
drop_chunks("KAsh", 16, c("ash") - 0.15, M_ASH, 500, r=(2.5, 5), spread=110)
for nm, t0, t1 in (("KPourA", c("water") - 0.1, c("ash") + 0.2), ("KPourB", c("water2") - 0.25, c("water2") + 1.2)):
    beads(nm, [(KX + 60, -10, 250), (KX + 55, -8, 120), (KX + 40, 0, 30)], 18, 1.6, M_WATER, [(t0, t1)], 260.0)
# volcano far behind (generic silhouette), its crater glows on "Naples"
VOL = cyl("KVolcano", 900, 650, (KX + 300, 2300, 300), M_VOLC, seg=40, r2=140)
VOLCAP = cyl("KVolcanoCap", 135, 8, (KX + 300, 2300, 626), emat("Crater", (1.0, 0.35, 0.08), 0.0)[0], seg=32)
glow(bsdf_of(VOLCAP.data.materials[0]), [(0, 0.0), (c("volcanic") - 0.1, 0.0), (c("volcanic") + 0.3, 12.0), (c("inside2"), 4.0)])

# =====================================================================================================
# (L) lab test at x = 6000: two cracked cylinders with water running through
# =====================================================================================================
LX = 6000
backdrop("LBack", LX, y=400)
box("LPlate", LX - 160, LX + 160, -80, 80, -26, -20, M_PLATE_LAB, bevel=1.0)
for side, dx in (("A", -55), ("B", 55)):
    cyl(f"LCyl{side}", 18, 50, (LX + dx, 0, 5), M_RBLOCK, seg=48)
    cyl(f"LDish{side}", 26, 4, (LX + dx, 0, -18), M_DISH, seg=40)
LCA = jag((LX - 55, -18.4, 30), (LX - 57, -18.4, -20), 10, 1.8, (1, 0, 0), 71)
LCB = jag((LX + 55, -18.4, 30), (LX + 53, -18.4, -20), 10, 1.8, (1, 0, 0), 72)
for nm, P in (("A", LCA), ("B", LCB)):
    crack(f"LCrackDark{nm}", P, 0.6, M_CRACK, c("lab") - 0.3, 0.5)
LRA = crack("LCrackRedA", LCA, 0.65, M_REDC, c("lab") - 0.3, 0.5); windows(LRA, [(c("lab") - 0.3, c("weeks"))])
LRB = crack("LCrackRedB", LCB, 0.65, M_REDC, c("lab") - 0.3, 0.5)
beads("LWaterA", LCA + [(LX - 57, -20, -18)], 10, 0.9, M_WATER, [(c("cracked") - 0.1, c("weeks") + 0.1)], 18.0)
beads("LWaterB", LCB + [(LX + 53, -20, -18)], 10, 0.9, M_WATER, [(c("cracked") - 0.1, c("in8"))], 18.0)
crystal_line("LXtalA", LCA, 24, c("sealed2") - 0.3, c("weeks"), 1.6, seed=73)
ring_burst("LOkRing", (LX - 55, -20, 5), [c("weeks") + 0.05], R0=4, R1=45, dur=0.6, m_=M_GREENR)
ring_burst("LBadRing", (LX + 55, -20, 5), [c("never2") + 0.05], R0=4, R1=45, dur=0.6, m_=M_REDRING)

# =====================================================================================================
# world + lights
# =====================================================================================================
fx.hdri("sunrise", strength=0.5, show_background=False)
sun_d = bpy.data.lights.new("Sun", "SUN"); sun_d.energy = 3.2; sun_d.color = (1.0, 0.85, 0.66); sun_d.angle = math.radians(2.5)
sun = bpy.data.objects.new("Sun", sun_d); scene.collection.objects.link(sun); sun.rotation_euler = (math.radians(62), math.radians(-20), math.radians(-30))
for nm, cx, cz in (("B", BX, 20), ("K", KX, 20), ("L", LX, 0)):
    area(nm + "Key", (cx - 220, -380, 220), 260, 1.6e5, (1.0, 0.95, 0.88), (cx - 10, -30, cz))
    area(nm + "Fill", (cx + 280, -320, 60), 220, 6.0e4, (0.75, 0.85, 1.0), (cx, -30, cz))
    area(nm + "Rim", (cx + 60, 260, 260), 160, 5.0e4, (1.0, 0.8, 0.6), (cx, 0, cz))
area("HUnderKey", (-300, -600, -200), 400, 2.0e5, (0.8, 0.95, 1.0), (0, -150, -200))
area("MUnderKey", (MX - 300, -500, 0), 400, 1.4e5, (1.0, 0.95, 0.9), (MX, -100, 0))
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
    (0.0, (BX - 120, -260, 40), (BX - 40, -40, 15), 38),                                   # hook: push in on the healing crack
    (c("cracks") + 0.4, (BX - 70, -170, 22), (BX - 45, -40, 18), 44),
    (c("thats") - 0.1, (-650, -1150, 260), (0, 0, -20), 30, "cut"),                         # harbor pier, 2,000 years in the sea
    (c("years") - 0.2, (-300, -620, 70), (0, -150, -10), 30),
    (c("while") - 0.15, (MX - 360, -620, 160), (MX, -100, 20), 30, "cut"),                  # modern seawall crumbles
    (c("decades") + 0.1, (MX - 230, -460, 110), (MX, -100, 40), 32),
    (c("stick") - 0.1, (MX - 120, -430, 60), (MX, -100, 40), 34),                           # open loop: what's inside?
    (c("inside") + 0.2, (MX - 60, -330, 50), (MX, -100, 40), 36),
    (c("the3") - 0.1, (KX - 300, -430, 230), (KX, 0, 30), 28, "cut"),                     # recipe: trough + volcano
    (c("ash") - 0.2, (KX - 220, -520, 170), (KX + 120, 600, 120), 26),
    (c("naples") + 0.5, (KX - 170, -560, 160), (KX + 250, 1300, 240), 26),
    (c("inside2") - 0.15, (BX - 10, -240, 10), (BX + 10, -40, 0), 40, "cut"),               # the white lumps
    (c("in3") - 0.1, (BX + 10, -140, 6), (BX + 18, -40, 4), 50),
    (c("secret") + 0.3, (BX + 15, -120, 6), (BX + 20, -40, 5), 52),
    (c("the5") - 0.1, (KX - 230, -380, 240), (KX, 0, 25), 30, "cut"),                       # hot mixing
    (c("hot") - 0.2, (KX - 170, -330, 190), (KX, 0, 30), 32),
    (c("that") - 0.1, (KX - 90, -290, 160), (KX + 10, 0, 30), 34),
    (c("years2") - 0.15, (BX + 40, -220, 40), (BX + 25, -40, 25), 40, "cut"),               # crack runs into a lump
    (c("lump") - 0.2, (BX + 30, -110, 10), (BX + 20, -40, 6), 50),
    (c("water3") + 0.3, (BX + 26, -95, 8), (BX + 20, -40, 5), 54),
    (c("calciumrich") - 0.2, (BX + 10, -105, 12), (BX + 22, -40, 10), 52),
    (c("which2"), (BX + 30, -150, 20), (BX + 22, -40, 12), 46),
    (c("sealed") + 0.3, (BX + 40, -200, 26), (BX + 20, -40, 12), 42),
    (c("in6") - 0.1, (LX - 20, -380, 50), (LX, 0, 5), 40, "cut"),                           # lab: with vs without quicklime
    (c("samples2") - 0.1, (LX + 20, -340, 40), (LX + 10, 0, 5), 42),
    (c("in8") - 0.15, (-420, -1000, -120), (0, -150, -200), 28, "cut"),                      # in the sea: the pier's cut face underwater
    (c("seawater2") - 0.2, (-200, -640, -180), (0, -150, -200), 30),
    (c("new") - 0.1, (-90, -520, -200), (0, -150, -200), 30),
    (c("together") + 0.2, (-60, -560, -190), (0, -150, -190), 30),
    (c("modern3") - 0.15, (MX - 300, -520, 80), (MX, -100, 30), 30, "cut"),                 # modern wall hides steel
    (c("steel") - 0.2, (MX - 160, -380, 60), (MX - 20, -100, 40), 34),
    (c("rust") - 0.2, (MX - 60, -300, 60), (MX + 20, -100, 40), 36),
    (c("splits") - 0.3, (MX + 60, -420, 70), (MX + 70, -100, 40), 32),
    (c("roman3") - 0.1, (-420, -900, 150), (0, -100, 20), 30, "cut"),                       # Roman pier, no steel to rust
    (W_CTA, (-560, -1150, 280), (0, 0, 0), 28),
    (DUR, (-900, -1700, 520), (100, 300, 0), 26),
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
else: fx.bake_rigid(max(1, F(c("crumble")) - 3), min(FRAMES, F(c("stick")) + 2))
print("[fx] fluid not used: water here is beads seeping through a crack and a wave-bumped sea section; a Mantaflow liquid would not read at crack scale")

# ---------- export cues (hero_from_scene.py stops here) ----------
# ================= export =================
AP = {"h_pier": (150, -150, 90), "h_sea": (-150, -152, -60), "h_xtal": (60, -152, -150), "h_soak": (-100, -152, -250),
      "m_wall": (MX + 150, -101, 120), "m_steel": (MX - 78, -92, 60), "m_rust": (MX - 26, -92, 20), "m_crack": (MX + 100, -101, 60),
      "b_clast": (BX + 20, -42, 5), "b_crack": (BX + 27, -41, 40), "b_xtal": (BX + 25, -41, 28), "b_hook": (BX - 48, -41, 30), "b_agg": (BX - 75, -41, -35),
      "k_lime": (KX - 60, -40, 32), "k_water": (KX + 55, -8, 140), "k_ash": (KX + 80, 30, 32), "k_volcano": (KX + 300, 2300, 640), "k_mix": (KX + 100, -62, 20),
      "l_with": (LX - 55, -18, 32), "l_without": (LX + 55, -18, 32)}
anchors = {k: [] for k in AP}
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr)
    for k, p_ in AP.items():
        p = world_to_camera_view(scene, cam, Vector(p_))
        anchors[k].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4], "hook_seal": round(c("cracks") + 0.3, 3), "crumble": round(c("crumble"), 3),
          "scan": [round(c("thing") - 0.1, 3), round(c("hides") - 0.1, 3)], "lime_drop": round(c("lime") + 0.3, 3), "water_pour": round(c("water"), 3),
          "ash_drop": round(c("ash") + 0.3, 3), "volcano": round(c("volcanic") + 0.1, 3), "quick_drop": round(c("quicklime") + 0.25, 3),
          "heat": round(c("water2") + 0.1, 3), "crack_run": [round(T_CR0, 3), round(T_CR1, 3)], "dissolve": round(c("dissolves"), 3),
          "crystals": [round(c("crystals") - 0.2, 3), round(c("sealed"), 3)], "sealed": round(c("sealed") + 0.05, 3), "lab_seal": round(c("weeks"), 3),
          "lab_fail": round(c("never2"), 3), "soak": round(T_SOAK0, 3), "lock": round(c("lock"), 3), "steel_reveal": round(T_STEEL, 3),
          "rust": round(T_RUST, 3), "swell": [round(T_SWELL0, 3), round(T_SWELL1, 3)], "splits": round(T_SPLIT, 3), "cta": round(W_CTA, 3)}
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
