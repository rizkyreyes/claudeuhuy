# A log house gets shorter (3d-147). 1 unit = 1 m. Sets: A house in the forest (0), W wall with window and door (200), L one log and a stack (400), P room with post, beam, stairs and pipe (600).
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
random.seed(147)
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
assert len(S_) == 26, len(S_)
K = lambda word, i, k=0: [t for n, t in WS if n == word and t >= S_[i] - 1e-3][k]
T_SIX, T_SHORT, T_SINK, T_ROOF, T_HIDE, T_CRACK1, T_FULL, T_THIN, T_SAME, T_LITTLE = K("six", 0), K("shorter", 0), K("sink", 1), K("roof", 1), K("hide", 2), K("crack", 3), K("full", 5), K("thinner", 6), K("same", 6), K("little", 7)
T_STACK, T_ADDS, T_QUART, T_FOOT, T_LOSE, T_UP, T_BARELY, T_DOWN, T_DONT, T_STUCK = K("stack", 8), K("adds", 8), K("three", 9), K("foot", 9), K("lose", 10), K("upright", 11), K("barely", 12), K("down", 13), K("dont", 13), K("stuck", 13)
T_SCREW, T_JACK, T_TURN, T_COMES, T_STAIRS, T_PIPES, T_WHAT, T_PULL, T_EMPTY, T_THREE = K("screw", 14), K("jack", 15), K("turns", 16), K("comes", 16), K("stairs", 17), K("pipes", 17), K("hidden", 18), K("pull", 19), K("empty", 19), K("three", 20)
T_NAILED, T_SLOT, T_SLIDE, T_LANDS, T_GLASS, T_DOOR = K("nailed", 21), K("slot", 22), K("slide", 22), K("lands", 23), K("glass", 24), K("door", 24)
XW, XL, XP = 200.0, 400.0, 600.0
WA = [(0, S_[2]), (S_[25], DUR)]; WW = [(S_[2], S_[5]), (S_[18], S_[25])]; WL = [(S_[5], S_[11])]; WP = [(S_[11], S_[18])]; NG = [(S_[3], S_[5]), (S_[23], S_[25])]
CUTS_ = sorted({a for W_ in (WA, WW, WL, WP) for a, b in W_ if a > 0} | {S_[1], S_[3], S_[4], S_[6], T_SAME - .45, S_[7], S_[8], S_[9], S_[10], S_[12], S_[13], T_STUCK - .75, S_[14], S_[16], T_COMES - .1, S_[17], T_PIPES - .15, S_[19], S_[21], S_[22], S_[23], S_[24], T_DOOR - .15}); next_cut = lambda t: min([c for c in CUTS_ if c > t + .02] + [DUR])
seg_on = lambda t, a, b, k=.25: ease((t - a) / k) * (1 - ease((t - b + .12) / .12)) if a <= t < b else 0.0
lerp = lambda a, b, p: a + (b - a) * p
ROWS, PIT, LR = 10, .24, .133; HT = ROWS * PIT; DROP = .0625   # 3/4 in per foot: 8 ft of wall loses 6 in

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
def logmat(name, v=1.25, tint=(1.0, .74, .46), wet=None):
    """round log along its own x axis: wood on the sides, rings and small cracks on the ends, every log its own shade"""
    m_ = lumber(name, v, tint, True, 1.3); b = bsdf_of(m_); g = G(m_.node_tree)
    def shade(g, b, col):
        rnd = g.N.new("ShaderNodeObjectInfo").outputs["Random"]; sc = g.N.new("ShaderNodeVectorMath"); sc.operation = "SCALE"; g.L(col, sc.inputs[0]); k_ = g.add(.80, g.mul(rnd, .36))
        if wet:
            w_ = g.val(wet); k_ = g.mul(k_, g.sub(1.0, g.mul(w_, .42)))
            for q in list(b.inputs["Roughness"].links): g.nt.links.remove(q)
            g.L(g.sub(.72, g.mul(w_, .50)), b.inputs["Roughness"])
        g.L(k_, sc.inputs["Scale"]); g.L(sc.outputs[0], b.inputs["Base Color"])
    shade(g, b, b.inputs["Base Color"].links[0].from_socket); e_, eb = mat(name + " end", (.6, .4, .2), .7); g = G(e_.node_tree)
    tc = g.N.new("ShaderNodeTexCoord").outputs["Object"]; sp = g.N.new("ShaderNodeSeparateXYZ"); g.L(tc, sp.inputs[0]); y_, z_ = sp.outputs[1], sp.outputs[2]; r_ = g.m("SQRT", g.add(g.mul(y_, y_), g.mul(z_, z_)))
    wob = g.noise(tc, 9.0, 3.0); ringv = g.add(.5, g.mul(.5, g.m("SINE", g.mul(g.add(r_, g.mul(g.sub(wob, .5), .016)), 620.0)))); base = g.mixc(g.smooth(r_, .02, .13), (.46, .22, .08), (.72, .47, .23)); endc = g.mixc(g.mul(ringv, .55), base, (.27, .12, .04))
    ck = g.mul(g.smooth(g.m("ABSOLUTE", g.m("SINE", g.add(g.mul(g.m("ARCTAN2", y_, z_), 2.0), g.mul(wob, 2.4)))), .0, .030, 1.0, 0.0), g.smooth(r_, .025, .06)); shade(g, eb, g.mixc(g.mul(ck, .9), endc, (.05, .022, .010))); ENDS[m_.name] = e_; return m_
ENDS = {}
M_DUST, _b = mat("Dust", (.42, .36, .28), .9); M_RAW = lumber("Raw wood", 1.3); M_LUM = lumber("Boards", 1.05, (1.0, .72, .46)); M_LUX = lumber("Boards x", 1.05, (1.0, .72, .46), True); M_TRIM = lumber("Trim", .75, (.62, .74, .62)); M_TRX = lumber("Trim x", .75, (.62, .74, .62), True)
M_LOG = logmat("Logs"); M_LGW = logmat("Drying log", 1.3, (1.0, .74, .46), lambda t: 1.0 if t < S_[6] else (1 - ease((t - S_[6] - .2) / (T_THIN + .3 - S_[6]))) if t < S_[7] else 0.0); M_KEY = lumber("Key board", 1.6, (1.0, .84, .56))
M_STL, _b = mat("Steel", (.60, .63, .68), .26, .9); M_DKM, _b = mat("Dark metal", (.05, .055, .06), .35, .7); M_ZIN, _b = mat("Zinc", (.74, .76, .78), .32, .85); M_WRN, _b = mat("Wrench", (.70, .08, .03), .3, .2); coat(M_WRN); M_CU, _b = mat("Copper", (.80, .36, .18), .22, .95); M_PVC, _b = mat("Pipe", (.80, .80, .77), .3); coat(M_PVC)
M_SLAB = pbr("brushed_concrete", 0.6, 0.1, "Stone base", 0.8); M_GND = pbr("leafy_grass", 0.45, 0.0, "Forest floor", 0.7); grade(M_GND, .8, .8, (.92, .90, .62)); M_ROOF = pbr("grey_roof_01", .55, .05, "Roof", .9); M_FLR = pbr("wood_floor", .6, 0, "Wood floor", .9); fix_rough(M_FLR, .12, .32); M_MIR, _b = mat("Polished black", (.010, .014, .020), .10); coat(M_MIR, 1.0, .03)
M_WIN, _b = emat("Window light", (1.0, .52, .17), 1.5); M_GLS, _b = mat("Glass", (.20, .28, .33), .03, .0, alpha=.13); M_CKL, _b = emat("Crack", (.85, .95, 1.0), 2.4); M_SHD, _b = mat("Shard", (.55, .72, .80), .05, .0, alpha=.7); M_LEAF, _b = mat("Needles", (.030, .062, .034), .85); M_BARK, _b = mat("Trunk", (.09, .055, .035), .9); M_WAT, _b = mat("Water", (.45, .72, .85), .02, .0, (.25, .65, 1.0), alpha=.75); _b.inputs["Emission Strength"].default_value = .35
M_CY, _b = emat("Cyan line", (.25, .80, 1.0), 3.2); M_GO, _b = emat("Gold line", (1.0, .62, .14), 3.0); M_RD, _b = emat("Red line", (1.0, .10, .04), 5.0); M_LMP, _b = emat("Lamp", (1.0, .72, .36), 6.0); M_RUL, _b = mat("Ruler", (.92, .70, .16), .45); M_BLK, _b = mat("Ink", (.02, .02, .02), .5)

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
# logs
# =====================================================================================================
def log(name, ln, r_, m_, loc, along="X", seed=0, taper=.02, step=.10):
    """a peeled log: slightly uneven, flat ends; origin in its middle, x along the log"""
    n, sg = max(2, int(ln / step)), 30; bm = bmesh.new(); vs = []
    for i in range(n + 1):
        x = -ln / 2 + ln * i / n; k = 1 + taper * (x / ln); vs.append([bm.verts.new((x, *(r_ * k * (1 + .030 * MN.noise(Vector((x * 1.3 + seed * 7.1, math.cos(a) * 1.2, math.sin(a) * 1.2)))) * f(a) for f in (math.cos, math.sin)))) for a in (2 * math.pi * j / sg for j in range(sg))])
    for i in range(n):
        for j in range(sg): bm.faces.new((vs[i][j], vs[i][(j + 1) % sg], vs[i + 1][(j + 1) % sg], vs[i + 1][j]))
    bm.faces.new(vs[0]); bm.faces.new(vs[-1][::-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces: f.smooth = len(f.verts) == 4
    o = mesh_obj(name, bm, m_); o.location = loc
    if along == "Y": o.rotation_euler = (0, 0, math.pi / 2)
    if along == "Z": o.rotation_euler = (0, -math.pi / 2, 0)
    return keep_flat(o, m_)
def cutbox(x0, x1, y0, y1, z0, z1): return box("cutter", x0, x1, y0, y1, z0, z1, None)
def keep_flat(o, m_):
    """flat sawn ends get the ring material"""
    if len(o.data.materials) < 2: o.data.materials.append(ENDS[m_.name])
    for p in o.data.polygons: q = abs(p.normal.x) > .9; p.use_smooth = not q; p.material_index = 1 if q else 0
    return o
def logwall(tag, x0, x1, y, grp, cuts=(), rows=ROWS, z0=0.0, m_=None, along="X", over=.36, wins=None):
    out = []; R0 = random.Random(tag)
    for i in range(rows):
        z = z0 + PIT * (i + .5); e0, e1 = over + R0.uniform(-.05, .05), over + R0.uniform(-.05, .05); a, b = x0 - e0, x1 + e1; loc = ((a + b) / 2, y, z) if along == "X" else (y, (a + b) / 2, z); o = log(f"{tag} log", b - a, LR, m_ or M_LOG, loc, along, seed=hash((tag, i)) % 97 if False else len(tag) * 13 + i)
        cs = [cutbox(*c) for c in cuts if c[4] < z + LR and c[5] > z - LR]
        if cs: carve(o, cs); keep_flat(o, m_ or M_LOG)
        adopt(grp, o); out.append(o)
        if wins: windows(o, wins)
    return out
R_ = random.Random(5)
def dim(name, a, b, tick, r_, m_, wins, axis):
    bm = bmesh.new(); add_seg(bm, a, b, r_, 8); t_ = Vector(axis) * tick
    for q in (a, b): add_seg(bm, Vector(q) - t_, Vector(q) + t_, r_, 8)
    o = no_diffuse(mesh_obj(name, bm, m_)); windows(o, wins); return o
def lampshade(x, y, z, top): cyl("Shade", .19, .15, (x, y, z + .075), M_DKM, 40, .05); cyl("Bulb", .15, .02, (x, y, z + .004), M_LMP, 40); boxes("Cord", [(x - .005, x + .005, y - .005, y + .005, z + .14, top)], M_DKM)
def frame(name, x0, x1, z0, z1, d, m1, m2, bars=True, y=0.0):
    """window: boards, sash, glass, cross bars"""
    t = .045; o1 = boxes(name + " sides", [(x0, x0 + t, y - d, y + d, z0, z1), (x1 - t, x1, y - d, y + d, z0, z1)] + ([(x0 + t, x0 + t + .05, y - .035, y + .02, z0 + t, z1 - t), (x1 - t - .05, x1 - t, y - .035, y + .02, z0 + t, z1 - t)] if bars else []), m1, .004); cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
    o2 = boxes(name + " rails", [(x0 + t, x1 - t, y - d, y + d, z0, z0 + t), (x0 + t, x1 - t, y - d, y + d, z1 - t, z1)] + ([(x0 + .095, x1 - .095, y - .035, y + .02, z0 + t, z0 + t + .05), (x0 + .095, x1 - .095, y - .035, y + .02, z1 - t - .05, z1 - t), (x0 + .095, x1 - .095, y - .025, y + .01, cz - .013, cz + .013), (cx - .013, cx + .013, y - .024, y + .009, z0 + .095, z1 - .095)] if bars else []), m2, .004)
    o3 = boxes(name + " glass", [(x0 + .09, x1 - .09, y - .008, y - .004, z0 + .09, z1 - .09)], M_GLS) if bars else None; return [o1, o2] + ([o3] if o3 else [])

# ---------- trees ----------
def conifer(seed):
    R1 = random.Random(seed); bm = bmesh.new(); add_seg(bm, (0, 0, -.3), (0, 0, 8.6), .13, 8); nt = len(bm.faces)
    for i in range(15):
        z = 1.0 + i * .52; r_ = 1.75 * (1 - i / 15.6) + .10; n = 13; c = bm.verts.new((0, 0, z + .95)); rim = []
        for j in range(n * 2): a = math.pi * j / n + R1.uniform(-.08, .08) + i; q = r_ * (1.0 if j % 2 else .62) * R1.uniform(.82, 1.12); rim.append(bm.verts.new((q * math.cos(a), q * math.sin(a), z - (.30 if j % 2 else .02) * R1.uniform(.6, 1.3))))
        for j in range(n * 2): bm.faces.new((c, rim[j], rim[(j + 1) % (n * 2)]))
    bm.faces.ensure_lookup_table()
    for k, f in enumerate(bm.faces): f.material_index = 0 if k < nt else 1
    return src(mesh_obj("Conifer", bm, [M_BARK, M_LEAF]))
CON = [conifer(k) for k in range(3)]
def forest(tag, ox, pts, wins):
    for k in range(3): Q = pts[k::3]; o = instances(f"{tag} trees", [(ox + x, y, -.35) for x, y in Q], CON[k], [(0, 0, R_.uniform(0, 6)) for _ in Q], [(lambda s: (s, s, s * R_.uniform(.9, 1.25)))(R_.uniform(.75, 1.5)) for _ in Q]); windows(o, wins)

# =====================================================================================================
# SET A (x = 0): the house in the forest
# =====================================================================================================
sA = lambda t: ease((t - T_SIX + .25) / (S_[1] - T_SIX + .05)) if t < S_[1] else (ease((t - T_SINK + .15) / (S_[2] - T_SINK - .1)) if t < S_[2] else 1.0)
GA = empty("Walls A"); bake_scale(GA, lambda t: (1, 1, 1 - DROP * sA(t))); GR_ = empty("Roof A"); bake_loc(GR_, lambda t: (0, 0, -HT * DROP * sA(t)))
OA = [(-2.95, -1.55, -.5, .5, .90, 2.05), (-.5, .5, -.5, .5, .10, 2.10), (1.55, 2.95, -.5, .5, .90, 2.05)]; logwall("Front", -4, 4, 0, GA, OA); logwall("Back", -4, 4, 6, GA); logwall("Left", 0, 6, -4, GA, z0=PIT / 2, along="Y", rows=9); logwall("Right", 0, 6, 4, GA, z0=PIT / 2, along="Y", rows=9)
box("Base A", -4.25, 4.25, -.25, 6.25, -.5, 0, M_SLAB, bevel=.03); RZ, EV, OV = 2.45, HT + .16, .85; rz = lambda y: EV + (RZ) * (1 - abs(y - 3) / 3)
rf = [prism_yz("Roof slab", [(-OV, rz(-OV)), (3, rz(3)), (6 + OV, rz(6 + OV)), (6 + OV, rz(6 + OV) + .16), (3, rz(3) + .19), (-OV, rz(-OV) + .16)], -4.9, 4.9, M_ROOF)] + [prism_yz("Gable A", [(-.1, EV - .06), (6.1, EV - .06), (3, rz(3) - .02)], x, x + .12, M_LUM) for x in (-4.06, 3.94)] + [boxes("Fascia", [(-4.92, 4.92, -OV - .045, -OV + .01, rz(-OV) - .03, rz(-OV) + .17)], M_TRX, .006)]; adopt(GR_, *rf)
for i in range(3): q = log("Purlin", 10.1, .10, M_LOG, (0, (0.0, 3.0, 6.0)[i], (HT + .12, rz(3) - .14, HT + .12)[i]), seed=40 + i); adopt(GR_, q)
for x0, x1, _, _, z0, z1 in OA:
    if z0 > .5: fr = frame("Window A", x0 + .03, x1 - .03, z0, z1 - .08, .13, M_TRIM, M_TRX); fr += [boxes("Outer trim A", [(x0 - .10, x0 + .04, -.19, -.125, z0 - .08, z1), (x1 - .04, x1 + .10, -.19, -.125, z0 - .08, z1)], M_TRIM, .005), boxes("Head trim A", [(x0 - .14, x1 + .14, -.20, -.12, z1 - .12, z1 + .09), (x0 - .14, x1 + .14, -.22, -.12, z0 - .10, z0 + .02)], M_TRX, .005)]; boxes("Window glow", [(x0 + .1, x1 - .1, .10, .12, z0 + .08, z1 - .14)], M_WIN)
boxes("Door A", [(-.44, .44, -.02, .05, .06, 2.0)] + [(-.40 + .165 * i, -.25 + .165 * i, -.035, -.015, .10, 1.96) for i in range(5)], M_TRIM, .004); boxes("Door frame A", [(-.60, -.42, -.18, .14, .04, 2.06), (.42, .60, -.18, .14, .04, 2.06)], M_RAW, .005); boxes("Door head A", [(-.62, .62, -.19, .14, 2.0, 2.2)], M_LUX, .005); boxes("Steps A", [(-.9, .9, -.75 - .32 * i, -.2, -.5, -.02 - .15 * i) for i in range(3)], M_SLAB, .01); boxes("Porch lamp", [(.80, .90, -.26, -.16, 1.72, 1.92)], M_LMP); boxes("Lamp cap", [(.78, .92, -.28, -.13, 1.92, 1.95), (.83, .87, -.16, -.10, 1.80, 1.84)], M_DKM)
gh = lambda x, y: -.42 + .10 * MN.noise(Vector((x * .22, y * .22, 2))) + 3.2 * ease((math.hypot(x, y - 3) - 15) / 34); grid_hf("Ground A", -60, 60, -34, 80, 1.2, gh, M_GND)
P = []
while len(P) < 300:
    x, y = R_.uniform(-42, 42), R_.uniform(-6, 58)
    if (abs(x) > 8.2 or y > 11.5) and not (abs(x) < 12 and y < 2): P.append((x, y))
forest("A", 0, P, WA); ROCK = src(sphere("Rock", .12, M_DUST, sub=2, lump=.4, seed=2)); P = [(R_.uniform(-14, 14), R_.uniform(-13, -.9)) for _ in range(150)]; instances("Rocks A", [(x, y, gh(x, y)) for x, y in P], ROCK, [(0, 0, R_.uniform(0, 6)) for _ in P], [(R_.uniform(.25, .8),) * 3 for _ in P])
bm = bmesh.new(); R9 = random.Random(9)
for _ in range(34): a, q, h_, b_ = R9.uniform(0, 6.28), R9.uniform(0, .10), R9.uniform(.10, .30), R9.uniform(.02, .14); x, y = q * math.cos(a), q * math.sin(a); bm.faces.new([bm.verts.new(p) for p in ((x - .007 * math.sin(a), y + .007 * math.cos(a), 0), (x + .007 * math.sin(a), y - .007 * math.cos(a), 0), (x + b_ * .5 * math.cos(a) + .004, y + b_ * .5 * math.sin(a), h_ * .65), (x + b_ * math.cos(a), y + b_ * math.sin(a), h_))])
FN = src(mesh_obj("Grass tuft", bm, mat("Grass blade", (.10, .15, .045), .7)[0])); P = [(R_.uniform(-16, 16), R_.uniform(-13, -.8)) for _ in range(2600)]; P = [p for p in P if abs(p[0]) > 1.0]; instances("Tufts A", [(x, y, gh(x, y) + .02) for x, y in P], FN, [(0, 0, R_.uniform(0, 6)) for _ in P], [(R_.uniform(.4, 1.3), R_.uniform(.4, 1.3), R_.uniform(.4, 1.1)) for _ in P])
YE = -OV - .10; ZE_ = rz(-OV) + .07; o = no_diffuse(boxes("Old height", [(-5.3, 5.3, YE - .012, YE + .012, ZE_ - .014, ZE_ + .014)], M_CY)); windows(o, [(T_SIX - .3, S_[2])]); o = no_diffuse(boxes("New height", [(-5.3, 5.3, YE - .012, YE + .012, ZE_ - .014, ZE_ + .014)], M_GO)); windows(o, [(T_SIX - .3, S_[2])]); bake_loc(o, lambda t: (0, 0, -HT * DROP * sA(t)))

# =====================================================================================================
# SET W (x = 200): wall with a window and a door
# =====================================================================================================
def sW(t):
    if t < S_[3]: return .0
    if t < S_[5]: return ease((t - S_[3] - .35) / (T_CRACK1 + .5 - S_[3] - .35))
    if t < S_[21]: return 0.0
    if t < S_[22]: return 0.0
    if t < S_[23]: return ease((t - T_SLOT - .1) / (S_[23] - T_SLOT - .35))
    if t < S_[24]: return ease((t - S_[23] - .8) / (T_LANDS + .35 - S_[23] - .8)) * .85
    return .85 + .15 * ease((t - S_[24]) / .5)
WX = (XW - 1.90, XW - .60); WZ = (.84, 2.077); DX = (XW + 1.05, XW + 2.0); GW = empty("Walls W"); bake_scale(GW, lambda t: (1, 1, 1 - DROP * sW(t))); GV = .032
OW = [(WX[0], WX[1], -.5, .5, *WZ), (DX[0], DX[1], -.5, .5, -.1, 2.12), (WX[0] - .085, WX[0] + .01, -GV, GV, WZ[0], WZ[1]), (WX[1] - .01, WX[1] + .085, -GV, GV, WZ[0], WZ[1])]
logwall("Wall W", XW - 3.4, XW + 3.4, 0, GW, OW); logwall("Side W", 0, 4, XW - 3.4, GW, z0=PIT / 2, along="Y", rows=9); logwall("Side W2", 0, 4, XW + 3.4, GW, z0=PIT / 2, along="Y", rows=9)
TW_ = empty("Top W"); bake_loc(TW_, lambda t: (0, 0, -HT * DROP * sW(t))); q = [log("Plate W", 7.6, .14, M_LOG, (XW, 0, HT + .13), seed=61), boxes("Eave W", [(XW - 4.2, XW + 4.2, -.85, 4.2, HT + .30, HT + .36)], M_LUM), boxes("Rafters W", [(XW - 3.7 + .62 * i, XW - 3.62 + .62 * i, -.80, 4.1, HT + .20, HT + .31) for i in range(13)], M_LUM, .004)]; adopt(TW_, *q)
zs = lambda t: -WZ[0] * DROP * sW(t); GF = empty("Window W"); fr = frame("Window W", WX[0] + .004, WX[1] - .004, WZ[0], 2.0, .135, M_TRIM, M_TRX); adopt(GF, *fr)
off = lambda t: ease((t - S_[21] - .30) / .9) if S_[21] <= t < S_[22] else 0.0; bake_loc(GF, lambda t: (.25 * off(t), -1.15 * off(t), zs(t) + .10 * off(t))); [windows(q, [(S_[2], S_[3]), (S_[18], S_[22])]) for q in fr]
M_KG = M_KEY; glow_by(M_KG, lambda t: seg_on(t, S_[21] + .9, S_[23], .5) * .22, (1.0, .56, .12), 1.0); KY = boxes("Key boards", [(WX[0] - .075, WX[0] + .018, -.024, .024, WZ[0] + .004, 1.985), (WX[1] - .018, WX[1] + .075, -.024, .024, WZ[0] + .004, 1.985)], M_KG, .003); bake_loc(KY, lambda t: (0, 0, zs(t))); windows(KY, [(S_[18], S_[23])])
# no gap: the frame reaches the log above and gets squeezed
NF = empty("Tight window"); fr = frame("Tight window", WX[0] + .004, WX[1] - .004, 0, WZ[1] - WZ[0], .135, M_TRIM, M_TRX); adopt(NF, *fr); [windows(q, NG) for q in fr]; bake_loc(NF, lambda t: (.010 * math.sin(t * 60) * (1 if abs(sW(t) - .5) < .48 else 0), 0, WZ[0] + zs(t))); bake_scale(NF, lambda t: (1, 1, 1 - DROP * sW(t)))
for o in fr: vis(o, NG) if False else None
trS = [boxes("Side trim W", [(WX[0] - .13, WX[0] + .03, -.20, -.135, WZ[0] - .10, 1.99), (WX[1] - .03, WX[1] + .13, -.20, -.135, WZ[0] - .10, 1.99)], M_TRIM, .005), boxes("Sill W", [(WX[0] - .17, WX[1] + .17, -.24, -.12, WZ[0] - .12, WZ[0] + .01)], M_TRX, .006)]
for q in trS: windows(q, [(S_[2], S_[5]), (S_[18], S_[21]), (S_[23], S_[25])]); bake_loc(q, lambda t: (0, 0, zs(t)))
M_HT = lumber("Head trim", .75, (.62, .74, .62), True); glow_by(M_HT, lambda t: seg_on(t, T_HIDE - .35, S_[3], .4) * .22 + seg_on(t, T_WHAT - .3, T_PULL + .3, .4) * .20, (1.0, .56, .12), 1.0); HD = boxes("Head trim W", [(WX[0] - .17, WX[1] + .17, -.215, -.13, 1.945, 2.215)], M_HT, .008); pu = lambda t: ease((t - T_PULL + .05) / .75) if t >= S_[19] else 0.0; bake_loc(HD, lambda t: (0, -.9 * pu(t), -.0 + .1 * pu(t) - 2.4 * clamp01((t - T_PULL - .55) / .6) ** 2 * (1 if t >= S_[19] else 0))); bake_rot(HD, lambda t: (0, 0, 0)); windows(HD, [(S_[2], S_[3]), (S_[18], S_[20])])
o = no_diffuse(boxes("Gap light", [(WX[0], WX[1], -.139, -.133, z - .0025, z + .0025) for z in (2.003, 2.075)], emat("Gap glow", (1.0, .62, .14), 1.0)[0])); glow_by(o.data.materials[0], lambda t: seg_on(t, T_PULL + .35, S_[21], .4) * (.8 + .2 * math.sin(t * 6)), (1.0, .56, .12), 1.6); windows(o, [(T_PULL + .35, S_[21])]); dim("Three inches", (WX[0] + .30, -.17, 2.0), (WX[0] + .30, -.17, 2.077), .035, .0045, M_CY, [(T_THREE - .25, S_[21])], (1, 0, 0))
o = no_diffuse(boxes("Press line", [(WX[0] + .02, WX[1] - .02, -.145, -.137, 2.050, 2.082)], emat("Press glow", (1.0, .10, .04), 1.0)[0])); glow_by(o.data.materials[0], lambda t: sW(t) ** 2 * (.8 + .2 * math.sin(t * 12)), (1.0, .08, .03), 2.2); windows(o, NG); bake_loc(o, lambda t: (0, 0, -2.077 * DROP * sW(t)))
def cracks(t0, end, seed):
    R1 = random.Random(seed); y = -.012
    for k, (cx, cz) in enumerate(((WX[0] + .42, 1.93), (WX[1] - .30, 1.93))):
        for a in range(9):
            an = math.pi + math.pi * (a + .5) / 9 + R1.uniform(-.12, .12); x, z = cx, cz; pts = [(x, y, z)]
            for s in range(9):
                an += R1.uniform(-.32, .32); x += .115 * math.cos(an); z += .115 * math.sin(an)
                if not (WX[0] + .10 < x < WX[1] - .10 and .95 < z < 1.95): break
                pts.append((x, y, z))
            if len(pts) > 1: o = no_diffuse(curve_obj("Crack line", pts, .0022, M_CKL)); grow_curve(o, t0 + .05 * k + .012 * a, .30); windows(o, [(t0, end)])
    SH = src(sphere("Glass bit", 1.0, M_SHD, sub=1, lump=.6)); burst("Glass bits", (XW - 1.25, -.05, 1.6), t0 + .08, 60, .011, 1.0, box_=(.5, .01, .3), inst=SH)
cracks(T_CRACK1 - .05, S_[5], 1); cracks(T_GLASS + .10, S_[25], 2)
DP = empty("Door pivot"); bake_loc(DP, lambda t: (DX[0] + .05, -.06, .02)); dl = boxes("Door leaf", [(.0, .85, -.025, .025, .0, 2.04)] + [(.02 + .163 * i, .18 + .163 * i, -.045, -.022, .03, 2.01) for i in range(5)], M_TRIM, .004); hn = boxes("Handle", [(.74, .77, -.10, -.045, 1.0, 1.16), (.73, .78, -.05, -.043, .95, 1.21)], M_STL, .003); adopt(DP, dl, hn); bake_rot(DP, lambda t: (0, 0, -.13 * abs(math.sin((t - T_DOOR) * 7.5)) * math.exp(-(t - T_DOOR) * .6) if T_DOOR < t < S_[25] else 0)); boxes("Door jambs", [(DX[0] + .002, DX[0] + .045, -.14, .14, 0, 2.09), (DX[1] - .045, DX[1] - .002, -.14, .14, 0, 2.09)], M_RAW, .004)
o = no_diffuse(boxes("Door press", [(DX[0] + .03, DX[1] - .03, -.215, -.207, 1.965, 1.985)], emat("Door glow", (1.0, .10, .04), 1.0)[0])); glow_by(o.data.materials[0], lambda t: seg_on(t, T_DOOR - .1, S_[25], .3), (1.0, .08, .03), 2.4); windows(o, [(T_DOOR - .15, S_[25])]); boxes("Door trim", [(DX[0] - .12, DX[0] + .02, -.19, -.13, 0, 1.98), (DX[1] - .02, DX[1] + .12, -.19, -.13, 0, 1.98)], M_RAW, .005)
box("Base W", XW - 3.7, XW + 3.7, -.3, 4.4, -.5, 0, M_SLAB); boxes("Step W", [(DX[0] - .3, DX[1] + .3, -.95, -.28, -.5, -.06)], M_SLAB, .01); box("Room back W", XW - 3.3, XW + 3.3, 3.8, 3.9, 0, 2.6, M_LUM); box("Room floor W", XW - 3.3, XW + 3.3, .15, 3.9, -.02, .012, M_FLR); boxes("Table W", [(XW - 1.9, XW - .5, 2.0, 2.7, .72, .77)] + [(x, x + .06, y, y + .06, 0, .72) for x in (XW - 1.85, XW - .61) for y in (2.05, 2.6)], M_RAW, .006); lampshade(XW - .2, 2.6, 1.75, 2.7); grid_hf("Ground W", XW - 40, XW + 40, -20, 50, 1.0, lambda x, y: -.45 + .06 * MN.noise(Vector((x * .3, y * .3, 4))), M_GND)
forest("W", XW, [(R_.uniform(-24, 24), R_.uniform(8, 34)) for _ in range(120)], WW)

# =====================================================================================================
# SET L (x = 400): one log, then a stack of ten
# =====================================================================================================
W1 = [(S_[5], S_[8])]; dry = lambda t: ease((t - S_[6] - .3) / (T_THIN + .5 - S_[6])) if t < S_[7] else 1.0; thin = lambda t: 1 - .068 * dry(t) if t >= S_[6] else 1.0; LZ = .62; RL = .155; ONE = log("One log", 2.4, RL, M_LGW, (XL + 1.2, 0, LZ), seed=3, step=.05); bake_scale(ONE, lambda t: (1, thin(t), thin(t))); windows(ONE, W1)
for x in (.45, 1.95): q = boxes("Cradle", [(XL + x - .05, XL + x + .05, -.28, .28, 0, LZ - RL - .02)], M_RAW, .006); windows(q, W1); q = boxes("Cradle cheeks", [(XL + x - .05, XL + x + .05, s * .25 - .05, s * .25 + .05, LZ - RL - .04, LZ - .02) for s in (-1, 1)], M_RAW, .006); windows(q, W1)
DRP = src(sphere("Water drop", 1.0, M_WAT, sub=3)); P, S1 = [], []
for _ in range(210): a, r1 = R_.uniform(0, 6.28), RL * math.sqrt(R_.random()) * .96; P.append((XL - .004, r1 * math.cos(a), LZ + r1 * math.sin(a))); k = R_.uniform(.0025, .0085); S1.append((k * .6, k, k * 1.15))
for _ in range(330): a, x = R_.uniform(.6, 3.6), R_.uniform(.02, 1.8); P.append((XL + x, -RL * 1.005 * math.sin(a), LZ + RL * 1.005 * math.cos(a))); k = R_.uniform(.0025, .0080); S1.append((k, k, k))
wt = lambda t: ease((t - S_[5] - .15) / (T_FULL + .4 - S_[5])) if t < S_[6] else 1 - ease((t - S_[6] - .1) / .9); o = instances("Beads", P, DRP, None, S1, wt); windows(o, [(S_[5], S_[7])])
DP_ = [(XL + R_.uniform(-.01, 1.3), R_.uniform(-.10, .05), LZ - RL * R_.uniform(.7, 1.0)) for _ in range(46)]; mo = motes("Dripping", DP_, [(0, 0, -.42)] * 46, DRP, 1.25, .001, .0042, lambda t: 1.0 if S_[5] <= t < S_[6] else 0.0); windows(mo, [(S_[5], S_[6])])
def circ(name, r_, th, m_, wins, x=-.012): o = no_diffuse(curve_obj(name, [(XL + x, r_ * math.cos(a), LZ + r_ * math.sin(a)) for a in [2 * math.pi * i / 90 for i in range(90)]], th, m_, closed=True)); windows(o, wins); return o
circ("Old ring", RL * 1.012, .0026, M_CY, [(S_[6], S_[8])]); q = circ("New ring", RL * 1.0, .0026, M_GO, [(T_THIN - .4, S_[8])]); q.data.transform(Matrix.Translation((-XL, 0, -LZ))); q.location = (XL, 0, LZ); bake_scale(q, lambda t: (1, thin(t), thin(t))); dim("Same length", (XL, -.0, LZ + RL + .10), (XL + 2.4, -.0, LZ + RL + .10), .05, .006, M_GO, [(T_SAME - .35, S_[7])], (0, 0, 1))
WS_ = [(S_[8], S_[11])]
def sS(t):
    if t < S_[9]: return .55 * ease((t - T_ADDS + .1) / (S_[9] - T_ADDS))
    if t < S_[10]: return ease((t - T_QUART + .1) / (T_FOOT - T_QUART))
    return ease((t - T_LOSE + .2) / 1.5)
GS = empty("Stack"); bake_scale(GS, lambda t: (1, 1, 1 - DROP * sS(t))); st = logwall("Stack", XL + .35, XL + 3.2, 0, GS, over=.12, wins=WS_)
for i, o in enumerate(st):
    z = o.location.z; x = o.location.x; t0 = S_[8] - .25 + .135 * i; bake_loc(o, lambda t, z=z, x=x, t0=t0: (x, 0, z + 1.7 * (1 - ease((t - t0) / .32)) ** 1.6)); windows(o, [(max(S_[8], t0), S_[11])])
YR = -.42; q = [boxes("Ruler", [(XL + .02, XL + .16, YR - .012, YR + .012, 0, 2.62)], M_RUL, .002), boxes("Ruler marks", [(XL + .02, XL + (.085 if i % 12 else .16), YR - .0145, YR - .011, .0254 * i - (.0016 if i % 12 else .004), .0254 * i + (.0016 if i % 12 else .004)) for i in range(1, 103)], M_BLK)]; [windows(o, WS_) for o in q]
FT = .3048; dim("One foot", (XL - .02, YR - .02, 4 * FT), (XL - .02, YR - .02, 5 * FT), .035, .005, M_CY, [(T_FOOT - 1.6, S_[10])], (1, 0, 0)); o = no_diffuse(boxes("Three quarter", [(XL + .02, XL + .16, YR - .018, YR - .015, 5 * FT - .019, 5 * FT)], emat("Quarter glow", (1.0, .08, .03), 2.0)[0])); windows(o, [(T_QUART - .1, S_[10])])
o = no_diffuse(boxes("Old top", [(XL - .02, XL + 3.4, -.150, -.144, HT + .012, HT + .022)], M_CY)); windows(o, WS_); M_L6 = emat("Lost height", (1.0, .10, .04), 1.0)[0]; bsdf_of(M_L6).inputs["Alpha"].default_value = .55; q = no_diffuse(boxes("Lost", [(XL + .02, XL + .16, YR - .018, YR - .015, -1, 0)], M_L6)); q.location.z = HT + .017; bake_scale(q, lambda t: (1, 1, max(.001, HT * DROP * sS(t)))); windows(q, [(S_[10], S_[11])])
box("Floor L", XL - 30, XL + 30, -30, 30, -.3, 0, M_MIR)

# =====================================================================================================
# SET P (x = 600): room with a post, a screw jack, stairs and a pipe
# =====================================================================================================
sP = lambda t: 0.0 if t < S_[13] else (ease((t - T_DOWN + .35) / 1.3) if t < S_[17] else ease((t - (S_[17] if t < T_PIPES - .15 else T_PIPES - .15) - .1) / 1.0))
tp = lambda t: 0.0 if t < S_[16] else (.42 * ease((t - T_TURN + .1) / (T_COMES - .1 - T_TURN)) if t < T_COMES - .1 else (.42 + .58 * ease((t - T_COMES) / 1.0) if t < S_[17] else sP(t))); D6 = HT * DROP
GP = empty("Walls P"); bake_scale(GP, lambda t: (1, 1, 1 - DROP * sP(t))); logwall("Back P", XP - 2.9, XP + 2.9, 2.7, GP); logwall("Left P", -.3, 2.7, XP - 2.9, GP, z0=-PIT / 2, along="Y", over=.30, rows=ROWS + 1); logwall("Right P", -.3, 2.7, XP + 2.9, GP, z0=-PIT / 2, along="Y", over=.30, rows=ROWS + 1)
TP = empty("Top P"); bake_loc(TP, lambda t: (0, 0, -D6 * tp(t))); BMZ = HT + .13 + .13; q = [log("Beam P", 6.6, .135, M_LOG, (XP, .55, HT + .135), seed=71)] + [log("Joist P", 3.7, .075, M_LOG, (XP - 2.7 + .77 * i, 1.15, HT + .345), "Y", seed=80 + i) for i in range(8)] + [boxes("Deck P", [(XP - 3.3, XP + 3.3, -.70 + .185 * i, -.70 + .185 * i + .178, HT + .42, HT + .455) for i in range(20)], M_LUX, .003)] + [prism_xz("Roof P", [(XP - 3.6, HT + .46), (XP, HT + 2.2), (XP + 3.6, HT + .46), (XP + 3.6, HT + .60), (XP, HT + 2.36), (XP - 3.6, HT + .60)], -.7, 3.0, M_ROOF)]; q.append(prism_xz("Gable P", [(XP - 3.3, HT + .46), (XP, HT + 2.08), (XP + 3.3, HT + .46)], 2.6, 2.7, M_LUX)); adopt(TP, *q)
JZ = .40; PG = empty("Post P"); bake_loc(PG, lambda t: (XP, .55, -D6 * tp(t))); po = log("Post", HT - JZ, .118, M_LOG, (0, 0, (HT + JZ) / 2), "Z", seed=90, step=.05); pl = boxes("Load plate", [(-.125, .125, -.125, .125, JZ - .016, JZ)], M_ZIN, .003); adopt(PG, po, pl)
NUp = empty("Nut P"); bm = bmesh.new(); add_cyl(bm, .052, .050, (0, 0, JZ - .043), 6); add_cyl(bm, .066, .010, (0, 0, JZ - .073), 32); nu = mesh_obj("Jack nut", bm, M_ZIN); wr = boxes("Wrench", [(.045, .50, -.016, .016, JZ - .058, JZ - .034), (-.075, .062, -.074, -.053, JZ - .060, JZ - .032), (-.075, .062, .053, .074, JZ - .060, JZ - .032), (.045, .075, -.074, .074, JZ - .060, JZ - .032)], M_WRN, .005); windows(wr, [(S_[16], T_COMES - .1)]); adopt(NUp, nu, wr); bake_loc(NUp, lambda t: (XP, .55, -D6 * tp(t))); bake_rot(NUp, lambda t: (0, 0, -.5 - 2 * math.pi * 3.2 * tp(t)))
SC_ = cyl("Jack screw", .0235, JZ + .1, (XP, .55, (JZ + .1) / 2), M_STL, 32); hx = curve_obj("Thread", [(XP + .0255 * math.cos(a), .55 + .0255 * math.sin(a), .02 + .0125 * a / (2 * math.pi)) for a in [2 * math.pi * i / 16 for i in range(16 * 30)]], .0036, M_STL); boxes("Base plate", [(XP - .13, XP + .13, .42, .68, .004, .020)], M_ZIN, .003); [cyl("Plate bolt", .012, .018, (XP + x, .55 + y, .028), M_DKM, 6) for x in (-.1, .1) for y in (-.1, .1)]; cyl("Screw foot", .040, .03, (XP, .55, .034), M_ZIN, 32, .028)
box("Floor P", XP - 2.9, XP + 2.9, -.75, 2.7, -.05, .004, M_FLR); box("Base P", XP - 3.3, XP + 3.3, -.80, 3.1, -.6, -.05, M_SLAB); box("Ground P", XP - 30, XP + 30, -30, 30, -.8, -.6, M_MIR)
o = no_diffuse(boxes("Post height", [(XP - 2.7, XP + 2.7, .38, .385, HT + .002, HT + .012)], M_CY)); windows(o, [(T_BARELY - .4, S_[14])]); M_GR = emat("Grain lines", (1.0, .62, .14), 1.0)[0]; glow_by(M_GR, lambda t: seg_on(t, S_[12], S_[13], .3), (1.0, .58, .12), 3.0)
for k in range(9): a = math.pi + math.pi * (k + .5) / 9; o = no_diffuse(curve_obj("Grain", [(XP + .1225 * math.cos(a + .03 * math.sin(z * 5 + k)), .55 + .1225 * math.sin(a + .03 * math.sin(z * 5 + k)), z) for z in [JZ + .03 + (HT - JZ - .06) * i / 30 for i in range(31)]], .0024, M_GR)); grow_curve(o, S_[12] + .05 + .05 * k, .8); windows(o, [(S_[12], S_[13])])
M_GPR = emat("Gap red", (1.0, .10, .04), 1.0)[0]; glow_by(M_GPR, lambda t: (sP(t) - tp(t)) ** 2 * (.8 + .2 * math.sin(t * 9)) if S_[13] <= t < S_[17] else 0.0, (1.0, .08, .03), 1.8); q = no_diffuse(boxes("Gap red", [(XP - 2.80, XP - 2.79, -.42, 2.6, -1, 0), (XP + 2.79, XP + 2.80, -.42, 2.6, -1, 0), (XP - 2.7, XP + 2.7, 2.57, 2.58, -1, 0)], M_GPR)); q.location.z = HT + .004; bake_scale(q, lambda t: (1, 1, max(.001, D6 * (sP(t) - tp(t))))); bake_loc(q, lambda t: (0, 0, HT - D6 * tp(t))); windows(q, [(T_DOWN - .3, S_[17])])
# stairs: hung from the loft, the foot rolls
W7A, W7B = [(S_[17], T_PIPES - .15)], [(T_PIPES - .15, S_[18])]; SL_, HX, HZ = 3.05, XP - 1.15, HT + .30; ang = lambda t: math.asin((HZ - .10 - D6 * sP(t)) / SL_); STR = empty("Stairs"); bake_loc(STR, lambda t: (HX, -.25, HZ - D6 * sP(t))); bake_rot(STR, lambda t: (0, ang(t), 0)); q = [log("Stringer", SL_ + .1, .085, M_LOG, (SL_ / 2, y, 0), seed=95 + i, step=.08) for i, y in enumerate((-.42, .42))]; A0 = ang(S_[17])
for i in range(10): b = box("Tread", -.15, .15, -.52, .52, -.03, .03, M_LUM, bevel=.008); b.location = (.22 + .285 * i, 0, 0); b.rotation_euler = (0, -A0, 0); b.location.z = .09; q.append(b)
adopt(STR, *q); [windows(o, W7A) for o in q]; footx = lambda t: HX + SL_ * math.cos(ang(t)); wh = [cyl("Foot wheel", .075, .05, (0, 0, 0), M_DKM, 32, axis="Y") for y in (-.67, .17)]
for o, y in zip(wh, (-.67, .17)): bake_loc(o, lambda t, y=y: (footx(t), y, .080)); bake_rot(o, lambda t: (0, (footx(t) - XP) / .075, 0)); windows(o, W7A)
q = boxes("Foot track", [(XP + .45, XP + 1.6, y - .05, y + .05, .004, .010) for y in (-.67, .17)], M_STL, .001); windows(q, W7A); x0 = footx(S_[17]); q = no_diffuse(boxes("Foot start", [(x0 - .006, x0 + .006, -.78, .30, .011, .016)], M_CY)); windows(q, W7A); q = no_diffuse(boxes("Foot now", [(-.006, .006, -.78, .30, .012, .018)], M_GO)); bake_loc(q, lambda t: (footx(t), 0, 0)); windows(q, W7A)
q = [cyl("Pipe low", .050, 1.25, (XP - 1.3, 2.35, .625), M_PVC, 40), cyl("Sleeve", .068, .42, (XP - 1.3, 2.35, 1.35), M_PVC, 40), cyl("Sleeve lip", .078, .05, (XP - 1.3, 2.35, 1.55), M_DKM, 40), boxes("Pipe clamp", [(XP - 1.39, XP - 1.21, 2.27, 2.52, .60, .64)], M_STL, .004)]; up = [cyl("Pipe up", .050, 2.2, (XP - 1.3, 2.35, 2.62), M_PVC, 40), no_diffuse(cyl("Pipe mark", .0512, .012, (XP - 1.3, 2.35, 1.78), M_GO, 40))]; PU = empty("Pipe upper"); adopt(PU, *up); bake_loc(PU, lambda t: (0, 0, -D6 * sP(t))); [windows(o, W7B) for o in q + up]
lampshade(XP + 1.55, 1.3, 1.80, HT + .4); boxes("Bench", [(XP + 1.0, XP + 2.4, 2.05, 2.42, .42, .47)] + [(x, x + .07, 2.1, 2.38, 0, .42) for x in (XP + 1.1, XP + 2.23)], M_RAW, .008); forest("P", XP, [(x, y) for x, y in [(R_.uniform(-20, 20), R_.uniform(7, 26)) for _ in range(70)]], WP)

# =====================================================================================================
# light, world, volume
# =====================================================================================================
def area(name, loc, size, energy, rgb=(1, 1, 1), target=None):
    d_ = bpy.data.lights.new(name, "AREA"); d_.size = size; d_.energy = energy; d_.color = rgb; o = bpy.data.objects.new(name, d_); scene.collection.objects.link(o); o.location = loc
    if target: o.rotation_euler = (Vector(target) - o.location).to_track_quat("-Z", "Y").to_euler()
    return o, d_
def plight(name, loc, energy, rgb, radius=0.05): d_ = bpy.data.lights.new(name, "POINT"); d_.energy = energy; d_.color = rgb; d_.shadow_soft_size = radius; o = bpy.data.objects.new(name, d_); scene.collection.objects.link(o); o.location = loc; return o, d_
def spot(name, loc, tg, energy, rgb, deg, W_, r_=.1): d_ = bpy.data.lights.new(name, "SPOT"); d_.color = rgb; d_.spot_size = math.radians(deg); d_.spot_blend = .5; d_.shadow_soft_size = r_; o = bpy.data.objects.new(name, d_); scene.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector(tg) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); lit(d_, W_, energy); return o, d_
def lit(d_, wins, en, fn=None): bake_scalar(d_, "energy", [en * (fn(t) if fn else 1.0) if inwin(t, wins) else 0.0 for t in TS])
warm, cool, SUN = (1.0, .76, .50), (.42, .66, 1.0), (1.0, .60, .32)
for nm, loc, sz, en, rgb, tg, W_ in (("A key", (-13, -12, 9), 5, 3600, SUN, (0, 1, 1.6), WA), ("A sky", (9, -14, 14), 12, 4600, cool, (0, 2, 1.5), WA), ("A rim", (12, 17, 9), 6, 4200, (1.0, .62, .36), (0, 3, 3), WA),
    ("W key", (XW - 5.5, -6, 4.6), 2.6, 620, SUN, (XW - .8, 0, 1.6), WW), ("W fill", (XW + 5, -7, 4), 4, 420, cool, (XW - .5, 0, 1.4), WW), ("W front", (XW - .6, -4.5, 2.6), 1.6, 90, (1, .92, .82), (XW - 1.2, 0, 1.8), WW),
    ("L key", (XL - 2.6, -2.8, 3.4), 1.4, 210, warm, (XL + .5, 0, .9), WL), ("L fill", (XL - 2.2, 3.2, 2.2), 2.4, 90, cool, (XL + .5, 0, .9), WL), ("L rim", (XL + 4.2, 2.6, 3.6), 1.6, 330, SUN, (XL + .8, 0, 1.2), WL), ("L end", (XL - 2.8, -.4, 1.5), .9, 42, (1, .95, .88), (XL, 0, .9), WL),
    ("P key", (XP - 4.2, -5.5, 4.0), 2.2, 460, SUN, (XP, .6, 1.2), WP), ("P fill", (XP + 4.5, -6, 3.2), 3.5, 330, cool, (XP, .6, 1.2), WP), ("P top", (XP + .4, .2, 2.3), .7, 34, warm, (XP, .55, .3), WP), ("P back", (XP + 5, 9, 7), 4, 900, (1.0, .62, .36), (XP, 1, 2.6), WP)): _, d_ = area(nm, loc, sz, 0, rgb, tg); lit(d_, W_, en)
for nm, loc, en, W_ in (("Room A", (-2.2, 2.2, 1.7), 90, WA), ("Porch A", (.85, -.34, 1.8), 24, WA), ("Room W", (XW - .2, 2.6, 1.60), 190, WW), ("Room W2", (XW - 2.6, 1.6, 1.9), 60, WW), ("Room P", (XP + 1.55, 1.3, 1.68), 60, WP), ("Room P2", (XP - 1.9, 1.5, 1.9), 26, WP)): _, d_ = plight(nm, loc, 0, warm, .11); lit(d_, W_, en)
spot("Beam L", (XL + 1.6, 2.2, 3.6), (XL + .3, 0, .8), 260, (1.0, .84, .60), 34, WL, .06); spot("Beam A", (6.5, 13, 9), (0, 0, 2), 5200, (1.0, .74, .48), 44, WA, .3); spot("Beam P", (XP + 2.4, -.6, 3.0), (XP, .55, .2), 0, (1.0, .84, .60), 26, WP, .04)
for o_ in scene.objects:
    if o_.type == "LIGHT": o_.visible_camera = False; o_.visible_volume_scatter = o_.name.startswith(("Beam", "Porch", "Room"))
wd = bpy.data.worlds.new("World"); scene.world = wd; wd.use_nodes = True; g = G(wd.node_tree); bgn = next(n for n in g.N if n.type == "BACKGROUND")
tc = g.N.new("ShaderNodeTexCoord"); x_ = g.N.new("ShaderNodeSeparateXYZ"); g.L(tc.outputs["Generated"], x_.inputs[0]); up_ = g.m("MULTIPLY", x_.outputs[2], 1.0, True); mp = g.N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1, 1, 3.4); g.L(tc.outputs["Generated"], mp.inputs["Vector"]); vm = g.N.new("ShaderNodeVectorMath"); g.L(mp.outputs[0], vm.inputs[0]); g.L(g.xyz(g.val(lambda t: t * .006), 0.0, 0.0), vm.inputs[1]); cl = g.mul(g.smooth(g.noise(vm.outputs[0], 2.1, 6.0, .6), .50, .78), g.smooth(up_, .02, .16), .7)
sk = g.ramp(up_, [(0.0, (.46, .34, .30)), (.07, (.30, .29, .33)), (.20, (.10, .16, .24)), (.45, (.022, .055, .10)), (1.0, (.006, .014, .034))]); cc = g.ramp(up_, [(0.0, (.70, .42, .30)), (.18, (.36, .26, .28)), (.45, (.08, .10, .15)), (1.0, (.02, .03, .06))]); st_ = g.ramp(up_, [(0.0, (.060, .058, .060)), (.14, (.030, .032, .040)), (.45, (.009, .012, .018)), (1.0, (.002, .004, .008))]); g.L(g.mixc(g.val(lambda t: 1.0 if inwin(t, WL) else 0.0), g.mixc(cl, sk, cc), st_), bgn.inputs["Color"]); bgn.inputs["Strength"].default_value = .9
if "--no-volume" not in ARGS:
    def haze(name, dims, dens, wins):
        V_ = box(name, *dims, None); mv = bpy.data.materials.new(name); mv.use_nodes = True; mv.node_tree.nodes.clear(); g = G(mv.node_tree); vs_ = g.N.new("ShaderNodeVolumeScatter"); vs_.inputs["Density"].default_value = dens; vs_.inputs["Anisotropy"].default_value = .4; o_ = g.N.new("ShaderNodeOutputMaterial"); g.L(vs_.outputs[0], o_.inputs["Volume"]); V_.data.materials.append(mv); V_.visible_shadow = False; windows(V_, wins)
    haze("Forest mist", (-30, 30, -5, 34, -.6, 9), .012, WA); haze("Air L", (XL - 1.6, XL + 4, -1.4, 2.4, .01, 3.4), .05, WL); haze("Air P", (XP - 2.7, XP + 2.7, -.7, 2.5, .023, HT - .02), .03, WP)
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
    (0.0, (-7.2, -9.4, 2.3), (-.3, .6, 2.2), 34, "cut"), (S_[1] - .02, (-6.2, -8.3, 2.5), (-.6, .6, 2.25), 34),
    (S_[1], (-6.4, -4.4, 2.0), (-3.4, 0, 2.15), 34, "cut"), (S_[2] - .02, (-6.0, -3.9, 2.35), (-3.3, 0, 2.2), 34),
    (S_[2], (XW - 2.6, -3.9, 1.75), (XW - 1.2, 0, 1.62), 34, "cut"), (S_[3] - .02, (XW - 2.0, -2.35, 1.95), (XW - 1.25, 0, 1.86), 34),
    (S_[3], (XW - 2.0, -3.1, 1.70), (XW - 1.25, 0, 1.66), 34, "cut"), (S_[4] - .02, (XW - 1.75, -2.75, 1.75), (XW - 1.25, 0, 1.66), 34),
    (S_[4], (XW - .75, -2.2, 1.6), (XW - 1.25, 0, 1.70), 34, "cut"), (S_[5] - .02, (XW - .85, -1.9, 1.65), (XW - 1.25, 0, 1.74), 34),
    (S_[5], (XL - 1.05, -.95, 1.02), (XL + .20, 0, .66), 36, "cut"), (S_[6] - .02, (XL - .75, -.70, .92), (XL + .10, 0, .66), 36),
    (S_[6], (XL - .80, -.95, 1.02), (XL + .16, 0, .66), 34, "cut"), (T_SAME - .47, (XL - .70, -.70, .92), (XL + .10, 0, .66), 34),
    (T_SAME - .45, (XL + .7, -4.9, 1.35), (XL + 1.2, 0, .86), 34, "cut"), (S_[7] - .02, (XL + 1.0, -4.6, 1.25), (XL + 1.2, 0, .86), 34),
    (S_[7], (XL - .95, -.42, .80), (XL + .05, 0, .66), 36, "cut"), (S_[8] - .02, (XL - .72, -.30, .76), (XL + .05, 0, .66), 36),
    (S_[8], (XL - 3.4, -3.4, 1.7), (XL + .75, 0, 1.36), 34, "cut"), (S_[9] - .02, (XL - 3.0, -3.1, 1.9), (XL + .70, 0, 1.40), 34),
    (S_[9], (XL - .95, -1.60, 1.62), (XL + .16, -.25, 1.46), 36, "cut"), (S_[10] - .02, (XL - .70, -1.30, 1.60), (XL + .14, -.28, 1.47), 36),
    (S_[10], (XL - 2.5, -3.2, 2.3), (XL + .65, 0, 1.70), 34, "cut"), (S_[11] - .02, (XL - 1.5, -1.9, 2.55), (XL + .45, -.1, 2.12), 34),
    (S_[11], (XP - 2.0, -6.8, 1.7), (XP, .5, 1.62), 32, "cut"), (S_[12] - .02, (XP - 1.6, -5.9, 1.6), (XP, .5, 1.60), 32),
    (S_[12], (XP - 1.0, -2.6, 1.2), (XP, .55, 1.42), 32, "cut"), (S_[13] - .02, (XP - .8, -2.4, 1.7), (XP, .55, 1.62), 32),
    (S_[13], (XP + .4, -7.6, 2.0), (XP, .5, 1.95), 32, "cut"), (T_STUCK - .77, (XP + .1, -6.9, 2.05), (XP, .5, 2.0), 32),
    (T_STUCK - .75, (XP - .9, -3.4, 1.85), (XP - 2.55, .5, 2.20), 32, "cut"), (S_[14] - .02, (XP - 1.0, -2.7, 1.95), (XP - 2.55, .5, 2.26), 32),
    (S_[14], (XP - 1.15, -1.55, .95), (XP, .55, .42), 34, "cut"), (S_[15], (XP - .70, -.75, .55), (XP, .55, .32), 34), (S_[16] - .02, (XP - .55, -.45, .48), (XP, .55, .30), 34),
    (S_[16], (XP + .85, -.65, .72), (XP + .02, .55, .36), 34, "cut"), (T_COMES - .12, (XP + .75, -.50, .62), (XP + .02, .55, .34), 34),
    (T_COMES - .1, (XP + .6, -7.0, 2.1), (XP, .5, 1.90), 32, "cut"), (S_[17] - .02, (XP + .3, -6.4, 2.1), (XP, .5, 1.92), 32),
    (S_[17], (XP + 1.7, -5.4, 1.5), (XP - .35, 0, 1.25), 32, "cut"), (T_PIPES - .17, (XP + 1.6, -3.7, 1.0), (XP + .10, -.2, .70), 32),
    (T_PIPES - .15, (XP - .55, .55, 1.75), (XP - 1.3, 2.35, 1.56), 34, "cut"), (S_[18] - .02, (XP - .65, .85, 1.75), (XP - 1.3, 2.35, 1.58), 34),
    (S_[18], (XW - .3, -3.0, 1.75), (XW - 1.25, 0, 1.66), 34, "cut"), (S_[19] - .02, (XW - .5, -2.5, 1.85), (XW - 1.25, 0, 1.82), 34),
    (S_[19], (XW - 2.0, -2.5, 2.15), (XW - 1.25, 0, 1.86), 34, "cut"), (S_[20], (XW - 1.85, -1.35, 2.12), (XW - 1.40, 0, 2.0), 34), (S_[21] - .02, (XW - 1.80, -.95, 2.10), (XW - 1.52, 0, 2.03), 34),
    (S_[21], (XW + .5, -4.1, 1.9), (XW - 1.15, -.4, 1.62), 34, "cut"), (S_[22] - .02, (XW + .3, -3.9, 1.95), (XW - 1.1, -.5, 1.62), 34),
    (S_[22], (XW - .92, -1.25, 1.95), (XW - 1.86, 0, 1.78), 34, "cut"), (S_[23] - .02, (XW - 1.02, -1.02, 2.05), (XW - 1.84, 0, 1.90), 34),
    (S_[23], (XW - 2.1, -3.3, 1.8), (XW - 1.25, 0, 1.74), 34, "cut"), (S_[24] - .02, (XW - 1.8, -2.6, 1.85), (XW - 1.25, 0, 1.82), 34),
    (S_[24], (XW - 1.05, -2.1, 1.55), (XW - 1.25, 0, 1.62), 34, "cut"), (T_DOOR - .17, (XW - 1.15, -1.8, 1.55), (XW - 1.25, 0, 1.64), 34),
    (T_DOOR - .15, (XW + .7, -3.0, 1.6), (XW + 1.5, 0, 1.50), 34, "cut"), (S_[25] - .02, (XW + .85, -2.6, 1.65), (XW + 1.5, 0, 1.60), 34),
    (S_[25], (-5.6, -9.6, 1.7), (.0, .6, 2.1), 34, "cut"), (DUR, (-7.2, -9.4, 2.3), (-.3, .6, 2.2), 34),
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
AP_ = {"gap": (XW - 1.25, -.1, 2.04)}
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
