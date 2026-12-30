# How a wildfire gets into the attic (3d-145). Sets, 1 unit = 1 m: A street (0), B cut house (200), W wall of the first house (400), H wall of the house next door (440), C vent screens, 1 unit = 1 cm (600), D one ember, 1 unit = 1 cm (800), N six neighborhoods as a model (1000).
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
random.seed(145)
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
T_FIRE, T_BURN, T_FLAMES, T_TOUCH, T_EMBER, T_WOOD, T_RIDES, T_CALI, T_THREE, T_SINGLE = K("wildfire", 0), K("burn", 0), K("flames", 0), K("touching", 0), K("ember", 1), K("burning", 1), K("rides", 1), K("california", 2), K("three", 2), K("single", 2)
T_TWO, T_SAMEST, T_MILE, T_HERE, T_GUT, T_LEAVES, T_CHIPS, T_ALONG, T_VENT = K("two", 4), K("same", 4), K("mile", 5), K("embers", 5), K("gutter", 6), K("leaves", 6), K("chips", 7), K("along", 7), K("vent", 8)
T_BREATHE, T_QUART, T_STRAIGHT, T_LAND, T_CARD, T_NEWS, T_HBURNS, T_INOUT = K("breathe", 9), K("quarter", 10), K("straight", 10), K("land", 11), K("cardboard", 11), K("newspapers", 11), K("burns", 12), K("inside", 12)
T_NEXT, T_SWIND, T_HALF, T_CLEAN, T_FIVE, T_GRAVEL, T_NOTH, T_FENCE, T_WICK, T_LEADS, T_WALL, T_METAL = K("next", 13), K("wind", 14), K("half", 15), K("clean", 16), K("five", 17), K("gravel", 17), K("nothing", 17), K("fence", 18), K("wick", 19), K("leads", 19), K("wall", 19), K("metal", 20)
T_WORK, T_CLOSED, T_YARDS, T_FOUR, T_NOTONE, T_LOST, T_165, T_LOOK, T_WIDER, T_EIGHTH, T_GETIN = K("work", 21), K("closed", 22), K("cleared", 22), K("four", 23), K("not", 23), K("lost", 24), K("one", 24), K("look", 25), K("wider", 26), K("eighth", 26), K("get", 26)
XB, XW, XH, XC, XD, XN = 200.0, 400.0, 440.0, 600.0, 800.0, 1000.0
WA = [(0, S_[1]), (S_[4], S_[6]), (S_[13], S_[15]), (S_[27], DUR)]; WB = [(S_[9], S_[10]), (S_[11], S_[13])]; WW = [(S_[6], S_[9]), (S_[18], S_[20]), (S_[25], S_[26])]; WH = [(S_[16], S_[18]), (S_[20], S_[21]), (S_[22], S_[23])]
WC = [(S_[10], S_[11]), (S_[15], S_[16]), (S_[26], S_[27])]; WD = [(S_[1], S_[2])]; WN = [(S_[2], S_[4]), (S_[21], S_[22]), (S_[23], S_[25])]
CUTS_ = sorted({a for W_ in (WA, WB, WW, WH, WC, WD, WN) for a, b in W_ if a > 0} | {S_[5], S_[7], S_[8], S_[12], S_[17], S_[24]}); next_cut = lambda t: min([c for c in CUTS_ if c > t + .02] + [DUR])
fl_ = lambda t, s=0.0: .82 + .18 * math.sin(t * 11.3 + s) * math.sin(t * 7.1 + 2 * s)               # fire flicker
def hf_(t):   # how hard the first house on the street burns, 0..1
    if t < S_[1]: return .35 + .65 * ease((t - T_BURN + .25) / .9)
    if t < S_[13]: return 0.0
    return .75
bx = lambda t: .05 + 1.5 * ease((t - T_LAND - .1) / (S_[13] - T_LAND)) ** 1.6 if t >= S_[11] else 0.0                 # char radius on the boxes
atf = lambda t: ease((t - T_NEWS + .1) / .8) * .55 + .45 * ease((t - S_[12]) / .7) if S_[11] <= t < S_[13] else 0.0       # attic flames
def fy(t):    # where the fire on the wood fence is (y, wall at 0)
    if t < S_[20]: return -8.2 + 7.6 * ease((t - S_[18] - .2) / (T_WALL - S_[18] + .1))
    return -4.4 + 2.55 * ease((t - S_[20]) / 1.3)
calm = lambda t: 1.0 if S_[25] <= t < S_[26] else 0.0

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
def burning(m_, dist, scale=9.0, amp=.22, rim=.05, gain=2.0):
    """char where dist(g, world position) < 0, with a glowing edge that eats its way outward"""
    b = bsdf_of(m_); g = G(m_.node_tree); p = g.N.new("ShaderNodeNewGeometry").outputs["Position"]; e = g.add(dist(g, p), g.mul(g.sub(g.noise(p, scale, 4.0, .6), .5), amp * 2)); ch = g.smooth(e, -rim * .6, rim * .3, 1.0, 0.0); lk = b.inputs["Base Color"].links
    base = lk[0].from_socket if lk else tuple(b.inputs["Base Color"].default_value)[:3]; g.L(g.mixc(ch, base, (.012, .009, .008)), b.inputs["Base Color"])
    ed = g.mul(g.smooth(e, -rim * 2.2, -rim * .2), g.smooth(e, -rim * .1, rim * .5, 1.0, 0.0)); cr = g.mul(ch, g.smooth(g.noise(p, scale * 3.2, 3.0, .6), .60, .70), .30); b.inputs["Emission Color"].default_value = (1.0, .39, .032, 1); g.L(g.mul(g.add(ed, cr), gain), b.inputs["Emission Strength"]); return m_
def near(pts, r_fn, k=1.0):
    def f(g, p):
        d = None
        for q in pts: v = g.N.new("ShaderNodeVectorMath"); v.operation = "DISTANCE"; g.L(p, v.inputs[0]); v.inputs[1].default_value = q; d = v.outputs["Value"] if d is None else g.m("MINIMUM", d, v.outputs["Value"])
        return g.sub(d, g.val(r_fn))
    return f
def siding(name, tint, b=1.5): m_ = pbr("weathered_plank_siding", 0.6, 0.05, name, b); grade(m_, 0.15, 1.0, tint); return m_
M_SI1, M_SI2 = siding("Siding cream", (1.0, .84, .58), 4.6), siding("Siding blue", (.34, .62, .86), 2.6); M_LUM = lumber("Framing"); M_TRS = lumber("Trusses", along_x=True); M_TRP = M_TRS; M_WLP = M_LUM; M_PLY = pbr("plywood", 0.9, 0.1, "Sheathing", 1.0)
M_SHG = pbr("grey_roof_01", 0.5, 0.1, "Shingles", 1.3); M_KIT = pbr("painted_plaster_wall", 0.8, 0.05, "Inner wall", 1.0); grade(M_KIT, 0.4, 0.95, (0.98, 0.84, 0.64)); M_CFL = pbr("brushed_concrete", 0.5, 0.1, "Garage floor", 0.8); fix_rough(M_CFL, 0.12, 0.28); M_CON = pbr("brushed_concrete", 0.4, 0.2, "Driveway", 0.9)
M_GRASS = pbr("leafy_grass", 0.4, 0.0, "Lawn", 0.9); grade(M_GRASS, .8, .9, (.95, .92, .50)); M_ASP = pbr("asphalt_02", 0.35, 0.0, "Road", 0.7); fix_rough(M_ASP, .18, .4)
M_DW, _b = mat("Garage door", (.74, .72, .66), .35); M_DS, _b = mat("Garage door 2", (.74, .72, .66), .35); M_STL, _b = mat("Steel", (.62, .65, .70), .28, .6); M_DKM, _b = mat("Dark metal", (.05, .055, .06), .35, .7); M_TRIM, _b = mat("Trim", (.72, .71, .67), .4); M_INT, _b = mat("Dark inside", (.02, .02, .025), .9); M_BRC = M_STP = M_STL
M_WIN, _b = emat("Window light", (1.0, .52, .16), 1.5); M_LEAF, _b = mat("Leaves", (.045, .085, .035), .85); M_BRK = pbr("bark_brown_01", 1.0, 0.0, "Bark", 1.0); M_OAK = pbr("fine_grained_wood", 1.2, 0.0, "Oak", 2.2); M_SOFA, _b = mat("Sofa", (.62, .20, .12), .9); M_CARD = pbr("dirty_carpet", .8, .0, "Rug", 2.0); grade(M_CARD, .9, 1.2, (.95, .62, .36)); M_INS, _b = mat("Insulation", (.86, .55, .50), .95); noise_bump(M_INS, 7.0, .9, ((.62, .32, .30), (.96, .68, .62)))
M_DUST, _b = mat("Ash", (.25, .23, .21), .9); M_RAW = lumber("Raw wood", 1.3); M_MIR, _b = mat("Polished black", (.010, .018, .020), .10); coat(M_MIR, 1.0, .03); M_VNT, _b = mat("Gable vent", (.10, .10, .10), .6); glow_by(M_VNT, lambda t: hf_(t) * fl_(t), (1.0, .30, .04), 7.0)
M_AIR, _b = emat("Fresh air", (.25, .80, 1.0), 2.6, alpha=.80); M_EMB, _b = emat("Ember", (1.0, .40, .035), 1.6); g = G(M_EMB.node_tree); _q = g.noise(g.N.new("ShaderNodeTexCoord").outputs["Object"], 1.7, 3.0, .6); _e = next(n for n in g.N if "Strength" in n.inputs and n.type in ("EMISSION", "BSDF_PRINCIPLED")) if not any("Emission Strength" in n.inputs for n in g.N) else next(n for n in g.N if "Emission Strength" in n.inputs); g.L(g.smooth(_q, .38, .60, .35, 2.1), _e.inputs["Emission Strength" if "Emission Strength" in _e.inputs else "Strength"]); M_EMT, _b = emat("Ember trail", (1.0, .40, .035), 1.7, alpha=.9); M_GLV, _b = mat("Galvanized", (.66, .69, .72), .30, .7)
M_CHAR, _b = mat("Charred ember", (.014, .010, .008), .8); g = G(M_CHAR.node_tree); _p = g.N.new("ShaderNodeTexCoord").outputs["Object"]; _v = g.N.new("ShaderNodeTexVoronoi"); _v.feature = "DISTANCE_TO_EDGE"; _v.inputs["Scale"].default_value = 2.6; _w = g.N.new("ShaderNodeVectorMath"); g.L(_p, _w.inputs[0]); _n = g.noise(_p, 2.2, 3.0); g.L(g.xyz(_n, _n, g.mul(_n, .6)), _w.inputs[1]); g.L(_w.outputs[0], _v.inputs["Vector"])
_ck = g.smooth(_v.outputs["Distance"], .10, .0); _pt = g.smooth(g.noise(_p, 1.1, 3.0, .6), .46, .66); _pl = g.val(lambda t: .8 + .2 * math.sin(t * 7) * math.sin(t * 4.3 + 1)); _b.inputs["Emission Color"].default_value = (1.0, .39, .032, 1); g.L(g.mul(g.add(g.mul(_ck, 1.0), g.mul(_pt, .55)), _pl, 2.0), _b.inputs["Emission Strength"]); _bp = g.N.new("ShaderNodeBump"); _bp.inputs["Strength"].default_value = .9; _bp.inputs["Distance"].default_value = .12; g.L(g.add(_v.outputs["Distance"], g.mul(g.noise(_p, 7.0, 4.0), .3)), _bp.inputs["Height"]); g.L(_bp.outputs["Normal"], _b.inputs["Normal"])
# ---------- flame cards ----------
def uv_nodes(g): n = g.N.new("ShaderNodeUVMap"); n.uv_map = "UVMap"; x = g.N.new("ShaderNodeSeparateXYZ"); g.L(n.outputs[0], x.inputs[0]); return x.outputs[0], x.outputs[1]
FLAME = [(0.0, (0.75, 0.09, 0.002)), (0.33, (1.0, 0.27, 0.010)), (0.68, (1.0, 0.54, 0.05)), (1.0, (1.0, 0.70, 0.17))]
def flame_mat(name, gain, speed=1.0, strength=5.0, lean=1.0):
    m_ = bpy.data.materials.new(name); m_.use_nodes = True; m_.node_tree.nodes.clear(); g = G(m_.node_tree); out = g.N.new("ShaderNodeOutputMaterial"); mx = g.N.new("ShaderNodeMixShader"); tr = g.N.new("ShaderNodeBsdfTransparent"); em = g.N.new("ShaderNodeEmission"); g.L(tr.outputs[0], mx.inputs[1]); g.L(em.outputs[0], mx.inputs[2]); g.L(mx.outputs[0], out.inputs["Surface"]); fac = mx.inputs[0]
    x, v = uv_nodes(g); rnd = g.N.new("ShaderNodeObjectInfo").outputs["Random"]; sd = g.mul(rnd, 47.0); T = g.time(); u = g.mul(g.sub(x, 0.5), 2.0); up = g.mul(T, g.add(1.3 * speed, g.mul(rnd, 0.7 * speed)))
    n1 = g.noise(g.xyz(g.add(g.mul(u, 0.7), sd), g.sub(g.mul(v, 1.5), up), sd), 1.5, 2.0); n2 = g.noise(g.xyz(g.add(g.mul(u, 2.4), sd), g.sub(g.mul(v, 1.9), g.mul(up, 1.6)), g.mul(sd, 1.7)), 2.0, 3.0, 0.55); uu = g.add(u, g.mul(g.sub(n1, 0.5), v, 2.4 * lean))
    wid = g.mul(g.m("POWER", g.m("MAXIMUM", g.sub(1.0, v), 0.001), 0.65), g.smooth(v, -0.1, 0.22, 0.45, 1.0), 0.66); body = g.sub(1.0, g.m("DIVIDE", g.m("ABSOLUTE", uu), g.add(wid, 0.02))); f = g.sub(g.add(body, g.mul(g.sub(n2, 0.5), g.add(0.5, g.mul(v, 1.9)))), g.mul(v, 0.32)); gv = g.val(gain); f = g.sub(f, g.mul(g.sub(1.0, gv), 0.75))
    g.L(g.mul(g.smooth(f, 0.02, 0.55), g.smooth(v, 0.0, 0.14), g.smooth(g.m("ABSOLUTE", u), 0.8, 1.0, 1.0, 0.0), g.smooth(v, 0.86, 1.0, 1.0, 0.0), 0.86, g.smooth(gv, 0.0, 0.1)), fac); g.L(g.ramp(f, FLAME), em.inputs["Color"]); g.put(em.inputs["Strength"], g.smooth(f, 0.1, 1.0, strength * 0.3, strength)); return m_
_cards, FACE = {}, []
def card(name, m_, loc, sx, sz, wins, amt=None):
    if m_.name not in _cards:
        bm = bmesh.new(); vs = [bm.verts.new(p) for p in ((-0.5, 0, 0), (0.5, 0, 0), (0.5, 0, 1), (-0.5, 0, 1))]; fa = bm.faces.new(vs); uvl = bm.loops.layers.uv.new("UVMap")
        for lp, q in zip(fa.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): lp[uvl].uv = q
        me = bpy.data.meshes.new("card_" + m_.name); bm.to_mesh(me); bm.free(); me.materials.append(m_); _cards[m_.name] = me
    o = bpy.data.objects.new(name, _cards[m_.name]); CL.objects.link(o); o.location = loc; o.scale = (sx, 1, sz); windows(o, wins); FACE.append(o)
    if amt: bake_scale(o, lambda t: (sx * (.4 + .6 * amt(t)), 1, max(.001, sz * amt(t))))
    return no_diffuse(o)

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
    if False:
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
    if not cut: prism_xz("Front gable", [(-LX - .17, HZ), (LX + .17, HZ), (0, RZ + .1)], -.02, .02, sid); boxes("Gable vent", [(-.25, .25, -.04, -.02, 3.5, 3.9)], M_VNT)
    for o in [o for o in bpy.data.objects if o not in b2 and o is not R and o.parent is None]: o.parent = R; o.matrix_parent_inverse = Matrix.Translation((-LX - OV, 0, -HZ))
    def rl(t): p = rfn(t); u = max(0, p - .16); return (LX + OV + 7.5 * u * u, .8 * u, HZ + 5.2 * u * (1.25 - .62 * u) + .05 * min(1, p * 8))
    bake_loc(R, rl); bake_rot(R, lambda t: (.12 * max(0, rfn(t) - .1), min(1.25, .9 * rfn(t) + 1.0 * max(0, rfn(t) - .3)), .10 * rfn(t)))
    SP = []
    if False:
        for i, y in enumerate(TY):
            for s in (-1, 1):
                x = s * (LX - .05); o = boxes("Strap", [(x - .045, x + .045, y - .030, y - .020, HZ - .30, zr(LX - .05) + th + .005), (x - .045, x + .045, y + .020, y + .030, HZ - .30, zr(LX - .05) + th + .005), (x - .045, x + .045, y - .030, y + .030, zr(LX - .035) + th - .002, zr(LX - .035) + th + .006)], M_STP); SP.append((i, s, o))
    for o in static + [R] + [q[2] for q in SP]: o.parent = root
    return root, R, SP
SHGL = {}
for s in (-1, 1): bm = bmesh.new(); add_box(bm, -.135, .135, -.142, .142, -.005, .007); q = src(mesh_obj("Shingle", bm, M_SHG)); q.data.transform(Matrix.Rotation(s * math.atan(SL), 4, "Y")); SHGL[s] = q
zero = lambda t: (0.0, 0.0); R_ = random.Random(7)
A1, RA1, _ = house(0, 0, WA, False, False, M_SI1, zero, lambda t: 0.0, M_DW); A2, RA2, _ = house(0, 11.5, WA, False, True, M_SI2, zero, lambda t: 0.0, M_DS); B1, RB1, _ = house(XB, 0, WB, True, False, M_SI1, zero, lambda t: 0.0, M_DW)
for o, W_ in ((A1, WA), (A2, WA), (B1, WB)): windows(o, W_)
# embers: a small glowing chip, instanced by the thousand
EMB = src(sphere("Ember chip", .8, M_EMB, sub=1, lump=.55, seed=4)); EMB.data.transform(Matrix.Diagonal((1.0, .6, 1.35, 1)))
LEAF = src(sphere("Leaf clump", .30, M_LEAF, sub=2, lump=.6)); STONE = src(sphere("Stone", .5, mat("Gravel", (.36, .35, .33), .85)[0], sub=2, lump=.35, seed=3))
M_CHP = pbr("bark_brown_01", 2.0, 0, "Wood chips", 2.2); grade(M_CHP, 1.1, 1.2, (1.0, .72, .48)); bm = bmesh.new(); add_box(bm, -.5, .5, -.17, .17, -.07, .07); CHIP = src(mesh_obj("Chip", bm, M_CHP))
M_DRY, _b = mat("Dry leaf", (.36, .17, .05), .8); noise_bump(M_DRY, 5.0, .3, ((.20, .08, .02), (.52, .28, .08))); bm = bmesh.new(); vs = [bm.verts.new((.5 * math.cos(a) * (1.0 if k % 2 else .62), .32 * math.sin(a) * (1.0 if k % 2 else .7), .16 * abs(math.sin(a)) + .05 * math.cos(2 * a))) for k, a in enumerate(2 * math.pi * i / 14 for i in range(14))]; ce = bm.verts.new((0, 0, 0)); [bm.faces.new((ce, vs[i], vs[(i + 1) % 14])) for i in range(14)]; DLEAF = src(mesh_obj("Leaf", bm, M_DRY))
def ember_wind(name, bx_, vel, n, sz, rate, W_, amount=None, wob=.25):
    P = [tuple(R_.uniform(bx_[2 * k], bx_[2 * k + 1]) for k in range(3)) for _ in range(n)]; V = [tuple(v * R_.uniform(.75, 1.25) for v in vel) for _ in range(n)]; o = motes(name, P, V, EMB, rate, wob, sz, amount); windows(o, W_); return o
def hot_spots(name, P, W_, on, sz): o = instances(name, P, EMB, [(R_.uniform(0, 6), R_.uniform(0, 6), 0) for _ in P], [(sz * R_.uniform(.6, 1.4),) * 3 for _ in P], on, [R_.random() for _ in P]); no_diffuse(o); windows(o, W_); return o

# =====================================================================================================
# SET A (x = 0): the street, the ridge on fire a mile away
# =====================================================================================================
box("Lawn", -60, 120, -60, 120, -.62, -.12, M_GRASS); boxes("Drive", [(-8.2, -LX - .17, oy + .5, oy + 5.5, -.13, -.02) for oy in (0, 11.5)], M_CON, .01); boxes("Road", [(-15.0, -8.2, -60, 120, -.13, -.09)], M_ASP); boxes("Curb", [(x, x + .18, -60, 120, -.12, -.02) for x in (-8.3, -15.1)], M_CON); boxes("Road line", [(-11.65, -11.5, y, y + 2, -.09, -.086) for y in range(-20, 60, 5)], M_TRIM); box("Lawn B", XB - 60, XB + 60, .2, 70, -.62, -.12, M_GRASS)
GRS = src(prism_xz("Blade", [(-.012, 0), (.012, 0), (.03, .16)], 0, .001, M_GRASS)); GP = []
while len(GP) < 9000:
    x, y = R_.uniform(-8, 8), R_.uniform(-7, 19)
    if not (-LX - 1.6 < x < LX + 1.6 and any(oy - 1.5 < y < oy + 7.6 for oy in (0, 11.5))) and not (x < -LX and any(oy + .4 < y < oy + 5.6 for oy in (0, 11.5))): GP.append((x, y, -.12))
instances("Grass blades", GP, GRS, [(R_.gauss(0, .25), .3 + R_.gauss(0, .25), R_.uniform(-.7, .7)) for _ in GP], [(1, 1, R_.uniform(.5, 1.3)) for _ in GP])
def strip(oy, w_):   # a band around the house, without the drive
    P = []
    while len(P) < 2600:
        x, y = R_.uniform(-LX - .17 - w_, LX + .17 + w_), R_.uniform(oy - w_, oy + LY + .17 + w_)
        if not (-LX - .17 < x < LX + .17 and oy < y < oy + LY + .17) and not (x < -LX and oy + .4 < y < oy + 5.6): P.append((x, y, -.10))
    return P
P = strip(0, .8); instances("Chips A", P, CHIP, [(R_.uniform(-.4, .4), R_.uniform(-.4, .4), R_.uniform(0, 6)) for _ in P], [(.13 * R_.uniform(.6, 1.4),) * 3 for _ in P]); P = strip(11.5, 1.5); instances("Gravel A", P, STONE, [(0, 0, R_.uniform(0, 6)) for _ in P], [(.10 * R_.uniform(.7, 1.5),) * 3 for _ in P]); boxes("Gravel bed", [(-LX - 1.7, LX + 1.7, 10.0, 19.2, -.14, -.105)], pbr("gravel", .6, 0, "Gravel bed", 1.3))
def tree(x, y, h, seed):
    r = random.Random(seed); T_ = empty("Tree", (x, y, -.12)); bm = bmesh.new(); add_cyl(bm, .16, h * .62, (0, 0, h * .31), 12, r2=.09); [add_seg(bm, (0, 0, h * .5), (r.uniform(-.9, .9), r.uniform(-.9, .9), h * .8), .045, 6) for _ in range(5)]; tk = mesh_obj("Trunk", bm, M_BRK); pts = []
    while len(pts) < 150: v = Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1))).normalized() * (r.random() ** .4); pts.append((v.x * h * .27, v.y * h * .27, h * .78 + v.z * h * .26))
    cr = instances("Crown", pts, LEAF, [(r.random() * 6, r.random() * 6, 0) for _ in pts], [(r.uniform(.6, 1.3),) * 3 for _ in pts]); tk.parent = T_; cr.parent = T_; bake_rot(T_, lambda t: (-.10 - .05 * math.sin(t * 4.2 + seed), .04 * math.sin(t * 6 + seed), 0))
for x, y, h, sd in ((9.5, 22, 7, 3), (15, 14, 8, 6), (-18.5, 27, 6, 5), (12.5, -7.5, 6.0, 1), (XB + 9.5, 12, 6.5, 7), (XB - 8.5, 13, 6, 8)): tree(x, y, h, sd)
M_HILL, _b = mat("Ridge", (.018, .014, .012), .95)
def rh(x, y): u = (x + y) / 1.414; v = (x - y) / 1.414; return max(-2, (26 + 9 * math.sin(v * .021 + 1.2) + 5 * math.sin(v * .057)) * math.exp(-((u - 235) / 55) ** 2) + 3 * MN.noise(Vector((x * .03, y * .03, 0))) - 1.2)
windows(grid_hf("Ridge", 60, 330, -90, 330, 6.0, rh, M_HILL), WA); M_FR = flame_mat("Ridge fire", lambda t: 1.0, .45, 4.0, .8)
for i in range(120): v = -190 + 380 * i / 119 + R_.uniform(-2, 2); u = 235 - R_.uniform(0, 46) * (.4 + .6 * math.sin(v * .05 + 1) ** 2); x, y = (u + v) / 1.414, (u - v) / 1.414; s = R_.uniform(5, 12); card(f"Ridge fire {i}", M_FR, (x, y, rh(x, y) - 1.0), s * .9, s, WA)
ember_wind("Embers A", (-14, 34, -26, 22, .4, 12), (-15, 21, -1.6), 700, .032, .42, WA); ember_wind("Embers A far", (30, 120, -40, 90, 2, 40), (-30, 38, 2), 500, .16, .16, WA, wob=1.5)
# the first house burns from inside: vent, eaves and roof
M_FA = flame_mat("House fire", hf_, .9, 3.6, .8); FA_ = [(0, S_[1]), (S_[27], DUR)]
for i in range(26):
    y = R_.uniform(.3, 5.8); x = R_.choice((-1, -1, 1)) * R_.uniform(.0, 2.6); s = R_.uniform(1.1, 2.3); card(f"Roof fire {i}", M_FA, (x, y, 4.72 - SL * abs(x)), s * .8, s, FA_, lambda t, i=i: ease((t - T_BURN - .10 - .05 * (i % 9)) / .55) if t < S_[1] else .55)
for i in range(7): card(f"Vent fire {i}", M_FA, (-.30 + .10 * i, -.10 - .02 * i, 3.55 + .04 * (i % 3)), .45, R_.uniform(.8, 1.35), FA_, lambda t, i=i: ease((t - T_BURN + .25) / .4) if t < S_[1] else .4)
for i in range(9): card(f"Eave fire {i}", M_FA, (-LX - .45, .5 + .62 * i, 2.52), .5, R_.uniform(.6, 1.0), FA_, lambda t, i=i: ease((t - T_BURN - .3 - .04 * i) / .5) if t < S_[1] else 0.0)
ember_wind("Roof sparks", (-2.4, 2.4, .5, 5.5, 4.2, 5.2), (-1.5, 2.8, 4.5), 160, .022, .8, FA_, lambda t: hf_(t))
ring("Next house", (-LX - .35, 14.5, 1.6), T_NEXT, 2.9, CYAN, axis="X"); ring("Two a", (-LX - .35, 3, 1.6), T_TWO, 2.5, GOLD, axis="X"); ring("Two b", (-LX - .35, 14.5, 1.6), T_TWO + .22, 2.5, GOLD, axis="X")

# =====================================================================================================
# SET B (x = 200): the same house cut open, embers land in the attic
# =====================================================================================================
ZA = HZ + .11; boxes("Attic deck", [(XB - 1.7, XB + 2.5, .06 + .30 * k, .34 + .30 * k, HZ + .09, ZA) for k in range(8)], M_PLY)
LP = [(XB + 1.30, .32, ZA + .34), (XB + .38, .34, ZA + .24), (XB + 1.95, .40, ZA + .20), (XB - .55, .42, ZA + .40)]; bd = near(LP, bx)
def cardboard(name, rgb): m_, b = mat(name, rgb, .85); noise_bump(m_, 9.0, .15, (tuple(c_ * .8 for c_ in rgb), rgb)); return burning(m_, bd, 7.0, .10, .035, 2.0)
M_BX1, M_BX2, M_NWS = cardboard("Cardboard", (.50, .30, .13)), cardboard("Cardboard 2", (.40, .23, .10)), cardboard("Newspaper", (.62, .60, .54)); M_TAPE = cardboard("Tape", (.70, .55, .30))
BXS = [(1.02, 1.60, .22, .70, 0, .42), (1.70, 2.20, .26, .72, 0, .28), (-.90, -.22, .24, .80, 0, .46), (-.78, -.34, .30, .70, .465, .78), (1.10, 1.50, .28, .62, .425, .70), (-1.55, -1.02, .4, .9, 0, .34)]
for i, (a, b, c_, d, e, f) in enumerate(BXS):
    boxes("Box", [(XB + a, XB + b, c_, d, ZA + e, ZA + f)], (M_BX1, M_BX2)[i % 2], .008); boxes("Box tape", [(XB + (a + b) / 2 - .03, XB + (a + b) / 2 + .03, c_ - .002, d + .002, ZA + f - .10, ZA + f + .002)], M_TAPE)
boxes("Newspapers", [(XB + .12 + R_.uniform(-.02, .02), XB + .62 + R_.uniform(-.02, .02), .24, .60, ZA + .018 * k, ZA + .018 * k + .014) for k in range(14)] + [(XB - .16, XB + .06, .28, .5, ZA + .02 * k, ZA + .02 * k + .015) for k in range(6)], M_NWS, .003)
boxes("Eave blocking", [(XB + LX + .10, XB + LX + .13, y + .03, y + .56, HZ - .01, HZ + .035) for y in TY[:-1]] + [(XB + LX + .10, XB + LX + .13, y + .03, y + .56, HZ + .115, HZ + .15) for y in TY[:-1]], M_LUM); bm = bmesh.new(); [add_seg(bm, (XB + LX + .115, y + .03, HZ + .035 + .0065 * k), (XB + LX + .115, y + .56, HZ + .035 + .0065 * k), .0009, 4) for y in TY[:3] for k in range(13)]; [add_seg(bm, (XB + LX + .115, y + .03 + .0075 * k, HZ + .03), (XB + LX + .115, y + .03 + .0075 * k, HZ + .12), .0009, 4) for y in TY[:3] for k in range(71)]; mesh_obj("Eave screen", bm, M_GLV)
boxes("Ridge vent", [(XB - .24, XB + .24, 0, LY + .3, RZ + .30, RZ + .34)], M_DKM, .01)
def spline(P, n=70):
    P = [Vector(p) for p in P]; Q = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]; out = []
    for i in range(n):
        u = (len(P) - 1) * i / (n - 1); k = min(len(P) - 2, int(u)); f = u - k; a, b, c_, d = Q[k:k + 4]; out.append(tuple(.5 * ((2 * b) + (c_ - a) * f + (2 * a - 5 * b + 4 * c_ - d) * f * f + (3 * b - a - 3 * c_ + d) * f ** 3)))
    return out
def stream(name, P, wins, rate, ln, r_, ph, m_):
    """a dash of air that runs along a path again and again"""
    o = curve_obj(name, spline(P), r_, m_); fr = lambda t: ((t * rate + ph) % 1.0) * (1 + ln); bake_scalar(o.data, "bevel_factor_end", [min(1.0, max(.001, fr(t))) for t in TS]); bake_scalar(o.data, "bevel_factor_start", [min(.999, max(0.0, fr(t) - ln)) for t in TS]); windows(o, wins); return no_diffuse(o)
for k in range(16):   # fresh air: in under both eaves, out at the ridge
    s = 1 if k % 2 else -1; y = -.02 + .06 * (k // 2); j = R_.uniform(-.1, .1); stream(f"Air {k}", [(XB + s * 6.2, y, 1.6 + j), (XB + s * 4.3, y, 2.1 + j), (XB + s * 3.75, y, 2.58), (XB + s * 3.3, y, 2.80), (XB + s * (2.2 + j), y, 3.15), (XB + s * 1.0, y, 3.95), (XB + s * .12, y, 4.70), (XB + s * .10, y, 5.05), (XB - s * .9, y, 5.5 + j), (XB - s * 2.6, y, 5.9)], [(S_[9], S_[10])], .62, .22, .020, R_.random(), M_AIR)
for k in range(46):   # embers: along the wind, up under the eave, through the screen, down onto the boxes
    q = LP[k % 4]; y = R_.uniform(-.02, .30); j = R_.uniform(-.25, .25); ph = R_.random(); stream(f"Ember {k}", [(XB + 9.0, y, 2.9 + 3 * j), (XB + 6.0, y, 2.5 + 2 * j), (XB + 4.3, y, 2.30 + j * .5), (XB + 3.72, y, 2.62), (XB + 3.35, y, 2.80), (XB + 2.6, y + .05, 3.02 + j * .5), ((XB + 2.6 + q[0]) / 2, q[1] + j * .3, 3.35 + j * .4), (q[0] + j * .5, q[1] + j * .4, q[2] + .01)], [(S_[11], S_[13])], .62, .022, .013, ph, M_EMB)
ember_wind("Embers B", (XB + 3.9, XB + 16, -1.2, 5, .3, 7.5), (-16, 1.0, -1.2), 420, .026, .5, [(S_[11], S_[13])]); M_FB = flame_mat("Attic fire", lambda t: atf(t) if inwin(t, WB) else 0.0, 1.0, 3.4, .8)
for i in range(30):
    q = LP[i % 4]; x = q[0] + R_.uniform(-.35, .35); s = R_.uniform(.45, .85); card(f"Box fire {i}", M_FB, (x, q[1] + R_.uniform(-.12, .5), ZA + R_.uniform(.05, .35)), s * .75, s, [(S_[11], S_[13])], lambda t, i=i: ease((t - T_NEWS + .1 - .03 * (i % 8)) / .7))
for i in range(28): x = XB + R_.uniform(-2.7, 2.7); s = R_.uniform(.9, 1.9); card(f"Roof B {i}", M_FB, (x, R_.uniform(-.08, 2.2), RZ + .16 - SL * abs(x - XB)), s * .8, s, [(S_[12], S_[13])], lambda t, i=i: ease((t - T_HBURNS + .1 - .04 * (i % 9)) / .55))
for i in range(22): x = XB + R_.uniform(-2.4, 2.4); s = min(1.7, (RZ - HZ - SL * abs(x - XB)) * R_.uniform(.8, 1.1)); card(f"Attic fire {i}", M_FB, (x, R_.uniform(.1, 2.5), ZA), s * .8, s, [(S_[12], S_[13])], lambda t, i=i: ease((t - S_[12] - .03 * (i % 8)) / .5))
ring("Inlet", (XB + 3.62, -.06, 2.76), S_[11] + .1, .7, RED); ring("Landing", (LP[0][0], .1, LP[0][2]), T_LAND + .1, .55, GOLD)

# =====================================================================================================
# SETS W and H (x = 400, 440): one wall of each house, close up. The wind blows toward +y
# =====================================================================================================
EY, EZ = -.55, 2.425
def wall_set(ox, hard):
    sid = M_SI2 if hard else M_SI1; zr = lambda y: 2.70 + .5 * y; b0 = set(bpy.data.objects)
    boxes("Wall", [(ox - 4, ox + 4, 0, .15, .15 if hard else -.05, 2.70)], sid); boxes("Footing", [(ox - 4.03, ox + 4.03, -.02 if hard else .02, .3, -.4, .15 if hard else -.05)], M_CON); boxes("Side walls", [(ox + s * 4 - .08, ox + s * 4 + .08, .15, 6, -.05, 2.7) for s in (-1, 1)], sid); [prism_yz("Side gable", [(0, 2.68), (6, 2.68), (3, 4.28)], ox + s * 4 - .08, ox + s * 4 + .08, sid) for s in (-1, 1)]
    X = [ox - 4.2 + .6 * i for i in range(15)]; [prism_yz("Eave rafter", [(EY, zr(EY)), (1.5, zr(1.5)), (1.5, zr(1.5) + .15), (EY, zr(EY) + .15)], x - .02, x + .02, M_LUM) for x in X]; z1 = lambda y: zr(y) + .15
    prism_yz("Roof deck", [(EY - .03, z1(EY - .03)), (3, z1(3)), (6.6, z1(-.6)), (6.6, z1(-.6) + .03), (3, z1(3) + .03), (EY - .03, z1(EY - .03) + .03)], ox - 4.4, ox + 4.4, M_PLY)
    pts = [(ox - 4.4 + .3 * c_ + (.15 if r2 % 2 else 0), EY - .02 + .145 + .24 * r2, z1(EY - .02 + .145 + .24 * r2) + .042) for r2 in range(15) for c_ in range(30)]; bm = bmesh.new(); add_box(bm, -.143, .143, -.150, .135, -.005, .007); q = src(mesh_obj("Shingle", bm, M_SHG)); q.data.transform(Matrix.Rotation(math.atan(.5) - .03, 4, "X")); instances("Shingles", pts, q, None, [(1, 1, R_.uniform(.7, 1.4)) for _ in pts])
    boxes("Fascia", [(ox - 4.4, ox + 4.4, EY - .03, EY, EZ - (.05 if hard else 0), EZ + .16)], M_TRIM)
    gz0, gz1, gy0, gy1 = EZ + .03, EZ + .14, EY - .16, EY - .03; m_ = M_GLV if hard else M_TRIM; boxes("Gutter", [(ox - 4.4, ox + 4.4, gy0, gy1, gz0, gz0 + .004), (ox - 4.4, ox + 4.4, gy0 - .004, gy0, gz0, gz1), (ox - 4.4, ox + 4.4, gy0 - .016, gy0, gz1 - .012, gz1), (ox - 4.4, ox + 4.4, gy1 - .004, gy1, gz0, gz1)], m_); boxes("Gutter straps", [(x - .01, x + .01, gy0, gy1, gz1 - .006, gz1 - .002) for x in X[::2]], M_STL)
    VX = [ox + .3 * k for k in (-9, -5, -1, 3, 7)]; bm = bmesh.new(); L_ = []
    if hard:
        boxes("Soffit", [(ox - 4.4, ox + 4.4, EY, -.34, EZ - .012, EZ), (ox - 4.4, ox + 4.4, -.22, 0, EZ - .012, EZ)], M_TRIM); boxes("Soffit bars", [(x - .02, x + .02, -.34, -.22, EZ - .012, EZ) for x in X], M_TRIM); boxes("Soffit dark", [(ox - 4.3, ox + 4.3, -.36, -.20, EZ + .05, EZ + .06)], M_INT)
        [add_seg(bm, (ox - 4.4, -.34 + .0055 * k, EZ - .004), (ox + 4.4, -.34 + .0055 * k, EZ - .004), .0007, 4) for k in range(23)]; [add_seg(bm, (ox - 1.6 + .0055 * k, -.34, EZ - .004), (ox - 1.6 + .0055 * k, -.22, EZ - .004), .0007, 4) for k in range(590)]
    else:
        for i, x in enumerate(X[:-1]):
            xa, xb = x + .02, x + .58; v = any(abs((xa + xb) / 2 - q) < .02 for q in VX); L_ += [(xa, xb, -.02, .02, 2.695, 2.85)] if not v else [(xa, xa + .08, -.02, .02, 2.695, 2.85), (xb - .08, xb, -.02, .02, 2.695, 2.85), (xa + .08, xb - .08, -.02, .02, 2.695, 2.72), (xa + .08, xb - .08, -.02, .02, 2.82, 2.85)]
        boxes("Blocking", L_, M_LUM); boxes("Vent dark", [(x - .2, x + .2, .08, .09, 2.70, 2.84) for x in VX], M_INT)
        for x in VX: [add_seg(bm, (x - .2, -.022, 2.72 + .0075 * k), (x + .2, -.022, 2.72 + .0075 * k), .0010, 4) for k in range(14)]; [add_seg(bm, (x - .2 + .0075 * k, -.022, 2.72), (x - .2 + .0075 * k, -.022, 2.82), .0010, 4) for k in range(54)]
    mesh_obj("Vent screen", bm, M_GLV)
    boxes("Window", [(ox + 1.2, ox + 2.4, -.012, .0, .95, 2.05)], M_WIN); boxes("Window trim", [(ox + 1.1, ox + 2.5, -.035, 0, z - .05, z + .05) for z in (.95, 1.5, 2.05)] + [(ox + x - .05, ox + x + .05, -.038, 0, .898, 2.102) for x in (1.2, 1.8, 2.4)], M_TRIM)
    box("Yard", ox - 19, ox + 19, -45, 0, -.62, -.05, M_GRASS); w_ = 1.52 if hard else .95; P = [(ox + R_.uniform(-4.2, 4.2), -R_.uniform(.02, w_), -.03 + R_.uniform(0, .035)) for _ in range(9000 if hard else 5200)]
    if hard: boxes("Gravel bed H", [(ox - 4.3, ox + 4.3, -w_, 0, -.06, -.035)], bpy.data.materials["Gravel bed"]); instances("Gravel H", P, STONE, [(R_.uniform(0, 6), 0, R_.uniform(0, 6)) for _ in P], [(.042 * R_.uniform(.6, 1.6),) * 3 for _ in P]); boxes("Edging", [(ox - 4.35, ox + 4.35, -w_ - .06, -w_, -.06, .03)], M_CON, .01)
    else: boxes("Chip bed", [(ox - 4.3, ox + 4.3, -w_, 0, -.06, -.035)], pbr("bark_brown_01", 2, 0, "Chip bed", .9)); instances("Chips W", P, CHIP, [(R_.uniform(-.5, .5), R_.uniform(-.5, .5), R_.uniform(0, 6)) for _ in P], [(.085 * R_.uniform(.5, 1.6),) * 3 for _ in P])
    GP = []
    while len(GP) < 7000:
        x, y = ox + R_.uniform(-7, 5), -R_.uniform(w_ + .08, 9)
        GP.append((x, y, -.05))
    instances("Grass W", GP, GRS, [(R_.gauss(0, .25), -.3 + R_.gauss(0, .25), R_.uniform(-.7, .7)) for _ in GP], [(1, 1, R_.uniform(.3, .8)) for _ in GP])
    return b0
def lambda_y(g, p): s = g.N.new("ShaderNodeSeparateXYZ"); g.L(p, s.inputs[0]); return s.outputs[1]
# the fence: wood boards, and next door metal for the last five feet
FX = -2.6; M_FN1 = pbr("weathered_planks", 1.0, 0, "Fence wood", 1.6); grade(M_FN1, .9, 1.2, (1.0, .74, .48)); burning(M_FN1, lambda g, p: g.sub(lambda_y(g, p), g.val(fy)), 5.0, .35, .06, 3.4)
wall_set(XW, False); wall_set(XH, True)
for ox, y1 in ((XW, -.03), (XH, -1.56)):
    n = int((9.0 + y1) / .145); boxes("Fence boards", [(ox + FX - .011, ox + FX + .011, y1 - .145 * (k + 1) + .008, y1 - .145 * k, .02, 1.72 + .03 * (k % 2)) for k in range(n)], M_FN1, .004); boxes("Fence rails", [(ox + FX + .011, ox + FX + .05, -9.0, y1, z, z + .085) for z in (.35, 1.35)], M_FN1); boxes("Fence posts", [(ox + FX + .011, ox + FX + .10, y - .045, y + .045, -.1, 1.78) for y in (y1 - .06, -3.4, -5.4, -7.4, -9.0)], M_FN1)
M_MF, _b = mat("Metal fence", (.10, .11, .12), .32, .8); glow_by(M_MF, lambda t: .35 * seg_on(t, T_METAL - .25, S_[21]), (.15, .75, .95), 1.0); boxes("Metal panel", [(XH + FX - .02, XH + FX + .02, -1.54, -.03, z, z + .05) for z in (.08, .85, 1.66)] + [(XH + FX - .03, XH + FX + .03, y - .03, y + .03, -.1, 1.76) for y in (-1.51, -.06)] + [(XH + FX - .011, XH + FX + .011, -.16 - .105 * k, -.138 - .105 * k, .1, 1.68) for k in range(13)], M_MF)
def leaves(n, ox): return [(ox + R_.uniform(-4, 4), R_.uniform(EY - .145, EY - .045), EZ + .055 + R_.uniform(0, .10)) for _ in range(n)]
P = leaves(3600, XW); instances("Gutter leaves", P, DLEAF, [(R_.uniform(-1.0, 1.0), R_.uniform(-1.0, 1.0), R_.uniform(0, 6)) for _ in P], [(.062 * R_.uniform(.6, 1.4),) * 3 for _ in P]); P = [(XW + R_.uniform(-4, 4), y, 2.70 + .5 * y + .205) for y in [EY + .62 * R_.random() ** 2.2 for _ in range(520)]]; instances("Roof leaves", P, DLEAF, [(.46 + R_.uniform(-.3, .3), R_.uniform(-.3, .3), R_.uniform(0, 6)) for _ in P], [(.062 * R_.uniform(.6, 1.4),) * 3 for _ in P])
# embers that land: gutter, chips, gravel
hot_spots("Hot gutter", [(XW + R_.uniform(-2.2, 2.2), R_.uniform(EY - .13, EY - .05), EZ + .150) for _ in range(150)], [(S_[6], S_[7])], lambda t: ease((t - S_[6] - .1) / 1.6), .008); hot_spots("Hot chips", [(XW + R_.uniform(-2.4, 2.6), -abs(R_.gauss(0, .38)) - .03, .03) for _ in range(220)], [(S_[7], S_[8])], lambda t: ease((t - S_[7]) / 1.7), .010)
hot_spots("Hot gravel", [(XH + R_.uniform(-3.2, 3.2), -R_.uniform(.05, 1.5), .035) for _ in range(150)], [(S_[17], S_[18])], lambda t: ease((t - S_[17]) / 1.0) * (1 - ease((t - T_NOTH + .25) / .9)), .010)
M_FW = flame_mat("Small fire", lambda t: 1.0, 1.1, 3.2, .8)
for i in range(16): x = XW + R_.uniform(-.9, 1.1); s = R_.uniform(.10, .22); card(f"Gutter fire {i}", M_FW, (x, EY - .09 + R_.uniform(-.03, .03), EZ + .12), s * .9, s, [(S_[6], S_[7])], lambda t, i=i: ease((t - T_LEAVES + .1 - .03 * (i % 9)) / .5))
for i in range(24): x = XW + R_.uniform(-1.2, 1.2); s = R_.uniform(.14, .42); card(f"Chip fire {i}", M_FW, (x, -R_.uniform(.03, .45), -.01), s * .8, s, [(S_[7], S_[8])], lambda t, i=i: ease((t - T_ALONG + .2 - .04 * (i % 9)) / .6))
for ox, W_, n in ((XW, [(S_[18], S_[20])], 60), (XH, [(S_[20], S_[21])], 60)):
    for i in range(n):
        y = -8.0 + (7.85 if ox == XW else 6.35) * (i + .5) / n; s = R_.uniform(.55, 1.15); card(f"Fence fire {i}", M_FW, (ox + FX + R_.uniform(-.06, .06), y, R_.uniform(.0, 1.25)), s * .75, s, W_, lambda t, y=y: ease((fy(t) - y) / .5) * (1 - .65 * ease((fy(t) - y - 1.6) / 2.2)))
for i in range(10): card(f"Wall fire {i}", M_FW, (XW + FX + R_.uniform(-.45, .45), -.10, R_.uniform(0, 1.2)), .55, R_.uniform(.7, 1.2), [(S_[19], S_[20])], lambda t, i=i: ease((t - T_WALL + .15 - .02 * i) / .35))
for ox, W_, nm in ((XW, [(S_[6], S_[9]), (S_[18], S_[20])], "W"), (XH, WH, "H")): ember_wind(f"Embers {nm}", (ox - 6, ox + 6, -13, -1.5, .3, 6.0), (-1.0, 11, -1.6), 420, .011, .55, W_, wob=.15); ember_wind(f"Embers {nm} far", (ox - 25, ox + 25, 12, 50, 1, 16), (-6, 14, 0), 200, .07, .25, W_, wob=.6)
for k in range(40):   # embers straight at the vent
    x = XW - .3 + R_.uniform(-.17, .17); j = R_.uniform(-1, 1); z = 2.77 + R_.uniform(-.035, .035); stream(f"To vent {k}", [(x + .5 * j + .6, -4.2, 1.5 + .6 * j), (x + .3 * j, -2.2, 1.9 + .4 * j), (x + .08 * j, -.9, 2.28 + .12 * j), (x, -.25, 2.66 + .02 * j), (x, .06, z)], [(S_[8], S_[9])], 1.05, .030, .0045, R_.random(), M_EMB)
ring("Vent hit", (XW - .3, -.06, 2.77), T_VENT + .05, .15, RED); ring("Vent look", (XW - .3, -.06, 2.77), T_LOOK + .25, .15, CYAN); ring("Metal", (XH + FX - .05, -.8, .9), T_METAL, 1.05, CYAN, axis="X"); ring("Wall hit", (XW + FX, -.08, 1.0), T_WALL + .05, .9, RED)
M_FT, _b = emat("Five feet", (.25, .80, 1.0), 2.2); o = boxes("Five feet line", [(XH - .012, XH + .012, -1.50, -.03, .05, .06)] + [(XH - .10, XH + .10, y - .012, y + .012, .05, .06) for y in (-1.50, -.04)], M_FT); no_diffuse(o); windows(o, [(T_FIVE, S_[18])])

# =====================================================================================================
# SET C (x = 600, 1 unit = 1 cm): the screen seen from inside the attic, embers come at the camera
# =====================================================================================================
W2 = [(S_[10], S_[11])], [(S_[15], S_[16])], [(S_[26], S_[27])]; M_VB = lumber("Vent frame", 1.1, rep=.10); M_GLC, _b = mat("Wire", (.70, .72, .75), .24, .75)
def screen(x0, x1, z0, z1, pitch, r_, W_):
    bm = bmesh.new(); nx, nz = round((x1 - x0) / pitch), round((z1 - z0) / pitch); px, pz_ = (x1 - x0) / nx, (z1 - z0) / nz
    for i in range(nx + 1):
        x = x0 + px * i; P = [(x, r_ * .85 * (1 if (i + k) % 2 else -1), z0 + pz_ * k) for k in range(nz + 1)]; [add_seg(bm, a, b, r_, 6) for a, b in zip(P[:-1], P[1:])]
    for k in range(nz + 1):
        z = z0 + pz_ * k; P = [(x0 + px * i, -r_ * .85 * (1 if (i + k) % 2 else -1), z) for i in range(nx + 1)]; [add_seg(bm, a, b, r_, 6) for a, b in zip(P[:-1], P[1:])]
    o = smooth(mesh_obj("Screen", bm, M_GLC)); windows(o, W_); return px, pz_
def frame(x0, x1, z0, z1, W_, mid=None): o = boxes("Frame", [(x0 - 9, x0 + .3, -1.94, 1.94, z0 - 9, z1 + 9), (x1 - .3, x1 + 9, -1.94, 1.94, z0 - 9, z1 + 9), (x0, x1, -1.9, 1.9, z0 - 9, z0 + .3), (x0, x1, -1.9, 1.9, z1 - .3, z1 + 9)] + ([(mid - .45, mid + .45, -1.85, 1.85, z0, z1)] if mid is not None else []), M_VB); windows(o, W_)
frame(XC - 5, XC + 5, -8.5, 8.5, WC[:2]); frame(XC - 5, XC + 5, -8.5, 8.5, W2[2], XC); PQ = screen(XC - 5, XC + 5, -8.5, 8.5, .705, .035, W2[0]); PH_ = screen(XC - 5, XC + 5, -8.5, 8.5, .3625, .0225, W2[1]); screen(XC - 5, XC - .2, -8.5, 8.5, .705, .035, W2[2]); screen(XC + .2, XC + 5, -8.5, 8.5, .3625, .0225, W2[2])
EMC = src(sphere("Ember lump", .5, M_CHAR, sub=2, lump=.5, seed=5)); BLOB = src(sphere("Ember blob", .5, M_EMB, sub=2, lump=.45, seed=9))
def through(name, x0, x1, n, W_, sz=.36):
    P = [(R_.uniform(x0 + .4, x1 - .4), 17.0, R_.uniform(-7.8, 7.8)) for _ in range(n)]; o = motes(name, P, [(R_.uniform(-.6, .6), -31, R_.uniform(-1.2, .4)) for _ in P], BLOB, .75, .05, sz); windows(o, W_)
def stopped(name, x0, x1, n, W_, t0, t1, sz=.42):
    """embers too big for the holes: fly in, hit the wire, stay there and go dark"""
    for i in range(n):
        x, z, ta = R_.uniform(x0 + .5, x1 - .5), R_.uniform(-7.4, 7.4), t0 + (t1 - t0) * (i + .5) / n; o = sphere(f"{name} {i}", .5 * sz * R_.uniform(.9, 1.35), M_EMB, sub=2, lump=.45, seed=i); windows(o, W_); y1 = .5 * sz * .8
        bake_loc(o, lambda t, x=x, z=z, ta=ta, y1=y1: (x + .04 * (ta - t) * 8 if t < ta else x, y1 + 22 * max(0.0, ta - t) if t < ta else y1 + .5 * abs(math.sin((t - ta) * 16)) * math.exp(-(t - ta) * 9), z - (.0 if t < ta else .10 * ease((t - ta) / .5))))
through("Through", XC - 5, XC + 5, 120, W2[0]); stopped("Stopped", XC - 5, XC + 5, 90, W2[1], S_[15] - .8, S_[16] - .1); through("Through left", XC - 5, XC - .2, 60, W2[2]); stopped("Stopped right", XC + .2, XC + 5, 55, W2[2], S_[26] - .8, S_[27] - .2)
through("Tiny", XC - 5, XC + 5, 10, W2[1], .10); through("Tiny r", XC + .2, XC + 5, 5, W2[2], .10); ember_wind("Embers C far", (XC - 22, XC + 22, 22, 45, -24, 24), (-4, -14, 0), 130, .32, .5, WC, wob=.8)
M_GAP, _b = emat("Gap", (.25, .80, 1.0), 3.0)
def gap(cx, cz, w_, W_):   # two short bars that show the width of one hole
    o = boxes("Gap", [(cx + s * w_ / 2 - .03 if s > 0 else cx - w_ / 2 - .03, cx + s * w_ / 2 + .03 if s > 0 else cx - w_ / 2 + .03, -.16, -.10, cz - w_ * .62, cz + w_ * .62) for s in (-1, 1)] + [(cx - w_ / 2, cx + w_ / 2, -.15, -.11, cz - .02, cz + .02)], M_GAP); no_diffuse(o); windows(o, W_)
gap(XC - 5 + PQ[0] * 6.5, -8.5 + PQ[1] * 11.5, PQ[0], [(T_QUART - .1, S_[11])]); gap(XC - 5 + PH_[0] * 13.5, -8.5 + PH_[1] * 22.5, PH_[0], [(T_HALF - .1, S_[16])])

# =====================================================================================================
# SET D (x = 800, 1 unit = 1 cm): one ember on the wind
# =====================================================================================================
HE = sphere("Hero ember", 1.0, M_CHAR, (0, 0, 0), sub=5, lump=.42, seed=11); HE.scale = (2.5, 1.35, 1.05); bake_loc(HE, lambda t: (XD + .30 * math.sin(t * 2.1), .2 * math.sin(t * 1.7), .35 * math.sin(t * 2.7) + 1.4 * (1 - ease((t - S_[1] + .1) / .5)))); bake_rot(HE, lambda t: (t * 1.7, .5 + .6 * math.sin(t * 1.3), t * .9)); windows(HE, WD)
ember_wind("Trail", (XD - 1.6, XD + 1.2, -.7, .7, -.6, .7), (-9, 1.5, 1.6), 260, .045, 1.1, WD, wob=.35); ember_wind("Embers D", (XD - 4, XD + 26, 6, 40, -16, 18), (-26, 3, 2), 150, .22, .7, WD, wob=.8); ember_wind("Embers D near", (XD - 2, XD + 14, -4, 3, -6, 6), (-20, 1, 1), 40, .07, .9, WD, wob=.4)

# =====================================================================================================
# SET N (x = 1000): six neighborhoods as a model. 487 homes in three, 1,579 in the other three (165 burned)
# =====================================================================================================
hN = lambda x, y: .22 * MN.noise(Vector((x * .35, y * .35, 3))) + .10 * MN.noise(Vector((x * .9, y * .9, 1))) + 1.3 * ease((y - 12.5) / 5) + .9 * ease((abs(x - .3) - 4.6) / 3)
M_LND = pbr("forest_ground_04", .22, 0, "Land", 1.1); grade(M_LND, .6, .75, (.80, .72, .55)); LN = grid_hf("Land", -14, 14, -9, 24, .18, hN, M_LND); LN.location.x = XN
M_T1, _b = mat("Fire-ready home", (.05, .46, .52), .4); glow_by(M_T1, lambda t: .25 + .9 * seg_on(t, T_THREE - .1, S_[4], .5) + .9 * seg_on(t, T_FOUR - .1, S_[24], .5), (.05, .75, .85), .8); M_T2, _b = mat("Ordinary home", (.60, .53, .42), .5); M_T3, _b = mat("Lost home", (.05, .035, .03), .7); glow_by(M_T3, lambda t: seg_on(t, S_[24], S_[25]) * fl_(t), (1.0, .36, .03), 1.8)
def mini(name, m_, rm):
    bm = bmesh.new(); add_box(bm, -.42, .42, -.34, .34, 0, .42, 0); A = [bm.verts.new(p) for y in (-.40, .40) for p in ((-.50, y, .40), (.50, y, .40), (0, y, .74))]; [bm.faces.new([A[i] for i in f]).__setattr__("material_index", 1) for f in ((0, 1, 2), (5, 4, 3), (0, 2, 5, 3), (2, 1, 4, 5), (1, 0, 3, 4))]; bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return src(mesh_obj(name, bm, [m_, rm]))
M_TR, _b = mat("Mini roof", (.10, .11, .12), .6); H1, H2, H3 = mini("Home ready", M_T1, M_T1), mini("Home", M_T2, M_TR), mini("Home lost", M_T3, M_T3)
def cluster(cx, cy_, n, seed):
    r = random.Random(seed); C_ = sorted(((i * .19 + r.uniform(-.025, .025), j * .23 + r.uniform(-.025, .025)) for i in range(-24, 25) for j in range(-20, 21) if i % 5 and j % 4), key=lambda q: math.hypot(q[0] * (1 + .12 * math.sin(3 * math.atan2(q[1], q[0]) + seed)), q[1])); return [(cx + x, cy_ + y) for x, y in C_[:n]]
RD_ = [(-2.35, -.2, 164), (.15, -1.0, 180), (2.60, .1, 143)]; OR_ = [(.9, 8.4, 1175, 130), (-3.0, 4.2, 122, 20), (2.9, 3.9, 282, 15)]
def homes(P, inst, sz, W_, grow=None, order=None): o = instances("Homes", [(XN + x, y, hN(x, y) - .02) for x, y in P], inst, [(0, 0, R_.choice((0, 1.5708, 3.1416)) + R_.uniform(-.1, .1)) for _ in P], [(sz * R_.uniform(.85, 1.15),) * 3 for _ in P], grow, order); windows(o, W_); return o
READY = [q for i, (x, y, n) in enumerate(RD_) for q in cluster(x, y, n, i)]; assert len(READY) == 487; homes(READY, H1, .15, WN); KEPT, GONE = [], []
for i, (x, y, n, b) in enumerate(OR_):
    P = cluster(x, y, n, 10 + i); r = random.Random(40 + i); w2 = sorted(P, key=lambda q: -(q[0] + q[1] * .8) + r.gauss(0, 1.5)); GONE += w2[:b]; KEPT += w2[b:]
assert len(GONE) == 165 and len(GONE) + len(KEPT) == 1579; homes(KEPT, H2, .14, WN); homes(GONE, H2, .14, [(S_[2], S_[4]), (S_[21], S_[22]), (S_[23], S_[24])]); G_ord = [clamp01(.5 - (x + y - 8) / 16) for x, y in GONE]; homes(GONE, H3, .15, [(S_[24], S_[25])])
gN = lambda t: ease((t - S_[24] - .2) / (T_165 + .5 - S_[24])); bm = bmesh.new(); add_cyl(bm, .30, 1.0, (0, 0, .5), 7, r2=.02); SPK = src(mesh_obj("Fire spike", bm, emat("Fire spike", (1.0, .42, .04), 3.4)[0])); o = instances("Home fires", [(XN + x, y, hN(x, y) + .04) for x, y in GONE], SPK, [(R_.uniform(-.2, .2), R_.uniform(-.2, .2), 0) for _ in GONE], [(.16, .16, .30 * R_.uniform(.6, 1.4)) for _ in GONE], gN, G_ord); no_diffuse(o); windows(o, [(S_[24], S_[25])])
M_FN = flame_mat("Hill fire", lambda t: 1.0, .7, 3.4, .8)
for i in range(70): a = i / 69; x = -8.5 + 17.5 * a; y = 14.6 + 1.0 * math.sin(a * 9) + R_.uniform(-.5, .5); s = R_.uniform(.6, 1.4); card(f"Hill fire {i}", M_FN, (XN + x, y, hN(x, y) - .05), s * .8, s, WN)
for i in range(46): a = i / 45; y = -4 + 17 * a; x = 6.4 + .5 * math.sin(a * 11) + R_.uniform(-.4, .4); s = R_.uniform(.4, 1.0); card(f"Side fire {i}", M_FN, (XN + x, y, hN(x, y) - .05), s * .8, s, WN)
ember_wind("Embers N", (XN - 6, XN + 10, -6, 16, .25, 2.2), (-6, -3.5, -.3), 520, .018, .45, WN, wob=.15)
for i, (x, y, n) in enumerate(RD_): [ring(f"Safe {i}", (XN + x, y, .35), t0 + .12 * i, 1.45, CYAN) for t0 in (T_THREE, T_NOTONE)]
for i in range(6):
    for q in [q for q in bpy.data.objects if q.name.startswith("Safe")]: q.rotation_euler = (math.pi / 2, 0, 0)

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
warm, cool, FIRE = (1.0, .80, .56), (.46, .70, 1.0), (1.0, .34, .08); nc = lambda t: 1 - calm(t)
for ox, W_, nm in ((0, WA, "A"), (XB, WB, "B")):
    for n2, loc, sz, en, rgb, tg, fn in (("key", (ox - 17, -13, 13), 7, 4200, (.62, .78, 1.0), (ox, 4, 2), None), ("rim", (ox + 16, 14, 10), 7, 9000, FIRE, (ox, 4, 3), lambda t: .85 + .15 * fl_(t)), ("side", (ox + 9, -16, 7), 5, 5200, (1.0, .46, .16), (ox, 3, 2), lambda t: .85 + .15 * fl_(t, 2))): _, d_ = area(f"{nm} {n2}", loc, sz, 0, rgb, tg); lit(d_, W_, en, fn)
    for loc, en, rgb in (((ox - 1.6, 2.4, 2.45), 60, warm), ((ox + 2.4, 2.2, 2.3), 55, warm)) + (((ox + .2, 1.6, 3.6), 30, warm),) * (ox == XB) + (((ox + 2.4, 13.8, 2.3), 55, warm),) * (ox == 0): _, d_ = plight(f"{nm} lamp", loc, 0, rgb, .10); lit(d_, W_, en * (2.6 if ox == XB else 1))
for loc, en in (((-.2, -1.2, 4.6), 900), ((-2.6, 3, 5.6), 1300), ((1.5, 3, 6.0), 900)): _, d_ = plight("A fire", loc, 0, FIRE, .4); lit(d_, FA_, en, lambda t, q=loc[1]: hf_(t) ** 2 * fl_(t, q))
for loc, en in (((XB + 1.2, -.5, 3.5), 95), ((XB - .4, .8, 3.7), 130), ((XB, -1.4, 5.4), 420)): _, d_ = plight("B fire", loc, 0, FIRE, .15); lit(d_, [(S_[11], S_[13])], en, lambda t, q=loc[0]: (.10 * ease((t - T_LAND) / .6) + atf(t)) * fl_(t, q))
for ox, W_, nm in ((XW, WW, "W"), (XH, WH, "H")):
    for n2, loc, sz, en, rgb, tg, fn in (("key", (ox - 6, -9, 5.5), 4, 620, (.66, .80, 1.0), (ox, 0, 1.6), lambda t: 1 + .4 * calm(t)), ("ember", (ox + 7, -8, 3), 4, 760, (1.0, .46, .16), (ox, 0, 1.5), lambda t: nc(t) * (.85 + .15 * fl_(t))), ("under", (ox - 1.5, -3.4, .5), 1.6, 130, (1.0, .70, .44), (ox - .2, 0, 2.7), lambda t: 1.0 if inwin(t, [(S_[8], S_[9]), (S_[22], S_[23]), (S_[25], S_[26])]) else 0.0), ("rim", (ox - 3, 9, 7), 5, 900, FIRE, (ox, 0, 2.6), nc)): _, d_ = area(f"{nm} {n2}", loc, sz, 0, rgb, tg); lit(d_, W_, en, fn)
for nm, W_, loc, en, fn in (("G", [(S_[6], S_[7])], (XW, EY - .25, 2.85), 9, lambda t: ease((t - T_LEAVES + .1) / .6) * fl_(t)), ("M", [(S_[7], S_[8])], (XW, -.6, .45), 34, lambda t: ease((t - T_ALONG + .1) / .6) * fl_(t))): _, d_ = plight(f"{nm} fire", loc, 0, FIRE, .06); lit(d_, W_, en, fn)
for ox, W_ in ((XW, [(S_[18], S_[20])]), (XH, [(S_[20], S_[21])])): o_, d_ = plight("Fence light", (ox + FX - .7, 0, 1.2), 0, FIRE, .2); bake_loc(o_, lambda t, ox=ox: (ox + FX - .7, fy(t) - .4, 1.2)); lit(d_, W_, 170, fl_)
sd_ = bpy.data.lights.new("Flashlight", "SPOT"); sd_.color = (1.0, .93, .80); sd_.spot_size = math.radians(24); sd_.spot_blend = .4; sd_.shadow_soft_size = .02; SPO = bpy.data.objects.new("Flashlight", sd_); scene.collection.objects.link(SPO); SPO.location = (XW - 1.3, -1.9, 1.2); lit(sd_, [(S_[25], S_[26])], 260); bake_rot(SPO, lambda t: tuple((Vector((XW - .3 + 1.5 * (1 - ease((t - S_[25]) / .8)), 0, 2.76)) - SPO.location).to_track_quat("-Z", "Y").to_euler()))
for nm, loc, sz, en, rgb, tg, W_ in (("C back", (XC + 3, 26, 5), 16, 26000, FIRE, (XC, 0, 0), WC), ("C front", (XC - 11, -20, 9), 7, 5200, (.66, .80, 1.0), (XC, 0, 0), WC), ("C warm", (XC + 12, -16, -7), 6, 2600, warm, (XC, 0, 0), WC), ("D key", (XD - 7, -9, 6), 3, 1500, (.62, .78, 1.0), (XD, 0, 0), WD), ("D rim", (XD + 7, 7, 3), 4, 3200, FIRE, (XD, 0, 0), WD), ("N key", (XN - 9, -9, 10), 5, 2300, (.62, .78, 1.0), (XN, 3, 0), WN), ("N rim", (XN + 5, 19, 7), 8, 5200, FIRE, (XN, 4, 0), WN), ("N side", (XN + 11, 2, 4), 5, 1500, (1.0, .46, .16), (XN, 3, 0), WN)): _, d_ = area(nm, loc, sz, 0, rgb, tg); lit(d_, W_, en)
for o_ in scene.objects:
    if o_.type == "LIGHT": o_.visible_camera = False; o_.visible_glossy = not o_.name.endswith(("side", "under", "back")); o_.visible_volume_scatter = o_.name.startswith(("Flashlight", "B fire", "Fence light")) or "lamp" in o_.name
wd = bpy.data.worlds.new("World"); scene.world = wd; wd.use_nodes = True; g = G(wd.node_tree); bgn = next(n for n in g.N if n.type == "BACKGROUND")
tc = g.N.new("ShaderNodeTexCoord"); x_ = g.N.new("ShaderNodeSeparateXYZ"); g.L(tc.outputs["Generated"], x_.inputs[0]); up = g.m("MULTIPLY", x_.outputs[2], 1.0, True)
vm = g.N.new("ShaderNodeVectorMath"); g.L(tc.outputs["Generated"], vm.inputs[0]); g.L(g.xyz(g.val(lambda t: t * .012), 0.0, 0.0), vm.inputs[1]); cl = g.smooth(g.noise(vm.outputs[0], 2.6, 6.0, .62), .36, .74)
sk = g.ramp(up, [(0.0, (.85, .20, .025)), (.07, (.42, .095, .020)), (.20, (.10, .035, .018)), (.45, (.018, .016, .020)), (1.0, (.006, .008, .012))]); sm = g.ramp(up, [(0.0, (.30, .07, .015)), (.10, (.11, .035, .016)), (.30, (.022, .016, .015)), (1.0, (.004, .005, .007))]); stm = g.mixc(cl, sk, sm)
clm = g.ramp(up, [(0.0, (.60, .30, .16)), (.12, (.30, .20, .18)), (.35, (.05, .09, .14)), (1.0, (.012, .03, .06))]); g.L(g.mixc(g.val(calm), stm, clm), bgn.inputs["Color"]); bgn.inputs["Strength"].default_value = 1.0
if "--no-volume" not in ARGS:
    def haze(name, dims, dens, wins):
        V_ = box(name, *dims, None); mv = bpy.data.materials.new(name); mv.use_nodes = True; mv.node_tree.nodes.clear(); g = G(mv.node_tree); vs_ = g.N.new("ShaderNodeVolumeScatter"); vs_.inputs["Density"].default_value = dens; vs_.inputs["Anisotropy"].default_value = .4; vs_.inputs["Color"].default_value = (1.0, .95, .90, 1); o_ = g.N.new("ShaderNodeOutputMaterial"); g.L(vs_.outputs[0], o_.inputs["Volume"]); V_.data.materials.append(mv); V_.visible_shadow = False; windows(V_, wins)
    haze("Attic smoke", (XB - 3.4, XB + 3.4, .02, 5.95, HZ + .1, 4.6), .10, [(S_[11], S_[13])]); haze("Smoke air", (-32, 32, -30, 45, -.1, 14), .008, WA); haze("Torch air", (XW - 4, XW + 4, -4, -.015, .2, 2.6), .06, [(S_[25], S_[26])])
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
    (0.0, (-16.2, -10.6, 2.0), (-.2, 3.2, 4.0), 36, "cut"), (S_[1] - .02, (-13.6, -9.2, 1.7), (.2, 2.8, 4.1), 36),
    (S_[1], (XD - 2.2, -11.0, 1.2), (XD - .2, 0, .7), 36, "cut"), (S_[2] - .02, (XD + .8, -8.0, .2), (XD - .1, 0, .4), 36),
    (S_[2], (XN - 1.8, -12.0, 8.2), (XN, .9, .4), 36, "cut"), (S_[4] - .02, (XN + .4, -8.6, 5.0), (XN + .1, .8, .4), 36),
    (S_[4], (-27.5, -10.5, 6.6), (0, 9.2, 4.0), 36, "cut"), (S_[5] - .02, (-26.0, -9.4, 5.8), (0, 9.2, 4.2), 36),
    (S_[5], (-19.0, -9.0, 3.0), (3.0, 9.0, 5.4), 34, "cut"), (S_[6] - .02, (-14.5, -7.2, 2.2), (3.0, 6.6, 5.0), 34),
    (S_[6], (XW - 1.4, -1.60, 3.15), (XW + .05, -.63, 2.62), 36, "cut"), (S_[7] - .02, (XW - .62, -1.08, 2.88), (XW + .05, -.65, 2.60), 36),
    (S_[7], (XW - 2.3, -2.7, 1.25), (XW + .1, -.15, .55), 36, "cut"), (S_[8] - .02, (XW - 1.3, -1.9, .62), (XW + .0, -.15, .38), 36),
    (S_[8], (XW - .80, -.78, 2.17), (XW - .3, 0, 2.74), 34, "cut"), (S_[9] - .02, (XW - .40, -.47, 2.43), (XW - .3, 0, 2.765), 30),
    (S_[9], (XB + .6, -13.6, 3.9), (XB + .1, 1.0, 3.9), 36, "cut"), (S_[10] - .02, (XB + .4, -12.4, 3.8), (XB + .1, 1.0, 3.9), 36),
    (S_[10], (XC - 7.0, -21.0, -2.0), (XC - .2, 0, .6), 36, "cut"), (S_[11] - .02, (XC - 3.0, -13.0, -1.0), (XC - .6, 0, .2), 36),
    (S_[11], (XB + 2.0, -7.6, 4.0), (XB + 1.5, .6, 3.45), 36, "cut"), (S_[12] - .02, (XB + .9, -4.9, 3.85), (XB + .7, .5, 3.45), 36),
    (S_[12], (XB + .4, -12.4, 3.6), (XB, 1.0, 4.0), 36, "cut"), (S_[13] - .02, (XB - .4, -14.2, 3.6), (XB, 1.0, 4.2), 36),
    (S_[13], (-22.0, -.5, 4.2), (0, 9.6, 3.8), 36, "cut"), (S_[15] - .02, (-19.0, 4.6, 3.0), (0, 13.8, 3.8), 36),
    (S_[15], (XC + 6.0, -18.0, 2.0), (XC + .2, 0, .6), 36, "cut"), (S_[16] - .02, (XC + 1.8, -10.6, 1.0), (XC + .0, 0, .3), 36),
    (S_[16], (XH - 1.3, -1.55, 3.12), (XH + .05, -.63, 2.62), 36, "cut"), (S_[17] - .02, (XH - .75, -1.18, 2.92), (XH + .05, -.65, 2.60), 36),
    (S_[17], (XH - 3.6, -4.6, 2.5), (XH + .1, -.55, .75), 36, "cut"), (S_[18] - .02, (XH - 1.9, -3.6, 1.35), (XH + .1, -.6, .45), 36),
    (S_[18], (XW - 8.4, -9.4, 2.6), (XW + FX + .2, -3.2, 1.35), 36, "cut"), (S_[20] - .02, (XW - 7.0, -4.2, 1.9), (XW + FX + .5, -1.0, 1.5), 36),
    (S_[20], (XH - 7.4, -5.2, 1.9), (XH + FX + .2, -1.9, 1.35), 36, "cut"), (S_[21] - .02, (XH - 6.6, -3.4, 1.6), (XH + FX + .2, -1.5, 1.25), 36),
    (S_[21], (XN + 1.6, -11.0, 6.4), (XN, 1.6, .7), 36, "cut"), (S_[22] - .02, (XN + 1.0, -10.2, 5.8), (XN, 1.6, .7), 36),
    (S_[22], (XH - 1.0, -1.6, 1.35), (XH - .1, -.25, 2.45), 36, "cut"), (T_YARDS - .35, (XH - 1.5, -2.2, 1.5), (XH - .1, -.2, 2.35), 36), (T_YARDS + .55, (XH - 7.6, -11.6, 3.6), (XH - .2, -.4, 1.9), 36), (S_[23] - .02, (XH - 8.4, -13.0, 3.9), (XH - .2, -.4, 1.9), 36),
    (S_[23], (XN - 1.0, -7.4, 4.4), (XN + .1, .6, .3), 36, "cut"), (S_[24] - .02, (XN + .5, -8.4, 5.0), (XN + .1, .8, .3), 36),
    (S_[24], (XN - .4, -1.8, 6.2), (XN + 1.0, 7.4, .3), 36, "cut"), (S_[25] - .02, (XN + .8, .2, 6.9), (XN + 1.2, 7.8, .2), 36),
    (S_[25], (XW + .20, -.78, 2.17), (XW - .3, 0, 2.74), 34, "cut"), (S_[26] - .02, (XW - .20, -.47, 2.43), (XW - .3, 0, 2.765), 30),
    (S_[26], (XC + 1.5, -21.5, 1.0), (XC, 0, .6), 36, "cut"), (S_[27] - .02, (XC - .4, -16.8, .4), (XC, 0, .4), 36),
    (S_[27], (-17.5, 1.6, 2.6), (0, 12.6, 4.0), 36, "cut"), (DUR, (-16.2, -10.6, 2.0), (-.2, 3.2, 4.0), 36),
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
bake_scalar(cam_d, "dof.focus_distance", [(g_ - l).length for l, g_ in zip(cam_loc, cam_tgt)]); bake_scalar(cam_d, "dof.aperture_fstop", [2.0 if (g_ - l).length < 3 else (4.0 if (g_ - l).length < 8 else 11.0) for l, g_ in zip(cam_loc, cam_tgt)])
for o in FACE:      # flame cards turn (yaw only) towards the camera
    q_ = o.location.copy(); vals = [math.atan2(l.y - q_.y, l.x - q_.x) + math.pi / 2 for l in cam_loc]; bake(o, "rotation_euler", 2, vals)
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
AP_ = {"vent": (XW, 0, 2.77)}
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
