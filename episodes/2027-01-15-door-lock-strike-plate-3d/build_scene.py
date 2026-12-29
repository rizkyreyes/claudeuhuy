# Your front door's weakest part (3d-141). Sets: A hallway + front door (x 0, 1 unit = 1 m), B lock cut open (60, 1 cm), C door frame cut open (120, 10 cm), D strike plate (180, 10 cm), F two screws (240, 2.5 cm).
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
random.seed(141)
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
B2, B3, B4, B5, B6, B7, B8, B9 = K("without") - .05, K("the", 4.4), K("and", 6.4), K("first"), K("behind"), K("turn"), K("but"), K("each")
B10, B11, B12, B13, B14, B15, B16, B17 = K("the", 23.4), K("all"), K("the", 29.6), K("when", 34), K("unlike"), K("so", 41.5), K("that", 45.2), K("its", 46.8)
B18, B19, B20, B21, B22, B23, B24, B25 = K("behind", 50), K("so", 52.6), K("the", 56.9), K("they", 60), K("now"), K("so", 67), K("if"), K("follow")
T_BUR = K("hard") + .12
T_HID, T_DRV, T_KEYH, T_PLUG, T_TURN, T_UNL, T_HOLD, T_CUT2, T_SPR, T_CANT = K("hidden"), K("screwdriver"), K("keyhole"), K("plug"), K("turn"), K("unlocks"), K("hold"), K("cut"), K("springs"), K("cant")
T_LIFT, T_EXACT, T_LINE, T_SPIN, T_WRONG, T_HIGH, T_LOW, T_NOTH = K("lifts"), K("exactly"), K("line"), K("spins"), K("wrong"), K("high"), K("low"), K("nothing")
T_REACH, T_INCH, T_SPRINGY, T_PUSH, T_BOLT2, T_GRAB, T_GAP = K("reaches"), K("inch"), K("springy"), K("push", 40), K("bolt", 43), K("grab"), K("gap")
T_KK, T_HOLDS, T_RIP, T_THREE, T_THRU, T_ACR, T_DEEP, T_KICK3, T_WHOLE = K("kicks"), K("holds"), K("rips"), K("three"), K("through"), K("across", 60), K("deep"), K("kick", 65), K("whole")
T_OUT, T_FING, T_SWAP = K("take"), K("finger"), K("swap")
SA = [(0, B3), (B25, DUR)]; SB = [(B5, B7), (B8, B13)]; SC = [(B3, B4), (B7, B8), (B13, B16), (B17, B20), (B21, B23)]; SD = [(B4, B5), (B16, B17), (B23, B24)]; SF = [(B20, B21), (B24, B25)]
WHOLE = [(B3, B4), (B19, B20)]; SECT = [(B7, B8), (B13, B16), (B17, B19), (B21, B23)]

# ---------- materials ----------
def coat(m_, w_=.6, r_=.05):
    try: bsdf_of(m_).inputs["Coat Weight"].default_value = w_; bsdf_of(m_).inputs["Coat Roughness"].default_value = r_
    except Exception: pass
def glow_by(m_, fn, rgb, gain): b = bsdf_of(m_); b.inputs["Emission Color"].default_value = (*rgb, 1); bake_socket(m_.node_tree, b.inputs["Emission Strength"], [gain * fn(t) for t in TS])
def turn_grain(m_, rot):
    for n in m_.node_tree.nodes:
        if n.type == "MAPPING": n.inputs["Rotation"].default_value = rot
M_FLR = pbr("wood_floor", 0.55, 0.0, "Polished floor", 0.8); fix_rough(M_FLR, 0.06, 0.16); coat(M_FLR)
M_WAL = pbr("painted_plaster_wall", 0.8, 0.05, "Hall wall", 0.9); grade(M_WAL, 0.45, 0.9, (0.62, 0.72, 0.74)); M_DRY, _b = mat("Drywall", (0.72, 0.72, 0.70), 0.85); M_CEI, _b = mat("Ceiling", (0.55, 0.56, 0.58), 0.9)
M_TRIM, _b = mat("Trim", (0.36, 0.39, 0.40), 0.35); M_TRD, _b = mat("Frame paint", (0.13, 0.185, 0.215), 0.42); M_DOOR, _b = mat("Door paint", (0.030, 0.150, 0.185), 0.42); noise_bump(M_DOOR, 40.0, 0.04); coat(M_DOOR, .15, .3)
M_LUM = pbr("rough_wood", 0.55, 0.0, "Framing lumber", 2.6); grade(M_LUM, 0.9, 1.15, (1.0, 0.80, 0.56)); M_JAMB = pbr("fine_grained_wood", 0.30, 0.0, "Jamb pine", 4.2); grade(M_JAMB, 0.5, 2.5, (1.0, .90, .72))
M_CORE = pbr("fine_grained_wood", 0.35, 0.05, "Door core", 3.0); grade(M_CORE, 0.25, 1.1, (.26, .62, .66)); M_RAW = pbr("rough_wood", 1.2, 0.0, "Raw split wood", 2.8); grade(M_RAW, 1.0, 1.35, (1.0, .74, .44)); M_PLY = pbr("plywood", 0.5, 0.1, "Sheathing", 0.8)
M_INS, _b = mat("Insulation", (0.80, 0.34, 0.40), 0.95); noise_bump(M_INS, 5.0, 0.9, ((0.62, 0.20, 0.27), (0.92, 0.50, 0.54)))
M_STL, _b = mat("Steel", (0.62, 0.66, 0.72), 0.30, .55); noise_bump(M_STL, 60.0, .03); M_BRS, _b = mat("Brass", (0.86, 0.55, 0.16), 0.30, .5); noise_bump(M_BRS, 50.0, .03); M_HOU, _b = mat("Lock body", (0.20, 0.22, 0.26), 0.34, 0.9); noise_bump(M_HOU, 30.0, .04)
M_NIK, _b = mat("Nickel", (0.62, 0.61, 0.58), 0.26, .6); M_DKM, _b = mat("Dark metal", (0.05, 0.055, 0.06), 0.35, 0.7); M_BLK, _b = mat("Hole", (0.004, 0.004, 0.005), 0.9); M_ZNC, _b = mat("Screw zinc", (0.80, 0.70, 0.48), 0.26, .75)
M_KEY, _b = mat("Key", (0.72, 0.76, 0.82), 0.28, .45); noise_bump(M_KEY, 70.0, .03); M_KPN, _b = mat("Key pins", (0.95, 0.36, 0.10), 0.25, 0.85); M_DPN, _b = mat("Driver pins", (0.22, 0.52, 0.95), 0.25, 0.85)
M_BCK, _b = mat("Backdrop", (.030, .050, .085), .9); M_MIR, _b = mat("Polished black", (.012, .016, .024), .10); coat(M_MIR, 1.0, .03)
M_LAMP, _b = emat("Lamp shade", (1.0, 0.62, 0.26), 4.5); M_LEAF, _b = mat("Leaves", (0.035, 0.09, 0.05), 0.85); M_GRASS = pbr("leafy_grass", 0.5, 0.0, "Lawn", 1.0); M_CARP = pbr("dirty_carpet", 1.0, 0.0, "Rug", 0.8); grade(M_CARP, 0.6, 0.9, (.95, .55, .40)); M_OAK = pbr("fine_grained_wood", 1.2, 0.0, "Oak", 0.9)
M_DUST, _b = mat("Wood dust", (0.85, 0.62, 0.36), 0.9); _b.inputs["Emission Color"].default_value = (1, .7, .35, 1); _b.inputs["Emission Strength"].default_value = 0.25
M_HAN, _b = mat("Driver handle", (0.85, 0.12, 0.03), 0.22); coat(M_HAN, .8, .05)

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
        windows(o, [(ta, te)]); bake_scale(o, lambda t: (lambda s: (s, s, s))(size * (0.06 + 0.94 * (1 - (1 - clamp01((t - ta) / dur)) ** 2.4)))); no_diffuse(o)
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
    k = g.mul(attr(g, "sz", "FLOAT"), g.smooth(u, dur * .6, dur, 1.0, 0.0)); g.L(g.xyz(k, k, k), io.inputs["Scale"]); g.L(io.outputs[0], go.inputs[0]); o.modifiers.new("burst", "NODES").node_group = ng; windows(o, [(t0, t0 + dur)])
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
def screw(name, L_, r0, m_, sc=1.0):
    """wood screw along +x, head at 0: countersunk Phillips head, real helical thread, pointed tip"""
    bm = bmesh.new(); seg = 20; pitch = r0 * 1.35; n = int(L_ / pitch * 10); rows = []
    for i in range(n + 1):
        x = L_ * i / n; tip = clamp01((L_ - x) / (r0 * 3.2)); core = r0 * .62 * tip ** .8; row = []
        for k in range(seg):
            a = 2 * math.pi * k / seg; fr = (x / pitch - k / seg) % 1.0; h = max(0.0, 1 - abs(fr - .5) / .24) * r0 * .42 * tip * ease((x - r0 * 1.2) / r0); q = max(1e-4, core + h)
            row.append(bm.verts.new((x, q * math.cos(a), q * math.sin(a))))
        rows.append(row)
    for i in range(n):
        for k in range(seg): bm.faces.new((rows[i][k], rows[i][(k + 1) % seg], rows[i + 1][(k + 1) % seg], rows[i + 1][k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); add_cyl(bm, r0 * 2.0, r0 * .35, (r0 * .02, 0, 0), 32, axis="X"); add_cyl(bm, r0 * 2.0, r0 * 1.3, (r0 * .84, 0, 0), 32, r2=r0 * .62, axis="X")
    o = smooth(mesh_obj(name, bm, [m_, M_BLK])); cr = bmesh.new(); 
    for a in (0, 1): add_box(cr, -r0 * .19, -r0 * .155, *((-r0 * 1.1, r0 * 1.1, -r0 * .24, r0 * .24) if a else (-r0 * .24, r0 * .24, -r0 * 1.1, r0 * 1.1)))
    x_ = mesh_obj(name + " cross", cr, M_BLK); adopt(o, x_); return o

# =====================================================================================================
# SET A: the hallway and the front door (metres), camera on -y (inside)
# =====================================================================================================
HX = 1.10; DW, DH, LZ = .455, 2.03, 1.10
boxes("A floor", [(-HX, HX, -5.5, .14, -.05, 0)], M_FLR); boxes("A wall", [(-HX, -DW - .03, 0, .14, 0, 2.6), (DW + .11, HX, 0, .14, 0, 2.6), (-DW - .03, DW + .11, 0, .14, DH + .03, 2.6)], M_WAL)
boxes("A sides", [(-HX - .1, -HX, -5.5, .14, 0, 2.6), (HX, HX + .1, -5.5, .14, 0, 2.6)], M_WAL); boxes("A ceiling", [(-HX, HX, -5.5, .14, 2.6, 2.65)], M_CEI)
CH0, CH1 = LZ - .24, LZ + .27
boxes("A jamb", [(-DW - .03, -DW - .005, -.005, .14, 0, DH + .03), (-DW - .03, DW + .03, -.005, .14, DH + .005, DH + .03), (DW + .006, DW + .03, -.005, .14, 0, CH0), (DW + .006, DW + .03, -.005, .14, CH1, DH + .03), (DW + .006, DW + .03, .075, .14, CH0, CH1)], M_TRIM)
boxes("A casing", [(-DW - .12, -DW - .02, -.022, 0, 0, DH + .12), (-DW - .02, DW + .02, -.022, 0, DH + .02, DH + .12), (DW + .02, DW + .12, -.022, 0, 0, CH0), (DW + .02, DW + .12, -.022, 0, CH1, DH + .12)], M_TRIM, .005)
o = boxes("A frame piece", [(DW + .006, DW + .03, -.005, .075, CH0, CH1), (DW + .02, DW + .12, -.022, 0, CH0, CH1)], M_TRIM); windows(o, [(0, T_BUR), (B25, DUR)])
R_ = random.Random(5); o = boxes("A raw wood", [(DW + .031, DW + .11, .01, .10, CH0, CH1)], M_RAW); windows(o, [(T_BUR, B3)])
bm = bmesh.new()
for e_, s_ in ((CH0, 1), (CH1, -1)):
    for i in range(16): x = DW + .012 + .10 * (i + .5) / 16; bmesh.ops.create_cone(bm, cap_ends=True, segments=4, radius1=.0055, radius2=.0006, depth=(d_ := R_.uniform(.03, .13)), matrix=Matrix.Translation((x, -.012 + R_.uniform(-.006, .012), e_ + s_ * d_ * .5)) @ (Matrix.Rotation(math.pi, 4, "X") if s_ < 0 else Matrix.Identity(4)))
o = mesh_obj("A splinters", bm, M_RAW); windows(o, [(T_BUR, B3)])
boxes("A baseboard", [(-HX, -DW - .12, -.018, 0, 0, .13), (DW + .12, HX, -.018, 0, 0, .13), (-HX, -HX + .018, -5.5, 0, 0, .13), (HX - .018, HX, -5.5, 0, 0, .13)], M_TRIM, .004)
AD = empty("A hinge", (-DW, 0, 0)); dl = 2 * DW
slab = boxes("A door", [(0, dl, .0, .044, .008, DH)], M_DOOR, .003); pan = boxes("A panels", [(a, b, -.009, .0, z0, z1) for a, b in ((.11, .40), (.51, .80)) for z0, z1 in ((.20, .78), (1.28, 1.86))], M_DOOR, .008)
kx = dl - .062; hw_ = [cyl("A rose", .034, .014, (kx, -.007, LZ), M_NIK, 48, axis="Y"), box("A thumbturn", kx - .007, kx + .007, -.034, -.012, LZ - .022, LZ + .022, M_NIK, bevel=.003), cyl("A knob rose", .032, .012, (kx, -.006, LZ - .14), M_NIK, 48, axis="Y"), sphere("A knob", .029, M_NIK, (kx, -.055, LZ - .14), 4), cyl("A knob neck", .011, .05, (kx, -.03, LZ - .14), M_NIK, 24, axis="Y"),
       box("A bolt", dl - .02, dl + .0255, .010, .034, LZ - .0125, LZ + .0125, M_STL, bevel=.004), box("A bolt plate", dl - .001, dl + .002, .008, .036, LZ - .029, LZ + .029, M_NIK, bevel=.0008), box("A latch plate", dl - .001, dl + .002, .008, .036, LZ - .169, LZ - .111, M_NIK, bevel=.0008), box("A latch", dl - .01, dl + .012, .014, .030, LZ - .148, LZ - .132, M_STL, bevel=.003)]
bz = [box(f"A strip {i}", dl - .0005, dl + .0008, .001, .043, .01, DH, M_DOOR) for i in range(1)]; adopt(AD, slab, pan, *hw_, *bz)
T_LAST = K("hidden", 72)
def adoor(t):
    if t >= B25: return -.010 * math.exp(-(t - T_LAST) * 7) * abs(math.sin((t - T_LAST) * 38)) if t > T_LAST else 0.0
    q = t - T_BUR
    if q < 0: return -.0015 * math.sin(t * 60) * (t > T_BUR - .12)
    return -(math.radians(84) * (1 - (1 - clamp01(q / .42)) ** 2.2) - math.radians(7) * ease((q - .42) / .5) + math.radians(1.5) * math.exp(-q * 2.5) * math.sin(q * 22))
bake_rot(AD, lambda t: (0, 0, adoor(t)))
burst("A dust", (DW, -.02, LZ), T_BUR, 160, .007, 1.7, 3.5, 1.7, (-.2, -1.1, .1), None, (.03, .02, .2)); burst("A slivers", (DW + .02, -.03, LZ), T_BUR, 46, .035, 2.1, 5.0, 1.5, (-.25, -1.0, .15), SLV, (.04, .02, .2)); ring("A kick", (kx - DW, -.05, LZ - .1), T_BUR, .95, GOLD, gain=6)
ring("A bolt ring", (-.225, -.95, LZ), K("lock", 3.5), .11, GOLD, n=2, gain=6)
boxes("A table", [(.74, 1.09, -1.45, -.30, .74, .775), (.76, .79, -1.4, -1.37, 0, .74), (.76, .79, -.38, -.35, 0, .74), (1.05, 1.08, -1.4, -1.37, 0, .74), (1.05, 1.08, -.38, -.35, 0, .74)], M_OAK, .004); cyl("A lamp foot", .05, .02, (.90, -.60, .785), M_BRS, 40); cyl("A lamp stem", .012, .26, (.90, -.60, .92), M_BRS); cyl("A shade", .13, .19, (.90, -.60, 1.13), M_LAMP, 48, r2=.085)
boxes("A rug", [(-.62, .62, -2.7, -1.05, 0, .012)], M_CARP, .004); boxes("A frames", [(-HX, -HX + .025, y - .22, y + .22, 1.25, 1.85) for y in (-.75, -1.55, -2.35)], M_OAK, .005); boxes("A prints", [(-HX + .024, -HX + .028, y - .17, y + .17, 1.31, 1.79) for y in (-.75, -1.55, -2.35)], M_DRY)
boxes("A porch", [(-3, 3, .14, 2.4, -.16, -.03)], M_CORE); boxes("A yard", [(-30, 30, 2.4, 60, -.5, -.4)], M_GRASS); GRS = src(prism_xz("Blade", [(-.008, 0), (.008, 0), (.002, .16)], 0, .001, M_GRASS)); GP = [(random.uniform(-4, 4), random.uniform(2.5, 9), -.4) for _ in range(4200)]; instances("Grass blades", GP, GRS, [(random.gauss(0, .3), random.gauss(0, .3), random.random() * 3) for _ in GP], [(1, 1, random.uniform(.7, 1.8)) for _ in GP])
TREE = src(sphere("Leaf clump", .5, M_LEAF, sub=3, lump=.55)); TP = []
for tx, ty, th in ((-9, 24, 6), (9, 25, 6), (-5.2, 32, 6), (4.6, 34, 6), (-.6, 40, 6), (-13, 36, 7), (12, 38, 7), (2.2, 46, 7), (-3.4, 48, 7)): cyl("Trunk", .14, th * .6, (tx, ty, th * .3), M_LUM, 10); TP += [(tx + R_.gauss(0, .8), ty + R_.gauss(0, .7), th * .7 + R_.gauss(0, .9)) for _ in range(26)]
instances("Tree crowns", TP, TREE, [(R_.random() * 6, R_.random() * 6, 0) for _ in TP], [(R_.uniform(.9, 1.9),) * 3 for _ in TP])
M_STR, _b = emat("Far windows", (1.0, .66, .30), 7.0); WNL = src(box("Far window", -.16, .16, -.02, .02, -.22, .22, M_STR)); instances("Far houses", [(x + dx, 29.5, 1.4 + dz) for x in (-6.6, -2.5, 1.7, 6.0) for dx, dz in ((0, 0), (.9, 0), (.45, 1.9))], WNL)
M_XSC, _b = emat("Screw glow", GOLD, 0); glow_by(M_XSC, lambda t: ease((t - B25 - .2) / .6) * (.8 + .5 * (math.exp(-(t - T_LAST) * 4) if t > T_LAST else 0)), (1.0, .66, .20), 5.0)
for i, z in enumerate((LZ + .025, LZ - .025, LZ + .115, LZ - .115)): o = screw(f"A glow screw {i}", .076 * 1.6, .0046, M_XSC); o.location = (DW + .008, -.030, z); windows(o, [(B25 + .15, DUR)]); no_diffuse(o)
ring("A last kick", (kx - DW, -.06, LZ), T_LAST, .55, GOLD, gain=6)

# =====================================================================================================
# SET B (x = 60): the lock, cut in half on y = 0 (1 unit = 1 cm); key comes in from -x
# =====================================================================================================
BX = 60.0; PX = [-1.0, -.5, 0.0, .5, 1.0]; RP, ZT, RC, REST, LD = .64, 2.06, .165, -.10, .55
CUT = [.10, .30, .04, .22, .14]; BAD = [.10, .30, .23, .22, -.02]; LK = [RP - c_ for c_ in CUT]
def profile(u, cuts):
    h = .40
    for x_, c_ in zip(PX, cuts): h = min(h, c_ + max(0.0, abs(u - x_) - .07) * 1.05)
    return min(h, -.16 + max(0.0, 1.66 - u) * 1.15)
half = lambda: box("half", -9, 9, -9, 0.0, -9, 9, None)
hou = carve(cyl("Lock housing", 1.04, 3.0, (0, 0, 0), M_HOU, 96, axis="X"), [box("tower", -1.5, 1.5, -.44, .44, 0, 2.36, None)], "UNION")
carve(hou, [cyl("bore", RP + .012, 4, (0, 0, 0), None, 96, axis="X")] + [cyl("ch", RC + .012, ZT - .2, (x_, 0, .2 + (ZT - .2) / 2), None, 40) for x_ in PX] + [half()])
plg = carve(cyl("Plug", RP, 3.02, (-.01, 0, 0), M_BRS, 96, axis="X"), [box("slot", -3, 3, -.075, .075, -.9, .30, None)] + [cyl("ch", RC + .012, 1.0, (x_, 0, REST - .04 + .5), None, 40) for x_ in PX] + [half()])
ros = carve(cyl("Lock face", 1.62, .30, (-1.66, 0, 0), M_NIK, 96, axis="X"), [cyl("bore", RP + .015, 4, (0, 0, 0), None, 96, axis="X"), half()])
COV = empty("Front half", (BX, 0, 0)); PLUG = empty("Plug turn", (BX, 0, 0))
for o in (hou, ros): o.location.x = BX
def mirror(o, nm): q = bpy.data.objects.new(nm, o.data); CL.objects.link(q); q.scale = (1, -1, 1); q.parent = COV; return q
mv = [mirror(hou, "Front housing"), mirror(ros, "Front face"), mirror(plg, "Front plug")]; bake_loc(COV, lambda t: (BX, -7.0 * ease((t - T_KEYH - .1) / .75) ** 1.4, 0)); windows(COV, [(B5, T_KEYH + .9)]); adopt(PLUG, plg)
def keymesh(nm, cuts):
    """blade made of vertical strips, so the bitting is exact"""
    N_ = 190; X_ = [-1.62 + 3.25 * i / N_ for i in range(N_ + 1)]; bm = bmesh.new()
    R4 = [[bm.verts.new(v) for v in ((x, -.058, -.42), (x, -.058, max(-.41, profile(x, cuts))), (x, .058, max(-.41, profile(x, cuts))), (x, .058, -.42))] for x in X_]
    for a, b in zip(R4[:-1], R4[1:]):
        for k in range(4): bm.faces.new((a[k], a[(k + 1) % 4], b[(k + 1) % 4], b[k]))
    bm.faces.new(R4[0]); bm.faces.new(R4[-1][::-1]); add_box(bm, -2.1, -1.6, -.058, .058, -.42, .40); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); o = mesh_obj(nm, bm, M_KEY)
    bow = carve(cyl(nm + " bow", .98, .16, (-2.95, 0, -.01), M_KEY, 72, axis="Y"), [cyl("eye", .30, 1, (-3.42, 0, -.01), None, 40, axis="Y")]); adopt(o, bow); gr = boxes(nm + " groove", [(-1.6, 1.25, -.0605, -.057, -.26, -.18)], M_DKM); adopt(o, gr); return o
KEY1, KEY2 = keymesh("Right key", CUT), keymesh("Wrong key", BAD); adopt(PLUG, KEY1, KEY2)
IN1 = lambda t: -5.2 * (1 - ease((t - B10 + .1) / (T_LIFT + .75 - B10))); IN2 = lambda t: -5.2 * (1 - ease((t - B12 + .15) / (K("leaves") + .1 - B12)))
bake_loc(KEY1, lambda t: (IN1(t), 0, 0)); bake_loc(KEY2, lambda t: (IN2(t), 0, 0)); windows(KEY1, [(B10, B12)]); windows(KEY2, [(B12, B13)])
def kh(i, t):
    if B10 <= t < B12: return max(REST, profile(PX[i] - IN1(t), CUT))
    if B12 <= t < B13: return max(REST, profile(PX[i] - IN2(t), BAD))
    return REST + .012 * math.exp(-(t - T_SPR) * 6) * abs(math.sin((t - T_SPR) * 30)) if T_SPR < t < B10 else REST
turn = lambda t: (.045 * math.sin((t - T_HOLD) * 22) * math.exp(-(t - T_HOLD) * 2.0) if T_HOLD <= t < B9 else 0) + (.04 * math.sin((t - T_CANT) * 24) * math.exp(-(t - T_CANT) * 3) if T_CANT <= t < B10 else 0) + (1.30 * ease((t - T_SPIN + .1) / 1.05) if B11 <= t < B12 else 0) + (.04 * math.sin((t - T_NOTH) * 24) * math.exp(-(t - T_NOTH) * 2.2) if T_NOTH <= t < B13 else 0)
bake_rot(PLUG, lambda t: (turn(t), 0, 0))
M_KP3, M_DP5 = M_KPN.copy(), M_DPN.copy(); glow_by(M_KP3, lambda t: ease((t - T_HIGH) / .2) * (.7 + .3 * math.sin(t * 12)) if T_HIGH <= t < B13 else 0, (1.0, .10, .03), 6.0); glow_by(M_DP5, lambda t: ease((t - T_LOW) / .2) * (.7 + .3 * math.sin(t * 12)) if T_LOW <= t < B13 else 0, (1.0, .10, .03), 6.0)
glow_by(M_DPN, lambda t: .5 + .3 * math.sin((t - B8) * 7) if B8 <= t < B9 else (1.0 * ease((t - T_CANT + .3) / .3) if T_CANT - .3 <= t < B10 else 0), (.10, .38, 1.0), .7)
hel = lambda L_, turns, r_: [(r_ * math.cos(2 * math.pi * turns * i / 150), r_ * math.sin(2 * math.pi * turns * i / 150), L_ * i / 150) for i in range(151)]
SPR0 = None; ZD = lambda i, t: max(RP if B11 <= t < B12 and turn(t) > .02 else -9, kh(i, t) + LK[i])
for i, x_ in enumerate(PX):
    L_ = LK[i]; bm = bmesh.new(); add_cyl(bm, RC, L_ - .10, (0, 0, .10 + (L_ - .10) / 2), 40); add_cyl(bm, .05, .10, (0, 0, .05), 40, r2=RC); kp = smooth(mesh_obj(f"Key pin {i}", bm, M_KP3 if i == 2 else M_KPN)); md = bevel_mod(kp, .012, 2); adopt(PLUG, kp); bake_loc(kp, lambda t, i=i, x_=x_: (x_, 0, kh(i, t)))
    dp = smooth(cyl(f"Driver pin {i}", RC, LD, (0, 0, LD / 2), M_DP5 if i == 4 else M_DPN, 40)); bevel_mod(dp, .014, 2); bake_loc(dp, lambda t, i=i, x_=x_: (BX + x_, 0, ZD(i, t)))
    sp = curve_obj(f"Spring {i}", hel(1.0, 9, .115), .020, M_STL); sp.data.bevel_resolution = 3; bake_loc(sp, lambda t, i=i, x_=x_: (BX + x_, 0, ZD(i, t) + LD)); bake_scale(sp, lambda t, i=i: (1, 1, max(.2, ZT - ZD(i, t) - LD)))
for o in list(bpy.data.objects):
    if o.type == "MESH" and any(p_.use_smooth for p_ in o.data.polygons[:1]) and o.name.startswith(("Key pin", "Driver pin")): 
        try: o.data.set_sharp_from_angle(angle=math.radians(40))
        except Exception: pass
M_SHR, _b = emat("Shear line", GOLD, 0); glow_by(M_SHR, lambda t: (.8 if T_CUT2 <= t < B10 else 1.0 if T_EXACT <= t < T_SPIN + .1 else 0.8 if T_WRONG + .8 <= t < B13 else 0), (1.0, .70, .20), 3.2)
o = boxes("Shear line", [(BX - 1.5, BX + 1.5, -.19, -.178, RP - .006, RP + .010)], M_SHR); windows(o, [(T_CUT2, B10), (T_EXACT, T_SPIN + .1), (T_WRONG + .8, B13)]); no_diffuse(o)
ring("Line up", (BX, -.3, RP), T_LINE, 1.7, GOLD, gain=6); ring("Too high", (BX, -.3, RP + .06), T_HIGH, .55, RED, n=2, gain=8); ring("Too low", (BX + 1.0, -.3, RP - .06), T_LOW, .55, RED, n=2, gain=8); ring("Hold", (BX, -.3, RP), T_HOLD, 1.3, CYAN, n=2, gain=4)
boxes("B table", [(BX - 14, BX + 14, -7, 9, -1.85, -1.80)], M_MIR); boxes("B back", [(BX - 16, BX + 16, 8, 8.1, -2, 16)], M_BCK)

# =====================================================================================================
# SET C (x = 120): door, frame board, gap, studs (1 unit = 10 cm); camera on -y (inside the house)
# =====================================================================================================
CX = 120.0; LAT = -1.40; DG = empty("Door swing", (CX - 9, 0, 0)); Dx = lambda *b_: (b_[0] + 9, b_[1] + 9, *b_[2:])
def disp(t):
    if B19 <= t < B20:
        q = t - T_KK; r_ = t - T_RIP
        if q < 0: return 0.0
        a = .05 * ease(q / .05) + .035 * ease((t - T_HOLDS) / .3) + .05 * math.exp(-q * 5) * math.sin(q * 46)
        return a if r_ < 0 else a + 2.9 * (1 - (1 - clamp01(r_ / 1.15)) ** 2.4)
    if B22 <= t < B23: q = t - T_KICK3; return .045 * math.exp(-q * 5) * math.sin(q * 48) if q > 0 else 0.0
    return 0.0
bake_rot(DG, lambda t: (0, 0, -math.asin(disp(t) / 9)))
hole = lambda nm, z: box(nm, -.02, .40, -.13, .13, z - .165, z + .165, None)
dbk = carve(boxes("Door core", [Dx(-6, -.03, 0, .22, -9, 9)], M_CORE), [cyl("bore", .27, 1, (9 - .60, 0, 0), None, 64, axis="Y"), cyl("bore2", .27, 1, (9 - .60, 0, LAT), None, 64, axis="Y"), box("chan", 9 - .8, 9.1, -.1, .1, -.14, .14, None), box("chan2", 9 - 1.1, 9.1, -.09, .09, LAT - .11, LAT + .11, None)])
dfr = boxes("Door face", [Dx(-6, -.03, -.22, .22, -9, 9)], M_DOOR); edg = boxes("Door edge skin", [Dx(-6, -.03, .19, .222, -9, 9)], M_DOOR)
wh = [dfr, cyl("C rose", .34, .10, (9 - .60, -.27, 0), M_NIK, 64, axis="Y"), box("C thumbturn", 9 - .66, 9 - .54, -.52, -.30, -.22, .22, M_NIK, bevel=.03), cyl("C knob rose", .32, .08, (9 - .60, -.26, LAT), M_NIK, 64, axis="Y"), sphere("C knob", .29, M_NIK, (9 - .60, -.70, LAT), 4), cyl("C neck", .11, .5, (9 - .60, -.4, LAT), M_NIK, 32, axis="Y")]
for o in wh: windows(o, WHOLE)
BOLT = empty("Bolt slide", (9, 0, 0)); ret = lambda t: ease((t - T_UNL + .25) / .55) if B7 <= t < B8 else (1 - ease((t - T_REACH + .15) / .6) if B13 <= t < B14 else 0.0)
bake_loc(BOLT, lambda t: (9 - .27 * ret(t) - (.008 * math.sin((t - T_PUSH) * 40) * math.exp(-(t - T_PUSH) * 5) if T_PUSH <= t < B15 else 0), 0, 0)); bl_ = [box("Deadbolt", -.46, .254, -.085, .085, -.125, .125, M_STL, bevel=.030), box("Bolt tail", -.56, -.45, -.03, .03, -.05, .05, M_STL, bevel=.01), box("Bolt pin", .252, .2545, -.04, .04, -.04, .04, M_DKM)]; adopt(BOLT, *bl_[:2]); bpy.data.objects.remove(bl_[2])
CYL = empty("Cam", (9 - .60, 0, 0)); adopt(CYL, cyl("Cam plug", .135, .30, (0, .0, 0), M_BRS, 48, axis="Y"), box("Cam arm", -.030, .030, -.175, -.145, -.02, .20, M_BRS, bevel=.008), box("Cam slot", -.012, .012, -.153, -.1495, -.10, .10, M_DKM)); bake_rot(CYL, lambda t: (0, -1.35 * ret(t) + .45, 0)); cz = [cyl("Cam body", .245, .22, (9 - .60, .10, 0), M_HOU, 64, axis="Y")]
LTC = empty("Latch slide", (9, 0, LAT)); lp = lambda t: .135 * (ease((t - T_SPRINGY + .15) / .3) - ease((t - T_SPRINGY - .45) / .16)) if B14 <= t < B15 else 0.0
bake_loc(LTC, lambda t: (9 - lp(t), 0, LAT)); bm = bmesh.new(); pol = [(-.52, -.07), (.0, -.07), (.135, .07), (-.52, .07)]; A = [bm.verts.new((x, y, -.09)) for x, y in pol]; Bv = [bm.verts.new((x, y, .09)) for x, y in pol]; bm.faces.new(A[::-1]); bm.faces.new(Bv); [bm.faces.new((A[i], A[(i + 1) % 4], Bv[(i + 1) % 4], Bv[i])) for i in range(4)]; lt = mesh_obj("Latch", bm, M_BRS); bevel_mod(lt, .012, 2); adopt(LTC, lt)
sp = curve_obj("Latch spring", [(p_[2], p_[0], p_[1]) for p_ in hel(1.0, 8, .062)], .012, M_STL); bake_loc(sp, lambda t: (9 - 1.02, 0, LAT)); bake_scale(sp, lambda t: (.50 - lp(t), 1, 1)); adopt(DG, dbk, edg, *wh, BOLT, CYL, *cz, LTC, sp); windows(dbk, SECT)
for o in (CYL, cz[0], LTC, sp): windows(o, SECT)
# frame board (jamb): section half, and the whole board that breaks
M_JMB2 = M_JAMB.copy(); glow_by(M_JMB2, lambda t: (ease((t - T_HID) / .3) * .55 if t < B4 else 0) + (.55 * ease((t - T_BOLT2) / .3) if B15 <= t < B16 else 0) + (.35 * ease((t - T_GRAB) / .3) if B17 <= t < B18 else 0) + (.45 * ease((t - T_KK) / .4) * (1 - ease((t - T_RIP) / .5)) if B19 <= t < B20 else 0), (1.0, .10, .02), 1.0)
sj = carve(boxes("Jamb section", [(.02, .21, 0, .90, -9, 9)], M_JMB2), [hole("h1", 0), hole("h2", LAT)]); sj.location.x = CX; windows(sj, SECT); stp = boxes("Door stop", [(CX - .12, CX + .02, .23, .62, -9, 9)], M_JAMB)
R_ = random.Random(12); ZT_ = [(.02 + .19 * i / 7, .82 + (.20 if i % 2 else -.10) + R_.uniform(-.05, .05)) for i in range(8)]; ZB_ = [(.02 + .19 * i / 7, -.86 + (.20 if i % 2 else -.10) + R_.uniform(-.05, .05)) for i in range(8)]; Xc = lambda L_: [(CX + x, z) for x, z in L_]
jt = [prism_xz("Jamb top", Xc(ZT_ + [(.21, 9), (.02, 9)]), -.24, .90, M_JAMB), prism_xz("Jamb low", Xc(ZB_ + [(.21, -9), (.02, -9)]), -.24, .90, M_JAMB), boxes("Jamb behind", [(CX + .02, CX + .21, .30, .90, -.8, .8)], M_RAW)]
CHK = empty("Ripped piece", (CX, 0, 0)); chk = carve(prism_xz("Jamb piece", ZT_ + ZB_[::-1], -.24, .30, M_JMB2), [hole("h3", 0)]); adopt(CHK, chk)
def chunk(t):
    r_ = t - T_RIP; d_ = disp(t) if B19 <= t < B20 else 0.0
    return (.06 * ease(r_ / .2) + .30 * max(0, r_) , -d_ * (1.0 if r_ < 0 else 1.0) - .10 * max(0, r_), -.55 * max(0, r_) ** 2)
bake_loc(CHK, lambda t: (CX + chunk(t)[0], chunk(t)[1], chunk(t)[2])); bake_rot(CHK, lambda t: (.5 * max(0, t - T_RIP) if B19 <= t < B20 else 0, .28 * max(0, t - T_RIP) if B19 <= t < B20 else 0, -.7 * ease((t - T_RIP) / 1.2) if B19 <= t < B20 else 0))
def strike(nm, z, y0):
    S_ = [(0, .022, y0, .15, z + .165, z + .36), (0, .022, y0, .15, z - .36, z - .165), (0, .022, .128, .15, z - .17, z + .17)] + ([(0, .022, y0, y0 + .022, z - .17, z + .17)] if y0 < 0 else []); return boxes(nm, S_, M_NIK, .006)
s1, s2 = strike("Strike section", 0, 0), strike("Latch strike section", LAT, 0)
for o in (s1, s2): o.location.x = CX - .002; windows(o, SECT)
s3, s4 = strike("Strike whole", 0, -.15), strike("Latch strike whole", LAT, -.15); adopt(CHK, s3); s4.location.x = CX; windows(s4, WHOLE)
SH = [screw(f"Short screw {i}", .19, .024, M_ZNC) for i in range(4)]
for o, z in zip(SH[:2], (.265, -.265)): o.location = (CX + .012, 0, z); windows(o, [(B7, B8), (B13, B16), (B17, B19)])
for o, z in zip(SH[2:], (.265, -.265)): adopt(CHK, o); o.location = (.012, 0, z)
for o in jt: windows(o, WHOLE)
windows(CHK, WHOLE)
# the rest of the wall
M_STU = pbr("rough_wood", 0.55, 0.0, "Studs", 2.6); grade(M_STU, 0.9, 1.15, (1.0, 0.76, 0.50)); g = G(M_STU.node_tree); b = bsdf_of(M_STU); tc = g.N.new("ShaderNodeTexCoord"); sx_ = g.N.new("ShaderNodeSeparateXYZ"); g.L(tc.outputs["Object"], sx_.inputs[0]); fr_ = g.val(lambda t: -.6 + (.9 * ease((t - T_DEEP) / .6) + 5.2 * ease((t - T_KICK3) / 1.3) if B21 <= t < B23 else 0)); b.inputs["Emission Color"].default_value = (1.0, .46, .06, 1); g.L(g.mul(g.smooth(g.sub(fr_, g.m("ABSOLUTE", sx_.outputs[2])), 0.0, .5), .42), b.inputs["Emission Strength"])
boxes("Trimmer stud", [(CX + .34, CX + .715, 0, .65, -9, 9)], M_STU, .012); boxes("King stud", [(CX + .725, CX + 1.10, 0, .65, -9, 9)], M_STU, .012); o = boxes("Stud fronts", [(CX + .34, CX + .715, -.24, .01, -9, 9), (CX + .725, CX + 1.10, -.24, .01, -9, 9)], M_STU, .012); windows(o, WHOLE)
boxes("C batt", [(CX + 1.10, CX + 5, .03, .65, -9, 9)], M_INS); boxes("C sheathing", [(CX + .02, CX + 6, .65, .78, -9, 9)], M_PLY); boxes("C drywall", [(CX + 1.62, CX + 6, -.37, -.24, -9, 9)], M_DRY); boxes("C drywall paint", [(CX + 1.62, CX + 6, -.375, -.37, -9, 9)], M_WAL)
boxes("C far stud", [(CX + 4.4, CX + 4.8, -.24, .65, -9, 9)], M_STU); boxes("Shims", [(CX + .215, CX + .335, .02, .60, z - .28, z + .28) for z in (-2.9, 2.9)], M_JAMB, .01)
COVR = empty("Trim cover", (CX, 0, 0)); adopt(COVR, boxes("C casing", [(.06, .80, -.52, -.38, -9, 9)], M_TRIM, .03), boxes("C casing bead", [(.14, .22, -.56, -.50, -9, 9), (.62, .74, -.56, -.50, -9, 9)], M_TRIM, .02), boxes("C cover board", [(.24, 1.63, -.378, -.24, -9, 9)], M_WAL)); bake_loc(COVR, lambda t: (CX + 4.2 * ease((t - T_HID + .35) / .8), -.5 * ease((t - T_HID + .35) / .3), 0)); windows(COVR, [(B3, T_HID + .6)])
M_GAPL, _b = emat("Gap light", RED, 0); glow_by(M_GAPL, lambda t: ease((t - T_GAP + .35) / .3) * (.75 + .25 * math.sin(t * 8)) if B18 <= t < B19 else 0, (1.0, .14, .03), 3.0); o = boxes("Gap light", [(CX + .213, CX + .337, .10, .12, -9, 9)], M_GAPL); windows(o, [(B18, B19)])
M_CRK, _b = emat("Crack", RED, 0); glow_by(M_CRK, lambda t: ease((t - T_KK) / .2) * (.7 + .3 * math.sin(t * 20)), (1.0, .20, .03), 5.0)
for nm, L_ in (("Crack top", ZT_), ("Crack low", ZB_)): o = curve_obj(nm, [(CX + x, -.245, z) for x, z in L_], .009, M_CRK); grow_curve(o, T_KK + .05, .9); windows(o, [(T_KK, T_RIP + .1)]); no_diffuse(o)
burst("C kick dust", (CX + .1, -.26, 0), T_KK, 80, .013, .9, 2.0, 1.0, (.1, -1, .1), None, (.1, .02, .8)); burst("C rip dust", (CX + .12, -.2, 0), T_RIP, 150, .016, 1.9, 3.0, 1.15, (.1, -1, .1), None, (.12, .1, .9)); burst("C slivers", (CX + .12, -.2, 0), T_RIP, 80, .10, 2.3, 3.4, 1.15, (.15, -1, .15), SLV, (.12, .1, .95))
ring("C kick", (CX - .60, -.6, -.6), T_KK, 1.8, RED, gain=7); ring("C rip", (CX + .1, -.4, 0), T_RIP, 1.3, RED, gain=6)
# dimension, arrows
M_DIM, _b = emat("Dimension", GOLD, 3.0); o = boxes("One inch", [(CX, CX + .254, -.20, -.19, .425, .437), (CX - .006, CX + .006, -.20, -.19, .30, .50), (CX + .248, CX + .260, -.20, -.19, .30, .50)], M_DIM); windows(o, [(T_INCH - .45, B14)]); no_diffuse(o)
def arrow(nm, fn, wins, z, rgb):
    m_, _b = emat(nm, rgb, 2.6); bm = bmesh.new(); add_box(bm, .20, .62, -.012, .012, -.035, .035); vs = [bm.verts.new((x, y, z_)) for y in (-.012, .012) for x, z_ in ((0, 0), (.22, .12), (.22, -.12))]
    for f in ((0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)): bm.faces.new([vs[i] for i in f])
    o = mesh_obj(nm, bm, m_); bake_loc(o, lambda t: (CX + fn(t), -.12, z)); windows(o, wins); no_diffuse(o)
arrow("Push latch", lambda t: .15 + .5 * (1 - ease((t - B14) / .45)) - lp(t), [(B14, T_SPRINGY + .75)], LAT, CYAN); arrow("Push bolt", lambda t: .27 + .5 * (1 - ease((t - T_PUSH + .5) / .5)) + .06 * math.exp(-max(0, t - T_PUSH) * 5) * abs(math.sin(max(0, t - T_PUSH) * 18)), [(T_SPRINGY + .75, B15)], 0, RED)
ring("No push", (CX + .27, -.2, 0), T_PUSH, .45, RED, n=2)
# long screws
LS = [screw(f"Long screw {i}", .76, .026, M_ZNC) for i in range(2)]; go_in = lambda t: .16 * ease((t - B21) / .25) + .10 * ease((t - T_THRU) / .35) + .16 * ease((t - T_ACR) / .4) + .60 * ease((t - T_DEEP + .1) / .9)
for o, z, dl_ in zip(LS, (.265, -.265), (0, .10)): bake_loc(o, lambda t, z=z, dl_=dl_: (CX - 1.008 + go_in(t - dl_), -.0, z)); bake_rot(o, lambda t, dl_=dl_: (-go_in(t - dl_) * 60, 0, 0)); windows(o, [(B21, B23)])
M_ZNC2 = M_ZNC.copy(); glow_by(M_ZNC2, lambda t: .35 * ease((t - T_DEEP) / .5) + .5 * ease((t - T_KICK3) / .2) if B21 <= t < B23 else 0, (1.0, .62, .16), 1.4)
for o in LS: o.data.materials[0] = M_ZNC2
ring("Hold ring", (CX + .15, -.35, 0), T_KICK3, 1.5, GOLD, gain=6); ring("Hold ring 2", (CX + .4, -.35, 0), T_WHOLE, 2.6, GOLD, gain=5)
for o in (dbk,): pass

# =====================================================================================================
# SET D (x = 180): the strike plate on the frame, seen from the open door (1 unit = 10 cm)
# =====================================================================================================
DX = 180.0; boxes("D board", [(DX - .57, DX + .57, 0, .19, -9, 9)], M_TRD); boxes("D stop", [(DX + .02, DX + .42, -.13, 0, -9, 9)], M_TRD, .012); boxes("D casing", [(DX - .72, DX - .57, .06, .80, -9, 9), (DX + .57, DX + .74, .06, .90, -9, 9)], M_TRD, .02); boxes("D wall", [(DX - .68, DX - .56, .8, 9, -9, 9)], M_WAL); boxes("D out", [(DX + .60, DX + .72, .9, 9, -9, 9)], M_CORE)
def dstrike(z):
    px = DX - .30; boxes("D plate", [(px - .15, px + .15, -.022, 0, z + .165, z + .36), (px - .15, px + .15, -.022, 0, z - .36, z - .165), (px - .15, px - .12, -.022, 0, z - .17, z + .17), (px + .12, px + .15, -.022, 0, z - .17, z + .17)], M_NIK, .006); [cyl("D screw hole", .040, .004, (px, -.0225, z + s_ * .265), M_BLK, 32, axis="Y") for s_ in (-1, 1)]; boxes("D hole", [(px - .121, px + .121, -.004, .001, z - .166, z + .166)], M_BLK); return px
PXD = dstrike(0); dstrike(LAT)
def dscrew(nm, z, fn=None, wins=None):
    o = screw(nm, .19, .024, M_ZNC); o.rotation_mode = "XYZ"
    if fn: bake_loc(o, lambda t: (PXD, -.026 - fn(t), z)); bake_rot(o, lambda t: (fn(t) * 60 if fn else 0, 0, math.pi / 2))
    else: o.location = (PXD, -.026, z); o.rotation_euler = (.4, 0, math.pi / 2)
    if wins: windows(o, wins)
    return o
outp = lambda t: (.21 * ease((t - T_OUT) / .95) + .9 * ease((t - T_OUT - .95) / .6)) if B23 <= t < B24 else 0.0
dscrew("D screw top", .265, outp); dscrew("D screw low", -.265); dscrew("D l screw top", LAT + .265); dscrew("D l screw low", LAT - .265)
DRV = empty("Screwdriver", (0, 0, 0)); sh = cyl("Driver shaft", .030, 1.6, (0, -.82, 0), M_STL, 32, axis="Y"); tp = cyl("Driver tip", .030, .09, (0, .02, 0), M_DKM, 4, r2=.012, axis="Y"); hd = cyl("Driver handle", .15, 1.05, (0, -2.1, 0), M_HAN, 10, axis="Y"); bevel_mod(hd, .04, 3); fr = cyl("Driver collar", .10, .16, (0, -1.56, 0), M_DKM, 32, axis="Y"); adopt(DRV, sh, tp, hd, fr)
def dloc(t):
    if B4 <= t < B5: a = 1 - ease((t - B4 - .7) / (T_DRV + .1 - B4 - .7)); return (PXD + .5 * a, -.06 - 2.2 * a, .265 + .55 * a)
    a = 1 - ease((t - B23 - .15) / .75); q = 1 if t < T_OUT + .95 else 0; e_ = ease((t - T_OUT - .95) / .5); return (PXD + .4 * a + .9 * e_, -.06 - 1.6 * a - outp(min(t, T_OUT + .95)) - .5 * e_, .265 + .4 * a - .7 * e_)
bake_loc(DRV, dloc); bake_rot(DRV, lambda t: (0, (-6 * ease((t - T_DRV - .15) / .5) if t < B5 else outp(min(t, T_OUT + .95)) * 60), 0)); windows(DRV, [(B4 + .5, B5), (B23, B24)])
M_PLG, _b = emat("Plate glow", GOLD, 3.0); o = curve_obj("Plate outline", [(PXD - .175, -.03, -.385), (PXD + .175, -.03, -.385), (PXD + .175, -.03, .385), (PXD - .175, -.03, .385)], .008, M_PLG, True); windows(o, [(K("plate"), B17)]); no_diffuse(o); ring("Plate ring", (PXD, -.1, 0), K("plate"), .7, GOLD, gain=6); ring("Screw ring", (PXD, -.1, .265), T_DRV + .15, .3, GOLD, n=2, gain=6)
boxes("D back", [(DX - 14, DX - .68, 8, 8.1, -9, 9)], M_BCK); boxes("D night", [(DX + .7, DX + 14, 12, 12.1, -9, 9)], M_BCK)

# =====================================================================================================
# SET F (x = 240): short screw, long screw (4x life size, head up)
# =====================================================================================================
FX = 240.0; boxes("F table", [(FX - 16, FX + 16, -8, 9, -.06, 0)], M_MIR); boxes("F back", [(FX - 18, FX + 18, 8, 8.1, -1, 18)], M_BCK); TOP = 3.75
def fscrew(nm, L_, r0, m_, fn, wins):
    e_ = empty(nm + " rig"); o = screw(nm, L_, r0, m_); adopt(e_, o); o.rotation_euler = (0, math.pi / 2, 0); bake_loc(e_, fn); bake_rot(e_, lambda t: (0, 0, t * 1.1)); windows(o, wins); return e_
shx = lambda t: FX - .62; fscrew("F short", .76, .096, M_ZNC, lambda t: (FX - .62, 0, TOP + .02 * math.sin(t * 2)), [(B20, B21)])
drop = lambda t, t0: 4.5 * (1 - ease((t - t0) / .38)) + .10 * math.exp(-max(0, t - t0 - .38) * 7) * math.sin(max(0, t - t0 - .38) * 24)
M_ZNG = M_ZNC.copy(); glow_by(M_ZNG, lambda t: .7 * math.exp(-max(0, t - T_THREE - .35) * 2.5) if B20 <= t < B21 else (.7 * math.exp(-max(0, t - T_SWAP - .3) * 2) if t > T_SWAP else 0), (1.0, .62, .18), 1.0)
fscrew("F long", 3.04, .104, M_ZNG, lambda t: (FX + .55, 0, TOP + drop(t, T_THREE - .05)), [(T_THREE - .05, B21)])
fscrew("F short 2", .76, .096, M_ZNC, lambda t: (FX - 4.5 * ease((t - T_SWAP + .02) / .35), 0, TOP), [(B24, T_SWAP + .4)]); fscrew("F long 2", 3.04, .104, M_ZNG, lambda t: (FX, 0, TOP + drop(t, T_SWAP + .02)), [(T_SWAP + .02, B25)])
ring("F land", (FX + .55, -.2, TOP - 1.4), T_THREE + .33, 1.9, GOLD, gain=6); ring("F swap", (FX, -.4, TOP - 1.5), T_SWAP + .4, 2.0, GOLD, gain=6)
fp = [(-.36, TOP - 3.1), (-.38, TOP - 1.8), (-.35, TOP - .7)] + [(-.35 * math.cos(math.pi * i / 16), TOP - .35 + .37 * math.sin(math.pi * i / 16)) for i in range(17)] + [(.35, TOP - .7), (.38, TOP - 1.8), (.36, TOP - 3.1)]
M_FIN, _b = emat("Finger outline", CYAN, 2.4); o = curve_obj("Finger outline", [(FX + x, .12, z) for x, z in fp], .017, M_FIN); grow_curve(o, B24 + .15, .8); windows(o, [(B24 + .15, B25)]); no_diffuse(o)
for z in (TOP - 1.42, TOP - 2.35): o = curve_obj("Finger crease", [(FX - .16 + .032 * i, .12, z - .03 * math.sin(math.pi * i / 10)) for i in range(11)], .010, M_FIN); windows(o, [(B24 + .7, B25)]); no_diffuse(o)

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
_, d_ = plight("Hall lamp", (.84, -.66, 1.34), 0, (1.0, .66, .36), .10); lit(d_, SA, 34); _, d_ = plight("Hall lamp up", (.80, -.80, 1.05), 0, (1.0, .66, .36), .08); lit(d_, SA, 14)
warm, cool = (1.0, .84, .64), (.40, .62, 1.0)
for nm, loc, sz, en, rgb, tg, wins, fn in (
    ("A fill", (-.6, -4.2, 2.2), 1.2, 95, (.62, .78, 1.0), (0, 0, 1.1), SA, None), ("A bolt key", (.10, -1.75, 1.75), .3, 7, (1.0, .90, .76), (-.26, -.92, 1.1), [(B2, B3)], None),
    ("B key", (BX - 3.2, -5.2, 5.0), 1.8, 620, warm, (BX, 0, .6), SB, None), ("B rim", (BX + 4.2, -2.2, 3.6), 1.2, 260, cool, (BX + .4, 0, .6), SB, None), ("B front", (BX - 6.0, -2.4, 1.2), 1.4, 190, (.85, .92, 1.0), (BX - 1, 0, 0), SB, None), ("B back", (BX, 4.5, 8), 4, 620, (.18, .38, 1.0), (BX, 8, 3), SB, None),
    ("C key", (CX - 2.6, -4.6, 3.2), 1.5, 330, warm, (CX + .2, 0, 0), SECT, None), ("C key whole", (CX + 1.6, -7.2, 4.2), 1.8, 760, warm, (CX, 0, 0), WHOLE, None), ("C rim", (CX + 3.4, -3.2, 1.6), 1.2, 130, cool, (CX + .3, 0, 0), SC, None), ("C low", (CX + .4, -4.6, -3.4), 1.6, 60, (.55, .72, 1.0), (CX, 0, -.5), SC, None),
    ("D key", (DX - 2.0, -3.6, 2.6), 1.2, 210, warm, (DX - .2, 0, 0), SD, None), ("D rim", (DX + 2.4, -2.6, 1.2), 1.0, 95, cool, (DX, 0, 0), SD, None), ("D top", (DX - .3, -1.4, 3.2), .6, 40, (1, .95, .88), (DX - .3, 0, 0), SD, None),
    ("F key", (FX - 3.4, -4.6, 6.2), 1.4, 520, warm, (FX, 0, 2.6), SF, None), ("F rim", (FX + 3.6, 1.6, 4.6), 1.0, 420, cool, (FX, 0, 2.4), SF, None), ("F strip", (FX + 2.2, -4.2, 2.6), .7, 170, (.8, .9, 1.0), (FX, 0, 2.4), SF, None), ("F back", (FX, 5, 9), 4, 620, (.16, .36, 1.0), (FX, 8, 3), SF, None)):
    _, d_ = area(nm, loc, sz, 0, rgb, tg); lit(d_, wins, en, fn)
sd_ = bpy.data.lights.new("Porch beam", "SPOT"); sd_.color = (.56, .76, 1.0); sd_.spot_size = math.radians(40); sd_.spot_blend = .25; sd_.shadow_soft_size = .06; SPO = bpy.data.objects.new("Porch beam", sd_); scene.collection.objects.link(SPO); SPO.location = (.55, 4.6, 3.3); SPO.rotation_euler = (Vector((-.10, -1.4, .1)) - SPO.location).to_track_quat("-Z", "Y").to_euler(); lit(sd_, SA, 7000, lambda t: .22 if B2 <= t < B3 else 1.0)
su = bpy.data.lights.new("Moon", "SUN"); su.angle = math.radians(1.5); su.color = (.45, .64, 1.0); SU = bpy.data.objects.new("Moon", su); scene.collection.objects.link(SU); SU.rotation_euler = (math.radians(-52), 0, math.radians(24)); lit(su, SA, 1.1)
for o_ in scene.objects:
    if o_.type == "LIGHT": o_.visible_camera = False; o_.visible_glossy = o_.name not in ("A fill", "C key whole", "A bolt key")
wd = bpy.data.worlds.new("World"); scene.world = wd; wd.use_nodes = True; g = G(wd.node_tree); bgn = next(n for n in g.N if n.type == "BACKGROUND")
tc = g.N.new("ShaderNodeTexCoord"); x_ = g.N.new("ShaderNodeSeparateXYZ"); g.L(tc.outputs["Generated"], x_.inputs[0]); up = g.m("MULTIPLY", x_.outputs[2], 1.0, True)
g.L(g.ramp(up, [(0.0, (.07, .15, .32)), (.28, (.018, .046, .14)), (1.0, (.003, .010, .035))]), bgn.inputs["Color"]); bake_socket(wd.node_tree, bgn.inputs["Strength"], [(1.0 if inwin(t, SA) else .30) for t in TS])
if "--no-volume" not in ARGS:
    def haze(name, dims, dens, wins):
        V_ = box(name, *dims, None); mv = bpy.data.materials.new(name); mv.use_nodes = True; mv.node_tree.nodes.clear(); g = G(mv.node_tree); vs_ = g.N.new("ShaderNodeVolumeScatter"); vs_.inputs["Density"].default_value = dens; vs_.inputs["Anisotropy"].default_value = .4; vs_.inputs["Color"].default_value = (.9, .95, 1.0, 1); o_ = g.N.new("ShaderNodeOutputMaterial"); g.L(vs_.outputs[0], o_.inputs["Volume"]); V_.data.materials.append(mv); V_.visible_shadow = False; windows(V_, wins)
    haze("Hall air", (-HX + .01, HX - .01, -5.4, -.03, .015, 2.59), .055, SA)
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
    (0.0, (-.18, -3.55, 1.30), (.05, 0, 1.22), 32, "cut"), (B2 - .02, (-.10, -3.05, 1.26), (.02, 0, 1.18), 32),
    (B2, (.22, -1.78, 1.20), (-.205, -.90, 1.075), 48, "cut"), (B3 - .02, (.12, -1.52, 1.15), (-.215, -.90, 1.085), 50),
    (B3, (CX - 1.0, -6.0, 1.6), (CX + .15, 0, .05), 36, "cut"), (B4 - .02, (CX - .55, -4.6, 1.1), (CX + .25, 0, .02), 38),
    (B4, (DX - 1.15, -4.2, 1.0), (DX - .10, 0, -.10), 36, "cut"), (B5 - .02, (DX - .95, -2.7, .75), (DX - .20, 0, .08), 38),
    (B5, (BX - 7.4, -4.4, 2.2), (BX - .7, 0, .25), 36, "cut"), (T_KEYH, (BX - 6.6, -4.6, 2.1), (BX - .5, 0, .3), 36), (B7 - .02, (BX - 4.0, -6.4, 2.0), (BX, 0, .45), 36),
    (B7, (CX - .9, -4.4, .9), (CX - .25, 0, 0), 38, "cut"), (B8 - .02, (CX - .6, -3.7, .7), (CX - .22, 0, 0), 38),
    (B8, (BX - 1.8, -8.4, 1.6), (BX, 0, .75), 38, "cut"), (B9 - .02, (BX - 1.0, -7.2, 1.5), (BX, 0, .75), 38),
    (B9, (BX + 1.5, -4.7, 1.6), (BX + .20, 0, 1.30), 36, "cut"), (B10 - .02, (BX + .9, -4.3, 1.45), (BX + .12, 0, 1.28), 36),
    (B10, (BX - 2.4, -8.8, 1.5), (BX - .45, 0, .55), 38, "cut"), (B11 - .02, (BX - .8, -7.2, 1.35), (BX, 0, .60), 38),
    (B11, (BX - .5, -5.6, 1.3), (BX, 0, 1.16), 38, "cut"), (T_SPIN - .1, (BX - .6, -5.8, 1.45), (BX, 0, 1.10), 38), (B12 - .02, (BX - 2.4, -6.6, 2.5), (BX - .15, 0, .55), 38),
    (B12, (BX + 1.2, -8.2, 1.5), (BX - .25, 0, .60), 38, "cut"), (T_HIGH - .15, (BX + .6, -5.9, 1.3), (BX + .10, 0, 1.05), 38), (T_LOW - .1, (BX + .9, -5.6, 1.25), (BX + .35, 0, 1.05), 38), (B13 - .02, (BX + .4, -7.0, 1.4), (BX, 0, .62), 38),
    (B13, (CX - .75, -4.2, .8), (CX + .02, 0, .04), 38, "cut"), (B14 - .02, (CX - .35, -3.2, .6), (CX + .06, 0, .05), 38),
    (B14, (CX + .9, -5.6, .3), (CX, 0, -.72), 38, "cut"), (B15 - .02, (CX + .6, -5.0, .4), (CX + .02, 0, -.55), 38),
    (B15, (CX - 1.5, -4.0, .5), (CX - .35, 0, 0), 38, "cut"), (B16 - .02, (CX + .1, -3.6, .5), (CX + .28, 0, 0), 38),
    (B16, (DX - .95, -3.2, .55), (DX - .18, 0, -.02), 38, "cut"), (B17 - .02, (DX - .7, -2.5, .4), (DX - .22, 0, 0), 38),
    (B17, (CX - .20, -2.5, .62), (CX + .15, 0, .14), 38, "cut"), (B18 - .02, (CX + .0, -1.45, .52), (CX + .13, 0, .20), 38),
    (B18, (CX + .9, -3.6, .7), (CX + .22, 0, .05), 38, "cut"), (B19 - .02, (CX + .55, -3.0, .55), (CX + .26, 0, .05), 38),
    (B19, (CX + 1.0, -6.6, 1.3), (CX + .02, 0, -.1), 36, "cut"), (T_RIP - .05, (CX + .85, -5.9, 1.1), (CX + .05, 0, 0), 36), (B20 - .02, (CX + 1.4, -7.4, 1.5), (CX, -.4, -.05), 36),
    (B20, (FX - .5, -8.6, 3.0), (FX, 0, 2.55), 38, "cut"), (B21 - .02, (FX + .3, -7.6, 2.8), (FX + .02, 0, 2.5), 38),
    (B21, (CX - .55, -3.9, .75), (CX + .12, 0, .06), 38, "cut"), (B22 - .02, (CX + .75, -3.3, .7), (CX + .42, 0, .04), 38),
    (B22, (CX - .4, -5.0, .8), (CX + .2, 0, 0), 38, "cut"), (B23 - .02, (CX - .2, -8.2, 1.2), (CX + .3, 0, 0), 38),
    (B23, (DX - 1.1, -3.6, .9), (DX - .16, 0, .04), 38, "cut"), (B24 - .02, (DX - .85, -3.1, .7), (DX - .20, -.2, .14), 38),
    (B24, (FX - .4, -7.6, 3.0), (FX, 0, 2.55), 38, "cut"), (B25 - .02, (FX + .1, -8.0, 2.9), (FX, 0, 2.5), 38),
    (B25, (.05, -2.3, 1.28), (.12, 0, 1.14), 32, "cut"), (DUR, (-.10, -3.6, 1.32), (.03, 0, 1.20), 32),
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
AP_ = {"plug": (BX - .2, -.05, -.45), "stack": (BX, -.1, 1.2), "bolt": (CX + .12, -.1, .0), "latch": (CX, 0, LAT), "board": (CX + .115, 0, .9), "gap": (CX + .275, 0, .8), "stud": (CX + .72, 0, .9), "short": (FX - .62, 0, TOP - .76), "long": (FX + .55, 0, TOP - 3.04), "fshort": (FX, 0, TOP - .76), "inch": (CX + .127, -.2, .5), "plate": (PXD, -.03, 0)}
def project(p, fr):
    q = cam_rot[fr].to_matrix().transposed() @ (Vector(p) - cam_loc[fr])
    if q.z >= -1e-3: return [-9999, -9999]
    k = cam_lens[fr] / 36.0 * 1920.0; return [round(540 + k * q.x / -q.z, 1), round(960 - k * q.y / -q.z, 1)]
anchors = {k: [project(p, fr) for fr in range(FRAMES)] for k, p in AP_.items()}
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4]}
for i, b in enumerate([0, B2, B3, B4, B5, B6, B7, B8, B9, B10, B11, B12, B13, B14, B15, B16, B17, B18, B19, B20, B21, B22, B23, B24, B25]): events[f"b{i + 1}"] = round(b, 3)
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
