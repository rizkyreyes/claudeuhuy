# How concrete is poured underwater (3d-144). Sets, 1 unit = 1 m: A finished bridge (0), B walled-off box in the river (200), D drop test (400), E pipe with basketball, 1 unit = 10 cm (600), G cement grains (800).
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
random.seed(144)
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
T_RIVER, T_FALLS, T_WASH, T_LOOSE, T_BIG, T_POURED, T_PIPE, T_RULE = K("river", 0), K("falls", 0), K("washes", 1), K("loose", 1), K("biggest", 2), K("poured", 2), K("pipe", 3), K("rule", 3)
T_BALL, T_WRONG, T_STEEL, T_SPOT, T_DOWN, T_PLATE, T_FILL, T_LIFT = K("basketball", 4), K("wrong", 5), K("steel", 6), K("spot", 6), K("down", 7), K("plate", 7), K("fill", 8), K("lift", 8)
T_OFF, T_SPREAD, T_STAY, T_BURIED, T_NEW, T_INSIDE, T_BARELY, T_GROWS, T_UP = K("off", 9), K("spreads", 9), K("stay", 11), K("buried", 11), K("new", 12), K("inside", 12), K("barely", 12), K("grows", 13), K("up", 13)
T_HIGH, T_RUSH, T_THRU, T_RUIN, T_COL, T_SEV, T_DAY, T_TEN = K("high", 14), K("rushes", 14), K("falls", 15), K("ruined", 15), K("columbia", 16), K("seventytwo", 16), K("day", 16), K("ten", 16)
T_HARD, T_DRY, T_REACT, T_PUMP, T_BUILD, T_FLOOR, T_DAM, T_FIRST, T_APART, T_DEEP, T_CRUSH = K("hardens", 17), K("dry", 17), K("reacts", 18), K("pump", 19), K("build", 19), K("floor", 19), K("dam", 21), K("first", 21), K("apart", 21), K("deep", 22), K("crushed", 22)
XB, XD, XE, XG = 200.0, 400.0, 600.0, 800.0
WD, WA, WB, WE, WG = [(0, S_[2])], [(S_[2], S_[3]), (S_[23], DUR)], [(S_[3], S_[4]), (S_[6], S_[17]), (S_[19], S_[20])], [(S_[4], S_[6]), (S_[20], S_[23])], [(S_[17], S_[19])]
CUTS_ = sorted({a for W_ in (WA, WB, WD, WE, WG) for a, b in W_ if a > 0} | {S_[1], S_[7], S_[8], S_[9], S_[10], S_[12], S_[13], S_[14], S_[16], T_TEN - .75}); next_cut = lambda t: min([c for c in CUTS_ if c > t + .02] + [DUR])
WZ, HW, YB = 13.0, 5.0, 6.8                                    # water level, half width and depth of the walled-off box
HU = lambda u: 5.2 * max(0.0, u) ** .55
def uf(t):   # how far the pour is, 0..1
    if t < S_[6]: return .50 + .02 * (t - S_[3])
    if t < S_[9]: return 0.0
    if t < S_[10]: return .20 * ease((t - T_OFF) / 1.6)
    if t < S_[13]: return .20 + .10 * (t - S_[10]) / (S_[13] - S_[10])
    if t < S_[14]: return .30 + .34 * ease((t - T_GROWS + .3) / 1.8)
    if t < S_[16]: return .45
    if t < S_[17]: return .45 + .53 * clamp01((t - S_[16]) / (T_TEN - .8 - S_[16]))
    return 1.0
def pz(t):   # height of the pipe mouth above the river bed
    h = HU(uf(t))
    if t < S_[6]: return h - 1.5
    if t < S_[7]: return 18.0
    if t < S_[8]: return .06 + 16 * (1 - ease((t - S_[7] + .3) / (T_PLATE - S_[7] + .5)))
    if t < S_[9]: return .06 + .16 * ease((t - T_LIFT) / .5)
    if t < S_[14]: return max(.22, h - 1.25)
    if t < S_[16]: return h - 1.25 + 2.55 * ease((t - S_[14] - .1) / (T_HIGH - S_[14] + .1))
    if t < S_[17]: return h - 1.4
    return 26.0
def lv(t):   # top of the concrete inside the pipe, above the mouth
    if S_[7] <= t < S_[8]: return .01
    if S_[8] <= t < S_[9]: return max(.01, 15.0 * ease((t - T_FILL) / (T_LIFT - T_FILL + .2)))
    if S_[14] <= t < S_[16]: return 15.0 - 14.0 * ease((t - T_RUSH) / 2.6)
    return 15.0
def wl(t):   # water level inside the walls
    return WZ if t < S_[19] else max(.02, WZ - 13.2 * ease((t - T_PUMP + .1) / 1.9))
flow = lambda t: 1.0 if inwin(t, [(S_[3], S_[4]), (T_OFF, S_[14] + .4), (S_[16], S_[17])]) else 0.0
def sun(t):  # 1 = day, 0 = night; three days and nights fly past during the 72 hours
    if S_[16] <= t < T_TEN - .75: return .5 + .5 * math.cos(2 * math.pi * 3 * (t - S_[16]) / (T_TEN - .75 - S_[16]))
    return .55
BZ = lambda t: 2.0 - 5.2 * ease((t - S_[4]) / 4.2) if t < S_[6] else (-6.0 - 2.4 * (t - S_[20]) if t < T_FIRST else -6.0 - 2.4 * (T_FIRST - S_[20]) - 24 * ease((t - T_FIRST) / (T_DEEP - T_FIRST + .3)))   # the ball
CRSH = lambda t: ease((t - T_CRUSH + .05) / .28)

# ---------- materials ----------
def coat(m_, w_=.6, r_=.05):
    try: bsdf_of(m_).inputs["Coat Weight"].default_value = w_; bsdf_of(m_).inputs["Coat Roughness"].default_value = r_
    except Exception: pass
def glow_by(m_, fn, rgb, gain): b = bsdf_of(m_); b.inputs["Emission Color"].default_value = (*rgb, 1); bake_socket(m_.node_tree, b.inputs["Emission Strength"], [gain * fn(t) for t in TS])
seg_on = lambda t, a, b, k=.25: ease((t - a) / k) * (1 - ease((t - b + .12) / .12)) if a <= t < b else 0.0
def concrete(name, scale, drift=None, glow=None, world=False):
    """wet concrete: grey paste with visible stones; glow(g, pos) returns an emission strength socket"""
    m_, b = mat(name, (.4, .38, .34), .42); g = G(m_.node_tree); tc = g.N.new("ShaderNodeTexCoord"); p = g.N.new("ShaderNodeNewGeometry").outputs["Position"] if world else tc.outputs["Object"]
    if drift: vm = g.N.new("ShaderNodeVectorMath"); g.L(p, vm.inputs[0]); g.L(g.xyz(0.0, 0.0, g.val(drift)), vm.inputs[1]); p = vm.outputs[0]
    v = g.N.new("ShaderNodeTexVoronoi"); v.inputs["Scale"].default_value = scale; g.L(p, v.inputs["Vector"]); st = g.smooth(v.outputs["Distance"], .30, .42, 1.0, 0.0); sc = g.N.new("ShaderNodeSeparateColor"); g.L(v.outputs["Color"], sc.inputs[0]); pick = g.mul(st, g.smooth(sc.outputs[0], .40, .46))
    paste = g.ramp(g.noise(p, scale * .35, 5.0), [(0.3, (.20, .185, .165)), (.7, (.34, .315, .28))]); stone = g.ramp(sc.outputs[1], [(0.0, (.30, .22, .15)), (.5, (.52, .47, .40)), (1.0, (.16, .17, .18))]); g.L(g.mixc(pick, paste, stone), b.inputs["Base Color"])
    bp = g.N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = .5; bp.inputs["Distance"].default_value = .15 / scale; g.L(g.add(pick, g.mul(g.noise(p, scale * 1.6, 4.0), .4)), bp.inputs["Height"]); g.L(bp.outputs["Normal"], b.inputs["Normal"]); coat(m_, .35, .18)
    if glow: b.inputs["Emission Color"].default_value = (1.0, .56, .16, 1); g.L(glow(g, tc.outputs["Object"]), b.inputs["Emission Strength"])
    return m_
def fresh(g, p):   # glow where new concrete leaves the pipe and pushes outward
    s = g.N.new("ShaderNodeSeparateXYZ"); g.L(p, s.inputs[0]); dz = g.sub(s.outputs[2], g.val(pz)); d = g.m("SQRT", g.add(g.add(g.mul(s.outputs[0], s.outputs[0]), g.mul(s.outputs[1], s.outputs[1])), g.mul(dz, dz)))
    w_ = g.add(.62, g.mul(g.m("SINE", g.sub(g.mul(d, 7.5), g.val(lambda t: t * 6.5))), .38)); return g.mul(g.smooth(d, .1, 2.3, 1.0, 0.0), w_, g.val(lambda t: flow(t) * (1.15 if t >= S_[10] else .8)))
M_CNC = concrete("Wet concrete", 4.2, None, fresh); M_CIN = concrete("Concrete in the pipe", 5.0, lambda t: t * 2.2, None, True); glow_by(M_CIN, lambda t: .16, (1.0, .56, .16), 1.0); M_LMP = concrete("Lumps", 3.0)
M_STL, _b = mat("Steel", (.62, .65, .70), .28, .6); M_DKM, _b = mat("Dark metal", (.05, .055, .06), .35, .7); M_YEL, _b = mat("Crane yellow", (.85, .42, .04), .35); coat(M_YEL); M_PLT, _b = mat("End plate", (.85, .10, .04), .35, .3); M_STN, _b = mat("Loose stones", (.42, .38, .33), .7); noise_bump(M_STN, 3.0, .5, ((.20, .17, .14), (.62, .56, .48)))
M_PIL = pbr("rusty_metal_02", .5, .1, "Sheet piles", 1.5); grade(M_PIL, .7, 1.0, (.95, .72, .58)); M_BED = pbr("coast_sand_01", .35, .1, "River bed", .9); grade(M_BED, .7, .8, (.80, .78, .66)); M_SOI = pbr("excavated_soil_wall", .25, .1, "Soil below", .9); grade(M_SOI, .8, .8, (.85, .72, .55)); M_ROK = pbr("rock_wall_08", .3, .1, "Rock", 1.0); M_HRD = pbr("brushed_concrete", .25, .1, "Hard concrete", 1.5); M_RBR, _b = mat("Rebar", (.40, .16, .07), .55, .5); M_ASP = pbr("asphalt_02", .3, 0, "Road", .7)
M_DUST, _b = mat("Grit", (.55, .50, .44), .9); M_RAW = M_STN; M_MIR, _b = mat("Polished black", (.010, .018, .020), .10); coat(M_MIR, 1.0, .03); M_LAMP, _b = emat("Work lamp", (1.0, .78, .46), 9.0); M_WHT, _b = mat("White", (.8, .8, .76), .4); M_FISH, _b = mat("Fish", (.30, .42, .44), .25, .4); M_BUB, _b = emat("Bubble", (.45, .85, .95), .6, alpha=.35)
M_SEAL = pbr("brushed_concrete", .25, .1, "Pier foot", 1.5); glow_by(M_SEAL, lambda t: .75 * seg_on(t, T_POURED - .3, S_[3], .4) + .5 * seg_on(t, S_[23] + .8, DUR + 1, .5), (1.0, .55, .10), 1.0)
def tint(name, rgb, fac, depth=0.0):   # a sheet of water in front of the cut: see-through, darker further down
    m_ = bpy.data.materials.new(name); m_.use_nodes = True; m_.node_tree.nodes.clear(); g = G(m_.node_tree); o_ = g.N.new("ShaderNodeOutputMaterial"); mx = g.N.new("ShaderNodeMixShader"); em = g.N.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (*rgb, 1); tr = g.N.new("ShaderNodeBsdfTransparent"); tr.inputs["Color"].default_value = (.62, .90, .95, 1)
    ge = g.N.new("ShaderNodeNewGeometry"); s = g.N.new("ShaderNodeSeparateXYZ"); g.L(ge.outputs["Position"], s.inputs[0]); g.L(g.add(fac, g.mul(g.smooth(s.outputs[2], WZ, 0.0), depth)), mx.inputs[0]); g.L(tr.outputs[0], mx.inputs[1]); g.L(em.outputs[0], mx.inputs[2]); g.L(mx.outputs[0], o_.inputs["Surface"]); return m_
M_WIN_, M_WOUT = tint("Water inside", (.012, .16, .19), .16, .10), tint("Water outside", (.008, .10, .13), .36, .22)
def surface(name, rgb, scale):
    m_, b = mat(name, rgb, .06, alpha=.90); g = G(m_.node_tree); tc = g.N.new("ShaderNodeTexCoord"); vm = g.N.new("ShaderNodeVectorMath"); g.L(tc.outputs["Object"], vm.inputs[0]); g.L(g.xyz(g.val(lambda t: t * .5), g.val(lambda t: t * .25), g.val(lambda t: t * .35)), vm.inputs[1]); bp = g.N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = .55; bp.inputs["Distance"].default_value = .25; g.L(g.noise(vm.outputs[0], scale, 4.0, .6), bp.inputs["Height"]); g.L(bp.outputs["Normal"], b.inputs["Normal"]); return m_
M_SRF = surface("River surface", (.012, .10, .12), .8)
M_AIR, _b = emat("Water in", (.25, .80, 1.0), 2.8, alpha=.85); M_AIN, _b = emat("Concrete flow", (1.0, .60, .14), 2.6)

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
# shared: falling stones, clouds, arrows, river
# =====================================================================================================
def fallers(name, S0, S1, delay, v, inst, size, t0, shrink=False, wins=None, wob=.05):
    """each point sinks from S0 to S1 after its own delay and stays there; shrink: it washes away on the way down"""
    R_ = random.Random(name); n = len(S0); o = pts_obj(name, S0, go=("FLOAT_VECTOR", [tuple(Vector(b) - Vector(a)) for a, b in zip(S0, S1)]), dl=("FLOAT", delay), ln=("FLOAT", [max(.05, (Vector(b) - Vector(a)).length) for a, b in zip(S0, S1)]), sz=("FLOAT", size), ph=("FLOAT", [R_.random() * 6.28 for _ in range(n)]))
    ng, g, gi, go = gn_new(name); T = g.val(lambda t: t - t0); el = g.sub(T, attr(g, "dl", "FLOAT")); fr = g.m("DIVIDE", g.mul(el, v), attr(g, "ln", "FLOAT")); fr = g.m("MINIMUM", g.m("MAXIMUM", fr, 0.0), 1.0)
    v1 = g.N.new("ShaderNodeVectorMath"); v1.operation = "SCALE"; g.L(attr(g, "go", "FLOAT_VECTOR"), v1.inputs[0]); g.L(fr, v1.inputs["Scale"]); a = g.mul(g.sub(1.0, fr), wob); ph = attr(g, "ph", "FLOAT"); v2 = g.N.new("ShaderNodeVectorMath"); g.L(v1.outputs[0], v2.inputs[0]); g.L(g.xyz(g.mul(g.m("SINE", g.add(g.mul(el, 5.0), ph)), a), g.mul(g.m("COSINE", g.add(g.mul(el, 4.3), ph)), a), 0.0), v2.inputs[1])
    sp = g.N.new("GeometryNodeSetPosition"); g.L(gi.outputs[0], sp.inputs["Geometry"]); g.L(v2.outputs[0], sp.inputs["Offset"]); io = g.N.new("GeometryNodeInstanceOnPoints"); ob = g.N.new("GeometryNodeObjectInfo"); ob.inputs["Object"].default_value = inst; g.L(sp.outputs[0], io.inputs["Points"]); g.L(ob.outputs["Geometry"], io.inputs["Instance"])
    k = g.mul(attr(g, "sz", "FLOAT"), g.smooth(el, 0.0, .06)); k = g.mul(k, g.smooth(fr, .15, .92, 1.0, 0.0)) if shrink else k; g.L(g.xyz(k, k, k), io.inputs["Scale"]); g.L(g.xyz(g.add(ph, g.mul(fr, 5.0)), g.mul(ph, 1.7), g.mul(ph, 2.3)), io.inputs["Rotation"]); g.L(io.outputs[0], go.inputs[0]); o.modifiers.new("fall", "NODES").node_group = ng; windows(o, wins or [(t0, next_cut(t0))]); return o
def cloud(name, loc, sclf, densf, rgb, wins, scale=1.6):
    m_ = bpy.data.materials.new(name); m_.use_nodes = True; m_.node_tree.nodes.clear(); g = G(m_.node_tree); o_ = g.N.new("ShaderNodeOutputMaterial"); vs_ = g.N.new("ShaderNodeVolumeScatter"); vs_.inputs["Color"].default_value = (*rgb, 1); tc = g.N.new("ShaderNodeTexCoord"); vm = g.N.new("ShaderNodeVectorMath"); g.L(tc.outputs["Object"], vm.inputs[0]); g.L(g.xyz(0.0, 0.0, g.val(lambda t: t * .25)), vm.inputs[1])
    s = g.N.new("ShaderNodeVectorMath"); s.operation = "LENGTH"; g.L(tc.outputs["Object"], s.inputs[0]); g.L(g.mul(g.smooth(g.noise(vm.outputs[0], scale, 4.0), .40, .66), g.smooth(s.outputs["Value"], .45, .98, 1.0, 0.0), g.val(densf)), vs_.inputs["Density"]); g.L(vs_.outputs[0], o_.inputs["Volume"]); V_ = sphere(name, 1.0, m_, loc, 3); V_.visible_shadow = False; windows(V_, wins); bake_scale(V_, sclf); return V_
def arrow(name, p, d_, L_, rgb, wins, t0, amp=.12, k=1.0):
    m_, _ = emat(name, rgb, 2.2); bm = bmesh.new(); add_cyl(bm, .085 * k, L_ * .62, (0, 0, L_ * .31), 24); add_cyl(bm, .21 * k, L_ * .38, (0, 0, L_ * .81), 24, r2=.004); o = smooth(mesh_obj(name, bm, m_)); dv = Vector(d_).normalized(); o.rotation_euler = dv.to_track_quat("Z", "Y").to_euler(); no_diffuse(o); windows(o, wins)
    pf = p if callable(p) else (lambda t: p); bake_loc(o, lambda t: tuple(Vector(pf(t)) + dv * amp * math.sin(t * 9))); bake_scale(o, lambda t: (max(.01, pop(t, t0, .22)),) * 3); return o
def half_tube(name, r0, r1, z0, z1, m_, seg=20):
    """steel pipe cut open towards the camera (-y)"""
    bm = bmesh.new(); R = [[bm.verts.new((r * math.cos(a), r * math.sin(a), z)) for a in [math.pi * i / seg for i in range(seg + 1)]] for r, z in ((r0, z0), (r1, z0), (r1, z1), (r0, z1))]
    for i in range(seg):
        for q in range(4): bm.faces.new((R[q][i], R[q][i + 1], R[(q + 1) % 4][i + 1], R[(q + 1) % 4][i]))
    for e in (0, seg): bm.faces.new([R[q][e] for q in range(4)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return mesh_obj(name, bm, m_)
def half_core(name, r, h, m_, seg=20):
    bm = bmesh.new(); A = [[bm.verts.new((r * math.cos(math.pi * i / seg), r * math.sin(math.pi * i / seg), z)) for i in range(seg + 1)] for z in (0, h)]
    for i in range(seg): bm.faces.new((A[0][i], A[0][i + 1], A[1][i + 1], A[1][i]))
    bm.faces.new((A[0][0], A[0][seg], A[1][seg], A[1][0])); bm.faces.new(A[0]); bm.faces.new(A[1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return mesh_obj(name, bm, m_)
def plane(name, pts, m_): bm = bmesh.new(); bm.faces.new([bm.verts.new(p) for p in pts]); return mesh_obj(name, bm, m_)
STONE = [src(sphere(f"Stone {i}", 1.0, M_STN, sub=2, lump=.55, seed=i + 3)) for i in range(2)]; LUMP = src(sphere("Lump", 1.0, M_LMP, sub=2, lump=.5, seed=9)); BUB = src(sphere("Bubble", 1.0, M_BUB, sub=1))
R_ = random.Random(17)
def backdrop(ox, y, wins, z1=WZ, w_=70):   # murky water behind everything
    m_, b = mat("Murk", (0, 0, 0), 1.0); g = G(m_.node_tree); ge = g.N.new("ShaderNodeNewGeometry"); s = g.N.new("ShaderNodeSeparateXYZ"); g.L(ge.outputs["Position"], s.inputs[0]); g.L(g.ramp(g.smooth(s.outputs[2], 0.0, WZ), [(0.0, (.003, .022, .030)), (.6, (.008, .065, .080)), (1.0, (.020, .15, .17))]), b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = .8; o = plane("Backdrop", [(ox - w_, y, -.5), (ox + w_, y, -.5), (ox + w_, y, z1), (ox - w_, y, z1)], m_); windows(o, wins); return o
hb = lambda x, y: .10 * MN.noise(Vector((x * .6, y * .6, 1.3))) + .05 * MN.noise(Vector((x * 1.9, y * 1.9, 4.0)))
def bed(ox, wins, y0=-.04, y1=16, w_=30):
    a = grid_hf("Bed", ox - w_, ox + w_, y0, y1, .5, lambda x, y: hb(x - ox, y), M_BED); b = box("Soil", ox - w_, ox + w_, y0, y1, -9, -.12, M_SOI); P = [(ox + R_.uniform(-14, 14), R_.uniform(y0 + .1, 9), .02) for _ in range(420)]; c_ = instances("Bed stones", P, STONE[0], [(R_.random() * 6, R_.random() * 6, 0) for _ in P], [(R_.uniform(.04, .16),) * 3 if R_.random() < .93 else (R_.uniform(.25, .5),) * 3 for _ in P]); [windows(o, wins) for o in (a, b, c_)]
FSH = src(sphere("Fish body", 1.0, M_FISH, sub=2)); FSH.data.transform(Matrix.Diagonal((.34, .06, .12, 1))); bm = bmesh.new(); bm.from_mesh(FSH.data); vs = [bm.verts.new(p) for p in ((-.28, 0, 0), (-.50, 0, .14), (-.50, 0, -.14))]; bm.faces.new(vs); bm.to_mesh(FSH.data); bm.free()
def school(ox, x0, z0, n, wins, dx=.5):
    P = [(R_.uniform(-1.6, 1.6), R_.uniform(.6, 4.5), R_.uniform(-1.4, 1.4)) for _ in range(n)]; o = instances("Fish school", P, FSH, [(0, 0, R_.gauss(0, .15)) for _ in P], [(R_.uniform(.6, 1.1),) * 3 for _ in P]); windows(o, wins); bake_loc(o, lambda t: (ox + x0 + dx * ((t * .9) % 14) - 3.5 * dx, .15 * math.sin(t * 2), z0 + .25 * math.sin(t * .8)))

# =====================================================================================================
# SET B (x = 200): the walled-off box in the river, cut open at y = 0
# =====================================================================================================
bed(XB, WB); backdrop(XB, 13, WB); school(XB, 8.2, 5.5, 9, WB, .35); school(XB, -8.6, 8.0, 7, WB, .3)
for nm, x0, x1 in (("L", XB - 40, XB - HW - .2), ("R", XB + HW + .2, XB + 40)): windows(no_diffuse(plane(f"Tint {nm}", [(x0, -.3, 0), (x1, -.3, 0), (x1, -.3, WZ), (x0, -.3, WZ)], M_WOUT)), WB); windows(grid_hf(f"River {nm}", x0, x1, -.3, 60, 6, lambda x, y: WZ, M_SRF), WB)
windows(grid_hf("River far", XB - HW - .2, XB + HW + .2, YB + .3, 60, 6, lambda x, y: WZ, M_SRF), WB)
o = no_diffuse(plane("Tint in", [(-HW + .1, -.32, 0), (HW - .1, -.32, 0), (HW - .1, -.32, 1), (-HW + .1, -.32, 1)], M_WIN_)); windows(o, WB); o.location.x = XB; bake_scale(o, lambda t: (1, 1, wl(t))); o = grid_hf("Surface in", -HW + .1, HW - .1, -.3, YB, .6, lambda x, y: 0, M_SRF); tdry = next(t for t in TS if t > T_PUMP and wl(t) < 4.9); windows(o, [w for w in WB[:-1]] + [(S_[19], tdry)]); bake_loc(o, lambda t: (XB, 0, wl(t)))
def pile(L_, k):   # one corrugated steel sheet pile, driven from above
    bm = bmesh.new(); T_, B_ = [[bm.verts.new((x, y, z)) for x, y in L_] for z in (14.6, -2.8)]; [bm.faces.new((B_[i], B_[i + 1], T_[i + 1], T_[i])) for i in range(len(L_) - 1)]; o = mesh_obj("Sheet pile", bm, M_PIL); md = o.modifiers.new("Thick", "SOLIDIFY"); md.thickness = .07; windows(o, WB); td = S_[6] + .25 + (T_SPOT + .1 - S_[6]) * k; bake_loc(o, lambda t: (XB, 0, 15 * (1 - ease((t - td) / .42)) if S_[6] <= t < S_[7] else 0)); return o
zz = lambda n, w_: [(w_ * i / n, .13 if (i // 2) % 2 else -.13) for i in range(n + 1)]; PW = 2 * HW / 10
for i in range(10): pile([(-HW + i * PW + a, YB + b) for a, b in zz(4, PW)], .25 + .5 * i / 9)
for i in range(6): pile([(-HW + b, YB * (5 - i) / 6 + a) for a, b in zz(4, YB / 6)], .25 * (5 - i) / 5 * .8); pile([(HW + b, YB * (5 - i) / 6 + a) for a, b in zz(4, YB / 6)], .78 + .2 * i / 5)
WLR = [(-HW + .13, -HW + .45, 0, YB - .1, z, z + .3) for z in (7.4, 13.4)] + [(HW - .45, HW - .13, 0, YB - .1, z, z + .3) for z in (7.4, 13.4)] + [(-HW + .13, HW - .13, YB - .5, YB - .15, z, z + .3) for z in (7.4, 13.4)]
o = boxes("Walers", WLR, M_YEL, .02); o.location.x = XB; windows(o, [(S_[3], S_[4]), (T_SPOT + .35, S_[17]), (S_[19], S_[20])])
# the concrete body: a sheet over the top plus a front face on the cut, morphed through nine stages of the pour
NX, NY, NZ = 56, 26, 12; X0, X1 = -HW + .14, HW - .14
def top(u, x, y): r = math.sqrt(x * x + y * y + .35); h = HU(u) - (.62 - .50 * u) * (r - .59); return max(-.35, h + (.05 + .05 * u) * MN.noise(Vector((x * 1.1, y * 1.1, 2.0 + u * 2))) * (1 if h > 0 else 0))
def cbody(u):
    V = [(X0 + (X1 - X0) * i / NX, (YB - .15) * j / NY) for j in range(NY + 1) for i in range(NX + 1)]; P = [(x, y, top(u, x, y)) for x, y in V]
    for k in range(1, NZ + 1):
        for i in range(NX + 1): x = X0 + (X1 - X0) * i / NX; z = top(u, x, 0); P.append((x, 0, z + (-.4 - z) * k / NZ))
    return P
me = bpy.data.meshes.new("Concrete"); fcs = [(j * (NX + 1) + i, j * (NX + 1) + i + 1, (j + 1) * (NX + 1) + i + 1, (j + 1) * (NX + 1) + i) for j in range(NY) for i in range(NX)]; b0 = (NY + 1) * (NX + 1); rw = lambda k, i: i if k == 0 else b0 + (k - 1) * (NX + 1) + i; fcs += [(rw(k, i), rw(k + 1, i), rw(k + 1, i + 1), rw(k, i + 1)) for k in range(NZ) for i in range(NX)]
me.from_pydata(cbody(0), [], fcs); me.materials.append(M_CNC); CN = bpy.data.objects.new("Concrete", me); CL.objects.link(CN); smooth(CN); CN.location.x = XB; windows(CN, WB); US = [0, .03, .08, .16, .26, .40, .58, .78, 1.0]; CN.shape_key_add(name="Basis")
for q in range(1, len(US)):
    k = CN.shape_key_add(name=f"U{q}"); k.data.foreach_set("co", [c for p in cbody(US[q]) for c in p]); k.keyframe_insert("value", frame=1); val = []
    for t in TS:
        u = uf(t); i = max(j for j in range(len(US)) if US[j] <= u + 1e-9); f_ = (u - US[i]) / (US[i + 1] - US[i]) if i + 1 < len(US) else 0; val.append(1 - f_ if q == i else (f_ if q == i + 1 else 0.0))
    _fill(_fcs(me.shape_keys).find(f'key_blocks["U{q}"].value'), val)
# the pipe: cut open, hopper on top, everything hangs on one empty
WP = [(S_[3], S_[4]), (S_[7], S_[17])]; PE = empty("Pipe", (XB, 0, 0)); bake_loc(PE, lambda t: (XB, -.035, pz(t))); PR = .30
sh = half_tube("Pipe shell", PR - .045, PR, 0, 16, M_STL); fl = [half_tube("Flange", PR, PR + .09, z, z + .10, M_DKM) for z in (3, 6, 9, 12, 15)]; hp = half_tube("Hopper", .30, .36, 16, 16.02, M_YEL); bm = bmesh.new(); seg = 20; A = [[bm.verts.new((r * math.cos(math.pi * i / seg), r * math.sin(math.pi * i / seg), z)) for i in range(seg + 1)] for r, z in ((PR, 16), (1.05, 17.3), (1.05, 17.9), (.98, 17.9), (.98, 17.32), (PR - .045, 16.05))]; [bm.faces.new((A[q][i], A[q][i + 1], A[q + 1][i + 1], A[q + 1][i])) for q in range(5) for i in range(seg)]; hc = mesh_obj("Hopper cone", bm, M_YEL)
adopt(PE, sh, hp, hc, *fl); core = half_core("Pipe concrete", PR - .05, 1.0, M_CIN); core.parent = PE; bake_scale(core, lambda t: (1, 1, max(.001, lv(t)))); hcf = half_core("Hopper concrete", .9, .25, M_LMP); hcf.location = (0, 0, 17.3); hcf.parent = PE; ct = plane("Pipe water", [(-PR + .05, -.004, 0), (PR - .05, -.004, 0), (PR - .05, -.004, 1), (-PR + .05, -.004, 1)], M_WIN_); ct.parent = PE
bake_scale(ct, lambda t: (1, 1, max(.001, min(15.5, max(0, wl(t) - pz(t)) if inwin(t, [(S_[14], S_[16])]) and t > T_RUSH else .001))))
hose = curve_obj("Pump hose", [(XB + 9 - 8.6 * (1 - math.cos(a)) / 1, 1.6 + .4 * math.sin(a), 13.8 + 6.4 * math.sin(a)) for a in [math.pi * .5 * i / 16 for i in range(17)]], .13, M_DKM)
for o in (sh, hp, hc, core, hcf, ct, *fl): windows(o, WP)
windows(hose, [(S_[3], S_[4]), (S_[8], S_[17])]); windows(hcf, [(S_[3], S_[4]), (T_FILL, S_[17])])
pl = cyl("End plate", PR + .08, .05, (0, 0, 0), M_PLT, 40); windows(pl, [(S_[7], S_[10])]); po = lambda t: ease((t - T_OFF + .1) / .5); bake_loc(pl, lambda t: (XB + 1.55 * po(t), .05 + .45 * po(t), (pz(t) - .03) * (1 - po(t)) + .14 * po(t) + .45 * math.sin(math.pi * po(t)))); bake_rot(pl, lambda t: (.10 * po(t), 2.9 * po(t), 0))
ring("Plate ring", (XB, -.5, .10), T_PLATE, .85, RED); ring("Lift ring", (XB, -.5, .25), T_LIFT, .8, GOLD); ring("Off ring", (XB, -.5, .3), T_OFF, .9, GOLD); ring("Mouth ring", (XB, -.6, HU(.24) - 1.25), T_BURIED - .1, .95, GOLD); ring("Rule ring", (XB, -.6, HU(.55) - 1.5), T_RULE - .1, 1.0, GOLD); ring("Air ring", (XB, -.6, HU(.45) + 1.3), T_HIGH, .9, RED); ring("Width ring", (XB, -.6, 9.6), T_TEN, .8, GOLD) if 0 else None
FW = [(S_[12], S_[13])]; mz = lambda t: HU(uf(t)) - 1.25
for sx in (-1, 1):
    arrow("New out", lambda t, sx=sx: (XB + sx * .42, -.14, mz(t) + .02), (sx, 0, -.12), .95, (1.0, .60, .14), FW, T_INSIDE - .3, .10, .8); arrow("New up", lambda t, sx=sx: (XB + sx * .95, -.14, mz(t) + .30), (sx * .55, 0, 1), .75, (1.0, .60, .14), FW, T_INSIDE + .1, .10, .8)
    arrow("Water in", lambda t, sx=sx: (XB + sx * 1.35, -.14, pz(t) + .55), (-sx, 0, -.45), .95, (.25, .80, 1.0), [(T_RUSH - .1, S_[16])], T_RUSH - .05, .14, .9)
arrow("New down", lambda t: (XB, -.10, mz(t) + 2.1), (0, 0, -1), .9, (1.0, .60, .14), FW, T_NEW, .12, .75); hh = HU(.45)
for sx in (-1, 1): arrow("Width", (XB + sx * 1.32, -.16, 8.7), (-sx, 0, 0), .86, (1.0, .74, .27), [(T_TEN - .75, S_[17])], T_TEN - .1, .06, .8)
def splash(n, r0, r1, z0, z1, ox, oz, dl, sz): a = [R_.random() * 6.28 for _ in range(n)]; S0 = [(ox + r0 * math.cos(q) * R_.random(), -.10 - .12 * R_.random(), z0 + oz) for q in a]; S1 = [(ox + r1 * R_.gauss(0, .5), abs(R_.gauss(0, .5)) * r1 * .6 - .35, z1 + .1 * R_.random()) for q in a]; return S0, [(x, y, z - .42 * abs(x - ox)) for x, y, z in S1], [R_.uniform(0, dl) for _ in range(n)], [R_.uniform(*sz) for _ in range(n)]
A_ = splash(240, .2, 1.7, hh + 1.25, hh + .08, XB, 0, 3.6, (.035, .10)); fallers("Ruined stones", A_[0], A_[1], A_[2], 1.9, STONE[1], A_[3], T_RUSH + .25, wins=[(T_RUSH + .2, S_[16])]); A_ = splash(110, .2, 1.0, hh + 1.25, hh + .1, XB, 0, 3.6, (.10, .20)); fallers("Ruined lumps", A_[0], A_[1], A_[2], 1.5, LUMP, A_[3], T_RUSH + .25, True, [(T_RUSH + .2, S_[16])])
cloud("Washed cement", (XB, .1, hh + .75), lambda t: (lambda q: (.5 + 2.1 * q, .5 + .9 * q, .45 + .85 * q))(ease((t - T_RUSH) / 3.0)), lambda t: 2.0 * ease((t - T_RUSH - .2) / .8), (.72, .70, .64), [(T_RUSH + .1, S_[16])])
o = motes("Bubbles", [(XB + R_.uniform(-1.6, 1.6), R_.uniform(-.2, 2), .6) for _ in range(90)], [(0, 0, 11)] * 90, BUB, .22, .14, .05); windows(o, [(S_[3], S_[4]), (S_[9], S_[17])])
# pumped out: bars and the pier go up
SZ = 4.7; P = [(XB + sx * 1.7 * q, 2.6 + sy * 1.2, 0) for sy in (-1, 1) for sx in (-1, 1) for q in (.1, .32, .55, .78, 1.0)] + [(XB + sx * 1.7, 2.6 + 1.2 * q, 0) for sx in (-1, 1) for q in (-.6, -.2, .2, .6)]; bm = bmesh.new(); [add_cyl(bm, .05, 11, (x - XB, y, 5.5), 8) for x, y, _ in P]; [add_box(bm, -1.75, 1.75, 1.35, 1.40, z, z + .05) for z in [.6 * i for i in range(1, 18)]]; rb = mesh_obj("Rebar cage", bm, M_RBR); windows(rb, [(S_[19], S_[20])]); gr = lambda t: ease((t - T_PUMP - .55) / 1.0); bake_loc(rb, lambda t: (XB, 0, SZ - .3)); bake_scale(rb, lambda t: (1, 1, max(.01, gr(t))))
pr = box("Pier column", -2.0, 2.0, 1.1, 4.1, 0, 1, M_HRD); windows(pr, [(T_BUILD - .1, S_[20])]); bake_loc(pr, lambda t: (XB, 0, SZ - .3)); bake_scale(pr, lambda t: (1, 1, max(.01, 8.2 * ease((t - T_BUILD + .05) / 1.9)))); bm = bmesh.new(); [add_box(bm, -4.3 + x, -4.24 + x, 1.0, 1.06, 4.5, 14.6) for x in (0, .5)]; [add_box(bm, -4.3, -3.74, 1.0, 1.05, 4.7 + .33 * i, 4.74 + .33 * i) for i in range(30)]; o = mesh_obj("Ladder", bm, M_YEL); o.location.x = XB; windows(o, [(S_[19], S_[20])]); o = boxes("Work lamps", [(sx * 4.2 - .2, sx * 4.2 + .2, 6.2, 6.3, 8.8, 9.1) for sx in (-1, 1)], M_LAMP); o.location.x = XB; windows(o, [(S_[19], S_[20])])

# =====================================================================================================
# SET A (x = 0): the finished bridge, river cut open
# =====================================================================================================
bed(0, WA, -4.2, 22, 45); backdrop(0, 20, WA); school(0, 6.5, 6.5, 12, WA, .4); school(0, -7, 3.5, 8, WA, .3); windows(no_diffuse(plane("Tint A", [(-60, -4.3, 0), (60, -4.3, 0), (60, -4.3, WZ), (-60, -4.3, WZ)], tint("Water A", (.008, .11, .14), .26, .16))), WA); windows(grid_hf("River A", -90, 90, -4.3, 120, 6, lambda x, y: WZ, M_SRF), WA)
ob_ = [boxes("Pier foot", [(-5, 5, -3.6, 4.6, -.6, 4.6)] + [(sx * 44 - 5, sx * 44 + 5, -3.6, 4.6, -.6, 4.6) for sx in (-1, 1)], M_SEAL, .08), boxes("Piers", [(x - 1.9, x + 1.9, -1.6, 2.6, 4.6, 26) for x in (-44, 0, 44)] + [(x - 2.5, x + 2.5, -2.3, 3.3, 24.8, 26) for x in (-44, 0, 44)], M_HRD, .12)]; hd = lambda x: 26 + 2.4 * min(1.0, abs(((x + 22) % 44) - 22) / 18) ** 1.6
xs = [-66 + 132 * i / 132 for i in range(133)]; ob_.append(prism_xz("Girder", [(x, hd(x)) for x in xs] + [(66, 29.6), (-66, 29.6)], -2.2, 3.2, M_HRD)); ob_.append(box("Deck", -66, 66, -3.4, 4.4, 29.6, 29.95, M_HRD)); ob_.append(box("Road A", -66, 66, -3.0, 4.0, 29.95, 29.98, M_ASP)); ob_.append(boxes("Rails", [(-66, 66, y, y + .12, 30.5, 30.62) for y in (-3.3, 4.2)] + [(x, x + .08, y, y + .10, 29.95, 30.6) for x in range(-66, 67, 2) for y in (-3.3, 4.2)], M_WHT))
ob_.append(boxes("Lamp posts", [(x - .06, x + .06, 4.3, 4.42, 29.9, 35) for x in range(-60, 61, 12)] + [(x - .06, x + .06, 3.2, 4.4, 34.9, 35) for x in range(-60, 61, 12)], M_DKM)); ob_.append(boxes("Lamp heads", [(x - .2, x + .2, 3.0, 3.6, 34.75, 34.9) for x in range(-60, 61, 12)], M_LAMP)); [windows(o, WA) for o in ob_]
M_TL, _b = emat("Tail light", (1, .06, .02), 8); M_HL, _b = emat("Head light", (1, .92, .75), 10)
for i in range(9):
    m_, _ = mat("Car", ((.55, .06, .04), (.7, .7, .68), (.04, .16, .30), (.05, .05, .06))[i % 4], .25); coat(m_); L2 = -1 if i % 2 else 1; y = -1.6 if L2 > 0 else 2.0; a = boxes("Car", [(-2.1, 2.1, y - .85, y + .85, 30.25, 30.95), (-1.1, 1.3, y - .75, y + .75, 30.95, 31.5)], m_, .15); b = boxes("Car lights", [(L2 * 2.05, L2 * 2.14, y - .7, y + .7, 30.55, 30.7)], M_HL); c_ = boxes("Car tail", [(-L2 * 2.14, -L2 * 2.05, y - .7, y + .7, 30.6, 30.72)], M_TL); x0 = -50 + 13 * i
    for o in (a, b, c_): windows(o, WA); bake_loc(o, lambda t, x0=x0, L2=L2: (((x0 + L2 * 7.5 * t + 55) % 110) - 55, 0, 0))
HLL = grid_hf("Hills", -140, 140, 95, 150, 5, lambda x, y: WZ - 2 + (y - 95) * .5 * (.55 + .5 * MN.noise(Vector((x * .02, y * .02, 3)))) + 3 * MN.noise(Vector((x * .07, y * .07, 8))), pbr("leafy_grass", .05, 0, "Far hills", .35)); windows(HLL, WA + WB); bake_loc(HLL, lambda t: (0 if inwin(t, WA) else XB, 0, 0))

# =====================================================================================================
# SET D (x = 400): wet concrete dropped into the river
# =====================================================================================================
DZ = 7.4; bed(XD, WD, -5, 14); backdrop(XD, 13, WD, DZ); windows(grid_hf("Surface D", XD - 40, XD + 40, -5.1, 60, 2, lambda x, y: DZ, M_SRF), WD); windows(no_diffuse(plane("Tint D", [(XD - 40, -5.1, 0), (XD + 40, -5.1, 0), (XD + 40, -5.1, DZ), (XD - 40, -5.1, DZ)], tint("Water D", (.008, .12, .15), .12, .10))), WD); school(XD, 3.4, 4.6, 8, WD, .3)
BKT = empty("Bucket", (XD + .9, 0, DZ + 1.25)); a = smooth(cyl("Bucket wall", .75, 1.3, (0, 0, 0), M_YEL, 48, r2=1.0)); b = cyl("Bucket fill", .9, .1, (0, 0, .62), M_LMP, 40); c_ = curve_obj("Bucket bail", [(0, 1.06 * math.cos(q), 1.75 * math.sin(q)) for q in [math.pi * i / 16 for i in range(17)]], .045, M_DKM); d_ = curve_obj("Bucket cable", [(0, 0, 1.72), (0, 0, 14)], .04, M_DKM); adopt(BKT, a, b); c_.location = (XD + .9, 0, DZ + 1.25); [windows(o, WD) for o in (a, b, c_, d_)]; d_.location = (XD + .9, 0, DZ + 1.25)
bo_ = lambda t: ease((t - T_FALLS + .75) / .85); bk = lambda t: (XD + .9 + 5.0 * bo_(t), 0, DZ + 1.25 + 1.6 * bo_(t)); [bake_loc(o, bk) for o in (BKT, c_, d_)]; bake_rot(BKT, lambda t: (0, -1.95 * ease((t + .55) / .9) + 1.6 * bo_(t), 0)); n = 1500; S0, S1, DL, SS = [], [], [], []
for i in range(n): S0.append((XD - .35 + R_.gauss(0, .22), R_.gauss(0, .20), DZ + .75)); x, y = R_.gauss(0, 1.15), R_.gauss(0, .8); S1.append((XD - .35 + x, y, .05 + 1.05 * math.exp(-(x * x + y * y * 1.8) / 1.5) * R_.random())); DL.append(1.75 * i / n); SS.append(R_.uniform(.05, .125))
fallers("Falling stones", S0, S1, DL, 3.4, STONE[0], SS, .05, wins=WD, wob=.25); n = 420; k = [int(R_.random() * 1500) for _ in range(n)]; fallers("Falling lumps", [S0[i] for i in k], [S1[i] for i in k], [1.8 * i / n for i in range(n)], 3.0, LUMP, [R_.uniform(.14, .34) for _ in k], .0, True, WD, .18)
cloud("Cement cloud", (XD - .35, .3, 3.3), lambda t: (1.0 + 2.6 * ease(t / 4.5), .8 + 1.2 * ease(t / 4.5), 3.4), lambda t: 1.25 * ease((t - .5) / 1.6), (.74, .72, .66), WD); burst("Entry splash", (XD - .35, -.1, DZ + .05), .28, 160, .035, 2.2, 5.5, .9, (0, -.2, 1.4), box_=(.3, .2, .02)); ring("Loose ring", (XD - .35, -1.7, .6), T_LOOSE, 1.6, RED)

# =====================================================================================================
# SET E (x = 600, 1 unit = 10 cm): the pipe with a basketball in it
# =====================================================================================================
ER = 1.27; o = half_tube("Pipe E", ER, ER + .12, -60, 12, M_STL, 40); o.location.x = XE; windows(o, WE); fe = [half_tube("Joint E", ER + .12, ER + .34, z, z + .28, M_DKM, 40) for z in range(-56, 12, 8)]; [setattr(q.location, "x", XE) or windows(q, WE) for q in fe]
M_RKE = pbr("excavated_soil_wall", .16, .1, "Dam rock", 1.3); grade(M_RKE, .55, 1.0, (.80, .84, .86))
rk = lambda s: grid_hf("Rock E", -60, 12, 0, 6, .5, lambda x, y: .75 * MN.noise(Vector((x * .30, y * .5, 5 + s))) + .25 * MN.noise(Vector((x * 1.1, y * 1.1, s))), M_RKE)
for s in (-1, 1):
    o = rk(s); o.data.transform(Matrix(((0, 0, -s, s * 4.0), (0, 1, 0, -1.0), (1, 0, 0, 0), (0, 0, 0, 1)))); o.location.x = XE; windows(o, WE)
o = box("Rock back", XE - 7, XE + 7, 5, 5.4, -62, 14, M_RKE); windows(o, WE); windows(no_diffuse(plane("Tint E", [(XE - 9, -1.7, -62), (XE + 9, -1.7, -62), (XE + 9, -1.7, 14), (XE - 9, -1.7, 14)], tint("Water E", (.006, .09, .12), .12, 0))), WE)
M_BAL, bb = mat("Basketball", (.80, .22, .03), .5); g = G(M_BAL.node_tree); tc = g.N.new("ShaderNodeTexCoord"); s = g.N.new("ShaderNodeSeparateXYZ"); g.L(tc.outputs["Generated"], s.inputs[0]); ax = [g.sub(g.mul(q, 2.0), 1.0) for q in s.outputs[:3]]; ln = lambda v: g.smooth(g.m("ABSOLUTE", v), .016, .030, 1.0, 0.0); cv = lambda sg: ln(g.sub(ax[0], g.mul(sg, g.add(.50, g.mul(ax[2], ax[2], .35))))); LN = g.m("MAXIMUM", g.m("MAXIMUM", ln(ax[0]), ln(ax[2])), g.m("MAXIMUM", cv(1.0), cv(-1.0))); g.L(g.mixc(LN, (.80, .22, .03), (.012, .010, .010)), bb.inputs["Base Color"])
vo_ = g.N.new("ShaderNodeTexVoronoi"); vo_.inputs["Scale"].default_value = 34; g.L(tc.outputs["Generated"], vo_.inputs["Vector"]); bp = g.N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = .25; g.L(vo_.outputs["Distance"], bp.inputs["Height"]); g.L(bp.outputs["Normal"], bb.inputs["Normal"])
BAL = sphere("Ball", 1.21, M_BAL, (XE, 0, 0), 5); BAL.shape_key_add(name="Basis"); k = BAL.shape_key_add(name="Crush")
for v, q in zip(BAL.data.vertices, k.data): d = v.co.normalized(); f_ = .62 - .42 * abs(MN.noise(d * 1.7 + Vector((3, 1, 7)))) - .20 * abs(MN.noise(d * 4.1)); q.co = Vector((d.x * f_ * 1.25, d.y * f_, d.z * f_ * .62)) * 1.21
k.keyframe_insert("value", frame=1); _fill(_fcs(BAL.data.shape_keys).find('key_blocks["Crush"].value'), [CRSH(t) for t in TS]); windows(BAL, WE); shk = lambda t: .035 * math.sin(t * 60) * seg_on(t, T_DEEP, T_CRUSH + .05, .5); bake_loc(BAL, lambda t: (XE + shk(t), .05, BZ(t) - 1.6 * CRSH(t))); bake_rot(BAL, lambda t: (.35, -.25 + .12 * t if t < T_CRUSH else -.25 + .12 * T_CRUSH + .8 * CRSH(t), .30))
ce = half_core("Concrete E", ER - .02, 60.0, concrete("Concrete above the ball", 1.5, lambda t: -BZ(t), None, True), 40); windows(ce, WE); bake_loc(ce, lambda t: (XE, 0, BZ(t) + .55 + 1.2 * CRSH(t))); glow_by(ce.data.materials[0], lambda t: .10, (1.0, .56, .16), 1.0)
we = plane("Pipe water E", [(-ER, .02, -40), (ER, .02, -40), (ER, .02, 0), (-ER, .02, 0)], tint("Water under the ball", (.012, .17, .22), .45, 0)); windows(no_diffuse(we), WE); bake_loc(we, lambda t: (XE, 0, BZ(t) - .2))
zc = BZ(T_CRUSH); A_ = [[(XE + R_.uniform(-1, 1), R_.uniform(-.1, .6), zc + 1.6) for _ in range(260)], [(XE + R_.uniform(-1.1, 1.1), R_.uniform(-.1, .7), zc - 14) for _ in range(260)]]; fallers("E stones", *A_, [R_.uniform(0, 1.0) for _ in range(260)], 9, STONE[0], [R_.uniform(.07, .20) for _ in range(260)], T_CRUSH + .1, wins=[(T_CRUSH + .05, S_[23])]); cloud("E cloud", (XE, .2, zc - 1.0), lambda t: (1.2, .9, .8 + 2.8 * ease((t - T_CRUSH) / 1.0)), lambda t: 1.6 * ease((t - T_CRUSH) / .4), (.74, .72, .66), [(T_CRUSH, S_[23])])
ring("Crush ring", (XE, -1.8, zc), T_CRUSH, 2.1, RED)
for i in range(3): arrow("Push water", lambda t, i=i: (XE + (i - 1) * .75, -.25, BZ(t) - 3.9), (0, 0, 1), 1.6, (.25, .80, 1.0), [(T_DEEP - .4, T_CRUSH + .1)], T_DEEP - .35 + .08 * i, .25, 1.5)
for i in range(3): arrow("Push down", lambda t, i=i: (XE + (i - 1) * .75, -.25, BZ(t) + 4.0), (0, 0, -1), 1.5, (1.0, .60, .14), [(T_FIRST, T_DEEP - .4)], T_FIRST + .08 * i, .25, 1.5)
o = motes("E silt", [(XE + R_.uniform(-3.4, 3.4), R_.uniform(-.8, 2), R_.uniform(-46, 6)) for _ in range(500)], [(0, 0, 2.5)] * 500, BUB, .25, .2, .05); windows(o, WE)

# =====================================================================================================
# SET G (x = 800): cement grains growing crystals in water
# =====================================================================================================
M_GRN, _b = mat("Cement grain", (.36, .34, .31), .75); noise_bump(M_GRN, 5.0, .7, ((.20, .19, .17), (.50, .47, .42))); M_CRY, _b = mat("Crystal", (.90, .82, .66), .12); coat(M_CRY); glow_by(M_CRY, lambda t: .35 + .9 * seg_on(t, T_REACT - .2, S_[19], .5), (1.0, .58, .16), 1.0); bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=.055, radius2=.004, depth=1.0, matrix=Matrix.Translation((0, 0, .5))); NDL = src(mesh_obj("Crystal needle", bm, M_CRY)); GP = []
for tr in range(4000):
    r = R_.uniform(.42, 1.05); p = Vector((R_.uniform(-3.6, 3.6), R_.uniform(-.8, 3.4), R_.uniform(-6, 6)))
    if all((p - q).length > r + s_ + .28 for q, s_ in GP): GP.append((p, r))
    if len(GP) > 38: break
P, RT, SC, OR = [], [], [], []
for i, (p, r) in enumerate(GP):
    o = sphere("Grain", r, M_GRN, (XG + p.x, p.y, p.z), 3, .35, i); windows(o, WG)
    for _ in range(95): d = Vector((R_.gauss(0, 1), R_.gauss(0, 1), R_.gauss(0, 1))).normalized(); P.append((XG + p.x + d.x * r * .92, p.y + d.y * r * .92, p.z + d.z * r * .92)); e = d.to_track_quat("Z", "Y").to_euler(); RT.append(tuple(e)); L_ = R_.uniform(.25, .62); SC.append((.75, .75, L_)); OR.append(R_.random())
o = instances("Crystals", P, NDL, RT, SC, lambda t: ease((t - T_HARD + .2) / (S_[19] - T_HARD - .3)), OR); windows(o, WG); o = motes("G specks", [(XG + R_.uniform(-4, 4), R_.uniform(-2, 3), R_.uniform(-7, 7)) for _ in range(160)], [(.6, 0, .5)] * 160, BUB, .3, .1, .05); windows(o, WG); windows(box("G back", XG - 30, XG + 30, 9, 9.3, -30, 30, mat("G murk", (.010, .060, .075), .9)[0]), WG)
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
def spot(name, loc, tg, en, rgb, deg, wins, fn=None):
    d_ = bpy.data.lights.new(name, "SPOT"); d_.color = rgb; d_.spot_size = math.radians(deg); d_.spot_blend = .5; d_.shadow_soft_size = .12; o = bpy.data.objects.new(name, d_); scene.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector(tg) - o.location).to_track_quat("-Z", "Y").to_euler(); lit(d_, wins, en, fn); return o
def lit(d_, wins, en, fn=None): bake_scalar(d_, "energy", [en * (fn(t) if fn else 1.0) if inwin(t, wins) else 0.0 for t in TS])
warm, cool, aqua = (1.0, .80, .56), (.46, .70, 1.0), (.42, .90, 1.0); dn = lambda t: .30 + 1.0 * sun(t)
for nm, loc, sz, en, rgb, tg, W_, fn in (("B key", (XB - 12, -17, 17), 6, 5200, (.95, .92, .84), (XB, 2, 5), WB, dn), ("B fill", (XB + 13, -15, 5), 8, 1500, aqua, (XB, 2, 5), WB, None), ("B low", (XB - 1, -9, 1.5), 3, 420, warm, (XB, 0, 2), WB, None), ("B rim", (XB + 6, 11.5, 22), 6, 3000, (.35, .75, .95), (XB, 2, 12), WB, dn),
    ("A key", (-34, -38, 46), 12, 42000, (1.0, .78, .52), (0, 0, 20), WA, None), ("A fill", (26, -36, 10), 14, 7000, aqua, (0, 0, 8), WA, None), ("A rim", (20, 40, 46), 12, 26000, (.35, .70, .95), (0, 0, 26), WA, None), ("D key", (XD - 8, -13, 13), 5, 4200, (.95, .92, .82), (XD, 0, 4), WD, None), ("D fill", (XD + 9, -12, 2), 7, 1100, aqua, (XD, 0, 3), WD, None), ("D rim", (XD + 4, 10, 6.6), 4, 1500, aqua, (XD, 0, 3), WD, None),
    ("G key", (XG - 7, -9, 8), 4, 2300, warm, (XG, 1, 0), WG, None), ("G rim", (XG + 7, 6, 5), 5, 2600, aqua, (XG, 1, 0), WG, None), ("G fill", (XG + 6, -9, -6), 6, 500, aqua, (XG, 1, 0), WG, None)):
    _, d_ = area(nm, loc, sz, 0, rgb, tg); lit(d_, W_, en, fn)
for nm, dx, dy, dz, sz, en, rgb in (("E key", -4, -10, 6, 4, 1500, (1.0, .90, .74)), ("E fill", 5, -9, -4, 5, 520, aqua), ("E rim", 3.2, 3.5, 7, 2, 500, aqua)): o, d_ = area(nm, (XE + dx, dy, dz), sz, 0, rgb, (XE, 0, 0)); lit(d_, WE, en, lambda t: 1.0 - .45 * ease((t - T_FIRST) / 3)); bake_loc(o, lambda t, dx=dx, dy=dy, dz=dz: (XE + dx, dy, BZ(t) + dz))
for i, (x, tx) in enumerate(((-3.4, -1.6), (-.4, .6), (3.0, 3.6))): spot(f"Ray B{i}", (XB + x, 3.0, 12.8), (XB + tx, 2.2, 0), 1500, aqua, 17, WB, lambda t, i=i: dn(t) * (.8 + .2 * math.sin(t * 1.7 + i * 2)) * (1 if t < S_[19] else .25))
for i, (x, tx) in enumerate(((-3.2, -1.8), (.4, -.2), (3.2, 2.2))): spot(f"Ray D{i}", (XD + x, 2.6, 7.3), (XD + tx, 1.6, 0), 700, aqua, 22, WD, lambda t, i=i: .8 + .2 * math.sin(t * 1.7 + i * 2))
for i in (-1, 1): spot(f"Ray A{i}", (i * 8, 5, 12.8), (i * 6.5, 2, 0), 5200, aqua, 26, WA)
for sx in (-1, 1): o, d_ = plight("Dry lamp", (XB + sx * 3.9, 5.6, 8.6), 0, warm, .2); lit(d_, [(S_[19], S_[20])], 900, lambda t: ease((t - T_PUMP - .3) / .8))
for o_ in scene.objects:
    if o_.type == "LIGHT": o_.visible_camera = False; o_.visible_glossy = not o_.name.endswith(("fill", "low", "rim")); o_.visible_volume_scatter = o_.name.startswith(("Ray", "D key", "B low", "E key", "D rim"))
wd = bpy.data.worlds.new("World"); scene.world = wd; wd.use_nodes = True; g = G(wd.node_tree); bgn = next(n for n in g.N if n.type == "BACKGROUND"); tc = g.N.new("ShaderNodeTexCoord"); x_ = g.N.new("ShaderNodeSeparateXYZ"); g.L(tc.outputs["Generated"], x_.inputs[0]); up = g.m("MULTIPLY", x_.outputs[2], 1.0, True)
day = g.ramp(up, [(0.0, (.62, .40, .24)), (.10, (.26, .27, .28)), (.35, (.045, .11, .16)), (1.0, (.012, .04, .07))]); nig = g.ramp(up, [(0.0, (.030, .050, .075)), (.3, (.008, .016, .030)), (1.0, (.002, .005, .012))]); g.L(g.mixc(g.val(lambda t: sun(t) if not inwin(t, WA) else .8), nig, day), bgn.inputs["Color"]); bgn.inputs["Strength"].default_value = .8
if "--no-volume" not in ARGS:
    def haze(name, dims, dens, wins):
        V_ = box(name, *dims, None); mv = bpy.data.materials.new(name); mv.use_nodes = True; mv.node_tree.nodes.clear(); g = G(mv.node_tree); vs_ = g.N.new("ShaderNodeVolumeScatter"); vs_.inputs["Density"].default_value = dens; vs_.inputs["Anisotropy"].default_value = .3; vs_.inputs["Color"].default_value = (.60, .92, 1.0, 1); o_ = g.N.new("ShaderNodeOutputMaterial"); g.L(vs_.outputs[0], o_.inputs["Volume"]); V_.data.materials.append(mv); V_.visible_shadow = False; windows(V_, wins)
    haze("Water B", (XB - HW + .2, XB + HW - .2, .05, YB - .2, .0, WZ - .1), .035, [(S_[3], S_[4]), (S_[6], S_[17])]); haze("Water D", (XD - 9, XD + 9, -3, 9, .0, DZ - .05), .030, WD); haze("Water A", (-16, 16, -4, 12, .0, WZ - .1), .012, WA)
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
_m = lambda t: HU(uf(t)) - 1.25
SHOTS = [
    (0.0, (XD + 1.8, -14.6, 9.6), (XD + .1, 0, 6.3), 36, "cut"), (S_[1] - .02, (XD + .7, -13.2, 7.2), (XD - .2, 0, 4.6), 36),
    (S_[1], (XD - 2.6, -9.6, 2.6), (XD - .35, 0, 2.7), 34, "cut"), (S_[2] - .02, (XD - 1.7, -7.8, 1.7), (XD - .35, 0, 1.9), 34),
    (S_[2], (-15, -52, 25), (0, 0, 27), 36, "cut"), (T_POURED - .5, (-11, -50, 20), (0, 0, 23.5), 36), (S_[3] - .02, (-7, -48, 13), (0, 0, 18.5), 36),
    (S_[3], (XB - 2.4, -20.5, 9.0), (XB, 1.0, 8.4), 34, "cut"), (S_[4] - .02, (XB - 1.2, -13.5, 5.2), (XB, .8, 4.8), 34),
    (S_[4], (XE - 2.6, -11.5, BZ(S_[4]) + 1.6), (XE, 0, BZ(S_[4]) + 1.3), 36, "cut"), (S_[6] - .02, (XE - 1.0, -9.8, BZ(S_[6] - .02) + 1.2), (XE, 0, BZ(S_[6] - .02) + 1.3), 36),
    (S_[6], (XB - 9.0, -24, 17.5), (XB, 2.5, 9.0), 34, "cut"), (S_[7] - .02, (XB - 5.0, -23, 14.0), (XB, 2.0, 8.8), 34),
    (S_[7], (XB + 3.0, -19, 11.0), (XB, .8, 8.6), 34, "cut"), (T_PLATE - .5, (XB + 1.8, -13, 5.0), (XB, .4, 4.6), 34), (S_[8] - .02, (XB + 1.0, -6.4, 1.6), (XB, 0, 1.5), 34),
    (S_[8], (XB - 2.6, -20.5, 9.6), (XB, .8, 9.2), 34, "cut"), (S_[9] - .02, (XB - 1.0, -17, 7.0), (XB, .8, 7.4), 34),
    (S_[9], (XB - 1.3, -6.6, 1.9), (XB, 0, 1.75), 34, "cut"), (S_[10] - .02, (XB - .4, -8.8, 2.7), (XB, 0, 2.3), 34),
    (S_[10], (XB + 1.6, -11.0, 4.6), (XB, 0, 3.2), 34, "cut"), (S_[12] - .02, (XB + .7, -6.4, 2.5), (XB, 0, 2.2), 34),
    (S_[12], (XB - 1.0, -5.6, 2.2), (XB, 0, 2.05), 34, "cut"), (S_[13] - .02, (XB + .3, -6.4, 2.6), (XB, 0, 2.45), 34),
    (S_[13], (XB - 3.4, -14.5, 6.6), (XB, .6, 5.0), 34, "cut"), (S_[14] - .02, (XB - 1.6, -16.5, 7.4), (XB, .6, 6.2), 34),
    (S_[14], (XB + 1.5, -8.4, 5.2), (XB, 0, 4.4), 34, "cut"), (S_[15] - .02, (XB + .8, -7.6, 5.0), (XB, 0, 4.9), 34), (S_[16] - .02, (XB - .6, -6.9, 4.6), (XB, 0, 4.6), 34),
    (S_[16], (XB - 6.5, -25, 13.0), (XB, 1.5, 9.6), 34, "cut"), (T_TEN - .77, (XB - 3.0, -23, 11.5), (XB, 1.5, 9.6), 34),
    (T_TEN - .75, (XB + 1.1, -7.4, 8.9), (XB, 0, 9.0), 34, "cut"), (S_[17] - .02, (XB + .5, -5.2, 8.6), (XB, 0, 8.9), 34),
    (S_[17], (XG - 1.4, -9.5, 1.4), (XG, 1.0, .5), 34, "cut"), (S_[19] - .02, (XG + 1.0, -6.6, .2), (XG, 1.0, .3), 34),
    (S_[19], (XB + 6.0, -24, 16.5), (XB, 2.4, 9.4), 34, "cut"), (S_[20] - .02, (XB + 2.4, -22, 13.0), (XB, 2.4, 9.6), 34),
    (S_[20], (XE + 2.4, -11.0, BZ(S_[20]) + 1.6), (XE, 0, BZ(S_[20]) + 1.3), 36, "cut"), (T_FIRST, (XE + 1.6, -11.4, BZ(T_FIRST) + 1.6), (XE, 0, BZ(T_FIRST) + 1.3), 36), "BALL",
    (S_[23], (7, -47, 12), (0, 0, 19), 36, "cut"), (DUR, (12, -53, 24), (0, 0, 25), 36),
]
i_ = SHOTS.index("BALL"); SHOTS[i_:i_ + 1] = [(t, (XE + 1.6 - 1.4 * (t - T_FIRST) / (S_[23] - T_FIRST), -11.4 + 1.6 * (t - T_FIRST) / (S_[23] - T_FIRST), BZ(t) + 1.4), (XE, 0, BZ(t) + 1.2), 36) for t in [T_FIRST + (S_[23] - .02 - T_FIRST) * q / 40 for q in range(1, 41)]]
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
AP_ = {"mouth": (XB, 0, 2)}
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
