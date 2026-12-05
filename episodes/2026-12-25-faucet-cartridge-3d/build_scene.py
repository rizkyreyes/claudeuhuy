# How one faucet handle mixes hot and cold (3d-94): "Your faucet handle doesn't open a valve. It slides one ceramic plate across another."
# Stations: (K) a sink at the origin, real scale: granite counter, undermount bowl, single-lever chrome faucet (lever lifts/swings, cap pops off (rigid),
#   handle + dome come off, the cartridge rises out; a new one drops in), glass water stream, drips + ripples, splash particles, one short Mantaflow
#   shot of the stream (laptop bake); (X) the cartridge cut in half at 10x, x = XX: housing, stem, upper + lower ceramic disc, bottom seals, hot/cold
#   ports + pipes, water beads; (D) the two discs from above at 10x, x = DX: lower disc with hot + cold holes and the outlet, the see-through upper disc
#   with its channel (water in the channel glows red/purple/blue by how much of each hole it uncovers), a grain of grit scratching a groove, leak beads;
# (V) an old compression valve cut in half at 5x, x = VX: the rubber washer squashed on its seat, wearing, leaking.
# Generic parts, no brand, no numerals, no people. 1 unit = 1 cm.
# Run from the episode folder:
#   blender -b -y -P build_scene.py -- --save scene.blend [--stills f1,f2 --pct 25 --samples 8 --out checks] [--anim --out frames] [--cpu] [--no-rigid-bake] [--bake-fluid]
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
random.seed(94)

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

FLUID_BAKE = "--bake-fluid" in ARGS
M_GRANITE = pbr("granite_tile", 1.0, 0.1, "Counter")
M_TILE = pbr("interior_tiles", 1.0, 0.1, "Backsplash")
M_WALL = pbr("painted_plaster_wall", 1.0, 0.1, "Plaster")
M_CHROME = mat("Chrome", (0.92, 0.93, 0.95), 0.06, 1.0)[0]
M_PORC = mat("Porcelain", (0.95, 0.95, 0.94), 0.12)[0]
M_WATER = None
m_, nt_, b_ = new_mat("Water"); b_.inputs["Base Color"].default_value = (0.85, 0.95, 1.0, 1); b_.inputs["Roughness"].default_value = 0.03
b_.inputs["Transmission Weight"].default_value = 1.0; b_.inputs["IOR"].default_value = 1.33; M_WATER = m_
M_CART = mat("CartridgeBody", (0.10, 0.45, 0.25), 0.4)[0]
M_BRASS = mat("Brass", (0.85, 0.62, 0.30), 0.25, 1.0)[0]
M_CERAMIC, B_CERAMIC = mat("Ceramic", (0.93, 0.93, 0.90), 0.18, emit_rgb=CYAN)
M_CERAMIC_T = mat("CeramicTop", (0.93, 0.93, 0.90), 0.18, alpha=0.45)[0]
M_RUBBER, B_RUBBER = mat("Rubber", (0.03, 0.03, 0.03), 0.6, emit_rgb=RED)
M_HOTG, B_HOTG = emat("HotGlow", (1.0, 0.25, 0.15), 3.0)
M_COLDG, B_COLDG = emat("ColdGlow", (0.20, 0.50, 1.0), 3.0)
M_CHAN, B_CHAN = emat("ChannelWater", (0.6, 0.4, 1.0), 0.0)
M_OUTG = emat("OutletDark", (0.05, 0.05, 0.06), 0.0)[0]
M_SCRATCH = mat("Scratch", (0.25, 0.22, 0.2), 0.8)[0]
M_GRIT = mat("Grit", (0.45, 0.36, 0.25), 0.9)[0]
M_HOTB, _ = emat("HotBead", (1.0, 0.3, 0.2), 4.0)
M_COLDB, _ = emat("ColdBead", (0.25, 0.55, 1.0), 4.0)
M_MIXB, _ = emat("MixBead", (0.65, 0.45, 1.0), 4.0)
M_LEAKB, _ = emat("LeakBead", (0.45, 0.75, 1.0), 4.0)
M_BACK = mat("StudioBack", (0.035, 0.04, 0.05), 0.8)[0]
M_PIPEH = mat("PipeHot", (0.55, 0.12, 0.08), 0.4, 0.6)[0]; M_PIPEC = mat("PipeCold", (0.10, 0.22, 0.55), 0.4, 0.6)[0]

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
def half_tube(name, r0, r1, z0, z1, m_, seg=48, loc=(0, 0, 0)):
    """Back half (y >= 0) of a tube r0..r1 between z0 and z1 (r0 = 0 for a solid half cylinder), with the cut faces on y = 0."""
    r0 = max(r0, 1e-3); bm = bmesh.new(); rings = []
    for i in range(seg + 1):
        a = math.pi * i / seg; c_, s_ = math.cos(a), math.sin(a)
        rings.append([bm.verts.new((r * c_, r * s_, z)) for r, z in ((r0, z0), (r1, z0), (r1, z1), (r0, z1))])
    for i in range(seg):
        A, B = rings[i], rings[i + 1]
        for k in range(4): bm.faces.new([A[k], B[k], B[(k + 1) % 4], A[(k + 1) % 4]])
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = mesh_obj(name, bm, m_); o.location = loc
    try: o.data.shade_smooth(); o.data.set_sharp_from_angle(angle=math.radians(40))
    except Exception: pass
    return o
def disc_with_holes(name, R, t, holes, m_, z0=0.0, loc=(0, 0, 0)):
    """Solid disc (axis Z, z0..z0+t) with round through-holes [(x, y, r)] via booleans (applied)."""
    o = cyl(name, R, t, (0, 0, z0 + t / 2), m_, seg=64)
    for k, (hx, hy, hr) in enumerate(holes):
        c_ = cyl(f"{name}Cut{k}", hr, t * 3, (hx, hy, z0 + t / 2), m_, seg=32)
        bo = o.modifiers.new(f"H{k}", "BOOLEAN"); bo.object = c_; bo.operation = "DIFFERENCE"
        bpy.context.view_layer.objects.active = o
        try: bpy.ops.object.modifier_apply(modifier=bo.name)
        except Exception as e: print("boolean apply", e)
        bpy.data.objects.remove(c_)
    o.location = loc; return o
def stadium_pts(L, W, n=16):
    pts = []
    for i in range(n + 1): a = math.pi * i / n; pts.append((W / 2 * math.cos(a), L / 2 - W / 2 + W / 2 * math.sin(a)))
    for i in range(n + 1): a = math.pi + math.pi * i / n; pts.append((W / 2 * math.cos(a), -(L / 2 - W / 2) + W / 2 * math.sin(a)))
    return pts
def prism2d(name, pts, z0, z1, m_, parent=None):
    bm = bmesh.new(); bot = [bm.verts.new((x, y, z0)) for x, y in pts]; top = [bm.verts.new((x, y, z1)) for x, y in pts]
    bm.faces.new(bot[::-1]); bm.faces.new(top); n = len(pts)
    for i in range(n): bm.faces.new([bot[i], bot[(i + 1) % n], top[(i + 1) % n], top[i]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_obj(name, bm, m_, parent)

# =====================================================================================================
# handle motion (shared): lift 0..1 and swing -1 (right/cold) .. +1 (left/hot)
# =====================================================================================================
LIFT = PW([(0, 0.0), (cue("lift") + 0.05, 0.0), (cue("channel2") + 0.2, 0.7), (cue("uncovers"), 0.7), (cue("flows"), 1.0), (cue("push") + 0.1, 1.0), (cue("covers2"), 0.0), (DUR, 0.0)])
SWING = PW([(0, 0.0), (cue("swing"), 0.0), (cue("left") + 0.3, 1.0), (cue("swing2"), 1.0), (cue("right") + 0.35, -1.0), (cue("both"), -1.0), (cue("mix"), 0.0), (DUR, 0.0)])
DEMO = PW([(0, 0.0), (cue("slides") - 0.1, 0.0), (cue("across") + 0.2, 1.0), (cue("another") + 0.4, 0.3), (6.0, 0.3)])     # hook demo slide on the disc view

# =====================================================================================================
# (K) the sink at the origin, real scale: granite counter, undermount bowl, single-lever chrome faucet (handle, dome, cartridge), water, drips.
# =====================================================================================================
CZ = 88.0
CTR = box("KCounter", -90, 90, -30, 45, CZ - 3, CZ, M_GRANITE, bevel=0.4)
hole = cyl("KSinkCut", 21, 10, (0, -2, CZ), M_PORC, seg=48)
bo = CTR.modifiers.new("Sink", "BOOLEAN"); bo.object = hole; bo.operation = "DIFFERENCE"; hole.hide_render = True; hole.hide_viewport = True
bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=24, radius=21.0)
bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z > 0.01], context="VERTS")
for v in bm.verts: v.co.z *= 0.75
BOWL = mesh_obj("KBowl", bm, M_PORC); BOWL.location = (0, -2, CZ - 0.5)
try: BOWL.data.shade_smooth()
except Exception: pass
WETDOT = sphere("KWetDot", 0.28, M_WATER, (0, 0, -900), sub=2); WETDOT.scale = (1, 1, 0.45)
fx.scatter(CTR, WETDOT, density=0.015, scale_min=0.4, scale_max=1.8, seed=7)      # water droplets on the counter
box("KCabinet", -90, 90, -28, 45, 0, CZ - 3, mat("CabinetWhite", (0.82, 0.82, 0.80), 0.45)[0], bevel=0.5)
box("KBacksplash", -90, 90, 45, 47, CZ, CZ + 60, M_TILE)
box("KWall", -200, 200, 47, 50, 0, 260, M_WALL)
FB = (0.0, 30.0, CZ)
cyl("KBase", 3.4, 0.7, (FB[0], FB[1], CZ + 0.35), M_CHROME, seg=40)
cyl("KBody", 2.7, 15.5, (FB[0], FB[1], CZ + 0.7 + 7.75), M_CHROME, seg=40)
SP = [(0, 29, CZ + 12), (0, 24, CZ + 14.5), (0, 14, CZ + 15), (0, 7, CZ + 13.2), (0, 5.2, CZ + 10.5)]
curve_obj("KSpout", SP, 1.05, M_CHROME)
TIP = Vector((0, 5.2, CZ + 10.0))
cyl("KAerator", 1.15, 0.8, (TIP.x, TIP.y, TIP.z + 0.2), M_CHROME, seg=24)
K_TOP = CZ + 16.2
K_STRIP = PW([(0, 0.0), (cue("off") - 0.1, 0.0), (cue("handle2") + 0.35, 1.0), (DUR, 1.0)])     # handle off
K_DOME = PW([(0, 0.0), (cue("and2"), 0.0), (cue("under") + 0.3, 1.0), (DUR, 1.0)])
K_CART = PW([(0, 0.0), (cue("sits"), 0.0), (cue("cartridge") + 0.5, 1.0), (DUR, 1.0)])
K_NEW = PW([(0, 1.0), (cue("whole") - 0.1, 1.0), (cue("cartridge3") + 0.4, 0.0), (DUR, 0.0)])
T_STRIP_END = cue("inside") - 0.05; T_NEW0 = cue("fix")
def stripped(t): return T_STRIP_END > t >= cue("off") - 0.1 or (cue("fix") - 0.2 <= t < cue("is2") - 0.2)
H_SW = empty("KHandleSwing", (FB[0], FB[1], K_TOP))
H_LF = empty("KHandleLift", (0, 0, 0), H_SW)
box("KLever", -1.1, 1.1, -11, 0.5, 0.2, 1.6, M_CHROME, H_LF, bevel=0.5)
cyl("KLeverHub", 2.2, 2.2, (0, 0, 0.9), M_CHROME, H_LF, seg=32)
def handle_off(t):
    if cue("off") - 0.1 <= t < cue("fix") + 0.6: return K_STRIP(t) if t < cue("fix") - 0.3 else K_STRIP(t) * (1 - ease((t - (cue("fix") - 0.3)) / 0.9))
    return 0.0
bake_loc(H_SW, lambda t: Vector((FB[0], FB[1], K_TOP + 22 * handle_off(t))) + Vector((0, 10 * handle_off(t), 0)))
H_SW.rotation_mode = "XYZ"; bake(H_SW, "rotation_euler", 2, [math.radians(25) * SWING(t) for t in TS])
H_LF.rotation_mode = "XYZ"; bake(H_LF, "rotation_euler", 0, [-math.radians(22) * LIFT(t) for t in TS])
K_DOMEO = empty("KDomeRig", (FB[0], FB[1], K_TOP - 1.2))
bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=2.75)
bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -0.01], context="VERTS")
d_ = mesh_obj("KDome", bm, M_CHROME, K_DOMEO)
def dome_off(t):
    if cue("and2") <= t < cue("fix") + 0.6: return K_DOME(t) if t < cue("fix") - 0.2 else K_DOME(t) * (1 - ease((t - (cue("fix") - 0.2)) / 0.8))
    return 0.0
bake_loc(K_DOMEO, lambda t: Vector((FB[0], FB[1] + 6 * dome_off(t), K_TOP - 1.2 + 14 * dome_off(t))))
K_CARTO = empty("KCartRig", (FB[0], FB[1], K_TOP - 7.0))
cyl("KCartBody", 1.9, 6.0, (0, 0, 3.0), M_CART, K_CARTO, seg=32); cyl("KCartStem", 0.55, 2.2, (0, 0, 7.1), M_BRASS, K_CARTO, seg=16)
def cart_z(t):
    if t < cue("whole") - 0.2: return 9.0 * K_CART(t)
    return 14.0 * K_NEW(t)
bake_loc(K_CARTO, lambda t: Vector((FB[0], FB[1], K_TOP - 7.0 + cart_z(t))))
windows(K_CARTO, [(cue("sits") - 0.1, cue("inside") - 0.05), (cue("whole") - 0.25, cue("is2") + 0.2)])
glow(B_CERAMIC, [(0, 0.0), (DUR, 0.0)])
# water stream (glass cylinder) scaled by the flow, drips, splashes, ripple rings
FLOW = lambda t: LIFT(t)
STREAM = cyl("KStream", 0.42, 1.0, (0, 0, -0.5), M_WATER, seg=20); STREAM.location = (TIP.x, TIP.y, TIP.z)
SZB = TIP.z - (CZ - 0.5 - 21 * 0.75)                          # down to the bowl bottom
bake_scale(STREAM, lambda t: (max(0.001, 0.4 + 0.6 * FLOW(t)), max(0.001, 0.4 + 0.6 * FLOW(t)), SZB if FLOW(t) > 0.02 else 0.001))
windows(STREAM, [(cue("channel2") - 0.1, cue("covers2") + 0.05)])
DRIP_T = [0.15, 1.15, 2.15, cue("when") - 0.1, cue("a2") + 0.1, cue("wastes") + 0.2, cue("three") + 0.1, cue("gallons"), cue("year") + 0.4,
          cue("why"), cue("drip2") + 0.1, cue("water2"), cue("one4") + 0.05, cue("drop2") + 0.3]
GZ = 981.0
for k, t0 in enumerate(DRIP_T):
    o = sphere(f"KDrip{k}", 0.38, M_WATER, sub=2); o.scale = (1, 1, 1.25)
    t_fall = math.sqrt(2 * SZB / GZ)
    windows(o, [(t0 - 0.35, t0 + t_fall)])
    bake_loc(o, lambda t, t0=t0: Vector((TIP.x, TIP.y, TIP.z - 0.3 - (0.5 * GZ * (t - t0) ** 2 if t > t0 else 0.0))))
    bake_scale(o, lambda t, t0=t0: (lambda s: (s, s, 1.25 * s))(clamp01((t - t0 + 0.35) / 0.3)))
ring_burst("KRipple", (TIP.x, TIP.y, CZ - 0.5 - 21 * 0.75 + 0.6), [t0 + math.sqrt(2 * SZB / GZ) for t0 in DRIP_T], R0=0.5, R1=6, dur=0.6, axis="Z")
SPLE = cyl("KSplashEmitter", 1.2, 0.2, (TIP.x, TIP.y, CZ - 0.5 - 21 * 0.75 + 0.8), M_PORC, seg=12)
pm_spl = fx.particles(SPLE, "dust", F(cue("channel2")), F(cue("covers2")), count=500)
if pm_spl:
    ps = pm_spl.particle_system.settings; ps.normal_factor = 120; ps.lifetime = 12; ps.particle_size = 0.12; ps.effector_weights.gravity = 1.0; ps.factor_random = 1.0
    ps.instance_object.data.materials[0] = M_WATER
SPLE.show_instancer_for_render = False; SPLE.show_instancer_for_viewport = False
# Mantaflow: one short shot of the stream filling into the bowl (laptop bake only, cloud stills keep the glass stream)
FL_DOM = box("KFluidDomain", -22, 22, -24, 20, CZ - 18, CZ + 11, M_WATER)
FL_IN = cyl("KFluidInflow", 0.4, 0.8, (TIP.x, TIP.y, TIP.z - 0.6), M_WATER, seg=12); FL_IN.hide_render = True
T_FL = cue("drop")
fx.fluid_domain(FL_DOM, FL_IN, eff=[BOWL], res=96, start=F(T_FL - 1.2), end=F(T_FL + 2.4), cache_dir=os.path.join(HERE, "cache_fluid"))
windows(FL_DOM, [(T_FL - 0.2, T_FL + 2.0)])
if not FLUID_BAKE: FL_DOM.animation_data_clear(); FL_DOM.hide_render = True; FL_DOM.hide_viewport = True
else: windows(STREAM, [(cue("channel2") - 0.1, T_FL - 0.2), (T_FL + 2.0, cue("covers2") + 0.05)])
T_DROPK = (cue("and7"), cue("push"))

# =====================================================================================================
# (X) the cartridge cut in half at 10x, x = XX: housing, stem, upper + lower ceramic disc, bottom seals, hot/cold inlets, outlet.
# =====================================================================================================
XX = 1000.0
half_tube("XHousing", 17.0, 19.0, 0, 62, M_CART, loc=(XX, 0, 0))
half_tube("XHousingBase", 0.0, 19.0, 0, 6, M_CART, loc=(XX, 0, 0))
half_tube("XLowerDisc", 0.0, 15.5, 16, 20, M_CERAMIC, loc=(XX, 0, 0))
X_UP = empty("XUpperRig", (XX, 0, 0))
half_tube("XUpperDisc", 0.0, 15.5, 20.05, 24, M_CERAMIC, loc=(0, 0, 0)).parent = X_UP
half_tube("XDriver", 0.0, 12.0, 24, 30, M_CART, loc=(0, 0, 0)).parent = X_UP
for o_ in (bpy.data.objects["XUpperDisc"], bpy.data.objects["XDriver"]): o_.matrix_parent_inverse = Matrix.Identity(4)
half_tube("XStem", 0.0, 4.0, 30, 76, M_BRASS, loc=(XX, 0, 0))
bake_loc(X_UP, lambda t: Vector((XX + 0.0, 0, 0)))
X_UP.rotation_mode = "XYZ"
bake(X_UP, "rotation_euler", 2, [math.radians(4) * SWING(t) for t in TS])
for k, (z_, r_) in enumerate(((7.5, 13.5), (10.5, 13.5))): half_tube(f"XSeal{k}", r_ - 1.6, r_ + 1.4, z_ - 1.4, z_ + 1.4, M_RUBBER, loc=(XX, 0, 0))
half_tube("XPortHot", 0.0, 3.2, 6, 16, M_HOTG, loc=(XX - 6.5, 3.5, 0))
half_tube("XPortCold", 0.0, 3.2, 6, 16, M_COLDG, loc=(XX + 6.5, 3.5, 0))
box("XPipeHot", XX - 9, XX - 4, 1, 6, -60, 0, M_PIPEH); box("XPipeCold", XX + 4, XX + 9, 1, 6, -60, 0, M_PIPEC)
box("XInterface", XX - 15.5, XX + 15.5, -0.05, 0.05, 19.9, 20.15, emat("SealLine", CYAN, 0.0)[0])
SEAL_B = next(n for n in bpy.data.materials["SealLine"].node_tree.nodes if n.type == "BSDF_PRINCIPLED")
glow(SEAL_B, [(0, 0.0), (cue("seal") - 0.1, 0.0), (cue("seal") + 0.1, 5.0), (cue("washer") + 0.3, 5.0), (cue("the3"), 0.0), (cue("ceramic4") - 0.1, 0.0), (cue("ceramic4") + 0.1, 4.0), (cue("so2"), 0.0)])
box("XBack", XX - 400, XX + 400, 120, 124, -300, 300, M_BACK); box("XTable", XX - 400, XX + 400, -300, 120, -63, -60, M_BACK)
# water beads in the side view: inlets up into the channel, then down the outlet (flow), leak beads through the groove (later)
P_HOT = [Vector((XX - 6.5, 1.5, -55)), Vector((XX - 6.5, 1.5, 16)), Vector((XX - 3, 1.5, 22)), Vector((XX, 1.5, 20)), Vector((XX + 0, 1.5, 6)), Vector((XX + 0, 1.5, -40))]
P_COLD = [Vector((XX + 6.5, 1.5, -55)), Vector((XX + 6.5, 1.5, 16)), Vector((XX + 3, 1.5, 22)), Vector((XX, 1.5, 20)), Vector((XX + 0, 1.5, 6)), Vector((XX + 0, 1.5, -40))]
beads("XHotB", P_HOT, 10, 1.0, M_HOTB, [(cue("drop") - 0.6, cue("push"))], 45.0)
beads("XColdB", P_COLD, 10, 1.0, M_COLDB, [(cue("drop") - 0.6, cue("push"))], 45.0)
beads("XLeak", [Vector((XX - 6.5, -0.6, 16)), Vector((XX - 3, -0.6, 20.1)), Vector((XX, -0.6, 20.1)), Vector((XX, -0.6, 6)), Vector((XX, -0.6, -40))], 5, 0.8, M_LEAKB,
      [(cue("water2") - 0.2, cue("the19"))], 18.0)
glow(B_RUBBER, [(0, 0.0), (cue("seals") - 0.1, 0.0), (cue("seals") + 0.15, 2.5), (cue("too") + 0.4, 2.5), (cue("water2"), 0.0)])
X_SEALS = [bpy.data.objects["XSeal0"], bpy.data.objects["XSeal1"]]
for o in X_SEALS: bake_scale(o, lambda t: (1, 1, 1.0 - 0.35 * ease((t - cue("wear")) / 0.6)))

# =====================================================================================================
# (D) the two discs from above at 10x, x = DX: lower disc with hot + cold holes and an outlet; the upper disc (see-through) with a channel.
# =====================================================================================================
DX = 2000.0
HOT, COLD, OUT = (-4.6, 7.8, 3.0), (4.6, 7.8, 3.0), (0.0, 0.0, 3.0)
LOW = disc_with_holes("DLower", 15.5, 4.0, [HOT, COLD, OUT], M_CERAMIC, z0=-4.0, loc=(DX, 0, 0))
cyl("DHotGlow", 2.9, 0.3, (DX + HOT[0], HOT[1], -3.6), M_HOTG, seg=32); cyl("DColdGlow", 2.9, 0.3, (DX + COLD[0], COLD[1], -3.6), M_COLDG, seg=32)
cyl("DOutDark", 2.9, 0.3, (DX + OUT[0], OUT[1], -3.6), M_OUTG, seg=32)
cyl("DTable", 40, 1.0, (DX, 0, -5.0), M_BACK, seg=64)
CH_L, CH_W, CH_C = 14.0, 7.4, 3.5
D_UP = empty("DUpperRig", (DX, 0, 0))
up = cyl("DUpper", 15.5, 2.0, (0, 0, 1.05), M_CERAMIC_T, seg=64); up.parent = D_UP; up.matrix_parent_inverse = Matrix.Identity(4)
cut_ = prism2d("DChanCut", [(x, y + CH_C) for x, y in stadium_pts(CH_L, CH_W)], -1, 3, M_CERAMIC_T); cut_.parent = D_UP; cut_.matrix_parent_inverse = Matrix.Identity(4)
bo = up.modifiers.new("Chan", "BOOLEAN"); bo.object = cut_; bo.operation = "DIFFERENCE"; cut_.hide_render = True; cut_.hide_viewport = True
CH_WATER = prism2d("DChanWater", [(x * 0.97, y * 0.97 + CH_C) for x, y in stadium_pts(CH_L, CH_W)], 0.1, 1.6, M_CHAN, D_UP)
outline = [(x, y + CH_C, 2.15) for x, y in stadium_pts(CH_L, CH_W)]; outline.append(outline[0])
curve_obj("DChanEdge", outline, 0.25, emat("ChanEdge", GOLD, 3.0)[0], D_UP)
def up_pose(t):
    """(slide y, rotation) of the upper disc: lift slides it from y = -6 (off) to +2 (full); the hook demo slides it once."""
    lift = LIFT(t); y = -6.0 + 8.0 * lift
    if t < 6.0: y = -6.0 + 7.0 * DEMO(t)
    return y, math.radians(25) * SWING(t)
bake_loc(D_UP, lambda t: Vector((DX, up_pose(t)[0], 0)))
D_UP.rotation_mode = "XYZ"; bake(D_UP, "rotation_euler", 2, [up_pose(t)[1] for t in TS])
def overlap(t):
    y, th = up_pose(t); c_, s_ = math.cos(-th), math.sin(-th); res = []
    for hx, hy, hr in (HOT, COLD):
        n = 0; tot = 0
        for i in range(-4, 5):
            for j in range(-4, 5):
                px, py = hx + hr * i / 4.5, hy + hr * j / 4.5
                if px * px + py * py > hr * hr + (hx * hx + hy * hy) and False: continue
                if (px - hx) ** 2 + (py - hy) ** 2 > hr * hr: continue
                tot += 1
                lx, ly = px, py - y                           # into the upper disc frame (slide, then rotate)
                rx, ry = c_ * lx - s_ * ly, s_ * lx + c_ * ly
                ry -= CH_C; core = CH_L / 2 - CH_W / 2
                dy = max(0.0, abs(ry) - core)
                if rx * rx + dy * dy <= (CH_W / 2) ** 2: n += 1
        res.append(n / max(1, tot))
    return res
OV = [overlap(t) for t in TS]
B_CHAN.inputs["Emission Strength"].keyframe_insert("default_value", frame=1)
fcs = _fcs(M_CHAN.node_tree)
def bake_socket(sock_path, idx, vals):
    fc = fcs.find(sock_path, index=idx) if idx >= 0 else fcs.find(sock_path)
    fc.keyframe_points.clear(); fc.keyframe_points.add(len(vals)); co = []
    for i, v in enumerate(vals): co += [i + 1, v]
    fc.keyframe_points.foreach_set("co", co); fc.keyframe_points.foreach_set("interpolation", [1] * len(vals)); fc.update()
sp_str = f'nodes["{B_CHAN.name}"].inputs[{list(B_CHAN.inputs).index(B_CHAN.inputs["Emission Strength"])}].default_value'
bake_socket(sp_str, -1, [min(2.6, 4.0 * (a + b)) for a, b in OV])
ec = B_CHAN.inputs["Emission Color"]; ec.keyframe_insert("default_value", frame=1)
sp_col = f'nodes["{B_CHAN.name}"].inputs[{list(B_CHAN.inputs).index(ec)}].default_value'
mix = [clamp01(((a / (a + b)) - 0.5) * 2.4 + 0.5) if a + b > 1e-6 else 0.5 for a, b in OV]
for ch, (hot_c, cold_c) in enumerate(((1.0, 0.2), (0.25, 0.5), (0.15, 1.0))):
    bake_socket(sp_col, ch, [cold_c + (hot_c - cold_c) * m for m in mix])
BT = next(n for n in M_CERAMIC_T.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
for t_, v in [(0, 0.45), (cue("grit") - 0.3, 0.45), (cue("grit") - 0.15, 0.12), (cue("one4"), 0.12), (cue("one4") + 0.1, 0.45)]:
    BT.inputs["Alpha"].default_value = v; BT.inputs["Alpha"].keyframe_insert("default_value", frame=F(t_))
M_GRIT.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.25, 0.18, 0.1, 1)
# grit: a grain rides with the upper disc and scratches a groove across the lower disc (from the hot hole toward the outlet)
T_GR0, T_GR1 = cue("grain") - 0.1, cue("groove") + 0.2
GRAIN = sphere("DGrit", 1.4, M_GRIT, sub=2); GRAIN.scale = (1.2, 0.9, 0.7)
G0, G1 = Vector((DX - 3.4, 5.6, 0.25)), Vector((DX - 0.9, 1.4, 0.25))
bake_loc(GRAIN, lambda t: G0.lerp(G1, ease((t - cue("scratches")) / 1.2)))
windows(GRAIN, [(T_GR0, DUR)])
SCR = box("DScratch", -0.5, 0.5, 0, 1, -0.02, 0.06, M_SCRATCH); SCR.location = (G0.x, G0.y, 0.0)
SCR.rotation_euler = (0, 0, math.atan2(-(G1 - G0).x, (G1 - G0).y) + math.pi)
L_SCR = (G1 - G0).length
bake_scale(SCR, lambda t: (1, max(0.001, L_SCR * ease((t - cue("scratches")) / 1.2)), 1))
windows(SCR, [(cue("scratches") - 0.05, DUR)])
beads("DLeak", [Vector((G0.x - 1.0, G0.y + 2.0, 0.35)), G0 + Vector((0, 0, 0.1)), G1 + Vector((0, 0, 0.1)), Vector((DX + OUT[0], OUT[1], 0.2))], 6, 0.6, M_LEAKB,
      [(cue("water2") - 0.3, cue("the19"))], 9.0)

# =====================================================================================================
# (V) an old compression valve cut in half at 5x, x = VX: handle stem screws down, the rubber washer squashes on the brass seat, wears, leaks.
# =====================================================================================================
VX = 3000.0
half_tube("VBody", 9.0, 12.0, 0, 40, M_BRASS, loc=(VX, 0, 0))
half_tube("VSeat", 3.0, 9.0, 12, 15, M_BRASS, loc=(VX, 0, 0))
V_STEM = empty("VStemRig", (VX, 0, 0))
for nm, (r0, r1, z0, z1, m_) in {"VStem": (0.0, 2.5, 22, 60, M_CHROME), "VWasherCup": (0.0, 6.0, 19, 22, M_CHROME)}.items():
    o = half_tube(nm, r0, r1, z0, z1, m_); o.parent = V_STEM; o.matrix_parent_inverse = Matrix.Identity(4)
V_WASH = half_tube("VWasher", 0.0, 5.6, 0, 3.6, M_RUBBER, loc=(VX, 0, 15.4))
VSQ = [cue("squeezed"), cue("squeeze")]
def v_press(t): return max([0.0] + [1.0 - clamp01(abs(t - s_ - 0.25) / 0.35) for s_ in VSQ])
def v_wear(t): return 0.25 * ease((t - VSQ[0]) / 0.5) + 0.35 * ease((t - VSQ[1]) / 0.5)
bake_loc(V_STEM, lambda t: Vector((VX, 0, -1.2 * v_press(t) - 2.0 * v_wear(t))))
bake_loc(V_WASH, lambda t: Vector((VX, 0, 15.0)))
bake_scale(V_WASH, lambda t: (1.0 + 0.15 * v_press(t) + 0.1 * v_wear(t), 1.0, max(0.3, 1.0 - 0.35 * v_press(t) - 0.4 * v_wear(t))))
beads("VLeak", [Vector((VX - 8, 1, 4)), Vector((VX - 5, 1, 14.7)), Vector((VX + 5, 1, 14.7)), Vector((VX + 6, 1, 30)), Vector((VX + 12, 1, 38))], 5, 0.8, M_LEAKB,
      [(cue("out") - 0.2, cue("ceramic4") - 0.1)], 18.0)
box("VBack", VX - 300, VX + 300, 120, 124, -200, 300, M_BACK); box("VTable", VX - 300, VX + 300, -300, 120, -3, 0, M_BACK)

# a small handle cap pops off at "Pull" and falls on the counter (rigid)
T_SPILL = cue("pull") + 0.05
CAP = cyl("KCap", 0.7, 0.35, (0, 0, 0), M_CHROME, seg=20); CAP.location = (1.0, 27.0, K_TOP + 2.4)
fx.rigid([CAP], passive=[CTR, BOWL], mass=0.005, friction=0.5, bounce=0.35)
windows(CAP, [(0, cue("is2"))])
try:
    CAP.rigid_body.kinematic = True; CAP.keyframe_insert("rigid_body.kinematic", frame=1)
    CAP.rigid_body.kinematic = False; CAP.keyframe_insert("rigid_body.kinematic", frame=F(T_SPILL)); linearize(CAP)
except Exception as e: print("[fx] cap kinematic key skipped", e)

# =====================================================================================================
# world + lights
# =====================================================================================================
fx.hdri("interior", strength=0.5, show_background=False)
area("KKey", (-60, -110, 190), 140, 1.4e5, (1.0, 0.95, 0.9), (0, 15, 95))
area("KFill", (90, -80, 130), 100, 5.0e4, (0.8, 0.88, 1.0), (0, 15, 95))
area("KTop", (0, 10, 240), 160, 8.0e4, (1.0, 0.97, 0.92), (0, 15, 88))
area("KRim", (0, 45, 140), 60, 2.0e4, (0.9, 0.95, 1.0), (0, 20, 100))
area("XKey", (XX - 160, -260, 160), 240, 2.5e5, (1.0, 0.94, 0.86), (XX, 0, 20))
area("XFill", (XX + 200, -200, 20), 200, 1.0e5, (0.75, 0.85, 1.0), (XX, 0, 20))
area("DKey", (DX - 40, -60, 120), 120, 6.0e4, (1.0, 0.96, 0.9), (DX, 0, 0))
area("DUnder", (DX, 0, -30), 60, 3.0e3, (1.0, 1.0, 1.0), (DX, 0, 0))
area("VKey", (VX - 150, -220, 140), 200, 1.6e5, (1.0, 0.94, 0.86), (VX, 0, 20))
area("VFill", (VX + 180, -160, 20), 160, 6.0e4, (0.75, 0.85, 1.0), (VX, 0, 20))
fx.glare(threshold=1.0, strength=0.35, size=7)

# =====================================================================================================
# camera (shots: (t, loc, target, lens[, "cut"]))
# =====================================================================================================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
TGT = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(TGT)
tc_ = cam.constraints.new("TRACK_TO"); tc_.target = TGT; tc_.track_axis = "TRACK_NEGATIVE_Z"; tc_.up_axis = "UP_Y"
cam_d.clip_start = 0.3; cam_d.clip_end = 60000
c = cue
KC = (0, 5, CZ + 2)
SHOTS = [
    (0.0, (13, -15, CZ + 21), (0, 14, CZ + 9), 32),                                           # hook: the faucet, a drip falls
    (c("it") - 0.15, (11, -12, CZ + 19), (0, 14, CZ + 9), 32),
    (c("it") - 0.15, (DX, -16, 58), (DX, 0, 0), 34, "cut"),                                   # D: one plate slides across another
    (c("and") - 0.15, (DX, -14, 52), (DX, 0, 0), 34),
    (c("and") - 0.15, (9, -14, CZ + 10), (0, 5, CZ + 6), 40, "cut"),                         # K: the drip close, 3,000 gallons
    (c("pull") - 0.3, (8, -12, CZ + 9), (0, 5, CZ + 6), 42),
    (c("pull") - 0.3, (14, -12, CZ + 27), (0, 30, CZ + 18), 32, "cut"),                       # K: handle off, dome off, cartridge up
    (c("inside") - 0.35, (13, -8, CZ + 31), (0, 30, CZ + 22), 32),
    (c("inside") - 0.35, (XX + 35, -150, 50), (XX, 0, 24), 30, "cut"),                         # X: the cartridge cut in half
    (c("so") - 0.2, (XX + 14, -70, 24), (XX, 0, 20), 34),                                     # the disc interface
    (c("the3") - 0.3, (XX + 10, -62, 23), (XX, 0, 20), 34),
    (c("the3") - 0.3, (DX, -16, 56), (DX, 0, 0), 34, "cut"),                                   # D: lower disc, hot + cold holes, the channel
    (c("lift") - 0.25, (DX, -14, 52), (DX, 0, 0), 34),
    (c("lift") - 0.25, (30, -26, CZ + 30), (0, 24, CZ + 14), 30, "cut"),                       # K: lift the lever
    (c("the6") - 0.2, (28, -24, CZ + 28), (0, 24, CZ + 14), 30),
    (c("the6") - 0.2, (DX, -13, 50), (DX, 0, 0), 34, "cut"),                                   # D: channel over the holes, swing left / right, mix
    (c("and7") - 0.2, (DX, -12, 47), (DX, 0, 0), 34),
    (c("and7") - 0.2, (XX + 25, -130, 5), (XX, 0, 5), 30, "cut"),                              # X: water drops down the outlet
    (c("to") - 0.2, (XX + 22, -120, 2), (XX, 0, 2), 30),
    (c("to") - 0.2, (26, -42, CZ + 22), (0, 4, CZ - 2), 30, "cut"),                            # K: the stream into the bowl, lever down
    (c("solid") - 0.2, (24, -38, CZ + 20), (0, 4, CZ - 2), 30),
    (c("solid") - 0.2, (DX, -13, 50), (DX, 0, 0), 34, "cut"),                                  # D: solid ceramic covers both holes
    (c("older") - 0.25, (DX, -12, 48), (DX, 0, 0), 34),
    (c("older") - 0.25, (VX + 24, -80, 28), (VX, 0, 17), 30, "cut"),                           # V: the old washer valve
    (c("ceramic4") - 0.25, (VX + 18, -62, 22), (VX, 0, 16), 32),
    (c("ceramic4") - 0.25, (XX + 12, -58, 23), (XX, 0, 20), 35, "cut"),                        # X: ceramic barely wears
    (c("so2") - 0.25, (XX + 8, -52, 22), (XX, 0, 20), 36),
    (c("so2") - 0.25, (9, -14, CZ + 10), (0, 5, CZ + 6), 40, "cut"),                          # K: still drips
    (c("grit") - 0.15, (8, -12, CZ + 9), (0, 5, CZ + 6), 42),
    (c("grit") - 0.15, (DX - 3, -12, 30), (DX - 3, -2, 0), 34, "cut"),                          # D close: the grain scratches a groove
    (c("and11") - 0.25, (DX - 3, -10, 26), (DX - 3, -2, 0), 34),
    (c("and11") - 0.25, (XX + 28, -72, 8), (XX + 6, 0, 9), 32, "cut"),                          # X: the seals under the cartridge wear
    (c("water2") - 0.25, (XX + 24, -66, 8), (XX + 6, 0, 9), 32),
    (c("water2") - 0.25, (DX - 2, -13, 34), (DX - 2, -2, 0), 34, "cut"),                        # D: water sneaks along the groove
    (c("one4") - 0.2, (DX - 2, -12, 31), (DX - 2, -2, 0), 34),
    (c("one4") - 0.2, (8, -12, CZ + 9), (0, 5, CZ + 6), 42, "cut"),                           # K: one drop at a time
    (c("the19") - 0.25, (8, -11, CZ + 9), (0, 5, CZ + 6), 42),
    (c("the19") - 0.25, (14, -10, CZ + 30), (0, 30, CZ + 21), 32, "cut"),                       # K: a whole new cartridge drops in
    (c("is2") - 0.3, (13, -10, CZ + 27), (0, 30, CZ + 18), 32),
    (c("is2") - 0.3, (22, -40, CZ + 26), (0, 18, CZ + 8), 30, "cut"),                           # CTA: slow pull back
    (DUR, (34, -70, CZ + 36), (0, 18, CZ + 8), 30),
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
else: fx.bake_rigid(max(1, F(T_SPILL) - 3), FRAMES)
if FLUID_BAKE: fx.bake_fluid(FL_DOM)
else: print("[fx] bake_fluid deferred to the laptop (--bake-fluid): the stream into the bowl at ~42-45 s; cloud stills use the glass stream")

# ================= export =================
def chan_c(t):
    y, th = up_pose(t); return Vector((DX - math.sin(th) * CH_C, y + math.cos(th) * CH_C, 2.2))
AP = {"k_handle": (0, 22, K_TOP + 1.5), "k_cart": (0, 30, K_TOP + 6.5), "k_spout": (TIP.x, TIP.y, TIP.z), "k_dome": (0, 30, K_TOP + 13),
      "x_upper": (XX - 9, -0.5, 22), "x_lower": (XX + 9, -0.5, 18), "x_seals": (XX + 14, -0.5, 9), "x_stem": (XX + 2, -0.5, 50), "x_hot": (XX - 6.5, 0, 10), "x_cold": (XX + 6.5, 0, 10),
      "x_out": (XX, 0, -10), "d_hot": (DX + HOT[0], HOT[1], 0), "d_cold": (DX + COLD[0], COLD[1], 0), "d_out": (DX + OUT[0], OUT[1], 0), "d_chan": chan_c,
      "d_grit": lambda t: GRAIN.matrix_world.translation.copy(), "d_groove": (G0.x + 0.4 * (G1 - G0).x, G0.y + 0.4 * (G1 - G0).y, 0.1),
      "v_washer": (VX + 4, -0.5, 16.5), "v_seat": (VX + 7, -0.5, 13.5)}
anchors = {k: [] for k in AP}
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr); t = (fr - 1) / FPS
    for k, p_ in AP.items():
        p = world_to_camera_view(scene, cam, Vector(p_(t) if callable(p_) else p_))
        anchors[k].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
T_IMP = math.sqrt(2 * SZB / GZ)
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4], "drips": [round(x + T_IMP, 3) for x in DRIP_T], "strip": [round(c("off"), 3), round(c("and2"), 3), round(c("sits"), 3)],
          "new_cart": round(c("cartridge3") + 0.35, 3), "lever_up": round(c("lift"), 3), "lever_down": round(c("push"), 3), "flow": [round(c("channel2"), 3), round(c("covers2"), 3)],
          "squeeze": [round(x + 0.25, 3) for x in VSQ], "grit": round(c("scratches"), 3), "spill": round(T_SPILL, 3), "demo": round(c("slides"), 3)}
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
