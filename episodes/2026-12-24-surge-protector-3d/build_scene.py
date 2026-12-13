# What a surge protector really does (3d-92): "Your surge protector has a part inside that's built to take the hit, and it wears out every time it does."
# Stations: (R) living room at the origin, real scale: TV on a cabinet, a tower PC, the surge protector on the floor (protected LED), wall outlet, night window
#   with lightning flashes; (X) the surge protector cut open at 5x, x = XX: hot / neutral / ground bus bars, outlet tabs, 3 plugs, the MOV disc between hot
#   and ground, gold power beads, red spike beads diverted through the disc to ground, char flakes (rigid); (XP) a plain power strip at 5x, x = XP: no disc;
# (D) the giant disc cut in half, x = DX: zinc-oxide grains between two electrodes, a path of grains that lights up, burned grains, a gold joule gauge;
# (H) a house cut open (dollhouse view), x = HX: pole + service line + lightning (sparks), panel, fridge (compressor), TV, AC condenser (fan), spikes as red beads;
# (P) the main panel at real scale, x = PX, with a whole-home surge protector. Generic parts, no brand, no numerals, no people. 1 unit = 1 cm.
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
random.seed(92)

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

M_OAK = pbr("wood_floor", 1.0, 0.2, "Oak")
M_WALL = pbr("painted_plaster_wall", 1.0, 0.12, "Plaster")
M_CAB = pbr("fine_grained_wood", 1.0, 0.15, "Cabinet")
M_BRICK = pbr("red_brick_03", 1.0, 0.3, "Brick")
M_PANEL = pbr("metal_plate", 1.0, 0.2, "PanelSteel", bright=1.3)
M_PLASTIC = mat("StripPlastic", (0.86, 0.86, 0.84), 0.45)[0]
M_PLASTIC_IN = mat("StripInside", (0.55, 0.56, 0.58), 0.6)[0]
M_BLACK = mat("PlugBlack", (0.025, 0.025, 0.028), 0.4)[0]
M_HOT = mat("BusHot", (0.85, 0.60, 0.25), 0.28, 1.0)[0]
M_NEU = mat("BusNeutral", (0.80, 0.81, 0.84), 0.28, 1.0)[0]
M_GND, B_GND = mat("BusGround", (0.72, 0.42, 0.25), 0.3, 1.0, emit_rgb=GREEN)
M_WIRE_G = mat("WireGreen", (0.10, 0.55, 0.20), 0.4)[0]
M_WIRE_W = mat("WireWhite", (0.90, 0.90, 0.88), 0.4)[0]
M_DISC, B_DISC = mat("MOVDisc", (0.10, 0.36, 0.95), 0.3, emit_rgb=RED)
M_LEG = mat("MOVLeg", (0.75, 0.75, 0.75), 0.25, 1.0)[0]
M_LED, B_LED = emat("LEDGreen", GREEN, 8.0)
M_TVBODY = mat("TVBody", (0.02, 0.02, 0.022), 0.15, 0.3)[0]
M_SCREEN, B_SCREEN = emat("TVScreen", (0.30, 0.55, 0.95), 2.0)
M_TOWER = mat("Tower", (0.07, 0.07, 0.08), 0.35, 0.5)[0]
M_NIGHT, B_NIGHT = emat("NightSky", (0.10, 0.14, 0.28), 0.8)
M_SPK, _ = emat("SpikeBead", RED, 3.0)
M_PWR, _ = emat("PowerBead", GOLD, 3.5)
M_GRAIN = mat("Grain", (0.22, 0.30, 0.46), 0.5)[0]
M_GRAINP, B_GRAINP = mat("GrainPath", (0.22, 0.30, 0.46), 0.5, emit_rgb=CYAN)
M_ELEC = mat("Electrode", (0.82, 0.83, 0.86), 0.2, 1.0)[0]
M_GAUGE, B_GAUGE = emat("Gauge", GOLD, 5.0)
M_GAUGEBG = mat("GaugeBack", (0.05, 0.05, 0.06), 0.6)[0]
M_WHITE = mat("Appliance", (0.92, 0.92, 0.90), 0.3)[0]
M_GREY = mat("ACGrey", (0.55, 0.56, 0.57), 0.4, 0.6)[0]
M_GRASS = mat("Grass", (0.16, 0.28, 0.10), 0.85)[0]
M_ROOF = mat("Roof", (0.18, 0.18, 0.2), 0.7)[0]
M_POLE = mat("Pole", (0.30, 0.22, 0.15), 0.8)[0]
M_BOLT, B_BOLT = emat("Lightning", (0.85, 0.9, 1.0), 40.0)
M_FAN, B_FAN = mat("Fan", (0.12, 0.12, 0.13), 0.4, 0.5)
M_COMP, B_COMP = mat("Compressor", (0.20, 0.20, 0.22), 0.5, 0.5, emit_rgb=RED)
M_BREAKER = mat("Breaker", (0.06, 0.06, 0.07), 0.4)[0]
M_SPD, B_SPD = mat("SPDBox", (0.80, 0.80, 0.78), 0.4, emit_rgb=GREEN)
M_CHAR = mat("Char", (0.03, 0.025, 0.02), 0.9)[0]
M_BACK = mat("StudioBack", (0.035, 0.04, 0.05), 0.8)[0]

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

# =====================================================================================================
# (R) living room at the origin, real scale: TV on a cabinet, a tower PC, the surge protector on the floor, the wall outlet, a night window.
# =====================================================================================================
box("RFloor", -260, 260, -200, 160, -2, 0, M_OAK)
RWALL = box("RWall", -260, 260, 150, 160, 0, 270, M_WALL)
cut_ = box("RWinCut", -200, -110, 140, 170, 90, 210, M_BLACK); cut_.hide_render = True; cut_.hide_viewport = True
bo = RWALL.modifiers.new("Window", "BOOLEAN"); bo.object = cut_; bo.operation = "DIFFERENCE"
box("RNight", -320, 0, 240, 242, 0, 400, M_NIGHT)
glow(B_NIGHT, [(0, 0.8), (0.08, 0.8), (0.12, 14.0), (0.22, 2.0), (0.3, 10.0), (0.45, 0.8), (DUR, 0.8)])
box("RBaseboard", -260, 260, 148.6, 150, 0, 9, M_WHITE)
box("RCabinet", -75, 75, 100, 145, 0, 52, M_CAB, bevel=0.6)
box("RTV", -62, 62, 126, 131, 62, 135, M_TVBODY, bevel=0.5)
box("RTVStand", -12, 12, 118, 138, 52, 62, M_TVBODY)
box("RScreen", -59, 59, 125.8, 126.0, 65, 132, M_SCREEN)
glow(B_SCREEN, [(0, 0.45), (DUR, 0.45)])
box("RTower", 80, 100, 100, 145, 0, 46, M_TOWER, bevel=0.6)
box("RTowerLED", 88, 92, 99.8, 100, 40, 41, emat("TowerLED", CYAN, 6)[0])
SX0, SY0 = 98.0, 58.0                                        # the surge protector on the floor
box("RStrip", SX0, SX0 + 28, SY0, SY0 + 5.5, 0, 3.4, M_PLASTIC, bevel=0.6)
for k in range(6):
    box(f"ROutlet{k}", SX0 + 2.2 + 4.2 * k, SX0 + 4.4 + 4.2 * k, SY0 + 1.6, SY0 + 3.9, 3.35, 3.45, M_BLACK)
R_LED = box("RLED", SX0 + 26.0, SX0 + 27.0, SY0 + 2.2, SY0 + 3.2, 3.35, 3.55, M_LED)
glow(B_LED, [(0, 8.0), (cue("protected") + 0.2, 8.0), (cue("off2"), 0.0), (cue("and6"), 0.0), (cue("and6") + 0.05, 8.0), (DUR, 8.0)])
for k, (xp, tgt) in enumerate([(SX0 + 7.3, (0, 128, 70)), (SX0 + 15.7, (90, 140, 25))]):
    box(f"RPlug{k}", xp - 1.3, xp + 1.3, SY0 + 1.2, SY0 + 4.3, 3.4, 6.4, M_BLACK, bevel=0.3)
    wire(f"RPlugCord{k}", [(xp, SY0 + 2.75, 6.4), (xp, SY0 + 2.75, 9), (xp - 4, SY0 + 15, 3), (tgt[0], tgt[1] - 30, 1), tgt], 0.35, M_BLACK)
R_CORD = [Vector(p) for p in [(SX0 + 28, SY0 + 2.75, 1.7), (SX0 + 34, SY0 + 4, 0.6), (140, 110, 0.6), (150, 145, 0.6), (150, 148, 28)]]
wire("RCord", R_CORD, 0.4, M_BLACK)
box("ROutletPlate", 144, 156, 148.8, 149.6, 22, 38, M_WHITE, bevel=0.2)
box("RWallPlug", 147.5, 152.5, 145.5, 149.2, 25, 31, M_BLACK, bevel=0.3)
beads("RSpikeIn", list(reversed(R_CORD)), 8, 0.6, M_SPK, [(0.15, 1.95)], 40.0)

# =====================================================================================================
# (X) the surge protector cut open at 5x (front wall removed, cut plane y = -14): bus bars, outlets, plugs, the MOV disc between hot and ground.
# =====================================================================================================
XX, XP = 1000.0, 1400.0
def strip(name, ox, with_mov):
    box(name + "Base", ox - 70, ox + 70, -14, 14, 0, 1.6, M_PLASTIC, bevel=0.4)
    box(name + "BackWall", ox - 70, ox + 70, 12.4, 14, 0, 17.5, M_PLASTIC_IN)
    box(name + "EndL", ox - 72, ox - 70, -14, 14, 0, 17.5, M_PLASTIC, bevel=0.3); box(name + "EndR", ox + 70, ox + 72, -14, 14, 0, 17.5, M_PLASTIC, bevel=0.3)
    box(name + "Hot", ox - 66, ox + 66, 3, 5.5, 12, 13.4, M_HOT, bevel=0.15)
    box(name + "Neu", ox - 66, ox + 66, 6.5, 9, 8.8, 10.2, M_NEU, bevel=0.15)
    box(name + "Gnd", ox - 66, ox + 66, 0, 2.5, 4.2, 5.6, M_GND, bevel=0.15)
    for k, xo in enumerate((-45, -25, -5, 15, 35, 55)):
        box(f"{name}Tab{k}", ox + xo - 1.6, ox + xo + 1.6, 3.3, 5.2, 13.4, 16.6, M_HOT)
        box(f"{name}TabN{k}", ox + xo + 3.0, ox + xo + 5.2, 6.8, 8.7, 10.2, 16.6, M_NEU)
    for k, xo in enumerate((-25, 15, 55)):
        box(f"{name}Plug{k}", ox + xo - 5, ox + xo + 9, -2, 12, 19.5, 30, M_BLACK, bevel=0.8)
        box(f"{name}Prong{k}", ox + xo - 0.5, ox + xo + 0.5, 3.6, 4.9, 15.5, 19.5, M_HOT)
        wire(f"{name}PlugCord{k}", [(ox + xo + 2, 5, 30), (ox + xo + 2, 5, 45), (ox + xo + 6, 5, 70)], 1.4, M_BLACK)
    wire(name + "CordOut", [(ox - 72, 5, 9), (ox - 95, 5, 9), (ox - 140, 5, 4)], 3.2, M_BLACK)
    for (z_, y_, m_) in ((12.7, 4.2, M_BLACK), (9.5, 7.7, M_WIRE_W), (4.9, 1.2, M_WIRE_G)):
        wire(f"{name}In{z_}", [(ox - 72, 5, 9), (ox - 69, y_, z_), (ox - 66, y_, z_)], 0.9, m_)
    if with_mov:
        cyl(name + "Disc", 6.5, 2.0, (ox - 55, -6.0, 8.8), M_DISC, axis="Y", seg=40)
        wire(name + "LegTop", [(ox - 55, -6.0, 15.3), (ox - 55, -3, 15.0), (ox - 55, 3.5, 13.0)], 0.4, M_LEG)
        wire(name + "LegUp", [(ox - 55, -6.0, 15.3), (ox - 55, -6.0, 8.8)], 0.4, M_LEG)
        wire(name + "LegDn", [(ox - 55, -6.0, 8.8), (ox - 55, -6.0, 2.3), (ox - 55, -3, 2.5), (ox - 55, 0.2, 4.6)], 0.4, M_LEG)
    box(name + "LED", ox + 62, ox + 66, 4, 8, 16.6, 17.6, M_LED)
strip("X", XX, True)
strip("XP", XP, False)
X_LID = empty("XLidRig", (0, 0, 0))
box("XLid", XX - 72, XX + 72, -14, 14, 16.6, 18.4, M_PLASTIC, X_LID, bevel=0.4)
bake_loc(X_LID, PW([(0, (0, 0, 0)), (2.15, (0, 0, 0)), (2.9, (0, 40, 90)), (DUR, (0, 40, 90))]))
windows(bpy.data.objects["XLid"], [(0, 3.0)])
box("XBack", XX - 500, XP + 500, 120, 124, -300, 300, M_BACK)
box("XTable", XX - 500, XP + 500, -300, 120, -3, 0, M_BACK)
P_IN = [Vector(p) for p in [(XX - 140, 5, 4), (XX - 95, 5, 9), (XX - 72, 5, 9), (XX - 69, 4.2, 12.7), (XX - 55, 4.2, 12.7)]]
P_DISC = [Vector(p) for p in [(XX - 55, 4.2, 12.7), (XX - 55, -3, 15.0), (XX - 55, -7.4, 15.3), (XX - 55, -7.4, 8.8), (XX - 55, -7.4, 2.3), (XX - 55, -3, 2.5), (XX - 55, 1.2, 4.9), (XX - 66, 1.2, 4.9), (XX - 72, 5, 9), (XX - 140, 5, 4)]]
def to_plug(ox, xo, x0): return [Vector(p) for p in [(x0 - 140, 5, 4), (x0 - 95, 5, 9), (x0 - 72, 5, 9), (x0 - 69, 4.2, 12.7), (ox + xo, 4.2, 12.7), (ox + xo, 4.2, 18), (ox + xo + 2, 5, 30), (ox + xo + 2, 5, 45)]]
W_PWR = [(cue("at") - 0.3, cue("but") + 0.1), (cue("then") - 0.1, cue("where") - 0.1), (cue("when2") - 0.3, cue("protected") - 0.4)]
for k, xo in enumerate((-25, 15, 55)):
    beads(f"XPwr{k}_", to_plug(XX, xo, XX), 10, 0.75, M_PWR, W_PWR, 26.0)
    beads(f"XPPwr{k}_", to_plug(XP, xo, XP), 10, 0.75, M_PWR, [(cue("and6") - 0.3, cue("the14") - 0.2)], 26.0)
W_SPK = [(2.1, 4.1), (cue("spike") - 0.2, cue("then") - 0.1)]
beads("XSpkIn", P_IN, 7, 0.7, M_SPK, W_SPK, 70.0)
beads("XSpkDisc", P_DISC, 12, 0.7, M_SPK, [(2.5, 4.1), (cue("in") + 0.1, cue("then") - 0.1)], 55.0)
for k, xo in enumerate((-25, 15, 55)):                       # used up: the spike goes on to the plugs
    beads(f"XSpkThru{k}_", to_plug(XX, xo, XX), 6, 1.1, M_SPK, [(cue("protection") - 1.0, cue("protected") - 0.4)], 60.0)
glow(B_DISC, [(0, 0.0), (2.6, 0.0), (2.75, 6.0), (4.0, 6.0), (4.2, 0.0), (cue("split") - 0.1, 0.0), (cue("split") + 0.1, 7.0), (cue("then") - 0.2, 7.0), (cue("then") + 0.2, 0.0), (DUR, 0.0)])
for t_, rgb in [(0, (0.10, 0.36, 0.95)), (cue("when2") - 0.4, (0.10, 0.36, 0.95)), (cue("when2") - 0.2, (0.03, 0.025, 0.02)), (cue("and6") - 0.4, (0.03, 0.025, 0.02)), (cue("and6") - 0.35, (0.10, 0.36, 0.95))]:
    B_DISC.inputs["Base Color"].default_value = (*rgb, 1); B_DISC.inputs["Base Color"].keyframe_insert("default_value", frame=F(t_))
glow(B_GND, [(0, 0.0), (2.9, 0.0), (3.0, 3.0), (4.0, 3.0), (4.1, 0.0), (cue("dives") - 0.1, 0.0), (cue("ground2"), 4.0), (cue("then") - 0.2, 4.0), (cue("then"), 0.0)])
ring_burst("XHit", (XX - 55, -7.5, 8.8), [2.7, cue("split") + 0.05, cue("shortcut")], R0=4, R1=20, dur=0.45, m_=M_REDRING, axis="Y")
ring_burst("XPNoDisc", (XP - 55, -7.5, 8.8), [cue("no2"), cue("disc3")], R0=3, R1=16, dur=0.5, m_=M_REDRING, axis="Y")
# char flakes fall off the used-up disc (rigid)
FLAKES = []
for k in range(6):
    o = box(f"XFlake{k}", -0.7, 0.7, -0.25, 0.25, -0.5, 0.5, M_CHAR); o.location = (XX - 55 + random.uniform(-4, 4), -8.0, 7 + random.uniform(-2, 4)); FLAKES.append(o)
    windows(o, [(cue("when2") - 0.2, cue("and6") - 0.3)])
fx.rigid(FLAKES, passive=[bpy.data.objects["XBase"]], mass=0.002, friction=0.6, bounce=0.15)
T_FLAKE = cue("when2") - 0.15
for o in FLAKES:
    try:
        o.rigid_body.kinematic = True; o.keyframe_insert("rigid_body.kinematic", frame=1)
        o.rigid_body.kinematic = False; o.keyframe_insert("rigid_body.kinematic", frame=F(T_FLAKE)); linearize(o)
    except Exception as e: print("[fx] flake kinematic key skipped", e)

# =====================================================================================================
# (D) the giant disc, cut in half: zinc-oxide grains between two electrodes; a path of grains lights up, burned grains, a joule gauge.
# =====================================================================================================
DX = 2000.0
DR = 66.0
cyl("DBody", DR + 4, 24, (DX, 12, 0), M_DISC, axis="Y", seg=64)
box("DElecTop", DX - 30, DX + 30, -1, 24, DR - 2, DR + 6, M_ELEC, bevel=0.8)
box("DElecBot", DX - 30, DX + 30, -1, 24, -DR - 6, -DR + 2, M_ELEC, bevel=0.8)
wire("DLeadTop", [(DX, 10, DR + 6), (DX, 10, DR + 80)], 2.2, M_LEG); wire("DLeadBot", [(DX, 10, -DR - 6), (DX, 10, -DR - 80)], 2.2, M_LEG)
GB = [mat(f"GrainBurn{i}", (0.22, 0.30, 0.46), 0.5)[0] for i in range(3)]
rnd = random.Random(5); cols = []
path_x = {}
xc = 0.0
for zi in range(-8, 9):                                       # a wandering conductive path, top to bottom
    xc = max(-20, min(20, xc + rnd.uniform(-7, 7))); path_x[zi] = xc
g = 7.6
for zi in range(-8, 9):
    for xi in range(-9, 10):
        x = xi * g + (g / 2 if zi % 2 else 0) + rnd.uniform(-0.8, 0.8); z = zi * g + rnd.uniform(-0.8, 0.8)
        if x * x + z * z > (DR - 6) ** 2: continue
        s_ = rnd.uniform(5.6, 6.8)
        on_path = abs(x - path_x[zi]) < g * 0.9
        m_ = M_GRAINP if on_path else (GB[rnd.randrange(3)] if rnd.random() < 0.33 else M_GRAIN)
        box(f"DGrain{zi}_{xi}", DX + x - s_ / 2, DX + x + s_ / 2, -1.5, 0.0, z - s_ / 2, z + s_ / 2, m_, bevel=0.6)
cyl("DFace", DR + 3.5, 0.3, (DX, -0.15, 0), mat("GrainBoundary", (0.03, 0.035, 0.05), 0.8)[0], axis="Y", seg=64)
T_HITS = [cue("every2") + 0.1, cue("wears2"), cue("little")]
glow(B_GRAINP, [(0, 0.0), (4.1, 0.0), (4.25, 5.0), (4.9, 5.0), (5.3, 0.0), (cue("resistance") - 0.1, 0.0), (cue("collapses"), 6.0), (cue("in") + 0.3, 6.0), (cue("in") + 0.6, 0.0)]
     + sum([[(t_ - 0.05, 0.0), (t_ + 0.05, 6.0), (t_ + 0.4, 6.0), (t_ + 0.6, 0.0)] for t_ in T_HITS], []))
B_GRAINP.inputs["Emission Color"].default_value = (*CYAN, 1)
def burn(m_, t_on, t_hook=None):
    b = bsdf_of(m_)
    keys = [(0, (0.22, 0.30, 0.46))]
    if t_hook: keys += [(t_hook, (0.22, 0.30, 0.46)), (t_hook + 0.25, (0.04, 0.035, 0.03)), (cue("inside2") - 0.06, (0.04, 0.035, 0.03)), (cue("inside2") + 0.04, (0.22, 0.30, 0.46))]   # reset just after the cut (was 6.6/6.7 s)
    keys += [(t_on - 0.05, (0.22, 0.30, 0.46)), (t_on + 0.25, (0.04, 0.035, 0.03)), (DUR, (0.04, 0.035, 0.03))]
    for t_, rgb in keys: b.inputs["Base Color"].default_value = (*rgb, 1); b.inputs["Base Color"].keyframe_insert("default_value", frame=F(t_))
def bsdf_of(m_): return next(n for n in m_.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
burn(GB[0], T_HITS[0], t_hook=cue("wears") + 0.1); burn(GB[1], T_HITS[1]); burn(GB[2], T_HITS[2])
box("DGaugeBack", DX + 82, DX + 96, -2, 2, -60, 60, M_GAUGEBG, bevel=0.5)
D_G = box("DGauge", -5, 5, -2.6, -2.0, 0, 116, M_GAUGE); D_G.location = (DX + 89, 0, -58)
GLEV = PW([(0, 1.0), (cue("wears"), 1.0), (cue("wears") + 0.3, 0.85), (cue("inside2") - 0.06, 0.85), (cue("inside2") + 0.04, 1.0), (T_HITS[0], 1.0), (T_HITS[0] + 0.3, 0.78), (T_HITS[1], 0.78), (T_HITS[1] + 0.3, 0.56),
           (T_HITS[2], 0.56), (T_HITS[2] + 0.3, 0.36), (cue("soak"), 0.36), (cue("spent") + 0.2, 0.0), (DUR, 0.0)])
bake_scale(D_G, lambda t: (1, 1, max(0.002, GLEV(t))))
ring_burst("DHit", (DX, -3, 0), [4.2, cue("collapses")] + T_HITS, R0=10, R1=95, dur=0.5, m_=M_REDRING, axis="Y")

# =====================================================================================================
# (H) a house cut open (dollhouse view) at x = HX: pole + service line, panel, fridge, TV, AC condenser outside; lightning; spikes as red beads.
# =====================================================================================================
HX = 7000.0
GRND = box("HGround", HX - 1400, HX + 1700, -900, 900, -4, 0, M_GRASS)
BUSH = sphere("HBushDot", 9, M_GRASS, (0, 0, -900), sub=1)
fx.scatter(GRND, BUSH, density=0.00006, scale_min=0.5, scale_max=1.6, seed=4)
box("HSlab", HX - 450, HX + 450, -350, 350, 0, 20, M_PLASTIC_IN)
box("HBackWall", HX - 450, HX + 450, 340, 360, 20, 300, M_WALL)
box("HWallL", HX - 470, HX - 450, -350, 360, 20, 300, M_BRICK); box("HWallR", HX + 450, HX + 470, -350, 360, 20, 300, M_BRICK)
box("HInnerWall", HX - 10, HX + 10, -150, 340, 20, 300, M_WALL)
box("HRoof", HX - 500, HX + 500, 330, 390, 300, 330, M_ROOF)            # only the back strip of the roof: the dollhouse is open on top
box("HFloorL", HX - 450, HX - 10, -350, 340, 20, 22, M_OAK); box("HFloorR", HX + 10, HX + 450, -350, 340, 20, 22, M_OAK)
box("HFridge", HX - 400, HX - 310, 250, 335, 22, 200, M_WHITE, bevel=2)
H_COMP = box("HCompressor", HX - 390, HX - 320, 300, 334, 26, 50, M_COMP, bevel=1.5)
glow(B_COMP, [(0, 0.0), (cue("fridge") - 0.05, 0.0), (cue("fridge") + 0.1, 4.0), (cue("off") + 0.3, 4.0), (cue("off") + 0.6, 0.0)])
box("HCounter", HX - 300, HX - 60, 280, 335, 22, 110, M_CAB, bevel=1)
box("HTVCab", HX + 150, HX + 300, 290, 335, 22, 75, M_CAB, bevel=1)
box("HTV", HX + 160, HX + 290, 325, 332, 90, 165, M_TVBODY); box("HTVScreen", HX + 164, HX + 286, 324.8, 325, 93, 162, M_SCREEN)
box("HPanel", HX + 370, HX + 420, 330, 340, 130, 210, M_PANEL, bevel=1)
box("HAC", HX + 500, HX + 590, 40, 130, 0, 95, M_GREY, bevel=2)
H_FAN = cyl("HACFan", 34, 3, (0, 0, 0), M_FAN, seg=6); H_FAN.location = (HX + 545, 85, 96)
zrot(H_FAN, lambda t: 0.0 if t < cue("air") else 18.0 * (t - cue("air")) * min(1.0, (t - cue("air")) / 0.8))
box("HPoleBase", HX + 1150, HX + 1170, 290, 310, 0, 950, M_POLE)
box("HPoleArm", HX + 1100, HX + 1220, 296, 304, 900, 912, M_POLE)
SERV = [Vector((HX + 1105, 300, 905)), Vector((HX + 800, 300, 640)), Vector((HX + 470, 300, 320)), Vector((HX + 430, 330, 300)), Vector((HX + 395, 330, 212))]
wire("HService", SERV, 2.2, M_BLACK)
W_TV = [Vector((HX + 395, 330, 210)), Vector((HX + 395, 336, 280)), Vector((HX + 225, 336, 280)), Vector((HX + 225, 336, 168))]
W_AC = [Vector((HX + 420, 330, 160)), Vector((HX + 520, 330, 160)), Vector((HX + 545, 130, 80))]
W_FR = [Vector((HX + 380, 336, 210)), Vector((HX + 380, 338, 290)), Vector((HX - 355, 338, 290)), Vector((HX - 355, 336, 200))]
for nm, pts in (("HWireTV", W_TV), ("HWireAC", W_AC), ("HWireFR", W_FR)): wire(nm, pts, 1.6, M_WIRE_W)
BOLT = []; rb = random.Random(11); p_ = Vector((HX + 1450, 300, 1850))
while p_.z > 915:
    q = Vector((p_.x - 25 + rb.uniform(-60, 40), 300, p_.z - rb.uniform(120, 220)))
    if q.z < 915: q = Vector((HX + 1160, 300, 915))
    BOLT.append(p_); p_ = q
BOLT.append(p_)
H_BOLT = wire("HBolt", BOLT, 4.0, M_BOLT); windows(H_BOLT, [(cue("lightning") - 0.05, cue("lightning") + 0.35), (cue("lightning") + 0.45, cue("lightning") + 0.6)])
SPARKE = sphere("HSparkEmitter", 6, M_POLE, (HX + 1160, 300, 915), sub=1)
pm_sp = fx.particles(SPARKE, "sparks", F(cue("lightning")), F(cue("lightning") + 0.3), count=220)
SPARKE.show_instancer_for_render = False; SPARKE.show_instancer_for_viewport = False
beads("HSpkLine", SERV, 10, 6.0, M_SPK, [(cue("power2") - 0.4, cue("but2"))], 700.0, once=True)
beads("HSpkAC", list(reversed(W_AC)), 8, 5.0, M_SPK, [(cue("switches") - 0.1, cue("heres") - 0.2)], 260.0, once=True)
beads("HSpkFR", list(reversed(W_FR)), 8, 5.0, M_SPK, [(cue("on") - 0.1, cue("heres") - 0.2)], 520.0, once=True)
beads("HSpkTV", W_TV, 6, 5.0, M_SPK, [(cue("off") - 0.1, cue("heres") - 0.1)], 300.0, once=True)
FLASH = area("HFlash", (HX + 1300, -800, 2200), 1500, 0.0, (0.8, 0.88, 1.0), (HX + 600, 0, 300))[1]
for t_, v in [(0, 0.0), (cue("lightning") - 0.05, 0.0), (cue("lightning"), 2.0e8), (cue("lightning") + 0.2, 3.0e7), (cue("lightning") + 0.35, 0.0), (cue("lightning") + 0.45, 1.2e8), (cue("lightning") + 0.6, 0.0)]:
    FLASH.energy = v; FLASH.keyframe_insert("energy", frame=F(t_))

# =====================================================================================================
# (P) the main panel at real scale, x = PX, with a whole-home surge protector next to it.
# =====================================================================================================
PX = 4000.0
box("PWall", PX - 150, PX + 150, 10, 16, 40, 260, M_WALL)
box("PBox", PX - 18, PX + 18, 0, 10, 100, 176, M_PANEL, bevel=0.6)
box("PInner", PX - 15, PX + 15, -0.2, 0.2, 103, 173, mat("PanelInner", (0.2, 0.2, 0.21), 0.5, 0.6)[0])
box("PMain", PX - 7, PX + 7, -2.5, 0, 160, 170, M_BREAKER, bevel=0.3)
for col in (-1, 1):
    for rw in range(8): box(f"PBrk{col}{rw}", PX + col * 6.5 - 5, PX + col * 6.5 + 5, -2.2, 0, 108 + rw * 6.4, 113 + rw * 6.4, M_BREAKER, bevel=0.2)
box("PDoor", PX - 18, PX - 17, -36, 0, 100, 176, M_PANEL)
P_SPD = box("PSPD", PX + 24, PX + 36, -1, 9, 140, 158, M_SPD, bevel=0.8)
box("PSPDLED", PX + 28, PX + 32, -1.2, -0.9, 152, 154, M_LED)
for k, (zz, m_) in enumerate([(146, M_BLACK), (148, M_BLACK), (150, M_WIRE_W), (144, M_WIRE_G)]):
    wire(f"PSPDWire{k}", [(PX + 24, 4, zz), (PX + 20, 4, zz), (PX + 15, 3, zz + 4)], 0.45, m_)
P_GW = [Vector(p) for p in [(PX + 30, 4, 140), (PX + 30, 4, 100), (PX + 30, 6, 40)]]
wire("PGroundWire", P_GW, 0.5, M_WIRE_G)
P_SV = [Vector(p) for p in [(PX, 5, 260), (PX, 5, 176), (PX, 1, 168), (PX + 15, 3, 150), (PX + 24, 4, 148), (PX + 30, 4, 140), (PX + 30, 4, 100), (PX + 30, 6, 40)]]
wire("PService", [P_SV[0], P_SV[1]], 1.4, M_BLACK)
beads("PSpk", P_SV, 10, 1.4, M_SPK, [(cue("main") - 0.2, cue("follow") - 0.2)], 90.0)
glow(B_SPD, [(0, 0.0), (cue("big2") - 0.1, 0.0), (cue("big2") + 0.1, 1.2), (cue("follow"), 1.2), (cue("follow"), 0.0)])
B_SPD.inputs["Emission Color"].default_value = (*GOLD, 1)

# =====================================================================================================
# world + lights
# =====================================================================================================
fx.hdri("night", strength=0.4, show_background=False)
area("RKey", (-120, -160, 200), 200, 1.6e5, (1.0, 0.9, 0.78), (40, 80, 40))
area("RFill", (200, -120, 60), 140, 5.0e4, (0.75, 0.85, 1.0), (100, 60, 0))
area("RStripKey", (140, 20, 60), 40, 6.0e3, (1.0, 0.95, 0.9), (112, 60, 2))
area("XKey", (XX - 200, -300, 200), 260, 3.0e5, (1.0, 0.94, 0.86), (XX, 0, 8))
area("XFill", (XX + 250, -220, 40), 220, 1.2e5, (0.75, 0.85, 1.0), (XX, 0, 8))
area("XPKey", (XP - 200, -300, 200), 260, 3.0e5, (1.0, 0.94, 0.86), (XP, 0, 8))
area("XTop", ((XX + XP) / 2, 0, 260), 600, 2.5e5, (1.0, 0.97, 0.92), ((XX + XP) / 2, 0, 0))
area("DKey", (DX - 250, -350, 220), 300, 5.0e5, (1.0, 0.94, 0.86), (DX, 0, 0))
area("DFill", (DX + 300, -250, -50), 250, 2.0e5, (0.75, 0.85, 1.0), (DX, 0, 0))
area("HMoon", (HX - 800, -1500, 2000), 1200, 2.5e7, (0.7, 0.8, 1.0), (HX, 0, 0))
area("HInside", (HX, -200, 290), 800, 1.2e6, (1.0, 0.86, 0.68), (HX, 100, 20))
area("PKey", (PX - 80, -140, 220), 160, 1.2e5, (1.0, 0.92, 0.82), (PX, 0, 140))
area("PFill", (PX + 120, -120, 100), 120, 5.0e4, (0.75, 0.85, 1.0), (PX, 0, 140))
fx.glare(threshold=1.0, strength=0.35, size=7)

# =====================================================================================================
# camera (shots: (t, loc, target, lens[, "cut"]))
# =====================================================================================================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
TGT = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(TGT)
tc_ = cam.constraints.new("TRACK_TO"); tc_.target = TGT; tc_.track_axis = "TRACK_NEGATIVE_Z"; tc_.up_axis = "UP_Y"
cam_d.clip_start = 0.5; cam_d.clip_end = 80000
c = cue
SHOTS = [
    (0.0, (78, 8, 20), (114, 62, 2), 32),                                                     # hook: the strip on the floor, a spike runs in from the wall
    (2.0, (72, -2, 24), (114, 62, 2), 32),
    (2.0, (XX - 25, -175, 45), (XX - 25, 0, 9), 30, "cut"),                                   # X: the lid lifts, the spike dives through the disc
    (c("and") - 0.3, (XX - 47, -68, 14), (XX - 54, 0, 9), 30),
    (c("and") - 0.3, (DX + 40, -270, 30), (DX + 20, 0, 0), 30, "cut"),                         # D: the disc wears (grains burn, gauge drops)
    (c("inside2") - 0.3, (DX + 20, -230, 20), (DX + 20, 0, 0), 30),
    (c("inside2") - 0.3, (XX - 10, -175, 35), (XX - 15, 0, 9), 30, "cut"),                     # X: hot, ground, the disc
    (c("disc") - 0.2, (XX - 45, -78, 14), (XX - 54, 0, 9), 32),
    (c("at") - 0.3, (XX - 40, -82, 15), (XX - 54, 0, 9), 32),
    (c("at") - 0.3, (XX + 5, -185, 40), (XX + 5, 0, 12), 28, "cut"),                           # X wide: power flows to the plugs
    (c("power") - 0.3, (XX + 15, -170, 45), (XX + 15, 0, 14), 28),
    (c("power") - 0.3, (-30, -150, 85), (35, 120, 60), 28, "cut"),                             # R: TV + computer
    (c("but") - 0.3, (-20, -130, 80), (35, 120, 60), 28),
    (c("but") - 0.3, (XX - 40, -140, 28), (XX - 50, 0, 9), 30, "cut"),                         # X: the spike comes in
    (c("the5") - 0.3, (XX - 45, -120, 24), (XX - 52, 0, 9), 30),
    (c("the5") - 0.3, (DX, -240, 0), (DX, 0, 0), 30, "cut"),                                    # D: the resistance collapses (path lights)
    (c("in") - 0.3, (DX, -200, 0), (DX, 0, 0), 30),
    (c("in") - 0.3, (XX - 48, -80, 13), (XX - 55, 0, 8), 32, "cut"),                           # X close: shortcut
    (c("and4"), (XX - 30, -150, 26), (XX - 30, 0, 8), 30),
    (c("where") - 0.3, (XX - 20, -170, 30), (XX - 20, 0, 9), 30),
    (c("where") - 0.3, (HX + 800, -2900, 520), (HX + 800, 0, 720), 24, "cut"),               # H: house, pole, lightning
    (c("but2") - 0.2, (HX + 150, -1700, 1000), (HX + 150, 0, 120), 30),
    (c("whenever") - 0.2, (HX + 470, -1150, 650), (HX + 500, 60, 90), 30),                    # AC + panel side
    (c("air") + 0.45, (HX + 470, -1100, 620), (HX + 500, 60, 90), 30),
    (c("fridge") + 0.3, (HX - 150, -1150, 650), (HX - 220, 150, 110), 30),                    # across to the fridge
    (c("heres") - 0.3, (HX, -1500, 900), (HX, 100, 120), 30),
    (c("heres") - 0.3, (DX + 30, -250, 20), (DX + 25, 0, 0), 30, "cut"),                       # D: each spike burns grains, gauge drains
    (c("joule") - 0.3, (DX + 55, -300, 20), (DX + 40, 0, 0), 30),
    (c("when2") - 0.3, (DX + 55, -310, 20), (DX + 40, 0, 0), 30),
    (c("when2") - 0.3, (XX - 20, -160, 30), (XX - 20, 0, 9), 30, "cut"),                        # X: used up, the spike goes through
    (c("if") - 0.3, (XX - 5, -180, 38), (XX, 0, 12), 30),
    (c("if") - 0.3, (112, 32, 13), (122, 61, 2.5), 40, "cut"),                                 # R: the protected light goes out
    (c("and6") - 0.3, (115, 37, 11), (122, 61, 2.5), 42),
    (c("and6") - 0.3, (XP - 10, -175, 40), (XP - 10, 0, 10), 30, "cut"),                        # XP: a plain power strip, no disc
    (c("no2") - 0.3, (XP - 45, -85, 14), (XP - 55, 0, 9), 32),
    (c("the14") - 0.3, (XP - 45, -80, 14), (XP - 55, 0, 9), 32),
    (c("the14") - 0.3, (PX + 45, -150, 150), (PX + 10, 0, 140), 30, "cut"),                    # P: the panel + whole-home unit
    (c("follow") - 0.3, (PX + 35, -120, 148), (PX + 15, 0, 145), 32),
    (c("follow") - 0.3, (60, -40, 35), (112, 62, 4), 30, "cut"),                                 # CTA: behind the TV, slow pull back
    (DUR, (-40, -170, 80), (40, 100, 40), 28),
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
else: fx.bake_rigid(max(1, F(T_FLAKE) - 3), FRAMES)
print("[fx] fluid not used: no liquid in the story (current, spikes and energy are keyed beads)")

# ================= export =================
AP = {"r_strip": (SX0 + 14, SY0, 3.0), "r_led": (SX0 + 26.5, SY0 + 2.7, 3.6), "r_tv": (0, 126, 100), "r_pc": (90, 100, 30), "r_cord": (146, 120, 1),
      "x_hot": (XX - 25, 3, 12.7), "x_neutral": (XX + 30, 6.5, 9.5), "x_ground": (XX - 38, 0, 4.9), "x_disc": (XX - 55, -7.2, 8.8), "x_plug": (XX + 15, -2, 25), "x_led": (XX + 64, 4, 17.6),
      "xp_strip": (XP + 25, 3, 12.7), "xp_empty": (XP - 55, -6, 8.8),
      "d_grains": (DX - 34, -1.5, 22), "d_path": (DX + path_x[0], -1.5, 0), "d_gauge": (DX + 89, -2.6, 50),
      "h_pole": (HX + 1160, 300, 915), "h_ac": (HX + 545, 40, 95), "h_fridge": (HX - 355, 250, 150), "h_panel": (HX + 395, 330, 170),
      "p_spd": (PX + 30, -1, 158), "p_panel": (PX - 10, -2, 140)}
anchors = {k: [] for k in AP}
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr)
    for k, p_ in AP.items():
        p = world_to_camera_view(scene, cam, Vector(p_))
        anchors[k].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4], "r_spike": 0.15, "lid": 2.15, "disc_hits": [2.7, round(c("split") + 0.05, 3), round(c("shortcut"), 3)],
          "wear_hits": [round(x, 3) for x in T_HITS], "hook_wear": round(c("wears") + 0.1, 3), "lightning": round(c("lightning"), 3), "ac_on": round(c("air"), 3),
          "fridge_on": round(c("fridge"), 3), "led_off": round(c("off2"), 3), "flakes": round(T_FLAKE, 3), "no_disc": [round(c("no2"), 3), round(c("disc3"), 3)]}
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
