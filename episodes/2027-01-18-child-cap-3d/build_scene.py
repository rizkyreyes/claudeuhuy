# Child-resistant cap (3d-148). 1 unit = 1 cm. Sets: A bottle with two caps (0), T test table (100), H shelf (200).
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
random.seed(148)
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
assert len(S_) == 34, len(S_)
K = lambda word, i, k=0: [t for n, t in WS if n == word and t >= S_[i] - 1e-3][k]
T_CLICKING, T_TWO, T_INSIDE, T_LOOSE, T_TEETH, T_TABS, T_SLIDE, T_DROP, T_PUSH, T_LOCK, T_ONE, T_OFF = K("clicks", 1), K("two", 8), K("inside", 9), K("loose", 10), K("teeth", 13), K("little", 13), K("slide", 14), K("drop", 14), K("push", 18), K("lock", 19), K("become", 19), K("off", 20)
T_TURN, T_CATCH, T_FIVE, T_HOW, T_BITE, T_MORE, T_EIGHTY, T_SOME, T_HIGH = K("turn", 22), K("catch", 22), K("five", 24), K("shows", 25), K("teeth", 26), K("five", 27), K("eighty", 29), K("some", 30), K("put", 31)
C2 = 1.75; TO = S_[30] - .30; XT, XH = 100.0, 200.0
WH = [(0, C2), (S_[31], DUR)]; WK = [(S_[4], S_[7])]; WT0 = [(S_[23], S_[31])]; WT = WT0 + WK; WA = [(C2, S_[4]), (S_[7], S_[23])]; WG = [(C2, S_[4])]; WC = [(S_[11], S_[20]), (S_[21], S_[23])]; WS1 = [(S_[7], S_[11]), (S_[20], S_[21])]
seg_on = lambda t, a, b, k=.25: ease((t - a) / k) * (1 - ease((t - b + .12) / .12)) if a <= t < b else 0.0
lerp = lambda a, b, p: a + (b - a) * p
CUTS_ = sorted({a for W_ in (WH, WT, WA) for a, b in W_ if a > 0} | {S_[1], S_[2], S_[5], S_[7], S_[28], S_[9], S_[11], S_[12], T_TABS - .1, S_[14], S_[18], S_[20], S_[21], S_[22], S_[24], S_[25], S_[26], S_[27], S_[29], S_[30], S_[32]}); next_cut = lambda t: min([c for c in CUTS_ if c > t + .02] + [DUR])
# teeth: 12 pitches; the lower half of every tooth is straight, the upper half is a ramp
NT, PT = 12, 2 * math.pi / 12; HT_, HL, WI, WO = .42, .24, .46, .42; Zi = 7.55; GAP, GPR = .70, .42
Hin = lambda u: HL + (HT_ - HL) * u / WI if 0 <= u < WI else 0.0
Dsh = lambda v: HT_ - (HT_ - HL) * v / WO if 0 <= v < WO else 0.0
def contact(phi):
    f = phi % 1.0; m_ = 0.0
    for k in range(161):
        u = k / 160
        for v in (u - f, u - f + 1): m_ = max(m_, Hin(u) + Dsh(v)) if Hin(u) and Dsh(v) else m_
    return m_
CT_ = [contact(k / 400) for k in range(401)]
R0_ = [.32]
while R0_[-1] < S_[3] + 1.3: R0_.append(R0_[-1] + (.30 if R0_[-1] < C2 else .44 if R0_[-1] < S_[1] else .32 if R0_[-1] < S_[2] else .62))
RUNS = [(0.0, R0_), (S_[11], [S_[11] + .9 + .62 * i for i in range(4) if S_[11] + .9 + .62 * i < S_[12] - .2]), (S_[14], [S_[14] + 1.25, T_DROP + .10, S_[15] + .12, S_[16] + .12, S_[17] + .12])]
CLK = [q for _, r_ in RUNS for q in r_]; CLK_H = [DUR - 1.35, DUR - .75]
def Kp(t):
    """shell turn against the inner cap, in tooth pitches; it drops off a ramp at n + .46"""
    if t >= S_[22]: return .50 - .04 * ease((t - S_[22] - .25) / .3)
    if t >= S_[18]: return .50 + .08 * ease((t - S_[19] - .1) / .35) if t < S_[21] else .50
    n = 0; v = .50
    for a, r_ in RUNS:
        p_ = None
        for q in r_:
            s0 = p_ if p_ is not None else max(a, q - min(.9, .30 if a == 0 else .9)); n += 1
            if t < s0: return v
            v0 = v if p_ is None else v
            if t < q: return v0 + (n + .4599 - v0) * (t - s0) / (q - s0)
            v = n + .4601; p_ = q
        if r_ and t < r_[-1] + .2: return v + .04 * (t - r_[-1]) / .2
        v = math.floor(v) + .50
    return v
KPT = {round(t, 4): Kp(t) for t in TS}; KP = lambda t: KPT.get(round(t, 4), Kp(t))
push = lambda t: ease((t - T_PUSH - .02) / .40) if t < S_[21] else 0.0
def gap(t): f = KP(t) % 1.0; g0 = GAP - (GAP - GPR) * push(t); return max(g0, CT_[int(f * 400)]) if push(t) < .02 else g0
exs = lambda t: pw([(S_[7] + .15, 0), (T_TWO + .30, 3.7), (T_LOOSE - .55, 3.7), (T_LOOSE + .15, 1.5), (S_[11] + .05, 1.5), (S_[11] + .65, 0)])(t)
exi = lambda t: pw([(S_[7] + .25, 0), (T_TWO + .35, 1.9), (T_INSIDE - .05, 1.9), (T_INSIDE + 1.0, 0)])(t)
def scr(t):
    """turns of the inner cap on the thread (+ = open)"""
    if t < S_[7] + .25: return 0.0
    if t < S_[11]: return exi(t) / 1.9 * 1.4
    if t < S_[19]: return 0.0
    if t < S_[20]: return .16 * ease((t - T_ONE + .1) / .9)
    if t < S_[21]: return .16 + 1.0 * ease((t - S_[20]) / .8)
    if t < S_[22]: return .85
    return .85 * (1 - ease((t - S_[22] - .45) / (S_[23] - S_[22] - .8)))
offz = lambda t: 4.6 * ease((t - T_OFF + .15) / .65) if S_[20] <= t < S_[21] else 0.0
RISE = .42; iz = lambda t: exi(t) if t < S_[11] else scr(t) * RISE + offz(t); ir = lambda t: 2 * math.pi * scr(t); srot = lambda t: ir(t) + KP(t) * PT + (-1.9 * ease((t - S_[10]) / 1.9) * 2 if S_[10] <= t < S_[11] else 0.0)
flash = lambda t, L_=None: max([math.exp(-(t - q) / .10) for q in (L_ or CLK) if q <= t] + [0.0])

# ---------- materials ----------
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
M_DUST, _b = mat("Dust", (.8, .7, .55), .9); M_RAW = M_DUST; M_SH = plastic("Shell plastic", (.80, .79, .75), .36, .12); M_IN = plastic("Inner plastic", (.035, .30, .36), .34); M_TS = plastic("Shell teeth", (.95, .48, .06), .32); M_TI = plastic("Inner teeth", (.05, .50, .58), .32); M_TB = plastic("Spring tab", (.86, .16, .06), .34)
M_GH, _b = mat("Ghost shell", (.75, .82, .86), .12, alpha=.17); coat(M_GH, .8, .05); M_CUT = plastic("Cut white", (.92, .90, .84), .55, 0, .02); M_CIN = plastic("Cut teal", (.09, .52, .60), .5, 0, .02); M_CAM_, _b = mat("Cut amber", (.95, .42, .08), .35)
M_AMB, _b = mat("Amber", (1.0, .60, .24), .05); _b.inputs["Transmission Weight"].default_value = .92; _b.inputs["IOR"].default_value = 1.12; coat(M_AMB, .5, .03)
M_PIL, _b = mat("Pill white", (.86, .84, .78), .35); coat(M_PIL, .4, .1); M_PIB, _b = mat("Pill blue", (.10, .34, .55), .35); coat(M_PIB, .4, .1)
M_TBL, _b = mat("Polished table", (.020, .014, .012), .20); coat(M_TBL, 1.0, .03); M_WD = pbr("wood_floor", .035, 0, "Bench wood", 1.1); fix_rough(M_WD, .10, .28); M_SHW = pbr("rough_wood", .055, 0, "Shelf wood", 1.5); grade(M_SHW, .9, .8, (1.0, .74, .50)); turn(M_SHW, (0, math.pi / 2, 0)); M_GLS, _b = mat("Clear glass", (.55, .68, .74), .03, alpha=.16); coat(M_GLS, 1.0, .02); M_SND, _b = mat("Sand", (.95, .60, .20), .8); M_BRS, _b = mat("Brass", (.80, .52, .20), .25, .9)
M_GO, _b = emat("Gold line", (1.0, .58, .12), 3.2); M_CY, _b = emat("Cyan line", (.22, .80, 1.0), 3.2); M_RD, _b = emat("Red line", (1.0, .10, .04), 3.0); M_CER, _b = mat("Ceramic", (.20, .30, .33), .25); coat(M_CER, .8, .05); M_CE2, _b = mat("Ceramic 2", (.42, .17, .09), .3); coat(M_CE2, .7, .08); M_TWL, _b = mat("Cloth", (.46, .40, .32), .95); noise_bump(M_TWL, 6.0, .5)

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
# the bottle and its two caps
# =====================================================================================================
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
def teeth(name, fn, wd, r0, r1, up, m_, z0, n=NT, cut=None):
    """ring of n teeth; fn(u) is the height over a pitch"""
    bm = bmesh.new(); st = 5; sg = 1 if up else -1
    for k in range(n):
        rg = []
        for r_ in (r0, r1): bt = [bm.verts.new((r_ * math.cos((k + wd * i / st) * PT), r_ * math.sin((k + wd * i / st) * PT), z0 - sg * .03)) for i in range(st + 1)]; tp = [bm.verts.new((r_ * math.cos((k + wd * i / st) * PT), r_ * math.sin((k + wd * i / st) * PT), z0 + sg * fn(min(wd * i / st, wd - 1e-6)))) for i in range(st + 1)]; rg.append((bt, tp))
        (b0, t0_), (b1, t1_) = rg
        for i in range(st):
            for f in ((b0[i], b0[i + 1], t0_[i + 1], t0_[i]), (b1[i + 1], b1[i], t1_[i], t1_[i + 1]), (t0_[i], t0_[i + 1], t1_[i + 1], t1_[i]), (b0[i + 1], b0[i], b1[i], b1[i + 1])): bm.faces.new(f)
        bm.faces.new((b0[0], t0_[0], t1_[0], b1[0])); bm.faces.new((t0_[-1], b0[-1], b1[-1], t1_[-1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return mesh_obj(name, bm, [m_] + ([cut] if cut else []))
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
RIB = lambda a, r_, z: (.050 * max(0.0, math.cos(60 * a)) ** .6 if r_ > 2.25 and -2.25 < z < -.02 else 0.0)
P_SH = [(0, .20), (2.02, .20), (2.18, .16), (2.27, .06), (2.28, -.03), (2.28, -.12), (2.28, -2.18), (2.28, -2.26), (2.30, -2.30), (2.30, -2.40), (2.02, -2.40), (2.02, -2.28), (2.08, -2.20), (2.08, -.06), (2.02, 0), (0, 0)]
P_IN = [(0, 0), (1.90, 0), (1.98, -.08), (1.98, -1.58), (1.74, -1.58), (1.74, -.18), (0, -.18)]
P_BT = [(0, 0), (1.86, 0), (2.02, .08), (2.08, .25), (2.08, 5.15), (2.00, 5.45), (1.72, 5.70), (1.60, 5.84), (1.60, 7.33), (1.46, 7.33), (1.46, 5.80), (1.60, 5.60), (1.86, 5.36), (1.95, 5.10), (1.95, .30), (1.86, .16), (0, .14)]
def tabs(name, m_, cut=None):
    bm = bmesh.new()
    for a0 in (4, 138, 184, 318):
        rows = []
        for i in range(41):
            s = i / 40; a = math.radians(a0) + .66 * s; z = s ** 1.25; q = .10
            rows.append([bm.verts.new((r_ * math.cos(a), r_ * math.sin(a), max(.001, z - dz))) for r_, dz in ((.42, 0), (.98, 0), (.98, q), (.42, q))])
        for A, B in zip(rows[:-1], rows[1:]):
            for j in range(4): bm.faces.new((A[j], A[(j + 1) % 4], B[(j + 1) % 4], B[j]))
        bm.faces.new(rows[0]); bm.faces.new(rows[-1][::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); o = mesh_obj(name, bm, [m_] + ([cut] if cut else []))
    for p in o.data.polygons: p.use_smooth = True
    try: o.data.set_sharp_from_angle(angle=math.radians(40))
    except Exception: pass
    return o
def half(o, cutter):
    md = o.modifiers.new("Half", "BOOLEAN"); md.operation = "DIFFERENCE"; md.solver = "EXACT"; md.object = cutter
    try: md.material_mode = "INDEX"
    except Exception: pass
    return o
E_S, E_I, E_T = empty("Shell rig"), empty("Inner rig"), empty("Tab rig"); bake_loc(E_I, lambda t: (0, 0, Zi + iz(t))); bake_rot(E_I, lambda t: (0, 0, ir(t))); bake_loc(E_S, lambda t: (0, 0, Zi + iz(t) + gap(t) + exs(t) - (exi(t) if t < S_[11] else 0))); bake_rot(E_S, lambda t: (0, 0, srot(t))); bake_loc(E_T, lambda t: (0, 0, Zi + iz(t))); bake_rot(E_T, lambda t: (0, 0, ir(t))); bake_scale(E_T, lambda t: (1, 1, min(gap(t), GAP + .03)))
CUTR = box("Half cutter", -8, 8, -9, 0, 5.05, 22, M_CUT); CUTR.hide_render = True; CUTR.hide_viewport = True; CUTB = box("Half cutter low", -8, 8, -9, 0, 5.05, 9, M_CAM_); CUTB.hide_render = True; CUTB.hide_viewport = True
def part(o, par, wins, cut=False, cutter=None):
    if par: adopt(par, o)
    if cut: half(o, cutter or CUTR)
    windows(o, wins); return o
W_OP = WS1; ALLA = WA
part(lathe("Shell", P_SH, M_SH, 480, rib=RIB), E_S, W_OP); part(lathe("Shell ghost", P_SH, M_GH, 480, rib=RIB), E_S, WG); part(lathe("Shell cut", P_SH, M_SH, 480, rib=RIB, cut=M_CUT), E_S, WC, True)
for tg, wn, ct in (("", WG + W_OP, False), (" cut", WC, True)):
    part(teeth("Shell teeth" + tg, Dsh, WO, 1.30, 1.86, False, M_TS, 0, cut=M_TS), E_S, wn, ct); part(lathe("Inner cap" + tg, P_IN, M_IN, 160, cut=M_CIN), E_I, wn, ct); part(teeth("Inner teeth" + tg, Hin, WI, 1.30, 1.86, True, M_TI, 0, cut=M_TI), E_I, wn, ct); part(tabs("Spring tabs" + tg, M_TB, M_TB), E_T, wn, ct)
    part(lathe("Bottle" + tg, P_BT, M_AMB, 96, cut=M_CAM_), None, wn, ct, CUTB); h_ = helix("Bottle thread" + tg, 1.60, .085, 6.05, 2.4, RISE, M_AMB if not ct else M_CAM_)
    if ct:
        bm = bmesh.new(); bm.from_mesh(h_.data); g_ = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, 0), plane_no=(0, -1, 0), clear_outer=True); bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary]); bm.to_mesh(h_.data); bm.free()
    part(h_, None, wn)
glow_by(M_TS, lambda t: seg_on(t, T_TEETH - .2, T_TABS, .3) * .5 + flash(t) * .9 * (1 if t >= S_[11] else .35) + seg_on(t, S_[19], S_[20], .2) * .55 + seg_on(t, T_CATCH - .1, S_[23], .2) * .55, (1.0, .50, .08), 1.0); glow_by(M_TI, lambda t: seg_on(t, T_TEETH - .2, T_TABS, .3) * .45 + seg_on(t, S_[19], S_[20], .2) * .5 + seg_on(t, T_CATCH - .1, S_[23], .2) * .5, (.10, .75, 1.0), 1.0); glow_by(M_TB, lambda t: seg_on(t, T_TABS - .1, S_[14], .25) * .9 + seg_on(t, T_PUSH, S_[19], .2) * .4, (1.0, .18, .05), 1.0); glow_by(M_IN, lambda t: seg_on(t, T_INSIDE, S_[10], .3) * .16, (.10, .70, 1.0), 1.0)
# pills: random capsules and tablets, stacked in layers
bm = bmesh.new(); add_cyl(bm, .24, .36, (0, 0, 0), 20); o = mesh_obj("Tablet", bm, M_PIL); bevel_mod(o, .08, 3); PL1 = src(o)
def capsule(name, m1, m2):
    pr = [(0, -.42)] + [(.17 * math.sin(a), -.25 - .17 * math.cos(a)) for a in (math.pi * k / 12 for k in range(1, 7))] + [(.17, 0), (.18, 0)] + [(.18 * math.sin(a), .24 - .18 * math.cos(a)) for a in (math.pi * k / 12 for k in range(6, 12))] + [(0, .42)]
    o = lathe(name, pr, m1, 20, cut=m2)
    for p in o.data.polygons: p.material_index = 1 if p.center.z > 0 else 0
    return src(o)
PL2 = capsule("Capsule", M_PIL, M_PIB)
def pills(tag, loc, wins, n=64, seed=1):
    R1 = random.Random(seed); P, Q = [], []
    for i in range(n): r_ = 1.52 * math.sqrt(R1.random()); a = R1.uniform(0, 6.28); P.append((loc[0] + r_ * math.cos(a), loc[1] + r_ * math.sin(a), loc[2] + .42 + 2.3 * i / n)); Q.append((R1.uniform(0, 3.1), R1.uniform(0, 3.1), R1.uniform(0, 6.2)))
    for k, S1 in enumerate((PL1, PL2)): o = instances(f"{tag} pills {k}", P[k::2], S1, Q[k::2]); windows(o, wins)
pills("A", (0, 0, 0), WA)
# click light: a thin ring between the caps
M_FL = emat("Click ring", (1.0, .62, .16), 1.0)[0]; glow_by(M_FL, lambda t: flash(t), (1.0, .60, .14), 9.0); o = no_diffuse(curve_obj("Click ring", [(1.92 * math.cos(a), 1.92 * math.sin(a), 0) for a in (2 * math.pi * k / 96 for k in range(96))], .016, M_FL, closed=True)); adopt(E_I, o); o.location.z = .30; windows(o, WG)
for q in CLK:
    if q >= S_[11]: burst("Click spark", (0, 1.34, Zi + .42), q, 16, .010, .55, dirv=(-1, -.5, .8), inst=src(sphere("Spark", 1.0, M_GO, sub=1)))
# arrows
def arrow(name, L_, r_, m_, wins, tip=None):
    bm = bmesh.new(); add_cyl(bm, r_, L_, (0, 0, L_ / 2 + r_ * 3), 24); add_cyl(bm, .001, r_ * 3.4, (0, 0, r_ * 1.7), 32, 0, r_ * 2.3); o = no_diffuse(mesh_obj(name, bm, m_)); windows(o, wins); return o
def arc_arrow(name, R0_, z, a0, a1, th, m_, wins, par=None, sgn=1):
    pts = [(R0_ * math.cos(a0 + (a1 - a0) * i / 40), R0_ * math.sin(a0 + (a1 - a0) * i / 40), 0) for i in range(41)]; o = no_diffuse(curve_obj(name, pts, th, m_)); a = a1; d = 1 if a1 > a0 else -1; bm = bmesh.new(); p0 = Vector((R0_ * math.cos(a), R0_ * math.sin(a), 0)); dr = Vector((-math.sin(a) * d, math.cos(a) * d, 0)); rot = dr.to_track_quat("Z", "Y").to_matrix().to_4x4(); bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=th * 3.4, radius2=.001, depth=th * 7, matrix=Matrix.Translation(p0 + dr * th * 3) @ rot); h = no_diffuse(mesh_obj(name + " tip", bm, m_)); E0 = empty(name + " rig", (0, 0, z)); adopt(E0, o, h); windows(o, wins); windows(h, wins); return E0
bake_rot(arc_arrow("Turn", 2.85, 8.25, -2.7, -.9, .045, M_GO, [(C2, S_[7])]), lambda t: (0, 0, .55 * (t % 1.2) / 1.2)); e = arc_arrow("Turn open", 3.0, 7.4, -2.5, -.9, .05, M_GO, [(S_[20], S_[21])]); bake_rot(e, lambda t: (0, 0, .5 * ease((t - S_[20]) / 1.2))); bake_loc(e, lambda t: (0, 0, 7.4 + iz(t))); e = arc_arrow("Turn close", 1.5, 9.4, -.2, -2.9, .05, M_CY, [(S_[21] + .3, S_[22])]); bake_rot(e, lambda t: (0, 0, -.5 * (t - S_[21]))); bake_loc(e, lambda t: (0, 0, 9.15 + iz(t)))
for x in (-1.0, 1.0): ar = arrow("Push arrow", .95, .13, M_GO, [(S_[18], S_[20])]); bake_loc(ar, lambda t, x=x: (x, .55, Zi + iz(t) + gap(t) + .30 + .45 * (1 - ease((t - S_[18]) / .35)) + .10 * abs(math.sin(t * 5))))
box("Table A", -60, 60, -60, 60, -1, 0, M_TBL)

# =====================================================================================================
# whole bottles for the test table and the shelf (linked copies)
# =====================================================================================================
Z_S = Zi + GAP; ZERO = [(S_[23], DUR), (0, C2)]
MS = {"b": lathe("m bottle", P_BT, M_AMB, 96), "h": helix("m thread", 1.60, .085, 6.05, 2.4, RISE, M_AMB), "i": lathe("m inner", P_IN, M_IN, 160), "s": lathe("m shell", P_SH, M_SH, 480, rib=RIB)}
for o in MS.values(): src(o)
def whole(tag, wins, seed=1, npill=56):
    """bottle rig and cap rig (shell + inner cap)"""
    RB, RC_ = empty(tag + " bottle"), empty(tag + " cap"); adopt(RB, RC_)
    for k in "bhis":
        o = bpy.data.objects.new(f"{tag} {k}", MS[k].data); CL.objects.link(o); adopt(RC_ if k in "is" else RB, o); windows(o, wins)
        if k == "i": o.location.z = Zi
        if k == "s": o.location.z = Z_S
    R1 = random.Random(seed)
    for k, S1 in enumerate((PL1, PL2)):
        P, Q = [], []
        for i in range(npill // 2): r_ = 1.52 * math.sqrt(R1.random()); a = R1.uniform(0, 6.28); P.append((r_ * math.cos(a), r_ * math.sin(a), .42 + 2.3 * i / (npill // 2))); Q.append((R1.uniform(0, 3.1), R1.uniform(0, 3.1), R1.uniform(0, 6.2)))
        o = instances(f"{tag} pills {k}", P, S1, Q); adopt(RB, o); windows(o, wins)
    return RB, RC_

# ---------- T: test table ----------
W1, W2, W3, W4 = [(S_[23], S_[25]), (S_[27], S_[28])], [(S_[25], S_[26])], [(S_[26], S_[27])], [(S_[28], S_[31])]
box("Table T", XT - 40, XT + 40, -30, 60, -1.2, 0, M_WD)
RB, RC_ = whole("Test", W1 + W2 + W3 + WK, 3); hop = lambda t: .0 if t < S_[24] else (.10 * abs(math.sin(t * 11)) * seg_on(t, S_[24] + .3, S_[25], .3))
bx = lambda t: (XT - 1.45, 0) if t >= S_[27] or S_[23] <= t < S_[25] else (XT, 0); bake_loc(RB, lambda t: (*bx(t), 0)); bake_rot(RB, lambda t: (0, 0, .25 * math.sin(t * 3.1) if t < S_[25] else 0)); W2O = lambda t: ease((t - T_HOW - .25) / .75) if S_[25] <= t < S_[26] else 0.0
bake_loc(RC_, lambda t: (0, 0, 2.6 * ease((t - T_HOW - .55) / .6) * (1 if S_[25] <= t < S_[26] else 0))); bake_rot(RC_, lambda t: (0, 0, 5.0 * W2O(t) if S_[25] <= t < S_[26] else (math.floor((t - S_[24]) / .32) * PT + PT * ease(((t - S_[24]) % .32) / .2) if S_[24] < t < S_[25] else 0)))
sh_ = next(o for o in RC_.children if o.name.endswith(" s")); bake_loc(sh_, lambda t: (0, 0, Z_S - .28 * (ease((t - S_[25] - .05) / .22) if S_[25] <= t < S_[26] else 0)))
ar = arrow("Demo push", .95, .13, M_GO, [(S_[25], T_HOW + .35)]); bake_loc(ar, lambda t: (XT, -.2, 8.8 + .5 * (1 - ease((t - S_[25]) / .3)))); e = arc_arrow("Demo turn", 2.8, 7.6, -2.6, -.8, .05, M_GO, [(T_HOW + .1, S_[26])]); bake_loc(e, lambda t: (XT, 0, 7.6 + 2.6 * ease((t - T_HOW - .55) / .6))); bake_rot(e, lambda t: (0, 0, 1.2 * W2O(t)))
# bite marks: two arcs of small dents
M_DNT, _b = emat("Dent", (1.0, .16, .05), 1.0); glow_by(M_DNT, lambda t: ease((t - T_BITE + .25) / .2) * 1.0, (1.0, .14, .04), 1.5); DN = src(sphere("Dent src", 1.0, M_DNT, sub=3)); P, Q, S1 = [], [], []
for zz, sg in ((-.42, 1), (-1.52, -1)):
    for k in range(7): a = -math.pi / 2 + (k - 3) * .155; z = Z_S + zz - sg * .035 * (k - 3) ** 2; P.append((XT + 2.31 * math.cos(a), 2.31 * math.sin(a), z)); Q.append((0, 0, a)); S1.append((.045, .15, .12))
o = instances("Bite marks", P, DN, Q, S1, lambda t: ease((t - T_BITE + .30) / .35), [abs((k % 7) - 3) / 8 for k in range(14)]); windows(o, W3)
# hourglass
HX_, HR = XT + 3.35, 1.55; EH = empty("Hourglass", (HX_, 1.2, 0)); PG_ = [(1.32, 0.02), (1.40, .5), (1.36, 1.5), (1.05, 2.5), (.45, 3.25), (.13, 3.6), (.13, 3.8), (.45, 4.15), (1.05, 4.9), (1.36, 5.9), (1.40, 6.9), (1.32, 7.38)]
q = [lathe("Hourglass glass", PG_, M_GLS, 64)] + [cyl("Hourglass plate", HR + .18, .30, (0, 0, z), M_BRS, 64) for z in (-.14, 7.54)] + [cyl("Hourglass post", .09, 7.4, (1.5 * math.cos(a), 1.5 * math.sin(a), 3.7), M_BRS, 16) for a in (.5, 2.6, 4.7)]; PV = empty("Hourglass pivot", (0, 0, 4.0)); adopt(EH, PV)
for o in q: o.location.z -= 3.7; windows(o, W1)
adopt(PV, *q); sd_lo = lathe("Sand low", [(0, 0), (1.26, 0), (1.33, .5), (1.28, 1.35), (.7, 1.75), (0, 2.05)], M_SND, 48); sd_hi = lathe("Sand high", [(0, 0), (.10, .02), (.38, .38), (.98, 1.12), (1.27, 2.05), (0, 1.85)], M_SND, 48); sd_fl = lathe("Sand turned", [(0, 0), (1.26, 0), (1.33, -.5), (1.28, -1.35), (.7, -1.75), (0, -2.05)], M_SND, 48); st_ = cyl("Sand stream", .045, 3.0, (0, 0, -1.6), M_SND, 10)
FL1, FL2 = T_FIVE - .55, S_[27] + .02; flp = lambda t: math.pi * (ease((t - FL1) / .45) if t < S_[25] else ease((t - FL2) / .40)); bake_rot(PV, lambda t: (flp(t), 0, 0)); bake_loc(PV, lambda t: (0, 0, 4.0 + .6 * abs(math.sin(flp(t)))))
run = lambda t: clamp01((t - FL1 - .45) / 5.5) if t < S_[25] else clamp01((t - FL2 - .40) / 5.5); up_w = [(FL1 + .45, S_[25]), (FL2 + .40, S_[28])]; adopt(EH, sd_lo, sd_hi, st_); sd_lo.location.z = .32; bake_scale(sd_lo, lambda t: (1, 1, max(.02, run(t) * .95 + .03))); sd_hi.location.z = 4.12; bake_scale(sd_hi, lambda t: (lambda k: (k, k, k))((1 - run(t)) ** .4)); st_.location.z = 3.9; [windows(o, up_w) for o in (sd_lo, sd_hi, st_)]; adopt(PV, sd_fl); sd_fl.location.z = -3.68; sd_fl.rotation_euler = (math.pi, 0, 0); windows(sd_fl, [(S_[23], FL1 + .45), (S_[27], FL2 + .40)])
# rows of bottles behind the test
for k in "bis":
    o = instances(f"Row {k}", [(XT + x, y, {"b": 0, "i": Zi, "s": Z_S}[k]) for x, y in [(-12 + 5.6 * i, 13 + 6 * j) for i in range(5) for j in range(3)]], MS[k], [(0, 0, R0) for R0 in [random.Random(i).uniform(0, 6) for i in range(15)]]); windows(o, W1 + W2 + W3 + WK)
# ten bottles, two of them open
TEN = [(XT + sx * 2.75, -4 + 5.5 * j) for j in range(5) for sx in (-1, 1)]; OPN = {4, 5}
for i, (x, y) in enumerate(TEN):
    B, C1 = whole(f"Ten {i}", W4, 20 + i, 30); B.location = (x, y, 0)
    if i in OPN: bake_loc(C1, lambda t, i=i: (0, 0, 3.4 * ease((t - TO - .25 - .12 * (i - 4)) / .7) + .15 * math.sin(t * 3 + i) * ease((t - TO - .85) / .5))); bake_rot(C1, lambda t, i=i: (0, 0, 4.5 * ease((t - TO - .05 * i) / .8)))
    m_ = M_GO if i in OPN else M_CY; o = no_diffuse(curve_obj("Result ring", [(x + 2.42 * math.cos(a), y + 2.42 * math.sin(a), 5.45) for a in (2 * math.pi * k / 64 for k in range(64))], .055, m_, closed=True)); windows(o, [((TO if i in OPN else T_EIGHTY + .05 * i), S_[31])])

def ell(n_, loc, s_, m_): o = sphere(n_, 1.0, m_, loc, sub=3); o.scale = s_; return o
# small hands: only their shadows are seen
dk = lambda t: ease((t - S_[6] - .05) / .7)
for sx in (-1, 1):
    HE = empty("Hand rig"); bake_loc(HE, lambda t, sx=sx: (XT + sx * (pw([(S_[4], 9.2), (S_[4] + 1.5, 6.1), (S_[5] - .2, 5.2), (S_[6] + .2, 4.4)])(t)), pw([(S_[4], -8.0), (S_[5] - .1, -7.0), (S_[6], -5.4)])(t) + .7 * sx + .25 * math.sin(t * 2.3 + sx), 11.0)); bake_rot(HE, lambda t, sx=sx: (0, 0, (0 if sx < 0 else math.pi) + .08 * math.sin(t * 2.9 + sx) - sx * .12)); q = [ell("Hand palm", (-1.2, 0, 0), (2.0, 1.75, .5), M_DUST)]
    for (x0, y0), (x1, y1), r_ in (((.2, 1.15), (3.0, 1.75), .40), ((.4, .40), (3.6, .55), .42), ((.4, -.35), (3.4, -.60), .41), ((.1, -1.1), (2.6, -1.65), .36), ((-1.6, 1.3), (.6, 3.0), .44)): q += [curve_obj("Hand finger", [(x0, y0, 0), ((x0 + x1) / 2, (y0 + y1) / 2 + .05, .1), (x1, y1, 0)], r_, M_DUST), ell("Hand tip", (x1, y1, 0), (r_, r_, r_), M_DUST)]
    q.append(ell("Hand wrist", (-4.6, 0, 0), (3.2, 1.15, .6), M_DUST)); adopt(HE, *q)
    for o in q: o.visible_camera = False; o.visible_glossy = False; o.visible_diffuse = False; o.visible_transmission = False; windows(o, WK)

# ---------- H: the high shelf ----------
SHZ = 0.0; box("Shelf top", XH - 26, XH + 26, -4.4, 9, -1.3, 0, M_SHW, bevel=.12); box("Shelf low", XH - 26, XH + 26, -4.4, 9, -22.3, -21, M_SHW, bevel=.12); box("Back H", XH - 30, XH + 30, 9, 10, -60, 40, M_SHW); box("Shelf over", XH - 26, XH + 26, -4.4, 9, 20, 21.3, M_SHW, bevel=.12)
HB, HC = whole("Home", WH, 7); up_ = lambda t: ease((t - T_HIGH + .25) / .75) if t >= S_[31] else 1.0; bake_loc(HB, lambda t: (XH, -6.5 * math.sin(math.pi * up_(t)) * (1 if up_(t) < 1 else 0), -21 * (1 - up_(t)))); bake_rot(HB, lambda t: (0, 0, .25 * (t - DUR) if t > S_[31] else .25 * t))
KH = lambda t: (lambda n, f: n + min(1.0, f / .26))(len([q for q in CLK if q <= t]), 0) if t < C2 else 0.0
def hk(t):
    L_ = [q for q in CLK if q < C2 + .3] if t < C2 else CLK_H; n = 0; p0 = L_[0] - .30
    for q in L_:
        if t < q: return (n + clamp01((t - p0) / (q - p0)), clamp01((t - p0) / (q - p0)))
        n += 1; p0 = q
    return (n, 0.0)
hs = next(o for o in HC.children if o.name.endswith(" s")); bake_rot(hs, lambda t: (0, 0, hk(t)[0] * PT)); bake_loc(hs, lambda t: (0, 0, Z_S + .14 * hk(t)[1] ** 2)); M_FH = emat("Click ring H", (1.0, .62, .16), 1.0)[0]; glow_by(M_FH, lambda t: flash(t) if t < C2 else flash(t, CLK_H), (1.0, .60, .14), 7.0); o = no_diffuse(curve_obj("Click ring H", [(2.12 * math.cos(a), 2.12 * math.sin(a), 5.76) for a in (2 * math.pi * k / 96 for k in range(96))], .03, M_FH, closed=True)); adopt(HB, o); windows(o, WH)
for x, y, r_, h, m_ in ((-8.6, 3.2, 2.5, 6.6, M_CER), (-13.5, 1.0, 2.0, 4.6, M_CE2), (8.4, 4.0, 2.2, 8.8, M_CE2), (13.2, 1.5, 2.6, 5.4, M_CER), (-7.6, 3.0, 2.2, 5.0, M_CE2), (8.2, 2.5, 2.7, 4.2, M_CER)):
    z = 0 if h > 5.2 or abs(x) > 10 else -21; lathe("Jar", [(0, z), (r_ * .86, z), (r_, z + .4), (r_, z + h * .78), (r_ * .72, z + h * .92), (r_ * .76, z + h), (r_ * .64, z + h), (0, z + h - .1)], m_, 64).location = (XH + x, y, 0)
for i in range(4): box("Towel", XH - 22, XH - 16.5, -1, 6, .02 + 1.3 * i, 1.25 + 1.3 * i, M_TWL, bevel=.5)

# =====================================================================================================
# light, world, volume
# =====================================================================================================
def area(name, loc, size, energy, rgb=(1, 1, 1), target=None):
    d_ = bpy.data.lights.new(name, "AREA"); d_.size = size; d_.energy = energy; d_.color = rgb; o = bpy.data.objects.new(name, d_); scene.collection.objects.link(o); o.location = loc
    if target: o.rotation_euler = (Vector(target) - o.location).to_track_quat("-Z", "Y").to_euler()
    return o, d_
def lit(d_, wins, en, fn=None): bake_scalar(d_, "energy", [en * (fn(t) if fn else 1.0) if inwin(t, wins) else 0.0 for t in TS])
def spot(name, loc, tg, energy, rgb, deg, W_, r_=.3): d_ = bpy.data.lights.new(name, "SPOT"); d_.color = rgb; d_.spot_size = math.radians(deg); d_.spot_blend = .5; d_.shadow_soft_size = r_; o = bpy.data.objects.new(name, d_); scene.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector(tg) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); lit(d_, W_, energy); return o, d_
warm, cool, SUN = (1.0, .80, .58), (.50, .70, 1.0), (1.0, .62, .34)
for nm, loc, sz, en, rgb, tg, W_ in (("A key", (-11, -11, 17), 7, 5200, warm, (0, 0, 7), WA), ("A fill", (13, -12, 9), 10, 1500, cool, (0, 0, 7), WA), ("A rim", (8, 14, 15), 6, 6000, SUN, (0, 0, 7), WA), ("A back", (-10, 12, 6), 7, 2600, cool, (0, 0, 6), WA), ("A front", (0, -12, 9.5), 3, 420, (1, .95, .88), (0, 1.3, 8), WC),
    ("T key", (XT - 14, -10, 22), 9, 8200, warm, (XT, 2, 5), WT), ("T fill", (XT + 16, -12, 12), 12, 2400, cool, (XT, 2, 5), WT), ("T rim", (XT + 8, 28, 20), 9, 9000, SUN, (XT, 4, 5), WT),
    ("H key", (XH - 10, -16, 17), 7, 6200, warm, (XH, 0, 6), WH), ("H fill", (XH + 13, -15, 8), 9, 1700, cool, (XH, 0, 5), WH), ("H low", (XH + 2, -18, -10), 9, 3600, warm, (XH, 0, -16), [(S_[31], S_[32])]), ("H glow", (XH, 6, 17), 5, 900, SUN, (XH, 7, 4), WH)): _, d_ = area(nm, loc, sz, 0, rgb, tg); tk_ = {"T key": .07, "T fill": .30, "T rim": .55}.get(nm, 1.0); lit(d_, W_, en, lambda t, tk_=tk_: tk_ * (1 - .86 * dk(t)) if S_[4] <= t < S_[7] else 1.0)
spot("Beam A", (15, 7, 17), (0, .5, 7.8), 26000, (1.0, .84, .62), 22, WA); spot("Beam T", (XT + 16, 16, 24), (XT, 1, 5), 30000, (1.0, .84, .62), 26, WT0); _, d_ = spot("Hand light", (XT + .5, -17, 46), (XT, 0, 2), 0, (1.0, .82, .60), 40, WK, .35); lit(d_, WK, 150000, lambda t: 1 - .97 * dk(t)); spot("Beam H", (XH + 12, -9, 19), (XH, 0, 6), 12000, (1.0, .80, .55), 20, WH)
for o_ in scene.objects:
    if o_.type == "LIGHT": o_.visible_camera = False; o_.visible_volume_scatter = o_.name.startswith("Beam")
wd = bpy.data.worlds.new("World"); scene.world = wd; wd.use_nodes = True; g = G(wd.node_tree); bgn = next(n for n in g.N if n.type == "BACKGROUND"); tc = g.N.new("ShaderNodeTexCoord"); x_ = g.N.new("ShaderNodeSeparateXYZ"); g.L(tc.outputs["Generated"], x_.inputs[0]); up_z = g.m("MULTIPLY", g.add(x_.outputs[2], .35), .74, True)
sk = g.ramp(up_z, [(0.0, (.10, .055, .035)), (.22, (.075, .046, .036)), (.45, (.030, .026, .032)), (1.0, (.006, .008, .014))]); g.L(sk, bgn.inputs["Color"]); bgn.inputs["Strength"].default_value = .9
if "--no-volume" not in ARGS:
    def haze(name, dims, dens, wins):
        V_ = box(name, *dims, None); mv = bpy.data.materials.new(name); mv.use_nodes = True; mv.node_tree.nodes.clear(); g = G(mv.node_tree); vs_ = g.N.new("ShaderNodeVolumeScatter"); vs_.inputs["Density"].default_value = dens; vs_.inputs["Anisotropy"].default_value = .35; o_ = g.N.new("ShaderNodeOutputMaterial"); g.L(vs_.outputs[0], o_.inputs["Volume"]); V_.data.materials.append(mv); V_.visible_shadow = False; windows(V_, wins)
    haze("Air A", (-11, 12, -6, 9, .02, 16), .010, WA); haze("Air T", (XT - 14, XT + 14, -6, 24, .02, 18), .006, WT)
FST = lambda t, d: 5.6 if d > 9 else (8.0 if d > 5 else 11.0)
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
    (0.0, (XH - 1.6, -14.2, 9.4), (XH + .05, 0, 7.05), 50, "cut"), (C2 - .02, (XH - 1.2, -13.2, 9.2), (XH + .05, 0, 7.05), 50),
    (C2, (-3.0, -8.8, 17.8), (0, 0, 7.75), 50, "cut"), (S_[1] - .02, (1.0, -8.4, 17.6), (0, 0, 7.75), 50),
    (S_[1], (4.4, -10.8, 11.2), (0, 0, 7.45), 50, "cut"), (S_[2] - .02, (2.6, -9.4, 10.2), (0, 0, 7.6), 50),
    (S_[2], (-3.6, -11.6, 9.8), (0, 0, 7.7), 50, "cut"), (S_[4] - .02, (-1.6, -10.4, 9.3), (0, 0, 7.75), 50),
    (S_[4], (XT + 3.5, -20.5, 19.0), (XT, -.5, 3.6), 50, "cut"), (S_[5] - .02, (XT + 2.0, -18.0, 17.0), (XT, -.5, 4.2), 50),
    (S_[5], (XT - 3.2, -14.0, 12.4), (XT, 0, 5.6), 50, "cut"), (S_[7] - .02, (XT - 1.6, -11.6, 10.8), (XT, 0, 6.4), 50),
    (S_[7], (-4.6, -19.5, 13.2), (0, 0, 7.6), 50, "cut"), (S_[9] - .02, (-3.8, -21.0, 13.8), (0, 0, 9.0), 50),
    (S_[9], (3.4, -15.0, 11.6), (0, 0, 8.3), 50, "cut"), (S_[10], (1.4, -15.8, 12.0), (0, 0, 8.5), 50), (S_[11] - .02, (-1.6, -14.4, 10.9), (0, 0, 8.1), 50),
    (S_[11], (-3.2, -13.4, 9.9), (0, 0, 7.45), 50, "cut"), (S_[12] - .02, (-1.5, -11.6, 9.4), (0, 0, 7.55), 50),
    (S_[12], (-1.2, -8.6, 9.2), (0, .4, 7.85), 50, "cut"), (T_TABS - .12, (-.6, -6.6, 8.75), (0, .7, 7.9), 50),
    (T_TABS - .1, (1.1, -4.9, 9.0), (0, .45, 7.88), 50, "cut"), (S_[14] - .02, (.6, -4.4, 8.75), (0, .45, 7.88), 50),
    (S_[14], (.25, -4.3, 8.35), (0, 1.34, 7.93), 60, "cut"), (S_[18] - .02, (-.15, -3.3, 8.30), (0, 1.34, 7.93), 60),
    (S_[18], (-1.6, -9.6, 9.5), (0, .3, 8.15), 50, "cut"), (S_[19], (-1.0, -7.6, 8.9), (0, .5, 7.95), 50), (S_[20] - .02, (-.3, -5.2, 8.55), (0, .8, 7.8), 50),
    (S_[20], (-3.8, -16.6, 11.2), (0, 0, 8.6), 50, "cut"), (S_[21] - .02, (-3.0, -17.4, 11.8), (0, 0, 9.6), 50),
    (S_[21], (2.6, -10.8, 10.2), (0, .2, 8.05), 50, "cut"), (S_[22] - .02, (1.6, -9.4, 9.6), (0, .3, 8.1), 50),
    (S_[22], (.3, -4.9, 8.75), (0, 1.2, 8.18), 52, "cut"), (S_[23] - .02, (-.2, -6.4, 8.7), (0, .8, 7.75), 52),
    (S_[23], (XT + 2.4, -25.5, 10.4), (XT + 1.05, .5, 4.5), 50, "cut"), (S_[24] - .02, (XT + 2.0, -24.4, 10.0), (XT + 1.05, .5, 4.5), 50),
    (S_[24], (XT + 5.6, -17.0, 8.4), (XT + 2.4, .8, 4.4), 50, "cut"), (S_[25] - .02, (XT + 1.2, -21.5, 9.4), (XT + 1.05, .8, 4.6), 50),
    (S_[25], (XT - 3.0, -15.0, 11.8), (XT, 0, 7.8), 50, "cut"), (S_[26] - .02, (XT - 2.0, -15.4, 12.2), (XT, 0, 8.5), 50),
    (S_[26], (XT - 1.8, -11.4, 8.4), (XT, 0, 7.15), 50, "cut"), (S_[27] - .02, (XT - .8, -10.0, 8.1), (XT, 0, 7.15), 50),
    (S_[27], (XT + 5.0, -11.5, 6.6), (XT + 3.2, 1.2, 4.2), 50, "cut"), (S_[28] - .02, (XT + 4.6, -11.0, 6.4), (XT + 3.2, 1.2, 4.2), 50),
    (S_[28], (XT - 7.0, -21.0, 13.0), (XT, 3.0, 4.6), 50, "cut"), (S_[29] - .02, (XT - 5.6, -18.5, 13.6), (XT, 3.0, 4.6), 50),
    (S_[29], (XT - 1.4, -20.5, 29.5), (XT, 5.4, 4.6), 50, "cut"), (S_[30] - .02, (XT, -19.0, 29.0), (XT, 5.8, 4.8), 50),
    (S_[30], (XT + 1.6, -9.5, 20.5), (XT, 6.9, 7.2), 50, "cut"), (S_[31] - .02, (XT + .6, -7.5, 19.4), (XT, 7.0, 7.4), 50),
    (S_[31], (XH - 2.5, -34, -1), (XH, 0, -9.5), 40, "cut"), (S_[32] - .02, (XH - 2.0, -31, 4), (XH, 0, -3.0), 40),
    (S_[32], (XH + 2.8, -17.0, 9.6), (XH, 0, 5.6), 50, "cut"), (DUR, (XH - 1.6, -14.2, 9.4), (XH + .05, 0, 7.05), 50),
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
AP_ = {"cap": (0, 0, 8)}
def project(p, fr):
    q = cam_rot[fr].to_matrix().transposed() @ (Vector(p) - cam_loc[fr])
    if q.z >= -1e-3: return [-9999, -9999]
    k = cam_lens[fr] / 36.0 * 1920.0; return [round(540 + k * q.x / -q.z, 1), round(960 - k * q.y / -q.z, 1)]
anchors = {k: [project(p, fr) for fr in range(FRAMES)] for k, p in AP_.items()}
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4]}
for i, b in enumerate(S_): events[f"b{i}"] = round(b, 3)
events.update({k[2:].lower(): round(v, 3) for k, v in list(globals().items()) if k.startswith("T_") and isinstance(v, float)})
json.dump({"fps": FPS, "frames": FRAMES, "duration": DUR, "vo_offset": VO, "cues": C, "events": events, "anchors": anchors, "clicks": [round(q, 3) for q in CLK]}, open(os.path.join(HERE, "timeline.json"), "w"))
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
