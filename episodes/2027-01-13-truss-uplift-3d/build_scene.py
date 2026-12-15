# Truss uplift (3d-138): "Every winter, the roof on some houses lifts the ceiling right off the walls."
# 1 unit = 1 m. Two sets, far apart so no shot ever sees the other set:
#   Set A (origin)            one-story US ranch house cut in half across the roof trusses (section plane y = 0, camera on the -y side), winter
#                             night: snowy lawn, snow on the shingles, snow falling. Fink (W) trusses 24" o.c. (2x4 chords + webs, metal gusset
#                             plates) on two bearing exterior walls; a non-bearing partition in the middle; ceiling drywall under the bottom
#                             chords (split at the partition, tape at the corner); deep blown-in insulation burying the bottom chords; two
#                             warm rooms below. The truss deformation is a shape key ("Uplift") shared by every truss (linked mesh data) and
#                             mirrored on the ceiling, insulation and roof covering: the bottom chord bows up (parabola, 0 at the walls), the peak
#                             rises (top chords stay straight) - exaggerated about x20 for the read (timeline shows "EXAGGERATED").
#                             Summer (beat 14-15): HDRI swap to a day sky, snow hidden, lawn, the truss settles.
#   Set B (0, 0, -3000)       corner macro at the partition: room-side wall + ceiling drywall, paper tape in the corner, the truss bottom
#                             chords (one flush with the section face), insulation, drywall screws (x-ray), a caulk gun (floats, no hands, no
#                             brand), caulk bead that stretches and tears, the 16-inch screw-free band where the drywall flexes, and a slotted
#                             truss clip on the partition top plate (nail slides in the slot). Gap exaggerated x3 (half an inch -> 4 cm).
# No people, no hands, no brands, no numerals in 3D. Mantaflow: none (no water shot).
# Cues: every PLAN.md beat cue is a word, resolved as the next occurrence after the previous beat's cue (nearest the plan time when the
#   word repeats). All words are also exported as cues "word", "word2", ... (n-th occurrence) in timeline.json.
# Run from the episode folder:
#   blender -b -y -P build_scene.py -- --save scene.blend [--stills f1,f2 --pct 25 --samples 8 --out checks] [--anim --out frames] [--cpu]
#   [--no-rigid-bake] (the rigid cache lives in the .blend / memory; nothing is written to the episode folder)
import bpy, bmesh, json, math, os, random, sys, time
from mathutils import Vector, Matrix, Euler, noise as MN

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
arg = lambda n, d=None: ARGS[ARGS.index(n) + 1] if n in ARGS else d
HERE = os.path.dirname(os.path.abspath(__file__))
WORDS = json.load(open(os.path.join(HERE, "assets", "vo", "audio_meta.json"), encoding="utf-8"))["scenes"][0]["words"]
FPS, VO = 30, 0.25
DUR = round(WORDS[-1]["end"] + VO + 1.0, 2)      # spoken FOLLOW line, then ~1 s fade (VO 75.90 s -> video ~77.2 s)
FRAMES = int(round(DUR * FPS))
F = lambda t: max(1, int(round(t * FPS)) + 1)
random.seed(138)
T0 = time.time()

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
PLAN = [("every", 0.0), ("that", 4.4), ("its", 8.2), ("stick", 9.1), ("lots", 12.8), ("the", 17.9), ("now", 21.1), ("right", 24.4),
        ("the", 30.0), ("long", 35.7), ("sometimes", 40.8), ("your", 42.5), ("the", 45.1), ("in", 48.4), ("scary", 52.5), ("so", 55.1),
        ("the", 61.6), ("builders", 63.9), ("and", 69.3), ("follow", 73.9)]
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
EXT = fx.extensions()          # BoltFactory, A.N.T., Shakify ... on the laptop; only warnings in the cloud
scene = bpy.context.scene
prefs = bpy.context.preferences.edit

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
def windows_r(obj, wins):
    """render-only visibility windows (rigid bodies + particle emitters must stay in the evaluated depsgraph)"""
    key(obj, "hide_render", 1, True, "CONSTANT")
    for t0, t1 in wins:
        key(obj, "hide_render", 1 if t0 <= 0 else F(t0), False, "CONSTANT")
        if t1 < DUR: key(obj, "hide_render", F(t1), True, "CONSTANT")
def _fcs(owner):
    ad = owner.animation_data; act = ad.action
    try: return act.fcurves
    except AttributeError:
        from bpy_extras import anim_utils
        return anim_utils.action_get_channelbag_for_slot(act, ad.action_slot).fcurves
def _fill(fc, values):
    fc.keyframe_points.clear(); fc.keyframe_points.add(len(values)); co = []
    for i, v in enumerate(values): co += [i + 1, v]
    fc.keyframe_points.foreach_set("co", co); fc.keyframe_points.foreach_set("interpolation", [1] * len(values)); fc.update()
def bake(owner, path, index, values):
    owner.keyframe_insert(path, index=index, frame=1)
    _fill(_fcs(owner).find(path, index=index), values)
def bake_scalar(owner, path, values):
    owner.keyframe_insert(path, frame=1)
    fcs = _fcs(owner); _fill(fcs.find(path) or fcs.find(path, index=0), values)
def bake_socket(tree, sock, values, index=-1):
    """per-frame values on a node socket's default_value (index for vector sockets)"""
    sock.keyframe_insert("default_value", frame=1, index=index)
    p = sock.path_from_id("default_value")
    _fill(_fcs(tree).find(p, index=max(0, index)), values)
TS = [(fr - 1) / FPS for fr in range(1, FRAMES + 1)]
def bake_loc(o, fn):
    vals = [fn(t) for t in TS]
    for ax in range(3): bake(o, "location", ax, [v[ax] for v in vals])
def bake_rot(o, fn):
    vals = [fn(t) for t in TS]
    for ax in range(3): bake(o, "rotation_euler", ax, [v[ax] for v in vals])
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
def pw(keys):
    """piecewise eased function of t from [(t, v)] keys (holds outside)"""
    def f(t):
        if t <= keys[0][0]: return keys[0][1]
        for (a, va), (b, vb) in zip(keys[:-1], keys[1:]):
            if t <= b: return va + (vb - va) * ease((t - a) / max(1e-6, b - a))
        return keys[-1][1]
    return f
def fall(t, t0, h, d):
    """gravity-like drop of height h starting at t0 over d seconds with a small bounce (clamped)"""
    if t <= t0: return 0.0
    p = (t - t0) / d
    if p <= 1: return h * p * p
    q = clamp01((p - 1) / 0.35)
    return h - 0.06 * h * math.sin(math.pi * q)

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
def emat(name, rgb, s, alpha=1.0):
    m, b = mat(name, (0.02, 0.02, 0.02), emit_rgb=rgb, alpha=alpha); b.inputs["Emission Strength"].default_value = s; return m, b
def bsdf_of(m_): return next(n for n in m_.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
def skeys(sock, keys):
    """hard-switch keys on a scalar socket: [(t, v)], each value holds until the next key"""
    prev = None
    for t_, v in keys:
        if prev is not None and t_ > 0:
            sock.default_value = prev; sock.keyframe_insert("default_value", frame=max(1, F(t_) - 1))
        sock.default_value = v; sock.keyframe_insert("default_value", frame=F(t_)); prev = v
def ramp_keys(sock, keys):
    for t_, v in keys: sock.default_value = v; sock.keyframe_insert("default_value", frame=F(t_))
def ecol_keys(b, keys):
    for t_, rgb in keys: b.inputs["Emission Color"].default_value = (*rgb, 1); b.inputs["Emission Color"].keyframe_insert("default_value", frame=F(t_))
def pbr(tex, rep_per_m, dirt, name, bright=1.0):
    return fx.pbr(tex, scale=rep_per_m, dirt=dirt, name=name, bright=bright)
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
def noise_bump(m_, scale, strength, color_ramp=None, detail=8):
    nt = m_.node_tree; b = bsdf_of(m_); N = nt.nodes; Lk = nt.links.new
    n = N.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = scale; n.inputs["Detail"].default_value = detail
    tc = N.new("ShaderNodeTexCoord"); Lk(tc.outputs["Object"], n.inputs["Vector"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = strength; Lk(n.outputs["Fac"], bp.inputs["Height"]); Lk(bp.outputs["Normal"], b.inputs["Normal"])
    if color_ramp:
        r = N.new("ShaderNodeValToRGB"); r.color_ramp.elements[0].color = (*color_ramp[0], 1); r.color_ramp.elements[1].color = (*color_ramp[1], 1)
        Lk(n.outputs["Fac"], r.inputs["Fac"]); Lk(r.outputs["Color"], b.inputs["Base Color"])
    return n
def layer_tex(m_, tex, rep, fac_socket=None, fac=None):
    """mix a second scanned colour map (Poly Haven id) into m_'s base colour by fac_socket (or constant fac)"""
    d = os.path.join(HERE, "..", "..", "pipeline3d", "assets", "polyhaven", tex, "Diffuse.jpg")
    if not os.path.isfile(d): print(f"[fx] layer {tex} skipped: missing"); return None
    nt = m_.node_tree; N = nt.nodes; b = bsdf_of(m_)
    tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (rep, rep, rep)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    im = N.new("ShaderNodeTexImage"); im.image = bpy.data.images.load(d, check_existing=True); im.projection = "BOX"; im.projection_blend = 0.2
    nt.links.new(mp.outputs["Vector"], im.inputs["Vector"])
    lk = b.inputs["Base Color"].links
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"
    if lk: nt.links.new(lk[0].from_socket, mx.inputs["A"])
    nt.links.new(im.outputs["Color"], mx.inputs["B"]); nt.links.new(mx.outputs["Result"], b.inputs["Base Color"])
    if fac_socket is not None: nt.links.new(fac_socket, mx.inputs["Factor"])
    else: mx.inputs["Factor"].default_value = fac
    return mx
def grade(m_, sat=1.0, val=1.0, tint=None):
    """colour-grade a scanned material's base colour (saturation, value, multiply tint)"""
    nt = m_.node_tree; b = bsdf_of(m_); lk = b.inputs["Base Color"].links
    if not lk: return
    src = lk[0].from_socket
    hs = nt.nodes.new("ShaderNodeHueSaturation"); hs.inputs["Saturation"].default_value = sat; hs.inputs["Value"].default_value = val
    nt.links.new(src, hs.inputs["Color"]); out = hs.outputs["Color"]
    if tint:
        mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs["Factor"].default_value = 1.0
        nt.links.new(out, mx.inputs["A"]); mx.inputs["B"].default_value = (*tint, 1); out = mx.outputs["Result"]
    nt.links.new(out, b.inputs["Base Color"])
def linearize(idb):
    ad = getattr(idb, "animation_data", None)
    if not ad or not ad.action: return
    for fc in _fcs(idb):
        for kp in fc.keyframe_points:
            if kp.interpolation == "BEZIER": kp.interpolation = "LINEAR"
def linearize_all():
    for m_ in bpy.data.materials:
        if m_.node_tree: linearize(m_.node_tree)
    for l_ in bpy.data.lights: linearize(l_)
    if scene.world and scene.world.node_tree: linearize(scene.world.node_tree)

GOLD = (0.98, 0.74, 0.27); CYAN = (0.30, 0.92, 1.0); RED = (1.0, 0.22, 0.12); WHITE = (1.0, 0.97, 0.92); FIRE = (1.0, 0.42, 0.08)

# ---------- geometry helpers ----------
def mesh_obj(name, bm, mats, parent=None):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for m_ in (mats if isinstance(mats, (list, tuple)) else [mats]):
        if m_: me.materials.append(m_)
    o = bpy.data.objects.new(name, me); CL.objects.link(o)
    if parent: o.parent = parent; o.matrix_parent_inverse = Matrix.Identity(4)
    return o
def add_box(bm, x0, x1, y0, y1, z0, z1, mi=0, top_mi=None, rotz=0.0, piv=None):
    (x0, x1), (y0, y1), (z0, z1) = sorted((x0, x1)), sorted((y0, y1)), sorted((z0, z1))
    co = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    if rotz:
        R = Matrix.Rotation(rotz, 3, "Z"); P = Vector(piv or (0, 0, 0)); co = [tuple(P + R @ (Vector(v) - P)) for v in co]
    vs = [bm.verts.new(v) for v in co]
    for k, f in enumerate([(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]):
        bm.faces.new([vs[i] for i in f]).material_index = (top_mi if (k == 1 and top_mi is not None) else mi)
    return vs
def box(name, x0, x1, y0, y1, z0, z1, m_, top=None, bevel=0.0):
    bm = bmesh.new(); add_box(bm, x0, x1, y0, y1, z0, z1, 0, 1 if top else None)
    o = mesh_obj(name, bm, [m_, top] if top else [m_])
    if bevel: bevel_mod(o, bevel)
    return o
def bevel_mod(o, wdt=0.05, seg=1):
    md = o.modifiers.new("Bevel", "BEVEL"); md.width = wdt; md.segments = seg; md.limit_method = "ANGLE"; return md
def add_cyl(bm, r, depth, center, seg=24, mi=0, r2=None, axis="Z"):
    m4 = {"X": Matrix.Rotation(math.pi / 2, 4, "Y"), "Y": Matrix.Rotation(-math.pi / 2, 4, "X"), "Z": Matrix.Identity(4)}[axis]
    res = bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=depth,
                                matrix=Matrix.Translation(center) @ m4)
    for v in res["verts"]:
        for f in v.link_faces: f.material_index = mi
    return res["verts"]
def cyl(name, r, depth, center, m_, seg=24, r2=None, axis="Z", smooth=True):
    bm = bmesh.new(); add_cyl(bm, r, depth, center, seg, 0, r2, axis)
    o = mesh_obj(name, bm, m_)
    if smooth:
        for p_ in o.data.polygons: p_.use_smooth = abs(p_.normal.z) < 0.5 if axis == "Z" else True
    return o
def add_seg(bm, p0, p1, r, seg=8, mi=0, sq=False):
    p0, p1 = Vector(p0), Vector(p1); d = p1 - p0; L_ = d.length
    if L_ < 1e-6: return
    rot = d.to_track_quat("Z", "Y").to_matrix().to_4x4()
    res = bmesh.ops.create_cone(bm, cap_ends=True, segments=4 if sq else seg, radius1=r, radius2=r, depth=L_,
                                matrix=Matrix.Translation((p0 + p1) / 2) @ rot @ (Matrix.Rotation(math.pi / 4, 4, "Z") if sq else Matrix.Identity(4)))
    for v in res["verts"]:
        for f in v.link_faces: f.material_index = mi
def empty(name, loc=(0, 0, 0)):
    o = bpy.data.objects.new(name, None); CL.objects.link(o); o.location = loc; return o
def sphere(name, r, m_, loc=(0, 0, 0), sub=2, lump=0.0, seed=0):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    if lump:
        for v in bm.verts:
            v.co *= 1.0 + lump * MN.noise(v.co * (2.2 / r) + Vector((seed * 7.1, seed * 3.3, 0.5)))
    o = mesh_obj(name, bm, m_); o.location = loc
    for p_ in o.data.polygons: p_.use_smooth = True
    return o
def grid_hf(name, x0, x1, y0, y1, step, hf, m_):
    nx, ny = max(1, int(round((x1 - x0) / step))), max(1, int(round((y1 - y0) / step)))
    bm = bmesh.new(); vs = []
    for j in range(ny + 1):
        row = []
        for i in range(nx + 1):
            x = x0 + (x1 - x0) * i / nx; y = y0 + (y1 - y0) * j / ny
            row.append(bm.verts.new((x, y, hf(x, y))))
        vs.append(row)
    for j in range(ny):
        for i in range(nx): bm.faces.new([vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]])
    o = mesh_obj(name, bm, m_)
    for p_ in o.data.polygons: p_.use_smooth = True
    return o
def prism_yz(name, poly, x0, x1, m_):
    """polygon in the YZ plane [(y, z)] extruded along X from x0 to x1"""
    bm = bmesh.new()
    A = [bm.verts.new((x0, y, z)) for y, z in poly]; Bv = [bm.verts.new((x1, y, z)) for y, z in poly]
    bm.faces.new(A); bm.faces.new(Bv[::-1]); n = len(poly)
    for i in range(n): bm.faces.new([A[i], A[(i + 1) % n], Bv[(i + 1) % n], Bv[i]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_obj(name, bm, m_)
def prism_xz(name, poly, y0, y1, m_):
    """polygon in the XZ plane [(x, z)] extruded along Y from y0 to y1"""
    bm = bmesh.new()
    A = [bm.verts.new((x, y0, z)) for x, z in poly]; Bv = [bm.verts.new((x, y1, z)) for x, z in poly]
    bm.faces.new(A); bm.faces.new(Bv[::-1]); n = len(poly)
    for i in range(n): bm.faces.new([A[i], A[(i + 1) % n], Bv[(i + 1) % n], Bv[i]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_obj(name, bm, m_)
def curve_obj(name, pts, r, m_, closed=False):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = r; cu.bevel_resolution = 2
    sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1); sp.use_cyclic_u = closed
    for p_, q in zip(sp.points, pts): p_.co = (*q, 1)
    o = bpy.data.objects.new(name, cu); CL.objects.link(o); cu.materials.append(m_)
    try: cu.use_fill_caps = True
    except Exception: pass
    return o
def grow_curve(o, t0, d, t_off=None):
    """curve grows from its start over d seconds from t0"""
    bake_scalar(o.data, "bevel_factor_end", [max(0.001, ease((t - t0) / d)) for t in TS])
def no_shadow(o):
    for a in ("visible_shadow",):
        try: setattr(o, a, False)
        except Exception: pass
    return o
def pop_in(o, t0, t1, d=0.25, base=1.0):
    windows(o, [(t0, t1)]); bake_scale(o, lambda t: (lambda s: (s * base, s * base, s * base))(max(0.01, pop(t, t0, d))))
def emitter(name, loc, sx, sy=None, rot=(0, 0, 0)):
    sy = sx if sy is None else sy
    bm2 = bmesh.new()
    v = [bm2.verts.new((-sx / 2, -sy / 2, 0)), bm2.verts.new((sx / 2, -sy / 2, 0)), bm2.verts.new((sx / 2, sy / 2, 0)), bm2.verts.new((-sx / 2, sy / 2, 0))]
    bm2.faces.new(v)
    e = mesh_obj(name, bm2, M_INVIS); e.location = loc; e.rotation_euler = rot; no_shadow(e); return e
def tune(mod, size=None, vel=None, grav=None, life=None, rnd=None, brown=None, inst=None, count=None, srand=None, drag=None):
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
    if srand is not None: ps.size_random = srand
    if drag is not None: ps.drag_factor = drag
    try: ps.use_rotations = True; ps.rotation_mode = "NONE"; ps.phase_factor_random = 2.0; ps.rotation_factor_random = 1.0
    except Exception: pass
    mod.particle_system.seed = random.randint(0, 999)
def far(o, z=-20000):
    o.location = (0, 0, z); return o

# =====================================================================================================
# timing
# =====================================================================================================
(B1, B2, B3, B4, B5, B6, B7, B8, B9, B10, B11, B12, B13, B14, B15, B16, B17, B18, B19, B20, BEND) = B
SB = Vector((0, 0, -3000))
T_HEAVE0, T_HEAVE1 = 0.3, c("lifts") + 0.35                     # hook: the trusses heave, the ceiling peels off the middle wall
T_TEAR0, T_TEAR1 = c("crack") - 0.05, c("meets") + 0.1          # beat 2: the corner tears open
T_GUNIN = B4 + 0.05; T_FILL0, T_FILL1 = c("filling"), c("never") - 0.12
T_CT4 = c("works") + 0.05                                        # the caulk tears again (beat 4)
T_LAND = [B5 + 0.4 + 0.42 * k for k in range(4)]                  # four groups of trusses land
T_ROOF = T_LAND[-1] + 0.5                                        # roof covering lands
T_GOLD = c("triangles"); T_BEAR = c("rest")
T_INSIDE = c("inside"); T_GAP6 = c("holding")
T_INS0, T_INS1 = c("buried") - 0.25, c("insulation") + 0.7
T_HEAT = c("heated"); T_WARM = c("warm"); T_SHRINK = c("shrinks")
T_COLD = c("cold"); T_DAMP = c("damp"); T_SWELL = c("swells")
T_BOW0, T_BOW1 = c("changes"), c("bows") + 0.35
T_XR12 = B12 + 0.15; T_RISE = c("rises"); T_STAYS = c("stays2")
T_EVENS, T_CLOSE = c("evens"), c("closes") + 0.15
T_STR0, T_CT16 = c("stretch"), c("tears")                        # beat 16: stretch ... tear
T_BAND = c("leave"); T_POP0 = c("out3"); T_BEND0, T_BEND1 = c("drywall2"), c("bend") + 0.45
T_XROFF = c("so4") - 0.1
T_SLIDE_UP, T_SLIDE_DN = c("slide"), c("down")
POPS = [T_POP0 + 0.13 * k for k in range(6)]
print("T", dict(heave=T_HEAVE1, tear=T_TEAR0, ct4=T_CT4, land=T_LAND, bow=(T_BOW0, T_BOW1), rise=T_RISE, ct16=T_CT16, pops=POPS))

def set_at(t):
    if t < B2: return "A"
    if t < B3: return "B"
    if t < B4: return "A"
    if t < B5: return "B"
    if t < B12: return "A"
    if t < B14: return "B"
    if t < B16: return "A"
    if t < B20: return "B"
    return "A"
def summer(t): return B14 <= t < B16

# ---------- deformation states ----------
def u_A(t):
    """Set A uplift (0 = summer/rest, 1 = full winter bow)"""
    if t < B3: return ease((t - T_HEAVE0) / (T_HEAVE1 - T_HEAVE0))
    if t < B5: return 1.0
    if t < B10:
        return 0.22 * ease((t - T_GAP6) / 0.5) * (1 - ease((t - B7 - 0.2) / 0.5))
    if t < B14: return pw([(c("long"), 0.0), (c("bottom2") + 0.3, 0.12), (T_BOW0, 0.15), (T_BOW1, 1.0)])(t)
    if t < B20: return 1.0 - ease((t - T_EVENS) / (T_CLOSE - T_EVENS))
    return 0.55 * ease((t - B20 - 0.3) / 2.5)
def g_B(t):
    """Set B gap (fraction of G) over the corner"""
    if t < B4: return ease((t - T_TEAR0) / (T_TEAR1 - T_TEAR0))
    if t < B12: return pw([(0, 0.45), (T_FILL1 + 0.05, 0.45), (T_CT4 + 0.25, 1.0)])(t)
    if t < B16: return ease((t - T_RISE) / (T_STAYS + 0.2 - T_RISE))
    if t < B18: return pw([(B16, 0.0), (T_STR0, 0.0), (T_CT16 - 0.05, 0.62), (T_CT16 + 0.3, 1.0)])(t)
    if t < B19: return ease((t - T_BEND0) / (T_BEND1 - T_BEND0))
    return pw([(B19, 1.0), (B19 + 0.7, 0.2), (T_SLIDE_UP, 0.2), (c("up4") + 0.15, 1.0), (T_SLIDE_DN - 0.05, 1.0), (T_SLIDE_DN + 0.45, 0.12)])(t)
def flex_B(t): return 1.0 if t >= B18 else 0.0

# =====================================================================================================
# materials
# =====================================================================================================
M_INVIS, _ = mat("Invisible", (0, 0, 0), 1.0, alpha=0.0)
def metal(m_, met=0.8, rough=None):
    b_ = bsdf_of(m_); b_.inputs["Metallic"].default_value = met
    if rough is not None:
        for l_ in list(b_.inputs["Roughness"].links): m_.node_tree.links.remove(l_)
        b_.inputs["Roughness"].default_value = rough
    return m_
def glow(m_, rgb, keys):
    b_ = bsdf_of(m_); b_.inputs["Emission Color"].default_value = (*rgb, 1); ramp_keys(b_.inputs["Emission Strength"], keys); return b_
def xray(m_, keys, rgb=CYAN):
    b_ = bsdf_of(m_)
    ramp_keys(b_.inputs["Alpha"], keys)
    return b_
def lumber(name, bright=1.35):
    m_ = pbr("rough_wood", 2.2, 0.25, name, bright=bright); grade(m_, 0.85, 1.0, (1.0, 0.9, 0.75)); return m_
# Set A truss: shared materials (all trusses) + object-linked materials on the hero (front) truss
M_WEB = lumber("TrussWeb"); M_BC = lumber("TrussBottomChord"); M_TC = lumber("TrussTopChord")
M_HWEB = lumber("HeroWeb"); M_HBC = lumber("HeroBottomChord"); M_HTC = lumber("HeroTopChord")
M_PLATE = metal(pbr("metal_plate_02", 9.0, 0.15, "GussetPlate", bright=1.9), 0.7, 0.42)
# hero glows: gold (beat 3 + 5 + end), then the colour code
GK = [(0, 0.0), (B3 - 0.05, 0.0), (B3 + 0.25, 1.2), (B4 - 0.1, 1.2), (B4, 0.0), (T_GOLD - 0.05, 0.0), (T_GOLD + 0.25, 1.6), (B6 - 0.2, 1.0), (B6, 0.0),
      (B20, 0.0), (B20 + 0.8, 0.5)]
glow(M_HWEB, GOLD, GK)
def code_keys(t_on, t_off, s=1.0):
    return [(0, 0.0), (0.6, 0.0), (T_HEAVE1, 0.5), (B2, 0.5), (B3, 0.0), (t_on - 0.05, 0.0), (t_on + 0.35, s), (t_off - 0.3, s * 0.8), (t_off, 0.0),
            (B20, 0.0), (B20 + 0.8, 0.45)]
BCK = code_keys(T_WARM, B12, 1.8); TCK = code_keys(T_COLD, B12, 1.1)
for m_, rgb, keys in ((M_BC, FIRE, code_keys(T_WARM, B12, 0.35)), (M_TC, CYAN, code_keys(T_COLD, B12, 0.3))):
    glow(m_, rgb, keys)
T_BOARD = c("bottom")
BCK = sorted(BCK + [(T_BOARD - 0.05, 0.0), (T_BOARD + 0.25, 1.4), (B8 - 0.1, 1.0)], key=lambda k: k[0])
for m_, rgb, keys in ((M_HBC, FIRE, BCK), (M_HTC, CYAN, TCK)):
    b_ = glow(m_, rgb, sorted(keys + [(B3 + 0.25, 1.2), (B4 - 0.1, 1.2), (T_GOLD + 0.25, 1.6), (B6 - 0.2, 1.0), (B6, 0.0)], key=lambda k: k[0]))
    ecol_keys(b_, [(0, rgb), (B3 - 0.05, rgb), (B3, GOLD), (B4 - 0.05, GOLD), (B4, rgb), (T_GOLD - 0.1, rgb), (T_GOLD, GOLD), (B6 - 0.05, GOLD), (B6, rgb)])
# colour-code tint (multiply on the wood) so the hue survives AgX + bloom: hero strong, the rest lighter
def tint_keys(t_on, t_off, f):
    return [(0, 0.0), (0.6, 0.0), (T_HEAVE1, f * 0.6), (B2, f * 0.6), (B3, 0.0), (t_on - 0.05, 0.0), (t_on + 0.35, f), (t_off - 0.3, f), (t_off, 0.0), (B20, 0.0), (B20 + 0.8, f * 0.5)]
insert_mix(M_HBC, (1.0, 0.42, 0.12), tint_keys(T_WARM, B12, 0.85), blend="MULTIPLY")
ecol_keys(bsdf_of(M_HBC), [(T_BOARD - 0.1, FIRE), (T_BOARD, GOLD), (B8 - 0.05, GOLD), (B8, FIRE)])
insert_mix(M_HTC, (0.25, 0.78, 1.0), tint_keys(T_COLD, B12, 0.85), blend="MULTIPLY")
insert_mix(M_BC, (1.0, 0.5, 0.2), tint_keys(T_WARM, B12, 0.5), blend="MULTIPLY")
insert_mix(M_TC, (0.35, 0.8, 1.0), tint_keys(T_COLD, B12, 0.5), blend="MULTIPLY")
for m_ in (M_HWEB, M_HBC, M_HTC):
    insert_mix(m_, (1.0, 0.6, 0.1), [(0, 0.0), (B3 - 0.05, 0.0), (B3 + 0.25, 0.9), (B4 - 0.1, 0.9), (B4, 0.0), (T_GOLD - 0.05, 0.0), (T_GOLD + 0.25, 1.0), (B6 - 0.2, 0.8), (B6, 0.0)], blend="MULTIPLY")
M_SHEATH = pbr("plywood", 1.2, 0.3, "Sheathing", bright=1.15)
M_SHING = pbr("grey_roof_01", 1.1, 0.35, "Shingles", bright=0.85)
M_SNOW = pbr("snow_02", 0.6, 0.0, "Snow", bright=1.15); grade(M_SNOW, 0.5, 1.15, (0.93, 0.96, 1.0))
M_SNOWG = pbr("snow_03", 0.35, 0.0, "SnowGround", bright=1.1); grade(M_SNOWG, 0.5, 1.1, (0.92, 0.95, 1.0))
M_GRASS = pbr("leafy_grass", 0.35, 0.2, "Lawn"); grade(M_GRASS, 1.4, 0.95, (0.7, 0.95, 0.5))
M_SIDING = pbr("weathered_plank_siding", 0.6, 0.25, "Siding"); grade(M_SIDING, 0.3, 1.2, (0.82, 0.88, 0.95))
M_PAINT = pbr("painted_plaster_wall", 0.8, 0.1, "WallPaint", bright=1.05); grade(M_PAINT, 0.4, 1.15, (1.0, 0.95, 0.86))
M_CEIL = pbr("painted_plaster_wall", 0.8, 0.05, "CeilingPaint", bright=1.1); grade(M_CEIL, 0.2, 1.2, (1.0, 0.98, 0.94))
M_FLOOR = pbr("wood_planks_grey", 0.7, 0.15, "FloorBoards"); grade(M_FLOOR, 1.3, 0.9, (1.0, 0.78, 0.55))
M_CONC = pbr("brushed_concrete", 0.6, 0.3, "Foundation")
M_SOIL = pbr("excavated_soil_wall", 0.5, 0.3, "Soil", bright=0.8)
M_GRAVEL = pbr("gravel_floor", 0.6, 0.3, "CrawlGravel", bright=0.6)
M_FRAMING = lumber("Framing", 1.25)
M_BATT, _ = mat("BattInsulation", (0.95, 0.58, 0.62), 1.0); noise_bump(M_BATT, 40.0, 0.5, ((0.85, 0.45, 0.5), (1.0, 0.7, 0.72)))
M_INS, B_INS = mat("BlownInsulation", (0.93, 0.76, 0.45), 1.0); noise_bump(M_INS, 18.0, 0.9, ((0.7, 0.5, 0.26), (0.95, 0.8, 0.5)), detail=10)
M_FLUFF, _ = mat("InsulationFluff", (0.95, 0.82, 0.55), 1.0); noise_bump(M_FLUFF, 60.0, 0.8, ((0.76, 0.6, 0.34), (0.98, 0.86, 0.6)))
M_PART, B_PART = mat("PartitionPaint", (0.9, 0.86, 0.78), 0.8, emit_rgb=CYAN)       # the middle wall (Set A) glows cyan on beat 6
noise_bump(M_PART, 30.0, 0.05)
ramp_keys(B_PART.inputs["Emission Strength"], [(0, 0.0), (T_INSIDE - 0.05, 0.0), (T_INSIDE + 0.3, 2.2), (B7 - 0.3, 1.8), (B7, 0.0)])
_pm = insert_mix(M_PART, (0.25, 0.75, 0.9), [(0, 0.0), (T_INSIDE - 0.05, 0.0), (T_INSIDE + 0.3, 0.8), (B7 - 0.3, 0.8), (B7, 0.0)], blend="MULTIPLY")
M_TRIM, _ = mat("WhiteTrim", (0.86, 0.85, 0.82), 0.45); noise_bump(M_TRIM, 8.0, 0.05)
M_WIN, B_WIN = mat("NightWindow", (0.02, 0.03, 0.05), 0.05, metallic=0.2, emit_rgb=(0.25, 0.4, 0.7))
ramp_keys(B_WIN.inputs["Emission Strength"], [(0, 0.25), (B14 - 0.05, 0.25), (B14, 1.6), (B16 - 0.05, 1.6), (B16, 0.25)])
M_WARMWIN, _ = emat("NeighbourWindow", (1.0, 0.7, 0.38), 6.0)
M_SOFA, _ = mat("SofaFabric", (0.18, 0.26, 0.36), 0.9); noise_bump(M_SOFA, 120.0, 0.2)
M_BED, _ = mat("BedLinen", (0.75, 0.72, 0.66), 0.85); noise_bump(M_BED, 90.0, 0.15)
M_RUG, _ = mat("Rug", (0.45, 0.16, 0.1), 0.95); noise_bump(M_RUG, 150.0, 0.3)
M_SHADE, _ = emat("LampShade", (1.0, 0.78, 0.5), 5.0)
M_BLACK, _ = mat("BlackSteel", (0.03, 0.03, 0.035), 0.4, metallic=0.6)
M_BARK, _ = mat("Bark", (0.1, 0.075, 0.055), 0.9); noise_bump(M_BARK, 9.0, 0.4)
M_PINE, _ = mat("PineNeedles", (0.04, 0.09, 0.05), 0.85); noise_bump(M_PINE, 5.0, 0.6, ((0.02, 0.05, 0.03), (0.07, 0.13, 0.07)))
M_ORANGE, B_ORANGE = emat("WarmArrow", FIRE, 7.0)
M_CYANA, _ = emat("ColdArrow", CYAN, 7.0)
M_GOLDE, B_GOLDE = emat("GoldGlow", GOLD, 0.0)
ramp_keys(B_GOLDE.inputs["Emission Strength"], [(0, 0.0), (T_BEAR - 0.05, 0.0), (T_BEAR + 0.25, 9.0), (B6 - 0.2, 6.0), (B6, 0.0)])
M_MEAS, _ = emat("MeasureGold", GOLD, 8.0)
M_SNOWDOT, _ = mat("SnowFlake", (0.95, 0.97, 1.0), 0.6, emit_rgb=(0.85, 0.92, 1.0)); bsdf_of(M_SNOWDOT).inputs["Emission Strength"].default_value = 0.4
M_HEAT, _ = emat("HeatSpeck", (1.0, 0.55, 0.15), 6.0)
M_DAMP, _ = emat("DampSpeck", (0.3, 0.8, 1.0), 2.5)
M_BACKDROP, _ = mat("Backdrop", (0.01, 0.011, 0.014), 0.9)

# =====================================================================================================
# shape-key deformation helpers (Set A): bottom-chord rule (parabola, 0 at the inner wall faces) and top-chord rule (linear)
# =====================================================================================================
HW = 4.30                     # exterior wall outer faces at x = +-HW (28 ft span over the walls ~ 8.6 m)
XI = HW - 0.185               # inner drywall face
ZT = 2.44                     # top of the wall plates = underside of the bottom chords
SL = 5.0 / 12.0               # roof pitch 5/12
COS = 12.0 / 13.0
AB, AP = 0.50, 0.30           # bottom-chord bow and peak rise at full uplift (exaggerated ~x20)
EAVE = 0.45
YL = 10.0                     # house depth along the ridge (y 0 .. YL)
def RB(x): return AB * max(0.0, 1.0 - (x / XI) ** 2)
def RT(x): return AP * max(0.0, 1.0 - abs(x) / HW)
def ZTOP(x): return ZT + 0.089 + 0.0964 + (HW - abs(x)) * SL        # top edge of the top chords (underside of the sheathing)
def ZCT(x): return ZT + 0.089 + (HW - abs(x)) * SL + 0.0445 / COS       # top chord centre line
ZCB = ZT + 0.0445
def add_key(o, rule, name="Uplift", dz_vec=None):
    """shape key: every vertex moves up by rule(x_world); returns the Key datablock"""
    if not o.data.shape_keys: o.shape_key_add(name="Basis", from_mix=False)
    k = o.shape_key_add(name=name, from_mix=False)
    mw = o.matrix_world.copy()
    for i, v in enumerate(o.data.vertices):
        wp = mw @ v.co
        k.data[i].co = v.co + Vector((0, 0, rule(wp.x, wp)))
    return o.data.shape_keys
def bake_key(o, fn, name="Uplift"):
    bake_scalar(o.data.shape_keys, f'key_blocks["{name}"].value', [fn(t) for t in TS])
UA = [u_A(t) for t in TS]
def uplift(o, rule):
    add_key(o, lambda x, p: rule(x)); bake_scalar(o.data.shape_keys, 'key_blocks["Uplift"].value', UA); return o

def top_grid(name, x0, x1, y0, y1, nx, ny, zt, m_):
    """open surface z = zt(x, y) (scatter card for fluff: only the top gets fluff)"""
    bm = bmesh.new(); V = [[bm.verts.new((x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny, zt(x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny)))
                            for i in range(nx + 1)] for j in range(ny + 1)]
    for j in range(ny):
        for i in range(nx): bm.faces.new([V[j][i], V[j][i + 1], V[j + 1][i + 1], V[j + 1][i]])
    return mesh_obj(name, bm, m_)
def solid_grid(name, x0, x1, y0, y1, nx, ny, zb, zt, m_):
    """closed slab: bottom z = zb(x, y), top z = zt(x, y) on an nx x ny grid"""
    bm = bmesh.new(); T_, Bt = [], []
    for j in range(ny + 1):
        rt, rb = [], []
        for i in range(nx + 1):
            x = x0 + (x1 - x0) * i / nx; y = y0 + (y1 - y0) * j / ny
            rt.append(bm.verts.new((x, y, zt(x, y)))); rb.append(bm.verts.new((x, y, zb(x, y))))
        T_.append(rt); Bt.append(rb)
    for j in range(ny):
        for i in range(nx):
            bm.faces.new([T_[j][i], T_[j][i + 1], T_[j + 1][i + 1], T_[j + 1][i]])
            bm.faces.new([Bt[j][i], Bt[j + 1][i], Bt[j + 1][i + 1], Bt[j][i + 1]])
    for i in range(nx):
        bm.faces.new([Bt[0][i], Bt[0][i + 1], T_[0][i + 1], T_[0][i]]); bm.faces.new([Bt[ny][i + 1], Bt[ny][i], T_[ny][i], T_[ny][i + 1]])
    for j in range(ny):
        bm.faces.new([Bt[j + 1][0], Bt[j][0], T_[j][0], T_[j + 1][0]]); bm.faces.new([Bt[j][nx], Bt[j + 1][nx], T_[j + 1][nx], T_[j][nx]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = mesh_obj(name, bm, m_)
    for p_ in o.data.polygons: p_.use_smooth = True
    return o

# =====================================================================================================
# SET A: the house section
# =====================================================================================================
# ---------- the truss (one mesh, shared by every truss object) ----------
def beam(bm, DZ, p0, p1, d, y0, y1, r0, r1, mi):
    p0, p1 = Vector((p0[0], 0, p0[1])), Vector((p1[0], 0, p1[1])); dv = (p1 - p0).normalized(); n = Vector((-dv.z, 0, dv.x))
    vs = []
    for P, r in ((p0, r0), (p1, r1)):
        for s in (-1, 1):
            for y in (y0, y1):
                vs.append(bm.verts.new((P.x + n.x * s * d / 2, y, P.z + n.z * s * d / 2))); DZ.append(r)
    for f in [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]:
        bm.faces.new([vs[i] for i in f]).material_index = mi
def plate(bm, DZ, cx, cz, w, h, y0, y1, r, mi=3, rot=0.0):
    R = Matrix.Rotation(rot, 3, "Y"); vs = []
    for dx in (-w / 2, w / 2):
        for dz in (-h / 2, h / 2):
            for y in (y0, y1):
                q = R @ Vector((dx, 0, dz)); vs.append(bm.verts.new((cx + q.x, y, cz + q.z))); DZ.append(r)
    for f in [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]:
        bm.faces.new([vs[i] for i in f]).material_index = mi
TW = 0.038
def truss_mesh():
    bm = bmesh.new(); DZ = []
    nb = 14
    for i in range(nb):                                                      # bottom chord, 14 pieces so it can bow
        xa = -HW + 2 * HW * i / nb; xb = -HW + 2 * HW * (i + 1) / nb
        beam(bm, DZ, (xa, ZCB), (xb, ZCB), 0.089, 0, TW, RB(xa), RB(xb), 1)
    for s in (-1, 1):                                                        # top chords: tail -> heel -> panel -> peak
        pts = [s * (HW + EAVE), s * HW, s * HW / 2, -s * 0.03]
        for xa, xb in zip(pts[:-1], pts[1:]):
            beam(bm, DZ, (xa, ZCT(xa) if abs(xa) <= HW else ZCT(xa)), (xb, ZCT(xb)), 0.089, 0, TW, RT(xa), RT(xb), 2)
        xb_, xt_ = s * HW / 3, s * HW / 2                                    # Fink webs: bottom third point -> top panel point, -> peak
        beam(bm, DZ, (xb_, ZCB), (xt_, ZCT(xt_)), 0.064, 0.002, TW - 0.002, RB(xb_), RT(xt_), 0)
        beam(bm, DZ, (xb_, ZCB), (0.0, ZCT(0.0) - 0.03), 0.064, 0.002, TW - 0.002, RB(xb_), RT(0.0), 0)
        # gusset plates (both faces): heel, bottom third point, top panel point
        th = math.atan(SL)
        for (yy0, yy1) in ((-0.0016, -0.0002), (TW + 0.0002, TW + 0.0016)):
            plate(bm, DZ, s * (HW - 0.12), ZT + 0.1, 0.3, 0.17, yy0, yy1, 0.0)
            plate(bm, DZ, xb_, ZCB + 0.03, 0.2, 0.13, yy0, yy1, RB(xb_))
            plate(bm, DZ, xt_, ZCT(xt_) - 0.03, 0.16, 0.16, yy0, yy1, RT(xt_), rot=s * th)
    for (yy0, yy1) in ((-0.0016, -0.0002), (TW + 0.0002, TW + 0.0016)):
        plate(bm, DZ, 0.0, ZCT(0.0) - 0.06, 0.26, 0.2, yy0, yy1, RT(0.0))      # peak
        plate(bm, DZ, 0.0, ZCB, 0.22, 0.1, yy0, yy1, RB(0.0))                # bottom chord splice
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("TrussMesh"); bm.to_mesh(me); bm.free()
    for m_ in (M_WEB, M_BC, M_TC, M_PLATE): me.materials.append(m_)
    return me, DZ
TRUSS_ME, TRUSS_DZ = truss_mesh()
_tmp = bpy.data.objects.new("TrussKeyTmp", TRUSS_ME); CL.objects.link(_tmp)
_tmp.shape_key_add(name="Basis", from_mix=False); _k = _tmp.shape_key_add(name="Uplift", from_mix=False)
for i, v in enumerate(TRUSS_ME.vertices): _k.data[i].co = v.co + Vector((0, 0, TRUSS_DZ[i]))
bake_scalar(TRUSS_ME.shape_keys, 'key_blocks["Uplift"].value', UA)
bpy.data.objects.remove(_tmp)
TRUSS_Y = [0.02 + 0.61 * k for k in range(17)]
TRUSSES = []
for k, yy in enumerate(TRUSS_Y):
    o = bpy.data.objects.new(f"Truss{k:02d}", TRUSS_ME); CL.objects.link(o); o.location = (0, yy, 0)
    TRUSSES.append(o)
HERO = TRUSSES[0]
for i, m_ in enumerate((M_HWEB, M_HBC, M_HTC, M_PLATE)):
    HERO.material_slots[i].link = "OBJECT"; HERO.material_slots[i].material = m_
# beat 5: the trusses drop onto the walls in four groups (back to front), hero last
GROUPS = [TRUSSES[13:], TRUSSES[9:13], TRUSSES[5:9], TRUSSES[:5]]
def drop_z(t, tl, h=3.2, d=0.5):
    if t < B5 or t >= B6: return 0.0
    return h - fall(t, tl - d, h, d)
for gi, grp in enumerate(GROUPS):
    for j, o in enumerate(grp):
        tl = T_LAND[gi] - 0.04 * j
        bake_loc(o, lambda t, tl=tl, y=o.location.y: (0, y, drop_z(t, tl)))

# ---------- walls, plates, floor ----------
def ext_wall(s):
    """s = -1 left, +1 right: siding, sheathing, batt cavity, drywall, plates"""
    def X(a, b): return (min(s * a, s * b), max(s * a, s * b))
    box(f"Siding{s}", *X(HW, HW - 0.02), -0.1, YL + 0.1, -0.35, ZT + 0.1, M_SIDING)
    box(f"WallSheath{s}", *X(HW - 0.02, HW - 0.032), 0, YL, -0.02, ZT, M_SHEATH)
    box(f"Batt{s}", *X(HW - 0.032, HW - 0.172), 0, YL, 0.038, ZT - 0.076, M_BATT)
    box(f"TopPlate{s}", *X(HW - 0.032, HW - 0.172), 0, YL, ZT - 0.076, ZT, M_FRAMING, bevel=0.002)
    box(f"SolePlate{s}", *X(HW - 0.032, HW - 0.172), 0, YL, 0.0, 0.038, M_FRAMING)
    box(f"WallDrywall{s}", *X(HW - 0.172, XI), 0, YL, 0.0, ZT - 0.0127, M_PAINT)
    # window (interior side) + baseboard
    box(f"WinGlass{s}", *X(XI + 0.03, XI - 0.004), 3.2, 4.6, 0.95, 2.05, M_WIN)
    for (a, b, z0, z1) in ((3.12, 3.2, 0.88, 2.12), (4.6, 4.68, 0.88, 2.12), (3.12, 4.68, 2.05, 2.12), (3.12, 4.68, 0.88, 0.95)):
        box(f"WinTrim{s}{a}{z0}", *X(XI + 0.01, XI - 0.02), a, b, z0, z1, M_TRIM)
    box(f"WinBar{s}", *X(XI + 0.01, XI - 0.012), 3.88, 3.92, 0.95, 2.05, M_TRIM)
    box(f"Baseboard{s}", *X(XI, XI - 0.015), 0, YL, 0.0, 0.09, M_TRIM)
    # fascia + soffit
    xe = s * (HW + EAVE)
    box(f"Fascia{s}", *X(HW + EAVE, HW + EAVE + 0.025), -0.05, YL + 0.45, ZCT(xe) - 0.12, ZCT(xe) + 0.07, M_TRIM)
    box(f"Soffit{s}", *X(HW, HW + EAVE), -0.05, YL + 0.45, ZCT(xe) - 0.13, ZCT(xe) - 0.11, M_TRIM)
for s in (-1, 1): ext_wall(s)
# partition (non-bearing) in the middle: studs, double top plate, drywall both faces
for k in range(25):
    yy = 0.0 + 0.406 * k
    if yy > YL - 0.04: break
    box(f"PartStud{k}", -0.0445, 0.0445, yy, yy + 0.038, 0.038, ZT - 0.076, M_FRAMING)
box("PartTopPlate", -0.0445, 0.0445, 0, YL, ZT - 0.076, ZT, M_FRAMING, bevel=0.002)
box("PartSolePlate", -0.0445, 0.0445, 0, YL, 0.0, 0.038, M_FRAMING)
PART_L = box("PartDrywallL", -0.057, -0.0445, 0, YL, 0.0, ZT - 0.0127, M_PART)
PART_R = box("PartDrywallR", 0.0445, 0.057, 0, YL, 0.0, ZT - 0.0127, M_PART)
for s in (-1, 1): box(f"PartBase{s}", min(s * 0.057, s * 0.072), max(s * 0.057, s * 0.072), 0, YL, 0.0, 0.09, M_TRIM)
# back wall (gable end) inside + gable triangle
box("BackWallDry", -XI, XI, YL - 0.0127, YL, 0.0, ZT - 0.0127, M_PAINT)
box("BackWallFrame", -HW, HW, YL, YL + 0.17, -0.02, ZT, M_SIDING)
for s in (-1, 1):
    box(f"BackWin{s}", min(s * 1.4, s * 2.6), max(s * 1.4, s * 2.6), YL - 0.02, YL - 0.012, 0.95, 2.05, M_WIN)
GABLE = prism_xz("GableEnd", [(-HW - 0.02, ZT), (HW + 0.02, ZT), (HW + 0.02, ZTOP(HW)), (0.0, ZTOP(0.0)), (-HW - 0.02, ZTOP(HW))], YL + 0.04, YL + 0.06, M_SHEATH)
uplift(GABLE, RT)
# floor, floor system, crawl space, foundation, soil
box("Floor", -XI, XI, 0, YL, -0.02, 0.0, M_FLOOR)
box("Subfloor", -HW, HW, 0, YL, -0.04, -0.02, M_SHEATH)
box("FloorJoists", -HW + 0.03, HW - 0.03, 0, YL, -0.28, -0.04, M_FRAMING)
box("RimJoistL", -HW + 0.03, -HW + 0.07, 0, YL, -0.28, -0.04, M_FRAMING)
for s in (-1, 1):
    box(f"FoundWall{s}", min(s * HW, s * (HW - 0.2)), max(s * HW, s * (HW - 0.2)), 0, YL + 0.17, -1.1, -0.28, M_CONC)
    box(f"Footing{s}", min(s * (HW + 0.1), s * (HW - 0.3)), max(s * (HW + 0.1), s * (HW - 0.3)), 0, YL + 0.17, -1.35, -1.1, M_CONC)
box("CrawlGravel", -HW + 0.2, HW - 0.2, 0, YL, -1.1, -0.95, M_GRAVEL)
box("CrawlDark", -HW + 0.2, HW - 0.2, YL - 0.05, YL, -0.95, -0.28, M_BACKDROP)
box("SoilBelow", -60, 60, 0, 90, -6.0, -1.35, M_SOIL)
for s in (-1, 1):
    box(f"SoilSide{s}", min(s * HW, s * 60), max(s * HW, s * 60), 0, 90, -1.35, -0.34, M_SOIL)
box("SoilBack", -HW, HW, YL + 0.17, 90, -1.35, -0.34, M_SOIL)
box("PitFloor", -300, 300, -300, 0, -6.3, -6.0, M_BACKDROP)
# ground cover: snow (winter) / lawn (summer), with a cut face at y = 0
SNOWG, GRASSG = [], []
for s in (-1, 1):
    SNOWG.append(solid_grid(f"SnowGround{s}", min(s * (HW + 0.01), s * 40), max(s * (HW + 0.01), s * 40), 0, 40, 40, 30,
                            lambda x, y: -0.34, lambda x, y: -0.16 + 0.05 * MN.noise(Vector((x * 0.7, y * 0.7, 0.3))) + 0.08 * clamp01(1 - (abs(x) - HW) / 0.6),
                            M_SNOWG))
    GRASSG.append(box(f"Lawn{s}", min(s * HW, s * 40), max(s * HW, s * 40), 0, 40, -0.34, -0.3, M_GRASS))
SNOWG.append(solid_grid("SnowBack", -HW - 0.01, HW + 0.01, YL + 0.17, 40, 10, 30, lambda x, y: -0.34, lambda x, y: -0.16 + 0.05 * MN.noise(Vector((x * 0.7, y * 0.7, 0.9))), M_SNOWG))
GRASSG.append(box("LawnBack", -HW, HW, YL + 0.17, 40, -0.34, -0.3, M_GRASS))
SNOWG.append(grid_hf("FarSnow", -400, 400, 40, 400, 20.0, lambda x, y: -0.2 + 0.6 * MN.noise(Vector((x / 80, y / 80, 0.3))) * clamp01((y - 40) / 60), M_SNOWG))
SNOWG.append(box("FarSnowW", -400, -40, 0, 40, -6, -0.2, M_SNOWG)); SNOWG.append(box("FarSnowE", 40, 400, 0, 40, -6, -0.2, M_SNOWG))
GRASSG.append(grid_hf("FarLawn", -400, 400, 40, 400, 20.0, lambda x, y: -0.15 + 0.6 * MN.noise(Vector((x / 80, y / 80, 0.3))) * clamp01((y - 40) / 60), M_GRASS))
GRASSG.append(box("FarLawnW", -400, -40, 0, 40, -6, -0.15, M_GRASS)); GRASSG.append(box("FarLawnE", 40, 400, 0, 40, -6, -0.15, M_GRASS))
SUMMER_W = [(B14, B16)]
WINTER_W = [(0, B14), (B16, DUR)]
for o in SNOWG: windows(o, WINTER_W)
for o in GRASSG: windows(o, SUMMER_W)
# ---------- ceiling drywall (bows with the bottom chords; split at the partition) ----------
CEIL = []
for s in (-1, 1):
    xs = [s * (0.057 + 0.02 * i) for i in range(10)] + [s * (0.25 + (XI - 0.25) * i / 16) for i in range(17)]
    bm = bmesh.new(); rows = []
    for yy in (0.0, YL - 0.0127):
        rows.append([bm.verts.new((x, yy, ZT - 0.0127)) for x in xs])
    for i in range(len(xs) - 1):
        f = bm.faces.new([rows[0][i], rows[0][i + 1], rows[1][i + 1], rows[1][i]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        if f.normal.z < 0: f.normal_flip()
    o = mesh_obj(f"Ceiling{s}", bm, M_CEIL)
    sd = o.modifiers.new("Thick", "SOLIDIFY"); sd.thickness = 0.0127; sd.offset = 1.0
    uplift(o, RB); CEIL.append(o)
    windows(o, [(0, B5), (B6 - 0.05, DUR)])
# ---------- insulation: deep blown-in layer over the ceiling (bottom chords buried), fluff scatter ----------
INSP = empty("InsulationGrow", (0, 0, ZT))
def ins_scale(t):
    if B5 <= t < T_INS0: return 0.02
    if T_INS0 <= t < T_INS1 + 0.01: return max(0.02, ease((t - T_INS0) / (T_INS1 - T_INS0)))
    return 1.0
bake_scale(INSP, lambda t: (1.0, 1.0, ins_scale(t)))
INS_TOP = lambda x, y: 0.31 + 0.05 * MN.noise(Vector((x * 1.6, y * 1.6, 0.2))) + 0.02 * MN.noise(Vector((x * 7, y * 7, 1.1)))
INS = solid_grid("Insulation", -XI + 0.02, XI - 0.02, 0.07, YL - 0.05, 42, 40, lambda x, y: 0.0, INS_TOP, M_INS)
INSC = top_grid("InsulationFluffCard", -XI + 0.05, XI - 0.05, 0.1, YL - 0.08, 42, 40, lambda x, y: INS_TOP(x, y) - 0.02, M_INVIS)
for o_ in (INS, INSC):
    o_.parent = INSP; o_.matrix_parent_inverse = Matrix.Identity(4)
    add_key(o_, lambda x, p: RB(x)); bake_scalar(o_.data.shape_keys, 'key_blocks["Uplift"].value', UA)
FLUFF = sphere("FluffSrc", 0.06, M_FLUFF, (0, 0, -20000), sub=2, lump=0.45, seed=3); FLUFF.scale = (1.0, 1.0, 0.55)
_fl = fx.scatter(INSC, FLUFF, density=0.0, scale_min=0.4, scale_max=1.2, seed=7)
if _fl:
    _fn = next(n for n in _fl.node_group.nodes if n.bl_idname == "GeometryNodeDistributePointsOnFaces")
    bake_socket(_fl.node_group, _fn.inputs["Density"], [0.0 if (B5 <= t < T_INS0) else 45.0 * (ins_scale(t) if T_INS0 <= t < T_INS1 else 1.0) for t in TS])
windows(INS, [(0, B5), (T_INS0, DUR)]); windows(INSC, [(0, B5), (T_INS0, DUR)])
# ---------- roof covering: sheathing, shingles, snow (deforms with the top chords; drops in on beat 5) ----------
ROOF = empty("RoofCover")
bake_loc(ROOF, lambda t: (0, 0, (2.5 - fall(t, T_ROOF - 0.45, 2.5, 0.45)) if B5 <= t < B6 else 0.0))
def roof_slab(name, s, th0, th1, m_, y0=-0.02, y1=YL + 0.45):
    xs = [s * (HW + EAVE), s * HW, s * HW / 2, 0.0]
    poly = [(x, ZTOP(x) + th0 / COS) for x in xs] + [(x, ZTOP(x) + th1 / COS) for x in reversed(xs)]
    o = prism_xz(name, poly, y0, y1, m_); o.parent = ROOF; o.matrix_parent_inverse = Matrix.Identity(4)
    return uplift(o, RT)
ROOFS = []
for s in (-1, 1):
    ROOFS.append(roof_slab(f"Sheathing{s}", s, 0.0, 0.012, M_SHEATH))
    ROOFS.append(roof_slab(f"Shingles{s}", s, 0.012, 0.026, M_SHING))
RIDGE = box("RidgeCap", -0.12, 0.12, -0.02, YL + 0.45, ZTOP(0) + 0.0, ZTOP(0) + 0.04, M_SHING); RIDGE.parent = ROOF
add_key(RIDGE, lambda x, p: AP); bake_scalar(RIDGE.data.shape_keys, 'key_blocks["Uplift"].value', UA)
ROOF_SNOW = []
for s in (-1, 1):
    x0, x1 = sorted((s * (HW + EAVE - 0.05), s * 0.15))
    def zb(x, y): return ZTOP(x) + 0.024 / COS
    def zt_(x, y, s=s):
        edge = clamp01((HW + EAVE - abs(x)) / 0.25) * clamp01((abs(x) - 0.1) / 0.3)
        return zb(x, y) + (0.05 + 0.13 * edge + 0.03 * MN.noise(Vector((x * 2.2, y * 2.2, 0.5 + s))))
    o = solid_grid(f"RoofSnow{s}", x0, x1, -0.02, YL + 0.42, 30, 40, zb, zt_, M_SNOW)
    o.parent = ROOF; o.matrix_parent_inverse = Matrix.Identity(4)
    uplift(o, RT); windows(o, WINTER_W); ROOF_SNOW.append(o)
# ---------- rooms: rug, sofa, bed, floor lamps ----------
box("RugL", -3.2, -0.8, 3.0, 7.0, 0.0, 0.012, M_RUG)
box("SofaBase", -3.3, -1.2, 8.6, 9.5, 0.0, 0.45, M_SOFA, bevel=0.04); box("SofaBack", -3.3, -1.2, 9.3, 9.75, 0.0, 0.85, M_SOFA, bevel=0.05)
for xx in (-3.4, -1.2): box(f"SofaArm{xx}", xx, xx + 0.2, 8.6, 9.75, 0.0, 0.62, M_SOFA, bevel=0.05)
box("BedFrame", 1.0, 3.0, 7.4, 9.8, 0.0, 0.42, M_FRAMING, bevel=0.02); box("BedLinen", 1.02, 2.98, 7.45, 9.5, 0.42, 0.6, M_BED, bevel=0.05)
box("Headboard", 1.0, 3.0, 9.75, 9.85, 0.0, 1.05, M_FRAMING, bevel=0.01)
for k, (lx, ly) in enumerate([(-3.6, 8.3), (3.5, 9.4)]):
    cyl(f"LampPole{k}", 0.015, 1.4, (lx, ly, 0.7), M_BLACK, seg=10)
    cyl(f"LampShade{k}", 0.16, 0.26, (lx, ly, 1.45), M_SHADE, seg=24, r2=0.11)
# ---------- outside: bushes with snow caps, pines, neighbours with lit windows ----------
for k, (bx, by) in enumerate([(-HW - 0.7, 2.0), (-HW - 0.8, 5.5), (HW + 0.7, 3.0), (HW + 0.75, 7.5)]):
    sphere(f"Bush{k}", 0.5, M_PINE, (bx, by, -0.05), sub=2, lump=0.3, seed=k)
    cap = sphere(f"BushSnow{k}", 0.42, M_SNOW, (bx, by, 0.16), sub=2, lump=0.25, seed=k + 10); cap.scale = (1.0, 1.0, 0.5); windows(cap, WINTER_W)
_pb = bmesh.new(); add_cyl(_pb, 0.18, 2.0, (0, 0, 1.0), seg=8, mi=0)
for k in range(4): add_cyl(_pb, 1.8 - 0.38 * k, 2.2, (0, 0, 2.2 + 1.3 * k), seg=10, mi=1, r2=0.0)
PINE = mesh_obj("PineSrc", _pb, [M_BARK, M_PINE])
def card(name, x0, x1, y0, y1, z):
    bm2 = bmesh.new(); v = [bm2.verts.new(p_) for p_ in [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]]; bm2.faces.new(v)
    return mesh_obj(name, bm2, M_INVIS)
fx.scatter(card("PineCardBack", -160, 160, 34, 220, -0.2), PINE, density=0.012, scale_min=0.8, scale_max=1.6, seed=5)
fx.scatter(card("PineCardSideL", -160, -16, 6, 34, -0.2), PINE, density=0.01, scale_min=0.8, scale_max=1.5, seed=6)
fx.scatter(card("PineCardSideR", 16, 160, 6, 34, -0.2), PINE, density=0.01, scale_min=0.8, scale_max=1.5, seed=8)
CLUMP = sphere("SnowClumpSrc", 0.12, M_SNOW, (0, 0, -20000), sub=2, lump=0.4, seed=2); CLUMP.scale = (1.0, 1.0, 0.45)
_cl = [fx.scatter(card(f"ClumpCard{s}", min(s * (HW + 0.3), s * 14), max(s * (HW + 0.3), s * 14), 0.3, 20, -0.17), CLUMP, density=1.2, scale_min=0.4, scale_max=1.3, seed=11 + s)
       for s in (-1, 1)]
for o in bpy.data.objects:
    if o.name.startswith("ClumpCard"): windows(o, WINTER_W)
def neighbour(tag, x0, x1, y0, y1, h=2.7):
    box(tag + "Walls", x0, x1, y0, y1, -0.3, h, M_SIDING)
    zr = h + (x1 - x0) / 2 * SL
    prism_xz(tag + "Gable", [(x0, h), (x1, h), ((x0 + x1) / 2, zr)], y0, y1, M_SIDING)
    prism_xz(tag + "Roof", [(x0 - 0.4, h - 0.17), (x0 - 0.4, h - 0.05), ((x0 + x1) / 2, zr + 0.17), (x1 + 0.4, h - 0.05), (x1 + 0.4, h - 0.17), ((x0 + x1) / 2, zr + 0.05)],
             y0 - 0.3, y1 + 0.3, M_SHING)
    sn = prism_xz(tag + "Snow", [(x0 - 0.38, h - 0.02), ((x0 + x1) / 2, zr + 0.2), (x1 + 0.38, h - 0.02), ((x0 + x1) / 2, zr + 0.32)], y0 - 0.28, y1 + 0.28, M_SNOW)
    windows(sn, WINTER_W)
    for k in range(3):
        xx = x0 + (x1 - x0) * (k + 0.6) / 3.6
        box(f"{tag}Win{k}", xx, xx + 1.0, y0 - 0.03, y0, 0.9, 2.0, M_WARMWIN)
neighbour("NbrL", -26.0, -15.0, 22.0, 31.0); neighbour("NbrR", 14.0, 25.0, 24.0, 33.0); neighbour("NbrC", -6.0, 6.0, 40.0, 49.0, 2.9)
# ---------- graphics in 3D: bearing pads (gold), arrows (warm in / cold out), measuring line ----------
for s in (-1, 1):
    pad = box(f"BearingGlow{s}", min(s * (HW - 0.02), s * (HW - 0.19)), max(s * (HW - 0.02), s * (HW - 0.19)), -0.012, 0.0, ZT - 0.08, ZT + 0.0, M_GOLDE)
    no_shadow(pad); windows(pad, [(T_BEAR - 0.05, B6)])
def arrow_mesh(name, m_, L=0.5, r=0.07, shaft=0.022):
    bm = bmesh.new(); add_cyl(bm, r, 0.22, (0, 0, L / 2 - 0.11), seg=16, r2=0.0); add_cyl(bm, shaft, L - 0.22, (0, 0, (L - 0.22) / 2 - L / 2), seg=10)
    o = mesh_obj(name, bm, m_); no_shadow(o); return o
ARROWS = []
for s in (-1, 1):                                                     # bottom chord: arrows point inward (shrinks)
    a = arrow_mesh(f"ShrinkArrow{s}", M_ORANGE); a.rotation_euler = (0, -s * math.pi / 2, 0)
    x0 = s * 1.5
    bake_loc(a, lambda t, x0=x0, s=s: (x0 - s * 0.25 * ease(((t - T_SHRINK) % 1.0) / 0.8), -0.08, ZT + 0.3 + RB(x0) * u_A(t)))
    pop_in(a, T_SHRINK, B10, 0.25); ARROWS.append(a)
for s in (-1, 1):                                                     # top chords: arrows point outward along the chord (swells)
    dv = Vector((-s * COS, 0, 5.0 / 13.0)) * -1            # down-slope direction (toward the eave)
    nrm = Vector((s * 5.0 / 13.0, 0, COS))
    for k, (xc, sgn) in enumerate(((s * HW * 0.68, 1), (s * HW * 0.32, -1))):
        d = Vector((s, 0, -SL)).normalized() * sgn
        a = arrow_mesh(f"SwellArrow{s}{k}", M_CYANA, 0.45, 0.065)
        a.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
        p0 = Vector((xc, -0.08, ZCT(xc))) + nrm * 0.28
        bake_loc(a, lambda t, p0=p0, d=d, xc=xc: tuple(p0 + d * 0.2 * ease(((t - T_SWELL) % 1.0) / 0.8) + Vector((0, 0, RT(xc) * u_A(t)))))
        pop_in(a, T_SWELL, B10, 0.25); ARROWS.append(a)
MEAS = []
_mb = bmesh.new(); add_box(_mb, -0.012, 0.012, -0.01, 0.0, 0.0, 1.0)
MBAR = mesh_obj("MeasureBar", _mb, M_MEAS); no_shadow(MBAR); MBAR.location = (-0.3, -0.06, ZT)
bake_scale(MBAR, lambda t: (1.0, 1.0, max(0.001, RB(-0.3) * u_A(t))))
for k, zf in enumerate((0, 1)):
    tk = box(f"MeasureTick{k}", -0.38, -0.22, -0.07, -0.06, -0.008, 0.008, M_MEAS); no_shadow(tk)
    bake_loc(tk, lambda t, zf=zf: (0, 0, ZT + zf * RB(-0.3) * u_A(t)))
    MEAS.append(tk)
for o in [MBAR] + MEAS: windows(o, [(B11 - 0.05, B12)])
# ---------- rest outline (ghost of the summer truss) + the dark gap over the partition ----------
GHOST_ME = TRUSS_ME.copy(); GHOST_ME.name = "TrussGhostMesh"
_gh = bpy.data.objects.new("TrussGhost", GHOST_ME); CL.objects.link(_gh)
try: _gh.shape_key_clear()
except Exception as e: print("ghost key clear", e)
M_GHOST, _ = emat("GhostLine", (0.92, 0.96, 1.0), 2.2)
GHOST_ME.materials.clear(); GHOST_ME.materials.append(M_GHOST)
for p_ in GHOST_ME.polygons: p_.material_index = 0
_wm = _gh.modifiers.new("Wire", "WIREFRAME"); _wm.thickness = 0.014; _wm.use_replace = True
_gh.location = (0, -0.07, 0); no_shadow(_gh)
windows(_gh, [(c("long") - 0.05, B11)])
_vb = bmesh.new(); add_box(_vb, -0.0445, 0.0445, 0.0, YL, 0.0, 1.0)
VOID = mesh_obj("GapVoid", _vb, M_BACKDROP); VOID.location = (0, 0, ZT); no_shadow(VOID)
bake_scale(VOID, lambda t: (1.0, 1.0, max(0.001, RB(0.0) * u_A(t))))
M_CRACKR, B_CRACKR = emat("CrackEdge", RED, 0.0)
ramp_keys(B_CRACKR.inputs["Emission Strength"], [(0, 0.0), (1.2, 0.0), (2.2, 6.0), (B2, 4.0)])
for s in (-1, 1):
    ce = box(f"CrackEdge{s}", min(s * 0.057, s * 0.075), max(s * 0.057, s * 0.075), -0.012, 0.0, ZT - 0.03, ZT - 0.0127, M_CRACKR); no_shadow(ce)
    bake_loc(ce, lambda t: (0, 0, RB(0.06) * u_A(t))); windows(ce, [(0, B2)])
# ---------- particles (Set A): snow falling, heat rising from the rooms, damp specks into the top chords ----------
SNOWDOT = sphere("SnowDot", 0.5, M_SNOWDOT, (0, 0, -20000), sub=1)
_se = emitter("SnowEm", (0, 2.0, 9.0), 34.0, 26.0, rot=(math.pi, 0, 0))
_sm = fx.particles(_se, "rain", 1, FRAMES, count=16000)
tune(_sm, size=0.035, vel=0.55, grav=0.035, life=520, rnd=0.3, brown=0.25, inst=SNOWDOT, srand=0.5, drag=0.0)
if _sm: _sm.particle_system.settings.frame_start = -520
_se.show_instancer_for_render = False
windows_r(_se, [(0, B2), (B3, B4), (B5, B6), (B9, B12), (B16, B17), (B20, DUR)])
HEATDOT = sphere("HeatDot", 0.5, M_HEAT, (0, 0, -20000), sub=1)
_he = emitter("HeatEm", (0, 0.0, 1.5), 7.6, 0.5)
tune(fx.particles(_he, "dust", F(T_HEAT - 0.6), F(B9), count=900), size=0.03, vel=0.55, grav=-0.02, life=50, rnd=0.3, brown=0.3, inst=HEATDOT, srand=0.6)
_he.show_instancer_for_render = False
DAMPDOT = sphere("DampDot", 0.5, M_DAMP, (0, 0, -20000), sub=1)
for s in (-1, 1):
    _de = emitter(f"DampEm{s}", (s * 2.0, -0.04, ZCT(2.0) - 0.45), 2.6, 0.3)
    tune(fx.particles(_de, "dust", F(T_DAMP - 0.8), F(B10), count=240), size=0.02, vel=0.22, grav=-0.01, life=60, rnd=0.4, brown=0.15, inst=DAMPDOT, srand=0.5)
    _de.show_instancer_for_render = False

# =====================================================================================================
# SET B: corner macro at the partition (local origin = SB; x = 0 partition centre, section face y = 0, camera on -y / room side x < 0)
# =====================================================================================================
G = 0.055                                  # full gap (half an inch, shown about x4)
XC = -0.057                                # room-side drywall face of the partition
ZC = ZT - 0.0127                           # ceiling underside (rest)
Bb = lambda x, y, z: (SB.x + x, SB.y + y, SB.z + z)
def bx(name, x0, x1, y0, y1, z0, z1, m_, bevel=0.0):
    return box(name, SB.x + x0, SB.x + x1, SB.y + y0, SB.y + y1, SB.z + z0, SB.z + z1, m_, bevel=bevel)
GB = [g_B(t) for t in TS]; FB = [flex_B(t) for t in TS]
LIFTB = [G * g for g in GB]
EDGEB = [G * g * (1 - f) for g, f in zip(GB, FB)]
LIFT = empty("LiftB", (0, 0, 0))
bake_loc(LIFT, lambda t: (0, 0, G * g_B(t)))
def lifted(o): o.parent = LIFT; o.matrix_parent_inverse = Matrix.Identity(4); return o
# materials (Set B)
M_BPAINT = pbr("painted_plaster_wall", 1.6, 0.08, "BWallPaint", bright=1.05); grade(M_BPAINT, 0.4, 1.12, (1.0, 0.95, 0.87))
M_BPART = pbr("painted_plaster_wall", 1.6, 0.08, "BPartitionPaint", bright=1.05); grade(M_BPART, 0.4, 1.12, (1.0, 0.95, 0.87))
B_BPART = glow(M_BPART, CYAN, [(0, 0.0), (T_STAYS - 0.05, 0.0), (T_STAYS + 0.3, 0.35), (B14 - 0.2, 0.3), (B14, 0.0)])
M_BCEIL = pbr("painted_plaster_wall", 1.6, 0.05, "BCeilingPaint", bright=1.1); grade(M_BCEIL, 0.2, 1.18, (1.0, 0.98, 0.94))
XRK = [(0, 1.0), (T_XR12 - 0.02, 1.0), (T_XR12 + 0.35, 0.22), (B13 - 0.05, 0.22), (B13, 1.0), (B18 + 0.05, 1.0), (B18 + 0.4, 0.25), (T_XROFF, 0.25), (T_XROFF + 0.35, 1.0)]
xray(M_BCEIL, XRK)
ramp_keys(bsdf_of(M_BCEIL).inputs["Emission Strength"], [(t_, 0.0 if v > 0.9 else 0.35) for t_, v in XRK]); bsdf_of(M_BCEIL).inputs["Emission Color"].default_value = (*CYAN, 1)
M_BCHORD = lumber("BChord", 1.3); xray(M_BCHORD, [(t_, 1.0 if v > 0.9 else 0.45) for t_, v in XRK])
M_BFRAME = lumber("BFraming", 1.25)
M_TAPE, _ = mat("PaperTape", (0.93, 0.9, 0.84), 0.75); noise_bump(M_TAPE, 300.0, 0.08)
M_SCREW, B_SCREW = mat("ScrewGold", (0.9, 0.55, 0.12), 0.3, metallic=1.0, emit_rgb=(1.0, 0.62, 0.12)); B_SCREW.inputs["Emission Strength"].default_value = 2.4
M_CAULK, B_CAULK = mat("Caulk", (0.98, 0.98, 1.0), 0.12, emit_rgb=(0.9, 0.95, 1.0)); noise_bump(M_CAULK, 120.0, 0.05); B_CAULK.inputs["Emission Strength"].default_value = 0.35
M_TUBE, _ = mat("CartridgeTube", (0.9, 0.9, 0.88), 0.4)
M_GUNMET, _ = mat("GunSteel", (0.6, 0.62, 0.65), 0.3, metallic=1.0)
M_GUNGRIP, _ = mat("GunGrip", (0.06, 0.06, 0.07), 0.55)
M_CLIP, _ = mat("ClipGalvanized", (0.72, 0.74, 0.76), 0.32, metallic=0.9); noise_bump(M_CLIP, 400.0, 0.08, ((0.6, 0.62, 0.64), (0.8, 0.82, 0.84)))
M_NAIL, _ = mat("NailHead", (0.55, 0.56, 0.58), 0.3, metallic=1.0)
M_BAND, B_BAND = emat("ScrewFreeBand", GOLD, 0.0)
ramp_keys(B_BAND.inputs["Emission Strength"], [(0, 0.0), (T_BAND - 0.05, 0.0), (T_BAND + 0.3, 5.0), (T_BEND0 - 0.2, 4.0), (T_BEND0 + 0.3, 1.5), (B19, 0.0)])
bsdf_of(M_BAND).inputs["Alpha"].default_value = 0.8
M_DUSTB, _ = mat("DrywallDust", (0.92, 0.9, 0.86), 1.0)
# room shell (floor, far walls, back wall), partition, top plate
bx("BFloor", -2.2, 2.2, 0, 4.2, -0.03, 0.0, M_FLOOR)
bx("BFarWallL", -2.2, -2.15, 0, 4.2, 0.0, ZC, M_BPAINT); bx("BFarWallR", 2.15, 2.2, 0, 4.2, 0.0, ZC, M_BPAINT)
bx("BBackWall", -2.2, 2.2, 4.0, 4.05, 0.0, ZC, M_BPAINT)
for k in range(11):
    yy = 0.406 * k
    if yy > 3.95: break
    bx(f"BStud{k}", -0.0445, 0.0445, yy, yy + 0.038, 0.038, ZT - 0.076, M_BFRAME)
bx("BTopPlate1", -0.0445, 0.0445, 0, 4.0, ZT - 0.076, ZT - 0.038, M_BFRAME, bevel=0.0015)
bx("BTopPlate2", -0.0445, 0.0445, 0, 4.0, ZT - 0.038, ZT, M_BFRAME, bevel=0.0015)
bx("BWallDryL", XC, -0.0445, 0, 4.0, 0.0, ZC, M_BPART)
bx("BCrackShadow", -0.0448, -0.0445, 0.002, 4.0, ZC - 0.002, ZT + 0.003, M_BACKDROP); bx("BWallDryR", 0.0445, 0.057, 0, 4.0, 0.0, ZC, M_BPAINT)
# ceiling drywall: lifted with the chords; "Flex" key holds the 16-inch band next to the wall down (beat 18 on)
def sstep(p): p = clamp01(p); return p * p * (3 - 2 * p)
def ceiling_grid(name, s, x_far, m_, z=ZC, thick=0.0127, y1=4.0):
    xf = [0.057 + 0.015 * i for i in range(40) if 0.057 + 0.015 * i < min(x_far, 0.57) - 1e-6]
    xs = [s * x for x in xf] + ([s * x_far] if x_far <= 0.57 else [s * (0.57 + (x_far - 0.57) * i / 10) for i in range(11)])
    bm = bmesh.new(); rows = [[bm.verts.new(Bb(x, yy, z)) for x in xs] for yy in (0.0, y1)]
    for i in range(len(xs) - 1): bm.faces.new([rows[0][i], rows[0][i + 1], rows[1][i + 1], rows[1][i]])
    for f in bm.faces:
        if f.normal.z < 0: f.normal_flip()
    o = mesh_obj(name, bm, m_); lifted(o)
    if thick:
        sd = o.modifiers.new("Thick", "SOLIDIFY"); sd.thickness = thick; sd.offset = 1.0
    o.shape_key_add(name="Basis", from_mix=False); k = o.shape_key_add(name="Flex", from_mix=False)
    for i, v in enumerate(o.data.vertices): k.data[i].co = v.co + Vector((0, 0, -G * (1 - sstep((abs(v.co.x) - 0.057) / 0.41))))
    bake_scalar(o.data.shape_keys, 'key_blocks["Flex"].value', [f * g for f, g in zip(FB, GB)])
    return o
CEILB = [ceiling_grid("BCeilingL", -1, 2.15, M_BCEIL), ceiling_grid("BCeilingR", 1, 2.15, M_BCEIL)]
BAND = ceiling_grid("BBand", -1, 0.467 + 0.0, M_BAND, z=ZC - 0.0012, thick=0.0, y1=3.2)
windows(BAND, [(T_BAND - 0.05, B19)])
# chords (lifted; the first one is flush with the section face), insulation above
CHORDS = []
for k in range(7):
    yy = 0.61 * k
    o = bx(f"BChord{k}", -2.15, 2.15, yy, yy + 0.038, ZT, ZT + 0.089, M_BCHORD, bevel=0.002); CHORDS.append(lifted(o))
BINS = solid_grid("BInsulation", -2.15, 2.15, 0.045, 4.0, 40, 36, lambda x, y: SB.z + ZT,
                  lambda x, y: SB.z + ZT + 0.3 + 0.04 * MN.noise(Vector((x * 3, y * 3, 0.4))) + 0.015 * MN.noise(Vector((x * 11, y * 11, 1.4))), M_INS)
lifted(BINS)
BINSC = top_grid("BInsulationCard", -2.1, 2.1, 0.06, 3.95, 40, 36,
                 lambda x, y: SB.z + ZT + 0.29 + 0.04 * MN.noise(Vector((x * 3, y * 3, 0.4))) + 0.015 * MN.noise(Vector((x * 11, y * 11, 1.4))), M_INVIS)
lifted(BINSC)
FLUFFB = sphere("FluffSrcB", 0.02, M_FLUFF, (0, 0, -20000), sub=2, lump=0.45, seed=4); FLUFFB.scale = (1.0, 1.0, 0.6)
fx.scatter(BINSC, FLUFFB, density=900.0, scale_min=0.5, scale_max=1.4, seed=9)
bx("BAtticDark", -4, 4, 6.0, 6.2, ZT - 1, ZT + 4, M_BACKDROP)
bx("BAtticRoof", -4, 4, -1.0, 6.2, ZT + 1.1, ZT + 1.15, M_BACKDROP)
# screws (x-ray): rows under every chord; the ones in the band next to the wall pop out on beat 18
SCREWS, BANDSCREWS = [], []
for k in range(6):
    yc = 0.61 * k + 0.019
    for xx in (-1.85, -1.55, -1.25, -0.95, -0.65, -0.35, -0.15, 0.15, 0.35, 0.65, 0.95, 1.25, 1.55, 1.85):
        bm = bmesh.new(); add_cyl(bm, 0.0042, 0.05, (0, 0, 0.025), seg=8); add_cyl(bm, 0.009, 0.003, (0, 0, 0.0012), seg=12, r2=0.004)
        o = mesh_obj(f"Screw{k}_{xx}", bm, M_SCREW); o.location = Bb(xx, yc, ZC - 0.0006); o.parent = LIFT; o.matrix_parent_inverse = Matrix.Identity(4)
        SCREWS.append(o)
        if abs(xx) < 0.467: BANDSCREWS.append((o, xx, k))
SCREW_POP = {}
for (o, xx, k) in BANDSCREWS:
    tp = POPS[min(len(POPS) - 1, k)] + (0.05 if xx > 0 else 0.0) + (0.03 if abs(xx) > 0.2 else 0.0)
    SCREW_POP[o.name] = tp
    x0, y0, z0 = o.location
    bake_loc(o, lambda t, x0=x0, y0=y0, z0=z0, tp=tp: (x0, y0, z0 - (0.07 * ease((t - tp) / 0.35) if t >= B18 else 0.0)))
    bake_rot(o, lambda t, tp=tp: (0, 0, (9.0 * ease((t - tp) / 0.35)) if t >= B18 else 0.0))
    bake_scale(o, lambda t, tp=tp: (max(0.01, 1 - ease((t - tp - 0.2) / 0.25)),) * 3 if t >= B18 else (1, 1, 1))
for o in SCREWS: windows(o, [(B12, B13), (B18, T_XROFF + 0.3)])
# paper tape in the room-side corner: wall leg stays, ceiling leg rides the ceiling edge (tears on the corner line)
TAPE_W = bx("TapeWall", XC - 0.0007, XC, 0, 4.0, ZC - 0.052, ZC, M_TAPE)
TAPE_C = bx("TapeCeiling", XC - 0.052, XC, 0, 4.0, ZC - 0.0007, ZC, M_TAPE)
bake_loc(TAPE_C, lambda t: (0, 0, G * g_B(t) * (1 - flex_B(t))))
# torn paper fibres hanging from the ceiling leg (visible once torn)
_fb = bmesh.new(); RSB = random.Random(1381)
for k in range(70):
    yy = RSB.uniform(0.05, 3.9); L_ = RSB.uniform(0.002, 0.009); wd = RSB.uniform(0.0015, 0.004)
    add_box(_fb, SB.x + XC - 0.0009, SB.x + XC - 0.0003, SB.y + yy, SB.y + yy + wd, SB.z + ZC - L_, SB.z + ZC)
FIBRES = mesh_obj("TapeFibres", _fb, M_TAPE)
FIBRES.parent = TAPE_C; FIBRES.matrix_parent_inverse = Matrix.Identity(4); FIBRES.location = (0, 0, 0)
_fw = bmesh.new()
for k in range(70):
    yy = RSB.uniform(0.05, 3.9); L_ = RSB.uniform(0.002, 0.008); wd = RSB.uniform(0.0015, 0.004)
    add_box(_fw, SB.x + XC - 0.0009, SB.x + XC - 0.0003, SB.y + yy, SB.y + yy + wd, SB.z + ZC, SB.z + ZC + L_)
FIBRES_W = mesh_obj("TapeFibresWall", _fw, M_TAPE)
TORN = [(T_TEAR0 + 0.1, B3), (B4, B5), (T_RISE + 0.15, B14), (T_CT16 - 0.1, B18)]
windows(FIBRES, TORN); windows(FIBRES_W, TORN)
# caulk bead: wall half (stays) + ceiling half (rides the edge) + the stretching web between them
YB0, YB1 = 0.1, 1.6
CK_LOW = curve_obj("CaulkLow", [Bb(XC - 0.0035, YB0, ZC - 0.004), Bb(XC - 0.0035, YB1, ZC - 0.004)], 0.0062, M_CAULK)
CK_HIGH = curve_obj("CaulkHigh", [Bb(XC - 0.0035, YB0, ZC + 0.002), Bb(XC - 0.0035, YB1, ZC + 0.002)], 0.0062, M_CAULK)
CK_HIGH.parent = TAPE_C; CK_HIGH.matrix_parent_inverse = Matrix.Identity(4)
for o in (CK_LOW, CK_HIGH):
    try: o.data.bevel_factor_mapping_end = "SPLINE"
    except Exception: pass
fill_f = lambda t: ease((t - T_FILL0) / (T_FILL1 - T_FILL0)) if t < B12 else 1.0
bake_scalar(CK_LOW.data, "bevel_factor_end", [max(0.001, fill_f(t)) for t in TS])
bake_scalar(CK_HIGH.data, "bevel_factor_end", [max(0.001, fill_f(t)) for t in TS])
_wb = bmesh.new(); add_box(_wb, -0.0045, 0.0045, 0.0, YB1 - YB0, 0.0, 1.0)
WEB = mesh_obj("CaulkWeb", _wb, M_CAULK)
def web_state(t):
    gap = G * g_B(t) * (1 - flex_B(t)) + 0.006
    t_str = T_CT4 if t < B12 else T_CT16
    neck = 1.0 - 0.7 * clamp01((gap - 0.024) / (G * 0.62 + 0.006 - 0.024 + 1e-6))
    return (XC - 0.0045, YB0, ZC - 0.004), (max(0.05, neck), max(0.001, fill_f(t)), gap)
bake_loc(WEB, lambda t: Bb(*web_state(t)[0])); bake_scale(WEB, lambda t: web_state(t)[1])
windows(CK_LOW, [(T_FILL0 - 0.05, B5), (B16, B18)]); windows(CK_HIGH, [(T_FILL0 - 0.05, B5), (B16, B18)])
windows(WEB, [(T_FILL0 - 0.05, T_CT4), (B16, T_CT16)])
# the caulk gun (floats on its own: no hands, no brand). Local +Z = nozzle direction.
def make_gun():
    bm = bmesh.new()
    add_cyl(bm, 0.025, 0.205, (0, 0, -0.1), seg=24, mi=0)                       # cartridge
    add_cyl(bm, 0.012, 0.03, (0, 0, 0.018), seg=16, mi=0, r2=0.008)              # shoulder
    add_cyl(bm, 0.0075, 0.075, (0, 0, 0.07), seg=12, mi=0, r2=0.0022)            # nozzle
    for zz in (-0.205, -0.003):
        add_cyl(bm, 0.028, 0.008, (0, 0, zz), seg=24, mi=1)                      # cradle rings
    for a in (0.0, math.pi):
        add_seg(bm, (0.027 * math.cos(a), 0.027 * math.sin(a) * 0 + 0.0, -0.205), (0.027 * math.cos(a), 0, -0.003), 0.003, seg=6, mi=1)
    add_seg(bm, (0, 0, -0.205), (0, 0, -0.34), 0.0035, seg=8, mi=1)              # plunger rod
    add_cyl(bm, 0.02, 0.006, (0, 0, -0.205 + 0.004), seg=16, mi=1)               # plunger disc
    add_seg(bm, (0, 0, -0.34), (-0.025, 0, -0.355), 0.0035, seg=8, mi=1)         # rod hook
    add_box(bm, -0.075, -0.026, -0.012, 0.012, -0.235, -0.205, 2)                # handle
    add_box(bm, -0.065, -0.03, -0.008, 0.008, -0.2, -0.185, 1)                   # trigger
    o = mesh_obj("CaulkGun", bm, [M_TUBE, M_GUNMET, M_GUNGRIP])
    for p_ in o.data.polygons: p_.use_smooth = True
    return o
GUN = make_gun(); GUN.scale = (1.35, 1.35, 1.35)
GUN_DIR = Vector((0.45, -0.2, 0.87)).normalized()
GUN_ROT = GUN_DIR.to_track_quat("Z", "Y").to_euler()
def gun_state(t):
    tip_y = YB0 + (YB1 - YB0) * fill_f(t) if t >= T_FILL0 else YB0
    tip = Vector(Bb(XC - 0.006, tip_y, ZC - 0.004))
    base = tip - GUN_DIR * 0.075 * 1.35
    if t < T_FILL0:
        u = ease((t - T_GUNIN) / (T_FILL0 - T_GUNIN))
        return base - GUN_DIR * 0.35 * (1 - u) + Vector((0, 0, -0.1)) * (1 - u) + Vector((0, 0, 0.003 * math.sin(6 * t)))
    if t < T_FILL1: return base
    u = ease((t - T_FILL1) / 0.6)
    return base - GUN_DIR * 0.4 * u + Vector((0, 0, -0.15)) * u
bake_loc(GUN, lambda t: tuple(gun_state(t))); GUN.rotation_euler = GUN_ROT
windows(GUN, [(T_GUNIN, min(B5, T_FILL1 + 0.7))])
# the slotted truss clip (beat 19): plate on the section face over the top plate; the nail head rides the chord inside the slot
CLIPO = []
for nm, (x0, x1, z0, z1) in {"ClipLow": (-0.034, 0.034, ZT - 0.068, ZT - 0.002), "ClipSideL": (-0.034, -0.007, ZT - 0.002, ZT + 0.075),
                             "ClipSideR": (0.007, 0.034, ZT - 0.002, ZT + 0.075), "ClipTop": (-0.034, 0.034, ZT + 0.075, ZT + 0.085)}.items():
    CLIPO.append(bx(nm, x0, x1, -0.0022, -0.0006, z0, z1, M_CLIP, bevel=0.0006))
for s in (-1, 1): CLIPO.append(bx(f"ClipLip{s}", min(s * 0.034, s * 0.037), max(s * 0.034, s * 0.037), -0.014, -0.0006, ZT - 0.068, ZT + 0.085, M_CLIP))
for k, (nx_, nz_) in enumerate(((-0.018, ZT - 0.045), (0.018, ZT - 0.045), (-0.018, ZT - 0.02), (0.018, ZT - 0.02))):
    CLIPO.append(cyl(f"ClipNail{k}", 0.0042, 0.002, Bb(nx_, -0.0032, nz_), M_NAIL, seg=14, axis="Y"))
NAIL = cyl("SlotNail", 0.0052, 0.0025, Bb(0, -0.0035, ZT + 0.012), M_NAIL, seg=14, axis="Y"); NAIL.parent = LIFT; NAIL.matrix_parent_inverse = Matrix.Identity(4)
CLIPO.append(NAIL)
for o in CLIPO: windows(o, [(B19 - 0.05, DUR)])
# drywall chips (rigid): tiny flakes of paint/mud that break off at the corner on the two big tears
CHIPS = []
RC = random.Random(77)
for batch, (t_rel, win) in enumerate([(T_TEAR0 + 0.12, (B2, B3)), (T_CT16 + 0.02, (B16, B18))]):
    for k in range(12):
        n = RC.randint(5, 7); rr = [RC.uniform(0.004, 0.011) for _ in range(n)]
        poly = [(rr[i] * math.cos(2 * math.pi * i / n), rr[i] * math.sin(2 * math.pi * i / n)) for i in range(n)]
        bm = bmesh.new(); A_ = [bm.verts.new((0, p[0], p[1])) for p in poly]; B_ = [bm.verts.new((-0.0025, p[0], p[1])) for p in poly]
        bm.faces.new(A_); bm.faces.new(B_[::-1])
        for i in range(n): bm.faces.new([A_[i], A_[(i + 1) % n], B_[(i + 1) % n], B_[i]])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        o = mesh_obj(f"Chip{batch}_{k}", bm, M_BPAINT)
        o.location = Bb(XC - 0.0016, RC.uniform(0.15, 1.7), ZC - RC.uniform(0.004, 0.02))
        CHIPS.append((o, t_rel + RC.uniform(0.0, 0.35))); windows_r(o, [win])
# dust at the corner on each tear
DUSTDOT = sphere("DustDot", 0.5, M_DUSTB, (0, 0, -20000), sub=1)
for k, (t0_, t1_) in enumerate([(T_TEAR0, T_TEAR0 + 0.7), (T_RISE + 0.1, T_RISE + 0.8), (T_CT16 - 0.05, T_CT16 + 0.6), (T_CT4 - 0.05, T_CT4 + 0.4)]):
    e = emitter(f"CornerDustEm{k}", Bb(XC - 0.004, 0.95, ZC - 0.003), 0.008, 1.7, rot=(0, -math.pi / 2, 0))
    tune(fx.particles(e, "dust", F(t0_), F(t1_), count=260), size=0.0022, vel=0.12, grav=0.25, life=45, rnd=0.8, brown=0.08, inst=DUSTDOT, srand=0.7, drag=0.4)
    e.show_instancer_for_render = False

# =====================================================================================================
# rigid bodies: the drywall chips (Set B), one baked cache
# =====================================================================================================
B_FLOOR = bx("BFloorCollider", -2.2, 2.2, 0, 4.2, -0.03, 0.0, M_INVIS); B_FLOOR.hide_render = True
B_WALLC = bx("BWallCollider", XC, -0.0445, 0, 4.0, 0.0, ZC, M_INVIS); B_WALLC.hide_render = True
ACT = [o for o, _ in CHIPS]
for o_ in ACT + [B_FLOOR, B_WALLC]: o_.hide_viewport = False; o_.hide_set(False)
fx.rigid(ACT, passive=[B_FLOOR, B_WALLC], mass=0.002, friction=0.5, bounce=0.1)
for o_ in ACT:
    if o_.rigid_body:
        o_.rigid_body.collision_shape = "CONVEX_HULL"; o_.rigid_body.use_margin = True; o_.rigid_body.collision_margin = 0.0005
        o_.rigid_body.linear_damping = 0.35; o_.rigid_body.angular_damping = 0.3
for o_ in (B_FLOOR, B_WALLC):
    if o_.rigid_body: o_.rigid_body.collision_shape = "BOX"; o_.rigid_body.use_margin = True; o_.rigid_body.collision_margin = 0.0005
def hold_until(o, t_):
    if not o.rigid_body: return
    o.rigid_body.kinematic = True; o.keyframe_insert("rigid_body.kinematic", frame=1); o.keyframe_insert("rigid_body.kinematic", frame=F(t_))
    o.rigid_body.kinematic = False; o.keyframe_insert("rigid_body.kinematic", frame=F(t_) + 1)
for o_, tr_ in CHIPS: hold_until(o_, tr_)
try:
    rw = scene.rigidbody_world; rw.substeps_per_frame = 10; rw.solver_iterations = 12
except Exception as e: print("[fx] rigid world tune skipped", e)

# =====================================================================================================
# world (winter night sky / summer day sky, mixed per frame) + moon/sun + lights
# =====================================================================================================
fx.hdri("snowy_field", strength=0.4)
WN = scene.world.node_tree
_bg1 = next(n for n in WN.nodes if n.type == "BACKGROUND"); _map = next((n for n in WN.nodes if n.type == "MAPPING"), None)
_out = next(n for n in WN.nodes if n.type == "OUTPUT_WORLD"); _tc = next((n for n in WN.nodes if n.type == "TEX_COORD"), None)
if _tc is None: _tc = WN.nodes.new("ShaderNodeTexCoord")
def env_bg(hid):
    p = os.path.join(HERE, "..", "..", "pipeline3d", "assets", "polyhaven", hid, hid + ".hdr")
    if not os.path.isfile(p): print(f"[fx] hdri {hid} skipped: missing"); return None, None
    mp = WN.nodes.new("ShaderNodeMapping"); WN.links.new(_tc.outputs["Generated"], mp.inputs["Vector"])
    en = WN.nodes.new("ShaderNodeTexEnvironment"); en.image = bpy.data.images.load(p, check_existing=True); WN.links.new(mp.outputs["Vector"], en.inputs["Vector"])
    bg = WN.nodes.new("ShaderNodeBackground"); WN.links.new(en.outputs["Color"], bg.inputs["Color"]); print(f"[fx] hdri {hid} (summer, mixed per frame)")
    return mp, bg
_map2, _bg2 = env_bg("kloofendal_48d_partly_cloudy_puresky")
MIX = None
if _bg2 and _bg1.outputs["Background"].links:
    MIX = WN.nodes.new("ShaderNodeMixShader"); WN.links.new(_bg1.outputs["Background"], MIX.inputs[1]); WN.links.new(_bg2.outputs["Background"], MIX.inputs[2])
    WN.links.new(MIX.outputs["Shader"], _out.inputs["Surface"])
def world_state(t):
    """(summer mix, winter strength, summer strength)"""
    if set_at(t) == "B": return (0.0, 0.05, 0.0)
    if summer(t): return (1.0, 0.0, 1.0)
    if t >= B20: return (0.0, 0.4 + 0.25 * ease((t - B20) / 2.5), 0.0)
    return (0.0, 0.4, 0.0)
WSx = [world_state(t) for t in TS]
if _map: bake_socket(WN, _map.inputs["Rotation"], [math.radians(150.0)] * FRAMES, index=2)
bake_socket(WN, _bg1.inputs["Strength"], [s[1] for s in WSx])
if MIX:
    bake_socket(WN, MIX.inputs["Fac"], [s[0] for s in WSx])
    bake_socket(WN, _map2.inputs["Rotation"], [math.radians(-20.0)] * FRAMES, index=2)
    bake_socket(WN, _bg2.inputs["Strength"], [s[2] for s in WSx])
sun_d = bpy.data.lights.new("SunMoon", "SUN"); sun_d.angle = math.radians(1.0)
SUN = bpy.data.objects.new("SunMoon", sun_d); scene.collection.objects.link(SUN)
SUN.rotation_euler = (math.radians(50.0), 0, math.radians(-35.0))
bake_scalar(sun_d, "energy", [(4.0 if summer(t) else 0.35) if set_at(t) == "A" else 0.0 for t in TS])
sun_d.color = (0.75, 0.85, 1.0)
def area(name, loc, size, energy, rgb=(1, 1, 1), target=None):
    d_ = bpy.data.lights.new(name, "AREA"); d_.size = size; d_.energy = energy; d_.color = rgb
    o = bpy.data.objects.new(name, d_); scene.collection.objects.link(o); o.location = loc
    if target: o.rotation_euler = (Vector(target) - o.location).to_track_quat("-Z", "Y").to_euler()
    return o, d_
def plight(name, loc, energy, rgb, radius=0.05):
    d_ = bpy.data.lights.new(name, "POINT"); d_.energy = energy; d_.color = rgb; d_.shadow_soft_size = radius
    o = bpy.data.objects.new(name, d_); scene.collection.objects.link(o); o.location = loc; return o, d_
_, FILL_A = area("SectionFill", (-3, -14, 5), 14, 0.0, (0.85, 0.9, 1.0), (0, 0, 2.2))
bake_scalar(FILL_A, "energy", [(2500.0 if summer(t) else 3200.0) if set_at(t) == "A" else 0.0 for t in TS])
for k, (lx, ly) in enumerate([(-2.2, 3.0), (2.2, 3.0), (-2.2, 7.5), (2.2, 7.5)]):
    plight(f"RoomLight{k}", (lx, ly, 1.7), 180.0, (1.0, 0.72, 0.42), 0.3)
for k, (lx, ly) in enumerate([(-3.6, 8.3), (3.5, 9.4)]): plight(f"LampLight{k}", (lx, ly, 1.42), 60.0, (1.0, 0.7, 0.4), 0.1)
area("AtticWarm", (0, 1.5, 3.2), 3.0, 260.0, (1.0, 0.78, 0.55), (0, 4, 2.6))
area("AtticRim", (0, -1.2, 4.6), 4.0, 300.0, (0.75, 0.85, 1.0), (0, 1, 3.0))
plight("BRoomLight", Bb(-1.3, 1.6, 1.5), 45.0, (1.0, 0.74, 0.46), 0.25)
area("BFill", Bb(-1.5, -1.4, 1.2), 1.5, 60.0, (1.0, 0.94, 0.86), Bb(-0.1, 0.5, 2.4))
area("BAtticKey", Bb(-0.6, -0.9, 3.4), 1.2, 40.0, (1.0, 0.85, 0.65), Bb(0, 0.3, 2.5))
area("BClipKey", Bb(-0.3, -0.6, 2.7), 0.4, 6.0, (1.0, 0.96, 0.9), Bb(0, 0, 2.45))
fx.glare(threshold=1.0, strength=0.4, size=7)
for o_ in scene.objects:
    if o_.type == "LIGHT" and o_.data.type != "SUN":
        try: o_.visible_camera = False; o_.visible_glossy = False
        except Exception: pass

# =====================================================================================================
# camera (shots: (t, loc, target, lens[, "cut"])); rotation baked so the label projection is exact
# =====================================================================================================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
cam_d.clip_start = 0.01; cam_d.clip_end = 3000; cam_d.sensor_fit = "AUTO"; cam_d.sensor_width = 36.0
SHOTS = [
    (0.0, (-1.4, -8.4, 1.75), (0.0, 2.0, 2.75), 20, "cut"),                                 # 1 hook: night section, the roof heaves
    (B2 - 0.02, (-1.1, -7.3, 1.85), (0.0, 2.0, 2.75), 20),
    (B2, Bb(-0.44, -0.24, 2.27), Bb(-0.057, 0.32, 2.43), 30, "cut"),                       # 2 corner macro: the tape tears
    (B3 - 0.02, Bb(-0.38, -0.19, 2.3), Bb(-0.057, 0.32, 2.43), 32),
    (B3, (-1.3, -3.2, 1.35), (-0.3, 3.0, 2.2), 22, "cut"),                                  # 3 pull up through the ceiling into the attic
    (B4 - 0.02, (-0.9, -5.6, 3.9), (0.0, 2.0, 3.3), 22),
    (B4, Bb(-0.62, -0.42, 2.2), Bb(-0.12, 0.6, 2.36), 26, "cut"),                          # 4 caulk gun fills, tears again
    (B5 - 0.02, Bb(-0.56, -0.36, 2.23), Bb(-0.1, 0.6, 2.38), 27),
    (B5, (-1.8, -9.8, 2.6), (0.0, 2.0, 3.0), 20, "cut"),                                    # 5 trusses drop in, gold truss, bearing
    (B6 - 0.02, (-1.5, -9.0, 2.5), (0.0, 2.0, 2.9), 20),
    (B6, (-1.5, -3.9, 1.6), (0.0, 1.5, 2.0), 22, "cut"),                                    # 6 the inside wall
    (B7 - 0.02, (-1.2, -3.3, 1.8), (0.0, 1.5, 2.15), 22),
    (B7, (-3.0, -4.6, 2.2), (-1.3, 2.0, 2.55), 22, "cut"),                                  # 7 push in on the bottom chord, insulation piles up
    (B8 - 0.02, (-2.6, -3.3, 2.4), (-1.3, 2.0, 2.6), 22),
    (B8, (0.0, -5.8, 2.1), (0.0, 1.0, 2.65), 22, "cut"),                                    # 8 warm + dry: bottom chord orange
    (B9 - 0.02, (0.0, -5.4, 2.2), (0.0, 1.0, 2.7), 22),
    (B9, (-1.2, -6.0, 3.1), (-1.0, 1.5, 3.55), 22, "cut"),                                  # 9 cold + damp: top chords cyan
    (B10 - 0.02, (-1.0, -5.6, 3.5), (-0.8, 1.5, 3.7), 22),
    (B10, (0.0, -9.4, 2.9), (0.0, 2.0, 3.15), 22, "cut"),                                   # 10 the triangle reshapes, bows up
    (B11 - 0.02, (0.0, -9.0, 2.9), (0.0, 2.0, 3.15), 22),
    (B11, (-0.5, -4.6, 2.3), (-0.1, 0.5, 2.75), 26, "cut"),                                 # 11 measuring line at the bowed middle
    (B12 - 0.02, (-0.45, -4.2, 2.32), (-0.1, 0.5, 2.75), 26),
    (B12, Bb(-0.62, -0.32, 1.98), Bb(-0.35, 0.9, 2.45), 24, "cut"),                        # 12 x-ray from below: screws into the chords
    (B13 - 0.02, Bb(-0.58, -0.24, 2.02), Bb(-0.33, 0.9, 2.45), 25),
    (B13, Bb(-0.42, -0.2, 2.36), Bb(-0.057, 0.3, 2.43), 30, "cut"),                        # 13 ceiling rises, wall stays: the crack
    (B14 - 0.02, Bb(-0.36, -0.16, 2.37), Bb(-0.057, 0.3, 2.43), 32),
    (B14, (2.4, -9.6, 2.2), (0.0, 2.0, 2.7), 20, "cut"),                                    # 14 summer: it settles, the crack closes
    (B15 - 0.02, (2.1, -8.8, 2.2), (0.0, 2.0, 2.7), 20),
    (B15, (-4.5, -13.5, 3.6), (0.0, 3.0, 2.5), 22, "cut"),                                  # 15 calm wide push
    (B16 - 0.02, (-3.8, -12.0, 3.3), (0.0, 3.0, 2.5), 22),
    (B16, Bb(-0.44, -0.22, 2.35), Bb(-0.057, 0.35, 2.43), 30, "cut"),                      # 16 back to winter: caulk stretches + tears
    (B17 - 0.02, Bb(-0.36, -0.15, 2.37), Bb(-0.057, 0.35, 2.43), 32),
    (B17, Bb(-0.62, -0.62, 2.05), Bb(-0.08, 0.5, 2.42), 24, "cut"),                        # 17 "let the ceiling float"
    (B18 - 0.02, Bb(-0.7, -0.72, 2.0), Bb(-0.08, 0.5, 2.42), 24),
    (B18, Bb(-1.05, -1.0, 2.0), Bb(-0.3, 0.7, 2.45), 24, "cut"),                           # 18 screw-free band (looking up) ...
    (T_BEND0 - 0.6, Bb(-0.95, -0.92, 2.05), Bb(-0.25, 0.7, 2.45), 24),
    (T_BEND0 - 0.1, Bb(-0.42, -0.62, 2.42), Bb(-0.28, 0.2, 2.46), 30),                     # ... then the cut edge: the drywall bends
    (B19 - 0.02, Bb(-0.4, -0.58, 2.42), Bb(-0.28, 0.2, 2.46), 30),
    (B19, Bb(-0.16, -0.36, 2.5), Bb(0.0, 0.0, 2.465), 32, "cut"),                          # 19 the slotted clip
    (B20 - 0.02, Bb(-0.13, -0.32, 2.49), Bb(0.0, 0.0, 2.465), 34),
    (B20, (-2.6, -10.8, 3.1), (0.0, 3.0, 2.7), 22, "cut"),                                  # 20 pull-out at night, snow
    (DUR, (-5.0, -17.0, 4.6), (0.0, 3.0, 2.9), 22),
]
SHOTS.sort(key=lambda s: s[0])
# hook: frame 1 already moves (slow push while the roof heaves)
cam_loc, cam_tgt, cam_lens = [], [], []
for t in TS:
    k = max(i for i, s in enumerate(SHOTS) if s[0] <= t + 1e-6)
    l0, g0, n0 = Vector(SHOTS[k][1]), Vector(SHOTS[k][2]), SHOTS[k][3]
    if k + 1 < len(SHOTS) and not (len(SHOTS[k + 1]) > 4 and SHOTS[k + 1][4] == "cut"):
        t0_, t1 = SHOTS[k][0], SHOTS[k + 1][0]
        p = clamp01((t - t0_) / (t1 - t0_)) if t1 > t0_ else 1.0
        u = p if k == 0 else ease(p)                                         # the hook moves linearly from frame 1
        l0 = l0.lerp(Vector(SHOTS[k + 1][1]), u); g0 = g0.lerp(Vector(SHOTS[k + 1][2]), u); n0 = n0 + (SHOTS[k + 1][3] - n0) * u
    cam_loc.append(l0); cam_tgt.append(g0); cam_lens.append(n0)
def look_at(l, g, t):
    f = (g - l).normalized(); up = Vector((0, 0, 1))
    if abs(f.z) > 0.97: up = Vector((0, 1, 0))
    x = f.cross(up).normalized(); y = x.cross(f).normalized()
    return Matrix((x, y, -f)).transposed().to_euler()
cam_rot = [look_at(l, g, t) for l, g, t in zip(cam_loc, cam_tgt, TS)]
for ax in range(3):
    bake(cam, "location", ax, [v[ax] for v in cam_loc]); bake(cam, "rotation_euler", ax, [r_[ax] for r_ in cam_rot])
bake_scalar(cam_d, "lens", cam_lens)
cam_d.dof.use_dof = True
bake_scalar(cam_d, "dof.focus_distance", [(g - l).length for l, g in zip(cam_loc, cam_tgt)])
bake_scalar(cam_d, "dof.aperture_fstop", [11.0 if set_at(t) == "A" else 5.6 for t in TS])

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
scene.cycles.max_bounces = 8; scene.cycles.transmission_bounces = 8; scene.cycles.transparent_max_bounces = 24; scene.cycles.volume_bounces = 0
scene.cycles.glossy_bounces = 4; scene.cycles.diffuse_bounces = 3
scene.cycles.caustics_reflective = False; scene.cycles.caustics_refractive = False
try: scene.cycles.sample_clamp_indirect = 8.0
except Exception: pass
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
for o_ in scene.objects:
    if o_.name.startswith("fx_") and o_.name.endswith("_dot"): o_.hide_render = True; o_.location = (0, 0, -20000)
linearize_all()
print("[build] scene built in", round(time.time() - T0, 1), "s")

# ================= simulations =================
print("[fx] Mantaflow not used (PLAN: no water shot)")
R0, R1 = max(1, F(T_TEAR0) - 4), min(FRAMES, F(T_CT16 + 2.5))
if "--no-rigid-bake" in ARGS: print("[fx] bake_rigid deferred")
else:
    _t0 = time.time(); fx.bake_rigid(R0, R1); print("[fx] bake_rigid", R0, R1, round(time.time() - _t0, 1), "s")

# ================= export =================
def hero_pt(x, z, rule):
    return lambda t: (x, 0.0, z + rule(x) * u_A(t) + (drop_z(t, T_LAND[-1]) if B5 <= t < B6 else 0.0))
AP_ = {"x_truss": hero_pt(-HW / 2, ZCT(HW / 2), RT), "x_inside": lambda t: (-0.057, 0.0, 1.55), "x_bottom": hero_pt(-1.5, ZCB, RB),
       "x_topchord": hero_pt(-HW * 0.55, ZCT(HW * 0.55), RT), "x_bearing": lambda t: (-HW + 0.1, 0.0, ZT),
       "x_screws": lambda t: Bb(-0.35, 0.019, ZC + 0.012 + G * g_B(t)), "x_clip": lambda t: Bb(0.0, -0.002, ZT - 0.035),
       "x_band": lambda t: Bb(-0.26, 0.5, ZC), "x_tape": lambda t: Bb(XC, 0.9, ZC - 0.02)}
def project(p, fr):
    """exact pinhole projection with the baked camera (sensor fit AUTO = 36 mm across the 1920 px height)"""
    l, rot, f = cam_loc[fr], cam_rot[fr], cam_lens[fr]
    q = rot.to_matrix().transposed() @ (Vector(p) - l)
    if q.z >= -1e-3: return [-9999, -9999]
    k = f / 36.0 * 1920.0
    return [round(540 + k * q.x / -q.z, 1), round(960 - k * q.y / -q.z, 1)]
anchors = {k: [project(fn(TS[fr]), fr) for fr in range(FRAMES)] for k, fn in AP_.items()}
try:
    from bpy_extras.object_utils import world_to_camera_view
    for nm, fr in (("x_inside", F(B6) + 10), ("x_clip", F(B19) + 10)):
        scene.frame_set(fr); p = world_to_camera_view(scene, cam, Vector(AP_[nm](TS[fr - 1])))
        print("PROJ check", nm, fr, anchors[nm][fr - 1], [round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)])
    scene.frame_set(1)
except Exception as e: print("proj check skipped", e)
RR = lambda a, b: [round(a, 3), round(b, 3)]
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4]}
for i, b in enumerate(B[:20]): events[f"b{i + 1}"] = round(b, 3)
events.update({"heave": RR(T_HEAVE0, T_HEAVE1), "tear": RR(T_TEAR0, T_TEAR1), "chips": round(T_TEAR0 + 0.12, 3), "gun_in": round(T_GUNIN, 3),
               "fill": RR(T_FILL0, T_FILL1), "caulk_tear4": round(T_CT4, 3), "truss_land": [round(x, 3) for x in T_LAND], "roof_land": round(T_ROOF, 3),
               "gold": round(T_GOLD, 3), "bearing": round(T_BEAR, 3), "inside_glow": round(T_INSIDE, 3), "gap6": round(T_GAP6, 3),
               "insulation": RR(T_INS0, T_INS1), "heat": round(T_HEAT, 3), "warm": round(T_WARM, 3), "shrink": round(T_SHRINK, 3),
               "cold": round(T_COLD, 3), "damp": round(T_DAMP, 3), "swell": round(T_SWELL, 3), "bow": RR(T_BOW0, T_BOW1),
               "measure": round(B11, 3), "xray12": round(T_XR12, 3), "rise": RR(T_RISE, T_STAYS + 0.2), "wall_glow": round(T_STAYS, 3),
               "summer": round(B14, 3), "settle": RR(T_EVENS, T_CLOSE), "stretch": RR(T_STR0, T_CT16), "caulk_tear16": round(T_CT16, 3),
               "band": round(T_BAND, 3), "screw_pops": sorted(set(round(v, 3) for v in SCREW_POP.values())), "bend": RR(T_BEND0, T_BEND1),
               "xray_off": round(T_XROFF, 3), "clip_down": round(B19 + 0.05, 3), "slide_up": RR(T_SLIDE_UP, c("up4") + 0.15),
               "slide_down": RR(T_SLIDE_DN - 0.05, T_SLIDE_DN + 0.45), "dusk": round(B20, 3)})
json.dump({"fps": FPS, "frames": FRAMES, "duration": DUR, "vo_offset": VO, "cues": C, "events": events, "anchors": anchors},
          open(os.path.join(HERE, "timeline.json"), "w"))
print("EVENTS", events, "DUR", DUR, "FRAMES", FRAMES)
save = arg("--save")
if save: bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(save))
out = arg("--out", os.path.join(HERE, "checks"))
if not os.path.isabs(out): out = os.path.join(HERE, out)
fx.upgrade(os.path.join(HERE, "upgrade.json"))   # shake windows (hook burst + beat-16 tear only)
if "--stills" in ARGS:
    os.makedirs(out, exist_ok=True)
    r.resolution_percentage = int(arg("--pct", "25"))
    for fr in [int(x) for x in arg("--stills").split(",")]:
        scene.frame_set(fr); r.filepath = os.path.join(out, f"still_{fr:04d}.png")
        t0 = time.time(); bpy.ops.render.render(write_still=True); print("STILL", fr, round(time.time() - t0, 1))
if "--anim" in ARGS:
    if "--range" in ARGS: scene.frame_start, scene.frame_end = [int(x) for x in arg("--range").split(",")]
    r.filepath = os.path.join(out, "f_"); bpy.ops.render.render(animation=True)
