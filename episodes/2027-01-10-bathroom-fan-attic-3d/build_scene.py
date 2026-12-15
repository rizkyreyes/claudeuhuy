# Where your bathroom fan really blows (3d-132): "Your bathroom fan might be blowing every shower straight into your attic."
# One set (1 unit = 1 cm): a house cross-section cut at y = -150 (camera looks +y): bathroom below (shower, mirror, vanity), ceiling
#   fan housing with a blower wheel at x = 40, joists + insulation, attic under a gable roof (ridge along y, rafters, plywood deck,
#   shingles). Three duct states: OK (to a roof cap with a flap), BAD (ends on the insulation), LOOSE (knocked off below the deck).
# Winter: damp air hits the cold deck -> droplets -> frost -> sun melts it -> wet wood -> mold patches. Bare duct: condensation runs
# back and drips from the grille; insulated duct swaps in. Exterior yard shots for the 10-second check (flap opens).
# Generic, no brands, no people, no numerals in 3D. Fan, duct and cap enlarged slightly for readability.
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
random.seed(132)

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
M_WALL = pbr("painted_plaster_wall", 1.0, 0.2, "PlasterWall", bright=0.95)
M_TILE = pbr("interior_tiles", 1.0, 0.25, "BathTile", bright=1.0)
M_DECK = pbr("plywood", 0.8, 0.35, "RoofDeck", bright=1.3)
M_RAFT = pbr("rough_wood", 1.0, 0.3, "Rafter", bright=1.4)
M_SHING = pbr("grey_roof_01", 0.8, 0.3, "Shingles", bright=1.0)
M_SIDING = pbr("weathered_plank_siding", 0.8, 0.3, "Siding", bright=1.1)
M_GRASS = pbr("leafy_grass", 0.6, 0.2, "Lawn", bright=1.0)
M_METAL = pbr("metal_plate", 2.0, 0.2, "FanHousing", bright=1.3)
M_DRY, _ = mat("Drywall", (0.9, 0.9, 0.88), 0.8)
M_INS, B_INS = mat("Insulation", (0.93, 0.78, 0.45), 1.0)
try:
    _nt = M_INS.node_tree; _n = _nt.nodes.new("ShaderNodeTexNoise"); _n.inputs["Scale"].default_value = 0.35; _n.inputs["Detail"].default_value = 8
    _r = _nt.nodes.new("ShaderNodeValToRGB"); _r.color_ramp.elements[0].color = (0.78, 0.6, 0.32, 1); _r.color_ramp.elements[1].color = (0.98, 0.86, 0.55, 1)
    _nt.links.new(_n.outputs["Fac"], _r.inputs["Fac"]); _nt.links.new(_r.outputs["Color"], B_INS.inputs["Base Color"])
    _bp = _nt.nodes.new("ShaderNodeBump"); _bp.inputs["Strength"].default_value = 0.6; _nt.links.new(_n.outputs["Fac"], _bp.inputs["Height"]); _nt.links.new(_bp.outputs["Normal"], B_INS.inputs["Normal"])
except Exception as e: print("[fx] insulation noise skipped", e)
M_GRILLE, _ = mat("Grille", (0.95, 0.95, 0.95), 0.4)
M_WHEEL, B_WHEEL = mat("BlowerWheel", (0.12, 0.13, 0.15), 0.45, emit_rgb=CYAN)
M_FLEX, B_FLEX = mat("FlexDuct", (0.72, 0.74, 0.76), 0.35, metallic=0.7, emit_rgb=GOLD)
M_FLEXX, B_FLEXX = mat("FlexDuctXray", (0.72, 0.85, 0.95), 0.2, metallic=0.2, emit_rgb=CYAN, alpha=0.28)
M_INSD, _ = mat("InsulatedDuct", (0.82, 0.84, 0.86), 0.18, metallic=1.0)
M_BADD, B_BADD = mat("BadDuct", (0.72, 0.74, 0.76), 0.35, metallic=0.7, emit_rgb=RED)
M_CAP, _ = mat("RoofCap", (0.08, 0.08, 0.09), 0.45, metallic=0.5)
M_FLAP, B_FLAP = mat("Flap", (0.1, 0.1, 0.11), 0.4, metallic=0.6, emit_rgb=GREEN)
M_MIRROR, _ = mat("Mirror", (0.9, 0.92, 0.95), 0.03, metallic=1.0)
M_GLASS, _ = glass("ShowerGlass", tint=(0.92, 0.97, 1.0), rough=0.04)
M_VAN = pbr("rough_wood", 1.5, 0.2, "Vanity", bright=1.2)
M_PORC, _ = mat("Porcelain", (0.95, 0.95, 0.94), 0.15)
M_CHROME, _ = mat("Chrome", (0.9, 0.9, 0.92), 0.1, metallic=1.0)
M_STEAM, _ = emat("Steam", (0.85, 0.95, 1.0), 3.0)
M_GOODAIR, _ = emat("GoodAir", GOLD, 4.0)
M_WATER, B_WATER = mat("WaterBead", (0.45, 0.75, 1.0), 0.05, emit_rgb=BLUE); B_WATER.inputs["Emission Strength"].default_value = 2.0
M_FROST, B_FROST = mat("Frost", (0.78, 0.86, 0.95), 0.6, emit_rgb=(0.8, 0.92, 1.0)); B_FROST.inputs["Emission Strength"].default_value = 0.05
M_WET, B_WET = mat("WetWood", (0.3, 0.17, 0.08), 0.25, alpha=0.0)
M_MOLD, _ = mat("Mold", (0.012, 0.016, 0.01), 0.95)
M_SNOW, _ = mat("Snow", (0.95, 0.97, 1.0), 0.7)
M_NAIL, _ = mat("Nail", (0.55, 0.55, 0.58), 0.3, metallic=1.0)
M_SKY, B_SKY = emat("SkyCard", (0.42, 0.62, 0.9), 1.4)
M_BACK, _ = mat("Backdrop", (0.012, 0.013, 0.016), 0.9)
M_GOLDR, _ = emat("GoldRing", GOLD, 6.0)
M_GREENR, _ = emat("GreenRing", GREEN, 6.0)
M_VLAMP, _ = emat("VanityLamp", (1.0, 0.85, 0.6), 8.0)
def no_shadow(o):
    try: o.visible_shadow = False
    except Exception: pass
    return o
def pipe(name, pts, r, m_): return curve_obj(name, [tuple(p) for p in pts], r, m_)

# =====================================================================================================
# house: section face at y = Y0 (camera side); bathroom z FLOOR..0, attic above; gable roof, ridge along y at x = 0
# =====================================================================================================
Y0, Y1 = -150.0, 300.0
FX_, FY_ = 40.0, -118.0          # fan + duct line close to the section cut (the insulation is notched in front of the fan)
FLOOR = -260.0
RIDGE, SLOPE, EAVE = 262.0, 0.55, 440.0
def zt(x): return RIDGE - SLOPE * abs(x)          # top of the rafters (= underside of the deck)
def slab(name, s, xa, xb, y0, y1, o0, o1, m_, parent=None):
    """Sloped slab on roof side s (+1 right, -1 left) from |x| = xa..xb, offsets o0..o1 above zt."""
    bm = bmesh.new(); v = []
    for x in (xa, xb):
        for y in (y0, y1):
            for o in (o0, o1): v.append(bm.verts.new((s * x, y, zt(x) + o)))
    idx = lambda i, j, k: v[i * 4 + j * 2 + k]
    for f in [((0, 0, 0), (0, 1, 0), (1, 1, 0), (1, 0, 0)), ((0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)),
              ((0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)), ((0, 1, 0), (0, 1, 1), (1, 1, 1), (1, 1, 0)),
              ((0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0)), ((1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1))]:
        bm.faces.new([idx(*q) for q in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_obj(name, bm, m_, parent)
def gable(name, y0, y1, m_, z0=30.0):
    bm = bmesh.new(); pts = [(-EAVE + 20, z0), (EAVE - 20, z0), (0, zt(0))]
    a = [bm.verts.new((x, y0, z)) for x, z in pts]; b = [bm.verts.new((x, y1, z)) for x, z in pts]
    bm.faces.new(a); bm.faces.new(b[::-1])
    for i in range(3): bm.faces.new([a[i], a[(i + 1) % 3], b[(i + 1) % 3], b[i]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_obj(name, bm, m_)

# ground + sky (exterior shots)
box("Lawn", -3000, 3000, -3000, 3000, FLOOR - 4, FLOOR - 2, M_GRASS)
SKY = box("SkyCard", -6000, 6000, 3200, 3220, -1500, 5000, M_SKY); no_shadow(SKY)
# exterior walls (sides always; the front gable + front wall only in exterior shots)
box("WallL", -EAVE + 8, -EAVE + 22, Y0, Y1, FLOOR, 30, M_SIDING)
box("WallR", EAVE - 22, EAVE - 8, Y0, Y1, FLOOR, 30, M_SIDING)
box("WallBack", -EAVE + 8, EAVE - 8, Y1, Y1 + 14, FLOOR, 30, M_SIDING)
gable("GableBack", Y1, Y1 + 4, M_DECK)
FRONT = [box("WallFront", -EAVE + 8, EAVE - 8, Y0 - 14, Y0, FLOOR, 30, M_SIDING), gable("GableFront", Y0 - 4, Y0, M_SIDING, z0=29.0)]
for k, x in enumerate((-250, 250)):
    FRONT.append(box(f"Window{k}", x - 45, x + 45, Y0 - 16, Y0 - 13, -170, -60, M_MIRROR))
    FRONT.append(box(f"WinFrame{k}", x - 50, x + 50, Y0 - 15.5, Y0 - 13.5, -175, -55, M_GRILLE))
FRONT.append(box("FrontDoor", -40, 40, Y0 - 16, Y0 - 13, FLOOR, FLOOR + 210, M_CAP))
# interior: bathroom (x -200..200), partitions, floor, ceiling drywall
box("Floor", -EAVE + 22, EAVE - 22, Y0, Y1, FLOOR - 2, FLOOR, M_TILE)
box("PartL", -212, -200, Y0, 200, FLOOR, 0, M_WALL)
box("PartR", 200, 212, Y0, 200, FLOOR, 0, M_WALL)
box("BathBack", -200, 200, 200, 212, FLOOR, 0, M_TILE)
box("HallBack", -EAVE + 22, EAVE - 22, 212, Y1, FLOOR, 0, M_BACK)
box("Ceiling", -EAVE + 22, EAVE - 22, Y0, Y1, -1.5, 0, M_DRY)
box("RoomL", -EAVE + 22, -212, Y0 + 40, Y0 + 42, FLOOR, 0, M_BACK)
box("RoomR", 212, EAVE - 22, Y0 + 40, Y0 + 42, FLOOR, 0, M_BACK)
# shower (left): tiles, glass panel, head; vanity + mirror (right of the fan)
box("ShowerTray", -200, -80, Y0 + 10, 200, FLOOR, FLOOR + 6, M_PORC, bevel=0.8)
box("ShowerGlass", -82, -80, Y0 + 20, 200, FLOOR + 6, -40, M_GLASS)
cyl("ShowerPipe", 1.2, 30, (-150, 198, -55), M_CHROME, axis="Y")
cyl("ShowerHead", 7, 3, (-150, 184, -58), M_CHROME, axis="Y")
box("Vanity", 60, 180, 140, 200, FLOOR, FLOOR + 85, M_VAN, bevel=0.8)
box("VanityTop", 56, 184, 136, 200, FLOOR + 85, FLOOR + 89, M_PORC, bevel=0.6)
box("Mirror", 70, 170, 197, 199.5, -165, -60, M_MIRROR, bevel=0.5)
box("VanityLight", 85, 155, 190, 197, -52, -46, M_VLAMP)
# ceiling joists + insulation (attic floor)
for k, y in enumerate(range(-90, 300, 40)):
    box(f"Joist{k}", -EAVE + 22, EAVE - 22, y - 2, y + 2, 0, 24, M_RAFT)
INS = box("InsulationLayer", -EAVE + 22, EAVE - 22, -88, Y1, 0, 28, M_INS)
INS2 = [box("InsulationFrontL", -EAVE + 22, FX_ - 24, Y0, -88, 0, 28, M_INS), box("InsulationFrontR", FX_ + 34, EAVE - 22, Y0, -88, 0, 28, M_INS),
        box("InsulationNotchBack", FX_ - 24, FX_ + 34, -100, -88, 0, 28, M_INS)]
# roof: rafters, plywood deck, shingles (both sides)
for s in (-1, 1):
    for k, y in enumerate(range(-140, 300, 40)):
        slab(f"Rafter{s}_{k}", s, 0, EAVE + 15, y - 2.5, y + 2.5, -18, 0, M_RAFT)
    slab(f"Deck{s}", s, 0, EAVE + 18, Y0, Y1 + 15, 0, 1.6, M_DECK)
    slab(f"Shingles{s}", s, 0, EAVE + 20, Y0 - 2, Y1 + 17, 1.6, 3.4, M_SHING)
box("RidgeBoard", -2, 2, Y0, Y1, zt(0) - 22, zt(0), M_RAFT)
# snow on the roof (winter night only)
SNOW = [slab(f"Snow{s}", s, 2, EAVE + 18, Y0 - 2, Y1 + 17, 3.4, 9.0, M_SNOW) for s in (-1, 1)]

# =====================================================================================================
# the fan: housing (open on the camera side), blower wheel, grille
# =====================================================================================================
box("HousingTop", FX_ - 17, FX_ + 17, FY_ - 15, FY_ + 15, 16, 18, M_METAL)
box("HousingBack", FX_ - 17, FX_ + 17, FY_ + 13, FY_ + 15, -1, 18, M_METAL)
box("HousingL", FX_ - 17, FX_ - 15, FY_ - 15, FY_ + 15, -1, 18, M_METAL)
box("HousingR", FX_ + 15, FX_ + 17, FY_ - 15, FY_ + 15, -1, 18, M_METAL)
cyl("HousingCollar", 5.5, 8, (FX_ + 21, FY_, 9), M_METAL, axis="X")
box("Grille", FX_ - 20, FX_ + 20, FY_ - 18, FY_ + 18, -3.2, -1.5, M_GRILLE, bevel=0.4)
for k in range(7):
    box(f"GrilleSlot{k}", FX_ - 16, FX_ + 16, FY_ - 14 + 4.6 * k, FY_ - 12.6 + 4.6 * k, -3.4, -3.1, M_BACK)
WHEEL = empty("WheelHub", (FX_, FY_, 8))
cyl("WheelDisc", 9, 1.0, (0, 6, 0), M_WHEEL, parent=WHEEL, axis="Y")
for k in range(16):
    a = 2 * math.pi * k / 16
    b_ = box(f"Blade{k}", -0.5, 0.5, -5, 5, 6, 9, M_WHEEL, parent=WHEEL)
    b_.rotation_euler = (0, a, 0)
cyl("Motor", 4, 6, (FX_, FY_ + 9, 8), M_METAL, axis="Y")
WHEEL.rotation_mode = "XYZ"; bake(WHEEL, "rotation_euler", 1, [t * 2 * math.pi * 3.0 for t in TS])
glow(B_WHEEL, [(0.0, 0.0), (c("wheel") - 0.05, 0.0), (c("wheel") + 0.15, 1.2), (c("air2") + 0.5, 0.0)])

# =====================================================================================================
# ducts: OK (to the roof cap), BAD (ends on the insulation), LOOSE (knocked off below the deck), insulated
# =====================================================================================================
CX_ = 150.0
D_OK = [(FX_ + 24, FY_, 9), (76, FY_, 20), (92, FY_, 34), (120, FY_, 37), (CX_, FY_, 62), (CX_, FY_, zt(CX_) + 8)]
D_BAD = [(FX_ + 24, FY_, 9), (76, FY_, 20), (92, FY_, 33), (150, FY_, 34)]
D_LOOSE = [(FX_ + 24, FY_, 9), (76, FY_, 20), (92, FY_, 34), (120, FY_, 37), (CX_, FY_, 62), (CX_ + 6, FY_, 132)]
DOK = pipe("DuctOK", D_OK, 5.0, M_FLEX)
DOKX = pipe("DuctOKXray", D_OK, 5.2, M_FLEXX)
DBAD = pipe("DuctBad", D_BAD, 5.0, M_BADD)
DLOOSE = pipe("DuctLoose", D_LOOSE, 5.0, M_BADD)
DINS = pipe("DuctInsulated", D_OK[:-1] + [(CX_, FY_, zt(CX_) - 2)], 8.0, M_INSD)
# roof cap + flap (hinged at the top of the down-slope side)
CZ = zt(CX_) + 3.4
CAP = [cyl("CapStack", 8, 18, (CX_, FY_, CZ + 6), M_CAP),
       box("CapHood", CX_ - 16, CX_ + 14, FY_ - 15, FY_ + 15, CZ + 14, CZ + 18, M_CAP, bevel=0.6),
       box("CapHoodBack", CX_ - 16, CX_ - 12, FY_ - 15, FY_ + 15, CZ - 2, CZ + 15, M_CAP),
       box("CapHoodSideA", CX_ - 16, CX_ + 14, FY_ - 15, FY_ - 13, CZ + 2, CZ + 15, M_CAP),
       box("CapHoodSideB", CX_ - 16, CX_ + 14, FY_ + 13, FY_ + 15, CZ + 2, CZ + 15, M_CAP),
       box("CapFlashing", -22, 22, -22, 22, -0.6, 0.4, M_CAP)]
CAP[-1].location = (CX_, FY_, CZ - 0.8); CAP[-1].rotation_euler = (0, math.atan(SLOPE), 0)
FLAPH = empty("FlapHinge", (CX_ + 14, FY_, CZ + 14))
FLAP = box("Flap", -0.7, 0.7, -12.5, 12.5, -13, 0, M_FLAP, parent=FLAPH)
CAP.append(FLAPH)
def flap_open(t):
    a = 0.0
    for t0, t1 in ((c("opens"), c("the6")), (c("opens2"), c("no") - 0.1)):
        a += 55 * ease((t - t0 + 0.15) / 0.3) * (1 - ease((t - t1) / 0.3))
    return math.radians(a)
FLAPH.rotation_mode = "XYZ"; bake(FLAPH, "rotation_euler", 1, [flap_open(t) for t in TS])
glow(B_FLAP, [(0.0, 0.0), (c("flap") - 0.05, 0.0), (c("flap") + 0.2, 2.5), (c("the6"), 0.0), (c("flap2") - 0.05, 0.0), (c("flap2") + 0.2, 2.5), (c("no") - 0.1, 0.0)])
glow(B_FLEX, [(0.0, 0.0), (c("duct2") - 0.05, 0.0), (c("duct2") + 0.2, 1.2), (c("the6") + 0.3, 0.0)])
glow(B_BADD, [(0.0, 0.0), (c("ends") - 0.05, 0.0), (c("ends") + 0.2, 1.5), (c("on3"), 0.4), (c("dark"), 0.4), (c("even2"), 0.0),
              (c("no") - 0.05, 0.0), (c("it5") + 0.2, 1.5)])

# which duct is shown when
T_BAD = [(0.0, c("above") - 0.1), (c("but") - 0.1, c("or2") - 0.1), (c("it5") - 0.1, c("follow") - 0.3)]
T_LOOSE = [(c("or2") - 0.1, c("even2") - 0.1)]
windows(DOK, [(c("above") - 0.1, c("but") - 0.1), (c("follow") - 0.3, DUR)])
windows(DOKX, [(c("even2") - 0.1, c("insulated") + 0.3)])
windows(DINS, [(c("insulated"), c("no") - 0.1)])
windows(DBAD, T_BAD); windows(DLOOSE, T_LOOSE)
for o in CAP: windows(o, [(c("stick") - 0.1, c("but") - 0.1), (c("even2") - 0.1, c("no") + 0.25), (c("follow") - 0.3, DUR)])
for o in FRONT: windows(o, [(c("stick") - 0.1, c("above") - 0.1), (c("so") - 0.1, c("it5") - 0.1)])
for o in SNOW: windows(o, [(c("on3") - 0.1, c("when2") + 1.0)])

# =====================================================================================================
# air + water motion
# =====================================================================================================
SHOWER_UP = [(-140, 140, -95), (-80, 100, -45), (0, 72, -14), (FX_, FY_, -5), (FX_, FY_, 8)]
MIRROR_UP = [(120, 186, -110), (95, 130, -55), (FX_, FY_, -5), (FX_, FY_, 8)]
beads("SteamUp", SHOWER_UP, 10, 1.6, M_STEAM, [(0.0, c("up") - 0.1), (c("above") - 0.1, c("that2") - 0.1), (c("it5") - 0.1, c("follow") - 0.3)], 70.0)
beads("MirrorAir", MIRROR_UP, 8, 1.4, M_STEAM, [(c("pulls") - 0.1, c("that2") - 0.1)], 60.0)
OUT_CAP = [(CX_, FY_, CZ + 6), (CX_ + 16, FY_, CZ + 4), (CX_ + 45, FY_, CZ - 6)]
beads("GoodFlow", D_OK + OUT_CAP, 14, 1.8, M_GOODAIR, [(c("duct2") - 0.1, c("the6") + 1.0)], 90.0)
beads("CapWisps", OUT_CAP, 6, 2.0, M_GOODAIR, [(c("opens2") - 0.05, c("no") - 0.1)], 40.0)
for k, dy in enumerate((5, 35, 65, 95)):
    beads(f"BadFlow{k}", D_BAD + [(170, FY_ + dy * 0.5, 45), (195 + 10 * k, FY_ + dy, 80)], 4, 1.8, M_STEAM, T_BAD, 70.0)
    up_ = [(CX_ + 6, FY_, 134), (CX_ + 10, FY_ + dy * 0.4, 150), (CX_ + 15, FY_ + dy, zt(CX_ + 15) - 2), (CX_ - 70, FY_ + dy * 1.4, zt(CX_ - 70) - 2)]
    beads(f"LooseFlow{k}", D_LOOSE + up_, 5, 1.8, M_STEAM, [(c("or2") - 0.1, c("when2"))], 75.0)
# droplets on the cold underside, then frost, melt, wet wood, mold
rnd = random.Random(7)
DECKPTS = [(x, y, zt(x) - 0.7) for x, y in [(rnd.uniform(70, 320), rnd.uniform(-110, 250)) for _ in range(40)]]
for k, p in enumerate(DECKPTS):
    o = sphere(f"Droplet{k}", rnd.uniform(0.6, 1.1), M_WATER, p, sub=1); o.scale = (1, 1, 0.6)
    windows(o, [(c("water") - 0.1 + 0.01 * k, c("frost") + 0.6)])
FROST = slab("FrostSheet", 1, 50, 330, -120, 260, -1.4, -0.2, M_FROST); set_origin(FROST, (CX_ + 40, FY_, zt(CX_ + 40)))
CRY = sphere("FrostCrystal", 0.5, M_FROST, (0, 0, -900), sub=1)
fx.scatter(FROST, CRY, density=0.02, scale_min=0.5, scale_max=1.6, seed=21)
def frost_s(t):
    s = 0.25 + 0.55 * ease((t - c("frost")) / 0.8) + 0.2 * ease((t - c("adds")) / 0.8)
    return s * (1 - ease((t - c("melts")) / 1.0))
windows(FROST, [(c("frost") - 0.05, c("melts") + 1.0)])
bake_scale(FROST, lambda t: (lambda s: (max(0.02, s),) * 3)(frost_s(t)))
WET = slab("WetWood", 1, 50, 330, -120, 260, -0.3, -0.05, M_WET)
for t_, a_ in ((0.0, 0.0), (c("soaks"), 0.0), (c("wood2") + 0.6, 0.35)):
    B_WET.inputs["Alpha"].default_value = a_; B_WET.inputs["Alpha"].keyframe_insert("default_value", frame=F(t_))
windows(WET, [(c("soaks") - 0.1, c("even2") - 0.1), (c("it5") - 0.1, c("follow") - 0.3)])
for k in range(12):
    x, y = rnd.uniform(100, 300), rnd.uniform(-60, 220)
    beads(f"MeltDrip{k}", [(x, y, zt(x) - 1.5), (x, y, 30)], 2, 0.7, M_WATER, [(c("melts") + 0.05 * k, c("dark"))], 120.0 + 9 * k)
# mold: a noise-masked dark stain under the deck; the mask threshold drops = the stain spreads
M_MOLDS, B_MOLDS = mat("MoldStain", (0.02, 0.026, 0.016), 0.95)
_nt = M_MOLDS.node_tree
_tc = _nt.nodes.new("ShaderNodeTexCoord"); _n = _nt.nodes.new("ShaderNodeTexNoise"); _n.inputs["Scale"].default_value = 0.045; _n.inputs["Detail"].default_value = 12; _n.inputs["Roughness"].default_value = 0.65
_nt.links.new(_tc.outputs["Object"], _n.inputs["Vector"])
MOLD_RAMP = _nt.nodes.new("ShaderNodeValToRGB"); _el = MOLD_RAMP.color_ramp.elements
_el[0].color = (0, 0, 0, 1); _el[1].color = (1, 1, 1, 1)
_nt.links.new(_n.outputs["Fac"], MOLD_RAMP.inputs["Fac"]); _nt.links.new(MOLD_RAMP.outputs["Color"], B_MOLDS.inputs["Alpha"])
def mold_th(t):
    if t < c("mold") - 0.1: return 0.68 - 0.18 * ease((t - c("rot")) / 1.4)
    return 0.68 - 0.24 * ease((t - c("mold")) / 2.0)
for t_ in [c("rot") - 0.2 + 0.2 * k for k in range(11)] + [c("mold") - 0.2 + 0.25 * k for k in range(11)]:
    th = mold_th(t_); _el[1].position = min(0.99, th + 0.06); _el[0].position = th
    _el[0].keyframe_insert("position", frame=F(t_)); _el[1].keyframe_insert("position", frame=F(t_))
MOLDS = slab("MoldStainSheet", 1, 60, 340, -130, 260, -0.45, -0.35, M_MOLDS)
windows(MOLDS, [(c("rot") - 0.1, c("stick") - 0.1), (c("mold") - 0.1, c("even2") - 0.1), (c("it5") - 0.1, c("follow") - 0.3)])
WET_HOOK = slab("WetWoodHook", 1, 50, 330, -120, 260, -0.3, -0.05, M_WET)
windows(WET_HOOK, [(c("rot") - 0.1, c("stick") - 0.1)])
# bare duct: condensation runs back down inside and drips out of the grille
beads("DuctCondense", list(reversed(D_OK)), 10, 1.1, M_WATER, [(c("condenses") - 0.1, c("thats"))], 45.0)
for k in range(6):
    beads(f"GrilleDrip{k}", [(FX_ - 10 + 4 * k, FY_ - 6 + 2 * k, -4), (FX_ - 10 + 4 * k, FY_ - 6 + 2 * k, -140)], 1, 0.9, M_WATER,
          [(c("drip") + 0.2 * k, c("thats") + 0.5)], 150.0 + 12 * k)
# rings
ring_burst("EGrilleRing", (FX_, FY_ - 18, -3), [c("fan2"), c("fan3")], R0=3, R1=30, dur=0.6, m_=M_RING, axis="Z")
ring_burst("ECapRing", (CX_, FY_ - 14, CZ + 8), [c("cap"), c("opens2")], R0=3, R1=40, dur=0.6, m_=M_GREENR, axis="Y")
ring_burst("ENoCap", (CX_, FY_ - 14, CZ + 8), [c("cap3")], R0=3, R1=40, dur=0.6, m_=M_REDRING, axis="Y")
ring_burst("EDuctEnd", (150, FY_ - 8, 33), [c("ends"), c("attic4")], R0=3, R1=34, dur=0.6, m_=M_REDRING, axis="Y")
# rigid body: the roofer's nail drops onto the attic floor; frost chunks fall when it melts
NAIL = cyl("RooferNail", 0.35, 6.5, (0, 0, 0), M_NAIL, seg=8, axis="X"); NAIL.location = (CX_ + 4, FY_ - 4, zt(CX_ + 4) - 4)
NAILHEAD = cyl("RooferNailHead", 1.0, 0.4, (-3.4, 0, 0), M_NAIL, seg=12, axis="X", parent=NAIL)
CHUNKS = []
for k in range(8):
    x = rnd.uniform(140, 260); o = sphere(f"FrostChunk{k}", rnd.uniform(1.2, 2.0), M_FROST, (x, rnd.uniform(0, 120), zt(x) - 3), sub=1)
    o.scale = (1.3, 0.9, 0.6); CHUNKS.append(o)
fx.rigid([NAIL] + CHUNKS, passive=[INS] + INS2, mass=0.05, friction=0.6, bounce=0.25)
windows(NAIL, [(c("nail") - 0.25, c("on3") - 0.1)])
for o in CHUNKS: windows(o, [(c("melts") - 0.1, c("dark") - 0.1)])
for o, tk in [(NAIL, c("nail"))] + [(o, c("melts")) for o in CHUNKS]:
    if o.rigid_body:
        o.rigid_body.kinematic = True; o.keyframe_insert("rigid_body.kinematic", frame=1); o.keyframe_insert("rigid_body.kinematic", frame=F(tk))
        o.rigid_body.kinematic = False; o.keyframe_insert("rigid_body.kinematic", frame=F(tk) + 1); linearize(o)

# =====================================================================================================
# world + lights
# =====================================================================================================
fx.hdri("interior", strength=0.3, show_background=False)
def lkeys(d_, keys):
    for t_, e_ in keys: d_.energy = e_; d_.keyframe_insert("energy", frame=F(t_))
_, BATHK = area("BathKey", (60, -250, -40), 160, 5.0e4, (1.0, 0.96, 0.9), (0, 100, -150))
point("VanityGlow", (120, 170, -60), 1.2e4, (1.0, 0.82, 0.55), radius=8)
_, ATTK = area("AtticKey", (120, -260, 230), 180, 6.0e4, (1.0, 0.95, 0.88), (120, 60, 110))
_, ATTF = area("AtticFill", (-200, -150, 120), 160, 2.0e4, (0.8, 0.88, 1.0), (60, 60, 120))
_, COLDL = area("WinterBlue", (220, -200, 120), 200, 0.0, (0.45, 0.65, 1.0), (180, 60, 160))
_, SUNL = area("SunWarm", (200, -120, 260), 160, 0.0, (1.0, 0.6, 0.25), (200, 60, 150))
lkeys(ATTK, [(0.0, 6.0e4), (c("on3") - 0.1, 6.0e4), (c("on3") + 0.4, 2.0e4), (c("dark") - 0.1, 2.0e4), (c("dark") + 0.3, 6.0e4)])
lkeys(COLDL, [(0.0, 0.0), (c("on3") - 0.1, 0.0), (c("on3") + 0.4, 6.0e4), (c("warms") - 0.1, 6.0e4), (c("warms") + 0.5, 0.0)])
lkeys(SUNL, [(0.0, 0.0), (c("warms") - 0.1, 0.0), (c("warms") + 0.5, 7.0e4), (c("dark") - 0.1, 7.0e4), (c("dark") + 0.3, 0.0)])
area("DeckUp", (150, -60, 30), 220, 9.0e4, (0.95, 0.95, 1.0), (200, 60, 175))
area("FanFront", (FX_ + 10, -260, 10), 80, 1.2e4, (1.0, 0.97, 0.92), (FX_, FY_, 6))
sun_d = bpy.data.lights.new("Sun", "SUN"); sun_d.energy = 3.0; sun_d.angle = math.radians(3)
sun_o = bpy.data.objects.new("Sun", sun_d); scene.collection.objects.link(sun_o); sun_o.rotation_euler = (math.radians(50), math.radians(-25), math.radians(-30))
fx.glare(threshold=1.0, strength=0.35, size=7)
# steam particles: shower, the bad duct end, the loose duct end
for nm, box_, t0, t1, n_ in (("ShowerSteamEm", (-190, -90, 120, 190, -75, -70), 0.0, DUR, 700),
                              ("BadEndEm", (146, 152, FY_ - 4, FY_ + 4, 33, 35), c("but"), c("or2"), 300),
                              ("LooseEndEm", (CX_ + 2, CX_ + 10, FY_ - 4, FY_ + 4, 132, 134), c("or2"), c("when2"), 400)):
    em = box(nm, *box_, M_BACK); no_shadow(em); em.hide_render = False
    mod_ = fx.particles(em, "dust", F(t0), F(t1), count=n_); em.show_instancer_for_render = False
    try:
        ps = mod_.particle_system.settings; ps.particle_size = 1.4; ps.normal_factor = 14.0; ps.effector_weights.gravity = -0.03; ps.lifetime = 45; ps.factor_random = 0.7
        m_ = ps.instance_object.data.materials[0]; b_ = m_.node_tree.nodes.get("Principled BSDF")
        b_.inputs["Base Color"].default_value = (0.92, 0.95, 1.0, 1); b_.inputs["Alpha"].default_value = 0.35
    except Exception as e: print("[fx] steam tune skipped", e)

# =====================================================================================================
# camera (shots: (t, loc, target, lens[, "cut"]))
# =====================================================================================================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
TGT = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(TGT)
tc_ = cam.constraints.new("TRACK_TO"); tc_.target = TGT; tc_.track_axis = "TRACK_NEGATIVE_Z"; tc_.up_axis = "UP_Y"
cam_d.clip_start = 0.5; cam_d.clip_end = 80000
W_CTA = c("follow") - 0.3
EXT_HI = (700, -1000, 260)
SHOTS = [
    (0.0, (70, -470, -20), (70, FY_, -10), 30),                                          # hook: bathroom + attic section, steam up the fan
    (c("attic") - 0.1, (120, -380, 50), (120, FY_, 35), 30),                            # ... into the attic, onto the insulation
    (c("up") - 0.1, (120, -60, 40), (205, 50, 150), 24, "cut"),                          # stake: the underside of the roof boards
    (c("nailed"), (140, -40, 60), (210, 50, 150), 26),
    (c("stick") - 0.1, EXT_HI, (150, 60, 120), 34, "cut"),                              # open loop: the house from the yard
    (c("yard"), (560, -820, 240), (150, FY_, 160), 44),
    (c("above") - 0.1, (FX_ - 20, -300, -25), (FX_ + 10, FY_, 2), 34, "cut"),          # fan box (ceiling + notch)
    (c("a3") - 0.1, (FX_ + 8, -215, 6), (FX_, FY_, 7), 45, "cut"),                     # blower wheel
    (c("the4") - 0.1, (70, -470, -120), (75, 90, -80), 28, "cut"),                      # air off the mirror
    (c("that2") - 0.1, (110, -420, 60), (110, FY_, 80), 30, "cut"),                      # duct to the cap
    (c("with") - 0.3, (230, -290, 250), (CX_ + 6, FY_, CZ + 6), 36, "cut"),             # cap + flap
    (c("the6") - 0.1, (90, -520, 70), (90, 60, 90), 30, "cut"),                         # building code
    (c("attic2"), (90, -470, 70), (90, 60, 90), 30),
    (c("but") - 0.1, (125, -300, 75), (120, FY_, 30), 32, "cut"),                        # duct ends on the insulation
    (c("or2") - 0.1, (190, -330, 110), (150, FY_, 120), 30, "cut"),                      # loose duct + roofer's nail
    (c("on3") - 0.1, (90, -560, 60), (90, 60, 70), 30, "cut"),                          # winter night: section with snow
    (c("the10") - 0.1, (110, -90, 40), (190, 20, 145), 24, "cut"),                      # air hits the cold deck -> water -> frost
    (c("every2") - 0.1, (130, -60, 55), (200, 30, 150), 24),
    (c("when2") - 0.1, (120, -100, 45), (195, 20, 148), 24, "cut"),                     # sun warms, melts, soaks
    (c("dark") - 0.1, (150, -30, 70), (215, 60, 150), 26, "cut"),                      # mold
    (c("even2") - 0.1, (120, -400, 90), (115, FY_, 100), 30, "cut"),                     # bare duct to the cap
    (c("water2") - 0.1, (FX_, -230, -90), (FX_, FY_, -40), 30, "cut"),                 # drips out of the fan
    (c("thats") - 0.1, (120, -400, 90), (115, FY_, 100), 30, "cut"),                     # insulated duct
    (c("so") - 0.1, EXT_HI, (150, 60, 120), 34, "cut"),                                 # the check, from the yard
    (c("if2") - 0.1, (340, -380, 255), (CX_ + 8, FY_, CZ + 8), 42, "cut"),             # flap opens
    (c("no") - 0.1, (340, -380, 255), (CX_ + 8, FY_, CZ + 8), 42, "cut"),              # no cap
    (c("it5") - 0.1, (125, -300, 75), (120, FY_, 30), 32, "cut"),                        # ... it ends in the attic
    (W_CTA, (60, -560, 10), (60, 60, 0), 30, "cut"),                                    # CTA pull-out
    (DUR, (60, -760, 0), (60, 60, 0), 30),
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
print("[fx] fluid not used: the water here is droplets on a board and drips from a grille; a Mantaflow liquid would not read at this scale (animated beads)")
if "--no-rigid-bake" in ARGS: print("[fx] bake_rigid deferred")
else: fx.bake_rigid(max(1, F(c("nail")) - 3), min(FRAMES, F(c("dark")) + 2))

# ---------- export cues (hero_from_scene.py stops here) ----------
# ================= export =================
AP = {"x_fan": (FX_, FY_ - 15, 10), "x_wheel": (FX_, FY_ - 8, 8), "x_grille": (FX_ + 12, FY_ - 18, -3), "x_box": (FX_ - 16, FY_ - 15, 16),
      "x_duct": (106, FY_, 37), "x_cap": (CX_ - 6, FY_ - 15, CZ + 17), "x_flap": (CX_ + 14, FY_ - 12, CZ + 6), "x_ins": (230, Y0 + 2, 26),
      "x_ductend": (150, FY_, 34), "x_deck": (230, Y0 + 2, zt(230) + 0.8), "x_rafter": (260, Y0 + 2, zt(260) - 9), "x_frost": (200, 40, zt(200) - 2),
      "x_mold": (215, 70, zt(215) - 1), "x_mirror": (150, 197, -100), "x_shower": (-140, 150, -90), "x_loose": (CX_ + 6, FY_, 133),
      "x_nail": (CX_ + 4, FY_ - 4, 30), "x_insduct": (100, FY_, 44), "x_roof_ext": (CX_, FY_, CZ + 14), "x_house": (0, Y0, 40)}
anchors = {k: [] for k in AP}
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr)
    for k, p_ in AP.items():
        p = world_to_camera_view(scene, cam, Vector(p_))
        anchors[k].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4], "steam": round(c("shower"), 3), "attic": round(c("attic"), 3), "rot": round(c("rot"), 3),
          "check": round(c("tensecond"), 3), "box": round(c("box"), 3), "wheel": round(c("wheel"), 3), "duct": round(c("duct"), 3), "cap": round(c("cap"), 3),
          "flap": round(c("opens"), 3), "code": round(c("code"), 3), "ends": round(c("ends"), 3), "nail": round(c("nail"), 3), "loose": round(c("loose"), 3),
          "winter": round(c("winter"), 3), "hits": round(c("hits"), 3), "water": round(c("water"), 3), "frost": round(c("frost"), 3), "adds": round(c("adds"), 3),
          "sun": round(c("warms"), 3), "melts": round(c("melts"), 3), "soaks": round(c("soaks"), 3), "mold": round(c("mold"), 3), "drip": round(c("drip"), 3),
          "condense": round(c("condenses"), 3), "insulated": round(c("insulated"), 3), "turn": round(c("turn"), 3), "flap2": round(c("opens2"), 3),
          "nocap": round(c("cap3"), 3), "attic_end": round(c("attic4"), 3), "cta": round(W_CTA, 3)}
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
