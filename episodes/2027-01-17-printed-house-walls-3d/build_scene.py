# The hollow walls of a 3D printed house (3d-146). Sets: A house and printer, 1 unit = 1 m (0), W wall cut open, 1 m (200), N window, beam and roof, 1 m (400), T one hundred homes, model (600), R router room, 1 m (700), L layers close up, 1 unit = 1 cm (800).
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
random.seed(146)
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
T_HOLLOW, T_ROBOT, T_LINE, T_RULE, T_GLUE1, T_FEET, T_SQ, T_PASTE, T_THREEQ, T_SIX = K("hollow", 0), K("robot", 1), K("line", 1), K("hour", 2), K("glue", 3), K("fortyfive", 5), K("squeezes", 5), K("toothpaste", 5), K("three", 6), K("sixteen", 7)
T_INSIDE, T_TWO, T_GAP, T_STEEL, T_BARS, T_TIES, T_TOWER, T_BAR2, T_FILL, T_INS = K("inside", 8), K("two", 9), K("gap", 9), K("steel", 10), K("bars", 11), K("ties", 11), K("tower", 12), K("bar", 13), K("filled", 13), K("insulation", 14)
T_HANG, T_WIN, T_BEAM, T_ROOF, T_BOLT, T_HUND, T_WIFI, T_THROUGH = K("hang", 15), K("window", 15), K("beam", 15), K("roof", 16), K("bolted", 17), K("hundred", 18), K("wifi", 19), K("through", 19)
T_STICK, T_STOPS, T_HARD, T_GLUE2, T_NEXT, T_SKIP, T_WEAK = K("stick", 21), K("stops", 22), K("hard", 22), K("glue", 23), K("next", 23), K("skip", 24), K("weak", 24)
XW, XN, XT, XR, XL = 200.0, 400.0, 600.0, 700.0, 800.0
WA = [(0, S_[2]), (S_[4], T_SQ), (S_[25], DUR)]; WB1 = [(0, S_[2]), (S_[4], T_SQ)]; WB2 = [(S_[25], DUR)]
WW = [(S_[7], S_[15])]; WN = [(S_[15], S_[18])]; WT = [(S_[18], S_[19])]; WR = [(S_[19], S_[20])]; WL = [(S_[2], S_[4]), (T_SQ, S_[7]), (S_[20], S_[25])]
CUTS_ = sorted({a for W_ in (WA, WW, WN, WT, WR, WL) for a, b in W_ if a > 0} | {S_[1], S_[3], S_[8], S_[10], S_[12], S_[14], S_[16], S_[17], S_[21], S_[22], S_[23], S_[24]}); next_cut = lambda t: min([c for c in CUTS_ if c > t + .02] + [DUR])
seg_on = lambda t, a, b, k=.25: ease((t - a) / k) * (1 - ease((t - b + .12) / .12)) if a <= t < b else 0.0
lerp = lambda a, b, p: a + (b - a) * p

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
def at_node(g, name): n = g.N.new("ShaderNodeAttribute"); n.attribute_name = name; return n.outputs["Fac"]
def printed(name, rep, prog=None, wet=2.0, v=1.45, tint=(1.0, .965, .92)):
    """printed concrete: scanned texture, every layer its own shade, darker and shiny where it is still fresh"""
    m_ = pbr("brushed_concrete", rep, 0.05, name, 1.5); grade(m_, .32, v, tint); b = bsdf_of(m_); g = G(m_.node_tree); o = at_node(g, "ord"); lk = b.inputs["Base Color"].links[0].from_socket
    sh = g.add(.86, g.mul(.24, g.m("FRACT", g.mul(g.m("SINE", g.mul(g.m("FLOOR", o), 12.9898)), 43.7585)))); c1 = g.N.new("ShaderNodeVectorMath"); c1.operation = "SCALE"; g.L(lk, c1.inputs[0]); g.L(sh, c1.inputs["Scale"]); out = c1.outputs[0]
    if prog:
        f = g.smooth(g.sub(g.val(prog), o), 0.0, wet, 1.0, 0.0); c2 = g.N.new("ShaderNodeVectorMath"); c2.operation = "SCALE"; g.L(out, c2.inputs[0]); g.L(g.sub(1.0, g.mul(f, .45)), c2.inputs["Scale"]); out = c2.outputs[0]
        for q in list(b.inputs["Roughness"].links): m_.node_tree.links.remove(q)
        g.L(g.sub(.78, g.mul(f, .46)), b.inputs["Roughness"])
    g.L(out, b.inputs["Base Color"]); return m_
M_DUST, _b = mat("Dust", (.42, .39, .35), .9); M_RAW = lumber("Raw wood", 1.3); M_LUM = lumber("Framing"); M_LUX = lumber("Beam wood", along_x=True)
M_STL, _b = mat("Steel", (.62, .65, .70), .28, .85); M_DKM, _b = mat("Dark metal", (.05, .055, .06), .35, .7); M_YEL, _b = mat("Printer orange", (.90, .26, .03), .32, .1); coat(M_YEL); M_WHM, _b = mat("Printer white", (.74, .75, .76), .30, .2); coat(M_WHM)
M_REB = pbr("rusty_metal_02", 6.0, 0.0, "Rebar", 1.5); grade(M_REB, .55, .75, (.95, .84, .80)); M_SLAB = pbr("brushed_concrete", 0.4, 0.1, "Slab", 0.8); fix_rough(M_SLAB, .10, .30); M_GND = pbr("gravelly_sand", 0.35, 0.0, "Site ground", 0.8); M_MET, _b = mat("Metal roof", (.10, .115, .13), .30, .75); M_MIR, _b = mat("Polished black", (.010, .014, .020), .10); coat(M_MIR, 1.0, .03)
M_WIN, _b = emat("Window light", (1.0, .50, .15), 1.25); M_FOAM, _b = mat("Insulation", (.95, .74, .30), .9); noise_bump(M_FOAM, 30.0, .8, ((.80, .52, .16), (1.0, .84, .44))); M_GROUT, _b = mat("Core concrete", (.30, .30, .31), .30); noise_bump(M_GROUT, 40.0, .4, ((.22, .22, .23), (.42, .42, .42)))
M_LED, _b = emat("Nozzle light", (1.0, .86, .62), 7.0); M_CY, _b = emat("Cyan line", (.25, .80, 1.0), 3.2); M_GO, _b = emat("Gold line", (1.0, .62, .14), 3.0); M_RD, _b = emat("Red line", (1.0, .10, .04), 5.0); M_TRIM, _b = mat("Trim", (.72, .71, .67), .4); M_LEAF, _b = mat("Leaves", (.10, .16, .06), .85)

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
# printed beads: every layer is a real rounded line of concrete
# =====================================================================================================
import numpy as np
PROF = [(.5, -.22), (.56, .05), (.5, .30), (.34, .5), (-.34, .5), (-.5, .30), (-.56, .05), (-.5, -.22), (-.34, -.46), (.34, -.46)]
def rs(P, step, closed=False):
    P = [Vector((*p, 0)) for p in P] + ([Vector((*P[0], 0))] if closed else []); out = []
    for a, b in zip(P[:-1], P[1:]): n = max(1, int(round((b - a).length / step))); out += [tuple((a + (b - a) * (i / n)))[:2] for i in range(n)]
    return out + ([] if closed else [tuple(P[-1])[:2]])
def rrect(x0, x1, y0, y1, r, step):
    """rounded rectangle; starts at the back left, runs along the left side to the front, then +x"""
    A = [(x0, y1 - r), (x0, y0 + r)]; arc = lambda cx, cy_, a0: [(cx + r * math.cos(a0 + math.pi / 2 * i / 8), cy_ + r * math.sin(a0 + math.pi / 2 * i / 8)) for i in range(9)]
    return rs(A[:1] + arc(x0 + r, y0 + r, math.pi) + arc(x1 - r, y0 + r, 1.5 * math.pi) + arc(x1 - r, y1 - r, 0) + arc(x0 + r, y1 - r, .5 * math.pi), step, True)
def beads(name, paths, l0, l1, h, w_, m_, off, prog=None, opening=None, wob=.03):
    """paths = [(points, closed)]; layers l0..l1; 'ord' = layer + share of the layer already printed; prog(t) prints it"""
    V, F_, O_ = [], [], []; tot = sum(len(p) for p, _ in paths); q = len(PROF); rnd = random.Random(name)
    for l in range(l0, l1):
        z = (l + .5) * h; base = 0; ph = rnd.uniform(0, 50)
        for P, closed in paths:
            n = len(P); keep = [not (opening and opening(x, y, z)) for x, y in P]; prev = None; first = None
            for i, (x, y) in enumerate(P):
                a, b = P[(i - 1) % n] if (closed or i) else P[0], P[(i + 1) % n] if (closed or i < n - 1) else P[-1]; dx, dy = b[0] - a[0], b[1] - a[1]; d = math.hypot(dx, dy) or 1; nx, ny = dy / d, -dx / d
                if not keep[i]:
                    if prev is not None: F_.append(tuple(range(prev, prev + q)))
                    prev = None; continue
                k = len(V); s = w_ * (1 + wob * MN.noise(Vector((x * .9 / w_, y * .9 / w_, ph)))); dz = h * .10 * MN.noise(Vector((x * .35 / w_, y * .35 / w_, ph + 9))); V.extend((off + x + nx * u * s, y + ny * u * s, z + dz + v * h) for u, v in PROF); O_.extend([l + (base + i) / tot] * q)
                if prev is None: F_.append(tuple(range(k + q - 1, k - 1, -1)))
                else: F_.extend((prev + j, prev + (j + 1) % q, k + (j + 1) % q, k + j) for j in range(q))
                if i == 0: first = k
                prev = k
            if closed and prev is not None and first is not None and first != prev: F_.extend((prev + j, prev + (j + 1) % q, first + (j + 1) % q, first + j) for j in range(q))
            elif prev is not None: F_.append(tuple(range(prev, prev + q)))
            base += n
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F_); a = me.attributes.new("ord", "FLOAT", "POINT"); a.data.foreach_set("value", O_); me.polygons.foreach_set("use_smooth", [len(f) == 4 for f in F_]); me.materials.append(m_); me.update(); o = bpy.data.objects.new(name, me); CL.objects.link(o)
    if prog:
        ng, g, gi, go = gn_new(name); de = g.N.new("GeometryNodeDeleteGeometry"); cp = g.N.new("FunctionNodeCompare"); cp.data_type = "FLOAT"; cp.operation = "GREATER_THAN"; g.L(attr(g, "ord", "FLOAT"), cp.inputs[0]); g.L(g.val(prog), cp.inputs[1]); g.L(gi.outputs[0], de.inputs["Geometry"]); g.L(cp.outputs[0], de.inputs["Selection"]); g.L(de.outputs[0], go.inputs[0]); o.modifiers.new("print", "NODES").node_group = ng
    return o
def at(paths, p):
    """where the nozzle is at progress p (layer + share of it): x, y"""
    f = (p % 1.0) * sum(len(q) for q, _ in paths)
    for P, closed in paths:
        if f < len(P): i = int(f); a, b = P[i], P[(i + 1) % len(P)] if closed else P[min(i + 1, len(P) - 1)]; u = f - i; return a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u
        f -= len(P)
    return paths[-1][0][-1]
def nozzle(name, s, body=1.6):
    """tip at the origin, s = metres per unit scale (1 for m, 100 for cm)"""
    e = empty(name); k = s
    P = [cyl("Tip", .030 * k, .05 * k, (0, 0, .030 * k), M_STL, 32, .040 * k), cyl("Tip cone", .040 * k, .16 * k, (0, 0, .135 * k), M_DKM, 32, .085 * k), cyl("Collar", .092 * k, .05 * k, (0, 0, .235 * k), M_YEL, 32), cyl("Hopper", .078 * k, .42 * k, (0, 0, .47 * k), M_WHM, 32), cyl("Collar 2", .092 * k, .05 * k, (0, 0, .70 * k), M_YEL, 32), cyl("Column", .045 * k, body * k, (0, 0, (.72 + body / 2) * k), M_STL, 24)]
    led = [boxes("Nozzle light", [(-.10 * k + .17 * k * j, -.07 * k + .17 * k * j, -.02 * k, .02 * k, .24 * k, .262 * k) for j in (0, 1)], M_LED)]
    ho = curve_obj("Hose", [(.08 * k, .02 * k, .62 * k), (.22 * k, .05 * k, .72 * k), (.30 * k, .08 * k, 1.0 * k), (.26 * k, .08 * k, 1.5 * k), (.16 * k, .04 * k, (.7 + body) * k)], .034 * k, M_DKM); adopt(e, *P, *led, ho); return e
def dim(name, a, b, tick, r_, m_, wins, axis):
    """a measuring line from a to b with two end ticks along `axis`"""
    bm = bmesh.new(); add_seg(bm, a, b, r_, 8); t_ = Vector(axis) * tick
    for q in (a, b): add_seg(bm, Vector(q) - t_, Vector(q) + t_, r_, 8)
    o = no_diffuse(mesh_obj(name, bm, m_)); windows(o, wins); return o
R_ = random.Random(3)

# =====================================================================================================
# SET A (x = 0): the house on the slab and the gantry printer, 14 m = 46 ft between the rails
# =====================================================================================================
LH, HW = .03, 2.70; NL = int(HW / LH)
OP = lambda x, y, z: (y < .6 and (-3.6 < x < -1.7 or 2.3 < x < 3.9) and z > .9) or (y < .6 and .1 < x < 1.25) or (y > 6.4 and -2.5 < x < .5 and z > .9) or (x > 4.4 and 2.3 < y < 4.4 and z > .9)
PA_ = [(rrect(-5, 5, 0, 7, .55, .11), True), (rrect(-4.79, 4.79, .21, 6.79, .36, .11), True), (rs([(-1.2, .42), (-1.2, 6.6)], .11), False), (rs([(-1.0, 6.6), (-1.0, .42)], .11), False), (rs([(-.8, 3.6), (1.8, 3.6)], .11), False), (rs([(3.0, 3.6), (4.6, 3.6)], .11), False)]
OPA = lambda x, y, z: OP(x, y, z) or (abs(x + 1.1) < .2 and 1.4 < y < 2.4 and z < 2.1)
def pA(t):
    if t < S_[2]: return 48.0 + .285 * t / S_[2]
    return 60.02 + .10 * (t - S_[4]) / (T_SQ - S_[4])
MA1 = printed("Printed A", .5, pA, 2.0); o = beads("House printing", PA_, 0, 62, LH, .064 * 1.15, MA1, 0, pA, OPA); windows(o, WB1)
MA2 = printed("Printed A done", .5); o = beads("House done", PA_[:2], 0, NL, LH, .064 * 1.15, MA2, 0, None, OP); windows(o, WB2)
grid_hf("Site", -60, 60, -45, 75, 1.5, lambda x, y: -.32 + .10 * MN.noise(Vector((x * .25, y * .25, 2))) + (.6 * ease((max(abs(x), abs(y - 3)) - 22) / 30) * (1 + MN.noise(Vector((x * .06, y * .06, 5))))), M_GND)
box("House slab", -5.5, 5.5, -.6, 7.6, -.35, 0, M_SLAB, bevel=.02); boxes("Wet strip", [(-6.6, 6.6, -4.2, -1.0, -.36, -.215)], M_SLAB)
GX = 7.0; bm = bmesh.new(); [add_box(bm, s * GX - .16, s * GX + .16, -4, 12, -.30, -.12) for s in (-1, 1)]; mesh_obj("Rails", bm, M_DKM)
def lattice(bm, a, b, wd, n, r_):
    a, b = Vector(a), Vector(b); d = (b - a).normalized(); u = Vector((0, 1, 0)); v = d.cross(u).normalized(); C4 = [u * su * wd + v * sv * wd for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for c4 in C4: add_seg(bm, a + c4, b + c4, r_, 4, sq=True)
    for i in range(n):
        p, q = a + (b - a) * (i / n), a + (b - a) * ((i + 1) / n)
        for j in range(4): add_seg(bm, p + C4[j], q + C4[(j + 1) % 4], r_ * .55, 4); add_seg(bm, p + C4[j], p + C4[(j + 1) % 4], r_ * .55, 4)
GT = empty("Gantry"); GB = empty("Beam"); bm = bmesh.new(); [lattice(bm, (s * GX, 0, .15), (s * GX, 0, 6.6), .20, 9, .045) for s in (-1, 1)]; tw = mesh_obj("Towers", bm, M_WHM); f1 = boxes("Bogies", [(s * GX - .26, s * GX + .26, -.75, .75, -.12, .20) for s in (-1, 1)] + [(s * GX - .30, s * GX + .30, -.30, .30, 6.5, 6.75) for s in (-1, 1)], M_YEL, .03); adopt(GT, tw, f1)
bm = bmesh.new(); lattice(bm, (-GX, 0, 0), (GX, 0, 0), .22, 26, .040); b1 = mesh_obj("Crossbeam", bm, M_WHM); b2 = boxes("Sleds", [(s * GX - .32, s * GX + .32, -.32, .32, -.34, .34) for s in (-1, 1)], M_YEL, .03); bm = bmesh.new(); [add_box(bm, -4.6 + 3.1 * i, -4.2 + 3.1 * i, -.27, -.23, -.10, .06) for i in range(4)]; b3 = mesh_obj("Beam lights", bm, M_LED); adopt(GB, b1, b2, b3)
NA = nozzle("Nozzle A", 1.0, 1.0); cr = boxes("Carriage", [(-.30, .30, -.36, .36, 1.35, 2.05)], M_YEL, .03); adopt(NA, cr); zA = lambda t: (int(pA(t)) + 1) * LH + .012; fin = lambda t: t >= S_[25]
nA = lambda t: (4.6, 9.6) if fin(t) else at(PA_, pA(t)); bake_loc(NA, lambda t: (*nA(t), 3.6 if fin(t) else zA(t))); bake_loc(GB, lambda t: (0, nA(t)[1], (3.6 if fin(t) else zA(t)) + 1.70)); bake_loc(GT, lambda t: (0, nA(t)[1], 0))
for o in (NA, GB, GT): windows(o, WA)
dm = dim("Printer width", (-GX, -1.2, .05), (GX, -1.2, .05), .55, .05, M_CY, [(T_FEET - .15, T_SQ)], (0, 0, 1)); bake_scale(dm, lambda t: (max(.01, ease((t - T_FEET + .15) / .5)), 1, 1))
# the finished house: beam, gable roof (ridge along x), seams, light in the windows
def fin_part(o): windows(o, WB2); return o
fin_part(boxes("Rim beam", [(-5.05, 5.05, -.03, .24, HW, HW + .28), (-5.05, 5.05, 6.76, 7.03, HW, HW + .28), (-5.03, -4.76, .24, 6.76, HW, HW + .28), (4.76, 5.03, .24, 6.76, HW, HW + .28)], M_LUX, .01)); ZE = HW + .28; RZA = ZE + 1.75; rz = lambda y: RZA - (RZA - ZE) / 3.5 * abs(y - 3.5)
fin_part(prism_yz("Roof", [(-.8, rz(-.8)), (3.5, RZA), (7.8, rz(7.8)), (7.8, rz(7.8) + .10), (3.5, RZA + .12), (-.8, rz(-.8) + .10)], -5.7, 5.7, M_MET)); [fin_part(prism_yz("Gable", [(-.02, ZE), (7.02, ZE), (3.5, RZA)], x, x + .10, M_LUM)) for x in (-5.02, 4.92)]
bm = bmesh.new(); add_box(bm, -.015, .015, 0, 4.82, 0, .05); SEAM = src(mesh_obj("Seam", bm, M_MET)); an = math.atan((RZA - ZE) / 3.5); fin_part(instances("Seams", [(-5.6 + .4 * i, -.8, rz(-.8) + .10) for i in range(29)], SEAM, [(an, 0, 0)] * 29))
fin_part(boxes("Glow panes", [(-3.6, -1.7, .10, .12, .92, HW), (2.3, 3.9, .10, .12, .92, HW)], M_WIN)); fin_part(boxes("Front door", [(.1, 1.25, .08, .13, 0, HW - .5)] + [(.22 + .52 * i, .60 + .52 * i, .06, .08, z0, z1) for i in (0, 1) for z0, z1 in ((.2, .95), (1.1, 1.95))], M_RAW, .006)); fin_part(boxes("Window trim", [(x - .035, x + .035, .02, .16, .9, HW) for x in (-3.58, -2.65, -1.72, 2.32, 3.1, 3.88)] + [(a, b, .02, .16, z - .035, z + .035) for a, b in ((-3.6, -1.7), (2.3, 3.9)) for z in (.93, 1.8, HW - .04)] + [(.1, 1.25, .02, .16, HW - .52, HW - .42)], M_TRIM))
P = [(R_.uniform(-26, 26), R_.uniform(-16, 34), -.27) for _ in range(900)]; P = [p for p in P if not (-8.2 < p[0] < 8.2 and -5 < p[1] < 13)]; ROCK = src(sphere("Rock", .10, M_DUST, sub=2, lump=.4, seed=2)); instances("Rocks", P, ROCK, [(0, 0, R_.uniform(0, 6)) for _ in P], [(R_.uniform(.4, 2.2),) * 3 for _ in P]); BUSH = src(sphere("Bush", .5, M_LEAF, sub=3, lump=.7, seed=4)); P = P[::9]; instances("Bushes", P, BUSH, [(0, 0, R_.uniform(0, 6)) for _ in P], [(R_.uniform(.5, 1.5), R_.uniform(.5, 1.5), R_.uniform(.4, .9)) for _ in P])

# things on the site: bags of mix on pallets, the mixer that feeds the hose, steel bars
M_BAG, _b = mat("Mix bag", (.62, .56, .46), .8); BAG = src(sphere("Bag", .5, M_BAG, sub=3, lump=.12)); BAG.data.transform(Matrix.Diagonal((.72, .46, .20, 1))); P = [(px + (i % 2) * .62, py + (i // 2 % 3) * .42, .02 + .16 * (i // 6)) for px, py in ((-4.9, -7.6), (3.2, -6.4), (4.8, -7.4)) for i in range(24)]; instances("Bags", P, BAG, [(0, 0, R_.uniform(-.1, .1)) for _ in P]); boxes("Pallets", [(px - .45, px + 1.05, py - .30 + .22 * k, py - .18 + .22 * k, -.12, -.06) for px, py in ((-4.9, -7.6), (3.2, -6.4), (4.8, -7.4)) for k in range(7)] + [(px - .45 + .66 * k, px - .33 + .66 * k, py - .3, py + 1.15, -.28, -.12) for px, py in ((-4.9, -7.6), (3.2, -6.4), (4.8, -7.4)) for k in range(3)], M_LUM)
bm = bmesh.new(); [add_seg(bm, (-1.9 + .02 * i, -7.4 + .05 * (i % 9), -.18 + .035 * (i // 9)), (1.7 + .03 * i, -6.7 + .05 * (i % 9), -.18 + .035 * (i // 9)), .014, 8) for i in range(27)]; mesh_obj("Bar stack", bm, M_REB)
# =====================================================================================================
# SET W (x = 200): a real wall, 12 in thick, cut open at its near end. One line outside, two inside
# =====================================================================================================
H = .01905; WD = .0635; YO, YI = .032, (.210, .2735); LW = 3.4; stp = .035
PW_ = [(rs([(0, YO), (LW, YO)], stp), False), (rs([(LW, YI[0]), (0, YI[0])], stp), False), (rs([(0, YI[1]), (LW, YI[1])], stp), False)]
def pW(t):   # printed layers of the wall
    if t < S_[8]: return 45 + 16.9 * ease((t - S_[7] - .1) / (T_SIX + .5 - S_[7]))
    if t < S_[10]: return 62.0
    if t < T_BARS: return 60.0
    return 60.0 + .333 * ease((t - T_TIES - .45) / (S_[12] - T_TIES - .45))   # one line, the nozzle lays it as it goes
W1 = [(S_[7], S_[12])]; MW1 = printed("Printed W", 1.2, pW, 1.5)
_b = bsdf_of(MW1); g = G(MW1.node_tree); o_ = at_node(g, "ord"); band = g.mul(g.smooth(o_, 45.0, 45.02), g.smooth(o_, 60.98, 61.0, 1.0, 0.0)); _b.inputs["Emission Color"].default_value = (1.0, .55, .10, 1); g.L(g.mul(band, g.add(.35, g.mul(.65, g.smooth(g.m("FRACT", o_), .0, .4))), g.val(lambda t: .20 * seg_on(t, S_[7] + .1, S_[8], .4))), _b.inputs["Emission Strength"])
o = beads("Wall W", PW_, 0, 64, H, WD * 1.06, MW1, XW, pW); windows(o, W1)
def nw(t):   # fast layers: the nozzle glides along once, slower than the layers grow, so it never strobes
    if t < S_[8]: return .22 + 1.5 * ease((t - S_[7]) / (S_[8] - S_[7])), YO, (pW(t) + 1) * H + .012
    u = max(0.0, pW(t) - 60.0) if t >= T_TIES else 0.0; x, y = at(PW_, min(u, .3329)); return x, y, 61 * H + .012 + 1.2 * (1 - ease((t - T_TIES + .15) / .6))
NW = nozzle("Nozzle W", 1.0, 1.4); bake_loc(NW, lambda t: (XW + nw(t)[0], nw(t)[1], nw(t)[2])); windows(NW, [(S_[7], S_[8]), (S_[10], S_[12])])
dim("One foot", (XW - .008, -.022, 45 * H), (XW - .008, -.022, 61 * H), .016, .0035, M_CY, [(T_SIX - .3, S_[8])], (0, 1, 0))
ZB = 60 * H; BR = .008
def rebar(name, a, b, r_, m_=None):
    bm = bmesh.new(); a, b = Vector(a), Vector(b); add_seg(bm, a, b, r_, 12); d = (b - a); n = int(d.length / (r_ * 2.6))
    for i in range(n): p = a + d * ((i + .5) / n); add_seg(bm, p - d.normalized() * r_ * .35, p + d.normalized() * r_ * .35, r_ * 1.22, 12)
    return smooth(mesh_obj(name, bm, m_ or M_REB))
for k, y in enumerate((YO, YI[0])):
    o = rebar("Long bar", (XW - .02, y, ZB + BR), (XW + LW, y, ZB + BR), BR); windows(o, [(S_[10], S_[12])]); t0 = (T_STEEL - .15, T_BARS - .1)[k]; bake_loc(o, lambda t, t0=t0: (-1.9 * (1 - ease((t - t0) / .55)), 0, .35 * (1 - ease((t - t0 - .15) / .5))))
for i in range(7):   # wire ties, 18 in apart
    x = XW + .12 + .457 * i; o = curve_obj("Wire tie", [(x, -.005, ZB + .018), (x, .05, ZB + .021), (x + .012, .12, ZB + .014), (x, .19, ZB + .021), (x, .29, ZB + .018)], .0036, M_STL); t0 = T_TIES - .3 + .07 * i; windows(o, [(max(S_[10], t0), S_[12])]); bake_loc(o, lambda t, t0=t0: (0, 0, .25 * (1 - ease((t - t0) / .3))))
# the tower: the cut goes through the middle of it, so the inside stays visible
CORE = .13; W2 = [(S_[12], S_[14])]; NZ = 62; PC_ = [(rs([(0, YO), (LW, YO)], stp), False), (rs([(LW, YI[0]), (0, YI[0])], stp), False), (rs([(0, YI[1]), (LW, YI[1])], stp), False)]
pC = lambda t: 47 + (NZ - 47) * ease((t - S_[12] - .1) / (S_[13] - S_[12] - .3)); MW2 = printed("Printed W2", 1.2); o = beads("Wall W2", PC_, 0, NZ, H, WD * 1.06, MW2, XW, pC); windows(o, W2)
PT_ = [(rs([(CORE + .03, YO + .05), (CORE + .03, YI[0] - .05)], .02), False), (rs([(1.4, YO + .05), (1.4, YI[0] - .05)], .02), False), (rs([(1.72, YO + .05), (1.72, YI[0] - .05)], .02), False)]; MW3 = printed("Tower print", 1.2, pC, 3.0); glow_by(MW3, lambda t: seg_on(t, T_TOWER - .3, S_[13], .4) * .35, (1.0, .55, .10), 1.0); o = beads("Tower webs", PT_, 0, NZ, H, WD * 1.06, MW3, XW, pC); windows(o, W2)
NT = nozzle("Nozzle T", 1.0, 1.4); bake_loc(NT, lambda t: (XW + CORE + .03, .12 + .045 * math.sin(t * 9), (math.floor(pC(t)) + 1) * H + .012 if t < S_[13] else 3.0)); windows(NT, [(S_[12], S_[13])])
CB = rebar("Core bar", (XW + .035, .121, .02), (XW + .035, .121, 1.62), .0085); windows(CB, W2); bake_loc(CB, lambda t: (0, 0, 2.2 * (1 - ease((t - T_BAR2 + .35) / .75)))); fz = lambda t: max(.002, (NZ * H - .02) * ease((t - T_FILL + .25) / (S_[14] - T_FILL)))
bm = bmesh.new(); add_box(bm, .004, CORE, YO + .030, YI[0] - .030, 0, 1); GR = mesh_obj("Core fill", bm, M_GROUT); GR.location = (XW, 0, .0); bake_scale(GR, lambda t: (1, 1, fz(t))); windows(GR, [(T_FILL - .25, S_[14])]); ST = cyl("Pour", .017, 1.0, (0, 0, .5), M_GROUT, 16); bake_loc(ST, lambda t: (XW + .085, .121, fz(t))); bake_scale(ST, lambda t: (1 + .08 * math.sin(t * 31), 1 + .08 * math.sin(t * 27), max(.01, 1.9 - fz(t)))); windows(ST, [(T_FILL - .2, S_[14])])
HO = curve_obj("Pour hose", [(XW + .085, .121, 1.62), (XW + .085, .121, 1.9), (XW + .15, .13, 2.15), (XW + .45, .2, 2.35), (XW + 1.4, .4, 2.4)], .030, M_DKM); windows(HO, [(T_FILL - .4, S_[14])])
# insulation: foam rises in the gap
W3 = [(S_[14], S_[15])]; o = beads("Wall W3", PC_, 0, NZ, H, WD * 1.06, MW2, XW); windows(o, W3); FO = grid_hf("Foam top", 0, LW, YO + .024, YI[0] - .024, .02, lambda x, y: .012 * MN.noise(Vector((x * 14, y * 14, 1))) - .3 * max(0, .03 - x), M_FOAM); FO.location.x = XW
zf = lambda t: .10 + (NZ * H - .13) * ease((t - S_[14] - .1) / (S_[15] - S_[14] - .35)); bake_loc(FO, lambda t: (XW, 0, zf(t))); bm = bmesh.new(); add_box(bm, .003, LW, YO + .024, YI[0] - .024, 0, 1); FB = mesh_obj("Foam", bm, M_FOAM); FB.location.x = XW; bake_scale(FB, lambda t: (1, 1, zf(t))); [windows(q, W3) for q in (FO, FB)]
box("Floor W", XW - 9, XW + 9, -9, 9, -.12, 0, M_SLAB); GLW = emat("Gap light", (.25, .80, 1.0), 1.0)[0]; glow_by(GLW, lambda t: seg_on(t, T_GAP - .2, S_[10], .3), (.25, .80, 1.0), 2.6); o = no_diffuse(boxes("Gap edges", [(XW - .004, XW + LW, y - .0022, y + .0022, 62 * H - .003, 62 * H + .002) for y in (YO + .034, YI[0] - .034)] + [(XW - .004, XW, y - .0022, y + .0022, 0, 62 * H) for y in (YO + .034, YI[0] - .034)], GLW)); windows(o, [(T_GAP - .2, S_[10])])

# =====================================================================================================
# SET N (x = 400): window, wooden beam, roof trusses, and the bolt into the tower
# =====================================================================================================
LN, HN = 5.6, 2.10; NN = int(round(HN / H)); HN = NN * H; WX0, WX1 = 1.9, 3.7; OPN = lambda x, y, z: WX0 < x < WX1 and z > .85
PN_ = [(rs([(0, YO), (LN, YO)], .06), False), (rs([(LN, YI[0]), (0, YI[0])], .06), False), (rs([(0, YI[1]), (LN, YI[1])], .06), False)]; MN1 = printed("Printed N", 1.2); beads("Wall N", PN_, 0, NN, H, WD * 1.06, MN1, XN, None, OPN)
PJ = [(rs([(x, YO + .05), (x, YI[0] - .05)], .03), False) for x in (CORE + .03, WX0 - .03, WX1 + .03)]; beads("Jambs", PJ, 0, NN, H, WD * 1.06, MN1, XN); beads("Back wall", [(rs([(0, 6.2), (LN + 9, 6.2)], .3), False)], 0, NN, H, WD * 2.4, MN1, XN); boxes("Core N", [(XN + .004, XN + CORE, YO + .030, YI[0] - .030, 0, HN)], M_GROUT)
box("Slab N", XN - 1.2, XN + LN + 6, -.35, 7, -.3, 0, M_SLAB); box("Ground N", XN - 40, XN + 50, -40, 60, -.6, -.28, M_GND)
def sag(i):    # wet lines over the open window: they hang, then let go
    y = YO if i % 2 else YI[0]; z = HN + H * (.5 + i // 2); o = curve_obj("Wet line", [(0, 0, 0)] * 25, .024, MSG); sp = o.data.splines[0]; t0 = T_HANG - .75 + .12 * (i // 2); o.location = (XN, 0, 0); windows(o, [(S_[15], T_BEAM - .35)])
    o.shape_key_add(name="Basis"); 
    for j, p in enumerate(o.data.shape_keys.key_blocks["Basis"].data): u = j / 24; p.co = (WX0 - .1 + (WX1 - WX0 + .2) * u, y, z)
    k = o.shape_key_add(name="Sag"); k.slider_max = 3
    for j, p in enumerate(k.data): u = j / 24; p.co = (WX0 - .1 + (WX1 - WX0 + .2) * u, y, z - .34 * math.sin(math.pi * u) ** 1.4)
    k.keyframe_insert("value", frame=1); _fill(_fcs(o.data.shape_keys).find('key_blocks["Sag"].value'), [min(3.0, 1.15 * ease((t - t0) / .8) + 2.2 * ease((t - T_WIN + .15) / .5) ** 2) for t in TS]); bake_loc(o, lambda t: (XN, 0, -2.4 * clamp01((t - T_WIN - .05) / .5) ** 2))
MSG, _b = mat("Wet concrete", (.34, .32, .29), .32); [sag(i) for i in range(6)]
BM_ = boxes("Wood beam", [(-.0, LN, .0, .305, 0, .285)], M_LUX, .006); bake_loc(BM_, lambda t: (XN, 0, HN + 1.7 * (1 - ease((t - T_BEAM + .45) / .6)))); windows(BM_, [(T_BEAM - .45, S_[18])]); burst("Beam dust", (XN + 2.8, 0, HN), T_BEAM + .12, 90, .010, 1.0, box_=(2.4, .05, .02))
PT = boxes("Top plate", [(0, LN, .02, .285, 0, .040)], M_LUM); PT.location = (XN, 0, HN + .285); windows(PT, [(S_[16], S_[18])]); boxes("Beam back", [(XN, XN + LN + 9, 6.1, 6.35, HN, HN + .325)], M_LUX); ZP = HN + .325
def truss(n_): 
    bm = bmesh.new(); zr = lambda y: 1.75 - .5 * abs(y - 3.18); Q = [((0, -.62, zr(-.62)), (0, 3.18, 1.75)), ((0, 3.18, 1.75), (0, 6.98, zr(6.98))), ((0, -.0, .045), (0, 6.36, .045)), ((0, 1.6, .06), (0, 1.6, zr(1.6))), ((0, 1.6, zr(1.6)), (0, 3.18, .06)), ((0, 3.18, .06), (0, 3.18, 1.75)), ((0, 4.76, zr(4.76)), (0, 3.18, .06)), ((0, 4.76, .06), (0, 4.76, zr(4.76)))]
    for a, b in Q: 
        a, b = Vector(a), Vector(b); d = (b - a).normalized(); u = Vector((1, 0, 0)); v = d.cross(u); c8 = [q + u * su * .02 + v * sv * .045 for q in (a, b) for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; vs = [bm.verts.new(q) for q in c8]; [bm.faces.new([vs[i] for i in f]) for f in ((0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0))]
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return mesh_obj(n_, bm, M_LUM)
for i in range(10):
    o = truss("Truss"); x = XN + .22 + .57 * i; t0 = S_[16] - .1 + .10 * i; bake_loc(o, lambda t, x=x, t0=t0: (x, 0, ZP + 2.6 * (1 - ease((t - t0) / .42)))); windows(o, [(S_[16], S_[18])])
zr = lambda y: ZP + 1.75 - .5 * abs(y - 3.18) + .055; RF = prism_yz("Metal sheet", [(-.72, zr(-.72)), (3.18, zr(3.18)), (7.08, zr(7.08)), (7.08, zr(7.08) + .03), (3.18, zr(3.18) + .03), (-.72, zr(-.72) + .03)], 0, 3.0, M_MET); bake_loc(RF, lambda t: (XN + 2.65 + 6 * (1 - ease((t - T_ROOF - .25) / .7)), 0, 0)); windows(RF, [(S_[16], S_[18])]); an2 = math.atan(.5); bm = bmesh.new(); add_box(bm, -.012, .012, 0, 4.36, 0, .04); SM2 = src(mesh_obj("Seam N", bm, M_MET)); o = instances("Seams N", [(.1 + .4 * i, -.72, zr(-.72) + .03) for i in range(8)], SM2, [(an2, 0, 0)] * 8); bake_loc(o, lambda t: (XN + 2.65 + 6 * (1 - ease((t - T_ROOF - .25) / .7)), 0, 0)); windows(o, [(S_[16], S_[18])])
M_BL = pbr("rusty_metal_02", 6.0, 0.0, "Bolt bar", 1.5); glow_by(M_BL, lambda t: seg_on(t, T_BOLT - .2, S_[18], .5), (.20, .75, 1.0), .75); o = rebar("Bar N", (XN + .001, .121, .02), (XN + .001, .121, HN - .02), .0095, M_BL); rod = rebar("Threaded rod", (XN + .001, .121, HN - .02), (XN + .001, .121, ZP + .10), .0085, M_STL)
bm = bmesh.new(); add_cyl(bm, .040, .008, (0, 0, .004), 32); add_cyl(bm, .021, .024, (0, 0, .020), 6); NU = mesh_obj("Nut", bm, M_STL); bake_loc(NU, lambda t: (XN + .001, .121, ZP + .18 * (1 - ease((t - T_BOLT + .25) / .7)))); bake_rot(NU, lambda t: (0, 0, 26 * ease((t - T_BOLT + .25) / .7))); windows(NU, [(S_[17], S_[18])]); ring("Bolt", (XN - .02, .121, ZP + .02), T_BOLT + .42, .16, CYAN, axis="X")
boxes("Window N", [(XN + WX0 + .04, XN + WX1 - .04, .14, .15, .87, HN)], mat("Glass N", (.02, .03, .04), .05, .0, alpha=.35)[0])

# =====================================================================================================
# SET T (x = 600): one hundred homes (model), five curved streets
# =====================================================================================================
cv = lambda x: .55 * math.sin(x * .33) + .25 * math.sin(x * .8 + 1); HP = [(-7.0 + 1.55 * i, 2.6 * r + s * .82 + cv(-7.0 + 1.55 * i + r), r, s) for r in range(5) for s in (-1, 1) for i in range(10)]; assert len(HP) == 100
M_MW = pbr("brushed_concrete", 2.0, 0, "Mini wall", 1.6); grade(M_MW, .6, 1.0, (1.0, .90, .76)); M_MR, _b = mat("Mini roof", (.30, .32, .35), .38, .5)
def mini():
    bm = bmesh.new()
    for k in range(9): add_box(bm, -.50 - .008 * (k % 2), .50 + .008 * (k % 2), -.30 - .008 * (k % 2), .30 + .008 * (k % 2), .035 * k, .035 * (k + 1), 0)
    add_box(bm, -.38, -.18, -.312, -.309, .11, .26, 2); add_box(bm, .16, .36, -.312, -.309, .11, .26, 2); add_box(bm, -.06, .05, -.312, -.309, .0, .24, 2); A = [bm.verts.new(p) for x in (-.58, .58) for p in ((x, -.40, .30), (x, .40, .30), (x, 0, .52))]; [setattr(bm.faces.new([A[i] for i in f]), "material_index", 1) for f in ((0, 1, 2), (5, 4, 3), (0, 2, 5, 3), (2, 1, 4, 5), (1, 0, 3, 4))]; bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return src(mesh_obj("Mini home", bm, [M_MW, M_MR, M_WIN]))
MH = mini(); gT = lambda t: .12 + .88 * ease((t - S_[18] - .1) / (T_HUND + .35 - S_[18])); HP.sort(key=lambda q: q[1] * 1.4 + abs(q[0])); o = instances("Homes", [(XT + x, y, .02) for x, y, r, s in HP], MH, [(0, 0, (0 if s > 0 else math.pi) + .33 * .55 * math.cos((x + r) * .33) + R_.uniform(-.06, .06)) for x, y, r, s in HP], [(R_.uniform(.88, 1.04), R_.uniform(.9, 1.05), R_.uniform(.9, 1.1)) for _ in HP], gT); windows(o, WT)
M_LN = pbr("sparse_grass", .35, 0, "Lots", .9); grade(M_LN, .8, 1.25, (.86, .90, .62)); o = grid_hf("Land T", -26, 26, -10, 34, .4, lambda x, y: .03 * MN.noise(Vector((x * .6, y * .6, 1))) + .8 * ease((y - 15) / 14), M_LN); o.location.x = XT; M_AS = pbr("asphalt_02", .5, 0, "Street", .7); fix_rough(M_AS, .15, .35)
for r in range(5):
    bm = bmesh.new(); X = [-14 + .25 * i for i in range(113)]; va = [bm.verts.new((x, 2.6 * r - .17 + cv(x + r), .045)) for x in X]; vb = [bm.verts.new((x, 2.6 * r + .17 + cv(x + r), .045)) for x in X]; [bm.faces.new((va[i], va[i + 1], vb[i + 1], vb[i])) for i in range(112)]; o = mesh_obj("Street", bm, M_AS); o.location.x = XT; no_shadow(o)
TR = src(sphere("Tree", .11, M_LEAF, sub=2, lump=.6)); P = [(R_.uniform(-13, 13), R_.uniform(-3, 14)) for _ in range(900)]; P = [p for p in P if all(math.hypot(p[0] - q[0], p[1] - q[1]) > .72 for q in HP) and all(abs(p[1] - 2.6 * r - cv(p[0] + r)) > .28 for r in range(5))]; instances("Trees", [(XT + x, y, .12) for x, y in P], TR, [(0, 0, R_.uniform(0, 6)) for _ in P], [(s_, s_, s_ * 1.3) for s_ in (R_.uniform(.5, 1.5) for _ in P)])
LP_ = src(sphere("Street lamp", .035, M_LED, sub=1)); instances("Street lamps", [(XT + x, 2.6 * r + .24 + cv(x + r), .28) for r in range(5) for x in [-13 + 1.55 * i for i in range(18)]], LP_)

# =====================================================================================================
# SET R (x = 700): thick walls and a router
# =====================================================================================================
MR1 = printed("Printed R", 1.2); beads("Room", [(rrect(-2.0, 2.0, -2.0, 2.0, .5, .08), True), (rrect(-1.82, 1.82, -1.82, 1.82, .32, .08), True), (rrect(-1.755, 1.755, -1.755, 1.755, .28, .08), True)], 0, 74, H, WD * 1.06, MR1, XR); M_WDF = pbr("wood_floor", .6, 0, "Wood floor", .9); fix_rough(M_WDF, .12, .3); box("Floor R", XR - 1.8, XR + 1.8, -1.8, 1.8, -.1, .004, M_WDF); box("Ground R", XR - 20, XR + 20, -20, 20, -.4, -.02, M_MIR)
boxes("Table", [(XR - .5, XR + .5, -.35, .35, .50, .54)] + [(XR + x, XR + x + .05, y, y + .05, 0, .5) for x in (-.47, .42) for y in (-.32, .27)], M_RAW, .008); RT = boxes("Router", [(XR - .20, XR + .20, -.13, .13, .55, .62)], M_WHM, .02); bm = bmesh.new(); [add_seg(bm, (XR + x, .10, .60), (XR + x * 1.25, .14, .92), .013, 10) for x in (-.16, 0, .16)]; mesh_obj("Antennas", bm, M_DKM); boxes("Router lights", [(XR - .12 + .06 * i, XR - .10 + .06 * i, -.135, -.128, .575, .59) for i in range(5)], M_CY)
def wave(name, r0, r1, z, ph, gain, rgb, th):
    bm = bmesh.new(); sg = 120; vs = [[bm.verts.new((math.cos(a) * (1 + th * math.cos(b)), math.sin(a) * (1 + th * math.cos(b)), th * math.sin(b))) for b in (0, 2.09, 4.19)] for a in (2 * math.pi * k / sg for k in range(sg))]
    for k in range(sg):
        for q in range(3): bm.faces.new((vs[k][q], vs[(k + 1) % sg][q], vs[(k + 1) % sg][(q + 1) % 3], vs[k][(q + 1) % 3]))
    u = lambda t: ((t - S_[19]) * .62 + ph) % 1.0; m_ = bpy.data.materials.new(name); m_.use_nodes = True; m_.node_tree.nodes.clear(); g = G(m_.node_tree); o_ = g.N.new("ShaderNodeOutputMaterial"); mx = g.N.new("ShaderNodeMixShader"); em = g.N.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (*rgb, 1); em.inputs["Strength"].default_value = 3.0
    g.L(g.val(lambda t: gain * ease(u(t) / .1) * (1 - ease((u(t) - .82) / .18))), mx.inputs[0]); g.L(g.N.new("ShaderNodeBsdfTransparent").outputs[0], mx.inputs[1]); g.L(em.outputs[0], mx.inputs[2]); g.L(mx.outputs[0], o_.inputs["Surface"]); o = no_diffuse(mesh_obj(name, bm, m_)); o.location = (XR, 0, z); bake_scale(o, lambda t: (lambda s: (s, s, s))(lerp(r0, r1, u(t)))); windows(o, WR)
[wave(f"Wave {k}", .2, 1.66, .92, k / 5, .95, (.20, .75, 1.0), .013) for k in range(5)]; [wave(f"Weak {k}", 2.10, 2.75, .92, k / 3, .10, (.20, .75, 1.0), .003) for k in range(3)]
PH = empty("Phone"); PH.rotation_euler = (-.42, 0, -.30); PH.scale = (1.35,) * 3; q1 = boxes("Phone body", [(-.30, .30, -.03, .03, -.58, .58)], M_DKM, .04); M_SCR, _b = emat("Phone screen", (.03, .06, .11), 1.0); q2 = boxes("Phone screen", [(-.27, .27, -.034, -.031, -.53, .53)], M_SCR); M_OFF, _b = emat("Signal off", (.16, .20, .26), .7); M_ON, _b = emat("Signal on", (1.0, .22, .08), 4.0); arcs = [curve_obj("Signal arc", [(r_ * math.sin(a), -.04, -.12 + r_ * math.cos(a)) for a in [-.75 + 1.5 * i / 20 for i in range(21)]], .015, M_ON if k == 0 else M_OFF) for k, r_ in enumerate((.12, .22, .32))]; dt = sphere("Signal dot", .032, M_ON, (0, -.04, -.12)); adopt(PH, q1, q2, dt, *arcs); windows(PH, WR); bake_loc(PH, lambda t: (XR - .35, -3.25, .85 + .03 * math.sin(t * 2.2)))

# =====================================================================================================
# SET L (x = 800, 1 unit = 1 cm): the layers up close, and the two hour clock
# =====================================================================================================
HL, WLN = 1.905, 6.35; PL_ = [(rs([(-14, 0), (70, 0)], .8), False)]; nL = 6; ZT = nL * HL
xf = lambda t: 0.0
def pL(t):   # share of the new line on top (its layer number is nL)
    if t < T_SQ: return -1.0
    if t < S_[7]: return .06 + .30 * (t - T_SQ) / (S_[7] - T_SQ)
    if t < S_[21]: return .285 + .02 * (t - S_[20]) / (S_[21] - S_[20])
    if t < S_[22]: return .06 + .40 * ease((t - S_[21]) / (S_[22] - S_[21] - .2))
    if t < S_[23]: return .245 + .02 * ease((t - S_[22]) / .5)
    if t < S_[24]: return -1.0 if t < T_NEXT - .45 else .02 + .45 * ease((t - T_NEXT + .45) / (S_[24] - T_NEXT + .3))
    return 2.0
hard = lambda t: ease((t - S_[22] - .5) / (T_HARD - S_[22] - .3)) if S_[22] <= t < S_[23] else (1.0 if S_[23] <= t < S_[25] or S_[2] <= t < S_[4] else 0.0)
WL_ = [(a, b) for a, b in WL]; ML1 = printed("Layers", .022, None, 1.0, .95); ob = beads("Old layers", PL_, 0, nL - 1, HL, WLN * 1.04, ML1, XL); windows(ob, WL_)
ML2 = printed("Old top layer", .022, None, 1.0, 1.0); _b = bsdf_of(ML2); g = G(ML2.node_tree); lk = _b.inputs["Base Color"].links[0].from_socket; hv = g.val(hard); dc = g.N.new("ShaderNodeTexVoronoi"); dc.feature = "DISTANCE_TO_EDGE"; dc.inputs["Scale"].default_value = .55; g.L(g.N.new("ShaderNodeTexCoord").outputs["Object"], dc.inputs["Vector"]); ck = g.mul(g.smooth(dc.outputs["Distance"], .0, .035, 1.0, 0.0), hv); c1 = g.mixc(hv, (.21, .19, .165), (.66, .62, .55)); g.L(g.mixc(ck, g.mixc(.45, c1, lk), (.10, .09, .08)), _b.inputs["Base Color"])
for q in list(_b.inputs["Roughness"].links): ML2.node_tree.links.remove(q)
g.L(g.add(.26, g.mul(hv, .60)), _b.inputs["Roughness"]); ot = beads("Old top", PL_, nL - 1, nL, HL, WLN * 1.04, ML2, XL); windows(ot, WL_)
ML3 = printed("New layer", .022, lambda t: nL + pL(t), .35, 1.0); on = beads("New layer", PL_, nL, nL + 1, HL, WLN * 1.04, ML3, XL, lambda t: nL + max(-.5, pL(t))); windows(on, [(T_SQ, S_[7]), (S_[20], S_[24])])
xN = lambda t: at(PL_, clamp01(pL(t)) * .999)[0]; NLz = nozzle("Nozzle L", 100.0, 1.6); parked = lambda t: S_[2] <= t < S_[4] or (S_[23] <= t < T_NEXT - .45); bake_loc(NLz, lambda t: (XL + (34 if parked(t) else xN(t)), 0, ZT + HL + .35 + (16 if parked(t) else 0))); windows(NLz, [(S_[2], S_[3]), (T_SQ, S_[7]), (S_[20], S_[24])])
SQ = cyl("Squeeze", 2.5, 1.5, (0, 0, .75), ML3, 32); bake_loc(SQ, lambda t: (XL + xN(t) + .4, 0, ZT + 1.0)); windows(SQ, [(T_SQ, S_[7]), (S_[20], S_[22])])
dim("Line height", (XL - 14.3, -4.15, ZT + .05), (XL - 14.3, -4.15, ZT + HL - .05), .6, .10, M_CY, [(T_THREEQ - .2, S_[7])], (0, 1, 0))
# interface light: gold = stuck, red = weak
M_IF, _b = emat("Interface", (1.0, .62, .14), 1.0); glow_by(M_IF, lambda t: seg_on(t, T_STICK - .1, S_[22], .3), (1.0, .58, .12), 4.0); o = no_diffuse(boxes("Stuck line", [(XL - 14.2, XL + 16, -3.35, 3.35, ZT - .10, ZT + .10)], M_IF)); windows(o, [(T_STICK - .1, S_[22])]); M_IR, _b = emat("Weak line", (1.0, .10, .04), 1.0); red = lambda t: seg_on(t, S_[3] - .02, T_GLUE1 + .1, .15) if t < S_[4] else seg_on(t, T_WEAK - .55, S_[25], .35); glow_by(M_IR, lambda t: red(t) * (.75 + .25 * math.sin(t * 9)), (1.0, .10, .04), 6.0); o = no_diffuse(boxes("Weak line", [(XL - 14.3, XL + 68, -3.5, 3.5, ZT - .16, ZT + .16)], M_IR)); windows(o, [(S_[3], T_GLUE1 + .1), (T_WEAK - .55, S_[25])])
# bonding glue: a wet film that runs along the old layer
M_GL, _b = mat("Glue", (.92, .42, .05), .06, .0, (1.0, .42, .05)); coat(M_GL, 1.0, .02); _b.inputs["Emission Strength"].default_value = .22; noise_bump(M_GL, .9, .25)
def film(name, wins, t0, d):
    bm = bmesh.new(); X = [-14 + .5 * i for i in range(170)]; pr = [(-3.45, -.55), (-3.3, -.12), (-2.6, .10), (0, .16), (2.6, .10), (3.3, -.12), (3.45, -.55)]; vs = [[bm.verts.new((x, y * (1 + .02 * MN.noise(Vector((x * .5, y, 1)))), z + (-(.9 + .9 * MN.noise(Vector((x * .7, y, 3)))) * .8 if abs(z + .55) < .01 else .05 * MN.noise(Vector((x * .8, y, 2)))))) for y, z in pr] for x in X]; [bm.faces.new((vs[i][j], vs[i + 1][j], vs[i + 1][j + 1], vs[i][j + 1])) for i in range(169) for j in range(6)]; o = smooth(mesh_obj(name, bm, M_GL)); md = o.modifiers.new("Solid", "SOLIDIFY"); md.thickness = .12; o.location = (XL, 0, ZT); windows(o, wins)
    at_ = o.data.attributes.new("ord", "FLOAT", "POINT"); at_.data.foreach_set("value", [(v.co.x + 14) / 85 + .02 * MN.noise(Vector((0, v.co.y * .8, 4))) for v in o.data.vertices]); ng, g, gi, go = gn_new(name); de = g.N.new("GeometryNodeDeleteGeometry"); cp = g.N.new("FunctionNodeCompare"); cp.data_type = "FLOAT"; cp.operation = "GREATER_THAN"; g.L(attr(g, "ord", "FLOAT"), cp.inputs[0]); g.L(g.val(lambda t: .62 * ease((t - t0) / d)), cp.inputs[1]); g.L(gi.outputs[0], de.inputs["Geometry"]); g.L(cp.outputs[0], de.inputs["Selection"]); g.L(de.outputs[0], go.inputs[0]); o.modifiers.new("run", "NODES").node_group = ng; o.modifiers.move(1, 0); return o
film("Glue 1", [(T_GLUE1 - .30, S_[4])], T_GLUE1 - .30, .8); film("Glue 2", [(T_GLUE2 - .45, S_[24])], T_GLUE2 - .45, 1.0)
def roller(wins, t0, d): e = empty("Roller"); a = cyl("Roller sleeve", 2.3, 7.6, (0, 0, 0), M_GL, 40, axis="Y"); hd = curve_obj("Roller handle", [(0, 3.9, 0), (0, 5.2, 0), (2.5, 5.2, 4), (2.5, 0, 6.5), (10, 0, 20)], .42, M_DKM); adopt(e, hd); a.parent = e; a.matrix_parent_inverse = Matrix.Identity(4); x_ = lambda t: -14 + 52 * ease((t - t0) / d); bake_loc(e, lambda t: (XL + x_(t), 0, ZT + 2.4)); bake_rot(a, lambda t: (0, x_(t) / 2.3, 0)); windows(e, wins)
roller([(T_GLUE1 - .30, S_[4])], T_GLUE1 - .30, .8); roller([(T_GLUE2 - .45, T_NEXT - .3)], T_GLUE2 - .45, 1.0)
# no glue: the upper lines slide off along the weak line
ML4 = printed("Upper lines", .022, None, 1.0, 1.0); up = beads("Upper lines", PL_, nL, nL + 3, HL, WLN * 1.04, ML4, 0); windows(up, [(S_[3], T_GLUE1 - .05), (S_[24], S_[25])]); lf = lambda t: 34 * ease((t - T_GLUE1 + .75) / .6) ** 1.5 if t < S_[4] else 0.0; sl = lambda t: ease((t - T_WEAK) / 1.0) if t >= S_[24] else 0.0; bake_loc(up, lambda t: (XL - .5 * sl(t), 2.5 * sl(t), .30 * math.sin(math.pi * sl(t)) - .25 * sl(t) + .12 + lf(t))); bake_rot(up, lambda t: (-.05 * sl(t), 0, .012 * sl(t))); burst("Crumbs", (XL - 8, -3.3, ZT), T_WEAK + .1, 160, .22, 14, g_=60, dur=1.1, box_=(7, .3, .1))
box("Table L", XL - 160, XL + 220, -120, 160, -2.0, -.05, M_MIR); windows(bpy.data.objects["Table L"], WL)
# the clock: hands run two hours
CK = empty("Clock"); bake_loc(CK, lambda t: (XL + (1.5 if t < S_[4] else -4.6), 11, ZT + 11.5)); RC = 6.4; q1 = cyl("Clock case", RC + .5, 1.2, (0, .7, 0), M_DKM, 72, axis="Y"); q2 = cyl("Clock face", RC, .2, (0, .02, 0), mat("Clock face", (.018, .024, .034), .35)[0], 72, axis="Y"); bm = bmesh.new()
for i in range(12): a = i * math.pi / 6; add_seg(bm, (math.sin(a) * RC * (.80 if i % 3 else .72), -.16, math.cos(a) * RC * (.80 if i % 3 else .72)), (math.sin(a) * RC * .92, -.16, math.cos(a) * RC * .92), .10 if i % 3 else .17, 8)
q3 = mesh_obj("Clock ticks", bm, emat("Clock ticks", (.85, .92, 1.0), 1.6)[0])
hrs = lambda t: 2 * ease((t - S_[2]) / (S_[3] - S_[2] - .15)) if t < S_[4] else (2 * clamp01((t - S_[20] + .3) / (S_[21] - S_[20])) if t < S_[21] else 2.35 * ease((t - S_[22] - .15) / (T_HARD - S_[22] - .2)))
M_AR, _b = emat("Clock arc", (1.0, .62, .14), 3.0); g = G(M_AR.node_tree); ov = g.val(lambda t: ease((hrs(t) - 1.98) / .06) if t >= S_[22] else 0.0); g.L(g.mixc(ov, (1.0, .58, .12), (1.0, .08, .03)), _b.inputs["Emission Color"])
AR = curve_obj("Clock arc", [(math.sin(a) * RC * .99, -.22, math.cos(a) * RC * .99) for a in [2.35 / 12 * 2 * math.pi * i / 60 for i in range(61)]], .26, M_AR); bake_scalar(AR.data, "bevel_factor_end", [max(.001, hrs(t) / 2.35) for t in TS])
def hand(ln, r_, m_, rev): e = empty("Hand", (0, -.3, 0)); bm = bmesh.new(); add_seg(bm, (0, 0, -ln * .15), (0, 0, ln), r_, 10); o = mesh_obj("Hand", bm, m_); adopt(e, o); bake_rot(e, lambda t: (0, hrs(t) * rev * 2 * math.pi, 0)); return e
h1 = hand(RC * .48, .22, M_AR, 1 / 12); h2 = hand(RC * .74, .13, emat("Minute hand", (.9, .95, 1.0), 2.2)[0], 1.0); q4 = cyl("Clock hub", .42, .5, (0, -.35, 0), M_STL, 24, axis="Y"); adopt(CK, q1, q2, q3, AR, h1, h2, q4); windows(CK, [(S_[2], S_[3]), (S_[20], S_[21]), (S_[22], S_[23])])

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
warm, cool, SUN = (1.0, .78, .52), (.46, .68, 1.0), (1.0, .50, .20)
for nm, loc, sz, en, rgb, tg, W_ in (("A key", (-15, -13, 11), 6, 7600, (1.0, .62, .34), (0, 3, 1), WA), ("A sky", (10, -16, 15), 12, 6200, cool, (0, 3, 1), WA), ("A rim", (13, 19, 10), 7, 6500, (1.0, .56, .28), (0, 3, 2), WA),
    ("W key", (XW - 2.4, -2.6, 3.1), 1.4, 250, warm, (XW + .4, .1, 1.0), WW), ("W fill", (XW + 2.2, -3.4, 2.0), 2.2, 150, cool, (XW + .6, .1, .9), WW), ("W rim", (XW + 2.4, 2.8, 2.7), 1.6, 300, SUN, (XW + .5, .1, 1.0), WW), ("W top", (XW - .3, .4, 3.4), .8, 45, (1, .95, .88), (XW + .5, .12, 1.1), WW),
    ("N key", (XN - 5.5, -7, 5), 3.5, 1500, (1.0, .62, .34), (XN + 2.4, 0, 1.8), WN), ("N fill", (XN + 7, -8, 5), 5, 1250, cool, (XN + 2.4, 0, 1.8), WN), ("N rim", (XN + 9, 9, 6), 4, 1100, (1.0, .56, .28), (XN + 2.4, 1, 2.4), WN), ("N in", (XN + 2.8, 3.2, 1.2), 1.2, 130, warm, (XN + 2.8, 2, 4), WN),
    ("T key", (XT - 13, -9, 9), 5, 7600, (1.0, .62, .34), (XT, 5, 0), WT), ("T fill", (XT + 12, -10, 13), 10, 5200, cool, (XT, 5, 0), WT), ("T rim", (XT + 6, 24, 9), 8, 9000, (1.0, .52, .24), (XT, 6, 0), WT),
    ("R key", (XR - 5, -5, 5.5), 2.5, 700, warm, (XR, 0, .5), WR), ("R fill", (XR + 5, -6, 4.5), 3, 460, cool, (XR, 0, .6), WR), ("R rim", (XR + 3, 6, 4), 3, 700, SUN, (XR, 0, .8), WR),
    ("L key", (XL - 42, -46, 48), 26, 80000, warm, (XL - 4, 0, 11), WL), ("L fill", (XL + 44, -60, 30), 40, 56000, cool, (XL, 0, 11), WL), ("L rim", (XL + 26, 60, 44), 34, 98000, SUN, (XL, 0, 12), WL)): _, d_ = area(nm, loc, sz, 0, rgb, tg); lit(d_, W_, en)
o_, d_ = plight("A nozzle lamp", (0, 0, 0), 0, (1.0, .84, .60), .08); lit(d_, WB1, 55); bake_loc(o_, lambda t: (nA(t)[0] - .25, nA(t)[1] - .25, zA(t) + .55))
for x, y in ((-2.7, 2.2), (2.6, 1.8), (.6, 5.2)): _, d_ = plight("A room lamp", (x, y, 2.2), 0, warm, .15); lit(d_, WB2, 130)
SPA, d_ = spot("Beam spot", (0, 0, 0), (0, 0, -1), 900, (1.0, .88, .68), 60, WB1, .12); bake_loc(SPA, lambda t: (nA(t)[0] - .8, nA(t)[1] - .3, zA(t) + 2.2)); bake_rot(SPA, lambda t: (0, -.32, 0))
spot("L torch", (XL - 24, 24, 52), (XL - 2, 0, ZT), 90000, (1.0, .86, .62), 32, WL, 1.0); spot("W torch", (XW + 1.3, 1.5, 3.2), (XW + .1, .1, 1.0), 260, (1.0, .84, .60), 30, WW, .05); _, d_ = plight("Gap lamp", (XW + .35, .121, .62), 0, (.25, .80, 1.0), .03); lit(d_, [(T_GAP - .2, S_[10])], 9, lambda t: seg_on(t, T_GAP - .2, S_[10], .3)); _, d_ = plight("Router lamp", (XR, -.1, 1.1), 0, (.25, .75, 1.0), .1); lit(d_, WR, 26)
for x in (1.2, 3.6): _, d_ = plight("N lamp", (XN + x, 3.0, 1.9), 0, warm, .15); lit(d_, WN, 120)
for o_ in scene.objects:
    if o_.type == "LIGHT": o_.visible_camera = False; o_.visible_volume_scatter = o_.name.startswith(("Beam spot", "L torch", "W torch", "A nozzle", "Router"))
wd = bpy.data.worlds.new("World"); scene.world = wd; wd.use_nodes = True; g = G(wd.node_tree); bgn = next(n for n in g.N if n.type == "BACKGROUND")
tc = g.N.new("ShaderNodeTexCoord"); x_ = g.N.new("ShaderNodeSeparateXYZ"); g.L(tc.outputs["Generated"], x_.inputs[0]); up_ = g.m("MULTIPLY", x_.outputs[2], 1.0, True); mp = g.N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1, 1, 3.4); g.L(tc.outputs["Generated"], mp.inputs["Vector"]); vm = g.N.new("ShaderNodeVectorMath"); g.L(mp.outputs[0], vm.inputs[0]); g.L(g.xyz(g.val(lambda t: t * .006), 0.0, 0.0), vm.inputs[1]); cl = g.mul(g.smooth(g.noise(vm.outputs[0], 2.3, 6.0, .6), .48, .76), g.smooth(up_, .02, .16), .75)
sk = g.ramp(up_, [(0.0, (.80, .34, .13)), (.05, (.52, .25, .17)), (.16, (.17, .14, .22)), (.40, (.030, .050, .11)), (1.0, (.006, .012, .034))]); cc = g.ramp(up_, [(0.0, (.90, .34, .14)), (.15, (.50, .20, .16)), (.45, (.10, .08, .13)), (1.0, (.02, .025, .05))]); st_ = g.ramp(up_, [(0.0, (.050, .062, .085)), (.14, (.022, .032, .052)), (.45, (.007, .012, .022)), (1.0, (.002, .004, .008))]); g.L(g.mixc(g.val(lambda t: 1.0 if inwin(t, WW + WL + WR) else 0.0), g.mixc(cl, sk, cc), st_), bgn.inputs["Color"]); bgn.inputs["Strength"].default_value = 1.0
if "--no-volume" not in ARGS:
    def haze(name, dims, dens, wins):
        V_ = box(name, *dims, None); mv = bpy.data.materials.new(name); mv.use_nodes = True; mv.node_tree.nodes.clear(); g = G(mv.node_tree); vs_ = g.N.new("ShaderNodeVolumeScatter"); vs_.inputs["Density"].default_value = dens; vs_.inputs["Anisotropy"].default_value = .4; o_ = g.N.new("ShaderNodeOutputMaterial"); g.L(vs_.outputs[0], o_.inputs["Volume"]); V_.data.materials.append(mv); V_.visible_shadow = False; windows(V_, wins)
    haze("Site air", (-9, 9, -6, 14, -.1, 8), .018, WB1); haze("Air W", (XW - 1.4, XW + 3.4, -1.2, 1.9, .01, 3.1), .05, WW); haze("Air L", (XL - 50, XL + 80, -26, 40, 0, 58), .0016, WL)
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
    (0.0, (-5.55, -2.4, 2.55), (-4.55, 1.6, 1.30), 32, "cut"), (S_[1] - .02, (-6.5, -3.4, 3.1), (-4.0, 2.2, 1.30), 32),
    (S_[1], (-9.5, -13.5, 5.8), (-1.2, 2.4, 2.0), 34, "cut"), (S_[2] - .02, (-8.0, -23.5, 7.4), (0, 1.6, 1.9), 34),
    (S_[2], (XL - 15, -44, ZT + 15), (XL + .5, 4, ZT + 6.0), 36, "cut"), (S_[3] - .02, (XL - 11, -36, ZT + 13), (XL + 1.0, 5, ZT + 7.5), 36),
    (S_[3], (XL - 30, -26, ZT + 13), (XL - 6, 0, ZT - 1.0), 36, "cut"), (S_[4] - .02, (XL - 27, -22, ZT + 12), (XL - 5, 0, ZT - .5), 36),
    (S_[4], (-6.8, -9.5, 3.6), (-1.0, 1.2, 1.9), 36, "cut"), (S_[5] - .02, (-6.2, -8.6, 3.4), (-1.0, 1.2, 1.9), 36),
    (S_[5], (-3.4, -21.5, 5.6), (0, 1.0, 1.9), 34, "cut"), (T_SQ - .02, (1.6, -25.5, 6.8), (0, 1.0, 1.9), 34),
    (T_SQ, (XL - 34, -33, ZT + 14), (XL - 2, 0, ZT + 5.0), 36, "cut"), (S_[6] - .02, (XL - 28, -27, ZT + 9), (XL + 2, 0, ZT + 4.0), 36),
    (S_[6], (XL - 27, -22, ZT + 7), (XL - 10, 0, ZT + 1.2), 36, "cut"), (S_[7] - .02, (XL - 24, -15, ZT + 5), (XL - 12, -1, ZT + .9), 36),
    (S_[7], (XW - 1.05, -1.55, 1.35), (XW + .28, .1, .98), 36, "cut"), (S_[8] - .02, (XW - .95, -1.30, 1.42), (XW + .26, .1, 1.02), 36),
    (S_[8], (XW - .85, -.95, 1.62), (XW + .22, .1, 1.08), 36, "cut"), (S_[9] - .02, (XW - .62, -.34, 1.80), (XW + .20, .12, 1.06), 36),
    (S_[9], (XW - .60, -.28, 1.80), (XW + .20, .12, 1.06), 36), (S_[10] - .02, (XW - .74, .02, 1.66), (XW + .16, .125, .98), 36),
    (S_[10], (XW - 1.05, -.95, 1.86), (XW + .34, .1, 1.10), 36, "cut"), (S_[11], (XW - .95, -.80, 1.84), (XW + .32, .1, 1.12), 36), (S_[12] - .02, (XW - .70, -.55, 1.72), (XW + .32, .1, 1.13), 36),
    (S_[12], (XW - .95, -.80, 1.62), (XW + .10, .11, .94), 36, "cut"), (S_[13], (XW - .92, -.52, 1.66), (XW + .08, .12, .98), 36), (S_[14] - .02, (XW - 1.02, -.34, 1.52), (XW + .06, .12, .90), 36),
    (S_[14], (XW - 1.00, -.62, 1.62), (XW + .14, .11, .92), 36, "cut"), (S_[15] - .02, (XW - .80, -.42, 1.62), (XW + .16, .12, 1.0), 36),
    (S_[15], (XN + .4, -6.6, 2.6), (XN + 2.75, 0, 1.95), 36, "cut"), (S_[16] - .02, (XN + 1.0, -5.6, 2.5), (XN + 2.75, 0, 2.05), 36),
    (S_[16], (XN - 2.4, -8.2, 2.9), (XN + 2.5, 1.2, 2.8), 34, "cut"), (S_[17] - .02, (XN - 3.0, -8.8, 3.9), (XN + 2.4, 1.2, 2.9), 34),
    (S_[17], (XN - 1.75, -1.15, 2.95), (XN + .10, .12, 2.18), 36, "cut"), (S_[18] - .02, (XN - 1.35, -.80, 2.90), (XN + .06, .12, 2.24), 36),
    (S_[18], (XT - 4.0, -6.6, 7.0), (XT - .4, 2.0, 0), 34, "cut"), (S_[19] - .02, (XT - 1.0, -8.2, 14.5), (XT, 4.2, 0), 34),
    (S_[19], (XR - 3.6, -7.8, 5.0), (XR + .05, -.95, .60), 34, "cut"), (S_[20] - .02, (XR - 2.2, -7.4, 4.0), (XR + .0, -1.1, .72), 34),
    (S_[20], (XL - 12, -40, ZT + 14), (XL + 1.0, 4, ZT + 6.8), 36, "cut"), (S_[21] - .02, (XL - 9, -36, ZT + 13), (XL + 1.2, 5, ZT + 7.2), 36),
    (S_[21], (XL - 30, -27, ZT + 11), (XL - 4, 0, ZT + 1.5), 36, "cut"), (S_[22] - .02, (XL - 25, -21, ZT + 8), (XL - 5, 0, ZT + .6), 36),
    (S_[22], (XL - 20, -40, ZT + 13), (XL + 0.0, 4, ZT + 5.6), 36, "cut"), (S_[23] - .02, (XL - 15, -33, ZT + 13), (XL + .2, 4, ZT + 5.0), 36),
    (S_[23], (XL - 31, -25, ZT + 13), (XL - 3, 0, ZT + 1.6), 36, "cut"), (S_[24] - .02, (XL - 28, -23, ZT + 10), (XL - 3, 0, ZT + 1.6), 36),
    (S_[24], (XL - 31, -24, ZT + 9), (XL - 6, 0, ZT + 1.0), 36, "cut"), (S_[25] - .02, (XL - 27, -21, ZT + 6.5), (XL - 7, -1, ZT + .6), 36),
    (S_[25], (-9.0, -15.0, 3.4), (.2, 3.0, 2.6), 34, "cut"), (DUR, (-11.0, -20.5, 5.2), (0, 3.0, 2.9), 34),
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
AP_ = {"gap": (XW, .12, 1.2)}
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
