# Striped toothpaste (3d-153). 1 unit = 1 cm. Tube axis = z, cap down. Sets: A main tube (0), T cross cut (60), O old tube with pipe (120), F filling line (200), B brush (280).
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
random.seed(153)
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

assert len(S_) == 22, len(S_)
C2 = 1.95; XT, XO, XF, XB = 60.0, 120.0, 200.0, 280.0
T_CHEAT, T_SQ, T_PIPE, T_WHITE, T_COLOR, T_SNK, T_HOLES, T_GONE = K("cheat", 2), K("squash", 3), K("pipe", 4), K("white", 5), K("color", 6), K("sneaks", 7), K("holes", 7), K("gone", 9)
T_PIE, T_BACKW, T_BACKS, T_CRIMP, T_FLAT, T_TIME, T_MESS, T_MIX, T_FLOW = K("slices", 11), K("back", 13), K("backs", 14), K("crimped", 15), K("flat", 16), K("squash", 17), K("mess", 18), K("mix", 18), K("flow", 19)
C4 = S_[4] + 2.6; C14 = T_BACKS - .35; C18 = S_[18] + 1.25; C19 = S_[19] + 1.55
CUTS_ = mkcuts([C2, S_[1], S_[2], S_[3], S_[4], C4, S_[5], S_[7], S_[8], S_[9], S_[10], S_[11], S_[12], S_[14], C14, S_[15], S_[16], S_[17], C18, S_[19], C19, S_[20], S_[21]])
WT = [(C2, S_[1]), (S_[11], S_[12])]; WO = [(S_[2], S_[3]), (S_[4], S_[9])]; WFL = [(S_[12], S_[17])]; WB_ = [(S_[20], S_[21])]; WA_ = [(0, C2), (S_[1], S_[2]), (S_[3], S_[4]), (S_[9], S_[11]), (S_[17], S_[20]), (S_[21], DUR)]
T_CUT = 1.05; WOPEN = [(T_CUT, C2), (S_[1], S_[2]), (S_[9], S_[11]), (C18, S_[20])]; WCLO = [(0, T_CUT), (S_[3], S_[4]), (S_[17], C18), (S_[21], DUR)]
MARKS = {"cut": .15, "open": T_CUT, "press": T_TIME - .05, "crimp": T_CRIMP - .1, "nozzle": S_[14] + .1, "back": T_BACKS - .1, "knife2": S_[21] + .3}
kz = lambda t: lerp(15.9, .2, ease((t - .12) / (T_CUT - .12))) if t < C2 else 15.9 + 7.0 * (1 - ease((t - S_[21] - .25) / 1.1))
slab = lambda t: ease((t - T_CUT) / .8) if t < C2 else 1.0
sqz = lambda t: 0.0 if t < S_[17] else (.72 * ease((t - MARKS["press"]) / .5) + .28 * ease((t - S_[18]) / .8)) if t < S_[21] else 0.0
prs = lambda t: ease((t - T_SQ + .25) / .9) if S_[3] <= t < S_[4] else 0.0
squ = lambda t: 0.0 if t < S_[7] else ease((t - T_SNK + .15) / .5)
RL = lambda t: .02 if t < T_SNK else .02 + 3.7 * clamp01((t - T_SNK) / (S_[9] - T_SNK))      # length of the paste string
nz = lambda t: lerp(22.0, 2.5, ease((t - S_[14] - .05) / (C14 - S_[14] - .1))) if t < C14 else lerp(2.5, 13.4, clamp01((t - T_BACKS + .1) / (S_[15] - T_BACKS - .25))) if t < S_[15] - .15 else 13.4 + 14 * ease((t - S_[15] + .15) / .5)
fil = lambda t: clamp01((nz(t) - 2.5) / 10.0) if t >= C14 else 0.0
crm = lambda t: ease((t - MARKS["crimp"]) / .45); jaw = lambda t: crm(t) * (1 - ease((t - S_[16] + .25) / .4))
pie = lambda t: seg_on(t, T_PIE - .15, S_[12], .45)
REDP, BLUP = (.80, .012, .018), (.012, .22, .62)
# ---------- materials ----------
def paste(name, rgb, s_=.25):
    m_, b = mat(name, rgb, .24); coat(m_, .7, .10); noise_bump(m_, 5.0, .10, detail=4)
    try: b.inputs["Subsurface Weight"].default_value = s_; b.inputs["Subsurface Radius"].default_value = (.5, .35, .3); b.inputs["Subsurface Scale"].default_value = .12
    except Exception: pass
    return m_
M_PW = paste("Paste white", (.86, .88, .90)); M_PR = paste("Paste red", REDP); M_PB = paste("Paste blue", BLUP); PM = [M_PW, M_PR, M_PB]
M_TUB = plastic("Tube", (.80, .83, .86), .24, .15, .02); coat(M_TUB, .9, .05); M_TIN = plastic("Tube wall", (.70, .78, .84), .4); M_CAP = plastic("Cap", (.70, .012, .02), .26, .05, .02); coat(M_CAP, .8, .05); M_BAND = plastic("Tube band", (.02, .30, .55), .24); coat(M_BAND, .9, .05)
M_TGL, _b = mat("Clear tube", (.70, .88, .98), .05, alpha=.12); coat(M_TGL, 1.0, .03); M_OLD = plastic("Old tube", (.62, .55, .40), .34, 0, .10); coat(M_OLD, .5, .12); M_ORD = plastic("Old red", (.42, .05, .035), .4); M_OCUT = plastic("Old tube cut", (.30, .27, .22), .5); M_PIP, _b = mat("Pipe", (.80, .56, .22), .22, 1.0); glow_by(M_PIP, lambda t: seg_on(t, T_PIPE - .1, S_[5], .3) + .25 * seg_on(t, S_[5], S_[9], .3), (1.0, .55, .12), .55)
M_GHP, _b = mat("Ghost pipe", (.9, .6, .2), .2, alpha=.5); bake_socket(M_GHP.node_tree, _b.inputs["Alpha"], [.62 * (1 - ease((t - T_GONE + .1) / .4)) for t in TS]); _b.inputs["Emission Color"].default_value = (1.0, .5, .1, 1); _b.inputs["Emission Strength"].default_value = .8
M_KNF, _b = mat("Blade", (.92, .94, .97), .24, 1.0); M_KHD = plastic("Knife handle", (.03, .035, .045), .4); M_MRB, _b = mat("Marble", (.80, .84, .88), .08); coat(M_MRB, 1.0, .03); g_ = G(M_MRB.node_tree); tc_ = g_.N.new("ShaderNodeTexCoord"); vn_ = g_.smooth(g_.m("ABSOLUTE", g_.sub(g_.noise(tc_.outputs["Object"], .09, 8.0, .6), .5)), 0.0, .05); g_.L(g_.ramp(vn_, [(0.0, (.30, .38, .46)), (.45, (.68, .74, .80)), (1.0, (.82, .86, .90))]), _b.inputs["Base Color"])
M_WAL = pbr("interior_tiles", .035, 0, "Bath wall", 1.0); grade(M_WAL, .10, .85, (.45, .68, .88)); M_STL, _b = mat("Machine steel", (.62, .66, .70), .22, 1.0); M_MCH = plastic("Machine", (.10, .22, .32), .36); M_HOT = emat("Hot jaw", (1.0, .25, .05), 1.0)[0]; glow_by(M_HOT, lambda t: .4 + 1.6 * jaw(t), (1.0, .20, .03), 1.6); M_CRL = emat("Crimp light", (.3, .8, 1.0), 1.0)[0]; glow_by(M_CRL, lambda t: seg_on(t, T_FLAT - .1, S_[17], .25), (.25, .75, 1.0), 3.0)
M_PAD = plastic("Press pad", (.02, .025, .03), .6); M_BRI = plastic("Bristle", (.78, .86, .92), .4, .2); M_BRB = plastic("Bristle blue", (.03, .32, .70), .4, .2); M_BHD = plastic("Brush", (.03, .34, .52), .22, .1); coat(M_BHD, .9, .04); M_AW, _b = emat("Arrow white", (.92, .97, 1.0), 2.2); M_AR, _b = emat("Arrow red", (1.0, .10, .08), 2.6); M_AB, _b = emat("Arrow blue", (.10, .45, 1.0), 2.6); M_LP, _b = emat("Soft lamp", (.85, .95, 1.0), 6.0)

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
# tube shape: round at the shoulder, flat at the crimp, same length around
# =====================================================================================================
R0 = 1.9; ZS, ZE, ZC = 2.9, 14.2, 15.3; per = lambda a, b: math.pi * (3 * (a + b) - math.sqrt((3 * a + b) * (a + 3 * b))); P0_ = 2 * math.pi * R0
def hx_of(hy):
    lo, hi = R0, 3.2
    for _ in range(30): m = (lo + hi) / 2; lo, hi = (m, hi) if per(m, hy) < P0_ else (lo, m)
    return lo
def prof(z, flat=1.0):
    """half axes of the tube at height z"""
    if z < 2.0: return (.72, .72)
    if z < ZS: u = (z - 2.0) / (ZS - 2.0); r_ = lerp(.80, R0, math.sin(u * math.pi / 2) ** .9); return (r_, r_)
    u = clamp01((z - ZS) / (ZE - ZS)); hy = lerp(R0, .07, (u ** 1.7) * flat); return (hx_of(hy) if flat else R0, hy)
ZB = [1.5, 1.98, 2.0, 2.05, 2.15, 2.3, 2.5, 2.7, 2.9] + [2.9 + (ZE - 2.9) * k / 44 for k in range(1, 45)] + [14.5, 14.9, ZC]
def tsecs(inset=0.0, flat=1.0, z0=0.0, z1=99): return [(z, max(.02, prof(z, flat)[0] - inset), max(.012, prof(z, flat)[1] - inset), 2) for z in ZB if z0 <= z <= z1]
def squash(v):
    """what the press does to a point"""
    x, y, z = v; g_ = math.exp(-((z - 8.2) / 2.5) ** 2); w_ = math.sin(z * 1.5 + 1.0) * math.exp(-((z - 8.0) / 4.6) ** 2); return (x * (1 - .50 * g_) + .42 * w_, y * (1 + .30 * g_), z - .5 * math.exp(-((z - 12) / 3) ** 2) + .10 * x * g_)
def skey(o, name, fn, val):
    """shape key that moves every point with fn, driven by val(t)"""
    o.shape_key_add(name="Basis"); kb = o.shape_key_add(name=name); co = []
    for v in o.data.vertices: co += list(fn(v.co))
    kb.data.foreach_set("co", co); kb.value = 0; o.data.shape_keys.name = "Keys %s %d" % (o.name, len(bpy.data.shape_keys)); bake_scalar(o.data.shape_keys, 'key_blocks["%s"].value' % name, [val(t) for t in TS]); return o
def sector(name, a0, a1, m_, inset=.10, flat=1.0, z0=2.05, z1=13.6, cut=None):
    """one slice of the pie along the whole tube"""
    bm = bmesh.new(); rows = []; J, M = 7, 14
    for z in [q for q in ZB if z0 <= q <= z1]:
        hx, hy = prof(z, flat); hx -= inset; hy = max(.012, hy - inset); pt = lambda a, r_: bm.verts.new((r_ * hx * math.cos(a), r_ * hy * math.sin(a), z)); rows.append([pt(a0, j / J) for j in range(J)] + [pt(lerp(a0, a1, k / M), 1) for k in range(M + 1)] + [pt(a1, 1 - j / J) for j in range(1, J)])
    for A, B in zip(rows[:-1], rows[1:]):
        for k in range(len(A)): bm.faces.new((A[k], A[(k + 1) % len(A)], B[(k + 1) % len(A)], B[k]))
    bm.faces.new(rows[0][::-1]); bm.faces.new(rows[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); o = mesh_obj(name, bm, [m_] + ([m_] if cut else []))
    for p in o.data.polygons: p.use_smooth = True
    o.data.set_sharp_from_angle(angle=math.radians(35)); return o
AG = [(math.pi / 6 + math.pi / 3 * k, math.pi / 6 + math.pi / 3 * (k + 1)) for k in range(6)]; CM = [1, 0, 2, 0, 1, 2]     # slice colours; the lower three (3, 4, 5) show in the long cut
def shell_tube(name, inset, m_, flat=1.0, z1=99, z0=1.5, wall=.08):
    """thin tube wall, open at both ends"""
    a, b = tsecs(inset, flat, z0, z1), tsecs(inset + wall, flat, z0, z1); bm = bmesh.new(); n = 96; rw = []
    for S__ in (a, b): rw.append([[bm.verts.new((hx * math.cos(2 * math.pi * k / n), hy * math.sin(2 * math.pi * k / n), z)) for k in range(n)] for z, hx, hy, e in S__])
    for q, R_ in enumerate(rw):
        for A, B in zip(R_[:-1], R_[1:]):
            for k in range(n): f = (A[k], A[(k + 1) % n], B[(k + 1) % n], B[k]); bm.faces.new(f if q == 0 else f[::-1])
    for i in (0, -1):
        A, B = rw[0][i], rw[1][i]
        for k in range(n): f = (A[k], B[k], B[(k + 1) % n], A[(k + 1) % n]); bm.faces.new(f if i == 0 else f[::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); o = mesh_obj(name, bm, [m_, M_TIN])
    for p in o.data.polygons: p.use_smooth = True
    o.data.set_sharp_from_angle(angle=math.radians(35)); return o
def cap_(x=0, y=0, z=0, wins=None, m_=None, par=None):
    o = lathe("Cap", [(0, 0), (1.52, 0), (1.62, .10), (1.62, .3), (1.38, 1.75), (1.30, 1.86), (.74, 1.86), (.74, .5), (0, .5)], m_ or M_CAP, 144, rib=lambda a, r_, z: .035 * (1 if math.sin(36 * a) > 0 else -1) if r_ > 1.36 and .2 < z < 1.8 else 0); o.location = (x, y, z)
    if par: adopt(par, o)
    if wins is not None: windows(o, wins)
    return o
# =====================================================================================================
# room: marble top, tiled wall, soft lamps
# =====================================================================================================
W0A = WA_ + WT + WO + WB_
for x in (0, XT, XO, XB): box("Marble", x - 29, x + 29, -30, 24, -2.2, 0, M_MRB, bevel=.2); box("Bath wall", x - 29.9, x + 29.9, 24, 25, -20, 70, M_WAL); sphere("Soft lamp", 2.0, M_LP, (x - 13, 21, 25), 3); sphere("Soft lamp", 1.4, M_LP, (x + 15, 21, 15), 3)
# =====================================================================================================
# A: main tube. YC = where the long cut runs
# =====================================================================================================
YC = -.5; CFA = hidden(box("Cut A front", -20, 20, -20, YC, -5, 30, M_TIN)); CBA = hidden(box("Cut A back", -20, 20, YC, 20, -5, 30, M_TIN)); E_SL = empty("Slab rig"); bake_loc(E_SL, lambda t: (-9.5 * slab(t) ** 1.5, -2.2 * slab(t), 0)); bake_rot(E_SL, lambda t: (0, -.75 * slab(t) ** 1.4, -.5 * slab(t))); WSL = [(T_CUT, C2)]
def sq_(o): return skey(o, "Press", squash, sqz)
o = sq_(shell_tube("Tube", 0, M_TUB)); windows(o, WCLO); o = sq_(shell_tube("Tube band", -.012, M_BAND, 1.0, 5.4, 4.0, .02)); windows(o, WCLO); o = sq_(loftz("Tube end", tsecs(-.01, 1, 14.2, 99), M_TUB, 96)); windows(o, WCLO)
o = sq_(shell_tube("Tube open", 0, M_TUB)); half(o, CFA); windows(o, WOPEN); o = sq_(shell_tube("Tube band open", -.012, M_BAND, 1.0, 5.4, 4.0, .02)); half(o, CFA); windows(o, WOPEN); o = sq_(loftz("Tube end open", tsecs(-.01, 1, 14.2, 99), M_TUB, 96)); windows(o, WOPEN)
for k, (a0, a1) in enumerate(AG): o = sq_(sector("Stripe %d" % k, a0, a1, PM[CM[k]], z0=1.5, cut=True)); half(o, CFA); windows(o, WOPEN)
o = shell_tube("Slab wall", 0, M_TUB); half(o, CBA); part(o, E_SL, WSL); o = shell_tube("Slab band", -.012, M_BAND, 1.0, 5.4, 4.0, .02); half(o, CBA); part(o, E_SL, WSL)
for k in (2, 3, 4, 5): o = sector("Slab stripe", AG[k][0], AG[k][1], PM[CM[k]], cut=True); half(o, CBA); part(o, E_SL, WSL)
o = lathe("Neck plug", [(0, 1.5), (.735, 1.5), (.735, 1.84), (0, 1.84)], M_PW, 64); windows(o, [(T_CUT, C2)]); cap_(wins=[(a, b) for a, b in WA_ if a != S_[9]]); o = cap_(wins=[(S_[9], S_[11])]); half(o, CFA)
o = lathe("Ghost pipe", [(.34, .4), (.46, .4), (.46, 4.6), (.34, 4.6)], M_GHP, 64, True); o.location = (0, YC, 0); windows(o, [(S_[9], S_[10])])
# knife: blade in the plane of the cut
E_KN = empty("Knife rig"); bake_loc(E_KN, lambda t: (.5 * math.sin(t * 9) if .12 < t < T_CUT else 17 * ease((t - T_CUT) / .5) if t < C2 else 0, YC, kz(t))); WKN = [(0, C2), (S_[21], DUR)]
bm = bmesh.new(); pts = [(-4.5, .55), (-3.4, .06), (3.9, 0), (3.9, 2.0), (-2.9, 2.0), (-4.1, 1.3)]
for y0, s_ in ((-.05, 1), (.05, 1)): pass
vf = [bm.verts.new((x, 0 if z < .6 else -.055, z)) for x, z in pts]; vb = [bm.verts.new((x, .001 if z < .6 else .055, z)) for x, z in pts]; bm.faces.new(vf); bm.faces.new(vb[::-1]); [bm.faces.new((vf[i], vb[i], vb[(i + 1) % 6], vf[(i + 1) % 6])) for i in range(6)]; bmesh.ops.recalc_face_normals(bm, faces=bm.faces); o = mesh_obj("Blade", bm, M_KNF); part(o, E_KN, WKN); o = loftz("Knife handle", [(0, .3, 1.15, 3), (.5, .42, 1.2, 3), (5, .48, 1.05, 3), (9.5, .5, 1.25, 3), (10, .35, 1.1, 3)], M_KHD, 48); o.rotation_euler = (0, math.pi / 2, math.pi); o.rotation_euler = (math.pi / 2, 0, math.pi / 2); o.location = (3.8, 0, 1.1); part(o, E_KN, WKN); o = cyl("Bolster", 1.05, .5, (3.9, 0, 1.1), M_STL, 48, None, "X"); o.scale = (1, .45, 1); part(o, E_KN, WKN)
# press pads
for s in (-1, 1):
    E_P = empty("Press rig"); bake_loc(E_P, lambda t, s=s: (s * (lerp(9.5, 3.0, prs(t)) if t < S_[4] else lerp(3.4, 1.05, sqz(t)) + 6 * ease((t - C18 + .02) / .01) * (1 if t >= C18 else 0)) + .42 * math.sin(8.2 * 1.5 + 1.0) * sqz(t) * (1 if S_[17] <= t < S_[21] else 0), 0, 8.2)); WPR = [(S_[3], S_[4]), (S_[17], C18)]
    o = cyl("Pad", 2.3, 1.0, (s * .5, 0, 0), M_PAD, 64, None, "X"); bevel_mod(o, .25, 4); part(o, E_P, WPR); o = cyl("Pad plate", 2.5, .4, (s * 1.2, 0, 0), M_STL, 64, None, "X"); bevel_mod(o, .08, 2); part(o, E_P, WPR); o = cyl("Pad rod", .6, 24, (s * 13.2, 0, 0), M_STL, 48, None, "X"); part(o, E_P, WPR)
# equal flow: three arrows in step
for i, (x, m_) in enumerate(((-1.02, M_AR), (0, M_AW), (1.02, M_AB))): pass
for x, m_ in ((-1.05, M_AW), (0, M_AR), (1.05, M_AW)): o = arrow("Flow arrow", 1.7, .13, m_, [(C19, S_[20])]); bake_loc(o, lambda t, x=x: (x + .42 * math.sin((9.4 - 2.2 * (t - C19)) * 1.5 + 1.0) * .55, YC - .35, 9.4 - 2.2 * (t - C19) - .8))
# =====================================================================================================
# T: tube cut across, pie slices
# =====================================================================================================
ZT_ = 8.0; E_T = empty("Cross rig", (XT, 0, 0)); o = shell_tube("Cross tube", 0, M_TUB, 1.0, ZT_); part(o, E_T, WT); o = shell_tube("Cross band", -.012, M_BAND, 1.0, 5.4, 4.0, .02); part(o, E_T, WT); cap_(par=E_T, wins=WT)
for k, (a0, a1) in enumerate(AG):
    o = sector("Pie %d" % k, a0, a1, PM[CM[k]], z1=ZT_ - .02); am = (a0 + a1) / 2; part(o, E_T, WT); bake_loc(o, lambda t, k=k, am=am: (0, 0, 0) if t < S_[11] else (1.15 * math.cos(am) * pie(t), 1.15 * math.sin(am) * pie(t), (2.3 + .55 * math.sin(k * 1.9 + 1)) * ease((t - T_PIE + .2 - .06 * k) / .45) * (1 - ease((t - S_[12] + .15) / .12))))
# =====================================================================================================
# O: the 1955 tube. Outlet down, pipe inside the neck, colour around it
# =====================================================================================================
ZO = 5.6; E_O = empty("Old rig", (XO, 0, ZO)); CO = hidden(box("Cut O", XO - 20, XO + 20, -20, 0, 0, 40, M_OCUT)); CO2 = hidden(box("Cut O back", XO - 20, XO + 20, 0, 20, 0, 40, M_OCUT)); WOF = [(S_[2], S_[3]), (S_[4], S_[4] + 1.5)]; WOS = [(S_[4], S_[9])]; E_OF = empty("Old front rig"); adopt(E_O, E_OF); bake_loc(E_OF, lambda t: (0, -14 * ease((t - S_[4] - .7) / .8) ** 1.5 if t >= S_[4] else 0, 0))
OS = [(.52, -1.25), (.66, -1.25), (.66, .55), (.80, .70), (1.55, 1.25), (R0 + .05, 1.75), (R0 + .05, 9.6), (R0 - .08, 9.6), (R0 - .08, 1.85), (1.46, 1.40), (.62, .80), (.52, .60)]
def oldp(name, prof_, m_, rib=None, whole=False):
    a = lathe(name, prof_, m_, 128, True, rib, True, M_OCUT if m_ is M_OLD else m_); half(a, CO); part(a, E_O, WOS); b = lathe(name + " front", prof_, m_, 128, True, rib, True, M_OCUT if m_ is M_OLD else m_); half(b, CO2); part(b, E_OF, WOF); return a, b
oldp("Old tube", OS, M_OLD, lambda a, r_, z: .03 * math.sin(26 * z) if r_ < .67 and r_ > .6 and z < .6 else 0)
oldp("Old band", [(R0 + .04, 3.6), (R0 + .075, 3.6), (R0 + .075, 6.4), (R0 + .04, 6.4)], M_ORD); oldp("Old line", [(R0 + .04, 6.9), (R0 + .075, 6.9), (R0 + .075, 7.2), (R0 + .04, 7.2)], M_ORD)
o = loftz("Old top", [(9.6 + (z - 2.9) * .6, hx + .05, hy + .05, 2) for z, hx, hy, e in tsecs(0, 1, 2.9)], M_OLD, 96); part(o, E_O, WO)
carve_h = [cyl("hole", .10, 2, (XO, 0, ZO), M_PIP, 24)]; [bpy.data.objects.remove(q) for q in carve_h]
pb = lathe("Pipe", [(.33, -1.0), (.42, -1.0), (.42, 2.80), (.33, 2.80)], M_PIP, 96, True, cut=M_PIP); hc = []
for k in range(8): a = math.pi / 8 + math.pi / 4 * k; h_ = cyl("ph", .095, .5, (.38 * math.cos(a), .38 * math.sin(a), -.45), M_PIP, 24); h_.location = (0, 0, 0); h_.data.transform(Matrix.Translation((.38 * math.cos(a), .38 * math.sin(a), -.45)) @ Matrix.Rotation(a, 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "Y") @ Matrix.Translation((-.38 * math.cos(a), -.38 * math.sin(a), .45))); hc.append(h_)
carve(pb, hc); half(pb, CO); part(pb, E_O, WOS)
WC_ = lathe("Colour ring", [(.43, -.95), (.51, -.95), (.51, .60), (.61, .82), (1.45, 1.42), (R0 - .10, 1.88), (R0 - .10, 2.5), (.43, 2.79)], M_PR, 128, True, cut=M_PR); half(WC_, CO); part(WC_, E_O, WOS); o = lathe("White in pipe", [(0, -1.24), (.325, -1.24), (.325, 2.80), (0, 2.80)], M_PW, 64, cut=M_PW); half(o, CO); part(o, E_O, WOS); o = lathe("White in tube", [(0, 2.81), (.43, 2.81), (R0 - .10, 2.52), (R0 - .10, 9.0), (0, 9.2)], M_PW, 96, cut=M_PW); half(o, CO); part(o, E_O, WOS)
# paste string with painted stripes
E_RP = empty("String rig", (0, 0, -1.2)); adopt(E_O, E_RP); bake_scale(E_RP, lambda t: (1, 1, RL(t))); o = lathe("String", [(0, 0), (.50, 0), (.50, -.92), (.44, -.97), (.25, -1.0), (0, -1.0)], M_PW, 72); part(o, E_RP, WOS); ST_ = [math.pi / 8 + math.pi / 4 * k for k in range(8)]
for a in ST_: o = curve_obj("String stripe", [(.455 * math.cos(a), .455 * math.sin(a), -.95 * k / 20) for k in range(21)], .085, M_PR); part(o, E_RP, WOS)
for a in ST_:
    if math.sin(a) > 0: o = curve_obj("Inner stripe", [(.31 * math.cos(a), .31 * math.sin(a), -.45 - .8 * k / 10) for k in range(11)], .07, M_PR); part(o, E_O, [(T_SNK, S_[9])])
BR = src(sphere("Red bead", 1.0, M_AR, sub=2)); BW = src(sphere("White bead", 1.0, M_AW, sub=2))
for i, a in enumerate((math.radians(178), math.radians(140), math.radians(40), math.radians(2))): c_, s_ = math.cos(a), max(.02, math.sin(a)) * .3; o = pathflow("Colour flow", bez([(1.5 * c_, s_ - .12, 2.2), (.95 * c_, s_ - .12, 1.1), (.50 * c_, s_ - .1, .5), (.47 * c_, s_ - .1, -.2), (.44 * c_, s_ - .1, -.45), (.30 * c_, s_ - .1, -.62), (.30 * c_, s_ - .1, -1.2)], 60), 26, integ(lambda t: .42), BR, .050, .05, squ, [(S_[7], S_[8])], seed=i); adopt(E_O, o)
for x in (-.15, .15): o = pathflow("White flow", [(x, -.12, 7.0 - 8.2 * k / 40) for k in range(41)], 40, integ(lambda t: .30), BW, .05, .10, None, [(S_[5], S_[6]), (S_[7], S_[8])], seed=int(x * 100)); adopt(E_O, o)
# =====================================================================================================
# F: filling line. Clear tube, nozzle with six channels, row of tubes
# =====================================================================================================
E_F = empty("Fill rig", (XF, 0, 0)); fl = lambda v: v
def rf(o, inset): return skey(o, "Flat", lambda v, i=inset: (lambda hx1, hy1, hx0, hy0: (v[0] * hx1 / hx0, v[1] * hy1 / hy0, v[2]))(max(.02, prof(v[2], 1)[0] - i), max(.012, prof(v[2], 1)[1] - i), max(.02, prof(v[2], 0)[0] - i), max(.012, prof(v[2], 0)[1] - i)), crm)
o = rf(shell_tube("Clear tube", 0, M_TGL, 0), .0); part(o, E_F, WFL); cap_(par=E_F, wins=WFL); o = rf(loftz("Crimp band", [(z, prof(z, 0)[0] + .03, prof(z, 0)[1] + .03, 2) for z in (14.3, 14.8, 15.28)], M_CRL, 96), -.03); part(o, E_F, [(T_FLAT - .1, S_[17])])
for k, (a0, a1) in enumerate(AG):
    o = rf(sector("Laid %d" % k, a0, a1, PM[CM[k]], .10, 0, 2.05, 12.6), .10); part(o, E_F, [(S_[15] - .12, S_[17])]); o = sector("Rising %d" % k, a0, a1, PM[CM[k]], .10, 0, 2.9, 12.6); 
    for v in o.data.vertices: v.co.z = (v.co.z - 2.9) / 9.7
    part(o, E_F, [(C14, S_[15] - .12)]); bake_loc(o, lambda t: (0, 0, 2.55)); bake_scale(o, lambda t: (1, 1, max(.01, 10.05 * fil(t))))
E_N = empty("Nozzle rig"); adopt(E_F, E_N); bake_loc(E_N, lambda t: (0, 0, nz(t))); WN = [(S_[14], S_[15] + .7)]; o = lathe("Nozzle", [(1.02, 0), (1.42, 0), (1.42, .3), (1.30, .7), (1.30, 26), (1.02, 26)], M_STL, 96, True); part(o, E_N, WN); o = boxes("Nozzle walls", [(-.04, .04, -1.1, 1.1, .03, 1.4)], M_STL); part(o, E_N, WN)
for k in (1, 2): o = boxes("Nozzle walls", [(-.04, .04, -1.1, 1.1, .03, 1.4)], M_STL); o.rotation_euler = (0, 0, math.pi / 3 * k); part(o, E_N, WN)
for k, (a0, a1) in enumerate(AG): am = (a0 + a1) / 2; o = curve_obj("Feed", [(2.0 * math.cos(am), 2.0 * math.sin(am), 26), (1.9 * math.cos(am), 1.9 * math.sin(am), 19), (1.45 * math.cos(am), 1.45 * math.sin(am), 16.5)], .34, PM[CM[k]]); part(o, E_N, WN)
for s in (-1, 1): o = box("Jaw", -4.2, 4.2, *sorted((s * .02, s * 1.5)), 14.15, 15.35, M_STL, bevel=.12); part(o, E_F, [(S_[15], S_[17])]); bake_loc(o, lambda t, s=s: (0, s * lerp(6.5, .10, jaw(t)), 13 * ease((t - S_[16] + .05) / .5))); o = box("Jaw face", -3.9, 3.9, *sorted((s * .0, s * .05)), 14.25, 15.25, M_HOT); part(o, E_F, [(S_[15], S_[17])]); bake_loc(o, lambda t, s=s: (0, s * lerp(6.5, .10, jaw(t)), 13 * ease((t - S_[16] + .05) / .5)))
TBS = src(shell_tube("Row tube src", 0, M_TUB, 0)); TBF = src(shell_tube("Row tube flat src", 0, M_TUB, 1)); CPS = src(cap_()); RWX = [(-1) ** k * 6.4 * (k // 2 + 1) for k in range(12)]
for y in (0, 9, 18): L_ = [x for x in RWX if y or x]; part(instances("Row open", [(x, y, 0) for x in (L_ + ([0] if y else [])) if x >= 0], TBS), E_F, WFL); part(instances("Row done", [(x, y, 0) for x in L_ if x < 0], TBF), E_F, WFL); part(instances("Row caps", [(x, y, 0) for x in L_ + ([0] if y else [])], CPS), E_F, WFL)
o = box("Conveyor", -60, 60, -4.5, 23, -2, 0, M_MCH, bevel=.3); part(o, E_F, WFL); o = boxes("Conveyor edge", [(-60, 60, -4.8, -4.4, -2.2, .5)], M_STL, bevel=.08); part(o, E_F, WFL); PK = src(cyl("Cup src", 2.1, .8, (0, 0, .4), M_STL, 48)); part(instances("Cups", [(x, y, 0) for y in (0, 9, 18) for x in RWX + [0]], PK), E_F, WFL); o = box("Factory wall", -29, 29, 40, 41, -30, 80, M_MCH); part(o, E_F, WFL); o = boxes("Factory lamps", [(x, x + 9, 38.8, 39.4, z, z + .5) for x in (-27, -10, 7, 20) for z in (18, 30)], M_LP); part(o, E_F, WFL)
# =====================================================================================================
# B: brush, ribbon, tube laying it down
# =====================================================================================================
E_B = empty("Brush rig", (XB, 0, 3.2)); o = loftz("Brush head", [(-3.6, .1, .3, 2.4), (-3.4, .22, .62, 2.6), (-2.6, .27, .80, 2.8), (2.4, .28, .82, 2.8), (3.6, .26, .52, 2.4), (5.2, .26, .34, 2.2), (9, .34, .42, 2.2), (17, .42, .62, 2.4)], M_BHD, 64); o.rotation_euler = (0, math.pi / 2, 0); part(o, E_B, WB_); TF = [(-3.0 + .52 * i, -.5 + .5 * j) for i in range(11) for j in range(3)]
for m_, sel in ((M_BRI, 0), (M_BRB, 1)): Rb = random.Random(sel); TS_ = src(cyl("Bristle src", .035, 1.15, (0, 0, .57), m_, 6)); P = [(x + Rb.gauss(0, .075), y + Rb.gauss(0, .075), .22) for q, (x, y) in enumerate(TF) if (q // 3) % 2 == sel for _ in range(26)]; part(instances("Bristles", P, TS_, [(Rb.gauss(0, .05), Rb.gauss(0, .05), 0) for _ in P]), E_B, WB_)
RP = bez([(-2.7, 0, 1.72), (-1.5, .08, 1.78), (0, -.06, 1.80), (1.4, .07, 1.78), (2.5, 0, 1.76)], 60); u_of = lambda t: clamp01((t - S_[20] - .1) / 1.55); NS = 30
def rope_piece(i0, i1, first, last):
    bm = bmesh.new(); rows = []; n = 48
    for i in range(i0, i1 + 1): p = RP[i]; k_ = .62 * (min(1, .35 + i / 4) if first else 1) * (min(1, .3 + (60 - i) / 4) if last else 1); rows.append([bm.verts.new((p.x, p.y + k_ * math.cos(2 * math.pi * q / n), p.z + k_ * math.sin(2 * math.pi * q / n) * (.88 if math.sin(2 * math.pi * q / n) > 0 else .7))) for q in range(n)])
    for A, B in zip(rows[:-1], rows[1:]):
        for q in range(n): f = bm.faces.new((A[q], A[(q + 1) % n], B[(q + 1) % n], B[q])); f.material_index = [0, 1, 0, 2, 0, 1][(q // 8) % 6]; f.smooth = True
    bm.faces.new(rows[0]); bm.faces.new(rows[-1][::-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return mesh_obj("Ribbon", bm, PM)
for i in range(NS): t_ = S_[20] + .1 + 1.55 * (i + .5) / NS; part(rope_piece(2 * i, 2 * i + 2, i < 2, i > NS - 3), E_B, [(min(t_, S_[21] - .05), S_[21])])
E_BT = empty("Laying tube rig"); adopt(E_B, E_BT); bake_loc(E_BT, lambda t: tuple(RP[min(60, int(60 * u_of(t)))] + Vector((.10, 0, .62 + 3.0 * ease((t - S_[21] + .4) / .4))))); bake_rot(E_BT, lambda t: (0, .62, 0)); o = shell_tube("Laying tube", 0, M_TUB); o.location = (0, 0, -1.2); part(o, E_BT, WB_); o = shell_tube("Laying band", -.012, M_BAND, 1.0, 5.4, 4.0, .02); o.location = (0, 0, -1.2); part(o, E_BT, WB_); o = lathe("Laying neck", [(.45, .0), (.62, .0), (.68, .9), (.45, .9)], M_TUB, 64, True); part(o, E_BT, WB_)
# =====================================================================================================
# light
# =====================================================================================================
cool, day, wrm = (.74, .88, 1.0), (.94, .97, 1.0), (1.0, .88, .74)
for nm, x, W_ in (("A", 0, WA_), ("T", XT, WT), ("O", XO, WO), ("B", XB, WB_), ("F", XF, WFL)):
    for n2, loc, sz, en, rgb, tg in (("key", (-14, -19, 22), 9, 4300, day, (0, 0, 7)), ("fill", (17, -20, 8), 12, 2000, cool, (0, 0, 6)), ("rim", (11, 13, 21), 7, 4200, cool, (0, 0, 8)), ("rim2", (-13, 12, 10), 6, 2400, wrm, (0, 0, 7)), ("wall", (0, 6, 34), 12, 3800, cool, (0, 24, 12)), ("front", (3, -16, 3), 5, 520, wrm, (0, 0, 5))): _, d_ = area(n2 + " " + nm, (x + loc[0], loc[1], loc[2]), sz, 0, rgb, (x + tg[0], tg[1], tg[2])); lit(d_, W_, en)
spot("Beam room", (-18, 14, 36), (0, 0, 3), 36000, day, 26, WA_, .8); spot("Beam fill", (XF - 20, 12, 40), (XF, 0, 6), 90000, day, 24, WFL, .8); spot("Beam fill 2", (XF + 22, 16, 40), (XF + 2, 2, 8), 60000, cool, 22, WFL, .8); finish_lights()
sky([(0.0, (.10, .15, .19)), (.4, (.13, .20, .26)), (1.0, (.09, .15, .22))], 1.0); haze("Air fill", (XF - 28, XF + 28, -20, 36, -3, 44), .0045, WFL); haze("Air room", (-26, 26, -8, 23, 0, 40), .0022, WA_)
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
W0, W1 = (-6.0, -21.8, 12.2), (.7, 0, 9.3); T3 = lambda p, x: (p[0] + x, p[1], p[2])
SHOTS = [
    (0.0, W0, W1, 50, "cut"), (C2 - .02, (-2.6, -19.0, 10.6), (.2, 0, 8.3), 50),
    (C2, (XT + 3.4, -8.6, 18.0), (XT, 0, 7.6), 50, "cut"), (S_[1] - .02, (XT + 1.0, -5.0, 16.4), (XT, 0, 7.9), 50),
    (S_[1], (2.6, -8.6, 10.6), (0, YC, 9.4), 50, "cut"), (S_[2] - .02, (-1.4, -7.4, 6.4), (0, YC, 5.6), 50),
    (S_[2], (XO - 2.6, -15, 10.0), (XO, 0, 9.6), 50, "cut"), (S_[3] - .02, (XO - 6.4, -31, 15), (XO, 0, 12.6), 50),
    (S_[3], (6.0, -23, 12.0), (0, 0, 8.4), 50, "cut"), (S_[4] - .02, (3.4, -17.5, 9.8), (0, 0, 8.2), 50),
    (S_[4], (XO + 7.0, -30, 15.0), (XO, 0, 12.0), 50, "cut"), (C4 - .02, (XO + 3.0, -15.0, 8.6), (XO, 0, 8.0), 50),
    (C4, (XO - 3.4, -9.6, 8.2), (XO, 0, 7.0), 50, "cut"), (S_[5] - .02, (XO - 1.4, -6.8, 7.2), (XO, 0, 6.6), 50),
    (S_[5], (XO + 2.6, -11.0, 9.6), (XO, 0, 8.2), 50, "cut"), (S_[6], (XO + 1.8, -9.0, 8.4), (XO, 0, 7.4), 50), (S_[7] - .02, (XO + .6, -7.0, 7.7), (XO, 0, 7.0), 50),
    (S_[7], (XO - 2.0, -4.6, 6.0), (XO, 0, 5.4), 50, "cut"), (S_[8] - .02, (XO - 1.0, -3.7, 5.3), (XO, 0, 4.9), 50),
    (S_[8], (XO + 3.4, -8.0, 4.4), (XO, 0, 3.8), 50, "cut"), (S_[9] - .02, (XO + 2.0, -9.6, 4.0), (XO, 0, 3.6), 50),
    (S_[9], (4.6, -11.0, 5.6), (0, 0, 3.4), 50, "cut"), (S_[10] - .02, (1.2, -8.6, 4.0), (0, 0, 3.2), 50),
    (S_[10], (-3.0, -10.5, 5.6), (0, 0, 5.0), 50, "cut"), (S_[11] - .02, (-1.4, -13.0, 9.6), (0, 0, 8.0), 50),
    (S_[11], (XT - 5.4, -11.5, 18.5), (XT, 0, 8.2), 50, "cut"), (S_[12] - .02, (XT - 2.4, -9.0, 18.5), (XT, 0, 8.6), 50),
    (S_[12], (XF - 9, -28, 14), (XF, 0, 8.6), 50, "cut"), (S_[13], (XF - 6, -22, 19), (XF, 0, 10.6), 50), (S_[14] - .02, (XF - 3.0, -13.0, 25), (XF, 0, 13.6), 50),
    (S_[14], (XF + 8.0, -20.5, 13.5), (XF, 0, 9.2), 50, "cut"), (C14 - .02, (XF + 5.0, -14.0, 7.6), (XF, 0, 5.2), 50),
    (C14, (XF - 4.6, -12.6, 6.4), (XF, 0, 4.6), 50, "cut"), (S_[15] - .02, (XF - 5.4, -18.0, 12.4), (XF, 0, 9.6), 50),
    (S_[15], (XF + 4.6, -10.5, 27.5), (XF, 0, 13.0), 50, "cut"), (S_[16] - .02, (XF + 2.6, -8.6, 24.5), (XF, 0, 13.8), 50),
    (S_[16], (XF - 4.0, -13.5, 17.0), (XF, 0, 13.8), 50, "cut"), (S_[17] - .02, (XF - 1.6, -14.5, 15.6), (XF, 0, 12.6), 50),
    (S_[17], (-4.4, -20.0, 11.6), (0, 0, 8.2), 50, "cut"), (C18 - .02, (-2.8, -16.8, 10.2), (0, 0, 8.0), 50),
    (C18, (2.6, -12.6, 10.0), (0, 0, 8.2), 50, "cut"), (S_[19] - .02, (1.4, -9.8, 9.0), (0, YC, 8.0), 50),
    (S_[19], (-3.0, -6.6, 8.8), (0, YC, 8.0), 50, "cut"), (C19 - .02, (-1.2, -5.8, 8.6), (0, YC, 7.8), 50),
    (C19, (1.6, -11.0, 9.6), (0, YC, 7.4), 50, "cut"), (S_[20] - .02, (.8, -9.4, 7.8), (0, YC, 6.2), 50),
    (S_[20], (XB - 5.0, -13.0, 10.4), (XB - .2, 0, 5.4), 50, "cut"), (S_[21] - .02, (XB - 3.0, -11.4, 9.0), (XB + .1, 0, 5.1), 50),
    (S_[21], (-9.0, -26.0, 13.5), (.4, 0, 8.8), 50, "cut"), (DUR, W0, W1, 50),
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
