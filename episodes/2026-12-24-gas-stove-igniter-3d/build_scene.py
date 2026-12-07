# Why your gas stove clicks (3d-110): "Every click on your gas stove is a spark of thousands of volts."
# Sets (1 unit = 1 cm): (R) a generic freestanding gas range at real size in a kitchen at x = 0 (cooktop plate lifts off, grates fall aside = rigid; under it
#   4 knob valves on a brass manifold, an ignition switch per stem, one spark module, HV leads to 4 electrodes; oven door hides for the oven beats, the oven
#   floor is cut so the bake burner + glow bar show); (S) knob stem + cam + switch contacts and the spark module cut open at x = 1000; (M) one burner at ~6x
#   scale cut in half at x = 2000 (orifice, throat, ports, cap, electrode, sparks, gas/air beads, flame, water drops); (O) oven bake burner + glow bar + safety
#   valve cut open (bimetal strip, poppet) in one current loop at x = 3000. Generic parts, no brand, no numerals, no people.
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
random.seed(110)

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
M_STEEL = mat("Stainless", (0.72, 0.72, 0.73), 0.28, 1.0)[0]
M_ENAMEL = mat("BlackEnamel", (0.015, 0.015, 0.017), 0.18)[0]
M_IRON = mat("CastIron", (0.03, 0.03, 0.03), 0.75, 0.6)[0]
M_OVEN = mat("OvenEnamel", (0.06, 0.07, 0.10), 0.35)[0]
M_DGLASS, _ = glass("DoorGlass", (0.15, 0.15, 0.16), 0.08)
M_BRASS = mat("Brass", (0.80, 0.60, 0.30), 0.3, 1.0)[0]
M_ALUB = mat("BurnerAlu", (0.62, 0.62, 0.63), 0.45, 1.0)[0]
M_CER, B_CER = mat("Ceramic", (0.93, 0.92, 0.89), 0.3)
M_TIP = mat("ElectrodeTip", (0.70, 0.70, 0.72), 0.25, 1.0)[0]
M_WIREW = mat("WireWhite", (0.88, 0.88, 0.86), 0.45)[0]
M_HV = mat("HVLead", (0.92, 0.92, 0.90), 0.4)[0]
M_COPPER = mat("Copper", (0.85, 0.45, 0.25), 0.3, 1.0)[0]
M_PCB = mat("PCB", (0.08, 0.30, 0.14), 0.45)[0]
M_PLAST = mat("ModuleCase", (0.04, 0.04, 0.045), 0.5)[0]
M_SWITCH = mat("SwitchBody", (0.90, 0.88, 0.84), 0.4)[0]
M_FERR, B_FERR = mat("Ferrite", (0.12, 0.12, 0.13), 0.6, emit_rgb=CYAN)
M_CAPM, B_CAPM = mat("CapModule", (0.07, 0.12, 0.38), 0.35, emit_rgb=GOLD)
M_SPARK, _ = emat("Spark", (0.75, 0.85, 1.0), 60.0)
M_FLAME, _ = emat("Flame", (0.25, 0.45, 1.0), 14.0)
M_GAS, _ = emat("GasBead", CYAN, 4.0)
M_AIR, _ = emat("AirBead", (1.0, 1.0, 1.0), 3.0)
M_GHOST, _ = emat("GasGhost", (1.0, 0.35, 0.30), 3.0)
M_CUR, _ = emat("Current", GOLD, 5.0)
M_HVB, _ = emat("HVBead", (0.7, 0.85, 1.0), 6.0)
M_GBAR, B_GBAR = mat("GlowBar", (0.32, 0.32, 0.33), 0.6, emit_rgb=(0.6, 0.05, 0.02))
M_GBR, B_GBR = mat("GlowBarR", (0.32, 0.32, 0.33), 0.6, emit_rgb=(1.0, 0.45, 0.1))
M_STRIP, B_STRIP = mat("Bimetal", (0.80, 0.62, 0.32), 0.3, 1.0, emit_rgb=(1.0, 0.4, 0.1))
M_WATER, B_WATER = glass("Water", (0.9, 0.95, 1.0), 0.02, 1.33)
B_WATER.inputs["Emission Color"].default_value = (0.55, 0.85, 1.0, 1); B_WATER.inputs["Emission Strength"].default_value = 0.8
M_LOOP, B_LOOP = emat("LoopLine", GOLD, 0.0)
M_CRUMB = mat("Crumb", (0.55, 0.42, 0.25), 0.8)[0]
M_TILE = pbr("interior_tiles", 2.0, 0.15, "Backsplash")
M_GRAN = pbr("granite_tile", 1.0, 0.1, "Counter")
M_FLOOR = pbr("wood_floor_worn", 1.0, 0.25, "Floor")
M_WALL = pbr("painted_plaster_wall", 1.0, 0.2, "Wall")
M_WOOD = pbr("fine_grained_wood", 1.0, 0.2, "Cabinet")
c = cue

# =====================================================================================================
# (R) the range at real size in a kitchen
# =====================================================================================================
box("RFloorK", -320, 320, -320, 60, -2, 0, M_FLOOR)
box("RWallK", -320, 320, 34, 36, 0, 270, M_WALL)
box("RSplash", -110, 110, 33.4, 34, 92, 150, M_TILE)
CNT_L = box("CounterL", -110, -38.6, -33, 33.4, 88, 92, M_GRAN, bevel=0.3)
CNT_R = box("CounterR", 38.6, 110, -33, 33.4, 88, 92, M_GRAN, bevel=0.3)
for nm, x0, x1 in (("CabL", -108, -39.5), ("CabR", 39.5, 108)):
    box(nm, x0, x1, -30, 33, 10, 88, M_WOOD, bevel=0.4); box(nm + "Toe", x0, x1, -24, 33, 0, 10, M_ENAMEL)
    box(nm + "Up", x0, x1, 0, 33, 150, 225, M_WOOD, bevel=0.4)
    for k in range(2):
        xm = x0 + (x1 - x0) * (k + 0.5) / 2
        cyl(nm + f"Knob{k}", 0.6, 2.4, (xm + (8 if k == 0 else -8), -31.5, 80), M_STEEL, seg=12, axis="Y")
        box(nm + f"Seam{k}", xm - 0.2 + (x1 - x0) / 4, xm + 0.2 + (x1 - x0) / 4, -30.3, -30, 12, 86, M_ENAMEL) if k == 0 else None
# range body
box("RSideL", -38, -37.2, -31, 29, 0, 89, M_STEEL); box("RSideR", 37.2, 38, -31, 29, 0, 89, M_STEEL)
box("RBack", -38, 38, 29, 30, 0, 89, M_STEEL); box("RGuard", -38, 38, 28, 31, 89, 101, M_STEEL, bevel=0.3)
box("RDrawer", -37, 37, -32.5, -31, 2, 12, M_ENAMEL, bevel=0.3)
box("RPanel", -38, 38, -33, -31, 78.5, 89, M_STEEL, bevel=0.3)
DOOR = empty("RDoorRoot", (0, 0, 0))
box("RDoor", -37, 37, -34, -31.5, 13.5, 77, M_ENAMEL, DOOR, bevel=0.4)
box("RWindow", -26, 26, -34.3, -33.9, 32, 66, M_DGLASS, DOOR)
cyl("RHandle", 1.1, 66, (0, -38.5, 72), M_STEEL, DOOR, seg=16, axis="X")
for xx in (-30, 30): box(f"RHandlePost{xx}", xx - 0.8, xx + 0.8, -38.5, -34, 71, 73, M_STEEL, DOOR)
W_OVEN = [(c("oven") - 0.25, c("without") - 0.25), (c("the6") - 0.25, c("cold") - 0.25)]
windows(DOOR, [(0, W_OVEN[0][0]), (W_OVEN[0][1], W_OVEN[1][0]), (W_OVEN[1][1], DUR)])
# oven cavity (floor cut: back half only, so the bake burner + glow bar under it show)
box("ROvenBack", -33, 33, 24, 25, 14, 78, M_OVEN); box("ROvenL", -33.5, -32.5, -31, 25, 14, 78, M_OVEN); box("ROvenR", 32.5, 33.5, -31, 25, 14, 78, M_OVEN)
box("ROvenTop", -33, 33, -31, 25, 77, 78, M_OVEN); box("ROvenFloor", -33, 33, 2, 25, 14, 15, M_OVEN)
box("ROvenUnder", -37, 37, -30, 29, 3, 4, M_STEEL)
for zz in (38, 52):
    for k in range(9): cyl(f"RRack{zz}_{k}", 0.25, 56, (-28 + 7 * k, -3, zz), M_STEEL, seg=8, axis="Y")
    cyl(f"RRackF{zz}", 0.3, 64, (0, -31, zz), M_STEEL, seg=8, axis="X"); cyl(f"RRackB{zz}", 0.3, 64, (0, 25, zz), M_STEEL, seg=8, axis="X")
cyl("RBake", 1.6, 44, (0, -1, 9.5), M_STEEL, seg=16, axis="Y")
box("RGlowBar", 3.5, 11, -7, -6.2, 9.0, 12.0, M_GBR, bevel=0.15)
box("RGlowBracket", 11, 13, -7.5, -5.7, 8.5, 12.5, M_CER)
box("RValve", -22, -12, 17, 25, 5, 12, M_BRASS, bevel=0.3)
curve_obj("RValvePipe", [(-17, 25, 8.5), (-17, 27.5, 8.5), (-17, 27.5, 82), (-17, -20, 82), (-17, -26, 84)], 0.7, M_BRASS)
curve_obj("RValveOut", [(-12, 21, 8.5), (-2, 21, 9.5), (0, 21, 9.5)], 0.8, M_BRASS)
LOOPR = curve_obj("RLoop", [(11, -7, 10.5), (16, -7, 6), (16, 21, 6), (-12, 21, 6), (-14, 17, 6), (-14, 10, 6), (2, -7, 6), (3.5, -7, 10.5)], 0.32, M_LOOP)
glow(B_LOOP, [(0, 0.0), (c("loop") - 0.1, 0.0), (c("loop") + 0.2, 6.0), (c("cold") - 0.3, 6.0), (c("cold"), 0.0), (DUR, 0.0)])
glow(B_GBR, [(0, 0.0), (c("something") - 0.1, 0.0), (c("glowing") + 0.3, 9.0), (c("without") - 0.2, 9.0), (c("without"), 0.0),
             (c("glow") - 0.1, 0.0), (c("glow") + 0.4, 6.0), (c("cold") - 0.2, 6.0), (c("cold"), 0.0), (DUR, 0.0)])
# under the cooktop: manifold, 4 valves + ignition switches, spark module, wires, HV leads
KX = [-27, -9, 9, 27]
BXY = [(-18, -12), (-18, 13), (18, 13), (18, -12)]      # FL, BL, BR, FR (knob order left -> right)
cyl("RManifold", 1.1, 68, (0, -26.5, 85), M_STEEL, seg=16, axis="X")
M_MODR, B_MODR = mat("ModuleR", (0.04, 0.04, 0.045), 0.5, emit_rgb=GOLD)
MOD = box("RModule", -6, 6, 16, 26, 79.5, 87.5, M_MODR, bevel=0.4)
glow(B_MODR, [(0, 0.0), (c("module") - 0.1, 0.0), (c("module") + 0.15, 1.5), (c("cooktop") + 0.6, 1.5), (c("it4"), 0.0), (c("one") - 0.1, 0.0), (c("one") + 0.15, 1.5), (c("so") + 0.3, 1.5), (c("so") + 0.6, 0.0), (DUR, 0.0)])
for k, (kx, (bx, by)) in enumerate(zip(KX, BXY)):
    box(f"RValveK{k}", kx - 2, kx + 2, -29, -24.5, 83, 87, M_BRASS, bevel=0.2)
    box(f"RSwitch{k}", kx - 1.6, kx + 1.6, -31, -29, 83.6, 86.4, M_SWITCH, bevel=0.15)
    KNP = empty(f"RKnobPivot{k}", (kx, -34.6, 84))
    cyl(f"RKnob{k}", 2.7, 3.2, (0, 0, 0), M_ENAMEL, KNP, seg=24, axis="Y")
    box(f"RKnobMark{k}", -0.25, 0.25, -1.7, -1.5, 0.5, 2.4, M_SWITCH, KNP)
    curve_obj(f"RTube{k}", [(kx, -24.5, 85), (kx, -20, 84.5), (bx, by - 6, 84.5), (bx, by, 86), (bx, by, 90.5)], 0.45, M_STEEL)
    curve_obj(f"RWire{k}", [(kx + 1.6, -30, 85), (kx + 3, -28, 81.2), (kx * 0.3, 10, 81.2), (0, 16, 82)], 0.18, M_WIREW)
    ex, ey = bx + 5.2, by - 1.5
    curve_obj(f"RHV{k}", [(math.copysign(3, bx) if bx else 0, 16, 86), (ex * 0.7, ey * 0.6 + 6, 87), (ex, ey, 87.5), (ex, ey, 90.5)], 0.28, M_HV)
RKN0 = bpy.data.objects["RKnobPivot0"]; RKN0.rotation_mode = "XYZ"
bake(RKN0, "rotation_euler", 1, [math.radians(-80) * ease((t - 0.05) / 0.35) for t in TS])
PLATE = box("RCooktop", -38, 38, -32, 28, 89, 90.5, M_ENAMEL, bevel=0.3)
PLATE_B = box("RCooktopBack", -38, 38, -32, 28, 89, 90.5, M_ENAMEL, bevel=0.3)
T_REV = c("under") - 0.25
bake_loc(PLATE, PW([(0, (0, 0, 0)), (T_REV, (0, 0, 0)), (T_REV + 0.5, (0, 8, 25)), (T_REV + 1.0, (0, 30, 140)), (DUR, (0, 30, 140))]))
windows(PLATE, [(0, T_REV + 1.0)])
W_CTA = c("did") - 0.3
windows(PLATE_B, [(W_CTA, DUR)])
# burners, caps, electrodes
for k, (bx, by) in enumerate(BXY):
    lathe(f"RBase{k}", [(1.0, 90.5), (4.6, 90.5), (4.6, 92.6), (3.6, 92.6), (3.6, 91.4), (1.0, 91.4)], M_ALUB, seg=40).location = (bx, by, 0)
    lathe(f"RCap{k}", [(0.01, 93.0), (4.3, 93.0), (4.3, 93.6), (3.6, 94.1), (0.01, 94.25)], M_ENAMEL, seg=40).location = (bx, by, 0)
    for j in range(16):
        a = 2 * math.pi * j / 16
        box(f"RTooth{k}_{j}", -0.35, 0.35, -0.35, 0.35, 92.6, 93.0, M_ALUB).location = (bx + 4.0 * math.cos(a), by + 4.0 * math.sin(a), 0)
    ex, ey = bx + 5.2, by - 1.5
    cyl(f"RElec{k}", 0.45, 2.8, (ex, ey, 91.9), M_CER, seg=12)
    curve_obj(f"RTip{k}", [(ex, ey, 93.3), (ex, ey, 93.9), (ex - 0.45, ey + 0.2, 93.95)], 0.09, M_TIP)
# grates (one mesh each), rigid: they slide off and fall onto the counters at the reveal
def grate(name, x0, x1):
    bm = bmesh.new()
    for y in (-31, 27): add_box(bm, x0, x1, y - 0.6, y + 0.6, 95, 96.2)
    for x in (x0, x1): add_box(bm, x - 0.6, x + 0.6, -31, 27, 95, 96.2)
    xm = (x0 + x1) / 2
    add_box(bm, xm - 0.6, xm + 0.6, -31, 27, 95, 96.2)
    for y in (-12, 13):
        add_box(bm, x0, x1, y - 0.5, y + 0.5, 95.2, 96.2)
    for x in (x0, x1):
        for y in (-31, 27): add_box(bm, x - 0.6, x + 0.6, y - 0.6, y + 0.6, 90.5, 95)
    return mesh_obj(name, bm, M_IRON)
GL = grate("GrateL", -37, -1); GR = grate("GrateR", 1, 37)
GLB = grate("GrateLBack", -37, -1); GRB = grate("GrateRBack", 1, 37)
for g in (GLB, GRB): windows(g, [(W_CTA, DUR)])
for g, sx in ((GL, -1), (GR, 1)):
    set_origin(g)
    p0 = g.location.copy()
    key(g, "location", 1, p0); key(g, "location", F(T_REV), p0); key(g, "location", F(T_REV + 0.4), p0 + Vector((sx * 52, 2, 9)))
fx.rigid([GL, GR], passive=[CNT_L, CNT_R, bpy.data.objects["RFloorK"]], mass=8.0, friction=0.6, bounce=0.15)
for g in (GL, GR):
    try:
        g.rigid_body.kinematic = True; g.keyframe_insert("rigid_body.kinematic", frame=1)
        g.keyframe_insert("rigid_body.kinematic", frame=F(T_REV + 0.4))
        g.rigid_body.kinematic = False; g.keyframe_insert("rigid_body.kinematic", frame=F(T_REV + 0.43)); linearize(g)
    except Exception as e: print("[fx] grate kinematic key skipped", e)
for g in (GL, GR): windows(g, [(0, W_CTA)])
# sparks + flames on the range
def rtip(k):
    bx, by = BXY[k]; return (bx + 5.2 - 0.5, by - 1.3, 93.95)
def rcap(k):
    bx, by = BXY[k]; return (bx + 4.25, by - 1.0, 93.45)
SP_R0 = every(c("click"), c("spark") + 0.05, 0.3)
SP_RALL = every(c("feeds") - 0.05, c("one2") + 0.1, 0.32)
for k in range(4):
    ts = list(SP_RALL) + (SP_R0 if k == 0 else [])
    bolt(f"RBolt{k}", rtip(k), rcap(k), M_SPARK, ts, n=6, jit=0.22, r=0.06, seed=k)
    fl = sphere(f"RFlash{k}", 0.75, M_SPARK, tuple((Vector(rtip(k)) + Vector(rcap(k))) / 2), sub=2)
    windows(fl, [(t, t + 0.07) for t in sorted(ts)])
FL_R0 = flame_ring("RFlame0", (BXY[0][0], BXY[0][1], 93.5), 4.3, 18, 0.55, 2.3, 30, M_FLAME, [(c("spark") + 0.05, c("and") + 0.3), (W_CTA, DUR)], [c("spark") + 0.12, W_CTA])
FL_R1 = flame_ring("RFlame1", (BXY[1][0], BXY[1][1], 93.5), 4.3, 18, 0.55, 2.3, 30, M_FLAME, [(c("one2") - 0.05, c("and5"))], [c("one2") + 0.05])
# gas to burner 1 only (weird part) and the unlit gas pouring out of FR (stake)
gp = [(KX[1], -24.5, 85), (KX[1], -20, 84.5), (BXY[1][0], BXY[1][1] - 6, 84.5), (BXY[1][0], BXY[1][1], 86), (BXY[1][0], BXY[1][1], 92.5)]
beads("RGas1_", gp, 10, 0.32, M_GAS, [(c("gas5") - 0.1, c("and5"))], 40.0)
rnd = random.Random(31); GH = []
for k in range(80):
    a = rnd.uniform(0, 2 * math.pi); sp = rnd.uniform(5, 13); ph = rnd.uniform(0, 1.0); up = rnd.uniform(1.5, 6)
    o = sphere(f"RGhost{k}", rnd.uniform(0.6, 1.3), M_GHOST, sub=1); t0 = c("gas3") - 0.6 + ph
    windows(o, [(t0, c("turn") - 0.1)])
    bx, by = BXY[3]
    bake_loc(o, lambda t, a=a, sp=sp, t0=t0, up=up, bx=bx, by=by: (lambda d: Vector((bx + math.cos(a) * (4.4 + sp * d), by + math.sin(a) * (4.4 + sp * d), 93.2 + up * d)))(max(0.0, t - t0)))
# crumbs on the right counter (scatter)
CRUMB = sphere("Crumb", 0.12, M_CRUMB, (0, 0, -500), sub=1)
fx.scatter(CNT_R, CRUMB, density=0.004, scale_min=0.5, scale_max=1.8, seed=7)

# =====================================================================================================
# (S) knob stem + cam + ignition switch, and the spark module cut open (x = 1000)
# =====================================================================================================
SX = 1000.0
box("SBack", SX - 300, SX + 500, 160, 164, -150, 250, M_BACK); box("SFloor", SX - 300, SX + 500, -300, 160, -42, -40, M_BACK)
STEM = empty("SStemRoot", (SX, 0, 0))
cyl("SStem", 1.6, 110, (0, -6, 0), M_STEEL, STEM, seg=16, axis="Y")
cyl("SKnob", 12, 9, (0, -64, 0), M_ENAMEL, STEM, seg=40, axis="Y")
box("SKnobMark", -1, 1, -69.2, -68.6, 3, 11, M_SWITCH, STEM)
box("SCam", 0, 5.4, -32.5, -27.5, -2.4, 2.4, M_BRASS, STEM, bevel=0.3)
STEM.rotation_mode = "XYZ"
TURN = PW([(0, 0.0), (c("turn") - 0.05, 0.0), (c("light2") + 0.1, -1.0), (DUR, -1.0)])
bake(STEM, "rotation_euler", 1, [math.radians(70) * TURN(t) for t in TS])
box("SValve", SX - 14, SX + 14, 22, 52, -14, 14, M_BRASS, bevel=0.8)
box("SSwHouse", SX - 10, SX + 10, -36, -24, -12, -4, M_SWITCH, bevel=0.5)
box("SSwHouseB", SX - 10, SX + 10, -24, -23, -12, 16, M_SWITCH, bevel=0.3)
box("SLeafFixed", SX + 2, SX + 9, -33, -27, 11.4, 12.2, M_COPPER)
box("SLeafPost", SX + 7.5, SX + 9.5, -33, -27, -4, 12.2, M_SWITCH)
LEAF = box("SLeafMove", SX - 6, SX + 9, -33, -27, 5.8, 6.6, M_COPPER); set_origin(LEAF)
L0 = LEAF.location.copy()
bake_loc(LEAF, PW([(0, L0), (c("closes") - 0.35, L0), (c("closes") + 0.05, L0 + Vector((0, 0, 4.8))), (DUR, L0 + Vector((0, 0, 4.8)))]))
WIN_PTS = [(SX + 9, -30, 12), (SX + 20, -30, 22), (SX + 60, -10, 22), (SX + 100, 10, 14), (SX + 108, 18, 6)]
curve_obj("SWireIn", WIN_PTS, 0.6, M_WIREW)
beads("SCurIn", WIN_PTS, 8, 0.9, M_CUR, [(c("closes") + 0.05, c("each"))], 45.0)
MX0 = SX + 108
box("SCaseBack", MX0, MX0 + 100, 38, 41, -22, 32, M_PLAST); box("SCaseBot", MX0, MX0 + 100, 0, 41, -24, -21, M_PLAST)
box("SCaseL", MX0 - 3, MX0, 0, 41, -24, 32, M_PLAST); box("SCaseR", MX0 + 100, MX0 + 103, 0, 41, -24, 32, M_PLAST)
box("SCaseTop", MX0, MX0 + 100, 0, 41, 32, 35, M_PLAST)
box("SPcb", MX0 + 4, MX0 + 96, 33, 35, -18, 28, M_PCB)
CAPM = cyl("SCap", 8, 16, (MX0 + 22, 24, 4), M_CAPM, seg=32, axis="Y")
cyl("SCapTop", 7.6, 0.8, (MX0 + 22, 15.6, 4), M_STEEL, seg=32, axis="Y")
for k in range(3): box(f"SComp{k}", MX0 + 40 + 9 * k, MX0 + 46 + 9 * k, 27, 33, -14, -6, M_PLAST)
box("SCoreL", MX0 + 58, MX0 + 64, 22, 33, -12, 22, M_FERR); box("SCoreR", MX0 + 82, MX0 + 88, 22, 33, -12, 22, M_FERR)
box("SCoreT", MX0 + 58, MX0 + 88, 22, 33, 16, 22, M_FERR); box("SCoreB", MX0 + 58, MX0 + 88, 22, 33, -12, -6, M_FERR)
cyl("SCoilP", 7.5, 18, (MX0 + 73, 27.5, 5), M_COPPER, seg=32)
box("SCoreM", MX0 + 70, MX0 + 76, 22, 33, -6, 16, M_FERR)
PULSES = [c("pulses")] + every(c("pulses") + 0.36, c("each") - 0.1, 0.36)
ck = [(0, 0.0), (c("charges") - 0.1, 0.0)]
lastp = c("charges")
for p in PULSES:
    ck += [(p - 0.03, 5.0), (p + 0.03, 0.2)]
ck += [(c("each"), 0.0), (DUR, 0.0)]
glow(B_CAPM, ck)
fk = [(0, 0.0)]
for p in PULSES: fk += [(p - 0.02, 0.0), (p + 0.02, 12.0), (p + 0.12, 0.0)]
glow(B_FERR, fk + [(DUR, 0.0)])
for j in range(4):
    pts = [(MX0 + 73, 27.5, 15), (MX0 + 66 + 5 * j, 20, 40), (MX0 + 50 + 12 * j, 0, 90), (MX0 + 30 + 20 * j, -20, 160)]
    curve_obj(f"SHV{j}", pts, 1.1, M_HV)
    for i, p in enumerate(PULSES):
        beads(f"SHVB{j}_{i}", pts, 2, 1.3, M_HVB, [(p, p + 0.34)], 420.0, once=True)

# =====================================================================================================
# (M) one burner at ~6x scale, cut in half (y >= 0 kept): orifice, throat, base, ports, cap, electrode, spark, gas + air, flame, water drops
# =====================================================================================================
MXX = 2000.0
box("MBack", MXX - 500, MXX + 500, 200, 204, -200, 300, M_BACK); box("MFloor", MXX - 500, MXX + 500, -300, 200, -102, -100, M_BACK)
MR = empty("MRoot", (MXX, 0, 0))
lathe("MThroat", [(7.0, -62), (8.6, -62), (8.6, 0), (7.0, 0)], M_ALUB, 0, math.pi, 40, MR)
lathe("MBase", [(7.0, 0), (29, 0), (29, 12), (26, 12), (26, 2.4), (8.6, 2.4), (8.6, 0.5), (7.0, 0.5)], M_ALUB, 0, math.pi, 48, MR)
lathe("MCap", [(0.01, 14.6), (28.6, 14.6), (28.6, 17.2), (24, 19.6), (0.01, 20.4)], M_ENAMEL, 0, math.pi, 48, MR)
for j in range(9):
    a = math.pi * (j + 0.5) / 9
    o = box(f"MTooth{j}", -1.4, 1.4, -1.4, 1.4, 12, 14.6, M_ALUB, MR); o.location = (27.5 * math.cos(a), 27.5 * math.sin(a), 0)
cyl("MOrifice", 2.6, 8, (0, 1.5, -70), M_BRASS, MR, seg=20)
curve_obj("MGasPipe", [(MXX, 1.5, -74), (MXX, 1.5, -86), (MXX - 60, 1.5, -86)], 2.2, M_BRASS)
ELX, ELY = 37.0, 4.0
cyl("MElec", 3.0, 30, (ELX, ELY, 1), M_CER, MR, seg=20)
curve_obj("MTip", [(MXX + ELX, ELY, 16), (MXX + ELX, ELY, 19.5), (MXX + ELX - 1.6, ELY, 20.2)], 0.55, M_TIP)
HVM = [(MXX + ELX, ELY, -14), (MXX + ELX + 4, ELY, -40), (MXX + ELX + 30, ELY, -96)]
curve_obj("MHV", HVM, 1.6, M_HV)
TIPP, CAPP = (MXX + ELX - 1.6, ELY, 20.2), (MXX + 28.8, ELY - 0.5, 16.4)
SP_M = sorted(set(every(c("jumps"), c("lights") + 0.02, 0.33) + [c("click2"), c("click3"), c("click4")]))
SP_WET = [c("burner4"), c("burner4") + 0.22, c("stays") + 0.25, c("wet") + 0.1, c("after"), c("cleaning"), c("cleaning") + 0.12,
          c("it6"), c("keep"), c("clicking"), c("clicking") + 0.25, c("on3"), c("off"), c("off") + 0.35]
bolt("MBolt", TIPP, CAPP, M_SPARK, SP_M + SP_WET, n=8, jit=0.2, r=0.28, seed=3)
HVTRAIN = [(MXX + ELX + 30, ELY, -96), (MXX + ELX + 4, ELY, -40), (MXX + ELX, ELY, -14), (MXX + ELX, ELY, 16), TIPP]
beads("MHVB", HVTRAIN, 6, 1.0, M_HVB, [(c("each") - 0.1, c("meanwhile"))], 160.0)
SPK = sphere("MSparkEmit", 1.0, M_TIP, ((TIPP[0] + CAPP[0]) / 2, ELY - 1, (TIPP[2] + CAPP[2]) / 2), sub=1)
fx.particles(SPK, "sparks", F(c("jumps")), F(c("meanwhile")), count=160)
for side in (1, -1):
    gpts = [(MXX, 1.5, -64), (MXX, 1.5, -6), (MXX + side * 10, 1.5, 6), (MXX + side * 24, 1.5, 9), (MXX + side * 29.5, 1.5, 13.2), (MXX + side * 38, 1.5, 17)]
    beads(f"MGas{side}_", gpts, 10, 1.3, M_GAS, [(c("gas4") - 0.1, c("heres"))], 70.0)
    apts = [(MXX - side * 34, 1.5, -66), (MXX - side * 12, 1.5, -58), (MXX, 1.5, -48), (MXX, 1.5, -6), (MXX + side * 10, 1.5, 6), (MXX + side * 24, 1.5, 9), (MXX + side * 29.5, 1.5, 13.2), (MXX + side * 38, 1.5, 17)]
    beads(f"MAir{side}_", apts, 10, 1.1, M_AIR, [(c("air") - 0.1, c("heres"))], 70.0)
FL_M = flame_ring("MFlame", (MXX, 0, 13.4), 29.5, 28, 3.0, 13, 32, M_FLAME, [(c("lights") - 0.02, c("heres") + 0.2)], [c("lights")])
rnd = random.Random(44)
for k in range(9):
    zz = rnd.uniform(-8, 15); ang = rnd.uniform(-1.2, 0.2)
    o = sphere(f"MDrop{k}", rnd.uniform(0.9, 1.7), M_WATER, (MXX + ELX + 3.1 * math.cos(ang), ELY - 3.1 * abs(math.sin(ang)) - 0.4, zz), sub=2)
    o.scale = (1, 1, 1.25); windows(o, [(c("and5") - 0.1, c("the6"))])
ring_burst("MWetRing", (MXX + 32, -2, 18), [c("clicking")], R0=3, R1=22, dur=0.5, m_=M_REDRING, axis="Y")

# =====================================================================================================
# (O) oven bake burner + glow bar + safety valve cut open, one current loop (x = 3000)
# =====================================================================================================
OX = 3000.0
box("OBack", OX - 500, OX + 500, 160, 164, -200, 300, M_BACK); box("OFloor", OX - 500, OX + 500, -300, 160, -52, -50, M_BACK)
cyl("OTube", 3.5, 140, (OX, 0, 0), M_STEEL, seg=24, axis="X")
box("OTubeCap", OX + 69, OX + 72, -3.6, 3.6, -3.6, 3.6, M_STEEL)
box("OBar", OX + 10, OX + 34, -9.6, -8.4, -1.5, 5.5, M_GBAR, bevel=0.25)
box("OBarBase", OX + 34, OX + 41, -11, -7, -3, 7, M_CER, bevel=0.4)
box("OBarBracket", OX + 8, OX + 42, -7.2, -6.4, -4, -2.6, M_STEEL)
# safety valve (front half open): walls + seat + poppet + bimetal strip with heater coil
VX0, VX1 = OX - 120, OX - 80
M_BRASSD = mat("BrassDark", (0.35, 0.26, 0.13), 0.45, 1.0)[0]
box("OVBack", VX0, VX1, 4, 12, -14, 16, M_BRASSD, bevel=0.4); box("OVTop", VX0, VX1, -12, 12, 14, 16, M_BRASS)
box("OVBot", VX0, VX1, -12, 12, -16, -14, M_BRASS); box("OVL", VX0 - 2, VX0, -12, 12, -16, 16, M_BRASS); box("OVR", VX1, VX1 + 2, -12, 12, -16, 16, M_BRASS)
box("OVSeat", VX0 + 22, VX1, -8, 4, -6, -3, M_BRASS)
cyl("OVIn", 2.8, 60, (VX0 - 30, 0, -9), M_BRASS, seg=20, axis="X")
cyl("OVOut", 2.8, 42, (VX1 + 20, 0, 0), M_BRASS, seg=20, axis="X")
STRIP = box("OStrip", VX0 + 4, VX0 + 34, -3, 3, 5, 6.4, M_STRIP); set_origin(STRIP, (VX0 + 4, 0, 5.7))
POP = cyl("OPoppet", 4.0, 5, (VX0 + 30, 0, -0.6), M_BRASS, seg=24); parent_keep(POP, STRIP)
PST = cyl("OPopStem", 1.0, 3.4, (VX0 + 30, 0, 3.5), M_BRASS, seg=12); parent_keep(PST, STRIP)
for j in range(6):
    o = torus(f"OCoil{j}", 1.6, 0.22, M_COPPER); o.location = (VX0 + 8 + 3.6 * j, 0, 5.7); o.rotation_euler = (0, math.radians(90), 0); parent_keep(o, STRIP)
STRIP.rotation_mode = "XYZ"
BEND = PW([(0, 0.0), (c("bend") - 0.05, 0.0), (c("open") + 0.05, -1.0), (c("thats") - 0.05, -1.0), (c("thats"), 0.0), (c("weak"), 0.0), (c("never") - 0.2, -0.38), (DUR, -0.38)])
bake(STRIP, "rotation_euler", 1, [math.radians(16) * BEND(t) for t in TS])
glow(B_STRIP, [(0, 0.0), (c("warms") - 0.1, 0.0), (c("warms") + 0.6, 2.5), (c("thats") - 0.05, 2.5), (c("thats"), 0.4), (c("never"), 0.8), (DUR, 0.8)])
# glow bar: grey -> dull red -> orange -> yellow-white; weak replay stays dull red
GLK = [(0, 0.0), (c("heats") - 0.1, 0.0), (c("climbs"), 1.0), (c("strip") + 0.3, 3.5), (c("eighteen"), 7.0), (c("fahrenheit") + 0.3, 10.0), (c("thats") - 0.05, 10.0),
       (c("thats"), 0.0), (c("weak"), 0.6), (c("glow2"), 1.6), (c("never"), 1.8), (DUR, 1.8)]
glow(B_GBAR, GLK)
ecolor_keys(B_GBAR, [(0, (0.6, 0.05, 0.02)), (c("climbs"), (0.7, 0.08, 0.02)), (c("strip") + 0.3, (1.0, 0.28, 0.05)), (c("fahrenheit") + 0.3, (1.0, 0.62, 0.22)),
                     (c("thats") - 0.05, (1.0, 0.62, 0.22)), (c("thats"), (0.6, 0.05, 0.02)), (DUR, (0.65, 0.07, 0.02))])
# current loop (gold beads): few + slow when cold, more + faster as it heats, weak replay slow
LOOP = [(OX + 34, -10, 2), (OX + 50, -10, 2), (OX + 50, -10, -40), (VX0 - 14, -10, -40), (VX0 - 14, -10, 24), (VX0 + 6, -10, 24), (VX0 + 6, -2, 9),
        (VX0 + 30, -2, 9), (VX0 + 30, -10, 24), (OX + 2, -10, 24), (OX + 2, -10, 2), (OX + 10, -10, 2), (OX + 34, -10, 2)]
curve_obj("OLoop", LOOP[:-1], 0.7, M_WIREW)
LP = [Vector(p) for p in LOOP]; LL = sum((LP[i + 1] - LP[i]).length for i in range(len(LP) - 1))
SPD = PW([(0, 20.0), (c("cold"), 20.0), (c("heats"), 20.0), (c("climbs") + 0.5, 140.0), (c("thats") - 0.05, 160.0), (c("thats"), 30.0), (DUR, 30.0)])
POS = [0.0]
for t in TS[1:]: POS.append(POS[-1] + SPD(t) / FPS)
W_O = (c("cold") - 0.4, W_CTA)
NB = 24
for k in range(NB):
    o = sphere(f"OCur{k}", 1.2, M_CUR, sub=1)
    if k < 6: wins = [W_O]
    elif k < 10: wins = [(c("climbs"), W_CTA)]
    else: wins = [(c("climbs"), c("thats"))]
    windows(o, wins)
    vals = [path_pt(LP, ((POS[i] / LL) + k / NB) % 1.0) for i in range(len(TS))]
    for ax in range(3): bake(o, "location", ax, [v[ax] for v in vals])
# gas: waiting at the inlet (cold), rushing to the tube when the valve opens; flames along the tube
for k in range(6):
    o = sphere(f"OGasWait{k}", 1.4, M_GAS, (VX0 - 50 + 7 * k, 0, -9), sub=1); windows(o, [(c("cold") - 0.4, W_CTA)])
GPO = [(VX0 - 55, 0, -9), (VX0 + 26, 0, -9), (VX0 + 30, 0, -4), (VX0 + 32, 0, 0), (VX1 + 2, 0, 0), (OX - 70, 0, 0), (OX + 66, 0, 0)]
beads("OGasRun", GPO, 18, 1.3, M_GAS, [(c("open"), c("thats"))], 120.0)
FL_O = []
for k in range(15):
    x = OX - 60 + 9 * k
    FL_O.append(flame_jet(f"OFl{k}", (x, -3.2, 0.8), (0, -1, 0.7), 1.5, 7.5, M_FLAME, [(c("in3") - 0.05 + 0.03 * k, c("thats"))], c("in3") + 0.03 * k))
ring_burst("ONever", (VX0 + 20, -16, 2), [c("never")], R0=5, R1=45, dur=0.55, m_=M_REDRING, axis="Y")
# R oven: flames along the bake burner once the glow bar is hot (beat 2)
for k in range(10):
    y = -19 + 4.2 * k
    for sx in (-1, 1):
        flame_jet(f"RBakeFl{k}_{sx}", (sx * 1.5, y, 10.0), (sx, 0, 0.8), 0.45, 2.4, M_FLAME, [(c("hot") - 0.05 + 0.02 * k, c("without") - 0.25)], c("hot") + 0.02 * k)

# =====================================================================================================
# world + lights
# =====================================================================================================
fx.hdri("interior", strength=0.5, show_background=False)
area("RKey", (-120, -220, 230), 160, 2.2e5, (1.0, 0.93, 0.84), (0, 0, 80))
area("RFill", (160, -200, 120), 140, 7.0e4, (0.75, 0.85, 1.0), (0, 0, 60))
area("RTop", (0, -10, 240), 120, 9.0e4, (1.0, 0.96, 0.9), (0, 0, 90))
area("ROvenL", (0, -70, 30), 40, 6.0e3, (1.0, 0.9, 0.8), (0, 0, 10))
area("SKey", (SX - 120, -260, 160), 220, 1.6e5, (1.0, 0.92, 0.82), (SX + 60, 0, 0))
area("SRim", (SX + 300, 120, 160), 220, 8.0e4, (0.70, 0.82, 1.0), (SX + 150, 0, 0))
area("MKey", (MXX - 160, -260, 120), 220, 1.6e5, (1.0, 0.92, 0.82), (MXX, 0, 0))
area("MRim", (MXX + 220, 160, 140), 200, 8.0e4, (0.70, 0.82, 1.0), (MXX, 0, 0))
area("OKey", (OX - 160, -280, 140), 260, 1.8e5, (1.0, 0.92, 0.82), (OX - 40, 0, 0))
area("ORim", (OX + 200, 160, 140), 240, 8.0e4, (0.70, 0.82, 1.0), (OX - 40, 0, 0))
PT_O = point("OBarLight", (OX + 22, -16, 3), 0, (1.0, 0.5, 0.15), 3)[1]
for t_, v in GLK: PT_O.energy = v * 400; PT_O.keyframe_insert("energy", frame=F(t_))
PT_R = point("RBarLight", (7, -9, 11), 0, (1.0, 0.5, 0.15), 1)[1]
for t_, v in [(0, 0), (c("something") - 0.1, 0), (c("glowing") + 0.3, 900), (c("without") - 0.2, 900), (c("without"), 0), (c("glow") - 0.1, 0), (c("glow") + 0.4, 600), (c("cold") - 0.2, 600), (c("cold"), 0), (DUR, 0)]:
    PT_R.energy = v; PT_R.keyframe_insert("energy", frame=F(t_))
fx.glare(threshold=1.0, strength=0.4, size=7)

# =====================================================================================================
# camera (shots: (t, loc, target, lens[, "cut"]))
# =====================================================================================================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
TGT = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(TGT)
tc_ = cam.constraints.new("TRACK_TO"); tc_.target = TGT; tc_.track_axis = "TRACK_NEGATIVE_Z"; tc_.up_axis = "UP_Y"
cam_d.clip_start = 0.5; cam_d.clip_end = 80000
SHOTS = [
    (0.0, (-75, -190, 150), (-14, -6, 90), 32),                                               # hook: walk-in to the range in the kitchen
    (c("spark") - 0.2, (-34, -62, 112), (-17, -13, 93.5), 34),                                # push to the front-left burner: spark + flame
    (c("and") - 0.2, (-30, -46, 104), (-17, -13, 93.5), 36),
    (c("and") - 0.2, (14, -88, 30), (5, -3, 10.5), 34, "cut"),                                # oven: door gone, under the floor, glow bar
    (c("without") - 0.3, (12, -70, 24), (4, -3, 10.5), 34),
    (c("without") - 0.3, (60, -95, 128), (18, -10, 95), 34, "cut"),                           # stake: FR burner pours gas, no spark
    (c("turn") - 0.3, (78, -128, 140), (18, -4, 96), 34),
    (c("turn") - 0.3, (SX - 130, -150, 60), (SX + 2, -32, 4), 40, "cut"),                    # S: knob turns, switch closes
    (c("that") - 0.3, (SX - 95, -112, 42), (SX + 2, -30, 6), 40),
    (c("that") - 0.3, (0, -125, 175), (0, 0, 88), 32, "cut"),                                 # R reveal: plate lifts, grates fall, module + wires
    (c("it4") - 0.3, (12, -100, 160), (0, 2, 86), 32),
    (c("it4") - 0.3, (MX0 + 50, -200, 40), (MX0 + 50, 20, 6), 36, "cut"),                    # S: module cut open, capacitor + transformer
    (c("each") - 0.3, (MX0 + 60, -165, 30), (MX0 + 60, 20, 8), 36),
    (c("each") - 0.3, (MXX + 48, -230, 80), (MXX + 16, 2, 6), 40, "cut"),                    # M: electrode + spark
    (c("click2") - 0.2, (MXX + 46, -175, 62), (MXX + 22, 3, 12), 40),
    (c("meanwhile") - 0.3, (MXX + 44, -150, 54), (MXX + 24, 3, 13), 40),
    (c("meanwhile") - 0.3, (MXX + 14, -185, 0), (MXX, 0, -20), 32, "cut"),                   # M wide: gas + air up the throat, flame
    (c("heres") - 0.3, (MXX + 8, -160, 14), (MXX, 0, -6), 32),
    (c("heres") - 0.3, (4, -55, 235), (0, 2, 88), 30, "cut"),                                 # R top-down: one module, all four spark
    (c("and5") - 0.3, (16, -75, 222), (0, 2, 88), 30),
    (c("and5") - 0.3, (MXX + 50, -190, 66), (MXX + 22, 3, 8), 40, "cut"),                    # M wet electrode stutters
    (c("the6") - 0.3, (MXX + 46, -160, 56), (MXX + 25, 3, 10), 40),
    (c("the6") - 0.3, (8, -92, 34), (-4, 4, 9), 32, "cut"),                                   # R oven: glow bar + valve + loop
    (c("cold") - 0.3, (2, -72, 30), (-4, 6, 9), 32),
    (c("cold") - 0.3, (OX - 40, -290, 30), (OX - 40, 0, -4), 32, "cut"),                     # O wide: cold, few slow beads
    (c("heats") - 0.2, (OX - 30, -265, 26), (OX - 30, 0, -4), 32),
    (c("heats") - 0.2, (OX + 26, -80, 14), (OX + 22, -9, 2), 36, "cut"),                     # O: bar heats
    (c("and7") - 0.2, (OX + 20, -70, 12), (OX + 22, -9, 2), 36),
    (c("and7") - 0.2, (VX0 + 20, -85, 16), (VX0 + 20, 0, 4), 38, "cut"),                     # O: strip in the valve warms
    (c("only2") - 0.2, (VX0 + 22, -72, 14), (VX0 + 20, 0, 4), 38),
    (c("only2") - 0.2, (OX - 20, -170, 22), (OX - 10, 0, 0), 32, "cut"),                     # O: bar glows white-hot ...
    (c("does") - 0.2, (VX0 + 40, -110, 16), (VX0 + 30, 0, 2), 34),                           # ... to the valve: strip bends, poppet opens
    (c("in3") - 0.2, (OX - 10, -170, 30), (OX - 10, 0, 0), 32),                              # gas runs, flames along the tube
    (c("thats") - 0.05, (OX - 38, -290, 40), (OX - 40, 0, 0), 28, "cut"),                    # weak replay: dull bar + shut valve in one frame
    (c("never") - 0.3, (OX - 42, -262, 32), (OX - 40, 0, 0), 28),
    (W_CTA, (-30, -64, 112), (-17, -13, 93.5), 36, "cut"),                                    # CTA: plate + grates back, burner lit, pull-out
    (DUR, (30, -230, 160), (0, 0, 88), 30),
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
else: fx.bake_rigid(max(1, F(T_REV) - 3), FRAMES)
print("[fx] fluid not used: gas and air read better as beads than as a Mantaflow smoke sim at this scale")

# ================= export =================
AP = {"r_burner": (BXY[0][0], BXY[0][1], 94.3), "r_elec": (BXY[0][0] + 5.2, BXY[0][1] - 1.5, 93.0), "r_module": (0, 16, 87.5), "r_switch": (KX[0], -30, 86.4),
      "r_knob": (KX[0], -36, 86.7), "r_glowbar": (7.2, -6.6, 12.0), "r_valve": (-17, 17, 12), "r_wires": (-12, -6, 81.2),
      "s_switch": (SX + 2, -30, 12.2), "s_knob": (SX, -64, 12), "s_cap": (MX0 + 22, 16, 12), "s_xfmr": (MX0 + 73, 22, 22),
      "m_elec": (MXX + ELX + 3, ELY - 3, 4), "m_tip": TIPP, "m_ports": (MXX - 29, 0, 13.5), "m_throat": (MXX - 8.6, 0, -40),
      "o_bar": (OX + 22, -9.6, 5.5), "o_valve": (VX0 + 20, -12, 16), "o_strip": (VX0 + 18, -3, 6.4), "o_tube": (OX + 45, -3.5, 3.5)}
anchors = {k: [] for k in AP}
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr)
    for k, p_ in AP.items():
        p = world_to_camera_view(scene, cam, Vector(p_))
        anchors[k].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4], "sparks_hook": SP_R0, "flame_hook": round(c("spark") + 0.12, 3), "oven_flame": round(c("hot"), 3),
          "ghost": round(c("gas3") - 0.6, 3), "knob_turn": round(c("turn"), 3), "switch_close": round(c("closes"), 3), "plate_lift": round(T_REV, 3),
          "grates_fall": round(T_REV + 0.4, 3), "pulses": PULSES, "sparks_m": SP_M, "flame_m": round(c("lights"), 3), "sparks_all": SP_RALL,
          "flame_one": round(c("one2") + 0.05, 3), "sparks_wet": SP_WET, "loop_on": round(c("loop"), 3), "bar_heat": round(c("heats"), 3),
          "bend": round(c("bend"), 3), "valve_open": round(c("open"), 3), "tube_flames": round(c("in3"), 3), "weak": round(c("thats"), 3),
          "never": round(c("never"), 3), "cta": round(W_CTA, 3)}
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
