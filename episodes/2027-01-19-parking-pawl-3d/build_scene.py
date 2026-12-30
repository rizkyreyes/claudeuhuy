# Parking pawl (3d-150). Set W: car on a hill at 0 (1 unit = 10 cm). Sets in cm: G gearbox (200), B brake (300), L controls (400).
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
random.seed(150)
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

assert len(S_) == 24, len(S_)
C2 = 1.95; T1 = K("hanging", 0) - .08; T_LATE = K("brake", 21) + .12; XG, XB, XL = 200.0, 300.0, 400.0; TH = math.radians(9)
T_ROLLS, T_CATCH, T_DROPS, T_CAR, T_YANK, T_CLUNK, T_SHIFT, T_BACKUP = K("rolls", 2), K("catches", 2), K("drops", 8), K("car", 11), K("yanked", 12), K("clunk", 12), K("shift", 18), K("backup", 19)
C8 = S_[7] + 1.75; C9 = T_DROPS - .62; C12 = T_CAR + .75; C13 = T_CLUNK - .28; C19 = T_SHIFT + .52; C20 = S_[19] + 1.55
CUTS_ = mkcuts([C2, T1, S_[1], S_[2], S_[3], S_[5], S_[6], C8, S_[8], C9, S_[10], S_[11], C12, S_[12], C13, S_[14], S_[15], S_[16], S_[17], S_[18], C19, S_[19], C20, S_[20], S_[21], S_[22]])
WA = [(0, C2), (S_[22], DUR)]; WGH = [(C2, T1), (S_[1], S_[3]), (S_[5], S_[6]), (C8, S_[8]), (S_[10], C12), (S_[19], C20)]; WW = WA + WGH
WG = [(T1, S_[1]), (S_[3], S_[5]), (S_[6], C8), (C9, S_[10]), (C12, S_[12]), (C13, S_[16]), (C19, S_[19]), (C20, S_[21])]; WB = [(S_[17], S_[18]), (S_[21], S_[22])]; WL = [(S_[8], C9), (S_[12], C13), (S_[16], S_[17]), (S_[18], C19)]
MARKS = {"catch1": 1.12, "catch2": T_CATCH - .05, "drop": T_DROPS + .10, "clunk": T_CLUNK, "clunk2": S_[14] + .95, "drop2": C19 + .42, "sit": S_[20] + 1.3}
def bounce(t, t0, a, f=6.0, d=5.0): return a * math.exp(-d * (t - t0)) * math.sin(2 * math.pi * f * (t - t0) / 1.6) if t >= t0 else 0.0
def roll(t):
    """how far the car has rolled back (dm)"""
    if t < C2: return 1.35 * clamp01(t / MARKS["catch1"]) ** 1.6 + bounce(t, MARKS["catch1"], .16)
    if t < S_[2]: return .02 * math.sin(t * 9)
    if t < S_[3]: return 1.9 * clamp01((t - T_ROLLS + .15) / (MARKS["catch2"] - T_ROLLS + .15)) ** 1.5 + bounce(t, MARKS["catch2"], .22)
    return 0.0
drive = lambda t: 14.0 * (t - C8) if C8 <= t < S_[8] else 0.0          # car moving uphill
wang = lambda t: (drive(t) - roll(t)) / 3.3; sang = lambda t: 3.2 * wang(t)
P9 = math.radians(40)
def gph(t):
    """turn of the notched gear, counter-clockwise; 0 = a notch right under the arm"""
    if t < S_[5]: return .036 + .006 * math.sin(t * 47) * (.35 + .65 * max(seg_on(t, T1, S_[1], .3), seg_on(t, S_[3], S_[5], .3)))
    if t < C8: return -2.4 * (C8 - t)
    if t < S_[10]: t0 = MARKS["drop"]; return -1.15 * (t0 - t) if t < t0 else .036 + bounce(t, t0, .030, 7, 7)
    if t < S_[12]: return .036 + .004 * math.sin(t * 53)
    if t < S_[14]: t0 = MARKS["clunk"]; return .036 if t < t0 else .036 + .62 * (1 - math.exp(-9 * (t - t0))) + bounce(t, t0, .10, 5, 4)
    if t < S_[15]: t0 = MARKS["clunk2"]; return .036 + (.62 * (1 - math.exp(-2.2 * (t - t0))) if t > t0 else .003 * math.sin(t * 60))
    if t < S_[20]: return 0.0
    return .036 * ease((t - S_[20] - .3) / .5) + .005 * math.sin(t * 51) * ease((t - MARKS["sit"]) / .2)
def paw(t):
    """1 = arm down in the notch"""
    if t < S_[5]: return 1.0
    if t < C8: return 0.0
    if t < S_[10]: t0 = MARKS["drop"]; return .16 * ease((t - C9) / .25) if t < t0 - .05 else .16 + .84 * ease((t - t0 + .05) / .07)
    if t < S_[12]: return 1.0
    if t < S_[14]: return 1 - ease((t - MARKS["clunk"]) / .06)
    if t < S_[15]: return 1 - ease((t - MARKS["clunk2"] + .25) / .35)
    if t < C20: return ease((t - MARKS["drop2"]) / .16)
    return 1.0
load = lambda t: (ease((t - C12) / .9) if C12 <= t < S_[12] else (1 - ease((t - MARKS["clunk"]) / .1)) if C13 <= t < S_[14] else (1 - ease((t - MARKS["clunk2"]) / .2)) if S_[14] <= t < S_[15] else ease((t - S_[20] - .7) / .6) if S_[20] <= t < S_[22] else max(seg_on(t, T1, S_[1], .5), seg_on(t, S_[3], S_[5], .5)) * .7 if t < S_[5] else 0.0)
def shf(t):
    """shift lever: 0 drive, 1 park"""
    if t < S_[12]: return ease((t - S_[8] - .12) / .38)
    if t < S_[16]: return 1 - ease((t - T_YANK - .10) / .16)
    return ease((t - T_SHIFT - .08) / .32)
ped = lambda t: ease((t - S_[16] - .18) / .40) if t < S_[17] else 1.0
clp = lambda t: ease((t - T_LATE) / .30) if t >= S_[21] else ease((t - S_[17] - .30) / .30)
bon = lambda t: 1.0 if S_[19] <= t < C20 else 0.0
# ---------- materials ----------
def oily(name, rgb, ro=.22, met=1.0):
    m_, b = mat(name, rgb, ro, met); g = G(m_.node_tree); tc = g.N.new("ShaderNodeTexCoord"); n = g.noise(tc.outputs["Object"], 1.4, 6.0, .65); g.L(g.add(g.mul(n, .42), ro - .16), b.inputs["Roughness"]); n2 = g.noise(tc.outputs["Object"], 9.0, 4.0); bp = g.N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = .06; g.L(n2, bp.inputs["Height"]); g.L(bp.outputs[0], b.inputs["Normal"]); return m_
M_STL = oily("Oily steel", (.48, .49, .52)); M_DRK = oily("Dark steel", (.16, .17, .19), .30); M_GEAR = oily("Notched gear", (.60, .55, .47), .20); M_PAWL = oily("Arm steel", (.78, .42, .12), .22); M_CAST = oily("Cast case", (.34, .35, .36), .48, .7); M_CUTM, _b = mat("Cut metal", (.70, .66, .60), .45, .2); M_BRS = oily("Brass", (.80, .52, .20), .22); M_BLK = plastic("Black rubber", (.012, .012, .014), .62, 0, .3); M_TRIM = plastic("Trim", (.020, .022, .026), .42, 0, .12); M_LEA = plastic("Dark leather", (.030, .022, .018), .48, 0, .5)
M_CARP, _b = mat("Car paint", (.045, .11, .17), .22, .55); coat(M_CARP, 1.0, .03); M_GLD, _b = mat("Dark glass", (.006, .008, .012), .04); coat(M_GLD, 1.0, .02); M_GHO, _b = mat("Ghost body", (.25, .55, .75), .10, alpha=.085); coat(M_GHO, 1.0, .03); M_GHG, _b = mat("Ghost glass", (.35, .65, .85), .06, alpha=.05); coat(M_GHG, 1.0, .02)
M_ALU = oily("Rim alloy", (.72, .74, .78), .20); M_DISC = oily("Brake disc", (.74, .75, .78), .36, .85); M_PAD, _b = mat("Pad", (.62, .36, .10), .75); noise_bump(M_PAD, 14.0, .4); M_CAL = plastic("Caliper", (.55, .035, .02), .35); M_CALG, _b = mat("Caliper glass", (.85, .07, .03), .12, alpha=.045); coat(M_CALG, 1.0, .03)
M_ASP = pbr("asphalt_02", .045, 0, "Asphalt", .75); M_PUD, _b = mat("Puddle", (.004, .005, .007), .02); coat(M_PUD, 1.0, .01); M_KRB = pbr("brushed_concrete", .06, 0, "Kerb", .8); M_LIN, _b = mat("Road line", (.62, .60, .52), .6); M_STN, _b = mat("Grit", (.10, .10, .10), .8)
M_GO, _b = emat("Gold line", (1.0, .58, .12), 3.2); M_CY, _b = emat("Cyan line", (.22, .80, 1.0), 3.0); M_RD, _b = emat("Red line", (1.0, .10, .04), 3.0); M_TAIL, _b = emat("Tail lamp", (1.0, .03, .015), 5.0); M_LMP, _b = emat("Street lamp", (1.0, .72, .40), 30.0); M_WIN, _b = emat("Window", (1.0, .56, .22), .9); M_BLD, _b = mat("House", (.006, .010, .020), .8); M_BEAD, _b = emat("Load bead", (1.0, .45, .08), 5.0)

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
# W: the car on a hill (everything hangs on E_H, tilted by TH; +x is uphill)
# =====================================================================================================
E_H = empty("Hill"); E_H.rotation_euler = (0, -TH, 0); hp = lambda x, y, z: (x * math.cos(TH) - z * math.sin(TH), y, x * math.sin(TH) + z * math.cos(TH))
def hill(o, wins=WW): adopt(E_H, o); windows(o, wins); return o
R1 = random.Random(11)
hill(box("Road", -260, 320, -42, 60, -2, 0, M_ASP)); hill(box("Road far", -260, 320, 60, 420, -3, -.1, M_BLD)); hill(boxes("Kerb", [(x, x + 9.8, 24, 26.5, -.5, 1.4) for x in range(-200, 260, 10)], M_KRB, bevel=.15)); hill(box("Walk", -260, 320, 26.5, 60, -1, 1.25, M_KRB))
E_D = empty("Dashes"); adopt(E_H, E_D); bake_loc(E_D, lambda t: (-(drive(t) % 60), 0, 0)); o = boxes("Dashes", [(x, x + 26, -27, -25.2, 0, .03) for x in range(-240, 330, 60)], M_LIN); adopt(E_D, o); windows(o, WW)
def blob(name, cx, cy, rx, ry, m_, z, seed): R2 = random.Random(seed); ph = [R2.uniform(0, 6.3) for _ in range(4)]; bm = bmesh.new(); bm.faces.new([bm.verts.new((cx + rx * (1 + .16 * math.sin(2 * a + ph[0]) + .10 * math.sin(3 * a + ph[1]) + .06 * math.sin(5 * a + ph[2])) * math.cos(a), cy + ry * (1 + .14 * math.sin(2 * a + ph[3]) + .1 * math.sin(4 * a + ph[1])) * math.sin(a), z)) for a in (2 * math.pi * k / 70 for k in range(70))]); return mesh_obj(name, bm, m_)
hill(blob("Puddle A", -9, -12.8, 7, 2.6, M_PUD, .035, 3)); hill(blob("Puddle B", 14, -17, 11, 3.2, M_PUD, .035, 5)); hill(blob("Puddle C", -34, -16, 9, 4, M_PUD, .035, 8)); hill(blob("Puddle D", 6, 20.5, 26, 2.4, M_PUD, .035, 9))
GRT = src(sphere("Grit src", 1.0, M_STN, sub=1, lump=.5)); P = [(R1.uniform(-60, 60), R1.uniform(-24, 23), .02) for _ in range(1000)] + [(R1.gauss(-13.5, 7), R1.gauss(-11, 3), .015) for _ in range(260)]; hill(instances("Grit", P, GRT, [(R1.uniform(0, 6),) * 3 for _ in P], [(q, q, q) for q in (R1.choice((.03, .04, .055, .085)) for _ in P)]))
for x in (-95, 10, 118): hill(cyl("Lamp post", .9, 82, (x, 33, 41), M_DRK, 24)); hill(curve_obj("Lamp arm", [(x, 33, 80), (x, 31, 84), (x, 24, 85.5), (x, 14, 85)], .6, M_DRK)); hill(box("Lamp head", x - 3, x + 3, 9, 17, 83.6, 85.4, M_DRK, bevel=.3)); hill(box("Lamp light", x - 2.4, x + 2.4, 9.6, 16.4, 83.4, 83.6, M_LMP))
for i in range(9): x = -230 + 58 * i; h = R1.uniform(38, 66); hill(prism_xz("House", [(x, -2), (x + 46, -2), (x + 46, h), (x + 23, h + 20), (x, h)], 86, 130, M_BLD)); hill(boxes("House windows", [(x + a, x + a + 7, 85.6, 86, z, z + 9) for a in (6, 20, 33) for z in (10, 28) if R1.random() < .6] or [(x + 6, x + 13, 85.6, 86, 10, 19)], M_WIN))
# car body: rounded cross-sections lofted along x
def loft(name, secs, m_, e=4.5, n=44):
    bm = bmesh.new(); rows = []
    for x, hw, z0, z1 in secs:
        c_, h = (z0 + z1) / 2, (z1 - z0) / 2; rows.append([bm.verts.new((x, hw * math.copysign(abs(math.cos(a)) ** (2 / e), math.cos(a)), c_ + h * math.copysign(abs(math.sin(a)) ** (2 / e), math.sin(a)))) for a in (2 * math.pi * k / n for k in range(n))])
    for A, B in zip(rows[:-1], rows[1:]):
        for k in range(n): bm.faces.new((A[k], A[(k + 1) % n], B[(k + 1) % n], B[k]))
    bm.faces.new(rows[0]); bm.faces.new(rows[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return mesh_obj(name, bm, m_)
def interp(keys, n):
    X = [k[0] for k in keys]; Q = []
    for i in range(n + 1):
        x = X[0] + (X[-1] - X[0]) * i / n; j = max(k for k in range(len(X) - 1) if X[k] <= x + 1e-6); u = clamp01((x - X[j]) / (X[j + 1] - X[j])); u = u * u * (3 - 2 * u) * .6 + u * .4; Q.append((x,) + tuple(lerp(a, b, u) for a, b in zip(keys[j][1:], keys[j + 1][1:])))
    return Q
LOW = interp([(-23.6, 6.6, 4.4, 8.4), (-22.8, 8.0, 3.2, 9.7), (-19, 9.0, 2.7, 10.2), (-8, 9.3, 2.5, 9.9), (6, 9.3, 2.5, 9.6), (15, 9.1, 2.6, 9.0), (20.5, 8.5, 2.8, 8.0), (22.9, 7.6, 3.3, 6.9), (23.6, 6.4, 4.0, 6.1)], 60); CAB = interp([(-19.5, 6.9, 8.8, 9.9), (-15, 7.3, 8.8, 12.4), (-10.5, 7.5, 8.8, 14.0), (-4, 7.6, 8.8, 14.5), (1.5, 7.5, 8.8, 14.0), (6.5, 7.6, 8.8, 11.6), (10.5, 7.7, 8.8, 9.3)], 50); ROOF = interp([(-11.5, 6.4, 13.55, 14.02), (-8, 6.7, 13.9, 14.55), (-4, 6.8, 14.0, 14.72), (0, 6.7, 13.75, 14.42), (2.0, 6.3, 13.4, 13.98)], 24)
WX_, WY_ = 13.6, 7.9; E_C = empty("Car rig"); adopt(E_H, E_C); bake_loc(E_C, lambda t: (-roll(t), 0, 0)); bake_rot(E_C, lambda t: (0, (bounce(t, MARKS["catch1"], .010, 4, 4) if t < C2 else bounce(t, MARKS["catch2"], .012, 4, 4) if S_[2] <= t < S_[3] else 0), 0))
def body(tag, m1, m2, wins):
    o = loft("Body " + tag, LOW, m1); cs = [cyl("arch", 4.05, 5.2, (sx * WX_, sy * 8.2, 3.3), M_BLK, 64, None, "Y") for sx in (-1, 1) for sy in (-1, 1)]; carve(o, cs); smooth(o); o.data.set_sharp_from_angle(angle=math.radians(38)); L_ = [o, smooth_(loft("Cabin " + tag, CAB, m2, 5.0)), smooth_(loft("Roof " + tag, ROOF, m1, 5.0))]
    pass
    for q in L_: adopt(E_C, q); windows(q, wins)
def smooth_(o): smooth(o); return o
body("solid", M_CARP, M_GLD, WA); body("ghost", M_GHO, M_GHG, WGH)
for sy in (-1, 1): o = box("Tail lamp", -23.75, -23.0, sy * 5.6 - 1.6, sy * 5.6 + 1.6, 7.3, 8.6, M_TAIL, bevel=.2); adopt(E_C, o); windows(o, WW); o = box("Sill", -9, 9.4, sy * 9.32 - .12, sy * 9.32 + .12, 3.0, 3.5, M_TRIM, bevel=.05); adopt(E_C, o); windows(o, WA)
for x in (-1.4, -8.6): o = box("Door handle", x, x + 2.0, -9.55, -9.3, 8.0, 8.4, M_ALU, bevel=.08); adopt(E_C, o); windows(o, WA)
for x in (-9.5, -1.0, 7.4): o = curve_obj("Door gap", [(x, -9.40, 3.2), (x, -9.41, 6), (x, -9.33, 9.2)], .035, M_BLK); adopt(E_C, o); windows(o, WA)
# wheels
TYR = [(2.15, -1.05), (2.5, -1.15), (3.0, -1.12), (3.22, -.95), (3.3, -.7), (3.3, .7), (3.22, .95), (3.0, 1.12), (2.5, 1.15), (2.15, 1.05), (2.1, 0)]
TYO = lathe("Tyre", TYR, M_BLK, 160, True, rib=lambda a, r_, z: (.055 * (1 if math.sin(48 * a + 2.0 * z) > .1 else -1) if r_ > 3.25 else 0)); bm = bmesh.new(); add_cyl(bm, .42, .5, (0, 0, -.72), 24)
RIM = lathe("Rim", [(2.18, -1.0), (2.18, 1.0), (2.05, 1.0), (1.95, .3), (1.95, -.6), (2.05, -.95)], M_ALU, 96, True); bm = bmesh.new(); add_cyl(bm, .62, .55, (0, 0, -.62), 32)
for k in range(10): add_seg(bm, (.45 * math.cos(k * math.pi / 5), .45 * math.sin(k * math.pi / 5), -.62), (2.0 * math.cos(k * math.pi / 5 + .05), 2.0 * math.sin(k * math.pi / 5 + .05), -.78), .17, 8)
for k in range(5): add_cyl(bm, .085, .25, (.36 * math.cos(k * 1.2566), .36 * math.sin(k * 1.2566), -.92), 6)
SPK = mesh_obj("Spokes", bm, M_ALU); bevel_mod(SPK, .03, 2); BDK = lathe("Disc", [(.5, -.12), (1.75, -.12), (1.75, .02), (.5, .02)], M_DISC, 64, True); [src(q) for q in (TYO, RIM, SPK, BDK)]
glow_by(M_DISC, lambda t: .8 * bon(t) + clp(t) * .25 * (1 if S_[17] <= t < S_[18] else 0), (1.0, .35, .06), 1.2)
for sx in (-1, 1):
    for sy in (-1, 1):
        E1 = empty("Wheel", (sx * WX_, sy * WY_, 3.3)); adopt(E_C, E1); E2 = empty("Wheel spin"); adopt(E1, E2); bake_rot(E2, lambda t, sy=sy: (-math.pi / 2 if sy < 0 else math.pi / 2, (wang(t)) , 0)); E2.rotation_mode = "XYZ"
        for q in (TYO, RIM, SPK, BDK):
            for wn, al in ((WW, 0),): o = bpy.data.objects.new("w " + q.name, q.data); CL.objects.link(o); [o.modifiers.new(m_.name, m_.type) for m_ in ()]; o.scale = (1, 1, -1) if False else (1, 1, 1); adopt(E2, o); windows(o, wn)
        o = box("Caliper", -1.0, 1.0, -.25, .55, 1.0, 2.0, M_CAL, bevel=.12); o.location = (0, 0, 0); adopt(E1, o); o.rotation_euler = (0, -1.0, 0); windows(o, WW)
# drivetrain seen through the ghost body
def dt(o): adopt(E_C, o); windows(o, WGH); return o
dt(box("Engine", 11.5, 19.0, -2.6, 2.6, 4.4, 8.4, M_CAST, bevel=.4)); dt(boxes("Engine head", [(12 + 1.7 * k, 13.2 + 1.7 * k, -2.0, 2.0, 8.4, 9.0) for k in range(4)], M_DRK, bevel=.1))
TRN = lathe("Transmission", [(0, 0), (2.5, 0), (2.6, 1.6), (2.1, 3.0), (1.75, 6.8), (1.35, 7.4), (1.1, 10.2), (.8, 10.6), (0, 10.6)], M_CAST, 48); TRN.rotation_euler = (0, -math.pi / 2, 0); TRN.location = (11.5, 0, 5.0); dt(TRN)
M_HOT = emat("Arm marker", (1.0, .42, .08), 1.0)[0]; glow_by(M_HOT, lambda t: .9 + .5 * math.sin(t * 7) + (3.0 * math.exp(-(t - MARKS["catch2"]) / .35) if t >= MARKS["catch2"] else 0) - .8 * bon(t), (1.0, .40, .06), 4.0); o = box("Arm marker", 2.6, 4.4, -.30, .30, 6.0, 6.7, M_HOT, bevel=.1); dt(o); no_diffuse(o)
E_S = empty("Shaft rig", (0, 0, 5.0)); adopt(E_C, E_S); bake_rot(E_S, lambda t: (sang(t), 0, 0)); bm = bmesh.new(); add_cyl(bm, .42, 12.6, (-5.2, 0, 0), 28, 0, None, "X")
for x in (1.0, -11.3): add_box(bm, x - .55, x + .55, -.75, .75, -.28, .28); add_box(bm, x - .25, x + .25, -.28, .28, -.75, .75)
for k in range(3): a = k * 2.0944; add_seg(bm, (.6, .42 * math.cos(a), .42 * math.sin(a)), (-10.8, .42 * math.cos(a), .42 * math.sin(a)), .06, 6)
o = mesh_obj("Drive shaft", bm, M_STL); bevel_mod(o, .05, 2); adopt(E_S, o); windows(o, WGH); o = sphere("Differential", 1.75, M_CAST, (-13.6, 0, 4.2), 3); o.scale = (1, .85, 1); dt(o)
E_A = empty("Axle rig", (-13.6, 0, 3.3)); adopt(E_C, E_A); bake_rot(E_A, lambda t: (0, wang(t), 0)); o = cyl("Axle", .34, 14.4, (0, 0, 0), M_STL, 24, None, "Y"); adopt(E_A, o); windows(o, WGH); o = boxes("Axle flats", [(-.45, .45, y - .3, y + .3, -.12, .12) for y in (-5.6, -4.2, 4.2, 5.6)], M_STL); adopt(E_A, o); windows(o, WGH)
# load arrow and beads: car weight to wheel, shaft, arm
o = arrow("Weight arrow", 9.0, .75, M_GO, [(S_[11], C12)]); adopt(E_H, o); o.rotation_euler = (0, math.pi / 2, 0); bake_loc(o, lambda t: (-9 + 1.6 * math.sin(t * 5), 0, 18.6))
LPA = bez([(-2, 0, 11), (-7, -3, 9.5), (-12, -6.0, 6), (-13.6, -6.2, 3.6), (-13.6, -2.5, 3.3), (-13.2, -.4, 4.4), (-9, 0, 5.0), (0, 0, 5.0), (3.2, 0, 6.0)], 80); LBD = src(sphere("Load bead src", 1.0, M_BEAD, sub=2)); o = pathflow("Load beads", LPA, 70, integ(lambda t: .42), LBD, .26, .25, None, [(S_[11], C12)]); adopt(E_C, o)
o = pathflow("Drive beads", bez([(4, 0, 5.8), (0, 0, 5.8), (-8, 0, 5.8), (-13.0, 0, 5.4), (-13.6, 2.5, 4.2), (-13.6, 6.4, 4.2)], 60), 46, integ(lambda t: .55), src(sphere("Drive bead src", 1.0, M_CY, sub=2)), .15, .12, None, [(C8, S_[8])]); adopt(E_C, o)

# =====================================================================================================
# G: the parking gear and its arm (gear in the XZ plane, shaft along y, camera on the -y side)
# =====================================================================================================
GZ = 9.0; gp_ = lambda x, y, z: (XG + x, y, GZ + z)
def gpoly(n, r0, r1, d0, d1, ph=0.0, st=4):
    """n teeth: valleys at r0 (half angle d0), tops at r1 (valley edge half angle d1); valley at angle ph"""
    P = []
    for k in range(n):
        c_ = ph + 2 * math.pi * k / n; nx = c_ + 2 * math.pi / n
        P += [(r0 * math.cos(c_ + d0 * (2 * i / st - 1)), r0 * math.sin(c_ + d0 * (2 * i / st - 1))) for i in range(st + 1)] + [(r1 * math.cos(lerp(c_ + d1, nx - d1, i / 6)), r1 * math.sin(lerp(c_ + d1, nx - d1, i / 6))) for i in range(7)]
    return P
def spin(name, loc, fn): e = empty(name, loc); bake_rot(e, lambda t: (0, -fn(t), 0)); return e
E_G = spin("Park gear rig", gp_(0, 0, 0), gph); GR = prism_xz("Park gear", gpoly(9, 4.35, 5.9, .75 / 4.35, 1.16 / 5.9, math.pi / 2), -1.3, 1.3, M_GEAR); carve(GR, [cyl("bore", 2.1, 4, (0, 0, 0), M_GEAR, 64, None, "Y")] + [cyl("hole", .55, 4, (3.25 * math.cos(a), 0, 3.25 * math.sin(a)), M_GEAR, 32, None, "Y") for a in (2 * math.pi * k / 6 for k in range(6))]); bevel_mod(GR, .10, 3); part(GR, E_G, WG)
SHF = [cyl("Out shaft", 2.0, 30, (0, 8, 0), M_STL, 64, None, "Y"), lathe("Hub", [(2.05, -2.2), (2.9, -2.0), (2.9, -1.3), (2.05, -1.3)], M_DRK, 64, True), boxes("Splines", [(-.2, .2, -7.0, -2.2, 1.95, 2.18)], M_STL)]
SHF[1].rotation_euler = (-math.pi / 2, 0, 0); [part(o, E_G, WG) for o in SHF[:2]]; bpy.data.objects.remove(SHF[2]); SPL = src(boxes("Spline src", [(-.17, .17, -2.3, 2.3, -.12, .12)], M_STL)); o = instances("Splines", [(2.02 * math.cos(a), -4.6, 2.02 * math.sin(a)) for a in (2 * math.pi * k / 18 for k in range(18))], SPL, [(0, math.pi / 2 - 2 * math.pi * k / 18, 0) for k in range(18)]); part(o, E_G, WG)
o = cyl("Shaft end", 1.2, .3, (0, -7.1, 0), M_BRS, 40, None, "Y"); part(o, E_G, WG)
# gears behind: a big ring and four planets, all toothed by instancing
def gear(name, n, r, y0, y1, m_, par, wins=WG, bore=.8): o = prism_xz(name, gpoly(n, r - .42, r + .38, 1.05 / n, 1.75 / n, 0, 2), y0, y1, m_); bevel_mod(o, .05, 2); part(o, par, wins); return o
gear("Sun", 24, 3.6, 3.0, 5.2, M_STL, E_G)
for k in range(4): a = k * math.pi / 2 + math.pi / 4; e = spin("Planet rig", gp_(6.1 * math.cos(a), 0, 6.1 * math.sin(a)), lambda t, k=k: -gph(t) * 1.5 + .06 * k); gear("Planet", 16, 2.45, 3.1, 5.1, M_BRS, e); o = cyl("Planet pin", .7, 2.8, (0, 4.0, 0), M_DRK, 32, None, "Y"); part(o, e, WG)
RT = src(boxes("Ring tooth src", [(-.27, .27, -1.0, 1.0, -.4, .4)], M_DRK, bevel=.08)); part(instances("Ring teeth", [gp_(8.75 * math.cos(a), 4.1, 8.75 * math.sin(a)) for a in (2 * math.pi * k / 58 for k in range(58))], RT, [(0, math.pi / 2 - 2 * math.pi * k / 58, 0) for k in range(58)]), None, WG)
o = lathe("Ring gear", [(9.0, 3.0), (10.2, 3.0), (10.2, 5.3), (9.0, 5.3)], M_DRK, 128, True); o.rotation_euler = (-math.pi / 2, 0, 0); o.location = gp_(0, 0, 0); windows(o, WG)
# case: a round housing open to the camera, bolts around the rim
CSE = lathe("Case", [(12.6, -3.2), (14.0, -3.2), (14.0, -2.0), (13.5, -1.9), (13.5, 7.0), (4.0, 8.6), (4.0, 7.6), (12.6, 6.0)], M_CAST, 160, True); CSE.rotation_euler = (-math.pi / 2, 0, 0); CSE.location = gp_(0, 0, 0); windows(CSE, WG); BLT = src(cyl("Bolt src", .48, .55, (0, 0, 0), M_STL, 6, None, "Y"))
part(instances("Case bolts", [gp_(13.3 * math.cos(a), -3.4, 13.3 * math.sin(a)) for a in (2 * math.pi * k / 20 + .1 for k in range(20))], BLT, [(0, k * .7, 0) for k in range(20)]), None, WG); o = lathe("Gasket", [(12.7, -3.32), (13.9, -3.32), (13.9, -3.2), (12.7, -3.2)], M_BRS, 128, True); o.rotation_euler = (-math.pi / 2, 0, 0); o.location = gp_(0, 0, 0); windows(o, WG)
# the arm: pivot upper left, tooth over the top of the gear, spring lifts it, a roller cam pushes it down
PVX, PVZ = -7.6, 7.45; E_W = empty("Arm rig", gp_(PVX, 0, PVZ)); bake_rot(E_W, lambda t: (0, -.21 * (1 - paw(t)) + bounce(t, MARKS["drop"], .03, 8, 9) * (1 if t < S_[10] else 0), 0))
ARM = [(1.35 * math.cos(a), 1.35 * math.sin(a)) for a in (math.radians(q) for q in range(60, 301, 20))] + [(2.4, -.95), (5.4, -.80), (6.45, -.95), (6.95, -2.75), (7.15, -2.92), (8.05, -2.92), (8.25, -2.75), (8.75, -.95), (9.6, -.55), (10.6, .0), (10.7, .7), (9.9, 1.15), (7.6, 1.35), (4.4, 1.15), (2.2, 1.05)]
AR = prism_xz("Parking arm", ARM, -1.05, 1.05, M_PAWL); carve(AR, [cyl("bore", .62, 4, (0, 0, 0), M_PAWL, 40, None, "Y")]); bevel_mod(AR, .13, 4); part(AR, E_W, WG); o = cyl("Arm pin", .60, 5.4, gp_(PVX, .6, PVZ), M_STL, 40, None, "Y"); windows(o, WG); o = cyl("Arm pin head", 1.0, .45, gp_(PVX, -1.45, PVZ), M_STL, 6, None, "Y"); bevel_mod(o, .06, 2); windows(o, WG)
glow_by(M_PAWL, lambda t: (seg_on(t, T1, S_[1], .3) + seg_on(t, S_[3], S_[5], .3)) * .45 + seg_on(t, S_[9], S_[10], .3) * .35 + .10, (1.0, .42, .06), 1.0)
CAMX = lambda t: lerp(4.9, 2.55, paw(t) if C9 <= t else (1.0 if t < S_[5] else 0.0)); E_K = empty("Cam rig"); bake_loc(E_K, lambda t: gp_(CAMX(t), 0, 9.55)); q = [cyl("Cam roller", .82, 1.7, (0, 0, 0), M_BRS, 48, None, "Y"), cyl("Cam rod", .34, 9, (4.8, 0, .25), M_STL, 24, None, "X"), cyl("Cam cone", .62, 1.4, (1.1, 0, .25), M_STL, 32, .36, "X")]; [part(o, E_K, WG) for o in q]; o = curve_obj("Cam spring", [(1.9 + 3.0 * k / 160, .58 * math.cos(k * .36), .25 + .58 * math.sin(k * .36)) for k in range(161)], .08, M_BRS); part(o, E_K, WG)
# contact point heats up under load
M_HEAT = emat("Contact", (1.0, .36, .05), 1.0)[0]; glow_by(M_HEAT, load, (1.0, .30, .035), 16.0); o = box("Contact line", -.09, .09, -1.50, 1.02, -.80, .60, M_HEAT, bevel=.04); o.location = gp_(.93, 0, 5.15); o.rotation_euler = (0, .28, 0); no_diffuse(o); windows(o, [(T1, S_[1]), (S_[3], S_[5]), (C12, S_[12]), (C13, S_[15]), (S_[20], S_[21])])
for t0, nn in ((MARKS["clunk"], 70), (MARKS["clunk2"], 46)): burst("Contact sparks", gp_(.9, -.6, 5.2), t0, nn, .055, 9.0, 12.0, .7, (.5, -.5, .8), src(sphere("Spark src", 1.0, M_BEAD, sub=1)), (.2, .4, .3))
def tarc(name, r_, a0, a1, m_, wins, fn=None):
    e = arc_arrow(name, r_, 0, a0, a1, .13, m_, wins); e.rotation_euler = (math.pi / 2, 0, 0); e.location = gp_(0, -1.9, 0); return e
tarc("Turn arrow", 6.9, math.radians(200), math.radians(262), M_CY, [(S_[7], C8)]); tarc("Load arrow", 6.9, math.radians(20), math.radians(66), M_GO, [(C12 + .3, S_[12]), (S_[20] + .5, S_[21])])
o = box("Bench G", XG - 60, XG + 60, -40, 60, -8.5, -7.5, M_PUD); windows(o, WG); DRP = src(sphere("Oil src", 1.0, M_BEAD, sub=1))

# =====================================================================================================
# B: disc brake close up
# =====================================================================================================
o = lathe("Big disc", [(5.0, -1.1), (14.0, -1.1), (14.0, -.35), (5.0, -.35)], M_DISC, 128, True); o.rotation_euler = (math.pi / 2, 0, 0); o.location = (XB, 0, 0); windows(o, WB); o = lathe("Big disc 2", [(5.0, .35), (14.0, .35), (14.0, 1.1), (5.0, 1.1)], M_DISC, 128, True); o.rotation_euler = (math.pi / 2, 0, 0); o.location = (XB, 0, 0); windows(o, WB)
VN = src(boxes("Vane src", [(-3.6, 3.6, -.35, .35, -.14, .14)], M_DRK)); part(instances("Vanes", [(XB + 10 * math.cos(a), 0, 10 * math.sin(a)) for a in (2 * math.pi * k / 40 for k in range(40))], VN, [(0, -2 * math.pi * k / 40, 0) for k in range(40)]), None, WB)
o = lathe("Hub hat", [(0, -3.4), (5.0, -3.4), (5.4, -3.0), (5.4, 1.1), (0, 1.1)], M_DRK, 96); o.rotation_euler = (math.pi / 2, 0, 0); o.scale = (1, 1, -1); o.location = (XB, 0, 0); o.scale = (1, 1, 1); windows(o, WB)
part(instances("Wheel studs", [(XB + 3.4 * math.cos(a), -4.0, 3.4 * math.sin(a)) for a in (2 * math.pi * k / 5 for k in range(5))], src(cyl("Stud src", .5, 2.6, (0, 0, 0), M_STL, 20, None, "Y"))), None, WB); PG = lambda t: .95 * (1 - clp(t)); PADP = [(r_ * math.cos(a), r_ * math.sin(a)) for r_, A_ in ((13.4, range(62, 119, 4)), (7.4, range(118, 61, -4))) for a in (math.radians(q) for q in A_)]
for s in (-1, 1):
    o = prism_xz("Pad", PADP, *(sorted((s * 1.12, s * 2.3))), M_PAD); bevel_mod(o, .12, 2); bake_loc(o, lambda t, s=s: (XB, s * PG(t), 0)); windows(o, WB); o = prism_xz("Pad plate", PADP, *(sorted((s * 2.32, s * 2.85))), M_STL); bevel_mod(o, .06, 2); bake_loc(o, lambda t, s=s: (XB, s * PG(t), 0)); windows(o, WB)
    o = cyl("Piston", 1.9, 2.2, (XB, s * 4.2, 10.4), M_STL, 48, None, "Y"); bake_loc(o, lambda t, s=s: (0, s * PG(t), 0)); windows(o, WB)
CA = prism_xz("Caliper B", [(r_ * math.cos(a), r_ * math.sin(a)) for r_, A_ in ((16.4, range(56, 125, 4)), (7.8, range(124, 55, -4))) for a in (math.radians(q) for q in A_)], -6.4, 6.4, M_CALG); CA.location = (XB, 0, 0); bevel_mod(CA, .5, 4); idc = cyl("cut", 14.7, 6.6, (XB, 0, 0), M_CALG, 96, None, "Y"); carve(CA, [idc]); windows(CA, WB)
for s in (-1, 1): o = arrow("Clamp arrow", 3.4, .45, M_GO, WB); o.rotation_euler = (s * -math.pi / 2, 0, 0); bake_loc(o, lambda t, s=s: (XB + .2, s * (9.6 + 1.6 * PG(t)), 11.4))


# =====================================================================================================
# L: pedal, shift lever
# =====================================================================================================
WLS = [(S_[8], C9), (S_[12], C13), (S_[18], C19)]; WLP = [(S_[16], S_[17])]
E_T = empty("Shift rig", (XL, 0, 0)); bake_rot(E_T, lambda t: (0, lerp(.34, -.38, shf(t)), 0)); o = curve_obj("Shift rod", [(0, 0, -2), (0, 0, 13)], .55, M_ALU); part(o, E_T, WLS); o = lathe("Shift knob", [(0, 12.0), (1.2, 12.0), (1.6, 13.0), (2.3, 15.2), (2.5, 17.0), (2.2, 18.6), (1.3, 19.4), (0, 19.6)], M_LEA, 64); part(o, E_T, WLS); o = lathe("Knob ring", [(1.25, 11.6), (1.75, 11.7), (1.8, 12.4), (1.3, 12.5)], M_ALU, 64, True); part(o, E_T, WLS); o = box("Knob button", -2.75, -2.1, -.7, .7, 15.6, 17.4, M_ALU, bevel=.15); part(o, E_T, WLS)
CON = box("Console", XL - 17, XL + 17, -8, 8, -8, 0, M_TRIM); bevel_mod(CON, 1.0, 5); carve(CON, [box("slot", XL - 6.2, XL + 5.8, -1.3, 1.3, -6, 2, M_BLK)]); smooth(CON); windows(CON, WLS); o = boxes("Slot rim", [(XL - 6.7, XL + 6.3, -1.75, -1.35, -.02, .22), (XL - 6.7, XL + 6.3, 1.35, 1.75, -.02, .22), (XL - 6.7, XL - 6.25, -1.75, 1.75, -.02, .22), (XL + 5.85, XL + 6.3, -1.75, 1.75, -.02, .22)], M_ALU, bevel=.08); windows(o, WLS); o = box("Boot", XL - 6.2, XL + 5.8, -1.3, 1.3, -1.6, -1.2, M_BLK); windows(o, WLS)
for i, (ch, x) in enumerate((("P", -5.2), ("R", -1.8), ("N", 1.4), ("D", 4.6))):
    m_ = emat("Gate " + ch, (1.0, .62, .18), 1.0)[0]; glow_by(m_, (lambda t: .12 + 1.6 * ease((shf(t) - .85) / .12)) if ch == "P" else (lambda t: .12 + 1.1 * ease((.15 - shf(t)) / .12)) if ch == "D" else (lambda t: .12), (1.0, .55, .14) if ch == "P" else (.35, .75, 1.0), 3.0); cu = bpy.data.curves.new("Gate " + ch, "FONT"); cu.body = ch; cu.size = 2.6; cu.extrude = .05; cu.align_x = "CENTER"; o = bpy.data.objects.new("Gate " + ch, cu); CL.objects.link(o); cu.materials.append(m_); o.location = (XL + x, -5.0, .06); windows(o, WLS)
E_F = empty("Pedal rig", (XL, 6, 21)); bake_rot(E_F, lambda t: (-.42 * ped(t), 0, 0)); o = curve_obj("Pedal arm", [(0, 0, 0), (0, .6, -8), (0, -1.5, -14), (0, -3.5, -16.5)], .8, M_DRK); part(o, E_F, WLP); o = box("Pedal pad", -4.8, 4.8, -4.9, -4.0, -20.2, -14.2, M_BLK, bevel=.35); o.rotation_euler = (0, 0, 0); part(o, E_F, WLP); o = boxes("Pedal ribs", [(-4.0, 4.0, -5.25, -4.8, -19.4 + 1.25 * k, -18.8 + 1.25 * k) for k in range(4)], M_ALU, bevel=.1); part(o, E_F, WLP); o = box("Gas pedal", XL + 9, XL + 13.4, 1.2, 2.2, -1, 9, M_BLK, bevel=.4); windows(o, WLP)
o = box("Foot wall", XL - 60, XL + 60, 14, 16, -20, 60, M_TRIM); windows(o, WLP); o = box("Foot floor", XL - 60, XL + 60, -40, 16, -7, -6, M_TRIM); windows(o, WLP); ar = arrow("Pedal arrow", 5.0, .55, M_GO, WLP); ar.rotation_euler = (math.radians(94), 0, 0); bake_loc(ar, lambda t: (XL, -12.5 + 5.5 * ped(t), 4.6 + .6 * ped(t)))

# =====================================================================================================
# light, world, volume
# =====================================================================================================
cool, warm, amb = (.58, .76, 1.0), (1.0, .80, .56), (1.0, .60, .26)
for nm, loc, sz, en, rgb, tg, W_ in (("W key", hp(-34, -34, 30), 26, 42000, cool, hp(-10, -6, 4), WW), ("W fill", hp(26, -44, 14), 30, 13000, cool, hp(0, 0, 6), WW), ("W rim", hp(-6, 34, 26), 18, 26000, amb, hp(-6, 0, 6), WW), ("W low", hp(-26, -22, 5), 9, 3600, amb, hp(-13, -8, 3), WA), ("W ghost", hp(2, 0, 34), 26, 16000, cool, hp(0, 0, 5), WGH),
    ("G key", (XG - 16, -26, 30), 12, 17000, warm, gp_(0, 0, 2), WG), ("G fill", (XG + 24, -26, 8), 16, 6000, cool, gp_(0, 0, 0), WG), ("G top", (XG + 8, -6, 34), 8, 9000, amb, gp_(0, 0, 4), WG), ("G in", (XG - 2, -14, 4), 6, 2200, (1, .92, .8), gp_(0, 3, 0), WG),
    ("B key", (XB - 14, -26, 34), 14, 30000, warm, (XB, 0, 6), WB), ("B fill", (XB + 24, -26, 4), 14, 7000, cool, (XB, 0, 4), WB), ("B rim", (XB + 10, 22, 22), 10, 14000, amb, (XB, 0, 8), WB),
    ("L key", (XL - 20, -22, 30), 12, 14000, warm, (XL, 0, 6), WL), ("L fill", (XL + 24, -22, 12), 14, 5200, cool, (XL, 0, 6), WL), ("P front", (XL - 12, -30, 22), 10, 26000, warm, (XL, 2, 4), WLP), ("L rim", (XL + 8, 9, 30), 7, 9000, cool, (XL, 0, 8), WL)): _, d_ = area(nm, loc, sz, 0, rgb, tg); lit(d_, W_, en)
spot("Beam lamp", hp(10, 13, 83), hp(-4, 2, 0), 420000, (1.0, .70, .38), 58, WW, 1.0); spot("Beam lamp 2", hp(-95, 13, 83), hp(-95, 2, 0), 260000, (1.0, .70, .38), 58, WW, 1.0); spot("Beam G", (XG + 26, -20, 40), gp_(1, 0, 3), 60000, (1.0, .86, .62), 24, WG); spot("Beam B", (XB + 26, -18, 34), (XB, 0, 6), 50000, warm, 24, WB); finish_lights()
sky([(0.0, (.012, .016, .026)), (.25, (.016, .024, .044)), (.45, (.012, .021, .046)), (1.0, (.004, .007, .018))], 1.0)
haze("Air W", (-130, 130, -30, 80, .37, 92), .0007, WW); haze("Air G", (XG - 22, XG + 28, -24, 12, -7, 40), .0030, WG); haze("Air B", (XB - 24, XB + 28, -22, 14, -16, 32), .0030, WB)
FST = lambda t, d: 5.6 if d < 30 else 8.0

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
W0, W1 = hp(-24.5, -25.5, 4.6), hp(-13.0, -7.0, 4.0)
SHOTS = [
    (0.0, W0, W1, 40, "cut"), (C2 - .02, hp(-23.0, -24.0, 4.0), hp(-13.6, -7.0, 3.8), 40),
    (C2, hp(-62, -40, 8.5), hp(-2.5, 0, 5.4), 50, "cut"), (T1 - .02, hp(-50, -38, 7.0), hp(-2.5, 0, 5.2), 50),
    (T1, (XG + 11, -34, 20), gp_(-1.6, 0, 4.4), 50, "cut"), (S_[1] - .02, (XG + 2, -19, 17.0), gp_(-.8, 0, 5.4), 50),
    (S_[1], hp(-34, -48, 5.0), hp(-3, 0, 6.0), 50, "cut"), (S_[2] - .02, hp(-31, -45, 5.0), hp(-3, 0, 6.0), 50),
    (S_[2], hp(-54, -38, 7.5), hp(-3.5, 0, 5.2), 50, "cut"), (S_[3] - .02, hp(-38, -34, 8.0), hp(-2.6, 0, 5.4), 50),
    (S_[3], (XG - 9, -27, 19), gp_(-1.8, 0, 5.2), 50, "cut"), (S_[4], (XG - 1, -16.5, 16.4), gp_(-.2, 0, 5.4), 50), (S_[4] + .9, (XG, -16.0, 16.2), gp_(0, 0, 5.4), 50), (S_[5] - .02, (XG + 3, -58, 14), gp_(0, 0, .8), 50),
    (S_[5], hp(-50, -78, 24), hp(-1, 0, 6.0), 50, "cut"), (S_[6] - .02, hp(-14, -46, 15), hp(1.5, 0, 5.6), 50),
    (S_[6], (XG + 14, -56, 24), gp_(0, 0, .8), 50, "cut"), (C8 - .02, (XG - 8, -44, 16), gp_(-.5, 0, 1.4), 50),
    (C8, hp(-58, -50, 15), hp(-6, 0, 5.0), 50, "cut"), (S_[8] - .02, hp(-46, -36, 10), hp(-9.5, 0, 4.4), 50),
    (S_[8], (XL + 15, -42, 26), (XL - .5, 0, 7.0), 50, "cut"), (C9 - .02, (XL + 11, -38, 24), (XL - 1.0, 0, 7.0), 50),
    (C9, (XG + 4, -30, 17), gp_(-1.2, 0, 5.2), 50, "cut"), (S_[9], (XG + 1, -24, 16.5), gp_(-1.2, 0, 5.6), 50), (S_[10] - .02, (XG - 3, -27, 17), gp_(-1.6, 0, 5.0), 50),
    (S_[10], hp(-44, -40, 13), hp(-5, 0, 5.0), 50, "cut"), (S_[11] - .02, hp(-40, -37, 12), hp(-4, 0, 5.0), 50),
    (S_[11], hp(-46, -74, 20), hp(-1, 0, 8.0), 50, "cut"), (C12 - .02, hp(-34, -62, 16), hp(-1, 0, 7.0), 50),
    (C12, (XG + 9, -20, 17), gp_(.4, 0, 5.4), 50, "cut"), (S_[12] - .02, (XG + 5, -14.5, 15.6), gp_(.7, 0, 5.3), 50),
    (S_[12], (XL - 13, -42, 25), (XL, 0, 7.0), 50, "cut"), (C13 - .02, (XL - 10, -37, 23), (XL + .3, 0, 7.2), 50),
    (C13, (XG + 6, -34, 18), gp_(-1.0, 0, 4.4), 50, "cut"), (S_[14] - .02, (XG - 1, -30, 17), gp_(-1.2, 0, 5.0), 50),
    (S_[14], (XG + 7, -13.5, 15.4), gp_(.7, 0, 5.4), 50, "cut"), (S_[15] - .02, (XG + 4, -15.5, 15.4), gp_(.3, 0, 5.8), 50),
    (S_[15], (XG + 10, -52, 20), gp_(0, 0, 1.4), 50, "cut"), (S_[16] - .02, (XG + 4, -46, 17), gp_(-.4, 0, 2.0), 50),
    (S_[16], (XL - 34, -30, 16), (XL, -1.5, 7.5), 50, "cut"), (S_[17] - .02, (XL - 29, -26, 14), (XL, -1.5, 7.5), 50),
    (S_[17], (XB + 27, -22, 45), (XB, 0, 8.0), 50, "cut"), (S_[18] - .02, (XB + 25, -13, 45), (XB, 0, 8.8), 50),
    (S_[18], (XL + 14, -40, 25), (XL - .5, 0, 7.0), 50, "cut"), (C19 - .02, (XL + 12, -38, 24), (XL - .8, 0, 7.0), 50),
    (C19, (XG + 3, -27, 17), gp_(-1.2, 0, 5.4), 50, "cut"), (S_[19] - .02, (XG, -24, 16.5), gp_(-1.2, 0, 5.6), 50),
    (S_[19], hp(-58, -50, 17), hp(-3, 0, 5.4), 50, "cut"), (C20 - .02, hp(-50, -44, 13), hp(-5, 0, 5.0), 50),
    (C20, (XG - 6, -30, 18), gp_(-1.6, 0, 5.0), 50, "cut"), (S_[20] - .02, (XG - 3, -27, 17), gp_(-1.6, 0, 5.2), 50), (S_[20], (XG - 3, -27, 17), gp_(-1.6, 0, 5.2), 50), (S_[21] - .02, (XG + 4, -15.5, 15.8), gp_(.5, 0, 5.4), 50),
    (S_[21], (XB - 27, -20, 43), (XB, 0, 8.2), 50, "cut"), (S_[22] - .02, (XB - 24, -13, 42), (XB, 0, 8.8), 50),
    (S_[22], hp(-44, -46, 12), hp(-6, -2, 5.2), 40, "cut"), (DUR, W0, W1, 40),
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
