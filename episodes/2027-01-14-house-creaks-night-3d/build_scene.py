# Why your house pops at night (3d-139). 1 unit = 1 m. Sets: A house cut (0), B nail macro (60), C duct (120), D pipe wall (180), E bedroom (240).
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
random.seed(139)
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
K = lambda word, after=0.0: w(word, after)
B2, B3, B4, B5, B6, B7, B8 = K("and"), K("that"), K("and", 7), K("all"), K("then"), K("thousands"), K("so", 23)
B9, B10, B11, B12, B13, B14, B15, B16, B17 = K("the", 28), K("that", 35), K("so", 43), K("almost"), K("a", 53.2), K("then", 58), K("and", 61.8), K("the", 64.7), K("follow")
T_SHR, T_ONE, T_HEAT, T_SWELL, T_DOWN, T_SHR2 = K("shrinks"), K("one", 9), K("heats"), K("swells"), K("goes"), K("shrink", 17)
T_SUD, T_SLIP, T_POP2, T_OFF, T_COOL, T_SNAP, T_BOOM = K("suddenly"), K("slips"), K("pop", 27), K("off"), K("cools"), K("snaps"), K("boom")
T_TICK, T_PIPE, T_GROW, T_THIRD, T_RUB = K("ticking"), K("hot"), K("grows"), K("third"), K("rubs")
T_FRIDGE, T_STREET, T_QUIET, T_LOUD, T_REP, T_CRACK, T_DOOR, T_STICK, T_SNOW = K("fridge"), K("street"), K("you", 47.8), K("crack", 53), K("keeps"), K("new"), K("door"), K("sticks"), K("creaks")
SA = [(0, B3), (B5, B8), (B11, B13), (B15, DUR)]; SB = [(B3, B4), (B8, B9)]; SC = [(B9, B10)]; SD = [(B10, B11)]; SE = [(B4, B5), (B13, B15)]
day = pw([(B5 - .02, 0.0), (B5, 1.0), (T_DOWN - .3, 1.0), (T_DOWN + 1.1, 0.0)]); dusk = pw([(T_DOWN - .5, 0.0), (T_DOWN + .3, 1.0), (T_DOWN + 1.4, 0.0)])
heat = pw([(B5, 0.0), (T_HEAT, 0.05), (T_SWELL + .3, 1.0), (T_DOWN + .3, 1.0), (T_SHR2 + .6, 0.0)])
hs = pw([(0, 1.03), (T_SHR - .15, 1.03), (T_SHR + .55, 0.975), (B3, 0.975), (B5 - .02, 0.975), (B5, 1.0), (T_HEAT, 1.0), (T_SWELL + .4, 1.03), (T_DOWN + .6, 1.03), (T_SHR2 + .7, 0.975)])
def lamps(t):
    if t < B3: return 1.0
    if t < B8: return 0.0 if t < T_DOWN + .6 else ease((t - T_DOWN - .6) / .4)
    if t < B12: return 1.0 - ease((t - T_QUIET) / .25)
    return 0.0 if t < B17 else 0.8 * ease((t - B17) / 1.0)

M_LUM = pbr("rough_wood", 1.6, 0.0, "Framing lumber", 2.6); grade(M_LUM, 0.9, 1.25, (1.0, 0.80, 0.56))
M_PLY = pbr("plywood", 0.9, 0.1, "Sheathing", 1.0); M_SHI = pbr("grey_roof_01", 0.8, 0.15, "Shingles", 0.75); M_SID = pbr("weathered_plank_siding", 0.7, 0.05, "Siding", 1.1); grade(M_SID, 0.3, 1.0, (0.80, 0.90, 1.0))
M_PLA = pbr("painted_plaster_wall", 0.8, 0.05, "Wall blue", 0.85); grade(M_PLA, 0.4, 0.9, (0.55, 0.70, 0.88)); M_PLB = pbr("painted_plaster_wall", 0.8, 0.05, "Wall warm", 0.95); grade(M_PLB, 0.5, 0.95, (0.95, 0.82, 0.66))
M_DRY, _b = mat("Drywall", (0.72, 0.72, 0.70), 0.85); M_FLR = pbr("wood_floor", 0.55, 0.0, "Polished floor", 0.8); fix_rough(M_FLR, 0.06, 0.16)
try: bsdf_of(M_FLR).inputs["Coat Weight"].default_value = 0.6; bsdf_of(M_FLR).inputs["Coat Roughness"].default_value = 0.05
except Exception: pass
M_CON = pbr("brushed_concrete", 0.5, 0.2, "Concrete", 0.85); M_BLK = pbr("concrete_block_wall", 0.6, 0.15, "Block wall", 0.7); M_SOIL = pbr("excavated_soil_wall", 0.4, 0.1, "Soil", 0.75); M_GRASS = pbr("leafy_grass", 0.5, 0.0, "Lawn", 1.1); grade(M_GRASS, 1.1, 1.0, (.70, 1.0, .55))
M_CFL = pbr("brushed_concrete", 0.5, 0.1, "Polished concrete", 0.6); fix_rough(M_CFL, 0.10, 0.22)
M_DUCT = pbr("metal_plate_02", 1.2, 0.05, "Galvanized", 1.5); grade(M_DUCT, 0.2, 1.1, (0.92, 0.97, 1.0)); fix_rough(M_DUCT, 0.20, 0.36); bsdf_of(M_DUCT).inputs["Metallic"].default_value = 0.75
M_SNOW = pbr("snow_02", 0.8, 0.0, "Snow", 0.95); M_CARP = pbr("dirty_carpet", 1.0, 0.0, "Rug", 0.8); grade(M_CARP, 0.4, 0.9, (0.6, 0.7, 0.95))
M_INS, _b = mat("Insulation", (0.80, 0.34, 0.40), 0.95); noise_bump(M_INS, 9.0, 0.9, ((0.62, 0.20, 0.27), (0.92, 0.50, 0.54)))
M_WHT, _b = mat("White enamel", (0.72, 0.74, 0.76), 0.25); M_TRIM, _b = mat("Trim", (0.78, 0.77, 0.74), 0.35); M_DKM, _b = mat("Dark metal", (0.05, 0.055, 0.06), 0.35, 0.7); M_STL, _b = mat("Nail steel", (0.62, 0.65, 0.70), 0.28, 1.0)
M_BED, _b = mat("Duvet", (0.30, 0.42, 0.62), 0.9); noise_bump(M_BED, 5.0, 0.35); M_PIL, _b = mat("Pillow", (0.75, 0.76, 0.80), 0.9); M_SOFA, _b = mat("Sofa", (0.16, 0.30, 0.34), 0.9); noise_bump(M_SOFA, 60.0, 0.15); M_OAK = pbr("fine_grained_wood", 1.2, 0.0, "Oak", 0.9)
M_LEAF, _b = mat("Leaves", (0.035, 0.09, 0.05), 0.85); M_FLAKE, _b = emat("Flake", (0.75, 0.86, 1.0), 0.8); M_DUST, _b = mat("Wood dust", (0.85, 0.62, 0.36), 0.9); _b.inputs["Emission Color"].default_value = (1, .7, .35, 1); _b.inputs["Emission Strength"].default_value = 0.35
M_COP, B_COP = mat("Copper", (0.86, 0.36, 0.18), 0.22, 1.0); noise_bump(M_COP, 90.0, 0.05); M_OUT, B_OUT = emat("Ghost line", GOLD, 2.6)
def glow_by(m_, fn, rgb, gain): b = bsdf_of(m_); b.inputs["Emission Color"].default_value = (*rgb, 1); bake_socket(m_.node_tree, b.inputs["Emission Strength"], [gain * fn(t) for t in TS])
for m_, g_ in ((M_SHI, 0.42), (M_PLY, 0.5)): glow_by(m_, heat, (1.0, 0.24, 0.03), g_)
M_RAF = pbr("rough_wood", 1.6, 0.0, "Rafters", 2.6); grade(M_RAF, 0.9, 1.25, (1.0, 0.80, 0.56)); glow_by(M_RAF, heat, (1.0, 0.26, 0.04), 0.42)
M_LAMP, _b = emat("Lamp shade", (1.0, 0.62, 0.26), 0); glow_by(M_LAMP, lamps, (1.0, 0.62, 0.26), 5.0)
M_WIN, _b = mat("Night window", (0.02, 0.03, 0.05), 0.05); bsdf_of(M_WIN).inputs["Emission Color"].default_value = (0.35, 0.55, 1.0, 1); bake_socket(M_WIN.node_tree, bsdf_of(M_WIN).inputs["Emission Strength"], [0.45 + 1.1 * day(t) for t in TS])
fin = lambda t: ease((t - B17) / 0.8)

# ---------- sound rings and dust bursts ----------
def ring(name, loc, t0, size, rgb, axis="Y", dur=0.85, n=3, gain=7.0):
    """a pop you can see: thin glowing rings running outwards"""
    for i in range(n):
        ta = t0 + 0.11 * i; te = ta + dur; bm = bmesh.new(); seg = 72; r_, h_ = 1.0, 0.018 - 0.004 * i
        vs = [[bm.verts.new((math.cos(a) * (r_ + math.cos(b) * h_), math.sin(b) * h_, math.sin(a) * (r_ + math.cos(b) * h_))) for b in (0, 2.09, 4.19)] for a in (2 * math.pi * k / seg for k in range(seg))]
        for k in range(seg):
            for q in range(3): bm.faces.new((vs[k][q], vs[k][(q + 1) % 3], vs[(k + 1) % seg][(q + 1) % 3], vs[(k + 1) % seg][q]))
        m_ = bpy.data.materials.new(name); m_.use_nodes = True; m_.node_tree.nodes.clear(); g = G(m_.node_tree); o_ = g.N.new("ShaderNodeOutputMaterial"); mx = g.N.new("ShaderNodeMixShader"); em = g.N.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (*rgb, 1); em.inputs["Strength"].default_value = gain
        g.L(g.val(lambda t: (1 - clamp01((t - ta) / dur)) ** 1.5 if t >= ta else 0.0), mx.inputs[0]); g.L(g.N.new("ShaderNodeBsdfTransparent").outputs[0], mx.inputs[1]); g.L(em.outputs[0], mx.inputs[2]); g.L(mx.outputs[0], o_.inputs["Surface"])
        o = mesh_obj(name, bm, m_); o.location = loc
        if axis == "X": o.rotation_euler = (0, 0, math.pi / 2)
        windows(o, [(ta, te)]); bake_scale(o, lambda t: (lambda s: (s, s, s))(size * (0.06 + 0.94 * (1 - (1 - clamp01((t - ta) / dur)) ** 2.4)))); no_diffuse(o)
BIT = src(sphere("Dust bit", 1.0, M_DUST, sub=1, lump=0.5))
def burst(name, loc, t0, n, r_, spd, g_=2.2, dur=0.9, dirv=(0, -1, 0)):
    R_ = random.Random(name); V = [(R_.gauss(dirv[0], .7) * spd, R_.gauss(dirv[1], .5) * spd, R_.gauss(dirv[2] + .3, .7) * spd) for _ in range(n)]
    o = pts_obj(name, [loc] * n, vel=("FLOAT_VECTOR", V), sz=("FLOAT", [r_ * R_.uniform(.4, 1.3) for _ in range(n)])); ng, g, gi, go = gn_new(name)
    u = g.val(lambda t: clamp01((t - t0) / dur) * dur); v1 = g.N.new("ShaderNodeVectorMath"); v1.operation = "SCALE"; g.L(attr(g, "vel", "FLOAT_VECTOR"), v1.inputs[0]); g.L(g.sub(u, g.mul(u, u, 0.35 / dur)), v1.inputs["Scale"])
    v2 = g.N.new("ShaderNodeVectorMath"); g.L(v1.outputs[0], v2.inputs[0]); g.L(g.xyz(0.0, 0.0, g.mul(u, u, -g_ * .5)), v2.inputs[1]); sp = g.N.new("GeometryNodeSetPosition"); g.L(gi.outputs[0], sp.inputs["Geometry"]); g.L(v2.outputs[0], sp.inputs["Offset"])
    io = g.N.new("GeometryNodeInstanceOnPoints"); ob = g.N.new("GeometryNodeObjectInfo"); ob.inputs["Object"].default_value = BIT; g.L(sp.outputs[0], io.inputs["Points"]); g.L(ob.outputs["Geometry"], io.inputs["Instance"])
    k = g.mul(attr(g, "sz", "FLOAT"), g.smooth(u, dur * .5, dur, 1.0, 0.0)); g.L(g.xyz(k, k, k), io.inputs["Scale"]); g.L(io.outputs[0], go.inputs[0]); o.modifiers.new("burst", "NODES").node_group = ng; windows(o, [(t0, t0 + dur)])

# =====================================================================================================
# SET A: the house, cut on y = 0 (camera on -y)
# =====================================================================================================
HOUSE = empty("HOUSE"); bake_scale(HOUSE, lambda t: (hs(t),) * 3); HW, D_, ZE, ZR = 3.4, 5.0, 5.2, 7.9; SL = (ZR - ZE) / HW; mark = set(bpy.data.objects)
roof_z = lambda x, up=0.0: ZR - abs(x) * SL + up
def boxes(name, L_, m_, bevel=0.0):
    bm = bmesh.new()
    for b_ in L_: add_box(bm, *b_)
    o = mesh_obj(name, bm, m_)
    if bevel: bevel_mod(o, bevel)
    return o
for s_ in (-1, 1):
    X = lambda a, b: (s_ * a, s_ * b)
    boxes("Siding", [(*X(HW - .02, HW + .02), 0, D_, 0.0, ZE)], M_SID); boxes("Wall sheathing", [(*X(HW - .045, HW - .02), 0, D_, 0.0, ZE)], M_PLY); boxes("Wall batt", [(*X(HW - .16, HW - .045), 0.02, D_, 0.0, ZE - .1)], M_INS); boxes("Wall board", [(*X(HW - .18, HW - .16), 0, D_, 0.0, ZE - .1)], M_DRY)
    boxes("Plates", [(*X(HW - .165, HW - .04), -.01, D_, z, z + .045) for z in (0.0, 2.46, 2.8, ZE - .145, ZE - .1)], M_LUM); boxes("Foundation", [(*X(HW - .2, HW + .05), 0, D_, -2.6, -.02)], M_CON)
    prism_xz("Roof sheathing", [(0, ZR + .10), (s_ * (HW + .5), roof_z(HW + .5, .10)), (s_ * (HW + .5), roof_z(HW + .5, .145)), (0, ZR + .145)], -.12, D_, M_PLY)
    prism_xz("Shingles", [(0, ZR + .147), (s_ * (HW + .53), roof_z(HW + .53, .147)), (s_ * (HW + .53), roof_z(HW + .53, .19)), (0, ZR + .20)], -.15, D_, M_SHI)
boxes("Back wall up", [(-HW, HW, D_, D_ + .1, 2.8, ZE)], M_PLA); boxes("Back wall down", [(-HW, HW, D_, D_ + .1, 0.0, 2.5)], M_PLB); boxes("Basement wall", [(-HW, HW, D_, D_ + .1, -2.4, 0)], M_BLK)
prism_xz("Gable", [(-HW, ZE), (HW, ZE), (0, ZR)], D_, D_ + .05, M_PLY); boxes("Basement slab", [(-HW - .2, HW + .2, 0, D_, -2.55, -2.4)], M_CFL)
boxes("Floors", [(-HW + .16, HW - .16, 0, D_, -.02, 0.0), (-HW + .16, HW - .16, 0, D_, 2.78, 2.80)], M_FLR); boxes("Subfloor", [(-HW + .1, HW - .1, 0, D_, -.05, -.02), (-HW + .1, HW - .1, 0, D_, 2.75, 2.78)], M_PLY)
boxes("Ceilings", [(-HW + .16, HW - .16, 0, D_, 2.49, 2.51), (-HW + .16, HW - .16, 0, D_, 5.05, 5.07)], M_DRY)
JST = src(box("Joist", -.022, .022, 0, D_, 0, .23, M_LUM)); instances("Floor joists", [(-3.15 + .42 * i, 0, z) for z in (-.28, 2.515) for i in range(16)], JST)
bm = bmesh.new()
def lum(p0, p1, h=.075): 
    a, b = Vector((p0[0], .02, p0[1])), Vector((p1[0], .02, p1[1])); d = (b - a).normalized(); n = Vector((-d.z, 0, d.x)) * h
    vs = [bm.verts.new(q + Vector((0, y, 0))) for y in (-.022, .022) for q in (a - n, b - n, b + n, a + n)]
    for f in ((0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)): bm.faces.new([vs[i] for i in f])
lum((-HW - .3, roof_z(HW + .3)), (0, ZR)); lum((HW + .3, roof_z(HW + .3)), (0, ZR)); lum((-HW, 5.14), (HW, 5.14), .07)
for a, b in (((-1.75, 5.2), (-1.95, roof_z(1.95) - .06)), ((-1.7, 5.2), (0, ZR - .1)), ((1.75, 5.2), (1.95, roof_z(1.95) - .06)), ((1.7, 5.2), (0, ZR - .1))): lum(a, b, .045)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces); TRS = src(mesh_obj("Truss", bm, M_RAF)); instances("Trusses", [(0, .61 * i, 0) for i in range(9)], TRS)
grid_hf("Attic batt", -HW + .2, HW - .2, .06, D_, .09, lambda x, y: 5.2 + .10 + .045 * MN.noise(Vector((x * 3, y * 3, 1))), M_INS); boxes("Attic batt front", [(-HW + .2, HW - .2, .05, .13, 5.08, 5.32)], M_INS)
boxes("Partition", [(.62, .72, 0, D_, 2.8, 5.05), (-.35, -.25, 1.6, D_, 0, 2.49)], M_DRY)
for x, z, w_, h_ in ((-1.9, 4.05, 1.1, 1.25), (2.0, 4.15, .8, 1.0), (1.7, 1.45, 1.5, 1.2), (-2.3, 1.6, .9, .8)):
    boxes("Window glass", [(x - w_ / 2, x + w_ / 2, D_ - .03, D_, z - h_ / 2, z + h_ / 2)], M_WIN); T_ = .06
    boxes("Window trim", [(x - w_ / 2 - T_, x + w_ / 2 + T_, D_ - .06, D_, z + s * h_ / 2 - .03, z + s * h_ / 2 + .03) for s in (-1, 0, 1)] + [(x + s * w_ / 2 - .03, x + s * w_ / 2 + .03, D_ - .06, D_, z - h_ / 2, z + h_ / 2) for s in (-1, 0, 1)], M_TRIM)
boxes("Bed frame", [(-2.95, -.95, 1.5, 3.4, 2.8, 3.05), (-3.05, -2.95, 1.45, 3.45, 2.8, 3.95)], M_OAK, .02); boxes("Mattress", [(-2.94, -.97, 1.53, 3.37, 3.05, 3.27)], M_PIL, .05); boxes("Duvet", [(-2.35, -.93, 1.47, 3.43, 3.2, 3.36)], M_BED, .06); boxes("Pillow", [(-2.88, -2.45, 1.7, 2.3, 3.27, 3.42), (-2.88, -2.45, 2.55, 3.2, 3.27, 3.42)], M_PIL, .06)
boxes("Night stand", [(-3.05, -2.6, .75, 1.2, 2.8, 3.3)], M_OAK, .01); cyl("Lamp foot", .03, .22, (-2.83, .98, 3.41), M_DKM); cyl("Lamp shade", .15, .22, (-2.83, .98, 3.6), M_LAMP, r2=.10)
boxes("Bath", [(1.3, 3.0, 2.2, 3.1, 2.8, 3.38)], M_WHT, .06); boxes("Sofa", [(.5, 2.4, 2.6, 3.5, 0, .42), (.5, 2.4, 3.3, 3.6, .4, .85), (.35, .55, 2.6, 3.6, 0, .6), (2.35, 2.55, 2.6, 3.6, 0, .6)], M_SOFA, .06); boxes("Rug", [(.3, 2.6, 1.1, 2.5, 0, .015)], M_CARP)
cyl("Floor lamp", .02, 1.45, (2.9, 2.4, .73), M_DKM); cyl("Floor shade", .22, .28, (2.9, 2.4, 1.55), M_LAMP, r2=.14); boxes("Counter", [(-2.35, -.4, 4.2, 4.95, 0, .9)], M_WHT, .01); boxes("Counter top", [(-2.4, -.36, 4.15, 4.95, .9, .95)], M_OAK, .01)
FRI = boxes("Fridge", [(-3.15, -2.45, .9, 1.65, .03, 1.18), (-3.15, -2.45, .9, 1.65, 1.2, 1.85)], M_WHT, .03); boxes("Fridge handle", [(-2.55, -2.52, .84, .87, .75, 1.12), (-2.55, -2.52, .84, .87, 1.26, 1.55)], M_STL, .005)
def fgl(rgb, k=1.6): m_, b = emat("x-ray", (1, .6, .15), 0); return m_
M_DUA = M_DUCT.copy(); bsdf_of(M_DUA).inputs["Metallic"].default_value = .25; glow_by(M_DUA, fin, (1.0, 0.55, 0.12), 0.7); M_COA = M_COP.copy(); glow_by(M_COA, fin, (1.0, 0.42, 0.10), 1.6)
boxes("Furnace", [(1.4, 2.2, 1.2, 2.0, -2.4, -1.0)], M_WHT, .02); boxes("Duct", [(1.5, 2.1, 1.3, 1.9, -1.0, -.55), (-2.6, 2.4, 1.25, 1.95, -.75, -.32), (-.12, .28, .55, .9, -.4, 2.5), (-.12, .28, .55, .9, 2.5, 2.74)], M_DUA, .01)
cyl("Water heater", .28, 1.45, (-2.5, 1.6, -1.65), M_WHT, 40); bm = bmesh.new()
for a, b in (((-2.42, 1.0, -.95), (-2.42, 1.0, -.45)), ((-2.42, 1.0, -.45), (-.6, 1.0, -.45)), ((-.6, 1.0, -.45), (-.6, 1.0, 3.6)), ((-2.58, .9, -.95), (-2.58, .9, -.52)), ((-2.58, .9, -.52), (3.0, .9, -.52)), ((3.0, .9, -.52), (3.0, .9, 4.3))): add_seg(bm, a, b, .032, 12)
mesh_obj("House pipes", bm, M_COA)
NAILT = src(cyl("Nail tip", .009, .055, (0, 0, 0), M_STL, 6, r2=.001)); M_NG, _b = emat("Nail glow", (1.0, 0.62, 0.18), 3.0); NAILT.data.materials[0] = M_NG
NP, NR = [], []
for s_ in (-1, 1):
    for j in range(24):
        for i in range(23): x = .12 + .15 * i; NP.append((s_ * x, .06 + .2 * j, roof_z(x, .075))); NR.append((math.pi, s_ * math.atan(SL), 0))
NO = [clamp01(p[1] / 5.0 * .7 + random.random() * .3) for p in NP]
nl = instances("Roof nails", NP, NAILT, NR, [(2.2, 2.2, 1.7)] * len(NP), lambda t: ease((t - B7 + .25) / 1.5), NO); windows(nl, [(B7 - .1, B8)])
PLATE = src(box("Truss plate", -.12, .12, -.012, 0, -.08, .08, M_STL)); instances("Truss plates", [(x, -.004 + .61 * i, z) for i in range(9) for x, z in ((0, ZR - .1), (-1.72, 5.17), (1.72, 5.17), (-1.95, roof_z(1.95)), (1.95, roof_z(1.95)), (-HW + .1, 5.2), (HW - .1, 5.2))], PLATE)
SNW = [grid_hf("Roof snow", *(sorted((s_ * .0, s_ * (HW + .55)))), -.18, D_, .11, lambda x, y: roof_z(x, .20 + .36 * min(1, (HW + .62 - abs(x)) * 4) + .05 * MN.noise(Vector((x * 1.4, y * 1.4, 3)))), M_SNOW) for s_ in (-1, 1)]
SNW += [prism_xz("Snow cut", [(0, ZR + .2), (s_ * (HW + .55), roof_z(HW + .55, .2)), (s_ * (HW + .5), roof_z(HW + .5, .48)), (0, ZR + .58)], -.18, -.16, M_SNOW) for s_ in (-1, 1)]
SLD, _b = emat("Load", (1.0, .16, .06), 0); glow_by(SLD, lambda t: 0.5 + .5 * math.sin((t - T_SNOW) * 9) if t > T_SNOW else 0.0, (1.0, .14, .05), 1.6); bm = bmesh.new(); lum((-HW - .3, roof_z(HW + .3)), (0, ZR), .05); lum((HW + .3, roof_z(HW + .3)), (0, ZR), .05); LOAD = mesh_obj("Loaded rafters", bm, SLD); LOAD.location.y = -.03
for o in SNW: windows(o, [(B15, B16)])
windows(LOAD, [(T_SNOW, B16)])
pts = [(-HW - .06, -.06, 0), (-HW - .06, -.06, ZE - .3), (-HW - .56, -.06, roof_z(HW + .56, .2)), (0, -.06, ZR + .26), (HW + .56, -.06, roof_z(HW + .56, .2)), (HW + .06, -.06, ZE - .3), (HW + .06, -.06, 0)]
for o in [o for o in bpy.data.objects if o not in mark]:
    if o not in SRC and o.type != "EMPTY": o.parent = HOUSE
GHO = curve_obj("Ghost outline", [(x * 1.035, y, z * 1.035) for x, y, z in pts], .022, M_OUT); windows(GHO, [(T_SHR, B3), (T_SHR2, B7)]); no_diffuse(GHO); grow_curve(GHO, T_SHR, .5)
# ground, yard, street
soil = [boxes("Soil", [(s_ * (HW + .05), s_ * 16, 0, 1.0, -12, -.06) for s_ in (-1, 1)] + [(-16, 16, 0, 1.0, -12, -2.56)], M_SOIL), grid_hf("Yard", -40, 40, D_ + .1, 60, 1.0, lambda x, y: -.05 + .02 * (y - 5) * .3, M_GRASS), boxes("Lawn", [(s_ * (HW + .03), s_ * 16, 0, D_ + .2, -.07, -.02) for s_ in (-1, 1)], M_GRASS)]
SNG = boxes("Snow ground", [(s_ * (HW + .03), s_ * 16, -.02, D_ + .2, -.06, .10) for s_ in (-1, 1)] + [(-40, 40, D_ + .1, 60, .4, .5)], M_SNOW); windows(SNG, [(B15, B16)])
TREE = src(sphere("Leaf clump", .5, M_LEAF, sub=3, lump=.55)); R_ = random.Random(4); TP = []
for tx, ty, th in ((-6.4, 6.5, 5.0), (6.9, 8, 6.2), (-10, 12, 7), (11, 14, 7.5), (-4.9, 14, 6), (4.0, 17, 7), (-14, 20, 8), (15, 22, 8), (0, 22, 6)):
    cyl("Trunk", .14, th * .6, (tx, ty, th * .3), M_LUM, 10); TP += [(tx + R_.gauss(0, .75), ty + R_.gauss(0, .7), th * .75 + R_.gauss(0, .85)) for _ in range(26)]
instances("Tree crowns", TP, TREE, [(R_.random() * 6, R_.random() * 6, 0) for _ in TP], [(R_.uniform(.9, 1.9),) * 3 for _ in TP])
GRS = src(prism_xz("Blade", [(-.006, 0), (.006, 0), (.002, .10)], 0, .001, M_GRASS)); GP = [(random.choice((-1, 1)) * random.uniform(HW + .1, 8), random.uniform(.02, 4), -.03) for _ in range(5200)]; instances("Grass blades", GP, GRS, [(random.gauss(0, .3), random.gauss(0, .3), random.random() * 3) for _ in GP], [(1, 1, random.uniform(.7, 1.6)) for _ in GP])
cyl("Street pole", .05, 4.6, (5.6, 2.6, 2.3), M_DKM); boxes("Street arm", [(4.95, 5.6, 2.57, 2.63, 4.55, 4.61)], M_DKM); M_STR, _b = emat("Street light", (1.0, .72, .38), 0); street = lambda t: (1 - day(t)) * (0.0 if T_STREET + .25 <= t < B17 else 1.0); glow_by(M_STR, street, (1.0, .72, .38), 9.0); boxes("Street head", [(4.8, 5.15, 2.5, 2.7, 4.48, 4.56)], M_STR, .02)
FLK = src(sphere("Flake", .022, M_FLAKE, sub=1)); SNP = [(random.uniform(-7, 7), random.uniform(-2.5, 9), random.uniform(4, 13)) for _ in range(900)]; FL = motes("Snowfall", SNP, [(random.gauss(.3, .3), 0, -5.5)] * 900, FLK, .14, .12); windows(FL, [(B15, B16)])
MOON, _b = emat("Moon disc", (.86, .92, 1.0), 3.2); MO = sphere("Moon", 1.7, MOON, (-9.5, 60, 26), 4); windows(MO, [(0, B3), (T_DOWN + .9, B7), (B11, B13), (B16, DUR)])
SUNM, _b = emat("Sun disc", (1.0, .72, .32), 16); SO = sphere("Sun disc", 2.0, SUNM, (0, 0, 0), 4); bake_loc(SO, lambda t: (13 + 3 * ease((t - T_DOWN + .6) / 1.6), 60, 27 - 26 * ease((t - T_DOWN + .4) / 1.5))); windows(SO, [(B5, T_DOWN + 1.0)])
for i, (x, z, t0, s_) in enumerate([(-1.95, 6.6, B2 + .02, .9), (2.0, 4.0, B2 + .3, .75), (-1.6, 2.6, B2 + .6, .8), (.6, 7.3, B2 + .85, 1.0), (3.1, 1.4, B2 + 1.0, .6)]): ring(f"House ring {i}", (x, -.25, z), t0, s_, GOLD if i % 2 == 0 else CYAN)
ring("First pop", (1.1, -.25, 6.9), .30, 1.3, GOLD); ring("Quiet pop", (.9, -.25, 7.0), T_QUIET + .95, 1.5, GOLD); ring("Calm 1", (-2.4, -.25, 5.3), B12 + .5, .6, CYAN, gain=4); ring("Calm 2", (2.2, -.25, 2.7), B12 + 1.15, .6, CYAN, gain=4); ring("Snow ring", (0, -.3, 7.4), T_SNOW, 1.6, RED); ring("Snow ring 2", (-1.8, -.3, 6.2), T_SNOW + .45, 1.1, RED); ring("Cool", (1.6, -.3, 6.5), B16 + 1.2, .6, CYAN, gain=4)

# =====================================================================================================
# SET B (x = 60): one nail, two boards, cut through the nail
# =====================================================================================================
BX = 60.0; M_GR = pbr("fine_grained_wood", .42, .0, "Board grain", 2.8); grade(M_GR, 0.95, 1.5, (1.0, .82, .58)); M_GR2 = pbr("fine_grained_wood", .55, .1, "Stud grain", 2.4); grade(M_GR2, 0.95, 1.3, (1.0, .72, .46)); M_CH, _b = mat("Nail channel", (.10, .045, .02), .9)
for m_ in ("Board grain",):
    mp_ = [n for n in bpy.data.materials[m_].node_tree.nodes if n.type == "MAPPING"]; print("grain mapping nodes", len(mp_))
    for n in mp_: n.inputs["Rotation"].default_value = (0, math.pi / 2, 0)
def slip(t):
    if t < B4: return .16 * ease((t - T_ONEP) / .045) + .02 * math.exp(-max(0, t - T_ONEP) * 9) * math.sin(max(0, t - T_ONEP) * 80)
    return .012 * ease((t - T_SUD) / .5) + .17 * ease((t - T_SLIP) / .05) + .11 * ease((t - T_POP2) / .05) + (.018 * math.exp(-(t - T_SLIP) * 9) * math.sin((t - T_SLIP) * 80) if t > T_SLIP else 0)
T_ONEP = K("pop"); 
def stress(t):
    if t < B4: return ease((t - B3) / .2) * (1 - ease((t - T_ONEP) / .06))
    return (.25 * ease((t - K("stress")) / .4) + .35 * ease((t - K("builds")) / .4) + .40 * ease((t - K("builds", 24.8)) / .6)) * (1 - .75 * ease((t - T_SLIP) / .06)) * (1 - ease((t - T_POP2) / .06))
WB = empty("Slipping board", (BX, 0, 0)); bake_loc(WB, lambda t: (BX + slip(t) + .006 * stress(t) * math.sin(t * 95), 0, 0))
o = box("Stud", BX - .95, BX, 0, 1.5, -1.5, 1.5, M_GR2, bevel=.012)
rb = box("Rafter end", 0.0, 3.6, 0, 1.3, -.78, .78, M_GR, bevel=.012); rb.parent = WB; ch = box("Channel", .0, 1.75, -.004, .02, -.13, .13, M_CH); ch.parent = WB
nail = cyl("Nail shank", .075, 2.7, (BX + .28, 0, 0), M_STL, 40, axis="X"); cyl("Nail point", .075, .22, (BX + 1.74, 0, 0), M_STL, 40, r2=.004, axis="X"); cyl("Nail head", .19, .06, (BX - 1.0, 0, 0), M_STL, 48, axis="X"); noise_bump(M_STL, 40.0, .08)
M_FIB, _b = mat("Wood fibre", (.80, .52, .27), .8); glow_by(M_FIB, stress, (1.0, .13, .02), 5.0); bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=.016, radius2=.004, depth=.10, matrix=Matrix.Translation((0, 0, .05))); FIBM = bm; FIB0 = mesh_obj("Fibre", bm, M_FIB); src(FIB0)
for i in range(46):
    s_ = 1 if i % 2 else -1; x = .06 + 1.62 * (i // 2) / 23 + random.uniform(-.015, .015); o = bpy.data.objects.new("Fibre", FIB0.data); CL.objects.link(o); o.parent = WB; o.location = (x, -.012 - random.random() * .012, s_ * .15); o.scale = (1.0, 1.0, random.uniform(.8, 1.1)); sg = s_; j = random.uniform(.8, 1.15)
    bake_rot(o, lambda t, sg=sg, j=j: (math.pi if sg > 0 else 0, (1 if sg > 0 else -1) * .95 * stress(t) * j, 0))
M_GAP, _b = emat("Gap", RED, 0); glow_by(M_GAP, lambda t: clamp01(slip(t) / .05) * (.6 + .4 * math.sin(t * 7)), (1.0, .30, .08), 1.8); box("Gap light", BX - .004, BX + .004, .03, 1.2, -.76, .76, M_GAP)
for nm, tt, z_ in (("Hook", T_ONEP, 1.5), ("Slip", T_SLIP, 1.3), ("Pop", T_POP2, 2.0)): ring(f"{nm} ring", (BX + .02, -.12, 0), tt, z_, GOLD, gain=8); burst(f"{nm} dust", (BX + .02, -.02, .1), tt, 90, .010, .95)
bk = box("Macro back", BX - 12, BX + 12, 3.2, 3.3, -8, 8, mat("Backdrop", (.035, .06, .11), .9)[0])

# =====================================================================================================
# SET C (x = 120): basement duct
# =====================================================================================================
CX = 120.0; hot = pw([(B9, .85), (T_OFF, .95), (T_COOL, .8), (T_SNAP - .1, .0)]); box("C floor", CX - 6, CX + 6, -4, 3.2, -.06, 0, M_CFL); box("C wall", CX - 6, CX + 6, 2.2, 2.35, 0, 3.2, M_BLK); instances("C joists", [(CX - 5.6 + .42 * i, -2.8, 2.46) for i in range(28)], JST); box("C deck", CX - 6, CX + 6, -4, 2.2, 2.69, 2.72, M_PLY)
box("C furnace", CX - 2.05, CX - 1.2, .35, 1.25, .08, 1.35, M_WHT, bevel=.02); box("C furnace base", CX - 2.0, CX - 1.25, .4, 1.2, 0, .08, M_DKM); box("C furnace door", CX - 1.98, CX - 1.27, .335, .352, .72, 1.28, M_DUCT, bevel=.006); boxes("C grille", [(CX - 1.95, CX - 1.3, .33, .35, .18 + .045 * i, .20 + .045 * i) for i in range(9)], M_DKM)
burn = lambda t: 1 - ease((t - T_OFF) / .22); M_FLW, _b = mat("Burner window", (.01, .01, .01), .1); g = G(M_FLW.node_tree); tc = g.N.new("ShaderNodeTexCoord"); mv_ = g.N.new("ShaderNodeVectorMath"); g.L(tc.outputs["Object"], mv_.inputs[0]); g.L(g.xyz(0.0, 0.0, g.mul(g.time(), -1.4)), mv_.inputs[1]); g.L(g.ramp(g.noise(mv_.outputs[0], 14.0, 2.0), [(.35, (.02, .10, 1.0)), (.6, (.10, .35, 1.0)), (.75, (1.0, .45, .10))]), _b.inputs["Emission Color"]); g.L(g.mul(g.val(burn), 9.0), _b.inputs["Emission Strength"]); box("C burner window", CX - 1.82, CX - 1.43, .325, .336, .95, 1.10, M_FLW)
M_DHT = M_DUCT.copy(); g = G(M_DHT.node_tree); b = bsdf_of(M_DHT); h_ = g.val(hot); g.L(g.mixc(h_, (.10, .35, 1.0), (1.0, .26, .04)), b.inputs["Emission Color"]); bake_socket(M_DHT.node_tree, b.inputs["Emission Strength"], [.03 + .17 * hot(t) + .035 * (1 - hot(t)) for t in TS])
Z0, Z1, Y0, Y1 = 1.62, 2.30, .15, .95
boxes("Plenum", [(CX - 1.95, CX - 1.3, .42, 1.18, 1.35, 2.0)], M_DHT, .008); boxes("Duct shell", [(CX - 2.2, CX + 5, Y1 - .01, Y1, Z0, Z1), (CX - 2.2, CX + 5, Y0, Y1, Z1 - .01, Z1), (CX - 2.2, CX + 5, Y0, Y1, Z0, Z0 + .01), (CX - 2.2, CX - 2.19, Y0, Y1, Z0, Z1), (CX - 2.2, CX - .8, Y0, Y0 + .01, Z0, Z1), (CX + 1.0, CX + 5, Y0, Y0 + .01, Z0, Z1)], M_DHT)
FLX = [CX - 2.18, CX - .8, CX + 1.0, CX + 2.8]; boxes("Duct flanges", [q for x in FLX for q in ((x - .025, x + .025, Y0 - .035, Y0, Z0 - .035, Z1 + .035), (x - .025, x + .025, Y0 - .035, Y1, Z0 - .035, Z0), (x - .025, x + .025, Y0 - .035, Y1, Z1, Z1 + .035))], M_DUCT, .004)
SCR = src(cyl("Screw", .012, .012, (0, 0, 0), M_STL, 6, axis="Y")); instances("Duct screws", [(x, Y0 - .04, Z0 + .05 + .083 * i) for x in FLX for i in range(8)], SCR); boxes("Straps", [(x - .015, x + .015, Y0 - .006, Y0 - .002, Z1, 2.62) for x in (CX - .1, CX + 1.9)], M_STL)
bm = bmesh.new(); NX, NZ = 44, 18; gv = [[bm.verts.new((CX - .8 + 1.8 * i / NX, Y0, Z0 + (Z1 - Z0) * j / NZ)) for i in range(NX + 1)] for j in range(NZ + 1)]
for j in range(NZ):
    for i in range(NX): bm.faces.new((gv[j][i], gv[j][i + 1], gv[j + 1][i + 1], gv[j + 1][i]))
PAN = mesh_obj("Snapping side", bm, M_DHT); [setattr(p_, "use_smooth", True) for p_ in PAN.data.polygons]; PAN.shape_key_add(name="Basis"); sk = PAN.shape_key_add(name="Dome")
for v, k_ in zip(PAN.data.vertices, sk.data): u, q = (v.co.x - CX + .8) / 1.8, (v.co.z - Z0) / (Z1 - Z0); k_.co.y = Y0 - .13 * max(0.0, math.sin(math.pi * u) * math.sin(math.pi * q)) ** .8
sk.slider_min = -2; sk.slider_max = 2
def dome(t):
    q = t - T_SNAP
    if q < 0: return .85 + .12 * hot(t) - .10 * ease((t - T_COOL) / 1.7) + (.02 * math.sin(t * 60) if t > T_SNAP - .5 else 0)
    return .75 - 1.55 * ease(q / .06) + .30 * math.exp(-q * 5) * math.sin(q * 62)
kd = PAN.data.shape_keys; sk.keyframe_insert("value", frame=1); fcs = _fcs(kd); _fill(fcs.find('key_blocks["Dome"].value'), [dome(t) for t in TS])
ring("Duct ring", (CX + .1, Y0 - .25, 1.96), T_SNAP + .02, .7, GOLD); ring("Boom ring", (CX + .1, Y0 - .3, 1.96), T_BOOM, 1.25, GOLD, gain=8); burst("Duct dust", (CX + .1, Y0 - .02, 2.3), T_SNAP, 50, .010, .5)
boxes("C boxes", [(CX + 1.6, CX + 2.4, 1.0, 1.7, 0, .55), (CX + 1.7, CX + 2.2, 1.1, 1.6, .55, .95)], pbr("dirty_carpet", .8, .0, "Cardboard", .9), .01); grade(bpy.data.materials["Cardboard"], .9, 1.0, (.95, .68, .42))

# =====================================================================================================
# SET D (x = 180): hot water pipe through the studs
# =====================================================================================================
DX = 180.0; PZ, PY_, PR_ = 1.08, .045, .022; STX = [-.92, -.46, 0.0, .46, .92]
def stud(x):
    bm = bmesh.new(); n = 26; R0 = .034; hw = .032
    # front + back faces are plain, the hole runs along x: build the stud as two blocks and a drilled middle block
    add_box(bm, x - hw, x + hw, 0, .125, 0, PZ - .07); add_box(bm, x - hw, x + hw, 0, .125, PZ + .07, 2.3)
    add_box(bm, x - hw, x + hw, .0525, .125, PZ - .07, PZ + .07); mesh_obj("Stud D", bm, M_LUM)
    cut = [(0.0, PZ - .0699), (.0524, PZ - .0699)]
for x in STX: stud(DX + x)
boxes("D plates", [(DX - 3, DX + 3, 0, .125, -.045, 0), (DX - 3, DX + 3, 0, .125, 2.3, 2.345)], M_LUM); boxes("D back board", [(DX - 3, DX + 3, .125, .14, -.2, 2.5)], M_DRY); boxes("D floor", [(DX - 3, DX + 3, -2.5, .0, -.2, -.045)], M_FLR)
boxes("D batts", [(DX + a + .034, DX + a + .426, .03, .12, z0, z1) for a in (-1.38, .92) for z0, z1 in ((0, 2.3),)] + [(DX + a + .034, DX + a + .426, .035, .12, 0, .78) for a in STX[:4]] + [(DX + a + .034, DX + a + .426, .035, .12, 1.42, 2.3) for a in STX[:4]], M_INS, .012); boxes("D side board", [(DX - 3, DX - 1.18, -.016, 0, -.045, 2.345), (DX + 1.30, DX + 3, -.016, 0, -.045, 2.345)], M_DRY)
PYC = .0505; grow = lambda t: .085 * ease((t - T_GROW) / 1.3); PG = empty("Pipe", (0, 0, 0)); jit = lambda t: sum(.004 * math.exp(-(t - q) * 14) * math.sin((t - q) * 90) for q in TICKS if 0 <= t - q < .5)
TICKS = [T_TICK, T_TICK + .32, T_TICK + .64, T_TICK + .96, T_RUB, T_RUB + .3, T_RUB + .6, T_RUB + .9, T_RUB + 1.2, T_RUB + 1.5]
M_PHT = M_COP.copy(); g = G(M_PHT.node_tree); b = bsdf_of(M_PHT); tc = g.N.new("ShaderNodeTexCoord"); sx_ = g.N.new("ShaderNodeSeparateXYZ"); g.L(tc.outputs["Object"], sx_.inputs[0]); fr_ = g.val(lambda t: -2.0 + 4.2 * ease((t - T_PIPE + .15) / 1.5)); b.inputs["Emission Color"].default_value = (1.0, .20, .03, 1); g.L(g.mul(g.smooth(g.sub(fr_, sx_.outputs[0]), 00.0, .35), .42), b.inputs["Emission Strength"])
bm = bmesh.new(); add_cyl(bm, PR_, 2.36, (-.03, PYC, PZ), 32, axis="X"); add_cyl(bm, PR_ * 1.28, .07, (1.13, PYC, PZ), 32, axis="X"); bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=16, radius=PR_ * 1.3, matrix=Matrix.Translation((1.17, PYC, PZ))); add_cyl(bm, PR_ * 1.28, .07, (1.17, PYC, PZ + .045), 32); add_cyl(bm, PR_, 1.3, (1.17, PYC, PZ + .66), 32); add_cyl(bm, PR_, 1.2, (-1.19, PYC, PZ - .6), 32)
HP = mesh_obj("Hot pipe", bm, M_PHT); [setattr(p_, "use_smooth", True) for p_ in HP.data.polygons]; bevel_mod(HP, .002); HP.modifiers.clear(); bake_loc(HP, lambda t: (DX + grow(t) + jit(t), 0, 0))
bm = bmesh.new()
for a in range(28):
    a0, a1 = 2 * math.pi * a / 28, 2 * math.pi * (a + 1) / 28; add_seg(bm, (0, math.cos(a0) * .05, math.sin(a0) * .05), (0, math.cos(a1) * .05, math.sin(a1) * .05), .003, 5)
M_MK, _b = emat("Old end", WHITE, 2.2); MK = box("Old end mark", DX + 1.196, DX + 1.202, .0, .004, PZ - .16, PZ + .20, M_MK); M_BR, _b = emat("Bracket", GOLD, 3.0); BRK_ = box("Growth bar", 0, 1, -.006, -.002, PZ - .125, PZ - .105, M_BR); BRK_.location.x = DX + 1.199; bake_scale(BRK_, lambda t: (max(.001, grow(t)), 1, 1)); EN = box("New end mark", -.003, .003, .0, .004, PZ - .16, PZ + .20, M_BR); bake_loc(EN, lambda t: (DX + 1.199 + grow(t), 0, 0))
for o in (MK, BRK_, EN): windows(o, [(T_GROW, T_RUB - .02)])
bm.free()
for i, q in enumerate(TICKS): x = (STX[i % 4] if q < T_PIPE else STX[2]); ring(f"Tick {i}", (DX + x, -.03, PZ), q, .17 if q < T_PIPE else .11, CYAN if q < T_PIPE else GOLD, dur=.5, n=2, gain=8)
for i, q in enumerate(TICKS[4:]): burst(f"Rub dust {i}", (DX + STX[2] - .034, .02, PZ + .02), q, 26, .0026, .22, .9, .7)

# =====================================================================================================
# SET E (x = 240): the bedroom at night
# =====================================================================================================
EX = 240.0; EY = 3.1; EZ = 2.6; M_EW = pbr("painted_plaster_wall", 0.7, 0.05, "Bedroom wall", 0.8); grade(M_EW, 0.4, 0.95, (0.62, 0.74, 0.92))
box("E floor", EX - 2.1, EX + 2.1, -2.6, EY, -.05, 0, M_FLR); DL, DR, DT = .42, 1.26, 2.08
boxes("E back wall", [(EX - 2.1, EX + DL, EY, EY + .12, 0, EZ), (EX + DR, EX + 2.1, EY, EY + .12, 0, EZ), (EX + DL, EX + DR, EY, EY + .12, DT, EZ)], M_EW); box("E hall", EX - .2, EX + 2.0, EY + 1.2, EY + 1.3, 0, EZ, M_EW); boxes("E right", [(EX + 2.1, EX + 2.2, -2.6, EY, 0, EZ)], M_EW); box("E ceiling", EX - 2.1, EX + 2.1, -2.6, EY, EZ, EZ + .05, M_DRY)
WZ0, WZ1, WY0, WY1 = .95, 2.15, 1.0, 2.2; boxes("E left", [(EX - 2.2, EX - 2.1, -2.6, WY0, 0, EZ), (EX - 2.2, EX - 2.1, WY1, EY, 0, EZ), (EX - 2.2, EX - 2.1, WY0, WY1, 0, WZ0), (EX - 2.2, EX - 2.1, WY0, WY1, WZ1, EZ)], M_EW)
boxes("E window trim", [(EX - 2.12, EX - 2.05, WY0 - .07, WY1 + .07, z - .035, z + .035) for z in (WZ0, WZ1)] + [(EX - 2.12, EX - 2.05, y - .035, y + .035, WZ0, WZ1) for y in (WY0, WY1)] + [(EX - 2.11, EX - 2.08, (WY0 + WY1) / 2 - .015, (WY0 + WY1) / 2 + .015, WZ0, WZ1), (EX - 2.11, EX - 2.08, WY0, WY1, 1.54, 1.57)], M_TRIM, .006)
boxes("E baseboard", [(EX - 2.1, EX + DL - .09, EY - .02, EY, 0, .13), (EX + DR + .09, EX + 2.1, EY - .02, EY, 0, .13)], M_TRIM, .004); boxes("E casing", [(EX + DL - .09, EX + DL, EY - .03, EY + .12, 0, DT + .09), (EX + DR, EX + DR + .09, EY - .03, EY + .12, 0, DT + .09), (EX + DL, EX + DR, EY - .03, EY + .12, DT, DT + .09)], M_TRIM, .005)
DOOR = empty("Door hinge", (EX + DR - .01, EY - .012, 0)); dl = DR - DL - .012; P_ = [(-dl, 0, 0, .04, .012, DT - .008)]; bm = bmesh.new(); add_box(bm, *P_[0]); d1 = mesh_obj("Door", bm, M_TRIM); bevel_mod(d1, .003); d1.parent = DOOR
bm = bmesh.new(); [add_box(bm, -dl + a, -dl + b, -.008, .0, z0, z1) for a, b in ((.10, .38), (.46, .74)) for z0, z1 in ((.18, .95), (1.08, 1.92))]; d2 = mesh_obj("Door panels", bm, M_TRIM); bevel_mod(d2, .007, 2); d2.parent = DOOR; kn = sphere("Knob", .032, M_STL, (-dl + .06, -.05, 1.0), 3); kn.parent = DOOR
swing = pw([(B13, 1.05), (T_DOOR - .1, 1.05), (T_DOOR + .75, .12), (T_STICK - .1, .12)]); bake_rot(DOOR, lambda t: (0, 0, swing(t) + (.035 * math.exp(-(t - T_STICK) * 6) * math.sin((t - T_STICK) * 40) if t > T_STICK else 0) + (.05 * math.exp(-(t - T_DOOR - .75) * 7) * abs(math.sin((t - T_DOOR - .75) * 16)) if t > T_DOOR + .75 else 0)))
M_JAM, _b = emat("Jam", RED, 0); glow_by(M_JAM, lambda t: ease((t - T_DOOR - .6) / .2) * (.7 + .3 * math.sin(t * 12)), (1.0, .12, .04), 5.0); boxes("E jam", [(EX + DL - .002, EX + DL + .34, EY - .05, EY - .03, DT - .004, DT + .012), (EX + DL - .012, EX + DL + .004, EY - .05, EY - .03, DT - .34, DT)], M_JAM)
R_ = random.Random(8); cp_ = [(DL - .09, DT + .09)]
for i in range(15): cp_.append((cp_[-1][0] - R_.uniform(.03, .10), min(EZ - .02, cp_[-1][1] + R_.uniform(-.018, .062))))
M_CK, _b = mat("Crack", (.006, .006, .008), .95); CK = curve_obj("Wall crack", [(EX + x, EY - .001, z) for x, z in cp_], .0075, M_CK); grow_curve(CK, T_CRACK - .1, 1.1); windows(CK, [(T_CRACK - .1, B15)])
br_ = [(cp_[6][0], cp_[6][1])]; [br_.append((br_[-1][0] - R_.uniform(.02, .05), br_[-1][1] - R_.uniform(.03, .09))) for _ in range(6)]; CK2 = curve_obj("Wall crack branch", [(EX + x, EY - .001, z) for x, z in br_], .005, M_CK); grow_curve(CK2, T_CRACK + .5, .7); windows(CK2, [(T_CRACK + .5, B15)])
M_CKG, _b = emat("Crack edge", RED, 0); glow_by(M_CKG, lambda t: .5 + .4 * math.sin(t * 6), (1.0, .16, .05), 1.6); CKG = curve_obj("Crack edge", [(EX + x, EY + .006, z + .004) for x, z in cp_], .017, M_CKG); grow_curve(CKG, T_CRACK, 1.1); windows(CKG, [(T_CRACK, B15)]); no_diffuse(CKG)
boxes("E bed", [(EX - 2.02, EX - .75, -.9, 1.15, .10, .34)], M_OAK, .02); boxes("E mattress", [(EX - 2.0, EX - .77, -.88, 1.12, .34, .56)], M_PIL, .06); DUV = grid_hf("E duvet", EX - 2.03, EX - .70, -.95, .55, .03, lambda x, y: .60 + .035 * MN.noise(Vector((x * 4, y * 3, 2))) - .55 * clamp01((x - EX + .78) / .08) * .7, M_BED); boxes("E pillow", [(EX - 1.9, EX - 1.0, .62, 1.05, .55, .72)], M_PIL, .07); box("E rug", EX - .55, EX + 1.2, -.4, 1.6, 0, .014, M_CARP)
boxes("E frame", [(EX - 1.35, EX - .65, EY - .03, EY, 1.35, 1.95)], M_OAK, .006); boxes("E picture", [(EX - 1.29, EX - .71, EY - .034, EY - .028, 1.41, 1.89)], M_PLB)
PT = (EX - .30, EY - .04, 1.78); ring("One sound", PT, T_ONE + .35, .75, GOLD); ring("Loud crack", PT, T_LOUD, .80, RED, gain=10); ring("Louder", PT, K("louder"), .78, RED, gain=6)
for i, q in enumerate((T_REP, K("coming"), K("same"), K("spot"))): ring(f"Same spot {i}", PT, q, .6, RED, gain=8)
M_SPT, _b = emat("Spot", RED, 0); glow_by(M_SPT, lambda t: 1.0, (1.0, .14, .05), 4.0); SPT = sphere("Same spot dot", .028, M_SPT, PT, 3); windows(SPT, [(T_LOUD, B14)]); ring("Stick ring", (EX + DL + .02, EY - .12, DT - .02), T_STICK, .55, RED); burst("Crack dust", (EX + DL - .1, EY - .02, DT + .1), T_CRACK, 50, .006, .3)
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
ngt = lambda t: 1 - day(t)
for nm, loc, en, rgb, fn in (("Bed lamp", (-2.75, .9, 3.72), 70, (1.0, .58, .24), lamps), ("Bed lamp 2", (-1.4, -.4, 4.6), 26, (1.0, .62, .30), lamps), ("Living lamp", (2.8, 2.2, 1.75), 95, (1.0, .58, .24), lamps), ("Living lamp 2", (1.2, -.3, 2.0), 30, (1.0, .62, .30), lamps), ("Bath lamp", (2.1, 1.2, 4.7), 40, (1.0, .80, .55), lamps),
                             ("Fridge light", (-2.8, .5, 1.4), 16, (.55, .80, 1.0), lambda t: ngt(t) * (0.0 if T_FRIDGE + .3 <= t else 1.0)), ("Basement lamp", (0, .3, -1.25), 170, (.75, .86, 1.0), lambda t: .5 + .5 * lamps(t)), ("Street glow", (5.0, 2.4, 4.3), 260, (1.0, .66, .32), street)):
    _, d_ = plight(nm, loc, 0, rgb, .10); lit(d_, SA, en, fn)
for nm, loc, sz, en, rgb, tg, wins, fn in (
    ("A moon fill", (-6, -9, 9), 5.0, 1500, (.42, .62, 1.0), (0, 1, 3), SA, ngt), ("A attic fill", (0, -4.5, 6.2), 1.8, 620, (.55, .74, 1.0), (0, 1, 6.6), SA, ngt), ("A day fill", (-5, -10, 9), 7.0, 2600, (.85, .93, 1.0), (0, 1, 4), SA, day), ("A dusk", (9, -4, 4), 4.0, 1500, (1.0, .42, .16), (0, 1, 5), SA, dusk),
    ("B key", (BX - 2.6, -4.0, 3.2), 1.6, 520, (1.0, .84, .64), (BX, 0, 0), SB, None), ("B rim", (BX + 3.6, -1.8, 2.4), 1.0, 170, (.38, .62, 1.0), (BX + .6, 0, 0), SB, None), ("B low", (BX + .5, -3.4, -3), 1.4, 60, (.45, .65, 1.0), (BX, 0, 0), SB, None), ("B back", (BX, 1.8, 5), 3, 240, (.20, .40, 1.0), (BX, 3.2, 0), SB, None),
    ("C key", (CX - 2.2, -3.0, 2.3), .9, 200, (1.0, .80, .58), (CX + .2, .3, 1.7), SC, None), ("C cool", (CX + 3.2, -2.6, 1.6), 1.2, 95, (.38, .60, 1.0), (CX, .3, 1.7), SC, None), ("C strip", (CX + .2, -2.2, .5), .5, 60, (.8, .9, 1.0), (CX + .1, .2, 1.9), SC, None),
    ("D key", (DX - 1.3, -1.7, 2.2), .6, 34, (1.0, .84, .66), (DX, .05, 1.05), SD, None), ("D cool", (DX + 1.9, -1.4, 1.2), .7, 24, (.40, .64, 1.0), (DX + .4, .05, 1.05), SD, None),
    ("E fill", (EX + 1.2, -2.3, 2.2), 1.6, 46, (.34, .54, 1.0), (EX, 2.5, 1.2), SE, None), ("E wall", (EX - .9, .2, 1.9), .7, 24, (.50, .70, 1.0), (EX - .1, EY, 1.6), SE, None), ("E hall", (EX + .9, EY + .7, 2.3), .5, 14, (1.0, .60, .28), (EX + .8, EY + .6, 0), SE, None)):
    _, d_ = area(nm, loc, sz, 0, rgb, tg); lit(d_, wins, en, fn)
_, d_ = plight("Burner", (CX - 1.62, .22, 1.02), 0, (.35, .55, 1.0), .05); lit(d_, SC, 9, burn)
_, d_ = plight("Duct heat", (CX + .1, -.6, 1.2), 0, (1.0, .35, .08), .3); lit(d_, SC, 16, hot)
sd_ = bpy.data.lights.new("Moonbeam", "SPOT"); sd_.color = (.52, .72, 1.0); sd_.spot_size = math.radians(34); sd_.spot_blend = .15; sd_.shadow_soft_size = .05; SPO = bpy.data.objects.new("Moonbeam", sd_); scene.collection.objects.link(SPO); SPO.location = (EX - 6.2, 0.6, 4.6); SPO.rotation_euler = (Vector((EX - .2, 1.85, .1)) - SPO.location).to_track_quat("-Z", "Y").to_euler(); lit(sd_, SE, 60000)
su = bpy.data.lights.new("Sun", "SUN"); su.angle = math.radians(1.5); SU = bpy.data.objects.new("Sun", su); scene.collection.objects.link(SU)
bake_rot(SU, lambda t: (math.radians(50 + 30 * ease((t - T_DOWN + .5) / 1.6)), 0, math.radians(-34)) if B5 <= t < T_DOWN + 1.1 else (math.radians(48), 0, math.radians(-40)))
bake_scalar(su, "energy", [(4.2 * day(t) + .75 * ngt(t)) if inwin(t, SA) else 0.0 for t in TS])
for ch_, a_, b_ in ((0, 1.0, .45), (1, .84, .66), (2, .62, 1.0)): bake(su, "color", ch_, [b_ + (a_ - b_) * max(day(t), dusk(t)) for t in TS])
for o_ in scene.objects:
    if o_.type == "LIGHT": o_.visible_camera = False; o_.visible_glossy = o_.name in ("C key", "C cool", "D key", "D cool", "B key", "B rim", "Moonbeam")
wd = bpy.data.worlds.new("World"); scene.world = wd; wd.use_nodes = True; g = G(wd.node_tree); bgn = next(n for n in g.N if n.type == "BACKGROUND")
tc = g.N.new("ShaderNodeTexCoord"); x_ = g.N.new("ShaderNodeSeparateXYZ"); g.L(tc.outputs["Generated"], x_.inputs[0]); up = g.m("MULTIPLY", x_.outputs[2], 1.0, True)
nsky = g.ramp(up, [(0.0, (.05, .10, .22)), (.28, (.014, .036, .11)), (1.0, (.003, .010, .035))]); star = g.mul(g.smooth(g.noise(tc.outputs["Generated"], 620.0, 0.0), .83, .88), 1.3); mxs = g.N.new("ShaderNodeVectorMath"); g.L(nsky, mxs.inputs[0]); g.L(star, mxs.inputs[1])
dsky = g.ramp(up, [(0.0, (.42, .62, .85)), (.35, (.12, .32, .68)), (1.0, (.04, .16, .48))]); ksky = g.ramp(up, [(0.0, (1.0, .34, .08)), (.12, (.62, .20, .16)), (.35, (.14, .10, .26)), (1.0, (.02, .03, .12))])
g.L(g.mixc(g.val(dusk), g.mixc(g.val(day), mxs.outputs[0], dsky), ksky), bgn.inputs["Color"]); bake_socket(wd.node_tree, bgn.inputs["Strength"], [(1.0 if inwin(t, SA) else .10) for t in TS])
if "--no-volume" not in ARGS:
    def haze(name, dims, dens, wins):
        V_ = box(name, *dims, None); mv = bpy.data.materials.new(name); mv.use_nodes = True; mv.node_tree.nodes.clear(); g = G(mv.node_tree); vs_ = g.N.new("ShaderNodeVolumeScatter"); vs_.inputs["Density"].default_value = dens; vs_.inputs["Anisotropy"].default_value = .4; vs_.inputs["Color"].default_value = (.9, .95, 1.0, 1); o_ = g.N.new("ShaderNodeOutputMaterial"); g.L(vs_.outputs[0], o_.inputs["Volume"]); V_.data.materials.append(mv); V_.visible_shadow = False; windows(V_, wins)
    haze("Bedroom air", (EX - 2.09, EX + 2.09, -2.5, EY - .06, .02, EZ - .01), .10, SE); haze("Basement air", (CX - 5, CX + 5, -3.4, 2.1, .02, 2.4), .03, SC)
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
    (0.0, (-2.2, -16.8, 5.4), (0, 0, 3.7), 36, "cut"), (B3 - .02, (-1.4, -15.2, 5.0), (0, 0, 4.0), 36),
    (B3, (BX - 1.1, -6.6, 1.1), (BX + .25, 0, .12), 38, "cut"), (B4 - .02, (BX - .7, -5.6, .9), (BX + .25, 0, .08), 38),
    (B4, (EX + .55, -2.35, 1.45), (EX - .15, 2.4, 1.28), 26, "cut"), (B5 - .02, (EX + .30, -1.35, 1.50), (EX - .20, 2.6, 1.48), 27),
    (B5, (-6.2, -13.5, 9.6), (0, .6, 5.6), 36, "cut"), (B6 - .02, (-5.2, -12.4, 9.0), (0, .6, 5.8), 36), (B7 - .02, (-2.6, -13.2, 7.0), (0, .4, 5.3), 36),
    (B7, (-.9, -2.7, 5.95), (.15, 1.6, 6.85), 24, "cut"), (B8 - .02, (.7, -1.3, 5.75), (.1, 2.6, 6.95), 24),
    (B8, (BX + .9, -5.6, .75), (BX + .35, 0, .05), 38, "cut"), (T_SUD, (BX + .55, -4.2, .55), (BX + .4, 0, .02), 38), (B9 - .02, (BX + .1, -5.4, .9), (BX + .3, 0, .06), 38),
    (B9, (CX - 1.3, -4.3, 1.45), (CX - .8, .3, 1.42), 30, "cut"), (T_OFF + .2, (CX - 1.0, -3.9, 1.45), (CX - .75, .3, 1.45), 30), (T_COOL - .1, (CX - .8, -2.9, 1.55), (CX - .3, .2, 1.70), 30),
    (T_COOL - .08, (CX - 1.55, -.95, 1.72), (CX + .15, .10, 1.93), 27, "cut"), (B10 - .02, (CX - 1.35, -.80, 1.78), (CX + .15, .10, 1.95), 27),
    (B10, (DX - .5, -2.75, 1.32), (DX, .05, 1.10), 33, "cut"), (T_PIPE, (DX - .3, -2.2, 1.28), (DX, .05, 1.08), 33), (T_GROW, (DX + .62, -1.55, 1.22), (DX + .92, .05, 1.10), 34), (T_RUB - .25, (DX + .72, -1.15, 1.17), (DX + 1.06, .05, 1.10), 34),
    (T_RUB - .24, (DX - .34, -.62, 1.20), (DX + .02, .05, 1.08), 36, "cut"), (B11 - .02, (DX - .28, -.52, 1.17), (DX + .01, .05, 1.08), 36),
    (B11, (1.6, -16.4, 4.8), (.3, 0, 3.6), 36, "cut"), (B12 - .02, (.8, -15.2, 5.0), (0, 0, 3.8), 36),
    (B12, (-1.6, -10.6, 6.6), (-.3, 0, 5.5), 36, "cut"), (B13 - .02, (-.6, -9.6, 6.5), (.1, 0, 5.7), 36),
    (B13, (EX + .35, -1.7, 1.5), (EX - .1, 2.6, 1.52), 27, "cut"), (B14 - .02, (EX + .12, .35, 1.62), (EX - .14, EY, 1.72), 28),
    (B14, (EX - .15, .2, 1.72), (EX + .22, EY, 1.98), 28, "cut"), (T_DOOR - .2, (EX - .05, .1, 1.62), (EX + .32, EY, 1.86), 28), (B15 - .02, (EX + .1, .05, 1.5), (EX + .52, EY, 1.66), 28),
    (B15, (-3.4, -13.6, 7.6), (0, 0, 5.4), 36, "cut"), (B16 - .02, (-2.4, -12.0, 7.4), (0, 0, 5.9), 36),
    (B16, (2.6, -14.8, 5.0), (.2, 0, 4.3), 36, "cut"), (B17 - .02, (1.8, -15.4, 5.0), (.1, 0, 4.4), 36), (DUR, (0, -17.6, 5.0), (0, 0, 4.6), 36),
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
def moon_at(l, t_, f_):
    """the moon keeps a fixed place in the frame, left of the ridge and clear of the titles"""
    f = (t_ - l).normalized(); rgt = f.cross(Vector((0, 0, 1))).normalized(); up_ = rgt.cross(f); k = 36.0 / f_
    return tuple(l + (f + rgt * ((.13 - .5) * k * 9 / 16) + up_ * ((.5 - .285) * k)) * 90)
MP = [moon_at(l, q, f_) for l, q, f_ in zip(cam_loc, cam_tgt, cam_lens)]; bake_loc(MO, lambda t: MP[min(len(MP) - 1, max(0, round(t * 30)))])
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
AP_ = {"nail": (BX - .45, 0, .0), "wood": (BX + 1.3, 0, .55), "duct": (CX + .7, Y0, 2.05), "pipe": (DX - .22, PYC, PZ), "end": (DX + 1.2, PYC, PZ + .2), "door": (EX + DL + .02, EY - .04, DT - .05), "spot": PT, "roof": (-2.0, 0, 6.6), "attic": (.0, 0, 6.2)}
def project(p, fr):
    q = cam_rot[fr].to_matrix().transposed() @ (Vector(p) - cam_loc[fr])
    if q.z >= -1e-3: return [-9999, -9999]
    k = cam_lens[fr] / 36.0 * 1920.0; return [round(540 + k * q.x / -q.z, 1), round(960 - k * q.y / -q.z, 1)]
anchors = {k: [project(p, fr) for fr in range(FRAMES)] for k, p in AP_.items()}
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4]}
for i, b in enumerate([0, B2, B3, B4, B5, B6, B7, B8, B9, B10, B11, B12, B13, B14, B15, B16, B17]): events[f"b{i + 1}"] = round(b, 3)
events.update({k[2:].lower(): round(v, 3) for k, v in list(globals().items()) if k.startswith("T_") and isinstance(v, float)}); events["ticks"] = [round(q, 3) for q in TICKS]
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
