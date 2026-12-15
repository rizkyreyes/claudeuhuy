# Why your house has a valve that lowers the city's water pressure (3d-133): "There's a valve on your water line whose only job is to fight the city."
# Sets (1 unit = 1 cm): (1) basement: the main rises through the floor, ball valve, the PRV (bell) at the origin, then the house line to a
#   water heater, a utility sink faucet and a washer hose; the PRV is cut in half (back half shown): inlet chamber (city, red), seat + disc,
#   outlet chamber (house, blue), diaphragm, pressure plate, spring in the bell, adjusting screw. (2) a hill at x = -5000: water tower on top,
#   houses at three heights, the main down the slope. (3) an outside wall at x = 3000: hose bib + a pressure gauge (no numerals: ticks + red zone).
# Generic, no brands, no people, no numerals in 3D. Valve enlarged ~1.5x for readability.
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
random.seed(133)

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
# materials
# =====================================================================================================
M_CONC = pbr("concrete_wall_008", 1.0, 0.3, "BasementWall", bright=1.0)
M_FLOORC = pbr("concrete_floor_worn_001", 0.8, 0.3, "BasementFloor", bright=1.0)
M_SIDING = pbr("weathered_plank_siding", 0.8, 0.3, "Siding", bright=1.1)
M_GRASS = pbr("leafy_grass", 0.6, 0.2, "Lawn", bright=1.0)
M_HILL = pbr("leafy_grass", 0.05, 0.2, "HillGrass", bright=1.0)
M_COPPER, B_COPPER = mat("Copper", (0.85, 0.47, 0.3), 0.3, metallic=1.0, emit_rgb=RED)
M_BRASS, _ = mat("Brass", (0.8, 0.62, 0.3), 0.32, metallic=1.0)
M_BRONZE, _ = mat("BronzeBody", (0.55, 0.42, 0.25), 0.38, metallic=1.0)
M_CUT, _ = mat("CutFace", (0.95, 0.72, 0.42), 0.25, metallic=1.0)
M_BELL, _ = mat("BellPaint", (0.32, 0.34, 0.37), 0.4, metallic=0.6)
M_BELLCUT, _ = mat("BellCut", (0.7, 0.72, 0.75), 0.3, metallic=1.0)
M_STEEL, _ = mat("Steel", (0.78, 0.8, 0.82), 0.22, metallic=1.0)
M_SPRING, B_SPRING = mat("Spring", (0.75, 0.77, 0.8), 0.25, metallic=1.0, emit_rgb=GOLD)
M_RUBBER, B_RUBBER = mat("Diaphragm", (0.05, 0.05, 0.055), 0.6, emit_rgb=CYAN)
M_DISC, _ = mat("DiscRubber", (0.04, 0.04, 0.045), 0.6)
M_CITY, B_CITY = mat("CityWater", (0.9, 0.2, 0.15), 0.1, emit_rgb=RED, alpha=0.45); B_CITY.inputs["Emission Strength"].default_value = 0.8
M_HOUSE, B_HOUSE = mat("HouseWater", (0.2, 0.5, 0.95), 0.1, emit_rgb=BLUE, alpha=0.45); B_HOUSE.inputs["Emission Strength"].default_value = 0.6
M_RB, _ = emat("RedBead", RED, 4.0)
M_BB, _ = emat("BlueBead", BLUE, 4.0)
M_GOLDA, _ = emat("GoldArrow", GOLD, 4.0)
M_CYANA, _ = emat("CyanArrow", CYAN, 4.0)
M_REDLEVER, _ = mat("RedLever", (0.75, 0.08, 0.06), 0.4)
M_HEATER, B_HEATER = mat("HeaterShell", (0.85, 0.86, 0.86), 0.35, metallic=0.2, emit_rgb=RED)
M_WASHER, B_WASHER = mat("Washer", (0.92, 0.92, 0.92), 0.3, emit_rgb=RED)
M_HOSE, B_HOSE = mat("WasherHose", (0.08, 0.08, 0.09), 0.5, emit_rgb=RED)
M_SINK, _ = mat("SinkPlastic", (0.9, 0.9, 0.88), 0.35)
M_CHROME, B_CHROME = mat("Chrome", (0.9, 0.9, 0.92), 0.1, metallic=1.0, emit_rgb=RED)
M_STREAM, _ = glass("Stream", tint=(0.8, 0.92, 1.0), rough=0.05, ior=1.33)
M_DIAL, _ = mat("DialFace", (0.95, 0.95, 0.93), 0.4)
M_TICK, _ = mat("Tick", (0.05, 0.05, 0.05), 0.5)
M_NEEDLE, B_NEEDLE = mat("Needle", (0.9, 0.1, 0.08), 0.3, emit_rgb=RED)
M_HOUSEM, B_LOWH = mat("HouseLow", (0.85, 0.8, 0.72), 0.6, emit_rgb=RED)
M_HOUSEH, _ = mat("HouseHigh", (0.85, 0.8, 0.72), 0.6)
M_ROOFH, _ = mat("RoofDark", (0.18, 0.18, 0.2), 0.6)
M_TOWER, _ = mat("Tower", (0.75, 0.78, 0.8), 0.35, metallic=0.5)
M_MAIN, B_MAIN = mat("HillMain", (0.3, 0.6, 1.0), 0.3, emit_rgb=BLUE); B_MAIN.inputs["Emission Strength"].default_value = 2.0
M_SKY, _ = emat("SkyCard", (0.42, 0.62, 0.9), 1.4)
M_BACK, _ = mat("Backdrop", (0.012, 0.013, 0.016), 0.9)
M_GREENR, _ = emat("GreenRing", GREEN, 6.0)

# =====================================================================================================
# basement: floor, wall, the main up through the floor, ball valve, PRV at the origin, house line to heater / sink / washer
# =====================================================================================================
FLOORZ, WALLY, PZ, PR = -110.0, 75.0, -4.0, 1.8
box("BFloor", -300, 500, -300, WALLY, FLOORZ - 2, FLOORZ, M_FLOORC)
box("BWall", -300, 500, WALLY, WALLY + 20, FLOORZ, 160, M_CONC)
box("BWallL", -320, -300, -300, WALLY + 20, FLOORZ, 160, M_CONC)
cyl("MainRiser", PR, -PZ + FLOORZ * -1, (-85, 0, (FLOORZ + PZ) / 2), M_COPPER)
sphere("MainElbow", PR * 1.15, M_COPPER, (-85, 0, PZ))
cyl("MainIn", PR, 77, (-85 + 38.5, 0, PZ), M_COPPER, axis="X")
cyl("MainOut", PR, 300, (8 + 150, 0, PZ), M_COPPER, axis="X")
cyl("FloorCollar", 4, 1.5, (-85, 0, FLOORZ + 0.7), M_STEEL)
# ball valve (main shutoff)
box("BallValve", -50, -40, -3, 3, PZ - 3, PZ + 3, M_BRASS, bevel=0.6)
cyl("BallStem", 0.6, 4, (-45, 0, PZ + 5), M_STEEL)
box("BallLever", -45, -30, -1, 1, PZ + 6.5, PZ + 7.7, M_REDLEVER, bevel=0.3)
# house line: water heater, sink + faucet, washer + hose
HX = 140
cyl("Heater", 25, 150, (HX, 40, FLOORZ + 75), M_HEATER, seg=40)
cyl("HeaterTop", 25.5, 2, (HX, 40, FLOORZ + 151), M_STEEL, seg=40)
cyl("HeaterDrop", PR * 0.8, 40, (HX, 20, PZ), M_COPPER, axis="Y")
SX = 240
box("SinkTub", SX - 30, SX + 30, -20, 25, -30, -5, M_SINK, bevel=1.0)
for k, (dx, dy) in enumerate(((-26, -16), (26, -16), (-26, 21), (26, 21))):
    cyl(f"SinkLeg{k}", 1.5, FLOORZ * -1 - 30, (SX + dx, dy, (FLOORZ - 30) / 2), M_SINK)
cyl("FaucetRiser", 1.2, 35, (SX, 22, 10), M_CHROME)
pipe("FaucetSpout", [(SX, 22, 27), (SX, 14, 30), (SX, 6, 27), (SX, 4, 22)], 1.1, M_CHROME)
FH = empty("FaucetHandle", (SX + 4, 22, 24))
box("FaucetLever", 0, 9, -0.8, 0.8, -0.6, 0.6, M_CHROME, parent=FH)
STREAM = cyl("FaucetStream", 0.55, 26, (SX, 4, 8.5), M_STREAM)
WX = 340
box("Washer", WX - 35, WX + 35, 5, 70, FLOORZ, FLOORZ + 90, M_WASHER, bevel=2.0)
pipe("WasherHose", [(300, 0, PZ), (308, 0, -12), (318, 4, -16), (330, 20, -22)], 1.6, M_HOSE)
cyl("LineEndCap", PR * 1.2, 2, (308, 0, PZ), M_COPPER, axis="X")

# =====================================================================================================
# the PRV (origin), back half only: body (inlet chamber + outlet chamber), seat, disc + stem, diaphragm, plate, spring, bell, screw
# =====================================================================================================
BD = 7.0
for nm, a in (("BodyBack", (-8, 8, BD - 0.8, BD, -7, 2)), ("BodyBottom", (-8, 8, 0, BD, -7, -6.2)), ("BodyL", (-8, -7.2, 0, BD, -7, 2)),
              ("BodyR", (7.2, 8, 0, BD, -7, 2)), ("Partition", (2, 2.8, 0, BD, -7, -0.8)), ("ShelfL", (-7.2, -2.2, 0, BD, -1.6, -0.8)),
              ("BodyFlange", (-8.6, 8.6, 0, BD + 0.6, 2, 2.6))):
    box(nm, *a, M_BRONZE)
for nm, a in (("CutL", (-8, -7.2, -0.05, 0.05, -7, 2)), ("CutR", (7.2, 8, -0.05, 0.05, -7, 2)), ("CutBottom", (-8, 8, -0.05, 0.05, -7, -6.2)),
              ("CutPart", (2, 2.8, -0.05, 0.05, -7, -0.8)), ("CutShelf", (-7.2, -2.2, -0.05, 0.05, -1.6, -0.8)), ("CutFlange", (-8.6, 8.6, -0.05, 0.05, 2, 2.6))):
    no_shadow(box(nm, *a, M_CUT))
torus("SeatRing", 2.15, 0.22, M_BRASS).location = (0, 0, -1.65)
cyl("InletStub", PR, 1.2, (-8.4, 0, PZ), M_BRONZE, axis="X"); cyl("OutletStub", PR, 1.2, (8.4, 0, PZ), M_BRONZE, axis="X")
# water volumes (city red below/left of the seat, house blue above + right)
CITYV = [box("CityChamber", -7.2, 2, 0.06, BD - 0.8, -6.2, -1.6, M_CITY), box("CityPipe", -84, -8, -1.4, 1.4, PZ - 1.4, PZ + 1.4, M_CITY)]
HOUSEV = [box("HouseChamberTop", -7.2, 7.2, 0.06, BD - 0.8, -0.8, 2.0, M_HOUSE), box("HouseChamberR", 2.8, 7.2, 0.06, BD - 0.8, -6.2, -0.8, M_HOUSE)]
for o in CITYV + HOUSEV: no_shadow(o)
# the moving assembly: disc + stem + diaphragm + plate (offset = -1.4 g: open moves DOWN)
MOVE = empty("MoveAssembly", (0, 0, 0))
cyl("Disc", 2.6, 0.8, (0, 0, -2.0), M_DISC, parent=MOVE)
cyl("DiscHolder", 1.6, 0.6, (0, 0, -2.7), M_BRASS, parent=MOVE)
cyl("Stem", 0.45, 4.6, (0, 0, 0.0), M_STEEL, parent=MOVE)
DIA = lathe("DiaphragmDisk", [(0.01, 2.05), (7.6, 2.05), (7.6, 2.55), (0.01, 2.55)], M_RUBBER, 0.0, math.pi, seg=40, parent=MOVE)
cyl("PressurePlate", 4.6, 0.6, (0, 0, 2.85), M_STEEL, parent=MOVE)
# bell (half, back), spring, top seat, adjusting screw + lock nut
BELL = lathe("Bell", [(8.6, 2.6), (9.2, 2.6), (9.2, 4.0), (6.2, 12.5), (4.6, 16.0), (2.2, 16.0), (2.2, 15.2), (3.9, 15.2), (5.5, 12.2), (8.4, 4.0), (8.4, 3.2)], M_BELL, 0.0, math.pi, seg=48)
BELLCUT = [no_shadow(box("BellCutL", -9.2, -8.4, -0.05, 0.05, 2.6, 4.0, M_BELLCUT)), no_shadow(box("BellCutR", 8.4, 9.2, -0.05, 0.05, 2.6, 4.0, M_BELLCUT))]
SPR = helix("Spring", 3.7, 3.15, 14.9, 7.0, 0.48, M_SPRING)
SPR.location = (0, 0, 0)
TOPSEAT = cyl("TopSeat", 3.9, 0.5, (0, 0, 15.0), M_STEEL)
SCREW = empty("ScrewPivot", (0, 0, 15.2))
cyl("AdjScrew", 1.0, 6.0, (0, 0, 2.6), M_STEEL, parent=SCREW)
for k in range(10): torus(f"Thread{k}", 1.0, 0.12, M_STEEL).location = (0, 0, 15.6 + 0.5 * k)
cyl("LockNut", 2.0, 1.2, (0, 0, 16.6), M_BRASS, seg=6)
box("ScrewSlot", -0.9, 0.9, -0.15, 0.15, 5.5, 5.75, M_BACK, parent=SCREW)

def gap(t):
    g = 0.65
    g += (0.06 - 0.65) * ease((t - c("climbs") + 0.2) / 1.6)            # faucet off -> almost closed
    g += (0.85 - 0.06) * ease((t - c("drops") + 0.1) / 0.6)             # tap open -> spring wins
    g += (0.6 - 0.85) * ease((t - c("its4")) / 1.5)                     # settles
    g += 0.12 * ease((t - c("squeezes2")) / 0.8) * (1 - ease((t - c("but2")) / 0.6))   # screw squeezes -> more open
    g += 0.25 * ease((t - c("sneaking")) / 1.0)                          # worn: stays open, city pressure leaks through
    return clamp01(g)
def offs(t):   # wobble when "banging" / "jumpy"
    j = 0.0
    if c("banging") - 0.1 < t < c("so") - 0.2: j = 0.35 * math.sin((t - c("banging")) * 23) * math.sin((t - c("banging")) * 3.1)
    return -1.4 * gap(t) + j
bake_loc(MOVE, lambda t: (0, 0, offs(t)))
# spring: top fixed at 14.9 (+ screw push), bottom rides on the plate (3.15 + offset)
def scr(t): return -0.9 * ease((t - c("squeezes2")) / 0.8)
SPR.location = (0, 0, 14.9)
SPR.data.transform(Matrix.Translation((0, 0, -14.9)))
bake_loc(SPR, lambda t: (0, 0, 14.9 + scr(t)))
bake_scale(SPR, lambda t: (1, 1, ((14.9 + scr(t)) - (3.15 + offs(t))) / (14.9 - 3.15)))
bake_loc(TOPSEAT, lambda t: (0, 0, scr(t)))
SCREW.rotation_mode = "XYZ"; bake(SCREW, "rotation_euler", 2, [2 * math.pi * 2.2 * ease((t - c("squeezes2")) / 0.8) for t in TS])
bake_loc(SCREW, lambda t: (0, 0, 15.2 + scr(t)))
glow(B_SPRING, [(0.0, 0.0), (c("spring") - 0.05, 0.0), (c("spring") + 0.2, 1.6), (c("down") + 0.4, 0.0), (c("spring2") - 0.05, 0.0), (c("spring2") + 0.2, 1.6), (c("again"), 0.0),
                (c("spring4") - 0.05, 0.0), (c("spring4") + 0.2, 1.6), (c("but2"), 0.0)])
glow(B_RUBBER, [(0.0, 0.0), (c("diaphragm") - 0.05, 0.0), (c("diaphragm") + 0.2, 1.4), (c("and3") + 0.3, 0.0), (c("diaphragm2") - 0.05, 0.0), (c("diaphragm2") + 0.2, 1.4), (c("turn"), 0.0),
                (c("diaphragm3") - 0.05, 0.0), (c("diaphragm3") + 0.2, 1.4), (c("open2"), 0.0)])
ecolor_keys(B_RUBBER, [(0.0, CYAN), (c("rubber2") - 0.1, CYAN), (c("rubber2") + 0.1, RED)])
glow(B_RUBBER, [(c("rubber2") - 0.05, 0.0), (c("rubber2") + 0.2, 1.2), (c("banging"), 0.0)])
# water: outlet glows brighter as pressure climbs; turns red-ish when worn
glow(B_HOUSE, [(0.0, 0.6), (c("climbs") - 0.2, 0.6), (c("climbs") + 0.8, 2.2), (c("drops"), 0.6)])
color_keys(B_HOUSE, [(0.0, (0.2, 0.5, 0.95)), (c("sneaking") - 0.1, (0.2, 0.5, 0.95)), (c("through2") + 0.4, (0.75, 0.25, 0.45))])
ecolor_keys(B_HOUSE, [(0.0, BLUE), (c("sneaking") - 0.1, BLUE), (c("through2") + 0.4, (1.0, 0.35, 0.45))])
# flow beads: red in -> through the gap -> blue out; speed follows the gap
IN_P = [(-84, 0, PZ), (-9, 0, PZ), (-4, 0.5, -4.5), (0, 0.5, -3.2)]
OUT_P = [(0, 0.5, -0.4), (4, 0.5, 0.6), (5.2, 0.5, -3), (9, 0, PZ), (300, 0, PZ)]
def flow(name, pts, n, m_, r, base_speed, wins, seed=0):
    pts = [Vector(p) for p in pts]; L = sum((pts[i + 1] - pts[i]).length for i in range(len(pts) - 1))
    pos = [0.0]
    for t in TS[1:]: pos.append(pos[-1] + base_speed * (0.05 + gap(t)) / FPS)
    out = []
    for k in range(n):
        o = sphere(f"{name}{k}", r, m_, sub=1); windows(o, wins)
        vals = [path_pt(pts, ((p / L) + k / n) % 1.0) for p in pos]
        for ax in range(3): bake(o, "location", ax, [v[ax] for v in vals])
        out.append(o)
    return out
W_IN = [(0.0, c("city2") - 0.1), (c("plumbing") - 0.1, DUR)]
flow("CityBead", IN_P, 26, M_RB, 0.55, 70.0, W_IN)
flow("HouseBead", OUT_P, 40, M_BB, 0.55, 120.0, W_IN)
flow("LeakBead", [(0, 0.5, -2.6), (2, 0.5, 0.6), (5.2, 0.5, -3), (12, 0, PZ)], 6, M_RB, 0.5, 12.0, [(c("sneaking") - 0.1, c("so") - 0.1)])
# arrows: spring pushes down (gold), house water pushes up (cyan)
A_SPR = harrow("ArrowSpringDown", (-5.8, -0.5, 13.5), (0, 0, -1), 6.5, 0.35, M_GOLDA)
A_UP = [harrow(f"ArrowWaterUp{k}", (x, -0.5, -0.4), (0, 0, 1), 2.4, 0.3, M_CYANA) for k, x in enumerate((-5.5, -3.5, 3.5, 5.5))]
windows(A_SPR, [(c("pushes") - 0.1, c("water4")), (c("tug") - 0.1, c("that4") - 0.1)])
for a_ in A_UP: windows(a_, [(c("pushes2") - 0.1, c("turn") - 0.1), (c("climbs") - 0.1, c("open2") - 0.1), (c("tug") - 0.1, c("that4") - 0.1)])
ring_burst("EGapRing", (0, -0.3, -1.6), [c("gap"), c("gap2"), c("gap3")], R0=1, R1=7, dur=0.55, m_=M_RING, axis="Y")
ring_burst("EScrewRing", (0, -2.5, 20.0), [c("screw")], R0=1, R1=8, dur=0.55, m_=M_RING, axis="Y")
# faucet handle + stream: open, off on "turn off", open on "open a tap"
def tap_open(t): return 1.0 - ease((t - c("off") + 0.05) / 0.35) + ease((t - c("tap") + 0.05) / 0.35)
FH.rotation_mode = "XYZ"; bake(FH, "rotation_euler", 2, [math.radians(-55) * (1 - clamp01(tap_open(t))) + math.radians(0) for t in TS])
bake_scale(STREAM, lambda t: (1, 1, max(0.02, clamp01(tap_open(t)))))
set_origin(STREAM, (SX, 4, 21.5))
# downstream damage pulses (stake) + banging
glow(B_HEATER, [(0.0, 0.0), (c("heater") - 0.05, 0.0), (c("heater") + 0.15, 1.2), (c("keep") - 0.2, 0.0)])
glow(B_CHROME, [(0.0, 0.0), (c("faucets") - 0.05, 0.0), (c("faucets") + 0.15, 2.0), (c("keep") - 0.2, 0.0)])
glow(B_HOSE, [(0.0, 0.0), (c("hoses") - 0.05, 0.0), (c("hoses") + 0.15, 2.5), (c("keep") - 0.2, 0.0)])
glow(B_COPPER, [(0.0, 0.0), (c("banging") - 0.05, 0.0), (c("banging") + 0.1, 1.2), (c("banging") + 0.4, 0.2), (c("pipes4") + 0.1, 1.2), (c("jumpy") + 0.2, 0.2), (c("signs"), 0.0)])
ring_burst("EHeater", (HX, 12, -20), [c("heater")], R0=4, R1=60, dur=0.6, m_=M_REDRING, axis="Y")
ring_burst("EFaucet", (SX, 2, 22), [c("faucets")], R0=3, R1=30, dur=0.6, m_=M_REDRING, axis="Y")
ring_burst("EHose", (318, -2, -16), [c("hoses")], R0=3, R1=30, dur=0.6, m_=M_REDRING, axis="Y")

# =====================================================================================================
# hill (x ~ -5000): water tower at the top, houses at three heights, the main down the slope
# =====================================================================================================
HX0, HX1, HZ1 = -3000.0, -7200.0, 1100.0
def hz(x): return HZ1 * clamp01((x - HX0) / (HX1 - HX0)) ** 1.15
bm = bmesh.new(); n = 40
vs = [[bm.verts.new((HX0 + (HX1 - HX0) * i / n, y, hz(HX0 + (HX1 - HX0) * i / n))) for y in (-9000, 4000)] for i in range(n + 1)]
for i in range(n): bm.faces.new([vs[i][0], vs[i + 1][0], vs[i + 1][1], vs[i][1]])
mesh_obj("HillSlope", bm, M_HILL)
box("HillFlat", -3000, -1000, -9000, 4000, -2, 0, M_HILL)
box("HillBack", -20000, -7190, -9000, 4000, -2, HZ1, M_HILL)
TWX = -6900
for k, (dx, dy) in enumerate(((-120, -120), (120, -120), (-120, 120), (120, 120))):
    cyl(f"TowerLeg{k}", 8, 900, (TWX + dx, dy, hz(TWX) + 450), M_TOWER)
cyl("TowerTank", 260, 380, (TWX, 0, hz(TWX) + 1060), M_TOWER, seg=40)
sphere("TowerCap", 260, M_TOWER, (TWX, 0, hz(TWX) + 1250), sub=2).scale = (1, 1, 0.35)
HOUSES = []
for k, (x, m_) in enumerate(((-6200, M_HOUSEH), (-4700, M_HOUSEH), (-2300, M_HOUSEM))):
    z = hz(x) if x < HX0 else 0.0
    box(f"House{k}", x - 260, x + 260, -100, 300, z - 20, z + 300, m_)
    box(f"HouseRoof{k}", x - 285, x + 285, -125, 325, z + 290, z + 320, M_ROOFH)
    HOUSES.append((x, z))
MAINPTS = [(TWX, -200, hz(TWX) + 20)] + [(x, -200, (hz(x) if x < HX0 else 0.0) + 15) for x in range(-6600, -1700, 300)]
pipe("HillMain", MAINPTS, 22, M_MAIN)
beads("HillFlow", MAINPTS, 14, 30, M_BB, [(c("city2") - 0.2, c("plumbing") - 0.1)], 2600.0)
glow(B_LOWH, [(0.0, 0.0), (c("low") - 0.05, 0.0), (c("low") + 0.25, 1.6), (c("plumbing") - 0.1, 0.0)])
ring_burst("ELowHouse", (-2300, -150, 200), [c("low"), c("way")], R0=40, R1=600, dur=0.6, m_=M_REDRING, axis="Y")
ring_burst("EHighHouse", (-6200, -150, hz(-6200) + 200), [c("highest")], R0=40, R1=500, dur=0.6, m_=M_RING, axis="Y")
SKY = box("SkyCard", -20000, 20000, 9000, 9050, -3000, 12000, M_SKY); no_shadow(SKY)

# =====================================================================================================
# outside wall (x ~ 3000): hose bib + pressure gauge (dial with ticks + a red zone, no numerals)
# =====================================================================================================
GX = 3000.0
box("OutWall", GX - 300, GX + 300, 0, 15, -120, 200, M_SIDING)
box("OutGround", GX - 2000, GX + 2000, -2000, 2000, -122, -120, M_GRASS)
cyl("BibBody", 2.2, 12, (GX, -6, 0), M_BRASS, axis="Y")
cyl("BibSpout", 1.6, 7, (GX, -12, -3.5), M_BRASS)
BH = empty("BibHandle", (GX, -6, 3.2)); cyl("BibStem", 0.5, 2.5, (0, 0, 1.2), M_BRASS, parent=BH); cyl("BibWheel", 3.2, 0.8, (0, 0, 2.6), M_REDLEVER, parent=BH, seg=10)
GAUGE = empty("GaugeRoot", (GX, -12, -7))
cyl("GaugeNut", 1.9, 3, (0, 0, -1.5), M_BRASS, parent=GAUGE, seg=6)
cyl("GaugeStem", 0.9, 4, (0, 0, -4.5), M_BRASS, parent=GAUGE)
DC = (0, -1.5, -13)
cyl("GaugeCase", 7.0, 3.0, DC, M_STEEL, parent=GAUGE, axis="Y", seg=48)
cyl("GaugeFace", 6.3, 0.3, (0, DC[1] - 1.55, DC[2]), M_DIAL, parent=GAUGE, axis="Y", seg=48)
def ang(frac): return math.radians(-135 + 270 * frac)       # frac 0..1 of the dial; 0.5 = the 80 mark (straight up)
for k in range(17):
    a = ang(k / 16); L_ = 1.4 if k % 2 == 0 else 0.8
    tk = box(f"Tick{k}", -0.12, 0.12, -0.1, 0.1, 5.5 - L_, 5.5, M_TICK, parent=GAUGE); tk.location = (0, DC[1] - 1.75, DC[2]); tk.rotation_euler = (0, a, 0)
for k in range(12):
    a = ang(0.5 + 0.5 * k / 11)
    z_ = box(f"RedZone{k}", -0.45, 0.45, -0.08, 0.08, 4.0, 4.6, M_NEEDLE, parent=GAUGE); z_.location = (0, DC[1] - 1.72, DC[2]); z_.rotation_euler = (0, a, 0)
NEED = empty("NeedlePivot", (0, DC[1] - 1.9, DC[2]), parent=GAUGE)
box("Needle", -0.18, 0.18, -0.06, 0.06, -0.8, 5.0, M_NEEDLE, parent=NEED); cyl("NeedleHub", 0.5, 0.3, (0, 0, 0), M_TICK, parent=NEED, axis="Y")
def needle(t):
    if t < c("so"): return ang(0.0)
    f = 0.42 * ease((t - c("running") + 0.2) / 0.8) + 0.24 * ease((t - c("reads") + 0.1) / 0.8)   # lands just past the 80 mark, in the red
    return ang(f)
NEED.rotation_mode = "XYZ"; bake(NEED, "rotation_euler", 1, [needle(t) for t in TS])
# the gauge screws on: comes up from below while turning
def screw_p(t): return 1.0 if t < c("so") else ease((t - c("screw2") + 0.1) / 0.7)
bake_loc(GAUGE, lambda t: (GX, -12, -7 - 10 * (1 - screw_p(t))))
GAUGE.rotation_mode = "XYZ"; bake(GAUGE, "rotation_euler", 2, [2 * math.pi * (1 - screw_p(t)) for t in TS])
ring_burst("EGaugeQ", (GX, -18, -20), [c("gauge")], R0=2, R1=22, dur=0.6, m_=M_RING, axis="Y")
ring_burst("EGaugeRed", (GX, -18, -20), [c("eighty2")], R0=2, R1=22, dur=0.6, m_=M_REDRING, axis="Y")
windows(GAUGE, [(c("keep") - 0.1, c("city2") - 0.1), (c("screw2") - 0.15, DUR)])

# =====================================================================================================
# world + lights
# =====================================================================================================
fx.hdri("interior", strength=0.35, show_background=False)
area("Key", (-60, -160, 90), 120, 2.2e4, (1.0, 0.95, 0.9), (0, 0, 2))
area("Fill", (90, -120, -20), 100, 8.0e3, (0.8, 0.88, 1.0), (0, 0, 0))
area("Rim", (40, 50, 60), 60, 6.0e3, (1.0, 0.85, 0.6), (0, 0, 5))
area("RoomKey", (150, -300, 120), 300, 1.2e5, (1.0, 0.95, 0.88), (180, 20, -40))
area("GaugeKey", (GX - 40, -90, 30), 60, 9.0e3, (1.0, 0.97, 0.92), (GX, -15, -15))
sun_d = bpy.data.lights.new("Sun", "SUN"); sun_d.energy = 3.0; sun_d.angle = math.radians(3)
sun_o = bpy.data.objects.new("Sun", sun_d); scene.collection.objects.link(sun_o); sun_o.rotation_euler = (math.radians(50), math.radians(-25), math.radians(-30))
fx.glare(threshold=1.0, strength=0.35, size=7)
# particles: spray mist at the faucet stream + dust in the basement light
SPE = box("SprayEm", SX - 3, SX + 3, 1, 7, -6, -5.5, M_BACK); no_shadow(SPE)
mp_ = fx.particles(SPE, "dust", F(c("turn") - 0.6), F(c("off")), count=150); SPE.show_instancer_for_render = False
try:
    ps = mp_.particle_system.settings; ps.particle_size = 0.25; ps.normal_factor = 8.0; ps.effector_weights.gravity = 0.3; ps.lifetime = 15
except Exception as e: print("[fx] spray tune skipped", e)
# rigid body: on "banging", a loose pipe strap rattles off the joist and drops (falls to the floor)
STRAP = box("PipeStrap", 60, 63, -2.4, 2.4, PZ + 1.8, PZ + 2.4, M_STEEL)
FLOORB = box("FloorCollider", -300, 500, -300, WALLY, FLOORZ - 2, FLOORZ, M_FLOORC)
fx.rigid([STRAP], passive=[FLOORB], mass=0.05, friction=0.6, bounce=0.3)
if STRAP.rigid_body:
    STRAP.rigid_body.kinematic = True; STRAP.keyframe_insert("rigid_body.kinematic", frame=1); STRAP.keyframe_insert("rigid_body.kinematic", frame=F(c("pipes4")))
    STRAP.rigid_body.kinematic = False; STRAP.keyframe_insert("rigid_body.kinematic", frame=F(c("pipes4")) + 1); linearize(STRAP)
# scatter: grit on the basement floor
GR = sphere("Grit", 0.4, M_FLOORC, (0, 0, -900), sub=1)
GRS = box("GritArea", -250, 450, -250, WALLY - 2, FLOORZ, FLOORZ + 0.1, M_FLOORC); fx.scatter(GRS, GR, density=0.004, scale_min=0.5, scale_max=2.0, seed=4)

# =====================================================================================================
# camera (shots: (t, loc, target, lens[, "cut"]))
# =====================================================================================================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
TGT = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(TGT)
tc_ = cam.constraints.new("TRACK_TO"); tc_.target = TGT; tc_.track_axis = "TRACK_NEGATIVE_Z"; tc_.up_axis = "UP_Y"
cam_d.clip_start = 0.5; cam_d.clip_end = 80000
W_CTA = c("follow") - 0.3
SEC = ((6, -78, 4), (0, 0, 5), 40)            # the valve section, medium
SHOTS = [
    (0.0, (-12, -105, 16), (-3, 0, 3), 35),                                             # hook: the valve on the main in the basement
    (c("fight") - 0.1, (10, -80, 10), (0, 0, 4), 38),
    (c("without") - 0.1, (120, -330, 40), (190, 30, -20), 30, "cut"),                    # stake: heater, faucet, washer hoses
    (c("early"), (200, -300, 30), (230, 30, -20), 30),
    (c("keep") - 0.1, (GX + 25, -80, -2), (GX, -12, -12), 40, "cut"),                   # open loop: the gauge on the hose bib
    (c("city2") - 0.1, (-4300, -5600, 1500), (-4700, 0, 700), 28, "cut"),               # hill: pushed hard enough for the highest homes
    (c("live") - 0.1, (-3000, -2200, 420), (-2400, 0, 160), 32, "cut"),                 # the low house
    (c("plumbing") - 0.1, (20, -120, 20), (0, 0, 3), 38, "cut"),                        # the valve: code above 80 psi
    (c("its2") - 0.1, (-50, -230, -5), (-35, 0, -20), 30, "cut"),                       # where the main comes in
    (c("inside") - 0.1, SEC[0], SEC[1], SEC[2], "cut"),                                  # inside: spring, diaphragm
    (c("water4") - 0.1, (3, -34, -1.5), (0, 0, -1.8), 45, "cut"),                       # the gap
    (c("but") - 0.1, SEC[0], SEC[1], SEC[2], "cut"),                                     # house water pushes back up
    (c("turn") - 0.1, (SX + 30, -110, 25), (SX, 10, 8), 35, "cut"),                     # faucet off
    (c("that3") - 0.1, (4, -60, 0), (0, 0, 1), 40, "cut"),                               # pressure climbs, diaphragm lifts, gap shrinks
    (c("open2") - 0.1, (SX + 30, -110, 25), (SX, 10, 8), 35, "cut"),                    # tap open
    (c("the10") - 0.1, (4, -60, 0), (0, 0, 1), 40, "cut"),                               # spring wins
    (c("its4") - 0.1, SEC[0], SEC[1], SEC[2], "cut"),                                    # tug of war
    (c("that4") - 0.1, (8, -42, 22), (0, 0, 16), 40, "cut"),                             # screw on top
    (c("but2") - 0.1, SEC[0], SEC[1], SEC[2], "cut"),                                    # worn: city pressure sneaks through
    (c("banging") - 0.1, (60, -260, 20), (100, 0, -10), 28, "cut"),                     # banging pipes
    (c("so") - 0.1, (GX + 40, -110, 10), (GX, -12, -10), 38, "cut"),                    # the test: screw on the gauge
    (c("if") - 0.1, (GX + 4, -50, -18), (GX, -14, -20), 45, "cut"),                     # reads over eighty
    (W_CTA, (-30, -150, 30), (-10, 0, 2), 35, "cut"),                                    # CTA pull-out
    (DUR, (-60, -260, 40), (-10, 0, 0), 32),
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
print("[fx] fluid not used: the water is inside a 2 cm valve body and pipes; flow is shown as colour volumes + beads whose speed follows the valve gap")
if "--no-rigid-bake" in ARGS: print("[fx] bake_rigid deferred")
else: fx.bake_rigid(max(1, F(c("pipes4")) - 3), min(FRAMES, F(c("so")) + 2))

# ---------- export cues (hero_from_scene.py stops here) ----------
# ================= export =================
AP = {"x_prv": (-7, -1, 14), "x_bell": (-6, 0, 11), "x_spring": (3.7, -0.5, 9), "x_diaphragm": (-6.5, -0.5, 2.4), "x_disc": (-2.4, -0.5, -2.4),
      "x_gap": (0, -0.5, -1.6), "x_city": (-5, -0.5, -4.5), "x_house": (5, -0.5, -3.5), "x_screw": (0, -1, 20.5), "x_ball": (-45, -2, PZ + 7),
      "x_main": (-85, -2, -60), "x_heater": (HX - 20, 10, 20), "x_faucet": (SX, 4, 24), "x_hose": (318, -2, -16), "x_washer": (WX, 5, -30),
      "x_low": (-2300, -100, 300), "x_high": (-6200, -100, hz(-6200) + 300), "x_tower": (TWX, -200, hz(TWX) + 1000), "x_gauge": (GX - 6, -17, -20),
      "x_bib": (GX + 3, -8, 2), "x_pipes": (100, -2, PZ)}
anchors = {k: [] for k in AP}
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr)
    for k, p_ in AP.items():
        p = world_to_camera_view(scene, cam, Vector(p_))
        anchors[k].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4], "heater": round(c("heater"), 3), "faucets": round(c("faucets"), 3), "hoses": round(c("hoses"), 3),
          "gauge": round(c("gauge"), 3), "flow": round(c("city2"), 3), "low": round(c("low"), 3), "spring": round(c("spring"), 3), "diaphragm": round(c("diaphragm"), 3),
          "gap": round(c("gap"), 3), "push_up": round(c("pushes2"), 3), "off": round(c("off"), 3), "climbs": round(c("climbs"), 3), "lifts": round(c("lifts"), 3),
          "closed": round(c("closed"), 3), "tap": round(c("tap"), 3), "drops": round(c("drops"), 3), "wins": round(c("wins"), 3), "tug": round(c("tug"), 3),
          "screw": round(c("squeezes2"), 3), "worn": round(c("tired"), 3), "sneak": round(c("sneaking"), 3), "bang": round(c("banging"), 3), "strap": round(c("pipes4"), 3),
          "screw_on": round(c("screw2"), 3), "reads": round(c("reads"), 3), "cta": round(W_CTA, 3)}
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
