# Fridge cold path (3d-151). 1 unit = 10 cm. Fridge at 0, door hinge on the right, back wall at +y, cut views from the left (-x).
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
random.seed(151)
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
C2 = 1.95; T_FLAP, T_SPOT, T_FREEZE, T_VENTS, T_SHELV, T_DOOR8, T_OPEN, T_SWINGS = K("flap", 4), K("spot", 5), K("freeze", 5), K("vents", 8), K("shelves", 8), K("door", 8), K("open", 9), K("swings", 10)
T_FORTY, T_SHOVE, T_SLUSH, T_SWEET, T_BREATHE = K("forty", 13), K("shove", 14), K("slush", 16), K("sweet", 17), K("breathe", 17); T_KET, T_SAU, T_SODA = K("ketchup", 19), K("sauces", 19), K("soda", 19)
C6 = T_SHELV - .25; C10 = S_[10] + 2.2; C16 = S_[16] + 1.5
CUTS_ = mkcuts([C2, S_[2], S_[3], S_[4], T_FLAP - .4, S_[5], S_[6], S_[8], C6, S_[9], S_[10], C10, S_[12], S_[13], S_[14], S_[15], C16, S_[17], S_[18], S_[20], S_[21]])
WC = [(C2, S_[2]), (S_[4], S_[5]), (S_[6], S_[9]), (S_[12], S_[13]), (S_[14], S_[18])]   # cut views from the side
WF = [(0, C2), (S_[2], S_[4]), (S_[5], S_[6]), (S_[9], S_[12]), (S_[13], S_[14]), (S_[18], DUR)]
WZ = [(S_[3], S_[4])]; WMD = [(0, S_[14]), (S_[21], DUR)]; WMS = [(S_[14], S_[18])]
T_OP2 = S_[22] - .15
MARKS = {"open": T_OPEN - .10, "swing": S_[10] + .45, "flap": T_FLAP, "slide": T_SWEET, "open2": T_OP2, "close": S_[21] + .02}
AMAX = math.radians(122)
def dang(t):
    """door angle: 0 closed"""
    if t < C2: return AMAX
    if S_[2] <= t < S_[4] or S_[5] <= t < S_[6]: return AMAX
    if S_[9] <= t < S_[10]: return AMAX * ease((t - MARKS["open"]) / .75)
    if S_[10] <= t < C10: return AMAX * ease((t - MARKS["swing"]) / 1.25) if t >= MARKS["swing"] else 0.0
    if C10 <= t < S_[12] or S_[13] <= t < S_[14] or S_[18] <= t < S_[21]: return AMAX
    if t >= S_[21]: return AMAX * .55 * (1 - ease((t - S_[21]) / .5)) if t < T_OP2 else AMAX * ease((t - T_OP2) / 1.4)
    return 0.0
fang = lambda t: AMAX if t < C2 or S_[2] <= t < S_[4] or S_[5] <= t < S_[6] else (AMAX * .55 * (1 - ease((t - S_[21]) / .5)) if t < T_OP2 else AMAX * ease((t - T_OP2) / 1.4)) if t >= S_[21] else 0.0
lamp = lambda t: 1.0 if inwin(t, WC) or (S_[3] <= t < S_[4]) else clamp01(dang(t) / math.radians(14))
flap = lambda t: 1.0 if t >= S_[5] or t < S_[4] else ease((t - T_FLAP + .05) / .30)
mjy = lambda t: (lerp(-.35, .98, ease((t - T_SHOVE + .1) / .45)) if t < S_[17] else lerp(.98, -.15, ease((t - T_SWEET + .05) / .7)))   # milk on the shelf, y
frz = lambda t: ease((t - S_[16] - .35) / 2.2) if S_[14] <= t < S_[17] else 0.0
blk = lambda t: 1.0 - ease((t - T_SHOVE - .15) / .3) if S_[14] <= t < S_[17] else ease((t - T_SWEET - .4) / .5) if S_[17] <= t < S_[18] else 1.0
# ---------- materials ----------
M_ENA = plastic("Enamel", (.70, .72, .72), .22, 0, .015); coat(M_ENA, .8, .06); M_LIN = plastic("Liner", (.74, .79, .82), .32, .15, .02); M_FOAM, _b = mat("Foam cut", (.80, .52, .16), .8); noise_bump(M_FOAM, 24.0, .3); M_RUB = plastic("Gasket", (.10, .10, .11), .6); M_STLB = plastic("Handle", (.62, .64, .67), .24); bsdf_of(M_STLB).inputs["Metallic"].default_value = 1.0
M_GLS, _b = mat("Shelf glass", (.55, .85, .90), .02, alpha=.16); coat(M_GLS, 1.0, .02); M_GED, _b = mat("Glass edge", (.38, .72, .74), .08, alpha=.75); M_BIN, _b = mat("Clear bin", (.72, .88, .95), .06, alpha=.11); coat(M_BIN, 1.0, .03)
M_ALUF, _b = mat("Fin", (.80, .86, .92), .30, .8); M_COP, _b = mat("Tube", (.75, .36, .16), .24, 1.0); M_FRO, _b = mat("Frost", (.88, .95, 1.0), .55); noise_bump(M_FRO, 8.0, .6); M_FAN = plastic("Fan", (.05, .055, .065), .34); M_DUC = plastic("Duct", (.42, .47, .52), .5); M_DRK, _b = mat("Vent dark", (.004, .008, .016), .7)
M_MLK, _b = mat("Milk", (.90, .89, .84), .30); coat(M_MLK, .5, .08); M_JUG, _b = mat("Jug", (.86, .90, .92), .22, alpha=.34); coat(M_JUG, .8, .08); M_CAPB = plastic("Milk cap", (.02, .13, .55), .30); M_MCUT, _b = mat("Milk cut", (.93, .92, .88), .22); coat(M_MCUT, .6, .06)
for m_ in (M_MLK, M_MCUT):
    b = bsdf_of(m_)
    try: b.inputs["Subsurface Weight"].default_value = .35; b.inputs["Subsurface Radius"].default_value = (.5, .4, .3); b.inputs["Subsurface Scale"].default_value = .12
    except Exception: pass
glow_by(M_MCUT, frz, (.20, .55, 1.0), .28); M_ICE, _b = mat("Ice", (.55, .82, 1.0), .10, alpha=.85); coat(M_ICE, 1.0, .03); bsdf_of(M_ICE).inputs["Emission Color"].default_value = (.35, .70, 1.0, 1); bsdf_of(M_ICE).inputs["Emission Strength"].default_value = .55; M_DEW, _b = mat("Dew", (.85, .95, 1.0), .02, alpha=.45); coat(M_DEW, 1.0, .01)
M_KET = plastic("Red sauce", (.55, .012, .008), .22, .1); M_MUS = plastic("Yellow sauce", (.85, .45, .02), .24, .1); M_SOY, _b = mat("Dark sauce", (.035, .010, .004), .06); coat(M_SOY, 1.0, .02); M_WHC = plastic("White cap", (.75, .75, .73), .35); M_CANR, _b = mat("Can", (.05, .35, .42), .24, .7); coat(M_CANR, .8, .06); M_CANO, _b = mat("Can 2", (.80, .28, .04), .24, .7); coat(M_CANO, .8, .06); M_ALU, _b = mat("Can top", (.80, .82, .85), .22, 1.0); M_JAR, _b = mat("Jar glass", (.75, .90, .88), .04, alpha=.24); coat(M_JAR, 1.0, .02); M_JAM = plastic("Jam", (.28, .015, .05), .25, .1); M_PIK = plastic("Pickle", (.22, .30, .03), .30, .1); M_LID, _b = mat("Lid", (.72, .56, .20), .3, .9); M_LEAF = plastic("Leaf", (.09, .33, .05), .45, .1, .4); M_TOM = plastic("Tomato", (.70, .05, .02), .2, .15); M_CHZ = plastic("Cheese", (.90, .55, .08), .4, .2); M_BOX1 = plastic("Box", (.78, .72, .58), .6); M_EGG = plastic("Egg", (.80, .58, .42), .5, .1)
M_TILE = pbr("interior_tiles", .06, 0, "Floor tiles", .55); coat(M_TILE, .8, .06); M_WALL = pbr("painted_plaster_wall", .05, 0, "Wall", .55); M_CAB = plastic("Cabinet", (.10, .045, .022), .45, 0, .2); M_TOPC, _b = mat("Counter", (.05, .05, .055), .10); coat(M_TOPC, 1.0, .03); M_PEN, _b = emat("Pendant", (1.0, .60, .24), 9.0); M_LED, _b = emat("Fridge lamp", (.85, .95, 1.0), 1.0); glow_by(M_LED, lamp, (.82, .93, 1.0), 9.0)
def by_y(name, gain, alpha=1.0, y0=2.2, y1=-3.2, amt=None):
    """glow whose colour runs from cold blue at the back to orange at the door"""
    m_, b = emat(name, (.3, .6, 1.0), gain, alpha); nt = m_.node_tree; g = G(nt); e = next(n for n in nt.nodes if n.type in ("BSDF_PRINCIPLED", "EMISSION")); ge = g.N.new("ShaderNodeNewGeometry"); x_ = g.N.new("ShaderNodeSeparateXYZ"); g.L(ge.outputs["Position"], x_.inputs[0]); u = g.smooth(x_.outputs[1], y1, y0, 1.0, 0.0); r = g.ramp(u, [(0.0, (.03, .28, 1.0)), (.45, (.30, .72, 1.0)), (.68, (.95, .92, .80)), (1.0, (1.0, .30, .03))]); g.L(r, e.inputs["Emission Color"] if e.type == "BSDF_PRINCIPLED" else e.inputs["Color"]); return m_, e, g
M_AIR = by_y("Air bead", 4.0)[0]; M_HOTB, _b = emat("Warm bead", (1.0, .40, .06), 4.0); M_VEN = emat("Vent glow", (.2, .6, 1.0), 1.0)[0]; glow_by(M_VEN, lambda t: (.8 + .5 * math.sin(t * 6)) * ((.14 if inwin(t, WC) else .4) + 1.6 * seg_on(t, T_SPOT - .2, S_[6], .4)), (.12, .52, 1.0), 2.2); M_FLP, _b = emat("Flap", (1.0, .42, .05), 1.3); M_PATH, _b = emat("Duct line", (.16, .58, 1.0), .5)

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
# kitchen (front views only)
# =====================================================================================================
def k_(o, wins=WF): windows(o, wins); return o
k_(box("Floor", -60, 60, -60, 12, -.4, 0, M_TILE)); k_(box("Wall", -60, 60, 5.2, 5.6, 0, 40, M_WALL))
for a, b in ((-34, -4.6), (4.6, 34)): k_(box("Base cabinets", a, b, -2.4, 5.2, .8, 8.6, M_CAB)); k_(box("Counter", a, b, -2.9, 5.2, 8.6, 9.0, M_TOPC, bevel=.08)); k_(box("Upper cabinets", a, b, 1.6, 5.2, 14.4, 22, M_CAB))
k_(boxes("Cabinet gaps", [(x, x + .06, -2.46, -2.38, 1.0, 8.4) for x in (-29, -24, -19, -14, -9, 9, 14, 19, 24)], M_DRK)); k_(boxes("Cabinet pulls", [(x + .7, x + .9, -2.75, -2.55, 6.2, 7.8) for x in (-29, -24, -19, -14, -9, 9, 14, 19, 24)], M_STLB, bevel=.04))
for x in (-13, 13): k_(cyl("Pendant rod", .06, 16, (x, -4, 30), M_DRK, 12)); k_(lathe("Pendant shade", [(.3, 22.4), (.5, 22.2), (2.2, 20.4), (2.1, 20.35), (.4, 22.0)], M_TOPC, 64)).location = (x, -4, 0); o = k_(sphere("Pendant bulb", .75, M_PEN, (x, -4, 20.7), 3))
# =====================================================================================================
# the fridge: freezer on top, duct behind the back panel, evaporator and fan in the freezer
# =====================================================================================================
WA_ = [(0, DUR)]; ZD = 11.6; ZT = 17.4
o = box("Right wall", 3.15, 3.8, -3.35, 3.8, .5, ZT, M_ENA, bevel=.12); o = box("Right liner", 3.05, 3.16, -3.3, 3.2, 1.2, 16.8, M_LIN); k_(box("Left wall", -3.8, -3.15, -3.35, 3.8, .5, ZT, M_ENA, bevel=.12)); k_(box("Left liner", -3.16, -3.05, -3.3, 3.2, 1.2, 16.8, M_LIN))
box("Back wall", -3.2, 3.2, 3.25, 3.8, .5, ZT, M_FOAM); box("Back liner", -3.15, 3.15, 3.16, 3.26, 1.2, 16.8, M_LIN); box("Top wall", -3.2, 3.2, -3.35, 3.3, 16.8, ZT, M_FOAM); box("Top skin", -3.2, 3.2, -3.36, 3.8, ZT - .02, ZT + .06, M_ENA); box("Bottom", -3.2, 3.2, -3.35, 3.3, .5, 1.2, M_FOAM); box("Divider", -3.15, 3.15, -3.3, 2.62, ZD, ZD + .8, M_FOAM); boxes("Liners", [(-3.13, 3.13, -3.34, 2.60, ZD - .06, ZD), (-3.13, 3.13, -3.34, 2.60, ZD + .8, ZD + .86), (-3.13, 3.13, -3.34, 3.2, 1.2, 1.26), (-3.13, 3.13, -3.34, 3.2, 16.74, 16.8), (-3.2, 3.2, -3.38, -3.33, ZD - .05, ZD + .85), (-3.2, 3.2, -3.38, -3.33, 16.75, ZT), (-3.2, 3.2, -3.38, -3.33, .5, 1.25)], M_LIN)
boxes("Feet", [(x, x + .8, y, y + .8, 0, .5) for x in (-3.4, 2.6) for y in (-2.8, 2.6)], M_FAN)
windows(boxes("Cut edge", [(-3.24, -3.18, 3.25, 3.8, .5, ZT), (-3.24, -3.18, -3.35, 3.8, 16.8, ZT), (-3.24, -3.18, -3.35, 3.8, .5, 1.2), (-3.24, -3.18, -3.3, 2.62, ZD, ZD + .8)], M_FOAM), WC); windows(boxes("Cut skin", [(-3.27, -3.17, 3.74, 3.86, .45, ZT + .06), (-3.27, -3.17, -3.4, 3.86, ZT - .02, ZT + .1), (-3.27, -3.17, -3.4, 3.86, .42, .54)], M_ENA), WC)
# back panel of the fridge room with four vents, duct behind it
VZ = [10.2, 7.55, 5.25, 2.6]; bp = box("Back panel", -3.1, 3.1, 2.24, 2.36, 1.26, ZD - .06, M_LIN); carve(bp, [box("slot", -1.25, 1.25, 2.0, 2.6, z - .22, z + .22, M_LIN) for z in VZ]); boxes("Vent slats", [(-1.25, 1.25, 2.20, 2.34, z - .20 + .13 * k, z - .16 + .13 * k) for z in VZ for k in range(4)], M_LIN); o = boxes("Vent frames", [q for z in VZ for q in ((-1.42, 1.42, 2.14, 2.26, z + .22, z + .33), (-1.42, 1.42, 2.14, 2.26, z - .33, z - .22), (-1.42, -1.25, 2.14, 2.26, z - .33, z + .33), (1.25, 1.42, 2.14, 2.26, z - .33, z + .33))], M_ENA, bevel=.03); o = boxes("Vent glow", [(-1.22, 1.22, 2.40, 2.44, z - .19, z + .19) for z in VZ], M_VEN); no_diffuse(o)
boxes("Duct side", [(1.35, 1.45, 2.36, 3.16, 1.6, 15.9)], M_DUC); windows(boxes("Duct side L", [(-1.45, -1.35, 2.36, 3.16, 1.6, 15.9)], M_DUC), WF); boxes("Duct lines", [(1.28, 1.34, 2.72, 2.78, 2.0, 15.4)], M_PATH)
E_FL = empty("Flap rig", (0, 3.10, ZD + .5)); bake_rot(E_FL, lambda t: (-1.35 * flap(t), 0, 0)); o = box("Flap", -1.3, 1.3, -.70, 0, -.07, .07, M_FLP, bevel=.02); adopt(E_FL, o); o = cyl("Flap pin", .07, 2.8, (0, 0, 0), M_STLB, 16, None, "X"); adopt(E_FL, o)
# freezer: panel, coil, fins, fan
WPN = [(a, b) for a, b in ((0, S_[3]), (S_[4], DUR))]; fp = box("Freezer panel", -3.1, 3.1, 1.42, 1.52, ZD + .86, 16.74, M_LIN); carve(fp, [cyl("fan hole", .95, 1, (0, 1.5, 15.55), M_LIN, 64, None, "Y")]); windows(fp, [(0, C2), (S_[2], S_[3]), (S_[5], S_[6]), (S_[9], S_[12]), (S_[13], S_[14]), (S_[18], DUR)]); M_PG, _b = mat("Panel ghost", (.6, .85, 1.0), .06, alpha=.10); coat(M_PG, 1.0, .03); fg = box("Freezer panel ghost", -3.1, 3.1, 1.42, 1.50, ZD + .86, 16.74, M_PG); carve(fg, [cyl("fan hole", .95, 1, (0, 1.5, 15.55), M_PG, 64, None, "Y")]); windows(fg, WC + WZ)
for i in range(5): z = 12.85 + .42 * i; curve_obj("Coil tube", [(-2.7, 1.98, z), (2.6, 1.98, z), (2.85, 1.98, z + .10), (2.9, 1.98, z + .21), (2.85, 1.98, z + .32), (2.6, 1.98, z + .42)] if i % 2 == 0 else [(2.7, 1.98, z), (-2.6, 1.98, z), (-2.85, 1.98, z + .10), (-2.9, 1.98, z + .21), (-2.85, 1.98, z + .32), (-2.6, 1.98, z + .42)], .085, M_COP)
FIN = src(box("Fin src", -.012, .012, -.34, .34, -1.05, 1.05, M_ALUF)); instances("Fins", [(-2.5 + 5.0 * k / 49, 1.98, 13.75) for k in range(50)], FIN); Rf = random.Random(4); FRS = src(sphere("Frost src", 1.0, M_FRO, sub=1, lump=.5)); P = [(-2.5 + 5.0 * Rf.randrange(50) / 49, 1.98 - .34 * Rf.choice((1, 1, 1, -1)) + Rf.gauss(0, .03), 13.75 + Rf.uniform(-1.08, 1.08)) for _ in range(2600)] + [(Rf.uniform(-2.8, 2.8), 1.98 + Rf.uniform(-.12, .12), 12.85 + .42 * Rf.randrange(5) + Rf.gauss(0, .06)) for _ in range(500)]; instances("Frost", P, FRS, [(Rf.uniform(0, 6), Rf.uniform(0, 6), 0) for _ in P], [(q, q, q) for q in (Rf.uniform(.025, .075) for _ in P)])
fan = integ(lambda t: 1.0); E_FN = empty("Fan rig", (0, 1.62, 15.55)); bake_rot(E_FN, lambda t: (0, -11.0 * fan(t), 0)); bm = bmesh.new(); add_cyl(bm, .26, .34, (0, 0, 0), 32, 0, None, "Y")
for k in range(5):
    a = k * 2 * math.pi / 5; Q = [Vector((r_ * math.cos(a + d), y, r_ * math.sin(a + d))) for r_, d, y in ((.22, -.35, -.10), (.86, -.30, -.16), (.88, .34, .14), (.22, .40, .10))]; vs = [bm.verts.new(q) for q in Q] + [bm.verts.new(q + Vector((0, .035, 0))) for q in Q]
    for f in ((0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)): bm.faces.new([vs[i] for i in f])
bmesh.ops.recalc_face_normals(bm, faces=bm.faces); o = mesh_obj("Fan", bm, M_FAN); adopt(E_FN, o); o = lathe("Fan ring", [(.93, -.2), (1.12, -.2), (1.12, .2), (.93, .2)], M_ENA, 64, True); o.rotation_euler = (math.pi / 2, 0, 0); o.location = (0, 1.5, 15.55); cyl("Fan motor", .3, .5, (0, 2.0, 15.55), M_FAN, 32, None, "Y")
for z in (14.55,): box("Freezer shelf", -3.05, 3.05, -2.9, 1.3, z, z + .08, M_GLS)
Rz = random.Random(9); boxes("Freezer packs", [(-2.7, -1.0, -2.2, .6, 12.5, 13.5), (-.7, .9, -2.4, .4, 12.5, 13.1), (-.6, .8, -2.2, .2, 13.12, 13.7), (1.3, 2.8, -2.3, .7, 12.5, 14.0), (-2.6, -.9, -2.0, .8, 14.66, 15.4), (1.2, 2.7, -2.2, .6, 14.66, 15.2)], M_BOX1, bevel=.10); boxes("Freezer bags", [(-2.5, -1.2, -2.24, -2.18, 12.7, 13.3), (1.5, 2.6, -2.34, -2.28, 12.8, 13.7), (1.4, 2.5, -2.24, -2.18, 14.8, 15.1)], M_CAPB, bevel=.05)
# shelves, drawer, lamp
SH = [8.95, 6.05, 3.85]
for z in SH: box("Shelf", -3.05, 3.05, -1.45, 2.1, z, z + .09, M_GLS); boxes("Shelf edge", [(-3.05, 3.05, -1.55, -1.42, z - .05, z + .16), (-3.05, 3.05, 2.06, 2.14, z - .05, z + .2)], M_GED, bevel=.03)
box("Drawer", -2.95, 2.95, -1.5, 1.9, 1.35, 3.5, M_BIN, bevel=.12); boxes("Drawer lip", [(-2.95, 2.95, -1.62, -1.48, 3.1, 3.5)], M_ENA, bevel=.05); boxes("Fridge lamp", [(-1.6, 1.6, -1.2, -.6, ZD - .14, ZD - .07)], M_LED)
# food
def at_(o, x, y, z, par=None, wins=None):
    o.location = (x, y, z)
    if par: adopt(par, o)
    if wins is not None: windows(o, wins)
    return o
def jar(x, y, z, r_, h, mc, par=None, wins=None): return [at_(lathe("Jar", [(0, 0), (r_ * .92, 0), (r_, .06), (r_, h * .80), (r_ * .8, h * .88), (r_ * .8, h * .93)], M_JAR, 40), x, y, z, par, wins), at_(lathe("Jar fill", [(0, .05), (r_ * .88, .05), (r_ * .93, .12), (r_ * .93, h * .68), (0, h * .70)], mc, 40), x, y, z, par, wins), at_(lathe("Jar lid", [(0, h * .90), (r_ * .86, h * .90), (r_ * .86, h), (0, h)], M_LID, 40), x, y, z, par, wins)]
def squeeze(x, y, z, r_, h, mc, par=None, wins=None): return [at_(lathe("Sauce", [(0, 0), (r_ * .92, 0), (r_, .08), (r_, h * .42), (r_ * .86, h * .55), (r_ * .92, h * .72), (r_ * .5, h * .84), (r_ * .42, h * .86)], mc, 48), x, y, z, par, wins), at_(lathe("Sauce cap", [(0, h * .84), (r_ * .52, h * .84), (r_ * .50, h * .92), (r_ * .22, h * .94), (r_ * .10, h), (0, h)], M_WHC, 32), x, y, z, par, wins)]
def longb(x, y, z, r_, h, mc, par=None, wins=None): return [at_(lathe("Bottle", [(0, 0), (r_ * .95, 0), (r_, .06), (r_, h * .55), (r_ * .8, h * .66), (r_ * .32, h * .78), (r_ * .30, h * .93)], mc, 48), x, y, z, par, wins), at_(lathe("Bottle cap", [(0, h * .92), (r_ * .36, h * .92), (r_ * .36, h), (0, h)], M_CANO, 24), x, y, z, par, wins)]
def can(x, y, z, m_, par=None, wins=None): return [at_(lathe("Can", [(.24, 0), (.32, .10), (.33, .14), (.33, 1.02), (.27, 1.16)], m_, 48), x, y, z, par, wins), at_(lathe("Can top", [(0, 1.13), (.23, 1.13), (.25, 1.19), (.275, 1.19), (.28, 1.14)], M_ALU, 48), x, y, z, par, wins)]
jar(-2.3, .8, SH[0] + .1, .42, 1.15, M_JAM); jar(-1.35, 1.1, SH[0] + .1, .36, .95, M_PIK); [can(1.9 + .72 * (k % 2), .9 - .75 * (k // 2), SH[0] + .1, M_CANR) for k in range(4)]; box("Carton", -.35, .75, .3, 1.4, SH[0] + .1, SH[0] + 1.9, M_BOX1, bevel=.06)
o = lathe("Bowl", [(0, 0), (.5, 0), (1.0, .55), (1.1, .85), (1.03, .85), (.9, .55), (0, .16)], M_CAPB, 64); o.location = (1.8, .2, SH[1] + .1); TOM = src(sphere("Tomato src", .34, M_TOM, sub=3)); instances("Tomatoes", [(1.8 + a, .2 + b, SH[1] + c_) for a, b, c_ in ((.42, 0, .75), (-.2, .4, .75), (-.25, -.38, .75), (.05, .02, 1.12))], TOM); o = lathe("Cheese", [(0, 0), (.85, 0), (.88, .08), (.88, .62), (.8, .7), (0, .7)], M_CHZ, 64); o.location = (-1.9, .7, SH[1] + .1); windows(o, [(0, S_[14]), (S_[18], DUR)])
o = box("Egg tray", .2, 2.7, -.9, 1.1, SH[2] + .1, SH[2] + .5, M_BOX1, bevel=.08); EGG = src(sphere("Egg src", .24, M_EGG, sub=3)); instances("Eggs", [(.45 + .5 * i, -.65 + .5 * j, SH[2] + .62) for i in range(5) for j in range(4)], EGG, None, [(1, 1, 1.25)] * 20)
LF = src(sphere("Leaf src", 1.0, M_LEAF, sub=3, lump=.45)); instances("Greens", [(-2.0 + .95 * i, -.3 + .9 * j, 2.15 + .12 * ((i + j) % 2)) for i in range(5) for j in range(2)], LF, [(i * .7, i * 1.3, j) for i in range(5) for j in range(2)], [(.62, .55, .52)] * 10)
# doors (local origin at the hinge: x from -7.6 to 0, inside faces +y)
HG = (3.8, -3.42); E_D = empty("Door rig", (HG[0], HG[1], 0)); bake_rot(E_D, lambda t: (0, 0, dang(t))); E_Z = empty("Freezer door rig", (HG[0], HG[1], 0)); bake_rot(E_Z, lambda t: (0, 0, fang(t)))
def dr(o, par=E_D, wins=None):
    adopt(par, o)
    if wins is not None: windows(o, wins)
    return o
for par, z0, z1 in ((E_D, .55, 11.9), (E_Z, 12.05, ZT)):
    dr(box("Door skin", -7.6, 0, -.72, -.45, z0, z1, M_ENA, bevel=.10), par); dr(box("Door core", -7.55, -.05, -.5, -.08, z0 + .05, z1 - .05, M_ENA, bevel=.05), par); dr(boxes("Door gasket", [(-7.4, -.2, -.10, .04, z0 + .15, z0 + .4), (-7.4, -.2, -.10, .04, z1 - .4, z1 - .15), (-7.4, -7.15, -.10, .04, z0 + .15, z1 - .15), (-.45, -.2, -.10, .04, z0 + .15, z1 - .15)], M_RUB, bevel=.05), par); dr(box("Door liner", -7.0, -.6, -.12, .10, z0 + .5, z1 - .5, M_LIN, bevel=.08), par)
    dr(curve_obj("Door handle", [(-7.1, -.72, z0 + 1.0 if par is E_Z else z1 - 5.0), (-7.1, -1.15, z0 + 1.15 if par is E_Z else z1 - 4.8), (-7.1, -1.15, z0 + 3.6 if par is E_Z else z1 - 1.0), (-7.1, -.72, z0 + 3.75 if par is E_Z else z1 - .8)], .14, M_STLB), par)
BZ = [1.35, 5.0, 8.1]
for z, h in zip(BZ, (1.25, 1.0, .9)): dr(boxes("Bin", [(-6.9, -.7, 1.62, 1.70, z, z + h), (-6.9, -6.82, .08, 1.7, z, z + h), (-.78, -.7, .08, 1.7, z, z + h)], M_BIN)); dr(boxes("Bin rail", [(-6.95, -.65, 1.58, 1.76, z + h - .10, z + h + .06), (-6.95, -.65, 1.58, 1.76, z - .08, z + .08)], M_ENA, bevel=.04)); dr(box("Bin floor", -6.9, -.7, .08, 1.7, z - .06, z + .04, M_LIN))
for z in (13.0, 15.0): dr(boxes("Freezer bin", [(-6.9, -.7, 1.1, 1.18, z, z + .8)], M_BIN), E_Z); dr(box("Freezer bin floor", -6.9, -.7, .08, 1.15, z - .06, z + .04, M_LIN), E_Z)
jar(-1.6, .85, BZ[1] + .05, .42, 1.3, M_PIK, E_D); longb(-2.7, .85, BZ[1] + .05, .36, 2.3, M_SOY, E_D); jar(-5.9, .85, BZ[2] + .05, .40, 1.1, M_JAM, E_D); jar(-4.9, .85, BZ[2] + .05, .40, 1.1, M_PIK, E_D)
# the milk jug: 15 cm square, 26 cm tall, handle on one side
JS = [(0, .62, .62, 6), (.05, .70, .70, 6), (.12, .74, .74, 6), (1.35, .74, .74, 6), (1.55, .70, .72, 5), (1.80, .54, .60, 3.5), (2.02, .36, .40, 2.6), (2.18, .235, .235, 2), (2.36, .22, .22, 2)]; oxj = lambda z: -.10 * clamp01((z - 1.4) / .7)
def dense(S0, n=5): return [tuple(lerp(a, b, k / n) for a, b in zip(p, q)) for p, q in zip(S0[:-1], S0[1:]) for k in range(n)] + [S0[-1]]
def jug(wins, cutx=False):
    E1 = empty("Milk rig"); cut = hidden(box("Jug cut", -3, 0, -3, 3, -1, 6, M_MCUT)) if cutx else None
    if cut: adopt(E1, cut)
    a = loftz("Milk jug", dense(JS), M_JUG, 72, ox=oxj); b = loftz("Milk body", [(z + (.03 if i == 0 else 0), hx * .955, hy * .955, e) for i, (z, hx, hy, e) in enumerate(dense(JS)) if z < 1.98], M_MLK, 72, M_MCUT if cutx else None, ox=oxj)
    c1 = lathe("Milk cap", [(0, 2.62), (.25, 2.62), (.275, 2.58), (.275, 2.34), (.25, 2.32), (0, 2.32)], M_CAPB, 48, False, lambda an, r_, z: .008 * (1 if math.sin(36 * an) > 0 else -1) if r_ > .26 else 0); c1.location = (-.10, 0, 0); h_ = curve_obj("Milk handle", [(.20, 0, 2.05), (.48, 0, 2.02), (.70, 0, 1.86), (.80, 0, 1.60), (.76, 0, 1.30), (.66, 0, 1.12)], .115, M_JUG)
    for q in (a, b, c1, h_):
        adopt(E1, q)
        if cut and q is not h_: half(q, cut)
        windows(q, wins)
    return E1
RD = random.Random(21)
def dewy(E1, wins, n=260):
    P = []
    for _ in range(n): z = RD.uniform(.15, 1.35); s_ = RD.randrange(4); u = RD.uniform(-.62, .62); P.append(((.745, u, z), (-.745, u, z), (u, .745, z), (u, -.745, z))[s_])
    o = instances("Dew", P, src(sphere("Dew src", 1.0, M_DEW, sub=2)), None, [(q, q, q * 1.15) for q in (RD.choice((.012, .018, .024, .036)) for _ in P)]); adopt(E1, o); windows(o, wins)
JD = jug(WMD); adopt(E_D, JD); JD.location = (-2.3, .88, BZ[0] + .05); JD.rotation_euler = (0, 0, .25); dewy(JD, [(S_[2], S_[3]), (C10, S_[12]), (S_[13], S_[14])], 320)
JF = jug(WMS, True); ZJ = SH[1] + .10; bake_loc(JF, lambda t: (-1.05, mjy(t), ZJ)); JF.rotation_euler = (0, 0, 0)
# ice growing on the cut face of the milk, from the side of the vent
RI = random.Random(33); ICS = src(cyl("Ice src", 1.0, .22, (0, 0, 0), M_ICE, 6, None, "X")); GP = []
for _ in range(420): u = RI.random() ** 1.3; y = .66 - 1.30 * u; GP.append((u, y, RI.uniform(.10, 1.62), RI.uniform(.03, .085), RI.uniform(0, 1)))
for g_ in range(7):
    sub_ = [q for q in GP if int(q[0] * 7) == g_]; o = instances("Ice", [(-.012, q[1], q[2]) for q in sub_], ICS, [(q[4] * 6, 0, 0) for q in sub_], [(.25, q[3], q[3]) for q in sub_]); adopt(JF, o); windows(o, [(S_[16] + .35 + 2.0 * g_ / 7, S_[17])])
o = instances("Frost ring", [(-.03, .70 + RI.uniform(-.03, .05), RI.uniform(.05, 1.7)) for _ in range(160)], FRS, None, [(q, q, q) for q in (RI.uniform(.02, .06) for _ in range(160))]); adopt(JF, o); windows(o, [(S_[16] + .3, S_[17])])
# thermometer on the bin rail: plain dial, blue and orange zones
E_TH = empty("Dial rig", (-4.0, 1.98, 2.15)); adopt(E_D, E_TH); WTH = [(S_[13], S_[14])]
for q in (cyl("Dial body", .78, .16, (0, -.08, 0), M_ALU, 64, None, "Y"), cyl("Dial face", .70, .02, (0, .01, 0), M_WHC, 64, None, "Y")): adopt(E_TH, q); windows(q, WTH)
M_ZB, _b = emat("Zone cold", (.05, .35, 1.0), 1.3); M_ZO, _b = emat("Zone warm", (1.0, .28, .02), 1.3)
def zone(name, a0, a1, m_): o = prism_xz(name, [(r_ * math.cos(a), r_ * math.sin(a)) for r_, d in ((.62, 1), (.46, -1)) for a in [a0 + (a1 - a0) * k / 24 for k in range(25)][::d]], .02, .05, m_); adopt(E_TH, o); windows(o, WTH)
zone("Zone cold", math.radians(95), math.radians(-30), M_ZB); zone("Zone warm", math.radians(100), math.radians(210), M_ZO)
E_ND = empty("Needle rig"); adopt(E_TH, E_ND); bake_rot(E_ND, lambda t: (0, -math.radians(lerp(30, 97, ease((t - S_[13] - .5) / (T_FORTY - S_[13])))) - .015 * math.sin(t * 21), 0)); o = box("Needle", -.10, .56, .06, .085, -.028, .028, M_CANO); adopt(E_ND, o); windows(o, WTH); o = cyl("Needle hub", .08, .1, (0, .06, 0), M_FAN, 24, None, "Y"); adopt(E_TH, o); windows(o, WTH)
# door filling up: ketchup, sauces, soda
def popset(objs, t0):
    for q in objs: bake_scale(q, lambda t, t0=t0: (lambda s_: (max(.001, s_),) * 3)(0.0 if t < t0 else 1 + .22 * math.exp(-7 * (t - t0)) * math.sin(22 * (t - t0)) - math.exp(-24 * (t - t0))))
WDF = [(S_[18], S_[21])]
popset(squeeze(-6.2, .9, BZ[0] + .05, .52, 2.5, M_KET, E_D, WDF), T_KET - .05); popset(squeeze(-5.0, .9, BZ[0] + .05, .46, 2.2, M_MUS, E_D, WDF), T_SAU - .05); popset(longb(-4.0, .9, BZ[0] + .05, .40, 2.6, M_SOY, E_D, WDF), T_SAU + .22)
for k in range(4): popset(can(-3.1 + .72 * (k % 4), .9, BZ[0] + .05, (M_CANR, M_CANO)[k % 2], E_D, WDF), T_SODA - .05 + .14 * k)
# =====================================================================================================
# air
# =====================================================================================================
AB = src(sphere("Air src", 1.0, M_AIR, sub=2)); ph = integ(lambda t: .30); WAB = WC + WZ
P0 = [(0, 1.98, 12.55), (0, 1.98, 13.6), (0, 1.98, 14.8), (0, 2.1, 15.5)]
for x in (-1.6, -.6, .5, 1.5): pathflow("Coil air", bez([(x, a[1], a[2]) for a in P0], 40), 26, integ(lambda t: .55), AB, .055, .30, None, WAB, seed=x)
for x in (-.7, .1, .8): pathflow("Freezer air", bez([(x, 1.9, 15.55), (x, .6, 15.9), (x, -1.6, 15.7), (x, -2.6, 14.6), (x, -2.4, 13.4)], 50), 40, integ(lambda t: .45), AB, .055, .30, None, WAB, seed=x + 9)
for x in (-1.1, -.4, .4, 1.1): pathflow("Duct air", bez([(x, 2.3, 15.6), (x, 2.75, 15.3), (x, 2.78, 13.8), (x, 2.78, 11.5), (x, 2.78, 8.0), (x, 2.78, 2.8)], 70), 60, integ(lambda t: .30), AB, .058, .22, lambda t: flap(t) if S_[4] <= t < S_[5] else 1.0, WC, seed=x + 20)
for i, z in enumerate(VZ):
    for x in (-2.2, -1.0, .2, 1.4): am = (lambda t: blk(t) if S_[14] <= t < S_[18] else flap(t) if S_[4] <= t < S_[5] else 1.0) if i != 1 else (lambda t: flap(t) if S_[4] <= t < S_[5] else 1.0); pathflow("Room air", bez([(x * .4, 2.7, z + .3), (x * .5, 2.2, z), (x * .8, .8, z - .10), (x, -.8, z - .15), (x, -2.0, z - .45), (x, -2.55, z - 1.5)] if not (i == 1 and x < 0) else [(x * .4, 2.7, z + .3), (x * .5, 2.2, z), (x * .8, 1.75, z - .1), (x * 1.0, .9, z + .55), (x, -.8, z + .35), (x, -2.0, z - .2), (x, -2.55, z - 1.5)], 60), 36, integ(lambda t: .34), AB, .055, lambda u: .12 + .35 * u, am, WC, seed=x + 40 * i)
HB = src(sphere("Warm src", 1.0, M_HOTB, sub=2)); MW = (HG[0] - 2.3 * math.cos(AMAX) - .88 * math.sin(AMAX), HG[1] - 2.3 * math.sin(AMAX) + .88 * math.cos(AMAX))
for k in range(4): pathflow("Warm air", [(MW[0] - .2 + (1.35 + .12 * k) * math.cos(a), MW[1] + (1.35 + .12 * k) * math.sin(a), 1.6 + .75 * k + .35 * math.sin(a * 2 + k)) for a in (2 * math.pi * j / 60 * (1 if k % 2 else -1) for j in range(61))], 34, integ(lambda t: .28), HB, .055, .28, lambda t: ease((t - C10) / .5), [(C10, S_[12])], seed=k)
# heat map: a glass pane that runs from blue at the back to orange at the door
m_, e_, g_ = by_y("Heat veil", 1.0, .30, 1.9, -2.7); bake_socket(m_.node_tree, e_.inputs["Emission Strength"] if e_.type == "BSDF_PRINCIPLED" else e_.inputs["Strength"], [1.15 * seg_on(t, S_[12], S_[13], .5) for t in TS]); o = box("Heat veil", -3.12, -3.10, -3.3, 2.2, 1.3, ZD - .1, m_); no_diffuse(o); windows(o, [(S_[12], S_[13])])
WOP = [(0, C2), (S_[2], S_[3]), (S_[9], C10), (S_[21], DUR)]; mo = lambda t: 1.0 if t < C2 or S_[2] <= t < S_[3] else clamp01(dang(t) / 1.0)
mist("Mist freezer", (-3.4, 3.2, -6.2, -1.6, 6.5, 15.6), 1.05, WOP, (0, -.25, -1.3), .55, amount=mo); mist("Mist room", (-3.6, 3.2, -7.0, -2.6, .1, 6.6), .85, WOP, (0, -.5, -.9), .5, amount=mo); mist("Mist floor", (-6.5, 6.0, -11, -3.2, 0, 1.3), .6, WOP, (0, -.6, 0), .45, amount=mo)
mist("Mist coil", (-3.0, 3.0, -.4, 1.4, 12.5, 16.6), .5, WZ, (0, -.6, -.3), .8); 
# =====================================================================================================
# light
# =====================================================================================================
cool, warm, amb = (.62, .82, 1.0), (1.0, .80, .58), (1.0, .55, .22)
for nm, loc, sz, en, rgb, tg, W_, fn in (("Key", (-15, -22, 20), 9, 3600, warm, (0, -3, 8), WF, None), ("Fill", (16, -20, 9), 10, 1100, amb, (3, -5, 6), WF, None), ("Rim", (13, -2, 24), 6, 2600, amb, (3, -6, 6), WF, None), ("Cut key", (-15, -9, 15), 8, 1900, (.92, .96, 1.0), (0, 0, 8), WC, None), ("Cut warm", (-9, -13, 6), 5, 700, amb, (0, -4, 6), WC, None),
    ("Inside", (0, -.9, ZD - .25), 2.6, 210, (.86, .95, 1.0), (0, -.2, 1), WA_, lamp), ("Inside low", (0, -1.0, 5.7), 2.2, 70, (.80, .92, 1.0), (0, .4, 1), WA_, lamp), ("Freezer in", (0, -1.5, 16.5), 2.4, 120, cool, (0, .8, 13), WA_, lambda t: max(lamp(t), clamp01(fang(t)))), ("Coil light", (-2.2, 1.0, 16.2), 1.0, 60, cool, (0, 2.2, 13), WAB, None), ("Coil key", (-7, -9, 18), 4, 900, (.9, .96, 1.0), (0, 1.8, 14), WZ, None),
    ("Milk warm", (MW[0] - 7, MW[1] - 6, 9), 4, 620, amb, (MW[0], MW[1], 2.5), [(S_[2], S_[3]), (C10, S_[12]), (S_[13], S_[14]), (S_[18], S_[21])], None), ("Vent light", (-1.0, 1.9, ZJ + .9), .8, 26, (.15, .5, 1.0), (-1.0, .4, ZJ + .9), WMS, lambda t: .4 + frz(t))): _, d_ = area(nm, loc, sz, 0, rgb, tg); lit(d_, W_, en, fn)
spot("Beam pendant", (-13, -4, 20), (-4, -7, 0), 9000, amb, 70, WF, .4); spot("Beam key", (10, -22, 26), (0, -4, 5), 14000, warm, 32, WF, .4); spot("Beam cut", (-12, -12, 24), (0, 0, 8), 7000, warm, 34, WC, .4); finish_lights()
sky([(0.0, (.020, .016, .014)), (.35, (.018, .020, .028)), (1.0, (.008, .012, .022))], 1.0)
haze("Air kitchen", (-26, 26, -30, 5, 0, 26), .0022, WF); haze("Air cut", (-13, -3.4, -12, 8, 0, 22), .004, WC)
FST = lambda t, d: 5.6 if d < 14 else 8.0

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
W0, W1 = (-7.0, -31.2, 11.8), (1.9, -3.4, 8.2)
SHOTS = [
    (0.0, W0, W1, 50, "cut"), (C2 - .02, (-6.2, -28.8, 11.2), (2.0, -3.6, 8.1), 50),
    (C2, (-20, -5.5, 12.5), (0, 0, 10.0), 50, "cut"), (S_[2] - .02, (-17.5, -4.0, 11.6), (0, .2, 9.8), 50),
    (S_[2], (-6.0, -13.5, 6.2), (3.6, -5.8, 3.6), 50, "cut"), (S_[3] - .02, (-3.0, -10.8, 4.4), (4.2, -5.9, 2.9), 50),
    (S_[3], (-7.5, -13.0, 17.4), (0, 1.0, 14.2), 50, "cut"), (S_[4] - .02, (-3.6, -8.5, 15.8), (0, 1.8, 14.0), 50),
    (S_[4], (-11.5, -1.6, 15.8), (0, 1.3, 14.4), 50, "cut"), (T_FLAP - .42, (-10.0, .4, 14.8), (0, 2.0, 14.0), 50),
    (T_FLAP - .4, (-8.4, 2.2, 13.0), (0, 2.75, 12.2), 50, "cut"), (T_FLAP + .55, (-7.8, 2.0, 12.8), (0, 2.65, 11.9), 50), (S_[5] - .02, (-12.5, -2.0, 9.6), (0, 1.0, 8.6), 50),
    (S_[5], (-4.5, -15.5, 12.0), (0, 0, 9.6), 50, "cut"), (S_[5] + 1.7, (-3.2, -12.5, 6.0), (0, .4, 5.0), 50), (T_SPOT + .1, (-2.2, -7.0, 8.4), (0, 2.0, 7.4), 50), (S_[6] - .02, (-1.6, -4.8, 8.0), (0, 2.2, 7.5), 50),
    (S_[6], (-19, -6.5, 11.5), (0, -.4, 8.6), 50, "cut"), (S_[8] - .02, (-16.5, -3.0, 9.8), (0, .2, 7.8), 50),
    (S_[8], (-9.0, 3.2, 8.8), (0, 2.0, 7.4), 50, "cut"), (C6 - .02, (-9.0, 1.6, 8.4), (0, 1.0, 7.2), 50),
    (C6, (-10.5, .2, 8.2), (0, .2, 6.8), 50, "cut"), (T_DOOR8 - .1, (-10.0, -3.4, 5.6), (0, -2.2, 4.4), 50), (S_[9] - .02, (-9.6, -4.2, 4.6), (-.4, -2.6, 3.2), 50),
    (S_[9], (-10, -29, 13.0), (.4, -3.2, 8.4), 50, "cut"), (S_[10] - .02, (-8.5, -28, 12.0), (1.6, -3.4, 8.0), 50),
    (S_[10], (-9.5, -29, 21.5), (-.2, -3.4, 9.2), 50, "cut"), (C10 - .02, (-8.0, -28, 20.0), (1.8, -4.2, 7.6), 50),
    (C10, (-4.4, -12.6, 5.8), (4.1, -5.9, 3.0), 50, "cut"), (S_[12] - .02, (-3.0, -11.6, 4.6), (4.2, -5.9, 2.9), 50),
    (S_[12], (-19.5, -6.0, 9.4), (0, -.4, 6.8), 50, "cut"), (S_[13] - .02, (-17.0, -4.6, 8.4), (0, -.6, 6.4), 50),
    (S_[13], (-3.6, -11.6, 4.8), (4.6, -6.3, 2.8), 50, "cut"), (S_[14] - .02, (-1.9, -10.6, 4.0), (4.6, -6.4, 2.7), 50),
    (S_[14], (-14.5, -4.5, 9.4), (0, .4, 7.0), 50, "cut"), (S_[15] - .02, (-12.5, -3.0, 8.8), (0, .8, 7.0), 50),
    (S_[15], (-8.0, -2.4, 8.4), (-1.0, 1.1, 7.2), 50, "cut"), (C16 - .02, (-6.6, -1.4, 8.0), (-1.0, 1.2, 7.2), 50),
    (C16, (-5.6, .2, 7.9), (-1.0, 1.05, 7.15), 50, "cut"), (S_[17] - .02, (-4.9, .5, 7.7), (-1.0, 1.0, 7.1), 50),
    (S_[17], (-11.5, -4.4, 8.9), (-.6, .5, 7.0), 50, "cut"), (S_[18] - .02, (-15.0, -4.0, 9.0), (0, .2, 7.0), 50),
    (S_[18], (-8.4, -16.4, 7.0), (5.2, -7.3, 3.4), 50, "cut"), (S_[20] - .02, (-6.6, -15.2, 5.8), (5.1, -7.2, 3.0), 50),
    (S_[20], (-8.5, -20.0, 9.6), (4.4, -6.0, 5.0), 50, "cut"), (S_[21] - .02, (-7.8, -19.0, 9.0), (4.6, -6.2, 4.6), 50),
    (S_[21], (-9, -31, 13.0), (.8, -3.0, 8.4), 50, "cut"), (DUR, W0, W1, 50),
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
