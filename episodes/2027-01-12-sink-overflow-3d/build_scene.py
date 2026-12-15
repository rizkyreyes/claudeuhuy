# The overflow hole in a bathroom sink and a bathtub (3d-136): "That little hole near the top of your sink is a second drain, hidden inside the sink."
# Set A (1 unit = 1 cm, origin = basin axis on the floor): vanity (open carcass), marble top (z 83-86), round white porcelain drop-in basin
#   (rim z 87.8) cut in half on the plane x = 0 for the section shots (x < 0 half hidden; "Full" and "Half" twins of every cut part).
#   Overflow hole on the back wall (y +, z 80.5) under a chrome faucet; the hollow overflow channel (porcelain jacket + gunk lining) hugs
#   the outside of the bowl wall down to the slotted chrome drain body (overflow port at z 65, below the pop-up stopper seal), tailpiece,
#   chrome P-trap into the tiled wall (y 36).
# Set B (offset OXB = 1000 cm in X): bathtub (tub 1) on a tiled floor, end wall stub with the spout, round overflow plate under it; behind
#   the tub end: gasket, overflow pipe, drain shoe, tee, tailpiece through the floor, trap between the joists (half-cut, open to -y),
#   drywall ceiling of the room below where the brown stain spreads. Tub 2 (mirrored, shower head) only for the bath-vs-shower split.
# Water = animated meshes (shape-keyed basin water, curves in the channel, beads) + one Mantaflow spill over the rim (beat 14, ~2.3 s, res 96).
# Generic, no brands, no people, no numerals in 3D.
# Cues: every PLAN.md beat cue is a word, resolved as the next occurrence after the previous beat's cue (the one nearest the plan time when
#   the word repeats). All words are also exported as cues "word", "word2", ... (n-th occurrence) in timeline.json.
# Run from the episode folder:
#   blender -b -y -P build_scene.py -- --save scene.blend [--stills f1,f2 --pct 25 --samples 8 --out checks] [--anim --out frames] [--cpu]
#   [--no-rigid-bake] [--no-fluid] (animated spill sheet instead of Mantaflow; cache in ./cache_fluid, never committed)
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
random.seed(136)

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
PLAN = [("that", 0.0), ("and", 5.0), ("keep", 8.4), ("behind", 11.4), ("at", 15.6), ("leave", 21.6), ("second", 26.6), ("your", 32.0),
        ("a", 35.4), ("if", 40.4), ("but", 46.6), ("now", 51.6), ("so", 61.5), ("the", 65.5), ("and", 67.6), ("follow", 71.5)]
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


# ---------- extra geometry helpers ----------
def chaikin(pts, it=3):
    """corner-cut smoothing of a polyline (end points kept)"""
    P = [Vector(p) for p in pts]
    for _ in range(it):
        Q = [P[0]]
        for a, b in zip(P[:-1], P[1:]): Q += [a.lerp(b, 0.25), a.lerp(b, 0.75)]
        Q.append(P[-1]); P = Q
    return P
def sweep(name, pts, r_o, r_i, mats, S=(1, 0, 0), half=False, seg=24, caps=True):
    """Pipe along a polyline lying in the plane normal to S. half=True keeps only the +S half (open cut faces lie on that plane).
    mats = [outer, inner, cut]. r_i <= 0 gives a solid rod."""
    S = Vector(S).normalized(); bm = bmesh.new(); P = [Vector(p) for p in pts]; n = len(P)
    angs = [-math.pi / 2 + math.pi * k / seg for k in range(seg + 1)] if half else [2 * math.pi * k / seg for k in range(seg)]
    na = len(angs); solid = r_i <= 0
    O, I = [], []
    for i, p in enumerate(P):
        T = (P[min(n - 1, i + 1)] - P[max(0, i - 1)]).normalized()
        U = T.cross(S).normalized(); Sx = U.cross(T).normalized()
        O.append([bm.verts.new(p + r_o * (math.cos(a) * Sx + math.sin(a) * U)) for a in angs])
        I.append([bm.verts.new(p + max(r_i, 0.001) * (math.cos(a) * Sx + math.sin(a) * U)) for a in angs] if not solid else [bm.verts.new(p)] * 1)
    def f(vs, mi, smooth=True):
        try:
            fc = bm.faces.new(vs); fc.material_index = mi; fc.smooth = smooth; return fc
        except ValueError: return None
    rng_ = range(na - 1) if half else range(na)
    for i in range(n - 1):
        for k in rng_:
            k2 = (k + 1) % na
            f([O[i][k], O[i + 1][k], O[i + 1][k2], O[i][k2]], 0)
            if not solid: f([I[i][k2], I[i + 1][k2], I[i + 1][k], I[i][k]], 1)
        if half:
            if solid:
                f([O[i][0], I[i][0], I[i + 1][0], O[i + 1][0]], 2, False) if False else None
            else:
                f([O[i][0], I[i][0], I[i + 1][0], O[i + 1][0]], 2, False); f([O[i + 1][-1], I[i + 1][-1], I[i][-1], O[i][-1]], 2, False)
    if solid and half:
        for i in range(n - 1): f([O[i][0], O[i + 1][0], O[i + 1][-1], O[i][-1]], 2, False)
    if caps:
        for i in (0, n - 1):
            if solid: f(O[i] if i == 0 else O[i][::-1], 2, False)
            else:
                for k in rng_:
                    k2 = (k + 1) % na; f([O[i][k], O[i][k2], I[i][k2], I[i][k]] if i == 0 else [O[i][k2], O[i][k], I[i][k], I[i][k2]], 2, False)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_obj(name, bm, mats)
def bool_cut(o, cutter, solver="EXACT"):
    md = o.modifiers.new("cut", "BOOLEAN"); md.operation = "DIFFERENCE"; md.object = cutter; md.solver = solver
    cutter.hide_render = True; cutter.display_type = "WIRE"; return md
def cutter_box(name, x0, x1, y0, y1, z0, z1):
    o = box(name, x0, x1, y0, y1, z0, z1, None); o.hide_render = True; o.display_type = "WIRE"; return o
def cutter_cyl(name, r, depth, center, axis="Z", seg=32):
    o = cyl(name, r, depth, center, None, seg=seg, axis=axis); o.hide_render = True; o.display_type = "WIRE"; return o
def path_pt(pts, s):
    seg_ = [(pts[i + 1] - pts[i]).length for i in range(len(pts) - 1)]; L = sum(seg_); d = clamp01(s) * L
    for i, l_ in enumerate(seg_):
        if d <= l_ or i == len(seg_) - 1: return pts[i].lerp(pts[i + 1], (d / l_) if l_ else 0)
        d -= l_
def path_len(pts): return sum((pts[i + 1] - pts[i]).length for i in range(len(pts) - 1))
def beads(name, pts, n, r, m_, wins, speed, scale=(1, 1, 1), sub=1, jitter=0.0):
    pts = [Vector(p) for p in pts]; L = path_len(pts); t0 = wins[0][0]; out = []
    rj = random.Random(len(name) * 7 + n)
    for k in range(n):
        o = sphere(f"{name}{k}", r, m_, sub=sub); windows(o, wins); no_shadow(o); o.scale = scale
        j = Vector((rj.uniform(-jitter, jitter), rj.uniform(-jitter, jitter), rj.uniform(-jitter, jitter)))
        bake_loc(o, lambda t, k=k, j=j: path_pt(pts, ((t - t0) * speed / L + k / n) % 1.0) + j)
        out.append(o)
    return out
def pipe_curve(name, pts, r, m_, caps=True):
    o = curve_obj(name, [tuple(p) for p in pts], r, m_, res=4)
    try: o.data.use_fill_caps = caps
    except Exception: pass
    return o
def grow_curve(o, keys):
    """keys = [(t, start, end)] for bevel_factor_start/end, linear between keys"""
    def at(t, i):
        if t <= keys[0][0]: return keys[0][i]
        for a, b in zip(keys[:-1], keys[1:]):
            if t <= b[0]: return a[i] + (b[i] - a[i]) * ease((t - a[0]) / max(1e-6, b[0] - a[0]))
        return keys[-1][i]
    bake_scalar(o.data, "bevel_factor_start", [clamp01(at(t, 1)) for t in TS])
    bake_scalar(o.data, "bevel_factor_end", [clamp01(at(t, 2)) for t in TS])
def emitter(name, loc, size, rot=(0, 0, 0)):
    e = grid(name, -size / 2, size / 2, -size / 2, size / 2, 1, 1, M_INVIS); e.location = loc; e.rotation_euler = rot; no_shadow(e)
    return e
def grid(name, x0, x1, y0, y1, nx, ny, m_):
    bm = bmesh.new(); vs = {}
    for i in range(nx + 1):
        for j in range(ny + 1): vs[i, j] = bm.verts.new((x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny, 0.0))
    for i in range(nx):
        for j in range(ny): bm.faces.new([vs[i, j], vs[i + 1, j], vs[i + 1, j + 1], vs[i, j + 1]])
    return mesh_obj(name, bm, m_)
def disc(name, r, m_, loc, seg=48):
    bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=True, segments=seg, radius=r)
    o = mesh_obj(name, bm, m_); o.location = loc; return o
def interp(tab, z):
    tab = sorted(tab, key=lambda p: p[1])
    if z <= tab[0][1]: return tab[0][0]
    for (r0, z0), (r1, z1) in zip(tab[:-1], tab[1:]):
        if z <= z1: return r0 + (r1 - r0) * (z - z0) / max(1e-6, z1 - z0)
    return tab[-1][0]
def pw(keys):
    """piecewise eased function of t from [(t, v)] keys (holds outside)"""
    def f(t):
        if t <= keys[0][0]: return keys[0][1]
        for (a, va), (b, vb) in zip(keys[:-1], keys[1:]):
            if t <= b: return va + (vb - va) * ease((t - a) / max(1e-6, b - a))
        return keys[-1][1]
    return f

# =====================================================================================================
# timing
# =====================================================================================================
B1, B2, B3, B4, B5, B6, B7, B8, B9, B10, B11, B12, B13, B14, B15, B16, BEND = B
OXB = 1000.0                                  # Set B offset in X
T_SECOND = c("second"); T_FROM = c("from")
T_SHUT = w("shut", B5); T_OPEN = w("open", B5)
T_REACH = w("reaches", B6); T_POURS = w("pours", B6); T_NOT = w("not", B6)
T_DRAIN0 = B7 + 0.45; T_AIR = w("air", B7); T_FASTER = w("faster", B7)
T_PLATE = w("round", B8); T_CARRIES = w("carries", B9); T_JOINS = w("joins", B9); T_TRAPB = w("trap", B9)
T_GASKET = w("gasket", B10); T_FAILS = w("fails", B10); T_WATERB = w("water", B10); T_STAIN = w("stain", B10); T_AND10 = w("and", B10)
T_ONLY = w("only", B11); T_NEVER = w("never", B11)
T_DARK = w("dark", B12); T_ALMOST = w("almost", B12); T_SOAP = w("soap", B12); T_TOOTH = w("toothpaste", B12); T_MOLD = w("mold", B12)
T_STARTS = w("starts", B12); T_SO12 = w("so", B12 + 1.0)
T_FULL = w("full", B13); T_SPILL = B14 + 0.25
T_CLOG = w("clogged", B15); T_SAME = w("same", B15)
SEC = [(B2, B3), (B4, B8), (B12, T_STARTS - 0.1), (B15, DUR)]          # Set A section shots (x < 0 half hidden)
NONSEC = [(0, B2), (B3, B4), (B8, B12), (T_STARTS - 0.1, B15)]
XRAY = (T_SECOND, B2)

# =====================================================================================================
# materials
# =====================================================================================================
M_INVIS, _ = mat("Invisible", (0, 0, 0), 1.0, alpha=0.0)
M_PORC, B_PORC = mat("Porcelain", (0.93, 0.93, 0.91), 0.06, emit_rgb=CYAN)
try: B_PORC.inputs["Coat Weight"].default_value = 0.5; B_PORC.inputs["Subsurface Weight"].default_value = 0.05
except Exception: pass
noise_bump(M_PORC, 0.15, 0.02)
insert_mix(M_PORC, (0.62, 0.58, 0.5), [(0, 0.05)])           # a little wear on the glaze (never factory-new)
for t_, a_ in [(0, 1.0), (XRAY[0] - 0.05, 1.0), (XRAY[0] + 0.45, 0.22), (XRAY[1] - 0.02, 0.22), (XRAY[1], 1.0)]:
    B_PORC.inputs["Alpha"].default_value = a_; B_PORC.inputs["Alpha"].keyframe_insert("default_value", frame=F(t_))
M_CUTFACE, _ = mat("PorcelainCut", (0.86, 0.85, 0.82), 0.55)        # unglazed fired clay on the cut
noise_bump(M_CUTFACE, 1.2, 0.15)
M_LINING, B_LINING = mat("ChannelLining", (0.62, 0.6, 0.55), 0.75, emit_rgb=CYAN)
noise_bump(M_LINING, 0.8, 0.25)
MX_MOLD = insert_mix(M_LINING, (0.035, 0.06, 0.03), [(0, 0.0), (B2 - 0.02, 0.0), (B2, 0.75), (B3 - 0.02, 0.75), (B3, 0.0), (B12, 0.15),
                                                     (T_DARK + 0.3, 0.35), (T_MOLD, 0.45), (T_MOLD + 0.8, 0.85), (B13 - 0.02, 0.85), (B13, 0.0)])
gseq(B_LINING, [(0, CYAN, 0.0, 0), (XRAY[0] + 0.3, CYAN, 1.5, 0.4), (B2, CYAN, 0.0, 0), (w("channel", B4), CYAN, 1.2, 0.5), (B5, CYAN, 0.0, 0),
                (B16, CYAN, 0.0, 0), (B16 + 0.4, CYAN, 1.4, 0.5)])
M_CHROME, _ = mat("Chrome", (0.93, 0.93, 0.95), 0.08, metallic=1.0)
M_CHROME_IN, _ = mat("ChromeInside", (0.25, 0.24, 0.22), 0.55, metallic=0.6)
M_COUNTER = pbr("marble_01", 1.6, 0.15, "MarbleTop", bright=1.0)
_bc = bsdf_of(M_COUNTER)
for t_, a_ in [(0, 1.0), (XRAY[0] - 0.05, 1.0), (XRAY[0] + 0.45, 0.12), (XRAY[1] - 0.02, 0.12), (XRAY[1], 1.0)]:
    _bc.inputs["Alpha"].default_value = a_; _bc.inputs["Alpha"].keyframe_insert("default_value", frame=F(t_))
M_CAB = pbr("fine_grained_wood", 1.5, 0.2, "VanityWood", bright=0.9)
M_TILE = pbr("interior_tiles", 1.2, 0.25, "WallTile", bright=1.0)
M_FLOORT = pbr("floor_tiles_06", 1.0, 0.25, "FloorTile", bright=1.0)
M_PLY = pbr("plywood", 1.0, 0.3, "Subfloor", bright=1.0)
M_JOIST = pbr("rough_wood", 1.2, 0.35, "Joist", bright=1.05)
M_DRYWALL = pbr("painted_plaster_wall", 0.8, 0.15, "Drywall", bright=1.05)
M_BACK, _ = mat("Backdrop", (0.012, 0.013, 0.016), 0.9)
def water_mat(name, tint=(0.82, 0.93, 1.0), emis=0.0):
    m_, b_ = mat(name, tint, 0.03, emit_rgb=(0.45, 0.85, 1.0))
    b_.inputs["Transmission Weight"].default_value = 1.0; b_.inputs["IOR"].default_value = 1.33
    b_.inputs["Emission Strength"].default_value = emis
    return m_, b_
M_WATER, B_WATER = water_mat("Water")
M_WATERS, B_WATERS = water_mat("WaterSection", emis=0.12)            # in the cut shots: a faint cyan so it reads against white porcelain
M_STREAM, _ = water_mat("TapStream", tint=(0.9, 0.96, 1.0), emis=0.35)
M_FLOW, _ = mat("FlowBead", (0.4, 0.8, 1.0), 0.1, emit_rgb=(0.35, 0.85, 1.0)); bsdf_of(M_FLOW).inputs["Emission Strength"].default_value = 3.0
M_DROP, _ = water_mat("Droplet", emis=0.3)
M_GLOW, B_GLOW = emat("ChannelGlow", CYAN, 6.0)
M_RING, _ = emat("Ring", CYAN, 6.0)
M_GOLDRING, B_GOLDRING = emat("GoldRing", GOLD, 6.0)
M_REDRING, B_REDRING = emat("RedRing", RED, 6.0)
M_ARROW, _ = emat("AirArrow", CYAN, 5.0)
M_SOAP, _ = mat("SoapScum", (0.86, 0.84, 0.78), 0.55)
M_PASTE, _ = mat("Toothpaste", (0.72, 0.93, 1.0), 0.35, emit_rgb=(0.6, 0.95, 1.0)); bsdf_of(M_PASTE).inputs["Emission Strength"].default_value = 0.15
M_MOLD, _ = mat("Mold", (0.03, 0.07, 0.025), 0.9); noise_bump(M_MOLD, 4.0, 0.6, ((0.02, 0.04, 0.015), (0.07, 0.13, 0.04)))
M_WISP, B_WISP = mat("SmellWisp", (0.45, 0.85, 0.2), 0.5, emit_rgb=(0.45, 0.9, 0.15), alpha=0.16); B_WISP.inputs["Emission Strength"].default_value = 0.9
M_SPORE, _ = mat("Spore", (0.3, 0.55, 0.15), 0.6, emit_rgb=(0.4, 0.8, 0.15)); bsdf_of(M_SPORE).inputs["Emission Strength"].default_value = 1.2
M_CLOG, B_CLOG = mat("Clog", (0.09, 0.07, 0.05), 0.85, emit_rgb=RED); noise_bump(M_CLOG, 3.0, 0.8, ((0.04, 0.03, 0.02), (0.2, 0.15, 0.09)))
M_DIM, B_DIM = mat("Dimmer", (0, 0, 0), 1.0, alpha=0.0)
M_ENAMEL, _ = mat("TubEnamel", (0.94, 0.94, 0.92), 0.08)
try: bsdf_of(M_ENAMEL).inputs["Coat Weight"].default_value = 0.6
except Exception: pass
insert_mix(M_ENAMEL, (0.7, 0.66, 0.58), [(0, 0.04)])
M_PVC, _ = mat("PVC", (0.9, 0.9, 0.87), 0.35); insert_mix(M_PVC, (0.55, 0.5, 0.42), [(0, 0.1)])
M_PVC_IN, _ = mat("PVCInside", (0.55, 0.54, 0.5), 0.6)
M_RUBBER, B_RUBBER = mat("Gasket", (0.025, 0.025, 0.028), 0.7, emit_rgb=RED)
M_PLATE, B_PLATE = mat("PlateChrome", (0.93, 0.93, 0.95), 0.1, metallic=1.0, emit_rgb=GOLD)
M_STAIN, B_STAIN = mat("CeilingStain", (0.36, 0.22, 0.08), 0.9, alpha=0.85)
noise_bump(M_STAIN, 0.25, 0.1, ((0.25, 0.14, 0.05), (0.5, 0.34, 0.15)))
_nt = M_STAIN.node_tree; _nz = _nt.nodes.new("ShaderNodeTexNoise"); _nz.inputs["Scale"].default_value = 0.12; _nz.inputs["Detail"].default_value = 6
_tc2 = _nt.nodes.new("ShaderNodeTexCoord"); _nt.links.new(_tc2.outputs["Object"], _nz.inputs["Vector"])
_gr = _nt.nodes.new("ShaderNodeTexGradient"); _gr.gradient_type = "SPHERICAL"; _mp2 = _nt.nodes.new("ShaderNodeMapping"); _mp2.inputs["Scale"].default_value = (1 / 34, 1 / 34, 1 / 34)
_nt.links.new(_tc2.outputs["Object"], _mp2.inputs["Vector"]); _nt.links.new(_mp2.outputs["Vector"], _gr.inputs["Vector"])
_ad2 = _nt.nodes.new("ShaderNodeMath"); _ad2.operation = "MULTIPLY_ADD"; _ad2.inputs[1].default_value = 0.6
_nt.links.new(_nz.outputs["Fac"], _ad2.inputs[0]); _nt.links.new(_gr.outputs["Fac"], _ad2.inputs[2])
_rp = _nt.nodes.new("ShaderNodeMapRange"); _rp.inputs["From Min"].default_value = 0.52; _rp.inputs["From Max"].default_value = 0.6
_nt.links.new(_ad2.outputs[0], _rp.inputs["Value"]); _nt.links.new(_rp.outputs["Result"], bsdf_of(M_STAIN).inputs["Alpha"])
M_STAINRING, _ = mat("StainRing", (0.22, 0.12, 0.04), 0.9, alpha=0.7)
M_WET, _ = mat("WetPatch", (0.12, 0.08, 0.05), 0.15, alpha=0.6)
M_SHOWER, _ = mat("ShowerHead", (0.9, 0.9, 0.92), 0.12, metallic=1.0)
glow(B_PLATE, [(0, 0.0), (T_PLATE - 0.05, 0.0), (T_PLATE + 0.25, 4.0), (B9 - 0.05, 2.0), (B9, 0.0), (B11, 0.0)])
gseq(B_RUBBER, [(0, RED, 0.0, 0), (T_GASKET, RED, 1.5, 0.3), (T_FAILS, RED, 5.0, 0.2), (T_FAILS + 0.6, RED, 2.0, 0.3), (B11, RED, 2.5, 0), (B12, RED, 0.0, 0)])
glow(B_GLOW, [(0, 6.0)])

# =====================================================================================================
# SET A: bathroom vanity + basin
# =====================================================================================================
box("FloorA", -160, 160, -200, 40, -3, 0, M_FLOORT)
box("WallA", -160, 160, 36, 40, 0, 230, M_TILE)
box("BackdropA", -900, 900, 420, 430, -200, 800, M_BACK)
box("BackdropA2", -700, -690, -800, 420, -200, 800, M_BACK)
# vanity carcass (open front), x -50..50, y -28..36, z 0..83
CAB_L = [box("CabSideL", -50, -48, -28, 36, 0, 83, M_CAB, bevel=0.3)]
box("CabSideR", 48, 50, -28, 36, 0, 83, M_CAB, bevel=0.3)
box("CabBack", -48, 48, 34, 36, 0, 83, M_CAB)
box("CabBottom", -48, 48, -26, 34, 8, 10, M_CAB)
box("CabToeKick", -48, 48, -26, -24, 0, 8, M_CAB)
CAB_L.append(box("CabRailL", -48, 0, -28, -26, 78, 83, M_CAB, bevel=0.2))
box("CabRailR", 0, 48, -28, -26, 78, 83, M_CAB, bevel=0.2)
# marble top with the basin hole (full + half)
CTR_HOLE = cutter_cyl("CounterHoleCut", 24.4, 10, (0, 0, 84.5), seg=64)
COUNTER_F = box("CounterFull", -52, 52, -31, 36, 83, 86, M_COUNTER, bevel=0.3); bool_cut(COUNTER_F, CTR_HOLE)
COUNTER_H = box("CounterHalf", 0, 52, -31, 36, 83, 86, M_COUNTER, bevel=0.3); bool_cut(COUNTER_H, CTR_HOLE)
# basin (round, drop-in rim)
INNER = [(2.3, 70.2), (6, 70.6), (11, 71.8), (15, 73.8), (18.2, 76.8), (20.3, 80.2), (21.3, 83.5), (21.6, 86.2), (22.2, 87.4)]
OUTER = [(24.3, 86.0), (23.9, 83.5), (23.0, 80.0), (20.8, 76.2), (17.5, 72.6), (13, 69.6), (7, 67.8), (2.3, 67.5)]
BOWL_PROF = INNER + [(24.5, 87.8), (27.2, 87.6), (28.5, 87.0), (28.6, 86.2)] + OUTER
HZ = 80.5                                                  # overflow hole centre height
HOLE = Vector((0, interp(INNER, HZ) - 0.2, HZ))
HOLE_CUT = cutter_cyl("OverflowHoleCut", 1.45, 7, (0, 21.8, HZ), axis="Y")
BOWL_F = lathe("BasinFull", BOWL_PROF, M_PORC, seg=72); bool_cut(BOWL_F, HOLE_CUT)
BOWL_H = lathe("BasinHalf", BOWL_PROF, [M_PORC], -math.pi / 2, math.pi / 2, seg=36); bool_cut(BOWL_H, HOLE_CUT)
BOWL_H.data.materials.append(M_CUTFACE)
for p_ in BOWL_H.data.polygons:
    if not p_.use_smooth: p_.material_index = 1                 # the flat cap faces = the cut
# overflow channel: hugs the outside of the bowl wall from the hole down to the drain body slot
def _offset_outer(off):
    pts = []
    for i, (r, z) in enumerate(OUTER):
        a = OUTER[max(0, i - 1)]; b = OUTER[min(len(OUTER) - 1, i + 1)]
        dr, dz = b[0] - a[0], b[1] - a[1]; L = math.hypot(dr, dz)
        pts.append((r + off * (-dz) / L, z + off * dr / L))
    return pts
_off = [p for p in _offset_outer(1.95) if p[1] < HZ - 0.4 and p[0] > 6.0]
CH_RZ = [(20.6, HZ), (23.6, HZ), (25.0, HZ - 0.4)] + _off + [(4.6, 65.3), (2.3, 65.0)]
CH_PTS = chaikin([(0, r, z) for r, z in CH_RZ], 3)
CH_RO, CH_RI = 1.75, 1.15
JACK_F = sweep("ChannelJacketFull", CH_PTS, CH_RO, CH_RI, [M_PORC, M_LINING, M_CUTFACE], half=False, seg=20)
JACK_H = sweep("ChannelJacketHalf", CH_PTS, CH_RO, CH_RI, [M_PORC, M_LINING, M_CUTFACE], half=True, seg=12)
# drain body (chrome) with the overflow slot below the stopper seal, nut, stopper
DRAIN_PROF = [(1.6, 54.0), (2.0, 54.0), (2.0, 69.6), (3.4, 70.1), (3.4, 70.6), (2.6, 70.9), (1.6, 70.9)]
SLOT_Z = 65.0
SLOT_CUT = cutter_box("SlotCut", -1.0, 1.0, 1.0, 2.8, SLOT_Z - 0.9, SLOT_Z + 0.9)
DRAIN_F = lathe("DrainBodyFull", DRAIN_PROF, M_CHROME, seg=40); bool_cut(DRAIN_F, SLOT_CUT)
DRAIN_H = lathe("DrainBodyHalf", DRAIN_PROF, M_CHROME, -math.pi / 2, math.pi / 2, seg=20); bool_cut(DRAIN_H, SLOT_CUT)
NUT_F = lathe("DrainNutFull", [(2.0, 60.5), (3.3, 60.5), (3.3, 62.2), (2.0, 62.2)], M_CHROME, seg=6, smooth=False)
NUT_H = lathe("DrainNutHalf", [(2.0, 60.5), (3.3, 60.5), (3.3, 62.2), (2.0, 62.2)], M_CHROME, -math.pi / 2, math.pi / 2, seg=3, smooth=False)
STOP = empty("Stopper", (0, 0, 70.9))
lathe("StopperCap", [(0.01, 0), (2.55, 0), (2.65, 0.25), (2.3, 0.75), (1.2, 1.0), (0.01, 1.05)], M_CHROME, seg=40).parent = STOP
cyl("StopperStem", 0.45, 7.0, (0, 0, -3.5), M_CHROME, parent=STOP, seg=12)
STOP_OPEN = [(0, B3), (B5, T_SHUT), (T_DRAIN0, B13), (B16, DUR)]
def stop_z(t):
    if B5 <= t < T_SHUT + 0.2: return 70.9 + 1.8 * (1 - ease((t - T_SHUT) / 0.18))
    if T_DRAIN0 - 0.2 <= t < B8: return 70.9 + 1.8 * ease((t - T_DRAIN0 + 0.2) / 0.25)
    return 72.7 if inwin(t, STOP_OPEN) else 70.9
bake_loc(STOP, lambda t: (0, 0, stop_z(t)))
# tailpiece + P-trap + trap arm (chrome), full + half
TRAP_RAW = [(0, 0, 60.4), (0, 0, 40)] + [(0, 5.5 - 5.5 * math.cos(math.radians(a)), 40 - 5.5 * math.sin(math.radians(a))) for a in range(10, 180, 10)] + \
           [(0, 11, 40), (0, 11, 44.5), (0, 12.5, 47.0), (0, 16, 47.5), (0, 36, 47.5)]
TRAP_PTS = chaikin(TRAP_RAW, 2)
TRAP_F = sweep("TrapFull", TRAP_PTS, 1.9, 1.6, [M_CHROME, M_CHROME_IN, M_CHROME], half=False, seg=24)
TRAP_H = sweep("TrapHalf", TRAP_PTS, 1.9, 1.6, [M_CHROME, M_CHROME_IN, M_CHROME_IN], half=True, seg=12)
SLIPS = []
for k, (y_, z_) in enumerate([(0, 59.6), (0, 41.2), (11, 43.6)]):
    SLIPS.append(lathe(f"SlipNut{k}", [(1.9, -0.8), (2.5, -0.8), (2.5, 0.8), (1.9, 0.8)], M_CHROME, seg=6, smooth=False)); SLIPS[-1].location = (0, y_, z_)
esc = cyl("Escutcheon", 4.0, 0.6, (0, 35.6, 47.5), M_CHROME, axis="Y", seg=32)
# trap seal water + clog + backed-up column (section only)
U_PTS = [Vector(p) for p in TRAP_PTS if p[2] < 40.5 and 0.2 < p[1] < 10.8]
TRAPW = sweep("TrapSealWater", U_PTS, 1.55, 0, [M_WATERS, M_WATERS, M_WATERS], half=True, seg=12)
CLOG = sphere("Clog", 1.75, M_CLOG, (0, 5.5, 34.8), sub=3)
_ct = bpy.data.textures.new("ClogLumps", "CLOUDS"); _ct.noise_scale = 0.6
_dm = CLOG.modifiers.new("lumps", "DISPLACE"); _dm.texture = _ct; _dm.strength = 0.6
COLUMN = lathe("BackupColumn", [(0.01, 0), (1.55, 0), (1.55, 1), (0.01, 1)], M_WATERS, -math.pi / 2, math.pi / 2, seg=16)
COLUMN.location = (0, 0, 40.5)
glow(B_CLOG, [(0, 0.0), (T_CLOG - 0.05, 0.0), (T_CLOG + 0.2, 3.0), (T_CLOG + 0.6, 1.0)])
def col_h(t):
    if t < T_CLOG: return 0.01
    return 0.01 + 30.0 * ease((t - T_CLOG - 0.1) / 1.6)
bake_scale(COLUMN, lambda t: (1, 1, max(0.01, col_h(t))))
windows(COLUMN, [(T_CLOG, B16)]); windows(CLOG, [(B15, B16)])
# faucet (chrome, deck mount behind the basin)
FY = 32.0
cyl("FaucetBase", 3.0, 1.2, (0, FY, 86.6), M_CHROME, seg=40)
lathe("FaucetBody", [(0.01, 0), (2.3, 0), (2.1, 10), (1.8, 13), (0.01, 13)], M_CHROME, seg=40).location = (0, FY, 87.2)
SPOUT = chaikin([(0, FY, 97), (0, FY - 1, 99.8), (0, FY - 5, 100.8), (0, 18, 100.2), (0, 14.5, 98.6), (0, 13.5, 97.3)], 3)
sweep("Spout", SPOUT, 1.05, 0.6, [M_CHROME, M_CHROME_IN, M_CHROME], seg=24)
lev = box("FaucetLever", -0.6, 0.6, -1.0, 7.5, -0.5, 0.5, M_CHROME, bevel=0.2); lev.location = (0, FY, 100.4); lev.rotation_euler = (math.radians(12), 0, 0)
SPT = Vector((0, 13.5, 96.9))
# wall bits for realism: mirror edge + shelf
box("ShelfA", -40, 40, 30, 36, 128, 130, M_CAB, bevel=0.3)
box("CeilingA", -300, 300, -400, 60, 240, 244, M_DRYWALL)

# ---- basin water: shape-keyed lathe (exact bowl fit at every level) ----
ZB, NWP = 70.95, 12
def water_prof(L):
    zs = [ZB + (L - ZB) * i / NWP for i in range(NWP + 1)]
    return [(0.01, ZB)] + [(max(0.02, interp(INNER, z) - 0.12), z) for z in zs] + [(0.01, L)]
def water_lathe(name, a0, a1, seg, m_):
    full = abs(a1 - a0) >= 2 * math.pi - 1e-6; nr = seg if full else seg + 1
    def verts(L):
        pr = water_prof(L); out = []
        for i in range(nr):
            a = a0 + (a1 - a0) * i / seg
            out += [(r * math.cos(a), r * math.sin(a), z) for r, z in pr]
        return out
    bm = bmesh.new(); V = [bm.verts.new(v) for v in verts(ZB + 0.3)]; n = NWP + 3
    for i in range(nr if full else nr - 1):
        i2 = (i + 1) % nr
        for j in range(n - 1): bm.faces.new([V[i * n + j], V[i2 * n + j], V[i2 * n + j + 1], V[i * n + j + 1]])
    if not full:
        for ring in (V[:n], V[(nr - 1) * n:][::-1]): bm.faces.new(ring)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = mesh_obj(name, bm, m_)
    for p_ in o.data.polygons: p_.use_smooth = True
    o.shape_key_add(name="Basis")
    LV = [ZB + 0.3, 72, 74, 76, 78, 79.5, 81, 83, 85, 86.5, 87.6, 88.25]
    for L in LV:
        kb = o.shape_key_add(name=f"L{L}"); kb.value = 0.0
        for k, v in enumerate(verts(L)): kb.data[k].co = v
    return o, LV
def bake_level(o, LV, fn):
    vals = {i: [] for i in range(len(LV))}
    for t in TS:
        L = max(LV[0], min(LV[-1], fn(t) or LV[0])); k = max(i for i, lv in enumerate(LV) if lv <= L + 1e-9)
        f_ = 0.0 if k == len(LV) - 1 else (L - LV[k]) / (LV[k + 1] - LV[k])
        for i in range(len(LV)): vals[i].append((1 - f_) if i == k else f_ if i == k + 1 else 0.0)
    for i in range(len(LV)): bake_scalar(o.data.shape_keys, f'key_blocks["{o.data.shape_keys.key_blocks[i + 1].name}"].value', vals[i])
def levelA(t):
    if B3 + 0.1 <= t < B4: return 72.0 + (HZ - 0.9 - 72.0) * ease((t - B3 - 0.1) / (T_FROM - B3 - 0.4))
    if B6 <= t < B7: return 71.6 + (HZ - 0.7 - 71.6) * ease((t - B6) / (T_REACH + 0.35 - B6)) + 0.25 * ease((t - T_REACH - 0.35) / 0.6)
    if B7 <= t < B8: return ZB + 0.3 + (HZ - 0.45 - ZB - 0.3) * (1 - ease((t - T_DRAIN0) / (T_FASTER + 0.2 - T_DRAIN0)))
    if B13 <= t < B14: return 77.5 + (87.6 - 77.5) * clamp01((t - B13) / (B14 - B13 - 0.1))
    if B14 <= t < B15: return 87.6 + 0.65 * ease((t - B14) / 0.3)
    if B15 <= t < B16: return 86.2
    return None
WAT_WINS = [(B3 + 0.1, B4), (B6, T_FASTER + 0.25), (B13, B16)]
WAT_F, LV = water_lathe("BasinWaterFull", 0, 2 * math.pi, 64, M_WATER)
WAT_H, _ = water_lathe("BasinWaterHalf", -math.pi / 2, math.pi / 2, 32, M_WATERS)
for o_ in (WAT_F, WAT_H): bake_level(o_, LV, levelA)

# ---- the tap stream + spray ----
def land_z(t):
    L = levelA(t); bot = interp(INNER, 13.6) if False else 72.6
    return max(bot, L or 0)
TAP_ON = [(B3, B4), (B6, B7 + 0.15), (B13, B15)]
STREAM = cyl("TapStream", 1.0, 1.0, (0, 0, -0.5), M_STREAM, seg=20); STREAM.location = SPT
def stream_s(t):
    rr = 1.25 if t >= B13 else 0.62
    ln = SPT.z - land_z(t) + 0.3
    wob = 1 + 0.06 * math.sin(t * 37)
    return (rr * wob, rr * wob, max(0.01, ln))
bake_scale(STREAM, stream_s); windows(STREAM, TAP_ON)

# ---- the channel: cyan glow line, flowing water, backup fill, beads, air arrows ----
GLOWL = pipe_curve("ChannelGlowLine", [p + Vector((0.25, 0, 0)) for p in CH_PTS], 0.42, M_GLOW)
no_shadow(GLOWL)
grow_curve(GLOWL, [(0, 0, 0), (XRAY[0] + 0.15, 0, 0), (XRAY[0] + 1.6, 0, 1), (B2, 0, 1), (B2 + 0.01, 0, 0), (w("channel", B4) - 0.1, 0, 0),
                   (w("basin", B4), 0, 1), (B5, 0, 1), (B16, 0, 1)])
windows(GLOWL, [(XRAY[0] + 0.1, B2), (w("channel", B4) - 0.1, B5), (B16, DUR)])
CHW = pipe_curve("ChannelWater", [p + Vector((0.3, 0, -0.35)) for p in CH_PTS], 0.72, M_WATERS)
grow_curve(CHW, [(0, 0, 0), (T_POURS - 0.3, 0, 0), (T_POURS + 0.9, 0, 1), (B7 + 0.6, 0, 1), (B7 + 1.6, 1, 1)])
windows(CHW, [(T_POURS - 0.3, B7 + 1.6)])
CHB = pipe_curve("ChannelBackup", [p + Vector((0.3, 0, 0)) for p in CH_PTS[::-1]], 1.0, M_WATERS)
grow_curve(CHB, [(0, 0, 0), (T_CLOG + 0.4, 0, 0), (T_SAME, 0, 0.75), (B16 - 0.1, 0, 1)])
windows(CHB, [(T_CLOG + 0.3, B16)])
CH_FLOW = [p + Vector((0.4, 0, -0.2)) for p in CH_PTS]
beads("ChFlow", CH_FLOW, 12, 0.45, M_FLOW, [(T_POURS - 0.1, B7 + 1.0)], 34.0, jitter=0.15)
TAIL_FLOW = [Vector((0.5, 0, 69.5))] + [p + Vector((0.5, 0, 0)) for p in TRAP_PTS]
beads("TailFlow", TAIL_FLOW, 14, 0.55, M_FLOW, [(T_DRAIN0 + 0.1, B8)], 60.0, jitter=0.3)
beads("TailFlow2", TAIL_FLOW[:1] + [Vector((0.5, 0, 64.0))] + TAIL_FLOW[1:], 8, 0.45, M_FLOW, [(T_POURS + 0.4, B7)], 40.0, jitter=0.3)
# air arrows: cyan cones travelling in through the hole and down the channel while the sink drains
AIR_PTS = [HOLE + Vector((0, -8, 2.5)), HOLE + Vector((0, -2, 0))] + [p + Vector((0.4, 0, 0)) for p in CH_PTS[1:]]
for k in range(6):
    ar = cyl(f"AirArrow{k}", 0.75, 1.8, (0, 0, 0), M_ARROW, seg=12, r2=0.02); no_shadow(ar)
    windows(ar, [(T_AIR - 0.15, B8)])
    L_ = path_len(AIR_PTS)
    def _air(t, k=k):
        s = ((t - T_AIR) * 26.0 / L_ + k / 6) % 1.0
        return path_pt(AIR_PTS, s)
    bake_loc(ar, _air)
    def _rot(t, k=k):
        s = ((t - T_AIR) * 26.0 / L_ + k / 6) % 1.0
        d = (path_pt(AIR_PTS, min(1, s + 0.02)) - path_pt(AIR_PTS, max(0, s - 0.02)))
        return d.to_track_quat("Z", "X").to_euler() if d.length > 1e-6 else Vector((0, 0, 0))
    rv = [_rot(t) for t in TS]
    for ax in range(3): bake(ar, "rotation_euler", ax, [v[ax] for v in rv])
# rings: around the hole (open loop + rising water), cyan port ring (stays open), timer ring (only buys time)
ring_burst("RHole", HOLE + Vector((0, -0.3, 0)), [w("thing", B3), T_REACH + 0.3], R0=1.6, R1=9.0, dur=0.6, m_=M_RING, axis="Y")
ring_burst("RHook", HOLE + Vector((0, -0.3, 0)), [c("hole") + 0.05], R0=1.6, R1=7.0, dur=0.55, m_=M_RING, axis="Y")
PORT = torus("PortRing", 1.0, 0.12, M_RING, segU=32, segV=6); PORT.location = (0, 2.3, SLOT_Z); PORT.rotation_euler = (math.radians(90), 0, 0)
PORT.scale = (1.3, 1.3, 1); no_shadow(PORT); windows(PORT, [(T_OPEN - 0.1, B6)])
ring_burst("RPort", (0, 2.4, SLOT_Z), [T_OPEN], R0=1.2, R1=6.0, dur=0.5, m_=M_RING, axis="Y")
bpy.ops.curve.primitive_bezier_circle_add(radius=4.6); TIMER = bpy.context.active_object; TIMER.name = "TimerRing"
for c_ in TIMER.users_collection: c_.objects.unlink(TIMER)
CL.objects.link(TIMER); TIMER.data.bevel_depth = 0.32; TIMER.data.materials.append(M_GOLDRING)
TIMER.location = HOLE + Vector((0, -0.6, 0)); TIMER.rotation_euler = (math.radians(90), 0, 0); no_shadow(TIMER)
grow_curve(TIMER, [(0, 0, 1), (B14 + 0.1, 0, 1), (B15 - 0.15, 0, 0.0)])
windows(TIMER, [(B14 - 0.02, B15)])
gseq(B_GOLDRING, [(0, GOLD, 6.0, 0), (B14 + 1.0, RED, 7.0, 0.6)])
# smell wisps + spores out of the hole
rw = random.Random(21)
for k in range(14):
    ph = rw.uniform(0, 1); per = rw.uniform(1.4, 2.2); dx = rw.uniform(-3, 3)
    o = sphere(f"Wisp{k}", 0.5, M_WISP, sub=2); no_shadow(o); o.scale = (0.6, 2.2, 0.6)
    windows(o, [(B2 + 0.5, B3), (T_STARTS - 0.15, B13)])
    bake_loc(o, lambda t, ph=ph, per=per, dx=dx: (lambda u: HOLE + Vector((dx * u + 1.2 * math.sin(3 * t + ph * 6) * u, -2 - 16 * u, 1.5 + 14 * u * u)))(((t / per) + ph) % 1.0))

# ---- gunk build-up inside the channel (Geometry Nodes scatter; density keyed so it grows on its word) ----
def blob(name, m_, r, sq):
    o = sphere(name, r, m_, (0, 0, -900), sub=2)
    o.data.transform(Matrix.Diagonal((1.0, sq[0], sq[1], 1.0))); return o
LIN_PTS = [p for p in CH_PTS[:-2]]
GUNK = []
for k, (nm, m_, r, sq, dens, t_on, seed) in enumerate([("Soap", M_SOAP, 0.32, (0.8, 0.45), 1.2, T_SOAP, 31), ("Paste", M_PASTE, 0.26, (0.7, 0.5), 1.0, T_TOOTH, 32),
                                                        ("Mold", M_MOLD, 0.3, (0.9, 0.35), 1.6, T_MOLD, 33)]):
    src = blob(f"{nm}Src", m_, r, sq)
    bed_ = sweep(f"{nm}Bed", LIN_PTS, CH_RI - 0.04, 0, [M_INVIS, M_INVIS, M_INVIS], half=True, seg=10, caps=False)
    for p_ in bed_.data.polygons: p_.flip()
    mod = fx.scatter(bed_, src, density=dens, scale_min=0.5, scale_max=1.5, seed=seed)
    if mod:
        dn = next(n for n in mod.node_group.nodes if n.type == "DISTRIBUTE_POINTS_ON_FACES")
        for t_, v in [(0, 0.0), (B2 - 0.02, 0.0), (B2, dens * 0.6), (B3 - 0.02, dens * 0.6), (B3, 0.0), (B12 - 0.02, 0.0), (B12, dens * 0.12),
                      (t_on - 0.05, dens * 0.2), (t_on + 0.8, dens), (B13 - 0.02, dens), (B13, 0.0)]:
            dn.inputs["Density"].default_value = v; dn.inputs["Density"].keyframe_insert("default_value", frame=F(t_))
    windows(bed_, [(B2, B3), (B12, B13)]); GUNK.append(bed_)

# ---- spill over the rim (beat 14): puddle + falling sheet (fallback / under the sim) + splash ----
LIP = chaikin([(0, -21.5, 88.0), (0, -26.5, 88.25), (0, -28.8, 87.4), (0, -30.0, 86.3), (0, -31.4, 85.6), (0, -31.6, 80), (0, -31.8, 40), (0, -32.2, 0.3)], 2)
SPILL = pipe_curve("SpillSheet", LIP, 0.5, M_STREAM)
SPILL.scale = (16.0, 1.0, 1.0)
grow_curve(SPILL, [(0, 0, 0), (T_SPILL, 0, 0), (T_SPILL + 0.7, 0, 1)])
PUDDLE = disc("FloorPuddle", 14.0, M_WATER, (0, -42, 0.15)); PUDDLE.scale = (1.4, 1.0, 1.0)
bake_scale(PUDDLE, lambda t: (lambda s: (1.4 * s, s, 1))(max(0.01, ease((t - T_SPILL - 0.6) / 1.2))))
windows(PUDDLE, [(T_SPILL + 0.55, B15)])

# =====================================================================================================
# SET B: bathtub, pipes behind the tub end, floor framing, the ceiling below
# =====================================================================================================
TUB = {}
def build_tub(cx, s, tag):
    X = lambda x: cx + s * x
    d = {}
    outer = box(f"{tag}TubOuter", X(-75), X(75), -37, 37, 8, 56, M_ENAMEL)
    inner = cutter_box(f"{tag}TubCavity", X(-69), X(69), -31, 31, 12, 70)
    bool_cut(outer, inner)
    bv = outer.modifiers.new("bevel", "BEVEL"); bv.width = 1.6; bv.segments = 3; bv.limit_method = "ANGLE"
    d["shell"] = outer
    d["apron"] = box(f"{tag}Apron", X(-75), X(75), -37, -35, 0, 8, M_ENAMEL, bevel=0.4)
    # overflow plate (inner end wall) + drain flange
    pl = cyl(f"{tag}OverflowPlate", 4.0, 0.7, (X(-68.7), 0, 44), M_PLATE, axis="X", seg=48)
    cyl(f"{tag}PlateScrew", 0.45, 0.4, (X(-68.3), 0, 44), M_CHROME, axis="X", seg=12)
    d["plate"] = pl
    df = torus(f"{tag}DrainFlange", 2.6, 0.45, M_CHROME); df.location = (X(-58), 0, 12.2)
    cyl(f"{tag}DrainGrate", 2.3, 0.2, (X(-58), 0, 12.1), M_CHROME_IN, seg=32)
    # gasket behind the plate (outside the tub end wall)
    gk = torus(f"{tag}Gasket", 3.0, 0.65, M_RUBBER, segU=40, segV=10); gk.location = (X(-75.7), 0, 44); gk.rotation_euler = (0, math.radians(90), 0)
    d["gasket"] = gk
    # pipes in the XZ plane (half-cut, open towards -y)
    OVF = chaikin([(X(-69.5), 0, 44), (X(-80), 0, 44), (X(-80), 0, 5.5)], 2)
    SHOE = chaikin([(X(-58), 0, 11.5), (X(-58), 0, 5.0), (X(-80), 0, 5.0)], 2)
    TAILB = [(X(-80), 0, 5.0), (X(-80), 0, -12)] + [(X(-80) + s * (6 - 6 * math.cos(math.radians(a))), 0, -12 - 6 * math.sin(math.radians(a))) for a in range(15, 180, 15)] + \
            [(X(-68), 0, -12), (X(-68), 0, -9)]
    TAILB = chaikin(TAILB, 2)
    d["ovf_pts"], d["shoe_pts"], d["tail_pts"] = OVF, SHOE, TAILB
    for nm, pts, ro, ri in (("OverflowPipe", OVF, 2.0, 1.65), ("Shoe", SHOE, 2.2, 1.85), ("TailTrap", TAILB, 2.4, 2.05)):
        d[nm] = sweep(f"{tag}{nm}", pts, ro, ri, [M_PVC, M_PVC_IN, M_PVC_IN], S=(0, 1, 0), half=True, seg=12)
    sweep(f"{tag}TrapArm", [Vector((X(-68), 0, -9)), Vector((X(-68), 2, -7)), Vector((X(-68), 8, -6.5)), Vector((X(-68), 90, -6.5))], 2.4, 2.05,
          [M_PVC, M_PVC_IN, M_PVC], S=(1, 0, 0), half=False, seg=16)
    tee = sphere(f"{tag}Tee", 3.0, M_PVC, (X(-80), 1.2, 5.0), sub=2); tee.scale = (1, 0.6, 1)
    for k, (x_, z_) in enumerate([(-80, 30), (-80, -4)]):
        cl = lathe(f"{tag}Coupling{k}", [(2.0, -1.2), (2.7, -1.2), (2.7, 1.2), (2.0, 1.2)], M_PVC, 0, math.pi, seg=16); cl.location = (X(x_), 0, z_)
    # spout + end wall stub above the rim (tiles), shower head on tub 2
    box(f"{tag}EndWall", X(-84), X(-75.5), -40, 44, 57, 215, M_TILE)
    sweep(f"{tag}TubSpout", chaikin([(X(-75.6), 0, 74), (X(-66), 0, 74), (X(-63), 0, 71.5)], 2), 1.6, 1.1, [M_CHROME, M_CHROME_IN, M_CHROME], S=(0, 1, 0), seg=20)
    cyl(f"{tag}Valve", 3.2, 1.2, (X(-75.0), 0, 100), M_CHROME, axis="X", seg=32)
    lev_ = box(f"{tag}ValveLever", -0.6, 0.6, -0.6, 0.6, 0, 7, M_CHROME); lev_.location = (X(-73.8), 0, 100); lev_.rotation_euler = (math.radians(-35), 0, 0)
    if tag == "T2":
        sweep(f"{tag}ShowerArm", chaikin([(X(-75.6), 0, 188), (X(-68), 0, 190), (X(-63), 0, 186)], 2), 1.0, 0.6, [M_CHROME, M_CHROME_IN, M_CHROME], S=(0, 1, 0), seg=16)
        hd = cyl(f"{tag}ShowerHead", 5.5, 2.0, (X(-61), 0, 184), M_SHOWER, seg=40, r2=3.0); d["head"] = hd
    # tub water (box inside the cavity, scaled in z from the tub floor)
    wb = box(f"{tag}TubWater", X(-68.8), X(68.8), -30.8, 30.8, 0, 1, M_WATER); wb.location = (0, 0, 12.0)
    d["water"] = wb
    return d
T1 = build_tub(OXB, 1, "T1")
T2 = build_tub(OXB + 170, -1, "T2")
def tub1_level(t):
    if B8 <= t < B9: return 26 + 15.0 * ease((t - B8) / (B9 - B8))
    if B9 <= t < B12: return 44.3
    return 0.0
bake_scale(T1["water"], lambda t: (1, 1, max(0.01, tub1_level(t) - 12)))
windows(T1["water"], [(B8, B12)])
bake_scale(T2["water"], lambda t: (1, 1, 0.7)); windows(T2["water"], [(B11, B12)])
T2_OBJS = [o for o in CL.objects if o.name.startswith("T2")]
for o_ in T2_OBJS:
    if not o_.name.endswith("Cavity"): windows(o_, [(B11, B12)])
# floor (tile + plywood) with openings at the tailpieces, joists along Y, drywall ceiling below, a back wall, the room below
FX0, FX1 = OXB - 150, OXB + 300
for nm, z0, z1, m_ in (("FloorTileB", -1, 0, M_FLOORT), ("SubfloorB", -3, -1, M_PLY)):
    fl = box(nm, FX0, FX1, -45, 100, z0, z1, m_)
    for k, xo in enumerate((OXB - 80, OXB + 250)):
        bool_cut(fl, cutter_box(f"{nm}Hole{k}", xo - 6, xo + 6, -6, 6, z0 - 1, z1 + 1), solver="FLOAT")
JOISTS = []
for xj in [OXB - 122 + 36 * k for k in range(12)]:
    JOISTS.append(box(f"JoistB{int(xj)}", xj - 2, xj + 2, -45, 100, -27, -3, M_JOIST, bevel=0.3))
box("BlockingB", FX0, FX1, 96, 100, -27, -3, M_JOIST)
box("DrywallB", FX0, FX1, -45, 100, -28.5, -27, M_DRYWALL)
box("DrywallBelowFront", FX0 - 300, FX1 + 300, -500, -45, -28.5, -27, M_DRYWALL)
box("BathWallB", FX0, FX1, 40, 44, 0, 215, M_TILE)
box("BelowWallB", FX0, FX1, 100, 104, -280, -28.5, M_DRYWALL)
box("BelowFloorB", FX0 - 200, FX1 + 200, -400, 104, -284, -280, M_FLOORT)
box("BackdropB", OXB - 900, OXB + 1100, 700, 710, -500, 900, M_BACK)
box("CeilingLampB", OXB + 40, OXB + 60, 30, 50, -30, -28.5, M_CHROME)
# ceiling stain (underside) + wet patch on the drywall top + wet streak on the joist face + drips
SX, SY = OXB - 60.0, -2.0
STAIN = disc("CeilingStain", 34.0, M_STAIN, (SX, SY, -28.56)); STAIN.scale = (1.15, 1.0, 1.0); STAIN.rotation_euler = (math.radians(180), 0, 0)
STAINR = disc("CeilingStainRing", 12.0, M_STAINRING, (SX + 3, SY - 2, -28.58)); STAINR.rotation_euler = (math.radians(180), 0, 0)
def stain_s(t):
    if t < T_STAIN - 0.3: return 0.01
    return 0.12 + 0.88 * ease((t - T_STAIN + 0.3) / 1.8)
bake_scale(STAIN, lambda t: (1.15 * stain_s(t), stain_s(t), 1)); bake_scale(STAINR, lambda t: (1.2 * stain_s(t), 1.05 * stain_s(t), 1))
windows(STAIN, [(T_STAIN - 0.3, DUR)]); STAINR.hide_render = True; STAINR.hide_viewport = True
WETP = disc("WetPatch", 9.0, M_WET, (OXB - 56, -3.0, -26.95))
bake_scale(WETP, lambda t: (lambda s: (s, s, 1))(max(0.01, ease((t - T_WATERB - 0.6) / 2.0))))
windows(WETP, [(T_WATERB, DUR)])
STREAK = box("JoistStreak", -0.12, 0.0, -2.5, 2.5, -24.0, 0, M_WET); STREAK.location = (OXB - 52.05, -3.0, -3.0)
bake_scale(STREAK, lambda t: (1, 1, max(0.01, ease((t - T_WATERB - 0.4) / 1.2))))
windows(STREAK, [(T_WATERB, DUR)])
DRIP_PTS = [Vector(p) for p in [(OXB - 76.0, -4.5, 40.5), (OXB - 76.0, -4.5, 0.4), (OXB - 76.0, -4.5, -3.4), (OXB - 52.4, -3.5, -3.8), (OXB - 52.4, -3.5, -26.5)]]
beads("Drip", DRIP_PTS, 10, 0.6, M_DROP, [(T_WATERB - 0.25, B12)], 55.0, scale=(1, 1, 1.4))
# overflow flow (tub 1, beat 9): water into the plate, down the overflow pipe, joins the shoe at the tee, through the trap
OVF_FLOW = [Vector(p) + Vector((0, 0.9, 0)) for p in T1["ovf_pts"] + T1["tail_pts"]]
SHOE_FLOW = [Vector(p) + Vector((0, 0.9, 0)) for p in T1["shoe_pts"] + T1["tail_pts"]]
beads("OvfFlow", OVF_FLOW, 16, 0.75, M_FLOW, [(T_CARRIES - 0.3, B10)], 70.0, jitter=0.3)
beads("ShoeFlow", SHOE_FLOW, 10, 0.75, M_FLOW, [(T_JOINS - 0.4, B10)], 70.0, jitter=0.3)
ring_burst("RTee", (OXB - 80, -3.0, 5.0), [T_JOINS], R0=2, R1=10, dur=0.5, m_=M_RING, axis="Y")
ring_burst("RPlate", (OXB - 68.2, 0, 44), [T_PLATE], R0=3, R1=16, dur=0.6, m_=M_GOLDRING, axis="X")
# gasket fragments (rigid body): the intact gasket hides on "fails", the pieces drop
FRAGS = []
for k in range(7):
    a0, a1 = 2 * math.pi * k / 7 + 0.05, 2 * math.pi * (k + 1) / 7 - 0.05
    bm = bmesh.new(); rings = []
    for i in range(7):
        a = a0 + (a1 - a0) * i / 6
        rings.append([bm.verts.new((0.0 + 0.65 * math.sin(2 * math.pi * j / 8), (3.0 + 0.65 * math.cos(2 * math.pi * j / 8)) * math.cos(a),
                                    (3.0 + 0.65 * math.cos(2 * math.pi * j / 8)) * math.sin(a))) for j in range(8)])
    for i in range(6):
        for j in range(8): bm.faces.new([rings[i][j], rings[i + 1][j], rings[i + 1][(j + 1) % 8], rings[i][(j + 1) % 8]])
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    fo = mesh_obj(f"GasketFrag{k}", bm, M_RUBBER)
    vs = [v.co for v in fo.data.vertices]; cc = sum(vs, Vector()) / len(vs)
    fo.data.transform(Matrix.Translation(-cc)); fo.location = cc + Vector((OXB - 75.7, 0, 44))
    windows(fo, [(T_FAILS + 0.1, DUR)]); FRAGS.append(fo)
windows(T1["gasket"], [(0, T_FAILS + 0.1)])

# =====================================================================================================
# section visibility
# =====================================================================================================
for full, half in ((COUNTER_F, COUNTER_H), (BOWL_F, BOWL_H), (JACK_F, JACK_H), (DRAIN_F, DRAIN_H), (NUT_F, NUT_H), (TRAP_F, TRAP_H), (WAT_F, WAT_H)):
    windows(full, NONSEC); windows(half, SEC)
for o_ in CAB_L: windows(o_, NONSEC)
windows(TRAPW, SEC)
for o_ in (WAT_F, WAT_H):
    pass
# the basin water only exists while there is water
def _and(a, b):
    out = []
    for x0, x1 in a:
        for y0, y1 in b:
            lo, hi = max(x0, y0), min(x1, y1)
            if hi > lo: out.append((lo, hi))
    return out
windows(WAT_F, _and(NONSEC, WAT_WINS)); windows(WAT_H, _and(SEC, WAT_WINS))

# =====================================================================================================
# world + lights + fx
# =====================================================================================================
fx.hdri("interior", strength=0.35, show_background=False)
_, KEYA = area("KeyA", (-90, -130, 190), 120, 1.1e5, (1.0, 0.95, 0.88), (0, 10, 80))
area("FillA", (120, -90, 130), 120, 3.5e4, (0.85, 0.9, 1.0), (0, 10, 70))
area("RimA", (20, 30, 200), 100, 2.5e4, (1.0, 0.95, 0.9), (0, 0, 80))
area("UnderA", (-40, -80, 35), 70, 1.6e4, (1.0, 0.95, 0.9), (0, 10, 50))
_, SECA = area("SectionKeyA", (-150, -20, 110), 120, 0.0, (1.0, 0.96, 0.9), (0, 10, 65))
lkeys(SECA, [(0, 0.0)] + sum([[(a - 0.01, 0.0), (a, 5.0e4), (b - 0.01, 5.0e4), (b, 0.0)] for a, b in SEC], []))
box("CeilingB", OXB - 400, OXB + 600, -500, 60, 260, 264, M_DRYWALL)
_, KEYB = area("KeyB", (OXB - 120, -240, 248), 200, 2.6e5, (1.0, 0.95, 0.88), (OXB - 30, 0, 30))
area("FillB", (OXB + 250, -200, 160), 200, 9.0e4, (0.85, 0.9, 1.0), (OXB + 60, 0, 30))
area("LowB", (OXB - 100, -150, -15), 100, 1.4e5, (1.0, 0.95, 0.9), (OXB - 74, 0, -12))
area("TubTopB", (OXB, 0, 245), 160, 7.0e4, (1.0, 0.96, 0.9), (OXB, 0, 0))
area("TubTop2B", (OXB + 170, 0, 245), 160, 5.0e4, (1.0, 0.96, 0.9), (OXB + 170, 0, 0))
area("BelowB", (OXB - 60, -120, -200), 200, 6.0e4, (1.0, 0.93, 0.85), (OXB - 72, 0, -28))
_, CHL = point("ChannelLight", (-6, 20, 76), 0.0, (0.6, 0.95, 1.0), radius=2.0)
lkeys(CHL, [(0, 0.0), (B2 - 0.01, 0.0), (B2, 300.0), (B3 - 0.01, 300.0), (B3, 0.0), (B12 - 0.01, 0.0), (B12, 220.0), (T_STARTS - 0.11, 220.0), (T_STARTS - 0.1, 0.0)])
fx.glare(threshold=1.0, strength=0.45, size=7)

SPRAY_DOT = sphere("SprayDot", 1.0, M_DROP, (0, 0, -1500), sub=2)
STREAK_DOT = sphere("StreakDot", 1.0, M_DROP, (0, 0, -1500), sub=2); STREAK_DOT.data.transform(Matrix.Diagonal((0.5, 0.5, 4.0, 1.0)))
SPORE_DOT = sphere("SporeDot", 1.0, M_SPORE, (0, 0, -1500), sub=1)
def tune(mod, size=None, vel=None, grav=None, life=None, rnd=None, brown=None, inst=None, count=None):
    if not mod: return
    ps = mod.particle_system.settings
    if size is not None: ps.particle_size = size
    if vel is not None: ps.normal_factor = vel
    if grav is not None: ps.effector_weights.gravity = grav
    if life is not None: ps.lifetime = life
    if rnd is not None: ps.factor_random = rnd
    if brown is not None: ps.brownian_factor = brown
    if count is not None: ps.count = count
    if inst is not None: ps.instance_object = inst
    mod.particle_system.seed = random.randint(0, 999)
# particles 1: tap splash where the stream lands (emitter follows the water surface)
E1 = emitter("SplashEm", (0, 13.5, 75), 2.5)
bake_loc(E1, lambda t: (0, 13.5, land_z(t) + 0.2))
for k, (a, b) in enumerate(TAP_ON):
    e = E1 if k == 0 else emitter(f"SplashEm{k}", (0, 13.5, 75), 2.5)
    if k: bake_loc(e, lambda t: (0, 13.5, land_z(t) + 0.2))
    tune(fx.particles(e, "dust", F(a + 0.05), F(b - 0.1), count=260 if k < 2 else 520), size=0.28 if k < 2 else 0.36, vel=55 if k < 2 else 85,
         grav=1.0, life=12, rnd=0.9, inst=SPRAY_DOT)
    e.show_instancer_for_render = False
# particles 2: mold spores drifting out of the hole
E2 = emitter("SporeEm", tuple(HOLE + Vector((0, -0.6, 0))), 2.0, rot=(math.radians(90), 0, 0))
tune(fx.particles(E2, "dust", F(B2 + 0.3), F(B3 - 0.3), count=120), size=0.14, vel=-9, grav=0.0, life=50, rnd=0.6, brown=3.0, inst=SPORE_DOT)
E2.show_instancer_for_render = False
E2b = emitter("SporeEm2", tuple(HOLE + Vector((0, -0.6, 0))), 2.0, rot=(math.radians(90), 0, 0))
tune(fx.particles(E2b, "dust", F(T_MOLD), F(B13 - 0.2), count=200), size=0.14, vel=-9, grav=0.0, life=50, rnd=0.6, brown=3.0, inst=SPORE_DOT)
E2b.show_instancer_for_render = False
# particles 3: splash where the spill hits the floor
E3 = emitter("SpillSplashEm", (0, -33.5, 0.4), 6.0)
tune(fx.particles(E3, "dust", F(T_SPILL + 0.5), F(B15 - 0.05), count=260), size=0.45, vel=90, grav=1.0, life=14, rnd=0.9, inst=SPRAY_DOT)
E3.show_instancer_for_render = False
# particles 4: tub 2 shower spray
E4 = emitter("ShowerEm", (OXB + 170 + 61, 0, 182.6), 7.0, rot=(math.radians(180), 0, 0))
tune(fx.particles(E4, "rain", F(B11), F(B12), count=3500), size=1.0, vel=60, grav=1.0, life=15, rnd=0.1, inst=STREAK_DOT)
E4.show_instancer_for_render = False
# rigid: gasket fragments drop to the floor (held kinematic until "fails")
GFLOOR = box("FragFloor", OXB - 100, OXB - 55, -30, 30, -2, 0.0, M_INVIS); GFLOOR.hide_render = True
for o_ in FRAGS + [GFLOOR]: o_.hide_viewport = False
fx.rigid(FRAGS, passive=[GFLOOR], mass=0.01, friction=0.8, bounce=0.2)
def hold_until(o, t_):
    if not o.rigid_body: return
    o.rigid_body.kinematic = True; o.keyframe_insert("rigid_body.kinematic", frame=1); o.keyframe_insert("rigid_body.kinematic", frame=F(t_))
    o.rigid_body.kinematic = False; o.keyframe_insert("rigid_body.kinematic", frame=F(t_) + 1)
rf2 = random.Random(12)
for fo in FRAGS: hold_until(fo, T_FAILS + 0.12 + rf2.uniform(0.0, 0.4))

# =====================================================================================================
# camera (shots: (t, loc, target, lens[, "cut"]))
# =====================================================================================================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
TGT = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(TGT)
tc_ = cam.constraints.new("TRACK_TO"); tc_.target = TGT; tc_.track_axis = "TRACK_NEGATIVE_Z"; tc_.up_axis = "UP_Y"
cam_d.clip_start = 0.3; cam_d.clip_end = 20000
O = lambda x, y, z: (OXB + x, y, z)
SHOTS = [
    (0.0, (0, -78, 124), (0, 12, 79), 30),                                              # hook: push-in on the little hole
    (B2 - 0.02, (-34, -30, 106), (0, 16, 76), 34),
    (B2, (-24, 6, 82), (0, 23, 77), 32, "cut"),                                         # inside the channel: gunk, wisps out of the hole
    (B3 - 0.02, (-20, 9, 83), (0, 22, 78), 36),
    (B3, (-40, -105, 146), (0, 6, 80), 26, "cut"),                                      # wide: faucet on full, water rising
    (B4 - 0.02, (-32, -90, 138), (0, 8, 80), 28),
    (B4, (-115, -12, 92), (0, 10, 72), 30, "cut"),                                      # section: the hollow channel
    (B5 - 0.02, (-98, -6, 88), (0, 11, 72), 32),
    (B5, (-40, -10, 72), (0, 2, 66.5), 38, "cut"),                                      # macro: drain body, port below the stopper
    (B6 - 0.02, (-34, -8, 71), (0, 2, 67), 42),
    (B6, (-82, -40, 100), (0, 8, 78), 32, "cut"),                                       # section medium: water reaches the hole
    (B7 - 0.02, (-72, -32, 96), (0, 10, 77), 34),
    (B7, (-78, -22, 88), (0, 9, 71), 30, "cut"),                                        # drains: air in through the hole
    (B8 - 0.02, (-86, -26, 86), (0, 8, 70), 30),
    (B8, O(10, -190, 235), O(-45, 0, 32), 26, "cut"),                                   # Set B wide: the tub, gold plate
    (B9 - 0.02, O(-10, -170, 215), O(-52, 0, 34), 28),
    (B9, O(-118, -200, 22), O(-74, 0, 4), 28, "cut"),                                   # behind the tub end: overflow pipe -> tee -> trap
    (B10 - 0.02, O(-112, -182, 18), O(-74, 0, 2), 30),
    (B10, O(-108, -40, 58), O(-76, 0, 44), 40, "cut"),                                  # macro: the gasket fails
    (T_WATERB - 0.08, O(-102, -36, 54), O(-76, 0, 43), 42),
    (T_WATERB - 0.05, O(-175, -125, 12), O(-74, 0, -8), 30, "cut"),                     # water into the wall, down the joist
    (T_AND10 - 0.02, O(-165, -115, 8), O(-74, 0, -10), 31),
    (T_AND10, O(-60, -95, -150), O(-60, 0, -29), 30, "cut"),                          # the room below: stain spreads on the ceiling
    (B11 - 0.02, O(-60, -85, -140), O(-60, 0, -29), 32),
    (B11, O(85, -330, 250), O(85, 0, 60), 20, "cut"),                                   # split: bath vs shower
    (B12 - 0.02, O(85, -315, 240), O(85, 0, 60), 20),
    (B12, (-30, 4, 84), (0, 24, 76), 32, "cut"),                                        # inside the channel: dark and damp
    (T_ALMOST - 0.02, (-26, 8, 82), (0, 24, 75), 35),
    (T_ALMOST, (-26, -6, 72), (0, 13, 67), 32, "cut"),                                  # lower bend
    (T_SO12 - 0.02, (-22, -2, 71), (0, 12, 67), 35),
    (T_SO12, (-26, 6, 81), (0, 23, 76), 38, "cut"),                                     # soap, toothpaste, mold build up
    (T_STARTS - 0.12, (-20, 10, 80), (0, 23, 76), 42),
    (T_STARTS - 0.1, (0, -34, 94), (0, 20, 80.5), 40, "cut"),                           # the smell comes out of the hole
    (B13 - 0.02, (0, -26, 90), (0, 20, 80.5), 44),
    (B13, (-22, -110, 132), (0, 4, 82), 28, "cut"),                                     # full blast
    (B14 - 0.02, (-16, -100, 126), (0, 2, 82), 29),
    (B14, (-26, -100, 150), (0, -6, 68), 26, "cut"),                                    # timer ring, spill over the rim
    (B15 - 0.02, (-24, -96, 146), (0, -6, 66), 26),
    (B15, (-122, -30, 64), (0, 10, 56), 28, "cut"),                                     # section: clog in the trap, backs up
    (B16 - 0.02, (-112, -24, 62), (0, 10, 56), 30),
    (B16, (-72, -72, 96), (0, 8, 64), 30, "cut"),                                       # CTA pull-out, calm cyan
    (DUR, (-170, -195, 136), (0, 8, 56), 30),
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
# dimmer card in front of the lens: "cut to black-ish on 'from'", darker "dark and damp" channel
DIM = grid("DimmerCard", -1.5, 1.5, -1.5, 1.5, 1, 1, M_DIM); DIM.parent = cam; DIM.matrix_parent_inverse = Matrix.Identity(4); DIM.location = (0, 0, -0.5)
for a_ in ("visible_shadow", "visible_diffuse", "visible_glossy", "visible_transmission"):
    try: setattr(DIM, a_, False)
    except Exception: pass
_bd = bsdf_of(M_DIM)
for t_, a_ in [(0, 0.0), (T_FROM - 0.05, 0.0), (T_FROM + 0.3, 0.82), (B4 - 0.02, 0.82), (B4, 0.0), (B12, 0.0), (B12 + 0.01, 0.3), (T_ALMOST, 0.3), (T_ALMOST + 0.01, 0.0)]:
    _bd.inputs["Alpha"].default_value = a_; _bd.inputs["Alpha"].keyframe_insert("default_value", frame=F(t_))
windows(DIM, [(T_FROM - 0.1, B4), (B12, T_ALMOST + 0.05)])
for o_ in scene.objects:
    if o_.type == "LIGHT":
        try: o_.visible_camera = False; o_.visible_transmission = False; o_.visible_glossy = o_.name in ("KeyA", "RimA", "KeyB", "FillB")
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
scene.cycles.max_bounces = 10; scene.cycles.transmission_bounces = 10; scene.cycles.transparent_max_bounces = 24; scene.cycles.volume_bounces = 0
scene.cycles.glossy_bounces = 6
scene.cycles.caustics_reflective = False; scene.cycles.caustics_refractive = False
r.use_persistent_data = True
r.resolution_x, r.resolution_y, r.resolution_percentage = 1080, 1920, 100
r.fps = FPS; scene.frame_start, scene.frame_end = 1, FRAMES
r.use_motion_blur = False
r.image_settings.file_format = "PNG"
scene.view_settings.view_transform = "AgX"
try: scene.view_settings.look = "AgX - Medium High Contrast"
except Exception: pass
scene.view_settings.exposure = float(arg("--exposure", "0.3"))
prefs.keyframe_new_interpolation_type = "BEZIER"

linearize_all()
# ================= simulations =================
# Mantaflow: ONE short shot (beat 14, water spilling over the front rim onto the marble and down the vanity, ~2.3 s, res 96).
USE_FLUID = "--no-fluid" not in ARGS
F_SIM0, F_SIM1 = F(B14 - 0.15), F(B15) + 2
if USE_FLUID:
    DOM = box("SpillDomain", -24, 24, -52, -12, -1, 93, M_WATER)
    INF = box("SpillInflow", -11, 11, -27.6, -23.6, 87.3, 89.2, M_INVIS); INF.hide_render = True
    EFF = [BOWL_F, COUNTER_F, box("SpillFloorEff", -40, 40, -60, 0, -3, 0, M_INVIS)]
    EFF[-1].hide_render = True
    fx.fluid_domain(DOM, INF, eff=EFF, res=96, start=F_SIM0, end=F_SIM1, cache_dir=os.path.join(HERE, "cache_fluid"))
    try:
        fs_ = INF.modifiers["fx_flow"].flow_settings; fs_.use_initial_velocity = True; fs_.velocity_coord = (0, -45, -10)
        fs_.flow_source = "MESH"; fs_.surface_distance = 0.6
        ds = DOM.modifiers["fx_fluid"].domain_settings; ds.use_collision_border_front = False; ds.use_collision_border_back = False
        ds.mesh_scale = 2; ds.use_mesh = True
        try: ds.use_speed_vectors = False
        except Exception: pass
        # the flow only runs while the basin brims over
    except Exception as e: print("[fx] fluid tune skipped", e)
    try:
        # inflow on from the spill until the end of the shot (keyed)
        fs_ = INF.modifiers["fx_flow"].flow_settings
        if hasattr(INF.modifiers["fx_flow"].flow_settings, "flow_behavior"):
            fs_.flow_behavior = "INFLOW"
    except Exception as e: print("[fx] fluid inflow skipped", e)
    windows(DOM, [(B14 + 0.05, B15)])
    windows(SPILL, [])
    SPILL.hide_render = True
    if "--no-fluid-bake" in ARGS: print("[fx] bake_fluid deferred")
    else:
        import time as _tm; _t0 = _tm.time(); scene.frame_set(F(B14) + 6)
        for o_ in [DOM, INF] + EFF: o_.hide_viewport = False; o_.hide_set(False)
        fx.bake_fluid(DOM); scene.frame_set(1); print(f"[fx] bake_fluid {round(_tm.time() - _t0, 1)} s, frames {F_SIM0}-{F_SIM1}")
else:
    print("[fx] fluid not used (--no-fluid): animated spill sheet instead")
    windows(SPILL, [(T_SPILL - 0.05, B15)])
if "--no-rigid-bake" in ARGS: print("[fx] bake_rigid deferred")
else: fx.bake_rigid(max(1, F(T_FAILS) - 3), min(FRAMES, F(B13) + 2))

# water never blocks light (caustics are off: refractive water would leave the porcelain/tub under it black)
_WM = {M_WATER, M_WATERS, M_STREAM, M_DROP}
for o_ in scene.objects:
    if getattr(o_, "data", None) is not None and hasattr(o_.data, "materials") and any(m_ in _WM for m_ in o_.data.materials):
        try: o_.visible_shadow = False
        except Exception: pass
# ---------- export cues (hero_from_scene.py stops here) ----------
# ================= export =================
AP = {"x_hole": tuple(HOLE), "x_channel": tuple(path_pt(CH_PTS, 0.42) + Vector((0.5, 0, 0))), "x_stopper": (0, 0, 72.2), "x_port": (0, 2.3, SLOT_Z),
      "x_trapA": (0, 5.5, 34.6), "x_faucet": tuple(SPT), "x_plate": O(-68.6, 0, 44), "x_opipe": O(-80, 0, 24), "x_tee": O(-80, 0, 5),
      "x_trap": O(-74, 0, -18.2), "x_gasket": O(-75.7, 0, 41), "x_stain": (SX, SY, -28.6), "x_tub1": O(0, 0, 50), "x_tub2": O(170, 0, 50),
      "x_drain": (0, 0, 71)}
anchors = {k: [] for k in AP}
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr)
    for k, p_ in AP.items():
        p = world_to_camera_view(scene, cam, Vector(p_))
        anchors[k].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4]}
for i, b in enumerate(B[:16]): events[f"b{i + 1}"] = round(b, 3)
events.update({"xray": round(T_SECOND, 3), "dim": round(T_FROM, 3), "tap_on": [round(a, 3) for a, b in TAP_ON], "tap_off": [round(b, 3) for a, b in TAP_ON],
               "stopper_shut": round(T_SHUT, 3), "stopper_open": round(T_DRAIN0, 3), "port": round(T_OPEN, 3), "reach": round(T_REACH, 3),
               "pour": round(T_POURS, 3), "air": round(T_AIR, 3), "plate": round(T_PLATE, 3), "carries": round(T_CARRIES, 3), "joins": round(T_JOINS, 3),
               "gasket": round(T_GASKET, 3), "fails": round(T_FAILS, 3), "drips": round(T_WATERB, 3), "stain": round(T_STAIN, 3), "shower": round(B11, 3),
               "soap": round(T_SOAP, 3), "paste": round(T_TOOTH, 3), "mold": round(T_MOLD, 3), "smell": round(T_STARTS, 3), "full": round(T_FULL, 3),
               "spill": round(T_SPILL, 3), "timer0": round(B14 + 0.1, 3), "timer1": round(B15 - 0.15, 3), "clog": round(T_CLOG, 3), "same": round(T_SAME, 3),
               "cta": round(B16, 3), "fluid": USE_FLUID})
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
