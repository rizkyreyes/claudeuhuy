# Why a glass shower door can shatter by itself (3d-111): "A glass shower door can shatter with nobody touching it, because the glass is already fighting itself."
# Sets (1 unit = 1 cm): (R) shower corner at real size at x = 0: tiled walls, frameless tempered door on two hinges (the hook door is 360 pieces that
#   fall as rigid bodies), bump + edge chip, the edge/hinge check; (T) the sheet edge-on at ~60x at x = 1000: heated (orange), quenched by air jets,
#   skins cool first (cyan, compression arrows), core shrinks later (red, tension arrows), scratch can't open, crack web, the slab lets go (rigid);
#   (N) inside the glass at x = 2000: a nickel-sulfide speck grows into the tension core; heat-soak glow. Generic, no brand, no people, no numerals.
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
random.seed(111)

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
def flame_ring(name, center, R, n, r, length, tilt_deg, m_, wins, grow):
    """n flame cones around a burner cap (pointing out + up), grouped under an empty that grows 0 -> 1 at each grow time and stays (until its window ends)."""
    root = empty(name + "Root", center)
    for k in range(n):
        a = 2 * math.pi * k / n; d = Vector((math.cos(a), math.sin(a), 0)); tl = math.radians(tilt_deg)
        dirv = d * math.cos(tl) + Vector((0, 0, math.sin(tl)))
        cone_at(f"{name}{k}", tuple(d * R), tuple(dirv), r, length * random.uniform(0.85, 1.15), m_, root)
    windows(root, wins)
    keys = [(0, 0.01)]
    for i, g in enumerate(grow):
        if i: keys.append((g - 0.05, 1.0))
        keys += [(g - 0.02, 0.01), (g + 0.25, 1.0)]
    keys.sort(key=lambda kv: kv[0])
    fn = PW(keys)
    bake_scale(root, lambda t: (lambda s: (max(0.01, s), max(0.01, s), max(0.01, s) * (1 + 0.06 * math.sin(23 * t))))(fn(t)))
    return root
def bolt(name, p0, p1, m_, times, n=7, jit=0.18, r=0.05, dur=0.07, seed=0):
    """A jagged spark between p0 and p1, shown for `dur` at every time in `times` (two shapes alternate)."""
    rnd = random.Random(seed); p0, p1 = Vector(p0), Vector(p1); L = (p1 - p0).length; out = []
    for v_ in range(2):
        pts = [p0]
        for i in range(1, n):
            q = p0.lerp(p1, i / n) + Vector((rnd.uniform(-1, 1), rnd.uniform(-0.3, 0.3), rnd.uniform(-1, 1))) * jit * L
            pts.append(q)
        pts.append(p1)
        o = curve_obj(f"{name}V{v_}", [tuple(p) for p in pts], r, m_)
        ws = [(t, t + dur) for k, t in enumerate(sorted(times)) if k % 2 == v_]
        windows(o, ws); out.append(o)
    return out
def parent_keep(child, par):
    bpy.context.view_layer.update(); child.parent = par; child.matrix_parent_inverse = par.matrix_world.inverted()
def flame_jet(name, base, direction, r, length, m_, wins, g):
    root = empty(name + "Root", base); cone_at(name, (0, 0, 0), direction, r, length, m_, root); windows(root, wins)
    fn = PW([(0, 0.01), (g - 0.02, 0.01), (g + 0.25, 1.0), (DUR, 1.0)])
    bake_scale(root, lambda t: (lambda s_: (s_, s_, s_ * (1 + 0.08 * math.sin(19 * t + base[0]))))(max(0.01, fn(t))))
    return root
def every(t0, t1, step):
    out, t = [], t0
    while t <= t1 + 1e-6: out.append(round(t, 3)); t += step
    return out

# ---------- materials ----------
M_BACK = mat("StudioBack", (0.03, 0.035, 0.045), 0.8)[0]
M_TILE = pbr("interior_tiles", 2.0, 0.15, "ShowerTile")
M_WALL = pbr("painted_plaster_wall", 1.0, 0.2, "BathWall")
M_GLASS, B_GLASS = glass("DoorGlass", (0.90, 0.97, 0.98), 0.02, 1.5)
M_PIECE, _ = glass("GlassPiece", (0.85, 0.96, 0.98), 0.08, 1.5)
M_CHROME = mat("Chrome", (0.85, 0.85, 0.87), 0.12, 1.0)[0]
M_HINGE, B_HINGE = mat("Hinge", (0.80, 0.80, 0.82), 0.18, 1.0, emit_rgb=RED)
M_EDGE, B_EDGE = emat("EdgeGlow", GREEN, 0.0)
M_CHIP, B_CHIP = emat("ChipGlow", RED, 0.0)
M_SKIN, B_SKIN = mat("SkinGlass", (0.80, 0.93, 0.97), 0.1, emit_rgb=ORANGE)
B_SKIN.inputs["Transmission Weight"].default_value = 0.7; B_SKIN.inputs["IOR"].default_value = 1.5
M_CORE, B_CORE = mat("CoreGlass", (0.80, 0.93, 0.97), 0.1, emit_rgb=ORANGE)
B_CORE.inputs["Transmission Weight"].default_value = 0.7; B_CORE.inputs["IOR"].default_value = 1.5
M_CMP, _ = emat("CompArrow", CYAN, 5.0)
M_TEN, _ = emat("TensArrow", RED, 5.0)
M_AIR, _ = emat("AirBead", (0.75, 0.92, 1.0), 3.0)
M_CRACK, _ = emat("CrackLine", (1.0, 1.0, 1.0), 8.0)
M_NIS, B_NIS = mat("NiS", (0.75, 0.62, 0.25), 0.3, 1.0, emit_rgb=GOLD)
M_STEEL = mat("Steel", (0.6, 0.6, 0.62), 0.3, 1.0)[0]
M_OVEN, B_OVEN = emat("OvenGlow", ORANGE, 0.0)
c = cue

# =====================================================================================================
# (R) shower corner at real size (x = 0): tiled walls, frameless tempered door on two hinges, handle; shatter (hook), bump + chip, the check
# =====================================================================================================
FLOOR = box("RFloor", -300, 300, -300, 200, -2, 0, M_TILE)
box("RPan", -45, 120, 0, 100, 0, 5, M_TILE)
box("RWallL", -46, -40, 0, 100, 0, 230, M_TILE); box("RWallB", -46, 120, 100, 106, 0, 230, M_TILE)
box("RWallOutL", -300, -46, 100, 106, 0, 260, M_WALL)
box("RFixed", 37.5, 118, -0.5, 0.5, 5, 195, M_GLASS)
box("RCurb", 37, 120, -1.5, 1.5, 4, 6, M_CHROME)
DOORP = empty("RDoorPivot", (-39, 0, 0))
DOOR = box("RDoor", 1.5, 76, -0.5, 0.5, 5, 195, M_GLASS, DOORP)
EDGE = box("RDoorEdgeGlow", 75.6, 76.4, -0.7, 0.7, 5, 195, M_EDGE, DOORP)
cyl("RHandle", 1.2, 30, (70, -4, 105), M_CHROME, DOORP, seg=16)
for zz in (40, 160):
    box(f"RHinge{zz}", -2, 8, -2.4, 2.4, zz - 5, zz + 5, M_HINGE, DOORP, bevel=0.4)
CHIP = box("RChip", 75, 76.8, -0.9, 0.9, 98, 104, M_CHIP, DOORP)
glow(B_CHIP, [(0, 0.0), (c("chip") - 0.1, 0.0), (c("chip") + 0.2, 6.0), (c("call") + 0.5, 6.0), (c("follow") - 0.4, 0.0), (DUR, 0.0)])
glow(B_HINGE, [(0, 0.0), (c("hinge") - 0.15, 0.0), (c("hinge") + 0.1, 3.0), (c("so3"), 3.0), (c("hinges") - 0.1, 3.0), (c("call"), 1.0), (c("follow") - 0.4, 0.0), (DUR, 0.0)])
glow(B_EDGE, [(0, 0.0), (c("edges") - 0.15, 0.0), (c("edges") + 0.15, 5.0), (c("follow") - 0.4, 5.0), (c("follow"), 0.0), (DUR, 0.0)])
windows(CHIP, [(c("chip") - 0.1, c("follow") - 0.4)]); windows(EDGE, [(c("edges") - 0.15, c("follow"))])
DOORP.rotation_mode = "XYZ"
SW = PW([(0, 0.0), (c("bumped") - 0.3, 0.0), (c("bumped") - 0.05, -0.32), (c("bumped") + 0.12, 0.0), (DUR, 0.0)])
bake(DOORP, "rotation_euler", 2, [SW(t) for t in TS])
# hook: the door is a grid of small pieces, held (kinematic) until "shatter", then rigid; the intact door is hidden over that window
T_SH = c("shatter")
W_HOOK = (T_SH - 0.02, c("keep") + 0.6)
PIECES = []
rnd = random.Random(11)
for i in range(12):
    for j in range(30):
        x0 = -37.5 + 6.25 * i; z0 = 5 + 6.33 * j
        o = box(f"RPc{i}_{j}", x0 + 0.15, x0 + 6.1, -0.5, 0.5, z0 + 0.15, z0 + 6.2, M_PIECE); set_origin(o); PIECES.append(o)
fx.rigid(PIECES, passive=[FLOOR, bpy.data.objects["RPan"]], mass=0.02, friction=0.6, bounce=0.15)
for o in PIECES:
    try:
        o.rigid_body.kinematic = True; o.keyframe_insert("rigid_body.kinematic", frame=1); o.keyframe_insert("rigid_body.kinematic", frame=F(T_SH))
        o.rigid_body.kinematic = False; o.keyframe_insert("rigid_body.kinematic", frame=F(T_SH) + 1); linearize(o)
    except Exception as e: print("[fx] piece kinematic key skipped", e); break
for o in PIECES: windows(o, [W_HOOK])
windows(DOOR, [(0, W_HOOK[0]), (W_HOOK[1], DUR)])
# crack web flashing across the door just before it falls
for k in range(10):
    a = 2 * math.pi * k / 10; p0 = Vector((50, -0.8, 110)); pts = [p0]
    for s_ in range(1, 6): pts.append(p0 + Vector((math.cos(a) * 14 * s_ + rnd.uniform(-4, 4), 0, math.sin(a) * 20 * s_ + rnd.uniform(-4, 4))))
    o = curve_obj(f"RCrack{k}", [tuple(p) for p in pts], 0.25, M_CRACK); windows(o, [(T_SH - 0.25, T_SH + 0.05)])
fx.particles(sphere("RShardEmit", 2, M_PIECE, (50, -2, 110), sub=1), "dust", F(T_SH), F(T_SH + 0.3), count=200)

# =====================================================================================================
# (T) the glass sheet edge-on at ~60x (x = 1000): heated, quenched, skins in compression + core in tension, scratch, crack + let-go (rigid)
# =====================================================================================================
TX = 1000.0
box("TBack", TX - 600, TX + 600, 200, 204, -300, 400, M_BACK); box("TFloor", TX - 600, TX + 600, -300, 200, -122, -120, M_BACK)
SL = empty("TSlabRoot", (TX, 0, 0))
SKIN_T = box("TSkinTop", -150, 150, -40, 40, 18, 30, M_SKIN, SL); SKIN_B = box("TSkinBot", -150, 150, -40, 40, -30, -18, M_SKIN, SL)
CORE = box("TCore", -150, 150, -40, 40, -18, 18, M_CORE, SL)
T_HEAT, T_COOL = c("heated"), c("blasted")
SKC = [(0, (0.25, 0.25, 0.25)), (T_HEAT, (1.0, 0.45, 0.12)), (c("soft"), (1.0, 0.55, 0.18)), (c("outside") + 0.2, (1.0, 0.55, 0.18)), (c("first"), CYAN), (DUR, CYAN)]
COC = [(0, (0.25, 0.25, 0.25)), (T_HEAT, (1.0, 0.45, 0.12)), (c("soft"), (1.0, 0.55, 0.18)), (c("later"), (1.0, 0.55, 0.18)), (c("shrinks") + 0.4, RED), (DUR, RED)]
ecolor_keys(B_SKIN, SKC); ecolor_keys(B_CORE, COC)
glow(B_SKIN, [(0, 0.0), (T_HEAT - 0.1, 0.0), (c("soft"), 3.0), (c("first"), 0.8), (c("energy"), 0.8), (c("energy") + 0.4, 1.8), (c("inside") + 0.4, 0.8), (DUR, 0.8)])
glow(B_CORE, [(0, 0.0), (T_HEAT - 0.1, 0.0), (c("soft"), 3.0), (c("later"), 3.0), (c("shrinks") + 0.4, 0.6), (c("energy"), 0.6), (c("energy") + 0.4, 1.6), (c("inside") + 0.4, 0.6), (DUR, 0.6)])
# air jets: two nozzle rows, beads blasting both faces
for side in (1, -1):
    box(f"TNozzleBar{side}", TX - 160, TX + 160, -20, 20, side * 72, side * 80, M_STEEL)
    for k in range(11):
        x = TX - 140 + 28 * k
        cone_at(f"TNozzle{side}_{k}", (x, 0, side * 72), (0, 0, -side), 4, 8, M_STEEL)
        beads(f"TAir{side}_{k}_", [(x, -30, side * 64), (x, -30, side * 32)], 3, 1.8, M_AIR, [(T_COOL - 0.05, c("the4"))], 120.0)
# arrows: compression in the skins (pointing to each other), tension in the core (pointing apart)
def harrow(name, x, z, d, m_, L=34):
    root = empty(name, (x, -42, z)); cyl(name + "S", 2.2, L, (d * L / 2, 0, 0), m_, root, seg=12, axis="X")
    cone_at(name + "H", (d * L, 0, 0), (d, 0, 0), 5, 10, m_, root, seg=12); return root
ARW = []
for side, zz in ((1, 24), (-1, -24)):
    for x0, d in ((TX - 130, 1), (TX + 130, -1)): ARW.append((harrow(f"TCmp{side}{d}", x0, zz, d, M_CMP), "c"))
for x0, d in ((TX - 30, -1), (TX + 30, 1)): ARW.append((harrow(f"TTen{d}", x0, 0, d, M_TEN), "t"))
for a_, kind in ARW:
    t0 = c("inward") - 0.2 if kind == "c" else c("stretched")
    windows(a_, [(t0, c("if"))])
    bake_scale(a_, lambda t, t0=t0: (lambda s: (s, s, s))(max(0.01, pop(t, t0, 0.3))))
# scratch on the top skin that can't open
SCR = cone_at("TScratch", (TX + 60, -41, 30), (0, 0, -1), 3, 8, M_BACK); windows(SCR, [(c("small") - 0.1, c("but"))])
bake_scale(SCR, lambda t: (1, 1, 1 + 0.25 * math.sin(14 * t) * clamp01((t - c("cant")) / 0.3)))
# crack: a white web from the core, then the slab lets go into pieces (rigid)
T_GO = c("once")
for k in range(12):
    a = 2 * math.pi * k / 12; p0 = Vector((TX + 10, -41, 0)); pts = [p0]
    for s_ in range(1, 7): pts.append(p0 + Vector((math.cos(a) * 24 * s_ + random.uniform(-6, 6), 0, math.sin(a) * 5 * s_ + random.uniform(-3, 3))))
    o = curve_obj(f"TCrack{k}", [tuple(p) for p in pts], 0.6, M_CRACK); windows(o, [(c("reaches") + 0.3 + 0.07 * k, T_GO + 0.35)])
SLPIECES = []
for i in range(20):
    for j in range(4):
        for kk in range(2):
            x0 = TX - 150 + 15 * i; z0 = -30 + 15 * j; y0 = -40 + 40 * kk
            m_ = M_SKIN if j in (0, 3) else M_CORE
            o = box(f"TPc{i}_{j}_{kk}", x0 + 0.4, x0 + 14.6, y0 + 0.4, y0 + 39.6, z0 + 0.4, z0 + 14.6, m_); set_origin(o); SLPIECES.append(o)
TFL = bpy.data.objects["TFloor"]
fx.rigid(SLPIECES, passive=[TFL], mass=0.3, friction=0.6, bounce=0.2)
for o in SLPIECES:
    try:
        p0 = o.location.copy(); d = (p0 - Vector((TX, 0, 0))); d = Vector((d.x * 0.03, d.y * 0.08, d.z * 0.25))   # stored energy: a small outward kick
        o.keyframe_insert("location", frame=F(T_GO)); o.location = p0 + d; o.keyframe_insert("location", frame=F(T_GO) + 2); o.location = p0
        o.rigid_body.kinematic = True; o.keyframe_insert("rigid_body.kinematic", frame=1); o.keyframe_insert("rigid_body.kinematic", frame=F(T_GO) + 2)
        o.rigid_body.kinematic = False; o.keyframe_insert("rigid_body.kinematic", frame=F(T_GO) + 3); linearize(o)
        o.rigid_body.angular_damping = 0.4
    except Exception as e: print("[fx] slab kinematic key skipped", e); break
W_SLP = (T_GO - 0.02, c("so2") + 0.2)
for o in SLPIECES: windows(o, [W_SLP])
windows(SL, [(0, W_SLP[0])])
# =====================================================================================================
# (N) inside the glass at ~2000x (x = 2000): skins (cyan) + core (red), a nickel-sulfide speck grows into the tension zone; heat-soak oven glow
# =====================================================================================================
NX = 2000.0
box("NBack", NX - 600, NX + 600, 200, 204, -300, 400, M_BACK)
M_NSKIN, _ = mat("NSkin", (0.7, 0.9, 1.0), 0.1, emit_rgb=CYAN); bsdf_of(M_NSKIN).inputs["Emission Strength"].default_value = 1.2
M_NCORE, _ = mat("NCore", (1.0, 0.75, 0.7), 0.1, emit_rgb=RED); bsdf_of(M_NCORE).inputs["Emission Strength"].default_value = 0.9
box("NSkinT", NX - 220, NX + 220, -60, 60, 60, 110, M_NSKIN); box("NSkinB", NX - 220, NX + 220, -60, 60, -110, -60, M_NSKIN)
box("NCore", NX - 220, NX + 220, -60, 60, -60, 60, M_NCORE)
NIS = sphere("NNiS", 6, M_NIS, (NX + 30, -62, 30), sub=3)
GROW = PW([(0, 1.0), (c("grow") - 0.2, 1.0), (c("zone"), 1.9), (DUR, 1.9)])
DRIFT = PW([(0, 30.0), (c("grow") - 0.2, 30.0), (c("zone"), 8.0), (DUR, 8.0)])
bake_scale(NIS, lambda t: (GROW(t), GROW(t), GROW(t)))
bake_loc(NIS, lambda t: (NX + 30, -62, DRIFT(t)))
glow(B_NIS, [(0, 0.0), (c("speck") - 0.1, 0.0), (c("speck") + 0.2, 2.5), (c("heatsoak"), 2.5), (DUR, 2.5)])
ring_burst("NStress", (NX + 30, -70, 8), [c("zone") - 0.1, c("zone") + 0.2], R0=8, R1=60, dur=0.6, m_=M_REDRING, axis="Y")
OVEN = box("NOven", NX - 400, NX + 400, 120, 122, -300, 300, M_OVEN)
glow(B_OVEN, [(0, 0.0), (c("heatsoak") - 0.1, 0.0), (c("heatsoak") + 0.4, 2.0), (c("out") + 0.3, 2.0), (c("out") + 0.6, 0.0), (DUR, 0.0)])
for k in range(8):
    o = curve_obj(f"NCrack{k}", [(NX + 30, -64, 8)] + [(NX + 30 + math.cos(2 * math.pi * k / 8) * 30 * s_, -64, 8 + math.sin(2 * math.pi * k / 8) * 30 * s_) for s_ in (1, 2, 3)], 0.8, M_CRACK)
    windows(o, [(c("weeds") - 0.05, c("other") - 0.1)])

# =====================================================================================================
# world + lights
# =====================================================================================================
fx.hdri("interior", strength=0.5, show_background=False)
area("RKey", (-160, -260, 230), 180, 2.2e5, (1.0, 0.95, 0.9), (20, 0, 100))
area("RFill", (200, -200, 120), 140, 7.0e4, (0.8, 0.88, 1.0), (20, 0, 100))
area("RTop", (40, 50, 240), 120, 6.0e4, (1.0, 0.97, 0.92), (20, 40, 80))
area("TKey", (TX - 260, -360, 200), 300, 2.4e5, (1.0, 0.94, 0.86), (TX, 0, 0))
area("TRim", (TX + 300, 160, 160), 260, 9.0e4, (0.7, 0.82, 1.0), (TX, 0, 0))
area("NKey", (NX - 260, -380, 200), 300, 1.6e5, (1.0, 0.94, 0.86), (NX, 0, 0))
fx.glare(threshold=1.0, strength=0.45, size=7)

# =====================================================================================================
# camera
# =====================================================================================================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
TGT = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(TGT)
tc_ = cam.constraints.new("TRACK_TO"); tc_.target = TGT; tc_.track_axis = "TRACK_NEGATIVE_Z"; tc_.up_axis = "UP_Y"
cam_d.clip_start = 0.5; cam_d.clip_end = 80000
W_CTA = c("follow") - 0.4
SHOTS = [
    (0.0, (-60, -330, 150), (20, 0, 100), 32),                                                # hook: shower door, it shatters on "shatter"
    (T_SH + 0.6, (-40, -300, 110), (20, 0, 60), 32),                                         # pieces pile in the pan
    (c("shower2") - 0.2, (40, -300, 120), (20, 0, 100), 30, "cut"),                           # intact door: tempered glass
    (c("to") - 0.2, (TX - 60, -520, 60), (TX, 0, 0), 30, "cut"),                             # T: heated, quenched
    (c("the3") - 0.2, (TX - 20, -430, 20), (TX, 0, 0), 32),
    (c("so") - 0.2, (TX, -470, 10), (TX, 0, 0), 30),                                          # compression / tension arrows
    (c("small") - 0.2, (TX + 70, -220, 40), (TX + 60, 0, 22), 36, "cut"),                     # scratch can't open
    (c("but") - 0.2, (TX, -500, 20), (TX, 0, 0), 30, "cut"),                                  # energy locked, crack, let go
    (c("once") + 0.4, (TX + 20, -560, 0), (TX, 0, -50), 30),
    (c("so2") - 0.2, (NX - 40, -460, 20), (NX, 0, 0), 30, "cut"),                             # N: NiS speck
    (c("over") - 0.2, (NX + 30, -330, 20), (NX + 30, 0, 10), 32),
    (c("other") - 0.2, (110, -150, 120), (76, 0, 100), 34, "cut"),                            # R: door edge, bump + chip
    (c("glass6") - 0.2, (40, -140, 165), (0, 0, 155), 36, "cut"),                             # hinge
    (c("so3") - 0.2, (130, -190, 110), (76, 0, 105), 32, "cut"),                              # check edges + hinges
    (c("call") - 0.2, (100, -170, 108), (76, 0, 102), 34),
    (W_CTA, (10, -260, 120), (20, 0, 100), 32, "cut"),                                        # CTA pull-out
    (DUR, (-40, -360, 140), (20, 0, 100), 30),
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
else: fx.bake_rigid(max(1, F(T_SH) - 3), min(FRAMES, F(c("so2")) + 8))
print("[fx] fluid not used: no liquid in this story (shower water would only hide the glass)")

# ---------- export cues (hero_from_scene.py stops here) ----------
# ================= export =================
AP = {"r_door": (76, -1, 150), "r_hinge": (-36, -3, 160), "r_chip": (76.8, -1, 101), "r_edge": (76, -1, 60),
      "t_skin": (TX + 120, -41, 30), "t_core": (TX - 120, -41, 0), "t_scratch": (TX + 60, -41, 30), "n_nis": (NX + 30, -62, 30), "n_core": (NX - 150, -61, 0)}
anchors = {k: [] for k in AP}
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr)
    for k, p_ in AP.items():
        p = world_to_camera_view(scene, cam, Vector(p_))
        anchors[k].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4], "shatter": round(T_SH, 3), "heat": round(T_HEAT, 3), "quench": round(T_COOL, 3),
          "let_go": round(T_GO, 3), "nis_grow": round(c("grow"), 3), "stress": round(c("zone"), 3), "heatsoak": round(c("heatsoak"), 3),
          "bump": round(c("bumped") - 0.05, 3), "chip": round(c("chip"), 3), "hinge": round(c("hinge"), 3), "check": round(c("edges"), 3), "cta": round(W_CTA, 3)}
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
