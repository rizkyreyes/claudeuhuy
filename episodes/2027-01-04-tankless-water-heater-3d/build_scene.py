# How a tankless water heater works (3d-108): "A tankless water heater lights a fire every time you open a hot tap."
# Sets (1 unit = 1 cm): (R) a utility wall at real size at x = 0: a generic wall-hung gas tankless unit (cover turns x-ray), cold / hot / gas lines,
#   isolation valves with service ports, PVC vent, a ghost 50-gal tank for the "no tank" beats, bucket + pump + hoses for the flush;
#   (G) the same unit at ~3.5x with the front removed at x = 1000: inlet + flow-sensor turbine, control board, combustion fan, gas valve, igniter,
#   burner, copper heat-exchanger coil with fins, outlet temperature sensor, flue; (M) one exchanger tube at ~10x cut lengthwise at x = 2000:
#   hard water + calcium, scale layers growing, overheating, vinegar flush with flakes falling (rigid). Generic parts, no brand, no numerals, no people.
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
random.seed(108)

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
M_CASE = mat("UnitCase", (0.86, 0.86, 0.84), 0.35)[0]
M_CASEG, B_CASEG = glass("UnitCaseGlass", (0.92, 0.95, 1.0), 0.12)
M_INNER = mat("UnitInner", (0.10, 0.11, 0.12), 0.55, 0.4)[0]
M_STEEL = mat("Stainless", (0.72, 0.72, 0.73), 0.28, 1.0)[0]
M_COPPER, B_COPPER = mat("Copper", (0.85, 0.45, 0.25), 0.3, 1.0, emit_rgb=(1.0, 0.18, 0.06))
M_FIN = mat("Fins", (0.80, 0.50, 0.32), 0.35, 1.0)[0]
M_BRASS = mat("Brass", (0.80, 0.60, 0.30), 0.3, 1.0)[0]
M_PEX_B = mat("ColdPipe", (0.10, 0.30, 0.85), 0.4)[0]
M_PEX_R = mat("HotPipe", (0.80, 0.10, 0.08), 0.4)[0]
M_GASP = mat("GasPipe", (0.85, 0.70, 0.10), 0.45, 0.6)[0]
M_PVC = mat("VentPVC", (0.85, 0.85, 0.83), 0.4)[0]
M_HANDB = mat("HandleBlue", (0.08, 0.25, 0.90), 0.4)[0]
M_HANDR = mat("HandleRed", (0.85, 0.08, 0.05), 0.4)[0]
M_CER = mat("Ceramic", (0.93, 0.92, 0.89), 0.3)[0]
M_TIP = mat("ElectrodeTip", (0.70, 0.70, 0.72), 0.25, 1.0)[0]
M_PCB, B_PCB = mat("PCB", (0.08, 0.30, 0.14), 0.45, emit_rgb=GOLD)
M_CHIP = mat("Chip", (0.03, 0.03, 0.035), 0.5)[0]
M_PLAST = mat("BlackPlastic", (0.04, 0.04, 0.045), 0.5)[0]
M_SENS, B_SENS = mat("TempSensor", (0.05, 0.05, 0.06), 0.4, emit_rgb=GOLD)
M_FLOWG, _ = glass("FlowGlass", (0.85, 0.95, 1.0), 0.06)
M_DISP, B_DISP = emat("Display", CYAN, 0.0)
M_SPARK, _ = emat("Spark", (0.75, 0.85, 1.0), 60.0)
M_FLAME, _ = emat("Flame", (0.10, 0.30, 1.0), 4.5)
M_FLAMEO, _ = emat("FlameOrange", (1.0, 0.45, 0.12), 5.0)
M_GAS, _ = emat("GasBead", GOLD, 4.0)
M_AIR, _ = emat("AirBead", (1.0, 1.0, 1.0), 2.5)
M_COLD, _ = emat("ColdBead", BLUE, 4.0)
M_WARM, B_WARM = emat("WarmBead", BLUE, 4.0)
M_HOT, B_HOT = emat("HotBead", BLUE, 4.0)
M_CA, _ = emat("CalciumDot", (1.0, 1.0, 0.95), 3.0)
M_VIN, _ = emat("VinegarBead", GREEN, 4.0)
M_GHOST, B_GHOST = emat("GhostTank", (0.55, 0.75, 1.0), 0.0)
B_GHOST.inputs["Alpha"].default_value = 0.22
M_HEAT, _ = emat("HeatLoss", ORANGE, 5.0)
M_SCALE = pbr("rough_plaster_03", 2.0, 0.4, "ScaleCrust", bright=1.1)
M_SCALEF = mat("ScaleFlake", (0.86, 0.83, 0.74), 0.85)[0]
M_WATERG, B_WATERG = glass("WaterTube", (0.85, 0.93, 1.0), 0.02, 1.33)
M_WALL = pbr("painted_plaster_wall", 1.0, 0.25, "Wall")
M_FLOOR = pbr("concrete_floor_02", 1.0, 0.35, "Floor")
M_BUCKET = mat("Bucket", (0.92, 0.55, 0.12), 0.5)[0]
M_HOSE = mat("Hose", (0.15, 0.15, 0.16), 0.6)[0]
c = cue

# =====================================================================================================
# (R) utility wall at real size (x = 0): wall-hung gas tankless unit, cold / hot / gas lines, isolation valves with service ports, vent
# =====================================================================================================
FLOOR = box("RFloor", -320, 320, -320, 60, -2, 0, M_FLOOR)
box("RWall", -320, 320, 30, 33, 0, 270, M_WALL)
box("RCeiling", -320, 320, -320, 33, 270, 273, M_WALL)
box("RBodyBack", -23, 23, 27, 30, 120, 190, M_INNER, bevel=0.5)
for nm, a_ in (("RBodyL", (-23, -21.5, 6, 30, 120, 190)), ("RBodyR", (21.5, 23, 6, 30, 120, 190)), ("RBodyT", (-23, 23, 6, 30, 188.5, 190)), ("RBodyB", (-23, 23, 6, 30, 120, 121.5))):
    box(nm, *a_, M_CASE, bevel=0.4)
COVER = box("RCover", -23.5, 23.5, 3, 6, 119.5, 190.5, M_CASE, bevel=0.6)
COVERG = box("RCoverGlass", -23.5, 23.5, 3, 6, 119.5, 190.5, M_CASEG, bevel=0.6)
box("RDispFrame", -6, 6, 2.6, 3.1, 160, 168, M_PLAST)
box("RDisp", -5, 5, 2.4, 2.7, 161, 167, M_DISP)
glow(B_DISP, [(0, 0.0), (c("open") - 0.1, 0.0), (c("open") + 0.1, 3.0), (c("goes"), 3.0), (c("goes") + 0.2, 0.6), (c("follow") - 0.4, 0.6), (c("follow") - 0.2, 3.0), (DUR, 3.0)])
# inside the unit (seen through the x-ray cover): mini coil + mini burner
for k in range(6):
    z = 150 + 6 * k
    curve_obj(f"RCoil{k}", [(-16, 18, z), (16, 18, z), (16, 18, z + 6)] if k % 2 == 0 else [(16, 18, z), (-16, 18, z), (-16, 18, z + 6)], 1.0, M_COPPER)
box("RBurnerBox", -16, 16, 12, 24, 134, 140, M_STEEL)
XRAY = [(c("lights") - 0.2, c("keep") + 0.2), (c("follow") - 0.4, DUR)]
for o in (COVER,): windows(o, [(0, XRAY[0][0]), (XRAY[0][1], XRAY[1][0])])
windows(COVERG, XRAY)
RFL = [flame_jet(f"RFl{k}", (-14 + 4 * k, 18, 140), (0, 0, 1), 1.1, 6.0, M_FLAME, [(c("fire") - 0.05, c("keep") + 0.3), (c("follow") - 0.4, DUR)], c("fire") + 0.03 * k) for k in range(8)]
# pipes under the unit
def vpipe(name, x, m_, z0=40, r=1.5):
    return curve_obj(name, [(x, 18, 120), (x, 18, z0), (x, 30, z0 - 8)], r, m_)
vpipe("RColdPipe", -12, M_PEX_B); vpipe("RHotPipe", 12, M_PEX_R); vpipe("RGasPipeR", 0, M_GASP, 60, 1.3)
for nm, x, hm in (("RValveC", -12, M_HANDB), ("RValveH", 12, M_HANDR)):
    box(nm, x - 2.6, x + 2.6, 15.5, 20.5, 92, 100, M_BRASS, bevel=0.4)
    box(nm + "Lever", x - 0.8, x + 7.5, 13.2, 15.6, 97, 99, hm, bevel=0.3)
    cyl(nm + "Port", 1.0, 4, (x + (-3.8 if x < 0 else 3.8), 18, 94), M_BRASS, seg=12, axis="X")
    cyl(nm + "PortCap", 1.3, 1.4, (x + (-6.2 if x < 0 else 6.2), 18, 94), hm, seg=12, axis="X")
box("RGasValve", -2.2, 2.2, 15.5, 20.5, 100, 106, M_BRASS, bevel=0.3)
box("RGasLever", -0.6, 6, 13.6, 15.6, 103, 105, M_GASP)
cyl("RVent", 5.5, 80, (0, 18, 230), M_PVC, seg=24)
cyl("RVentCollar", 7, 4, (0, 18, 192), M_STEEL, seg=24)
# ghost tank (what you don't have): fades in/out on "No tank" and again on "No tank losing heat"
TANK = cyl("RGhostTank", 28, 150, (-95, 0, 76), M_GHOST, seg=40)
cyl("RGhostTankTop", 26, 6, (-95, 0, 154), M_GHOST, seg=40)
W_T1 = (c("no") - 0.2, c("just") + 0.1); W_T2 = (c("no2") - 0.2, c("so") - 0.1)
windows(TANK, [W_T1, W_T2]); windows(bpy.data.objects["RGhostTankTop"], [W_T1, W_T2])
glow(B_GHOST, [(0, 0.0), (W_T1[0], 0.0), (c("tank") + 0.1, 0.7), (c("waiting"), 0.7), (W_T1[1] - 0.05, 0.0), (W_T2[0], 0.0), (c("tank3") + 0.1, 0.7), (W_T2[1] - 0.05, 0.7), (DUR, 0.0)])
drift_beads("RHeatLoss", 26, (-125, -65, -30, 20, 40, 150), 60, M_HEAT, c("losing") - 0.1, W_T2[1], r=1.4, seed=5)
# the fix on the wall: bucket + pump + two hoses onto the service ports
BUCK = lathe("RBucket", [(0.01, 0), (13, 0), (15, 34), (14, 34), (12, 1), (0.01, 1)], M_BUCKET, seg=40); BUCK.location = (0, -30, 0)
lathe("RVinegar", [(0.01, 1), (12.6, 1), (14, 26), (0.01, 26)], mat("VinegarLiquid", (0.75, 0.70, 0.45), 0.1)[0], seg=40).location = (0, -30, 0)
box("RPump", -4, 4, -34, -26, 1, 12, M_PLAST, bevel=0.5)
H1 = curve_obj("RHoseIn", [(-18, 18, 94), (-22, 8, 70), (-14, -20, 30), (-4, -30, 12)], 1.3, M_HOSE)
H2 = curve_obj("RHoseOut", [(18, 18, 94), (22, 8, 70), (12, -22, 40), (6, -30, 36)], 1.3, M_HOSE)
W_FIX = [(c("pump") - 0.2, c("follow") - 0.4)]
for nm in ("RBucket", "RVinegar", "RPump", "RHoseIn", "RHoseOut"): windows(bpy.data.objects[nm], W_FIX)
beads("RVinIn", [(-4, -30, 12), (-20, -22, 40), (-24, 10, 80), (-18, 18, 94)], 8, 0.9, M_VIN, [(c("using") - 0.2, c("in2"))], 40.0)
beads("RVinOut", [(18, 18, 94), (24, 10, 80), (14, -24, 40), (6, -30, 36)], 8, 0.9, M_VIN, [(c("using") - 0.2, c("in2"))], 40.0)
GRIT = sphere("Grit", 0.25, M_SCALEF, (0, 0, -500), sub=1)
fx.scatter(FLOOR, GRIT, density=0.002, scale_min=0.5, scale_max=2.0, seed=3)

# =====================================================================================================
# (G) the same unit at ~3.5x, front removed (x = 1000): inlet + flow sensor, PCB, fan, gas valve, igniter, burner, heat exchanger, outlet sensor, flue
# =====================================================================================================
GX = 1000.0
box("GBack", GX - 600, GX + 600, 160, 164, -300, 500, M_BACK); box("GFloor", GX - 600, GX + 600, -300, 160, -122, -120, M_BACK)
box("GPanel", GX - 82, GX + 82, 38, 42, -10, 262, M_INNER)
box("GSideL", GX - 85, GX - 80, -26, 42, -10, 262, M_CASE, bevel=0.8); box("GSideR", GX + 80, GX + 85, -26, 42, -10, 262, M_CASE, bevel=0.8)
box("GBottom", GX - 85, GX + 85, -26, 42, -14, -8, M_CASE, bevel=0.8); box("GTop", GX - 85, GX + 85, -26, 42, 260, 266, M_CASE, bevel=0.8)
YP = 10.0
# water path: cold inlet -> flow sensor -> up the left side -> heat exchanger serpentine -> over the top -> down the right side -> hot outlet
P_COLD = [(GX - 62, YP, -110), (GX - 62, YP, 140), (GX - 50, YP, 145)]
HX = [(GX - 50, YP, 145)]
for k in range(6):
    z = 145 + 13 * k
    xa, xb = (-50, 50) if k % 2 == 0 else (50, -50)
    if k: HX.append((GX + xa, YP, z))
    HX.append((GX + xb, YP, z))
P_OUT = [(GX - 50, YP, 210), (GX - 50, YP, 224), (GX + 62, YP, 224), (GX + 62, YP, -110)]
curve_obj("GPipeCold", P_COLD, 3.5, M_COPPER); curve_obj("GHX", HX, 3.5, M_COPPER); curve_obj("GPipeHot", P_OUT, 3.5, M_COPPER)
for k in range(19):
    x = GX - 54 + 6 * k
    box(f"GFin{k}", x - 0.3, x + 0.3, 0, 22, 138, 217, M_FIN)
box("GHXFrameL", GX - 58, GX - 55, -2, 24, 136, 219, M_STEEL); box("GHXFrameR", GX + 55, GX + 58, -2, 24, 136, 219, M_STEEL)
# flow sensor: glass housing on the inlet with a turbine inside
cyl("GFlowHouse", 8.5, 26, (GX - 62, YP, 8), M_FLOWG, seg=32)
for zz in (-6, 22): cyl(f"GFlowRing{zz}", 9.2, 2.4, (GX - 62, YP, zz), M_BRASS, seg=32)
TURB = empty("GTurbine", (GX - 62, YP, 8))
cyl("GTurbHub", 1.6, 16, (0, 0, 0), M_STEEL, TURB, seg=12)
for j in range(5):
    b_ = box(f"GBlade{j}", 0, 6.8, -0.4, 0.4, -6, 6, M_PLAST, TURB); b_.rotation_euler = (math.radians(18), 0, 2 * math.pi * j / 5)
FLOWING = PW([(0, 0.0), (c("open2") - 0.05, 0.0), (c("open2") + 0.5, 1.0), (c("close") + 0.15, 1.0), (c("tap3") + 0.2, 0.0), (DUR, 0.0)])
ang = [0.0]
for t in TS[1:]: ang.append(ang[-1] + 14.0 * FLOWING(t) / FPS)
TURB.rotation_mode = "XYZ"; bake(TURB, "rotation_euler", 2, ang)
curve_obj("GFlowWire", [(GX - 54, YP - 4, 12), (GX - 44, YP - 6, 22), (GX - 30, YP - 6, 30)], 0.5, M_CER)
# control board
PCB = box("GPCB", GX - 40, GX - 6, YP - 6, YP - 4, 4, 44, M_PCB)
for j in range(4): box(f"GChip{j}", GX - 36 + 8 * j, GX - 31 + 8 * j, YP - 7.5, YP - 6, 12 + 7 * (j % 2), 18 + 7 * (j % 2), M_CHIP)
glow(B_PCB, [(0, 0.0), (c("board") - 0.1, 0.0), (c("board") + 0.15, 2.5), (c("fan") + 0.3, 1.2), (c("board2") - 0.1, 1.2), (c("board2") + 0.15, 2.5),
             (c("match") + 0.3, 1.2), (c("goes"), 0.3), (DUR, 0.3)])
curve_obj("GSensWire", [(GX + 58, YP - 4, 60), (GX + 30, YP - 8, 50), (GX - 6, YP - 6, 36)], 0.5, M_CER)
# outlet temperature sensor on the hot pipe
TS_O = box("GTempSensor", GX + 56, GX + 60, YP - 6, YP - 3, 54, 66, M_SENS, bevel=0.4)
glow(B_SENS, [(0, 0.0), (c("outlet") - 0.1, 0.0), (c("outlet") + 0.1, 3.0), (c("match") + 0.2, 3.0), (c("match") + 0.5, 0.0), (DUR, 0.0)])
# combustion fan (blower) with blades spinning about Y
cyl("GFanHouse", 19, 10, (GX + 26, YP + 4, 42), M_STEEL, seg=40, axis="Y")
FAN = empty("GFan", (GX + 26, YP - 2, 42))
for j in range(8):
    b_ = box(f"GFanBlade{j}", 2, 15, -0.5, 0.5, -1.4, 1.4, M_PLAST, FAN); b_.rotation_euler = (0, 2 * math.pi * j / 8, 0)
cyl("GFanHub", 3, 3, (0, 0, 0), M_STEEL, FAN, seg=16, axis="Y")
FANON = PW([(0, 0.0), (c("fan") - 0.05, 0.0), (c("fan") + 0.4, 1.0), (c("out2") + 1.2, 1.0), (c("out2") + 2.2, 0.0), (DUR, 0.0)])
fa = [0.0]
for t in TS[1:]: fa.append(fa[-1] + 30.0 * FANON(t) / FPS)
FAN.rotation_mode = "XYZ"; bake(FAN, "rotation_euler", 1, fa)
curve_obj("GFanDuct", [(GX + 26, YP, 61), (GX + 26, YP, 80), (GX + 10, YP, 92)], 6.0, M_STEEL)
# gas valve + manifold
box("GGasValve", GX - 56, GX - 34, YP - 6, YP + 10, 52, 74, M_BRASS, bevel=0.8)
curve_obj("GGasIn", [(GX - 45, YP + 2, -110), (GX - 45, YP + 2, 52)], 2.4, M_GASP)
curve_obj("GGasOut", [(GX - 45, YP + 2, 74), (GX - 45, YP + 2, 88), (GX - 30, YP + 2, 96)], 2.2, M_BRASS)
PLUNG = box("GPlunger", GX - 47, GX - 43, YP - 8, YP - 6, 62, 72, M_STEEL)
bake_loc(PLUNG, PW([(0, (0, 0, 0)), (c("valve") - 0.05, (0, 0, 0)), (c("opens"), (0, 0, 6)), (c("flame2") - 0.1, (0, 0, 6)), (c("out2"), (0, 0, 0)), (DUR, (0, 0, 0))]))
# burner + flames
box("GBurner", GX - 50, GX + 50, YP - 8, YP + 12, 94, 108, M_STEEL, bevel=0.6)
for k in range(14): box(f"GPort{k}", GX - 46 + 7 * k, GX - 43 + 7 * k, YP - 4, YP + 8, 108, 108.6, M_PLAST)
T_LIGHT = c("burner") - 0.05
FLAMEK = PW([(0, 1.0), (c("up3") - 0.1, 1.0), (c("up3") + 0.25, 1.45), (c("down") - 0.05, 1.45), (c("down") + 0.3, 0.6), (c("match") + 0.2, 1.0), (DUR, 1.0)])
GFL = []
for k in range(14):
    root = empty(f"GFlRoot{k}", (GX - 44.5 + 7 * k, YP + 2, 108.5))
    cone_at(f"GFl{k}", (0, 0, 0), (0, 0, 1), 3.0, 22 * random.uniform(0.85, 1.1), M_FLAME, root)
    cone_at(f"GFlCore{k}", (0, 0, 0), (0, 0, 1), 1.6, 9, M_FLAMEO, root)
    windows(root, [(T_LIGHT - 0.05, c("out2") + 0.05)])
    g0 = T_LIGHT + 0.02 * k
    GROW = PW([(0, 0.01), (g0 - 0.02, 0.01), (g0 + 0.3, 1.0), (c("out2") - 0.25, 1.0), (c("out2") + 0.02, 0.01), (DUR, 0.01)])
    bake_scale(root, lambda t, GROW=GROW, k=k: (lambda s: (max(0.01, s), max(0.01, s), max(0.01, s * FLAMEK(t)) * (1 + 0.07 * math.sin(21 * t + k))))(GROW(t)))
    GFL.append(root)
# igniter electrode + sparks
cyl("GIgniter", 1.8, 18, (GX - 58, YP + 2, 104), M_CER, seg=16)
curve_obj("GIgTip", [(GX - 58, YP + 2, 113), (GX - 58, YP + 2, 116), (GX - 53, YP + 2, 117)], 0.45, M_TIP)
SP_G = every(c("igniter"), c("burner") + 0.1, 0.16)
bolt("GBolt", (GX - 53, YP + 2, 117), (GX - 48, YP + 2, 109), M_SPARK, SP_G, n=6, jit=0.25, r=0.35, seed=2)
SPKG = sphere("GSparkEmit", 0.8, M_TIP, (GX - 51, YP, 113), sub=1)
fx.particles(SPKG, "sparks", F(c("igniter")), F(c("burner") + 0.2), count=120)
# flue collar
cyl("GFlue", 13, 40, (GX, YP + 6, 248), M_STEEL, seg=32)
# beads: water (cold blue -> warm -> hot red), gas (gold), air through the burner and up the flue while the fan clears the chamber
W_FLOW = [(c("open2") - 0.05, c("goes") + 0.1)]
FRONT = lambda pts: [(x, y - 3.4, z) for x, y, z in pts]      # beads ride on the front of the (opaque) copper so they read as water inside it
beads("GCold", FRONT(P_COLD), 18, 2.4, M_COLD, W_FLOW, 70.0)
beads("GWarm", FRONT(HX[:7]), 26, 2.4, M_WARM, W_FLOW, 70.0)
beads("GHot", FRONT(HX[6:]), 26, 2.4, M_HOT, W_FLOW, 70.0)
beads("GHotOut", FRONT(P_OUT), 30, 2.4, M_HOT, W_FLOW, 70.0)
ecolor_keys(B_WARM, [(0, BLUE), (T_LIGHT + 0.4, BLUE), (T_LIGHT + 2.0, ORANGE), (c("out2") + 0.2, ORANGE), (c("out2") + 1.5, BLUE), (DUR, BLUE)])
ecolor_keys(B_HOT, [(0, BLUE), (T_LIGHT + 1.0, BLUE), (T_LIGHT + 3.0, RED), (c("out2") + 0.4, RED), (c("out2") + 2.0, BLUE), (DUR, BLUE)])
beads("GGas", [(GX - 45, YP - 3, -110), (GX - 45, YP - 3, 88), (GX - 30, YP - 3, 96), (GX + 40, YP - 3, 104)], 16, 1.8, M_GAS, [(c("opens") - 0.05, c("out2"))], 90.0)
AIR = [(GX + 26, YP - 4, 42), (GX + 26, YP - 4, 80), (GX + 10, YP - 4, 92), (GX + 0, YP - 4, 120), (GX + 0, YP - 10, 225), (GX, YP - 4, 266)]
beads("GAir", AIR, 16, 1.6, M_AIR, [(c("fan") + 0.1, c("igniter") + 0.4)], 110.0)
EXH = [(GX - 30, YP - 10, 125), (GX - 10, YP - 12, 220), (GX, YP + 2, 232), (GX, YP + 6, 270)]
beads("GExh", EXH, 10, 1.8, mat("Exhaust", (0.5, 0.5, 0.5), 0.6)[0], [(T_LIGHT + 0.3, c("goes"))], 60.0)

# =====================================================================================================
# (M) one heat-exchanger tube at ~10x, cut lengthwise (back half kept), x = 2000: hard water, calcium, scale layers, overheating, the vinegar flush
# =====================================================================================================
MX = 2000.0
box("MBack", MX - 600, MX + 600, 220, 224, -300, 400, M_BACK); box("MFloor", MX - 600, MX + 600, -300, 220, -162, -160, M_BACK)
def tube_half(name, r0, r1, L, m_):
    o = lathe(name, [(r0, -L / 2), (r1, -L / 2), (r1, L / 2), (r0, L / 2)], m_, 0, math.pi, 48)
    o.location = (MX, 0, 0); o.rotation_euler = (0, math.radians(90), 0)    # local z -> world x; local y>=0 kept = back half
    return o
TUBE = tube_half("MTube", 20, 24, 320, M_COPPER)
SHELL_T = [(c("scale") + 0.05, c("vinegar")), (c("builds") + 0.3, c("descaler")), (c("layer") - 0.05, c("coil3")), (c("layer2") - 0.05, c("about")), (c("narrow") - 0.1, c("hour2"))]
SHELLS = []
for k, (t0, t1) in enumerate(SHELL_T):
    s_ = tube_half(f"MScale{k}", 20 - 2.6 * (k + 1), 20 - 2.6 * k - 0.02, 318, M_SCALE); windows(s_, [(t0, t1)]); SHELLS.append(s_)
# water + calcium flowing through the tube (speed drops as the passage narrows; vinegar later)
SPD = PW([(0, 60.0), (c("layer") - 0.1, 60.0), (c("narrow") + 0.4, 22.0), (c("shut") + 0.2, 22.0), (c("shut") + 0.6, 0.0), (c("pump") - 0.2, 0.0), (c("pump") + 0.4, 45.0), (DUR, 45.0)])
POS = [0.0]
for t in TS[1:]: POS.append(POS[-1] + SPD(t) / FPS)
rnd = random.Random(7)
W_M = (c("so") - 0.3, c("fix") - 0.1)
def flow_obj(o, r_, ph, b, sticks=None):
    """Water-borne dot moving along the tube at radius r_ / angle b; sticks=(t, b_wall): from t it glides to the wall and stays."""
    if sticks:
        ts_, b_s = sticks; i_s = min(len(TS) - 1, int(round(ts_ * FPS)))
        p_s = Vector((MX - 160 + ((POS[i_s] + ph) % 320), r_ * math.sin(b), r_ * math.cos(b)))
        p_w = Vector((p_s.x, 19.0 * math.sin(b_s), 19.0 * math.cos(b_s)))
    vals = []
    for i, t in enumerate(TS):
        if sticks and t >= ts_: vals.append(p_s.lerp(p_w, ease((t - ts_) / 0.6)))
        else: vals.append(Vector((MX - 160 + ((POS[i] + ph) % 320), r_ * math.sin(b), r_ * math.cos(b))))
    for ax in range(3): bake(o, "location", ax, [v[ax] for v in vals])
for k in range(36):
    o = sphere(f"MWater{k}", rnd.uniform(1.6, 2.6), M_COLD, sub=1); windows(o, [W_M])
    flow_obj(o, rnd.uniform(0, 14), rnd.uniform(0, 320), rnd.uniform(0.15, math.pi - 0.15))
CA_STICK = []
for k in range(30):
    o = sphere(f"MCa{k}", rnd.uniform(0.7, 1.1), M_CA, sub=1); windows(o, [(c("calcium") - 0.4, c("scale") + 0.6)])
    st = (c("hot4") + rnd.uniform(0.0, 1.4), rnd.uniform(0.5, math.pi - 0.3)) if k < 22 else None
    flow_obj(o, rnd.uniform(2, 15), rnd.uniform(0, 320), rnd.uniform(0.3, math.pi - 0.3), st)
    if st: CA_STICK.append(st)
for k in range(30):
    o = sphere(f"MVin{k}", rnd.uniform(1.4, 2.2), M_VIN, sub=1); windows(o, [(c("pump") - 0.1, c("in2") + 0.4)])
    flow_obj(o, rnd.uniform(0, 14), rnd.uniform(0, 320), rnd.uniform(0.15, math.pi - 0.15))
# flames under the tube; the tube glows hotter, overheat ring, flames out on "shut"
for k in range(10):
    flame_jet(f"MFl{k}", (MX - 135 + 30 * k, 4, -70), (0, 0, 1), 6, 34, M_FLAME, [(W_M[0], c("shut") + 0.05)], W_M[0] + 0.02 * k)
glow(B_COPPER, [(0, 0.0), (c("coil2") - 0.1, 0.0), (c("hotter") + 0.3, 3.5), (c("shut") - 0.05, 4.5), (c("shut") + 0.4, 0.0), (DUR, 0.0)])
ring_burst("MOver", (MX, -30, 0), [c("overheat"), c("overheat") + 0.25], R0=6, R1=70, dur=0.55, m_=M_REDRING, axis="Y")
# scale flakes that break off during the flush and fall to the bottom of the tube (rigid body)
FLAKES = []
for k in range(10):
    b_ = rnd.uniform(0.7, 1.3); x_ = MX - 110 + 22 * k
    o = box(f"MFlake{k}", -3, 3, -0.6, 0.6, -2.2, 2.2, M_SCALEF, bevel=0.2)
    o.location = (x_, 12.5 * math.sin(b_), 12.5 * math.cos(b_)); o.rotation_euler = (rnd.uniform(-0.3, 0.3), b_, 0)
    FLAKES.append(o)
fx.rigid(FLAKES, passive=[TUBE], mass=0.05, friction=0.5, bounce=0.2)      # before windows(): rigidbody.object_add refuses hidden objects
for o in FLAKES: windows(o, [(c("vinegar") - 0.05, c("in2") + 0.4)])
T_FLAKE = c("descaler") + 0.1
for o in FLAKES:
    try:
        o.rigid_body.kinematic = True; o.keyframe_insert("rigid_body.kinematic", frame=1); o.keyframe_insert("rigid_body.kinematic", frame=F(T_FLAKE))
        o.rigid_body.kinematic = False; o.keyframe_insert("rigid_body.kinematic", frame=F(T_FLAKE) + 1); linearize(o)
    except Exception as e: print("[fx] flake kinematic key skipped", e)

# =====================================================================================================
# world + lights
# =====================================================================================================
fx.hdri("interior", strength=0.45, show_background=False)
area("RKey", (-140, -230, 240), 160, 2.0e5, (1.0, 0.93, 0.84), (0, 18, 140))
area("RFill", (170, -200, 120), 140, 6.0e4, (0.75, 0.85, 1.0), (0, 18, 120))
area("RLow", (0, -120, 30), 80, 2.0e4, (1.0, 0.95, 0.9), (0, 18, 80))
area("GKey", (GX - 200, -330, 260), 260, 2.4e5, (1.0, 0.92, 0.82), (GX, 10, 110))
area("GRim", (GX + 300, 120, 200), 240, 8.0e4, (0.70, 0.82, 1.0), (GX, 10, 110))
area("MKey", (MX - 200, -320, 160), 260, 2.0e5, (1.0, 0.92, 0.82), (MX, 0, 0))
area("MRim", (MX + 260, 180, 140), 240, 8.0e4, (0.70, 0.82, 1.0), (MX, 0, 0))
PT_G = point("GBurnerLight", (GX, YP - 20, 125), 0, (1.0, 0.6, 0.3), 20)[1]
for t_, v in [(0, 0), (T_LIGHT, 0), (T_LIGHT + 0.3, 2.5e4), (c("up3") + 0.25, 3.6e4), (c("down") + 0.3, 1.5e4), (c("match") + 0.2, 2.5e4), (c("out2") - 0.25, 2.5e4), (c("out2") + 0.02, 0), (DUR, 0)]:
    PT_G.energy = v; PT_G.keyframe_insert("energy", frame=F(t_))
PT_R = point("RBurnerLight", (0, 12, 146), 0, (1.0, 0.6, 0.3), 1)[1]
for t_, v in [(0, 0), (c("fire") - 0.05, 0), (c("fire") + 0.3, 1500), (c("keep") + 0.3, 1500), (c("keep") + 0.35, 0), (c("follow") - 0.4, 0), (c("follow") - 0.1, 1500), (DUR, 1500)]:
    PT_R.energy = v; PT_R.keyframe_insert("energy", frame=F(t_))
PT_M = point("MFlameLight", (MX, -10, -45), 0, (0.5, 0.6, 1.0), 30)[1]
for t_, v in [(0, 0), (W_M[0], 2.0e4), (c("shut") + 0.05, 2.0e4), (c("shut") + 0.1, 0), (DUR, 0)]:
    PT_M.energy = v; PT_M.keyframe_insert("energy", frame=F(t_))
fx.glare(threshold=1.0, strength=0.4, size=7)

# =====================================================================================================
# camera (shots: (t, loc, target, lens[, "cut"]))
# =====================================================================================================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
TGT = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(TGT)
tc_ = cam.constraints.new("TRACK_TO"); tc_.target = TGT; tc_.track_axis = "TRACK_NEGATIVE_Z"; tc_.up_axis = "UP_Y"
cam_d.clip_start = 0.5; cam_d.clip_end = 80000
W_CTA = c("follow") - 0.4
SHOTS = [
    (0.0, (-70, -250, 160), (0, 18, 140), 34),                                                 # hook: walk-in to the unit on the wall
    (c("fire") - 0.3, (-28, -125, 160), (0, 16, 155), 34),                                     # x-ray cover, burner lights
    (c("keep") - 0.2, (-12, -95, 162), (0, 16, 160), 36),                                      # push on the coil (open loop)
    (c("no") - 0.3, (-40, -300, 120), (-45, 15, 100), 30, "cut"),                              # wide: ghost tank vs the box
    (c("just") - 0.2, (-25, -270, 130), (-30, 15, 110), 30),
    (c("open2") - 0.3, (GX - 45, -175, 30), (GX - 55, YP, 18), 36, "cut"),                    # G: inlet + flow sensor
    (c("once") - 0.3, (GX - 35, -160, 34), (GX - 42, YP, 22), 36),
    (c("board") - 0.3, (GX - 40, -120, 40), (GX - 22, YP, 26), 38),                            # board
    (c("fan") - 0.3, (GX + 10, -150, 60), (GX + 14, YP, 50), 36),                              # fan
    (c("an") - 0.3, (GX - 38, -105, 120), (GX - 52, YP, 108), 40, "cut"),                      # igniter + gas valve
    (c("opens") - 0.2, (GX - 30, -150, 98), (GX - 44, YP, 86), 38),
    (c("burner") - 0.25, (GX + 10, -330, 120), (GX, YP, 112), 32, "cut"),                      # wide: burner roars
    (c("several") - 0.2, (GX + 20, -300, 135), (GX, YP, 120), 32),
    (c("right") - 0.2, (GX - 20, -190, 175), (GX, YP, 172), 34, "cut"),                        # heat exchanger
    (c("comes") - 0.2, (GX + 60, -200, 130), (GX + 40, YP, 120), 34),                          # out hot, down the right side
    (c("outlet") - 0.2, (GX + 100, -110, 70), (GX + 58, YP, 60), 38, "cut"),                   # outlet sensor
    (c("turns") - 0.2, (GX + 20, -280, 120), (GX, YP, 115), 32, "cut"),                        # flame up / down
    (c("close") - 0.2, (GX + 10, -300, 120), (GX, YP, 112), 32),
    (c("no2") - 0.3, (-40, -300, 120), (-45, 15, 100), 30, "cut"),                             # R: ghost tank losing heat
    (c("so") - 0.3, (MX - 80, -300, 30), (MX, 0, -5), 32, "cut"),                              # M: tube, hard water
    (c("calcium") - 0.2, (MX - 40, -210, 10), (MX, 5, 0), 34),
    (c("builds") - 0.2, (MX + 30, -200, 15), (MX + 20, 8, 0), 34),
    (c("layer") - 0.2, (MX - 160, -90, 5), (MX - 80, 10, 0), 30, "cut"),                       # down the bore: layers
    (c("less") - 0.2, (MX - 40, -330, 20), (MX, 0, -15), 32, "cut"),                           # tube glows, overheat
    (c("shut") + 0.4, (MX - 30, -310, 20), (MX, 0, -15), 32),
    (c("fix") - 0.25, (60, -150, 110), (0, 12, 90), 34, "cut"),                                # R: service valves, bucket + pump
    (c("vinegar") - 0.2, (MX - 60, -230, 10), (MX, 6, 0), 34, "cut"),                          # M: vinegar, layers dissolve, flakes fall
    (c("using") - 0.2, (55, -140, 95), (0, 15, 90), 36, "cut"),                                # R: valves + hoses
    (c("in2") - 0.2, (-30, -210, 130), (0, 15, 120), 32),
    (W_CTA, (-20, -110, 162), (0, 16, 155), 36, "cut"),                                        # CTA: x-ray unit lit, pull-out
    (DUR, (-60, -300, 150), (0, 18, 140), 30),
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
else: fx.bake_rigid(max(1, F(T_FLAKE) - 3), min(FRAMES, F(c("in2") + 0.6)))
print("[fx] fluid not used: water through a 3.5 cm coil reads better as beads (blue -> red) than a Mantaflow sim at this scale")

# ---------- export cues (hero_from_scene.py stops here) ----------
# ================= export =================
AP = {"r_unit": (23, 4, 175), "r_valves": (12, 15, 96), "r_ports": (-18, 16, 94), "r_tank": (-95, -28, 120),
      "g_flow": (GX - 62, YP - 9, 18), "g_board": (GX - 23, YP - 6, 40), "g_fan": (GX + 26, YP - 4, 58), "g_igniter": (GX - 58, YP, 112),
      "g_valve": (GX - 45, YP - 6, 72), "g_burner": (GX + 44, YP - 8, 106), "g_hx": (GX + 30, YP - 4, 200), "g_sensor": (GX + 60, YP - 6, 64),
      "m_scale": (MX + 40, 14, 10), "m_tube": (MX + 60, 22, 14)}
anchors = {k: [] for k in AP}
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr)
    for k, p_ in AP.items():
        p = world_to_camera_view(scene, cam, Vector(p_))
        anchors[k].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4], "flame_hook": round(c("fire"), 3), "flow_on": round(c("open2"), 3), "board": round(c("board"), 3),
          "fan_on": round(c("fan"), 3), "sparks": SP_G, "valve_open": round(c("opens"), 3), "burner_on": round(T_LIGHT, 3), "flame_up": round(c("up3"), 3),
          "flame_down": round(c("down"), 3), "flame_off": round(c("out2"), 3), "flow_off": round(c("close") + 0.15, 3), "ca_stick": sorted(round(s[0], 3) for s in CA_STICK),
          "layers": [round(s[0], 3) for s in SHELL_T], "layers_off": [round(s[1], 3) for s in SHELL_T], "overheat": round(c("overheat"), 3), "shutdown": round(c("shut"), 3),
          "flakes": round(T_FLAKE, 3), "cta": round(W_CTA, 3)}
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
