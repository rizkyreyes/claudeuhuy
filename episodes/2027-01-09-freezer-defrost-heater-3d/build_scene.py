# Why your freezer has a heater inside (3d-130): "Your freezer has a heater inside it, and it switches on by itself."
# One set (1 unit = 1 cm): a top-freezer fridge in a night kitchen at the origin, its left side cut away (x = -38 open) and the
#   freezer's back panel turned x-ray: evaporator coil + fins + fan behind it, the defrost heater under the coil, the trough, the drain tube
#   down the back wall, the drain pan next to the compressor in the machine compartment at the bottom.
# Frost grows on the coil (warm damp air from the door), becomes a blanket, the fans + compressor stop, the heater glows and melts it,
# drips sizzle on the heater, a sensor ends it, the water runs to the pan and dries out; at the end frost creeps over the back wall.
# Generic, no brands, no people, no numerals in 3D. Coil, heater and drain enlarged for readability.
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
random.seed(130)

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
M_WALL = pbr("painted_plaster_wall", 1.0, 0.2, "KitchenWall", bright=0.9)
M_FLOOR = pbr("floor_tiles_06", 1.2, 0.25, "KitchenFloor", bright=1.0)
M_CAB = pbr("fine_grained_wood", 1.5, 0.25, "Cabinet", bright=1.0)
M_TOP = pbr("brushed_concrete", 1.5, 0.2, "Countertop", bright=1.1)
M_SHEET = pbr("metal_plate", 2.0, 0.15, "MachineSheet", bright=1.2)
M_SHELL, B_SHELL = mat("FridgeShell", (0.86, 0.87, 0.88), 0.22, metallic=0.35)
M_SIDE, B_SIDE = mat("FridgeSideXray", (0.86, 0.87, 0.88), 0.22, metallic=0.2, emit_rgb=CYAN)
M_LINER, _ = mat("Liner", (0.93, 0.94, 0.95), 0.35)
M_FOAM, _ = mat("Insulation", (0.92, 0.82, 0.45), 0.9)
M_PANEL, B_PANEL = mat("BackPanelXray", (0.62, 0.68, 0.74), 0.3, emit_rgb=CYAN, alpha=1.0)
M_GASKET, _ = mat("Gasket", (0.05, 0.05, 0.05), 0.7)
M_ALU, B_ALU = mat("CoilAlu", (0.75, 0.78, 0.8), 0.28, metallic=1.0, emit_rgb=CYAN)
M_COPPER, B_COPPER = mat("CoilTube", (0.8, 0.45, 0.3), 0.3, metallic=1.0, emit_rgb=CYAN)
M_FROST, B_FROST = mat("Frost", (0.92, 0.96, 1.0), 0.85, emit_rgb=(0.85, 0.95, 1.0))
M_ICE, B_ICE = glass("IceBlock", tint=(0.75, 0.88, 1.0), rough=0.12, ior=1.31)
B_ICE.inputs["Emission Color"].default_value = (*RED, 1)
M_HEAT, B_HEAT = mat("HeaterRod", (0.25, 0.25, 0.27), 0.4, metallic=0.8, emit_rgb=(1.0, 0.32, 0.08))
M_TRAY, _ = mat("TroughPlastic", (0.2, 0.21, 0.23), 0.5)
M_TUBE, _ = mat("DrainTube", (0.88, 0.9, 0.92), 0.4, alpha=0.55)
M_PAN, _ = mat("DrainPan", (0.9, 0.9, 0.88), 0.45)
M_COMP, _ = mat("Compressor", (0.04, 0.045, 0.05), 0.45, metallic=0.6)
M_FANB, _ = mat("FanBlade", (0.15, 0.16, 0.18), 0.45)
M_SENS, B_SENS = mat("Sensor", (0.1, 0.1, 0.1), 0.5, emit_rgb=RED)
M_WATER, B_WATER = mat("WaterBead", (0.45, 0.75, 1.0), 0.05, emit_rgb=BLUE); B_WATER.inputs["Emission Strength"].default_value = 2.0
M_POOL, B_POOL = mat("PanWater", (0.3, 0.6, 0.9), 0.05, emit_rgb=BLUE); B_POOL.inputs["Emission Strength"].default_value = 0.8
M_COLD, _ = emat("ColdAir", CYAN, 4.0)
M_WARM, _ = emat("WarmAir", ORANGE, 4.0)
M_BLOCK, _ = emat("BlockedAir", RED, 4.0)
M_PATH, B_PATH = emat("PathGlow", GOLD, 0.0)
M_GOLDR, _ = emat("GoldRing", GOLD, 6.0)
M_GREENR, _ = emat("GreenRing", GREEN, 6.0)
M_FOODA, _ = mat("FoodBoxA", (0.75, 0.2, 0.15), 0.6)
M_FOODB, _ = mat("FoodBoxB", (0.2, 0.4, 0.75), 0.6)
M_FOODC, _ = mat("FoodBoxC", (0.95, 0.85, 0.5), 0.6)
M_BOTTLE, _ = glass("Bottle", tint=(0.6, 0.85, 0.6), rough=0.05)
M_INLIGHT, B_INLIGHT = emat("FridgeLamp", (0.85, 0.95, 1.0), 6.0)
M_BACK, _ = mat("Backdrop", (0.012, 0.013, 0.016), 0.9)
def no_shadow(o):
    try: o.visible_shadow = False
    except Exception: pass
    return o
def pipe(name, pts, r, m_): return curve_obj(name, [tuple(p) for p in pts], r, m_)

# =====================================================================================================
# kitchen (night): floor, back wall, cabinets + counter on the right, upper cabinets
# =====================================================================================================
box("KFloor", -400, 400, -400, 60, -2, 0, M_FLOOR)
box("KWall", -400, 400, 42, 50, 0, 300, M_WALL)
box("KCabBase", 42, 260, -20, 42, 0, 88, M_CAB, bevel=0.6)
box("KCounter", 40, 262, -24, 42, 88, 92, M_TOP, bevel=0.5)
box("KUpper", 42, 260, 8, 42, 140, 215, M_CAB, bevel=0.6)
for k, x in enumerate((60, 150, 240)):
    box(f"KHandle{k}", x - 6, x + 6, -21.5, -20.5, 76, 78, M_SHELL)

# =====================================================================================================
# fridge at the origin: x -38..38, y -35 (front) .. 35 (back), z 0..178; left side (x = -38) cut open
# =====================================================================================================
FR = 38
box("FTop", -FR, FR, -35, 35, 174, 178, M_SHELL, bevel=0.8)
box("FRight", 34, FR, -35, 35, 4, 178, M_SHELL)
box("FRightLiner", 31, 34, -32, 31, 24, 174, M_LINER)
box("FBack", -FR, FR, 33, 35, 4, 178, M_SHELL)
box("FBackFoam", -26, FR, 31, 33, 24, 174, M_FOAM)
box("FBase", -FR, FR, -35, 35, 0, 4, M_SHEET)
box("FDivider", -FR, 31, -35, 31, 118, 124, M_FOAM)
box("FDividerLinerT", -FR, 31, -31, 17, 123.6, 124.2, M_LINER)
box("FFridgeFloor", -FR, 31, -35, 6, 22, 26, M_FOAM)
box("FFridgeFloorBack", -FR, 31, 6, 31, 24, 28, M_FOAM)
box("FMachineRoof", -FR, FR, 4, 31, 22, 24, M_SHEET)
box("FTopLiner", -FR, 31, -31, 31, 171, 174, M_LINER)
# freezer back panel (between the food space and the coil), x-ray on "behind"
PANEL = box("FBackPanel", -FR, 31, 15, 17, 124, 171, M_PANEL)
# doors (closed): freezer door hinged at the right front corner
DOORF = empty("FreezerHinge", (FR, -35, 0))
box("FDoorF", -FR - FR, 0, -5, 0, 124.5, 177.5, M_SHELL, parent=DOORF, bevel=0.8)
box("FDoorFGasket", -2 * FR + 1, -1, -0.6, 0.2, 125.5, 176.5, M_GASKET, parent=DOORF)
box("FDoorFHandle", -2 * FR + 4, -2 * FR + 7, -9, -5, 128, 150, M_SHELL, parent=DOORF, bevel=0.6)
box("FDoorR", -FR, FR, -40, -35, 4, 123.5, M_SHELL, bevel=0.8)
box("FDoorRHandle", -FR + 4, -FR + 7, -44, -40, 90, 118, M_SHELL, bevel=0.6)
def door_open(t):
    a = 0.0
    a += 95 * ease((t - c("open")) / 0.5) * (1 - ease((t - c("frost") - 0.2) / 0.6))
    return math.radians(a)
zrot(DOORF, door_open)
# the left side panel: solid in the hook + CTA, x-ray on "inside", gone (cutaway) from "without"
SIDE = box("FLeftSide", -FR - 0.5, -FR + 1.5, -35, 35, 4, 178, M_SIDE)
windows(SIDE, [(0.0, c("without") - 0.1), (c("follow") - 0.3, DUR)])
B_SIDE.inputs["Alpha"].default_value = 1.0
for t_, a_ in ((0.0, 1.0), (c("inside") - 0.05, 1.0), (c("inside") + 0.3, 0.07), (c("follow") - 0.35, 0.07), (c("follow") - 0.3, 1.0)):
    B_SIDE.inputs["Alpha"].default_value = a_; B_SIDE.inputs["Alpha"].keyframe_insert("default_value", frame=F(t_))
glow(B_SIDE, [(0.0, 0.0), (c("inside") - 0.05, 0.0), (c("inside") + 0.3, 0.6), (c("follow") - 0.35, 0.6), (c("follow") - 0.3, 0.0)])
# back panel x-ray: alpha 1 -> 0.25 on "behind", back to solid for the last beat (frost on the back wall), x-ray again on "buried"
B_PANEL.inputs["Alpha"].default_value = 1.0
for t_, a_ in ((0.0, 0.06), (c("inside") - 0.05, 1.0), (c("inside") + 0.3, 0.06), (c("so3") - 0.2, 0.06), (c("so3"), 1.0), (c("buried") - 0.1, 1.0), (c("buried") + 0.3, 0.06)):
    B_PANEL.inputs["Alpha"].default_value = a_; B_PANEL.inputs["Alpha"].keyframe_insert("default_value", frame=F(t_))
glow(B_PANEL, [(0.0, 0.15), (c("so3") - 0.2, 0.15), (c("so3"), 0.0), (c("buried") - 0.1, 0.0), (c("buried") + 0.3, 0.15)])
# fridge lamp + food
box("FLamp", -10, 10, -6, 4, 114, 118, M_INLIGHT)
for k, (x0, y0, z0, w_, d_, h_, m_) in enumerate(((-30, -28, 124.2, 18, 12, 7, M_FOODA), (-8, -28, 124.2, 16, 14, 8, M_FOODB), (12, -26, 124.2, 16, 12, 7, M_FOODC),
                                                 (-28, -10, 124.2, 14, 10, 6, M_FOODC))):
    box(f"FFood{k}", x0, x0 + w_, y0, y0 + d_, z0, z0 + h_, m_, bevel=0.8)
box("FShelf", -FR, 31, -31, 25, 70, 71, glass("ShelfGlass", (0.9, 0.95, 1.0), 0.05)[0])
for k, x in enumerate((-24, -12, 14)):
    cyl(f"FBottle{k}", 3.6, 26, (x, 12, 39), M_BOTTLE, seg=20)
box("FFoodR0", -30, -6, -20, -2, 71, 81, M_FOODB, bevel=0.8)
box("FFoodR1", 4, 26, -18, 4, 71, 79, M_FOODA, bevel=0.8)

# =====================================================================================================
# evaporator (behind the back panel): coil rows along x, fins, fan, heater under it, trough, sensor
# =====================================================================================================
CY = 24.0; ROWS = [128.5 + 6.0 * i for i in range(6)]          # tube rows z 128.5 .. 158.5
COIL_PTS = []
for i, z in enumerate(ROWS):
    xs = (-30, 28) if i % 2 == 0 else (28, -30)
    COIL_PTS += [(xs[0], CY, z), (xs[1], CY, z)]
COIL = pipe("ECoil", COIL_PTS, 1.0, M_COPPER)
for i in range(len(ROWS) - 1):     # U-bends
    xe = 28 if i % 2 == 0 else -30; s = 1 if i % 2 == 0 else -1
    pipe(f"ECoilBend{i}", [(xe, CY, ROWS[i] + 3.0 * (1 - math.cos(math.pi * k / 8))) if False else (xe + s * 3.0 * math.sin(math.pi * k / 8), CY, ROWS[i] + 3.0 * (1 - math.cos(math.pi * k / 8))) for k in range(9)], 1.0, M_COPPER)
FINS = []
for k in range(22):
    x = -29 + k * 2.7
    FINS.append(box(f"EFin{k}", x - 0.12, x + 0.12, 18.5, 29.5, 126, 162, M_ALU))
# frost: a thicker white sleeve around every tube row (bevel depth grows / melts)
FROST = []
def frost_r(t):
    r = 0.0
    r += 0.9 * ease((t - c("without")) / 1.2) * (1 - ease((t - c("keep")) / 0.6))            # hook: fast-forward
    r += 2.6 * ease((t - c("ice")) / 0.3) * (1 - ease((t - c("keep")) / 0.6))                 # the solid block
    r += 1.6 * ease((t - c("moisture")) / 1.6)                                                 # door-open frost
    r += 1.7 * ease((t - c("frost2")) / 1.0)                                                   # the blanket
    r -= 3.3 * ease((t - c("melts") + 0.1) / 2.4)                                              # defrost melts it
    r += 3.4 * ease((t - c("frost4")) / 3.0)                                                   # the broken one: buried
    return max(0.0, r)
for i, z in enumerate(ROWS):
    o = pipe(f"EFrost{i}", [(-31, CY, z), (29, CY, z)], 1.05, M_FROST); FROST.append(o)
    cu = o.data
    for fr in range(1, FRAMES + 1, 3):
        cu.bevel_depth = 1.05 + frost_r((fr - 1) / FPS); cu.keyframe_insert("bevel_depth", frame=fr)
    linearize(cu)
# fins turn frosty white with the frost
color_keys(bsdf_of(M_ALU), [(0.0, (0.75, 0.78, 0.8)), (c("moisture"), (0.75, 0.78, 0.8)), (c("frost"), (0.95, 0.97, 1.0)), (c("melts"), (0.95, 0.97, 1.0)),
                            (c("away") + 1.0, (0.75, 0.78, 0.8)), (c("frost4"), (0.75, 0.78, 0.8)), (c("buried"), (0.95, 0.97, 1.0))])
# solid ice block around the whole coil (hook + the end)
ICE = box("EIceBlock", -33, 31, 17.5, 30.5, 124.5, 165, M_ICE, bevel=1.5)
windows(ICE, [(c("solid") - 0.1, c("keep")), (c("buried") - 0.05, DUR)])
glow(B_ICE, [(0.0, 0.0), (c("block") - 0.05, 0.0), (c("block") + 0.2, 0.12), (c("keep"), 0.0), (c("buried"), 0.0), (c("buried") + 0.3, 0.12)])
# frost crystals scattered on a sheet over the coil face (Geometry Nodes scatter), visible while frosted
M_FILM, _ = mat("FrostFilm", (0.92, 0.96, 1.0), 0.85, alpha=0.0)
FSHEET = box("EFrostSheet", -31, 29, 17.8, 18.0, 126, 162, M_FILM); FSHEET.hide_render = True
CRYSTAL = sphere("FrostCrystal", 0.22, M_FROST, (0, 0, -500), sub=1)
fx.scatter(FSHEET, CRYSTAL, density=0.6, scale_min=0.4, scale_max=1.3, seed=7)
def fsheet_vis():
    FSHEET.hide_render = False
    windows(FSHEET, [(c("frost"), c("away") + 0.6), (c("frost4") + 0.5, DUR)])
fsheet_vis()
# fan at the top of the evaporator space, blowing into the freezer (axis = y)
FAN = empty("EFan", (0, 18.5, 166))
cyl("EFanHub", 2.0, 2.0, (0, 0, 0), M_FANB, parent=FAN, seg=20, axis="Y")
for k in range(5):
    b_ = box(f"EFanBlade{k}", -0.4, 0.4, -0.3, 0.3, 1.5, 4.5, M_FANB, parent=FAN); b_.rotation_euler = (0, math.radians(72 * k), 0)
box("EFanShroud", -6, 6, 16.9, 17.2, 160, 172, M_FANB)
def fan_speed(t):
    on = 1.0 - ease((t - c("stop") + 0.2) / 0.8) + ease((t - c("freezing")) / 1.0)
    return 14.0 * min(1.0, max(0.0, on))
ang = 0.0; vals = []
for t in TS:
    ang += fan_speed(t) / FPS; vals.append(ang)
FAN.rotation_mode = "XYZ"; bake(FAN, "rotation_euler", 1, vals)
# defrost heater: a rod under the bottom row + its glow
HEAT = pipe("EHeater", [(-31, CY, 125.8), (29, CY, 125.8)], 0.85, M_HEAT)
pipe("EHeaterLeadL", [(-31, CY, 125.8), (-34, CY, 125.8), (-34, CY, 131)], 0.35, M_SHEET)
glow(B_HEAT, [(0.0, 0.0), (c("heater") - 0.05, 0.0), (c("heater") + 0.15, 22.0), (c("without") - 0.1, 22.0), (c("without") + 0.2, 0.0),
              (c("switches2") - 0.05, 0.0), (c("switches2") + 0.25, 30.0), (c("off") - 0.05, 30.0), (c("off") + 0.25, 0.0)])
HL, HLD = point("HeaterLight", (0, CY - 3, 127), 0.0, (1.0, 0.4, 0.12), radius=4)
for t_, e_ in ((0.0, 0.0), (c("heater") - 0.05, 0.0), (c("heater") + 0.15, 2.5e4), (c("without") - 0.1, 2.5e4), (c("without") + 0.2, 0.0),
               (c("switches2") - 0.05, 0.0), (c("switches2") + 0.25, 3.5e4), (c("off") - 0.05, 3.5e4), (c("off") + 0.25, 0.0)):
    HLD.energy = e_; HLD.keyframe_insert("energy", frame=F(t_))
# trough under the heater, sloping toward the drain at x = -30
TROUGH = box("ETrough", -33, 31, 17.2, 30.8, 124.2, 124.8, M_TRAY)
box("ETroughLipF", -33, 31, 17.2, 17.8, 124.2, 124.9, M_TRAY); box("ETroughLipB", -33, 31, 30.2, 30.8, 124.2, 126.0, M_TRAY)
# sensor clipped to the coil (red while cold, green once above freezing)
SENS = cyl("ESensor", 1.3, 4.0, (22, 17.9, 131.0), M_SENS, seg=16, axis="X")
B_SENS.inputs["Emission Strength"].default_value = 0.0
glow(B_SENS, [(0.0, 0.0), (c("sensor") - 0.1, 0.0), (c("sensor") + 0.15, 8.0), (c("follow") - 0.3, 8.0), (c("follow") - 0.2, 0.0)])
ecolor_keys(B_SENS, [(0.0, RED), (c("above") - 0.05, RED), (c("freezing"), GREEN)])
ring_burst("ESensorRing", (22, 17.3, 131.0), [c("sensor"), c("freezing")], R0=1, R1=10, dur=0.6, m_=M_GREENR, axis="Y")

# =====================================================================================================
# drain path: trough -> drain tube inside the back wall (x = -30, y = 32) -> pan in the machine compartment
# =====================================================================================================
DRAIN = [(-30, 26, 124.5), (-31, 32, 121), (-31, 32, 30), (-29, 28, 21), (-22, 24, 8)]
pipe("EDrainTube", DRAIN[1:4], 2.0, M_TUBE)
PATHG = pipe("EDrainGlow", DRAIN, 0.9, M_PATH); no_shadow(PATHG)
glow(B_PATH, [(0.0, 0.0), (c("water") - 0.05, 0.0), (c("water") + 0.3, 6.0), (c("warm2") + 0.5, 6.0), (c("warm2") + 1.0, 0.0)])
PAN = box("MPan", -35, -6, 9, 33, 3.6, 9, M_PAN, bevel=0.4)
box("MPanIn", -34, -7, 10, 32, 4.2, 9.2, M_LINER)
PW_ = box("MPanWater", -33.5, -7.5, 10.5, 31.5, 4.4, 7.0, M_POOL); set_origin(PW_, (-20, 21, 4.4))
def pan_level(t):
    return max(0.02, 0.15 + 0.85 * ease((t - c("pan") + 0.2) / 1.0) - 0.83 * ease((t - c("dries")) / 2.4))
bake_scale(PW_, lambda t: (1, 1, pan_level(t)))
COMP = cyl("MCompressor", 8.5, 15, (15, 21, 12.5), M_COMP, seg=32)
cyl("MCompressorDome", 8.5, 4, (15, 21, 21.5), M_COMP, seg=32, r2=5)
pipe("MLineA", [(15, 21, 22), (20, 30, 22), (32, 32, 40), (32, 32, 120), (28, 26, 128.5)], 0.6, M_COPPER)
pipe("MLineB", [(22, 15, 18), (30, 12, 14), (34, 30, 10)], 0.5, M_COPPER)
for k in range(6):
    pipe(f"MCondenser{k}", [(-36 + 12 * k, 34.2, 5), (-36 + 12 * k, 34.2, 100)], 0.5, M_SHEET)
def comp_shake(t):
    run = 1.0 - ease((t - c("stop") + 0.2) / 0.5) + ease((t - c("freezing")) / 0.6)
    run = min(1.0, max(0.0, run)); return (0, 0, 0.12 * run * math.sin(t * 2 * math.pi * 19))
bake_loc(COMP, comp_shake)

# =====================================================================================================
# air + water motion
# =====================================================================================================
COLD = [(0, 17, 166), (0, -6, 164), (-6, -24, 150), (-4, -26, 128)]
beads("AirCold", COLD, 8, 0.9, M_COLD, [(c("fan") - 0.1, c("but") - 0.1), (c("freezing") + 0.3, c("so3") - 0.2)], 60.0)
COLD2 = [(0, 12, 122), (0, 8, 100), (-4, -10, 80), (-4, -26, 60)]
beads("AirColdFridge", COLD2, 6, 0.9, M_COLD, [(c("chill"), c("but") - 0.1)], 55.0)
for k in range(5):
    y0 = -90 - 8 * k
    beads(f"AirWarm{k}", [(-26 + 13 * k, y0, 160 - 4 * k), (-24 + 12 * k, -30, 150), (-20 + 10 * k, 8, 140)], 3, 1.8, M_WARM, [(c("warm") - 0.1, c("frost") + 0.4)], 70.0)
BLOCKED = []
for k in range(4):
    BLOCKED += beads(f"AirBlocked{k}", [(-20 + 12 * k, 8, 168), (-20 + 12 * k, 14, 160)], 1, 1.1, M_BLOCK, [(c("push"), c("so") - 0.1)], 12.0, once=True)
ring_burst("EBlockRing", (0, 16, 160), [c("cant2")], R0=2, R1=26, dur=0.6, m_=M_REDRING, axis="Y")
# melt drips from the coil onto the heater, then along the trough into the drain
for k in range(8):
    x = -28 + 7.5 * k
    beads(f"Drip{k}", [(x, CY, 128.0), (x, CY, 126.5)], 2, 0.55, M_WATER, [(c("melts"), c("a8"))], 7.0 + 0.6 * k)
beads("DrainFlow", DRAIN, 10, 0.8, M_WATER, [(c("water") - 0.1, c("warm2") + 0.8)], 55.0)
for k in range(5):
    beads(f"TroughFlow{k}", [(25 - 11 * k, CY, 125.0), (-30, 26, 124.9)], 1, 0.6, M_WATER, [(c("water") - 0.1, c("drain"))], 30.0)
# rigid body: frost chunks break off the coil on "melts" and fall into the trough
CHUNKS = []
rnd = random.Random(30)
for k in range(8):
    o = sphere(f"IceChunk{k}", rnd.uniform(0.9, 1.5), M_FROST, (-26 + 7 * k, CY + rnd.uniform(-2, 2), 129.5 + rnd.uniform(0, 4)), sub=1)
    o.scale = (1.3, 0.8, 0.7); CHUNKS.append(o)
fx.rigid(CHUNKS, passive=[TROUGH], mass=0.05, friction=0.5, bounce=0.15)
for o in CHUNKS: windows(o, [(c("melts") - 0.1, c("sensor"))])
for o in CHUNKS:
    if o.rigid_body:
        o.rigid_body.kinematic = True; o.keyframe_insert("rigid_body.kinematic", frame=1); o.keyframe_insert("rigid_body.kinematic", frame=F(c("melts")))
        o.rigid_body.kinematic = False; o.keyframe_insert("rigid_body.kinematic", frame=F(c("melts")) + 1); linearize(o)
# frost creeping over the inside of the back panel (the sign it's broken)
M_WFROST, B_WFROST = mat("WallFrost", (1.0, 1.0, 1.0), 0.9, emit_rgb=(0.8, 0.92, 1.0)); B_WFROST.inputs["Emission Strength"].default_value = 0.6
WALLF = box("PanelFrost", -FR, 31, 14.0, 15.0, 124.2, 171, M_WFROST); set_origin(WALLF, (-3, 14.5, 124.2))
WCRY = sphere("WallCrystal", 0.35, M_WFROST, (0, 0, -520), sub=1)
fx.scatter(WALLF, WCRY, density=0.08, scale_min=0.5, scale_max=1.8, seed=17)
windows(WALLF, [(c("frost4") - 0.1, c("buried") - 0.1)])
bake_scale(WALLF, lambda t: (max(0.02, ease((t - c("frost4")) / 2.2)), 1, max(0.02, ease((t - c("frost4") + 0.2) / 2.4))))
ring_burst("EOneSign", (-2, 13.5, 148), [c("one"), c("one2")], R0=3, R1=30, dur=0.6, m_=M_REDRING, axis="Y")
# fridge lamp colour: cool -> warm (the fridge slowly gets warm)
ecolor_keys(B_INLIGHT, [(0.0, (0.85, 0.95, 1.0)), (c("slowly2"), (0.85, 0.95, 1.0)), (c("warm3") + 0.3, (1.0, 0.45, 0.2))])
FL, FLD = point("FridgeInsideLight", (0, -5, 100), 1.2e4, (0.8, 0.92, 1.0), radius=10)
for t_, col in ((0.0, (0.8, 0.92, 1.0)), (c("slowly2"), (0.8, 0.92, 1.0)), (c("warm3") + 0.3, (1.0, 0.42, 0.18))):
    FLD.color = col; FLD.keyframe_insert("color", frame=F(t_))

# =====================================================================================================
# world + lights (night kitchen: interior HDRI as light only, one key, a warm pendant, the fridge's own lamp)
# =====================================================================================================
fx.hdri("interior", strength=0.35, show_background=False)
area("Key", (-260, -260, 260), 220, 1.6e5, (1.0, 0.95, 0.9), (0, 0, 120))
area("Fill", (-300, 120, 140), 200, 5.0e4, (0.75, 0.85, 1.0), (0, 20, 110))
area("CutKey", (-160, 10, 150), 90, 8.0e4, (0.95, 0.97, 1.0), (0, 22, 140))
area("CoilKey", (-60, -10, 190), 60, 2.5e4, (0.9, 0.95, 1.0), (0, 24, 145))
area("MachineKey", (-140, -30, 20), 80, 2.5e4, (1.0, 0.95, 0.9), (-10, 22, 10))
point("Pendant", (120, -60, 240), 4.0e4, (1.0, 0.78, 0.5), radius=8)
fx.glare(threshold=1.0, strength=0.4, size=7)
# steam puffs where the drips hit the hot heater (sizzle) and wisps over the drying pan
ST = box("SteamEmitter", -28, 28, CY - 1.5, CY + 1.5, 127.0, 127.3, M_BACK); no_shadow(ST)
PS1 = fx.particles(ST, "dust", F(c("sizzling")), F(c("a8")), count=900)
PE = box("PanSteamEmitter", -32, -9, 12, 30, 7.2, 7.4, M_BACK); no_shadow(PE)
PS2 = fx.particles(PE, "dust", F(c("warm2")), F(c("so3")), count=500)
for mod_, vel in ((PS1, 18.0), (PS2, 10.0)):
    try:
        ps = mod_.particle_system.settings; ps.particle_size = 0.45; ps.normal_factor = vel; ps.effector_weights.gravity = -0.02; ps.lifetime = 30; ps.factor_random = 0.6
        m_ = ps.instance_object.data.materials[0]; b_ = m_.node_tree.nodes.get("Principled BSDF")
        b_.inputs["Base Color"].default_value = (0.92, 0.95, 1.0, 1); b_.inputs["Alpha"].default_value = 0.5
    except Exception as e: print("[fx] steam tune skipped", e)

# =====================================================================================================
# camera (shots: (t, loc, target, lens[, "cut"]))
# =====================================================================================================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
TGT = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(TGT)
tc_ = cam.constraints.new("TRACK_TO"); tc_.target = TGT; tc_.track_axis = "TRACK_NEGATIVE_Z"; tc_.up_axis = "UP_Y"
cam_d.clip_start = 0.5; cam_d.clip_end = 80000
W_CTA = c("follow") - 0.3
SHOTS = [
    (0.0, (-150, -290, 150), (0, 0, 118), 30),                                          # hook: the fridge at night
    (c("itself"), (-115, -200, 150), (0, 10, 135), 34),
    (c("without") - 0.1, (-95, -55, 150), (0, 22, 145), 32, "cut"),                     # coil -> block of ice
    (c("keep") - 0.1, (-85, -48, 150), (0, 20, 146), 34),                               # open loop
    (c("behind") - 0.1, (-180, -70, 150), (0, 10, 140), 28, "cut"),                     # the freezer cut open
    (c("a4") - 0.1, (-110, -25, 160), (0, 20, 152), 30),
    (c("fan") - 0.1, (-70, -12, 170), (0, 18, 163), 34, "cut"),                         # fan
    (c("chill") - 0.1, (-190, -90, 120), (0, 0, 110), 25, "cut"),                       # cold air to the food
    (c("but") - 0.1, (-170, -230, 160), (0, -10, 148), 28, "cut"),                      # the door opens
    (c("moisture") - 0.1, (-85, -40, 148), (0, 22, 145), 34, "cut"),                    # frost grows
    (c("frost2") - 0.1, (-80, -35, 150), (0, 22, 146), 34),
    (c("push") - 0.3, (-80, -30, 166), (0, 16, 158), 34, "cut"),                        # air can't get through
    (c("so") - 0.1, (-330, -40, 100), (0, 12, 95), 26, "cut"),                          # the whole fridge pauses
    (c("and5") - 0.1, (-70, -20, 133), (0, 24, 127), 32, "cut"),                        # the heater
    (c("melts") - 0.1, (-80, -30, 140), (0, 24, 136), 30),
    (c("that3") - 0.1, (-75, 2, 135), (-12, 24, 126.5), 40, "cut"),                     # sizzle macro
    (c("a8") - 0.1, (-50, -18, 160), (18, 18, 132), 34, "cut"),                       # sensor
    (c("the16") - 0.1, (-150, -40, 100), (-28, 30, 75), 22, "cut"),                       # water path down the back
    (c("pan") - 0.3, (-120, -20, 40), (-5, 22, 10), 26, "cut"),                        # pan by the compressor
    (c("so2"), (-105, -15, 36), (-5, 22, 10), 28),
    (c("so3") - 0.1, (-110, -20, 150), (0, 13, 148), 30, "cut"),                         # frost on the back wall
    (c("while") - 0.1, (-150, -110, 110), (0, 0, 95), 26, "cut"),                       # fridge gets warm
    (c("the21") - 0.1, (-85, -45, 148), (0, 22, 145), 34, "cut"),                       # buried in ice
    (W_CTA, (-180, -320, 150), (0, 0, 110), 28, "cut"),                                 # CTA: the fridge in the kitchen
    (DUR, (-260, -450, 160), (0, 0, 110), 26),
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
print("[fx] fluid not used: the meltwater is a few drops and a thin film in a trough; a Mantaflow liquid would not read at this scale (drips are animated beads)")
if "--no-rigid-bake" in ARGS: print("[fx] bake_rigid deferred")
else: fx.bake_rigid(max(1, F(c("melts")) - 3), min(FRAMES, F(c("sensor")) + 2))

# ---------- export cues (hero_from_scene.py stops here) ----------
# ================= export =================
AP = {"f_freezer": (-20, -20, 150), "f_heater_hook": (-20, CY - 1, 125.8), "x_coil": (-12, CY - 4, 147), "x_fins": (14, 18.5, 156), "x_fan": (0, 17, 166),
      "x_frost": (-16, CY - 3, 153), "x_door": (-38, -38, 150), "x_heater": (-18, CY - 1, 125.8), "x_trough": (-26, 18, 124.8), "x_sensor": (22, 17.5, 131.0),
      "x_drain": (-31, 32, 80), "x_pan": (-20, 12, 8), "x_comp": (15, 13, 16), "x_backwall": (-4, 14.2, 150), "x_fridge": (-10, -10, 85), "x_ice": (-20, 17.5, 145)}
anchors = {k: [] for k in AP}
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr)
    for k, p_ in AP.items():
        p = world_to_camera_view(scene, cam, Vector(p_))
        anchors[k].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4], "heater_hook": round(c("heater"), 3), "xray": round(c("inside"), 3), "ice": round(c("block"), 3),
          "fan": round(c("fan"), 3), "door": round(c("open"), 3), "warm": round(c("warm"), 3), "frost": round(c("frost"), 3), "blanket": round(c("blanket"), 3),
          "blocked": round(c("cant2"), 3), "stop": round(c("stop"), 3), "heat_on": round(c("switches2"), 3), "melt": round(c("melts"), 3), "sizzle": round(c("sizzling"), 3),
          "drip": round(c("dripping"), 3), "heat_off": round(c("off"), 3), "restart": round(c("freezing"), 3), "flow": round(c("water"), 3), "pan": round(c("pan"), 3),
          "dry": round(c("dries"), 3), "creep": round(c("frost4"), 3), "warm_fridge": round(c("warm3"), 3), "buried": round(c("buried"), 3), "cta": round(W_CTA, 3)}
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
