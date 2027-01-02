# Gas nozzle hole (3d-149). 1 unit = 1 cm. Sets at 0: nozzle outside, nozzle cutaway, filler pipe and tank. C canister (300), D dashboard (400).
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
random.seed(149)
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
def no_diffuse(o):
    o.visible_shadow = False; o.visible_diffuse = False; o.visible_volume_scatter = False; return o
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
SRC = set()
def src(o): SRC.add(o); o.hide_render = True; o.hide_viewport = True; return o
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
def fix_rough(m_, lo, hi):
    b = bsdf_of(m_); lk = b.inputs["Roughness"].links; g = G(m_.node_tree)
    if lk: g.L(g.smooth(lk[0].from_socket, 0.1, 0.9, lo, hi), b.inputs["Roughness"])
    else: b.inputs["Roughness"].default_value = (lo + hi) / 2
# kit/lib1.py: cues and small helpers shared by the batch scenes (inserted after the scene head)
S_ = [0.0]
for i_, w_ in enumerate(WORDS[:-1]):
    if w_["text"][-1] in ".?!": S_.append(round(VO + WORDS[i_ + 1]["start"], 3))
K = lambda word, i, k=0: [t for n, t in WS if n == word and t >= S_[i] - 1e-3][k]
seg_on = lambda t, a, b, k=.25: ease((t - a) / k) * (1 - ease((t - b + .12) / .12)) if a <= t < b else 0.0
lerp = lambda a, b, p: a + (b - a) * p
def mkcuts(L_): return sorted({round(q, 3) for q in L_ if q > 0})
next_cut = lambda t: min([c for c in CUTS_ if c > t + .02] + [DUR])
def coat(m_, w_=.6, r_=.05):
    try: bsdf_of(m_).inputs["Coat Weight"].default_value = w_; bsdf_of(m_).inputs["Coat Roughness"].default_value = r_
    except Exception: pass
def glow_by(m_, fn, rgb, gain): b = bsdf_of(m_); b.inputs["Emission Color"].default_value = (*rgb, 1); bake_socket(m_.node_tree, b.inputs["Emission Strength"], [gain * fn(t) for t in TS])
def turn(m_, rot):
    for n in m_.node_tree.nodes:
        if n.type == "MAPPING": n.inputs["Rotation"].default_value = rot
def plastic(name, rgb, rough=.34, sss=.0, bump=.05):
    m_, b = mat(name, rgb, rough); coat(m_, .35, .18); noise_bump(m_, 9.0, bump, detail=5)
    if sss:
        try: b.inputs["Subsurface Weight"].default_value = sss; b.inputs["Subsurface Radius"].default_value = (.5, .35, .25); b.inputs["Subsurface Scale"].default_value = .25
        except Exception: pass
    return m_
M_DUST, _b = mat("Dust", (.8, .7, .55), .9); M_RAW = M_DUST
_windows = windows
def windows(obj, wins):
    """windows() with touching or overlapping spans merged, so a later span is never hidden by the end of an earlier one"""
    M_ = []
    for a, b in sorted(wins):
        if M_ and a <= M_[-1][1] + 1e-3: M_[-1][1] = max(M_[-1][1], b)
        else: M_.append([a, b])
    _windows(obj, [tuple(q) for q in M_])

assert len(S_) == 25, len(S_)
C2 = 2.0; C4 = 3.75; XC, XD = 300.0, 400.0; TE = K("even", 18) - .05; TD = K("hello", 22) - .12
T_SHUT, T_TUBE, T_HANDLE, T_NARROW, T_PULLS, T_RISES, T_COVERS = S_[3] - .60, K("tube", 10), K("handle", 10), K("narrow", 11), K("pulls", 11), K("rises", 13), K("covers", 13)
T_SPIKE, T_YANK, T_DISC, T_LEVER, T_LOSE, T_SPLASH, T_SOAK, T_CHECK = K("spikes", 14), K("yanks", 14), K("rubbery", 14), K("lever", 14), K("loses", 14), K("splash", 18), K("soak", 22), K("check", 22)
CUTS_ = mkcuts([C2, C4, S_[1], S_[2], S_[3], S_[4], S_[5], S_[7], S_[8], S_[10], S_[11], S_[12], S_[14], S_[15], S_[16], S_[17], S_[18], TE, S_[19], S_[22], TD, S_[23]])
WP = []; WF = [(0, S_[5]), (S_[17], S_[19]), (S_[23], DUR)]; WH = [(S_[5], S_[8])]; WX = WF + WH; WCUT = [(S_[8], S_[17])]; WCAN = [(S_[19], TD)]; WD = [(TD, S_[23])]; WNH = [(S_[2], S_[3]), (S_[12], S_[14]), (S_[18], TE)]; WNF = [(0, S_[2]), (S_[3], S_[5]), (S_[17], S_[18]), (TE, S_[19]), (S_[23], DUR)]; WTIP = [(S_[8], S_[11]), (S_[12], S_[14])]; WHND = [(0, S_[2]), (S_[23], DUR)]
PR = [.85, 1.62, C4 + .75, C4 + 1.55, C4 + 2.35]; PE = S_[24] + .62     # squeezes that only click; PE holds to the end = frame 1
MARKS = {"shut": T_SHUT, "click": S_[15], "splash": T_SPLASH + .25, "check": T_CHECK, "press": [round(q, 3) for q in PR if q < S_[1]] + [round(PE, 3)]}
def sq(t):
    if t < S_[1]:
        for q in PR:
            if q - .62 <= t < q: return 1 - .62 * (ease((t - q + .62) / .24) - ease((t - q + .32) / .30))
        return 1.0
    if t >= S_[23]: return .38 + .62 * ease((t - PE + .30) / .30)
    if t >= S_[19]: return 0.0
    if S_[5] <= t < S_[8]: return 1 - ease((t - S_[6] - .1) / .5)
    return 1.0
def trip(t):
    if t < S_[1]:
        for q in PR:
            if q - .62 <= t < q: return 1 - ease((t - q + .52) / .15)
        return max([ease((t - q) / .08) for q in PR if q <= t] + [0.0]) if t >= PR[0] else 1.0
    if t < S_[2]: return 1.0
    if t < S_[3]: return ease((t - T_SHUT) / .10)
    if t < T_LOSE: return 0.0
    if t < S_[17]: return .30 * ease((t - T_LOSE) / .7) + .70 * ease((t - S_[15] - .02) / .10)
    if t < S_[19]: return ease((t - T_SPLASH - .25) / .10)
    if t >= S_[23]: return ease((t - PE) / .08)
    return 0.0
ZA = lambda t: 8.6 - 1.4 * trip(t); ZB = lambda t: lerp(5.2, 8.6, sq(t)); H8 = lambda t: ZA(t) + (ZB(t) - ZA(t)) * .324; lift = lambda t: max(0.0, H8(t) - 7.72); fl = lambda t: clamp01(lift(t) / .45)
def lev(t):
    """fuel height in the filler neck; the hole sits near z 1.6"""
    if S_[2] <= t < S_[3]: return lerp(-9.0, 2.35, ease((t - S_[2] + .2) / (T_SHUT - S_[2] + .30)))
    if S_[12] <= t < S_[17]: return lerp(-6.5, 2.35, ease((t - T_RISES + .3) / (T_COVERS - T_RISES + .8)))
    return -40.0
tnk = lambda t: .97 if t < S_[2] or t >= S_[23] else lerp(.30, .80, clamp01((t - S_[3]) / (S_[5] - S_[3]))) if t < S_[5] else .48
cov = lambda t: ease((lev(t) - 1.0) / .6); air = lambda t: (1 - cov(t)) * fl(t)
suck = lambda t: ease((t - T_SPIKE) / .35) if S_[14] <= t < S_[17] else 0.0; yank = lambda t: ease((t - T_YANK - .05) / .16) if S_[14] <= t < S_[17] else 0.0
# ---------- materials ----------
M_YEL = plastic("Nozzle cover", (.78, .40, .015), .36, 0, .10); M_BLK = plastic("Black rubber", (.012, .013, .015), .55, 0, .25); M_CUTY, _b = mat("Cut metal", (.62, .64, .66), .42, .35); noise_bump(M_CUTY, 5.0, .06)
def scratched(name, rgb, ro=.28):
    m_, b = mat(name, rgb, ro, 1.0); g = G(m_.node_tree); tc = g.N.new("ShaderNodeTexCoord"); mp = g.N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1.2, 14, 14); g.L(tc.outputs["Object"], mp.inputs[0]); n = g.noise(mp.outputs[0], 2.2, 6.0, .7); g.L(g.add(g.mul(n, .38), ro - .12), b.inputs["Roughness"]); bp = g.N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = .07; g.L(n, bp.inputs["Height"]); g.L(bp.outputs[0], b.inputs["Normal"]); return m_
M_ALU = scratched("Scratched aluminium", (.70, .72, .75)); M_STL = scratched("Steel", (.52, .54, .58), .22); M_DISC = plastic("Diaphragm rubber", (.62, .045, .02), .5); M_BRS, _b = mat("Brass", (.82, .52, .18), .22, 1.0); M_INN, _b = mat("Channel wall", (.20, .21, .23), .4, .8); M_HOLE, _b = mat("Hole dark", (.004, .004, .005), .7)
M_GLS, _b = mat("Glass pipe", (.60, .74, .82), .04, alpha=.10); coat(M_GLS, 1.0, .02); M_DROP, _b = mat("Fuel drop", (1.0, .62, .16), .02); _b.inputs["Transmission Weight"].default_value = .95; _b.inputs["IOR"].default_value = 1.35
M_GO, _b = emat("Gold line", (1.0, .58, .12), 3.2); M_CY, _b = emat("Cyan line", (.22, .80, 1.0), 3.0); M_AIR, _b = emat("Air", (.45, .88, 1.0), 4.0); M_VAP, _b = emat("Vapour", (1.0, .62, .18), 3.0); M_FUEL, _b = emat("Fuel bead", (1.0, .55, .10), .9); M_RD, _b = emat("Red line", (1.0, .10, .04), 3.0)
M_WET, _b = mat("Wet asphalt", (.010, .012, .015), .10); coat(M_WET, 1.0, .03); M_PNL, _b = mat("Pump panel", (.05, .075, .11), .3, .3); coat(M_PNL, .5, .1); M_WHT = plastic("Pump white", (.55, .58, .60), .35); M_LMP, _b = emat("Canopy lamp", (.80, .91, 1.0), 9.0); M_LMY, _b = emat("Canopy edge", (1.0, .60, .10), 5.0)

# ---------- rings, bursts, booleans, screws ----------
def ring(name, loc, t0, size, rgb, axis="Y", dur=0.85, n=3, gain=7.0):
    for i in range(n):
        ta = t0 + 0.11 * i; te = ta + dur; bm = bmesh.new(); seg = 72; r_, h_ = 1.0, 0.018 - 0.004 * i
        vs = [[bm.verts.new((math.cos(a) * (r_ + math.cos(b) * h_), math.sin(b) * h_, math.sin(a) * (r_ + math.cos(b) * h_))) for b in (0, 2.09, 4.19)] for a in (2 * math.pi * k / seg for k in range(seg))]
        for k in range(seg):
            for q in range(3): bm.faces.new((vs[k][q], vs[k][(q + 1) % 3], vs[(k + 1) % seg][(q + 1) % 3], vs[(k + 1) % seg][q]))
        m_ = bpy.data.materials.new(name); m_.use_nodes = True; m_.node_tree.nodes.clear(); g = G(m_.node_tree); o_ = g.N.new("ShaderNodeOutputMaterial"); mx = g.N.new("ShaderNodeMixShader"); em = g.N.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (*rgb, 1); em.inputs["Strength"].default_value = gain
        g.L(g.val(lambda t: (1 - clamp01((t - ta) / dur)) ** 1.5 if t >= ta else 0.0), mx.inputs[0]); g.L(g.N.new("ShaderNodeBsdfTransparent").outputs[0], mx.inputs[1]); g.L(em.outputs[0], mx.inputs[2]); g.L(mx.outputs[0], o_.inputs["Surface"])
        o = mesh_obj(name, bm, m_); o.location = loc
        if axis == "X": o.rotation_euler = (0, 0, math.pi / 2)
        windows(o, [(ta, min(te, next_cut(t0)))]) if ta < next_cut(t0) else windows(o, []); bake_scale(o, lambda t: (lambda s: (s, s, s))(size * (0.06 + 0.94 * (1 - (1 - clamp01((t - ta) / dur)) ** 2.4)))); no_diffuse(o)
BIT = src(sphere("Dust bit", 1.0, M_DUST, sub=1, lump=0.5))
bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=5, radius1=.14, radius2=.02, depth=2.0); SLV = src(mesh_obj("Sliver", bm, M_RAW))
def burst(name, loc, t0, n, r_, spd, g_=2.2, dur=0.9, dirv=(0, -1, 0), inst=None, box_=(0, 0, 0)):
    """ballistic debris from one spot (procedural instancing); inst=SLV gives spinning splinters"""
    R_ = random.Random(name); V = [(R_.gauss(dirv[0], .55) * spd, R_.gauss(dirv[1], .45) * spd, R_.gauss(dirv[2] + .2, .6) * spd) for _ in range(n)]
    P = [tuple(loc[k] + R_.uniform(-box_[k], box_[k]) for k in range(3)) for _ in range(n)]
    o = pts_obj(name, P, vel=("FLOAT_VECTOR", V), rot=("FLOAT_VECTOR", [(R_.uniform(-9, 9), R_.uniform(-9, 9), R_.uniform(-3, 3)) for _ in range(n)]), sz=("FLOAT", [r_ * R_.uniform(.4, 1.3) for _ in range(n)])); ng, g, gi, go = gn_new(name)
    u = g.val(lambda t: clamp01((t - t0) / dur) * dur); v1 = g.N.new("ShaderNodeVectorMath"); v1.operation = "SCALE"; g.L(attr(g, "vel", "FLOAT_VECTOR"), v1.inputs[0]); g.L(g.sub(u, g.mul(u, u, 0.35 / dur)), v1.inputs["Scale"])
    v2 = g.N.new("ShaderNodeVectorMath"); g.L(v1.outputs[0], v2.inputs[0]); g.L(g.xyz(0.0, 0.0, g.mul(u, u, -g_ * .5)), v2.inputs[1]); sp = g.N.new("GeometryNodeSetPosition"); g.L(gi.outputs[0], sp.inputs["Geometry"]); g.L(v2.outputs[0], sp.inputs["Offset"])
    io = g.N.new("GeometryNodeInstanceOnPoints"); ob = g.N.new("GeometryNodeObjectInfo"); ob.inputs["Object"].default_value = inst or BIT; g.L(sp.outputs[0], io.inputs["Points"]); g.L(ob.outputs["Geometry"], io.inputs["Instance"])
    rv = g.N.new("ShaderNodeVectorMath"); rv.operation = "SCALE"; g.L(attr(g, "rot", "FLOAT_VECTOR"), rv.inputs[0]); g.L(g.add(u, .25), rv.inputs["Scale"]); g.L(rv.outputs[0], io.inputs["Rotation"])
    k = g.mul(attr(g, "sz", "FLOAT"), g.smooth(u, dur * .6, dur, 1.0, 0.0)); g.L(g.xyz(k, k, k), io.inputs["Scale"]); g.L(io.outputs[0], go.inputs[0]); o.modifiers.new("burst", "NODES").node_group = ng; windows(o, [(t0, min(t0 + dur, next_cut(t0)))])
def boxes(name, L_, m_, bevel=0.0):
    bm = bmesh.new()
    for b_ in L_: add_box(bm, *b_)
    o = mesh_obj(name, bm, m_)
    if bevel: bevel_mod(o, bevel)
    return o
def carve(o, cutters, op="DIFFERENCE"):
    """apply booleans now, so nothing is recomputed per frame"""
    for c_ in cutters: md = o.modifiers.new("cut", "BOOLEAN"); md.operation = op; md.object = c_; md.solver = "EXACT"
    bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data = me
    for c_ in cutters: bpy.data.objects.remove(c_)
    return o
def adopt(p, *obs):
    for o in obs: o.parent = p; o.matrix_parent_inverse = Matrix.Identity(4)
def smooth(o):
    for p_ in o.data.polygons: p_.use_smooth = True
    return o
# kit/lib2.py: shared geometry, flow and light helpers (inserted after the effects block)
def lathe(name, prof, m_, seg=96, closed=False, rib=None, smooth=True, cut=None):
    """turn a profile [(r, z)] around z; rib(theta, r, z) changes the radius"""
    bm = bmesh.new(); rows = []
    for r_, z in prof: rows.append([bm.verts.new((0, 0, z))] if r_ < 1e-6 else [bm.verts.new(((r_ + (rib(a, r_, z) if rib else 0)) * math.cos(a), (r_ + (rib(a, r_, z) if rib else 0)) * math.sin(a), z)) for a in (2 * math.pi * j / seg for j in range(seg))])
    prs = list(zip(rows[:-1], rows[1:])) + ([(rows[-1], rows[0])] if closed else [])
    for A, B in prs:
        for j in range(seg):
            q = [A[0]] if len(A) == 1 else [A[j], A[(j + 1) % seg]]; w2 = [B[0]] if len(B) == 1 else [B[(j + 1) % seg], B[j]]; f = q + w2
            if len(f) > 2: bm.faces.new(f)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); o = mesh_obj(name, bm, [m_] + ([cut] if cut else []))
    for p in o.data.polygons: p.use_smooth = smooth
    if smooth:
        try: o.data.set_sharp_from_angle(angle=math.radians(35))
        except Exception: pass
    return o
def helix(name, r_, th, z0, turns, pit, m_, cut=None):
    """thread: a ridge with a round section, closed ends"""
    bm = bmesh.new(); n = int(turns * 40); rows = []
    for i in range(n + 1):
        a = 2 * math.pi * turns * i / n; z = z0 + pit * turns * i / n; k = th * min(1, i / 5 + .12, (n - i) / 5 + .12); rows.append([bm.verts.new(((r_ + k * math.cos(q)) * math.cos(a), (r_ + k * math.cos(q)) * math.sin(a), z + k * math.sin(q))) for q in (2 * math.pi * j / 8 for j in range(8))])
    for A, B in zip(rows[:-1], rows[1:]):
        for j in range(8): bm.faces.new((A[j], A[(j + 1) % 8], B[(j + 1) % 8], B[j]))
    bm.faces.new(rows[0]); bm.faces.new(rows[-1][::-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); o = mesh_obj(name, bm, [m_] + ([cut] if cut else []))
    for p in o.data.polygons: p.use_smooth = True
    return o
def half(o, cutter):
    md = o.modifiers.new("Half", "BOOLEAN"); md.operation = "DIFFERENCE"; md.solver = "EXACT"; md.object = cutter
    try: md.material_mode = "INDEX"
    except Exception: pass
    return o
def part(o, par, wins, cut=None):
    if par: adopt(par, o)
    if cut: half(o, cut)
    windows(o, wins); return o
def arrow(name, L_, r_, m_, wins, tip=None):
    bm = bmesh.new(); add_cyl(bm, r_, L_, (0, 0, L_ / 2 + r_ * 3), 24); add_cyl(bm, .001, r_ * 3.4, (0, 0, r_ * 1.7), 32, 0, r_ * 2.3); o = no_diffuse(mesh_obj(name, bm, m_)); windows(o, wins); return o
def arc_arrow(name, R0_, z, a0, a1, th, m_, wins, par=None, sgn=1):
    pts = [(R0_ * math.cos(a0 + (a1 - a0) * i / 40), R0_ * math.sin(a0 + (a1 - a0) * i / 40), 0) for i in range(41)]; o = no_diffuse(curve_obj(name, pts, th, m_)); a = a1; d = 1 if a1 > a0 else -1; bm = bmesh.new(); p0 = Vector((R0_ * math.cos(a), R0_ * math.sin(a), 0)); dr = Vector((-math.sin(a) * d, math.cos(a) * d, 0)); rot = dr.to_track_quat("Z", "Y").to_matrix().to_4x4(); bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=th * 3.4, radius2=.001, depth=th * 7, matrix=Matrix.Translation(p0 + dr * th * 3) @ rot); h = no_diffuse(mesh_obj(name + " tip", bm, m_)); E0 = empty(name + " rig", (0, 0, z)); adopt(E0, o, h); windows(o, wins); windows(h, wins); return E0
def hidden(o): o.hide_render = True; o.hide_viewport = True; return o
def bez(pts, n=48):
    """smooth path through points (Catmull-Rom), n steps in total, evenly spaced"""
    P = [Vector(p) for p in pts]; P = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]; Q = []
    for i in range(1, len(P) - 2):
        a, b, c_, d = P[i - 1:i + 3]
        for k in range(24): u = k / 24; Q.append(.5 * ((2 * b) + (c_ - a) * u + (2 * a - 5 * b + 4 * c_ - d) * u * u + (3 * b - a - 3 * c_ + d) * u ** 3))
    Q.append(P[-2]); L_ = [0.0]
    for a, b in zip(Q[:-1], Q[1:]): L_.append(L_[-1] + (b - a).length)
    R, j = [], 0
    for i in range(n + 1):
        s = L_[-1] * i / n
        while j < len(L_) - 2 and L_[j + 1] < s: j += 1
        R.append(Q[j].lerp(Q[j + 1], clamp01((s - L_[j]) / max(1e-9, L_[j + 1] - L_[j]))))
    return R
def sweep(name, path, ro, ri, m_, cut=None, halfy=False, seg=36, side=(0, 1, 0)):
    """tube (ri>0) or rod (ri=0) along a path; ro/ri may be functions of u; halfy keeps only the side facing `side`; UV.x = length along the path"""
    fo = ro if callable(ro) else (lambda u: ro); fi = ri if callable(ri) else (lambda u: ri); S = Vector(side); P = [Vector(p) for p in path]; n = len(P); bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); LN = [0.0]
    for a, b in zip(P[:-1], P[1:]): LN.append(LN[-1] + (b - a).length)
    A = [math.pi * k / seg for k in range(seg + 1)] if halfy else [2 * math.pi * k / seg for k in range(seg)]; rows = []
    for i, p in enumerate(P):
        T_ = (P[min(n - 1, i + 1)] - P[max(0, i - 1)]).normalized(); N_ = T_.cross(S).normalized(); u = i / (n - 1)
        def rg(r_): return [bm.verts.new(p + N_ * (r_ * math.cos(a)) + S * (r_ * math.sin(a))) for a in A]
        rows.append((rg(fo(u)), rg(max(1e-4, fi(u))) if fi(u) > 0 else None))
    def quad(a, b, c_, d, i, mi, va=0.0, vb=1.0):
        f = bm.faces.new((a, b, c_, d)); f.material_index = mi
        for lp, (uu, vv) in zip(f.loops, ((LN[i], va), (LN[i], vb), (LN[i + 1], vb), (LN[i + 1], va))): lp[uv].uv = (uu, vv)
    m2_ = 1 if cut else 0; K_ = len(A); rngk = range(K_ - 1) if halfy else range(K_)
    for i in range(n - 1):
        (o0, i0), (o1, i1) = rows[i], rows[i + 1]
        for k in rngk:
            k2 = (k + 1) % K_; quad(o0[k], o0[k2], o1[k2], o1[k], i, 0, k / K_, (k + 1) / K_)
            if i0 and i1: quad(i0[k2], i0[k], i1[k], i1[k2], i, 0, (k + 1) / K_, k / K_)
        if halfy:
            for k in (0, K_ - 1):
                if i0 and i1: quad(o0[k], i0[k], i1[k], o1[k], i, m2_)
            if not (i0 and i1): quad(o0[0], o0[K_ - 1], o1[K_ - 1], o1[0], i, m2_)
    for i in (0, n - 1):
        o0, i0 = rows[i]
        if i0:
            for k in rngk: k2 = (k + 1) % K_; bm.faces.new((o0[k], o0[k2], i0[k2], i0[k])).material_index = m2_
        else: bm.faces.new(o0).material_index = m2_
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); o = mesh_obj(name, bm, [m_] + ([cut] if cut else []))
    for p in o.data.polygons: p.use_smooth = p.material_index == 0
    try: o.data.set_sharp_from_angle(angle=math.radians(40))
    except Exception: pass
    return o
def integ(fn):
    """running integral of fn(t) over the video, as a lookup"""
    s = 0.0; D_ = {}
    for t in TS: D_[round(t, 4)] = s; s += fn(t) / FPS
    return lambda t: D_.get(round(t, 4), 0.0)
def inb(v):
    """spread vector inside the unit half ball behind the section plane"""
    k = max(1.0, Vector(v).length); return (v[0] / k, abs(v[1]) / k, v[2] / k)
def pathflow(name, path, n, phase, inst, size=1.0, jit=0.0, amount=None, wins=None, spin=0.0, seed=0, u0=0.0, u1=1.0, bore=None):
    """n instances running along a path; phase(t) in path lengths; jit = sideways spread (number or fn(u))"""
    cv = curve_obj(name + " path", path, 0.0, None); hidden(cv); R_ = random.Random(seed or name); jf = jit if callable(jit) else (lambda u: jit)
    o = pts_obj(name, [(0, 0, 0)] * n, ph=("FLOAT", [(i + R_.random() * .8) / n for i in range(n)]), jt=("FLOAT_VECTOR", [inb((R_.gauss(0, .5), R_.gauss(0, .5), R_.gauss(0, .5))) if bore else (R_.gauss(0, .5), R_.gauss(0, .5), R_.gauss(0, .5)) for _ in range(n)]), sz=("FLOAT", [R_.uniform(.55, 1.25) for _ in range(n)]), rt=("FLOAT_VECTOR", [(R_.uniform(0, 6), R_.uniform(0, 6), R_.uniform(0, 6)) for _ in range(n)]))
    ng, g, gi, go = gn_new(name); fr = g.m("FRACT", g.add(attr(g, "ph", "FLOAT"), g.val(phase))); u = g.add(g.mul(fr, u1 - u0), u0)
    oi = g.N.new("GeometryNodeObjectInfo"); oi.inputs["Object"].default_value = cv; sc = g.N.new("GeometryNodeSampleCurve"); sc.mode = "FACTOR"; g.L(oi.outputs["Geometry"], sc.inputs[0]); g.L(u, gsock(sc.inputs, "Factor"))
    j0, j1 = jf(0.0), jf(1.0); jm = jf(.5); js = g.add(g.mul(g.smooth(u, 0.0, .5, j0, jm), g.m("LESS_THAN", u, .5)), g.mul(g.smooth(u, .5, 1.0, jm, j1), g.m("GREATER_THAN", u, .4999)))
    if bore: px = g.N.new("ShaderNodeSeparateXYZ"); g.L(gsock(sc.outputs, "Position"), px.inputs[0]); js = bore(g, px.outputs[0])
    vm = g.N.new("ShaderNodeVectorMath"); vm.operation = "SCALE"; g.L(attr(g, "jt", "FLOAT_VECTOR"), vm.inputs[0]); g.L(js, vm.inputs["Scale"])
    va = g.N.new("ShaderNodeVectorMath"); g.L(gsock(sc.outputs, "Position"), va.inputs[0]); g.L(vm.outputs[0], va.inputs[1]); sp = g.N.new("GeometryNodeSetPosition"); g.L(gi.outputs[0], sp.inputs["Geometry"]); g.L(va.outputs[0], sp.inputs["Position"])
    io = g.N.new("GeometryNodeInstanceOnPoints"); ob = g.N.new("GeometryNodeObjectInfo"); ob.inputs["Object"].default_value = inst; g.L(sp.outputs[0], io.inputs["Points"]); g.L(ob.outputs["Geometry"], io.inputs["Instance"])
    rv = g.N.new("ShaderNodeVectorMath"); rv.operation = "SCALE"; g.L(attr(g, "rt", "FLOAT_VECTOR"), rv.inputs[0]); g.L(g.add(g.mul(fr, spin), 1.0), rv.inputs["Scale"]); g.L(rv.outputs[0], io.inputs["Rotation"])
    k = g.mul(attr(g, "sz", "FLOAT"), g.smooth(fr, 0.0, .04), g.smooth(fr, .95, 1.0, 1.0, 0.0), size)
    if amount: k = g.mul(k, g.val(amount))
    g.L(g.xyz(k, k, k), io.inputs["Scale"]); g.L(io.outputs[0], go.inputs[0]); o.modifiers.new("flow", "NODES").node_group = ng
    if wins is not None: windows(o, wins)
    return o
def fluid(name, rgb, phase, alpha=.55, rough=.05, streak=(1.0, .8, .4), gain=.6, scale=(.5, 3.0), amount=None):
    """clear liquid whose bright streaks run along UV.x; phase(t) in units of length"""
    m_, b = mat(name, rgb, rough, alpha=alpha); coat(m_, .6, .03); g = G(m_.node_tree); uvn = g.N.new("ShaderNodeUVMap"); uvn.uv_map = "UVMap"; x_ = g.N.new("ShaderNodeSeparateXYZ"); g.L(uvn.outputs[0], x_.inputs[0])
    n_ = g.noise(g.xyz(g.mul(g.sub(x_.outputs[0], g.val(phase)), scale[0]), g.mul(x_.outputs[1], scale[1]), 0.0), 1.0, 3.0); s = g.smooth(n_, .52, .72); b.inputs["Emission Color"].default_value = (*streak, 1)
    g.L(g.mul(s, gain) if amount is None else g.mul(s, gain, g.val(amount)), b.inputs["Emission Strength"]); al = g.add(g.mul(s, .25), alpha); g.L(al if amount is None else g.mul(al, g.val(amount)), b.inputs["Alpha"]); return m_
def area(name, loc, size, energy, rgb=(1, 1, 1), target=None):
    d_ = bpy.data.lights.new(name, "AREA"); d_.size = size; d_.energy = energy; d_.color = rgb; o = bpy.data.objects.new(name, d_); scene.collection.objects.link(o); o.location = loc
    if target: o.rotation_euler = (Vector(target) - o.location).to_track_quat("-Z", "Y").to_euler()
    return o, d_
def lit(d_, wins, en, fn=None): bake_scalar(d_, "energy", [en * (fn(t) if fn else 1.0) if inwin(t, wins) else 0.0 for t in TS])
def spot(name, loc, tg, energy, rgb, deg, W_, r_=.3): d_ = bpy.data.lights.new(name, "SPOT"); d_.color = rgb; d_.spot_size = math.radians(deg); d_.spot_blend = .5; d_.shadow_soft_size = r_; o = bpy.data.objects.new(name, d_); scene.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector(tg) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); lit(d_, W_, energy); return o, d_
def finish_lights():
    for o_ in scene.objects:
        if o_.type == "LIGHT": o_.visible_camera = False; o_.visible_volume_scatter = o_.name.startswith("Beam")
def sky(stops, strength=.9):
    wd = bpy.data.worlds.new("World"); scene.world = wd; wd.use_nodes = True; g = G(wd.node_tree); bgn = next(n for n in g.N if n.type == "BACKGROUND"); tc = g.N.new("ShaderNodeTexCoord"); x_ = g.N.new("ShaderNodeSeparateXYZ"); g.L(tc.outputs["Generated"], x_.inputs[0]); up_z = g.m("MULTIPLY", g.add(x_.outputs[2], .35), .74, True)
    g.L(g.ramp(up_z, stops), bgn.inputs["Color"]); bgn.inputs["Strength"].default_value = strength
def haze(name, dims, dens, wins, aniso=.35):
    if "--no-volume" in ARGS: return
    V_ = box(name, *dims, None); mv = bpy.data.materials.new(name); mv.use_nodes = True; mv.node_tree.nodes.clear(); g = G(mv.node_tree); vs_ = g.N.new("ShaderNodeVolumeScatter"); vs_.inputs["Density"].default_value = dens; vs_.inputs["Anisotropy"].default_value = aniso; o_ = g.N.new("ShaderNodeOutputMaterial"); g.L(vs_.outputs[0], o_.inputs["Volume"]); V_.data.materials.append(mv); V_.visible_shadow = False; windows(V_, wins)
def mist(name, dims, dens, wins, vel=(0, 0, -.6), scale=.5, rgb=(.75, .88, 1.0), emis=.25, amount=None, edge=.25):
    """drifting mist in a box: noise volume that moves with vel, fades towards the box faces, amount(t) scales it"""
    if "--no-volume" in ARGS: return
    V_ = box(name, *dims, None); mv = bpy.data.materials.new(name); mv.use_nodes = True; mv.node_tree.nodes.clear(); g = G(mv.node_tree); tc = g.N.new("ShaderNodeTexCoord"); x_ = g.N.new("ShaderNodeSeparateXYZ"); g.L(tc.outputs["Object"], x_.inputs[0]); X = [x_.outputs[i] for i in range(3)]
    p = g.xyz(*[g.sub(X[i], g.val(lambda t, i=i: vel[i] * t)) for i in range(3)]); n_ = g.smooth(g.noise(p, scale, 4.0, .6), .46, .72); f = n_
    for i in range(3): a, b = dims[2 * i], dims[2 * i + 1]; e = (b - a) * edge; f = g.mul(f, g.smooth(X[i], a, a + e), g.smooth(X[i], b - e, b, 1.0, 0.0))
    f = g.mul(f, dens) if amount is None else g.mul(f, dens, g.val(amount)); vs_ = g.N.new("ShaderNodeVolumeScatter"); vs_.inputs["Color"].default_value = (*rgb, 1); vs_.inputs["Anisotropy"].default_value = .2; g.L(f, vs_.inputs["Density"]); em = g.N.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (*rgb, 1); g.L(g.mul(f, emis), em.inputs["Strength"])
    ad = g.N.new("ShaderNodeAddShader"); g.L(vs_.outputs[0], ad.inputs[0]); g.L(em.outputs[0], ad.inputs[1]); o_ = g.N.new("ShaderNodeOutputMaterial"); g.L(ad.outputs[0], o_.inputs["Volume"]); V_.data.materials.append(mv); V_.visible_shadow = False; windows(V_, wins); return V_
def loftz(name, secs, m_, n=64, cut=None, ox=None):
    """rounded-square body from sections (z, half x, half y, exponent); ox(z) shifts a section along x"""
    bm = bmesh.new(); rows = []
    for z, hx, hy, e in secs: rows.append([bm.verts.new(((ox(z) if ox else 0) + hx * math.copysign(abs(math.cos(a)) ** (2 / e), math.cos(a)), hy * math.copysign(abs(math.sin(a)) ** (2 / e), math.sin(a)), z)) for a in (2 * math.pi * k / n for k in range(n))])
    for A, B in zip(rows[:-1], rows[1:]):
        for k in range(n): bm.faces.new((A[k], A[(k + 1) % n], B[(k + 1) % n], B[k]))
    bm.faces.new(rows[0][::-1]); bm.faces.new(rows[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); o = mesh_obj(name, bm, [m_] + ([cut] if cut else []))
    for p in o.data.polygons: p.use_smooth = True
    try: o.data.set_sharp_from_angle(angle=math.radians(40))
    except Exception: pass
    return o
# =====================================================================================================
# nozzle: the same parts whole (outside) and halved (cutaway)
# =====================================================================================================
SPT = bez([(-1, 0, 10.6), (-5, 0, 10.5), (-9, 0, 8.7), (-12.5, 0, 5.5), (-16, 0, 2.0)], 60); UH = 1 - 1.7 / 18.6
def onp(P, u): i = min(len(P) - 2, int(u * (len(P) - 1))); return P[i].lerp(P[i + 1], u * (len(P) - 1) - i)
def nrm(P, u): T_ = (onp(P, min(1, u + .01)) - onp(P, max(0, u - .01))).normalized(); return T_.cross(Vector((0, 1, 0))).normalized(), T_
NH, TH_ = nrm(SPT, UH); PH = onp(SPT, UH) + NH * 1.05; TIP = SPT[-1]
E_N = empty("Nozzle rig"); inx = lambda t: tuple(TH_ * (-4.2 * ease((t - S_[23] - .1) / .55) * (1 - ease((t - S_[24] + .35) / .6)))) if t >= S_[23] else (0, 0, 0); bake_loc(E_N, inx)
BODY = [(-1.6, 9.3), (-1.6, 11.9), (-.6, 12.9), (1.6, 13.4), (2.2, 15.0), (3.0, 15.7), (5.8, 15.7), (6.6, 15.0), (7.0, 14.0), (10, 13.9), (13, 13.7), (17.4, 13.4), (17.4, 10.6), (14, 9.5), (10.2, 9.2), (6, 9.2), (2, 9.0)]
def idx(o, k, mats):
    o.data.materials.clear()
    for m_ in mats: o.data.materials.append(m_)
    for p in o.data.polygons: p.material_index = k
    return o
BM = [M_YEL, M_CUTY, M_INN]
def body(name):
    o = prism_xz(name, BODY, -1.75, 1.75, M_YEL); [o.data.materials.append(m_) for m_ in BM[1:]]; bevel_mod(o, .55, 4); return o
GR_ = prism_xz("Grip", [(9.6, 8.95), (9.6, 14.15), (13, 13.95), (17.0, 13.65), (17.0, 10.35), (14, 9.25), (11.5, 8.95)], -2.0, 2.0, M_BLK); bevel_mod(GR_, .6, 4); carve(GR_, []); smooth(GR_); adopt(E_N, GR_); windows(GR_, WX)
for k in range(6): o = box("Grip rib", 10.6 + k * .95, 10.95 + k * .95, -2.12, 2.12, 10.6, 12.9, M_BLK, bevel=.12); adopt(E_N, o); windows(o, WX)
o = cyl("Side cap", 1.75, .5, (4.4, -1.85, 13.3), M_ALU, 64, None, "Y"); bevel_mod(o, .12, 3); adopt(E_N, o); windows(o, WX)
for k in range(5): a = 2 * math.pi * k / 5 + .3; o = cyl("Cap screw", .19, .2, (4.4 + 1.3 * math.cos(a), -2.15, 13.3 + 1.3 * math.sin(a)), M_STL, 6, None, "Y"); adopt(E_N, o); windows(o, WX)
OB = body("Body"); carve(OB, []); smooth(OB); adopt(E_N, OB); windows(OB, WX)
HB = body("Body half"); Cy = lambda x, z, r_, h, ax="Z", s=40, r2=None: cyl("cutter", r_, h, (x, 0, z), M_INN, s, r2, ax)
cts = [Cy(13, 12.2, .85, 10, "X"), Cy(8, 12.4, 1.25, 1.7), Cy(8, 11.2, .75, 1.4), Cy(8, 10.55, 1.0, 1.4), Cy(5.6, 10.6, .78, 4.8, "X"), Cy(8, 9.4, .22, 2.0), Cy(4.4, 14.0, 1.35, 2.2), Cy(4.4, 10.5, .30, 6.0)]
cts.append(sweep("cutter", [(3.4 - .1 * k, 0, 10.6) for k in range(53)], lambda u: lerp(.78, .36, ease(u / .38)) if u < .38 else lerp(.36, .90, ease((u - .38) / .62)), 0, M_INN))
for q in cts: idx(q, 2, BM)
carve(HB, cts); CTF = idx(box("Front cutter", -60, 60, -30, 0, -60, 60, M_CUTY), 1, BM); carve(HB, [CTF]); windows(HB, WCUT)
HX = SPT[-1] + TH_ * .001
def holed(o):
    q = cyl("cutter", .24, 1.0, (0, 0, 0), M_HOLE, 24); q.rotation_euler = NH.to_track_quat("Z", "Y").to_euler(); q.location = onp(SPT, UH) + NH * 1.0; return carve(o, [idx(q, 1, list(o.data.materials) if len(o.data.materials) > 1 else [o.data.materials[0], M_HOLE])])
SP = sweep("Spout", SPT, 1.05, .90, M_ALU); SP.data.materials.append(M_HOLE); holed(SP); smooth(SP); adopt(E_N, SP); windows(SP, WX)
HS = sweep("Spout half", SPT, 1.05, .90, M_ALU, M_CUTY, halfy=True); holed(HS); windows(HS, WCUT)
o = sweep("Hole tube", [PH - NH * .02, PH - NH * .55], .20, .15, M_HOLE); adopt(E_N, o); windows(o, WX)
o = curve_obj("Hole rim", [PH + (TH_ * math.cos(a) + Vector((0, 1, 0)) * math.sin(a)) * .26 for a in (2 * math.pi * k / 32 for k in range(32))], .035, M_ALU, True); adopt(E_N, o); windows(o, WX + WCUT)
M_RGL = emat("Hole ring", (.22, .80, 1.0), 1.0)[0]; glow_by(M_RGL, lambda t: seg_on(t, S_[7] + .3, S_[8], .4) * .9 + seg_on(t, S_[9], S_[10], .3) + seg_on(t, S_[12], T_RISES, .3), (.25, .82, 1.0), 3.0); o = no_diffuse(curve_obj("Hole ring", [PH + NH * .06 + (TH_ * math.cos(a) + Vector((0, 1, 0)) * math.sin(a)) * .46 for a in (2 * math.pi * k / 48 for k in range(48))], .035, M_RGL, True)); windows(o, [(S_[7] + .25, S_[8]), (S_[9], S_[10]), (S_[12], S_[13])])
o = cyl("Spout collar", 1.55, 1.4, (-1.9, 0, 10.6), M_BLK, 48, None, "X"); bevel_mod(o, .15, 2); adopt(E_N, o); windows(o, WX); o = sweep("Collar half", [(-1.2, 0, 10.6), (-2.6, 0, 10.6)], 1.55, 1.05, M_BLK, M_CUTY, halfy=True); windows(o, WCUT)
for k in range(9): o = curve_obj("Spout spring", [(-2.8 - .16 * k + .16 * a / 6.28, 1.17 * math.cos(a), 10.6 + 1.17 * math.sin(a)) for a in (2 * math.pi * j / 24 for j in range(25))], .055, M_STL); adopt(E_N, o); windows(o, WX)
# guard, hose, lever, plunger, stem
G_ = bez([(1.2, 0, 9.0), (1.0, 0, 6.4), (2.4, 0, 4.1), (8, 0, 3.4), (14, 0, 3.9), (17.6, 0, 6.6), (17.0, 0, 10.0)], 60); o = curve_obj("Guard", G_, .42, M_BLK); adopt(E_N, o); windows(o, WX + WCUT)
HSE = bez([(17.0, 0, 12.0), (21, 0, 12.3), (27, .5, 11.5), (34, 2, 6), (40, 5, -6), (44, 8, -24)], 60); o = sweep("Swivel", [(17.0, 0, 12.0), (19.6, 0, 12.1)], 1.45, 0, M_STL); adopt(E_N, o); windows(o, WX + WCUT); o = sweep("Hose", HSE, 1.15, 0, M_BLK); adopt(E_N, o); windows(o, WX + WCUT)
E_L = empty("Lever rig"); adopt(E_N, E_L); bake_loc(E_L, lambda t: (4.4, 0, ZA(t))); bake_rot(E_L, lambda t: (0, -math.atan2(ZB(t) - ZA(t), 11.1), 0))
bm = bmesh.new(); add_box(bm, -.5, 11.4, -.62, .62, -.42, -.10); o = mesh_obj("Lever", bm, M_ALU); bevel_mod(o, .12, 3); adopt(E_L, o); windows(o, WX + WCUT); o = cyl("Lever pivot", .34, 1.7, (0, 0, -.25), M_STL, 32, None, "Y"); adopt(E_L, o); windows(o, WX + WCUT); o = curve_obj("Pivot mark", [(.62 * math.cos(a), -.9, -.25 + .62 * math.sin(a)) for a in (2 * math.pi * k / 40 for k in range(40))], .05, M_RD, True); no_diffuse(o); adopt(E_L, o); windows(o, [(T_LEVER - .1, S_[15])])
E_P = empty("Plunger rig"); adopt(E_N, E_P); bake_loc(E_P, lambda t: (4.4, 0, ZA(t) - 8.6)); o = cyl("Plunger", .24, 4.6, (0, 0, 10.7), M_STL, 32); adopt(E_P, o); windows(o, WCUT); o = cyl("Plunger notch", .16, .34, (0, 0, 13.12), M_BRS, 32); adopt(E_P, o); windows(o, WCUT); o = cyl("Plunger tip", .24, 1.0, (0, 0, 8.75), M_STL, 32); adopt(E_P, o); windows(o, WX)
E_V = empty("Valve rig"); bake_loc(E_V, lambda t: (8, 0, lift(t))); q = [cyl("Poppet", 1.02, .30, (0, 0, 12.05), M_BRS, 48), cyl("Poppet seal", .92, .16, (0, 0, 11.86), M_DISC, 48), cyl("Stem", .17, 4.5, (0, 0, 9.85), M_STL, 24)]; adopt(E_V, *q); [windows(o, WCUT) for o in q]; o = cyl("Stem tip", .17, 1.7, (0, 0, 8.55), M_STL, 24); E_V2 = empty("Stem rig"); adopt(E_N, E_V2); bake_loc(E_V2, lambda t: (8, 0, lift(t))); adopt(E_V2, o); windows(o, WX)
SG = curve_obj("Valve spring", [(.62 * math.cos(a), .62 * math.sin(a), a / (2 * math.pi) / 4.5) for a in (2 * math.pi * 4.5 * k / 140 for k in range(141))], .07, M_STL); SG.location = (8, 0, 0); bake_loc(SG, lambda t: (8, 0, 12.2 + lift(t))); bake_scale(SG, lambda t: (1, 1, 1.05 - lift(t))); windows(SG, WCUT)
# gloved hand on the lever: four fingers move with it, the palm sits behind the grip
M_GLV, _b = mat("Work glove", (.36, .17, .055), .72); noise_bump(M_GLV, 5.0, .35); M_GLD, _b = mat("Glove back", (.10, .085, .075), .85); noise_bump(M_GLD, 14.0, .4)
def ell(n_, loc, s_, m_): o = sphere(n_, 1.0, m_, loc, sub=4); o.scale = s_; smooth(o); return o
for k in range(4):
    x = 6.4 + 1.42 * k; r_ = (.66, .70, .69, .60)[k]; P_ = bez([(x + .2, 3.0, 4.6), (x + .1, 3.3, 1.4), (x, 2.5, -.7), (x - .05, .7, -1.55), (x - .1, -1.1, -1.45), (x - .1, -2.05, -.45), (x - .1, -2.1, .25)], 48); o = sweep("Finger", P_, lambda u, r_=r_: r_ * (1.0 + .06 * math.cos(u * 21)) * (1 - .10 * u), 0, M_GLV, seg=20); tp = ell("Finger tip", tuple(P_[-1]), (r_ * .9, r_ * .9, r_ * .95), M_GLV); adopt(E_L, o, tp); [windows(q, WHND) for q in (o, tp)]
for o in (ell("Palm", (13.2, 3.9, 11.4), (3.3, 1.5, 3.2), M_GLD), sweep("Thumb", bez([(15.2, 3.2, 13.2), (13.2, 2.2, 14.7), (11.4, .3, 15.05), (10.2, -1.2, 14.85)], 30), lambda u: .86 - .12 * u, 0, M_GLV, seg=20), ell("Thumb tip", (10.2, -1.2, 14.85), (.76, .76, .74), M_GLV), sweep("Sleeve", bez([(14.6, 4.4, 12.0), (18, 6.5, 14), (24, 11, 17), (34, 18, 21)], 30), lambda u: 2.1 + 1.6 * ease(u * 2.2) , 0, M_GLD, seg=32)): adopt(E_N, o); windows(o, WHND)
# diaphragm: a rubber disc that domes up; the pin under it holds two balls in the plunger notch
bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=40, y_segments=40, size=1.0)
for v in bm.verts:
    x, y = v.co.x, v.co.y; v.co.x, v.co.y = x * math.sqrt(max(0, 1 - y * y / 2)), y * math.sqrt(max(0, 1 - x * x / 2)); r_ = min(1.0, math.hypot(v.co.x, v.co.y)); v.co.z = (1 - r_ * r_) ** 1.3; v.co.x *= 1.36; v.co.y *= 1.36
DI = mesh_obj("Diaphragm", bm, M_DISC); smooth(DI); md = DI.modifiers.new("t", "SOLIDIFY"); md.thickness = .10; carve(DI, []); smooth(DI); bake_loc(DI, lambda t: (4.4, 0, 13.75)); bake_scale(DI, lambda t: (1, 1, -.10 + .75 * yank(t) + .06 * math.sin(t * 40) * suck(t) * (1 - yank(t)))); windows(DI, WCUT); half(DI, CTFR := idx(hidden(box("Front cutter 2", -60, 60, -30, -.02, -60, 60, M_DISC)), 0, [M_DISC]))
o = cyl("Diaphragm cap", .42, .20, (0, 0, 0), M_BRS, 40); bake_loc(o, lambda t: (4.4, 0, 13.72 + .62 * yank(t))); windows(o, WCUT); o = cyl("Pin", .11, .80, (0, 0, 0), M_BRS, 24); bake_loc(o, lambda t: (4.4, 0, 13.30 + .62 * yank(t))); windows(o, WCUT)
for sx in (-1, 1): o = sphere("Ball", .15, M_STL, sub=3); bake_loc(o, lambda t, sx=sx: (4.4 + sx * lerp(.30, .15, yank(t)), -.05, 13.10)); windows(o, WCUT)
glow_by(M_DISC, lambda t: seg_on(t, T_DISC - .5, S_[15], .3) * .8, (1.0, .14, .04), 1.0); glow_by(M_BRS, lambda t: seg_on(t, S_[15], S_[15] + .8, .1) * .8, (1.0, .6, .2), 1.0)
# thin air tube from the hole to the space above the disc, and the side port of the narrow spot
AIRP = bez([PH - NH * .1, onp(SPT, UH - .03) + NH * .62] + [onp(SPT, u) + nrm(SPT, u)[0] * .66 for u in (.72, .55, .38, .22, .08)] + [(-1.0, 0, 9.98), (-.75, 0, 10.9), (-.45, 0, 12.0), (.5, 0, 12.75), (1.9, 0, 13.3), (2.7, 0, 14.75), (3.5, 0, 14.75)], 160)
M_TUB, _b = mat("Air tube", (.10, .42, .55), .12, alpha=.42); coat(M_TUB, .8, .04); grow_ = lambda t: clamp01((t - T_TUBE + .1) / (T_HANDLE - T_TUBE + .35)); glow_by(M_TUB, lambda t: .10 + seg_on(t, S_[10], S_[12], .5) * .55 + .15 * suck(t), (.15, .75, 1.0), 1.0); o = sweep("Air tube", AIRP, .19, .13, M_TUB, seg=16); windows(o, WCUT)
o = no_diffuse(curve_obj("Air tube light", AIRP, .06, M_CY)); bake_scalar(o.data, "bevel_factor_end", [max(.001, grow_(t)) for t in TS]); windows(o, [(S_[10], S_[11])])
PORT = bez([(1.42, 0, 10.9), (1.42, 0, 12.1), (2.2, 0, 13.0), (3.0, 0, 14.35), (3.6, 0, 14.45)], 40); M_PRT, _b = mat("Port tube", (.6, .35, .05), .15, alpha=.45); glow_by(M_PRT, lambda t: .1 + seg_on(t, T_NARROW, S_[12], .4) * .6 + .9 * suck(t), (1.0, .50, .08), 1.0); o = sweep("Port tube", PORT, .17, .12, M_PRT, seg=16); windows(o, WCUT)
# ---------- fuel ----------
PHF = integ(lambda t: 26 * fl(t)); FAM = lambda t: fl(t); M_FL = fluid("Fuel moving", (1.0, .48, .06), PHF, .42, amount=FAM); M_FS = fluid("Fuel still", (1.0, .48, .06), PHF, .42)
for m_ in (M_FL, M_FS): b = bsdf_of(m_); b.inputs["Specular IOR Level"].default_value = 0; b.inputs["Coat Weight"].default_value = 0   # the flat cut face would mirror the lamp panels
o = sweep("Fuel in", [(17.3 - .25 * k, 0, 12.2) for k in range(35)], .83, 0, M_FS, halfy=True); windows(o, WCUT); o = lathe("Fuel chamber", [(0, 11.62), (1.22, 11.62), (1.22, 13.2), (0, 13.2)], M_FS, 48); o.location = (8, 0, 0); half(o, CTFR); windows(o, WCUT)
OUT = [Vector((8.6 - .2 * k, 0, 10.6)) for k in range(48)] + SPT[1:]; LO = [0.0]
for a, b in zip(OUT[:-1], OUT[1:]): LO.append(LO[-1] + (b - a).length)
def rout(u):
    x = OUT[min(len(OUT) - 1, int(u * (len(OUT) - 1) + .5))].x
    return (.75 if x > 3.4 else lerp(.75, .34, ease((3.4 - x) / 2.0)) if x > 1.4 else lerp(.34, .87, ease((1.4 - x) / 3.2)))
o = sweep("Fuel out", OUT, rout, 0, M_FL, halfy=True); windows(o, WCUT); o = lathe("Fuel seat", [(0, 10.0), (.72, 10.0), (.72, 11.7), (0, 11.7)], M_FL, 40); o.location = (8, .01, 0); half(o, CTFR); windows(o, WCUT)
BEAD = src(sphere("Bead src", 1.0, M_FUEL, sub=2)); AIRB = src(sphere("Air src", 1.0, M_AIR, sub=2)); LT = LO[-1]
pathflow("Fuel beads", OUT, 130, integ(lambda t: 26 * fl(t) / LT), BEAD, .085, .5, FAM, WCUT, bore=lambda g, x: g.sub(g.add(g.mul(g.smooth(x, -1.8, 1.4, .87, .34), g.m("LESS_THAN", x, 1.4)), g.mul(g.smooth(x, 1.4, 3.4, .34, .75), g.m("GREATER_THAN", x, 1.39999))), .13))
pathflow("Fuel beads in", [(17.3 - .25 * k, 0, 12.2) for k in range(38)], 34, integ(lambda t: 26 * fl(t) / 9.3), BEAD, .085, .6, None, WCUT, bore=lambda g, x: g.val(v=.70))
AFL = integ(lambda t: .42 * air(t)); pathflow("Air beads", AIRP, 60, AFL, AIRB, .105, .02, lambda t: clamp01(air(t) * 1.4), WCUT); OUTA = bez([PH + NH * 5 + TH_ * 2.0, PH + NH * 2.4 + TH_ * .5, PH + NH * .6, PH - NH * .2], 30)
pathflow("Air in", OUTA, 26, integ(lambda t: .9 * air(t)), AIRB, .10, lambda u: 2.6 * (1 - u) ** 1.2, lambda t: clamp01(air(t) * 1.4) * (1 if t < S_[12] else 0), [(S_[9], S_[10] + 1.2)]); pathflow("Air in neck", bez([PH - TH_ * 7.5 + NH * .55, PH - TH_ * 4 + NH * .6, PH - TH_ * 1.2 + NH * .75, PH - NH * .1], 30), 30, integ(lambda t: .7 * air(t)), AIRB, .10, lambda u: .8 * (1 - u), lambda t: clamp01(air(t) * 1.4), [(S_[12], S_[14])])
pathflow("Port beads", PORT[::-1], 14, integ(lambda t: .8 * fl(t) + 1.6 * suck(t)), AIRB, .075, .02, lambda t: max(air(t), suck(t) * .9), WCUT)
# stream out of the spout, filler neck, tank
STR = bez([TIP - TH_ * .3, TIP + TH_ * 2.0 + Vector((0, 0, -.3)), TIP + TH_ * 5.0 + Vector((0, 0, -1.4)), TIP + TH_ * 8.0 + Vector((0, 0, -3.0))], 40); PST = integ(lambda t: 34 * fl(t)); M_ST = fluid("Stream", (1.0, .50, .07), PST, .62, gain=.5, scale=(.35, 4), amount=FAM); o = sweep("Stream", STR, lambda u: .82 - .18 * u + .05 * math.sin(u * 19), 0, M_ST); windows(o, WF + WTIP)
def under(m_, lv):
    """hide the part of a liquid above the level lv(t)"""
    g = G(m_.node_tree); b = bsdf_of(m_); ge = g.N.new("ShaderNodeNewGeometry"); x_ = g.N.new("ShaderNodeSeparateXYZ"); g.L(ge.outputs["Position"], x_.inputs[0]); k = g.m("LESS_THAN", x_.outputs[2], g.val(lv)); lk = b.inputs["Alpha"].links; a0 = lk[0].from_socket if lk else b.inputs["Alpha"].default_value; g.L(g.mul(a0, k), b.inputs["Alpha"])
    lk = b.inputs["Emission Strength"].links; e0 = lk[0].from_socket if lk else b.inputs["Emission Strength"].default_value; g.L(g.mul(e0, k), b.inputs["Emission Strength"]); return m_
NCK = bez([(-10.3, 0, 7.6), (-13.4, 0, 4.6), (-18.8, 0, -.8), (-25, 0, -7.0), (-33, 0, -12.5), (-42, 0, -15.0)], 80); WN = WF + [(S_[12], S_[14])]
M_GLC, _b = emat("Glass cut", (.45, .75, .95), .55); o = sweep("Neck glass", NCK, 2.45, 2.25, M_GLS); windows(o, WNF); o = sweep("Neck glass half", NCK, 2.45, 2.25, M_GLS, M_GLC, halfy=True); windows(o, WNH); o = curve_obj("Neck rim", [NCK[0] + (nrm(NCK, 0)[0] * math.cos(a) + Vector((0, 1, 0)) * math.sin(a)) * 2.42 for a in (2 * math.pi * k / 64 for k in range(64))], .24, M_BLK, True); windows(o, WF)
M_NF = under(fluid("Neck fuel", (1.0, .47, .05), lambda t: 1.5 * t, .50, gain=.25, scale=(.25, 2.0)), lev); o = sweep("Neck fuel half", NCK, 2.18, 0, M_NF, halfy=True); windows(o, [(S_[2], S_[3]), (S_[12], S_[14])])
o = pathflow("Splash beads", bez([TIP + TH_ * 6 + Vector((0, 0, -3.5)), TIP + TH_ * 4 + NH * .5, PH + NH * .8 + TH_ * .8, PH + NH * .1], 30), 46, lambda t: .98 * ease((t - T_SPLASH + .10) / .42), BEAD, .17, lambda u: 2.0 - 1.4 * u, lambda t: 1.0 if t > T_SPLASH - .1 else 0.0, [(S_[18], S_[19])])
TK = (-70, -36, -11, 11, -27, -11.5); o = box("Tank", *TK, M_GLS); bevel_mod(o, 2.4, 6); smooth(o); windows(o, WF); o = curve_obj("Tank edge", [(x, y, -11.4) for x, y in [(-68, -10.8), (-38, -10.8), (-36.2, -9), (-36.2, 9), (-38, 10.8), (-68, 10.8), (-69.8, 9), (-69.8, -9)]], .12, M_CY, True); no_diffuse(o); windows(o, WF)
M_TF = fluid("Tank fuel", (1.0, .47, .05), lambda t: .8 * t, .55, gain=.0); bm = bmesh.new(); add_box(bm, -69.3, -36.7, -10.4, 10.4, 0, 1); o = mesh_obj("Tank fuel", bm, M_TF); bevel_mod(o, .02, 1); o.location.z = -26.5; bake_scale(o, lambda t: (1, 1, 14.4 * tnk(t))); windows(o, WF); pathflow("Pipe stream", bez([STR[-1], (-27, 0, -8.6), (-34, 0, -13.6), (-41, 0, -15.8), (-44, 0, -19)], 40), 60, integ(lambda t: 1.3 * fl(t)), BEAD, .22, 1.3, FAM, WF)
CX, CZ = -26.0, 2.2; o = lathe("Small canister", [(0, -3.4), (2.7, -3.4), (3.0, -3.1), (3.0, 3.0), (2.7, 3.4), (.9, 3.5), (.9, 4.2), (0, 4.2)], M_BLK, 64); o.location = (CX, -1.5, CZ); windows(o, WF); o = curve_obj("Canister band", [(CX + 3.03 * math.cos(a), -1.5 + 3.03 * math.sin(a), CZ + 1.6) for a in (2 * math.pi * k / 64 for k in range(64))], .10, M_GO, True); no_diffuse(o); windows(o, [(C2 + .45, C4), (S_[1], S_[2])]); o = curve_obj("Vapour hose", bez([(CX, -1.5, CZ + 4.0), (CX - 1, -1.5, CZ + 6.5), (CX - 8, -1.5, CZ + 5.5), (-42, -1.5, -4), (-46, 0, -11.5)], 60), .55, M_BLK); windows(o, WF)
# the drop under the hole: hangs in frame 1, falls, forms again for the last frame
DR = lathe("Drop", [(0, -.42), (.18, -.38), (.29, -.24), (.31, -.10), (.24, .08), (.11, .25), (.03, .38), (0, .40)], M_DROP, 32); T_F = [1.15, S_[24] + .15]
def dz(t):
    for q in T_F:
        if q <= t < q + .6: return -.5 * 380 * (t - q) ** 2 * .35
    return 0.0
def dsz(t):
    if t < T_F[0] + .6: return .9
    if t < C2 + .01: return .3
    if t < T_F[1] + .6: return .9 * ease((t - S_[23]) / 1.2) if t >= S_[23] else .01
    return .9 * ease((t - T_F[1] - .6) / (DUR - .1 - T_F[1] - .6))
adopt(E_N, DR); bake_loc(DR, lambda t: tuple(PH + NH * .02 + Vector((0, 0, -.34 * dsz(t) + dz(t))))); bake_scale(DR, lambda t: (dsz(t),) * 3); windows(DR, WP)
# pump side, canopy, wet ground
box("Pump panel", -34, 40, 5.0, 9, -70, 30, M_PNL, bevel=.4); o = bpy.data.objects["Pump panel"]; windows(o, WP); o = cyl("Hook", .55, 7.5, (9.5, 2.0, 2.45), M_STL, 32, None, "Y"); windows(o, WP); o = cyl("Hook cap", .85, .4, (9.5, -1.6, 2.45), M_STL, 32, None, "Y"); windows(o, WP); o = box("Panel light", -33, 39, 4.85, 5.0, 24.5, 25.3, M_LMY); windows(o, WP)
o = box("Ground", -400, 400, -200, 500, -96, -95, M_WET); windows(o, WX); o = box("Canopy", -260, 260, -60, 330, 200, 214, M_WHT); windows(o, WX); o = boxes("Canopy lamps", [(x, x + 34, y, y + 18, 198.5, 200) for x in (-220, -140, -60, 20, 100, 180) for y in (-20, 60, 140, 220, 300)], M_LMP); windows(o, WX); o = box("Canopy edge", -260, 260, 328, 331, 199, 215, M_LMY); windows(o, WX)
for x in (-150, 40, 170): o = box("Far pump", x, x + 44, 190, 220, -95, 60, M_WHT, bevel=3); windows(o, WX); o = box("Far pump light", x + 4, x + 40, 189, 190, 25, 48, M_LMP); windows(o, WX); o = box("Far pump band", x, x + 44, 189, 190, 60, 66, M_LMY); windows(o, WX)
o = box("Ground cut", -120, 120, -80, 120, -46, -45, M_WET); windows(o, WCUT)

# ---------- C: the charcoal canister ----------
CR, CH = 5.0, 12.0; wet = lambda t: -7.5 + 9.0 * ease((t - S_[22] - .5) / (TD - S_[22] - .7)) if t >= S_[22] else -30
M_CHR, _b = mat("Charcoal", (.012, .011, .011), .75); noise_bump(M_CHR, 7.0, .8); g = G(M_CHR.node_tree); ge = g.N.new("ShaderNodeNewGeometry"); x_ = g.N.new("ShaderNodeSeparateXYZ"); g.L(ge.outputs["Position"], x_.inputs[0]); k_ = g.smooth(g.sub(g.val(wet), x_.outputs[2]), -.4, .3); g.L(g.add(g.mul(k_, -.68), .75), _b.inputs["Roughness"]); g.L(g.mixc(k_, (.075, .068, .064), (.030, .016, .006)), _b.inputs["Base Color"])
sh = lathe("Canister shell", [(0, -CH / 2 - .5), (CR + .1, -CH / 2 - .5), (CR + .45, -CH / 2 - .1), (CR + .45, CH / 2 + .2), (CR + .1, CH / 2 + .6), (1.0, CH / 2 + .7), (1.0, CH / 2 + 2.2), (.7, CH / 2 + 2.2), (.7, CH / 2 + .3), (CR - .1, CH / 2 + .2), (CR, CH / 2), (CR, -CH / 2), (0, -CH / 2)], M_BLK, 96); sh.data.materials.append(M_CUTY); sh.location = (XC, 0, 0); half(sh, idx(hidden(box("Canister cutter", XC - 20, XC + 20, -20, 0, -30, 30, M_CUTY)), 1, [M_BLK, M_CUTY])); windows(sh, WCAN)
R1 = random.Random(5); GP, GR, GS = [], [], []
for i in range(1500):
    r_, a, z = (CR - .35) * math.sqrt(R1.random()), R1.uniform(0, math.pi), R1.uniform(-CH / 2 + .3, CH / 2 - 1.0); GP.append((XC + r_ * math.cos(a), r_ * math.sin(a) * (.35 if i % 2 else 1.0) + .15, z)); GR.append((R1.uniform(0, 6), R1.uniform(0, 6), R1.uniform(0, 6))); q = R1.uniform(.34, .62); GS.append((q, q * R1.uniform(.7, 1), q))
o = instances("Charcoal bits", GP, src(sphere("Bit src", 1.0, M_CHR, sub=2, lump=.55, seed=3)), GR, GS); windows(o, WCAN)
VPT = bez([(XC, -.2, 9.0), (XC, -.2, 7.0), (XC + .3, -.35, 4.2), (XC - .5, -.4, 1), (XC + .3, -.4, -2.6)], 40); VAP = src(sphere("Vapour src", 1.0, M_VAP, sub=2)); pathflow("Vapour", VPT, 90, integ(lambda t: .34), VAP, .10, lambda u: 0.1 if u < .3 else 2.6 if u < .8 else 4.4, lambda t: ease((t - S_[21]) / .4) * (1 - ease((t - S_[22]) / .3)), [(S_[21], S_[22] + .3)])
o = pathflow("Vapour wait", VPT, 26, integ(lambda t: .2), VAP, .08, lambda u: 0.1 if u < .3 else 2.4 if u < .8 else 4.0, lambda t: 1.0, [(S_[19], S_[21])])
M_CF = under(fluid("Canister fuel", (1.0, .45, .05), lambda t: 6 * t, .22, gain=.35, scale=(.3, 3)), wet); o = sweep("Canister fuel", [(XC, .0, -5.9 + .3 * k) for k in range(40)], CR - .1, 0, M_CF, halfy=True); windows(o, [(S_[22], TD)])
M_CS = fluid("Canister stream", (1.0, .50, .07), lambda t: 30 * t, .6, gain=.5, scale=(.4, 4), amount=lambda t: ease((t - S_[22] - .15) / .25)); o = sweep("Canister stream", bez([(XC, -.1, 14), (XC, -.1, 8), (XC + .3, -.15, 3), (XC - .1, -.15, -5)], 40), lambda u: .55 + .08 * math.sin(u * 30), 0, M_CS); windows(o, [(S_[22], TD)])
o = curve_obj("Canister hose", bez([(XC, 0, 7.8), (XC, 0, 12), (XC + 3, 2, 17), (XC + 12, 6, 20)], 40), 1.05, M_BLK); windows(o, WCAN); o = box("Canister floor", XC - 60, XC + 60, -40, 60, -8.2, -7, M_WET); windows(o, WCAN)
# ---------- D: dashboard with the check engine light ----------
M_DSH, _b = mat("Dash", (.010, .011, .013), .35); noise_bump(M_DSH, 30.0, .15); o = box("Dash panel", XD - 40, XD + 40, 2, 4, -40, 40, M_DSH); windows(o, WD); M_ENG = emat("Engine lamp", (1.0, .42, .03), 1.0)[0]; blink = lambda t: ease((t - T_CHECK + .28) / .06) * (.80 + .20 * math.cos((t - T_CHECK) * 11)); glow_by(M_ENG, lambda t: .03 + blink(t), (1.0, .40, .03), 9.0)
ENG = [(-5.0, -2.6), (-5.0, -.9), (-6.6, -.9), (-6.6, -2.4), (-7.6, -2.4), (-7.6, 2.0), (-6.6, 2.0), (-6.6, .5), (-5.0, .5), (-5.0, 2.4), (-3.2, 2.4), (-2.2, 3.4), (-.9, 3.4), (-.9, 4.4), (-2.8, 4.4), (-2.8, 5.4), (3.0, 5.4), (3.0, 4.4), (1.0, 4.4), (1.0, 3.4), (3.4, 3.4), (4.8, 1.9), (5.6, 1.9), (5.6, .5), (6.6, .5), (6.6, 1.6), (7.8, 1.6), (7.8, -3.6), (6.6, -3.6), (6.6, -2.4), (5.6, -2.4), (5.6, -3.8), (4.4, -5.0), (-1.6, -5.0), (-4.0, -2.6)]
o = curve_obj("Engine lamp", [(XD + x * .8, 1.6, z * .8) for x, z in ENG], .30, M_ENG, True); windows(o, WD); M_DIM, _b = emat("Dial", (.35, .55, .75), .5)
for sx in (-1, 1):
    X0 = XD + sx * 15.5; o = curve_obj("Dial rim", [(X0 + 9.2 * math.cos(a), 1.7, 9.2 * math.sin(a)) for a in (2 * math.pi * k / 90 for k in range(90))], .28, M_STL, True); windows(o, WD)
    o = boxes("Dial ticks", [(X0 - .1 + 8 * math.cos(a), X0 + .1 + 8 * math.cos(a), 1.6, 1.8, 8 * math.sin(a) - .5, 8 * math.sin(a) + .5) for a in (math.radians(215 - 25 * k) for k in range(11))], M_DIM); windows(o, WD); o = curve_obj("Needle", [(X0, 1.4, 0), (X0 + 7 * math.cos(2.2 + .5 * sx), 1.4, 7 * math.sin(2.2 + .5 * sx))], .16, M_RD); windows(o, WD)

# =====================================================================================================
# light, world, volume
# =====================================================================================================
cool, warm, yel = (.62, .80, 1.0), (1.0, .82, .60), (1.0, .60, .16); WXF = WF + WH
for nm, loc, sz, en, rgb, tg, W_ in (("X key", (-14, -20, 34), 16, 21000, (.85, .93, 1.0), (-2, 0, 7), WX), ("X fill", (22, -30, 4), 18, 5200, cool, (0, 0, 7), WX), ("X rim", (10, 22, 26), 12, 17000, yel, (0, 0, 9), WXF), ("X low", (-20, -12, -14), 10, 3000, cool, (-14, 0, 2), WX), ("X side", (-34, -6, 10), 8, 5200, yel, (-12, 0, 5), WP), ("Tank glow", (-52, 0, -44), 26, 16000, yel, (-52, 0, -15), WF), ("Tank top", (-46, -24, 14), 18, 15000, cool, (-50, 0, -18), WF),
    ("N key", (-12, -24, 30), 14, 16000, (1, .95, .88), (3, 0, 10), WCUT), ("N front", (4, -30, 12), 12, 4200, cool, (3, 0, 10), WCUT), ("N rim", (14, 16, 26), 9, 12000, yel, (4, 0, 12), WCUT), ("N tip", (-26, -12, -4), 8, 4200, cool, (-15, 0, 2), WCUT), ("N back", (-6, 22, 4), 14, 7000, (.25, .50, 1.0), (0, 0, 9), WCUT),
    ("C key", (XC - 14, -20, 18), 9, 15000, warm, (XC, 0, 0), WCAN), ("C fill", (XC + 16, -18, 4), 12, 6500, cool, (XC, 0, 0), WCAN), ("C rim", (XC + 8, 14, 16), 8, 12000, yel, (XC, 0, 2), WCAN), ("D top", (XD, -14, 26), 14, 2600, cool, (XD, 2, 0), WD)): _, d_ = area(nm, loc, sz, 0, rgb, tg); lit(d_, W_, en)
spot("Beam X", (-4, 16, 60), (-6, 0, 4), 120000, (.75, .88, 1.0), 34, WXF + WP); spot("Beam N", (26, 12, 40), (2, 0, 10), 90000, (.80, .90, 1.0), 22, WCUT); spot("Beam C", (XC + 24, -6, 28), (XC, 0, 0), 60000, warm, 20, WCAN); finish_lights()
sky([(0.0, (.010, .016, .030)), (.25, (.014, .024, .046)), (.45, (.010, .020, .046)), (1.0, (.003, .006, .016))], 1.0)
haze("Air X", (-60, 40, -14, 30, -40, 62), .0016, WXF); haze("Air N", (-24, 30, -10, 14, -20, 42), .0030, WCUT); haze("Air C", (XC - 22, XC + 24, -12, 14, -6.93, 30), .0035, WCAN)
FST = lambda t, d: 8.0 if d > 40 else 5.6 if d > 18 else 9.0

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
PV = Vector(PH); q_ = lambda v: tuple(v)
FC, FT = (5.5, -43, 7.2), (11.0, 0, 9.4)
SHOTS = [
    (0.0, FC, FT, 50, "cut"), (C2 - .02, (7.4, -37, 6.4), (11.2, 0, 9.2), 50),
    (C2, (-20.0, -19.5, 5.6), (CX, -1.5, 2.6), 50, "cut"), (C4 - .02, (-22.4, -17.5, 4.4), (CX, -1.5, 2.6), 50),
    (C4, (-9, -56, 15), (6.0, 0, 8.4), 50, "cut"), (S_[1] - .02, (-2, -46, 12), (8.0, 0, 8.8), 50),
    (S_[1], (-31.0, -17.5, -1.0), (CX, -1.5, 2.4), 50, "cut"), (S_[2] - .02, (-29.4, -16.0, .2), (CX, -1.5, 2.5), 50),
    (S_[2], (-10.0, -33, 9.0), (-12.0, 0, 4.2), 50, "cut"), (S_[3] - .02, (-16.4, -18.0, 3.2), (-15.2, 0, 1.8), 50),
    (S_[3], (-24, -142, 12), (-46, 0, -11), 50, "cut"), (S_[4] - .02, (-36, -118, 4), (-50, 0, -14), 50),
    (S_[4], (-4, -32, 13), (-12, 0, 5), 50, "cut"), (S_[5] - .02, (-9, -28, 9), (-13.5, 0, 4), 50),
    (S_[5], (34, -48, 24), (7.0, 0, 9.0), 50, "cut"), (S_[7] - .02, (12, -50, 14), (6.0, 0, 8.4), 50),
    (S_[7], (-7.0, -17.0, -3.4), (-13.6, 0, 3.4), 50, "cut"), (S_[8] - .02, (-10.8, -8.8, -4.2), (-14.55, 0, 2.55), 50),
    (S_[8], (3, -92, 12), (1.5, 0, 7.6), 50, "cut"), (S_[9], (-3, -72, 10), (-1.5, 0, 7.4), 50), (S_[10] - .02, (-14, -17, 2.5), (-14.2, 0, 2.6), 50),
    (S_[10], (-14, -19, 3.5), (-13.6, 0, 3.6), 50, "cut"), (S_[10] + 1.6, (-7, -24, 9.5), (-6.0, 0, 9.0), 50), (S_[11] - .02, (2.6, -21, 12.6), (2.4, 0, 12.0), 50),
    (S_[11], (3.4, -17, 11.8), (2.0, 0, 11.6), 50, "cut"), (T_PULLS, (1.2, -14.0, 11.4), (1.4, 0, 11.5), 50), (S_[12] - .02, (-1.0, -28, 9.5), (-3.4, 0, 9.0), 50),
    (S_[12], (-17, -19, 1.2), (-15.2, 0, 1.9), 50, "cut"), (S_[14] - .02, (-14.0, -16.5, 2.6), (-15.0, 0, 1.6), 50),
    (S_[14], (5.6, -15.5, 14.4), (4.2, 0, 13.0), 50, "cut"), (T_DISC + .4, (4.8, -13.0, 13.8), (4.2, 0, 13.0), 50), (T_LEVER, (6.0, -22, 11.6), (5.2, 0, 10.6), 50), (S_[15] - .02, (6.0, -20, 11.0), (5.2, 0, 10.2), 50),
    (S_[15], (9.6, -16, 12.4), (7.8, 0, 11.2), 50, "cut"), (S_[16] - .02, (9.4, -14.8, 12.2), (7.8, 0, 11.2), 50),
    (S_[16], (7, -52, 12), (5.0, 0, 9.0), 50, "cut"), (S_[17] - .02, (1, -88, 11), (1.5, 0, 7.6), 50),
    (S_[17], (-66, -112, 6), (-52, 0, -16), 50, "cut"), (S_[18] - .02, (-52, -118, 4), (-48.5, 0, -12), 50),
    (S_[18], (-18.5, -19, 1.4), (-15.6, 0, 1.2), 50, "cut"), (TE - .02, (-16.0, -16, 2.2), (-15.2, 0, 1.6), 50),
    (TE, (-30, -132, 0), (-47, 0, -12), 50, "cut"), (S_[19] - .02, (-43, -112, -4), (-51.5, 0, -16), 50),
    (S_[19], (XC + 9, -32, 9), (XC, 0, 1.4), 50, "cut"), (S_[21], (XC + 3, -27, 5), (XC, 0, 1.0), 50), (S_[22] - .02, (XC - 1, -23, 3.4), (XC, 0, .6), 50),
    (S_[22], (XC - 6, -24, 4), (XC, 0, .2), 50, "cut"), (TD - .02, (XC - 3, -19, 1.8), (XC, 0, -1.0), 50),
    (TD, (XD + 8, -62, 5), (XD, 1.6, 0), 50, "cut"), (S_[23] - .02, (XD + 1, -33, 1), (XD, 1.6, 0), 50),
    (S_[23], (-10, -62, 17), (3.5, 0, 7.6), 50, "cut"), (S_[24], (-3, -51, 11), (8.0, 0, 8.8), 50), (DUR, FC, FT, 50),
]
cam_loc, cam_tgt, cam_lens = [], [], []
for t in TS:
    k = max(i for i, s in enumerate(SHOTS) if s[0] <= t + 1e-6)
    l0, g0, n0 = Vector(SHOTS[k][1]), Vector(SHOTS[k][2]), SHOTS[k][3]
    if k + 1 < len(SHOTS) and len(SHOTS[k + 1]) == 4:
        t0_, t1 = SHOTS[k][0], SHOTS[k + 1][0]; p = clamp01((t - t0_) / (t1 - t0_)); u = p if k == 0 or t1 - t0_ < .5 else 0.35 * p + 0.65 * ease(p)
        l0 = l0.lerp(Vector(SHOTS[k + 1][1]), u); g0 = g0.lerp(Vector(SHOTS[k + 1][2]), u); n0 = n0 + (SHOTS[k + 1][3] - n0) * u
    cam_loc.append(l0); cam_tgt.append(g0); cam_lens.append(n0)
def look_at(l, g_):
    f = (g_ - l).normalized(); x = f.cross(Vector((0, 0, 1))).normalized(); y = x.cross(f).normalized(); return Matrix((x, y, -f)).transposed().to_euler()
cam_rot = [look_at(l, g_) for l, g_ in zip(cam_loc, cam_tgt)]
for ax in range(3): bake(cam, "location", ax, [v[ax] for v in cam_loc]); bake(cam, "rotation_euler", ax, [r_[ax] for r_ in cam_rot])
bake_scalar(cam_d, "lens", cam_lens); cam_d.dof.use_dof = True
bake_scalar(cam_d, "dof.focus_distance", [(g_ - l).length for l, g_ in zip(cam_loc, cam_tgt)]); bake_scalar(cam_d, "dof.aperture_fstop", [FST(t, (g_ - l).length) for t, l, g_ in zip(TS, cam_loc, cam_tgt)])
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
AP_ = {"main": (0, 0, 8)}
def project(p, fr):
    q = cam_rot[fr].to_matrix().transposed() @ (Vector(p) - cam_loc[fr])
    if q.z >= -1e-3: return [-9999, -9999]
    k = cam_lens[fr] / 36.0 * 1920.0; return [round(540 + k * q.x / -q.z, 1), round(960 - k * q.y / -q.z, 1)]
anchors = {k: [project(p, fr) for fr in range(FRAMES)] for k, p in AP_.items()}
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4]}
for i, b in enumerate(S_): events[f"b{i}"] = round(b, 3)
events.update({k[2:].lower(): round(v, 3) for k, v in list(globals().items()) if k.startswith("T_") and isinstance(v, float)})
json.dump({"fps": FPS, "frames": FRAMES, "duration": DUR, "vo_offset": VO, "cues": C, "events": events, "anchors": anchors, "marks": MARKS}, open(os.path.join(HERE, "timeline.json"), "w"))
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
    r.resolution_percentage = int(arg("--pct", "100")); scene.frame_step = int(arg("--step", "1"))
    r.filepath = os.path.join(out, "f_"); bpy.ops.render.render(animation=True)
