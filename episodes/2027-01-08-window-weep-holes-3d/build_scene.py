# Why your windows have hidden drain holes (3d-129): "Your windows are built to let water in, on purpose."
# Sets (1 unit = 1 cm): (E) house exterior at x = 0 (siding wall, window in the rain, tiny weep slots in the sill dripping);
#   (X) giant x-ray cutaway of a window sill frame at x = 3000 (about 5x real size): glass + sash in the track, outer seal, sloped track floor with a slot,
#   hollow chambers, exterior weep hole with a flap, interior sill + wall below. Rain, wind, the drain path, clogs (dirt, bugs, paint), overflow into the wall
#   (rot + mold), the water test + toothpick, and a caulk bead that turns the drain into a dam.
# Generic, no brands, no people, no numerals in 3D. Frame enlarged; drops exaggerated.
# Run from the episode folder:
#   blender -b -y -P build_scene.py -- --save scene.blend [--stills f1,f2 --pct 25 --samples 8 --out checks] [--anim --out frames] [--cpu]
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
random.seed(129)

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
M_DRYWALL = pbr("painted_plaster_wall", 1.0, 0.15, "Drywall", bright=1.1)
M_WOOD = pbr("fine_grained_wood", 1.5, 0.3, "SillWood", bright=1.2)
B_WOOD = bsdf_of(M_WOOD)
M_TRIM, _ = mat("Trim", (0.9, 0.9, 0.88), 0.4)
M_WINGLASS, _ = glass("WindowGlass", tint=(0.8, 0.88, 0.95), rough=0.02)
M_VINYL, B_VINYL = mat("VinylXray", (0.95, 0.95, 0.93), 0.35, emit_rgb=CYAN, alpha=0.42)
M_VINYLS, _ = mat("VinylSolid", (0.93, 0.93, 0.91), 0.35)
M_SEAL, _ = mat("Weatherstrip", (0.03, 0.03, 0.03), 0.7)
M_WATER, B_WATER = mat("WaterBead", (0.45, 0.75, 1.0), 0.05, emit_rgb=BLUE); B_WATER.inputs["Emission Strength"].default_value = 2.0
M_POOL, B_POOL = mat("TrackWater", (0.3, 0.6, 0.9), 0.05, emit_rgb=BLUE); B_POOL.inputs["Emission Strength"].default_value = 1.0
M_DIRT, _ = mat("Dirt", (0.32, 0.22, 0.12), 0.95)
M_BUG, _ = mat("Bug", (0.03, 0.03, 0.02), 0.4)
M_PAINT, _ = mat("OldPaint", (0.92, 0.9, 0.82), 0.3)
M_CAULK, _ = mat("Caulk", (0.97, 0.97, 0.97), 0.15)
M_MOLD, _ = mat("Mold", (0.16, 0.2, 0.1), 0.9)
M_PATH, B_PATH = emat("PathGlow", GOLD, 0.0)
M_CHAMB, B_CHAMB = emat("ChamberGlow", CYAN, 0.0)
M_CYANA, _ = emat("ArrowCyan", CYAN, 4.0)
M_GOLDR, _ = emat("GoldRing", GOLD, 6.0)
M_GREENR, _ = emat("GreenRing", GREEN, 6.0)
M_GRASSB, _ = mat("GrassBlade", (0.08, 0.22, 0.05), 0.7)
M_CUP, _ = glass("Cup", tint=(0.95, 0.97, 1.0), rough=0.1, ior=1.45)
M_PICK, _ = mat("Toothpick", (0.85, 0.7, 0.45), 0.6)
M_BACK, _ = mat("Backdrop", (0.012, 0.013, 0.016), 0.9)
def no_shadow(o):
    try: o.visible_shadow = False
    except Exception: pass
    return o
def grow_shrink(o, t0, t1, d=0.35, s1=0.05, d2=0.8):
    windows(o, [(t0, DUR)]); bake_scale(o, lambda t: (lambda s: (s, s, s))(max(0.01, pop(t, t0, d) * (1 - (1 - s1) * ease((t - t1) / d2)))))
def pipe(name, pts, r, m_): return curve_obj(name, [tuple(p) for p in pts], r, m_)
def drips(name, top, bottom, wins, n=4, speed=260.0, r=0.9):
    return beads(name, [top, bottom], n, r, M_WATER, wins, speed)

# =====================================================================================================
# (E) house exterior at x = 0: wall face at y = 60
# =====================================================================================================
EGROUND = box("EGround", -700, 700, -500, 400, -12, 0, M_GRASS)
box("EFoundation", -520, 520, 60, 85, 0, 62, M_FOUND, bevel=0.5)
box("EWall", -520, 520, 60, 85, 62, 335, M_SIDING)
box("EFascia", -540, 540, 15, 85, 335, 350, M_TRIM, bevel=0.5)
for nm, b_ in (("EWinL", (-96, -88, 54, 61, 134, 286)), ("EWinR", (88, 96, 54, 61, 134, 286)), ("EWinT", (-96, 96, 54, 61, 280, 288)), ("EWinMid", (-96, 96, 55, 60, 206, 210))):
    box(nm, *b_, M_TRIM, bevel=0.4)
box("ESill", -104, 104, 46, 62, 128, 136, M_TRIM, bevel=0.6)
box("EGlass", -88, 88, 58, 59, 136, 280, M_WINGLASS)
box("EWinDark", -88, 88, 61, 62, 136, 280, mat("Interior", (0.02, 0.02, 0.025), 0.6)[0])
for k, x in enumerate((-55, 55)):
    box(f"EWeepSlot{k}", x - 3, x + 3, 45.6, 46.2, 130.5, 132.0, M_SEAL)
    drips(f"EWeepDrip{k}", (x, 45.3, 130), (x, 45.3, 1), [(0.0, c("keep") - 0.1), (c("follow") - 0.3, DUR)], n=3, speed=260.0)
ring_burst("EWeepWarn", (55, 45.2, 131.2), [c("one"), c("never") - 0.1], R0=1, R1=12, dur=0.6, m_=M_REDRING, axis="Y")
RAIN_E = [(0.0, c("rain") - 0.1), (c("follow") - 0.3, DUR)]
rnd = random.Random(9)
for k in range(14):
    x = -80 + 160 * k / 13 + rnd.uniform(-4, 4)
    beads(f"ERainGlass{k}", [(x, 57.6, 279), (x + rnd.uniform(-3, 3), 57.6, 210), (x, 57.6, 137)], 3, 0.8, M_WATER, RAIN_E, rnd.uniform(70, 120))
for k in range(30):
    x, y = rnd.uniform(-300, 300), rnd.uniform(-250, 40)
    beads(f"ERainAir{k}", [(x, y, 420), (x + 20, y, -5)], 2, 0.35, M_WATER, RAIN_E, 900.0)
TUFT = cone_at("TuftProto", (0, 0, 0), (0, 0, 1), 0.4, 6.0, M_GRASSB, seg=5)
fx.scatter(EGROUND, TUFT, density=0.008, scale_min=0.6, scale_max=1.4, seed=3)
SKY = box("ESky", -4000, 4000, 2500, 2510, -500, 3500, mat("SkyTmp", (0, 0, 0), 1.0)[0])
try:
    sm = bpy.data.materials.new("Sky"); sm.use_nodes = True; nt = sm.node_tree; N = nt.nodes; N.clear(); L = nt.links
    tc = N.new("ShaderNodeTexCoord"); sep = N.new("ShaderNodeSeparateXYZ"); ramp = N.new("ShaderNodeValToRGB"); em = N.new("ShaderNodeEmission"); out = N.new("ShaderNodeOutputMaterial")
    L.new(tc.outputs["Generated"], sep.inputs[0]); L.new(sep.outputs["Z"], ramp.inputs["Fac"])
    ramp.color_ramp.elements[0].position = 0.1; ramp.color_ramp.elements[0].color = (0.55, 0.6, 0.66, 1)
    ramp.color_ramp.elements[1].position = 0.6; ramp.color_ramp.elements[1].color = (0.22, 0.27, 0.34, 1)
    L.new(ramp.outputs["Color"], em.inputs["Color"]); em.inputs["Strength"].default_value = 1.0; L.new(em.outputs[0], out.inputs["Surface"])
    SKY.data.materials.clear(); SKY.data.materials.append(sm); no_shadow(SKY)
except Exception as e: print("[scene] sky skipped", e)

# =====================================================================================================
# (X) giant x-ray sill frame at x = 3000 (frame runs along +x from FX to FX + 220; outside = -y, inside = +y)
# =====================================================================================================
FX = 3000; X1 = FX + 220
box("XBack", FX - 900, FX + 900, 400, 405, -400, 600, M_BACK)
def vbox(nm, x0, x1, y0, y1, z0, z1, m_=M_VINYL): return box(nm, x0, x1, y0, y1, z0, z1, m_)
vbox("XBase", FX, X1, -40, 40, 0, 2)
# outer wall with the weep hole (x 140..160, z 4..9)
vbox("XOuterA", FX, FX + 140, -40, -38, 0, 24); vbox("XOuterB", FX + 160, X1, -40, -38, 0, 24)
vbox("XOuterC", FX + 140, FX + 160, -40, -38, 0, 4); vbox("XOuterD", FX + 140, FX + 160, -40, -38, 9, 24)
vbox("XInner", FX, X1, 38, 40, 0, 34)
# track floor with the slot (x 40..60, y -6..6), sloping is implied by the water path
vbox("XFloorA", FX, FX + 40, -38, 38, 16, 18); vbox("XFloorB", FX + 60, X1, -38, 38, 16, 18)
vbox("XFloorC", FX + 40, FX + 60, -38, -6, 16, 18); vbox("XFloorD", FX + 40, FX + 60, 6, 38, 16, 18)
# chamber ribs (gap at x 90..110 so water can cross to the outer chamber)
vbox("XRibA", FX, FX + 90, -14, -12, 2, 16); vbox("XRibB", FX + 110, X1, -14, -12, 2, 16)
vbox("XRibC", FX, X1, 12, 14, 2, 16)
# track lips, weatherstrip, sash + glass
vbox("XLipOut", FX, X1, -20, -18, 18, 30); vbox("XLipIn", FX, X1, 18, 20, 18, 34)
box("XSeal", FX, X1, -18, -3, 28, 30.5, M_SEAL)
box("XSash", FX, X1, -6, 6, 20, 32, M_VINYL)
box("XGlass", FX, X1, -2, 2, 32, 175, M_WINGLASS)
# chamber glow (x-ray reveal on "hollow")
for nm, b_ in (("XChamL", (FX + 1, X1 - 1, -37.5, -14.5, 2.5, 15.5)), ("XChamM", (FX + 1, X1 - 1, -11.5, 11.5, 2.5, 15.5)), ("XChamR", (FX + 1, X1 - 1, 14.5, 37.5, 2.5, 15.5))):
    o = box(nm, *b_, M_CHAMB); no_shadow(o)
glow(B_CHAMB, [(0, 0.0), (c("hollow") - 0.1, 0.0), (c("hollow") + 0.3, 0.9), (c("the10"), 0.25), (c("now"), 0.0)])
glow(B_VINYL, [(0, 0.0), (c("hollow") - 0.1, 0.0), (c("hollow") + 0.3, 0.6), (c("the10"), 0.0)])
# flap over the weep hole, hinged at its top (z = 10)
FLAP = box("XFlap", -11, 11, -0.6, 0.6, -7, 0, M_VINYLS); FLAP.location = (FX + 150, -41.2, 10); FLAP.rotation_mode = "XYZ"
def flap_open(t):
    a = 0.0
    for t0, t1 in ((c("water2") + 1.6, c("many") + 0.4), (c("push"), c("but") - 0.1), (c("clear") + 1.0, c("never2") - 0.3)):
        a = max(a, ease((t - t0) / 0.35) * (1 - ease((t - t1) / 0.35)))
    return -0.9 * a
bake(FLAP, "rotation_euler", 0, [flap_open(t) for t in TS])
# exterior siding below + interior sill board and wall below (inside)
box("XSidingOut", FX, X1, -62, -42, -160, 0, M_SIDING)
SILL = box("XInteriorSill", FX, X1, 40, 74, 26, 31, M_WOOD, bevel=0.6)
box("XInteriorWall", FX, X1, 42, 46, -160, 26, M_DRYWALL)
box("XStud", FX + 100, FX + 106, 46, 62, -160, 26, M_WOOD)
# rain on the outer glass + wind pushing it past the seal
WATER_PATH = [(FX + 170, -2.6, 170), (FX + 168, -2.6, 33), (FX + 168, -10, 29), (FX + 160, -12, 19), (FX + 50, 0, 19), (FX + 50, 0, 10), (FX + 100, -6, 8),
              (FX + 100, -26, 7), (FX + 150, -32, 6.5), (FX + 150, -41, 6.5), (FX + 150, -44, 2), (FX + 150, -44, -150)]
for k in range(6):
    x = FX + 20 + 32 * k
    beads(f"XRain{k}", [(x, -2.6, 175), (x + 2, -2.6, 33)], 3, 1.2, M_WATER, [(c("rain") - 0.1, c("wind") + 1.2)], 60.0)
for k in range(3):
    a_ = harrow(f"XWind{k}", (FX + 60 + 50 * k, -130, 30), (0, 1, 0), 60, 2.0, M_CYANA)
    windows(a_, [(c("wind") - 0.05, c("track") + 0.4)]); bake_loc(a_, lambda t, k=k: Vector((FX + 60 + 50 * k, -130 + 40 * clamp01(((t - c("wind")) * 1.5 + 0.3 * k) % 1.0), 30)))
beads("XSeep", [(FX + 168, -10, 31), (FX + 166, -14, 22), (FX + 160, -12, 19)], 6, 1.1, M_WATER, [(c("past") - 0.1, c("window") - 0.1)], 18.0)
# the planned drain path: glows gold on "plan", then water follows it
PATH = pipe("XPathGlow", WATER_PATH[3:10], 0.5, M_PATH); no_shadow(PATH)
glow(B_PATH, [(0, 0.0), (c("plan") - 0.1, 0.0), (c("plan") + 0.3, 5.0), (c("the8"), 1.5), (c("water2"), 3.0), (c("now"), 0.0)])
SLOTRING = ring_burst("XSlotRing", (FX + 50, 0, 18.5), [c("slots"), c("sash") + 0.1], R0=3, R1=22, dur=0.6, m_=M_GOLDR, axis="Z")
beads("XFlow", WATER_PATH[3:], 14, 1.3, M_WATER, [(c("water2") - 0.1, c("now") - 0.1)], 45.0)
ring_burst("XWeepRing", (FX + 150, -42, 6.5), [c("weep") - 0.05], R0=3, R1=26, dur=0.6, m_=M_GOLDR, axis="Y")
for k in range(3):
    a_ = harrow(f"XGust{k}", (FX + 150 + 8 * (k - 1), -110, 6.5), (0, 1, 0), 40, 1.6, M_CYANA)
    windows(a_, [(c("wind2") - 0.1, c("now") - 0.1)]); bake_loc(a_, lambda t, k=k: Vector((FX + 150 + 8 * (k - 1), -110 + 55 * clamp01(((t - c("wind2")) * 1.4 + 0.3 * k) % 1.0), 6.5 + 3 * (k - 1))))
# clogs: dirt + bugs + old paint in the slot and the weep hole
rnd = random.Random(29); CLOGS = []
for k in range(9):
    p = (FX + 50 + rnd.uniform(-10, 10), rnd.uniform(8, 15), 20 + rnd.uniform(0, 1.5)) if k < 5 else (FX + 150 + rnd.uniform(-7, 7), -39.5 + rnd.uniform(-1, 1), 6.5 + rnd.uniform(-2, 2))
    o = sphere(f"XDirt{k}", rnd.uniform(2.8, 4.2), M_DIRT, p, sub=1); o.scale = (1, 1, 0.7); CLOGS.append(o)
for k in range(3):
    o = sphere(f"XBug{k}", 2.2, M_BUG, (FX + 40 + 9 * k, rnd.uniform(9, 14), 20.5), sub=1); o.scale = (1.6, 0.8, 0.6); CLOGS.append(o)
PAINT = sphere("XPaint", 7.5, M_PAINT, (FX + 150, -41.5, 6.5), sub=2); PAINT.scale = (1.4, 0.35, 0.8)
for k, o in enumerate(CLOGS): grow_shrink(o, c("dirt") - 0.1 + 0.08 * k, c("clear") + 0.1 + 0.03 * k)
grow_shrink(PAINT, c("paint") - 0.1, c("clear") + 0.2)
# track water level: fills when clogged, overflows the inside lip, then the test pour, then the caulk dam
TW = box("XTrackWater", FX + 1, X1 - 1, -18, 18, 18, 19, M_POOL); set_origin(TW, (FX, 0, 18))
def level(t):
    a = ease((t - c("fills")) / 1.6) * (1 - ease((t - c("to4")) / 0.6))
    b = 0.45 * ease((t - c("pour")) / 1.5) * (1 - ease((t - c("clear") - 0.4) / 1.0))
    d = 0.55 * ease((t - c("turns")) / 1.2)
    return max(a, b, d)
windows(TW, [(c("fills") - 0.1, c("follow") - 0.3)]); bake_scale(TW, lambda t: (1, 1, max(0.05, 16.5 * level(t))))
beads("XOverflow", [(FX + 120, 16, 35), (FX + 120, 26, 36), (FX + 120, 44, 31.5), (FX + 120, 47, 22), (FX + 120, 47, -150)], 14, 1.3, M_WATER, [(c("spill") - 0.1, c("to4") - 0.1)], 55.0)
for k in range(5):
    beads(f"XSeepWall{k}", [(FX + 60 + 25 * k, 44, 26), (FX + 60 + 25 * k, 49, 0), (FX + 62 + 25 * k, 52, -150)], 3, 1.0, M_WATER, [(c("seep") - 0.1 + 0.1 * k, c("to4") - 0.1)], 40.0)
color_keys(B_WOOD, [(0, (1, 1, 1)), (c("over2") - 0.1, (1, 1, 1)), (c("rot") + 0.6, (0.35, 0.24, 0.15))])
for k in range(26):
    o = sphere(f"XMold{k}", rnd.uniform(3.0, 6.5), M_MOLD, (FX + rnd.uniform(20, 200), 41.6, rnd.uniform(-120, 15)), sub=1); o.scale = (1, 0.15, 1)
    grow_shrink(o, c("mold") - 0.3 + 0.03 * k, c("to4") + 0.3, d=0.4)
# the test: a cup pours water into the track; the clogged hole holds it; a toothpick clears it; it drips out
CUP = cyl("XCup", 9, 22, (0, 0, 0), M_CUP, seg=32); CUP.location = (FX + 100, 0, 95); CUP.rotation_mode = "XYZ"
windows(CUP, [(c("pour") - 0.4, c("you3"))]); bake(CUP, "rotation_euler", 1, [math.radians(110) * ease((t - c("pour") + 0.3) / 0.6) for t in TS])
beads("XPour", [(FX + 108, 0, 92), (FX + 106, 0, 40), (FX + 100, 0, 20)], 10, 1.3, M_WATER, [(c("pour") + 0.2, c("track4") + 0.6)], 120.0)
PICK = cyl("XToothpick", 0.7, 50, (0, 0, 0), M_PICK, seg=10, axis="Y"); PICK.rotation_mode = "XYZ"
windows(PICK, [(c("clear") - 0.4, c("and6"))])
bake_loc(PICK, lambda t: Vector((FX + 150, -64 + 20 * (0.5 + 0.5 * math.sin(14 * t)) * ease((t - c("clear") + 0.2) / 0.3) * (1 - ease((t - c("brush") - 0.2) / 0.3)), 6.5)))
beads("XTestDrip", [(FX + 150, -41, 6.5), (FX + 150, -44, 2), (FX + 150, -44, -150)], 5, 1.3, M_WATER, [(c("brush") - 0.1, c("never2") - 0.1)], 160.0)
ring_burst("XOkRing", (FX + 150, -44, 6.5), [c("brush") + 0.1], R0=3, R1=28, dur=0.6, m_=M_GREENR, axis="Y")
# never caulk: a bead of caulk is run over the weep hole -> dam
CAULK = pipe("XCaulk", [(FX + 136, -40.6, 2), (FX + 136, -40.6, 11), (FX + 164, -40.6, 11), (FX + 164, -40.6, 2), (FX + 136, -40.6, 2)], 2.2, M_CAULK)
key(CAULK.data, "bevel_factor_end", 1, 0.0, "LINEAR"); key(CAULK.data, "bevel_factor_end", F(c("caulk") - 0.1), 0.0, "LINEAR"); key(CAULK.data, "bevel_factor_end", F(c("them3")), 1.0, "LINEAR")
CAULKFILL = box("XCaulkFill", FX + 137, FX + 163, -41.6, -40.4, 3, 10, M_CAULK); windows(CAULKFILL, [(c("them3"), DUR)])
ring_burst("XDamRing", (FX + 150, -43, 6.5), [c("sealing") - 0.05, c("dam")], R0=3, R1=34, dur=0.6, m_=M_REDRING, axis="Y")

# =====================================================================================================
# world + lights
# =====================================================================================================
fx.hdri("forest", strength=0.45, show_background=False)
sun_d = bpy.data.lights.new("Sun", "SUN"); sun_d.energy = 1.6; sun_d.color = (0.85, 0.9, 1.0); sun_d.angle = math.radians(8)
sun = bpy.data.objects.new("Sun", sun_d); scene.collection.objects.link(sun); sun.rotation_euler = (math.radians(50), math.radians(15), math.radians(-25))
area("XKey", (FX - 200, -320, 200), 260, 1.3e5, (1.0, 0.95, 0.88), (FX + 80, 0, 20))
area("XFill", (FX + 360, -260, 80), 220, 4.5e4, (0.75, 0.85, 1.0), (FX + 100, 0, 10))
area("XInsideKey", (FX - 100, 320, 120), 260, 2.4e5, (1.0, 0.92, 0.8), (FX + 100, 40, -20))
area("ERainKey", (-300, -400, 400), 400, 1.2e5, (0.85, 0.9, 1.0), (0, 60, 180))
fx.glare(threshold=1.0, strength=0.35, size=7)
RD = box("ERainEmitter", -300, 300, -250, 40, 430, 431, M_BACK); RD.hide_render = False; no_shadow(RD)
PR = fx.particles(RD, "rain", 1, F(c("rain")), count=2500)
try:
    ps = PR.particle_system.settings; ps.particle_size = 0.35; ps.normal_factor = -500.0; ps.effector_weights.gravity = 0.4; ps.lifetime = 40
except Exception as e: print("[fx] rain tune skipped", e)

# =====================================================================================================
# camera (shots: (t, loc, target, lens[, "cut"]))
# =====================================================================================================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
TGT = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(TGT)
tc_ = cam.constraints.new("TRACK_TO"); tc_.target = TGT; tc_.track_axis = "TRACK_NEGATIVE_Z"; tc_.up_axis = "UP_Y"
cam_d.clip_start = 0.5; cam_d.clip_end = 80000
W_CTA = c("follow") - 0.3
SHOTS = [
    (0.0, (-150, -330, 200), (0, 50, 190), 30),                                            # hook: a window in the rain
    (c("purpose"), (-70, -200, 160), (0, 52, 145), 36),
    (c("the") - 0.1, (20, -70, 140), (50, 46, 131), 46, "cut"),                             # the tiny holes, dripping
    (c("keep") - 0.1, (40, -48, 134), (55, 46, 131), 52),                                   # open loop
    (c("rain") - 0.1, (FX - 120, -220, 140), (FX + 80, 0, 70), 28, "cut"),                  # x-ray frame: rain + wind
    (c("wind") - 0.1, (FX - 140, -200, 70), (FX + 100, 0, 28), 30),
    (c("window") - 0.1, (FX - 220, -280, 100), (FX + 90, 0, 15), 26, "cut"),                # the planned path
    (c("the8") - 0.1, (FX - 150, -70, 40), (FX + 30, 0, 10), 32, "cut"),                   # hollow chambers
    (c("the10") - 0.1, (FX - 60, -120, 90), (FX + 50, 0, 18), 32, "cut"),                  # slope to the slots
    (c("water2") - 0.1, (FX - 130, -190, 60), (FX + 100, -10, 10), 28, "cut"),             # the water path out
    (c("called") - 0.1, (FX + 60, -170, 30), (FX + 150, -41, 6), 36),
    (c("many") - 0.1, (FX + 80, -150, 22), (FX + 150, -41, 6), 40, "cut"),                 # the flap
    (c("now") - 0.1, (FX + 5, 70, 150), (FX + 55, 10, 20), 32, "cut"),                  # clogs
    (c("water4") - 0.1, (FX + 15, 60, 130), (FX + 60, 8, 20), 34),
    (c("it5") - 0.1, (FX - 60, 200, 110), (FX + 100, 30, 20), 28, "cut"),                    # overflow inside
    (c("over2") - 0.1, (FX + 20, 240, -20), (FX + 100, 44, -40), 30, "cut"),               # rot + mold
    (c("to4") - 0.1, (FX - 150, -200, 130), (FX + 90, 0, 30), 28, "cut"),                  # the test pour
    (c("you3") - 0.1, (FX + 60, -210, 0), (FX + 150, -42, 2), 34, "cut"),                  # outside: does it drip?
    (c("clear") - 0.1, (FX + 100, -150, 12), (FX + 150, -42, 6), 40),
    (c("never2") - 0.15, (FX + 90, -160, 14), (FX + 150, -42, 6), 40, "cut"),              # never caulk
    (c("sealing") - 0.1, (FX - 90, -170, 80), (FX + 90, 0, 20), 30, "cut"),                # dam
    (W_CTA, (-260, -560, 210), (0, 60, 180), 26, "cut"),                                    # CTA: the window in the rain
    (DUR, (-400, -800, 240), (0, 60, 180), 24),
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
print("[fx] rigid not used: nothing here breaks or falls; the clogs, overflow and caulk are animated so they land on their words")
print("[fx] fluid not used: water is drops in a track a few millimetres deep; a Mantaflow liquid would not read at this scale")

# ---------- export cues (hero_from_scene.py stops here) ----------
# ================= export =================
AP = {"e_weep": (55, 45.5, 131), "e_window": (90, 58, 240), "x_seal": (FX + 30, -12, 30), "x_track": (FX + 30, -15, 22), "x_chamber": (FX + 20, -26, 9),
      "x_slot": (FX + 50, -6, 18), "x_weep": (FX + 150, -42, 6.5), "x_flap": (FX + 160, -42, 4), "x_dirt": (FX + 50, 12, 22), "x_paint": (FX + 150, -44, 10),
      "x_sill": (FX + 150, 60, 31), "x_mold": (FX + 120, 41, -50), "x_cup": (FX + 100, -9, 100), "x_pick": (FX + 150, -60, 6.5), "x_caulk": (FX + 150, -42, 11)}
anchors = {k: [] for k in AP}
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr)
    for k, p_ in AP.items():
        p = world_to_camera_view(scene, cam, Vector(p_))
        anchors[k].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4], "wind": round(c("wind"), 3), "seep": round(c("past"), 3), "plan": round(c("plan"), 3),
          "hollow": round(c("hollow"), 3), "slots": round(c("slots"), 3), "flow": round(c("water2"), 3), "weep": round(c("weep") - 0.05, 3), "flap": round(c("flap"), 3),
          "gust": round(c("wind2"), 3), "clog": round(c("dirt") - 0.1, 3), "paint": round(c("paint") - 0.1, 3), "fill": round(c("fills"), 3), "spill": round(c("spill"), 3),
          "seep_wall": round(c("seep"), 3), "rot": round(c("rot"), 3), "mold": round(c("mold"), 3), "pour": round(c("pour"), 3), "clear": round(c("clear"), 3),
          "drip_ok": round(c("brush"), 3), "caulk": round(c("caulk") - 0.1, 3), "dam": round(c("dam"), 3), "cta": round(W_CTA, 3)}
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
