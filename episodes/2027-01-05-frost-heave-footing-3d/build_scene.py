# Why the ground can lift a house in winter (3d-109): "Every winter, the ground under some houses rises, and it can lift a footing right off its soil."
# Sets (1 unit = 1 cm): (S) a winter yard cut open at x = 0: soil block (front face y = -60), house wall on a SHALLOW footing (left), fence post (right),
#   frost zone growing down, water beads rising to ice lenses that stack and lift everything above them, thaw + loose dirt (rigid clods) under the
#   footing, two-winter ratchet, crack; (G) silt vs gravel columns at x = 1000 (capillary water climbs the silt only); (D) the same yard at x = 2000
#   with the footing below a glowing frost line (152 cm = 5 ft). Ice per lens is exaggerated (not to scale). Generic, no people, no brands, no numerals.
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
random.seed(109)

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
M_SNOW = mat("Snow", (0.92, 0.94, 0.97), 0.55)[0]
M_TOP = pbr("brown_mud_02", 1.5, 0.2, "Topsoil")
M_SILT = pbr("brown_mud_02", 0.8, 0.15, "SiltTex", bright=1.25)
M_SILTD = pbr("brown_mud_02", 0.6, 0.3, "SiltDeepTex", bright=0.8)
M_CONC = pbr("concrete_floor_02", 1.0, 0.3, "Concrete")
M_SIDING = mat("Siding", (0.80, 0.82, 0.80), 0.5)[0]
M_WOOD = mat("Lumber", (0.62, 0.47, 0.30), 0.7)[0]
M_POST = mat("FencePost", (0.40, 0.33, 0.25), 0.8)[0]
M_POSTNEW = mat("FencePostClean", (0.78, 0.65, 0.45), 0.7)[0]
M_FROST, B_FROST = mat("FrostZone", (0.75, 0.88, 1.0), 0.2, emit_rgb=(0.6, 0.85, 1.0), alpha=0.16)
B_FROST.inputs["Emission Strength"].default_value = 0.12
M_ICE, B_ICE = mat("IceLens", (0.85, 0.95, 1.0), 0.15, emit_rgb=CYAN)
B_ICE.inputs["Emission Strength"].default_value = 1.2
M_WATER, _ = emat("WaterBead", BLUE, 4.0)
M_GRAIN = mat("Grain", (0.55, 0.45, 0.32), 0.8)[0]
M_GRAVEL = mat("Gravel", (0.55, 0.55, 0.53), 0.6)[0]
M_CLOD = mat("Clod", (0.36, 0.27, 0.18), 0.9)[0]
M_UP, _ = emat("ArrowUp", RED, 5.0)
M_DOWN, _ = emat("ArrowDown", (0.8, 0.8, 0.82), 2.0)
M_CRACK, B_CRACK = emat("Crack", RED, 0.0)
M_LINE, B_LINE = emat("FrostLine", CYAN, 0.0)
M_COLDAIR, _ = emat("ColdAir", (0.7, 0.9, 1.0), 2.0)
c = cue

# =====================================================================================================
# (S) winter yard cross-section at x = 0: soil block cut open along y = -60, a house wall on a SHALLOW footing (left), a fence post (right)
# =====================================================================================================
ZB = -48.0                    # the soil above this lifts with the ice lenses; lenses stack up from here
FD = 5.0                      # ice per lens (exaggerated, not to scale; said nowhere in the VO)
box("SLower", -260, 260, 0, 60, -230, ZB, M_SILTD)
for k in range(3): box(f"SBand{k}", -260, 260, -0.4, 0, -230 + 50 * k + 20, -230 + 50 * k + 24, M_SILT)
HV = empty("SHeaveRoot", (0, 0, 0))                 # everything above the lens zone (soil, snow) rides on this
for nm, x0, x1, z0, z1 in (("SUpperL", -260, -145, ZB, -8), ("SUpperR", -65, 260, ZB, -8), ("SUpperUnder", -145, -65, ZB, -45),
                           ("SBackfillL", -145, -116, -28, -8), ("SBackfillR", -94, -65, -28, -8)):
    box(nm, x0, x1, 0, 60, z0, z1, M_SILT, HV)
box("STopsoil", -260, 260, 0, 60, -8, 0, M_TOP, HV)
SNOW = box("SSnow", -260, 260, 0, 60, 0, 6, M_SNOW, HV, bevel=1.0)
box("SBackGround", -900, 900, 60, 700, -2, 4, M_SNOW)
box("SSky", -900, 900, 690, 700, 0, 600, M_BACK)
# house on the shallow footing (own root: it follows the heave, then the ratchet)
HS = empty("SHouseRoot", (0, 0, 0))
box("SFooting", -145, -65, -0.6, 58, -45, -28, M_CONC, HS, bevel=0.8)
box("SStem", -116, -94, -0.4, 55, -28, 28, M_CONC, HS, bevel=0.6)
box("SSill", -118, -92, -0.4, 55, 28, 33, M_WOOD, HS)
box("SWall", -116, -94, -0.4, 55, 33, 240, M_SIDING, HS)
box("SFloor", -260, -116, -0.4, 55, 33, 53, M_WOOD, HS)
for k in range(12): box(f"SLap{k}", -95, -93.5, -0.4, 55, 40 + 17 * k, 41.5 + 17 * k, M_SIDING, HS)
box("SRoofEdge", -126, -84, -0.6, 58, 240, 252, M_WOOD, HS)
CRACK = curve_obj("SCrack", [(-108, -0.8, 1), (-104, -0.8, 7), (-107, -0.8, 12), (-102, -0.8, 17), (-105, -0.8, 22), (-101, -0.8, 27)], 0.7, M_CRACK, HS)
glow(B_CRACK, [(0, 0.0), (c("crack") - 0.1, 0.0), (c("crack") + 0.2, 6.0), (c("so3") - 0.2, 6.0), (c("so3"), 0.0), (DUR, 0.0)])
windows(CRACK, [(c("crack") - 0.1, c("so3"))])
# fence post on the right (buried 60 cm, no footing) + its clean, freshly-pulled band
PS = empty("SPostRoot", (0, 0, 0))
box("SPost", 140, 152, -0.6, 6, -60, 110, M_POST, PS, bevel=0.6)
box("SPostClean", 139.8, 152.2, -0.8, 6.2, -12, 0, M_POSTNEW, PS)
box("SRail", 146, 300, -2, 2, 80, 88, M_WOOD, PS); box("SRail2", 146, 300, -2, 2, 30, 38, M_WOOD, PS)
# frost zone growing down from the surface (front translucent slab)
FROST = box("SFrost", -260, 260, -1.5, -0.5, -1, 0, M_FROST); set_origin(FROST, (0, -1, 0))
FROSTD = PW([(0, 0.0), (c("when") - 0.1, 0.0), (c("ground2"), 30.0), (c("grains"), 46.0), (c("that2"), 50.0), (c("lenses"), 70.0), (c("upward"), 85.0),
             (c("spring") - 0.1, 85.0), (c("settles"), 0.0), (c("winter2") - 0.05, 0.0), (c("winter2") + 0.3, 80.0), (c("after2") + 0.1, 0.0),
             (c("winter3") - 0.05, 0.0), (c("winter3") + 0.3, 80.0), (c("ratchets") + 0.3, 0.0), (DUR, 0.0)])
bake_scale(FROST, lambda t: (1, 1, max(0.01, FROSTD(t))))
windows(FROST, [(c("when") - 0.1, c("fine")), (c("so2") - 0.4, c("thats"))])
# ice lenses: thin glowing plates stacked from ZB upward, each grows 0 -> FD
LENS_T = [c("grows") + 0.1, c("layers"), c("lenses"), c("lens"), c("lens2"), c("swells")]
lens_th = []
for k, t0 in enumerate(LENS_T):
    o = box(f"SLens{k}", -258, 258, -0.6, 58, 0, 1, M_ICE); o.location = (0, 0, ZB + FD * k)
    g = PW([(0, 0.0), (t0, 0.0), (t0 + 0.45, 1.0), (c("melts") - 0.1, 1.0), (c("melts") + 0.8, 0.0), (DUR, 0.0)])
    lens_th.append(g)
    bake_scale(o, lambda t, g=g: (1, 1, max(0.01, FD * g(t))))
    windows(o, [(t0, c("melts") + 0.8)])
HOOKH = PW([(0, 0.0), (c("rises") - 0.2, 0.0), (c("lift") + 0.6, 14.0), (c("its2") - 0.02, 14.0), (c("its2"), 0.0), (DUR, 0.0)])
def heave(t): return HOOKH(t) + sum(FD * g(t) for g in lens_th)
bake_loc(HV, lambda t: (0, 0, heave(t)))
# house: heave, then after the thaw it stays up on the dirt that slipped under it, then ratchets each winter
T_M = c("melts")
HOUSE = PW([(0, 0.0), (T_M - 0.1, FD * 6), (T_M + 0.8, FD * 6), (c("never") + 0.1, FD * 6), (c("settles") + 0.5, 9.0),
            (c("winter2") - 0.05, 9.0), (c("winter2") + 0.4, 27.0), (c("after2") + 0.3, 17.0), (c("winter3") - 0.05, 17.0), (c("winter3") + 0.4, 34.0),
            (c("ratchets") + 0.4, 25.0), (DUR, 25.0)])
bake_loc(HS, lambda t: (0, 0, heave(t) if t < T_M - 0.1 else HOUSE(t)))
POSTZ = PW([(0, 0.0), (T_M - 0.1, FD * 6), (T_M + 0.8, FD * 6), (c("settles") + 0.5, 10.0), (c("winter2") + 0.4, 28.0), (c("after2") + 0.3, 18.0),
            (c("winter3") + 0.4, 36.0), (c("ratchets") + 0.4, 26.0), (c("fence") - 0.1, 26.0), (c("climb") + 0.6, 44.0), (DUR, 44.0)])
bake_loc(PS, lambda t: (0, 0, heave(t) if t < T_M - 0.1 else POSTZ(t)))
# water rising from the wet soil below to the growing lenses (beads), cold air pushing down (beads)
for k in range(9):
    x = -230 + 57 * k
    beads(f"SWater{k}_", [(x, -2.5, -220), (x + 4, -2.5, -140), (x - 3, -2.5, ZB - 2)], 4, 2.0, M_WATER, [(c("that2") - 0.1, c("fine"))], 60.0)
for k in range(7):
    x = -210 + 70 * k
    beads(f"SAir{k}_", [(x, -4, 120), (x, -4, 2)], 3, 1.6, M_COLDAIR, [(c("when") - 0.1, c("then"))], 70.0)
# loose dirt that slips under the lifted footing (rigid clods), falls in during "loose dirt has slipped in"
CLODS = []
for k in range(9):
    o = sphere(f"SClod{k}", random.uniform(2.6, 3.6), M_CLOD, (-138 + 9 * k, random.uniform(-6, -3), -24), sub=1); CLODS.append(o)
GAPFLOOR = box("SGapFloor", -150, -60, -9, 58, -50, -45, M_SILT)
fx.rigid(CLODS, passive=[GAPFLOOR], mass=0.2, friction=0.8, bounce=0.1)
for o in CLODS:
    windows(o, [(c("loose") - 0.1, c("thats"))])
    try:
        o.rigid_body.kinematic = True; o.keyframe_insert("rigid_body.kinematic", frame=1); o.keyframe_insert("rigid_body.kinematic", frame=F(c("loose")))
        o.rigid_body.kinematic = False; o.keyframe_insert("rigid_body.kinematic", frame=F(c("loose")) + 1); linearize(o)
    except Exception as e: print("[fx] clod kinematic key skipped", e)
windows(GAPFLOOR, [(c("loose") - 0.2, c("thats"))])
# force arrows: heave pushes up harder than the house pushes down
def arrow(name, base, up, m_, L, r):
    root = empty(name + "Root", base)
    d = 1 if up else -1
    cyl(name + "Shaft", r, L, (0, 0, d * L / 2), m_, root, seg=16)
    cone_at(name + "Head", (0, 0, d * L), (0, 0, d), r * 2.4, r * 4, m_, root, seg=16)
    return root
AUP = arrow("SArrowUp", (-105, -12, -120), True, M_UP, 60, 5)
ADN = arrow("SArrowDn", (-105, -12, 290), False, M_DOWN, 30, 3)
for a_ in (AUP, ADN): windows(a_, [(c("force") - 0.1, c("so"))])
bake_scale(AUP, lambda t: (lambda s: (s, s, s))(max(0.01, ease((t - c("push")) / 0.5) * 1.0 + 0.4 * ease((t - c("force")) / 0.3))))
# snow on the ground: scatter little lumps
LUMP = sphere("SnowLump", 1.6, M_SNOW, (0, 0, -500), sub=1)
fx.scatter(SNOW, LUMP, density=0.002, scale_min=0.5, scale_max=2.0, seed=4)
SNOWFALL = empty("SSnowEmitRoot", (0, 0, 0))
SEM = box("SSnowEmit", -300, 300, -300, 100, 340, 341, M_SNOW)
fx.particles(SEM, "dust", 1, F(c("its2") + 0.2), count=900)

# =====================================================================================================
# (G) silt vs gravel at x = 1000: two soil columns over the same wet layer; capillary water climbs the silt and feeds lenses, not the gravel
# =====================================================================================================
GX = 1000.0
box("GBack", GX - 600, GX + 600, 160, 164, -400, 400, M_BACK); box("GFloor", GX - 600, GX + 600, -300, 160, -232, -230, M_BACK)
box("GWet", GX - 150, GX + 150, -40, 40, -230, -190, mat("WetSoil", (0.20, 0.17, 0.14), 0.5)[0])
box("GWaterL", GX - 150, GX + 150, -40.5, -40, -230, -192, emat("WaterTable", BLUE, 0.6)[0])
box("GSilt", GX - 140, GX - 10, -40, 40, -190, 0, M_SILT)
box("GGravelBox", GX + 10, GX + 140, -10, 40, -190, 0, M_BACK)
rnd = random.Random(9)
for k in range(140):
    sphere(f"GStone{k}", rnd.uniform(5, 9), M_GRAVEL, (GX + 18 + rnd.uniform(0, 114), rnd.uniform(-30, 20), -184 + rnd.uniform(0, 178)), sub=1).scale = (1, 0.8, 0.7)
for k in range(220):
    sphere(f"GGrain{k}", rnd.uniform(0.8, 1.4), M_GRAIN, (GX - 136 + rnd.uniform(0, 122), -41, -188 + rnd.uniform(0, 186)), sub=1)
W_G = (c("fine") - 0.2, c("and6") - 0.1)
for k in range(8):
    x = GX - 128 + 16 * k
    beads(f"GCap{k}_", [(x, -43, -200), (x + 3, -43, -100), (x - 2, -43, -12)], 5, 2.0, M_WATER, [(c("wick") - 0.4, W_G[1])], 80.0)
    x2 = GX + 22 + 16 * k
    o = sphere(f"GLow{k}", 2.0, M_WATER, (x2, -43, -195), sub=1); windows(o, [(c("wick") - 0.4, W_G[1])])
    bake_loc(o, lambda t, x2=x2, k=k: (x2, -43, -196 + 6 * math.sin(4 * t + k)))
for k in range(3):
    o = box(f"GLens{k}", GX - 138, GX - 12, -41.5, 38, 0, 1, M_ICE); o.location = (GX, 0, -20 - 14 * k); o.location.x = 0
    windows(o, [(c("worst") + 0.2 * k, W_G[1])])
    bake_scale(o, lambda t, k=k: (1, 1, max(0.01, 3.0 * ease((t - c("worst") - 0.2 * k) / 0.4))))

# =====================================================================================================
# (D) the fix at x = 2000: the same yard, footing below the frost line (5 ft = 152 cm in northern Minnesota), frost and lenses stay above it
# =====================================================================================================
DX = 2000.0
box("DBack", DX - 900, DX + 900, 690, 700, -300, 600, M_BACK)
box("DSoil", DX - 260, DX + 260, 0, 60, -260, -8, M_SILT); box("DTop", DX - 260, DX + 260, 0, 60, -8, 0, M_TOP)
DSNOW = box("DSnow", DX - 260, DX + 260, 0, 60, 0, 6, M_SNOW, bevel=1.0)
box("DBackGround", DX - 900, DX + 900, 60, 700, -2, 4, M_SNOW)
box("DFooting", DX - 40, DX + 40, -0.6, 58, -185, -165, M_CONC, bevel=0.8)
box("DStem", DX - 11, DX + 11, -0.4, 55, -165, 28, M_CONC, bevel=0.6)
box("DWall", DX - 11, DX + 11, -0.4, 55, 33, 240, M_SIDING); box("DSill", DX - 13, DX + 13, -0.4, 55, 28, 33, M_WOOD)
for k in range(12): box(f"DLap{k}", DX + 10, DX + 11.5, -0.4, 55, 40 + 17 * k, 41.5 + 17 * k, M_SIDING)
DF = box("DFrost", DX - 260, DX + 260, -1.5, -0.5, -1, 0, M_FROST); set_origin(DF, (DX, -1, 0))
DFD = PW([(0, 0.0), (c("put") - 0.1, 0.0), (c("reaches"), 152.0), (DUR, 152.0)])
bake_scale(DF, lambda t: (1, 1, max(0.01, DFD(t))))
LINE = box("DLine", DX - 260, DX + 260, -2.5, -1.5, -153.5, -150.5, M_LINE)
glow(B_LINE, [(0, 0.0), (c("frost2") - 0.1, 0.0), (c("line") + 0.1, 6.0), (DUR, 6.0)])
for k in range(10): box(f"DDash{k}", DX - 255 + 52 * k, DX - 235 + 52 * k, -3.0, -2.4, -153, -151, M_LINE)
for k in range(3):
    o = box(f"DLens{k}", DX - 258, DX + 258, -1.0, 58, 0, 1, M_ICE); o.location = (0, 0, -60 - 22 * k); o.location.x = 0
    windows(o, [(c("never2") - 0.2 + 0.25 * k, DUR)])
    bake_scale(o, lambda t, k=k: (1, 1, max(0.01, 3.0 * ease((t - c("never2") + 0.2 - 0.25 * k) / 0.4))))
WG = box("DWarm", DX - 60, DX + 60, -1.6, -1.2, -185, -153, mat("WarmGlow", (0.3, 0.2, 0.1), 0.6, emit_rgb=ORANGE)[0])

# =====================================================================================================
# world + lights
# =====================================================================================================
fx.hdri("forest", strength=0.35, show_background=False)
sun_d = bpy.data.lights.new("WinterSun", "SUN"); sun_d.energy = 2.2; sun_d.color = (0.85, 0.9, 1.0); sun_d.angle = math.radians(4)
sun = bpy.data.objects.new("WinterSun", sun_d); scene.collection.objects.link(sun); sun.rotation_euler = (math.radians(55), math.radians(-20), math.radians(-30))
area("SKey", (-260, -420, 160), 300, 3.0e5, (1.0, 0.95, 0.9), (-40, -60, -60))
area("SFill", (300, -380, -60), 260, 1.2e5, (0.75, 0.85, 1.0), (0, -60, -80))
area("GKey", (GX - 250, -420, 60), 300, 2.6e5, (1.0, 0.95, 0.9), (GX, -40, -90))
area("GRim", (GX + 300, 100, 100), 260, 8.0e4, (0.7, 0.82, 1.0), (GX, 0, -90))
area("DKey", (DX - 260, -440, 120), 300, 3.0e5, (1.0, 0.95, 0.9), (DX, -60, -80))
area("DFill", (DX + 300, -380, -80), 260, 1.2e5, (0.75, 0.85, 1.0), (DX, -60, -100))
fx.glare(threshold=1.0, strength=0.35, size=7)

# =====================================================================================================
# camera (shots: (t, loc, target, lens[, "cut"]))
# =====================================================================================================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
TGT = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(TGT)
tc_ = cam.constraints.new("TRACK_TO"); tc_.target = TGT; tc_.track_axis = "TRACK_NEGATIVE_Z"; tc_.up_axis = "UP_Y"
cam_d.clip_start = 0.5; cam_d.clip_end = 80000
W_CTA = c("follow") - 0.4
SHOTS = [
    (0.0, (-330, -470, 170), (-110, 0, 40), 32),                                              # hook: winter house corner, drifting snow
    (c("lift") - 0.3, (-200, -330, 10), (-105, 0, -30), 34),                                 # down to the footing as it lifts
    (c("keep") - 0.2, (-170, -280, -25), (-105, 0, -40), 36),
    (c("its2") - 0.02, (-20, -560, -10), (-20, 0, -70), 30, "cut"),                          # wide section: frost heave
    (c("picture") - 0.2, (-110, -300, -20), (-105, 0, -40), 34, "cut"),                      # the shallow footing
    (c("when") - 0.2, (-60, -470, 20), (-60, 0, -40), 30),                                   # cold pushes down, frost zone grows
    (c("that2") - 0.2, (-40, -240, -60), (-40, 0, -60), 36, "cut"),                          # water up to the lens zone
    (c("lens") - 0.2, (-60, -470, -10), (-60, 0, -40), 30, "cut"),                           # lens after lens: the ground swells
    (c("fine") - 0.2, (GX, -600, -100), (GX, 0, -100), 30, "cut"),                             # G: silt vs gravel
    (c("clean") - 0.2, (GX + 50, -520, -100), (GX + 50, 0, -100), 30),
    (c("and6") - 0.2, (-150, -470, 60), (-105, 0, 40), 30, "cut"),                           # force arrows
    (c("so") - 0.2, (-120, -320, -10), (-105, 0, -30), 34, "cut"),                           # the footing rises / spring / dirt slips in
    (c("loose") - 0.2, (-110, -230, -40), (-105, 0, -40), 38),
    (c("winter2") - 0.15, (-10, -560, 30), (0, 0, 0), 30, "cut"),                           # winter after winter: house + post ratchet
    (c("fence") - 0.2, (140, -300, 30), (146, 0, 10), 34, "cut"),                             # fence post climbs out
    (c("foundations") - 0.2, (-150, -200, 15), (-100, 0, 15), 36, "cut"),                    # crack
    (c("so3") - 0.2, (DX - 40, -560, -40), (DX, 0, -80), 30, "cut"),                         # D: the frost line
    (c("put") - 0.2, (DX + 60, -520, -70), (DX, 0, -100), 30),
    (c("in3") - 0.2, (DX - 10, -300, -150), (DX, 0, -160), 34, "cut"),                       # footing below the line: 5 ft
    (W_CTA, (DX - 120, -560, 120), (DX, 0, 10), 30, "cut"),                                  # CTA: the house standing still in the snow
    (DUR, (DX - 200, -700, 180), (DX, 0, 20), 28),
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
else: fx.bake_rigid(max(1, F(c("loose")) - 3), min(FRAMES, F(c("thats")) + 2))
print("[fx] fluid not used: water moving through soil pores reads as beads; a Mantaflow liquid cannot show capillary rise")

# ---------- export cues (hero_from_scene.py stops here) ----------
# ================= export =================
AP = {"s_footing": (-145, -1, -36), "s_lens": (60, -1, ZB + 14), "s_frost": (180, -1, -30), "s_water": (-30, -2.5, -80), "s_post": (152, -1, 40),
      "s_crack": (-101, -1, 20), "s_dirt": (-140, -1, -44), "g_silt": (GX - 75, -41, -40), "g_gravel": (GX + 75, -12, -40),
      "d_line": (DX + 150, -2, -152), "d_footing": (DX + 40, -1, -175)}
anchors = {k: [] for k in AP}
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr)
    for k, p_ in AP.items():
        p = world_to_camera_view(scene, cam, Vector(p_))
        anchors[k].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4], "hook_lift": round(c("lift"), 3), "frost_start": round(c("when"), 3),
          "lenses": [round(t, 3) for t in LENS_T], "melt": round(T_M, 3), "dirt": round(c("loose"), 3), "settle": round(c("settles"), 3),
          "ratchet": [round(c("winter2"), 3), round(c("winter3"), 3)], "post_climb": round(c("climb"), 3), "crack": round(c("crack"), 3),
          "frost_line": round(c("line"), 3), "deep_frost": round(c("put"), 3), "cta": round(W_CTA, 3)}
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
