# The one wall you cannot remove (3d-142). Sets: A model house cut open (x 0, 1 unit = 1 m), B plain room (60), C upstairs door (120).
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
random.seed(142)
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
T_HOLD, T_OUT, T_SINK, T_EXACT, T_OTHER, T_JOI = K("holding", 0), K("out", 1), K("starts", 1), K("exactly", 3), K("other", 3), K("joists", 5)
T_REACH, T_MEET, T_TOP, T_HALF, T_BED, T_TUB, T_EVE = K("reach", 6), K("meet", 7), K("top", 7), K("half", 8), K("bed", 9), K("bathtub", 9), K("everyone", 9)
T_BEAM, T_POST, T_CONC, T_ITS, T_OUT2, T_NOTH, T_OUT3, T_FALL = K("beam", 10), K("post", 10), K("concrete", 10), K("holds", 12), K("out", 13), K("nothing", 13), K("out", 14), K("fall", 15)
T_CRACK, T_DOOR, T_STOP, T_KEEP, T_MONTH, T_WORST, T_COMES, T_DOWN = K("crack", 16), K("door", 17), K("stops", 17), K("keeps", 18), K("months", 18), K("worst", 19), K("comes", 19), K("down", 19)
T_BIG, T_TEMP, T_BOTH, T_THICK, T_BEAM2, T_POST2, T_CARR, T_CONC2 = K("big", 20), K("temporary", 21), K("both", 21), K("thick", 22), K("beam", 22), K("post", 23), K("carries", 23), K("concrete", 23)
T_LOOK, T_ACR, T_PROB, T_BEAM3, T_CERT, T_SWING, T_CALL, T_ENG = K("look", 25), K("across", 26), K("holding", 26), K("beam", 27), K("certainly", 27), K("swing", 28), K("call", 28), K("engineer", 28)
SB = [(S_[2], S_[4]), (S_[16], S_[17]), (S_[28], S_[29])]; SC = [(S_[17], S_[18])]; SA = [(0, S_[2]), (S_[4], S_[16]), (S_[18], S_[28]), (S_[29], DUR)]
BASE = [(S_[4], S_[5]), (S_[24], S_[28])]; RISE = [(S_[5], S_[8])]
def sag(t):
    """how far the middle of the upstairs floor has dropped (m)"""
    if t < S_[2]: return .62 * ease((t - T_SINK + .1) / 1.4)
    if t < S_[14]: return 0.0
    if t < S_[16]: return .13 * ease((t - T_OUT3 - .45) / 1.6)
    if t < S_[20]:
        f = clamp01((t - T_COMES + .18) / max(.2, T_DOWN - T_COMES + .10)); a = .20 + .38 * clamp01((t - S_[18]) / (T_COMES - S_[18] - .2)) + .012 * math.sin(t * 40) * ease((t - T_WORST) / .5) * (1 - f)
        q = t - T_DOWN; return min(2.26, a + (2.26 - a) * f * f) - (.05 * math.exp(-q * 7) * abs(math.sin(q * 22)) if q > 0 else 0)
    return 0.0
def pull(t, t0): p = clamp01((t - t0) / .75); return (-6.2 * p * p, -7.5 * max(0.0, p - .30) ** 2 * 2.1)
BW_WIN = [(0, T_OUT + .75), (S_[4], T_OUT3 + .75), (S_[21], T_BEAM2 + .30), (S_[24], S_[28])]
def bw_loc(t):
    for t0, a, b in ((T_OUT, 0, S_[2]), (T_OUT3, S_[14], S_[16]), (T_THICK - .30, S_[22], S_[23])):
        if a <= t < b: y, z = pull(t, t0); return (0, y, z)
    return (0, 0, 0)
PW_WIN = [(0, T_OUT2 + .75), (S_[24], S_[28])]
def pw_loc(t): y, z = pull(t, T_OUT2) if S_[13] <= t < S_[14] else (0, 0); return (0, y, z)

# ---------- materials ----------
def coat(m_, w_=.6, r_=.05):
    try: bsdf_of(m_).inputs["Coat Weight"].default_value = w_; bsdf_of(m_).inputs["Coat Roughness"].default_value = r_
    except Exception: pass
def glow_by(m_, fn, rgb, gain): b = bsdf_of(m_); b.inputs["Emission Color"].default_value = (*rgb, 1); bake_socket(m_.node_tree, b.inputs["Emission Strength"], [gain * fn(t) for t in TS])
def turn(m_, rot):
    for n in m_.node_tree.nodes:
        if n.type == "MAPPING": n.inputs["Rotation"].default_value = rot
def lumber(name, v=1.2, tint=(1.0, 0.80, 0.56), along_x=False):
    m_ = pbr("rough_wood", 1.6, 0.0, name, 2.6); grade(m_, 0.9, v, tint)
    if along_x: turn(m_, (0, math.pi / 2, 0))
    return m_
M_LUM = lumber("Framing lumber"); M_PLY = pbr("plywood", 0.9, 0.1, "Sheathing", 1.0); M_SID = pbr("weathered_plank_siding", 0.7, 0.05, "Siding", 1.1); grade(M_SID, 0.25, 1.0, (0.92, 0.90, 0.84))
M_KIT = pbr("painted_plaster_wall", 0.8, 0.05, "Kitchen wall", 1.0); grade(M_KIT, 0.4, 0.95, (0.98, 0.80, 0.58)); M_UPW = pbr("painted_plaster_wall", 0.8, 0.05, "Bedroom wall", 0.95); grade(M_UPW, 0.4, 0.9, (0.55, 0.74, 0.66))
M_DRY, _b = mat("Drywall", (0.68, 0.67, 0.63), 0.85); M_FLR = pbr("wood_floor", 0.55, 0.0, "Polished floor", 0.9); fix_rough(M_FLR, 0.06, 0.16); coat(M_FLR)
M_CON = pbr("brushed_concrete", 0.5, 0.2, "Concrete", 0.85); M_BLK = pbr("concrete_block_wall", 0.6, 0.15, "Block wall", 0.75); M_SOIL = pbr("excavated_soil_wall", 0.4, 0.1, "Soil", 0.75); M_GRASS = pbr("leafy_grass", 0.5, 0.0, "Lawn", 1.1); grade(M_GRASS, 1.1, 1.0, (.70, 1.0, .55))
M_CFL = pbr("brushed_concrete", 0.5, 0.1, "Polished concrete", 0.6); fix_rough(M_CFL, 0.10, 0.22)
M_INS, _b = mat("Insulation", (0.85, 0.66, 0.26), 0.95); noise_bump(M_INS, 9.0, 0.9, ((0.62, 0.42, 0.12), (0.95, 0.78, 0.36)))
M_WHT, _b = mat("White enamel", (0.72, 0.74, 0.76), 0.25); M_TRIM, _b = mat("Trim", (0.70, 0.69, 0.65), 0.35); M_DKM, _b = mat("Dark metal", (0.05, 0.055, 0.06), 0.35, 0.7); M_STL, _b = mat("Steel", (0.62, 0.65, 0.70), 0.30, 0.55)
M_BED, _b = mat("Duvet", (0.62, 0.20, 0.14), 0.9); noise_bump(M_BED, 5.0, 0.35); M_PIL, _b = mat("Pillow", (0.75, 0.74, 0.70), 0.9); M_SOFA, _b = mat("Sofa", (0.10, 0.26, 0.30), 0.9); noise_bump(M_SOFA, 60.0, 0.15); M_OAK = pbr("fine_grained_wood", 1.2, 0.0, "Oak", 2.2)
M_CAB, _b = mat("Cabinet", (0.10, 0.20, 0.22), 0.4); M_WAT, _b = mat("Bath water", (0.10, 0.42, 0.52), 0.04); M_RUG = pbr("dirty_carpet", 1.0, 0.0, "Rug", 2.4); grade(M_RUG, 0.5, 1.3, (0.95, 0.50, 0.30)); M_CARD = pbr("dirty_carpet", .8, .0, "Cardboard", .9); grade(M_CARD, .9, 1.0, (.95, .68, .42))
M_DUST, _b = mat("Plaster dust", (0.80, 0.76, 0.68), 0.9); _b.inputs["Emission Color"].default_value = (1, .85, .65, 1); _b.inputs["Emission Strength"].default_value = 0.12; M_RAW = pbr("rough_wood", 1.2, 0.0, "Raw wood", 3.0)
M_BCK, _b = mat("Backdrop", (.018, .060, .062), .9); M_MIR, _b = mat("Polished black", (.010, .018, .020), .10); coat(M_MIR, 1.0, .03); M_LAMP, _b = emat("Lamp shade", (1.0, 0.62, 0.26), 4.0); M_WIN, _b = emat("Window light", (.62, .82, 1.0), 1.6); M_LEAF, _b = mat("Leaves", (0.035, 0.11, 0.05), 0.85)
P_COL = [mat(f"Pawn {i}", c_, .35)[0] for i, c_ in enumerate(((.80, .16, .08), (.86, .62, .12), (.12, .44, .52)))]
seg_on = lambda t, a, b, k=.25: ease((t - a) / k) * (1 - ease((t - b + .12) / .12)) if a <= t < b else 0.0
bwg = lambda t: max(seg_on(t, T_HOLD - .3, T_OUT + .2), seg_on(t, T_TOP - .1, T_OUT3 - .9 if False else S_[11]), seg_on(t, S_[14], T_OUT3 + .3), .6 * seg_on(t, S_[21], T_BEAM2), seg_on(t, S_[4] + .3, S_[5]) , seg_on(t, T_ACR - .1, S_[28]))
M_BWL = lumber("Bearing studs"); glow_by(M_BWL, bwg, (1.0, .50, .08), .95); M_BWD = M_DRY.copy(); glow_by(M_BWD, bwg, (1.0, .56, .12), .55)
pwg = lambda t: max(seg_on(t, S_[11], T_OUT2 + .5), 0.0); M_PWL = lumber("Partition studs"); glow_by(M_PWL, pwg, (.16, .70, 1.0), .55); M_PWD = M_DRY.copy(); glow_by(M_PWD, pwg, (.16, .70, 1.0), .42)
jg = lambda t: max(.9 * seg_on(t, T_JOI, S_[6], .4), .35 * seg_on(t, S_[6], S_[8]), .55 * seg_on(t, T_BOTH - .3, S_[22])); M_JOU = lumber("Upstairs joists", along_x=True); glow_by(M_JOU, jg, (.12, .62, 1.0), .34)
j1g = lambda t: seg_on(t, T_ACR - .35, S_[27], .4); M_JO1 = lumber("First floor joists", along_x=True); glow_by(M_JO1, j1g, (.12, .62, 1.0), .38)
bmg = lambda t: max(seg_on(t, T_BEAM, S_[11]), seg_on(t, T_CARR + .2, S_[24]), seg_on(t, T_BEAM3 - .1, S_[28])); M_BM = lumber("Basement beam", 1.0, (1.0, .72, .46)); glow_by(M_BM, bmg, (1.0, .50, .08), 1.1)
psg = lambda t: max(seg_on(t, T_POST, S_[11]), seg_on(t, T_CARR + .5, S_[24])); M_PST, _b = mat("Steel post", (.50, .12, .08), .35, .4); glow_by(M_PST, psg, (1.0, .50, .08), 1.3)
ftg = lambda t: max(seg_on(t, T_CONC, S_[11]), seg_on(t, T_CONC2, S_[24])); M_FT = pbr("brushed_concrete", 0.5, 0.2, "Footing", 1.1); glow_by(M_FT, ftg, (1.0, .50, .08), .9)
M_LVL = pbr("fine_grained_wood", .9, 0.0, "New beam", 5.0); grade(M_LVL, 1.0, 1.2, (1.0, .76, .46)); glow_by(M_LVL, lambda t: max(.55 * seg_on(t, T_BEAM2, S_[23]), .8 * seg_on(t, S_[23], S_[24]), .35 * seg_on(t, S_[29], DUR + 1)), (1.0, .50, .08), .9)
M_NPO = M_LVL.copy(); M_NPO.node_tree.animation_data_clear(); glow_by(M_NPO, lambda t: max(seg_on(t, T_CARR, S_[24]), .35 * seg_on(t, S_[29], DUR + 1)), (1.0, .50, .08), 1.0); M_TMP = lumber("Temporary studs", 1.3); glow_by(M_TMP, lambda t: seg_on(t, T_TEMP, S_[22], .5), (.20, .78, 1.0), .40)
M_BAND, _b = emat("Half the floor", GOLD, 1.5, alpha=.34); glow_by(M_BAND, lambda t: seg_on(t, T_HALF - .35, S_[9] + .2, .3) * (.8 + .2 * math.sin(t * 7)), GOLD, 1.7); bake_socket(M_BAND.node_tree, bsdf_of(M_BAND).inputs["Alpha"], [.40 * seg_on(t, T_HALF - .35, S_[9] + .2, .3) for t in TS])

# ---------- rings, bursts, booleans, screws ----------
CUTS_ = [S_[i] for i in (1, 2, 4, 5, 6, 8, 10, 11, 14, 16, 17, 18, 20, 21, 24, 26, 28, 29)]
next_cut = lambda t: min([c for c in CUTS_ if c > t + .02] + [DUR])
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
# SET A: the model house, cut on y = 0 (1 unit = 1 m), camera on -y
# =====================================================================================================
HW, D_, ZJ, ZF, ZT = 3.2, 4.4, 2.5, 2.78, 5.05; HL, HR = empty("Left half", (-HW, 0, ZJ)), empty("Right half", (HW, 0, ZJ)); ang = lambda t: math.asin(min(.95, sag(t) / HW))
bake_rot(HL, lambda t: (0, ang(t), 0)); bake_rot(HR, lambda t: (0, -ang(t), 0)); HALF = {-1: HL, 1: HR}; GONE = [(0, S_[5]), (S_[8], DUR)]
def on_half(o, s_):
    """give an object modelled in house coordinates to the tilting half floor on side s_"""
    o.parent = HALF[s_]; o.matrix_parent_inverse = Matrix.Translation((-s_ * HW, 0, -ZJ)); return o
def bendy(o, s_):
    """extra droop towards the free end, on top of the straight tilt"""
    o.shape_key_add(name="Basis"); k = o.shape_key_add(name="Droop"); k.slider_max = 2
    for v, q in zip(o.data.vertices, k.data): u = clamp01(1 - abs(v.co.x) / HW); q.co.z = v.co.z + (u - u ** 1.7)
    kd = o.data.shape_keys; k.keyframe_insert("value", frame=1); _fill(_fcs(kd).find('key_blocks["Droop"].value'), [min(.5, sag(t)) for t in TS]); return o
def slab(name, x0, x1, y0, y1, z0, z1, m_, n=14): return boxes(name, [(x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n, y0, y1, z0, z1) for i in range(n)], m_)
JY = [.03 + .405 * i for i in range(11)]; GJ = {}
for s_ in (-1, 1):
    X = lambda a, b: tuple(sorted((s_ * a, s_ * b))); dy = 0.0 if s_ < 0 else .042
    bm = bmesh.new()
    for y in JY:
        for i in range(14): a = -.14 + (HW + .06 + .14) * i / 14; b = -.14 + (HW + .20) * (i + 1) / 14; add_box(bm, *X(a, b), y + dy - .019, y + dy + .019, ZJ, ZJ + .235)
    jo = bendy(mesh_obj("Upstairs joists", bm, M_JOU), s_); g_ = empty(f"Grow {s_}", (0, 0, 0)); g_.parent = HALF[s_]; jo.parent = g_; jo.matrix_parent_inverse = Matrix.Translation((-s_ * HW, 0, -ZJ))
    gr = (lambda t: max(.02, ease((t - T_REACH + .35) / 1.2)) if t >= S_[6] else 1.0) if s_ < 0 else (lambda t: max(.02, ease((t - T_MEET + .45) / .9)) if t >= S_[6] else 1.0); bake_scale(g_, lambda t, gr=gr: (gr(t), 1, 1))
    if s_ > 0: windows(jo, [(0, S_[6]), (T_MEET - .45, DUR)])
    for o in (slab("Ceiling", *X(.07, HW), .015, D_, ZJ - .02, ZJ - .001, M_DRY), slab("Subfloor", *X(.004, HW + .06), .005, D_, ZJ + .236, ZJ + .26, M_PLY), slab("Floor", *X(.004, HW), 0, D_, ZJ + .261, ZF, M_FLR)): bendy(on_half(o, s_), s_); windows(o, GONE)
    o = bendy(on_half(slab("Tributary half", *X(.0, HW / 2), -.004, D_, ZF + .002, ZF + .012, M_BAND), s_), s_); no_diffuse(o); windows(o, [(T_HALF - .35, S_[9] + .2)])
    boxes("Siding", [(*X(HW + .15, HW + .19), 0, D_ + .15, -.05, ZT)], M_SID); boxes("Wall sheathing", [(*X(HW + .125, HW + .15), 0, D_, 0, ZT)], M_PLY); boxes("Wall batt", [(*X(HW + .012, HW + .125), .06, D_, .05, ZT - .05)], M_INS)
    boxes("Wall board down", [(*X(HW, HW + .012), 0, D_, 0, ZJ)], M_KIT); boxes("Wall board up", [(*X(HW, HW + .012), 0, D_, ZF, ZT)], M_UPW)
    boxes("Wall studs", [(*X(HW + .012, HW + .125), y, y + .04, 0, ZT) for y in (0, 1.2, 2.4, 3.6)] + [(*X(HW + .012, HW + .125), -.004, D_, z, z + .04) for z in (0, ZJ - .08, ZJ - .04, ZF - .02, ZT - .04)], M_LUM); boxes("Foundation", [(*X(HW, HW + .22), 0, D_, -2.62, -.05)], M_CON)
boxes("Back wall down", [(-HW, HW, D_, D_ + .14, 0, ZJ + .1)], M_KIT); boxes("Back wall up", [(-HW, HW, D_, D_ + .14, ZJ + .1, ZT)], M_UPW); boxes("Basement back", [(-HW, HW, D_, D_ + .14, -2.6, 0)], M_BLK)
boxes("Top plate", [(-HW - .19, HW + .19, D_ - .01, D_ + .16, ZT, ZT + .05)] + [(s_ * (HW - .01), s_ * (HW + .2), 0, D_, ZT, ZT + .05) for s_ in (-1, 1)], M_TRIM); boxes("Baseboards", [(-HW, HW, D_ - .02, D_, z, z + .12) for z in (0,)], M_TRIM)
boxes("First joists", [(*sorted((s_ * -.14, s_ * HW)), y + (.042 if s_ > 0 else 0) - .019, y + (.042 if s_ > 0 else 0) + .019, -.30, -.066) for s_ in (-1, 1) for y in JY], M_JO1); boxes("First subfloor", [(-HW, HW, .003, D_, -.065, -.03)], M_PLY); boxes("First floor", [(-HW, HW, 0, D_, -.03, 0)], M_FLR)
boxes("Basement beam", [(-.068 + .046 * i, -.026 + .046 * i, -.006, D_, -.60, -.30) for i in range(3)], M_BM, .003); PSY = (.16, 2.2, 4.2)
for y in PSY:
    cyl("Steel post", .05, 1.86, (0, y, -1.55), M_PST, 28); boxes("Post plates", [(-.10, .10, y - .10, y + .10, -.62, -.60), (-.12, .12, y - .12, y + .12, -2.5, -2.48)], M_PST); boxes("Footing", [(-.42, .42, max(-.008, y - .42), y + .42, -2.96, -2.601)], M_FT, .01)
boxes("Basement slab", [(-HW, HW, 0, D_, -2.60, -2.50)], M_CFL)
# the two walls that come out
BW, PW = empty("Bearing wall"), empty("Partition"); bake_loc(BW, bw_loc); bake_loc(PW, pw_loc); SY = [.02 + .40 * i for i in range(11)] + [D_ - .03]
adopt(BW, boxes("BW studs", [(-.045, .045, y - .019 if y > .03 else 0, y + .019, .04, ZJ - .08) for y in SY], M_BWL), boxes("BW plates", [(-.045, .045, -.002, D_, 0, .04), (-.045, .045, -.002, D_, ZJ - .08, ZJ - .04), (-.045, .045, -.002, D_, ZJ - .04, ZJ - .001)], M_BWL), boxes("BW board", [(s_ * .045, s_ * .06, 1.25, D_, .01, ZJ - .02) for s_ in (-1, 1)], M_BWD)); windows(BW, BW_WIN)
PY, PX0, PX1 = 2.55, -HW + .01, -.12; adopt(PW, boxes("PW studs", [(x - .019, x + .019, PY - .045, PY + .045, .04, ZJ - .10) for x in [PX0 + .02 + .405 * i for i in range(8)] + [PX1 - .02]], M_PWL), boxes("PW plates", [(PX0, PX1, PY - .045, PY + .045, 0, .04), (PX0, PX1, PY - .045, PY + .045, ZJ - .10, ZJ - .06)], M_PWL), boxes("PW board", [(PX0, -1.35, PY - .06, PY - .045, .01, ZJ - .05), (PX0, PX1, PY + .045, PY + .06, .01, ZJ - .05)], M_PWD)); windows(PW, PW_WIN)
# temporary walls, new beam, new posts
for s_ in (-1, 1):
    o = boxes("Temporary wall", [(s_ * .78 - .045, s_ * .78 + .045, y, y + .038, .04, ZJ - .04) for y in [.10 + .405 * i for i in range(11)]] + [(s_ * .78 - .045, s_ * .78 + .045, .08, D_ - .05, z, z + .04) for z in (0, ZJ - .041)], M_TMP); tb = T_TEMP - .1 + (.18 if s_ > 0 else 0)
    windows(o, [(tb, T_CARR - .15)]); bake_scale(o, lambda t, tb=tb: (1, 1, max(.01, min(1.0, ease((t - tb) / .45)) * (1 - ease((t - T_CARR + .75) / .5)))))
LV = empty("New beam"); bake_loc(LV, lambda t: (0, -7.0 * (1 - ease((t - T_BEAM2 + .15) / .75)), -.35 * (1 - ease((t - T_BEAM2 - .55) / .25))) if t < S_[24] and t >= S_[21] else (0, 0, 0)); adopt(LV, boxes("LVL plies", [(-.09 + .0605 * i, -.031 + .0605 * i, -.004, D_ - .01, ZJ - .32, ZJ - .001) for i in range(3)], M_LVL, .003)); windows(LV, [(S_[20], S_[21]), (T_BEAM2 - .15, S_[24]), (S_[29], DUR)])
for i, y in enumerate((.12, D_ - .16)):
    o = boxes("New post", [(-.07, .07, y - .07, y + .07, 0, ZJ - .32)], M_NPO, .005); tb = T_POST2 - .1 + .18 * i; windows(o, [(S_[20], S_[21]), (tb, S_[24]), (S_[29], DUR)]); bake_scale(o, lambda t, tb=tb: (1, 1, max(.01, ease((t - tb) / .30)) if S_[21] <= t < S_[24] else 1))
# upstairs things
def thing(obs, s_, wins, t0=None, slide=.0, again=None):
    """furniture on a half floor; pops in at t0 during the 'bed, bathtub, everyone' line"""
    e = empty("Thing"); c_ = sum((Vector(v.co) for v in obs[0].data.vertices), Vector()) / len(obs[0].data.vertices); e.parent = HALF[s_]; base = Vector((c_.x - s_ * HW, c_.y, ZF - ZJ))
    for o in obs: o.parent = e; o.matrix_parent_inverse = Matrix.Translation((-c_.x, -c_.y, -ZF))
    sl = lambda t: -s_ * slide * ease((t - T_COMES) / (T_DOWN - T_COMES + .1)) if S_[19] <= t < S_[20] else 0.0
    hop = lambda t: .55 * (1 - ease((t - t0) / .22)) if t0 and S_[8] <= t < t0 + .3 else 0.0
    bake_loc(e, lambda t: (base.x + sl(t), base.y, base.z + hop(t))); windows(e, wins if t0 is None else again or [(0, S_[5]), (t0, DUR)])
    if t0: bake_scale(e, lambda t: ((max(.01, pop(t, t0, .2)),) * 3 if S_[8] <= t < t0 + 1 else (1, 1, 1)))
    return e
thing([boxes("Mattress", [(-2.55, -.62, .75, 2.35, ZF + .28, ZF + .50)], M_PIL, .05), boxes("Bed frame", [(-2.6, -.58, .72, 2.38, ZF + .04, ZF + .28), (-2.68, -2.58, .66, 2.44, ZF, ZF + 1.05)], M_OAK, .02), boxes("Duvet", [(-1.95, -.58, .69, 2.41, ZF + .40, ZF + .59)], M_BED, .06), boxes("Pillows", [(-2.5, -2.08, .85, 1.45, ZF + .5, ZF + .66), (-2.5, -2.08, 1.62, 2.24, ZF + .5, ZF + .66)], M_PIL, .06)], -1, None, T_BED - .05, .35)
thing([boxes("Bathtub", [(1.0, 2.75, .7, .78, ZF + .1, ZF + .62), (1.0, 2.75, 1.42, 1.5, ZF + .1, ZF + .62), (1.0, 1.08, .7, 1.5, ZF + .1, ZF + .62), (2.67, 2.75, .7, 1.5, ZF + .1, ZF + .62), (1.0, 2.75, .7, 1.5, ZF + .06, ZF + .16), (1.08, 1.2, .8, .9, ZF, ZF + .1), (2.55, 2.67, .8, .9, ZF, ZF + .1)], M_WHT, .02), boxes("Bath water", [(1.07, 2.68, .77, 1.43, ZF + .16, ZF + .55)], M_WAT), boxes("Tap", [(2.55, 2.59, 1.52, 1.56, ZF + .1, ZF + .9), (2.55, 2.59, 1.25, 1.56, ZF + .86, ZF + .9)], M_STL, .005)], 1, None, T_TUB - .3, .30)
def pawn(x, y, s_, m_, t0):
    bm = bmesh.new(); add_cyl(bm, .20, .08, (x, y, ZF + .04), 32); add_cyl(bm, .17, .95, (x, y, ZF + .55), 32, r2=.07); bmesh.ops.create_uvsphere(bm, u_segments=28, v_segments=18, radius=.165, matrix=Matrix.Translation((x, y, ZF + 1.14))); o = smooth(mesh_obj("Pawn", bm, m_)); bevel_mod(o, .012); thing([o], s_, None, t0, .2, [(0, S_[5]), (t0, S_[14]), (S_[20], DUR)])
for i, (x, y, s_) in enumerate(((-.42, .42, -1), (.40, .75, 1), (.62, 2.0, 1))): pawn(x, y, s_, P_COL[i], T_EVE - .05 + .16 * i)
FU = [(S_[8] * 0, S_[5]), (S_[8], DUR)]
thing([boxes("Upstairs partition", [(.95, 1.05, 2.3, D_ - .02, ZF, ZT - .06)], M_UPW)], 1, FU); thing([boxes("Dresser", [(-1.6, -.5, D_ - .55, D_ - .08, ZF, ZF + .85)], M_OAK, .015)], -1, FU); thing([boxes("Upstairs rug", [(-1.9, -.12, .35, 2.7, ZF, ZF + .012)], M_RUG)], -1, FU)
thing([cyl("Night lamp foot", .03, .5, (-2.95, 1.0, ZF + .25), M_DKM), cyl("Night lamp shade", .16, .24, (-2.95, 1.0, ZF + .6), M_LAMP, r2=.11)], -1, FU)
for x, z, w_, h_ in ((-1.6, 4.05, 1.2, 1.1), (2.05, 4.1, .8, .9), (-1.75, 1.62, 1.3, .85), (1.7, 1.55, 1.5, 1.2)):
    boxes("Window glass", [(x - w_ / 2, x + w_ / 2, D_ - .03, D_, z - h_ / 2, z + h_ / 2)], M_WIN); boxes("Window trim", [(x - w_ / 2 - .06, x + w_ / 2 + .06, D_ - .06, D_, z + s * h_ / 2 - .03, z + s * h_ / 2 + .03) for s in (-1, 0, 1)] + [(x + s * w_ / 2 - .03, x + s * w_ / 2 + .03, D_ - .06, D_, z - h_ / 2, z + h_ / 2) for s in (-1, 0, 1)], M_TRIM)
# downstairs and basement things
boxes("Counters", [(-3.15, -.55, 3.72, 4.36, 0, .88)], M_CAB, .01); boxes("Counter top", [(-3.17, -.52, 3.68, 4.38, .88, .93)], M_OAK, .01); boxes("Counter fronts", [(-3.1 + .43 * i, -2.72 + .43 * i, 3.705, 3.72, .12, .82) for i in range(6)], M_CAB, .008); boxes("Knobs", [(-2.77 + .43 * i, -2.75 + .43 * i, 3.68, 3.705, .62, .74) for i in range(6)], M_STL); boxes("Upper cabinets", [(-3.15, -2.5, 4.0, 4.38, 1.35, 2.15), (-1.0, -.35, 4.0, 4.38, 1.35, 2.15)], M_CAB, .01); boxes("Fridge", [(-.42, .28, 3.70, 4.36, .03, 1.18), (-.42, .28, 3.70, 4.36, 1.2, 1.85)], M_WHT, .03)
boxes("Table top", [(-2.6, -1.30, .75, 1.65, .72, .77)], M_OAK, .01); boxes("Table legs", [(x, x + .06, y, y + .06, 0, .72) for x in (-2.54, -1.42) for y in (.81, 1.53)], M_OAK); boxes("Chairs", [q for x in (-2.35, -1.75) for q in ((x, x + .38, .30, .66, .42, .46), (x, x + .38, .28, .32, .46, .92), (x, x + .04, .30, .34, 0, .42), (x + .34, x + .38, .30, .34, 0, .42), (x, x + .04, .62, .66, 0, .42), (x + .34, x + .38, .62, .66, 0, .42))], M_CAB, .006)
cyl("Bowl", .17, .10, (-1.95, 1.2, .82), P_COL[0], 32, r2=.21); boxes("Sofa", [(1.05, 2.95, 2.2, 3.0, .06, .44), (1.05, 2.95, 2.85, 3.15, .4, .88), (.92, 1.10, 2.2, 3.15, .06, .62), (2.90, 3.08, 2.2, 3.15, .06, .62)], M_SOFA, .06); boxes("Living rug", [(.95, 3.05, .55, 2.1, 0, .014)], M_RUG); boxes("Coffee table", [(1.5, 2.5, 1.05, 1.55, .32, .37)] + [(x, x + .05, y, y + .05, 0, .32) for x in (1.52, 2.43) for y in (1.07, 1.48)], M_OAK, .006)
cyl("Pendant wire", .008, .55, (-1.95, 1.2, 2.2), M_DKM, 8); cyl("Water heater", .27, 1.45, (-2.5, 3.2, -1.72), M_WHT, 40); boxes("Shelf", [(1.6, 3.0, 3.7, 4.2, z, z + .03) for z in (-2.2, -1.6, -1.0)] + [(x, x + .04, y, y + .04, -2.5, -.9) for x in (1.6, 2.96) for y in (3.7, 4.16)], M_OAK); boxes("Boxes", [(1.7, 2.2, 3.72, 4.15, -2.17, -1.8), (2.35, 2.85, 3.72, 4.15, -1.57, -1.25), (1.75, 2.15, 3.72, 4.1, -.97, -.72), (-1.9, -1.35, 3.3, 3.8, -2.5, -2.1)], M_CARD, .01); sphere("Bulb", .05, emat("Bulb", (1, .8, .5), 14)[0], (-1.3, 1.8, -.72), 3)
# ground block on a polished table
G_ = 1.9; boxes("Soil", [(s_ * (HW + .22), s_ * (HW + .22 + G_), 0, D_ + 1.6, -3.5, -.10) for s_ in (-1, 1)] + [(-HW - .22, HW + .22, 0, D_ + 1.6, -3.5, -2.62), (-HW - .22, HW + .22, D_ + .16, D_ + 1.6, -3.5, -.10)], M_SOIL); boxes("Lawn", [(s_ * (HW + .20), s_ * (HW + .22 + G_), -.01, D_ + 1.61, -.12, -.06) for s_ in (-1, 1)] + [(-HW - .22, HW + .22, D_ + .16, D_ + 1.61, -.12, -.06)], M_GRASS, .01)
GRS = src(prism_xz("Blade", [(-.007, 0), (.007, 0), (.002, .11)], 0, .001, M_GRASS)); GP = [(random.choice((-1, 1)) * random.uniform(HW + .24, HW + .2 + G_), random.uniform(.0, D_ + 1.5), -.065) for _ in range(6200)]; instances("Grass blades", GP, GRS, [(random.gauss(0, .3), random.gauss(0, .3), random.random() * 3) for _ in GP], [(1, 1, random.uniform(.6, 1.5)) for _ in GP])
LEAF = src(sphere("Leaf clump", .16, M_LEAF, sub=2, lump=.6)); R_ = random.Random(3); BP = [(sx * (HW + 1.0) + R_.gauss(0, .22), 2.2 + 1.5 * k + R_.gauss(0, .22), .18 + R_.gauss(0, .13)) for sx in (-1, 1) for k in range(3) for _ in range(20)]; instances("Bushes", BP, LEAF, [(R_.random() * 6, R_.random() * 6, 0) for _ in BP], [(R_.uniform(.8, 1.4),) * 3 for _ in BP])
box("Table", -30, 30, -24, 18, -3.62, -3.5, M_MIR); box("Model backdrop", -40, 40, 17.5, 18, -6, 40, M_BCK)
BEAD = src(sphere("Load bead", .034, emat("Load bead", (1.0, .62, .16), 9.0)[0], sub=2)); PB = [(R_.uniform(-.05, .05), -.05 - R_.random() * .03, ZJ + .1) for _ in range(34)]
o = motes("Load down", PB, [(0, 0, -5.35)] * 34, BEAD, .55, .012); windows(o, [(S_[10], S_[11]), (T_CARR, S_[24])])
PBT = [(sx * R_.uniform(.15, HW / 2), R_.uniform(-.03, .0), ZF + .06) for sx in (-1, 1) for _ in range(16)]; o = motes("Load across", PBT, [(-p[0], 0, 0) for p in PBT], BEAD, .8, .0, .8); windows(o, [(T_EVE + .5, S_[11])])
ring("Wall ring", (0, -.12, 1.3), T_HOLD - .1, 1.5, GOLD); ring("Out ring", (0, -.15, ZJ), T_SINK, 1.2, RED); ring("Meet ring", (0, -.1, ZJ + .1), T_TOP, .9, GOLD); ring("Footing ring", (0, -.1, -2.78), T_CONC, .9, GOLD); ring("Still", (-1.2, -.1, ZF), T_NOTH, .9, CYAN, gain=5); ring("Loss ring", (0, -.1, ZJ), T_OUT3 + .35, 1.2, RED); ring("Impact", (0, -.4, .5), T_DOWN, 2.6, RED, gain=9); ring("Footing ring 2", (0, -.1, -2.78), T_CONC2, .9, GOLD); ring("Beam in", (0, -.1, ZJ - .16), T_BEAM2 + .75, .8, GOLD); ring("Beam spot", (0, -.1, -.45), T_BEAM3, .8, GOLD); ring("End ring", (0, -.12, ZJ - .16), S_[29] + .45, 1.3, GOLD)
burst("Hook dust", (0, .1, ZJ - .03), T_SINK, 90, .016, .55, 3.0, 1.2, (0, -.2, -.6), box_=(.35, .3, .02)); burst("Sag dust", (0, .1, ZJ - .03), T_OUT3 + .55, 60, .014, .4, 3.0, 1.2, (0, -.2, -.6), box_=(.3, .3, .02)); burst("Creep dust", (0, .1, ZJ - .3), T_KEEP + .4, 50, .014, .35, 3.0, 1.2, (0, -.2, -.6), box_=(.3, .3, .02)); burst("Break dust", (0, .3, 1.7), T_COMES, 130, .026, 1.3, 3.5, 1.1, (0, -.4, .1), box_=(.5, .5, .3)); burst("Splinters", (0, .1, 1.9), T_COMES + .1, 70, .028, 1.9, 5.0, .9, (0, -.7, .4), SLV, (.4, .4, .3)); burst("Crash dust", (0, .2, .25), T_DOWN - .02, 260, .034, 2.7, 2.0, 1.0, (0, -.5, .35), box_=(1.3, .5, .1))
def puff(t0, n, box_, r_):
    M_PF = bpy.data.materials.new("Dust cloud"); M_PF.use_nodes = True; M_PF.node_tree.nodes.clear(); g = G(M_PF.node_tree); o_ = g.N.new("ShaderNodeOutputMaterial"); vs_ = g.N.new("ShaderNodeVolumeScatter"); vs_.inputs["Color"].default_value = (.92, .84, .72, 1); tc = g.N.new("ShaderNodeTexCoord"); g.L(g.mul(g.smooth(g.noise(tc.outputs["Object"], 1.6, 4.0), .42, .70), g.val(lambda t: 2.0 * ease((t - t0) / .15) * (1 - .55 * ease((t - t0 - .2) / .8)) if t >= t0 else 0.0)), vs_.inputs["Density"]); g.L(vs_.outputs[0], o_.inputs["Volume"]); V_ = sphere("Dust cloud", 1.0, M_PF, (0, .9, .5), 3); V_.visible_shadow = False; windows(V_, [(t0, S_[20])]); bake_scale(V_, lambda t: (.6 + 2.2 * ease((t - t0) / .7), .5 + .9 * ease((t - t0) / .7), .3 + .8 * ease((t - t0) / .7)))
puff(T_DOWN - .03, 0, 0, 0)

# =====================================================================================================
# SET B (x = 60): a plain room, two walls that look the same
# =====================================================================================================
M_CAB2, _b = mat("Print", (.70, .34, .16), .6); BX = 60.0; BR, BYB, BZ = 1.75, 3.1, 2.5
def plain(name, tint): m_ = pbr("painted_plaster_wall", 0.6, 0.05, name, 0.95); grade(m_, 0.55, 0.85, tint); return m_
M_W1, M_W2 = plain("Room wall 1", (.92, .74, .56)), plain("Room wall 2", (.92, .74, .56)); glow_by(M_W1, lambda t: .34 * seg_on(t, T_EXACT - .15, T_OTHER - .35, .3) if t < S_[4] else 0, (1.0, .66, .22), 1.0); glow_by(M_W2, lambda t: .34 * seg_on(t, T_OTHER - .45, S_[4], .3) if t < S_[4] else 0, (1.0, .66, .22), 1.0)
box("B floor", BX - 2.6, BX + BR, -3.4, BYB, -.05, 0, M_FLR); box("B wall back", BX - 2.6, BX + BR, BYB, BYB + .1, 0, BZ, M_W1); box("B wall right", BX + BR, BX + BR + .1, -3.4, BYB + .1, 0, BZ, M_W2); boxes("B left", [(BX - 2.7, BX - 2.6, -3.4, .4, 0, BZ), (BX - 2.7, BX - 2.6, 1.7, BYB, 0, BZ), (BX - 2.7, BX - 2.6, .4, 1.7, 0, .85), (BX - 2.7, BX - 2.6, .4, 1.7, 2.1, BZ)], M_W1)
boxes("B baseboard", [(BX - 2.6, BX + BR, BYB - .02, BYB, 0, .13), (BX + BR - .02, BX + BR, -3.4, BYB, 0, .13)], M_TRIM, .004); boxes("B crown", [(BX - 2.6, BX + BR, BYB - .05, BYB, BZ - .06, BZ), (BX + BR - .05, BX + BR, -3.4, BYB, BZ - .06, BZ)], M_TRIM, .012)
boxes("B frame 1", [(BX - .75, BX - .05, BYB - .03, BYB, 1.2, 1.8)], M_OAK, .006); boxes("B picture 1", [(BX - .69, BX - .11, BYB - .036, BYB - .028, 1.26, 1.74)], M_CAB2); boxes("B frame 2", [(BX + BR - .03, BX + BR, 1.05, 1.75, 1.2, 1.8)], M_OAK, .006); boxes("B picture 2", [(BX + BR - .036, BX + BR - .028, 1.11, 1.69, 1.26, 1.74)], M_CAB2); boxes("B switch", [(BX + .55, BX + .63, BYB - .012, BYB, 1.12, 1.24), (BX + BR - .012, BX + BR, 2.2, 2.28, 1.12, 1.24)], M_WHT, .003)
CRX = lambda y: -.15 + .30 * (BYB - y) / 3.2
bm = bmesh.new(); NX, NY = 44, 40; gv = [[bm.verts.new((BX - 2.6 + 4.35 * i / NX, -3.4 + 6.5 * j / NY, BZ)) for i in range(NX + 1)] for j in range(NY + 1)]
for j in range(NY):
    for i in range(NX): bm.faces.new((gv[j][i], gv[j + 1][i], gv[j + 1][i + 1], gv[j][i + 1]))
CEI = smooth(mesh_obj("B ceiling", bm, M_DRY)); CEI.shape_key_add(name="Basis"); k_ = CEI.shape_key_add(name="Sag")
for v, q in zip(CEI.data.vertices, k_.data): q.co.z = v.co.z - .13 * max(0, 1 - abs(v.co.x - BX - CRX(v.co.y)) / 1.75) ** 1.3
k_.keyframe_insert("value", frame=1); csag = lambda t: ease((t - T_CRACK) / 1.6) if S_[16] <= t < S_[17] else 0.0; _fill(_fcs(CEI.data.shape_keys).find('key_blocks["Sag"].value'), [csag(t) for t in TS])
R_ = random.Random(12); cp_ = []; y = BYB - .06
while y > -.9: cp_.append((CRX(y) + R_.uniform(-.055, .055), y)); y -= R_.uniform(.05, .13)
M_CK, _b = mat("Crack", (.008, .007, .006), .95); CKE = empty("Crack drop", (0, 0, 0)); bake_loc(CKE, lambda t: (0, 0, -.13 * csag(t)))
CK = curve_obj("Ceiling crack", [(BX + x, y, BZ - .002) for x, y in cp_], .0095, M_CK); CK.parent = CKE; grow_curve(CK, T_CRACK - .1, 1.15); windows(CK, [(T_CRACK - .1, S_[17])])
for q, sg in ((7, 1), (14, -1), (20, 1)):
    br_ = [cp_[min(q, len(cp_) - 1)]]; [br_.append((br_[-1][0] + sg * R_.uniform(.04, .09), br_[-1][1] - R_.uniform(.02, .07))) for _ in range(6)]; o = curve_obj("Crack branch", [(BX + x, y, BZ - .004 + .012 * abs(x - br_[0][0])) for x, y in br_], .005, M_CK); o.parent = CKE; tb = T_CRACK + .1 + .045 * q; grow_curve(o, tb, .6); windows(o, [(tb, S_[17])])
M_CKG, _b = emat("Crack edge", RED, 0); glow_by(M_CKG, lambda t: .5 + .4 * math.sin(t * 6), (1.0, .16, .05), 1.8); CKG = curve_obj("Crack glow", [(BX + x, y, BZ + .010) for x, y in cp_], .021, M_CKG); CKG.parent = CKE; grow_curve(CKG, T_CRACK, 1.15); windows(CKG, [(T_CRACK, S_[17])]); no_diffuse(CKG)
burst("Ceiling dust", (BX + .0, 1.6, BZ - .06), T_CRACK + .2, 90, .008, .22, 2.6, 1.3, (0, 0, -.6), box_=(.12, 1.2, .01))
HM = empty("Hammer pivot", (BX + 1.38, .55, 1.12)); hw_ = pw([(S_[28], 1.15), (T_SWING - .05, 1.45), (T_SWING + .42, .06)]); bake_rot(HM, lambda t: (-1.22, 0, hw_(t) + (.05 * math.exp(-(t - T_SWING - .42) * 7) * math.sin((t - T_SWING - .42) * 34) if t > T_SWING + .42 else 0)))
hd = cyl("Hammer handle", .022, .90, (0, 0, .43), M_LUM, 20); bm = bmesh.new(); add_cyl(bm, .085, .32, (0, 0, .86), 8, axis="X"); hh = mesh_obj("Hammer head", bm, M_STL); bevel_mod(hh, .012); adopt(HM, hd, hh); windows(HM, [(S_[28], S_[29])]); ring("Stop ring", (BX + BR - .03, 1.36, 1.42), T_SWING + .42, .60, RED, axis="X", gain=8)
boxes("B side table", [(BX + .30, BX + 1.40, 2.15, 2.85, .70, .74)] + [(x, x + .05, y, y + .05, 0, .70) for x in (BX + .33, BX + 1.32) for y in (2.18, 2.77)], M_OAK, .006); BSD = [o for o in bpy.data.objects if o.name.startswith("B side table")]; [windows(o, [(S_[28], S_[29])]) for o in BSD]
for o in bpy.data.objects:
    if o.name.startswith(("B frame 2", "B picture 2")): windows(o, [(0, S_[28])])
M_HAT, _b = mat("Hard hat", (.95, .55, .03), .22); coat(M_HAT, .8, .05); bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=24, radius=.15); bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, 0), plane_no=(0, 0, -1), clear_outer=True)
for v in bm.verts: v.co.y *= 1.18; v.co.z *= .92
add_cyl(bm, .185, .012, (0, -.02, .004), 40); add_box(bm, -.014, .014, -.105, .105, .105, .146); HAT = smooth(mesh_obj("Hard hat", bm, M_HAT)); bevel_mod(HAT, .004); bake_loc(HAT, lambda t: (BX + 1.05, 2.42, .745 + 1.1 * (1 - clamp01((t - T_CALL + .1) / .36) ** 2) + (.03 * abs(math.sin((t - T_CALL - .26) * 16)) * math.exp(-(t - T_CALL - .26) * 8) if t > T_CALL + .26 else 0))); windows(HAT, [(T_CALL - .1, S_[29])]); HAT.rotation_euler = (0, 0, .5)
M_PLN, _b = mat("Plan paper", (.10, .24, .52), .7); M_PLL, _b = emat("Plan lines", (.7, .88, 1.0), .5); boxes("Plan sheet", [(BX + .36, BX + .82, 2.22, 2.77, .741, .744)], M_PLN); boxes("Plan lines", [(BX + .40, BX + .78, y, y + .006, .7445, .7455) for y in (2.27, 2.50, 2.72)] + [(x, x + .006, 2.27, 2.726, .7445, .7455) for x in (BX + .40, BX + .58, BX + .774)], M_PLL)
for o in bpy.data.objects:
    if o.name.startswith("Plan "): windows(o, [(S_[28], S_[29])])

# =====================================================================================================
# SET C (x = 120): the upstairs door that stops closing
# =====================================================================================================
EX, EY, EZ = 120.0, 3.1, 2.5; mark = set(bpy.data.objects); M_EW = plain("Hall green", (.55, .74, .66)); DL, DR, DT = -.42, .42, 2.06
box("C floor", EX - 2.4, EX + 2.4, -2.6, EY + 1.3, -.05, 0, M_FLR); boxes("C back wall", [(EX - 2.4, EX + DL, EY, EY + .12, 0, EZ), (EX + DR, EX + 2.4, EY, EY + .12, 0, EZ), (EX + DL, EX + DR, EY, EY + .12, DT, EZ)], M_EW); box("C beyond", EX - 1.4, EX + 1.4, EY + 1.2, EY + 1.3, 0, EZ, M_KIT); box("C ceiling", EX - 2.4, EX + 2.4, -2.6, EY + 1.3, EZ, EZ + .05, M_DRY); boxes("C sides", [(EX + s * 2.4, EX + s * 2.5, -2.6, EY, 0, EZ) for s in (-1, 1)], M_EW)
boxes("C baseboard", [(EX - 2.4, EX + DL - .09, EY - .02, EY, 0, .13), (EX + DR + .09, EX + 2.4, EY - .02, EY, 0, .13)], M_TRIM, .004); boxes("C casing", [(EX + DL - .09, EX + DL, EY - .03, EY + .12, 0, DT + .09), (EX + DR, EX + DR + .09, EY - .03, EY + .12, 0, DT + .09), (EX + DL, EX + DR, EY - .03, EY + .12, DT, DT + .09)], M_TRIM, .005); boxes("C rug", [(EX - .5, EX + .5, -1.5, 2.2, 0, .014)], M_RUG)
rack = lambda t: .034 * ease((t - S_[17] - .1) / 1.4); RCK = empty("Racked house", (EX, EY, 0)); bake_rot(RCK, lambda t: (0, rack(t), 0))
for o in [o for o in bpy.data.objects if o not in mark and o is not RCK]: o.parent = RCK; o.matrix_parent_inverse = Matrix.Translation((-EX, -EY, 0))
DOOR = empty("Door hinge", (DR - .008, -.012, 0)); DOOR.parent = RCK; dl = DR - DL - .014; bm = bmesh.new(); add_box(bm, -dl, 0, 0, .04, .012, DT - .008); d1 = mesh_obj("Door", bm, M_WHT); bevel_mod(d1, .003); bm = bmesh.new(); [add_box(bm, -dl + a, -dl + b, -.008, .0, z0, z1) for a, b in ((.10, .38), (.46, .74)) for z0, z1 in ((.18, .95), (1.08, 1.92))]; d2 = mesh_obj("Door panels", bm, M_WHT); bevel_mod(d2, .007, 2); kn = sphere("Knob", .034, M_STL, (-dl + .06, -.05, 1.0), 3); adopt(DOOR, d1, d2, kn)
swing = pw([(S_[17], 1.15), (T_DOOR - .25, 1.15), (T_STOP, .17), (T_STOP + .22, .34), (T_STOP + .50, .15)]); bake_rot(DOOR, lambda t: (0, -.75 * rack(t), swing(t) + (.03 * math.exp(-(t - T_STOP - .5) * 7) * math.sin((t - T_STOP - .5) * 40) if t > T_STOP + .5 else 0)))
M_JAM, _b = emat("Jam", RED, 0); glow_by(M_JAM, lambda t: ease((t - T_STOP + .05) / .12) * (.7 + .3 * math.sin(t * 14)), (1.0, .12, .04), 5.0); o = boxes("C jam", [(DL - .002, DL + .36, -.05, -.032, DT - .004, DT + .012), (DL - .012, DL + .004, -.05, -.032, DT - .36, DT)], M_JAM); o.parent = RCK; ring("Jam ring", (EX + DL + .1, EY - .15, DT - .04), T_STOP, .5, RED); ring("Jam ring 2", (EX + DL + .1, EY - .15, DT - .04), T_STOP + .5, .4, RED)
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
dim = lambda t: 1 - .88 * max(ease((t - S_[10] - .05) / .55) if S_[10] <= t < S_[11] else 0, ease((t - T_CARR + .1) / .6) if T_CARR - .1 <= t < S_[24] else 0)
warm, cool = (1.0, .84, .64), (.40, .70, 1.0); inb = lambda t: 1.0 if inwin(t, BASE) else 0.0
for nm, loc, en, rgb, fn in (("Pendant", (-1.95, 1.2, 1.85), 60, warm, None), ("Living lamp", (2.2, 1.4, 2.1), 60, warm, None), ("Kitchen back", (-1.6, 3.3, 2.2), 45, warm, None), ("Bedroom", (-1.4, 1.2, 4.7), 55, (1.0, .80, .58), None), ("Bathroom", (1.9, 1.4, 4.7), 55, (.86, .94, 1.0), None), ("Basement bulb", (-1.3, 1.6, -.85), 70, (1.0, .78, .52), None), ("Basement right", (1.6, 1.4, -1.2), 55, (.62, .82, 1.0), None)):
    _, d_ = plight(nm, loc, 0, rgb, .10); lit(d_, SA, en, (lambda t: .14 if inwin(t, BASE) else dim(t)) if "Basement" not in nm else (lambda t: 2.0 if inwin(t, BASE) else 1.0))
for nm, loc, sz, en, rgb, tg, wins, fn in (
    ("A key", (-8.5, -11, 12), 4.0, 3300, warm, (0, 1, 1.5), SA, None), ("A fill", (9, -12, 4), 5.0, 900, (.62, .86, 1.0), (0, 1, 0), SA, None), ("A rim", (9, 11, 10), 4.0, 2400, cool, (0, 2, 3), SA, None), ("A low", (0, -9, -2.2), 3.0, 420, (.85, .92, 1.0), (0, 0, -1.5), SA, None), ("A back", (0, 9.5, 13), 7.0, 2600, (.14, .72, .68), (0, 18, 6), SA, None), ("Up light", (-.9, -2.6, -2.3), 1.0, 130, warm, (0, 1.0, 0), BASE, None),
    ("B fill", (BX - 1.2, -3.2, 2.2), 1.6, 44, (.90, .94, 1.0), (BX + 1.2, 2.4, 1.2), SB, None), ("B up", (BX - .4, -.4, .5), 1.4, 15, warm, (BX, 1.4, 2.5), [(S_[16], S_[17])], None), ("B window", (BX - 3.2, 1.05, 1.6), 1.2, 170, (.86, .94, 1.0), (BX + 1, 1.6, 1.0), SB, None),
    ("C fill", (EX - 1.4, -2.2, 2.2), 1.6, 70, warm, (EX, EY, 1.2), SC, None), ("C cool", (EX + 1.9, .4, 1.9), .9, 34, cool, (EX, EY, 1.4), SC, None), ("C beyond light", (EX + .3, EY + .7, 2.3), .5, 26, (1.0, .74, .44), (EX, EY + .8, 0), SC, None)):
    _, d_ = area(nm, loc, sz, 0, rgb, tg); lit(d_, wins, en, fn or (dim if nm in ("A key", "A fill", "A low") else None))
sd_ = bpy.data.lights.new("Sunbeam", "SPOT"); sd_.color = (1.0, .82, .58); sd_.spot_size = math.radians(26); sd_.spot_blend = .15; sd_.shadow_soft_size = .05; SPO = bpy.data.objects.new("Sunbeam", sd_); scene.collection.objects.link(SPO); SPO.location = (BX - 7.4, -.4, 4.3); SPO.rotation_euler = (Vector((BX - .1, 1.7, .2)) - SPO.location).to_track_quat("-Z", "Y").to_euler(); lit(sd_, SB, 26000)
for o_ in scene.objects:
    if o_.type == "LIGHT": o_.visible_camera = False; o_.visible_glossy = o_.name not in ("A fill", "A rim", "A low", "A back", "B fill", "C fill", "Up light", "B up", "Basement bulb", "Basement right")
wd = bpy.data.worlds.new("World"); scene.world = wd; wd.use_nodes = True; g = G(wd.node_tree); bgn = next(n for n in g.N if n.type == "BACKGROUND")
tc = g.N.new("ShaderNodeTexCoord"); x_ = g.N.new("ShaderNodeSeparateXYZ"); g.L(tc.outputs["Generated"], x_.inputs[0]); up = g.m("MULTIPLY", x_.outputs[2], 1.0, True)
g.L(g.ramp(up, [(0.0, (.05, .17, .18)), (.28, (.014, .055, .06)), (1.0, (.003, .014, .018))]), bgn.inputs["Color"]); bgn.inputs["Strength"].default_value = .55
if "--no-volume" not in ARGS:
    def haze(name, dims, dens, wins):
        V_ = box(name, *dims, None); mv = bpy.data.materials.new(name); mv.use_nodes = True; mv.node_tree.nodes.clear(); g = G(mv.node_tree); vs_ = g.N.new("ShaderNodeVolumeScatter"); vs_.inputs["Density"].default_value = dens; vs_.inputs["Anisotropy"].default_value = .4; vs_.inputs["Color"].default_value = (.95, .97, 1.0, 1); o_ = g.N.new("ShaderNodeOutputMaterial"); g.L(vs_.outputs[0], o_.inputs["Volume"]); V_.data.materials.append(mv); V_.visible_shadow = False; windows(V_, wins)
    haze("Room air", (BX - 2.59, BX + BR - .01, -3.3, BYB - .06, .02, BZ - .16), .045, SB)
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
    (0.0, (-4.6, -16.6, 5.2), (0, 0, 1.75), 36, "cut"), (S_[1] - .02, (-3.6, -14.4, 4.4), (0, 0, 1.95), 36),
    (S_[1], (-2.9, -10.6, 3.4), (0, .3, 2.45), 36, "cut"), (S_[2] - .02, (-1.5, -9.6, 3.0), (0, .3, 2.35), 36),
    (S_[2], (BX - 1.35, -2.9, 1.45), (BX + .55, 2.4, 1.50), 27, "cut"), (S_[4] - .02, (BX - 1.0, -2.3, 1.45), (BX + .75, 2.4, 1.50), 27),
    (S_[4], (-2.3, -4.6, -1.9), (.0, .6, -.10), 30, "cut"), (S_[5] - .02, (-1.4, -3.6, -2.0), (.0, .7, -.05), 30),
    (S_[5], (-4.0, -7.4, 13.4), (0, 1.5, 3.9), 36, "cut"), (S_[6] - .02, (-2.2, -7.2, 12.6), (0, 1.5, 3.9), 36),
    (S_[6], (-1.6, -7.9, 11.8), (0, 1.3, 3.8), 36, "cut"), (S_[7] - .02, (-.6, -7.7, 11.2), (0, 1.3, 3.8), 36), (S_[8] - .02, (1.4, -8.4, 5.4), (0, .6, 3.0), 36),
    (S_[8], (-4.6, -11.4, 8.4), (0, 1.0, 3.5), 36, "cut"), (S_[9] - .02, (-3.8, -11.4, 7.9), (0, 1.0, 3.6), 36), (S_[10] - .02, (-2.2, -11.8, 6.6), (0, .8, 3.5), 36),
    (S_[10], (1.6, -8.4, 2.6), (0, 0, 1.9), 36, "cut"), (T_BEAM - .1, (1.5, -7.8, 1.6), (0, 0, .75), 36), (T_POST + .1, (1.4, -7.4, .2), (0, 0, -.95), 36), (S_[11] - .02, (1.3, -7.2, -.9), (0, 0, -1.75), 36),
    (S_[11], (-4.4, -11.2, 4.4), (-.7, 1.0, 2.0), 36, "cut"), (S_[13] - .02, (-3.6, -10.6, 4.0), (-.7, 1.0, 2.1), 36), (S_[14] - .02, (-2.4, -11.6, 3.8), (-.3, .8, 2.3), 36),
    (S_[14], (3.4, -10.8, 3.4), (0, .4, 2.35), 36, "cut"), (S_[16] - .02, (2.0, -9.4, 2.9), (0, .4, 2.35), 36),
    (S_[16], (BX - .75, -1.75, .95), (BX + .0, 1.9, 2.42), 25, "cut"), (S_[17] - .02, (BX - .35, -1.1, .95), (BX + .05, 2.0, 2.46), 25),
    (S_[17], (EX + .75, -1.7, 1.5), (EX - .05, EY, 1.42), 30, "cut"), (S_[18] - .02, (EX + .35, -.45, 1.55), (EX - .08, EY, 1.55), 30),
    (S_[18], (-3.6, -11.2, 3.6), (0, .4, 2.3), 36, "cut"), (S_[19] - .02, (-2.6, -10.4, 3.3), (0, .4, 2.2), 36), (S_[20] - .02, (-3.2, -13.6, 3.8), (0, .2, 1.9), 36),
    (S_[20], (3.4, -8.4, 2.2), (-.4, 1.4, 2.25), 32, "cut"), (S_[21] - .02, (1.4, -7.8, 2.1), (-.2, 1.4, 2.3), 32),
    (S_[21], (-3.8, -11.2, 3.8), (0, .4, 2.1), 36, "cut"), (S_[22] - .02, (-2.6, -10.2, 3.2), (0, .4, 2.15), 36), (S_[23] - .02, (2.6, -10.4, 3.0), (0, .3, 2.15), 36), (T_CARR, (2.8, -12.0, 3.0), (0, .2, 1.9), 36), (S_[24] - .02, (2.6, -17.0, 2.8), (0, 0, .75), 36),
    (S_[24], (2.6, -7.0, -1.2), (.2, .5, -1.0), 32, "cut"), (T_LOOK, (1.6, -5.2, -1.9), (.0, .5, -.5), 31), (S_[26] - .02, (.9, -4.4, -2.15), (0, .4, .0), 30),
    (S_[26], (-2.4, -5.4, -1.7), (-.1, .4, .35), 31, "cut"), (S_[27] - .02, (-1.4, -4.9, -1.8), (0, .3, .3), 31), (S_[28] - .02, (.9, -3.9, -1.7), (0, .2, -.15), 32),
    (S_[28], (BX - 1.5, -2.2, 1.6), (BX + 1.02, 1.6, 1.44), 31, "cut"), (S_[29] - .02, (BX - 1.25, -1.75, 1.55), (BX + 1.02, 1.7, 1.40), 32),
    (S_[29], (-3.4, -13.2, 4.0), (0, .3, 2.3), 36, "cut"), (DUR, (-4.2, -16.4, 5.0), (0, 0, 2.0), 36),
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
AP_ = {"beam": (0, 0, -.45), "post": (0, .1, -1.5), "foot": (0, 0, -2.78), "wall": (0, 0, 1.2)}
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
