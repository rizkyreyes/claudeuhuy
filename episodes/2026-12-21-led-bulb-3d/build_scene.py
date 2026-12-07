# What is inside an LED bulb and why it dies early (3d-114): "Most LED bulbs don't die because the light burns out. They die because a tiny part hidden in the base slowly cooks."
# Sets (1 unit = 1 cm): (B) giant A19 LED bulb cutaway at x = 0 on a studio table (back halves + front halves that fall away; driver board + electrolytic capacitor,
#   aluminium LED board with 12 packages, fins, AC/DC/heat beads, thermometer); (W) whole giant bulb + an old incandescent at x = 600; (M) one LED package at macro
#   scale cut in half at x = 2000 (blue die, yellow phosphor, rays); (K) the electrolytic capacitor cut in half at x = 4000 (foil + paper, cyan liquid that boils off,
#   thermometer + LIFE bar); (R) a hallway ceiling at real scale with a closed glass dome fixture at x = 8000. Generic parts, no brand, no numerals, no people.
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
random.seed(114)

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

# ---------- materials ----------
M_TABLE = pbr("wood_table_001", 1.0, 0.25, "Table", bright=0.45)
M_BACK = mat("StudioBack", (0.03, 0.035, 0.045), 0.8)[0]
def alu(name, rgb=(0.80, 0.81, 0.83), emit_rgb=ORANGE):
    """Brushed aluminium (no clean aluminium scan on Poly Haven: every metal there is rusty/painted): stretched noise drives roughness."""
    m, b = mat(name, rgb, 0.3, 1.0, emit_rgb=emit_rgb)
    nt = m.node_tree; N = nt.nodes; Lk = nt.links
    tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (0.4, 0.4, 18.0)
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 6.0; nz.inputs["Detail"].default_value = 8.0
    mr = N.new("ShaderNodeMapRange"); mr.inputs["To Min"].default_value = 0.2; mr.inputs["To Max"].default_value = 0.42
    Lk.new(tc.outputs["Object"], mp.inputs["Vector"]); Lk.new(mp.outputs["Vector"], nz.inputs["Vector"]); Lk.new(nz.outputs["Fac"], mr.inputs["Value"])
    Lk.new(mr.outputs["Result"], b.inputs["Roughness"])
    try: b.inputs["Anisotropic"].default_value = 0.5
    except Exception: pass
    return m, b
M_ALU, _ = alu("Aluminium")                                                   # body
M_ALUB, B_ALUB = alu("AluHeat", (0.78, 0.79, 0.80))                           # LED board: glows with heat
M_FINS, B_FINS = alu("FinHeat", (0.76, 0.77, 0.79))                           # fins: glow with heat
M_SHELL = mat("ScrewShell", (0.80, 0.80, 0.78), 0.22, 1.0)[0]
M_INSUL = mat("BlackGlass", (0.015, 0.015, 0.017), 0.15)[0]
M_NECK, B_NECK = mat("NeckPlastic", (0.90, 0.89, 0.86), 0.45, emit_rgb=ORANGE)
M_DOME, B_DOME = mat("Diffuser", (0.96, 0.95, 0.92), 0.55, emit_rgb=(1.0, 0.88, 0.70))
B_DOME.inputs["Transmission Weight"].default_value = 0.65
try: B_DOME.inputs["Subsurface Weight"].default_value = 0.3
except Exception: pass
M_PCB = mat("DriverPCB", (0.08, 0.30, 0.14), 0.45)[0]
M_PCBW = mat("LEDMask", (0.92, 0.92, 0.90), 0.4)[0]
M_PKG = mat("LEDPackage", (0.95, 0.95, 0.93), 0.35)[0]
M_CHIP, B_CHIP = mat("LEDChip", (1.0, 0.70, 0.06), 0.35, emit_rgb=(1.0, 0.68, 0.12))
M_CAPS, B_CAPS = mat("CapSleeve", (0.07, 0.12, 0.38), 0.35, emit_rgb=(1.0, 0.35, 0.12))
M_CAPT = mat("CapTop", (0.80, 0.81, 0.83), 0.25, 1.0)[0]
M_BLK = mat("Component", (0.03, 0.03, 0.035), 0.4)[0]
M_COPPER = mat("Copper", (0.85, 0.45, 0.25), 0.3, 1.0)[0]
M_FERR = mat("Ferrite", (0.12, 0.12, 0.13), 0.6)[0]
M_RES = mat("Resistor", (0.75, 0.62, 0.42), 0.5)[0]
M_LEADS = mat("Leads", (0.82, 0.82, 0.84), 0.25, 1.0)[0]
M_WRED = mat("WireRed", (0.75, 0.08, 0.06), 0.4)[0]
M_WBLK = mat("WireBlack", (0.03, 0.03, 0.03), 0.4)[0]
M_SOLDER = mat("Solder", (0.75, 0.76, 0.78), 0.2, 1.0)[0]
M_AC, _ = emat("ACBead", CYAN, 4.0)
M_DC, _ = emat("DCBead", GOLD, 4.0)
M_HEAT, _ = emat("HeatBead", (1.0, 0.42, 0.12), 5.0)
M_BLUE, B_BLUE = emat("BlueRay", (0.25, 0.45, 1.0), 6.0)
M_YEL, _ = emat("YellowRay", (1.0, 0.85, 0.25), 6.0)
M_WHITEG, B_WHITEG = emat("WhiteGlow", (1.0, 0.97, 0.92), 0.0)
M_DIE, B_DIE = mat("BlueDie", (0.10, 0.16, 0.45), 0.2, emit_rgb=(0.25, 0.45, 1.0))
M_PHOS, B_PHOS = mat("Phosphor", (1.0, 0.82, 0.18), 0.5, emit_rgb=(1.0, 0.82, 0.25))
B_PHOS.inputs["Transmission Weight"].default_value = 0.35
M_GOLDW = mat("BondWire", (1.0, 0.76, 0.33), 0.2, 1.0)[0]
M_FOIL = mat("Foil", (0.86, 0.87, 0.89), 0.2, 1.0)[0]
M_PAPER = mat("Paper", (0.45, 0.32, 0.20), 0.7)[0]
M_LIQ, B_LIQ = mat("Electrolyte", CYAN, 0.1, emit_rgb=CYAN, alpha=0.45)
M_RUBBER = mat("Rubber", (0.02, 0.02, 0.02), 0.8)[0]
M_THGL, _ = glass("ThermoGlass", (0.95, 0.97, 1.0), 0.05)
M_THF, _ = emat("ThermoFill", RED, 4.0)
M_TICK, _ = emat("BoilTick", CYAN, 5.0)
M_LIFE, _ = emat("LifeBar", GOLD, 4.0)
M_LIFEBG = mat("LifeBack", (0.05, 0.05, 0.06), 0.6)[0]
M_PLASTER = pbr("white_plaster_02", 1.0, 0.05, "Ceiling", bright=1.8)
M_WALL = pbr("painted_plaster_wall", 1.0, 0.2, "Wall")
M_FLOOR = pbr("wood_floor", 1.0, 0.2, "Floor")
M_TRIM = mat("Trim", (0.93, 0.93, 0.91), 0.35)[0]
M_FIXT = mat("FixtureBase", (0.70, 0.66, 0.60), 0.3, 1.0)[0]
M_BOWL, B_BOWL = glass("DomeGlass", (0.97, 0.97, 0.95), 0.35); B_BOWL.inputs["Emission Color"].default_value = (1.0, 0.86, 0.66, 1)
M_BRASS = mat("Finial", (0.80, 0.62, 0.32), 0.25, 1.0)[0]
M_INCG, _ = glass("IncGlass", (1.0, 0.98, 0.95), 0.03)
M_FIL, B_FIL = emat("Filament", (1.0, 0.55, 0.18), 30.0)
M_DUST = mat("Dust", (0.35, 0.33, 0.30), 0.9)[0]

# ---------- LED light timeline (shared by every bulb instance): on / pulse / flicker / dark / back on ----------
c = cue
T_DARK = c("dark")
FLICK = [(c("flicker") - 0.05, 1.0), (c("flicker") + 0.05, 0.1), (c("flicker") + 0.16, 0.9), (c("flicker") + 0.24, 0.05), (c("flicker") + 0.42, 0.8),
         (c("or") + 0.05, 0.08), (c("or") + 0.2, 0.6), (c("just") - 0.05, 0.05), (c("just") + 0.15, 0.45), (c("goes") + 0.05, 0.05), (c("goes") + 0.2, 0.3), (T_DARK, 0.0)]
LIGHT = [(0, 1.0), (c("squares") - 0.1, 1.0), (c("squares") + 0.1, 1.8), (c("squares") + 0.6, 1.0)] + FLICK + [(c("how") - 0.15, 0.0), (c("how") + 0.5, 1.0), (DUR, 1.0)]
def light_keys(scale): return [(t, v * scale) for t, v in LIGHT]
glow(B_CHIP, light_keys(0.8))
glow(B_DOME, light_keys(0.35))

# =====================================================================================================
# the bulb (A19, real mm = units at scale 1.0 -> giant). Built as back half (y >= 0, the cut face looks at -y) + front half.
# =====================================================================================================
def thread_prof(r_in, r_out, z0, z1, pitch=3.6, amp=0.9, steps=60):
    outer = [(r_out + amp * math.sin(2 * math.pi * (z0 + (z1 - z0) * k / steps) / pitch), z0 + (z1 - z0) * k / steps) for k in range(steps + 1)]
    return outer + [(r_in, z1), (r_in, z0)]
BODY_R = lambda z: 16 + (27 - 16) * clamp01((z - 36) / 26) ** 0.8
PROF = {
    "Contact": ([(0.01, 0), (4.5, 0), (4.5, 2.5), (0.01, 2.5)], M_SOLDER),
    "Insul": ([(3.0, 2.5), (10.0, 2.5), (12.5, 6.0), (3.0, 6.0)], M_INSUL),
    "Shell": (thread_prof(12.2, 13.0, 6.0, 28.0), M_SHELL),
    "Neck": ([(12.6, 27.5), (15.0, 27.5), (16.2, 36.5), (14.6, 36.5)], M_NECK),
    "Body": ([(BODY_R(z), z) for z in range(36, 63, 2)] + [(27.0, 62.0), (27.0, 66.5), (25.0, 66.5), (25.0, 62.0)] + [(BODY_R(z) - 1.8, z) for z in range(62, 35, -2)], M_ALU),
    "Dome": ([(25.6 + 0.0, 66.0)] + [(30 * math.sin(a), 82 - 30 * math.cos(a)) for a in [math.radians(d) for d in range(58, 181, 6)]][::1]
             + [(29.4 * math.sin(a), 82 - 29.4 * math.cos(a)) for a in [math.radians(d) for d in range(180, 57, -6)]] + [(24.9, 66.0)], M_DOME),
}
# fix the dome profile: outer arc from the collar up over the top to the axis, then back on the inside
def dome_prof():
    o = [(30 * math.sin(math.radians(d)), 82 - 30 * math.cos(math.radians(d))) for d in range(58, 181, 4)]
    i = [(29.3 * math.sin(math.radians(d)), 82 - 29.3 * math.cos(math.radians(d))) for d in range(180, 57, -4)]
    return [(25.4, 66.0)] + o + i + [(24.8, 66.0)]
PROF["Dome"] = (dome_prof(), M_DOME)
FIN_A = [math.radians(15 + 30 * k) for k in range(12)]
def build_bulb(px, origin, scale=1.0, flip=False, cut=True):
    """Returns dict: root empty, back parts, front parts (list), internals. cut=False -> one piece per part (whole)."""
    root = empty(px + "Root", origin); root.scale = (scale, scale, scale)
    if flip: root.rotation_euler = (math.pi, 0, 0)
    out = {"root": root, "front": {}, "back": {}}
    for nm, (prof, m_) in PROF.items():
        if cut:
            out["back"][nm] = lathe(f"{px}{nm}B", prof, m_, 0.0, math.pi, 36, root)
            out["front"][nm] = lathe(f"{px}{nm}F", prof, m_, math.pi, 2 * math.pi, 36, root)
        else:
            out["back"][nm] = lathe(f"{px}{nm}", prof, m_, 0, 2 * math.pi, 48, root)
    for k, a in enumerate(FIN_A):
        bm = bmesh.new()
        prof = [(BODY_R(z) - 0.5, z) for z in (37, 61)] + [(BODY_R(61) + 3.2, 60), (BODY_R(40) + 2.2, 40)]
        v = []
        for (r, z) in prof:
            for s_ in (-0.6, 0.6):
                v.append(bm.verts.new((r * math.cos(a) - s_ * math.sin(a), r * math.sin(a) + s_ * math.cos(a), z)))
        for f in [(0, 2, 4, 6), (1, 7, 5, 3), (0, 1, 3, 2), (2, 3, 5, 4), (4, 5, 7, 6), (6, 7, 1, 0)]:
            bm.faces.new([v[i] for i in f])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        fo = mesh_obj(f"{px}Fin{k}", bm, M_FINS, root)
        (out["back"] if (math.sin(a) > 0 or not cut) else out["front"])[f"Fin{k}"] = fo
    # LED board + 12 packages
    out["board"] = cyl(px + "LEDBoard", 23.5, 1.6, (0, 0, 62.8), M_ALUB, root, seg=48)
    cyl(px + "LEDMask", 23.0, 0.2, (0, 0, 63.7), M_PCBW, root, seg=48)
    chips = []
    for k, (x, y, _) in enumerate(ring_pts(0, 0, 0, 15.5, 9, 0.2) + ring_pts(0, 0, 0, 6.0, 3, 0.9)):
        box(f"{px}Pkg{k}", x - 1.75, x + 1.75, y - 1.4, y + 1.4, 63.8, 64.9, M_PKG, root, bevel=0.15)
        chips.append(box(f"{px}Chip{k}", x - 1.3, x + 1.3, y - 1.0, y + 1.0, 64.9, 65.0, M_CHIP, root))
    out["chips"] = chips
    # driver board + parts (in front of the board: y < 3)
    box(px + "PCB", -9, 9, 3.0, 4.6, 7.5, 58, M_PCB, root, bevel=0.2)
    parts = []
    parts.append(cyl(px + "Cap", 4.0, 13.0, (-4.2, -1.2, 46.5), M_CAPS, root, seg=32))
    parts.append(cyl(px + "CapTop", 3.85, 0.3, (-4.2, -1.2, 53.1), M_CAPT, root, seg=32))
    parts.append(box(px + "Bridge", 1.5, 7.5, -1.0, 3.0, 13, 18.5, M_BLK, root, bevel=0.3))
    parts.append(cyl(px + "Inductor", 3.0, 5.0, (4.3, 0.4, 30.5), M_COPPER, root, seg=24, axis="Y"))
    parts.append(box(px + "IC", -7.0, -2.0, 1.5, 3.0, 25.5, 29.5, M_BLK, root, bevel=0.15))
    parts.append(cyl(px + "Res1", 1.0, 5.0, (-3.0, 1.8, 20.5), M_RES, root, seg=12, axis="X"))
    parts.append(cyl(px + "Res2", 1.0, 5.0, (4.0, 1.8, 37.5), M_RES, root, seg=12, axis="X"))
    for k, xx in enumerate((-5.6, -2.8)):
        cyl(f"{px}CapLeg{k}", 0.3, 2.0, (xx, 1.0, 39.0), M_LEADS, root, seg=8)
    for dz in (0, 2.5): cyl(f"{px}IndCap{dz}", 3.3, 0.6, (4.3, -2.2 + dz, 30.5), M_FERR, root, seg=24, axis="Y")
    out["parts"] = parts
    curve_obj(px + "WireIn1", [(0, 0, 2.5), (-1, 1.0, 5.5), (-2.5, 2.2, 8.5)], 0.55, M_WRED, root)
    curve_obj(px + "WireIn2", [(12.0, 1.5, 15.0), (9.5, 1.8, 12.0), (6.5, 2.2, 9.0)], 0.55, M_WBLK, root)
    curve_obj(px + "WireOut1", [(5.0, 2.4, 57.5), (5.5, 1.5, 60.0), (5.5, 1.5, 62.0)], 0.5, M_WRED, root)
    curve_obj(px + "WireOut2", [(-5.0, 2.4, 57.5), (-5.5, 1.5, 60.0), (-5.5, 1.5, 62.0)], 0.5, M_WBLK, root)
    return out

# ---- (B) giant cutaway bulb at the origin, standing on the studio table ----
BB = build_bulb("B", (0, 0, 0.0))
box("Table", -500, 1300, -500, 600, -4, 0, M_TABLE)
box("Backdrop", -900, 1700, 600, 610, -50, 900, M_BACK)
DUSTI = sphere("DustSpeck", 0.25, M_DUST, (0, 0, -500), sub=1)
fx.scatter(bpy.data.objects["Table"], DUSTI, density=0.004, scale_min=0.4, scale_max=1.6, seed=7)
# the capacitor glows red-orange when it "cooks" / in the boiling beat / when it dries out; it bulges at the failure
glow(B_CAPS, [(0, 0.0), (c("slowly"), 0.0), (c("cooks") + 0.3, 3.0), (c("under") - 0.2, 3.0), (c("under"), 0.0), (c("hotter") - 0.6, 0.0), (c("water"), 3.5),
              (c("and4") - 0.1, 3.5), (c("and4"), 0.0), (c("the13") - 0.05, 2.0), (c("dries2") + 0.2, 5.0), (c("and5"), 0.0), (DUR, 0.0)])
CAPTOP = set_origin(bpy.data.objects["BCapTop"], (-4.2, -1.2, 53.0))
CT0 = CAPTOP.location.copy()
bake_loc(CAPTOP, PW([(0, CT0), (c("dries2") - 0.1, CT0), (c("dries2") + 0.3, CT0 + Vector((0, 0, 0.8))), (DUR, CT0 + Vector((0, 0, 0.8)))]))
bake_scale(CAPTOP, PW([(0, (1, 1, 1)), (c("dries2") - 0.1, (1, 1, 1)), (c("dries2") + 0.3, (0.92, 0.92, 4.0)), (DUR, (0.92, 0.92, 4.0))]))
# driver parts pop on one by one at "packed ... driver"
P_T = [c("into") + 0.1 * k for k in range(len(BB["parts"]))]
for o, t0 in zip([o for o in BB["parts"] if o.name != "BCapTop"], P_T):
    set_origin(o)
    bake_scale(o, lambda t, t0=t0: (lambda s: (s, s, s))(1.0 if t < t0 - 0.05 else (1.0 + 0.25 * math.sin(math.pi * clamp01((t - t0) / 0.35)))))
# front shells: slide toward the camera, then fall onto the table (rigid). The dome front lifts off at "dome".
T_REV = c("they") + 0.1
FRONT = [o for k, o in BB["front"].items() if k != "Dome"]
for o in FRONT:
    o.parent = None; o.matrix_world = Matrix.Translation((0, 0, 0)) @ Matrix.Identity(4)
    key(o, "location", 1, (0, 0, 0)); key(o, "location", F(T_REV), (0, 0, 0)); key(o, "location", F(T_REV + 0.35), (-78, -30, 2.0))
fx.rigid(FRONT, passive=[bpy.data.objects["Table"]], mass=0.05, friction=0.7, bounce=0.15)
for o in FRONT:
    try:
        o.rigid_body.kinematic = True; o.keyframe_insert("rigid_body.kinematic", frame=1)
        o.keyframe_insert("rigid_body.kinematic", frame=F(T_REV + 0.35))
        o.rigid_body.kinematic = False; o.keyframe_insert("rigid_body.kinematic", frame=F(T_REV + 0.38)); linearize(o)
    except Exception as e: print("[fx] front shell kinematic key skipped", e)
DOMEF = BB["front"]["Dome"]
bake_loc(DOMEF, PW([(0, (0, 0, 0)), (c("dome") - 0.15, (0, 0, 0)), (c("dome") + 0.5, (0, -30, 70)), (c("dome") + 0.9, (0, -60, 260)), (DUR, (0, -60, 260))]))
windows(DOMEF, [(0, c("dome") + 0.9)])
# AC beads shuffle back and forth in the input wires; DC beads flow steadily up to the LED board
P_AC1 = [Vector(p) for p in [(0, -0.6, 1.0), (0, -0.6, 2.5), (-1, 0.2, 5.5), (-2.5, 1.0, 8.5), (2.5, -1.2, 14.5)]]
P_AC2 = [Vector(p) for p in [(12.0, 0.6, 15.0), (9.5, 0.8, 12.0), (6.5, 1.0, 9.0), (5.0, -1.2, 14.5)]]
W_AC = [(c("but") - 0.2, c("packed") - 0.2), (c("it") - 0.2, c("and2") - 0.2)]
def ac_beads(name, pts, n):
    L = sum((pts[i + 1] - pts[i]).length for i in range(len(pts) - 1)); out = []
    for k in range(n):
        o = sphere(f"{name}{k}", 0.75, M_AC, sub=1); windows(o, W_AC)
        bake_loc(o, lambda t, k=k: path_pt(pts, clamp01(0.12 + 0.76 * k / max(1, n - 1) + 0.11 * math.sin(2 * math.pi * 2.0 * t))))
        out.append(o)
    return out
ac_beads("BAC1_", P_AC1, 7); ac_beads("BAC2_", P_AC2, 6)
P_DC = [Vector(p) for p in [(5.0, -1.4, 19.0), (5.0, -1.4, 36.0), (6.5, -1.4, 44.0), (6.5, -1.4, 55.0), (5.0, 1.5, 58.0), (5.5, 1.5, 62.0), (5.5, 0.0, 65.4), (12.0, 0.0, 65.4), (15.5, -3.0, 65.4)]]
beads("BDC", P_DC, 14, 0.75, M_DC, [(c("direct") - 0.25, c("and2") - 0.1), (c("but") + 0.4, c("packed") - 0.2)], 34.0)
# heat: beads from the chips into the board, down the body and out past the fins
HEAT_W = [(c("heat") - 0.05, c("engineers") - 0.2), (c("now") - 0.05, c("now") + 0.01)]
for k, a in enumerate([math.radians(d) for d in (20, 50, 80, 110, 140, 165)]):
    ca, sa = math.cos(a), math.sin(a)
    rr = [(15.5, 65.6), (17.0, 63.0), (24.0, 61.0), (BODY_R(52) + 0.5, 52), (BODY_R(44) + 3.0, 44), (BODY_R(44) + 14.0, 46), (BODY_R(44) + 26.0, 52)]
    pts = [(r * ca, r * sa - 3.0, z) for r, z in rr]
    beads(f"BHeat{k}_", pts, 7, 0.9, M_HEAT, [(c("heat") - 0.05, c("engineers") - 0.2)], 15.0)
glow(B_ALUB, [(0, 0.0), (c("aluminum") - 0.3, 0.0), (c("aluminum") + 0.2, 2.2), (c("engineers") - 0.2, 2.2), (c("engineers"), 0.0), (DUR, 0.0)])
glow(B_FINS, [(0, 0.0), (c("fins") - 0.3, 0.0), (c("fins") + 0.2, 1.8), (c("engineers") - 0.2, 1.8), (c("engineers"), 0.0), (DUR, 0.0)])
glow(B_NECK, [(0, 0.0), (c("the12") + 0.1, 0.0), (c("bakes") + 0.2, 2.5), (c("and5") + 1.0, 2.5), (T_DARK, 0.6), (c("thats2"), 0.0), (DUR, 0.0)])
ring_burst("BCant", (0, -3, 66), [c("cant")], R0=6, R1=40, dur=0.5, m_=M_REDRING, axis="Z")
# vapour puff from the capacitor vent at "dries2"
VENT = sphere("BVentEmitter", 1.5, M_CAPT, (-4.2, -1.2, 54.0), sub=1)
PM_V = fx.particles(VENT, "dust", F(c("dries2")), F(c("dries2") + 0.6), count=120)
try:
    ps_ = PM_V.particle_system.settings; ps_.particle_size = 0.35; ps_.normal_factor = 14.0; ps_.lifetime = 24; ps_.effector_weights.gravity = 0.0
    bpy.data.materials["fx_dust"].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.85, 0.85, 0.85, 1)
except Exception as e: print("[fx] vapour tweak skipped", e)
VENT.show_instancer_for_render = False; VENT.show_instancer_for_viewport = False
# thermometer beside the base (boiling beat)
def thermometer(px, x, y, z0, h, keys, tick_frac):
    cyl(px + "Tube", 2.4, h, (x, y, z0 + h / 2), M_THGL, seg=24)
    sphere(px + "Bulb", 3.6, M_THF, (x, y, z0 - 1.5), sub=2)
    fill = cyl(px + "Fill", 1.35, h, (0, 0, h / 2), M_THF, seg=16); fill.location = (x, y, z0)
    rig = empty(px + "FillRig", (x, y, z0)); fill.parent = rig; fill.location = (0, 0, 0)
    bake_scale(rig, lambda t: (1, 1, max(0.02, PW(keys)(t))))
    tk = torus(px + "Tick", 3.6, 0.45, M_TICK); tk.location = (x, y, z0 + h * tick_frac)
    return rig, tk
TH_B = thermometer("BTh", 34.0, -8.0, 8.0, 52.0, [(0, 0.25), (c("engineers"), 0.25), (c("boiling") + 0.2, 0.92), (DUR, 0.92)], 0.72)
for o in [bpy.data.objects[n] for n in ("BThTube", "BThBulb", "BThFill", "BThTick")]: windows(o, [(c("engineers") - 0.1, c("and4"))])

# ---- (W) whole giant bulb (CTA, warning) + an old incandescent for the comparison ----
WX = 600.0
WB = build_bulb("W", (WX, 0, 0.0), cut=False)
zrot(WB["root"], lambda t: 0.25 * t)
IX = WX + 95
incp = [(0.01, 0)] + [(9 + 5 * (z / 30), z) for z in range(0, 31, 5)] + [(14, 30)]
lathe("IncBase", thread_prof(10.5, 11.2, 0, 24), M_SHELL, 0, 2 * math.pi, 40).location = (IX, 0, 0)
gl = [(13.5, 24)] + [(30 * math.sin(math.radians(d)), 78 - 30 * math.cos(math.radians(d))) for d in range(40, 181, 5)] + \
     [(29.5 * math.sin(math.radians(d)), 78 - 29.5 * math.cos(math.radians(d))) for d in range(180, 39, -5)] + [(13.0, 24)]
IG = lathe("IncGlass", gl, M_INCG, 0, 2 * math.pi, 48); IG.location = (IX, 0, 0)
FIL = curve_obj("IncFilament", [(IX - 6, 0, 52), (IX - 3, 0, 60), (IX, 0, 57), (IX + 3, 0, 60), (IX + 6, 0, 52)], 0.35, M_FIL)
curve_obj("IncStem1", [(IX - 6, 0, 52), (IX - 2, 0, 30)], 0.3, M_LEADS); curve_obj("IncStem2", [(IX + 6, 0, 52), (IX + 2, 0, 30)], 0.3, M_LEADS)
W_INC = [(c("leds") - 0.3, c("but2"))]
for nm in ("IncBase", "IncGlass", "IncFilament", "IncStem1", "IncStem2"): windows(bpy.data.objects[nm], W_INC)
drift_beads("IncHeat", 26, (IX - 26, IX + 26, -26, 0, 40, 100), 60, M_HEAT, c("old") - 0.1, c("but2"), r=1.4, seed=3)
drift_beads("WLEDHeat", 4, (WX - 14, WX + 14, -20, 0, 60, 90), 40, M_HEAT, c("old") - 0.1, c("but2"), r=1.2, seed=4)
PT_W = point("WInside", (WX, 0, 80), 0, (1.0, 0.86, 0.66), 8)[1]
for t_, v in light_keys(9000.0): PT_W.energy = v; PT_W.keyframe_insert("energy", frame=F(t_))
PT_B = point("BInside", (0, -6, 78), 0, (1.0, 0.86, 0.66), 8)[1]
for t_, v in light_keys(1200.0): PT_B.energy = v; PT_B.keyframe_insert("energy", frame=F(t_))

# =====================================================================================================
# (M) one LED package at macro scale, cut in half (y >= 0): white cup, lead frame, blue die, bond wires, yellow phosphor
# =====================================================================================================
MX = 2000.0
box("MFloor", MX - 17.5, MX + 17.5, 0, 14, 0, 3, M_PKG, bevel=0.3)
box("MBackWall", MX - 17.5, MX + 17.5, 11, 14, 3, 12, M_PKG, bevel=0.3)
box("MWallL", MX - 17.5, MX - 13, 0, 11, 3, 12, M_PKG, bevel=0.2); box("MWallR", MX + 13, MX + 17.5, 0, 11, 3, 12, M_PKG, bevel=0.2)
box("MLeadL", MX - 18, MX - 2, 0, 14, -1.2, 0, M_LEADS); box("MLeadR", MX + 2, MX + 18, 0, 14, -1.2, 0, M_LEADS)
box("MDie", MX - 4, MX + 4, 0, 4, 3, 5, M_DIE, bevel=0.15)
glow(B_DIE, [(0, 0.0), (c("blue") - 0.1, 0.0), (c("blue") + 0.1, 8.0), (c("but") + 0.3, 8.0), (DUR, 8.0)])
curve_obj("MBond1", [(MX - 2.5, 2, 5), (MX - 6, 2, 9), (MX - 10, 2, 3.2)], 0.12, M_GOLDW)
curve_obj("MBond2", [(MX + 2.5, 2, 5), (MX + 6, 2, 9), (MX + 10, 2, 3.2)], 0.12, M_GOLDW)
PHOS = box("MPhosphor", MX - 13, MX + 13, 0, 11, 3, 11.2, M_PHOS)
glow(B_PHOS, [(0, 0.0), (c("yellow2") - 0.1, 0.0), (c("phosphor") + 0.2, 1.1), (DUR, 1.1)])
set_origin(PHOS, (MX, 0, 3))
bake_scale(PHOS, PW([(0, (1, 1, 0.02)), (c("under2") - 0.05, (1, 1, 0.02)), (c("yellow2") + 0.3, (1, 1, 1)), (DUR, (1, 1, 1))]))
box("MBack", MX - 400, MX + 400, 140, 144, -200, 300, M_BACK); box("MTable", MX - 400, MX + 400, -200, 140, -4, -1.2, M_BACK)
rnd = random.Random(21)
for k in range(10):
    x = rnd.uniform(-3, 3)
    beads(f"MBlue{k}_", [(MX + x, 2.0, 5.2), (MX + x * 3, 2.0, 11.0), (MX + x * 5, 2.0, 34.0)], 1, 0.45, M_BLUE, [(c("blue") + 0.05 + 0.07 * k, c("but"))], 14.0)
for k in range(10):
    x = rnd.uniform(-11, 11); z = rnd.uniform(5, 10)
    beads(f"MYel{k}_", [(MX + x, 2.0, z), (MX + x * 1.4, 2.0, 34.0)], 1, 0.45, M_YEL, [(c("phosphor") + 0.05 + 0.08 * k, c("but"))], 12.0)
glow(B_WHITEG, [(0, 8.0), (DUR, 8.0)])
for k in range(14):
    x = rnd.uniform(-12, 12)
    beads(f"MWhite{k}_", [(MX + x, 2.0, 12.0), (MX + x * 1.6, 2.0, 40.0)], 1, 0.6, M_WHITEG, [(c("looks") - 0.1 + 0.05 * k, c("but"))], 11.0)

# =====================================================================================================
# (K) the electrolytic capacitor at giant scale, cut in half: can, sleeve, bung, rolled foil + paper, cyan liquid that boils off
# =====================================================================================================
KX = 4000.0
KR = empty("KRoot", (KX, 0, 0))
lathe("KCan", [(38.6, 12), (40, 12), (40, 112), (0.01, 112), (0.01, 110.8), (38.6, 110.8)], M_FOIL, 0, math.pi, 40, KR)
lathe("KSleeve", [(40.0, 11), (41.0, 11), (41.0, 113.2), (34, 113.2), (34, 112.2), (40.0, 112.2)], M_CAPS, 0, math.pi, 40, KR)
lathe("KBung", [(0.01, 0), (38.5, 0), (38.5, 12), (0.01, 12)], M_RUBBER, 0, math.pi, 40, KR)
for k, xx in enumerate((-12, 12)): cyl(f"KLead{k}", 1.4, 50, (xx, 4, -22), M_LEADS, KR, seg=12)
for k in range(8):
    r0 = 6 + 3.6 * k
    lathe(f"KFoil{k}", [(r0, 16), (r0 + 0.6, 16), (r0 + 0.6, 104), (r0, 104)], M_FOIL, 0, math.pi, 40, KR)
    lathe(f"KPaper{k}", [(r0 + 0.6, 16), (r0 + 1.8, 16), (r0 + 1.8, 104), (r0 + 0.6, 104)], M_PAPER, 0, math.pi, 40, KR)
LIQR = empty("KLiqRig", (KX, 0, 16))
LIQ = lathe("KLiquid", [(5, 0), (36, 0), (36, 88), (5, 88)], M_LIQ, 0.02, math.pi - 0.02, 40, LIQR)
LEV = PW([(0, 1.0), (c("dries") - 0.1, 1.0), (c("capacitor2") + 0.6, 0.45), (c("half"), 0.45), (c("half") + 0.3, 0.3), (DUR, 0.3)])
bake_scale(LIQR, lambda t: (1, 1, max(0.02, LEV(t))))
glow(B_LIQ, [(0, 0.6), (c("liquid") - 0.1, 0.6), (c("liquid") + 0.15, 2.4), (c("leds") - 0.2, 2.4), (c("and4"), 1.2), (DUR, 1.2)])
for k in range(2):
    x0 = -6 + 12 * k
    box(f"KVent{k}", x0 - 0.6, x0 + 0.6, 0, 30, 112.0, 113.4, M_BLK, KR)
drift_beads("KVapour", 18, (KX - 25, KX + 25, -6, 4, 114, 120), 70, M_AC, c("and4") + 0.2, c("every"), r=1.3, seed=8)
box("KBack", KX - 500, KX + 500, 200, 204, -100, 400, M_BACK); box("KTable", KX - 500, KX + 500, -200, 200, -52, -48, M_TABLE)
thermometer("KTh", KX + 72, -10.0, 10.0, 100.0, [(0, 0.35), (c("hotter2") - 0.1, 0.35), (c("hotter2") + 0.3, 0.6), (c("half") + 0.45, 0.6), (c("half") + 0.75, 0.85), (DUR, 0.85)], 0.5)
box("KLifeBack", KX - 84, KX - 66, -12, -8, 8, 112, M_LIFEBG, bevel=0.6)
LIFE = box("KLife", -6, 6, -12.8, -12.2, 0, 100, M_LIFE); LIFE.location = (KX - 75, 0, 10)
LV = PW([(0, 1.0), (c("half") - 0.1, 1.0), (c("half") + 0.3, 0.5), (c("half") + 0.75, 0.5), (c("half") + 1.05, 0.25), (DUR, 0.25)])
bake_scale(LIFE, lambda t: (1, 1, max(0.002, LV(t))))
for nm in ("KThTube", "KThBulb", "KThFill", "KThTick", "KLifeBack", "KLife"): windows(bpy.data.objects[nm], [(c("every") - 0.3, DUR)])
ring_burst("KHalf", (KX - 75, -14, 60), [c("half")], R0=6, R1=40, dur=0.5, m_=M_REDRING, axis="Y")

# =====================================================================================================
# (R) hallway ceiling at real scale with a closed glass dome fixture; the bulb points down inside it
# =====================================================================================================
RX = 8000.0
box("RCeiling", RX - 400, RX + 400, -400, 400, 250, 262, M_PLASTER)
box("RWallBack", RX - 400, RX + 400, 300, 312, 0, 250, M_WALL)
box("RWallL", RX - 312, RX - 300, -400, 312, 0, 250, M_WALL)
box("RCrown", RX - 300, RX + 400, 292, 300, 242, 250, M_TRIM); box("RCrownL", RX - 300, RX - 292, -400, 300, 242, 250, M_TRIM)
box("RFloor", RX - 400, RX + 400, -400, 400, -2, 0, M_FLOOR)
box("RDoor", RX + 80, RX + 170, 298, 300.5, 0, 205, M_TRIM, bevel=0.8)
box("RFrame", RX + 74, RX + 176, 297, 301, 205, 212, M_TRIM)
cyl("RPlate", 17.0, 1.6, (RX, 0, 249.2), M_FIXT, seg=48)
bowl = [(19.6, 248.4)] + [(22 * math.sin(math.radians(d)), 258 - 22 * math.cos(math.radians(d))) for d in range(63, -1, -3)] + \
       [(21.6 * math.sin(math.radians(d)), 258 - 21.6 * math.cos(math.radians(d))) for d in range(0, 64, 3)] + [(19.2, 248.4)]
bowl = [(r, z) for r, z in bowl]
RBOWLB = lathe("RBowlB", bowl, M_BOWL, 0, math.pi, 40); RBOWLB.location = (RX, 0, 0)
RBOWLF = lathe("RBowlF", bowl, M_BOWL, math.pi, 2 * math.pi, 40); RBOWLF.location = (RX, 0, 0)
cyl("RFinial", 1.2, 2.2, (RX, 0, 235.0), M_BRASS, seg=16)
RB = build_bulb("R", (RX, 0, 249.0), scale=0.1, flip=True, cut=False)
PT_R = point("RBulbLight", (RX, 0, 240.5), 0, (1.0, 0.85, 0.65), 3)[1]
for t_, v in light_keys(6.0e5): PT_R.energy = v; PT_R.keyframe_insert("energy", frame=F(t_))
glow(B_BOWL, light_keys(0.6))
for o_ in (RBOWLB, RBOWLF):
    try: o_.visible_shadow = False          # caustics are off: without this the glass would block the bulb's light from reaching the room
    except Exception as e: print("[fx] bowl shadow flag skipped", e)
W_RCLOSE = [(c("the12") - 0.05, c("the13") - 0.05)]
windows(RBOWLF, [(0, W_RCLOSE[0][0]), (W_RCLOSE[0][1], DUR)])
drift_beads("RHeat", 22, (RX - 13, RX + 13, -13, 2, 237, 243), 9, M_HEAT, c("the12") - 0.05, c("the13"), r=0.38, seed=12)

# =====================================================================================================
# world + lights
# =====================================================================================================
fx.hdri("studio", strength=0.25, show_background=False)
area("BKey", (-160, -240, 200), 220, 1.4e5, (1.0, 0.92, 0.82), (0, 0, 45))
area("BRim", (160, 220, 160), 200, 9.0e4, (0.70, 0.82, 1.0), (0, 0, 50))
area("BFill", (180, -200, 40), 160, 4.0e4, (0.75, 0.85, 1.0), (0, 0, 35))
area("WKey", (WX - 160, -260, 200), 220, 1.4e5, (1.0, 0.92, 0.82), (WX + 40, 0, 50))
area("WRim", (WX + 200, 240, 180), 220, 9.0e4, (0.70, 0.82, 1.0), (WX + 40, 0, 50))
area("MKey", (MX - 60, -90, 60), 60, 1.2e4, (1.0, 0.95, 0.9), (MX, 0, 6))
area("MFill", (MX + 70, -60, 20), 50, 5.0e3, (0.75, 0.85, 1.0), (MX, 0, 6))
area("KKey", (KX - 200, -280, 220), 240, 1.8e5, (1.0, 0.92, 0.82), (KX, 0, 60))
area("KRim", (KX + 220, 160, 200), 220, 9.0e4, (0.70, 0.82, 1.0), (KX, 0, 60))
area("RAmb", (RX - 200, -300, 120), 300, 6.0e5, (0.70, 0.80, 1.0), (RX, 100, 150))
fx.glare(threshold=1.0, strength=0.35, size=7)

# =====================================================================================================
# camera (shots: (t, loc, target, lens[, "cut"]))
# =====================================================================================================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
TGT = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(TGT)
tc_ = cam.constraints.new("TRACK_TO"); tc_.target = TGT; tc_.track_axis = "TRACK_NEGATIVE_Z"; tc_.up_axis = "UP_Y"
cam_d.clip_start = 0.5; cam_d.clip_end = 80000
SHOTS = [
    (0.0, (40, -330, 95), (0, 0, 58), 40),                                                    # hook: the glowing bulb on the table, pushing in
    (c("they") - 0.05, (25, -250, 70), (0, 0, 52), 40),
    (c("they") - 0.05, (30, -150, 40), (0, 0, 33), 34, "cut"),                                # the shells fall away, down to the base
    (c("under") - 0.3, (16, -100, 38), (0, 0, 36), 34),
    (c("under") - 0.3, (10, -110, 120), (0, 0, 64), 34, "cut"),                               # dome lifts off, look down on the board
    (c("each") - 0.3, (5, -60, 125), (0, 0, 64), 34),
    (c("each") - 0.3, (MX + 22, -95, 30), (MX, 0, 8), 34, "cut"),                             # M: the LED package, cut open
    (c("phosphor") - 0.2, (MX + 8, -70, 18), (MX, 0, 9), 36),
    (c("and"), (MX + 6, -78, 26), (MX, 0, 15), 34),
    (c("but") - 0.3, (60, -230, 60), (0, 0, 42), 34, "cut"),                                  # B wide: AC in the base, LEDs can't use it
    (c("packed") - 0.3, (40, -190, 50), (0, 0, 40), 34),
    (c("packed") - 0.3, (16, -80, 34), (0, 0, 32), 34, "cut"),                                # into the driver
    (c("it") - 0.3, (12, -70, 32), (0, 0, 32), 34),
    (c("it") - 0.3, (22, -125, 36), (0, 0, 34), 34, "cut"),                                   # AC in -> DC up
    (c("and2") - 0.3, (26, -135, 48), (0, 0, 46), 34),
    (c("and2") - 0.3, (-2, -42, 50), (-4.2, 0, 47), 40, "cut"),                               # the capacitor close-up
    (c("tiny2") - 0.3, (-4, -34, 48), (-4.2, 0, 47), 40),
    (c("tiny2") - 0.3, (KX + 150, -250, 190), (KX, 0, 58), 34, "cut"),                          # K: the can cut open
    (c("leds") - 0.3, (KX + 110, -230, 170), (KX, 0, 58), 34),
    (c("leds") - 0.3, (WX + 48, -340, 70), (WX + 48, 0, 52), 34, "cut"),                      # W: LED vs old bulb
    (c("but2") - 0.3, (WX + 48, -300, 66), (WX + 48, 0, 52), 34),
    (c("but2") - 0.3, (8, -52, 96), (0, 0, 64), 34, "cut"),                                   # B: heat at the chips
    (c("thats") - 0.2, (14, -70, 92), (0, 0, 60), 34),
    (c("aluminum") - 0.2, (60, -150, 70), (0, 0, 52), 34),                                    # pull out: board -> body -> fins -> out
    (c("engineers") - 0.3, (75, -175, 64), (6, 0, 50), 34),
    (c("engineers") - 0.3, (30, -125, 40), (14, 0, 38), 34, "cut"),                           # base + thermometer
    (c("and4") - 0.3, (24, -110, 38), (14, 0, 38), 34),
    (c("and4") - 0.3, (KX + 120, -260, 200), (KX, 0, 80), 34, "cut"),                          # K: liquid boils off
    (c("every") - 0.3, (KX + 90, -280, 185), (KX, 0, 80), 34),
    (c("every") - 0.3, (KX, -330, 80), (KX, 0, 60), 32, "cut"),                               # K wide: thermometer + life bar
    (c("now") - 0.3, (KX, -305, 76), (KX, 0, 60), 32),
    (c("now") - 0.3, (RX - 70, -150, 135), (RX, 0, 238), 36, "cut"),                         # R: hallway, dome on the ceiling
    (c("the12") - 0.3, (RX - 45, -105, 165), (RX, 0, 240), 38),
    (c("the12") - 0.3, (RX + 8, -62, 222), (RX, 0, 241), 34, "cut"),                          # R close: dome cut open, heat trapped
    (c("the13") - 0.3, (RX + 4, -52, 224), (RX, 0, 241), 34),
    (c("the13") - 0.3, (-1, -36, 52), (-4.2, 0, 50), 40, "cut"),                              # B: the capacitor dries out
    (c("and5") - 0.3, (-3, -32, 52), (-4.2, 0, 50), 40),
    (c("and5") - 0.3, (RX - 75, -160, 130), (RX, 0, 236), 34, "cut"),                        # R wide: flicker, dark
    (c("thats2") - 0.3, (RX - 68, -150, 136), (RX, 0, 237), 34),
    (c("thats2") - 0.3, (WX + 35, -230, 70), (WX, 0, 58), 36, "cut"),                         # W: the dead bulb turning
    (c("how") - 0.3, (WX + 20, -205, 66), (WX, 0, 58), 36),
    (DUR, (WX + 60, -330, 90), (WX, 0, 58), 34),                                              # CTA pull-out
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
print("[fx] fluid not used: the electrolyte is sealed inside the can (a keyed level + vapour beads reads better than Mantaflow here)")

# ================= export =================
AP = {"b_bulb": (0, 0, 100), "b_base": (12.5, -2, 18), "b_cap": (-4.2, -5.2, 50), "b_driver": (2, -1, 24), "b_board": (20, -2, 63.5), "b_chips": (8, -6, 65),
      "b_fins": (BODY_R(48) + 2.5, -3, 48), "b_therm": (34, -10, 8 + 52 * 0.72), "b_ac": (-2.5, 1.0, 9.0), "b_dc": (6.5, -1.4, 50),
      "w_led": (WX, 0, 100), "w_old": (IX, 0, 100),
      "m_die": (MX + 3, 0, 5), "m_phos": (MX - 9, 0, 9),
      "k_liquid": (KX - 20, 0, 50), "k_life": (KX - 75, -12.8, 85), "k_therm": (KX + 72, -12.4, 80),
      "r_dome": (RX, -20, 238), "r_base": (RX, -3, 247)}
anchors = {k: [] for k in AP}
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr)
    for k, p_ in AP.items():
        p = world_to_camera_view(scene, cam, Vector(p_))
        anchors[k].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4], "shells_fall": round(T_REV, 3), "dome_lift": round(c("dome") - 0.15, 3),
          "parts_pop": [round(x, 3) for x in P_T[:len(BB["parts"]) - 1]], "cant": round(c("cant"), 3), "half": round(c("half"), 3),
          "vapour": round(c("and4") + 0.2, 3), "cap_pop": round(c("dries2"), 3), "flicker": [round(t_, 3) for t_, v in FLICK if v <= 0.1],
          "dark": round(T_DARK, 3), "relight": round(c("how"), 3), "inc_on": round(c("leds") - 0.3, 3)}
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
