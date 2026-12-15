# Knob and tube wiring in an old attic (3d-135): "Some old houses still run on wires held up by little porcelain knobs."
# Set (1 unit = 1 cm): an old house cut open at the front (gable faces the camera, ridge along Y). Ceiling joists along X (rough old
#   2x8 at y = 0, 40, 80, 160, 200, 240) + a deeper beam at y = 120, lath-and-plaster ceiling (top z = 0) with an attic hatch, the room
#   below with a pendant light. Two knob-and-tube runs along Y on porcelain knobs nailed to the joist tops: HOT at x = XH, NEUTRAL at
#   x = XN (25 cm apart). Both pass THROUGH the beam in porcelain tubes. Everything with x < XH is split off so the section shots
#   (hook flash-forward, tube, trapped heat) can hide it and show the cut through the hot wire.
#   Loose-fill insulation = a rising box + lumpy displaced top (+ scattered tufts) that buries the run; blower hose at the hatch.
# Generic, no brands, no people (the tester pen floats), no numerals in 3D.
# Cues: every PLAN.md beat cue is a word, resolved as the next occurrence after the previous beat's cue (the one nearest the plan
#   time when the word repeats). All words are also exported as cues "word", "word2", ... (n-th occurrence) in timeline.json.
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
DUR = round(WORDS[-1]["end"] + VO + 1.0, 2)      # open loop + spoken FOLLOW line, then ~1 s fade
FRAMES = int(round(DUR * FPS))
F = lambda t: max(1, int(round(t * FPS)) + 1)
random.seed(135)

# ---------- word cues ----------
norm = lambda s: "".join(ch for ch in s.lower() if ch.isalnum())
C, _cnt = {}, {}
WS = []
for w in WORDS:
    n = norm(w["text"]); _cnt[n] = _cnt.get(n, 0) + 1
    C[n if _cnt[n] == 1 else f"{n}{_cnt[n]}"] = round(VO + w["start"], 3)
    WS.append((n, round(VO + w["start"], 3)))
C["end"] = DUR
def c(name): return C[name]
# PLAN.md beats: (cue word, plan time without the VO offset)
PLAN = [("some", 0.0), ("and", 4.5), ("keep", 8.0), ("this", 11.8), ("look", 16.0), ("each", 18.6), ("porcelain", 22.9), ("through", 26.6),
        ("porcelain", 31.0), ("and", 33.8), ("the", 38.8), ("theres", 44.9), ("and", 48.7), ("so", 53.3), ("insulation", 56.5), ("thats", 61.4),
        ("some", 68.6), ("follow", 70.7)]
B, _prev = [], -1.0
for word, pt in PLAN:
    cand = [t for n, t in WS if n == word and t > _prev + 1e-6]
    t = min(cand, key=lambda x: abs(x - VO - pt)) if cand else None
    assert t is not None, word
    B.append(t); _prev = t
B[0] = 0.0
B.append(DUR)
def w(word, after):
    """next occurrence of `word` at or after time `after`"""
    return next(t for n, t in WS if n == word and t >= after - 1e-6)
print("BEATS", [(p[0], b) for p, b in zip(PLAN, B)])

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
CL = bpy.data.collections.new("Set"); scene.collection.children.link(CL)

# ---------- easing (all clamped) ----------
def clamp01(x): return max(0.0, min(1.0, x))
def ease(p): p = clamp01(p); return p * p * (3 - 2 * p)
def pop(t, t0, d=0.25):
    p = (t - t0) / d
    if p <= 0: return 0.0
    if p >= 1.6: return 1.0
    if p <= 1: return 1.12 * ease(p)
    return 1.12 - 0.12 * ease((p - 1) / 0.6)
def inwin(t, wins): return any(a <= t < b for a, b in wins)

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
def ecolor_keys(b, keys):
    for t_, rgb in keys: b.inputs["Emission Color"].default_value = (*rgb, 1); b.inputs["Emission Color"].keyframe_insert("default_value", frame=F(t_))
def gseq(b, seq):
    """Emission colour + strength over time. seq = [(t, rgb, strength, ramp)]: ramp 0 = hard switch (a cut), else seconds to blend in."""
    prev = None
    for t, rgb, s, ramp in seq:
        if prev is not None:
            t_hold = t - (ramp if ramp > 0 else 1.0 / FPS)
            ecolor_keys(b, [(max(0, t_hold), prev[0])]); glow(b, [(max(0, t_hold), prev[1])])
        ecolor_keys(b, [(t, rgb)]); glow(b, [(t, s)]); prev = (rgb, s)
def pbr(tex, scale_per_m, dirt, name, bright=1.0):
    return fx.pbr(tex, scale=scale_per_m * 0.01, dirt=dirt, name=name, bright=bright)   # scene unit = cm
def bsdf_of(m_): return next(n for n in m_.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
def linearize(idb):
    ad = getattr(idb, "animation_data", None)
    if not ad or not ad.action: return
    for fc in _fcs(idb):
        for kp in fc.keyframe_points: kp.interpolation = "LINEAR"
def linearize_all():
    for m_ in bpy.data.materials:
        if m_.node_tree: linearize(m_.node_tree)
    for l_ in bpy.data.lights: linearize(l_)
def insert_mix(m_, rgb, keys, blend="MIX"):
    nt = m_.node_tree; b = bsdf_of(m_)
    lk = b.inputs["Base Color"].links
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = blend
    mx.inputs["B"].default_value = (*rgb, 1)
    if lk: nt.links.new(lk[0].from_socket, mx.inputs["A"])
    else: mx.inputs["A"].default_value = b.inputs["Base Color"].default_value
    nt.links.new(mx.outputs["Result"], b.inputs["Base Color"])
    for t_, v in keys: mx.inputs["Factor"].default_value = v; mx.inputs["Factor"].keyframe_insert("default_value", frame=F(t_))
    return mx
def noise_bump(m_, scale, strength, color_ramp=None):
    nt = m_.node_tree; b = bsdf_of(m_); N = nt.nodes; Lk = nt.links.new
    n = N.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = scale; n.inputs["Detail"].default_value = 8
    tc = N.new("ShaderNodeTexCoord"); Lk(tc.outputs["Object"], n.inputs["Vector"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = strength; Lk(n.outputs["Fac"], bp.inputs["Height"]); Lk(bp.outputs["Normal"], b.inputs["Normal"])
    if color_ramp:
        r = N.new("ShaderNodeValToRGB"); r.color_ramp.elements[0].color = (*color_ramp[0], 1); r.color_ramp.elements[1].color = (*color_ramp[1], 1)
        Lk(n.outputs["Fac"], r.inputs["Fac"]); Lk(r.outputs["Color"], b.inputs["Base Color"])
    return n

GOLD = (0.98, 0.74, 0.27); CYAN = (0.30, 0.92, 1.0); RED = (1.0, 0.22, 0.12); ORANGE = (1.0, 0.45, 0.12); WHITE = (1.0, 0.97, 0.92); REDOR = (1.0, 0.32, 0.12)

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
def curve_obj(name, pts, r, m_, parent=None, res=3):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = r; cu.bevel_resolution = res
    sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1)
    for p_, q in zip(sp.points, pts): p_.co = (*q, 1)
    o = bpy.data.objects.new(name, cu); CL.objects.link(o); cu.materials.append(m_)
    if parent: o.parent = parent; o.matrix_parent_inverse = Matrix.Identity(4)
    return o
def smooth_curve(name, pts, r, m_, res=3):
    o = curve_obj(name, pts, r, m_, res=res); sp = o.data.splines[0]
    sp.type = "NURBS"; sp.order_u = 3; sp.use_endpoint_u = True; o.data.resolution_u = 6
    return o
def lathe(name, prof, m_, a0=0.0, a1=2 * math.pi, seg=40, smooth=True):
    """Solid of revolution of the closed (r, z) polygon `prof` around local Z from a0 to a1 (partial sweep gets flat caps)."""
    full = abs(a1 - a0) >= 2 * math.pi - 1e-6
    nr = seg if full else seg + 1
    bm = bmesh.new(); rings = []
    for i in range(nr):
        a = a0 + (a1 - a0) * i / seg
        rings.append([bm.verts.new((max(r, 0.01) * math.cos(a), max(r, 0.01) * math.sin(a), z)) for r, z in prof])
    n = len(prof)
    for i in range(nr if full else nr - 1):
        A, Bb = rings[i], rings[(i + 1) % nr]
        for j in range(n):
            try:
                f = bm.faces.new([A[j], Bb[j], Bb[(j + 1) % n], A[(j + 1) % n]]); f.smooth = smooth
            except ValueError: pass
    if not full:
        for ring in (rings[0], rings[-1][::-1]):
            try:
                f = bm.faces.new(ring); f.smooth = False
            except ValueError: pass
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.001)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_obj(name, bm, m_)
def prism(name, poly, y0, y1, m_):
    """Polygon in the XZ plane extruded along Y from y0 to y1."""
    bm = bmesh.new()
    A = [bm.verts.new((x, y0, z)) for x, z in poly]; Bv = [bm.verts.new((x, y1, z)) for x, z in poly]
    bm.faces.new(A); bm.faces.new(Bv[::-1]); n = len(poly)
    for i in range(n): bm.faces.new([A[i], A[(i + 1) % n], Bv[(i + 1) % n], Bv[i]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_obj(name, bm, m_)
def area(name, loc, size, energy, rgb=(1, 1, 1), target=None):
    d_ = bpy.data.lights.new(name, "AREA"); d_.size = size; d_.energy = energy; d_.color = rgb
    o = bpy.data.objects.new(name, d_); scene.collection.objects.link(o); o.location = loc
    if target: o.rotation_euler = (Vector(target) - o.location).to_track_quat("-Z", "Y").to_euler()
    return o, d_
def point(name, loc, energy, rgb=(1, 1, 1), radius=2.0):
    d_ = bpy.data.lights.new(name, "POINT"); d_.energy = energy; d_.color = rgb; d_.shadow_soft_size = radius
    o = bpy.data.objects.new(name, d_); scene.collection.objects.link(o); o.location = loc; return o, d_
def lkeys(d_, keys):
    for t_, e_ in keys: d_.energy = e_; d_.keyframe_insert("energy", frame=F(t_))
def no_shadow(o):
    try: o.visible_shadow = False
    except Exception: pass
    return o
def ring_burst(name, loc, times, R0=2.0, R1=26.0, dur=0.55, m_=None, axis="Y"):
    out = []
    for k, t0 in enumerate(times):
        o = torus(f"{name}{k}", 1.0, 0.035, m_); o.location = loc
        if axis == "Y": o.rotation_euler = (math.radians(90), 0, 0)
        if axis == "X": o.rotation_euler = (0, math.radians(90), 0)
        windows(o, [(t0, t0 + dur)]); no_shadow(o)
        bake_scale(o, lambda t, t0=t0: (lambda p: (R0 + (R1 - R0) * p, R0 + (R1 - R0) * p, max(0.05, 1 - p)))(clamp01((t - t0) / dur)))
        out.append(o)
    return out
def pop_in(o, t0, t1, d=0.25):
    windows(o, [(t0, t1)]); bake_scale(o, lambda t: (lambda s: (s, s, s))(max(0.01, pop(t, t0, d))))

# =====================================================================================================
# layout + timing
# =====================================================================================================
XH, XN = -15.0, 10.0               # hot / neutral run (along Y), 25 cm apart
WZ, WR = 24.5, 0.5                 # wire height (in the knob grooves) + cloth radius (enlarged a little for readability)
JY = [0.0, 40.0, 80.0, 160.0, 200.0, 240.0]   # ceiling joists (along X)
BY = 120.0                         # the beam the wires pass through (porcelain tubes)
HW = 255.0                         # inner half width of the house
Y0, Y1 = -25.0, 262.0              # front cut / back wall
HX0, HX1, HY0, HY1 = 40.0, 100.0, 165.0, 195.0   # attic hatch opening
KST = (XH - 1.85, 80.0)            # the knob that pops on in the macro beat
B1, B2, B3, B4, B5, B6, B7, B8, B9, B10, B11, B12, B13, B14, B15, B16, B17, B18, BEND = B
SEC = [(B2, B3), (B8, B9), (B15, B16)]          # section shots: everything with x < XH hidden
T_POUR0, T_POUR1 = w("blowing", B14) - 0.1, B15 - 0.08
T_BACK0 = w("buried", B16) + 0.45; T_BACK1 = T_BACK0 + 1.2      # insulation pulls back off the run
def ins_h(t):
    if B2 <= t < B3: return 32.0
    if T_POUR0 <= t < B15: return 0.3 + 31.7 * ease((t - T_POUR0) / (T_POUR1 - T_POUR0))
    if B15 <= t < T_BACK0: return 32.0
    if T_BACK0 <= t < T_BACK1: return 0.3 + 31.7 * (1 - ease((t - T_BACK0) / (T_BACK1 - T_BACK0)))
    return 0.0
INS_W = [(B2, B3), (T_POUR0, T_BACK1)]
INS_WL = [(T_POUR0, B15), (B16, T_BACK1)]
CU_FLAKE = w("flakes", B11)

# =====================================================================================================
# materials
# =====================================================================================================
M_JOIST = pbr("rough_wood", 1.2, 0.45, "OldJoist", bright=0.95)
MX_CHAR = insert_mix(M_JOIST, (0.10, 0.05, 0.025), [(0, 0.0), (B2 - 0.02, 0.0), (B2, 0.55), (B3 - 0.02, 0.55), (B3, 0.0),
                                                     (B15 + 0.5, 0.0), (w("dry", B15) + 0.4, 0.6), (B16 + 3.0, 0.6), (B17, 0.0)])
M_RAFT = pbr("rough_wood", 1.0, 0.35, "Rafter", bright=1.05)
M_DECK = pbr("brown_planks_03", 1.0, 0.4, "RoofBoards", bright=1.0)
M_GABLE = pbr("old_planks_02", 0.9, 0.4, "GableBoards", bright=1.0)
M_PLASTER = pbr("rough_plaster_03", 1.0, 0.5, "PlasterTop", bright=0.85)
M_CEIL = pbr("painted_plaster_wall", 0.8, 0.25, "CeilingPaint", bright=1.0)
M_WALL = pbr("painted_plaster_wall", 0.8, 0.3, "RoomWall", bright=0.9)
M_FLOOR = pbr("wood_floor_worn", 0.8, 0.25, "RoomFloor", bright=1.0)
M_SIDING = pbr("weathered_planks", 0.8, 0.3, "Siding", bright=1.0)
M_SHINGLE, _ = mat("Shingles", (0.09, 0.085, 0.08), 0.85); noise_bump(M_SHINGLE, 0.4, 0.5, ((0.06, 0.055, 0.05), (0.13, 0.12, 0.11)))
M_GROUND, _ = mat("Ground", (0.05, 0.045, 0.04), 0.95)
M_PORC, B_PORC = mat("Porcelain", (0.93, 0.92, 0.88), 0.07, emit_rgb=GOLD)
try: B_PORC.inputs["Coat Weight"].default_value = 0.6
except Exception: pass
insert_mix(M_PORC, (0.55, 0.5, 0.42), [(0, 0.12)])            # a little attic dust on the glaze
M_NAIL, _ = mat("NailSteel", (0.22, 0.2, 0.19), 0.45, metallic=1.0)
def cloth_mat(name, copper_mask=False):
    m, b = mat(name, (0.055, 0.042, 0.03), 0.92, emit_rgb=GOLD)
    nt = m.node_tree; N = nt.nodes; Lk = nt.links.new
    tc = N.new("ShaderNodeTexCoord")
    wv = N.new("ShaderNodeTexWave"); wv.inputs["Scale"].default_value = 1.6; wv.inputs["Distortion"].default_value = 2.0
    Lk(tc.outputs["Object"], wv.inputs["Vector"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.35; Lk(wv.outputs["Fac"], bp.inputs["Height"]); Lk(bp.outputs["Normal"], b.inputs["Normal"])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.6; Lk(tc.outputs["Object"], nz.inputs["Vector"])
    rr = N.new("ShaderNodeValToRGB"); rr.color_ramp.elements[0].color = (0.035, 0.027, 0.02, 1); rr.color_ramp.elements[1].color = (0.10, 0.075, 0.05, 1)
    Lk(nz.outputs["Fac"], rr.inputs["Fac"])
    if not copper_mask:
        Lk(rr.outputs["Color"], b.inputs["Base Color"]); return m, b, None
    # bare copper where the cloth flaked off: |y - 60| + noise < 6.5, faded in by a keyed factor
    sep = N.new("ShaderNodeSeparateXYZ"); Lk(tc.outputs["Object"], sep.inputs[0])
    d = N.new("ShaderNodeMath"); d.operation = "SUBTRACT"; d.inputs[1].default_value = 60.0; Lk(sep.outputs["Y"], d.inputs[0])
    ab = N.new("ShaderNodeMath"); ab.operation = "ABSOLUTE"; Lk(d.outputs[0], ab.inputs[0])
    n2 = N.new("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = 0.9; Lk(tc.outputs["Object"], n2.inputs["Vector"])
    ad = N.new("ShaderNodeMath"); ad.operation = "MULTIPLY_ADD"; ad.inputs[1].default_value = 6.0; Lk(n2.outputs["Fac"], ad.inputs[0]); Lk(ab.outputs[0], ad.inputs[2])
    mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 8.0; mr.inputs["From Max"].default_value = 9.0
    mr.inputs["To Min"].default_value = 1.0; mr.inputs["To Max"].default_value = 0.0; Lk(ad.outputs[0], mr.inputs["Value"])
    fk = N.new("ShaderNodeMath"); fk.operation = "MULTIPLY"; Lk(mr.outputs["Result"], fk.inputs[0])
    for t_, v in [(0, 0.0), (CU_FLAKE - 0.05, 0.0), (CU_FLAKE + 0.5, 1.0)]:
        fk.inputs[1].default_value = v; fk.inputs[1].keyframe_insert("default_value", frame=F(t_))
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.inputs["B"].default_value = (0.95, 0.5, 0.3, 1)
    Lk(fk.outputs[0], mx.inputs["Factor"]); Lk(rr.outputs["Color"], mx.inputs["A"]); Lk(mx.outputs["Result"], b.inputs["Base Color"])
    Lk(fk.outputs[0], b.inputs["Metallic"])
    rg = N.new("ShaderNodeMapRange"); rg.inputs["To Min"].default_value = 0.92; rg.inputs["To Max"].default_value = 0.28
    Lk(fk.outputs[0], rg.inputs["Value"]); Lk(rg.outputs["Result"], b.inputs["Roughness"])
    return m, b, fk
M_HOT, B_HOT, _ = cloth_mat("ClothHot", copper_mask=True)
M_NEU, B_NEU, _ = cloth_mat("ClothNeutral")
M_FLAKE, _, _ = cloth_mat("ClothFlake")
M_INS, B_INS = mat("LooseFill", (0.86, 0.84, 0.78), 1.0, emit_rgb=ORANGE)
_nf = noise_bump(M_INS, 0.9, 1.0, ((0.50, 0.48, 0.44), (0.86, 0.84, 0.79)))
_nf.inputs["Detail"].default_value = 14; _nf.inputs["Roughness"].default_value = 0.75
try:
    _vn = M_INS.node_tree.nodes.new("ShaderNodeTexVoronoi"); _vn.inputs["Scale"].default_value = 1.4
    _tc = M_INS.node_tree.nodes.new("ShaderNodeTexCoord"); M_INS.node_tree.links.new(_tc.outputs["Object"], _vn.inputs["Vector"])
    _ad = M_INS.node_tree.nodes.new("ShaderNodeMath"); _ad.operation = "MULTIPLY_ADD"; _ad.inputs[1].default_value = 0.6
    M_INS.node_tree.links.new(_vn.outputs["Distance"], _ad.inputs[0]); M_INS.node_tree.links.new(_nf.outputs["Fac"], _ad.inputs[2])
    _bp = next(n for n in M_INS.node_tree.nodes if n.type == "BUMP"); M_INS.node_tree.links.new(_ad.outputs[0], _bp.inputs["Height"])
except Exception as e: print("[fx] insulation fibre skipped", e)
try: B_INS.inputs["Subsurface Weight"].default_value = 0.15
except Exception: pass
M_HOSE, _ = mat("BlowerHose", (0.2, 0.21, 0.22), 0.4); noise_bump(M_HOSE, 0.6, 0.4)
M_NOZ, _ = mat("HoseCuff", (0.35, 0.36, 0.38), 0.35, metallic=0.8)
M_NM, _ = mat("NewCable", (0.92, 0.86, 0.62), 0.45)                      # newer plastic-sheathed cable
M_TAPE, _ = mat("Tape", (0.015, 0.015, 0.017), 0.25)
M_GHOST, B_GHOST = mat("GhostGround", (0.4, 1.0, 0.5), 0.5, emit_rgb=(0.45, 1.0, 0.55), alpha=0.0)
M_INVIS, _ = mat("Invisible", (0, 0, 0), 1.0, alpha=0.0)
M_X, B_X = emat("RedX", RED, 6.0)
M_DIM, B_DIM = emat("DimLine", CYAN, 6.0)
M_RING, _ = emat("Ring", CYAN, 6.0)
M_REDRING, _ = emat("RedRing", RED, 6.0)
M_BEAD, _ = emat("CurrentBead", GOLD, 8.0)
M_WISP, B_WISP = mat("AirWisp", (0.3, 0.9, 1.0), 0.5, emit_rgb=CYAN, alpha=0.45); B_WISP.inputs["Emission Strength"].default_value = 3.0
M_FLAME, _ = mat("Flame", (1.0, 0.4, 0.08), 0.5, emit_rgb=(1.0, 0.22, 0.02), alpha=0.45); bsdf_of(M_FLAME).inputs["Emission Strength"].default_value = 3.0
M_FLAME2, _ = mat("FlameCore", (1.0, 0.75, 0.3), 0.5, emit_rgb=(1.0, 0.5, 0.08), alpha=0.6); bsdf_of(M_FLAME2).inputs["Emission Strength"].default_value = 4.0
M_PEN, _ = mat("TesterBody", (0.95, 0.72, 0.08), 0.35)
M_PENG, _ = mat("TesterTip", (0.2, 0.21, 0.23), 0.3)
M_LED, B_LED = emat("TesterLED", RED, 0.0)
M_BULB, B_BULB = emat("Bulb", (1.0, 0.78, 0.5), 12.0)
M_SHADE, _ = mat("Shade", (0.95, 0.93, 0.88), 0.35, emit_rgb=(1.0, 0.8, 0.55)); bsdf_of(M_SHADE).inputs["Emission Strength"].default_value = 0.8
M_BRASS, _ = mat("Brass", (0.75, 0.55, 0.3), 0.3, metallic=1.0)
M_OUTLINE, B_OUTLINE = emat("HouseOutline", RED, 0.0)
M_BACK, _ = mat("Backdrop", (0.012, 0.013, 0.016), 0.9)
M_DUST, _ = mat("Dust", (0.33, 0.29, 0.24), 0.95)
M_SMOKE, _ = mat("Smoke", (0.3, 0.29, 0.28), 1.0, alpha=0.08)

# wire glow (warm "live" line, hot / neutral colour coding, heat trapped under the insulation)
H_HOT = [(0, GOLD, 0.35, 0), (B2, RED, 5.5, 0), (B3, GOLD, 0.0, 0), (B4, GOLD, 0.0, 0), (c("knob"), GOLD, 3.0, 0.25), (B5, GOLD, 0.15, 0),
         (B6, GOLD, 0.06, 0), (c("hot"), REDOR, 2.2, 0.2), (B7, GOLD, 0.03, 0), (B10, GOLD, 0.03, 0), (w("current", B10), GOLD, 0.5, 0.4),
         (B11, GOLD, 0.02, 0), (B14, GOLD, 0.03, 0), (B15, GOLD, 0.6, 0), (w("hotter", B15), ORANGE, 3.5, 0.6), (w("dry", B15), RED, 6.0, 0.8),
         (B16, RED, 4.0, 0), (T_BACK1 + 0.3, GOLD, 0.1, 0.8), (B17, GOLD, 3.0, 0), (B18, GOLD, 0.5, 0), (B18 + 1.2, GOLD, 2.5, 1.0)]
H_NEU = [(0, GOLD, 0.35, 0), (B2, ORANGE, 2.0, 0), (B3, GOLD, 0.0, 0), (B4, GOLD, 0.0, 0), (c("knob"), GOLD, 3.0, 0.25), (B5, GOLD, 0.15, 0),
         (B6, GOLD, 0.06, 0), (c("neutral"), WHITE, 2.2, 0.2), (B7, GOLD, 0.03, 0), (B10, GOLD, 0.03, 0), (w("current", B10), GOLD, 0.5, 0.4),
         (B11, GOLD, 0.02, 0), (B14, GOLD, 0.03, 0), (B15, GOLD, 0.5, 0), (w("hotter", B15), ORANGE, 1.8, 0.6),
         (B16, ORANGE, 1.8, 0), (T_BACK1 + 0.3, GOLD, 0.1, 0.8), (B17, GOLD, 3.0, 0), (B18, GOLD, 0.5, 0), (B18 + 1.2, GOLD, 2.5, 1.0)]
gseq(B_HOT, H_HOT); gseq(B_NEU, H_NEU)
glow(B_INS, [(0, 0.0), (B2 - 0.02, 0.0), (B2, 0.0), (B15 + 0.5, 0.0), (B16 - 0.1, 0.0)])

# =====================================================================================================
# house shell, room, ceiling
# =====================================================================================================
SECL = []        # parts left of the hot run: hidden in the section shots
RISE, EAVE = 150.0, 275.0
def zr(x): return RISE - (RISE - 20.0) * abs(x) / EAVE          # top line of the rafters
box("Ground", -2500, 2500, -2500, 2500, -280, -262, M_GROUND)
box("Backdrop", -4000, 4000, 1800, 1820, -2500, 2500, M_BACK)
box("Floor", -HW, HW, Y0, Y1, -262, -250, M_FLOOR)
box("BackWall", -HW - 12, HW + 12, Y1, Y1 + 12, -262, 0, M_WALL)
for s in (-1, 1):
    box(f"SideWall{s}", s * HW, s * (HW + 12), Y0, Y1 + 12, -262, 0, M_WALL)
    box(f"SideSiding{s}", s * (HW + 12), s * (HW + 14), Y0 - 2, Y1 + 14, -262, 4, M_SIDING)
    box(f"Baseboard{s}", s * (HW - 1.5), s * HW, Y0, Y1, -250, -238, M_WALL)
    box(f"TopPlate{s}", s * (HW - 2), s * (HW + 12), Y0, Y1 + 12, 0, 10, M_RAFT)
box("BackSiding", -HW - 14, HW + 14, Y1 + 12, Y1 + 14, -262, 4, M_SIDING)
box("BackBaseboard", -HW, HW, Y1 - 1.5, Y1, -250, -238, M_WALL)
# ceiling: plaster (attic side, rough) + painted underside; hatch hole; split at XH for the section shots
def ceil_rects():
    return [(-HW, XH, Y0, Y1, "L"), (XH, HW, Y0, HY0, "R"), (XH, HW, HY1, Y1, "R"), (XH, HX0, HY0, HY1, "R"), (HX1, HW, HY0, HY1, "R")]
CEIL = []
for i, (x0, x1, y0, y1, side) in enumerate(ceil_rects()):
    a = box(f"Plaster{side}{i}", x0, x1, y0, y1, -3, 0, M_PLASTER); b = box(f"CeilPaint{side}{i}", x0, x1, y0, y1, -3.4, -3, M_CEIL)
    CEIL.append(a)
    if side == "L": SECL += [a, b]
for s, (x0, x1, y0, y1) in enumerate([(HX0 - 2, HX1 + 2, HY0 - 2, HY0), (HX0 - 2, HX1 + 2, HY1, HY1 + 2), (HX0 - 2, HX0, HY0, HY1), (HX1, HX1 + 2, HY0, HY1)]):
    box(f"HatchTrim{s}", x0, x1, y0, y1, -5, 0, M_RAFT)
# joists (along X), split at XH; the beam at BY (deeper), split at XH, bored for both runs
JOISTS = []
for k, y in enumerate(JY):
    jl = box(f"JoistL{k}", -HW - 10, XH, y - 2.5, y + 2.5, 0, 20, M_JOIST, bevel=0.3)
    jr = box(f"JoistR{k}", XH, HW + 10, y - 2.5, y + 2.5, 0, 20, M_JOIST, bevel=0.3)
    SECL.append(jl); JOISTS += [jl, jr]
BEAML = box("BeamL", -HW - 10, XH, BY - 5, BY + 5, 0, 36, M_JOIST, bevel=0.4)
BEAMR = box("BeamR", XH, HW + 10, BY - 5, BY + 5, 0, 36, M_JOIST, bevel=0.4)
SECL.append(BEAML)
BORES = []
for xr in (XH, XN):
    bc = cyl(f"Bore{xr}", 1.6, 30, (xr, BY, WZ), M_INVIS, axis="Y", seg=32); bc.hide_render = True; bc.display_type = "WIRE"; BORES.append(bc)
    for bm_ in (BEAML, BEAMR):
        md = bm_.modifiers.new("bore", "BOOLEAN"); md.operation = "DIFFERENCE"; md.object = bc; md.solver = "EXACT"
# roof: rafters on both slopes (A-frames along Y), board deck + shingles; back gable boards
for k, y in enumerate([y for y in JY] + [BY]):
    for s in (-1, 1):
        prism(f"Rafter{k}_{s}", [(s * EAVE, 20.0), (0.0, RISE), (0.0, RISE - 14.0), (s * EAVE, 6.0)], y + 3.0, y + 8.0, M_RAFT)
for s in (-1, 1):
    xe = s * (EAVE + 12)
    prism(f"Deck{s}", [(xe, zr(EAVE + 12)), (0.0, RISE), (0.0, RISE + 2.5), (xe, zr(EAVE + 12) + 2.5)], Y0 - 10, Y1 + 18, M_DECK)
    prism(f"Shingle{s}", [(xe - s * 0.0, zr(EAVE + 12) + 2.5), (0.0, RISE + 2.5), (0.0, RISE + 5.0), (xe, zr(EAVE + 12) + 5.0)], Y0 - 12, Y1 + 20, M_SHINGLE)
prism("Gable", [(-HW - 12, 0.0), (HW + 12, 0.0), (HW + 12, zr(HW + 12)), (0.0, RISE), (-HW - 12, zr(HW + 12))], Y1, Y1 + 10, M_GABLE)
# house outline (flashes red in the insurers beat)
OUT_PTS = [(-HW - 16, Y0 - 3, -262), (-HW - 16, Y0 - 3, zr(EAVE + 12) - 2), (0, Y0 - 3, RISE + 7), (HW + 16, Y0 - 3, zr(EAVE + 12) - 2), (HW + 16, Y0 - 3, -262), (-HW - 16, Y0 - 3, -262)]
OUTLINE = no_shadow(curve_obj("HouseOutline", OUT_PTS, 2.2, M_OUTLINE))
windows(OUTLINE, [(B17, B18)])
glow(B_OUTLINE, [(0, 0), (B17, 0), (w("insurers", B17), 8), (w("insurers", B17) + 0.3, 1.5), (w("cover", B17), 9), (w("cover", B17) + 0.35, 2), (B18 - 0.05, 6), (B18, 0)])
# pendant light in the room below
FX_, FY_ = -90.0, 100.0
cyl("Canopy", 6.0, 1.6, (FX_, FY_, -4.2), M_BRASS, seg=32)
cyl("Cord", 0.35, 40, (FX_, FY_, -24), M_BRASS, seg=10)
lathe("Shade", [(3.5, -44), (16, -64), (15.4, -64), (3.0, -44.6)], M_SHADE, seg=48).location = (FX_, FY_, 0)
sphere("Bulb", 4.0, M_BULB, (FX_, FY_, -57), sub=3)
_, ROOML = point("RoomLight", (FX_, FY_, -60), 1.2e6, (1.0, 0.78, 0.5), radius=4)

# =====================================================================================================
# the run: knobs, tubes, wires
# =====================================================================================================
KNOB_PROF = [(0.01, 0.0), (1.9, 0.0), (2.05, 0.4), (2.05, 3.4), (1.35, 3.85), (1.35, 5.15), (1.95, 5.6), (1.95, 7.0), (1.6, 7.5), (0.01, 7.5)]
KNOBS = {}
for xr, side in ((XH, -1), (XN, 1)):
    for y in JY:
        cx = xr + side * 1.85              # the wire sits in the groove on the knob's side
        kn = lathe(f"Knob{xr}_{y}", KNOB_PROF, M_PORC, seg=36); kn.location = (cx, y, 20.0)
        kn.rotation_euler = (0, 0, random.uniform(0, 6.28))
        nh = cyl(f"NailHead{xr}_{y}", 0.5, 0.3, (0, 0, 0), M_NAIL, seg=12); nh.location = (cx, y, 27.65)
        KNOBS[(round(cx, 2), y)] = (kn, nh)
        # tie wire around the groove holding the conductor
        tw = torus(f"Tie{xr}_{y}", 1.45, 0.09, M_NAIL, segU=24, segV=6); tw.location = (cx, y, WZ)
# the knob that pops on in beat 7 (its nail drives in)
K_KNOB, K_NAILHEAD = KNOBS[(round(KST[0], 2), KST[1])]
T_KPOP = B7 + 0.12
K_NAIL_HIT = [B7 + 0.42, B7 + 0.56, w("nailed", B7) + 0.08]
bake_scale(K_KNOB, lambda t: (lambda s: (s, s, s))(max(0.01, pop(t, T_KPOP, 0.22)) if B7 <= t < B8 else 1.0))
windows(K_KNOB, [(0, B7), (T_KPOP, DUR)])
bpy.data.objects.remove(K_NAILHEAD)
NAIL = empty("KNail", (KST[0], KST[1], 27.65))
cyl("KNailHead", 0.5, 0.3, (0, 0, 0), M_NAIL, parent=NAIL, seg=12)
cyl("KNailShank", 0.22, 9.0, (0, 0, -4.6), M_NAIL, parent=NAIL, seg=10)
def nail_z(t):
    if not (B7 <= t < B8): return 27.65
    z = 33.5
    for k, th in enumerate(K_NAIL_HIT):
        tgt = [31.0, 29.2, 27.65][k]
        if t >= th: z = tgt; continue
        if t >= th - 0.06: z = z + (tgt - z) * ease((t - th + 0.06) / 0.06)
        break
    return z
bake_loc(NAIL, lambda t: (KST[0], KST[1], nail_z(t)))
windows(NAIL, [(0, B7), (T_KPOP + 0.1, DUR)])
# porcelain tubes through the beam: back half (x >= run) always, front half hidden in the section shots
TUBE_PROF = [(0.82, -7.0), (2.2, -7.0), (2.2, -5.8), (1.5, -5.8), (1.5, 7.0), (0.82, 7.0)]
for xr in (XH, XN):
    for nm, a0, a1 in (("Back", -math.pi / 2, math.pi / 2), ("Front", math.pi / 2, 3 * math.pi / 2)):
        tb = lathe(f"Tube{nm}{xr}", TUBE_PROF, M_PORC, a0, a1, seg=20)
        tb.location = (xr, BY, WZ); tb.rotation_euler = (math.radians(-90), 0, 0)
        if nm == "Front" and xr == XH: SECL.append(tb)
# wires (cloth over copper), along Y; the hot one has extra points around the popping knob (lies on the wood until the knob lifts it)
YS = [Y0, 0, 40, 72, 76, 80, 84, 88, 120, 160, 200, 240, 250]
HOT = curve_obj("WireHot", [(XH, y, WZ) for y in YS], WR, M_HOT, res=4)
NEU = curve_obj("WireNeutral", [(XN, y, WZ) for y in YS], WR, M_NEU, res=4)
LIFT_I = [YS.index(v) for v in (76, 80, 84)]
T_LIFT = w("hold", B7)
def lift_z(t):
    if not (B7 <= t < B8): return WZ
    return 20.0 + WR + (WZ - 20.0 - WR) * ease((t - T_LIFT) / 0.45)
_lz = [lift_z(t) for t in TS]
for i in LIFT_I:
    bake(HOT.data, f"splines[0].points[{i}].co", 2, _lz)
for i in (YS.index(72), YS.index(88)):
    bake(HOT.data, f"splines[0].points[{i}].co", 2, [WZ - 0.35 * (WZ - z) for z in _lz])
# the wire slides through the tube at the start of the tube beat
bake_loc(HOT, lambda t: (0, -24.0 * (1 - ease((t - B8 - 0.1) / 1.3)) if B8 <= t < B9 else 0.0, 0))

# =====================================================================================================
# beat props
# =====================================================================================================
# beat 3 + 14: blower hose up through the hatch, coiled next to it, nozzle aimed at the run
HOSE_PTS = [(70, 180, -120), (70, 180, -20), (70, 180, 8), (64, 176, 24), (50, 160, 28), (36, 148, 29)]
HOSE = smooth_curve("BlowerHose", HOSE_PTS, 3.4, M_HOSE)
COIL = curve_obj("HoseCoil", [(135 + (10 + 2.4 * a) * math.cos(a), 222 + (10 + 2.4 * a) * math.sin(a) * 0.8, 24.5 + 0.4 * math.sin(3 * a)) for a in [i * 0.2 for i in range(0, 80)]], 3.2, M_HOSE)
NOZ = cyl("HoseCuff", 3.9, 6.0, (0, 0, 0), M_NOZ, seg=24, axis="X"); NOZ.location = (36, 148, 29)
NOZ.rotation_euler = (0, 0, math.atan2(148 - 160, 36 - 50))
HOSE_W = [(B3, B4), (B14, T_BACK1)]
for o_ in (HOSE, COIL, NOZ): windows(o_, HOSE_W)
def hose_jig(t):
    if T_POUR0 - 0.3 <= t < T_POUR1 + 0.3: return (0.5 * math.sin(t * 41), 0.4 * math.sin(t * 37 + 1), 0.6 * math.sin(t * 53 + 2))
    return (0, 0, 0)
bake_loc(HOSE, hose_jig); bake_loc(NOZ, lambda t: Vector((36, 148, 29)) + Vector(hose_jig(t)))
ring_burst("RNever", (135, 205, 30), [c("never")], R0=4, R1=60, dur=0.6, m_=M_RING, axis="Y")

# beat 6: dimension line between the two runs on "spaced"
T_SPACED = w("spaced", B6)
DIM = empty("DimLine", ((XH + XN) / 2, 22.0, WZ + 6.0))
box("DimBar", XH - (XH + XN) / 2 + 0.6, XN - (XH + XN) / 2 - 0.6, -0.25, 0.25, -0.25, 0.25, M_DIM, parent=DIM)
for s in (-1, 1): box(f"DimTick{s}", s * 12.5 - 0.25, s * 12.5 + 0.25, -0.25, 0.25, -2.2, 2.2, M_DIM, parent=DIM)
for ch in DIM.children: no_shadow(ch)
bake_scale(DIM, lambda t: (max(0.01, ease((t - T_SPACED) / 0.35)), 1, 1))
windows(DIM, [(T_SPACED - 0.02, B7)])

# beat 8: cyan air-gap rings in the tube mouth around the wire
T_NEVER2 = w("never", B8)
for k, yy in enumerate((BY - 7.2, BY + 7.2)):
    gr = torus(f"GapRing{k}", 0.68, 0.06, M_RING, segU=32, segV=6); gr.location = (XH, yy, WZ); gr.rotation_euler = (math.radians(90), 0, 0)
    no_shadow(gr); pop_in(gr, T_NEVER2 - 0.1 + 0.08 * k, B9, 0.25)
ring_burst("RTube", (XH - 0.5, BY - 7.5, WZ), [T_NEVER2], R0=1, R1=9, dur=0.5, m_=M_RING, axis="Y")

# beat 9: a small flame licks the knob and dies out
FK = (XH - 1.85, 40.0)
T_FL0, T_FL1 = B9 + 0.25, w("burn", B9) + 0.75
FLAME = empty("Flame", (FK[0] - 2.6, FK[1] - 1.0, 20.0))
for k, (r_, h_, dx, dy, m_) in enumerate([(1.0, 6.0, 0.0, 0.0, M_FLAME), (0.55, 3.6, 0.3, -0.3, M_FLAME2), (0.6, 4.6, -0.8, 0.5, M_FLAME), (0.5, 3.8, 0.9, 0.6, M_FLAME)]):
    ob = cyl(f"FlameTongue{k}", r_, h_, (dx, dy, h_ / 2), m_, parent=FLAME, seg=14, r2=0.03); no_shadow(ob)
    ob.rotation_euler = (0.12 * (k - 1.5), -0.15 * (k - 1.5), 0)
def flame_s(t):
    if not (T_FL0 <= t < T_FL1): return (0.01, 0.01, 0.01)
    up = ease((t - T_FL0) / 0.25) * (1 - ease((t - (T_FL1 - 0.5)) / 0.5))
    fl = 1 + 0.18 * math.sin(t * 47) + 0.1 * math.sin(t * 83)
    return (max(0.01, up), max(0.01, up), max(0.01, up * fl))
bake_scale(FLAME, flame_s); windows(FLAME, [(T_FL0, T_FL1)])
_, FLAMEL = point("FlameLight", (FK[0] - 4, FK[1] - 3, 25), 0.0, (1.0, 0.55, 0.2), radius=1.5)
bake_scalar(FLAMEL, "energy", [2500 * flame_s(t)[2] if T_FL0 <= t < T_FL1 else 0.0 for t in TS])

# beat 10: current pulses (gold beads) + cyan air wisps carrying the heat away
T_CUR = w("current", B10); T_AIR = w("open", B10)
def path_pt(pts, s):
    seg = [(pts[i + 1] - pts[i]).length for i in range(len(pts) - 1)]; L = sum(seg); d = clamp01(s) * L
    for i, l_ in enumerate(seg):
        if d <= l_ or i == len(seg) - 1: return pts[i].lerp(pts[i + 1], (d / l_) if l_ else 0)
        d -= l_
def beads(name, pts, n, r, m_, wins, speed):
    pts = [Vector(p) for p in pts]; L = sum((pts[i + 1] - pts[i]).length for i in range(len(pts) - 1)); t0 = wins[0][0]
    for k in range(n):
        o = sphere(f"{name}{k}", r, m_, sub=1); windows(o, wins); no_shadow(o); o.scale = (1, 1, 1)
        bake_loc(o, lambda t, k=k: path_pt(pts, ((t - t0) * speed / L + k / n) % 1.0))
beads("PulseHot", [(XH, Y0, WZ), (XH, 250, WZ)], 9, 0.75, M_BEAD, [(T_CUR - 0.05, B11)], 110.0)
beads("PulseNeu", [(XN, 250, WZ), (XN, Y0, WZ)], 9, 0.75, M_BEAD, [(T_CUR - 0.05, B11)], 110.0)
rw = random.Random(10)
for k in range(26):
    xr = XH if k % 2 == 0 else XN
    y0_ = rw.uniform(-10, 110); ph = rw.uniform(0, 1); per = rw.uniform(1.1, 1.6)
    o = sphere(f"Wisp{k}", 0.9, M_WISP, sub=2); no_shadow(o); o.scale = (0.6, 0.6, 3.2)
    windows(o, [(T_AIR, B11)])
    bake_loc(o, lambda t, xr=xr, y0_=y0_, ph=ph, per=per: (xr + 1.5 * math.sin(2.3 * t + ph * 6) * (((t - T_AIR) / per + ph) % 1.0), y0_, WZ + 2 + 38 * (((t - T_AIR) / per + ph) % 1.0)))

# beat 11: cloth flakes (rigid) fall off the hot run between the joists at y 40 and 80; copper shows (material mask)
FLAKES = []
rf = random.Random(11)
for k in range(12):
    yc = 52.5 + k * 1.3 + rf.uniform(-0.3, 0.3); a = rf.uniform(-1.2, 2.4)
    bm = bmesh.new(); arc = 0.9; n_ = 5
    for i in range(n_ + 1):
        for j, rr_ in enumerate((WR + 0.02, WR + 0.16)):
            aa = a - arc / 2 + arc * i / n_
            for yy in (yc - 0.7, yc + 0.7): bm.verts.new((XH + rr_ * math.cos(aa), yy, WZ + rr_ * math.sin(aa)))
    bm.verts.ensure_lookup_table()
    V = lambda i, j, s: bm.verts[(i * 2 + j) * 2 + s]
    for i in range(n_):
        for j in range(2): bm.faces.new([V(i, j, 0), V(i + 1, j, 0), V(i + 1, j, 1), V(i, j, 1)])
        bm.faces.new([V(i, 0, 0), V(i, 1, 0), V(i + 1, 1, 0), V(i + 1, 0, 0)]); bm.faces.new([V(i, 0, 1), V(i + 1, 0, 1), V(i + 1, 1, 1), V(i, 1, 1)])
    bm.faces.new([V(0, 0, 0), V(0, 0, 1), V(0, 1, 1), V(0, 1, 0)]); bm.faces.new([V(n_, 0, 0), V(n_, 1, 0), V(n_, 1, 1), V(n_, 0, 1)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    fo = mesh_obj(f"Flake{k}", bm, M_FLAKE)
    vs = [v.co for v in fo.data.vertices]; cc = sum(vs, Vector()) / len(vs)
    fo.data.transform(Matrix.Translation(-cc)); fo.location = cc
    windows(fo, [(B11, B13)]); FLAKES.append(fo)

# beat 12: ghost (dashed) ground wire + red X
T_GROUND = w("ground", B12)
GX = XN + 25.0
GHOST = empty("GhostGround", (0, 0, 0))
for k in range(14):
    y = Y0 + 4 + k * 18.0
    ob = cyl(f"GhostDash{k}", WR, 10.0, (GX, y, WZ), M_GHOST, parent=GHOST, axis="Y", seg=12); no_shadow(ob)
windows(GHOST, [(B12, B13)])
bg_ = bsdf_of(M_GHOST)
for t_, a_ in [(0, 0.0), (T_GROUND - 0.1, 0.0), (T_GROUND + 0.3, 0.75), (B13, 0.75)]:
    bg_.inputs["Alpha"].default_value = a_; bg_.inputs["Alpha"].keyframe_insert("default_value", frame=F(t_))
glow(bg_, [(0, 0), (T_GROUND - 0.1, 0), (T_GROUND + 0.3, 2.5)])
def red_x(name, loc, size, t0, t1):
    root = empty(name, loc)
    for s in (-1, 1):
        ob = box(f"{name}Bar{s}", -size / 2, size / 2, -size * 0.06, size * 0.06, -size * 0.07, size * 0.07, M_X, parent=root)
        ob.rotation_euler = (0, math.radians(45 * s), 0); no_shadow(ob)
    pop_in(root, t0, t1, 0.25); return root
red_x("GroundX", (GX, 20.0, WZ + 2), 9.0, T_GROUND + 0.55, B13)

# beat 13: a newer plastic cable tapped into the hot run with tape, sparks at the splice
T_TAP = w("tap", B13); T_NOT = w("not", B13)
SPL = (XH, 145.0, WZ)
NM = smooth_curve("NewCable", [(-220, 160, 21.1), (-90, 160, 21.1), (-45, 158, 21.6), (-26, 150, 23.5), (XH - 1.0, 146.5, WZ)], 0.62, M_NM)
NM.data.bevel_factor_end = 1.0
bake_scalar(NM.data, "bevel_factor_end", [max(0.0, ease((t - T_TAP + 0.1) / 0.6)) for t in TS])
windows(NM, [(T_TAP - 0.1, B14)])
TAPE = cyl("SpliceTape", 1.25, 7.0, (0, 0, 0), M_TAPE, axis="Y", seg=16); TAPE.location = SPL
pop_in(TAPE, w("new", B13), B14, 0.2)
_, SPARKL = point("SpliceLight", (XH - 3, 143, WZ + 4), 0.0, (1.0, 0.7, 0.35), radius=0.8)
_fl = random.Random(13)
bake_scalar(SPARKL, "energy", [(9000 * _fl.random() if _fl.random() < 0.55 else 0.0) if T_NOT - 0.05 <= t < B14 - 0.2 else 0.0 for t in TS])

# beat 16: big red X over the buried run, then the tester pen
T_CODE = w("code", B16); T_CHECK = w("check", B16); T_ELEC = w("electrician", B16)
red_x("CodeX", (0.0, 40.0, 50.0), 48.0, T_CODE + 0.05, T_BACK0)
PEN = empty("TesterPen", (0, 0, 0))
cyl("PenTip", 0.35, 3.0, (0, 0, 1.5), M_PENG, parent=PEN, seg=16, r2=0.75)
cyl("PenLED", 0.55, 0.9, (0, 0, 3.4), M_LED, parent=PEN, seg=16)
cyl("PenBody", 1.0, 12.0, (0, 0, 9.8), M_PEN, parent=PEN, seg=20)
cyl("PenCap", 1.02, 2.2, (0, 0, 16.6), M_PENG, parent=PEN, seg=20)
box("PenClip", -0.25, 0.25, 1.0, 1.35, 11.0, 16.5, M_PENG, parent=PEN)
PEN.rotation_euler = (math.radians(35), math.radians(10), 0)
PEN_AX = PEN.rotation_euler.to_matrix() @ Vector((0, 0, 1))
TOUCH = Vector((XH + 0.35, 100.0, WZ + WR + 0.15))
def pen_pos(t):
    u = ease((t - T_ELEC + 0.2) / (T_CHECK - T_ELEC + 0.1))
    return TOUCH + PEN_AX * 45 * (1 - u) + Vector((0, 0, 0.4 * math.sin(3 * t)))
bake_loc(PEN, pen_pos); windows(PEN, [(T_ELEC - 0.25, B17)])
glow(B_LED, [(0, 0), (T_CHECK - 0.05, 0), (T_CHECK + 0.05, 14), (T_CHECK + 0.3, 3), (T_CHECK + 0.45, 14), (T_CHECK + 0.7, 3), (T_CHECK + 0.85, 14)])

# =====================================================================================================
# insulation: rising box + lumpy displaced top (+ tufts scatter), split at XH
# =====================================================================================================
def grid(name, x0, x1, y0, y1, nx, ny, m_):
    bm = bmesh.new(); vs = {}
    for i in range(nx + 1):
        for j in range(ny + 1): vs[i, j] = bm.verts.new((x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny, 0.0))
    for i in range(nx):
        for j in range(ny): bm.faces.new([vs[i, j], vs[i + 1, j], vs[i + 1, j + 1], vs[i, j + 1]])
    o = mesh_obj(name, bm, m_)
    try: o.data.shade_smooth()
    except Exception: pass
    return o
TEX = bpy.data.textures.new("FluffClouds", "CLOUDS"); TEX.noise_scale = 5.0; TEX.noise_depth = 3
INS_OBJS = {}
for side, x0, x1 in (("L", -HW, XH), ("R", XH, HW)):
    bx = box(f"InsBox{side}", x0, x1, Y0, Y1, 0, 1, M_INS)
    bake_scale(bx, lambda t: (1, 1, max(0.01, ins_h(t) - 1.2)))
    tp = grid(f"InsTop{side}", x0, x1, Y0, Y1, max(8, int((x1 - x0) / 4)), int((Y1 - Y0) / 4), M_INS)
    dm = tp.modifiers.new("fluff", "DISPLACE"); dm.texture = TEX; dm.strength = 6.0; dm.mid_level = 0.35
    bake_loc(tp, lambda t: (0, 0, ins_h(t)))
    INS_OBJS[side] = (bx, tp)
    wins = INS_W if side == "R" else INS_WL
    windows(bx, wins); windows(tp, wins)
TUFT = sphere("TuftSrc", 1.1, M_INS, (0, 0, -900), sub=2); TUFT.scale = (1.5, 1.0, 0.4)
for side in ("L", "R"):
    fx.scatter(INS_OBJS[side][1], TUFT, density=0.012, scale_min=0.4, scale_max=1.3, seed=3 if side == "L" else 4)
for side in ("L", "R"): SECL += list(INS_OBJS[side]) if side == "L" else []
# dust specks on the old plaster between the joists (scatter)
DUSTSRC = sphere("DustSrc", 0.35, M_DUST, (0, 0, -900), sub=1); DUSTSRC.scale = (1.4, 1.0, 0.35)
DBL = grid("DustBedL", -HW, XH, Y0, Y1, 2, 2, M_INVIS); DBL.location.z = 0.06
DBR = grid("DustBedR", XH, HW, Y0, Y1, 2, 2, M_INVIS); DBR.location.z = 0.06
fx.scatter(DBL, DUSTSRC, density=0.006, scale_min=0.4, scale_max=1.8, seed=5)
fx.scatter(DBR, DUSTSRC, density=0.006, scale_min=0.4, scale_max=1.8, seed=6)
SECL.append(DBL)
for o_ in SECL:
    if o_.name.startswith("InsBox") or o_.name.startswith("InsTop"): continue
    windows(o_, [(0, SEC[0][0]), (SEC[0][1], SEC[1][0]), (SEC[1][1], SEC[2][0]), (SEC[2][1], DUR)])

# =====================================================================================================
# world + lights + fx
# =====================================================================================================
fx.hdri("interior", strength=0.25, show_background=False)
_, KEY = area("AtticKey", (-170, -110, 150), 160, 1.5e5, (1.0, 0.9, 0.78), (0, 100, 20))
_, FILL = area("AtticFill", (210, -60, 90), 140, 4.5e4, (0.75, 0.85, 1.0), (0, 100, 20))
area("AtticRim", (0, 240, 120), 160, 4.0e4, (1.0, 0.75, 0.5), (0, 60, 20))
area("AtticTop", (20, 90, 125), 200, 6.0e4, (1.0, 0.94, 0.85), (20, 90, 0))
_, SECK = area("SectionKey", (XH - 130, 30, 80), 90, 0.0, (1.0, 0.92, 0.82), (XH, 70, 20))
lkeys(SECK, [(0, 0.0)] + sum([[(a - 0.01, 0.0), (a, 2.5e4), (b - 0.01, 2.5e4), (b, 0.0)] for a, b in SEC], []))
_, HOUSEK = area("HouseKey", (-500, -1100, 500), 600, 0.0, (1.0, 0.93, 0.85), (0, 120, -60))
_HW = [(B4, B5), (B17, DUR)]
lkeys(HOUSEK, [(0, 0.0)] + sum([[(a - 0.01, 0.0), (a, 2.2e6), (b - 0.01, 2.2e6), (b, 0.0)] for a, b in _HW], []))
_, HEATL = point("HeatLight", (XH - 2, 60, WZ + 3), 0.0, (1.0, 0.35, 0.12), radius=1.0)
lkeys(HEATL, [(0, 0.0), (B2 - 0.01, 0.0), (B2, 2500.0), (B3 - 0.01, 2500.0), (B3, 0.0), (B15, 0.0), (w("hotter", B15), 800.0), (w("dry", B15) + 0.5, 2800.0), (B16 - 0.01, 2800.0), (B16, 0.0)])
_, LEDL = point("LEDLight", (0, 0, 0), 0.0, RED, radius=0.3)
bake_loc(bpy.data.objects["LEDLight"], lambda t: pen_pos(t) + Vector((0.5, -1.2, 3.2)))
lkeys(LEDL, [(0, 0.0), (T_CHECK - 0.05, 0.0), (T_CHECK + 0.05, 600.0), (B17 - 0.01, 600.0), (B17, 0.0)])
fx.glare(threshold=1.0, strength=0.45, size=7)

def emitter(name, loc, size, rot=(0, 0, 0)):
    e = grid(name, -size / 2, size / 2, -size / 2, size / 2, 1, 1, M_INVIS); e.location = loc; e.rotation_euler = rot; no_shadow(e)
    return e
SMOKE_DOT = sphere("SmokeDot", 1.0, M_SMOKE, (0, 0, -1200), sub=3)
INS_DOT = sphere("FillDot", 1.0, M_INS, (0, 0, -1200), sub=2); INS_DOT.scale = (1.2, 1.0, 0.8)
def tune(mod, size=None, vel=None, grav=None, life=None, rnd=None, brown=None, mat_=None, count=None):
    if not mod: return
    ps = mod.particle_system.settings
    if size is not None: ps.particle_size = size
    if vel is not None: ps.normal_factor = vel
    if grav is not None: ps.effector_weights.gravity = grav
    if life is not None: ps.lifetime = life
    if rnd is not None: ps.factor_random = rnd
    if brown is not None: ps.brownian_factor = brown
    if count is not None: ps.count = count
    if mat_ is not None:
        ps.instance_object = SMOKE_DOT if mat_ is M_SMOKE else INS_DOT if mat_ is M_INS else ps.instance_object
    mod.particle_system.seed = random.randint(0, 999)
# particles 1: ember sparks + smoke wisps next to the joist in the flash-forward (cut face)
E1 = emitter("EmberEm", (XH - 1.5, 62, WZ + 1.0), 4.0)
tune(fx.particles(E1, "sparks", F(B2 + 0.4), F(B3 - 0.3), count=90), size=0.22, vel=70, grav=0.4, life=14, rnd=0.8)
E1.show_instancer_for_render = False
E2 = emitter("SmokeEm", (XH - 3.0, 66, WZ + 2.0), 8.0)
tune(fx.particles(E2, "dust", F(B2 + 0.2), F(B3 - 0.2), count=70), size=2.6, vel=28, grav=0.0, life=40, rnd=0.6, brown=4.0, mat_=M_SMOKE)
E2.show_instancer_for_render = False
# particles 2: splice sparks
E3 = emitter("SpliceEm", (SPL[0] - 1.2, SPL[1], SPL[2] + 1.0), 1.5, rot=(0, math.radians(-50), 0))
tune(fx.particles(E3, "sparks", F(T_NOT - 0.05), F(B14 - 0.3), count=160), size=0.2, vel=110, grav=1.0, life=12, rnd=0.9)
E3.show_instancer_for_render = False
# particles 3: the insulation pour out of the hose
E4 = emitter("PourEm", (31, 144, 29), 6.0, rot=(math.radians(60), 0, math.radians(-50)))
tune(fx.particles(E4, "dust", F(T_POUR0), F(T_POUR1), count=1400), size=0.9, vel=260, grav=1.0, life=10, rnd=0.6, brown=8.0, mat_=M_INS)
E4.show_instancer_for_render = False
# particles 4: smoke curling off the hot wire against dry wood (trapped heat)
E5 = emitter("SmokeEm2", (XH - 3.0, 60, WZ + 3.0), 10.0)
tune(fx.particles(E5, "dust", F(w("dry", B15) - 0.4), F(B16 - 0.1), count=50), size=2.8, vel=25, grav=0.0, life=40, rnd=0.6, brown=4.0, mat_=M_SMOKE)
E5.show_instancer_for_render = False
# rigid: the cloth flakes fall onto the plaster
FLOOR = box("FlakeFloor", XH - 30, XH + 30, 42, 78, -2, 0.0, M_INVIS); FLOOR.hide_render = True
for o_ in FLAKES + [FLOOR]: o_.hide_viewport = False
fx.rigid(FLAKES, passive=[FLOOR], mass=0.002, friction=0.8, bounce=0.1)
def hold_until(o, t_):
    if not o.rigid_body: return
    o.rigid_body.kinematic = True; o.keyframe_insert("rigid_body.kinematic", frame=1); o.keyframe_insert("rigid_body.kinematic", frame=F(t_))
    o.rigid_body.kinematic = False; o.keyframe_insert("rigid_body.kinematic", frame=F(t_) + 1)
rf2 = random.Random(12)
for k, fo in enumerate(FLAKES): hold_until(fo, CU_FLAKE + rf2.uniform(0.0, 0.7))

# =====================================================================================================
# camera (shots: (t, loc, target, lens[, "cut"]))
# =====================================================================================================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
TGT = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(TGT)
tc_ = cam.constraints.new("TRACK_TO"); tc_.target = TGT; tc_.track_axis = "TRACK_NEGATIVE_Z"; tc_.up_axis = "UP_Y"
cam_d.clip_start = 0.3; cam_d.clip_end = 20000
SEC_A = ((XH - 72, 58, 44), (XH, 62, 17), 28)
SEC_B = ((XH - 58, 60, 38), (XH, 62, 19), 28)
HOUSE_A = ((0, -900, 240), (0, 120, -70), 30)
HOUSE_B = ((0, -780, 230), (0, 120, -60), 30)
T_CLOTH = w("cloth", B11)
SHOTS = [
    (0.0, (XH - 24, -60, 62), (XH + 6, 120, 16), 30),                                   # hook: push along the live run on its knobs
    (B2 - 0.02, (XH - 18, 2, 46), (XH + 6, 130, 18), 32),
    (B2, SEC_A[0], SEC_A[1], SEC_A[2], "cut"),                                          # flash-forward: buried, red, smoke + embers (section)
    (B3 - 0.02, SEC_B[0], SEC_B[1], SEC_B[2]),
    (B3, (-40, -70, 95), (70, 190, 10), 24, "cut"),                                     # open loop: wide attic, the hose at the hatch
    (B4 - 0.02, (-30, -45, 85), (75, 195, 12), 26),
    (B4, HOUSE_A[0], HOUSE_A[1], HOUSE_A[2], "cut"),                                    # house cutaway wide: this is knob and tube
    (B5 - 0.02, HOUSE_B[0], HOUSE_B[1], HOUSE_B[2]),
    (B5, (70, 180, -150), (70, 183, 120), 22, "cut"),                                   # up through the hatch into the attic
    (B6 - 0.02, (70, 180, 48), (0, 90, 20), 24),
    (B6, (-2, -62, 84), (-2, 70, 18), 30, "cut"),                                       # each wire on its own (front medium)
    (B7 - 0.02, (-2, -40, 74), (-2, 80, 19), 32),
    (B7, (XH + 22, 62, 33), (XH - 1, 80, 23), 42, "cut"),                               # macro: a knob pops on, nail drives in
    (B8 - 0.02, (XH + 19, 64, 31), (XH - 1, 80, 23.5), 45),
    (B8, (XH - 48, 98, 38), (XH, 120, 24), 36, "cut"),                                  # section through the beam: tube
    (B9 - 0.02, (XH - 38, 104, 34), (XH, 120, 24), 40),
    (B9, (XH - 26, 16, 33), (XH - 2, 40, 24), 45, "cut"),                               # knob close: flame dies out
    (B10 - 0.02, (XH - 22, 20, 31), (XH - 2, 40, 24), 48),
    (B10, (-60, -30, 66), (-2, 90, 24), 28, "cut"),                                     # open air: current + air wisps
    (B11 - 0.02, (-50, -18, 60), (-2, 90, 24), 30),
    (B11, (-42, 4, 56), (XH, 62, 22), 32, "cut"),                                       # the problem
    (T_CLOTH - 0.05, (XH - 21, 42, 31), (XH, 60, 23), 45, "cut"),                       # macro: cloth flakes off, bare copper
    (B12 - 0.02, (XH - 18, 46, 30), (XH, 60, 22.5), 48),
    (B12, (12, -64, 84), (10, 70, 18), 30, "cut"),                                      # no ground wire
    (B13 - 0.02, (12, -48, 76), (10, 70, 18), 31),
    (B13, (-72, 108, 56), (XH, 146, 22), 36, "cut"),                                    # tapped in: splice + sparks
    (B14 - 0.02, (-62, 114, 50), (XH, 146, 22), 38),
    (B14, (118, 62, 72), (38, 152, 20), 26, "cut"),                                   # the blower hose comes alive, insulation pours
    (B15 - 0.02, (108, 70, 64), (36, 150, 20), 28),
    (B15, SEC_A[0], SEC_A[1], SEC_A[2], "cut"),                                         # section under the insulation: trapped heat
    (B16 - 0.02, SEC_B[0], SEC_B[1], SEC_B[2]),
    (B16, (-12, -80, 105), (0, 90, 15), 30, "cut"),                                     # code + crews: pull back
    (T_ELEC - 0.3, (XH + 34, 66, 48), (XH + 4, 100, 26), 36, "cut"),                   # tester pen touches the wire
    (B17 - 0.02, (XH + 30, 72, 44), (XH + 4, 100, 26), 38),
    (B17, HOUSE_A[0], HOUSE_A[1], HOUSE_A[2], "cut"),                                   # insurers: house outline flashes red
    (B18 - 0.02, HOUSE_B[0], HOUSE_B[1], HOUSE_B[2]),
    (B18, (0, -150, 140), (0, 120, 10), 26, "cut"),                                     # CTA pull-out, calm gold
    (DUR, (0, -700, 260), (0, 120, -40), 30),
]
SHOTS.sort(key=lambda s: s[0])
cam_loc, cam_tgt, cam_lens = [], [], []
for t in TS:
    k = max(i for i, s in enumerate(SHOTS) if s[0] <= t + 1e-6)
    l0, g0, n0 = Vector(SHOTS[k][1]), Vector(SHOTS[k][2]), SHOTS[k][3]
    if k + 1 < len(SHOTS) and not (len(SHOTS[k + 1]) > 4 and SHOTS[k + 1][4] == "cut"):
        t0_, t1 = SHOTS[k][0], SHOTS[k + 1][0]
        u = ease((t - t0_) / (t1 - t0_)) if t1 > t0_ else 1.0
        if k == 0: u = clamp01((t - t0_) / (t1 - t0_)) ** 0.85          # hook moves from frame 1
        l0, g0, n0 = l0.lerp(Vector(SHOTS[k + 1][1]), u), g0.lerp(Vector(SHOTS[k + 1][2]), u), n0 + (SHOTS[k + 1][3] - n0) * u
    cam_loc.append(l0); cam_tgt.append(g0); cam_lens.append(n0)
for ax in range(3):
    bake(cam, "location", ax, [v[ax] for v in cam_loc]); bake(TGT, "location", ax, [v[ax] for v in cam_tgt])
bake_scalar(cam_d, "lens", cam_lens)
cam_d.dof.use_dof = True; cam_d.dof.focus_object = TGT
bake_scalar(cam_d, "dof.aperture_fstop", [max(4.0, min(22.0, 0.10 * (cl - ct).length)) for cl, ct in zip(cam_loc, cam_tgt)])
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
scene.view_settings.exposure = float(arg("--exposure", "0.6"))
prefs.keyframe_new_interpolation_type = "BEZIER"

linearize_all()
# ================= simulations =================
print("[fx] fluid not used: no liquid in this story (wires, porcelain, loose-fill insulation); Mantaflow would add bake time for nothing")
if "--no-rigid-bake" in ARGS: print("[fx] bake_rigid deferred")
else: fx.bake_rigid(max(1, F(CU_FLAKE) - 3), min(FRAMES, F(B13) + 2))

# ---------- export cues (hero_from_scene.py stops here) ----------
# ================= export =================
AP = {"x_knob": (KST[0], KST[1] - 0.5, 27.4), "x_knob2": (XH - 1.85, 40.0, 27.4), "x_hot": (XH, 100.0, WZ), "x_neutral": (XN, 100.0, WZ),
      "x_tube": (XH + 0.4, BY - 7.0, WZ + 1.6), "x_splice": SPL, "x_copper": (XH, 60.0, WZ), "x_ground": (GX, 40.0, WZ), "x_hatch": (70.0, 180.0, 0.0),
      "x_pen": TOUCH, "x_house": (0.0, Y0, RISE)}
anchors = {k: [] for k in AP}
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr)
    for k, p_ in AP.items():
        p = world_to_camera_view(scene, cam, Vector(p_))
        anchors[k].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4]}
for i, b in enumerate(B[:18]): events[f"b{i + 1}"] = round(b, 3)
events.update({"knob_pop": round(T_KPOP, 3), "nail_hits": [round(x, 3) for x in K_NAIL_HIT], "lift": round(T_LIFT, 3), "spaced": round(T_SPACED, 3),
               "slide": round(B8 + 0.1, 3), "gap": round(T_NEVER2, 3), "flame_on": round(T_FL0, 3), "flame_off": round(T_FL1, 3), "current": round(T_CUR, 3),
               "air": round(T_AIR, 3), "flakes": round(CU_FLAKE, 3), "ground": round(T_GROUND, 3), "tap": round(T_TAP, 3), "sparks": round(T_NOT, 3),
               "pour0": round(T_POUR0, 3), "pour1": round(T_POUR1, 3), "code_x": round(T_CODE, 3), "pull0": round(T_BACK0, 3), "pull1": round(T_BACK1, 3),
               "pen_in": round(T_ELEC - 0.25, 3), "beep": round(T_CHECK, 3), "outline": round(w("insurers", B17), 3), "cta": round(B18, 3)})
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
