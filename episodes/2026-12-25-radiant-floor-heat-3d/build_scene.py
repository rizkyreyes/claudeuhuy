# How a heated floor warms the whole room (3d-93): "A heated floor can warm your whole house, and the floor itself stays under about eighty-five degrees."
# Stations: (R) living room at the origin, real scale, winter evening: tile floor on a 4 in slab (split in two: the top half + tiles + rug + sofa
#   ride on a "lid" rig that slides away to reveal the PEX loops), 4 PEX loops (serpentines that draw themselves), 2 in rigid foam, gravel, soil,
#   front cut at y = -100; back wall with a snowy window; left wall with a wall-hung boiler + manifold (supply/return headers, 4 valves).
# (S) the slab at 3x at x = SX, cut face y = 0: tile, concrete (heat-map emission), 4 tube circles (water core glow + heat halos), foam, gravel,
#   soil; a clock dial; heat arrows that stop at the foam; floor thermometer. (RAD) a generic cast-iron radiator + thermometer at x = RX.
# (C) two tall test rooms (19 ft) at x = CX: left = floor vent, hot-air beads to the ceiling, heat bands red/blue; right = warm floor, even
#   bands, sensor dots at 2 ft and 18 ft. (O) a generic old stone floor over smoke flues at x = OX: firebox + fire (sparks), chimney (smoke),
#   firewood (rigid), smoke beads through the flue, stones warm up. Illustrative, layers exaggerated. No brand, no numerals, no people. 1 unit = 1 cm.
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
random.seed(93)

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
WARMC = (1.0, 0.42, 0.12)
def bsdf_of(m_): return next(n for n in m_.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
def heat_mat(m_, rgb=WARMC):
    b = bsdf_of(m_); b.inputs["Emission Color"].default_value = (*rgb, 1); b.inputs["Emission Strength"].default_value = 0.0; return b
def ecol(bsdf, keys):
    inp = bsdf.inputs["Emission Color"]
    for t, rgb in keys: inp.default_value = (*rgb, 1); inp.keyframe_insert("default_value", frame=F(t))

M_TILE = pbr("granite_tile", 1.0, 0.15, "Tile"); B_TILE = heat_mat(M_TILE)
M_TILES = pbr("granite_tile", 0.34, 0.15, "TileS"); B_TILES = heat_mat(M_TILES)
M_CONC = pbr("concrete", 1.0, 0.25, "Slab"); B_CONC = heat_mat(M_CONC)
M_CONCS = pbr("concrete", 0.34, 0.25, "SlabS"); B_CONCS = heat_mat(M_CONCS)
M_GRAV = pbr("gravel", 1.0, 0.3, "Gravel"); M_GRAVS = pbr("gravel", 0.34, 0.3, "GravelS")
M_SOIL = pbr("brown_mud_dry", 1.0, 0.4, "Soil"); M_SOILS = pbr("brown_mud_dry", 0.34, 0.4, "SoilS")
M_WALL = pbr("painted_plaster_wall", 1.0, 0.12, "Plaster")
M_WOOD = pbr("wood_floor_worn", 1.0, 0.25, "WoodFloor")
M_STONE = pbr("rock_wall_08", 1.0, 0.35, "Stone"); B_STONE = heat_mat(M_STONE)
M_STONE2 = pbr("rock_wall_08", 1.0, 0.45, "StoneDark")
M_FOAM, B_FOAM = mat("XPSFoam", (0.42, 0.68, 0.86), 0.7, emit_rgb=CYAN)          # colour-coded insulation (blue XPS look)
M_FOAMS, B_FOAMS = mat("XPSFoamS", (0.42, 0.68, 0.86), 0.7, emit_rgb=CYAN)
M_GROUT = mat("Grout", (0.32, 0.31, 0.30), 0.9)[0]
M_BASE = mat("Baseboard", (0.92, 0.91, 0.88), 0.35)[0]
M_DARK = mat("Void", (0.012, 0.012, 0.014), 0.9)[0]
M_SOFA = mat("SofaFabric", (0.10, 0.20, 0.24), 0.85)[0]; B_SOFA = heat_mat(M_SOFA)
M_RUG = mat("Rug", (0.62, 0.55, 0.45), 0.95)[0]
M_BOILER = mat("BoilerWhite", (0.86, 0.87, 0.88), 0.3)[0]
M_BRASS = mat("Brass", (0.80, 0.62, 0.32), 0.3, 1.0)[0]
M_REDCAP, B_REDCAP = mat("ValveRed", (0.75, 0.06, 0.05), 0.4, emit_rgb=RED)
M_BLUECAP = mat("ValveBlue", (0.05, 0.18, 0.75), 0.4)[0]
M_IRON, B_IRON = mat("CastIron", (0.10, 0.10, 0.11), 0.55, 0.8, emit_rgb=RED)
M_GLASS = mat("ThermoGlass", (0.85, 0.9, 0.95), 0.1, alpha=0.35)[0]
M_THRED, _ = emat("ThermoRed", RED, 5.0)
M_THORA, _ = emat("ThermoOrange", ORANGE, 5.0)
M_RING, B_RING = emat("Ring", CYAN, 6.0)
M_GRING, _ = emat("GoldRing", GOLD, 6.0)
M_WARMB, _ = emat("WarmBead", ORANGE, 6.0)
M_HOTB, _ = emat("HotBead", RED, 6.0)
M_SHIM, _ = emat("HeatShimmer", ORANGE, 1.4)
M_HALO, B_HALO = mat("HeatHalo", (1.0, 0.35, 0.08), 0.6, emit_rgb=(1.0, 0.33, 0.06), alpha=0.4); B_HALO.inputs["Emission Strength"].default_value = 0.9
M_ARROW, B_ARROW = emat("HeatArrow", RED, 5.0)
M_FLAME, B_FLAME = emat("Flame", (1.0, 0.24, 0.02), 0.0)
M_BOILFL, B_BOILFL = emat("BoilerFlame", (0.35, 0.6, 1.0), 0.0)
M_SKY, _ = emat("WinterSky", (0.30, 0.38, 0.55), 1.3)
M_PAPER, B_PAPER = emat("PaperPanel", (1.0, 0.86, 0.62), 0.25)
M_SMOKEB, _ = emat("SmokeBead", (1.0, 0.55, 0.25), 3.0)
M_PAD, B_PAD = mat("StepPad", GOLD, 0.35, emit_rgb=GOLD, alpha=0.85); B_PAD.inputs["Emission Strength"].default_value = 0.6
M_CLOCK, _ = emat("ClockGold", GOLD, 4.0)
M_TIMBER = mat("Timber", (0.20, 0.12, 0.07), 0.6)[0]
M_CLAY, B_CLAY = mat("ClayFloor", (0.66, 0.52, 0.34), 0.7, emit_rgb=WARMC)
M_LOG = mat("Firewood", (0.30, 0.20, 0.12), 0.8)[0]
PEX_RGB = (0.72, 0.10, 0.06)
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
def ring_burst(name, loc, times, R0=2.0, R1=26.0, dur=0.55, m_=None, axis="Y", r=0.35):
    """One ring per time: expands R0 -> R1 and fades (shrinks the tube) over dur. axis = ring normal."""
    out = []
    for k, t0 in enumerate(times):
        o = torus(f"{name}{k}", 1.0, 0.035, m_ or M_RING); o.location = loc            # thin tube: the ring is scaled up as a whole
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

# ---------- path helpers ----------
def path_cum(pts):
    cum = [0.0]
    for a, b in zip(pts, pts[1:]): cum.append(cum[-1] + (Vector(b) - Vector(a)).length)
    return cum
def path_at(pts, cum, s):
    s = max(0.0, min(cum[-1], s))
    for i in range(1, len(cum)):
        if s <= cum[i]:
            u = (s - cum[i - 1]) / max(1e-6, cum[i] - cum[i - 1]); return Vector(pts[i - 1]).lerp(Vector(pts[i]), u)
    return Vector(pts[-1])
def flow_beads(name, pts, n, speed, wins, m_, r=0.9, seed=0):
    """n beads moving along the polyline pts at speed (cm/s), looping, visible inside wins."""
    cum = path_cum(pts); L = cum[-1]; rnd = random.Random(seed); out = []
    for k in range(n):
        o = sphere(f"{name}{k}", r, m_, sub=1); off = L * k / n + rnd.uniform(0, L / n * 0.3)
        windows(o, wins)
        bake_loc(o, lambda t, off=off: path_at(pts, cum, (off + speed * t) % L))
        out.append(o)
    return out
def shimmer(name, n, x0, x1, y0, y1, z0, rise, period, wins, seed=0, w=40, r=0.25, m_=None):
    """Wavy heat ribbons that rise from a surface and shrink away, looping."""
    rnd = random.Random(seed); out = []
    for k in range(n):
        cx, cy = rnd.uniform(x0, x1), rnd.uniform(y0, y1); ph = rnd.uniform(0, 1)
        pts = [(cx - w / 2 + w * i / 12, cy, 1.4 * math.sin(i * 0.9 + ph * 6)) for i in range(13)]
        o = curve_obj(f"{name}{k}", [(p[0] - cx, 0, p[2]) for p in pts], r, m_ or M_SHIM); o.location = (cx, cy, z0)
        windows(o, wins)
        def fn_loc(t, cx=cx, cy=cy, ph=ph): u = ((t / period) + ph) % 1.0; return Vector((cx, cy, z0 + rise * u))
        def fn_sc(t, ph=ph): u = ((t / period) + ph) % 1.0; s = math.sin(math.pi * u); return (max(0.05, s), 1, max(0.05, s))
        bake_loc(o, fn_loc); bake_scale(o, fn_sc); out.append(o)
    return out
def thermo(name, base, height, m_col, keys, s=1.0):
    """Glass thermometer at base (x,y,z): bulb + tube + liquid column (scale keys (t, fill 0-1))."""
    cyl(f"{name}Tube", 1.2 * s, height, (base[0], base[1], base[2] + height / 2 + 2 * s), M_GLASS, seg=16)
    sphere(f"{name}Bulb", 2.4 * s, m_col, (base[0], base[1], base[2] + 1.6 * s))
    col = cyl(f"{name}Col", 0.7 * s, 1.0, (0, 0, 0.5), m_col, seg=12); col.location = (base[0], base[1], base[2] + 2 * s)
    f = PW([(t, v) for t, v in keys]); bake_scale(col, lambda t: (1, 1, max(0.01, f(t) * height)))
    return col

# =====================================================================================================
# (R) living room at the origin, real scale. Tile top z = 0, front cut at y = -100, left wall x = -200, back wall y = 300.
# =====================================================================================================
TILE_T, SLAB_T, FOAM_T = 1.2, 10.0, 5.0
Z_SLAB_TOP = -TILE_T; Z_MID = Z_SLAB_TOP - SLAB_T / 2; Z_SLAB_BOT = Z_SLAB_TOP - SLAB_T; Z_FOAM_BOT = Z_SLAB_BOT - FOAM_T
TUBE_R, TUBE_Z = 1.1, Z_MID + 1.1
LID = empty("RLid")                                           # tiles + top half of the slab + rug + sofa: slide away on "loops", back on "because"
T_LID0, T_LID1 = cue("loops") - 0.25, cue("because")
bake_loc(LID, PW([(0, (0, 0, 0)), (T_LID0, (0, 0, 0)), (T_LID0 + 0.35, (0, 0, 18)), (T_LID0 + 1.0, (620, 0, 18)), (T_LID1, (620, 0, 18)),
                  (T_LID1 + 0.6, (0, 0, 18)), (T_LID1 + 0.95, (0, 0, 0))]))
for i in range(7):
    for j in range(7):
        x0, y0 = -200 + 60 * i, -100 + 60 * j - 20
        y0c, y1c = max(-100, y0 + 0.2), min(300, y0 + 59.8)
        if y1c - y0c < 2: continue
        box(f"RTile{i}_{j}", x0 + 0.2, x0 + 59.8, y0c, y1c, -TILE_T, random.uniform(-0.03, 0.03), M_TILE, LID, bevel=0.12)
box("RGrout", -200, 200, -100, 300, -TILE_T, -TILE_T + 0.9, M_GROUT, LID)
box("RSlabTop", -200, 200, -100, 300, Z_MID, Z_SLAB_TOP, M_CONC, LID)
box("RSlabBot", -200, 200, -100, 300, Z_SLAB_BOT, Z_MID, M_CONC)
box("RFoam", -200, 200, -100, 300, Z_FOAM_BOT, Z_SLAB_BOT, M_FOAM)
box("RGravel", -200, 200, -100, 300, -32, Z_FOAM_BOT, M_GRAV)
box("RSoil", -200, 200, -100, 300, -95, -32, M_SOIL)
box("RFrontVoid", -400, 400, -102, -101, -300, -96, M_DARK)
box("RRug", -60, 140, 60, 200, 0.0, 0.8, M_RUG, LID, bevel=0.3)
box("RSofaBase", -10, 190, 225, 290, 0.0, 42, M_SOFA, LID, bevel=3)
box("RSofaBack", -10, 190, 272, 292, 42, 85, M_SOFA, LID, bevel=4)
box("RSofaArmL", -14, 6, 225, 292, 0.0, 62, M_SOFA, LID, bevel=4); box("RSofaArmR", 174, 194, 225, 292, 0.0, 62, M_SOFA, LID, bevel=4)
for k in range(3): box(f"RCushion{k}", -2 + 61 * k, 57 + 61 * k, 228, 272, 42, 52, M_SOFA, LID, bevel=3)
PADS = []
for k, (px, py) in enumerate([(30, 120), (55, 104)]):
    p_ = sole(f"RSole{k}", 26, 10, 1.0, M_PAD); p_.location = (px, py, 0.9); p_.rotation_euler = (0, 0, math.radians(80)); p_.parent = LID; PADS.append(p_)
    windows(p_, [(cue("feet2") - 0.2, cue("you") + 0.6)])
box("RWallBack", -212, 212, 300, 312, -TILE_T, 270, M_WALL)
box("RWallLeft", -212, -200, -100, 312, -TILE_T, 270, M_WALL); box("RWallRight", 200, 212, -100, 312, -TILE_T, 270, M_WALL); CEIL = box("RCeiling", -212, 212, -100, 312, 270, 280, M_WALL)
box("RBaseB", -200, 200, 298.6, 300, 0, 9.5, M_BASE, bevel=0.3); box("RBaseL", -200, -198.6, -100, 300, 0, 9.5, M_BASE, bevel=0.3)
box("RWinFrameL", 36, 40, 297, 300, 90, 214, M_BASE); box("RWinFrameR", 140, 144, 297, 300, 90, 214, M_BASE)
box("RWinFrameB", 36, 144, 296, 300, 86, 90, M_BASE); box("RWinFrameT", 36, 144, 297, 300, 214, 218, M_BASE)
box("RWinMullion", 88, 92, 298, 300, 90, 214, M_BASE)
WALL = bpy.data.objects["RWallBack"]
cut_ = box("RWinCut", 40, 140, 280, 330, 90, 214, M_DARK); cut_.hide_render = True; cut_.hide_viewport = True
bo = WALL.modifiers.new("Window", "BOOLEAN"); bo.object = cut_; bo.operation = "DIFFERENCE"
box("ROutsideSky", -100, 300, 420, 422, -50, 400, M_SKY)
box("ROutsideSnow", -100, 300, 312, 420, -1, 60, emat("SnowGround", (0.85, 0.9, 1.0), 0.6)[0])
SNOWE = box("RSnowEmitter", -40, 240, 330, 400, 260, 262, M_SKY)
pm_snow = fx.particles(SNOWE, "dust", -150, FRAMES, count=1400)               # snow outside the window
if pm_snow:
    ps = pm_snow.particle_system.settings; ps.normal_factor = -0.4; ps.lifetime = 140; ps.particle_size = 1.6; ps.effector_weights.gravity = 0.06
    ps.instance_object.data.materials[0] = emat("Snow", (1, 1, 1), 4.0)[0]
SNOWE.show_instancer_for_render = False; SNOWE.show_instancer_for_viewport = False
# boiler + manifold on the left wall
box("RBoiler", -200, -172, 215, 260, 110, 185, M_BOILER, bevel=1.5)
box("RBoilerWin", -172.2, -171.8, 230, 245, 150, 162, M_BOILFL)
box("RBoilerPanel", -172.3, -171.9, 222, 253, 120, 132, M_DARK)
box("RManifoldBox", -200, -196, 140, 214, 20, 80, mat("CabinetBack", (0.6, 0.6, 0.6), 0.5)[0])
cyl("RHeaderSup", 1.6, 70, (-191, 177, 62), M_BRASS, seg=16, axis="Y"); cyl("RHeaderRet", 1.6, 70, (-191, 177, 38), M_BRASS, seg=16, axis="Y")
curve_obj("RSupplyPipe", [(-186, 228, 110), (-186, 228, 62), (-191, 212, 62)], 1.3, M_BRASS)
curve_obj("RReturnPipe", [(-191, 212, 38), (-180, 248, 38), (-180, 248, 110)], 1.3, M_BRASS)
PORT_Y = [152 + 14 * k for k in range(4)]
VALVES = []
for k, py in enumerate(PORT_Y):
    v = empty(f"RValve{k}", (-189.5, py, 62))
    cyl(f"RValveStem{k}", 0.6, 4, (2, 0, 0), M_BRASS, v, seg=10, axis="X"); cyl(f"RValveCap{k}", 1.5, 2.2, (4.6, 0, 0), M_REDCAP, v, seg=16, axis="X")
    box(f"RValveTab{k}", 4.0, 5.2, -2.6, 2.6, -0.5, 0.5, M_REDCAP, v)
    cyl(f"RRetCap{k}", 1.3, 2.0, (-187, py + 5, 38), M_BLUECAP, seg=14, axis="X")
    tv = cue("valves") + 0.12 * k
    v.rotation_mode = "XYZ"; key(v, "rotation_euler", 1, 0.0, "BEZIER", 0); key(v, "rotation_euler", F(tv), 0.0, "BEZIER", 0); key(v, "rotation_euler", F(tv + 0.25), math.radians(90), "BEZIER", 0)
    VALVES.append(tv)

# PEX loops: 4 zones of 90 cm, 6 runs each (15 cm on centre), leads along the back wall to the manifold
def serp(x0):
    pts = []
    for j in range(6):
        x = x0 + 7.5 + 15 * j
        ya, yb = (280, -88) if j % 2 == 0 else (-88, 280)
        pts += [(x, ya, TUBE_Z), (x, yb, TUBE_Z)]
        if j < 5:                                                              # U-turn arc to the next run
            yc = yb + (-7.5 if yb > 0 else 7.5)
            for a in range(1, 6):
                ang = math.pi * a / 6
                pts.append((x + 7.5 - 7.5 * math.cos(ang), yc + (7.5 if yb > 0 else -7.5) * math.sin(ang), TUBE_Z))
    return pts
LOOPS, LOOP_B, LOOP_PTS = [], [], []
T_DRAW0, T_DRAW1 = cue("loops") + 0.4, cue("forth") + 0.35
for k in range(4):
    x0 = -180 + 90 * k; py = PORT_Y[k]
    ys, yr = 284 + 1.8 * k, 291.5 + 1.8 * k
    sup = [(-191, py, 58), (-191, py, TUBE_Z), (-191, ys, TUBE_Z), (x0 + 7.5, ys, TUBE_Z)]
    ret = [(x0 + 82.5, yr, TUBE_Z + 1.6), (-187, yr, TUBE_Z + 1.6), (-187, py + 5, TUBE_Z + 1.6), (-187, py + 5, 36)]
    pts = sup + serp(x0) + ret
    m_, b_ = mat(f"PEX{k}", PEX_RGB, 0.35, emit_rgb=WARMC)
    o = curve_obj(f"RPex{k}", pts, TUBE_R, m_); o.data.bevel_resolution = 2
    cu = o.data
    key(cu, "bevel_factor_end", 1, 0.0, "LINEAR"); key(cu, "bevel_factor_end", F(T_DRAW0), 0.0, "LINEAR"); key(cu, "bevel_factor_end", F(T_DRAW1), 1.0, "LINEAR")
    te = cue("each") + 0.2 * k
    glow(b_, [(0, 0.0), (te - 0.05, 0.0), (te + 0.2, 2.2), (cue("radiators") - 0.4, 2.2), (cue("radiators") - 0.35, 1.2), (DUR, 1.2)])
    LOOPS.append(o); LOOP_B.append(b_); LOOP_PTS.append(pts)
    flow_beads(f"RFlow{k}_", pts, 18, 140.0, [(te, cue("oldstyle") - 0.1)], M_WARMB, r=0.75, seed=k)
flow_beads("RBoilFlow", [(-186, 228, 110), (-186, 228, 62), (-191, 212, 62), (-191, 145, 62)], 5, 40.0, [(cue("warms"), cue("each"))], M_WARMB, r=1.0, seed=7)
glow(B_BOILFL, [(0, 0.0), (cue("boiler") - 0.05, 0.0), (cue("boiler") + 0.15, 9.0), (DUR, 9.0)])
# tile warmth (heat-map tint) + shimmer
glow(B_TILE, [(0, 0.22), (cue("hidden") - 0.2, 0.22), (cue("hidden") - 0.15, 0.0), (T_LID1 + 0.6, 0.0), (T_LID1 + 1.6, 0.3), (DUR, 0.3)])
glow(B_CONC, [(0, 0.0), (cue("each"), 0.0), (cue("each") + 1.0, 0.18), (DUR, 0.18)])
glow(B_SOFA, [(0, 0.0), (cue("furniture") - 0.1, 0.0), (cue("furniture") + 0.5, 0.25), (cue("you") + 0.6, 0.0), (DUR, 0.0)])
shimmer("RShim", 18, -170, 170, -60, 220, 2, 55, 2.4, [(0.0, cue("hidden") - 0.15), (cue("warming") - 0.4, cue("vents") - 0.1), (cue("would") - 0.1, DUR)], seed=2, w=26, r=0.12)
GPEB = sphere("RPebble", 0.9, M_GRAV, (0, 0, -900), sub=1)
fx.scatter(bpy.data.objects["RGravel"], GPEB, density=0.002, scale_min=0.6, scale_max=1.8, seed=4)

# =====================================================================================================
# (S) the slab at 3x, x = SX, cut face y = 0 (camera at -y). (RAD) a cast-iron radiator at real scale, x = RX.
# =====================================================================================================
SX, K3 = 2000.0, 3.0
ZS_T = -TILE_T * K3; ZS_SB = ZS_T - SLAB_T * K3; ZS_FB = ZS_SB - FOAM_T * K3; ZS_GB = ZS_FB - 40
box("STile", SX - 220, SX + 220, 0, 300, ZS_T, 0, M_TILES)
for k in range(1, 4): box(f"SGroutLine{k}", SX - 220 + 110 * k - 0.6, SX - 220 + 110 * k + 0.6, -0.2, 300, ZS_T + 0.2, 0.1, M_GROUT)
SLAB_S = box("SSlab", SX - 220, SX + 220, 0, 300, ZS_SB, ZS_T, M_CONCS)
box("SFoam", SX - 220, SX + 220, 0, 300, ZS_FB, ZS_SB, M_FOAMS)
box("SGravel", SX - 220, SX + 220, 0, 300, ZS_GB, ZS_FB, M_GRAVS)
box("SSoil", SX - 220, SX + 220, 0, 300, ZS_GB - 90, ZS_GB, M_SOILS)
box("SBack", SX - 900, SX + 900, 900, 905, -600, 600, mat("StudioBack", (0.035, 0.04, 0.05), 0.8)[0])
GPEB2 = sphere("SPebble", 2.2, M_GRAVS, (0, 0, -900), sub=1)
fx.scatter(bpy.data.objects["SGravel"], GPEB2, density=0.0006, scale_min=0.6, scale_max=1.6, seed=5)
TZ = (ZS_T + ZS_SB) / 2
S_TX = [SX - 67.5, SX - 22.5, SX + 22.5, SX + 67.5]
M_CORE, B_CORE = emat("WaterCore", BLUE, 1.0)
for k, tx in enumerate(S_TX):
    cyl(f"STube{k}", 0.8 * K3, 300, (tx, 150 - 0.6, TZ), mat(f"PEXS{k}", PEX_RGB, 0.35)[0], seg=32, axis="Y")
    cyl(f"SCore{k}", 0.8 * K3 * 0.66, 300, (tx, 150 - 0.9, TZ), M_CORE, seg=32, axis="Y")
    for h in range(3):                                                       # heat halos grow into the concrete
        o = cyl(f"SHalo{k}_{h}", 1.0, 0.3, (0, 0, 0), M_HALO, seg=40, axis="Y"); o.location = (tx, -0.4 - 0.05 * h, TZ)
        t0 = cue("hands") + 0.3 * h + 0.1 * k
        windows(o, [(t0, cue("radiates") + 0.4), (cue("today"), cue("would") - 0.1)])
        bake_scale(o, lambda t, t0=t0: (lambda u: (3 + 8 * u, 1, 3 + 8 * u))(((t - t0) / 1.6) % 1.0 if t >= t0 else 0.0))
ecol(B_CORE, [(0, BLUE), (cue("the6") - 0.2, BLUE), (cue("the6") + 0.3, ORANGE), (cue("the12") - 0.2, ORANGE), (cue("the12"), BLUE), (cue("a7") + 0.3, ORANGE), (DUR, ORANGE)])
glow(B_CORE, [(0, 0.8), (cue("the6") + 0.3, 2.4), (cue("holds") - 0.3, 2.4), (cue("holds"), 0.4), (cue("hours2") + 0.4, 0.4), (cue("and6"), 2.0), (DUR, 2.4)])
# slab + tile heat map: B5 soaks up; B7 cold blue -> slowly orange, then holds while the boiler is off
ecol(B_CONCS, [(0, WARMC), (cue("the12") - 0.1, WARMC), (cue("the12"), (0.25, 0.55, 1.0)), (cue("many") - 0.2, (0.25, 0.55, 1.0)), (cue("but") + 0.2, WARMC), (DUR, WARMC)])
glow(B_CONCS, [(0, 0.0), (cue("soaks") - 0.3, 0.0), (cue("up") + 0.4, 0.55), (cue("the12") - 0.1, 0.55), (cue("the12"), 0.35), (cue("many") - 0.2, 0.3),
               (cue("but") + 0.2, 0.6), (DUR, 0.6)])
ecol(B_TILES, [(0, WARMC)]); glow(B_TILES, [(0, 0.0), (cue("radiates") - 0.2, 0.0), (cue("radiates") + 0.4, 0.4), (cue("the12") - 0.1, 0.4), (cue("the12"), 0.0),
                                           (cue("but") - 0.4, 0.0), (cue("but") + 0.4, 0.35), (DUR, 0.35)])
shimmer("SShim", 10, SX - 70, SX + 70, 40, 160, 2, 70, 2.0, [(cue("radiates") - 0.1, cue("warming") + 0.4), (cue("today"), cue("would") - 0.1)], seed=6, w=30, r=0.25)
glow(B_FOAMS, [(0, 0.0), (cue("stops") - 0.05, 0.0), (cue("stops") + 0.1, 3.0), (cue("stops") + 0.8, 0.4), (cue("ground") + 0.3, 0.4), (cue("korean") - 0.3, 0.0), (DUR, 0.0)])
# heat arrows: down out of the slab, stop at the foam
ARROW_T = []
for k, tx in enumerate([SX - 45, SX, SX + 45]):
    a = empty(f"SArrow{k}")
    cyl(f"SArrowShaft{k}", 0.9, 9, (0, 0, 5.5), M_ARROW, a, seg=12); cyl(f"SArrowHead{k}", 2.6, 4.5, (0, 0, -1.2), M_ARROW, a, seg=16, r2=0.0)
    t0 = cue("insulation") + 0.15 * k; t1 = cue("stops") + 0.15 * k
    windows(a, [(t0 - 0.05, t1 + 0.9)])
    bake_loc(a, PW([(0, (tx, -6, ZS_T - 6)), (t0, (tx, -6, ZS_T - 6)), (t1, (tx, -6, ZS_SB + 6)), (t1 + 0.12, (tx, -6, ZS_SB + 8)), (DUR, (tx, -6, ZS_SB + 8))]))
    ring_burst(f"SStop{k}_", (tx, -7, ZS_SB), [t1], R0=2, R1=16, dur=0.5, m_=M_RING, axis="Y")
    ARROW_T.append(round(t1, 3))
# clock dial (the slab takes hours)
CLK = empty("SClock", (SX + 40, -10, 52))
o = torus("SClockRing", 15, 0.9, M_CLOCK); o.parent = CLK; o.matrix_parent_inverse = Matrix.Identity(4); o.rotation_euler = (math.radians(90), 0, 0)
for h in range(12):
    a_ = 2 * math.pi * h / 12; box(f"SClockTick{h}", -0.45, 0.45, -0.4, 0.4, 12, 14, M_CLOCK, CLK).rotation_euler = (0, a_, 0)
HM, HH = empty("SClockMin", (0, -1, 0), CLK), empty("SClockHour", (0, -1.5, 0), CLK)
box("SClockMinHand", -0.6, 0.6, -0.4, 0.4, 0, 11.5, M_CLOCK, HM); box("SClockHourHand", -0.8, 0.8, -0.4, 0.4, 0, 7.5, M_CLOCK, HH)
sphere("SClockHub", 1.4, M_CLOCK).parent = CLK
windows(CLK, [(cue("the12") - 0.1, cue("and6") - 0.2)])
spin = PW([(0, 0.0), (cue("many") - 0.3, 0.0), (cue("up4") + 0.2, 6.0), (cue("holds"), 6.0), (cue("hours2") + 0.4, 12.0), (DUR, 12.0)])   # turns of the minute hand
HM.rotation_mode = "XYZ"; HH.rotation_mode = "XYZ"
bake(HM, "rotation_euler", 1, [2 * math.pi * spin(t) for t in TS]); bake(HH, "rotation_euler", 1, [2 * math.pi * spin(t) / 12 + 1.0 for t in TS])
# floor thermometer on the tile (lower column)
TH_FLOOR = thermo("SThermo", (SX + 45, 40, 0), 50, M_THORA, [(0, 0.08), (cue("these") - 0.1, 0.08), (cue("twentyfive") + 0.2, 0.42), (DUR, 0.42)], s=1.3)
for o_ in [o for o in bpy.data.objects if o.name.startswith("SThermo")]: windows(o_, [(cue("these") - 0.35, cue("the6") - 0.2)])
# (RAD) cast-iron radiator, real scale
RX = 2900.0
for k in range(9):
    box(f"RadCol{k}", RX - 36 + 8 * k, RX - 30 + 8 * k, -10, 10, 12, 72, M_IRON, bevel=2.2)
cyl("RadPipeTop", 2.2, 76, (RX, 0, 68), M_IRON, seg=16, axis="X"); cyl("RadPipeBot", 2.2, 76, (RX, 0, 16), M_IRON, seg=16, axis="X")
box("RadFloor", RX - 300, RX + 300, -200, 300, -2, 0, M_WOOD); box("RadWall", RX - 300, RX + 300, 30, 40, -2, 300, M_WALL)
glow(B_IRON, [(0, 0.0), (cue("radiators") - 0.1, 0.0), (cue("hotter") + 0.2, 3.5), (DUR, 3.5)])
thermo("RadThermo", (RX + 55, -5, 0), 70, M_THRED, [(0, 0.1), (cue("radiators"), 0.1), (cue("hotter") + 0.3, 0.92), (DUR, 0.92)], s=1.0)
shimmer("RadShim", 6, RX - 30, RX + 30, -12, 12, 74, 70, 1.6, [(cue("radiators") + 0.4, cue("these") - 0.05)], seed=8, w=20, r=0.25)

# =====================================================================================================
# (C) two tall test rooms at x = CX (19 ft high, open front at y = 0): left = floor vent, right = warm floor
# =====================================================================================================
CX, CH = 4000.0, 580.0
for side, x0 in (("L", CX - 310), ("R", CX + 10)):
    box(f"C{side}Floor", x0, x0 + 300, 0, 300, -6, 0, M_WOOD if side == "L" else M_TILE)
    box(f"C{side}Back", x0 - 10, x0 + 310, 300, 310, -6, CH + 10, M_WALL)
    box(f"C{side}Ceil", x0 - 10, x0 + 310, 0, 310, CH, CH + 10, M_WALL)
    box(f"C{side}SofaB", x0 + 160, x0 + 280, 230, 290, 0, 40, M_SOFA, bevel=3); box(f"C{side}SofaK", x0 + 160, x0 + 280, 275, 292, 40, 80, M_SOFA, bevel=3)
box("CWallL", CX - 320, CX - 310, 0, 310, -6, CH + 10, M_WALL); box("CWallMid", CX - 10, CX + 10, 0, 310, -6, CH + 10, M_WALL); box("CWallR", CX + 310, CX + 320, 0, 310, -6, CH + 10, M_WALL)
box("CVent", CX - 260, CX - 220, 120, 150, 0, 0.6, mat("VentGrille", (0.7, 0.7, 0.7), 0.4, 1.0)[0])
for k in range(5): box(f"CVentSlat{k}", CX - 258, CX - 222, 122 + 5.5 * k, 124 + 5.5 * k, 0.6, 1.0, M_DARK)
M_CFLOOR = bpy.data.materials["Tile"]                                          # right floor shares the warm tile tint
BANDS_L, BANDS_R = [], []
NB = 9
for side, x0, lst in (("L", CX - 300, BANDS_L), ("R", CX + 20, BANDS_R)):
    for k in range(NB):
        m_, b_ = emat(f"Band{side}{k}", (0.5, 0.5, 0.5), 0.0)
        box(f"CBand{side}{k}", x0, x0 + 280, 297, 298, k * CH / NB + 1, (k + 1) * CH / NB - 1, m_)
        lst.append(b_)
def lerp3(a, b, u): return tuple(a[i] + (b[i] - a[i]) * u for i in range(3))
TV0, TV1 = cue("vents") + 0.2, cue("cold")
for k, b_ in enumerate(BANDS_L):
    u = k / (NB - 1); col = lerp3((0.15, 0.45, 1.0), (1.0, 0.18, 0.08), u)
    ecol(b_, [(0, (0.15, 0.45, 1.0)), (TV0, (0.15, 0.45, 1.0)), (TV1, col), (DUR, col)])
    glow(b_, [(0, 0.6), (DUR, 0.6)])
for k, b_ in enumerate(BANDS_R):
    col = lerp3((1.0, 0.48, 0.16), (1.0, 0.44, 0.14), k / (NB - 1))
    ecol(b_, [(0, (0.15, 0.45, 1.0)), (cue("in2") - 0.3, (0.15, 0.45, 1.0)), (cue("university") + 0.4, col), (DUR, col)])
    glow(b_, [(0, 0.6), (DUR, 0.6)])
# hot air from the vent: straight up, then along the ceiling
rnd = random.Random(11)
for k in range(28):
    xe = CX - 300 + rnd.uniform(10, 280); ye = rnd.uniform(40, 260); ze = CH - rnd.uniform(8, 60)
    pts = [(CX - 240 + rnd.uniform(-12, 12), 135 + rnd.uniform(-10, 10), 2), (CX - 240 + rnd.uniform(-25, 25), 135, CH - 30), (xe, ye, ze)]
    cum = path_cum(pts); t0 = TV0 + rnd.uniform(0, 1.6); dur_ = rnd.uniform(1.0, 1.5)
    o = sphere(f"CAir{k}", 3.2, M_HOTB, sub=1); windows(o, [(t0, cue("the12") - 0.1)])
    bake_loc(o, lambda t, pts=pts, cum=cum, t0=t0, d=dur_: path_at(pts, cum, cum[-1] * clamp01((t - t0) / d)))
shimmer("CShim", 8, CX + 30, CX + 290, 30, 270, 2, CH - 40, 3.5, [(cue("in2") - 0.3, cue("the12") - 0.1)], seed=12, w=60, r=0.8)
POLE = cyl("CPole", 0.8, CH, (CX + 230, 150, CH / 2), mat("PoleGrey", (0.5, 0.5, 0.52), 0.4, 1.0)[0], seg=8)
SENS = []
for nm, z_, t_ in (("Low", 61.0, cue("two")), ("High", 549.0, cue("eighteen"))):
    o = sphere(f"CSensor{nm}", 5.0, M_GRING, (CX + 230, 146, z_)); SENS.append(o)
    ring_burst(f"CSensRing{nm}", (CX + 230, 140, z_), [t_ + 0.05, cue("one2") + 0.05], R0=4, R1=40, dur=0.6, m_=M_GRING, axis="Y")

# =====================================================================================================
# (O) a generic old stone floor over smoke flues at x = OX (cut face y = 0): firebox right, chimney left. No people.
# =====================================================================================================
OX = 6000.0
box("OSoil", OX - 330, OX + 360, 0, 320, -130, -42, M_SOIL)
box("OFlueBack", OX - 300, OX + 260, 300, 320, -42, -14, M_STONE2)
for k, yr in enumerate((90, 190)):
    box(f"ORidge{k}", OX - 300, OX + 260, yr - 12, yr + 12, -42, -14, M_STONE2, bevel=1.0)
box("OFlueFloor", OX - 300, OX + 260, 0, 300, -44, -42, M_DARK)
STONES = []
for i in range(9):
    for j in range(5):
        x0, y0 = OX - 300 + 62.2 * i, 0 + 62 * j
        o = box(f"OStone{i}_{j}", x0 + 0.8, x0 + 61.4, y0 + 0.8, min(320, y0 + 61.2), -14, -6 + random.uniform(-0.6, 0.6), M_STONE, bevel=1.2)
        STONES.append(o)
box("OClay", OX - 300, OX + 260, 0, 320, -6, 0, M_CLAY)
# firebox (right) and chimney (left)
box("OFireFloor", OX + 260, OX + 360, 0, 120, -46, -42, M_STONE2)
box("OFireBack", OX + 350, OX + 360, 0, 120, -46, 60, M_STONE2); box("OFireSide", OX + 260, OX + 360, 110, 120, -46, 60, M_STONE2)
box("OFireTop", OX + 255, OX + 365, 0, 120, 50, 64, M_STONE2, bevel=1.0)
box("OFireLip", OX + 255, OX + 365, -2, 6, 20, 50, M_STONE2)
FLAMES = []
for k in range(6):
    o = cyl(f"OFlame{k}", 5.5 - k * 0.3, 34 + 6 * (k % 3), (0, 0, 0), M_FLAME, seg=16, r2=0.0)
    o.rotation_euler = (random.uniform(-0.15, 0.15), random.uniform(-0.2, 0.2), 0)
    bx, by = OX + 285 + 12 * (k % 3), 30 + 22 * (k // 3); o.location = (bx, by, -42 + 13)
    bake_scale(o, lambda t, k=k: (1, 1, 0.75 + 0.25 * math.sin(9 * t + k * 1.7) + 0.15 * math.sin(23 * t + k)))
    FLAMES.append(o)
box("OEmbers", OX + 275, OX + 335, 22, 78, -42, -39, emat("Embers", (1.0, 0.22, 0.03), 2.5)[0])
glow(B_FLAME, [(0, 0.9), (cue("kitchen") + 0.2, 0.9), (cue("fire") + 0.1, 2.2), (DUR, 1.8)])
SPARK = box("OSparkEmitter", OX + 280, OX + 330, 20, 70, -32, -30, M_FLAME)
pm_sp = fx.particles(SPARK, "sparks", F(cue("korean")) - 20, F(cue("today")), count=260)
SPARK.show_instancer_for_render = False; SPARK.show_instancer_for_viewport = False
box("OChimney", OX - 360, OX - 300, 120, 200, -44, 280, M_STONE2, bevel=1.5)
box("OChimneyDuct", OX - 330, OX - 300, 0, 120, -42, -14, M_STONE2)
SMK = box("OSmokeEmitter", OX - 352, OX - 308, 128, 192, 280, 282, M_STONE2)
pm_sm = fx.particles(SMK, "dust", F(cue("korean")) - 60, F(cue("today")), count=500)
if pm_sm:
    ps = pm_sm.particle_system.settings; ps.normal_factor = 0.6; ps.effector_weights.gravity = -0.05; ps.particle_size = 3.0; ps.lifetime = 60
    ps.instance_object.data.materials[0] = mat("Smoke", (0.35, 0.33, 0.32), 0.9)[0]
SMK.show_instancer_for_render = False; SMK.show_instancer_for_viewport = False
for k in range(6):                                                             # timber posts + paper panels behind (generic)
    box(f"OPost{k}", OX - 300 + 110 * k, OX - 288 + 110 * k, 300, 312, 0, 230, M_TIMBER, bevel=0.6)
    if k < 5: box(f"OPaper{k}", OX - 288 + 110 * k, OX - 190 + 110 * k, 304, 308, 30, 210, M_PAPER)
    if k < 5:
        for g in range(1, 4): box(f"OLatV{k}_{g}", OX - 288 + 110 * k + 24.5 * g - 0.8, OX - 288 + 110 * k + 24.5 * g + 0.8, 302, 303.5, 30, 210, M_TIMBER)
        for g in range(1, 6): box(f"OLatH{k}_{g}", OX - 288 + 110 * k, OX - 190 + 110 * k, 302, 303.5, 30 + 30 * g - 0.8, 30 + 30 * g + 0.8, M_TIMBER)
box("OBeam", OX - 310, OX + 270, 298, 314, 230, 246, M_TIMBER)
# smoke beads: firebox -> along the flue under the stones -> chimney -> up
FLUE = [(OX + 300, 40, -30), (OX + 250, 40, -28), (OX - 290, 40, -28), (OX - 330, 60, -28), (OX - 330, 150, 0), (OX - 330, 160, 270)]
flow_beads("OSmokeB", FLUE, 22, 260.0, [(cue("smoke") - 0.3, cue("today"))], M_SMOKEB, r=3.0, seed=13)
glow(B_STONE, [(0, 0.0), (cue("smoke"), 0.0), (cue("centuries") + 0.4, 0.35), (DUR, 0.35)])
glow(B_CLAY, [(0, 0.0), (cue("fire"), 0.0), (cue("centuries") + 0.8, 0.25), (DUR, 0.25)])
LOGS = []
for k in range(3):
    o = cyl(f"OLog{k}", 4.0, 34, (0, 0, 0), M_LOG, seg=10, axis="Y"); o.location = (OX + 290 + 18 * k, 50 + 6 * k, 30 + 9 * k)
    o.rotation_euler = (0, 0, math.radians(-15 + 20 * k)); LOGS.append(o)
T_LOG = cue("kitchen") - 0.4
fx.rigid(LOGS, [bpy.data.objects["OFireFloor"], bpy.data.objects["OFireBack"], bpy.data.objects["OFireSide"]], mass=2.0, friction=0.8, bounce=0.15)
for o in LOGS:
    try:
        o.rigid_body.kinematic = True; o.keyframe_insert("rigid_body.kinematic", frame=1)
        o.rigid_body.kinematic = False; o.keyframe_insert("rigid_body.kinematic", frame=F(T_LOG)); linearize(o)
    except Exception as e: print("[fx] log kinematic key skipped", e)
    windows(o, [(T_LOG - 0.05, DUR)])        # stays visible after (the O station is never seen again)

# =====================================================================================================
# world + lights
# =====================================================================================================
fx.hdri("interior", strength=0.35, show_background=False)
area("RWindowLight", (90, 380, 160), 120, 1.6e5, (0.70, 0.80, 1.0), (40, 60, 0))
area("RCeil", (20, 100, 250), 260, 1.4e5, (1.0, 0.84, 0.66), (0, 100, 0))
area("RFrontFill", (60, -280, 30), 180, 2.2e5, (1.0, 0.93, 0.85), (0, -100, -20))
area("RWallFill", (-60, 120, 160), 120, 6.0e4, (1.0, 0.9, 0.8), (-200, 190, 80))
point("RLamp", (170, 250, 150), 2.0e4, (1.0, 0.7, 0.4), radius=10)
area("SKey", (SX - 260, -420, 220), 320, 5.0e5, (1.0, 0.94, 0.86), (SX, 0, -20))
area("SFill", (SX + 340, -280, 0), 260, 2.2e5, (0.75, 0.85, 1.0), (SX, 0, -30))
area("SRim", (SX, 300, 200), 300, 1.2e5, (0.9, 0.95, 1.0), (SX, 0, 0))
area("RadKey", (RX - 120, -220, 160), 160, 1.2e5, (1.0, 0.93, 0.85), (RX, 0, 40))
area("CFront", (CX, -700, 300), 700, 9.0e5, (1.0, 0.95, 0.9), (CX, 150, 290))
area("CTop", (CX, 150, CH - 20), 400, 1.5e5, (1.0, 0.95, 0.9), (CX, 150, 0))
area("OFill", (OX - 80, -420, 160), 400, 3.0e5, (1.0, 0.86, 0.7), (OX, 100, -10))
fire_l = point("OFireLight", (OX + 300, 40, -5), 0.0, (1.0, 0.55, 0.2), radius=12)[1]
for t, v in [(0, 3.0e4), (cue("fire"), 3.0e4), (cue("fire") + 0.3, 8.0e4), (DUR, 7.0e4)]:
    fire_l.energy = v; fire_l.keyframe_insert("energy", frame=F(t))
fx.glare(threshold=1.0, strength=0.35, size=7)

# =====================================================================================================
# camera (shots: (t, loc, target, lens[, "cut"]))
# =====================================================================================================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
TGT = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(TGT)
tc_ = cam.constraints.new("TRACK_TO"); tc_.target = TGT; tc_.track_axis = "TRACK_NEGATIVE_Z"; tc_.up_axis = "UP_Y"
cam_d.clip_start = 0.5; cam_d.clip_end = 60000
c = cue
OVER = ((0, 10, 560), (0, 100, 0), 40)
SHOTS = [
    (0.0, (-70, -95, 26), (40, 200, 18), 26),                                                  # hook: low over the warm tiles, glide in
    (c("hidden") - 0.3, (-40, -55, 32), (50, 210, 22), 26),
    (c("hidden") - 0.3, (70, -270, -2), (0, -100, -12), 34, "cut"),                            # R section: the layers at the cut edge
    (c("loops") - 0.3, (40, -230, 4), (0, -100, -10), 34),
    (c("loops") - 0.3, *OVER, "cut"),                                                          # overhead: the lid slides away, loops draw
    (c("a2") - 0.25, (0, 20, 530), (0, 100, 0), 40),
    (c("a2") - 0.25, (-80, 90, 150), (-196, 225, 120), 28, "cut"),
    (c("warms") + 0.2, (-84, 96, 140), (-196, 222, 112), 28),                             # boiler on the left wall
    (c("manifold") - 0.3, (-95, 110, 95), (-192, 185, 55), 28),                                # manifold + valves
    (c("valves") - 0.1, (-125, 140, 72), (-192, 175, 55), 30),
    (c("each") - 0.25, (-125, 140, 72), (-192, 175, 55), 30),
    (c("each") - 0.25, *OVER, "cut"),                                                          # overhead: loops light up one by one
    (c("oldstyle") - 0.25, (0, 20, 530), (0, 100, 0), 40),
    (c("oldstyle") - 0.25, (RX + 30, -190, 75), (RX + 10, 0, 48), 34, "cut"),                  # radiator: red hot, thermometer up
    (c("these") - 0.3, (RX + 45, -150, 70), (RX + 20, 0, 48), 34),
    (c("these") - 0.3, (SX + 30, -230, 30), (SX + 40, 0, 22), 40, "cut"),                    # floor thermometer on the slab, lower
    (c("because") - 0.3, (SX + 25, -210, 28), (SX + 40, 0, 22), 40),
    (c("because") - 0.3, *OVER, "cut"),                                                        # overhead: the floor closes and glows
    (c("the6") - 0.25, (0, 20, 530), (0, 100, 0), 40),
    (c("the6") - 0.25, (SX - 22.5, -80, TZ + 2), (SX - 22.5, 0, TZ), 50, "cut"),                      # S: a tube, halos into the slab
    (c("soaks") - 0.2, (SX, -260, -12), (SX, 0, -16), 40),
    (c("radiates"), (SX, -260, 22), (SX, 0, 14), 40),
    (c("warming") - 0.1, (SX, -270, 24), (SX, 0, 15), 40),
    (c("warming") - 0.1, (-15, 15, 80), (42, 112, 0), 30, "cut"),
    (c("feet2") + 0.45, (-12, 18, 82), (42, 114, 0), 30),                              # R: warm soles on the rug, the sofa
    (c("furniture") - 0.1, (10, 60, 95), (80, 245, 40), 30),
    (c("you") - 0.1, (-120, -80, 120), (40, 180, 40), 26),
    (c("vents") - 0.25, (-130, -95, 125), (40, 180, 40), 26),
    (c("vents") - 0.25, (CX, -980, 300), (CX, 0, 295), 30, "cut"),                             # C: both rooms
    (c("blow") - 0.1, (CX - 160, -620, 300), (CX - 160, 0, 300), 30),
    (c("cold") + 0.2, (CX - 160, -620, 250), (CX - 160, 0, 250), 30),
    (c("in2") - 0.1, (CX + 160, -900, 280), (CX + 160, 0, 280), 30),
    (c("stayed") - 0.2, (CX + 160, -900, 280), (CX + 160, 0, 280), 30),
    (c("one2") - 0.3, (CX, -980, 300), (CX, 0, 295), 30),
    (c("the12") - 0.25, (CX, -1000, 300), (CX, 0, 295), 30),
    (c("the12") - 0.25, (SX + 10, -270, 10), (SX + 10, 0, 6), 40, "cut"),                     # S: cold slab, clock spins
    (c("and6") - 0.3, (SX + 5, -280, 0), (SX + 5, 0, -4), 40),
    (c("and6") - 0.3, (SX, -250, -30), (SX, 0, -38), 40, "cut"),                               # S lower: arrows stop at the foam
    (c("korean") - 0.3, (SX, -240, -36), (SX, 0, -42), 40),
    (c("korean") - 0.3, (OX - 20, -560, 10), (OX - 20, 0, -12), 30, "cut"),                      # O: stone floor over the flues
    (c("kitchen") - 0.5, (OX + 230, -270, -2), (OX + 285, 0, -16), 32),
    (c("fire") + 0.3, (OX + 200, -290, -2), (OX + 250, 0, -16), 32),
    (c("centuries") + 0.1, (OX + 20, -430, -2), (OX + 20, 0, -14), 32),
    (c("today") - 0.3, (OX + 10, -440, -2), (OX + 10, 0, -14), 32),
    (c("today") - 0.3, (SX, -250, 6), (SX, 0, -8), 40, "cut"),                                # S: hot water pipes, same job
    (c("would") - 0.3, (SX, -230, 2), (SX, 0, -10), 40),
    (c("would") - 0.3, (-40, -60, 40), (40, 200, 25), 26, "cut"),                              # CTA: warm living room, slow pull back
    (DUR, (-110, -130, 75), (40, 210, 30), 26),
]
SHOTS.sort(key=lambda s: s[0])
_ov = [(c("loops") - 0.3, c("a2") - 0.25), (c("each") - 0.25, c("oldstyle") - 0.25), (c("because") - 0.3, c("the6") - 0.25)]
windows(CEIL, [(0, _ov[0][0]), (_ov[0][1], _ov[1][0]), (_ov[1][1], _ov[2][0]), (_ov[2][1], DUR)])     # no ceiling in the overhead shots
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
else: fx.bake_rigid(max(1, F(T_LOG) - 3), FRAMES)
print("[fx] fluid not used: the water stays inside the tubes (keyed beads + core glow)")

# ================= export =================
AP = {"r_tile": (14, -100, -0.6), "r_slab": (-6, -100, Z_MID), "r_foam": (8, -100, Z_SLAB_BOT - FOAM_T / 2), "r_gravel": (-4, -100, -24),
      "r_pex": (-180 + 90 * 2 + 37.5, 100, TUBE_Z), "r_boiler": (-172, 237, 150), "r_manifold": (-190, 150, 50), "r_valves": (-185, 180, 62),
      "r_sofa": (90, 260, 60), "r_feet": (42, 112, 1),
      "s_tube": (S_TX[1], -1, TZ), "s_slab": (SX - 45, -1, TZ + 8), "s_foam": (SX - 30, -1, (ZS_SB + ZS_FB) / 2), "s_tile": (SX - 40, -1, ZS_T / 2),
      "s_thermo": (SX + 45, 40, 50 * 0.42 + 3), "rad_thermo": (RX + 55, -5, 70 * 0.92 + 2), "rad": (RX - 20, -10, 60),
      "c_vent": (CX - 240, 135, 2), "c_ceiling": (CX - 160, 150, CH - 20), "c_floorL": (CX - 160, 150, 10),
      "c_low": (CX + 230, 146, 61), "c_high": (CX + 230, 146, 549),
      "o_fire": (OX + 300, 0, 0), "o_flue": (OX + 40, 0, -28), "o_chimney": (OX - 330, 120, 150), "o_stone": (OX + 60, 0, -10), "s_clock": (SX + 40, -10, 68)}
anchors = {k: [] for k in AP}
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr)
    for k, p_ in AP.items():
        p = world_to_camera_view(scene, cam, Vector(p_))
        anchors[k].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4], "lid_off": round(T_LID0, 3), "lid_on": round(T_LID1, 3),
          "draw": [round(T_DRAW0, 3), round(T_DRAW1, 3)], "boiler_on": round(c("boiler"), 3), "valves": [round(v + 0.12, 3) for v in VALVES],
          "loops_on": [round(c("each") + 0.2 * k + 0.1, 3) for k in range(4)], "rad_hot": round(c("hotter"), 3),
          "arrows_stop": ARROW_T, "clock": [round(c("many") - 0.3, 3), round(c("up4") + 0.2, 3), round(c("holds"), 3), round(c("hours2") + 0.4, 3)],
          "sensors": [round(c("two") + 0.05, 3), round(c("eighteen") + 0.05, 3), round(c("one2") + 0.05, 3)], "vent_on": round(TV0, 3),
          "logs": round(T_LOG, 3), "fire_up": round(c("fire"), 3), "foam_flash": round(c("stops"), 3)}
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
