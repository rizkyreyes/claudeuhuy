# Wood stove secondary burn (3d-140). 1 unit = 1 m. Plan in PLAN.md.
#   Set A (origin): stove cut on the plane y = 0 (camera on -y). x- = door glass, x+ = back wall with the air duct, pipe at the rear top.
#   Set B (x = 60): snowy roof with a brick chimney, night.
# Run: blender -b -y -P build_scene.py -- [--save f] [--stills f1,f2 --pct 25 --samples 8 --out checks] [--anim --range a,b --out frames] [--cpu]
import bpy, bmesh, json, math, os, random, sys, time
from mathutils import Vector, Matrix, Euler, noise as MN

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
arg = lambda n, d=None: ARGS[ARGS.index(n) + 1] if n in ARGS else d
HERE = os.path.dirname(os.path.abspath(__file__))
WORDS = json.load(open(os.path.join(HERE, "assets", "vo", "audio_meta.json"), encoding="utf-8"))["scenes"][0]["words"]
FPS, VO = 30, 0.25
DUR = round(WORDS[-1]["end"] + VO + 1.1, 2)
FRAMES = int(round(DUR * FPS))
def F(t): return max(1, math.ceil(t * FPS - 1e-4) + 1)   # first frame at or after t, the same frame the camera cuts on
random.seed(140)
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
def w(word, after):
    """next occurrence of `word` at or after time `after`"""
    return next(t for n, t in WS if n == word and t >= after - 1e-6)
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

# =====================================================================================================
# cues and states
# =====================================================================================================
K = lambda word, after=0.0: w(word, after)
B2, B3, B4, B5, B6, B7 = K("and"), K("when"), K("thats"), K("in", 14), K("some"), K("so", 23)
B8, B9, B10, B11, B12 = K("a", 26), K("firebrick"), K("but"), K("room"), K("fresh")
B13, B14, B15, B16, B17, B18, B19 = K("those"), K("the", 53.3), K("so", 58.8), K("then", 60), K("the", 65.5), K("almost"), K("follow")
T_BAF, T_ROLL, T_TUBE, T_HOLES = K("thick"), K("so", 28), K("steel"), K("full")
T_LIGHT, T_THIRD, T_LESS2, T_WET, T_AIRDN, T_EAT = K("lights"), K("third"), K("and", 56), K("wet"), K("turned"), K("your", 69.5)
T_PIPE2 = T_LESS2; T_LEVER = K("or", 66)
def fire(t):
    if t < B3: return 1.0
    if t < B4: return 0.0
    if t < B7: return 0.42
    if t < T_LIGHT: return 0.5
    if T_LEVER <= t < B18: return 0.85 - 0.65 * ease((t - T_AIRDN) / 0.8)
    return 0.5 + 0.35 * ease((t - T_LIGHT) / 1.2)
def sec(t):
    if t < B3: return 1.0
    if t < T_LIGHT: return 0.0
    if T_LEVER <= t < B18: return 1.0 - ease((t - T_AIRDN) / 0.6)
    return ease((t - T_LIGHT) / 0.7)
def outside(t): return B2 <= t < B3 or T_OUT <= t < B17 or B18 <= t < T_EAT
T_OUT = K("then", 60)
OLD = [(B3, T_BAF + 0.35)]
MODERN = [(0, B3), (T_BAF, DUR)]

# =====================================================================================================
# node helpers
# =====================================================================================================
class G:
    """tiny shader / geometry math builder"""
    def __init__(s, nt): s.nt, s.N, s.L = nt, nt.nodes, nt.links.new
    def put(s, sock, v):
        if isinstance(v, bpy.types.NodeSocket): s.L(v, sock)
        elif v is not None: sock.default_value = v
    def m(s, op, a, b=None, cl=False):
        n = s.N.new("ShaderNodeMath"); n.operation = op; n.use_clamp = cl; s.put(n.inputs[0], a)
        if b is not None: s.put(n.inputs[1], b)
        return n.outputs[0]
    def add(s, a, b): return s.m("ADD", a, b)
    def sub(s, a, b): return s.m("SUBTRACT", a, b)
    def mul(s, *v):
        o = v[0]
        for q in v[1:]: o = s.m("MULTIPLY", o, q)
        return o
    def smooth(s, x, lo, hi, a=0.0, b=1.0):
        n = s.N.new("ShaderNodeMapRange"); n.interpolation_type = "SMOOTHSTEP"
        for i, v in enumerate((x, lo, hi, a, b)): s.put(n.inputs[i], v)
        return n.outputs[0]
    def xyz(s, x, y, z):
        n = s.N.new("ShaderNodeCombineXYZ")
        for i, v in enumerate((x, y, z)): s.put(n.inputs[i], v)
        return n.outputs[0]
    def noise(s, vec, scale, detail=2.0, rough=0.5):
        n = s.N.new("ShaderNodeTexNoise"); s.put(n.inputs["Vector"], vec); n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = detail; n.inputs["Roughness"].default_value = rough; return n.outputs[0]
    def ramp(s, x, stops):
        n = s.N.new("ShaderNodeValToRGB"); cr = n.color_ramp
        while len(cr.elements) < len(stops): cr.elements.new(0.5)
        for e, (p, col) in zip(cr.elements, stops): e.position = p; e.color = (*col, 1)
        s.put(n.inputs[0], x); return n.outputs[0]
    def mixc(s, f, a, b):
        n = s.N.new("ShaderNodeMix"); n.data_type = "RGBA"; s.put(n.inputs["Factor"], f)
        ca = [i for i in n.inputs if i.type == "RGBA"]
        for sk, v in zip(ca, (a, b)): s.put(sk, v if isinstance(v, bpy.types.NodeSocket) else (*v, 1))
        return next(o for o in n.outputs if o.type == "RGBA")
    def val(s, fn=None, v=0.0):
        n = s.N.new("ShaderNodeValue"); n.outputs[0].default_value = v
        if fn: bake_socket(s.nt, n.outputs[0], [fn(t) for t in TS])
        return n.outputs[0]
    def time(s): return s.val(lambda t: t)
def uv_nodes(g):
    n = g.N.new("ShaderNodeUVMap"); n.uv_map = "UVMap"; x = g.N.new("ShaderNodeSeparateXYZ"); g.L(n.outputs[0], x.inputs[0]); return x.outputs[0], x.outputs[1]
def card_mat(name):
    m_ = bpy.data.materials.new(name); m_.use_nodes = True; m_.node_tree.nodes.clear(); g = G(m_.node_tree)
    out = g.N.new("ShaderNodeOutputMaterial"); mx = g.N.new("ShaderNodeMixShader"); tr = g.N.new("ShaderNodeBsdfTransparent"); em = g.N.new("ShaderNodeEmission")
    g.L(tr.outputs[0], mx.inputs[1]); g.L(em.outputs[0], mx.inputs[2]); g.L(mx.outputs[0], out.inputs["Surface"])
    return m_, g, em, mx.inputs[0]
FLAME = [(0.0, (0.75, 0.09, 0.002)), (0.33, (1.0, 0.27, 0.010)), (0.68, (1.0, 0.46, 0.035)), (1.0, (1.0, 0.70, 0.17))]
def flame_mat(name, gain, speed=1.0, strength=5.0, lean=1.0):
    m_, g, em, fac = card_mat(name); x, v = uv_nodes(g)
    oi = g.N.new("ShaderNodeObjectInfo"); rnd = oi.outputs["Random"]; sd = g.mul(rnd, 47.0); T = g.time()
    u = g.mul(g.sub(x, 0.5), 2.0); up = g.mul(T, g.add(1.3 * speed, g.mul(rnd, 0.7 * speed)))
    n1 = g.noise(g.xyz(g.add(g.mul(u, 0.7), sd), g.sub(g.mul(v, 1.5), up), sd), 1.5, 2.0)
    n2 = g.noise(g.xyz(g.add(g.mul(u, 2.4), sd), g.sub(g.mul(v, 1.9), g.mul(up, 1.6)), g.mul(sd, 1.7)), 2.0, 3.0, 0.55)
    uu = g.add(u, g.mul(g.sub(n1, 0.5), v, 2.4 * lean))
    wid = g.mul(g.m("POWER", g.m("MAXIMUM", g.sub(1.0, v), 0.001), 0.65), g.smooth(v, -0.1, 0.22, 0.45, 1.0), 0.66)
    body = g.sub(1.0, g.m("DIVIDE", g.m("ABSOLUTE", uu), g.add(wid, 0.02)))
    f = g.sub(g.add(body, g.mul(g.sub(n2, 0.5), g.add(0.5, g.mul(v, 1.9)))), g.mul(v, 0.32))
    gv = g.val(gain); f = g.sub(f, g.mul(g.sub(1.0, gv), 0.75))
    a = g.mul(g.smooth(f, 0.02, 0.55), g.smooth(v, 0.0, 0.14), g.smooth(g.m("ABSOLUTE", u), 0.8, 1.0, 1.0, 0.0), g.smooth(v, 0.86, 1.0, 1.0, 0.0), 0.86, g.smooth(gv, 0.0, 0.1))
    g.L(a, fac); g.L(g.ramp(f, FLAME), em.inputs["Color"]); g.put(em.inputs["Strength"], g.smooth(f, 0.1, 1.0, strength * 0.3, strength))
    return m_
def no_diffuse(o):
    o.visible_shadow = False; o.visible_diffuse = False; o.visible_volume_scatter = False; return o
_cards = {}
def card(name, m_, loc, sx, sz, roll=0.0, face=True, piv=0.0):
    """vertical card (x across, z up, base at the origin), sharing one mesh per material"""
    if m_.name not in _cards:
        bm = bmesh.new(); vs = [bm.verts.new(p) for p in ((-0.5, 0, 0), (0.5, 0, 0), (0.5, 0, 1), (-0.5, 0, 1))]; fa = bm.faces.new(vs)
        uvl = bm.loops.layers.uv.new("UVMap")
        for lp, q in zip(fa.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): lp[uvl].uv = q
        me = bpy.data.meshes.new("card_" + m_.name); bm.to_mesh(me); bm.free(); me.materials.append(m_); _cards[m_.name] = me
    o = bpy.data.objects.new(name, _cards[m_.name]); CL.objects.link(o); o.location = loc; o.scale = (sx, 1, sz); o.rotation_euler = (0, roll, 0)
    no_diffuse(o)
    if face: FACE.append(o)
    return o
FACE = []

# ---------- geometry nodes ----------
def gsock(socks, name, typ=None): return next(s_ for s_ in socks if s_.name == name and (typ is None or s_.type == typ) and s_.enabled)
def gn_new(name):
    ng = bpy.data.node_groups.new(name, "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    return ng, G(ng), ng.nodes.new("NodeGroupInput"), ng.nodes.new("NodeGroupOutput")
def attr(g, name, typ):
    n = g.N.new("GeometryNodeInputNamedAttribute"); n.data_type = typ; n.inputs["Name"].default_value = name
    return next(o for o in n.outputs if o.enabled and o.name == "Attribute")
def pts_obj(name, pts, **attrs):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(p) for p in pts], [], []); o = bpy.data.objects.new(name, me); CL.objects.link(o)
    for k, (typ, vals) in attrs.items():
        a = me.attributes.new(k, typ, "POINT"); flat = [x for v in vals for x in v] if typ == "FLOAT_VECTOR" else list(vals)
        a.data.foreach_set("vector" if typ == "FLOAT_VECTOR" else "value", flat)
    return o
def src(o): o.hide_render = True; o.hide_viewport = True; return o
def instances(name, pts, inst, rot=None, scl=None, grow=None, order=None):
    """procedural instancing: one instance per point; grow(t) 0..1 builds them up in `order`"""
    n = len(pts); rot = rot or [(0, 0, 0)] * n; scl = scl or [(1, 1, 1)] * n; order = order or [i / max(1, n) for i in range(n)]
    o = pts_obj(name, pts, rot=("FLOAT_VECTOR", rot), scl=("FLOAT_VECTOR", scl), ord=("FLOAT", order))
    ng, g, gi, go = gn_new(name); io = g.N.new("GeometryNodeInstanceOnPoints"); ob = g.N.new("GeometryNodeObjectInfo"); ob.inputs["Object"].default_value = inst
    g.L(gi.outputs[0], io.inputs["Points"]); g.L(ob.outputs["Geometry"], io.inputs["Instance"]); g.L(attr(g, "rot", "FLOAT_VECTOR"), io.inputs["Rotation"])
    s_ = attr(g, "scl", "FLOAT_VECTOR")
    if grow:
        k = g.smooth(g.sub(g.mul(g.val(grow), 1.15), attr(g, "ord", "FLOAT")), 0.0, 0.12)
        vm = g.N.new("ShaderNodeVectorMath"); vm.operation = "SCALE"; g.L(s_, vm.inputs[0]); g.L(k, vm.inputs["Scale"]); s_ = vm.outputs[0]
    g.L(s_, io.inputs["Scale"]); g.L(io.outputs[0], go.inputs[0])
    o.modifiers.new("inst", "NODES").node_group = ng; return o
def motes(name, pts, vel, inst, rate, wob=0.02, size=1.0, amount=None):
    """looping particles: pos = start + vel * frac(t*rate + phase) + wobble (sparks, snow, drips)"""
    n = len(pts); R_ = random.Random(name)
    o = pts_obj(name, pts, vel=("FLOAT_VECTOR", vel), ph=("FLOAT", [R_.random() for _ in range(n)]))
    ng, g, gi, go = gn_new(name); st = g.N.new("GeometryNodeInputSceneTime"); ph = attr(g, "ph", "FLOAT")
    fr = g.m("FRACT", g.add(g.mul(st.outputs["Seconds"], rate), g.mul(ph, 7.0)))
    v1 = g.N.new("ShaderNodeVectorMath"); v1.operation = "SCALE"; g.L(attr(g, "vel", "FLOAT_VECTOR"), v1.inputs[0]); g.L(fr, v1.inputs["Scale"])
    wx = g.mul(g.m("SINE", g.add(g.mul(fr, 9.0), g.mul(ph, 40.0))), wob); wy = g.mul(g.m("SINE", g.add(g.mul(fr, 7.0), g.mul(ph, 71.0))), wob)
    v2 = g.N.new("ShaderNodeVectorMath"); g.L(v1.outputs[0], v2.inputs[0]); g.L(g.xyz(wx, wy, 0.0), v2.inputs[1])
    sp = g.N.new("GeometryNodeSetPosition"); g.L(gi.outputs[0], sp.inputs["Geometry"]); g.L(v2.outputs[0], sp.inputs["Offset"])
    io = g.N.new("GeometryNodeInstanceOnPoints"); ob = g.N.new("GeometryNodeObjectInfo"); ob.inputs["Object"].default_value = inst
    g.L(sp.outputs[0], io.inputs["Points"]); g.L(ob.outputs["Geometry"], io.inputs["Instance"])
    k = g.mul(g.smooth(fr, 0.0, 0.08), g.smooth(fr, 0.7, 1.0, 1.0, 0.0), g.add(0.55, g.mul(ph, 0.8)), size)
    if amount: k = g.mul(k, g.val(amount))
    g.L(g.xyz(k, k, k), io.inputs["Scale"]); g.L(io.outputs[0], go.inputs[0]); o.modifiers.new("motes", "NODES").node_group = ng; return no_diffuse(o)
def cat(pts, n=64):
    """Catmull-Rom through tuples of any size"""
    P = [pts[0]] + list(pts) + [pts[-1]]; out = []
    for i in range(n):
        q = i / (n - 1) * (len(pts) - 1); k = min(int(q), len(pts) - 2); u = q - k; a, b, c_, d = P[k], P[k + 1], P[k + 2], P[k + 3]
        out.append(tuple(0.5 * (2 * y + (z - x) * u + (2 * x - 5 * y + 4 * z - q_) * u * u + (3 * y - x - 3 * z + q_) * u ** 3) for x, y, z, q_ in zip(a, b, c_, d)))
    return out
def flow(name, paths, n, inst, rate, wins, jit=0.008, size=1.0, front=None):
    """instances streaming along paths, pointing along the path; front(t) 0..1 limits how far they reach"""
    R_ = random.Random(name); objs = []
    for pi, path in enumerate(paths):
        cu = curve_obj(f"{name}_c{pi}", path, 0.0, None); cu.hide_render = True
        o = pts_obj(f"{name}_{pi}", [tuple(R_.uniform(-jit, jit) for _ in range(3)) for _ in range(n)], ph=("FLOAT", [(i + 0.6 * R_.random()) / n for i in range(n)]))
        ng, g, gi, go = gn_new(o.name); st = g.N.new("GeometryNodeInputSceneTime"); fr = g.m("FRACT", g.add(g.mul(st.outputs["Seconds"], rate), attr(g, "ph", "FLOAT")))
        ci = g.N.new("GeometryNodeObjectInfo"); ci.inputs["Object"].default_value = cu
        sc = g.N.new("GeometryNodeSampleCurve"); sc.mode = "FACTOR"; g.L(ci.outputs["Geometry"], gsock(sc.inputs, "Curves") if any(s_.name == "Curves" for s_ in sc.inputs) else sc.inputs[0]); g.L(fr, gsock(sc.inputs, "Factor"))
        sp = g.N.new("GeometryNodeSetPosition"); g.L(gi.outputs[0], sp.inputs["Geometry"]); g.L(sc.outputs["Position"], sp.inputs["Offset"])
        al = g.N.new("FunctionNodeAlignRotationToVector"); al.axis = "Z"; g.L(sc.outputs["Tangent"], al.inputs["Vector"])
        io = g.N.new("GeometryNodeInstanceOnPoints"); ob = g.N.new("GeometryNodeObjectInfo"); ob.inputs["Object"].default_value = inst
        g.L(sp.outputs[0], io.inputs["Points"]); g.L(ob.outputs["Geometry"], io.inputs["Instance"]); g.L(al.outputs[0], io.inputs["Rotation"])
        k = g.mul(g.smooth(fr, 0.0, 0.05), g.smooth(fr, 0.93, 1.0, 1.0, 0.0), size)
        if front: k = g.mul(k, g.smooth(g.sub(g.val(front), fr), 0.0, 0.03))
        g.L(g.xyz(k, k, k), io.inputs["Scale"]); g.L(io.outputs[0], go.inputs[0]); o.modifiers.new("flow", "NODES").node_group = ng
        no_diffuse(o); windows(o, wins); objs.append(o)
    return objs

# =====================================================================================================
# materials
# =====================================================================================================
def fix_rough(m_, lo, hi):
    b = bsdf_of(m_); lk = b.inputs["Roughness"].links; g = G(m_.node_tree)
    if lk: g.L(g.smooth(lk[0].from_socket, 0.1, 0.9, lo, hi), b.inputs["Roughness"])
    else: b.inputs["Roughness"].default_value = (lo + hi) / 2
M_IRON = pbr("metal_plate_02", 2.5, 0.35, "Cast iron", 0.30); grade(M_IRON, 0.25, 1.0, (0.85, 0.92, 1.0)); fix_rough(M_IRON, 0.38, 0.62); bsdf_of(M_IRON).inputs["Metallic"].default_value = 0.65
M_CUT, _b = mat("Cut steel", (0.55, 0.62, 0.70), 0.4, 0.75)
M_STEEL = pbr("metal_plate_02", 6.0, 0.05, "Stainless", 1.9); grade(M_STEEL, 0.2, 1.1); fix_rough(M_STEEL, 0.22, 0.4); bsdf_of(M_STEEL).inputs["Metallic"].default_value = 0.6
M_LINER = pbr("metal_plate_02", 4.0, 0.1, "Pipe liner", 0.75); grade(M_LINER, 0.25, 1.0); fix_rough(M_LINER, 0.35, 0.6); bsdf_of(M_LINER).inputs["Metallic"].default_value = 0.5
M_BRICK = pbr("red_brick_03", 5.0, 0.25, "Firebrick", 1.7); grade(M_BRICK, 0.45, 1.25, (1.0, 0.88, 0.66))
M_CBRICK = pbr("red_brick_03", 3.0, 0.3, "Chimney brick", 0.9)
M_BARK = pbr("bark_brown_01", 5.0, 0.2, "Bark", 1.15)
M_WOOD = pbr("rough_wood", 6.0, 0.05, "Split wood", 1.35)
M_ASH = pbr("excavated_soil_wall", 7.0, 0.1, "Ash", 1.2); grade(M_ASH, 0.12, 1.1)
M_FLOOR = pbr("granite_tile", 1.1, 0.0, "Polished hearth", 0.5); grade(M_FLOOR, 0.35, 0.9, (0.78, 0.88, 1.0)); fix_rough(M_FLOOR, 0.03, 0.10); next(n for n in M_FLOOR.node_tree.nodes if n.type == "NORMAL_MAP").inputs["Strength"].default_value = 0.12
try: bsdf_of(M_FLOOR).inputs["Coat Weight"].default_value = 0.7; bsdf_of(M_FLOOR).inputs["Coat Roughness"].default_value = 0.04
except Exception: pass
M_WALL = pbr("painted_plaster_wall", 0.8, 0.2, "Room wall", 0.40); grade(M_WALL, 0.5, 1.0, (0.72, 0.84, 1.0))
M_SNOW, _b = mat("Snow", (0.74, 0.80, 0.90), 0.75); noise_bump(M_SNOW, 7.0, 0.35); M_ROOF = pbr("grey_roof_01", 0.8, 0.2, "Shingles", 0.6)
M_DARK, _b = mat("Hole", (0.004, 0.004, 0.005), 0.9)
M_HOT, B_HOT = emat("Air dot hot", (1.0, 0.36, 0.02), 3.2); M_COLD, B_COLD = emat("Air dot cold", CYAN, 3.2); M_HEAT, _b = emat("Heat dot", (1.0, 0.28, 0.012), 2.6)
M_SPARK, _b = emat("Spark", (1.0, 0.45, 0.1), 16.0); M_FLAKE, _b = emat("Flake", (0.75, 0.86, 1.0), 0.55)
def end_grain():
    m_, nt, b = new_mat("End grain"); g = G(nt); tc = g.N.new("ShaderNodeTexCoord"); x = g.N.new("ShaderNodeSeparateXYZ"); g.L(tc.outputs["Object"], x.inputs[0])
    d = g.m("SQRT", g.add(g.m("POWER", x.outputs[0], 2.0), g.m("POWER", x.outputs[2], 2.0))); n = g.noise(tc.outputs["Object"], 24.0, 4.0)
    ring = g.add(0.5, g.mul(g.m("SINE", g.add(g.mul(d, 1500.0), g.mul(n, 26.0))), 0.5))
    g.L(g.mixc(g.add(g.mul(ring, 0.35), g.smooth(g.noise(tc.outputs["Object"], 45.0, 4.0), 0.45, 0.75, 0.0, 0.6)), (0.50, 0.33, 0.18), (0.20, 0.11, 0.05)), b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.8; return m_
M_END = end_grain()
def glow_noise(m_, fn, scale=16.0, lo=0.52, hi=0.72, strength=7.0):
    """glowing cracks: emission through a noise mask, breathing slowly"""
    g = G(m_.node_tree); b = bsdf_of(m_); tc = g.N.new("ShaderNodeTexCoord"); T = g.time()
    mp = g.N.new("ShaderNodeVectorMath"); g.L(tc.outputs["Object"], mp.inputs[0]); g.L(g.xyz(0.0, 0.0, g.mul(T, 0.012)), mp.inputs[1])
    k = g.smooth(g.noise(mp.outputs[0], scale, 4.0, 0.6), lo, hi); g.L(g.ramp(k, [(0.0, (0.6, 0.03, 0.0)), (0.6, (1.0, 0.24, 0.008)), (1.0, (1.0, 0.48, 0.05))]), b.inputs["Emission Color"])
    g.L(g.mul(k, g.val(fn), strength), b.inputs["Emission Strength"])
M_LOGF = pbr("bark_brown_01", 7.0, 0.5, "Burning log", 0.55)
glow_noise(M_LOGF, lambda t: 0.25 + 0.75 * ease((t - K("gets")) / 2.0) if B3 <= t < B4 else (0.9 if t < T_AIRDN or t >= B18 else 0.45), 22.0, 0.55, 0.72, 5.0)
M_ENDF = end_grain(); glow_noise(M_ENDF, lambda t: 0.6, 26.0, 0.58, 0.74, 4.0)
M_EMB, _b = mat("Ember", (0.10, 0.09, 0.085), 0.95); glow_noise(M_EMB, lambda t: 0.75 + 0.2 * math.sin(t * 1.7), 75.0, 0.42, 0.74, 3.6)
def glass():
    m_ = bpy.data.materials.new("Door glass"); m_.use_nodes = True; nt = m_.node_tree; nt.nodes.clear(); g = G(nt)
    out = g.N.new("ShaderNodeOutputMaterial"); mx = g.N.new("ShaderNodeMixShader"); tr = g.N.new("ShaderNodeBsdfTransparent"); gl = g.N.new("ShaderNodeBsdfGlossy"); fr = g.N.new("ShaderNodeLayerWeight"); fr.inputs["Blend"].default_value = 0.5
    tr.inputs["Color"].default_value = (0.93, 0.96, 1.0, 1); gl.inputs["Roughness"].default_value = 0.03
    g.L(g.add(0.05, g.mul(g.m("POWER", fr.outputs["Facing"], 3.5), 0.75)), mx.inputs[0]); g.L(tr.outputs[0], mx.inputs[1]); g.L(gl.outputs[0], mx.inputs[2]); g.L(mx.outputs[0], out.inputs["Surface"]); return m_
M_GLASS = glass()

# =====================================================================================================
# Set A: room + stove
# =====================================================================================================
X0, X1, YB = -0.34, 0.345, 0.50            # stove outside: front, back, far side
ZB, ZTp = 0.16, 0.80                        # bottom and top plates
PX, PR = 0.17, 0.085                        # pipe axis x, radius
def cbox(name, x0, x1, y0, y1, z0, z1, m_, bevel=0.004):
    """box with a bright section face where it is cut (y = 0)"""
    bm = bmesh.new(); add_box(bm, x0, x1, y0, y1, z0, z1); o = mesh_obj(name, bm, [m_, M_CUT])
    if abs(y0) < 1e-6:
        for p_ in o.data.polygons:
            if p_.normal.y < -0.9: p_.material_index = 1
    if bevel: bevel_mod(o, bevel)
    return o
box("Floor", -6, 6, -6, 2.0, -0.05, 0.0, M_FLOOR)
box("Wall", -6, 6, 2.0, 2.1, 0, 4, M_WALL)
box("Hearth step", -0.62, 0.62, -0.02, 0.78, 0.0, 0.035, M_FLOOR, bevel=0.006)
Z0 = 0.035
for lx in (-0.29, 0.29):
    for ly in (0.05, 0.45): cyl("Leg", 0.022, ZB - Z0, (lx, ly, (ZB + Z0) / 2), M_IRON, 16, 0.032)
cbox("Bottom", X0, X1, 0, YB, ZB, ZB + 0.02, M_IRON); 
cbox("TopF", X0 - 0.02, PX - PR, 0, YB + 0.02, ZTp, ZTp + 0.025, M_IRON); cbox("TopB", PX + PR, X1 + 0.02, 0, YB + 0.02, ZTp, ZTp + 0.025, M_IRON)
cbox("TopS", PX - PR, PX + PR, PR, YB + 0.02, ZTp, ZTp + 0.025, M_IRON, 0)
cbox("Side", X0, X1, YB - 0.012, YB, ZB, ZTp, M_IRON, 0)
cbox("BackOuter", X1 - 0.01, X1, 0, YB, ZB + 0.06, ZTp, M_IRON, 0); cbox("BackInner", 0.29, 0.30, 0, YB, ZB, ZTp, M_IRON, 0)
# door: frame + glass + handle
GZ0, GZ1 = 0.33, 0.66
cbox("DoorLow", X0 - 0.012, X0 + 0.01, 0, YB, ZB, GZ0, M_IRON); cbox("DoorTop", X0 - 0.012, X0 + 0.01, 0, YB, GZ1, ZTp, M_IRON)
box("DoorEdge", X0 - 0.012, X0 + 0.01, YB - 0.06, YB, GZ0, GZ1, M_IRON)
bm = bmesh.new(); bm.faces.new([bm.verts.new(p) for p in ((X0, 0, GZ0), (X0, YB - 0.06, GZ0), (X0, YB - 0.06, GZ1), (X0, 0, GZ1))]); PANE = mesh_obj("Glass", bm, M_GLASS); PANE.visible_shadow = False
box("Glass edge", X0 - 0.003, X0 + 0.003, -0.001, 0.0, GZ0, GZ1, M_CUT)
cyl("Knob", 0.012, 0.07, (X0 - 0.045, YB - 0.035, 0.5), M_CUT, 16, None, "X"); cyl("Knob2", 0.018, 0.02, (X0 - 0.085, YB - 0.035, 0.5), M_BARK, 16, None, "X")
LEVER = cyl("Air lever", 0.008, 0.09, (0, 0, 0), M_CUT, 14, None, "X"); LK = sphere("Lever knob", 0.017, M_CUT, (-0.05, 0, 0)); LK.parent = LEVER
bake_loc(LEVER, lambda t: (X0 - 0.055, 0.34 - 0.24 * (ease((t - T_LEVER - 0.35) / 1.3) if T_LEVER <= t < B18 else 0.0), 0.245))
box("Air slot", X0 - 0.0135, X0 - 0.011, 0.08, 0.36, 0.24, 0.25, M_DARK)
# pipe: half tube cut open
def half_tube(name, r0, r1, z0, z1, m_, cx=PX, nz=1, seg=28, wob=None):
    bm = bmesh.new(); rows = []
    for j in range(nz + 1):
        z = z0 + (z1 - z0) * j / nz; ro = []; ri = []
        for i in range(seg + 1):
            a = math.pi * i / seg; rr = r1 - (wob(a, z) if wob else 0.0)
            ro.append(bm.verts.new((cx + r0 * math.cos(a), r0 * math.sin(a), z))); ri.append(bm.verts.new((cx + rr * math.cos(a), rr * math.sin(a), z)))
        rows.append((ro, ri))
    cutf = []; inn = []
    for (ro, ri), (so, si) in zip(rows[:-1], rows[1:]):
        for i in range(seg): bm.faces.new((ro[i], ro[i + 1], so[i + 1], so[i])); inn.append(bm.faces.new((ri[i + 1], ri[i], si[i], si[i + 1])))
        cutf += [bm.faces.new((ri[0], ro[0], so[0], si[0])), bm.faces.new((ro[-1], ri[-1], si[-1], so[-1]))]
    for f_ in cutf: f_.material_index = 1
    for f_ in inn: f_.material_index = 2
    o = mesh_obj(name, bm, [m_, M_CUT, M_LINER])
    for p_ in o.data.polygons: p_.use_smooth = p_.material_index != 1
    return o
half_tube("Pipe", PR, PR - 0.007, ZTp, 3.4, M_IRON); half_tube("Collar", PR + 0.012, PR, ZTp + 0.02, ZTp + 0.07, M_IRON); half_tube("Joint", PR + 0.006, PR, 1.48, 1.51, M_IRON)
# creosote: lumpy black lining, shape key grows it
M_TAR, B_TAR = mat("Creosote", (0.012, 0.010, 0.009), 0.22); noise_bump(M_TAR, 60.0, 0.6)
CZ0, CZ1 = 1.55, 2.15
tar_f = lambda a, z: 0.012 + 0.030 * clamp01(0.5 + 1.1 * MN.noise(Vector((math.cos(a) * 2.6, math.sin(a) * 2.6, z * 16)))) + 0.010 * MN.noise(Vector((a * 7, z * 45, 3.0)))
TAR = half_tube("Creosote", PR - 0.0065, PR - 0.0075, CZ0, CZ1, M_TAR, nz=60, seg=40, wob=tar_f); TAR.data.materials[1] = M_TAR; TAR.data.materials[2] = M_TAR
TAR.shape_key_add(name="Basis"); thin = TAR.shape_key_add(name="Thin")
for v_, k_ in zip(TAR.data.vertices, thin.data):
    r_ = math.hypot(v_.co.x - PX, v_.co.y)
    if r_ < PR - 0.007: q = (PR - 0.0085) / max(1e-6, r_); k_.co = (PX + (v_.co.x - PX) * q, v_.co.y * q, v_.co.z)
T_STICK, T_CATCH = K("sticks"), K("catch")
thin.keyframe_insert("value", frame=1); _kd = TAR.data.shape_keys; _fill(_fcs(_kd).find(thin.path_from_id("value")), [1.0 - ease((t - T_STICK) / 2.2) if t < B14 else 0.84 for t in TS])
_g = G(M_TAR.node_tree); _tc = _g.N.new("ShaderNodeTexCoord"); _k = _g.smooth(_g.noise(_tc.outputs["Object"], 26.0, 4.0, 0.6), 0.42, 0.66)
_g.L(_g.ramp(_k, [(0.0, (0.7, 0.08, 0.0)), (1.0, (1.0, 0.42, 0.05))]), B_TAR.inputs["Emission Color"])
_g.L(_g.mul(_k, _g.val(lambda t: 3.6 * ease((t - T_CATCH) / 0.5) if t < B7 else 0.0)), B_TAR.inputs["Emission Strength"])
windows(TAR, [(B5, B7), (T_PIPE2, B15)])
# firebrick, instanced
bm = bmesh.new(); add_box(bm, -0.5, 0.5, -0.5, 0.5, -0.5, 0.5); BR = src(mesh_obj("Brick src", bm, M_BRICK))
bm = bmesh.new(); add_box(bm, -0.5, 0.5, -0.5, 0.5, -0.5, 0.5); 
def bricks(name, cells, grow=None): return instances(name, [c_[0] for c_ in cells], BRK, None, [c_[1] for c_ in cells], grow, [c_[2] for c_ in cells])
BRK = BR
bv = BR.modifiers.new("Bevel", "BEVEL"); bv.width = 0.03; bv.segments = 2
fl_ = [((-0.255 + 0.115 * i, 0.055 + 0.11 * j, ZB + 0.041), (0.111, 0.106, 0.038), 0) for i in range(5) for j in range(4)]
bricks("Floor brick", fl_)
wall_ = []
for k in range(5):
    z = ZB + 0.095 + 0.072 * k
    for j in range(4 + k % 2):
        y0_ = 0.0 if (k % 2 and j == 0) else (0.12 * j - (0.06 if k % 2 else 0.0)); y1_ = min(YB - 0.045, 0.12 * j + 0.12 - (0.06 if k % 2 else 0.0))
        if y1_ - y0_ > 0.02: wall_.append(((0.271, (y0_ + y1_) / 2, z), (0.034, y1_ - y0_ - 0.004, 0.068), (k + 0.15 * j) / 5.6))
    for i in range(3 + k % 2):
        a_ = -0.27 + 0.18 * i - (0.09 if k % 2 else 0); x0_, x1_ = max(-0.27, a_), min(0.252, a_ + 0.18)
        if x1_ - x0_ > 0.02: wall_.append((((x0_ + x1_) / 2, YB - 0.03, z), (x1_ - x0_ - 0.004, 0.034, 0.068), (k + 0.15 * i) / 5.6))
T_BRK = B9
BW = bricks("Wall brick", wall_, lambda t: 1.0 if t < B3 else ease((t - T_BRK + 0.1) / 0.9)); windows(BW, [(0, B3), (T_BRK - 0.1, DUR)])
# baffle + tubes + manifold
BZ0, BZ1, BFX = 0.655, 0.682, -0.15
slide = lambda t, t0, d=0.55: 0.0 if t < B3 else 1.0 - (lambda p: 1 - (1 - p) ** 3)(clamp01((t - t0) / d))
BAF = cbox("Baffle", BFX, 0.29, 0, YB - 0.012, BZ0, BZ1, M_STEEL); bake_loc(BAF, lambda t: (0, -0.9 * slide(t, T_BAF), 0)); windows(BAF, MODERN)
TX, TZ, TR = (-0.09, 0.015, 0.12, 0.225), 0.615, 0.0165
TUBES = empty("Tubes"); 
for x in TX:
    bm = bmesh.new(); res = bmesh.ops.create_cone(bm, cap_ends=False, segments=28, radius1=TR, radius2=TR, depth=0.445, matrix=Matrix.Translation((x, 0.2425, TZ)) @ Matrix.Rotation(-math.pi / 2, 4, "X"))
    o = mesh_obj("Tube", bm, M_STEEL, TUBES); so = o.modifiers.new("S", "SOLIDIFY"); so.thickness = 0.003
    for p_ in o.data.polygons: p_.use_smooth = True
for x in TX:
    bm = bmesh.new(); a_ = [[bm.verts.new((x + q * math.cos(k * math.pi / 16), 0.0195, TZ + q * math.sin(k * math.pi / 16))) for k in range(32)] for q in (TR + .0005, TR - .0042)]
    for k in range(32): bm.faces.new((a_[0][k], a_[0][(k + 1) % 32], a_[1][(k + 1) % 32], a_[1][k]))
    mesh_obj("Tube ring", bm, M_CUT, TUBES)
MAN = box("Manifold", -0.115, 0.30, YB - 0.055, YB - 0.012, TZ - 0.022, TZ + 0.022, M_STEEL, bevel=0.004); MAN.parent = TUBES
bm = bmesh.new(); add_cyl(bm, 0.0038, 0.0016, (0, 0, 0), 14); HOLE = src(mesh_obj("Hole src", bm, M_DARK))
hp, hr = [], []
for x in TX:
    for row in (math.radians(200), math.radians(235), math.radians(270)):
        for j in range(17):
            y = 0.03 + 0.0245 * j + (0.012 if row > 4.0 and row < 4.5 else 0); hp.append((x + TR * math.cos(row), y, TZ + TR * math.sin(row))); hr.append((0, math.pi / 2 - row, 0))
HOLES = instances("Tube holes", hp, HOLE, hr); HOLES.parent = TUBES
bake_loc(TUBES, lambda t: (0, -0.9 * slide(t, T_TUBE - 0.15, 0.7), 0)); windows(TUBES, [(0, B3), (T_TUBE - 0.15, DUR)])
# logs
def log_mesh(name, L_, r_, seed, bark, end):
    bm = bmesh.new(); rows = []; seg, nl = 30, 10
    for j in range(nl + 1):
        y = -L_ / 2 + L_ * j / nl; row = []
        for i in range(seg):
            a = 2 * math.pi * i / seg; rr = r_ * (1 + 0.09 * MN.noise(Vector((math.cos(a) * 1.3 + seed * 5, math.sin(a) * 1.3, y * 6))) + 0.045 * MN.noise(Vector((math.cos(a) * 5, math.sin(a) * 5 + seed, y * 14))))
            row.append(bm.verts.new((rr * math.cos(a), y, rr * math.sin(a))))
        rows.append(row)
    for p, q in zip(rows[:-1], rows[1:]):
        for i in range(seg): bm.faces.new((p[i], q[i], q[(i + 1) % seg], p[(i + 1) % seg])).smooth = True
    bm.faces.new(rows[0]).material_index = 1; bm.faces.new(rows[-1][::-1]).material_index = 1
    return mesh_obj(name, bm, [bark, end])
LOGS = [(-0.115, 0.305, 0.052, 0), (0.005, 0.300, 0.050, 1), (0.125, 0.306, 0.054, 2), (-0.045, 0.390, 0.046, 3), (0.075, 0.392, 0.047, 4)]
for x, z, r_, sd_ in LOGS:
    o = log_mesh(f"Log{sd_}", 0.36, r_, sd_, M_LOGF, M_ENDF); o.location = (x, 0.225, z); o.rotation_euler = (0, sd_ * 1.3, math.radians((-4, 3, -2, 6, -5)[sd_]))
grid_hf("Ash bed", -0.30, 0.25, 0.004, YB - 0.05, 0.01, lambda x, y: 0.243 + 0.010 * MN.noise(Vector((x * 14, y * 14, 0))) + 0.006 * MN.noise(Vector((x * 45, y * 45, 2))), M_ASH)
EM = src(sphere("Ember src", 0.011, M_EMB, sub=3, lump=0.55, seed=4)); R_ = random.Random(5)
ep = [(R_.uniform(-0.27, 0.235), R_.uniform(0.012, 0.42), 0.250 + R_.uniform(0, 0.022)) for _ in range(420)]
instances("Embers", ep, EM, [tuple(R_.uniform(0, 6.28) for _ in range(3)) for _ in ep], [(lambda s_: (s_, s_ * R_.uniform(.7, 1.2), s_ * .8))(R_.uniform(0.4, 1.35)) for _ in ep])
# firewood pile (18 logs, 6 leave at "third")
def split_mesh(name, L_, r_, seed):
    """quarter-split log: bark on the arc, split wood on the flats"""
    bm = bmesh.new(); arc = [(0.0, 0.0)] + [(r_ * 1.5 * math.cos(a) * (1 + 0.05 * math.sin(a * 9 + seed)), r_ * 1.5 * math.sin(a)) for a in [math.radians(8 + 84 * i / 9) for i in range(10)]]
    A_ = [bm.verts.new((x - r_ * .6, -L_ / 2, z - r_ * .6)) for x, z in arc]; B_ = [bm.verts.new((x - r_ * .6, L_ / 2, z - r_ * .6)) for x, z in arc]; n = len(arc)
    for i in range(n): bm.faces.new((A_[i], B_[i], B_[(i + 1) % n], A_[(i + 1) % n])).material_index = 2 if i in (0, n - 1) else 0
    bm.faces.new(A_).material_index = 1; bm.faces.new(B_[::-1]).material_index = 1; bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_obj(name, bm, [M_BARK, M_END, M_WOOD])
LG = [src(log_mesh("Pile log A", 0.34, 0.058, 11, M_BARK, M_END)), src(log_mesh("Pile log B", 0.34, 0.054, 12, M_BARK, M_END)), src(split_mesh("Pile split", 0.34, 0.075, 13))]
PLX, PLY = 1.02, 0.55
R_ = random.Random(9); pile = []
for k in range(6):
    for i in range(3): pile.append(((PLX - 0.125 + 0.125 * i + (0.0 if k % 2 == 0 else 0.03) - 0.01, PLY + R_.uniform(-.02, .02), 0.065 + 0.112 * k), (0, R_.uniform(0, 6.28), R_.uniform(-.05, .05)), k * 3 + i))
goes = {17, 16, 15, 14, 13, 12}
for li in range(3):
    keep_ = [p for p in pile if p[2] % 3 == li and p[2] not in goes]; go_ = [p for p in pile if p[2] % 3 == li and p[2] in goes]
    instances(f"Pile{li}", [p[0] for p in keep_], LG[li], [p[1] for p in keep_])
    instances(f"PileGone{li}", [p[0] for p in go_], LG[li], [p[1] for p in go_], None, lambda t: 1.0 if t < T_THIRD or t >= B15 else 1.0 - ease((t - T_THIRD) / 0.8), [(p[2] - 12) / 7 for p in go_])
for x in (PLX - 0.235, PLX + 0.235): box("Rack", x - 0.008, x + 0.008, PLY - 0.1, PLY + 0.1, 0, 0.80, M_IRON, bevel=0.003)
box("Rack base", PLX - 0.243, PLX + 0.243, PLY - 0.1, PLY + 0.1, 0, 0.012, M_IRON)
# wet log on the hearth (beat 17)
WX, WY, WZ = -0.95, 0.15, 0.135
M_WETB = pbr("bark_brown_01", 5.0, 0.4, "Wet bark", 0.6); fix_rough(M_WETB, 0.06, 0.3); WL = log_mesh("Wet log", 0.36, 0.062, 21, M_WETB, M_END); WL.location = (WX, WY, WZ); WL.rotation_euler = (0, 0.4, math.radians(62))
M_DROP, _b = mat("Water", (0.012, 0.018, 0.024), 0.03); _b.inputs["Coat Weight"].default_value = 1.0; DR = src(sphere("Drop src", 0.0045, M_DROP, sub=2)); R_ = random.Random(3)
dl = []
for _ in range(75):
    a, y = R_.uniform(-0.3, math.pi + 0.3), R_.uniform(-0.17, 0.17); q = Matrix.Rotation(math.radians(62), 3, "Z") @ Vector((0.0625 * math.cos(a), y, 0.0625 * math.sin(a))); dl.append((WX + q.x, WY + q.y, WZ + q.z))
WD = instances("Wet beads", dl, DR, None, [(s_, s_, s_ * .8) for s_ in [R_.uniform(.3, 1.1) for _ in dl]])
dp = []
for _ in range(16): q = Matrix.Rotation(math.radians(62), 3, "Z") @ Vector((R_.uniform(-.02, .02), R_.uniform(-.16, .16), -0.064)); dp.append((WX + q.x, WY + q.y, WZ + q.z))
DRIP = motes("Drips", dp, [(0, 0, -0.068)] * 16, DR, 1.5, 0.0, 0.9)
M_PROP, _b = mat("Prop brick", (0.30, 0.17, 0.10), 0.9); noise_bump(M_PROP, 60.0, 0.4)
WS1 = box("Prop", -0.045, 0.045, -0.055, 0.055, 0, 0.074, M_PROP, bevel=0.004); WS1.location = (WX - 0.095, WY - 0.05, 0); WS2 = box("Prop2", -0.045, 0.045, -0.055, 0.055, 0, 0.074, M_PROP, bevel=0.004); WS2.location = (WX + 0.095, WY + 0.05, 0)
PUD = cyl("Puddle", 0.17, 0.004, (0, 0, 0), M_DROP, 40); PUD.location = (WX, WY - 0.02, 0.001); PUD.scale = (1.25, 0.62, 1)
for o in (WL, WD, DRIP, WS1, WS2, PUD): windows(o, [(B17, T_LEVER)])

# =====================================================================================================
# smoke ribbons, flames, moving air
# =====================================================================================================
def ribbon(name, path, y, m_, seed, n=72, ypipe=None):
    """strip along [(x, z, width)] in the XZ plane; uv = (metres along the path, across), y offset waves a little"""
    P = cat(path, n); bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap"); rows = []; s_ = 0.0
    for i, (x, z, wd) in enumerate(P):
        a, b = P[max(0, i - 1)], P[min(n - 1, i + 1)]; d = Vector((b[0] - a[0], b[1] - a[1])); d.normalize(); nx, nz = -d.y, d.x
        if i: s_ += math.hypot(x - P[i - 1][0], z - P[i - 1][1])
        yy = y + 0.012 * math.sin(s_ * 9 + seed)
        if ypipe: yy += (ypipe - y) * ease((z - 0.725) / 0.09)
        rows.append((bm.verts.new((x + nx * wd / 2, yy, z + nz * wd / 2)), bm.verts.new((x - nx * wd / 2, yy, z - nz * wd / 2)), s_))
    for (a, b, s0), (c_, d, s1) in zip(rows[:-1], rows[1:]):
        f_ = bm.faces.new((a, b, d, c_))
        for lp, q in zip(f_.loops, ((s0, 0), (s0, 1), (s1, 1), (s1, 0))): lp[uvl].uv = q
    o = mesh_obj(name, bm, m_); no_diffuse(o); return o, s_
def smoke_mat(name, gain, front=None, burn=None, freq=7.0, speed=0.55, col0=(0.30, 0.29, 0.29), col1=(0.62, 0.62, 0.64), aniso=0.16, fade=0.06, strength=0.55, top=0.62, tail=None):
    m_, g, em, fac = card_mat(name); s_, v = uv_nodes(g); oi = g.N.new("ShaderNodeObjectInfo"); sd = g.mul(oi.outputs["Random"], 31.0); T = g.time()
    adv = g.sub(s_, g.mul(T, speed)); vv = g.sub(v, 0.5)
    warp = g.mul(g.sub(g.noise(g.xyz(g.mul(adv, freq * 0.5), g.mul(vv, 1.3), g.add(sd, g.mul(T, 0.2))), 1.0, 1.0), 0.5), 1.1)
    n = g.noise(g.xyz(g.mul(adv, freq), g.add(g.mul(vv, freq * aniso * 2.2), warp), g.add(sd, g.mul(T, 0.25))), 1.0, 4.0, 0.56)
    edge = g.sub(1.0, g.m("POWER", g.mul(g.m("ABSOLUTE", g.add(vv, g.mul(warp, 0.18))), 2.0), 1.7))
    dn = g.smooth(g.add(n, g.mul(edge, 0.30)), 0.52, 0.98)
    a = g.mul(dn, g.smooth(edge, 0.0, 0.35), g.smooth(s_, 0.0, fade), g.val(gain), top)
    if tail: a = g.mul(a, g.smooth(s_, tail[0], tail[1], 1.0, 0.0))
    if front: fv = g.val(front); a = g.mul(a, g.smooth(s_, g.sub(fv, 0.09), fv, 1.0, 0.0))
    colr = g.mixc(g.smooth(n, 0.35, 0.72), col0, col1); st = strength
    if burn:
        s0, s1, bf = burn; bv_ = g.val(bf)
        # the flame front spreads along the path as bv_ goes 0 -> 1
        z_ = g.mul(g.smooth(s_, s0, s0 + 0.05), g.smooth(s_, s1 - 0.10, s1, 1.0, 0.0), g.smooth(g.sub(g.mul(bv_, (s1 - s0) + 0.12), g.sub(s1, s_)), 0.0, 0.10))
        fl = g.smooth(g.add(n, g.mul(edge, 0.26)), 0.50, 0.92)
        colr = g.mixc(z_, colr, g.ramp(fl, FLAME)); st = g.add(strength, g.mul(z_, g.smooth(fl, 0.2, 1.0, 0.5, 2.8)))
        after = g.smooth(s_, s1 - 0.12, s1 + 0.02, 1.0, 0.07); a = g.mul(a, g.add(1.0, g.mul(bv_, g.sub(after, 1.0))))
        a = g.add(g.mul(a, g.sub(1.0, z_)), g.mul(z_, fl, g.smooth(edge, 0.0, 0.4), 0.85))
    g.L(g.m("MINIMUM", a, 0.95), fac); g.L(colr, em.inputs["Color"]); g.put(em.inputs["Strength"], st); return m_
def smk(t):
    if t < B3: return 1.0
    if t < B4: return ease((t - K("lets")) / 1.0)
    if B6 <= t < B7: return 0.7
    if B19 <= t: return 0.55
    if T_TUBE <= t < B11: return 1.0 - 0.8 * ease((t - T_TUBE) / 0.5)
    if B11 <= t < B12: return 0.55
    return 1.0
S_ROLL = pw([(T_ROLL - 0.1, 0.27), (B9 - 0.4, 2.9)])
S_OUT = pw([(K("lets") - 0.4, 0.0), (K("gas") + 0.3, 0.32), (B4, 0.55), (B5, 1.5), (B5 + 1.4, 3.6)])
M_SMO = smoke_mat("Smoke old", lambda t: (smk(t) if t < T_BAF else 1.0 - ease((t - T_BAF) / 0.35)), front=lambda t: S_OUT(t))
M_SMN = smoke_mat("Smoke modern", smk, front=lambda t: 9.0 if t < B3 else (S_ROLL(t) if t < B9 else 9.0), burn=(0.20, 0.52, sec))
for i, (x0_, y) in enumerate([(-0.10, 0.10), (0.02, 0.05), (0.12, 0.16), (-0.04, 0.24), (0.08, 0.32), (0.16, 0.38), (-0.12, 0.36)]):
    o, L_ = ribbon(f"SmokeOld{i}", [(x0_, 0.36, 0.10), (x0_ + 0.02, 0.48, 0.15), (x0_ * .45 + PX * .55, 0.66, 0.15), (PX, 0.82, 0.135), (PX, 1.1, 0.13), (PX, 1.8, 0.11), (PX, 3.4, 0.12)], min(y, 0.055) if i % 2 else y * .3, M_SMO, i)
    windows(o, OLD)
    o, L_ = ribbon(f"SmokeNew{i}", [(x0_ + 0.03, 0.36, 0.12), (x0_ + 0.05, 0.47, 0.17), (x0_ * .75 + 0.03, 0.565, 0.14), (-0.10, 0.597, 0.105), (-0.205, 0.625, 0.12), (-0.235, 0.685, 0.115), (-0.17, 0.735, 0.095), (-0.02, 0.742, 0.10), (0.10, 0.752, 0.11), (PX, 0.86, 0.14), (PX, 1.2, 0.14), (PX, 3.4, 0.14)], y if i < 3 else y * .8, M_SMN, i + 10, ypipe=0.022 + 0.005 * i)
    windows(o, MODERN)
M_FL = flame_mat("Flame", fire, 1.0, 3.6); M_FS = flame_mat("Flame jets", sec, 1.5, 4.2, 0.55); R_ = random.Random(12)
for i in range(15):
    x = -0.17 + 0.36 * ((i * 0.618) % 1.0); y = 0.02 + 0.40 * i / 14; h = R_.uniform(0.15, 0.235); card(f"Flame{i}", M_FL, (x, y, 0.315 + R_.uniform(0, 0.05)), R_.uniform(0.10, 0.17), h)
for i, x in enumerate(TX):
    for j in range(9):
        y = 0.022 + 0.048 * j; card(f"Jet{i}_{j}", M_FS, (x - TR * .7, y, TZ - TR * .8), R_.uniform(0.045, 0.065), R_.uniform(0.10, 0.155), math.radians(-(98 + R_.uniform(-10, 22))))
for i in range(12):       # rolling flame under the shelf
    card(f"Roll{i}", M_FS, (R_.uniform(-0.12, 0.24), 0.02 + 0.036 * i, 0.555 + R_.uniform(0, 0.02)), R_.uniform(0.09, 0.14), R_.uniform(0.09, 0.115), math.radians(R_.uniform(-50, -15)))
SP = src(sphere("Spark src", 0.0016, M_SPARK, sub=1)); R_ = random.Random(77)
motes("Sparks", [(R_.uniform(-.15, .18), R_.uniform(.0, .4), R_.uniform(.33, .42)) for _ in range(90)], [(R_.uniform(-.09, .05), R_.uniform(-.04, .04), R_.uniform(.12, .27)) for _ in range(90)], SP, 0.75, 0.016, 1.0, lambda t: 0.0 if B3 <= t < B4 else fire(t))
def dot(name, m_, r_=0.0042, l=2.4): o = sphere(name, r_, m_, sub=2); o.data.transform(Matrix.Diagonal((1, 1, l, 1))); return src(o)
D_C, D_H, D_Q = dot("Dot cold", M_COLD), dot("Dot hot", M_HOT, 0.0036), dot("Dot heat", M_HEAT, 0.0038, 4.5)
WIN_AIR = [(B11, B13)]
duct = [[(0.52, y, 0.11), (0.42, y, 0.13), (0.335, y, 0.16), (0.318, y, 0.24), (0.318, y, 0.33), (0.318, y, 0.40)] for y in (0.03, 0.10, 0.2, 0.32)]
flow("AirCold", duct, 11, D_C, 0.42, WIN_AIR, 0.006, 1.0, lambda t: 0.02 + 1.1 * ease((t - B11) / 1.6))
duct2 = [[(0.318, y, 0.40), (0.318, y, 0.50), (0.318, y + .03, 0.59), (0.27, 0.45, TZ), (TX[i] + .01, 0.455, TZ), (TX[i], 0.40, TZ), (TX[i], 0.05, TZ)] for i, y in enumerate((0.03, 0.10, 0.2, 0.32))]
flow("AirHot", duct2, 13, D_H, 0.42, WIN_AIR, 0.005, 1.0, lambda t: 0.02 + 1.1 * ease((t - B11 - 1.3) / 1.6))
jets_ = [[(x - TR, y, TZ - .004), (x - .04, y, TZ - .022), (x - .075, y, TZ - .03)] for x in TX for y in (0.03, 0.08, 0.14, 0.22, 0.31)]
flow("Jets", jets_, 4, D_H, 1.1, [(K("shoots", 42), B13)], 0.002, 0.55, lambda t: 1.2 * ease((t - K("shoots", 42)) / 0.4))
flow("HeatUp", [[(x, .02, .42), (x * .5 + .08, .02, .62), (PX + dx, .0, .84), (PX + dx, 0, 1.4), (PX + dx, 0, 3.2)] for x, dx in ((-.1, -.04), (.05, 0), (.15, .04))], 22, D_Q, 0.30, [(K("takes"), B6)], 0.012, 1.3)
bnc = [[(0.02, y, 0.44 + dz), (0.15, y, 0.43 + dz), (0.248, y, 0.42 + dz), (0.15, y, 0.50 + dz), (0.03, y, 0.54 + dz)] for y, dz in ((0.01, -.06), (0.03, 0.0), (0.02, .05))]
flow("Bounce", bnc, 9, D_Q, 0.62, [(K("bounces"), B10)], 0.003, 1.1)

# =====================================================================================================
# Set B: roof + chimney at night
# =====================================================================================================
OX = 60.0
def roof_z(y): return 5.0 - abs(y) * 0.62
bm = bmesh.new()
for s_ in (-1, 1):
    vs = [bm.verts.new(p) for p in ((OX - 6, 0, 5.0), (OX + 6, 0, 5.0), (OX + 6, s_ * 4.2, roof_z(4.2)), (OX - 6, s_ * 4.2, roof_z(4.2)))]; bm.faces.new(vs)
mesh_obj("Roof", bm, M_ROOF)
grid_hf("Roof snow", OX - 6.1, OX + 6.1, -4.3, 4.3, 0.09, lambda x, y: roof_z(y) + 0.16 + 0.05 * MN.noise(Vector((x * .9, y * .9, 0))) + 0.012 * MN.noise(Vector((x * 5, y * 5, 1))) - (0.10 if abs(x - OX) < .62 and abs(y + .7) < .62 else 0) - 0.12 * clamp01((abs(y) - 4.05) / .25), M_SNOW)
box("House", OX - 5.6, OX + 5.6, -3.7, 3.7, -1, 2.72, M_WALL)
M_WIN, _b = emat("Window", (1.0, 0.55, 0.2), 2.6)
for x in (-2.6, 0.9): 
    box("Window", OX + x, OX + x + 1.1, -3.74, -3.70, 0.9, 2.2, M_WIN); box("Mull", OX + x + .52, OX + x + .58, -3.76, -3.70, 0.9, 2.2, M_IRON); box("Mull2", OX + x, OX + x + 1.1, -3.76, -3.70, 1.52, 1.58, M_IRON)
CY_, cw = -0.7, 0.42; cb = []
for k in range(24):
    z = 4.35 + 0.083 * k
    for i in range(5):
        a_ = max(-cw, -cw + 0.21 * i - (0.105 if k % 2 else 0)); b_ = min(cw, -cw + 0.21 * (i + 1) - (0.105 if k % 2 else 0))
        if b_ - a_ < 0.04: continue
        for s_ in (-1, 1):
            m_, l_ = (a_ + b_) / 2, b_ - a_ - 0.012
            cb.append(((OX + m_, CY_ + s_ * (cw - .05), z), (l_, 0.1, 0.071), 0))
            if abs(m_) < cw - .1: cb.append(((OX + s_ * (cw - .05), CY_ + m_, z), (0.1, l_, 0.071), 0))
bm = bmesh.new(); add_box(bm, -0.5, 0.5, -0.5, 0.5, -0.5, 0.5); CBR = src(mesh_obj("Chimney brick src", bm, M_CBRICK)); instances("Chimney bricks", [c_[0] for c_ in cb], CBR, None, [c_[1] for c_ in cb])
M_MORT, _b = mat("Mortar", (0.32, 0.31, 0.30), 0.95); box("Mortar", OX - cw + .012, OX + cw - .012, CY_ - cw + .012, CY_ + cw - .012, 4.2, 6.33, M_MORT)
box("Crown", OX - cw - .07, OX + cw + .07, CY_ - cw - .07, CY_ + cw + .07, 6.33, 6.42, M_MORT, bevel=0.01); cyl("Flue tile", 0.17, 0.26, (OX, CY_, 6.52), M_CBRICK, 28); cyl("Flue in", 0.135, 0.004, (OX, CY_, 6.652), M_DARK, 24)
for s_ in (-1, 1): box("Crown snow", OX + s_ * .34 - .13, OX + s_ * .34 + .13, CY_ - .45, CY_ + .45, 6.42, 6.47, M_SNOW, bevel=0.02)
M_PINE, _b = mat("Pine", (0.012, 0.028, 0.03), 0.95); bm = bmesh.new()
for k in range(6): add_cyl(bm, 1.25 - .19 * k, 1.3, (0, 0, 1.2 + .95 * k), 14, 0, 0.02)
PINE = src(mesh_obj("Pine src", bm, M_PINE)); R_ = random.Random(21); pp = [(OX + R_.uniform(-16, 16), R_.uniform(11, 24), R_.uniform(-3.4, -1.5)) for _ in range(46)]
instances("Pines", pp, PINE, [(0, 0, R_.uniform(0, 6)) for _ in pp], [(lambda s_: (s_, s_, s_ * R_.uniform(1, 1.35)))(R_.uniform(.8, 1.35)) for _ in pp])
FK = src(sphere("Flake src", 0.011, M_FLAKE, sub=1)); motes("Snowfall", [(OX + R_.uniform(-4, 4), R_.uniform(-6.5, 5), R_.uniform(6, 11.5)) for _ in range(420)], [(R_.uniform(-.8, -.2), 0, -7.5) for _ in range(420)], FK, 0.10, 0.12, 1.0)
def plume(t):
    if t < B3: return 0.75
    if t < B17: return 0.7 + 0.3 * ease((t - K("thick", 60)) / 0.8)
    return 1.0 - 0.95 * ease((t - B18 + 0.1) / 0.75)
M_PL = smoke_mat("Plume", plume, None, None, 1.05, 1.15, (0.12, 0.14, 0.18), (0.42, 0.46, 0.54), 0.75, 0.25, 0.62, 0.92, (3.6, 6.4))
for i in range(6):
    dx = 0.10 * (i - 2.5); ribbon(f"Plume{i}", [(OX + dx * .4, 6.62, 0.24), (OX + dx * .6 + .02, 7.0, 0.42), (OX + dx + .16, 7.6, 0.75), (OX + .5 + dx * 2, 8.5, 1.25), (OX + 1.1 + dx * 3, 9.6, 1.8), (OX + 2.0 + dx * 3, 11.2, 2.4), (OX + 3.0, 13.0, 3.0)], CY_ - .12 + 0.05 * i, M_PL, i)

# =====================================================================================================
# light, world, volume, compositor
# =====================================================================================================
def area(name, loc, size, energy, rgb=(1, 1, 1), target=None):
    d_ = bpy.data.lights.new(name, "AREA"); d_.size = size; d_.energy = energy; d_.color = rgb
    o = bpy.data.objects.new(name, d_); scene.collection.objects.link(o); o.location = loc
    if target: o.rotation_euler = (Vector(target) - o.location).to_track_quat("-Z", "Y").to_euler()
    return o, d_
def plight(name, loc, energy, rgb, radius=0.05):
    d_ = bpy.data.lights.new(name, "POINT"); d_.energy = energy; d_.color = rgb; d_.shadow_soft_size = radius
    o = bpy.data.objects.new(name, d_); scene.collection.objects.link(o); o.location = loc; return o, d_
flick = lambda t, p: 1.0 + 0.13 * math.sin(t * 11.3 + p) + 0.09 * math.sin(t * 17.9 + p * 2.1) + 0.06 * math.sin(t * 29.0 + p * 3.7)
A_ON = lambda t: 0.0 if outside(t) else 1.0
for i, (x, y, z) in enumerate([(-0.08, 0.10, 0.47), (0.10, 0.28, 0.46)]):
    _, d_ = plight(f"Fire{i}", (x, y, z), 0, (1.0, 0.34, 0.07), 0.05); bake_scalar(d_, "energy", [A_ON(t) * (0.9 + 3.6 * fire(t)) * flick(t, i * 2.0) for t in TS])
_, d_ = plight("Secondary", (-0.02, 0.14, 0.545), 0, (1.0, 0.38, 0.09), 0.05); bake_scalar(d_, "energy", [A_ON(t) * 4.0 * sec(t) * flick(t, 5.0) for t in TS])
_, d_ = area("Ember bed", (-0.03, 0.2, 0.275), 0.4, 0, (1.0, 0.25, 0.05)); bpy.data.objects["Ember bed"].rotation_euler = (math.pi, 0, 0); bake_scalar(d_, "energy", [A_ON(t) * 2.2 for t in TS])
sd_ = bpy.data.lights.new("Glass beam", "SPOT"); sd_.color = (1.0, 0.46, 0.14); sd_.spot_size = math.radians(70); sd_.spot_blend = 0.5; sd_.shadow_soft_size = 0.03
SPO = bpy.data.objects.new("Glass beam", sd_); scene.collection.objects.link(SPO); SPO.location = (-0.18, 0.2, 0.56); SPO.rotation_euler = (Vector((-1.2, 0.05, 0.0)) - SPO.location).to_track_quat("-Z", "Y").to_euler()
bake_scalar(sd_, "energy", [A_ON(t) * (4 + 26 * fire(t)) * flick(t, 1.0) for t in TS])
for nm, loc, sz, en, rgb, tg in (("Moon window", (-2.6, -0.6, 2.4), 1.3, 46, (0.36, 0.58, 1.0), (0.2, 0.6, 0.6)), ("Wall wash", (1.8, 0.4, 2.9), 1.2, 26, (0.25, 0.48, 1.0), (0.4, 2.0, 1.2)),
                                 ("Section fill", (0.4, -2.4, 1.5), 1.0, 11, (0.72, 0.85, 1.0), (0, 0.1, 0.6)), ("Pile key", (0.1, -0.9, 1.2), 0.5, 34, (1.0, 0.60, 0.32), (PLX, PLY, 0.4)), ("Front key", (-2.0, -1.5, 1.7), 0.8, 10, (0.45, 0.66, 1.0), (X0, 0.2, 0.45))):
    _, d_ = area(nm, loc, sz, 0, rgb, tg); bake_scalar(d_, "energy", [A_ON(t) * en for t in TS])
_, d_ = area("Pipe key", (-0.25, -0.75, 1.95), 0.35, 0, (0.85, 0.92, 1.0), (PX, 0.03, 1.82)); bake_scalar(d_, "energy", [11.0 if (B6 <= t < B7 or T_PIPE2 <= t < B15) else 0.0 for t in TS])
_, d_ = area("Tube key", (-0.34, -0.42, 0.50), 0.22, 0, (0.92, 0.95, 1.0), (0.02, 0.12, TZ)); bake_scalar(d_, "energy", [6.0 if T_HOLES <= t < B11 else (1.6 if T_TUBE - .15 <= t < B13 else 0.0) for t in TS])
_, d_ = area("Wet key", (WX - 0.5, -0.6, 0.9), 0.4, 0, (0.7, 0.86, 1.0), (WX, WY, 0.2)); bake_scalar(d_, "energy", [24.0 if B17 <= t < T_LEVER else 0.0 for t in TS])
su = bpy.data.lights.new("Moon", "SUN"); su.angle = math.radians(2); su.color = (0.55, 0.72, 1.0); SU = bpy.data.objects.new("Moon", su); scene.collection.objects.link(SU); SU.rotation_euler = (math.radians(52), 0, math.radians(-42)); bake_scalar(su, "energy", [1.9 if outside(t) else 0.0 for t in TS])
_, d_ = plight("Eave glow", (OX - 1.9, -4.6, 1.6), 90, (1.0, 0.6, 0.28), 0.3)
for o_ in scene.objects:
    if o_.type == "LIGHT": o_.visible_camera = False; o_.visible_glossy = o_.name in ("Moon window", "Wet key")
wd = bpy.data.worlds.new("World"); scene.world = wd; wd.use_nodes = True; g = G(wd.node_tree); bgn = next(n for n in g.N if n.type == "BACKGROUND")
tc = g.N.new("ShaderNodeTexCoord"); x_ = g.N.new("ShaderNodeSeparateXYZ"); g.L(tc.outputs["Generated"], x_.inputs[0])
sky = g.ramp(g.m("MULTIPLY", x_.outputs[2], 1.0, True), [(0.0, (0.06, 0.12, 0.24)), (0.25, (0.018, 0.045, 0.12)), (1.0, (0.004, 0.012, 0.04))])
star = g.mul(g.smooth(g.noise(tc.outputs["Generated"], 260.0, 0.0), 0.80, 0.86), 1.2); mxs = g.N.new("ShaderNodeVectorMath"); g.L(sky, mxs.inputs[0]); g.L(star, mxs.inputs[1]); g.L(mxs.outputs[0], bgn.inputs["Color"])
bake_socket(wd.node_tree, bgn.inputs["Strength"], [1.0 if outside(t) else 0.12 for t in TS])
if "--no-volume" not in ARGS:
    VOL = box("Thin haze", -2.6, 1.7, -0.75, 1.95, 0.002, 2.4, None); mv = bpy.data.materials.new("Thin haze"); mv.use_nodes = True; mv.node_tree.nodes.clear(); g = G(mv.node_tree)
    vs_ = g.N.new("ShaderNodeVolumeScatter"); vs_.inputs["Density"].default_value = 0.05; vs_.inputs["Anisotropy"].default_value = 0.45; vs_.inputs["Color"].default_value = (0.9, 0.95, 1.0, 1); o_ = g.N.new("ShaderNodeOutputMaterial"); g.L(vs_.outputs[0], o_.inputs["Volume"])
    VOL.data.materials.append(mv); VOL.visible_shadow = False; windows(VOL, [(a, b) for a, b in ((0, B2), (B3, T_OUT), (T_LEVER, B18), (T_EAT, DUR))])
fx.glare(threshold=1.6, strength=0.32, size=6)
nt = scene.compositing_node_group
try:
    go_ = next(n for n in nt.nodes if n.type == "GROUP_OUTPUT"); s0 = go_.inputs[0].links[0].from_socket; Lk = nt.links.new
    cb_ = nt.nodes.new("CompositorNodeColorBalance"); cols = [s_ for s_ in cb_.inputs if s_.type == "RGBA" and s_.name in ("Lift", "Gamma", "Gain")]
    for s_, v in zip(cols, ((0.985, 0.992, 1.006, 1), (0.99, 1.0, 1.01, 1), (1.05, 1.0, 0.96, 1))): s_.default_value = v
    hs = nt.nodes.new("CompositorNodeHueSat"); hs.inputs["Saturation"].default_value = 1.16
    el = nt.nodes.new("CompositorNodeEllipseMask"); el.inputs["Position"].default_value = (0.5, 0.52); el.inputs["Size"].default_value = (0.92, 0.80)
    bl = nt.nodes.new("CompositorNodeBlur"); bl.inputs["Size"].default_value = (300, 300); Lk(el.outputs[0], bl.inputs[0])
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs[3].default_value = 0.74; mr.inputs[4].default_value = 1.0; Lk(bl.outputs[0], mr.inputs[0])
    mu = nt.nodes.new("ShaderNodeMix"); mu.data_type = "RGBA"; mu.blend_type = "MULTIPLY"; mu.inputs["Factor"].default_value = 1.0; ca = [i for i in mu.inputs if i.type == "RGBA"]
    Lk(s0, cb_.inputs["Image"]); Lk(cb_.outputs[0], hs.inputs["Image"]); Lk(hs.outputs[0], ca[0]); Lk(mr.outputs[0], ca[1]); Lk(next(o for o in mu.outputs if o.type == "RGBA"), go_.inputs[0]); print("[grade] on")
except Exception as e: print("[grade] skipped", e)

# =====================================================================================================
# camera
# =====================================================================================================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
cam_d.clip_start = 0.01; cam_d.clip_end = 400; cam_d.sensor_fit = "AUTO"; cam_d.sensor_width = 36.0
SHOTS = [
    (0.0, (-0.34, -1.62, 0.52), (-0.01, 0.15, 0.47), 38, "cut"), (B2 - .02, (-0.16, -1.08, 0.55), (0.0, 0.15, 0.515), 40),
    (B2, (OX - 2.6, -11.5, 4.6), (OX + 0.1, 0, 5.9), 40, "cut"), (B3 - .02, (OX - 2.2, -10.2, 5.0), (OX + 0.25, 0, 6.6), 42),
    (B3, (-0.30, -0.72, 0.50), (0.02, 0.10, 0.415), 40, "cut"), (B4 - .02, (-0.22, -0.60, 0.50), (0.02, 0.10, 0.44), 40),
    (B4, (0.20, -0.95, 0.44), (0.02, 0.12, 0.54), 36, "cut"), (B5 - .02, (0.16, -0.95, 0.56), (0.04, 0.12, 0.62), 36),
    (B5, (-0.35, -2.05, 0.85), (0.03, 0.12, 0.72), 34, "cut"), (B5 + 1.3, (-0.32, -2.0, 0.95), (0.05, 0.12, 0.85), 34), (B6 - .02, (-0.2, -1.8, 1.75), (0.13, 0.05, 1.62), 34),
    (B6, (-0.10, -0.62, 1.80), (PX, 0.03, 1.83), 40, "cut"), (B7 - .02, (0.02, -0.44, 1.86), (PX, 0.03, 1.85), 42),
    (B7, (-0.55, -1.95, 0.80), (0.0, 0.15, 0.58), 36, "cut"), (B8 - .02, (-0.42, -1.6, 0.74), (0.0, 0.15, 0.58), 36),
    (B8, (-0.25, -1.28, 0.70), (-0.02, 0.1, 0.60), 36, "cut"), (B9 - .02, (-0.30, -1.0, 0.68), (-0.05, 0.1, 0.62), 36),
    (B9, (-0.42, -0.85, 0.62), (0.13, 0.2, 0.46), 32, "cut"), (B10 - .02, (-0.36, -0.75, 0.60), (0.15, 0.2, 0.47), 32),
    (B10, (-0.30, -1.15, 0.52), (0.03, 0.12, 0.57), 36, "cut"), (T_HOLES - .02, (-0.28, -1.0, 0.50), (0.03, 0.12, 0.585), 36),
    (T_HOLES, (-0.235, -0.17, 0.515), (-0.05, 0.09, 0.602), 38, "cut"), (B11 - .02, (-0.21, -0.10, 0.525), (-0.05, 0.12, 0.602), 38),
    (B11, (0.62, -1.35, 0.46), (0.16, 0.12, 0.40), 34, "cut"), (B12 - .02, (0.28, -1.15, 0.60), (0.09, 0.12, 0.55), 36),
    (B12, (-0.20, -0.95, 0.56), (0.0, 0.12, 0.555), 36, "cut"), (K("and", 46), (-0.18, -1.05, 0.57), (0.0, 0.12, 0.555), 36), (B13 - .02, (-0.10, -1.30, 0.62), (0.0, 0.12, 0.555), 38),
    (B13, (-1.62, -0.80, 0.50), (-0.06, 0.16, 0.41), 40, "cut"), (B14 - .02, (-1.38, -0.78, 0.50), (-0.05, 0.16, 0.45), 40),
    (B14, (0.66, -1.35, 0.62), (PLX - .02, PLY, 0.42), 34, "cut"), (T_PIPE2 - .02, (0.72, -1.15, 0.58), (PLX, PLY, 0.40), 34),
    (T_PIPE2, (-0.06, -0.62, 1.86), (PX, 0.03, 1.84), 40, "cut"), (B15 - .02, (0.0, -0.52, 1.86), (PX, 0.03, 1.85), 40),
    (B15, (-2.35, -0.70, 0.55), (0.0, 0.22, 0.45), 38, "cut"), (T_OUT - .02, (-2.0, -0.62, 0.52), (0.0, 0.22, 0.44), 38),
    (T_OUT, (OX - 1.7, -9.0, 2.9), (OX - .3, -2, 3.0), 34, "cut"), (K("thick", 60) + .2, (OX - 1.7, -9.0, 3.4), (OX + .2, 0, 6.9), 38), (B17 - .02, (OX - 1.6, -8.4, 3.7), (OX + .3, 0, 7.2), 38),
    (B17, (WX - 0.26, -0.62, 0.40), (WX, WY, 0.115), 38, "cut"), (T_LEVER - .02, (WX - 0.2, -0.54, 0.36), (WX, WY, 0.115), 38),
    (T_LEVER, (-1.28, -0.62, 0.50), (-0.2, 0.20, 0.40), 38, "cut"), (B18 - .02, (-1.16, -0.58, 0.48), (-0.2, 0.20, 0.41), 38),
    (B18, (OX - 1.6, -8.4, 3.7), (OX + .2, 0, 6.9), 38, "cut"), (T_EAT - .02, (OX - 1.6, -8.2, 3.8), (OX + .2, 0, 6.9), 38),
    (T_EAT, (-0.12, -0.86, 0.57), (0.0, 0.12, 0.56), 38, "cut"), (B19 - .02, (-0.16, -1.0, 0.58), (0.0, 0.12, 0.56), 38),
    (B19, (-0.75, -1.75, 0.50), (-0.02, 0.2, 0.46), 36, "cut"), (DUR, (-1.15, -2.45, 0.58), (0.05, 0.3, 0.48), 36),
]
cam_loc, cam_tgt, cam_lens = [], [], []
for t in TS:
    k = max(i for i, s in enumerate(SHOTS) if s[0] <= t + 1e-6)
    l0, g0, n0 = Vector(SHOTS[k][1]), Vector(SHOTS[k][2]), SHOTS[k][3]
    if k + 1 < len(SHOTS) and len(SHOTS[k + 1]) == 4:
        t0_, t1 = SHOTS[k][0], SHOTS[k + 1][0]; p = clamp01((t - t0_) / (t1 - t0_)); u = p if k == 0 else 0.35 * p + 0.65 * ease(p)
        l0 = l0.lerp(Vector(SHOTS[k + 1][1]), u); g0 = g0.lerp(Vector(SHOTS[k + 1][2]), u); n0 = n0 + (SHOTS[k + 1][3] - n0) * u
    cam_loc.append(l0); cam_tgt.append(g0); cam_lens.append(n0)
def look_at(l, g_):
    f = (g_ - l).normalized(); x = f.cross(Vector((0, 0, 1))).normalized(); y = x.cross(f).normalized(); return Matrix((x, y, -f)).transposed().to_euler()
cam_rot = [look_at(l, g_) for l, g_ in zip(cam_loc, cam_tgt)]
for ax in range(3): bake(cam, "location", ax, [v[ax] for v in cam_loc]); bake(cam, "rotation_euler", ax, [r_[ax] for r_ in cam_rot])
bake_scalar(cam_d, "lens", cam_lens); cam_d.dof.use_dof = True
bake_scalar(cam_d, "dof.focus_distance", [(g_ - l).length for l, g_ in zip(cam_loc, cam_tgt)]); bake_scalar(cam_d, "dof.aperture_fstop", [5.6 if (g_ - l).length > 0.75 else 9.0 for l, g_ in zip(cam_loc, cam_tgt)])
for o in FACE:      # flame cards turn (yaw only) towards the camera
    vals = [math.atan2(l.y - o.location.y, l.x - o.location.x) + math.pi / 2 for l in cam_loc]; vals = [v if v < math.pi else v - 2 * math.pi for v in vals]; o.rotation_mode = "XYZ"; bake(o, "rotation_euler", 2, vals)

# ================= render settings =================
fx.engine("cycles"); r = scene.render; use_gpu = False
if "--cpu" not in ARGS:
    cp = bpy.context.preferences.addons["cycles"].preferences
    for dev in ("OPTIX", "CUDA"):
        try:
            cp.compute_device_type = dev; cp.get_devices()
            if any(d.type == dev for d in cp.devices): use_gpu = True; break
        except Exception: continue
    if use_gpu:
        for d in cp.devices: d.use = d.type == cp.compute_device_type
cy = scene.cycles; cy.device = "GPU" if use_gpu else "CPU"
if not use_gpu:
    try: r.compositor_device = "CPU"
    except Exception: pass
print("Cycles device:", cy.device)
cy.samples = int(arg("--samples", "24")); cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.03; cy.use_denoising = True
try: cy.denoiser = "OPTIX" if use_gpu else "OPENIMAGEDENOISE"
except Exception: pass
cy.max_bounces = 7; cy.transmission_bounces = 4; cy.transparent_max_bounces = 48; cy.volume_bounces = 0; cy.glossy_bounces = 4; cy.diffuse_bounces = 2
cy.caustics_reflective = False; cy.caustics_refractive = False; cy.sample_clamp_indirect = 4.0
r.use_persistent_data = True; r.resolution_x, r.resolution_y, r.resolution_percentage = 1080, 1920, 100
r.fps = FPS; scene.frame_start, scene.frame_end = 1, FRAMES; r.use_motion_blur = False; r.image_settings.file_format = "PNG"
scene.view_settings.view_transform = "AgX"
try: scene.view_settings.look = "AgX - Medium High Contrast"
except Exception: pass
scene.view_settings.exposure = float(arg("--exposure", "0.0")); prefs.keyframe_new_interpolation_type = "BEZIER"; linearize_all()
print("[build] scene built in", round(time.time() - T0, 1), "s")

# ================= export =================
AP_ = {"baffle": (0.06, 0.0, (BZ0 + BZ1) / 2), "brick": (0.271, 0.0, 0.42), "tube": (TX[0], 0.0, TZ), "hole": (TX[0] - TR * .6, 0.09, TZ - TR * .8), "duct": (0.318, 0.0, 0.40), "smoke": (0.0, 0.05, 0.52), "tar": (PX - PR + .02, 0, 1.86),
       "glass": (X0, 0.0, 0.52), "logs": (0.0, 0.05, 0.36), "flue": (OX, CY_, 6.6), "pile": (PLX, PLY, 0.72), "sec": (-0.05, 0.05, 0.57), "wet": (WX, WY, 0.25), "lever": (X0 - .1, 0.22, 0.245)}
def project(p, fr):
    q = cam_rot[fr].to_matrix().transposed() @ (Vector(p) - cam_loc[fr])
    if q.z >= -1e-3: return [-9999, -9999]
    k = cam_lens[fr] / 36.0 * 1920.0; return [round(540 + k * q.x / -q.z, 1), round(960 - k * q.y / -q.z, 1)]
anchors = {k: [project(p, fr) for fr in range(FRAMES)] for k, p in AP_.items()}
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4]}
for i, b in enumerate([0, B2, B3, B4, B5, B6, B7, B8, B9, B10, B11, B12, B13, B14, B15, B16, B17, B18, B19]): events[f"b{i + 1}"] = round(b, 3)
events.update({k: round(v, 3) for k, v in dict(baffle=T_BAF, roll=T_ROLL, tubes=T_TUBE, holes=T_HOLES, light=T_LIGHT, third=T_THIRD, pipe2=T_PIPE2, wet=T_WET, lever=T_LEVER, airdown=T_AIRDN, eat=T_EAT, out=T_OUT, stick=T_STICK, catch=T_CATCH).items()})
json.dump({"fps": FPS, "frames": FRAMES, "duration": DUR, "vo_offset": VO, "cues": C, "events": events, "anchors": anchors}, open(os.path.join(HERE, "timeline.json"), "w"))
print("EVENTS", events, "DUR", DUR, "FRAMES", FRAMES)
save = arg("--save")
if save: bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(save))
out = arg("--out", os.path.join(HERE, "checks"))
if not os.path.isabs(out): out = os.path.join(HERE, out)
if "--stills" in ARGS:
    os.makedirs(out, exist_ok=True); r.resolution_percentage = int(arg("--pct", "25"))
    for fr in [int(float(x) * FPS) + 1 if "." in x else int(x) for x in arg("--stills").split(",")]:
        scene.frame_set(fr); r.filepath = os.path.join(out, f"still_{fr:04d}.png")
        t0 = time.time(); bpy.ops.render.render(write_still=True); print("STILL", fr, round(time.time() - t0, 1), flush=True)
if "--anim" in ARGS:
    if "--range" in ARGS: scene.frame_start, scene.frame_end = [int(x) for x in arg("--range").split(",")]
    r.filepath = os.path.join(out, "f_"); bpy.ops.render.render(animation=True)
