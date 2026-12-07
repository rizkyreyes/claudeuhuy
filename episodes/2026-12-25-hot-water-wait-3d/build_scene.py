# Why you wait so long for hot water (3d-112): "Every time you wait for hot water, you're pouring out cold water that was sitting in your pipes."
# Sets (1 unit = 1 cm): (H) a one-storey house cut open at the front at x = 0 (utility room + tank water heater + recirculation pump, living room, bathroom with
#   shower + vanity; x-ray hot + cold lines along the back wall, water inside coloured by temperature; crossover valve under the vanity; timer, button);
#   (G) gallon jugs raining into a pile (rigid) at x = 3000; (P) short-narrow vs long-wide upright pipes at x = 5000; (V) the crossover valve cut open at x = 7000.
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
random.seed(112)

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
def tube_seg(name, p0, p1, r, m_, seg=12, parent=None):
    p0, p1 = Vector(p0), Vector(p1); d = p1 - p0
    bm = bmesh.new(); res = bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r, depth=d.length); vs = res["verts"]
    rot = Vector((0, 0, 1)).rotation_difference(d.normalized()).to_matrix()
    bmesh.ops.rotate(bm, verts=vs, cent=(0, 0, 0), matrix=rot); bmesh.ops.translate(bm, verts=vs, vec=(p0 + p1) / 2)
    o = mesh_obj(name, bm, m_, parent)
    try: o.data.shade_smooth()
    except Exception: pass
    return o
def every(t0, t1, step):
    out, t = [], t0
    while t <= t1 + 1e-6: out.append(round(t, 3)); t += step
    return out
def path_len(pts): return sum((Vector(pts[i + 1]) - Vector(pts[i])).length for i in range(len(pts) - 1))
def frac_at(pts, q):
    """Arc-length fraction of the point on the polyline closest to q."""
    pts = [Vector(p) for p in pts]; q = Vector(q); L = path_len(pts); best, acc, out = 1e18, 0.0, 0.0
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]; ab = b - a; l_ = ab.length
        u = clamp01((q - a).dot(ab) / (l_ * l_)) if l_ else 0; d = (a + ab * u - q).length
        if d < best: best, out = d, (acc + u * l_) / L
        acc += l_
    return out
COLD_C, HOT_C = Vector((0.12, 0.42, 1.0)), Vector((1.0, 0.22, 0.12))
def tcol(T): T = clamp01(T); return tuple(COLD_C.lerp(HOT_C, T))
def water_column(name, pts, n, r, tempf, step=0.2, strength=3.0):
    """n short glowing segments along pts; each segment's colour follows tempf(s, t) (0 cold blue .. 1 hot red), keyed only where it changes."""
    pts = [Vector(p) for p in pts]; out = []
    times = [i * step for i in range(int(DUR / step) + 2)]
    for k in range(n):
        s0, s1 = k / n, (k + 1) / n; sm = (s0 + s1) / 2
        m_, b_ = emat(f"{name}M{k}", tcol(0), strength)
        tube_seg(f"{name}{k}", path_pt(pts, s0), path_pt(pts, s1), r, m_, seg=10); out.append(m_)
        last = None; prev_t = 0.0
        for t in times:
            v = round(tempf(sm, t), 2)
            if last is None or abs(v - last) > 0.01:
                if last is not None and t - prev_t > step * 1.5: ecolor_keys(b_, [(t - step, tcol(last))])
                ecolor_keys(b_, [(t, tcol(v))]); last = v; prev_t = t
            else: prev_t = prev_t
        if last is not None: ecolor_keys(b_, [(DUR, tcol(last))])
    return out
def front(t, t0, t1, s):
    """1 behind a front that moves from s=0 at t0 to s=1 at t1, 0 ahead of it (soft edge)."""
    f = clamp01((t - t0) / (t1 - t0)) if t1 > t0 else 1.0
    return clamp01((f - s) / 0.04 + 0.5) if f < 1 else 1.0

# ---------- materials ----------
M_BACK = mat("StudioBack", (0.03, 0.035, 0.045), 0.8)[0]
M_WALL = pbr("painted_plaster_wall", 1.0, 0.2, "Wall")
M_TILE = pbr("interior_tiles", 2.0, 0.15, "Tile")
M_WOODF = pbr("wood_floor_worn", 1.0, 0.25, "WoodFloor")
M_CONC = pbr("concrete_floor_worn_001", 1.0, 0.3, "Concrete")
M_CAB = pbr("fine_grained_wood", 1.0, 0.2, "Cabinet")
M_HEATER = mat("HeaterShell", (0.86, 0.86, 0.84), 0.35)[0]
M_STEEL = mat("Steel", (0.72, 0.72, 0.73), 0.28, 1.0)[0]
M_CHROME = mat("Chrome", (0.9, 0.9, 0.92), 0.08, 1.0)[0]
M_BRASS = mat("Brass", (0.80, 0.60, 0.30), 0.3, 1.0)[0]
M_PUMP = mat("PumpBody", (0.10, 0.22, 0.45), 0.4)[0]
M_PORC = mat("Porcelain", (0.95, 0.95, 0.94), 0.12)[0]
M_SOFA = mat("Sofa", (0.30, 0.34, 0.38), 0.85)[0]
M_RUG = mat("Rug", (0.55, 0.42, 0.30), 0.95)[0]
M_TUBE, B_TUBE = glass("XrayTube", (0.92, 0.96, 1.0), 0.08, 1.2)
M_COLDW, _ = emat("ColdWater", tuple(COLD_C), 2.2)
M_CBEAD, _ = emat("ColdBead", (0.2, 0.55, 1.0), 2.5)
M_HBEAD, _ = emat("HotBead", (1.0, 0.25, 0.12), 2.5)
M_LUKE, _ = emat("LukeBead", (0.62, 0.3, 0.85), 2.5)
M_FLOWB, _ = emat("FlowBead", (0.9, 0.95, 1.0), 4.0)
M_HEAT, _ = emat("HeatBead", (1.0, 0.5, 0.15), 4.0)
M_STEAM, _ = emat("Steam", (1.0, 1.0, 1.0), 0.5)
M_BTN, B_BTN = emat("ButtonRing", GOLD, 0.0)
M_JUG, B_JUG = mat("JugPlastic", (0.90, 0.93, 0.96), 0.35); B_JUG.inputs["Transmission Weight"].default_value = 0.55
M_JCAP = mat("JugCap", (0.25, 0.5, 0.9), 0.4)[0]
M_WAX, B_WAX = mat("WaxElement", (0.85, 0.65, 0.25), 0.35, 1.0, emit_rgb=(1.0, 0.45, 0.15))
M_DUST = mat("Dust", (0.4, 0.38, 0.35), 0.9)[0]
c = cue
T_AF, T_CO, T_DN, T_OP, T_H5 = c("after"), c("cooled"), c("down"), c("open"), c("hot5")
T_LP, T_PU, T_CL, T_LF, T_HOW = c("loop"), c("pump"), c("closes"), c("left"), c("how")

# =====================================================================================================
# (H) the house, cut open at the front
# =====================================================================================================
box("HSlab", -830, 650, -220, 162, -12, 0, M_CONC)
box("HUtilFloor", -830, -480, -220, 150, 0, 1, M_CONC)
box("HLivFloor", -480, 260, -220, 150, 0, 1, M_WOODF)
box("HBathFloor", 260, 650, -220, 150, 0, 1, M_TILE)
box("HBackWall", -830, 650, 150, 162, 0, 260, M_WALL)
box("HBathTile", 260, 650, 147, 150, 0, 230, M_TILE)
for nm, x in (("HPartA", -480), ("HPartB", 260)): box(nm, x - 6, x + 6, 90, 150, 0, 260, M_WALL)
box("HCeilBeam", -830, 650, 90, 162, 260, 272, M_WALL)
box("HSofa", -260, -60, -200, -115, 1, 45, M_SOFA, bevel=4); box("HSofaBack", -260, -60, -200, -175, 45, 90, M_SOFA, bevel=4)
box("HRug", -300, 20, -100, 80, 1, 2, M_RUG)
DUSTI = sphere("DustSpeck", 0.3, M_DUST, (0, 0, -500), sub=1)
fx.scatter(bpy.data.objects["HUtilFloor"], DUSTI, density=0.0006, scale_min=0.5, scale_max=1.8, seed=5)
# water heater + pump + timer
HX, HY = -700, 110
cyl("HHeater", 28, 150, (HX, HY, 77), M_HEATER, seg=40); cyl("HHeaterTop", 28.5, 4, (HX, HY, 153), M_HEATER, seg=40)
cyl("HHeaterBase", 26, 4, (HX, HY, 2), M_STEEL, seg=40)
box("HHeaterLabel", HX - 8, HX + 8, HY - 29, HY - 27.5, 70, 92, M_STEEL)
HOT_PTS = [(HX + 15, HY, 155), (HX + 15, HY, 178), (HX + 45, 138, 178), (HX + 45, 138, 40), (530, 138, 40), (530, 138, 110)]
COLD_PTS = [(-830, 141, 25), (530, 141, 25), (530, 141, 110)]
CIN_PTS = [(HX - 15, 141, 25), (HX - 15, 141, 182), (HX - 15, HY, 182), (HX - 15, HY, 155)]
for nm, pts in (("HHotTube", HOT_PTS), ("HColdTube", COLD_PTS), ("HColdIn", CIN_PTS)): curve_obj(nm, pts, 2.2, M_TUBE)
for nm, pts in (("HColdCore", COLD_PTS), ("HColdInCore", CIN_PTS)): curve_obj(nm, pts, 1.4, M_COLDW)
SV = frac_at(HOT_PTS, (362, 138, 40))
def temp_main(s, t):
    if t < T_AF - 0.1: return 0.0
    if t < T_CO: return clamp01((t - (T_AF - 0.1)) / 0.4)
    if t < T_DN + 0.8: return 1 - (t - T_CO) / (T_DN + 0.8 - T_CO)
    if t < T_OP: return 0.0
    if t < T_H5 + 0.3: return front(t, T_OP + 0.2, T_H5 + 0.1, s)
    if t < T_LP - 0.2: return 1.0
    if t < T_PU: return clamp01(1 - (t - (T_LP - 0.2)) / 0.5)
    if t < T_CL: return front(t, T_PU, T_CL, s / SV) if s <= SV + 0.02 else 0.0
    if t < T_LF: return 1.0 if s <= SV + 0.02 else 0.0
    return 1.0
water_column("HHotW", HOT_PTS, 72, 1.4, temp_main)
PUMP = empty("HPumpRoot", (HX + 45, 126, 120))
cyl("HPumpBody", 8, 12, (0, 0, 0), M_PUMP, PUMP, seg=32, axis="Y"); box("HPumpMotor", -6, 6, -2, 4, 8, 20, M_PUMP, PUMP, bevel=1)
ROT = empty("HRotor", (HX + 45, 119.5, 120))
for k in range(3): box(f"HRotorBlade{k}", -0.6, 0.6, -0.4, 0.4, 0, 6.5, M_STEEL, ROT).rotation_euler = (0, math.radians(120 * k), 0)
RUN = lambda t: (T_PU <= t < T_CL) or (c("timer") - 0.1 <= t < c("button")) or (t >= T_LF)
ang = [0.0]
for t in TS[1:]: ang.append(ang[-1] + (0.9 if RUN(t) else 0.0))
ROT.rotation_mode = "XYZ"; bake(ROT, "rotation_euler", 1, ang)
box("HTimer", -652, -628, 143, 148, 138, 162, M_PORC, bevel=0.8)
DIAL = empty("HDial", (-640, 142.5, 150)); cyl("HDialFace", 8, 1.2, (0, 0, 0), M_STEEL, DIAL, seg=32, axis="Y"); box("HDialPtr", -0.6, 0.6, -1.4, -0.6, 0, 7, M_BRASS, DIAL)
DIAL.rotation_mode = "XYZ"; bake(DIAL, "rotation_euler", 1, [math.radians(-90) * ease((t - c("timer")) / 0.5) for t in TS])
# shower + vanity
cyl("HShowerTrim", 9, 1.5, (530, 146.5, 110), M_CHROME, seg=32, axis="Y"); cyl("HShowerKnob", 2.5, 6, (530, 142, 110), M_CHROME, seg=16, axis="Y")
curve_obj("HShowerArm", [(530, 148, 192), (530, 132, 196), (530, 124, 190)], 1.2, M_CHROME)
HEAD = cyl("HShowerHead", 8, 3, (530, 122, 188), M_CHROME, seg=32)
curve_obj("HShowerRiser", [(530, 138, 110), (530, 138, 192), (530, 148, 192)], 1.2, M_STEEL)
box("HVanSideL", 315, 319, 92, 147, 0, 78, M_CAB, bevel=0.5); box("HVanSideR", 421, 425, 92, 147, 0, 78, M_CAB, bevel=0.5)
box("HVanBack", 315, 425, 145, 147, 0, 78, M_CAB); box("HVanBot", 315, 425, 92, 147, 0, 6, M_CAB); box("HVanInner", 319, 421, 140, 145, 6, 78, M_PORC)
box("HVanityTop", 312, 428, 88, 148, 78, 82, M_PORC, bevel=0.5)
lathe("HBasin", [(0.01, 70), (16, 70), (16, 82), (14, 82), (14, 72), (0.01, 72)], M_PORC).location = (370, 118, 0)
curve_obj("HFaucet", [(370, 140, 82), (370, 140, 98), (370, 126, 100), (370, 122, 96)], 1.2, M_CHROME)
VAN_FRONT = box("HVanityDoors", 315, 425, 90, 92, 4, 76, M_CAB, bevel=0.5)
windows(VAN_FRONT, [(0, c("many") - 0.3)])
curve_obj("HSinkHot", [(362, 138, 40), (362, 138, 82)], 2.2, M_TUBE); curve_obj("HSinkCold", [(378, 141, 25), (378, 141, 82)], 2.2, M_TUBE)
curve_obj("HSinkColdCore", [(378, 141, 25), (378, 141, 82)], 1.4, M_COLDW)
water_column("HSinkHotW", [(362, 138, 40), (362, 138, 82)], 6, 1.4, lambda s, t: temp_main(SV, t) if t < T_CL else (1.0 if t >= T_CL + 0.3 else temp_main(SV, t)))
box("HXValve", 358, 382, 132, 144, 54, 64, M_BRASS, bevel=0.6)
BTN = box("HButton", 466, 474, 145, 148, 126, 134, M_PORC, bevel=0.5)
BR = torus("HButtonRing", 3.0, 0.5, M_BTN); BR.location = (470, 144.6, 130); BR.rotation_euler = (math.radians(90), 0, 0)
glow(B_BTN, [(0, 0.0), (c("button") - 0.05, 0.0), (c("button") + 0.1, 8.0), (c("left") - 0.2, 8.0), (c("left"), 0.0), (DUR, 0.0)])
# flows: shower spray (cold -> lukewarm -> hot), sink tap (hot), return beads in the cold line, flow beads in the hot line
def spray(name, m_, wins, n=44, seed=0):
    rnd = random.Random(seed)
    for k in range(n):
        o = sphere(f"{name}{k}", rnd.uniform(0.9, 1.4), m_, sub=1); windows(o, wins)
        dx, dy = rnd.uniform(-1, 1), rnd.uniform(-1, 1); ph = rnd.uniform(0, 1); per = rnd.uniform(0.55, 0.8)
        bake_loc(o, lambda t, dx=dx, dy=dy, ph=ph, per=per: (lambda u: Vector((530 + dx * (5 + 22 * u), 122 + dy * (5 + 22 * u) - 10 * u, 186 - 186 * u)))(((t / per) + ph) % 1.0))
spray("HSprayC", M_CBEAD, [(0, c("the") - 0.1), (T_OP + 0.4, c("then") - 0.05)], seed=1)
spray("HSprayL", M_LUKE, [(c("then") - 0.05, c("then2") - 0.05)], seed=2)
spray("HSprayH", M_HBEAD, [(c("then2") - 0.05, c("the7") - 0.1), (T_HOW - 0.3, DUR)], seed=3)
for nm, w in (("HRainA", (0, c("the"))), ("HRainB", (T_OP + 0.4, c("the7")))):
    em = cyl(nm, 7, 0.5, (530, 122, 185.5), M_CHROME, seg=16); fx.particles(em, "rain", F(w[0]) if w[0] > 0 else 1, F(w[1]), count=400)
drift_beads("HSteam", 18, (500, 560, 100, 140, 150, 200), 60, M_STEAM, c("hot5"), c("the7"), r=1.0, seed=9)
drift_beads("HSteam2", 18, (500, 560, 100, 140, 150, 200), 60, M_STEAM, T_HOW, DUR, r=1.0, seed=10)
for k in range(14):
    o = sphere(f"HTap{k}", 1.1, M_HBEAD, sub=1); windows(o, [(c("now") + 0.3, c("some") - 0.1)]); ph = k / 14
    bake_loc(o, lambda t, ph=ph: (lambda u: Vector((370, 121, 95 - 22 * u)))(((t / 0.45) + ph) % 1.0))
RET = [(378, 141, 60), (378, 141, 25), (HX - 15, 141, 25), (HX - 15, 141, 182), (HX - 15, HY, 182), (HX - 15, HY, 155)]
beads("HRet", RET, 30, 1.2, M_CBEAD, [(c("while"), T_CL)], 160.0)
beads("HFlow", HOT_PTS[:4] + [(362, 138, 40), (362, 138, 58)], 30, 1.0, M_FLOWB, [(T_PU + 0.3, T_CL)], 160.0)
drift_beads("HHeatLoss", 90, (-680, 520, 132, 136, 42, 46), 70, M_HEAT, T_LF + 0.3, T_HOW - 0.3, r=3.2, seed=12)

# =====================================================================================================
# (G) gallon jugs raining into a pile (rigid)
# =====================================================================================================
GX = 3000.0
GFLOOR = box("GFloor", GX - 600, GX + 600, -500, 300, -4, 0, M_BACK); box("GBack", GX - 600, GX + 600, 300, 304, -4, 700, M_BACK)
JUGP = [(0.01, 0), (7.4, 0), (8, 1.2), (8, 21), (6.2, 25), (2.6, 27), (2.6, 30), (0.01, 30)]
JUGS = []
rnd = random.Random(77)
for k in range(48):
    o = lathe(f"GJug{k}", JUGP, M_JUG, seg=20)
    cap = cyl(f"GJugCap{k}", 2.8, 2.2, (0, 0, 31), M_JCAP, seg=12); cap.parent = o; cap.matrix_parent_inverse = Matrix.Identity(4)
    o.location = (GX + rnd.uniform(-70, 70), rnd.uniform(-50, 50), 160 + 34 * k + rnd.uniform(0, 20))
    o.rotation_euler = (rnd.uniform(-0.6, 0.6), rnd.uniform(-0.6, 0.6), rnd.uniform(0, 6.28)); JUGS.append(o)
fx.rigid(JUGS, passive=[GFLOOR], mass=3.8, friction=0.6, bounce=0.2)
for o in JUGS: windows(o, [(c("the") - 0.15, c("your2") - 0.1)])
T_JUG0 = c("the") - 0.1

# =====================================================================================================
# (P) short + narrow vs long + wide upright x-ray pipes
# =====================================================================================================
PX = 5000.0
box("PFloor", PX - 500, PX + 500, -400, 300, -4, 0, M_BACK); box("PBack", PX - 500, PX + 500, 300, 304, -4, 700, M_BACK)
P1 = [(PX - 70, 0, 10), (PX - 70, 0, 170)]; P2 = [(PX + 70, 0, 10), (PX + 70, 0, 420)]
curve_obj("PTube1", P1, 3.2, M_TUBE); curve_obj("PTube2", P2, 8.0, M_TUBE)
box("PHeat1", PX - 90, PX - 50, -20, 20, 0, 10, M_HEATER, bevel=1); box("PHeat2", PX + 50, PX + 90, -20, 20, 0, 10, M_HEATER, bevel=1)
T_P0 = c("longer") - 0.1
water_column("PW1", P1, 12, 2.2, lambda s, t: 0.0 if t < T_P0 else front(t, T_P0, T_P0 + 0.9, s), step=0.1)
water_column("PW2", P2, 30, 6.4, lambda s, t: 0.0 if t < T_P0 else front(t, T_P0, c("the10") - 0.1, s), step=0.1)

# =====================================================================================================
# (V) the crossover valve cut open
# =====================================================================================================
VX = 7000.0
box("VBackdrop", VX - 500, VX + 500, 260, 264, -300, 400, M_BACK); box("VFloor", VX - 500, VX + 500, -400, 260, -124, -120, M_BACK)
box("VBack", VX - 55, VX + 55, 8, 14, -6, 46, M_BRASS); box("VTop", VX - 55, VX + 55, -14, 14, 40, 46, M_BRASS)
box("VBotL", VX - 55, VX - 34, -14, 14, -6, 0, M_BRASS); box("VBotM", VX - 26, VX + 26, -14, 14, -6, 0, M_BRASS); box("VBotR", VX + 34, VX + 55, -14, 14, -6, 0, M_BRASS)
box("VEndL", VX - 61, VX - 55, -14, 14, -6, 46, M_BRASS); box("VEndR", VX + 55, VX + 61, -14, 14, -6, 46, M_BRASS)
box("VSeatT", VX - 14, VX - 10, -10, 8, 26, 40, M_BRASS); box("VSeatB", VX - 14, VX - 10, -10, 8, 0, 14, M_BRASS)
VH = [(VX - 30, 0, -120), (VX - 30, 0, 0)]; VC = [(VX + 30, 0, 0), (VX + 30, 0, -120)]
curve_obj("VHotTube", VH, 6, M_TUBE); curve_obj("VColdTube", VC, 6, M_TUBE); curve_obj("VColdCore", VC, 4, M_COLDW)
T_VR = c("reaches")
water_column("VHotW", VH, 14, 4, lambda s, t: front(t, c("once") - 0.1, T_VR + 0.2, s) if t < c("now") else 1.0, step=0.1)
PLG = cyl("VPlunger", 9, 8, (VX + 2, 0, 20), M_STEEL, seg=32, axis="X")
WAX = cyl("VElement", 7, 22, (VX + 20, 0, 20), M_WAX, seg=32, axis="X"); set_origin(WAX, (VX + 31, 0, 20))
cyl("VSpring", 3, 22, (VX + 40, 0, 20), M_STEEL, seg=12, axis="X")
P0 = PLG.location.copy()
bake_loc(PLG, PW([(0, P0), (T_CL - 0.35, P0), (T_CL + 0.05, P0 + Vector((-10, 0, 0))), (DUR, P0 + Vector((-10, 0, 0)))]))
bake_scale(WAX, PW([(0, (1, 1, 1)), (T_CL - 0.35, (1, 1, 1)), (T_CL + 0.05, (1.45, 1, 1)), (DUR, (1.45, 1, 1))]))
glow(B_WAX, [(0, 0.0), (T_VR, 0.0), (T_CL, 2.5), (DUR, 2.5)])
VPATH = [(VX - 30, 0, -110), (VX - 30, 0, 20), (VX + 30, 0, 20), (VX + 30, 0, -110)]
beads("VCross", VPATH, 22, 2.4, M_CBEAD, [(c("while") + 0.1, T_CL)], 70.0)
beads("VHotIn", [(VX - 30, 0, -110), (VX - 30, 0, 20), (VX - 16, 0, 20)], 10, 2.4, M_HBEAD, [(T_VR - 0.3, DUR)], 80.0, once=True)
ring_burst("VClose", (VX - 8, -16, 20), [T_CL], R0=4, R1=40, dur=0.5, m_=M_RING, axis="Y")

# =====================================================================================================
# world + lights
# =====================================================================================================
fx.hdri("interior", strength=0.6, show_background=False)
area("HKeyU", (-700, -260, 240), 220, 1.6e5, (1.0, 0.94, 0.86), (-700, 110, 80))
area("HKeyL", (-100, -300, 240), 300, 2.0e5, (1.0, 0.94, 0.86), (-100, 120, 50))
area("HKeyB", (450, -260, 240), 240, 1.8e5, (1.0, 0.92, 0.82), (450, 120, 100))
area("HFill", (0, -500, 120), 600, 1.2e5, (0.75, 0.85, 1.0), (0, 140, 60))
SUN = area("HMorning", (700, -200, 220), 160, 0, (1.0, 0.78, 0.5), (500, 130, 120))[1]
for t_, v in [(0, 0), (T_HOW - 0.3, 0), (T_HOW, 1.5e5), (DUR, 1.5e5)]: SUN.energy = v; SUN.keyframe_insert("energy", frame=F(t_))
area("GKey", (GX - 200, -400, 400), 300, 2.4e5, (1.0, 0.94, 0.86), (GX, 0, 60)); area("GRim", (GX + 300, 250, 300), 300, 1.0e5, (0.7, 0.82, 1.0), (GX, 0, 60))
area("PKey", (PX - 200, -400, 300), 300, 1.6e5, (1.0, 0.94, 0.86), (PX, 0, 200)); area("PRim", (PX + 300, 250, 300), 300, 8e4, (0.7, 0.82, 1.0), (PX, 0, 200))
area("VKey", (VX - 160, -260, 140), 220, 1.4e5, (1.0, 0.94, 0.86), (VX, 0, 10)); area("VRim", (VX + 220, 200, 140), 220, 7e4, (0.7, 0.82, 1.0), (VX, 0, 10))
fx.glare(threshold=1.0, strength=0.35, size=7)

# =====================================================================================================
# camera (shots: (t, loc, target, lens[, "cut"]))
# =====================================================================================================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
TGT = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(TGT)
tc_ = cam.constraints.new("TRACK_TO"); tc_.target = TGT; tc_.track_axis = "TRACK_NEGATIVE_Z"; tc_.up_axis = "UP_Y"
cam_d.clip_start = 0.5; cam_d.clip_end = 80000
T_FOL = c("it3") - 0.3
SHOTS = [
    (0.0, (430, -30, 175), (530, 118, 150), 30),                                              # hook: shower, cold water pouring
    (c("the") - 0.15, (360, -120, 150), (470, 140, 90), 30),
    (c("the") - 0.15, (GX + 40, -560, 280), (GX, 0, 70), 32, "cut"),                         # G: jugs pile up
    (c("your2") - 0.15, (GX + 20, -480, 220), (GX, 0, 60), 32),
    (c("your2") - 0.15, (-150, -900, 650), (-90, 100, 60), 13.5, "cut"),                       # H wide: heater far from the shower
    (c("between") - 0.15, (-140, -850, 620), (-90, 100, 60), 13.5),
    (c("between") - 0.15, (-600, 10, 95), (-350, 138, 45), 30, "cut"),                       # dolly along the pipe
    (c("after") - 0.15, (300, 10, 95), (550, 138, 45), 30),
    (c("after") - 0.15, (-140, 30, 85), (-60, 138, 42), 34, "cut"),                          # pipe close: hot, then cools
    (c("so") - 0.15, (-110, 40, 78), (-60, 138, 42), 34),
    (c("so") - 0.15, (-560, -90, 160), (HX + 10, 125, 110), 30, "cut"),                      # heater: the front leaves
    (T_FOL, (-520, -60, 125), (HX + 20, 138, 60), 30),
]
for t in every(T_FOL, c("thats") - 0.2, 0.5):
    p = path_pt([Vector(q) for q in HOT_PTS], clamp01((t - (T_OP + 0.2)) / (T_H5 + 0.1 - T_OP - 0.2)))
    e_ = (t + (0.001 if t == T_FOL else 0), tuple(p + Vector((-60, -150, 55))), tuple(p + Vector((25, 0, 0))), 30)
    SHOTS.append(e_ + ("cut",) if t == T_FOL else e_)
SHOTS += [
    (c("thats") - 0.15, (440, -20, 165), (530, 120, 140), 32, "cut"),                        # shower: cold -> lukewarm -> hot
    (c("the7") - 0.15, (420, -40, 170), (530, 120, 140), 32),
    (c("the7") - 0.15, (PX, -760, 220), (PX, 0, 205), 30, "cut"),                            # P: longer + wider
    (c("the10") - 0.15, (PX, -700, 215), (PX, 0, 205), 30),
    (c("the10") - 0.15, (-560, -60, 160), (HX + 35, 128, 122), 32, "cut"),                   # pump at the heater
    (c("many") - 0.15, (-545, -40, 150), (HX + 35, 128, 122), 32),
    (c("many") - 0.15, (330, -90, 112), (370, 130, 58), 32, "cut"),                          # vanity cut open: the valve
    (c("while") - 0.15, (345, -60, 96), (370, 132, 58), 32),
    (c("while") - 0.15, (VX + 10, -260, 40), (VX, 0, 0), 32, "cut"),                         # V: crosses, then closes
    (c("now") - 0.15, (VX, -220, 30), (VX, 0, 5), 32),
    (c("now") - 0.15, (300, -40, 150), (370, 118, 92), 32, "cut"),                           # tap: already hot
    (c("some") - 0.15, (310, -30, 145), (370, 118, 92), 32),
    (c("some") - 0.15, (-600, 50, 170), (-640, 146, 150), 34, "cut"),                        # timer
    (c("or") - 0.15, (-605, 60, 165), (-640, 146, 150), 34),
    (c("or") - 0.15, (420, 60, 150), (470, 146, 130), 34, "cut"),                            # button
    (c("left") - 0.15, (430, 75, 145), (470, 146, 130), 34),
    (c("left") - 0.15, (-150, -900, 650), (-90, 100, 60), 13.5, "cut"),                        # wide: heat lost all day
    (T_HOW - 0.15, (-130, -950, 690), (-90, 100, 60), 13.5),
    (T_HOW - 0.15, (450, -20, 170), (530, 120, 150), 30, "cut"),                             # CTA pull-out
    (DUR, (320, -200, 190), (480, 140, 110), 30),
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
else: fx.bake_rigid(max(1, F(T_JUG0) - 2), F(c("your2")) + 2)
print("[fx] fluid not used: water inside the x-ray pipes reads better as temperature-coloured segments + beads than as a Mantaflow sim")

# ================= export =================
AP = {"h_heater": (HX, HY - 28, 120), "h_shower": (530, 122, 186), "h_pipe": (450, 138, 42.5), "h_pump": (HX + 45, 120, 128), "h_valve": (370, 132, 64),
      "h_timer": (-640, 141.5, 158), "h_button": (470, 144, 134), "h_faucet": (370, 122, 96), "h_cold": (100, 141, 27),
      "p_short": (PX - 70, 0, 170), "p_long": (PX + 70, 0, 420), "v_element": (VX + 20, -7, 27), "v_plunger": (VX + 2, -9, 29), "v_cold": (VX + 30, -6, -60), "v_hot": (VX - 30, -6, -60)}
anchors = {k: [] for k in AP}
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr)
    for k, p_ in AP.items():
        p = world_to_camera_view(scene, cam, Vector(p_))
        anchors[k].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4], "jugs": round(T_JUG0, 3), "flash_hot": round(T_AF, 3), "cool": round(T_CO, 3), "tap_open": round(T_OP, 3),
          "front_end": round(T_H5, 3), "luke": round(c("then") - 0.05, 3), "hot_spray": round(c("then2") - 0.05, 3), "pump_on": round(T_PU, 3), "doors_off": round(c("many") - 0.3, 3),
          "cross": round(c("while"), 3), "hot_arrives": round(T_VR, 3), "close": round(T_CL, 3), "tap_hot": round(c("now") + 0.3, 3), "timer": round(c("timer"), 3),
          "button": round(c("button"), 3), "heat_loss": round(T_LF + 0.3, 3), "cta": round(T_HOW - 0.15, 3)}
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
