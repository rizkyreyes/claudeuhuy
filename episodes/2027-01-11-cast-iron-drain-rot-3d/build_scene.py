# Why old cast iron drains rot from the bottom up (3d-134): "Old cast iron drains rot from the inside, and they start at the bottom."
# Set (1 unit = 1 cm): a house section. Concrete basement slab (top z = 0) over soil; the main drain (cast iron, enlarged ~1.6x for
#   readability: r_out 9) runs along X under the slab at z = PZ, cut in half along its axis (back half y >= 0 shown, front half only for the
#   POV shot inside the pipe). The bottom (invert) is built as short segments: inner layer (rusts, thins via a shape key) + outer skin
#   (paper thin, segments vanish = holes). Soil cut face at y = 0 with boolean pockets (leak pocket, washout void). Room above: back wall,
#   a shower drain (signs: backing up, smell, damp spot, bugs). Cleanout riser at x = 80 for the sewer camera.
# Generic, no brands, no people, no numerals in 3D.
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
random.seed(134)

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
def no_shadow(o):
    try: o.visible_shadow = False
    except Exception: pass
    return o
def pipe(name, pts, r, m_): return curve_obj(name, [tuple(p) for p in pts], r, m_)
def helix(name, r, z0, z1, turns, wire_r, m_, n=220):
    return curve_obj(name, [(r * math.cos(2 * math.pi * turns * i / n), r * math.sin(2 * math.pi * turns * i / n), z0 + (z1 - z0) * i / n) for i in range(n + 1)], wire_r, m_)
def lkeys(d_, keys):
    for t_, e_ in keys: d_.energy = e_; d_.keyframe_insert("energy", frame=F(t_))

# =====================================================================================================
# layout + timing
# =====================================================================================================
PZ = -55.0                          # pipe axis height
RIN, RMID, ROUT = 7.6, 8.65, 9.0    # inner surface, inner layer / outer skin boundary, outside
RTHIN = RMID - 0.12                 # inner surface after channel rot (paper thin)
PINV = 0.32 * math.pi               # invert = phi 0..PINV (phi from the bottom)
X0, X1 = -330.0, 330.0
SEGS = [(X0, -20.0)] + [(-20.0 + 4 * i, -16.0 + 4 * i) for i in range(20)] + [(60.0, X1)]
HOLES = [6, 7, 8, 14, 15]           # segment indices that fall out (x 0..12 and 32..40)
DX, DY = 80.0, 150.0                # shower drain in the room
T_RESET = c("in") - 0.02            # end of the hook flash-forward: a sound pipe again
T_NEW = c("new") - 0.05             # old pipe swapped for new pipe
W_CTA = c("follow") - 0.3

# rot state over time
def rot_amt(t):        # 0 sound -> 1 paper thin
    if t < T_RESET: return 1.0
    return ease((t - c("slowly")) / (c("groove") + 0.3 - c("slowly")))
def rust_amt(t):       # colour + lumps
    if t < T_RESET: return 1.0
    return ease((t - c("rusts")) / (c("lumps") - c("rusts")))
def hole_open(t): return (c("goes") <= t < T_RESET) or (t >= c("gone"))

# =====================================================================================================
# materials
# =====================================================================================================
def insert_mix(m_, rgb, keys, blend="MIX"):
    """Put a colour mix between the scan colour and the BSDF; factor keyed over time."""
    nt = m_.node_tree; b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    lk = b.inputs["Base Color"].links
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = blend
    mx.inputs["B"].default_value = (*rgb, 1)
    if lk: nt.links.new(lk[0].from_socket, mx.inputs["A"])
    else: mx.inputs["A"].default_value = b.inputs["Base Color"].default_value
    nt.links.new(mx.outputs["Result"], b.inputs["Base Color"])
    for t_, v in keys: mx.inputs["Factor"].default_value = v; mx.inputs["Factor"].keyframe_insert("default_value", frame=F(t_))
    return mx
M_SOIL = pbr("brown_mud_02", 1.2, 0.35, "Soil", bright=1.15)
M_SLAB = pbr("concrete_floor_worn_001", 0.8, 0.3, "Slab", bright=1.05)
M_WALL = pbr("rough_plaster_03", 0.8, 0.3, "Wall", bright=0.95)
M_IRON = pbr("rusty_metal_02", 2.0, 0.3, "CastIron", bright=0.5)           # old pipe, outside + upper inside
insert_mix(M_IRON, (0.07, 0.07, 0.075), [(0, 0.6)])                          # mostly dark iron: the top "still looks fine"
B_IRON = bsdf_of(M_IRON); B_IRON.inputs["Emission Color"].default_value = (*CYAN, 1)
M_INV = pbr("rusty_metal_02", 2.5, 0.5, "Invert", bright=1.0)              # bottom inner layer: dark iron -> rust
B_INV = bsdf_of(M_INV); B_INV.inputs["Emission Color"].default_value = (*RED, 1)
insert_mix(M_INV, (0.07, 0.07, 0.075), [(0, 0.0), (T_RESET, 0.0), (T_RESET + 0.04, 0.85), (c("rusts"), 0.85), (c("lumps"), 0.0)])
M_SKIN, B_SKIN = mat("OuterSkin", (0.12, 0.08, 0.06), 0.6, metallic=0.4, emit_rgb=RED)
M_RUST, _ = mat("RustLump", (0.42, 0.17, 0.06), 0.85, metallic=0.1)
M_GHOST, B_GHOST = mat("Invisible", (0, 0, 0), 1.0, alpha=0.0)
M_WATER, B_WATER = mat("Wastewater", (0.22, 0.17, 0.1), 0.05, emit_rgb=(0.75, 0.6, 0.25), alpha=0.35)
M_DROP, B_DROP = mat("Drip", (0.35, 0.28, 0.18), 0.1, emit_rgb=(0.6, 0.45, 0.25)); B_DROP.inputs["Emission Strength"].default_value = 0.6
M_GUNK, _ = mat("Gunk", (0.16, 0.11, 0.06), 0.9)
M_PVC, B_PVC = mat("NewPipe", (0.92, 0.92, 0.9), 0.35, emit_rgb=GOLD)
M_LINER, B_LINER = mat("Liner", (0.3, 0.75, 0.9), 0.3, emit_rgb=CYAN, alpha=0.75)
M_PATCH, B_PATCH = mat("Patch", (0.55, 0.57, 0.6), 0.3, metallic=1.0, emit_rgb=GOLD)
M_STEEL, _ = mat("Steel", (0.78, 0.8, 0.82), 0.22, metallic=1.0)
M_LENS, B_LENS = emat("Lens", CYAN, 0.0)
M_CABLE, _ = mat("Cable", (0.85, 0.6, 0.1), 0.5)
M_HOLE, _ = mat("DrainHole", (0.01, 0.01, 0.01), 0.9)
M_DIRTY, _ = mat("DirtyWater", (0.32, 0.24, 0.13), 0.05, alpha=0.85)
M_DAMP, _ = mat("Damp", (0.05, 0.045, 0.04), 0.25)
M_SMELL, B_SMELL = mat("Smell", (0.4, 0.9, 0.3), 0.5, emit_rgb=(0.45, 1.0, 0.35), alpha=0.3); B_SMELL.inputs["Emission Strength"].default_value = 1.5
M_BUG, _ = mat("Bug", (0.07, 0.035, 0.015), 0.12, metallic=0.4)
M_CRACK, _ = mat("Crack", (0.02, 0.02, 0.02), 0.9)
M_BACK, _ = mat("Backdrop", (0.012, 0.013, 0.016), 0.9)
glow(B_IRON, [(0, 0), (c("main") - 0.05, 0), (c("main") + 0.2, 1.5), (c("buried") + 0.3, 1.2), (c("slab"), 0), (c("top") - 0.05, 0), (c("top") + 0.25, 1.2), (c("fine") + 0.4, 1.2), (c("while"), 0)])
glow(B_INV, [(0, 0), (c("bottom2") - 0.1, 0), (c("bottom2") + 0.15, 1.5), (c("goes") + 0.6, 0), (c("bottom5") - 0.1, 0), (c("bottom5") + 0.2, 1.0),
             (c("first") + 0.3, 0), (c("bottom6") - 0.05, 0), (c("bottom6") + 0.2, 1.5), (c("gone") + 0.5, 1.5), (c("now"), 0)])
glow(B_WATER, [(0, 0.06), (c("acidic") - 0.05, 0.06), (c("acidic") + 0.25, 1.2), (c("faster") + 0.5, 1.2), (c("so2") + 0.2, 0.06)])
ecolor_keys(B_WATER, [(0, (0.75, 0.6, 0.25)), (c("acidic") - 0.05, (0.75, 0.6, 0.25)), (c("acidic") + 0.1, (0.75, 0.95, 0.2)), (c("so2") + 0.2, (0.75, 0.6, 0.25))])
glow(B_PVC, [(0, 0), (T_NEW, 0), (T_NEW + 0.2, 1.0), (c("follow"), 0)])
glow(B_LINER, [(0, 0), (c("liner") - 0.05, 0), (c("liner") + 0.2, 1.2), (T_NEW, 0.5)])
glow(B_PATCH, [(0, 0), (c("patch") - 0.05, 0), (c("patch") + 0.2, 1.5), (c("liner"), 0.3)])
glow(B_LENS, [(0, 6.0)])
# wet soil: darker + shinier inside a growing blob around the leak (object coords of WetEmpty, scaled over time)
WET = empty("WetEmpty", (24, 0, PZ - 14))
def wet_scale(t):
    if t < c("goes"): return 0.01
    if t < T_RESET: return 0.01 + 26 * ease((t - c("goes") - 0.3) / 2.5)
    if t < c("now"): return 0.01
    return 0.01 + 60 * ease((t - c("now") - 0.2) / 6.0)
bake_scale(WET, lambda t: (lambda s: (s * 1.2, s, s * 0.8))(wet_scale(t)))
def add_wet(m_):
    nt = m_.node_tree; N = nt.nodes; Lk = nt.links.new; b = next(n for n in N if n.type == "BSDF_PRINCIPLED")
    tc = N.new("ShaderNodeTexCoord"); tc.object = WET
    ln = N.new("ShaderNodeVectorMath"); ln.operation = "LENGTH"; Lk(tc.outputs["Object"], ln.inputs[0])
    mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.6; mr.inputs["From Max"].default_value = 1.0
    mr.inputs["To Min"].default_value = 0.85; mr.inputs["To Max"].default_value = 0.0; Lk(ln.outputs["Value"], mr.inputs["Value"])
    lk = b.inputs["Base Color"].links
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs["B"].default_value = (0.3, 0.26, 0.22, 1)
    Lk(lk[0].from_socket, mx.inputs["A"]); Lk(mr.outputs["Result"], mx.inputs["Factor"]); Lk(mx.outputs["Result"], b.inputs["Base Color"])
    rr = b.inputs["Roughness"].links
    if rr:
        mn = N.new("ShaderNodeMath"); mn.operation = "MULTIPLY_ADD"; mn.inputs[1].default_value = -0.6
        Lk(mr.outputs["Result"], mn.inputs[1]); mn.inputs[1].default_value = -0.6
        mm = N.new("ShaderNodeMath"); mm.operation = "MULTIPLY"; mm.inputs[1].default_value = -0.6; Lk(mr.outputs["Result"], mm.inputs[0])
        ad = N.new("ShaderNodeMath"); ad.operation = "ADD"; Lk(rr[0].from_socket, ad.inputs[0]); Lk(mm.outputs[0], ad.inputs[1])
        Lk(ad.outputs[0], b.inputs["Roughness"])
add_wet(M_SOIL)

# =====================================================================================================
# pipe geometry (side = +1 back half, -1 front half)
# =====================================================================================================
def ppt(x, r, phi, side): return (x, side * r * math.sin(phi), PZ - r * math.cos(phi))
def sector(name, x0, x1, r0, r1, p0, p1, side, m_, n=10, mats=None):
    """Solid annular sector around the pipe axis, from x0 to x1, radius r0..r1, angle p0..p1 (from the bottom)."""
    bm = bmesh.new(); rings = []
    for x in (x0, x1):
        ring = [bm.verts.new(ppt(x, r1, p0 + (p1 - p0) * i / n, side)) for i in range(n + 1)]
        ring += [bm.verts.new(ppt(x, r0, p1 - (p1 - p0) * i / n, side)) for i in range(n + 1)]
        rings.append(ring)
    A, B = rings; m = len(A)
    bm.faces.new(A[::-1]); bm.faces.new(B)
    for j in range(m): bm.faces.new([A[j], A[(j + 1) % m], B[(j + 1) % m], B[j]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = mesh_obj(name, bm, mats or m_)
    return o
def thin_key(o):
    """Shape key 'thin': inner-surface verts (radius RIN) move out to RTHIN."""
    o.shape_key_add(name="Basis"); k = o.shape_key_add(name="thin")
    for v, kv in zip(o.data.vertices, k.data):
        d = Vector((0, v.co.y, v.co.z - PZ)); r = d.length
        if abs(r - RIN) < 0.05 and r > 0: kv.co = Vector((v.co.x, 0, PZ)) + d * (RTHIN / r)
    return k
OLD = []          # every old-pipe object (hidden when the new pipe goes in)
SIDE_OBJS = {1: [], -1: []}
SEG_OBJS = {1: [], -1: []}
for side in (1, -1):
    up = sector(f"PipeUpper{side}", X0, X1, RIN, ROUT, PINV, math.pi, side, M_IRON, n=28); SIDE_OBJS[side].append(up)
    for i, (a, b) in enumerate(SEGS):
        inner = sector(f"InvIn{side}_{i}", a, b, RIN, RMID - 0.02, 0.0, PINV, side, M_INV, n=10)
        thin_key(inner)
        skin = sector(f"InvSkin{side}_{i}", a, b, RMID, ROUT, 0.0, PINV, side, M_SKIN, n=10)
        SEG_OBJS[side].append((inner, skin)); SIDE_OBJS[side] += [inner, skin]
# all thin keys follow the first one (driver-free: same baked values)
_vals = [rot_amt(t) for t in TS]
for side in (1, -1):
    for i, (inner, skin) in enumerate(SEG_OBJS[side]):
        bake_scalar(inner.data.shape_keys, 'key_blocks["thin"].value', _vals)
# sockets (bell ends) every ~150 cm on the outside, back half only
for xs in (-240, -90, 150, 290):
    SIDE_OBJS[1].append(sector(f"Hub{xs}", xs, xs + 9, ROUT - 0.1, ROUT + 1.6, 0.0, math.pi, 1, M_IRON, n=24))
OLD = SIDE_OBJS[1] + SIDE_OBJS[-1]

# rust lumps: Geometry Nodes scatter on a curved bed that rises out of the wall as the rust grows (both sides)
LUMP = sphere("RustLumpSrc", 0.55, M_RUST, (0, 0, -900), sub=1); LUMP.scale = (1.4, 1.0, 0.7)
BEDS = []
for side in (1, -1):
    bed = sector(f"RustBed{side}", -160, 170, RIN - 0.01, RIN, 0.02, PINV - 0.03, side, M_GHOST, n=10)
    set_origin(bed, (0, 0, PZ))
    def bed_s(t):
        r_in = RIN + (RTHIN - RIN) * rot_amt(t); e = rust_amt(t)
        return (r_in + 0.9 * (1 - e) - 0.15 * e) / RIN
    bake_scale(bed, lambda t: (1.0, bed_s(t), bed_s(t)))
    fx.scatter(bed, LUMP, density=0.5, scale_min=0.5, scale_max=1.5, seed=7 + side)
    BEDS.append(bed); OLD.append(bed)

# visibility of the old pipe: front half only for the POV shot; holes; swap to the new pipe
W_POV = (c("channel2") - 0.1, c("then") - 0.1)
for side in (1, -1):
    win_all = [(0, T_NEW)] if side == 1 else [W_POV]
    hole_objs = {id(o) for i in HOLES for o in SEG_OBJS[side][i]}
    for o in SIDE_OBJS[side]:
        if id(o) not in hole_objs: windows(o, win_all)
    windows(BEDS[0 if side == 1 else 1], win_all)
    for i in HOLES:
        inner, skin = SEG_OBJS[side][i]
        w = [(0, c("goes")), (T_RESET, c("gone"))] if side == 1 else []
        for o in (inner, skin): windows(o, w)
# chunks that fall out of the bottom on "gone" (rigid), and a pocket washed out under them
CHUNKS = []
for i in HOLES:
    inner, skin = SEG_OBJS[1][i]
    for o in (inner, skin):
        ch = o.copy(); ch.data = o.data.copy(); ch.animation_data_clear(); CL.objects.link(ch)
        try: ch.shape_key_clear()
        except Exception: pass
        ch.name = "Chunk_" + o.name; set_origin(ch); windows(ch, [(c("gone"), T_NEW)]); CHUNKS.append(ch)

# =====================================================================================================
# soil, slab, room
# =====================================================================================================
SOIL = box("Soil", -420, 420, 0, 320, -420, -12, M_SOIL)
def cutter(name, o_loc, scale_fn, shape="sphere"):
    if shape == "sphere": cu = sphere(name, 1.0, M_GHOST, o_loc, sub=3)
    else: cu = o_loc
    cu.display_type = "WIRE"; cu.hide_render = True
    if scale_fn: bake_scale(cu, scale_fn)
    return cu
PIPECUT = cyl("PipeCutter", ROUT + 0.05, X1 - X0 + 40, (0, 0, PZ), M_GHOST, axis="X", seg=48); PIPECUT.hide_render = True; PIPECUT.display_type = "WIRE"
RISECUT = cyl("RiserCutter", ROUT + 0.05, 60, (80, 0, PZ + 22), M_GHOST, seg=32); RISECUT.hide_render = True; RISECUT.display_type = "WIRE"
POCKET = cutter("PocketCutter", (24, 0, PZ - 10), lambda t: (lambda e: (26 * e + 0.01, 12 * e + 0.01, 9 * e + 0.01))(ease((t - c("gone") - 0.1) / 0.6)))
VOID = cutter("VoidCutter", (22, 0, -34), lambda t: (lambda e: (78 * e + 0.01, 34 * e + 0.01, 22.5 * e + 0.01))(ease((t - c("wash") + 0.1) / 2.2)))
for cu in (PIPECUT, RISECUT, POCKET, VOID):
    md = SOIL.modifiers.new("cut_" + cu.name, "BOOLEAN"); md.operation = "DIFFERENCE"; md.object = cu; md.solver = "EXACT"
SLAB = box("Slab", -420, 420, 0, 320, -12, 0, M_SLAB, bevel=0.4)
md = SLAB.modifiers.new("cut_riser", "BOOLEAN"); md.operation = "DIFFERENCE"; md.object = RISECUT; md.solver = "EXACT"
WALL = box("BackWall", -420, 420, 300, 320, 0, 260, M_WALL)
box("Backdrop", -3000, 3000, 900, 920, -2000, 2000, M_BACK)
# cleanout riser at x = 80 (half, back) + a half cap ring on the floor
RISER = lathe("Riser", [(RIN, PZ + 8), (ROUT, PZ + 8), (ROUT, -0.5), (RIN, -0.5)], M_IRON, 0.0, math.pi, seg=24); RISER.location = (80, 0, 0)
RCAP = lathe("RiserRing", [(ROUT, -0.5), (ROUT + 2.2, -0.5), (ROUT + 2.2, 0.6), (ROUT, 0.6)], M_IRON, 0.0, math.pi, seg=24); RCAP.location = (80, 0, 0)
# slab crack on the washout
SC1 = crack("SlabCrackFace", jag((6, -0.3, -12), (30, -0.3, 0.05), 7, 2.0, (1, 0, 0), 3), 0.45, M_CRACK, c("slab2") - 0.2, 0.6)
SC2 = crack("SlabCrackTop", jag((30, 0.5, 0.15), (55, 120, 0.15), 9, 4.0, (1, -0.2, 0), 5), 0.4, M_CRACK, c("slab2") + 0.2, 0.7)
# shower drain in the room
DRG = cyl("DrainGrate", 6.0, 0.5, (DX, DY, 0.25), M_STEEL, seg=32)
for k in range(5): box(f"GrateSlot{k}", DX - 4.2, DX + 4.2, DY - 3.6 + 1.8 * k - 0.35, DY - 3.6 + 1.8 * k + 0.35, 0.45, 0.6, M_HOLE)
BACKUP = cyl("BackupWater", 5.8, 0.5, (0, 0, 0), M_DIRTY, seg=32); BACKUP.location = (DX, DY, 0)
bake_loc(BACKUP, lambda t: (DX, DY, -2 + 2.9 * ease((t - c("backing")) / 0.6)))
bake_scale(BACKUP, lambda t: (lambda s: (s, s, 1))(1 + 2.6 * ease((t - c("backing") - 0.5) / 1.0)))
windows(BACKUP, [(c("backing") - 0.05, c("but") - 0.1)])
DAMP = cyl("DampSpot", 1.0, 0.12, (0, 0, 0), M_DAMP, seg=40); DAMP.location = (-40, 200, 0.08)
bake_scale(DAMP, lambda t: (lambda s: (s * 1.3, s, 1))(0.05 + 38 * ease((t - c("damp") + 0.1) / 1.0)))
windows(DAMP, [(c("damp") - 0.1, c("but") - 0.1)])
drift_beads("Smell", 16, (DX - 4, DX + 4, DY - 4, DY + 4, 0.5, 4), 45, M_SMELL, c("sewer") - 0.1, c("but") - 0.1, r=0.8, seed=11)
BUGS = []
for k in range(5):
    bg = sphere(f"Bug{k}", 1.0, M_BUG, sub=2); bg.scale = (2.4, 1.3, 0.8); BUGS.append(bg)
    a0 = 2 * math.pi * k / 5 + 0.4
    def bug_pos(t, a0=a0, k=k):
        u = clamp01((t - c("bugs") + 0.15 - 0.08 * k) / 2.5)
        r_ = 2 + 34 * u; a = a0 + 1.3 * u
        return (DX + r_ * math.cos(a), DY + r_ * math.sin(a), 0.6)
    bake_loc(bg, bug_pos); bg.rotation_mode = "XYZ"
    bake(bg, "rotation_euler", 2, [a0 + 1.3 * clamp01((t - c("bugs") + 0.15 - 0.08 * k) / 2.5) + math.pi / 2 + 0.3 for t in TS])
    windows(bg, [(c("bugs") - 0.1, c("but") - 0.1)])

# =====================================================================================================
# water, gunk, drips
# =====================================================================================================
WB = box("WaterBack", X0, X1, 0.0, 3.4, PZ - RIN - 0.3, PZ - RIN + 0.55, M_WATER); OLD.append(WB)
WF = box("WaterFront", X0, X1, -3.4, 0.0, PZ - RIN - 0.3, PZ - RIN + 0.55, M_WATER)
windows(WB, [(0, DUR)]); windows(WF, [W_POV])
flow_pts = [(X0 + 40, 2.0, PZ - RIN + 0.7), (X1 - 40, 2.0, PZ - RIN + 0.7)]
beads("Flow", flow_pts, 26, 0.55, M_DROP, [(c("every") - 0.1, c("settles"))], 90.0)
beads("Flow2", flow_pts, 26, 0.55, M_DROP, [(0, c("keep") - 0.1), (c("now") - 0.1, c("so3") - 0.1)], 70.0)
GUNK = []
rg = random.Random(5)
for k in range(30):
    x = rg.uniform(-140, 150); g_ = sphere(f"Gunk{k}", rg.uniform(0.5, 1.1), M_GUNK, sub=1); g_.scale = (1.6, 1.0, 0.6)
    z1 = PZ - RIN + 0.5; t0 = c("gunk") + rg.uniform(0, 0.5)
    bake_loc(g_, lambda t, x=x, t0=t0, z1=z1: (x + 25 * (1 - ease((t - t0) / 0.8)), rg.uniform(0.8, 3.0) if False else 1.8, z1 + 1.5 * (1 - ease((t - t0) / 0.8))))
    windows(g_, [(t0, T_NEW)]); GUNK.append(g_)
def drips(name, xs, wins, seed):
    rnd = random.Random(seed)
    for k in range(10):
        x = rnd.choice(xs) + rnd.uniform(-2, 2); ph = rnd.uniform(0, 1); per = rnd.uniform(0.6, 0.9)
        d_ = sphere(f"{name}{k}", 1.1, M_DROP, sub=1); d_.scale = (0.8, 0.8, 1.3); windows(d_, wins)
        bake_loc(d_, lambda t, x=x, ph=ph, per=per: (x, 2.5, PZ - ROUT - 0.5 - 22 * (((t / per) + ph) % 1.0) ** 1.6))
drips("DripA", [6, 36], [(c("goes") + 0.1, T_RESET)], 1)
drips("DripB", [6, 36], [(c("gone") + 0.3, T_NEW)], 2)

# =====================================================================================================
# repairs: patch, liner, new pipe
# =====================================================================================================
PATCH = sector("PatchBand", 27, 45, ROUT, ROUT + 0.9, 0.0, math.pi, 1, M_PATCH, n=24); set_origin(PATCH, (36, 0, PZ)); grow_in(PATCH, c("patch"), 0.3)
windows(PATCH, [(c("patch") - 0.02, T_NEW)])
LINER = sector("Liner", X0, X1, RIN - 0.6, RIN - 0.15, 0.0, math.pi, 1, M_LINER, n=28); set_origin(LINER, (X0, 0, PZ))
bake_scale(LINER, lambda t: (max(0.001, ease((t - c("liner") + 0.05) / 0.6)), 1, 1)); windows(LINER, [(c("liner") - 0.05, T_NEW)])
PVC = sector("NewPipe", X0, X1, RIN, ROUT, 0.0, math.pi, 1, M_PVC, n=32); set_origin(PVC, (20, 0, PZ)); grow_in(PVC, T_NEW, 0.35)
windows(PVC, [(T_NEW, DUR)])

# =====================================================================================================
# sewer camera: head on a push cable, fed down the cleanout riser and along the pipe
# =====================================================================================================
HP = [Vector((80, 2.0, 70)), Vector((80, 2.0, PZ)), Vector((-200, 2.0, PZ - 5.0))]
HL = [(HP[1] - HP[0]).length, (HP[2] - HP[1]).length]; HTOT = sum(HL); PB = HL[0] / HTOT
def head_p(t):
    if t < c("plumber") - 0.1: return PB + (120 / HTOT) if t < c("so4") - 0.2 else 0.0
    if t < c("channel2") - 0.1: return (PB + 20 / HTOT) * ease((t - c("feeds") + 0.1) / 2.6)
    return PB + 20 / HTOT + (12 / HTOT) * clamp01((t - c("channel2") + 0.1) / 4.2)
def head_pos(t): return path_pt(HP, head_p(t))
HEAD = empty("CamHead", (0, 0, 0))
hb = cyl("HeadBody", 1.5, 5.0, (2.5, 0, 0), M_STEEL, parent=HEAD, axis="X", seg=20)
hl = cyl("HeadLens", 1.1, 0.3, (-0.1, 0, 0), M_LENS, parent=HEAD, axis="X", seg=20)
hs = cyl("HeadSpring", 1.0, 3.0, (6.5, 0, 0), M_CABLE, parent=HEAD, axis="X", seg=12)
bake_loc(HEAD, head_pos); HEAD.rotation_mode = "XYZ"
bake(HEAD, "rotation_euler", 1, [math.radians(-90) if head_p(t) < PB - 0.01 else 0.0 for t in TS])
W_HEAD = [(c("keep") - 0.1, T_RESET), (c("so4") - 0.15, W_POV[0])]
windows(HEAD, W_HEAD)
CABLE = curve_obj("PushCable", [tuple(p) for p in [HP[0] + Vector((0, 0, 200)), HP[0], HP[1], HP[2]]], 0.45, M_CABLE)
lens_L = 200 + HTOT
bake_scalar(CABLE.data, "bevel_factor_end", [(200 + head_p(t) * HTOT) / lens_L for t in TS])
windows(CABLE, W_HEAD)
ring_burst("ETest", (-40 + 0, -3, PZ), [c("test")], R0=1, R1=10, dur=0.5, m_=M_RING, axis="X")
ring_burst("ECamera", (80, -2, 70), [c("camera")], R0=1, R1=12, dur=0.5, m_=M_RING, axis="Y")
ring_burst("EChannel", (24, -1, PZ - RIN + 0.3), [c("channel")], R0=1, R1=14, dur=0.55, m_=M_REDRING, axis="Y")
ring_burst("EGone", (6, -1, PZ - ROUT), [c("gone")], R0=1, R1=14, dur=0.55, m_=M_REDRING, axis="Y")
VL, vld = point("VoidLight", (22, -6, -30), 0.0, (1.0, 0.7, 0.45), radius=6.0)
lkeys(vld, [(0, 0.0), (c("wash") - 0.05, 0.0), (c("away2"), 8e4), (c("so3") - 0.1, 8e4), (c("so3"), 0.0), (c("plumber") - 0.1, 8e4)])
POVL, povd = point("POVLight", (0, 0, 0), 0.0, (0.85, 0.95, 1.0), radius=1.0)
lkeys(povd, [(0, 0.0), (W_POV[0] - 0.01, 0.0), (W_POV[0], 900.0), (W_POV[1], 900.0), (W_POV[1] + 0.01, 0.0)])
bake_loc(POVL, lambda t: head_pos(t) + Vector((-3, -0.5, 1.5)))

# =====================================================================================================
# world + lights + fx
# =====================================================================================================
fx.hdri("interior", strength=0.3, show_background=False)
area("Key", (-120, -260, 60), 160, 6.0e4, (1.0, 0.95, 0.9), (20, 0, -40))
area("Fill", (200, -220, -120), 140, 2.0e4, (0.8, 0.88, 1.0), (20, 0, -50))
area("PipeKey", (0, -80, PZ + 60), 60, 2.4e4, (1.0, 0.95, 0.88), (20, 0, PZ - 4))
area("RoomKey", (140, 60, 160), 200, 2.4e5, (1.0, 0.95, 0.88), (60, 170, 0))
area("Rim", (-60, 120, 40), 100, 1.0e4, (1.0, 0.8, 0.6), (20, 0, -30))
fx.glare(threshold=1.0, strength=0.35, size=7)
# particles: soil dust when the washout void opens
DUSTE = box("DustEm", -30, 70, -1, 2, -22, -16, M_GHOST); no_shadow(DUSTE)
fx.particles(DUSTE, "dust", F(c("wash")), F(c("slab2") + 0.6), count=220); DUSTE.show_instancer_for_render = False
# rigid: the bottom chunks fall into the leak pocket on "gone"; soil clods drop off the void ceiling on "away2"
CLODS = []
rc = random.Random(9)
for k in range(10):
    x = rc.uniform(-30, 70); s_ = rc.uniform(1.5, 3.2)
    cl = sphere(f"Clod{k}", s_, M_SOIL, (x, rc.uniform(-3, 6), -16 - rc.uniform(0, 4)), sub=1); cl.scale = (1.2, 1.0, 0.8)
    windows(cl, [(c("away2") - 0.2, T_NEW)]); CLODS.append(cl)
FLOOR1 = box("ChunkFloor", -40, 90, -10, 12, PZ - 23, PZ - 20, M_GHOST); FLOOR1.hide_render = True
FLOOR2 = box("ClodFloor", -80, 120, -10, 30, -60, -57, M_GHOST); FLOOR2.hide_render = True
for o_ in CHUNKS + CLODS + [FLOOR1, FLOOR2]: o_.hide_viewport = False; o_.hide_set(False)
fx.rigid(CHUNKS + CLODS, passive=[FLOOR1, FLOOR2], mass=0.2, friction=0.7, bounce=0.15)
def hold_until(o, t_):
    if not o.rigid_body: return
    o.rigid_body.kinematic = True; o.keyframe_insert("rigid_body.kinematic", frame=1); o.keyframe_insert("rigid_body.kinematic", frame=F(t_))
    o.rigid_body.kinematic = False; o.keyframe_insert("rigid_body.kinematic", frame=F(t_) + 1)
for ch in CHUNKS: hold_until(ch, c("gone") + 0.05)
for k, cl in enumerate(CLODS): hold_until(cl, c("away2") + 0.07 * k)
# floor grit scatter in the room (second scatter)
GRIT = sphere("Grit", 0.35, M_SLAB, (0, 0, -900), sub=1)
GRS = box("GritArea", -200, 300, 20, 295, 0, 0.05, M_SLAB); fx.scatter(GRS, GRIT, density=0.01, scale_min=0.5, scale_max=2.0, seed=4)

# =====================================================================================================
# camera (shots: (t, loc, target, lens[, "cut"]))
# =====================================================================================================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
TGT = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(TGT)
tc_ = cam.constraints.new("TRACK_TO"); tc_.target = TGT; tc_.track_axis = "TRACK_NEGATIVE_Z"; tc_.up_axis = "UP_Y"
cam_d.clip_start = 0.3; cam_d.clip_end = 20000
WIDE = ((10, -330, -5), (10, 0, -45), 30)
MED = ((20, -110, PZ + 45), (20, 0, PZ - 3), 40)
CLOSE = ((24, -46, PZ + 22), (24, 3, PZ - 6), 45)
SHOTS = [
    (0.0, (14, -70, PZ + 32), (18, 2, PZ - 4), 40),                                     # hook: the rotted bottom, close
    (c("bottom") - 0.1, (20, -50, PZ + 24), (20, 3, PZ - 6), 45),
    (c("goes") - 0.1, (22, -120, PZ - 10), (22, 0, PZ - 20), 38, "cut"),               # holes open, water into the dirt
    (c("dirt"), (10, -330, -40), (10, 0, -35), 30),                                       # ... under your house
    (c("keep") - 0.1, (-50, -32, PZ + 3), (-40, 2, PZ), 45, "cut"),                     # open loop: the camera head
    (T_RESET, WIDE[0], WIDE[1], WIDE[2], "cut"),                                          # house section: main drain under the slab
    (c("slab"), (10, -390, -35), (10, 0, -42), 31),
    (c("every") - 0.1, MED[0], MED[1], MED[2], "cut"),                                    # water along the bottom
    (c("gunk") - 0.1, (14, -56, PZ + 26), (14, 3, PZ - 5), 45, "cut"),                   # gunk settles, stays wet
    (c("acidic") - 0.1, (14, -48, PZ + 22), (14, 3, PZ - 6), 45),
    (c("so2") - 0.1, CLOSE[0], CLOSE[1], CLOSE[2], "cut"),                                # rusts away first: channel rot
    (c("rust") - 0.1, (24, -34, PZ + 16), (24, 3, PZ - 6.5), 45, "cut"),                 # crusty lumps
    (c("slowly") - 0.1, (24, -32, PZ - 3), (24, 0, PZ - 7.8), 45),                      # thin groove
    (c("the13") - 0.1, (20, -66, PZ + 2), (20, 0, PZ), 42, "cut"),                      # top fine, bottom paper thin
    (c("now") - 0.1, (24, -110, PZ - 8), (24, 0, PZ - 20), 36, "cut"),                 # into the soil
    (c("in3") - 0.1, (20, -280, -38), (20, 0, -36), 32, "cut"),                          # sandy soil: void under the slab
    (c("pockets"), (20, -250, -30), (20, 0, -32), 32),
    (c("so3") - 0.1, (122, 100, 52), (72, 168, 0), 36, "cut"),                           # signs in the room
    (c("bugs") - 0.15, (104, 118, 30), (DX, DY + 4, 0), 38, "cut"),                          # bugs
    (c("but") - 0.1, (-120, 40, 35), (40, 220, 0), 30, "cut"),                           # you can't see a buried pipe
    (c("buried2"), (-100, 60, 32), (40, 220, 0), 30),
    (c("so4") - 0.1, (98, -36, 76), (80, 2, 68), 45, "cut"),                             # the test: a camera
    (c("plumber") - 0.1, (20, -240, -20), (20, 0, -30), 32, "cut"),                     # fed down the cleanout and along the pipe
    (W_POV[0], None, None, 17, "cut"),                                                    # POV inside the pipe (filled below)
    (W_POV[1], MED[0], MED[1], 40, "cut"),                                                # patch, liner, new pipe
    (W_CTA, (10, -260, -30), (10, 0, -38), 32, "cut"),                                   # CTA pull-out
    (DUR, (10, -460, -25), (10, 0, -40), 30),
]
SHOTS.sort(key=lambda s: s[0])
cam_loc, cam_tgt, cam_lens = [], [], []
for t in TS:
    k = max(i for i, s in enumerate(SHOTS) if s[0] <= t + 1e-6)
    if SHOTS[k][1] is None:     # POV: just behind the head, looking along the pipe at the bottom
        hp = head_pos(t); cam_loc.append(hp + Vector((2.0, -1.2, 2.2))); cam_tgt.append(hp + Vector((-40, -1.2, -4.0))); cam_lens.append(17); continue
    l0, g0, n0 = Vector(SHOTS[k][1]), Vector(SHOTS[k][2]), SHOTS[k][3]
    if k + 1 < len(SHOTS) and not (len(SHOTS[k + 1]) > 4 and SHOTS[k + 1][4] == "cut") and SHOTS[k + 1][1] is not None:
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
print("[fx] fluid not used: the wastewater is a 1 cm film inside a pipe; a liquid sim at that scale costs minutes per frame and reads the same as the animated film + drips")
if "--no-rigid-bake" in ARGS: print("[fx] bake_rigid deferred")
else: fx.bake_rigid(max(1, F(c("gone")) - 3), min(FRAMES, F(c("so3")) + 2))

# ---------- export cues (hero_from_scene.py stops here) ----------
# ================= export =================
AP = {"x_pipe": (24, 0, PZ + ROUT), "x_bottom": (24, 1, PZ - RIN), "x_top": (20, 1, PZ + RIN), "x_slab": (-60, 0, -6), "x_soil": (-60, 0, -110),
      "x_main": (-60, 0, PZ + ROUT), "x_water": (-20, 1, PZ - RIN + 0.8), "x_hole": (6, 1, PZ - ROUT), "x_void": (22, 0, -30), "x_head": None,
      "x_drain": (DX, DY, 0.5), "x_damp": (-40, 200, 0.2), "x_patch": (36, 0, PZ + ROUT + 1), "x_liner": (-40, 1, PZ + RIN - 0.4), "x_riser": (80, 0, -20)}
anchors = {k: [] for k in AP}
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr); t = (fr - 1) / FPS
    for k, p_ in AP.items():
        p = world_to_camera_view(scene, cam, Vector(p_) if p_ else head_pos(t))
        anchors[k].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4], "holes_hook": round(c("goes"), 3), "reset": round(T_RESET, 3), "flow": round(c("every"), 3),
          "gunk": round(c("gunk"), 3), "acid": round(c("acidic"), 3), "rust": round(c("rusts"), 3), "channel": round(c("channel"), 3), "lumps": round(c("rust"), 3),
          "thin": round(c("slowly"), 3), "gone": round(c("gone"), 3), "leak": round(c("now"), 3), "void": round(c("wash"), 3), "slab_crack": round(c("slab2"), 3),
          "backup": round(c("backing"), 3), "smell": round(c("sewer"), 3), "damp": round(c("damp"), 3), "bugs": round(c("bugs"), 3), "camera": round(c("camera"), 3),
          "feed": round(c("feeds"), 3), "pov": round(W_POV[0], 3), "patch": round(c("patch"), 3), "liner": round(c("liner"), 3), "new": round(T_NEW, 3), "cta": round(W_CTA, 3)}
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
