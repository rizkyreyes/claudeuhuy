# Drill clutch (3d-152). 1 unit = 1 cm. Drill stands on its nose: axis = z, bit tip at local 0, handle to +x; the board is cut open at y = 0.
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
random.seed(152)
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

assert len(S_) == 31, len(S_)
C2 = 1.95; T_CLK, T_NUM, T_SETT, T_WRECK = K("clicking", 0), K("numbers", 2), K("setting", 5), K("wrecks", 6); T_BALLS, T_SPR, T_BOT, T_RIDE = K("balls", 13), K("spring", 13), K("bottom", 14), K("ride", 16)
T_CK = [K("click", 17, k) for k in range(3)]; T_LOW, T_HIGH, T_BIT, T_CHEW = K("low", 21), K("high", 22), K("bit", 25), K("chew", 28)
TN = K("nothings", 0) - .10; TU = K("only", 23) - .10; C10 = S_[11] + 1.9; C14 = S_[15] + 1.45; C17 = K("screw", 18) - .25; TO = S_[9] + .12
CUTS_ = mkcuts([C2, TN, S_[1], S_[2], S_[4], S_[5], S_[6], S_[7], TU, S_[8], S_[10], S_[11], C10, S_[12], S_[14], S_[15], C14, S_[17], S_[18], C17, S_[19], S_[20], S_[21], S_[22], S_[23], S_[24], S_[26], S_[27], S_[28], S_[29], S_[30]])
WOPN = [(TO + .7, S_[23]), (S_[26], S_[27])]; WFRT = [(0, TO + .7), (S_[23], S_[26]), (S_[27], DUR)]; WTOP = [(S_[10], S_[11])]; WNT = [(0, S_[10]), (S_[11], DUR)]
WHOLE = [(S_[27], S_[28])]; WSCR = [(0, S_[27]), (S_[29], DUR)]; WBAD = [(S_[28], S_[29])]; WIC = [(S_[24], S_[29])]
MARKS = {"stop": T_CLK - .12, "bottom": T_BOT - .05, "open": TO, "icon": S_[24] + .55, "chew": T_CHEW - .35, "low": S_[29] + .9}
def zs(t):
    """height of the screw head over the wood"""
    if t < MARKS["stop"]: return 1.7 * (1 - clamp01(t / MARKS["stop"]))
    if S_[8] <= t < S_[14]: return 2.4 - 2.0 * clamp01((t - S_[10]) / (S_[14] - S_[10]))
    if S_[14] <= t < S_[15]: return .4 * (1 - clamp01((t - S_[14]) / (MARKS["bottom"] - S_[14])))
    if TU <= t < S_[24]: return .62 * (1 - ease((t - S_[24] + .95) / .75))
    if S_[27] <= t < S_[28]: return 1.6 - 4.4 * clamp01((t - S_[27]) / 1.04)
    if S_[28] <= t < S_[29]: return -1.05 * ease((t - S_[28]) / 1.0)
    if t >= S_[29]: return 2.6 if t < S_[30] else 2.6 - .9 * clamp01((t - S_[30]) / (DUR - S_[30])) ** 1.2
    return 0.0
SPD = lambda t: (9.0 if t < MARKS["stop"] else 0.0 if t < S_[8] else 0.0 if t < S_[10] else 2.0 if t < S_[11] else 5.0 if t < S_[12] else 3.0 if t < S_[14] else 7.0 if t < MARKS["bottom"] else 0.0 if t < TU else 5.0 if t < S_[24] - .15 else 0.0 if t < S_[26] else 6.0 if t < S_[27] else 16.0 if t < S_[28] else 9.0 if t < S_[29] else 0.0 if t < S_[30] else 6.0)
ST_ = math.pi / 4
def rgs(t):
    """how far the ring has slipped, in bumps"""
    if MARKS["stop"] <= t < S_[2]: return 9.0 * (t - MARKS["stop"])
    if S_[15] <= t < S_[16]: return .16 * ease((t - S_[15]) / 1.2) + .02 * math.sin(t * 50) * ease((t - S_[15]) / 1.0)
    if S_[16] <= t < S_[17]: return .16 + .84 * ease((t - T_RIDE + .25) / 1.15)
    if S_[17] <= t < S_[18]: return sum(ease((t - q + .10) / .20) for q in T_CK)
    if S_[18] <= t < S_[19]: return 3.2 * (t - S_[18])
    if S_[21] <= t < S_[22]: return 0 if t < T_LOW + .75 else 3.6 * (t - T_LOW - .75)
    if S_[22] <= t < S_[23]: a = t - T_HIGH; return 0 if a < .7 else (.20 * ease((a - .7) / .6) + .03 * math.sin(t * 55)) if a < 2.0 else .20 + .80 * ease((a - 2.0) / .22)
    return 0.0
pf = lambda a: max(0.0, math.cos(8 * a)) ** 1.4
LIFT = .32; lift = lambda t: LIFT * pf(math.radians(22.5) - rgs(t) * ST_)
def idx(t):
    """number at the pointer; 16 = the drill symbol"""
    if t < S_[2]: return 5.0
    if t < S_[4]: p = (t - S_[2]) / (S_[4] - S_[2]); s_ = lerp(5, 13, p); f_ = s_ - math.floor(s_); return math.floor(s_) + ease((f_ - .55) / .45)
    if t < S_[5]: return 13.0
    if t < S_[8]:
        s_ = pw([(S_[5], 13), (S_[5] + 1.7, 16), (S_[6] - .1, 15), (S_[6] + 1.2, 9), (S_[7] + .3, 3), (S_[8] - .2, 5)])(t); f_ = s_ - math.floor(s_); return min(16.0, math.floor(s_) + ease((f_ - .5) / .5))
    if t < S_[19]: return 5.0
    if t < S_[21]: return lerp(5, 2, ease((t - S_[19] - .5) / .9))
    if t < S_[22]: return 2.0
    if t < S_[23]: return lerp(2, 14, ease((t - S_[22] - .02) / .75))
    if t < S_[24]: return lerp(9, 2, ease((t - S_[23]) / .6)) + 3 * ease((t - TU - .55) / .45)
    if t < S_[29]: return lerp(11, 16, ease((t - S_[24] - .05) / .6))
    return lerp(16, 5, ease((t - S_[29] - .15) / .85))
MARKS["ticks"] = [round(a_, 3) for a_, b_ in zip(TS[:-1], TS[1:]) if S_[2] <= a_ < S_[8] and int(idx(a_) + .25) != int(idx(b_) + .25)]
znut = lambda t: 12.38 if idx(t) > 15.6 else lerp(10.55, 11.75, (idx(t) - 1) / 14)
heat = lambda t: 0.0 if t < MARKS["bottom"] else ease((t - S_[15]) / .5) * (1 - ease((t - S_[18] - .4) / .6)) if t < S_[19] else seg_on(t, T_LOW + .5, S_[22], .3) if t < S_[22] else seg_on(t, T_HIGH + .5, S_[23], .5) if t < S_[23] else 1.0 if S_[26] <= t < S_[27] else 0.0
buzz = lambda t: 1.0 if MARKS["stop"] <= t < S_[2] or S_[17] <= t < S_[19] else 0.0
# ---------- materials ----------
def oily(name, rgb, ro=.22, met=1.0):
    m_, b = mat(name, rgb, ro, met); g = G(m_.node_tree); tc = g.N.new("ShaderNodeTexCoord"); n = g.noise(tc.outputs["Object"], 1.8, 6.0, .65); g.L(g.add(g.mul(n, .36), ro - .12), b.inputs["Roughness"]); return m_
M_BODY = plastic("Body", (.022, .025, .030), .44, 0, .22); M_YEL = plastic("Yellow", (.86, .42, .012), .36, 0, .14); M_CUT = plastic("Cut plastic", (.95, .55, .05), .55, 0, .05); M_RUB = plastic("Rubber", (.012, .013, .015), .62, 0, .3); M_STL = oily("Steel", (.60, .62, .66), .20); M_DRK = oily("Dark steel", (.15, .16, .18), .30); M_RING = oily("Ring gear", (.42, .47, .54), .20); M_BRS = oily("Brass", (.82, .52, .18), .22); M_BALL, _b = mat("Ball", (.86, .88, .92), .06, 1.0); M_SPR = oily("Spring", (.78, .36, .10), .20); M_COP = oily("Copper", (.72, .30, .12), .28); M_NUT = oily("Nut", (.34, .36, .40), .3)
M_SCR = oily("Screw", (.74, .60, .34), .18); M_BAD = oily("Worn screw", (.58, .50, .36), .34)
M_WD = pbr("fine_grained_wood", .055, 0, "Board", 2.3); M_WDC = pbr("fine_grained_wood", .09, 0, "Board cut", 2.9); M_BENCH, _b = mat("Bench", (.020, .018, .017), .14); coat(M_BENCH, 1.0, .05); M_WALL = pbr("brushed_concrete", .02, 0, "Wall", .35); M_CHP, _b = mat("Chip", (.82, .56, .28), .85)
M_NUM, _b = emat("Number", (.92, .92, .88), .75); M_PTR, _b = emat("Pointer", (1.0, .55, .05), 2.6); M_ICO = emat("Symbol", (1.0, .5, .06), 1.0)[0]; glow_by(M_ICO, lambda t: .05 if t < S_[24] else (.05 + 1.5 * ease((t - MARKS["icon"]) / .15)) if t < S_[29] else .05 + 1.4 * (1 - ease((t - S_[29] - .2) / .4)), (1.0, .42, .04), 4.0)
M_GO, _b = emat("Twist bead", (1.0, .62, .10), 4.0); M_RD, _b = emat("Push bead", (1.0, .06, .02), 2.4); M_LMP, _b = emat("Lamp", (1.0, .66, .34), 14.0); M_BLU, _b = emat("Blue lamp", (.25, .55, 1.0), 7.0); M_SPK, _b = emat("Spark", (1.0, .55, .14), 6.0)
glow_by(M_RING, heat, (1.0, .10, .02), .30); glow_by(M_SPR, lambda t: .5 * seg_on(t, T_SPR - .1, S_[14], .3) + .5 * seg_on(t, S_[20], S_[21], .2) + .10, (1.0, .42, .05), 1.0); glow_by(M_BALL, lambda t: .35 * seg_on(t, T_BALLS - .1, T_SPR, .3) + (.8 * math.exp(-min(abs(t - q) for q in T_CK) / .12) if S_[17] <= t < S_[18] else 0), (.75, .88, 1.0), 1.0)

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
def pathflow(name, path, n, phase, inst, size=1.0, jit=0.0, amount=None, wins=None, spin=0.0, seed=0, u0=0.0, u1=1.0):
    """n instances running along a path; phase(t) in path lengths; jit = sideways spread (number or fn(u))"""
    cv = curve_obj(name + " path", path, 0.0, None); hidden(cv); R_ = random.Random(seed or name); jf = jit if callable(jit) else (lambda u: jit)
    o = pts_obj(name, [(0, 0, 0)] * n, ph=("FLOAT", [(i + R_.random() * .8) / n for i in range(n)]), jt=("FLOAT_VECTOR", [(R_.gauss(0, .5), R_.gauss(0, .5), R_.gauss(0, .5)) for _ in range(n)]), sz=("FLOAT", [R_.uniform(.55, 1.25) for _ in range(n)]), rt=("FLOAT_VECTOR", [(R_.uniform(0, 6), R_.uniform(0, 6), R_.uniform(0, 6)) for _ in range(n)]))
    ng, g, gi, go = gn_new(name); fr = g.m("FRACT", g.add(attr(g, "ph", "FLOAT"), g.val(phase))); u = g.add(g.mul(fr, u1 - u0), u0)
    oi = g.N.new("GeometryNodeObjectInfo"); oi.inputs["Object"].default_value = cv; sc = g.N.new("GeometryNodeSampleCurve"); sc.mode = "FACTOR"; g.L(oi.outputs["Geometry"], sc.inputs[0]); g.L(u, gsock(sc.inputs, "Factor"))
    j0, j1 = jf(0.0), jf(1.0); jm = jf(.5); js = g.add(g.mul(g.smooth(u, 0.0, .5, j0, jm), g.m("LESS_THAN", u, .5)), g.mul(g.smooth(u, .5, 1.0, jm, j1), g.m("GREATER_THAN", u, .4999))); vm = g.N.new("ShaderNodeVectorMath"); vm.operation = "SCALE"; g.L(attr(g, "jt", "FLOAT_VECTOR"), vm.inputs[0]); g.L(js, vm.inputs["Scale"])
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
# drill: everything hangs on E_X, which rides on the screw
# =====================================================================================================
E_X = empty("Drill rig"); bake_loc(E_X, lambda t: (.02 * buzz(t) * math.sin(t * 113), .02 * buzz(t) * math.sin(t * 131), zs(t) - .38)); bake_rot(E_X, lambda t: (0, 0, .012 * buzz(t) * math.sin(t * 9 * 2 * math.pi)))
def on(o, par=E_X, wins=None): adopt(par, o); windows(o, wins or [(0, DUR)]); return o
CF = hidden(box("Cut front", -30, 30, -30, 0, -10, 60, M_CUT)); CB = hidden(box("Cut back", -30, 30, 0, 30, -10, 60, M_CUT)); adopt(E_X, CF, CB); E_FH = empty("Front half rig"); adopt(E_X, E_FH); bake_loc(E_FH, lambda t: (0, -16 * ease((t - TO) / .75) ** 1.5 if TO <= t < S_[23] else 0, 0))
def shell(name, prof, m_, rib=None, wt=None):
    """closed lathe profile as two halves: the front one lifts off"""
    a = lathe(name + " back", prof, m_, 144, True, rib, True, M_CUT); half(a, CF); on(a, E_X, wt); b = lathe(name + " front", prof, m_, 144, True, rib, True, M_CUT); half(b, CB); on(b, E_FH, WFRT); return a, b
# spinning set: bit, chuck, shaft, carrier
turnc = integ(SPD); E_C = empty("Chuck rig"); adopt(E_X, E_C); bake_rot(E_C, lambda t: (0, 0, -turnc(t)))
o = cyl("Hex bit", .32, 3.6, (0, 0, 2.5), M_STL, 6); on(o, E_C, [(0, S_[27]), (S_[28], DUR)]); bt = lathe("Bit tip", [(0, 0), (.10, .02), (.30, .62), (.32, .9), (0, .9)], M_STL, 32, rib=lambda a, r_, z: -.42 * r_ * (abs(math.sin(2 * a)) ** .7) if z < .7 else 0, smooth=False); on(bt, E_C, [(0, S_[27]), (S_[28], DUR)])
FL = lambda a, r_, z: -.20 * max(0, math.cos(2 * (a + z * 1.9))) ** .8 if z > -2.9 else -.05; tb = lathe("Twist bit", [(0, -3.6), (.42, -3.15)] + [(.42, -3.15 + .10 * k) for k in range(1, 66)] + [(0, 3.4)], M_DRK, 40, rib=FL); on(tb, E_C, WHOLE)
o = lathe("Chuck nose", [(.34, 3.7), (.62, 3.55), (1.0, 3.7), (1.85, 5.2), (1.95, 5.5), (.34, 5.5)], M_DRK, 96, True); on(o, E_C); o = lathe("Chuck sleeve", [(1.0, 5.5), (2.12, 5.5), (2.2, 5.65), (2.2, 7.6), (2.1, 7.8), (1.0, 7.8)], M_BODY, 144, True, rib=lambda a, r_, z: .07 * (1 if math.sin(24 * a) > 0 else -1) if r_ > 2.15 else 0); on(o, E_C); JAW = src(box("Jaw src", -.13, .13, -.13, .13, -.5, .5, M_STL)); on(instances("Jaws", [(.42 * math.cos(a), .42 * math.sin(a), 3.75) for a in (0, 2.094, 4.189)], JAW, [(0, 0, a) for a in (0, 2.094, 4.189)]), E_C)
o = cyl("Output shaft", .56, 6.2, (0, 0, 10.7), M_STL, 48); on(o, E_C); o = boxes("Shaft flats", [(-.62, .62, -.2, .2, 8.2, 13.2)], M_DRK); on(o, E_C)
CAR = lathe("Carrier", [(.5, 13.42), (1.86, 13.42), (1.86, 13.74), (.5, 13.74)], M_BRS, 96, True); on(CAR, E_C); PC = [2 * math.pi * k / 3 + .5 for k in range(3)]
for a in PC: o = cyl("Planet pin", .24, 2.5, (1.3 * math.cos(a), 1.3 * math.sin(a), 14.8), M_STL, 24); on(o, E_C)
# gears: sun .6, planets .7, ring 2.0 (12, 14, 40 teeth)
def spur(n, r, z0, z1, m_, name, hole=0): 
    P = []
    for k in range(n):
        c_ = 2 * math.pi * k / n; h_ = math.pi / n
        P += [((r + d) * math.cos(c_ + q * h_), (r + d) * math.sin(c_ + q * h_)) for q, d in ((-.92, -.085), (-.60, -.085), (-.36, .075), (.36, .075), (.60, -.085))]
    bm = bmesh.new(); lo = [bm.verts.new((x, y, z0)) for x, y in P]; hi = [bm.verts.new((x, y, z1)) for x, y in P]; bm.faces.new(lo[::-1]); bm.faces.new(hi); [bm.faces.new((lo[i], lo[(i + 1) % len(P)], hi[(i + 1) % len(P)], hi[i])) for i in range(len(P))]; bmesh.ops.recalc_face_normals(bm, faces=bm.faces); o = mesh_obj(name, bm, m_); bevel_mod(o, .02, 2); return o
rint = lambda t: rgs(t) * ST_
sunw = integ(lambda t: SPD(t) / .23 + (abs(rgs(t + .5 / FPS) - rgs(t - .5 / FPS)) * FPS * ST_ / .30 if inwin(t, [(S_[15], S_[19]), (S_[21], S_[23])]) else 0)); E_S = empty("Sun rig"); adopt(E_X, E_S); bake_rot(E_S, lambda t: (0, 0, -sunw(t))); on(spur(12, .6, 13.9, 16.2, M_STL, "Sun gear"), E_S); on(cyl("Motor shaft", .30, 5, (0, 0, 17.6), M_STL, 32), E_S)
for a in PC:
    E1 = empty("Planet rig", (1.3 * math.cos(a), 1.3 * math.sin(a), 0)); adopt(E_C, E1); E2 = empty("Planet spin"); adopt(E1, E2); bake_rot(E2, lambda t: (0, 0, (sunw(t) - turnc(t)) * .6 / .7)); on(spur(14, .7, 13.95, 15.55, M_BRS, "Planet gear"), E2)
E_G = empty("Ring rig"); adopt(E_X, E_G); bake_rot(E_G, lambda t: (0, 0, rint(t))); bm = bmesh.new(); N_ = 384; rows = [[], [], [], []]
for j in range(N_):
    a = 2 * math.pi * j / N_; zf = 13.62 - LIFT * pf(a); [rows[i].append(bm.verts.new((r_ * math.cos(a), r_ * math.sin(a), z))) for i, (r_, z) in enumerate(((2.10, 13.62 if False else zf), (2.86, zf), (2.86, 15.8), (2.10, 15.8)))]
for i in range(4):
    for j in range(N_): bm.faces.new((rows[i][j], rows[i][(j + 1) % N_], rows[(i + 1) % 4][(j + 1) % N_], rows[(i + 1) % 4][j]))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces); RG = mesh_obj("Ring gear", bm, M_RING); [setattr(p, "use_smooth", True) for p in RG.data.polygons]; RG.data.set_sharp_from_angle(angle=math.radians(40)); on(RG, E_G); RTT = src(prism_xz("Ring tooth src", [(-.10, 0), (.10, 0), (.05, .20), (-.05, .20)], -.9, .9, M_RING)); on(instances("Ring teeth", [(2.12 * math.cos(a), 2.12 * math.sin(a), 14.8) for a in (2 * math.pi * k / 40 for k in range(40))], RTT, [(math.pi / 2, 0, 2 * math.pi * k / 40 - math.pi / 2) for k in range(40)]), E_G); o = boxes("Ring mark", [(-.12, .12, -2.90, -2.84, 14.2, 15.5)], M_PTR); on(o, E_G)
# balls in a fixed cage, washer, spring, nut
E_BL = empty("Ball rig"); adopt(E_X, E_BL); bake_loc(E_BL, lambda t: (0, 0, 13.62 - .43 - lift(t))); BLS = src(sphere("Ball src", .43, M_BALL, sub=4)); on(instances("Balls", [(2.46 * math.cos(a), 2.46 * math.sin(a), 0) for a in (math.radians(22.5 + 45 * k) for k in range(8))], BLS), E_BL)
cg = lathe("Ball cage", [(1.92, 12.98), (3.06, 12.98), (3.06, 13.12), (1.92, 13.12)], M_DRK, 128, True); carve(cg, [cyl("h", .47, 1, (2.46 * math.cos(a), 2.46 * math.sin(a), 13.05), M_DRK, 32) for a in (math.radians(22.5 + 45 * k) for k in range(8))]); on(cg)
E_WS = empty("Washer rig"); adopt(E_X, E_WS); bake_loc(E_WS, lambda t: (0, 0, 13.62 - .86 - lift(t))); on(lathe("Washer", [(1.95, -.20), (2.92, -.20), (2.92, 0), (1.95, 0)], M_STL, 128, True), E_WS)
E_SP = empty("Spring rig"); adopt(E_X, E_SP); bake_loc(E_SP, lambda t: (0, 0, znut(t))); ztop = lambda t: 13.62 - .86 - .20 - lift(t); bake_scale(E_SP, lambda t: (1, 1, max(.05, ztop(t) - znut(t)))); TR = 4.6; on(curve_obj("Spring", [(2.42 * math.cos(2 * math.pi * TR * k / 260), 2.42 * math.sin(2 * math.pi * TR * k / 260), .06 + .88 * k / 260) for k in range(261)], .165, M_SPR), E_SP)
E_NT = empty("Nut rig"); adopt(E_X, E_NT); bake_loc(E_NT, lambda t: (0, 0, znut(t))); bake_rot(E_NT, lambda t: (0, 0, math.radians(22.5) * idx(t))); o = lathe("Clutch nut", [(.75, -.62), (2.92, -.62), (2.92, 0), (.75, 0)], M_NUT, 128, True, rib=lambda a, r_, z: -.12 if r_ > 2.9 and math.sin(12 * a) > .3 else 0); on(o, E_NT)
o = cyl("Threaded core", .98, 3.4, (0, 0, 11.4), M_DRK, 64); on(o); o = helix("Core thread", 1.0, .06, 10.0, 11, .22, M_DRK); on(o)
o = boxes("Lock stops", [(x - .17, x + .17, -2.98, -2.70, 12.40, 12.56) for x in (-.9, 0, .9)], M_RD); on(o, E_X, [(S_[26], S_[27])])
# number ring: lower band whole, ribbed upper band opens
E_R = empty("Number ring rig"); adopt(E_X, E_R); bake_rot(E_R, lambda t: (0, 0, math.radians(22.5) * idx(t))); o = lathe("Number band", [(2.75, 8.62), (3.18, 8.62), (3.24, 8.70), (3.24, 10.30), (3.18, 10.38), (2.75, 10.38)], M_BODY, 160, True); on(o, E_R)
RBF = lambda a, r_, z: .10 * (1 if math.sin(28 * a) > -.2 else -.4) if r_ > 3.3 else 0; prf = [(3.02, 10.40), (3.26, 10.40), (3.38, 10.55), (3.38, 12.15), (3.28, 12.30), (3.02, 12.30)]; o = lathe("Grip band back", prf, M_YEL, 336, True, RBF, True, M_CUT); half(o, CF); on(o, E_X, WOPN); o = lathe("Grip band", prf, M_YEL, 336, True, RBF); on(o, E_R, WFRT)
def join_(L_):
    bm = bmesh.new(); [bm.from_mesh(q.data) for q in L_]; m_ = L_[0].data.materials[0]; [bpy.data.objects.remove(q) for q in L_]; return mesh_obj("Symbol", bm, m_)
for i in range(16):
    a = -math.pi / 2 - math.radians(22.5) * i
    if i == 0: o = join_([prism_xz("Symbol", q, -.03, .03, M_ICO) for q in [[(-.13, .42), (.13, .42), (.13, .74), (-.13, .74)]] + [[(-.24, z), (.24, z + .17), (.24, z + .29), (-.24, z + .12)] for z in (.08, -.12, -.32)] + [[(-.24, -.52), (.24, -.35), (.24, -.23), (-.24, -.40)], [(-.24, -.58), (.22, -.42), (0, -.78)]]])
    else: cu = bpy.data.curves.new("Num", "FONT"); cu.body = str(i); cu.size = 1.22 if i < 10 else 1.02; cu.extrude = .02; cu.align_x = "CENTER"; cu.align_y = "CENTER"; o = bpy.data.objects.new("Num", cu); CL.objects.link(o); cu.materials.append(M_NUM)
    o.location = (3.255 * math.cos(a), 3.255 * math.sin(a), 9.5); o.rotation_euler = (0 if i == 0 else math.pi / 2, 0, a + math.pi / 2); on(o, E_R)
o = lathe("Nose collar", [(2.3, 7.95), (2.9, 7.95), (3.12, 8.12), (3.12, 8.56), (2.3, 8.56)], M_YEL, 128, True); on(o); o = prism_xz("Pointer", [(-.34, 8.06), (.34, 8.06), (0, 8.60)], -3.24, -3.10, M_PTR); on(o)
# body: gearcase, motor housing, handle, battery
shell("Gearcase", [(3.08, 12.42), (3.42, 12.42), (3.62, 12.7), (3.62, 16.6), (3.08, 16.6)], M_BODY, wt=WNT); shell("Case band", [(3.62, 13.4), (3.72, 13.45), (3.72, 14.0), (3.62, 14.05)], M_YEL, wt=WNT)
shell("Motor housing", [(3.10, 16.6), (3.66, 16.6), (3.82, 17.0), (3.82, 24.2), (3.5, 25.6), (2.6, 26.4), (0.01, 26.5), (0.01, 26.1), (2.4, 26.0), (3.10, 25.2)], M_YEL, wt=WNT); o = cyl("Motor can", 2.7, 6.2, (0, 0, 21.0), M_DRK, 96); on(o, E_X, WNT); o = lathe("Motor windings", [(1.1, 17.5), (2.3, 17.4), (2.5, 17.9), (1.1, 17.9)], M_COP, 96, True, rib=lambda a, r_, z: .08 * math.sin(36 * a) if r_ > 2 else 0); on(o, E_X, WNT); o = lathe("Motor plate", [(.36, 16.35), (3.05, 16.35), (3.05, 16.6), (.36, 16.6)], M_STL, 96, True); on(o, E_X, WNT)
VS = src(box("Vent src", -.10, .10, -.12, .12, -.9, .9, M_RUB)); on(instances("Vents", [(3.80 * math.cos(a), 3.80 * math.sin(a), 22.0) for a in [math.radians(-150 + 12 * k) for k in range(6)]], VS, [(0, 0, math.radians(-60 + 12 * k)) for k in range(6)]), E_FH, WFRT)
hd = loftz("Handle", dense([(3.2, 2.5, 1.7, 3.4), (5, 2.25, 1.65, 3.2), (9, 2.05, 1.7, 3.0), (12.6, 2.3, 1.8, 3.2), (13.6, 3.0, 2.3, 4.0)]) if "dense" in globals() else [(3.2, 2.5, 1.7, 3.4), (5, 2.25, 1.65, 3.2), (7, 2.1, 1.65, 3.1), (9, 2.05, 1.7, 3.0), (12.6, 2.3, 1.8, 3.2), (13.6, 3.0, 2.3, 4.0)], M_RUB, 72); hd.rotation_euler = (0, math.pi / 2, 0); hd.location = (0, 0, 20.6); on(hd, E_X, WNT); o = box("Battery", 13.6, 18.2, -3.4, 3.4, 15.6, 25.2, M_BODY, bevel=.6); on(o, E_X, WNT); o = box("Battery band", 14.4, 15.0, -3.46, 3.46, 15.55, 25.25, M_YEL, bevel=.05); on(o, E_X, WNT); o = box("Trigger", 4.6, 7.6, -.75, .75, 17.2, 18.9, M_YEL, bevel=.4); on(o, E_X, WNT)
# =====================================================================================================
# board, screw, chips, bench
# =====================================================================================================
BD = box("Board", -14, 14, 0, 9, -5.6, 0, M_WD, bevel=.06); BD.data.materials.append(M_WDC); carve(BD, [cyl("pilot", .47, 5.2, (0, 0, -2.6), M_WDC, 40), cyl("sink", .98, .62, (0, 0, -.30), M_WDC, 48, .50)] if False else [cyl("pilot", .47, 5.2, (0, 0, -2.6), M_WDC, 40)]); box("Bench", -90, 90, -60, 40, -6.4, -5.6, M_BENCH)
SL = 4.6; TH_ = [(0, 0), (.95, 0), (.97, -.10), (.42, -.62), (.36, -.8), (.36, -3.7), (.05, -4.55), (0, -4.6)]; E_SC = empty("Screw rig"); bake_loc(E_SC, lambda t: (0, 0, zs(t))); bake_rot(E_SC, lambda t: (0, 0, -turnc(t)))
def screw(m_, wins, bad=False):
    sc = lathe("Screw", TH_, m_, 96); cr = [box("x1", -.60, .60, -.13, .13, -.55, .2, m_), box("x2", -.13, .13, -.60, .60, -.55, .2, m_)] if not bad else [cyl("worn", .30, .75, (0, 0, -.2), m_, 11, .74), box("x1", -.72, .55, -.10, .20, -.30, .2, m_), box("x2", -.18, .10, -.55, .74, -.26, .2, m_)]; carve(sc, cr); adopt(E_SC, sc); windows(sc, wins); hx = helix("Screw thread", .38, .13, -3.95, 7.4, .42, m_); adopt(E_SC, hx); windows(hx, wins)
screw(M_SCR, WSCR); screw(M_BAD, WBAD, True)
E_PL = empty("Plug rig", (0, 0, -5.55)); bake_scale(E_PL, lambda t: (1, 1, max(.02, 5.55 + min(0, (zs(t) - 4.6) if not inwin(t, WHOLE) else zs(t) - 3.9)))); o = box("Plug", -.475, .475, .001, .4, 0, 1, M_WDC); adopt(E_PL, o)
RC = random.Random(5); CHS = src(helix("Chip src", .5, .16, 0, .8, .5, M_CHP)); P = [(RC.gauss(0, 3.4), abs(RC.gauss(0, 2.2)) + .3, .06) for _ in range(420)]; P = [p for p in P if p[0] ** 2 + p[1] ** 2 > 1.4]; instances("Chips", P, CHS, [(RC.uniform(0, 6),) * 3 for _ in P], [(q, q, q) for q in (RC.uniform(.10, .34) for _ in P)]); DST = src(sphere("Dust src", 1.0, M_CHP, sub=1, lump=.5)); P = [(RC.gauss(0, 4.5), RC.uniform(.1, 8), .02) for _ in range(900)]; instances("Sawdust", P, DST, None, [(q, q, q) for q in (RC.uniform(.02, .06) for _ in P)])
for k, t0 in enumerate([.05, .3, .55, .8, S_[11] + 1.95, S_[11] + 2.4, S_[11] + 2.9, S_[14] + .05, S_[14] + .35, S_[27] + .05, S_[27] + .2, S_[27] + .35, S_[27] + .5, S_[27] + .65, S_[27] + .8, S_[28] + .05, S_[28] + .3, S_[30] + .1, S_[30] + .6, S_[30] + 1.1, S_[24] - .85, S_[24] - .55]): burst("Chips %d" % k, (0, -.1, .12), t0, 26 if inwin(t0, WHOLE) else 12, .16 if inwin(t0, WHOLE) else .10, 9.0, 30.0, .9, (0, -.4, 1.0), CHS if k % 2 == 0 else DST, (.8, .6, .4))
for k, t0 in enumerate((T_CHEW - .30, T_CHEW + .05, T_CHEW + .35)): burst("Filings %d" % k, (0, -.2, -.6), t0, 30, .045, 12.0, 26.0, .6, (0, -.5, 1.0), src(sphere("Filing src", 1.0, M_SPK, sub=1)), (.8, .6, .4))
# twist going down, push coming back
hel = lambda r_, z0, z1, n, k=90, a0=0.0: [(r_ * math.cos(a0 - 2 * math.pi * n * i / k), r_ * math.sin(a0 - 2 * math.pi * n * i / k), lerp(z0, z1, i / k)) for i in range(k + 1)]
GB = src(sphere("Twist src", 1.0, M_GO, sub=2)); RB = src(sphere("Push src", 1.0, M_RD, sub=2))
for a0 in (0, math.pi): o = pathflow("Twist", hel(1.02, 13.2, 3.8, 3.2, a0=a0) + hel(.75, 3.4, .1, 1.6, 40, a0=a0), 60, integ(lambda t: .55), GB, .12, .04, None, [(S_[11], S_[12])], seed=int(a0)); adopt(E_X, o); o = pathflow("Push", hel(.95, .1, 8.0, 2.4, 60, a0=a0) + hel(1.2, 8.4, 13.2, 1.2, 40, a0=a0) + hel(3.0, 13.9, 15.4, .8, 30, a0=a0), 70, integ(lambda t: .60), RB, .12, .04, lambda t: ease((t - S_[15]) / .3), [(S_[15], S_[16])], seed=int(a0) + 5); adopt(E_X, o)
o = arc_arrow("Slip arrow", 3.35, 14.8, math.radians(-150), math.radians(-40), .11, M_RD, [(S_[18], C17), (T_LOW + .9, S_[22])]); adopt(E_X, o)
# workshop behind
box("Shop wall", -120, 120, 46, 48, -20, 90, M_WALL)
RW = random.Random(8)
for z in (14, 36): box("Shelf", -70, 70, 34, 46, z, z + 1.2, M_WD); boxes("Shelf boxes", [(x, x + RW.uniform(4, 9), 36, 44, z + 1.2, z + 1.2 + RW.uniform(4, 12)) for x in range(-68, 66, 11)], M_BODY, bevel=.3)
for x, z, m_ in ((-22, 27, M_LMP), (30, 48, M_LMP), (17, 24, M_BLU)): sphere("Shop lamp", 1.8, m_, (x, 33, z), 3)
# =====================================================================================================
# light
# =====================================================================================================
cool, warm, amb = (.50, .70, 1.0), (1.0, .84, .62), (1.0, .60, .22); WALL_ = [(0, DUR)]; hd_ = lambda t: 1.0
for nm, loc, sz, en, rgb, tg, W_ in (("Key", (-17, -22, 24), 9, 11500, warm, (0, 0, 9), WALL_), ("Fill", (20, -24, 6), 13, 3600, cool, (0, 0, 8), WALL_), ("Rim", (13, 15, 24), 8, 13000, cool, (0, 0, 12), WALL_), ("Rim warm", (-15, 13, 9), 6, 6500, amb, (0, 0, 6), WALL_), ("Low", (-7, -13, 1.5), 4, 650, warm, (0, 0, 0), WALL_), ("Inside", (3, -10, 15), 4, 620, (1, .96, .9), (0, 0, 13), WOPN), ("Top in", (-5, -5, 27), 4, 1500, warm, (0, 0, 14), WTOP)): _, d_ = area(nm, loc, sz, 0, rgb, tg); lit(d_, W_, en)
spot("Beam shop", (-26, 10, 44), (0, 1, 2), 90000, amb, 24, WALL_, .8); spot("Beam blue", (30, 14, 40), (0, 2, 8), 40000, cool, 24, WALL_, .8); finish_lights()
sky([(0.0, (.010, .010, .014)), (.4, (.012, .016, .026)), (1.0, (.004, .006, .012))], 1.0); haze("Air shop", (-34, 34, -16, 32, -5, 50), .0050, WALL_)
FST = lambda t, d: 4.0 if d < 14 else 5.6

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
W0, W1 = (-6.0, -21.5, 6.6), (.4, 0, 5.4)
SHOTS = [
    (0.0, W0, W1, 50, "cut"), (C2 - .02, (-4.4, -18.8, 5.4), (.3, 0, 4.6), 50),
    (C2, (6.5, -14.0, 11.5), (0, 0, 9.8), 50, "cut"), (TN - .02, (4.0, -13.2, 10.8), (0, 0, 9.7), 50),
    (TN, (-16, -40, 17), (4.6, 0, 11.6), 50, "cut"), (S_[1] - .02, (-12, -38, 15), (4.4, 0, 11.4), 50),
    (S_[1], (-3.4, -11.6, 9.9), (0, 0, 9.4), 50, "cut"), (S_[2] - .02, (-1.4, -9.4, 9.3), (0, 0, 9.3), 50),
    (S_[2], (2.8, -12.6, 11.4), (0, 0, 9.5), 50, "cut"), (S_[4] - .02, (-1.8, -11.4, 9.9), (0, 0, 9.4), 50),
    (S_[4], (-9, -20, 14), (.3, 0, 9.0), 50, "cut"), (S_[5] - .02, (-7.6, -17.5, 13), (.2, 0, 9.0), 50),
    (S_[5], (7.4, -10.4, 12.4), (0, 0, 9.6), 50, "cut"), (S_[6] - .02, (.6, -9.4, 9.8), (0, 0, 9.5), 50),
    (S_[6], (-6.8, -12.6, 12.6), (0, 0, 9.4), 50, "cut"), (S_[7] - .02, (-1.0, -10.6, 10.2), (0, 0, 9.4), 50),
    (S_[7], (3.0, -9.4, 9.8), (0, 0, 9.4), 50, "cut"), (S_[8] - .02, (5.4, -13.0, 11.6), (0, 0, 9.6), 50),
    (S_[8], (-14, -38, 18), (3.4, 0, 13.0), 50, "cut"), (S_[10] - .02, (-7, -27, 17), (.6, 0, 14.0), 50),
    (S_[10], (-4.2, -8.4, 25.5), (0, .1, 14.6), 50, "cut"), (S_[11] - .02, (-2.4, -5.8, 24.0), (0, .1, 14.6), 50),
    (S_[11], (-5.0, -17.0, 17.5), (0, 0, 13.4), 50, "cut"), (C10 - .02, (-4.4, -16.4, 11.5), (0, 0, 8.8), 50),
    (C10, (-6.4, -13.5, 6.0), (0, 0, 1.6), 50, "cut"), (S_[12] - .02, (-5.0, -12.0, 4.4), (0, 0, .8), 50),
    (S_[12], (5.0, -14.0, 12.4), (0, 0, 13.4), 50, "cut"), (T_SPR - .1, (2.2, -11.4, 12.6), (0, 0, 13.0), 50), (S_[14] - .02, (-1.4, -11.6, 12.4), (0, 0, 12.6), 50),
    (S_[14], (-5.6, -12.2, 5.0), (0, 0, .5), 50, "cut"), (S_[15] - .02, (-4.6, -10.6, 3.8), (0, 0, .1), 50),
    (S_[15], (4.8, -21.5, 8.6), (0, 0, 7.2), 50, "cut"), (C14 - .02, (3.8, -20.0, 11.6), (0, 0, 9.8), 50),
    (C14, (3.0, -10.6, 12.6), (0, 0, 13.3), 50, "cut"), (S_[17] - .02, (1.4, -8.8, 12.7), (.2, 0, 13.3), 50),
    (S_[17], (-2.2, -8.2, 12.5), (0, 0, 13.3), 50, "cut"), (S_[18] - .02, (-1.6, -7.6, 12.6), (0, 0, 13.3), 50),
    (S_[18], (5.0, -15.4, 16.6), (0, 0, 13.6), 50, "cut"), (C17 - .02, (3.4, -13.8, 15.8), (0, 0, 13.6), 50),
    (C17, (-5.6, -10.0, 7.0), (0, 0, .4), 50, "cut"), (S_[19] - .02, (-4.6, -8.6, 5.8), (0, 0, .3), 50),
    (S_[19], (-5.6, -17.0, 12.4), (0, 0, 11.2), 50, "cut"), (S_[20] - .02, (-4.6, -15.2, 11.8), (0, 0, 11.2), 50),
    (S_[20], (3.6, -10.6, 11.6), (0, 0, 11.8), 50, "cut"), (S_[21] - .02, (3.0, -9.8, 11.6), (0, 0, 11.8), 50),
    (S_[21], (-3.6, -13.6, 11.4), (0, 0, 11.6), 50, "cut"), (S_[22] - .02, (-2.4, -12.4, 11.5), (0, 0, 11.7), 50),
    (S_[22], (3.6, -13.6, 11.4), (0, 0, 11.6), 50, "cut"), (S_[23] - .02, (2.2, -12.0, 11.6), (0, 0, 11.8), 50),
    (S_[23], (-4.0, -13.0, 10.4), (0, 0, 9.2), 50, "cut"), (TU - .02, (-3.4, -12.0, 10.0), (0, 0, 9.3), 50),
    (TU, (5.2, -12.6, 6.4), (0, 0, 1.2), 50, "cut"), (S_[24] - .02, (4.2, -11.0, 4.6), (0, 0, .5), 50),
    (S_[24], (2.6, -11.0, 10.4), (0, 0, 9.4), 50, "cut"), (S_[26] - .02, (.4, -8.0, 9.5), (0, -1.0, 9.45), 50),
    (S_[26], (-3.4, -12.6, 12.0), (0, 0, 12.4), 50, "cut"), (S_[27] - .02, (-2.4, -11.4, 12.1), (0, 0, 12.6), 50),
    (S_[27], (-6.4, -14.5, 6.6), (0, 0, 1.8), 50, "cut"), (S_[28] - .02, (-5.6, -13.2, 5.0), (0, 0, .4), 50),
    (S_[28], (4.6, -9.6, 6.4), (0, 0, .4), 50, "cut"), (S_[29] - .02, (3.2, -7.4, 4.8), (0, 0, -.5), 50),
    (S_[29], (5.4, -14.0, 11.4), (0, 0, 9.6), 50, "cut"), (S_[30] - .02, (2.8, -12.8, 10.4), (0, 0, 9.5), 50),
    (S_[30], (-9.0, -27.0, 9.5), (.8, 0, 7.4), 50, "cut"), (DUR, W0, W1, 50),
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
