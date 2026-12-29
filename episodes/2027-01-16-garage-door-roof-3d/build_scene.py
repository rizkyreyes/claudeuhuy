# This door can take your roof off (3d-143). Sets, 1 unit = 1 m: A street (0), B cut house (200), S cut house with straps (400), C rafter on the wall, 1 unit = 10 cm (600), E mini houses (800).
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
random.seed(143)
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
# =====================================================================================================
# cues and states
# =====================================================================================================
S_ = [0.0]
for i_, w_ in enumerate(WORDS[:-1]):
    if w_["text"][-1] in ".?!": S_.append(round(VO + WORDS[i_ + 1]["start"], 3))
K = lambda word, i, k=0: [t for n, t in WS if n == word and t >= S_[i] - 1e-3][k]
T_DOOR, T_ROOF, T_TOPW, T_INS, T_METAL, T_DEC, T_CHECK = K("door", 0), K("roof", 0), K("top", 1), K("inside", 2), K("metal", 3), K("decide", 3), K("check", 4)
T_TWO, T_SAME, T_OVER, T_PULLS, T_GAR, T_BIG, T_THIN = K("two", 5), K("storm", 5), K("over", 6), K("pulls", 6), K("garage", 7), K("biggest", 8), K("thin", 8)
T_PUSH, T_BEND, T_ROLL, T_POP, T_INW, T_NOWH, T_OUTW, T_UP = K("pushes", 9), K("bend", 9), K("rollers", 9), K("pop", 9), K("inside", 10), K("nowhere", 10), K("out", 11), K("up", 11)
T_NAILED, T_SLIDE, T_WHOLE, T_LIFTS, T_SIX, T_BROKEN, T_DMG = K("nailed", 12), K("slide", 13), K("whole", 13), K("lifts", 13), K("six", 14), K("broken", 14), K("damage", 14)
T_STAND, T_ONE, T_KEEP, T_BRACE, T_STAYS, T_STRAP, T_EVERY = K("standing", 15), K("one", 15), K("keep", 16), K("braces", 17), K("stays", 17), K("strap", 18), K("every", 18)
T_LIFT, T_WALLS, T_YOURS, T_RATE, T_LABEL, T_FLASH, T_MEETS = K("lift", 19), K("walls", 19), K("yours", 20), K("rating", 21), K("label", 21), K("flashlight", 22), K("meets", 22)
T_SEE, T_GOOD, T_NAILS, T_ASK, T_ADD = K("see", 23), K("good", 24), K("nails", 25), K("ask", 26), K("adding", 26)
XB, XS, XC, XE = 200.0, 400.0, 600.0, 800.0
WA = [(0, S_[1]), (S_[5], S_[6]), (S_[7], S_[9]), (T_WHOLE - .12, S_[14]), (S_[16], S_[17]), (S_[20], S_[21]), (S_[27], DUR)]
WB = [(S_[1], S_[3]), (S_[6], S_[7]), (S_[9], S_[12])]; WS_ = [(S_[3], S_[5]), (S_[17], S_[18]), (T_EVERY - .1, S_[20]), (S_[21], S_[23])]; WC = [(S_[12], T_WHOLE - .12), (S_[18], T_EVERY - .1), (S_[23], S_[27])]; WE = [(S_[14], S_[16])]
CUTS_ = sorted({a for W_ in (WA, WB, WS_, WC, WE) for a, b in W_ if a > 0} | {S_[2], S_[4], S_[10], S_[19], S_[22], S_[25]}); next_cut = lambda t: min([c for c in CUTS_ if c > t + .02] + [DUR])
CALM = [(S_[20], S_[21]), (S_[27], DUR)]; storm = lambda t: 0.0 if inwin(t, CALM) else 1.0
gust = lambda t: .6 + .4 * math.sin(t * 5.1) * math.sin(t * 2.3 + 1)
T_BRK = T_POP + .22
def drA(t):   # weak house on the street: (bend, fallen 0..1)
    if t < S_[1]: q = clamp01((t - T_DOOR + .05) / .45); return (.10 * gust(t) + .55 * ease((t - T_DOOR + .35) / .4), q * q)
    if t < T_WHOLE - .2: return (.05 * gust(t) if t < S_[7] else .10 + .05 * gust(t), 0.0)
    return (.5, 1.0)
def drB(t):   # weak house, cut open
    if t < S_[3]: return (.5, 1.0)
    if t < S_[9]: return (.08 * gust(t), 0.0)
    if t < S_[10]: q = clamp01((t - T_BRK) / .42); return (.10 + .06 * math.sin(t * 22) + .55 * ease((t - T_PUSH) / (T_BRK - T_PUSH)), q * q)
    return (.5, 1.0)
drS = lambda t: ((.035 + .02 * math.sin(t * 24)) * (1 if S_[17] <= t < S_[21] else .3), 0.0); drA2 = lambda t: (.02 * storm(t), 0.0)
def rfA(t):   # roof lift 0..1
    if t < S_[1]: q = clamp01((t - T_ROOF + .02) / 1.15); return q
    if t < T_WHOLE - .2: return 0.0
    if t < S_[14]: return clamp01((t - T_WHOLE + .05) / 1.5)
    return 3.0
def rfB(t):
    if t < S_[3]: return .035 * ease((t - T_INS) / .5) * (1 + .4 * math.sin(t * 26)) if t >= S_[2] else 0.006 * (1 + math.sin(t * 26))
    if t < S_[7]: return .008 * (1 + math.sin(t * 24)) * ease((t - T_PULLS) / .4)
    if t >= S_[10]: return .010 + .06 * ease((t - T_UP + .05) / .5) * (1 + .22 * math.sin(t * 28))
    return 0.0

# ---------- materials ----------
def coat(m_, w_=.6, r_=.05):
    try: bsdf_of(m_).inputs["Coat Weight"].default_value = w_; bsdf_of(m_).inputs["Coat Roughness"].default_value = r_
    except Exception: pass
def glow_by(m_, fn, rgb, gain): b = bsdf_of(m_); b.inputs["Emission Color"].default_value = (*rgb, 1); bake_socket(m_.node_tree, b.inputs["Emission Strength"], [gain * fn(t) for t in TS])
def turn(m_, rot):
    for n in m_.node_tree.nodes:
        if n.type == "MAPPING": n.inputs["Rotation"].default_value = rot
def lumber(name, v=1.2, tint=(1.0, 0.80, 0.56), along_x=False, rep=1.6, bright=2.6):
    m_ = pbr("rough_wood", rep, 0.0, name, bright); grade(m_, 0.9, v, tint)
    if along_x: turn(m_, (0, math.pi / 2, 0))
    return m_
seg_on = lambda t, a, b, k=.25: ease((t - a) / k) * (1 - ease((t - b + .12) / .12)) if a <= t < b else 0.0
def siding(name, tint, b=1.5): m_ = pbr("weathered_plank_siding", 0.6, 0.05, name, b); grade(m_, 0.15, 1.0, tint); return m_
M_SI1, M_SI2 = siding("Siding cream", (1.0, .84, .58), 4.6), siding("Siding blue", (.34, .62, .86), 2.6); M_LUM = lumber("Framing"); M_TRS = lumber("Trusses", along_x=True); M_PLY = pbr("plywood", 0.9, 0.1, "Sheathing", 1.0)
M_SHG = pbr("grey_roof_01", 0.5, 0.1, "Shingles", 1.3); M_KIT = pbr("painted_plaster_wall", 0.8, 0.05, "Inner wall", 1.0); grade(M_KIT, 0.4, 0.95, (0.98, 0.84, 0.64)); M_CFL = pbr("brushed_concrete", 0.5, 0.1, "Garage floor", 0.8); fix_rough(M_CFL, 0.12, 0.28); M_CON = pbr("brushed_concrete", 0.4, 0.2, "Driveway", 0.9); fix_rough(M_CON, .15, .4)
M_GRASS = pbr("leafy_grass", 0.4, 0.0, "Lawn", 0.9); grade(M_GRASS, 1.0, 1.0, (.70, 1.0, .60)); M_ASP = pbr("asphalt_02", 0.35, 0.0, "Wet road", 0.6); fix_rough(M_ASP, .06, .22); coat(M_ASP, .5, .06)
M_DW, _b = mat("Garage door", (.74, .72, .66), .35); M_DS, _b = mat("Braced door", (.74, .72, .66), .35); M_STL, _b = mat("Steel", (.62, .65, .70), .28, .6); M_DKM, _b = mat("Dark metal", (.05, .055, .06), .35, .7); M_TRIM, _b = mat("Trim", (.72, .71, .67), .4); M_INT, _b = mat("Dark inside", (.02, .02, .025), .9)
M_BRC, _b = mat("Brace steel", (.62, .65, .70), .28, .6); glow_by(M_BRC, lambda t: seg_on(t, T_BRACE - .1, S_[18], .3) + .25 * seg_on(t, S_[21], S_[22]), (1.0, .55, .10), 1.1)
stg = lambda t: max(seg_on(t, T_METAL - .2, S_[4]), .55 * seg_on(t, S_[4], S_[5]), seg_on(t, T_EVERY - .1, S_[20]), .6 * seg_on(t, T_MEETS, S_[23])); M_STP, _b = mat("Roof strap", (.72, .74, .78), .25, .6); glow_by(M_STP, stg, (1.0, .55, .10), 1.6)
M_WLP = lumber("Wall plates"); glow_by(M_WLP, lambda t: seg_on(t, T_WALLS - .2, S_[20], .3), (1.0, .50, .08), .9); M_TRP = lumber("Tied trusses", along_x=True); glow_by(M_TRP, lambda t: seg_on(t, T_LIFT, S_[20], .3), (1.0, .50, .08), .35)
M_WIN, _b = emat("Window light", (1.0, .66, .30), 3.2); M_LEAF, _b = mat("Leaves", (.030, .10, .045), .85); M_BRK = pbr("bark_brown_01", 1.0, 0.0, "Bark", 1.0); M_OAK = pbr("fine_grained_wood", 1.2, 0.0, "Oak", 2.2); M_SOFA, _b = mat("Sofa", (.62, .20, .12), .9); M_CARD = pbr("dirty_carpet", .8, .0, "Cardboard", 2.0); grade(M_CARD, .9, 1.2, (.95, .62, .36)); M_INS, _b = mat("Insulation", (.86, .55, .50), .95); noise_bump(M_INS, 7.0, .9, ((.62, .32, .30), (.96, .68, .62)))
M_DUST, _b = mat("Debris", (.70, .66, .58), .9); M_RAW = lumber("Raw wood", 1.3); M_MIR, _b = mat("Polished black", (.010, .018, .020), .10); coat(M_MIR, 1.0, .03); M_RAIN, _b = emat("Rain", (.55, .75, .90), .5, alpha=.45)
M_AIR, _b = emat("Wind over", (.25, .80, 1.0), 2.6, alpha=.80); M_AIN, _b = emat("Wind inside", (1.0, .30, .08), 3.2, alpha=.85)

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
# =====================================================================================================
# the house: walls 2.7 m, gable ridge along y; garage door in the -x wall; origin = middle of the footprint edge
# =====================================================================================================
LX, LY, HZ, RZ, OV = 3.5, 6.0, 2.7, 4.65, .42; SL = (RZ - HZ) / LX; TY = [.03 + .594 * i for i in range(11)]; DY0, DY1, DH = .75, 5.25, 2.2
def place(o, ox, oy): o.location.x += ox; o.location.y += oy; return o
def door_obj(D_, m_, strong):
    """four panel door; the Bend shape key bows it inward, D_ (hinge on the floor) drops it"""
    L_ = []; n = 18
    for p in range(4):
        z0, z1 = .005 + p * .55, .54 + p * .55
        L_ += [(-.02, .02, DY0 + (DY1 - DY0) * i / n, DY0 + (DY1 - DY0) * (i + 1) / n, z0, z1) for i in range(n)]
        L_ += [(-.032, -.02, DY0 + .14 + .72 * i / 1.0 * .78, DY0 + .14 + .72 * i * .78 + .42, z0 + .10, z1 - .10) for i in range(8)]
    d1 = boxes("Garage door", L_, m_); L2 = [(.02, .055, DY0 + .02 + s * (DY1 - DY0 - .10), DY0 + .08 + s * (DY1 - DY0 - .10), .02 + p * .55, .52 + p * .55) for s in (0, .33, .66, 1) for p in range(4)]; d2 = boxes("Door hinges", L2, M_STL)
    bm = bmesh.new(); [add_cyl(bm, .035, .10, (.05, y, .28 + .55 * p), 14, axis="Y") for y in (DY0 - .03, DY1 + .03) for p in range(4)]; d3 = mesh_obj("Rollers", bm, M_DKM); obs = [d1, d2, d3]
    if strong:
        L3 = [(.055, .12, DY0 + .03 + (DY1 - DY0 - .06) * i / 8, DY0 + .03 + (DY1 - DY0 - .06) * (i + 1) / 8, z, z + .075) for z in (.24, .79, 1.34, 1.89) for i in range(8)]; obs.append(boxes("Steel braces", L3, M_BRC))
    for o in obs:
        o.shape_key_add(name="Basis"); k = o.shape_key_add(name="Bend"); k.slider_max = 2
        for v, q in zip(o.data.vertices, k.data): u = (v.co.y - 3.0) / 2.25; q.co.x = v.co.x + max(0, 1 - u * u) * (.55 + .45 * math.sin(math.pi * clamp01(v.co.z / DH)))
        k.keyframe_insert("value", frame=1); _fill(_fcs(o.data.shape_keys).find('key_blocks["Bend"].value'), [D_["fn"](t)[0] for t in TS]); o.parent = D_["e"]; o.matrix_parent_inverse = Matrix.Identity(4)
def house(ox, oy, wins, cut, strong, sid, dfn, rfn, dfnm):
    before = set(bpy.data.objects); root = empty("House", (ox, oy, 0)); W0, W1, W2 = LX, LX + .02, LX + .15; wl = M_WLP if strong else M_LUM; tr = M_TRP if strong else M_TRS
    boxes("Slab", [(-LX - .17, LX + .17, 0, LY + .17, -.45, 0)], M_CFL)
    out = [(LX + .15, LX + .17, 0, LY + .17, -.05, HZ), (-LX - .17, -LX - .15, 0, DY0 - .06, -.05, HZ), (-LX - .17, -LX - .15, DY1 + .06, LY + .17, -.05, HZ), (-LX - .17, -LX - .15, DY0 - .06, DY1 + .06, DH + .02, HZ), (-LX - .17, LX + .17, LY + .15, LY + .17, -.05, HZ)]; inn = [(LX, LX + .015, 0, LY, 0, HZ), (-LX - .015, -LX, 0, DY0 - .06, 0, HZ), (-LX - .015, -LX, DY1 + .06, LY, 0, HZ), (-LX - .015, -LX, DY0 - .06, DY1 + .06, DH + .10, HZ), (-LX, LX, LY, LY + .015, 0, HZ)]
    if not cut: out.append((-LX - .17, LX + .17, -.02, 0, -.05, HZ))
    boxes("Siding", out, sid); boxes("Inner wall", inn, M_KIT)
    boxes("Wall frame", [(s * (LX + .015), s * (LX + .15), y, y + .04, 0, HZ - .09) for s in (-1, 1) for y in ((0, .6, 5.4, 5.9) if s < 0 else (0, 1.2, 2.4, 3.6, 4.8, 5.9))] + [(s * (LX - .004), s * (LX + .15), -.004, LY, HZ - .09 + .045 * k, HZ - .048 + .045 * k) for s in (-1, 1) for k in (0, 1)] + [(LX + .015, LX + .15, -.004, LY, 0, .04)], wl)
    boxes("Door trim", [(-LX - .20, -LX - .15, DY0 - .16, DY0 - .02, 0, DH + .12), (-LX - .20, -LX - .15, DY1 + .02, DY1 + .16, 0, DH + .12), (-LX - .20, -LX - .15, DY0 - .16, DY1 + .16, DH + .02, DH + .16)], M_TRIM, .006)
    bm = bmesh.new()
    for y in (DY0 - .08, DY1 + .08):
        add_box(bm, -LX + .02, -LX + .09, y - .015, y + .015, 0, 2.0); P_ = [(-LX + .055 + .35 * (1 - math.cos(a)), y, 2.0 + .35 * math.sin(a)) for a in [math.pi / 2 * i / 8 for i in range(9)]]; [add_seg(bm, p, q, .03, 6) for p, q in zip(P_[:-1], P_[1:])]; add_box(bm, -LX + .40, -.6, y - .015, y + .015, 2.32, 2.38)
    mesh_obj("Door tracks", bm, M_STL)
    if not cut:
        boxes("Front window", [(.9, 2.3, -.045, -.02, .95, 2.05)], M_WIN); boxes("Front trim", [(.82, 2.38, -.06, -.02, z - .04, z + .04) for z in (.95, 1.5, 2.05)] + [(x - .04, x + .04, -.06, -.02, .9, 2.1) for x in (.9, 1.6, 2.3)], M_TRIM); boxes("Front door", [(-1.4, -.45, -.05, -.02, 0, 2.05)], M_SOFA, .01)
    # things inside
    boxes("Partition", [(1.0, 1.1, 2.8, LY, 0, HZ - .02)], M_KIT); boxes("Shelf", [(-2.4, .6, 5.35, 5.9, z, z + .035) for z in (.45, 1.05, 1.65)] + [(x, x + .05, y, y + .05, 0, 1.7) for x in (-2.4, .55) for y in (5.35, 5.85)], M_OAK); boxes("Boxes", [(-2.2, -1.6, 5.4, 5.85, .49, .86), (-1.3, -.8, 5.4, 5.85, 1.09, 1.4), (-.5, .2, 5.4, 5.85, .49, .92), (-2.1, -1.4, 5.4, 5.85, 1.69, 2.05)], M_CARD, .01)
    boxes("Sofa", [(1.5, 3.2, 4.4, 5.3, .06, .42), (1.5, 3.2, 5.1, 5.45, .4, .85), (1.36, 1.56, 4.4, 5.45, .06, .6), (3.12, 3.32, 4.4, 5.45, .06, .6)], M_SOFA, .05); boxes("Living rug", [(1.4, 3.3, 1.4, 4.0, 0, .012)], M_CARD); boxes("Little table", [(1.9, 2.8, 2.2, 3.0, .36, .40)] + [(x, x + .04, y, y + .04, 0, .36) for x in (1.93, 2.73) for y in (2.23, 2.93)], M_OAK); cyl("Lamp foot", .015, 1.3, (3.1, 4.0, .65), M_DKM, 10); cyl("Lamp shade", .2, .28, (3.1, 4.0, 1.42), M_WIN, 24, r2=.13)
    if strong and cut: boxes("Ceiling", [(1.0, LX, .0, LY, HZ - .02, HZ - .004)], M_KIT); boxes("Attic batts", [(1.02, LX - 1.15, y + .03, y + .56, HZ, HZ + .15) for y in TY[:-1]], M_INS, .05)
    D_ = {"e": empty("Door drop", (-LX + .03, 0, 0)), "fn": dfn}; door_obj(D_, dfnm, strong); bake_loc(D_["e"], lambda t: (-LX + .03 + .75 * dfn(t)[1], 0, .10 * math.sin(math.pi * dfn(t)[1]) + .05 * dfn(t)[1])); bake_rot(D_["e"], lambda t: (.05 * dfn(t)[1], math.radians(84) * dfn(t)[1], .09 * dfn(t)[1]))
    static = [o for o in bpy.data.objects if o not in before and o is not root and o.parent is None]
    # roof: trusses, sheathing, shingles, gables. Pivot at the eave away from the wind
    b2 = set(bpy.data.objects); R = empty("Roof", (LX + OV, 0, HZ)); zr = lambda x: RZ - SL * abs(x); th = .15
    for s in (-1, 1): prism_xz("Rafters", [(0, RZ + .02), (s * (LX + OV), zr(LX + OV) + .02), (s * (LX + OV), zr(LX + OV) + .02 + th), (0, RZ + .02 + th)], 0, .001, tr).hide_render = True
    bm = bmesh.new()
    for y in TY:
        for s in (-1, 1):
            A = [bm.verts.new(p) for yy in (y - .02, y + .02) for p in ((0, yy, RZ), (s * (LX + OV), yy, zr(LX + OV)), (s * (LX + OV), yy, zr(LX + OV) + th), (0, yy, RZ + th))]; [bm.faces.new([A[i] for i in f]) for f in ((0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0))]
        add_box(bm, -LX - .1, LX + .1, y - .02, y + .02, HZ, HZ + .09); add_box(bm, -.045, .045, y - .019, y + .019, HZ + .09, RZ + .05)
        for s in (-1, 1): add_seg(bm, (0, y, HZ + .1), (s * 1.75, y, zr(1.75) + .05), .035, 4, sq=True) if (s < 0 or not strong) else None
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); mesh_obj("Trusses", bm, tr)
    for s in (-1, 1):
        q = lambda a, b: [(0, RZ + a), (s * (LX + OV + .04), zr(LX + OV + .04) + a), (s * (LX + OV + .04), zr(LX + OV + .04) + b), (0, RZ + b)]; y0 = -.004 if cut else -.32
        prism_xz("Sheathing", q(th, th + .03), y0, LY + .4, M_PLY); prism_xz("Shingles", q(th + .03, th + .06), y0, LY + .42, M_SHG)
        pts = [(s * (LX + OV) * (r_ + .5) / 15, y0 + .16 + .3 * c_ + (.15 if r_ % 2 else 0), zr((LX + OV) * (r_ + .5) / 15) + th + .068) for r_ in range(15) for c_ in range(int((LY + .3 - y0) / .3))]; SHQ = SHGL[s]; o = instances("Shingle tabs", pts, SHQ, None, [(1, 1, random.uniform(.6, 1.5)) for _ in pts])
        boxes("Fascia", [(s * (LX + OV + .02), s * (LX + OV + .05), y0, LY + .42, zr(LX + OV) - .02, zr(LX + OV) + th)], M_TRIM)
    prism_xz("Back gable", [(-LX - .17, HZ), (LX + .17, HZ), (0, RZ + .1)], LY + .13, LY + .17, sid)
    if not cut: prism_xz("Front gable", [(-LX - .17, HZ), (LX + .17, HZ), (0, RZ + .1)], -.02, .02, sid); boxes("Gable vent", [(-.25, .25, -.04, -.02, 3.5, 3.9)], M_TRIM)
    for o in [o for o in bpy.data.objects if o not in b2 and o is not R and o.parent is None]: o.parent = R; o.matrix_parent_inverse = Matrix.Translation((-LX - OV, 0, -HZ))
    def rl(t): p = rfn(t); u = max(0, p - .16); return (LX + OV + 7.5 * u * u, .8 * u, HZ + 5.2 * u * (1.25 - .62 * u) + .05 * min(1, p * 8))
    bake_loc(R, rl); bake_rot(R, lambda t: (.12 * max(0, rfn(t) - .1), min(1.25, .9 * rfn(t) + 1.0 * max(0, rfn(t) - .3)), .10 * rfn(t)))
    SP = []
    if strong:
        for i, y in enumerate(TY):
            for s in (-1, 1):
                x = s * (LX - .05); o = boxes("Strap", [(x - .045, x + .045, y - .030, y - .020, HZ - .30, zr(LX - .05) + th + .005), (x - .045, x + .045, y + .020, y + .030, HZ - .30, zr(LX - .05) + th + .005), (x - .045, x + .045, y - .030, y + .030, zr(LX - .035) + th - .002, zr(LX - .035) + th + .006)], M_STP); SP.append((i, s, o))
    for o in static + [R] + [q[2] for q in SP]: o.parent = root
    return root, R, SP
SHGL = {}
for s in (-1, 1): bm = bmesh.new(); add_box(bm, -.135, .135, -.142, .142, -.005, .007); q = src(mesh_obj("Shingle", bm, M_SHG)); q.data.transform(Matrix.Rotation(s * math.atan(SL), 4, "Y")); SHGL[s] = q
A1, RA1, _ = house(0, 0, WA, False, False, M_SI1, drA, rfA, M_DW); A2, RA2, _ = house(0, 11.5, WA, False, True, M_SI2, drA2, lambda t: 0.0, M_DS)
B1, RB1, _ = house(XB, 0, WB, True, False, M_SI1, drB, rfB, M_DW); BS, RBS, STR = house(XS, 0, WS_, True, True, M_SI2, drS, lambda t: 0.0, M_DS)
hv = lambda t: .035 * abs(math.sin(t * 13)) * seg_on(t, T_LIFT, S_[20], .3); bake_loc(BS, lambda t: (XS, 0, hv(t)))
for (o, W_) in ((A1, WA), (A2, WA), (B1, WB), (BS, WS_)): windows(o, W_)
for i, s, o in STR:
    tb = T_EVERY - .05 + .085 * i; windows(o, [(S_[3], S_[5]), (tb, S_[20]), (S_[21], S_[23])]) if tb > T_EVERY - .1 else None

# ---------- ground, street, trees, rain ----------
for ox, W_ in ((0, WA), (XB, WB), (XS, WS_)):
    box("Lawn", ox - 60, ox + 60, -45, 70, -.62, -.12, M_GRASS); boxes("Drive", [(ox - 8.2, ox - LX - .17, oy + .5, oy + 5.5, -.13, -.02) for oy in ((0, 11.5) if ox == 0 else (0,))], M_CON, .01); boxes("Road", [(ox - 15.0, ox - 8.2, -45, 70, -.13, -.09)], M_ASP); boxes("Curb", [(ox + x, ox + x + .18, -45, 70, -.12, -.02) for x in (-8.3, -15.1)], M_CON); boxes("Road line", [(ox - 11.65, ox - 11.5, y, y + 2, -.09, -.086) for y in range(-20, 50, 5)], M_TRIM)
GRS = src(prism_xz("Blade", [(-.012, 0), (.012, 0), (.03, .16)], 0, .001, M_GRASS)); R_ = random.Random(5)
for ox, n in ((0, 9000), (XB, 4000), (XS, 3000)):
    GP = []
    while len(GP) < n:
        x, y = R_.uniform(-8, 8), R_.uniform(-7, 19 if ox == 0 else 8)
        if not (-LX - .3 < x < LX + .3 and any(oy - .1 < y < oy + 6.3 for oy in ((0, 11.5) if ox == 0 else (0,)))) and not (x < -LX and any(oy + .4 < y < oy + 5.6 for oy in ((0, 11.5) if ox == 0 else (0,)))): GP.append((ox + x, y, -.12))
    instances("Grass blades", GP, GRS, [(R_.gauss(0, .25), .5 + R_.gauss(0, .25), R_.uniform(-.7, .7)) for _ in GP], [(1, 1, R_.uniform(.6, 1.6)) for _ in GP])
LEAF = src(sphere("Leaf clump", .30, M_LEAF, sub=2, lump=.6))
def tree(x, y, h, seed):
    r = random.Random(seed); T_ = empty("Tree", (x, y, -.12)); bm = bmesh.new(); add_cyl(bm, .16, h * .62, (0, 0, h * .31), 12, r2=.09); [add_seg(bm, (0, 0, h * .5), (r.uniform(-.9, .9), r.uniform(-.9, .9), h * .8), .045, 6) for _ in range(5)]; tk = mesh_obj("Trunk", bm, M_BRK); pts = []
    while len(pts) < 150:
        v = Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1))).normalized() * (r.random() ** .4); pts.append((v.x * h * .27, v.y * h * .27, h * .78 + v.z * h * .26))
    cr = instances("Crown", pts, LEAF, [(r.random() * 6, r.random() * 6, 0) for _ in pts], [(r.uniform(.6, 1.3),) * 3 for _ in pts]); tk.parent = T_; cr.parent = T_; bake_rot(T_, lambda t: (0, (.16 + .07 * math.sin(t * 4.2 + seed) + .03 * math.sin(t * 9.7 + seed)) * storm(t) + .01 * math.sin(t * 1.3 + seed), 0))
for x, y, h, sd in ((6.5, -4.5, 5.5, 1), (7.5, 8.8, 6.5, 2), (9.5, 20, 7, 3), (12, 2, 7.5, 4), (-18.5, 24, 6, 5), (15, 14, 8, 6), (XB + 8.5, 9, 6.5, 7), (XB - 9.5 + 4, 13, 6, 8), (XB + 5, 15, 7, 9), (XS + 8, 10, 6.5, 10), (XS - 3, 14, 7, 11)): tree(x, y, h, sd)
VR = Vector((9.0, 0, -12.0)); bm = bmesh.new(); add_seg(bm, tuple(-VR.normalized() * .22), tuple(VR.normalized() * .22), .0045, 5); STRK = src(mesh_obj("Rain streak", bm, M_RAIN))
for nm, (x0, x1, y0, y1), n, W_ in (("Rain A", (-26, 8, -14, 22), 1500, WA), ("Rain B", (XB - 14, XB + 4, -8, 8), 700, WB), ("Rain S", (XS - 14, XS - 5, -6, 8), 300, WS_)):
    o = motes(nm, [(R_.uniform(x0, x1), R_.uniform(y0, y1), 11.5) for _ in range(n)], [tuple(VR)] * n, STRK, 1.15, .0); w2 = [(a, b) for a, b in W_ if storm(a)]; windows(o, w2)
LFM = [mat(f"Flying leaf {i}", c_, .8)[0] for i, c_ in enumerate(((.10, .20, .05), (.45, .22, .05)))]
for i, m_ in enumerate(LFM):
    bm = bmesh.new(); add_box(bm, -.05, .05, -.03, .03, -.002, .002); q = src(mesh_obj("Leaf", bm, m_))
    for ox, W_, y1 in ((0, WA, 18), (XB, WB, 6)): n = 45; o = motes(f"Leaves {i} {ox}", [(ox - 14, R_.uniform(-7, y1), R_.uniform(.2, 5.5)) for _ in range(n)], [(24, R_.uniform(-2, 2), R_.uniform(-1, 2)) for _ in range(n)], q, .55, .35); windows(o, [(a, b) for a, b in W_ if storm(a)])

# ---------- wind you can see ----------
def spline(P, n=70):
    P = [Vector(p) for p in P]; Q = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]; out = []
    for i in range(n):
        u = (len(P) - 1) * i / (n - 1); k = min(len(P) - 2, int(u)); f = u - k; a, b, c_, d = Q[k:k + 4]; out.append(tuple(.5 * ((2 * b) + (c_ - a) * f + (2 * a - 5 * b + 4 * c_ - d) * f * f + (3 * b - a - 3 * c_ + d) * f ** 3)))
    return out
def stream(name, P, wins, rate, ln, r_, ph, m_):
    """a dash of air that runs along a path again and again"""
    o = curve_obj(name, spline(P), r_, m_); fr = lambda t: ((t * rate + ph) % 1.0) * (1 + ln); bake_scalar(o.data, "bevel_factor_end", [min(1.0, max(.001, fr(t))) for t in TS]); bake_scalar(o.data, "bevel_factor_start", [min(.999, max(0.0, fr(t) - ln)) for t in TS]); windows(o, wins); return no_diffuse(o)
def over(ox, y, h, sc=1.0): return [(ox - 9, y, 1.4 + h), (ox - 6, y, 2.0 + h), (ox - 4.0, y, 3.05 + h), (ox - 2, y, 4.05 + h), (ox, y, 5.0 + h), (ox + 2, y, 4.6 + h), (ox + 5, y, 4.0 + h), (ox + 9, y, 3.8 + h)]
for k in range(16): stream(f"Over B{k}", over(XB, .25 + .36 * k, .12 + .32 * (k % 4)), [(S_[1], S_[2]), (S_[6], S_[7]), (S_[10], S_[12])], .95 if k % 2 else 1.1, .34, .020, R_.random(), M_AIR)
for k in range(14): stream(f"Over S{k}", over(XS, .25 + .4 * k, .12 + .32 * (k % 4)), [(S_[19], S_[20])], 1.0, .34, .020, R_.random(), M_AIR)
for k in range(14): stream(f"Over A{k}", over(0, -.3 + (18.0 * k / 14), .15 + .35 * (k % 3)), [(T_SAME - .6, S_[6])], .9, .30, .024, R_.random(), M_AIR)
def inside(ox, y, j): z = .7 + .5 * (j % 3) / 2; return [(ox - 9, y, z), (ox - 5, y, z), (ox - 1.5, y, z + .05), (ox + 1.4, y * .8 + .2, z + .25), (ox + 2.9, y * .8 + .2, 1.7), (ox + 2.6, y * .8 + .2, 2.9), (ox + .8, y * .8 + .3, 3.95), (ox - 1.2, y * .8 + .3, 3.7), (ox - 2.5, y * .8 + .4, 2.9)]
for k in range(14): stream(f"Inside B{k}", inside(XB, .45 + .33 * k, k), [(S_[2], S_[3]), (T_BRK + .1, S_[12])], .72, .30, .026, R_.random(), M_AIN)
for k in range(10): stream(f"Hit S{k}", [(XS - 9, .9 + .45 * k, .5 + .16 * k), (XS - 6, .9 + .45 * k, .5 + .16 * k), (XS - 4.0, .9 + .45 * k, .55 + .16 * k), (XS - 3.75, .9 + .45 * k, 1.2 + .16 * k), (XS - 4.6, .9 + .45 * k, 3.1), (XS - 6.5, .9 + .45 * k, 3.4)], [(S_[17], S_[18]), (S_[19], S_[20])], .9, .3, .024, R_.random(), M_AIR)
def arrow(name, p, d_, L_, rgb, wins, t0, amp=.12):
    m_, _ = emat(name, rgb, 2.2); bm = bmesh.new(); add_cyl(bm, .085, L_ * .62, (0, 0, L_ * .31), 24); add_cyl(bm, .21, L_ * .38, (0, 0, L_ * .81), 24, r2=.004); o = smooth(mesh_obj(name, bm, m_)); dv = Vector(d_).normalized(); o.rotation_euler = dv.to_track_quat("Z", "Y").to_euler(); no_diffuse(o); windows(o, wins)
    bake_loc(o, lambda t: tuple(Vector(p) + dv * amp * math.sin(t * 9))); bake_scale(o, lambda t: (max(.01, pop(t, t0, .22)),) * 3)
for x in (-1.9, 0.0, 1.9): arrow("Pull", (XB + x, .1, 5.35 - .42 * abs(x)), (0, 0, 1), 1.05, (.25, .80, 1.0), [(T_PULLS - .1, S_[7])], T_PULLS - .05 + .08 * abs(x))
arrow("Out", (XB + 2.35, -.05, 1.35), (1, 0, 0), 1.0, (1.0, .30, .08), [(T_OUTW - .1, S_[12])], T_OUTW - .05)
for x in (-1.7, 1.7, 0.0): arrow("Up", (XB + x, -.05, 2.75 if x else 3.2), (0, 0, 1), 1.0, (1.0, .30, .08), [(T_UP - .1, S_[12])], T_UP - .05 + .05 * abs(x))
for x in (-1.9, 0.0, 1.9): arrow("Try", (XS + x, .1, 5.35 - .42 * abs(x)), (0, 0, 1), .95, (.25, .80, 1.0), [(T_LIFT - .1, S_[20])], T_LIFT - .05 + .08 * abs(x))
ring("Door hit", (-LX - .3, 3.0, 1.2), T_DOOR + .02, 2.3, RED, axis="X", gain=8); ring("Opening", (-LX - .35, 3.0, 1.15), T_GAR, 2.4, GOLD, axis="X"); ring("Inner pop", (XB - LX + .25, DY0 + .1, 1.4), T_POP, .7, RED, axis="X"); ring("Inner pop 2", (XB - LX + .25, DY1 - .1, 1.4), T_POP + .1, .7, RED, axis="X"); ring("Stop wind", (XS - LX - .3, 3.0, 1.2), T_STAYS, 1.9, CYAN, axis="X")
burst("Door bits", (-LX, 3, 1.2), T_DOOR + .1, 120, .030, 4.0, 5.0, 1.0, (.6, -.3, .4), box_=(.1, 2.0, .8)); burst("Roof bits", (0, 3, 3.0), T_ROOF + .05, 220, .034, 5.0, 5.0, 1.3, (.8, -.3, .8), box_=(3.2, 2.8, .2)); burst("Roof splinters", (0, 3, 2.9), T_ROOF + .05, 90, .045, 5.0, 5.0, 1.3, (.8, -.3, .8), SLV, (3.2, 2.8, .2)); burst("Pop bits", (XB - LX + .1, 3, 1.2), T_BRK, 130, .020, 3.0, 5.0, .9, (1.0, -.2, .3), box_=(.05, 2.2, .9))
burst("Roof bits 2", (0, 3, 3.0), T_WHOLE, 260, .034, 5.0, 5.0, 1.4, (.8, -.3, .8), box_=(3.2, 2.8, .2)); burst("Roof splinters 2", (0, 3, 2.9), T_WHOLE, 110, .045, 5.0, 5.0, 1.4, (.8, -.3, .8), SLV, (3.2, 2.8, .2)); burst("Eave dust", (XB, 3, HZ + .1), T_UP, 90, .016, 1.2, 4.0, 1.0, (0, -.3, -.3), box_=(3.6, 2.8, .05))
# wind rating label inside the braced door
M_LBL, _b = mat("Label", (.92, .90, .84), .5); glow_by(M_LBL, lambda t: .35 * seg_on(t, T_RATE - .2, S_[22]), (1, .92, .7), 1.0); M_INK, _b = mat("Ink", (.02, .03, .05), .6); M_LRD, _b = emat("Label band", (.95, .42, .05), .7); LBP = (XS - LX + .078, 2.66, 1.13)
boxes("Label", [(LBP[0], LBP[0] + .004, LBP[1] - .17, LBP[1] + .17, LBP[2] - .115, LBP[2] + .115)], M_LBL); boxes("Label band", [(LBP[0] + .004, LBP[0] + .006, LBP[1] - .17, LBP[1] + .17, LBP[2] + .055, LBP[2] + .115)], M_LRD)
FNT = bpy.data.fonts.load(os.path.join(HERE, "type", "Bricolage.ttf"))
for txt, dy, dz, sz, m_ in (("WIND RATING", 0, .070, .042, M_LBL), ("+  PSF", -.075, -.010, .046, M_INK), ("-  PSF", .080, -.010, .046, M_INK), ("Tested for wind pressure", 0, -.075, .022, M_INK)):
    cu = bpy.data.curves.new("Label text", "FONT"); cu.body = txt; cu.font = FNT; cu.size = sz; cu.align_x = "CENTER"; cu.extrude = .0006; cu.materials.append(m_); o = bpy.data.objects.new("Label text", cu); CL.objects.link(o); o.location = (LBP[0] + .0075, LBP[1] + dy, LBP[2] + dz); o.rotation_euler = (math.pi / 2, 0, math.pi / 2)
for o in bpy.data.objects:
    if o.name.startswith("Label"): windows(o, [(S_[21], S_[22])])

# =====================================================================================================
# SET C (x = 600, 1 unit = 10 cm): where a rafter sits on the wall
# =====================================================================================================
M_CL, M_CR = lumber("Macro plate", 1.15, rep=.16), lumber("Macro rafter", 1.35, (1.0, .84, .62), True, .16); turn(M_CL, (math.pi / 2, 0, 0)); M_CST, _b = mat("Macro strap", (.74, .76, .80), .22, .65); coat(M_CST, .3, .1); glow_by(M_CST, lambda t: .5 * seg_on(t, T_STRAP + .2, T_EVERY) + .45 * seg_on(t, T_GOOD - .2, S_[25]) + .5 * seg_on(t, T_ADD + .2, S_[27]), (1.0, .55, .10), 1.2)
M_NL, _b = mat("Nail", (.75, .77, .80), .2, .8); glow_by(M_NL, lambda t: .8 * seg_on(t, T_NAILED - .2, T_WHOLE) + .5 * seg_on(t, T_NAILS - .1, T_ASK), (1.0, .22, .05), 1.4); JY = (0.0, 6.2)
boxes("Macro plates", [(-.45, .45, -14, 22, -.40 - .42 * k, -.02 - .42 * k) for k in (0, 1)], M_CL, .02); boxes("Macro studs", [(-.45, .45, y - .2, y + .2, -14, -.86) for y in (-6.2, 0, 6.2, 12.4)], lumber("Macro stud", 1.1, rep=.16), .02); box("Macro sheathing", .46, .60, -14, 22, -14, .0, M_PLY); box("Macro siding", .60, .80, -14, 22, -14, -.1, M_SI1)
box("Macro drywall", -.60, -.46, -14, 22, -14, -2.9, M_KIT)
sl = SL; RP = lambda x: -sl * (x - .45) + .0
def raf(y, nm): o = prism_xz(nm, [(-16, RP(-16)), (-.45, RP(-.45)), (-.45, 0), (.45, 0), (4.6, RP(4.6)), (4.6, RP(4.6) + 1.55), (-16, RP(-16) + 1.55)], y - .19, y + .19, M_CR); bevel_mod(o, .015); return o
RF = [raf(y, "Macro rafter") for y in (-6.2, 0, 6.2, 12.4)]
def mlift(t):
    if t < T_WHOLE: return .02 * abs(math.sin(t * 17)) * seg_on(t, S_[12], T_WHOLE) + 1.35 * ease((t - T_SLIDE + .25) / (T_WHOLE - T_SLIDE + .05)) if t >= S_[12] else 0.0
    if S_[25] <= t < T_ASK: return .16 * abs(math.sin((t - S_[25]) * 9)) * (1 - ease((t - T_ASK + .3) / .3))
    return 0.0
ML = [empty("Lifting rafter", (XC, 0, 0)) for _ in range(4)]; NEAR = {2: 1.0}
bm = bmesh.new()
for k, y in enumerate(JY):
    pass
def nails(y):
    bm = bmesh.new()
    for x, s in ((-.22, -1), (.20, -1), (.0, 1)):
        a = Vector((x, y + s * .21, .52)); b = Vector((x + .03, y - s * .12, -.52)); add_seg(bm, tuple(a), tuple(b), .035, 10); dv = (a - b).normalized(); add_seg(bm, tuple(a - dv * .01), tuple(a + dv * .035), .085, 12)
    return smooth(mesh_obj("Toe nails", bm, M_NL))
for k, y in enumerate((-6.2, 0, 6.2, 12.4)):
    if k == 0: windows(RF[0], []); continue
    e = ML[k]; n_ = nails(y); adopt(e, RF[k], n_); tied = k in (0, 1); bake_loc(e, lambda t, k=k, tied=tied: (XC, 0, 0 if (tied and t >= S_[14]) else mlift(t) * (1 if k == 1 else .92)))
def strap(y, t_on, wins):
    """steel strip nailed to the side of the rafter, wrapped onto the inner face of the wall; drops on, then the nails go in"""
    e = empty("Strap drop", (XC, 0, 0)); zt = RP(0) + 1.56; w_ = .16
    o = boxes("Macro strap", [(-.485, -.15, y - .235, y - .205, -.0, 1.42), (-.485, -.45, y - .235, y + .10, -1.95, .42)], M_CST, .008); bm = bmesh.new(); [add_cyl(bm, .05, .06, (x, y - .245, z), 14, axis="Y") for x, z in ((-.25, 1.25), (-.38, .98), (-.25, .72), (-.36, .52))]; [add_cyl(bm, .05, .06, (-.495, y + q, z), 14, axis="X") for q, z in ((-.13, .22), (0, .05), (-.13, -.25), (0, -.62), (-.13, -1.05), (0, -1.40), (-.13, -1.75))]; n_ = smooth(mesh_obj("Strap nails", bm, M_NL2)); adopt(e, o, n_)
    bake_loc(e, lambda t: (XC, 0, 6.0 * (1 - ease((t - t_on) / .38)) if t < t_on + .5 and any(a <= t < b and a > t_on - 3 for a, b in wins) else 0)); windows(e, wins); return e
M_NL2, _b = mat("Strap nail", (.80, .82, .85), .2, .8); strap(0.0, T_STRAP - .15, [(S_[18], T_EVERY - .1)]); strap(0.001, -9, [(S_[23], S_[27])]); strap(6.2, T_ADD - .15, [(T_ADD - .15, S_[27])])
for o in [q for q in bpy.data.objects if q.name.startswith(("Macro plates", "Macro studs", "Macro sheathing", "Macro siding", "Macro drywall"))]: o.location.x = XC
ring("Tied", (XC - .3, -.6, .7), T_STRAP + .22, 1.7, GOLD, axis="Y"); ring("Good ring", (XC - .3, -.6, .7), T_GOOD, 1.7, CYAN, axis="Y"); ring("Nails ring", (XC - .3, 5.6, .3), T_NAILS, 1.5, RED, axis="Y"); ring("Added", (XC - .3, 5.6, .7), T_ADD + .22, 1.7, GOLD, axis="Y"); burst("Nail dust", (XC, -.2, .1), T_SLIDE, 90, .035, 1.3, 5.0, 1.0, (-.4, -.6, .2), box_=(.4, .3, .05))
box("Macro back", XC + 14, XC + 14.5, -40, 60, -30, 40, mat("Attic dark", (.05, .032, .022), .9)[0]); M_DK2 = pbr("plywood", .9, .1, "Dark sheathing", .30); box("Macro deck", XC - 16, XC + 5, -14, 22, 0, .12, M_DK2); DK = bpy.data.objects["Macro deck"]; DK.rotation_euler = (0, math.atan(sl), 0); DK.location = (XC * (1 - math.cos(math.atan(sl))) , 0, 0); DK.data.transform(Matrix.Translation((-XC, 0, 0))); DK.location = (XC, 0, RP(0) + 1.62); bake_loc(DK, lambda t: (XC, 0, RP(0) + 1.62 + (mlift(t) if t < S_[14] else 0)))

# =====================================================================================================
# SET E (x = 800): ten houses with a broken door, ten with the door standing
# =====================================================================================================
box("Table", XE - 40, XE + 40, -30, 20, -.3, 0, M_MIR); box("Mini back", XE - 60, XE + 60, 19.5, 20, -5, 60, mat("Mini backdrop", (.020, .055, .065), .95)[0]); M_E1, _b = mat("Mini red", (.72, .20, .10), .4); M_E2, _b = mat("Mini teal", (.08, .40, .46), .4); M_ER, _b = mat("Mini roof", (.16, .17, .19), .5); M_EL, _b = mat("Lost roof", (.16, .17, .19), .5); glow_by(M_EL, lambda t: seg_on(t, T_SIX, S_[16]), (1, .16, .04), .9); LOST, ONE = {0: 0, 3: 1, 4: 2, 5: 3, 8: 4, 9: 5}, 5
for g_, x0, m_ in ((0, -1.85, M_E1), (1, .65, M_E2)):
    for i in range(10):
        cx, cy_ = XE + x0 + 1.2 * (i % 2), 1.15 * (i // 2); ta = S_[14] + .10 + .05 * i if g_ == 0 else S_[15] - .05 + .04 * i; h = empty("Mini", (cx, cy_, 0)); hid = (g_ == 0 and i in LOST) or (g_ == 1 and i == ONE); T0_ = (T_SIX - .05 + .17 * LOST[i]) if g_ == 0 and i in LOST else T_ONE - .02
        b1 = boxes("Mini body", [(-.42, .42, -.36, .36, 0, .50)], m_, .012); ho = boxes("Mini hole", [(-.27, .27, -.372, -.355, .0, .34)], M_INT); dr = boxes("Mini door", [(-.26, .26, -.385, -.365, .005 + .083 * k, .080 + .083 * k) for k in range(4)], M_TRIM, .004); rf = empty("Mini roof", (0, 0, .50)); r1 = prism_xz("Mini roof", [(-.52, -.03), (0, .34), (.52, -.03), (.52, .03), (0, .41), (-.52, .03)], -.45, .45, M_EL if hid else M_ER); r2 = prism_xz("Mini gable", [(-.42, 0), (.42, 0), (0, .31)], -.36, .36, m_); adopt(rf, r1, r2)
        for o in (b1, ho, dr, rf): o.parent = h
        if g_ == 0: dr.location = (.05, -.16, .03); dr.rotation_euler = (1.25, .12, .16)
        windows(h, [(ta, S_[16])]); bake_scale(h, lambda t, ta=ta: (max(.01, pop(t, ta, .22)),) * 3)
        if hid: sd = -1 if x0 < 0 and i % 2 == 0 else 1; q = lambda t, T0_=T0_: clamp01((t - T0_) / .7); bake_loc(rf, lambda t, q=q: (.30 * q(t), .10 * q(t), .50 + .42 * math.sin(math.pi * .62 * q(t)))); bake_rot(rf, lambda t, q=q: (0, .62 * q(t), .30 * q(t)))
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
def lit(d_, wins, en, fn=None): bake_scalar(d_, "energy", [en * (fn(t) if fn else 1.0) if inwin(t, wins) else 0.0 for t in TS])
warm, cool = (1.0, .80, .56), (.46, .70, 1.0); fl = lambda t: max(math.exp(-max(0, t - q) * 9) * (1 if t >= q else 0) * (1 if int((t - q) * 22) % 3 != 1 else .3) for q in (T_DOOR, T_ROOF, T_SAME, T_BRK, T_WHOLE)); st_ = lambda t: storm(t); cm_ = lambda t: 1 - storm(t); ATT = [(S_[3], S_[5]), (T_EVERY - .1, S_[19]), (S_[22], S_[23])]; natt = lambda t: 0.0 if inwin(t, ATT) else 1.0
for ox, W_, nm in ((0, WA, "A"), (XB, WB, "B"), (XS, WS_, "S")):
    for n2, loc, sz, en, rgb, tg, fn in (("key", (ox - 17, -13, 13), 7, 5200, (.70, .84, 1.0), (ox, 4, 2), lambda t: (st_(t) * .9 + .25 * cm_(t)) * natt(t)), ("rim", (ox + 14, 20, 12), 7, 6500, (.30, .72, .95), (ox, 3, 3), lambda t: natt(t) * (st_(t) + .4 * cm_(t))), ("flash", (ox - 6, -14, 18), 5, 15000, (.80, .90, 1.0), (ox, 3, 1), fl), ("sun", (ox - 26, -16, 9), 3, 26000, (1.0, .62, .32), (ox, 5, 2), cm_)):
        _, d_ = area(f"{nm} {n2}", loc, sz, 0, rgb, tg); lit(d_, W_, en, fn)
    for loc, en, rgb in (((ox - 1.6, 2.4, 2.45), 60, warm), ((ox + 2.4, 2.2, 2.3), 55, warm), ((ox + .2, 1.6, 3.3), 34, warm)) + ((((ox + 2.4, 13.8, 2.3), 55, warm),) if ox == 0 else ()):
        _, d_ = plight(f"{nm} lamp", loc, 0, rgb, .10); lit(d_, W_, en, lambda t: .35 + .65 * natt(t) if ox != XS else (1.0 if natt(t) else .10))
for nm, loc, sz, en, rgb, tg, W_ in (("C key", (XC - 11, -15, 3.2), 5, 9000, (1.0, .86, .68), (XC, 0, 0), WC), ("C fill", (XC - 13, 16, -1), 7, 4200, cool, (XC, 3, 0), WC), ("C rim", (XC - 3, 17, 3), 4, 3600, (.30, .72, .95), (XC, 2, 1), WC), ("E key", (XE - 6, -8, 9), 3, 1500, warm, (XE, 2, 0), WE), ("E fill", (XE + 8, -5, 6), 4, 700, cool, (XE, 2, 0), WE), ("E rim", (XE + 2, 14, 8), 5, 1600, (.20, .75, .80), (XE, 2, 0), WE)):
    _, d_ = area(nm, loc, sz, 0, rgb, tg); lit(d_, W_, en)
sd_ = bpy.data.lights.new("Flashlight", "SPOT"); sd_.color = (1.0, .92, .76); sd_.spot_size = math.radians(34); sd_.spot_blend = .35; sd_.shadow_soft_size = .03; SPO = bpy.data.objects.new("Flashlight", sd_); scene.collection.objects.link(SPO); SPO.location = (XS + .9, .4, 3.35); FLA = [(S_[4], S_[5]), (S_[22], S_[23])]; lit(sd_, FLA, 1100)
def fdir(t): u = ease((t - S_[4]) / 1.6) if t < S_[5] else ease((t - T_FLASH + .1) / (T_MEETS - T_FLASH + .2)); return (Vector((XS + 3.42, 4.6 - 2.5 * u, 2.95 - .10 * math.sin(3 * u))) - SPO.location).to_track_quat("-Z", "Y").to_euler()
bake_rot(SPO, lambda t: tuple(fdir(t))); _, d_ = area("Attic soft", (XS - .4, .2, 3.9), .8, 0, warm, (XS + 3.4, 2.6, 2.9)); lit(d_, ATT, 60, lambda t: .16 if inwin(t, FLA) else 1.0)
for o_ in scene.objects:
    if o_.type == "LIGHT": o_.visible_camera = False; o_.visible_glossy = not o_.name.endswith(("flash", "fill", "soft")) and o_.name != "E rim"; o_.visible_volume_scatter = o_.name.startswith("Flashlight") or "lamp" in o_.name
wd = bpy.data.worlds.new("World"); scene.world = wd; wd.use_nodes = True; g = G(wd.node_tree); bgn = next(n for n in g.N if n.type == "BACKGROUND")
tc = g.N.new("ShaderNodeTexCoord"); x_ = g.N.new("ShaderNodeSeparateXYZ"); g.L(tc.outputs["Generated"], x_.inputs[0]); up = g.m("MULTIPLY", x_.outputs[2], 1.0, True)
vm = g.N.new("ShaderNodeVectorMath"); g.L(tc.outputs["Generated"], vm.inputs[0]); g.L(g.xyz(g.val(lambda t: -t * .02), 0.0, 0.0), vm.inputs[1]); cl = g.smooth(g.noise(vm.outputs[0], 3.2, 6.0, .6), .35, .72)
stc = g.mixc(cl, (.012, .020, .028), (.060, .085, .105)); hz = g.ramp(up, [(0.0, (.13, .19, .22)), (.12, (.06, .09, .11)), (.4, (.0, .0, .0)), (1.0, (.0, .0, .0))]); ad = g.N.new("ShaderNodeMix"); ad.data_type = "RGBA"; ad.blend_type = "ADD"; ad.inputs["Factor"].default_value = 1.0; ca_ = [i for i in ad.inputs if i.type == "RGBA"]; g.L(stc, ca_[0]); g.L(hz, ca_[1]); stm = next(o for o in ad.outputs if o.type == "RGBA")
clm = g.ramp(up, [(0.0, (.90, .42, .18)), (.10, (.46, .24, .20)), (.32, (.06, .10, .17)), (1.0, (.012, .03, .06))]); g.L(g.mixc(g.val(lambda t: 1 - storm(t)), stm, clm), bgn.inputs["Color"]); bake_socket(wd.node_tree, bgn.inputs["Strength"], [1.0 + 1.1 * fl(t) for t in TS])
if "--no-volume" not in ARGS:
    def haze(name, dims, dens, wins):
        V_ = box(name, *dims, None); mv = bpy.data.materials.new(name); mv.use_nodes = True; mv.node_tree.nodes.clear(); g = G(mv.node_tree); vs_ = g.N.new("ShaderNodeVolumeScatter"); vs_.inputs["Density"].default_value = dens; vs_.inputs["Anisotropy"].default_value = .4; vs_.inputs["Color"].default_value = (.92, .96, 1.0, 1); o_ = g.N.new("ShaderNodeOutputMaterial"); g.L(vs_.outputs[0], o_.inputs["Volume"]); V_.data.materials.append(mv); V_.visible_shadow = False; windows(V_, wins)
    haze("Storm air", (-32, 32, -30, 45, -.1, 14), .010, [w_ for w_ in WA]); haze("Attic air", (XS + .2, XS + 3.45, .02, 5.95, HZ + .16, 4.5), .10, FLA)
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
    (0.0, (-16.8, -11.0, 2.4), (-.6, 2.6, 3.3), 36, "cut"), (S_[1] - .02, (-15.2, -10.6, 2.0), (.4, 2.6, 3.9), 36),
    (S_[1], (XB - 3.4, -14.2, 4.2), (XB - .1, 1.0, 3.5), 36, "cut"), (S_[2] - .02, (XB - 2.4, -13.4, 3.9), (XB - .1, 1.0, 3.5), 36),
    (S_[2], (XB - 2.2, -11.6, 2.6), (XB - .2, 1.0, 2.9), 34, "cut"), (S_[3] - .02, (XB - 1.6, -10.8, 2.4), (XB - .2, 1.0, 2.9), 34),
    (S_[3], (XS + 1.3, -.5, 3.22), (XS + 3.42, 1.9, 2.95), 28, "cut"), (S_[4] - .02, (XS + 2.25, .55, 3.02), (XS + 3.44, 1.75, 2.83), 30),
    (S_[4], (XS + 1.2, -.3, 3.35), (XS + 3.42, 2.6, 2.98), 25, "cut"), (S_[5] - .02, (XS + 1.6, .1, 3.25), (XS + 3.42, 2.3, 2.92), 25),
    (S_[5], (-25.5, -13.5, 9.5), (0, 8.0, 3.4), 36, "cut"), (S_[6] - .02, (-23.0, -12.4, 7.6), (0, 8.0, 3.5), 36),
    (S_[6], (XB - 5.2, -14.0, 5.6), (XB, 1.2, 3.9), 36, "cut"), (S_[7] - .02, (XB - 3.4, -13.4, 4.8), (XB, 1.2, 3.9), 36),
    (S_[7], (-14.4, -2.4, 1.7), (-3.4, 3.0, 2.5), 36, "cut"), (S_[8] - .02, (-12.6, -.9, 1.6), (-3.4, 3.0, 2.2), 36), (S_[9] - .02, (-10.8, 1.2, 1.4), (-3.4, 3.0, 1.9), 34),
    (S_[9], (XB + 1.9, -3.9, 1.9), (XB - 3.2, 2.7, 1.75), 27, "cut"), (S_[10] - .02, (XB + 1.4, -3.2, 1.6), (XB - 3.1, 2.7, 1.6), 27),
    (S_[10], (XB - 3.6, -12.6, 3.2), (XB - .2, 1.0, 3.2), 35, "cut"), (S_[12] - .02, (XB + .8, -12.4, 2.8), (XB, 1.0, 3.3), 35),
    (S_[12], (XC - 9.0, -11.0, 3.0), (XC - .4, .3, 1.4), 42, "cut"), (T_WHOLE - .14, (XC - 7.4, -9.4, 1.6), (XC - .4, .2, 1.7), 42),
    (T_WHOLE - .12, (-18.6, -10.6, 2.2), (.4, 2.6, 4.3), 34, "cut"), (S_[14] - .02, (-17.6, -10.8, 1.8), (1.8, 2.6, 5.0), 34),
    (S_[14], (XE - 2.4, -6.2, 5.0), (XE - 1.2, 2.0, .95), 38, "cut"), (S_[15] - .1, (XE - 1.6, -6.4, 5.4), (XE - 1.1, 2.0, 1.05), 38), (S_[15] + .7, (XE + .2, -7.6, 6.6), (XE + .02, 2.0, 1.15), 38), (S_[16] - .02, (XE + .7, -7.4, 6.4), (XE + .02, 2.0, 1.15), 38),
    (S_[16], (-22.0, 1.4, 4.4), (0, 11.4, 3.6), 36, "cut"), (S_[17] - .02, (-18.4, 4.6, 3.0), (0, 13.6, 3.6), 36),
    (S_[17], (XS + 1.9, -3.9, 1.9), (XS - 3.2, 2.7, 1.75), 27, "cut"), (S_[18] - .02, (XS + .9, -2.6, 1.7), (XS - 3.2, 2.8, 1.65), 27),
    (S_[18], (XC - 10.0, -11.0, 5.6), (XC - .3, 0, .9), 40, "cut"), (T_EVERY - .12, (XC - 8.6, -9.6, 4.4), (XC - .3, 0, .8), 40),
    (T_EVERY - .1, (XS + 1.7, -.6, 3.16), (XS + 3.44, 2.4, 2.92), 27, "cut"), (S_[19] - .02, (XS + 1.9, -.2, 3.10), (XS + 3.44, 2.4, 2.90), 27),
    (S_[19], (XS + 3.0, -13.6, 4.0), (XS, 1.0, 3.6), 36, "cut"), (S_[20] - .02, (XS - 1.6, -13.2, 3.4), (XS, 1.0, 3.6), 36),
    (S_[20], (-24.0, -4.0, 5.2), (0, 9.4, 3.9), 36, "cut"), (S_[21] - .02, (-22.0, -1.8, 4.4), (0, 10.4, 3.9), 36),
    (S_[21], (XS + .6, -2.2, 1.7), (XS - 3.3, 2.6, 1.55), 28, "cut"), (T_RATE - .1, (XS - 2.35, 2.05, 1.20), (XS - 3.42, 2.66, 1.10), 36), (S_[22] - .02, (XS - 2.50, 2.18, 1.17), (XS - 3.42, 2.66, 1.09), 38),
    (S_[22], (XS + 1.0, -.4, 3.40), (XS + 3.40, 2.9, 3.00), 24, "cut"), (S_[23] - .02, (XS + 2.05, .30, 3.08), (XS + 3.44, 2.0, 2.87), 28),
    (S_[23], (XC - 9.6, -10.4, 4.6), (XC - .3, 0, 1.1), 40, "cut"), (S_[25] - .02, (XC - 9.2, -9.8, 4.2), (XC - .3, .2, 1.1), 40), (S_[25] + .45, (XC - 9.8, 1.6, 3.6), (XC - .3, 6.2, 1.1), 46), (S_[27] - .02, (XC - 9.2, 2.0, 3.3), (XC - .3, 6.2, 1.1), 46),
    (S_[27], (-19.5, 4.0, 2.6), (0, 14.0, 4.2), 36, "cut"), (DUR, (-23.5, 1.8, 3.6), (0, 13.6, 4.4), 36),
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
bake_scalar(cam_d, "dof.focus_distance", [(g_ - l).length for l, g_ in zip(cam_loc, cam_tgt)]); bake_scalar(cam_d, "dof.aperture_fstop", [2.0 if (g_ - l).length < 3 else (4.0 if (g_ - l).length < 8 else 11.0) for l, g_ in zip(cam_loc, cam_tgt)])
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
AP_ = {"door": (-3.6, 3, 1.1)}
def project(p, fr):
    q = cam_rot[fr].to_matrix().transposed() @ (Vector(p) - cam_loc[fr])
    if q.z >= -1e-3: return [-9999, -9999]
    k = cam_lens[fr] / 36.0 * 1920.0; return [round(540 + k * q.x / -q.z, 1), round(960 - k * q.y / -q.z, 1)]
anchors = {k: [project(p, fr) for fr in range(FRAMES)] for k, p in AP_.items()}
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4]}
for i, b in enumerate(S_): events[f"b{i}"] = round(b, 3)
events.update({k[2:].lower(): round(v, 3) for k, v in list(globals().items()) if k.startswith("T_") and isinstance(v, float)})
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
    r.resolution_percentage = int(arg("--pct", "100")); scene.frame_step = int(arg("--step", "1"))
    r.filepath = os.path.join(out, "f_"); bpy.ops.render.render(animation=True)
