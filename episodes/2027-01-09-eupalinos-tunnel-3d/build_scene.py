# How Greek crews dug a tunnel through a mountain from both ends and met (3d-131): the Tunnel of Eupalinos, Samos.
# Sets (1 unit = 1 m): (S) the mountain cut in half at y = 0 (section face) with the tunnel line, the level floor and the water trench,
#   the city on the left coast, the spring on the right, the sea; (A) the same mountain whole, for aerials + the plan view (glowing tunnel
#   lines projected over it: the drift that misses, the one straight line, the sharp turn); (T) a real-size tunnel piece at x = 5000:
#   the last rock wall between the two crews breaks (rigid body), then the tunnel today with lights.
# Generic, no people (crews = warm lanterns + chips), no numerals in 3D. Tunnel and trench exaggerated in the wide shots.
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
random.seed(131)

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
scene.gravity = (0.0, 0.0, -9.81)                # m/s^2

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
    return fx.pbr(tex, scale=scale_per_m, dirt=dirt, name=name, bright=bright)   # scene unit = m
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
M_ROCK, B_ROCK = mat("CutRock", (0.5, 0.45, 0.38), 0.85)
try:
    nt = M_ROCK.node_tree; N = nt.nodes; L = nt.links
    tc = N.new("ShaderNodeTexCoord"); wv = N.new("ShaderNodeTexWave"); wv.bands_direction = "Z"; wv.inputs["Scale"].default_value = 0.004
    wv.inputs["Distortion"].default_value = 6.0; wv.inputs["Detail"].default_value = 4.0
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.08
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.inputs["Factor"].default_value = 0.35
    rp = N.new("ShaderNodeValToRGB"); rp.color_ramp.elements[0].color = (0.07, 0.055, 0.04, 1); rp.color_ramp.elements[1].color = (0.24, 0.19, 0.14, 1)
    L.new(tc.outputs["Object"], wv.inputs["Vector"]); L.new(tc.outputs["Object"], nz.inputs["Vector"]); L.new(wv.outputs["Fac"], rp.inputs["Fac"])
    L.new(rp.outputs["Color"], mx.inputs[6]); L.new(nz.outputs["Color"], mx.inputs[7]); L.new(mx.outputs[2], B_ROCK.inputs["Base Color"])
except Exception as e: print("[scene] strata skipped", e)          # section face (1 repeat per 20 m)
M_GROUND = pbr("forrest_ground_01", 0.04, 0.2, "Hillside", bright=1.2)
M_TROCK = pbr("rocky_terrain_02", 0.6, 0.35, "TunnelRock", bright=1.3)      # real-size tunnel walls
M_HOUSE = pbr("painted_plaster_wall", 0.5, 0.25, "HouseWall", bright=1.2)
M_ROOF, _ = mat("Roof", (0.55, 0.22, 0.12), 0.7)
M_SEA, B_SEA = mat("Sea", (0.02, 0.09, 0.15), 0.12)
M_TREE, _ = mat("Tree", (0.06, 0.16, 0.05), 0.8)
M_N, B_N = emat("CrewNorth", GOLD, 3.5)
M_S, B_S = emat("CrewSouth", CYAN, 3.5)
M_LINE, B_LINE = emat("SurveyLine", GOLD, 0.0)
M_LEVEL, B_LEVEL = emat("LevelLine", CYAN, 0.0)
M_MISS, _ = emat("MissLine", RED, 8.0)
M_WATER, B_WATER = mat("WaterBead", (0.45, 0.75, 1.0), 0.05, emit_rgb=BLUE); B_WATER.inputs["Emission Strength"].default_value = 3.0
M_TRENCH, B_TRENCH = mat("TrenchWater", (0.03, 0.2, 0.6), 0.05, emit_rgb=(0.1, 0.45, 1.0)); B_TRENCH.inputs["Emission Strength"].default_value = 0.6
M_GOLDR, _ = emat("GoldRing", GOLD, 6.0)
M_GREENR, _ = emat("GreenRing", GREEN, 6.0)
M_LAMP, _ = emat("LampBulb", (1.0, 0.7, 0.35), 12.0)
M_BACK, _ = mat("Backdrop", (0.012, 0.013, 0.016), 0.9)
def no_shadow(o):
    try: o.visible_shadow = False
    except Exception: pass
    return o
def pipe(name, pts, r, m_): return curve_obj(name, [tuple(p) for p in pts], r, m_)
def draw_keys(o, keys):
    cu = o.data
    for t_, v in keys: cu.bevel_factor_end = v; cu.keyframe_insert("bevel_factor_end", frame=F(t_))
    linearize(cu)

# =====================================================================================================
# terrain: one mountain (Kastro-like ridge, illustrative), coast plains, the sea at z = 0
# =====================================================================================================
def hgt(x, y):
    m = 320.0 * math.exp(-((x / 400.0) ** 2 + (y / 300.0) ** 2))
    m += 9.0 * math.sin(x / 37.0) * math.cos(y / 29.0) * math.exp(-((x / 600.0) ** 2))
    r = math.hypot(x, y * 1.6)
    coast = 12.0 * (1.0 - clamp01((r - 1000.0) / 160.0)) - 6.0
    return max(m + coast, -6.0)
def terrain(name, y0, y1, m_, step=15.0):
    bm = bmesh.new(); xs = [-1600 + step * i for i in range(int(3200 / step) + 1)]; ys = []
    y = y0
    while y <= y1 + 1e-6: ys.append(y); y += step
    V = [[bm.verts.new((x, yy, hgt(x, yy))) for x in xs] for yy in ys]
    for j in range(len(ys) - 1):
        for i in range(len(xs) - 1): bm.faces.new([V[j][i], V[j][i + 1], V[j + 1][i + 1], V[j + 1][i]])
    o = mesh_obj(name, bm, m_)
    try: o.data.shade_smooth()
    except Exception: pass
    return o
FULL = terrain("MountainFull", -1300, 1300, M_GROUND, step=20.0)
HALF = terrain("MountainHalf", 0, 1300, M_GROUND, step=20.0)
# section face along y = 0
bm = bmesh.new(); xs = [-1600 + 10 * i for i in range(321)]
top = [bm.verts.new((x, 0, hgt(x, 0))) for x in xs]; bot = [bm.verts.new((x, 0, -2200)) for x in xs]
for i in range(len(xs) - 1): bm.faces.new([bot[i], bot[i + 1], top[i + 1], top[i]])
CUT = mesh_obj("SectionFace", bm, M_ROCK)
SEA = box("Sea", -6000, 6000, 1.0, 6000, -60, 0.2, M_SEA)
SEAF = box("SeaFront", -6000, 6000, -6000, 0, -60, 0.2, M_SEA)
TREE = cone_at("TreeProto", (0, 0, 0), (0, 0, 1), 3.5, 11.0, M_TREE, seg=6)
fx.scatter(FULL, TREE, density=0.0025, scale_min=1.6, scale_max=3.0, seed=5)
# the city on the south (right) coast, the spring on the north (left) slope
HOUSES = []
rnd = random.Random(31)
for k in range(26):
    x, y = rnd.uniform(800, 980), rnd.uniform(5, 220); z = hgt(x, y); w = rnd.uniform(8, 14); d = rnd.uniform(8, 12)
    HOUSES.append(box(f"House{k}", x - w / 2, x + w / 2, y - d / 2, y + d / 2, z - 1, z + 7, M_HOUSE, bevel=0.3))
    box(f"Roof{k}", x - w / 2 - 0.5, x + w / 2 + 0.5, y - d / 2 - 0.5, y + d / 2 + 0.5, z + 7, z + 8.5, M_ROOF)
SPX = -620; SPZ = hgt(SPX, 0) + 0.5
SPRING = cyl("Spring", 18, 1.2, (SPX, 30, SPZ), M_TRENCH, seg=32)
ring_burst("SpringRing", (SPX, 0, SPZ + 3), [C["spring"]], R0=5, R1=70, dur=0.7, m_=M_GOLDR, axis="Z", r=1)
CITYR = ring_burst("CityRing", (890, 0, 14), [C["city"]], R0=5, R1=120, dur=0.7, m_=M_GOLDR, axis="Z", r=1)
TZ = 75.0; XN, XS = -482.0, 482.0       # tunnel level + portals (north = left, south = right)
beads("SpringFlow", [(SPX, -2, SPZ + 1), (XN - 40, -2, TZ + 8), (XN, -2, TZ)], 6, 4.0, M_WATER, [(C["spring"], C["so"] - 0.1)], 60.0)
# =====================================================================================================
# section overlays at y = -2 (in front of the cut face): the two crews, the single-crew compare, the level, the trench
# =====================================================================================================
NT = pipe("TunnelNorth", [(XN, -2, TZ), (2, -2, TZ)], 11.0, M_N); NT.data.bevel_factor_mapping_end = "SPLINE"
ST = pipe("TunnelSouth", [(XS, -2, TZ), (-2, -2, TZ)], 11.0, M_S); ST.data.bevel_factor_mapping_end = "SPLINE"
for o in (NT, ST):
    draw_keys(o, [(0.0, 0.0), (0.4, 0.0), (C["met"], 1.0), (C["instead"] - 0.05, 1.0), (C["instead"], 0.0), (C["two2"], 0.0), (C["but2"] - 0.2, 1.0)])
ONE = pipe("TunnelOneCrew", [(XN, -2.5, TZ), (XS, -2.5, TZ)], 11.0, M_N)
draw_keys(ONE, [(0.0, 0.0), (C["one"], 0.0), (C["two2"] - 0.05, 0.22), (C["two2"], 0.0)])
windows(ONE, [(C["one"] - 0.1, C["two2"])])
ring_burst("MeetRing", (0, -3, TZ), [C["met"], C["both"] + 1.2], R0=5, R1=90, dur=0.6, m_=M_GOLDR, axis="Y", r=1.2)
PLANNED = pipe("PlannedLine", [(XN, -2.2, TZ), (XS, -2.2, TZ)], 2.0, M_LINE); no_shadow(PLANNED)
glow(B_LINE, [(0.0, 0.0), (C["tunnel"] - 0.05, 0.0), (C["tunnel"] + 0.2, 6.0), (C["instead"] - 0.1, 6.0), (C["instead"], 0.0),
              (C["aim"] - 0.05, 0.0), (C["aim"] + 0.2, 8.0), (C["keep2"] + 0.4, 8.0), (C["keep2"] + 0.8, 0.0)])
LEVEL = pipe("LevelLine", [(XN - 60, -3, TZ + 9), (XS + 60, -3, TZ + 9)], 1.2, M_LEVEL); no_shadow(LEVEL)
glow(B_LEVEL, [(0.0, 0.0), (C["same2"] - 0.1, 0.0), (C["same2"] + 0.2, 8.0), (C["the13"] - 0.1, 8.0), (C["the13"], 0.0),
               (C["floor"] - 0.05, 0.0), (C["level"] + 0.2, 8.0), (C["so3"] + 0.4, 8.0), (C["so3"] + 0.8, 0.0)])
# trench: depth grows along the tunnel (exaggerated x2.5: ~4 m at the north end -> ~9 m at the south end)
bm = bmesh.new(); xs_ = [XN + (XS - XN) * i / 40 for i in range(41)]
tp = [bm.verts.new((x, -2.6, TZ - 12.0)) for x in xs_]
bt = [bm.verts.new((x, -2.6, TZ - 12.0 - 4.0 * (4.0 + 5.0 * (x - XN) / (XS - XN)))) for x in xs_]
for i in range(40): bm.faces.new([bt[i], bt[i + 1], tp[i + 1], tp[i]])
bt2 = [bm.verts.new((v.co.x, -1.6, v.co.z)) for v in bt]; tp2 = [bm.verts.new((v.co.x, -1.6, v.co.z)) for v in tp]
for i in range(40): bm.faces.new([tp2[i], tp2[i + 1], bt2[i + 1], bt2[i]]); bm.faces.new([tp[i], tp[i + 1], tp2[i + 1], tp2[i]]); bm.faces.new([bt2[i], bt2[i + 1], bt[i + 1], bt[i]])
bm.faces.new([tp[0], tp2[0], bt2[0], bt[0]]); bm.faces.new([bt[40], bt2[40], tp2[40], tp[40]])
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
TRENCH = mesh_obj("Trench", bm, M_TRENCH); set_origin(TRENCH, (XN, -2.6, TZ - 12.0))
windows(TRENCH, [(C["trench"] - 0.2, C["and6"])])
bake_scale(TRENCH, lambda t: (max(0.01, ease((t - C["trench"] + 0.1) / 1.6)), 1, max(0.01, ease((t - C["sloping"] + 0.3) / 2.6) * 0.75 + 0.25)))
beads("TrenchFlow", [(XN, -3.2, TZ - 22), (XS, -3.2, TZ - 40)], 14, 3.5, M_WATER, [(C["sloping"], C["and6"])], 120.0)

# =====================================================================================================
# plan view overlays (float over the whole mountain, seen from straight above): drift + miss, the one straight line, the sharp turn
# =====================================================================================================
PZ = 345.0
DN = pipe("PlanDriftN", [(XN, 0, PZ)] + [(XN + (60 - XN) * u, 60 * u * u, PZ) for u in (0.25, 0.5, 0.75, 1.0)], 9.0, M_N)
DS = pipe("PlanDriftS", [(XS, 0, PZ)] + [(XS + (-60 - XS) * u, -60 * u * u, PZ) for u in (0.25, 0.5, 0.75, 1.0)], 9.0, M_S)
for o in (DN, DS):
    windows(o, [(C["if"] - 0.1, C["so2"] - 0.1)]); draw_keys(o, [(0.0, 0.0), (C["drifted"] - 0.3, 0.0), (C["apart"] + 0.4, 0.75), (C["pass"], 0.75), (C["dark"], 1.0)])
ring_burst("MissRing", (0, 0, PZ + 2), [C["never"]], R0=8, R1=140, dur=0.7, m_=M_REDRING, axis="Z", r=2)
SURV = pipe("PlanSurvey", [(XN - 40, 0, PZ), (XS + 40, 0, PZ)], 6.0, M_LINE); windows(SURV, [(C["so2"] - 0.1, C["keep2"] - 0.1), (C["and6"] - 0.1, C["when"] - 0.1)])
# the sharp turn: the north line arrives a little off to the side, then turns across the south line's path
TN = pipe("PlanTurnN", [(XN, 9, PZ + 1), (18, 9, PZ + 1), (18, -24, PZ + 1)], 3.4, M_N)
PTS = pipe("PlanTurnS", [(XS, -1, PZ + 1.5), (-6, -1, PZ + 1.5)], 3.4, M_S)
for o in (TN, PTS): windows(o, [(C["and6"] - 0.1, C["when"] - 0.1)])
draw_keys(TN, [(0.0, 0.0), (C["near"] - 0.1, 0.0), (C["end2"] + 0.2, 0.86), (C["sharp"], 0.86), (C["sideways"] + 0.2, 1.0)])
draw_keys(PTS, [(0.0, 0.0), (C["near"] - 0.1, 0.0), (C["sideways"], 0.88), (C["across"], 0.88), (C["path"], 1.0)])
ring_burst("CrossRing", (18, -1, PZ + 3), [C["across"], C["broke"]], R0=3, R1=60, dur=0.6, m_=M_GOLDR, axis="Z", r=1.2)

# =====================================================================================================
# (T) real-size tunnel piece at x = 5000 (tunnel along x, 1.8 m x 1.8 m, floor z = 0), trench along the +y side of the floor
# =====================================================================================================
TX = 5000.0
box("TFloor", TX - 40, TX + 40, -0.9, 0.35, -1.5, 0.0, M_TROCK)
box("TTrenchBed", TX - 40, TX + 40, 0.35, 0.9, -1.5, -0.9, M_TROCK)
box("TTrenchWater", TX - 40, TX + 40, 0.36, 0.89, -0.95, -0.85, M_TRENCH)
box("TWallL", TX - 40, TX + 40, -3.0, -0.9, -1.5, 3.5, M_TROCK)
box("TWallR", TX - 40, TX + 40, 0.9, 3.0, -1.5, 3.5, M_TROCK)
box("TCeil", TX - 40, TX + 40, -3.0, 3.0, 1.8, 3.5, M_TROCK)
box("TEndA", TX - 41, TX - 40, -3, 3, -1.5, 3.5, M_TROCK); box("TEndB", TX + 40, TX + 41, -3, 3, -1.5, 3.5, M_TROCK)
WALLCH = []
rnd = random.Random(7)
for iy in range(4):
    for iz in range(4):
        y0 = -0.9 + 0.45 * iy; z0 = 0.45 * iz
        o = box(f"Chunk{iy}{iz}", TX - 0.25, TX + 0.25, y0 + 0.01, y0 + 0.44, z0 + 0.01, z0 + 0.44, M_TROCK)
        set_origin(o); o.rotation_euler = (rnd.uniform(-0.05, 0.05), rnd.uniform(-0.05, 0.05), rnd.uniform(-0.08, 0.08)); WALLCH.append(o)
TFLOOR = bpy.data.objects["TFloor"]
fx.rigid(WALLCH, passive=[TFLOOR], mass=40.0, friction=0.7, bounce=0.05)
for o in WALLCH:
    if o.rigid_body:
        o.rigid_body.kinematic = True; o.keyframe_insert("rigid_body.kinematic", frame=1); o.keyframe_insert("rigid_body.kinematic", frame=F(C["broke"]))
        o.rigid_body.kinematic = False; o.keyframe_insert("rigid_body.kinematic", frame=F(C["broke"]) + 1); linearize(o)
# the other crew's last blow: an animated (kinematic) ram pushes the loose chunks toward our side on "broke"
RAM = box("Ram", TX + 0.3, TX + 0.6, -0.7, 0.7, 0.3, 1.5, M_BACK); RAM.hide_render = True
fx.rigid([], passive=[RAM])
try:
    RAM.rigid_body.kinematic = True
    for t_, x_ in ((0.0, 0.0), (C["broke"] - 0.05, 0.0), (C["broke"] + 0.35, -0.75)):
        RAM.location.x = x_; RAM.keyframe_insert("location", index=0, frame=F(t_))
except Exception as e: print("[fx] ram skipped", e)
# lanterns: our crew (west of the wall) and the other crew (east, revealed when the wall falls)
LA = sphere("LanternA", 0.06, M_LAMP, (TX - 3.0, -0.6, 1.3)); LAL, LAD = point("LanternALight", (TX - 3.0, -0.6, 1.25), 220.0, (1.0, 0.65, 0.3), radius=0.1)
LB = sphere("LanternB", 0.08, M_LAMP, (TX + 4.0, 0.0, 1.0)); LBL, LBD = point("LanternBLight", (TX + 4.0, 0.0, 0.95), 0.0, (1.0, 0.65, 0.3), radius=0.1)
for t_, e_ in ((0.0, 0.0), (C["broke"] - 0.1, 0.0), (C["broke"] + 0.3, 700.0)): LBD.energy = e_; LBD.keyframe_insert("energy", frame=F(t_))
# today: a string of lights along the ceiling
TODAY = [sphere(f"Bulb{k}", 0.05, M_LAMP, (TX - 38 + 2.0 * k, -0.7, 1.7)) for k in range(39)]
for o in TODAY: windows(o, [(C["you"] - 0.2, DUR)])
TL_ = []
for k in range(7):
    o, d_ = point(f"TodayLight{k}", (TX - 30 + 10 * k, -0.4, 1.6), 0.0, (1.0, 0.8, 0.55), radius=0.2)
    for t_, e_ in ((0.0, 0.0), (C["you"] - 0.2, 0.0), (C["you"], 120.0)): d_.energy = e_; d_.keyframe_insert("energy", frame=F(t_))
CHIP = box("ChipEmitter", TX - 0.3, TX - 0.28, -0.8, 0.8, 0.1, 1.7, M_BACK); no_shadow(CHIP)
PCH = fx.particles(CHIP, "dust", F(C["but2"]), F(C["if"]), count=300)
PCH2 = fx.particles(CHIP, "dust", F(C["broke"]), F(C["off"] + 0.5), count=600)
for mod_ in (PCH, PCH2):
    try:
        ps = mod_.particle_system.settings; ps.particle_size = 0.012; ps.normal_factor = -0.6; ps.effector_weights.gravity = 0.3; ps.lifetime = 45
    except Exception as e: print("[fx] dust tune skipped", e)

# visibility per set: whole mountain for aerials + plan, half + section face for section shots
SEC = [(0.0, C["that"] - 0.1), (C["the4"] - 0.1, C["but2"] - 0.1), (C["keep2"] - 0.1, C["and6"] - 0.1)]
AER = [(C["that"] - 0.1, C["the4"] - 0.1), (C["if"] - 0.1, C["keep2"] - 0.1), (C["and6"] - 0.1, C["when"] - 0.1), (C["follow"] - 0.4, DUR)]
windows(FULL, AER); windows(HALF, SEC); windows(CUT, SEC); windows(SEAF, AER)
for o in (NT, ST, PLANNED, LEVEL): windows(o, SEC)
TREE2 = cone_at("TreeProto2", (0, 0, 0), (0, 0, 1), 3.5, 11.0, M_TREE, seg=6)
fx.scatter(HALF, TREE2, density=0.0025, scale_min=1.6, scale_max=3.0, seed=6)

# =====================================================================================================
# world + lights
# =====================================================================================================
fx.hdri("sunset", strength=0.8, show_background=False)
SKY = box("SkyCard", -60000, 60000, 15000, 15010, -3000, 30000, M_BACK); SKY.rotation_euler = (0, 0, 0)
try:
    sm = bpy.data.materials.new("Sky"); sm.use_nodes = True; nt = sm.node_tree; N = nt.nodes; N.clear(); L = nt.links
    tc = N.new("ShaderNodeTexCoord"); sep = N.new("ShaderNodeSeparateXYZ"); ramp = N.new("ShaderNodeValToRGB"); em = N.new("ShaderNodeEmission"); out = N.new("ShaderNodeOutputMaterial")
    L.new(tc.outputs["Generated"], sep.inputs[0]); L.new(sep.outputs["Z"], ramp.inputs["Fac"])
    ramp.color_ramp.elements[0].position = 0.08; ramp.color_ramp.elements[0].color = (1.0, 0.55, 0.28, 1)
    ramp.color_ramp.elements[1].position = 0.55; ramp.color_ramp.elements[1].color = (0.12, 0.2, 0.42, 1)
    L.new(ramp.outputs["Color"], em.inputs["Color"]); em.inputs["Strength"].default_value = 1.0; L.new(em.outputs[0], out.inputs["Surface"])
    SKY.data.materials.clear(); SKY.data.materials.append(sm); no_shadow(SKY)
except Exception as e: print("[scene] sky skipped", e)
sun_d = bpy.data.lights.new("Sun", "SUN"); sun_d.energy = 2.4; sun_d.color = (1.0, 0.85, 0.65); sun_d.angle = math.radians(3)
sun = bpy.data.objects.new("Sun", sun_d); scene.collection.objects.link(sun); sun.rotation_euler = (math.radians(62), math.radians(-10), math.radians(-35))
area("SectionFill", (0, -1500, 600), 900, 1.2e7, (0.95, 0.95, 1.0), (0, 0, 60))
fx.glare(threshold=1.0, strength=0.35, size=7)

# =====================================================================================================
# camera (shots: (t, loc, target, lens[, "cut"]))
# =====================================================================================================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
TGT = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(TGT)
tc_ = cam.constraints.new("TRACK_TO"); tc_.target = TGT; tc_.track_axis = "TRACK_NEGATIVE_Z"; tc_.up_axis = "UP_Y"
cam_d.clip_start = 0.05; cam_d.clip_end = 30000
W_CTA = C["follow"] - 0.4
PLAN_HI = (0, -60, 1700)
SHOTS = [
    (0.0, (0, -1300, 120), (0, 0, -150), 22),                                             # hook: section, both crews draw in
    (C["met"], (0, -1150, 110), (0, 0, -140), 23),
    (C["that"] - 0.1, (-1000, -1600, 650), (0, 0, 60), 22, "cut"),                      # aerial: the island mountain at sunset
    (C["keep"] - 0.1, (-1300, -1900, 820), (0, 0, 60), 21),
    (C["keep"], PLAN_HI, (0, 0, 0), 30, "cut"),                                          # plan: red ring where they must meet
    (C["the4"] - 0.1, (0, -1700, 160), (0, 0, -200), 20, "cut"),                          # section: spring + city
    (C["so"] - 0.1, (0, -1250, 120), (0, 0, -140), 22),
    (C["instead"] - 0.1, (0, -1300, 120), (0, 0, -150), 22),
    (C["but2"] - 0.1, (TX - 6, -0.2, 1.1), (TX, 0, 0.9), 18, "cut"),                    # in the dark tunnel, facing rock
    (C["if"] - 0.1, PLAN_HI, (0, 0, 0), 30, "cut"),                                      # plan: drift + miss
    (C["so2"] - 0.1, PLAN_HI, (0, 0, 0), 28),                                            # plan: one straight line
    (C["keep2"] - 0.1, (0, -1150, 120), (0, 0, -120), 23, "cut"),                          # section: same height
    (C["the13"] - 0.1, (120, -560, 120), (220, 0, 55), 26, "cut"),                       # section: level floor + trench
    (C["deep"], (380, -560, 110), (420, 0, 45), 26),
    (C["and6"] - 0.1, (0, -20, 900), (0, 0, 0), 30, "cut"),                             # plan zoom: the sharp turn
    (C["across"], (0, -10, 520), (0, 0, 0), 32),
    (C["when"] - 0.1, (TX - 6.5, 0.2, 1.1), (TX, 0, 0.8), 20, "cut"),                  # the last rock falls
    (C["off"], (TX - 5.5, 0.15, 1.1), (TX + 3, 0, 0.9), 20),
    (C["you"] - 0.1, (TX - 30, 0.0, 1.3), (TX - 10, 0, 1.1), 18, "cut"),                # today: walk inside
    (W_CTA, (TX - 22, 0.0, 1.3), (TX - 2, 0, 1.1), 18),
    (W_CTA, (-1100, -1700, 700), (0, 0, 60), 22, "cut"),                                # CTA aerial
    (DUR, (-1500, -2300, 900), (0, 0, 60), 21),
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
bake_scalar(cam_d, "dof.aperture_fstop", [max(5.6, min(22.0, 2.0 * (cl - ct).length)) for cl, ct in zip(cam_loc, cam_tgt)])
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
print("[fx] fluid not used: the water is a thin stream in a trench seen from far away (animated beads + a water strip read better)")
if "--no-rigid-bake" in ARGS: print("[fx] bake_rigid deferred")
else: fx.bake_rigid(max(1, F(C["broke"]) - 6), min(FRAMES, F(C["you"]) + 2))

# ---------- export cues (hero_from_scene.py stops here) ----------
# ================= export =================
AP = {"s_north": (XN, -3, TZ), "s_south": (XS, -3, TZ), "s_meet": (0, -3, TZ), "s_spring": (SPX, -2, SPZ + 4), "s_city": (890, 0, 16),
      "s_level": (-250, -3, TZ + 9), "s_floor": (200, -3, TZ - 11), "s_trench": (430, -3, TZ - 40), "p_miss": (0, 0, PZ), "p_line": (-250, 0, PZ),
      "p_turn": (18, -12, PZ), "t_wall": (TX, 0, 0.9), "t_lamp": (TX + 4, 0.0, 1.0), "t_trench": (TX - 6, 0.6, -0.9)}
anchors = {k: [] for k in AP}
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr)
    for k, p_ in AP.items():
        p = world_to_camera_view(scene, cam, Vector(p_))
        anchors[k].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4], "met": round(C["met"], 3), "aerial": round(C["that"], 3), "spring": round(C["spring"], 3),
          "city": round(C["city"], 3), "line": round(C["tunnel"], 3), "one": round(C["one"], 3), "two": round(C["two2"], 3), "dark": round(C["underground"], 3),
          "drift": round(C["drifted"], 3), "miss": round(C["never"], 3), "aim": round(C["aim"], 3), "level": round(C["same2"], 3), "trench": round(C["trench"], 3),
          "flow": round(C["sloping"], 3), "turn": round(C["sharp"], 3), "cross": round(C["across"], 3), "broke": round(C["broke"], 3), "today": round(C["you"], 3), "cta": round(W_CTA, 3)}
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
