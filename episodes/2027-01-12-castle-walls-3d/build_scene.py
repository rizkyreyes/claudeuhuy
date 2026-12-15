# Castle walls (3d-127): "In 1215, an English king brought down a corner of a stone castle using the fat of forty pigs."
# 1 unit = 1 m. Four sets, far apart so no shot ever sees another set:
#   Set A (origin)            stone castle on a grassy mound: curtain wall (60 m square, 10 m high, 3 m thick) with battlements + wall-walk,
#                             3 square corner towers + 1 round (NE), gatehouse (S) with grooved portcullis, gate passage with murder holes,
#                             water moat (square ring, cheb 39-53 m), timber bridge, wheeled ram + siege tower (no crew). The WEST wall
#                             splits open on "inside" (section: ashlar skins + rubble/lime-mortar core). Terrain patch "D" (south-east)
#                             drops away on "but" to show the soil section under the moat.
#   Set H (0, 0, -6000)       hook copy of the great tower at dusk: fire glow at its base, the SE corner cracks and slumps (rigid chunks).
#   Set B (1000, 0, -3000)    Rochester-type great tower (20 m square, 30 m + 34 m corner turrets) at dusk; ground cut away in front
#                             (section at y = -13): mine tunnel advancing to a chamber under the SE corner, timber props, pig fat, fire,
#                             cave-in, corner collapse (rigid chunks), then the corner rebuilt as a round turret (stacked courses).
#   Set C (0, 0, -9000)       studio compare: square tower vs round tower, then top-down fire lines (blind wedge vs full cover).
# No people, no flags, no coats of arms, no numerals in 3D. Mantaflow: none (moat = animated water plane).
# Cues: every PLAN.md beat cue is a word, resolved as the next occurrence after the previous beat's cue (nearest the plan time when the
#   word repeats). All words are also exported as cues "word", "word2", ... (n-th occurrence) in timeline.json.
# Run from the episode folder:
#   blender -b -y -P build_scene.py -- --save scene.blend [--stills f1,f2 --pct 25 --samples 8 --out checks] [--anim --out frames] [--cpu]
#   [--no-rigid-bake] (rigid cache in ./cache_rigid is not used: the cache lives in the .blend / memory)
import bpy, bmesh, json, math, os, random, sys, time
from mathutils import Vector, Matrix, Euler, noise as MN

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
arg = lambda n, d=None: ARGS[ARGS.index(n) + 1] if n in ARGS else d
HERE = os.path.dirname(os.path.abspath(__file__))
WORDS = json.load(open(os.path.join(HERE, "assets", "vo", "audio_meta.json"), encoding="utf-8"))["scenes"][0]["words"]
FPS, VO = 30, 0.30
DUR = round(WORDS[-1]["end"] + VO + 1.2, 2)      # open loop + spoken FOLLOW line, then ~1.2 s fade (video ~76.9 s)
FRAMES = int(round(DUR * FPS))
F = lambda t: max(1, int(round(t * FPS)) + 1)
random.seed(127)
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
# PLAN.md beats: (cue word, plan time without the VO offset)
PLAN = [("in", 0.0), ("castles", 6.5), ("keep", 11.0), ("the", 13.6), ("inside", 16.0), ("on", 22.6), ("towers", 26.6), ("a", 31.8),
        ("behind", 36.8), ("a", 42.8), ("but", 47.6), ("at", 49.3), ("propped", 54.0), ("the", 57.9), ("so", 61.4), ("a", 64.2),
        ("at", 68.4), ("follow", 72.9)]
B, _prev = [], -1.0
for word, pt in PLAN:
    cand = [t for n, t in WS if n == word and t > _prev + 1e-6]
    t = min(cand, key=lambda x: abs(x - VO - pt)) if cand else None
    assert t is not None, word
    B.append(t); _prev = t
B[0] = 0.0
B.append(DUR)
def w(word, after):
    """next occurrence of `word` at or after time `after`"""
    return next(t for n, t in WS if n == word and t >= after - 1e-6)
print("BEATS", [(p[0], b) for p, b in zip(PLAN, B)])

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
def emitter(name, loc, sx, sy=None, rot=(0, 0, 0)):
    sy = sx if sy is None else sy
    bm2 = bmesh.new()
    v = [bm2.verts.new((-sx / 2, -sy / 2, 0)), bm2.verts.new((sx / 2, -sy / 2, 0)), bm2.verts.new((sx / 2, sy / 2, 0)), bm2.verts.new((-sx / 2, sy / 2, 0))]
    bm2.faces.new(v)
    e = mesh_obj(name, bm2, M_INVIS); e.location = loc; e.rotation_euler = rot; no_shadow(e); return e
def tune(mod, size=None, vel=None, grav=None, life=None, rnd=None, brown=None, inst=None, count=None, srand=None, drag=None):
    if not mod: return
    ps = mod.particle_system.settings
    if size is not None: ps.particle_size = size
    if vel is not None: ps.normal_factor = vel
    if grav is not None: ps.effector_weights.gravity = grav
    if life is not None: ps.lifetime = life
    if rnd is not None: ps.factor_random = rnd
    if brown is not None: ps.brownian_factor = brown
    if count is not None: ps.count = count
    if inst is not None: ps.instance_object = inst
    if srand is not None: ps.size_random = srand
    if drag is not None: ps.drag_factor = drag
    try: ps.use_rotations = True; ps.rotation_mode = "NONE"; ps.phase_factor_random = 2.0; ps.rotation_factor_random = 1.0
    except Exception: pass
    mod.particle_system.seed = random.randint(0, 999)
def far(o, z=-20000):
    o.location = (0, 0, z); return o

# =====================================================================================================
# timing
# =====================================================================================================
(B1, B2, B3, B4, B5, B6, B7, B8, B9, B10, B11, B12, B13, B14, B15, B16, B17, B18, BEND) = B
SH = Vector((0, 0, -6000)); SB = Vector((1000, 0, -3000)); SC = Vector((0, 0, -9000))
T_CRACK_H = c("brought"); T_REL_H = c("down") + 0.05            # hook: crack on "brought", slump on "down"
T_FLASH = [c("every") + 0.02, c("part") + 0.05, c("answers"), c("one")]
T_QM = c("shape") - 0.1
T_SPLIT = B5 + 0.05; T_RUBBLE = c("rubble"); T_LIME = c("lime"); T_SKINS = c("skins"); T_TEN = c("ten")
T_TOP = c("top"); T_ARROWS = [c("shoot") + 0.05, c("gaps") + 0.05, c("teeth") + 0.05, c("battlements") + 0.25]
T_SHOOT2 = c("shoot2"); T_NOBODY = c("nobody"); T_HIT = T_SHOOT2 + 0.55
T_GRID = c("grid"); T_DROP = c("drops") - 0.05; T_PORT = c("portcullis"); T_GROOVES = c("grooves")
T_HOLES = c("holes"); T_ROCKS = c("rocks"); T_WATER = c("water"); T_SAND = c("sand"); T_MURDER = c("murder")
T_DITCH = c("ditch"); T_ROLL0 = B10 + 0.15; T_STOP = c("towers2") + 0.2
T_DIG = B11 + 0.12
T_TUN0 = B12 + 0.25; T_TUN1 = c("tower") + 0.1                  # tunnel advances to the corner ("tower" = "great tower")
T_PROP0 = c("propped"); T_PROP1 = c("timber") + 0.25; T_PACK = c("packed2"); T_FAT = c("fat2"); T_FIRE = c("fire")
T_BURN = c("burned"); T_CAVE = c("caved"); T_REL = c("caved") + 0.08; T_FELL = c("fell")
T_ROUND = c("round"); T_NOCORNER = c("no"); T_NOBLIND = c("no2")
T_REBUILT = c("rebuilt"); T_STILL = c("still2")
print("T", dict(crackH=T_CRACK_H, relH=T_REL_H, drop=T_DROP, cave=T_CAVE, rebuilt=T_REBUILT))

# set per time (for world/sun): H hook, A castle, B great tower, C studio
def set_at(t):
    if t < B2: return "H"
    if t < B12: return "A"
    if t < B15: return "B"
    if t < B17: return "C"
    if t < B18: return "B"
    return "A"

# =====================================================================================================
# materials
# =====================================================================================================
M_INVIS, _ = mat("Invisible", (0, 0, 0), 1.0, alpha=0.0)
M_SKIN = pbr("castle_wall_slates", 0.42, 0.35, "AshlarSkin")              # curtain wall, towers, gatehouse (coursed cut stone)
M_ROUNDT = pbr("castle_wall_slates", 0.42, 0.35, "RoundTowerStone")       # the NE round tower (glows gold at the end)
B_ROUNDT = bsdf_of(M_ROUNDT); B_ROUNDT.inputs["Emission Color"].default_value = (1.0, 0.55, 0.12, 1)
ramp_keys(B_ROUNDT.inputs["Emission Strength"], [(0, 0.0), (B18 + 0.3, 0.0), (B18 + 1.3, 0.9)])
M_CORE = pbr("medieval_blocks_02", 0.75, 0.25, "RubbleCore")              # rubble in lime mortar (the section face)
M_KEEP = pbr("castle_wall_varriation", 0.2, 0.35, "KeepStone")           # Rochester-type great tower (Kentish ragstone look)
M_KEEPNEW = pbr("castle_wall_varriation", 0.2, 0.12, "KeepStoneRebuilt", bright=1.12)
M_GRASS = pbr("leafy_grass", 0.22, 0.25, "Grass"); grade(M_GRASS, 1.7, 0.9, (0.62, 0.95, 0.42))
M_SOIL = pbr("excavated_soil_wall", 0.3, 0.3, "Soil")
M_TUN = pbr("forest_ground_04", 0.45, 0.35, "TunnelFloor")
M_WOOD = pbr("rough_wood", 0.9, 0.3, "Timber")
M_PLANK = pbr("weathered_planks", 0.45, 0.3, "Planks")
M_OAK = pbr("rough_wood", 1.2, 0.4, "PortcullisOak", bright=0.75)
# terrain: grass on flat ground, soil/mud on steep moat banks and under the water line
def ground_mat():
    m_ = pbr("leafy_grass", 0.22, 0.25, "Terrain")
    nt = m_.node_tree; N = nt.nodes
    geo = N.new("ShaderNodeNewGeometry"); sep = N.new("ShaderNodeSeparateXYZ"); nt.links.new(geo.outputs["Normal"], sep.inputs["Vector"])
    mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.93; mr.inputs["From Max"].default_value = 0.80
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
    sp = N.new("ShaderNodeSeparateXYZ"); nt.links.new(geo.outputs["Position"], sp.inputs["Vector"])
    mz = N.new("ShaderNodeMapRange"); mz.inputs["From Min"].default_value = -1.0; mz.inputs["From Max"].default_value = -1.6
    nt.links.new(sp.outputs["Z"], mz.inputs["Value"])
    mx0 = N.new("ShaderNodeMath"); mx0.operation = "MAXIMUM"; nt.links.new(mr.outputs["Result"], mx0.inputs[0]); nt.links.new(mz.outputs["Result"], mx0.inputs[1])
    ax = N.new("ShaderNodeMath"); ax.operation = "ABSOLUTE"; nt.links.new(sp.outputs["X"], ax.inputs[0])
    ay = N.new("ShaderNodeMath"); ay.operation = "ABSOLUTE"; nt.links.new(sp.outputs["Y"], ay.inputs[0])
    ch = N.new("ShaderNodeMath"); ch.operation = "MAXIMUM"; nt.links.new(ax.outputs[0], ch.inputs[0]); nt.links.new(ay.outputs[0], ch.inputs[1])
    lt = N.new("ShaderNodeMath"); lt.operation = "LESS_THAN"; lt.inputs[1].default_value = 56.0; nt.links.new(ch.outputs[0], lt.inputs[0])
    mx = N.new("ShaderNodeMath"); mx.operation = "MULTIPLY"; nt.links.new(mx0.outputs[0], mx.inputs[0]); nt.links.new(lt.outputs[0], mx.inputs[1])
    # only near the castle (z ~ 0); the deep Set H/B grounds sit 3-6 km lower and stay grass
    layer_tex(m_, "forest_ground_04", 0.4, fac_socket=mx.outputs[0])
    return m_
M_TERR = ground_mat(); grade(M_TERR, 1.7, 0.9, (0.62, 0.95, 0.42))
# soil section: bands (topsoil, clay, chalk) multiplied over the scanned soil
def soil_section_mat(name, z0):
    m_ = pbr("forest_ground_04", 0.6, 0.3, name)
    nt = m_.node_tree; N = nt.nodes; b = bsdf_of(m_)
    geo = N.new("ShaderNodeNewGeometry"); sp = N.new("ShaderNodeSeparateXYZ"); nt.links.new(geo.outputs["Position"], sp.inputs["Vector"])
    ad = N.new("ShaderNodeMath"); ad.operation = "ADD"; ad.inputs[1].default_value = -z0; nt.links.new(sp.outputs["Z"], ad.inputs[0])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.35; tc = N.new("ShaderNodeTexCoord"); nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    a2 = N.new("ShaderNodeMath"); a2.operation = "MULTIPLY_ADD"; a2.inputs[1].default_value = 0.8
    nt.links.new(nz.outputs["Fac"], a2.inputs[0]); nt.links.new(ad.outputs[0], a2.inputs[2])
    cr = N.new("ShaderNodeValToRGB"); E = cr.color_ramp.elements
    E[0].position = 0.0; E[0].color = (0.78, 0.74, 0.64, 1)        # chalk at depth
    E[1].position = 1.0; E[1].color = (0.22, 0.15, 0.1, 1)         # dark topsoil
    e2 = E.new(0.62); e2.color = (0.52, 0.36, 0.22, 1)             # clay
    e3 = E.new(0.42); e3.color = (0.66, 0.6, 0.48, 1)
    e4 = E.new(0.88); e4.color = (0.3, 0.2, 0.12, 1)
    mrng = N.new("ShaderNodeMapRange"); mrng.inputs["From Min"].default_value = -14.0; mrng.inputs["From Max"].default_value = 0.5
    nt.links.new(a2.outputs[0], mrng.inputs["Value"]); nt.links.new(mrng.outputs["Result"], cr.inputs["Fac"])
    lk = b.inputs["Base Color"].links
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "OVERLAY"; mx.inputs["Factor"].default_value = 0.85
    if lk: nt.links.new(lk[0].from_socket, mx.inputs["A"])
    nt.links.new(cr.outputs["Color"], mx.inputs["B"])
    br = N.new("ShaderNodeHueSaturation"); br.inputs["Value"].default_value = 1.15; br.inputs["Saturation"].default_value = 0.85; nt.links.new(mx.outputs["Result"], br.inputs["Color"])
    nt.links.new(br.outputs["Color"], b.inputs["Base Color"])
    return m_
M_SECA = soil_section_mat("SoilSectionA", 0.0)
M_SECB = soil_section_mat("SoilSectionB", SB.z)
M_WATER, B_WATER = mat("MoatWater", (0.018, 0.04, 0.038), 0.06)
B_WATER.inputs["IOR"].default_value = 1.33
try: B_WATER.inputs["Specular IOR Level"].default_value = 0.6
except Exception: pass
_wn = noise_bump(M_WATER, 0.9, 0.18, detail=4)
_wn.noise_dimensions = "4D"
ramp_keys(_wn.inputs["W"], [(0, 0.0), (DUR, 9.0)])
M_WATERSEC, _ = mat("WaterSection", (0.05, 0.22, 0.26), 0.2, emit_rgb=(0.1, 0.45, 0.55)); bsdf_of(M_WATERSEC).inputs["Emission Strength"].default_value = 0.25
M_IRON, _ = mat("Iron", (0.06, 0.058, 0.055), 0.45, metallic=0.85); noise_bump(M_IRON, 6.0, 0.25, ((0.05, 0.045, 0.04), (0.16, 0.08, 0.04)))
M_DARK, _ = mat("SlitDark", (0.008, 0.008, 0.008), 0.9)
M_ROOF, _ = mat("RoofSlate", (0.11, 0.1, 0.1), 0.7); noise_bump(M_ROOF, 3.0, 0.3)
M_ROCK, _ = mat("Rock", (0.2, 0.19, 0.17), 0.85); noise_bump(M_ROCK, 4.0, 0.5, ((0.11, 0.1, 0.085), (0.3, 0.27, 0.22)))
M_BARK, _ = mat("Bark", (0.13, 0.09, 0.06), 0.9)
M_LEAF, _ = mat("Leaves", (0.07, 0.15, 0.04), 0.8); noise_bump(M_LEAF, 2.0, 0.6, ((0.04, 0.09, 0.025), (0.12, 0.2, 0.06)))
M_TUFT, _ = mat("GrassTuft", (0.12, 0.2, 0.05), 0.7)
M_FAT, B_FAT = mat("PigFat", (0.93, 0.87, 0.74), 0.42, emit_rgb=FIRE)
try: B_FAT.inputs["Subsurface Weight"].default_value = 0.25; B_FAT.inputs["Subsurface Radius"].default_value = (0.3, 0.2, 0.1)
except Exception: pass
noise_bump(M_FAT, 3.0, 0.4)
M_PROP = pbr("rough_wood", 0.9, 0.3, "PropTimber", bright=1.15)
MX_CHAR = insert_mix(M_PROP, (0.015, 0.012, 0.01), [(0, 0.0), (T_FIRE, 0.0), (T_BURN + 0.5, 0.92)])
B_PROP = bsdf_of(M_PROP); B_PROP.inputs["Emission Color"].default_value = (1.0, 0.28, 0.04, 1)
ramp_keys(B_PROP.inputs["Emission Strength"], [(0, 0.0), (T_FIRE + 0.2, 0.0), (T_BURN, 0.6), (T_CAVE, 1.4), (B15, 0.3)])
M_FLAME, B_FLAME = emat("Flame", (1.0, 0.45, 0.1), 14.0)
M_FLAME2, _ = emat("FlameCore", (1.0, 0.8, 0.35), 22.0)
M_EMBER, _ = emat("Ember", (1.0, 0.35, 0.05), 30.0)
M_CYAN, B_CYAN = emat("CyanLine", CYAN, 7.0)
M_CYANG, B_CYANG = emat("CyanGhost", CYAN, 3.0)
M_RED, B_RED = emat("RedLine", RED, 7.0)
M_GOLDL, B_GOLDL = emat("GoldLine", GOLD, 8.0)
M_ZONE, B_ZONE = emat("FootZone", RED, 2.5, alpha=0.55)
ecol_keys(B_ZONE, [(0, RED), (T_NOBODY - 0.02, RED), (T_NOBODY + 0.25, CYAN)])
M_LADDER, B_LADDER = emat("GhostLadder", RED, 4.0, alpha=0.7)
ecol_keys(B_LADDER, [(0, RED), (T_HIT - 0.05, RED), (T_HIT + 0.05, WHITE), (T_HIT + 0.35, RED)])
ramp_keys(B_LADDER.inputs["Emission Strength"], [(0, 4.0), (T_HIT - 0.05, 4.0), (T_HIT + 0.05, 14.0), (T_HIT + 0.4, 3.0), (T_NOBODY + 0.3, 0.0)])
M_WEDGE, B_WEDGE = emat("BlindWedge", RED, 3.0, alpha=0.75)
M_DUST, B_DUST = mat("Dust", (0.6, 0.52, 0.42), 1.0, alpha=0.05)
M_SAND, _ = mat("HotSand", (0.85, 0.62, 0.3), 0.8, emit_rgb=(1.0, 0.55, 0.15)); bsdf_of(M_SAND).inputs["Emission Strength"].default_value = 0.8
M_DROPW, _ = mat("ScaldWater", (0.75, 0.9, 1.0), 0.05, emit_rgb=(0.55, 0.9, 1.0)); bsdf_of(M_DROPW).inputs["Emission Strength"].default_value = 2.5
M_HOLEGLOW, B_HOLEGLOW = emat("HoleGlow", GOLD, 0.0)
ecol_keys(B_HOLEGLOW, [(0, GOLD), (T_MURDER - 0.02, GOLD), (T_MURDER + 0.1, RED)])
ramp_keys(B_HOLEGLOW.inputs["Emission Strength"], [(0, 0.0), (T_HOLES - 0.05, 0.0), (T_HOLES + 0.25, 9.0), (T_HOLES + 0.9, 4.0), (T_MURDER, 4.0), (T_MURDER + 0.15, 12.0), (T_MURDER + 0.8, 6.0)])
M_STUDIO, _ = mat("StudioFloor", (0.05, 0.05, 0.055), 0.55)
M_BACKDROP, _ = mat("Backdrop", (0.012, 0.013, 0.016), 0.9)
M_SQT = pbr("castle_wall_varriation", 0.2, 0.25, "CompareSquareStone")
MX_SQRED = insert_mix(M_SQT, (0.55, 0.06, 0.03), [(0, 0.0), (T_ROUND - 0.05, 0.0), (T_ROUND + 0.5, 0.55)], blend="MULTIPLY")
B_SQT = bsdf_of(M_SQT); B_SQT.inputs["Emission Color"].default_value = (*RED, 1)
ramp_keys(B_SQT.inputs["Emission Strength"], [(0, 0.0), (T_ROUND - 0.05, 0.0), (T_ROUND + 0.5, 0.25)])
M_RDT = pbr("castle_wall_varriation", 0.2, 0.25, "CompareRoundStone")
B_RDT = bsdf_of(M_RDT); B_RDT.inputs["Emission Color"].default_value = (*GOLD, 1)
ramp_keys(B_RDT.inputs["Emission Strength"], [(0, 0.0), (T_ROUND - 0.05, 0.0), (T_ROUND + 0.35, 1.2), (B16 + 0.5, 0.45)])

# =====================================================================================================
# SET A: terrain, moat, castle
# =====================================================================================================
def HA(x, y):
    d = max(abs(x), abs(y))
    n = MN.noise(Vector((x / 23.0, y / 23.0, 0.7)))
    if d <= 38: return 0.05 * n
    if d <= 42: return -4.2 * ease((d - 38) / 4) + 0.05 * n * (1 - (d - 38) / 4)
    if d <= 50: return -4.2 + 0.15 * n
    if d <= 54: return -4.2 + 4.5 * ease((d - 50) / 4)
    far_ = clamp01((d - 60) / 60)
    return 0.3 - 3.0 * ease((d - 54) / 50) + (0.8 * n + 4.0 * MN.noise(Vector((x / 95.0, y / 95.0, 2.1)))) * far_
WL = -1.4                                          # moat water level
# terrain patches (1 m grid near the castle, 6 m far); "D" (x 12..44, y -76..-36) drops away for the soil section on "but"
TER = []
for nm, r_ in [("TerrI1", (-80, 12, -80, 80)), ("TerrI2", (44, 80, -80, 80)), ("TerrI3", (12, 44, -36, 80)), ("TerrI4", (12, 44, -80, -76))]:
    TER.append(grid_hf(nm, *r_, 1.0, HA, M_TERR))
TERR_D = grid_hf("TerrD", 12, 44, -76, -36, 1.0, HA, M_TERR)
OUTER = []
for nm, r_ in [("TerrO1", (-420, 420, -420, -80)), ("TerrO2", (-420, 420, 80, 420)), ("TerrO3", (-420, -80, -80, 80)), ("TerrO4", (80, 420, -80, 80))]:
    OUTER.append(grid_hf(nm, *r_, 6.0, HA, M_TERR))
T_DROPD = T_DIG
bake_loc(TERR_D, lambda t: (0, 0, -16.0 * ease((t - T_DROPD) / 0.7) if B11 <= t < B18 else 0.0))
windows(TERR_D, [(0, B12), (B18, DUR)])
# moat water: four strips (the south strip is split so the part over "D" drops with it)
WATER = []
for nm, r_ in [("WaterN", (-53, 53, 39, 53)), ("WaterE", (39, 53, -39, 39)), ("WaterW", (-53, -39, -39, 39)), ("WaterS1", (-53, 12, -53, -39)),
               ("WaterS2", (44, 53, -53, -39))]:
    WATER.append(grid_hf(nm, *r_, 2.0, lambda x, y: WL, M_WATER))
WATER_D = grid_hf("WaterSD", 12, 44, -53, -39, 2.0, lambda x, y: WL, M_WATER)
bake_loc(WATER_D, lambda t: (0, 0, -16.0 * ease((t - T_DROPD) / 0.7) if B11 <= t < B18 else 0.0))
windows(WATER_D, [(0, B12), (B18, DUR)])
# soil section faces revealed when D drops (x = 12 face looking +x, y = -36 face looking -y), water layer in the moat
_ys = [(-76 + k * 0.5) for k in range(81)]
SEC_X = prism_yz("SoilSectionX", [(-76, -14)] + [(y, HA(12, y) - 0.02) for y in _ys] + [(-36, -14)], 4, 12, M_SECA)
_xs = [(12 + k * 0.5) for k in range(65)]
SEC_Y = prism_xz("SoilSectionY", [(12, -14)] + [(x, HA(x, -36) - 0.02) for x in _xs] + [(44, -14)], -36, -28, M_SECA)
_wy = [y for y in _ys if HA(12, y) < WL]
SEC_W = prism_yz("WaterSectionX", [(_wy[0], WL)] + [(y, HA(12, y) + 0.01) for y in _wy] + [(_wy[-1], WL)], 11.9, 12.02, M_WATERSEC)
for o_ in (SEC_X, SEC_Y, SEC_W): windows(o_, [(B11, B12)])
FLOOR_D = box("SectionPitFloor", 4, 60, -80, -28, -15, -14, M_TUN); windows(FLOOR_D, [(B11, B12)])

# ---------- curtain wall ----------
WH, WT, WC = 10.0, 3.0, 30.0                         # wall height, thickness, centreline
SK = 0.7                                             # ashlar skin thickness (each side)
def battlements(bm, axis, fixed, a0, a1, outward, z0, mi=0, th=0.7, breast=1.05, mh=1.35, mw=1.1, cw=0.8):
    """parapet on the outer edge of an axis-aligned wall top. axis 'x': the wall runs along x at y = fixed (outer face)."""
    inn = fixed - outward * th
    lo, hi = sorted((fixed, inn))
    if axis == "x": add_box(bm, a0, a1, lo, hi, z0, z0 + breast, mi)
    else: add_box(bm, lo, hi, a0, a1, z0, z0 + breast, mi)
    p = a0 + 0.15
    while p + mw <= a1 - 0.1:
        if axis == "x": add_box(bm, p, p + mw, lo, hi, z0 + breast, z0 + breast + mh, mi)
        else: add_box(bm, lo, hi, p, p + mw, z0 + breast, z0 + breast + mh, mi)
        p += mw + cw
def wall_piece(name, axis, fixed_c, a0, a1, outward, m_=None, par=True):
    bm = bmesh.new(); lo, hi = fixed_c - WT / 2, fixed_c + WT / 2
    if axis == "x": add_box(bm, a0, a1, lo, hi, -2.5, WH)
    else: add_box(bm, lo, hi, a0, a1, -2.5, WH)
    if par: battlements(bm, axis, fixed_c + outward * WT / 2, a0, a1, outward, WH)
    o = mesh_obj(name, bm, m_ or M_SKIN); bevel_mod(o, 0.04); return o
WALLS = []
WALLS.append(wall_piece("WallS_W", "x", -WC, -26, -8, -1))
WALLS.append(wall_piece("WallS_E", "x", -WC, 8, 26, -1))
WALLS.append(wall_piece("WallN", "x", WC, -26, 26, 1))
WALLS.append(wall_piece("WallE", "y", WC, -26, 26, 1))
# west wall: the chunk that splits away + the north part built as skin / core / skin (the section face is at y = 0)
WCHUNK = wall_piece("WallW_Chunk", "y", -WC, -26, 0, -1)
WN_OUT = box("WallW_N_OuterSkin", -31.5, -31.5 + SK, 0, 26, -2.5, WH, M_SKIN, bevel=0.03)
WN_IN = box("WallW_N_InnerSkin", -28.5 - SK, -28.5, 0, 26, -2.5, WH, M_SKIN, bevel=0.03)
WN_CORE = box("WallW_N_Core", -31.5 + SK, -28.5 - SK, 0.04, 26, -2.5, WH - 0.02, M_CORE)
_bm = bmesh.new(); battlements(_bm, "y", -31.5, 0, 26, -1, WH); WN_PAR = mesh_obj("WallW_N_Parapet", _bm, M_SKIN)
# walk paving over the core (wall-walk), slightly darker cut stone
WN_WALK = box("WallW_N_Walk", -31.5 + SK, -28.5 - SK, 0.02, 26, WH - 0.02, WH + 0.02, M_SKIN)
def chunk_off(t):
    if t < T_SPLIT or t >= B6: return Vector((0, 0, 0))
    p = (t - T_SPLIT) / 0.85
    return Vector((0.6 * ease(p), -0.4 * ease(p), -15.0 * clamp01(p) ** 2))
bake_loc(WCHUNK, lambda t: tuple(chunk_off(t)))
windows(WCHUNK, [(0, T_SPLIT + 0.85), (B6, DUR)])
# rubble stones in the core face (Geometry Nodes scatter on a thin invisible card at the cut)
RUB = sphere("RubbleStone", 0.16, M_ROCK, sub=2, lump=0.35, seed=3); RUB.scale = (1.3, 0.8, 0.9)
_cb = bmesh.new()
_v = [_cb.verts.new(p_) for p_ in [(-31.5 + SK + 0.05, 0.02, -0.3), (-28.5 - SK - 0.05, 0.02, -0.3), (-28.5 - SK - 0.05, 0.02, WH - 0.2), (-31.5 + SK + 0.05, 0.02, WH - 0.2)]]
_cb.faces.new(_v); CORECARD = mesh_obj("CoreRubbleCard", _cb, M_INVIS)
fx.scatter(CORECARD, RUB, density=9.0, scale_min=0.6, scale_max=1.5, seed=11)
# thickness arrow (gold) across the section face on "ten feet"
ARW = empty("ThickArrow", (-30.0, -0.35, 6.2))
_ab = bmesh.new(); add_seg(_ab, (-1.25, 0, 0), (1.25, 0, 0), 0.06, seg=10)
add_cyl(_ab, 0.2, 0.42, (1.32, 0, 0), seg=14, r2=0.0, axis="X")
_ao = mesh_obj("ThickArrowMesh", _ab, M_GOLDL); _ao.parent = ARW; _ao.matrix_parent_inverse = Matrix.Identity(4)
_ab2 = bmesh.new(); add_cyl(_ab2, 0.2, 0.42, (0, 0, 0), seg=14, r2=0.0, axis="X"); _lc = mesh_obj("ThickArrowL", _ab2, M_GOLDL)
_lc.parent = ARW; _lc.matrix_parent_inverse = Matrix.Identity(4); _lc.location = (-1.32, 0, 0); _lc.rotation_euler = (0, 0, math.pi)
windows(ARW, [(T_TEN - 0.05, B6)])
bake_scale(ARW, lambda t: (max(0.01, ease((t - T_TEN + 0.05) / 0.45)), 1, 1))
no_shadow(_ao); no_shadow(_lc)

# ---------- towers ----------
TW, TH = 8.0, 14.0
def sq_tower(name, cx, cy, m_=None):
    bm = bmesh.new(); h = TW / 2
    add_box(bm, cx - h, cx + h, cy - h, cy + h, -3.0, TH)
    add_box(bm, cx - h - 0.35, cx + h + 0.35, cy - h - 0.35, cy + h + 0.35, -3.0, 0.8)        # plinth
    for (axis, fixed, a0, a1, out) in [("x", cy - h, cx - h, cx + h, -1), ("x", cy + h, cx - h, cx + h, 1), ("y", cx - h, cy - h, cy + h, -1), ("y", cx + h, cy - h, cy + h, 1)]:
        battlements(bm, axis, fixed, a0, a1, out, TH)
    o = mesh_obj(name, bm, m_ or M_SKIN); bevel_mod(o, 0.05); return o
def round_tower(name, cx, cy, r, h, m_, z0=-3.0, merl=True):
    bm = bmesh.new(); add_cyl(bm, r, h - z0, (cx, cy, (h + z0) / 2), seg=48)
    add_cyl(bm, r + 0.35, 3.8, (cx, cy, z0 + 1.9), seg=48)
    if merl:
        ring = bmesh.new()
        add_cyl(bm, r, 1.05, (cx, cy, h + 0.525), seg=48)
        n = int(2 * math.pi * r / 1.9)
        for k in range(n):
            a = 2 * math.pi * k / n
            for v in add_box(bm, -0.55, 0.55, r - 0.7, r, h + 1.05, h + 2.4, 0, None, a - math.pi / 2, (0, 0, 0)): v.co.x += cx; v.co.y += cy
        ring.free()
    o = mesh_obj(name, bm, m_)
    for p_ in o.data.polygons: p_.use_smooth = abs(p_.normal.z) < 0.5
    return o
TOWERS = [sq_tower("TowerSW", -30, -30), sq_tower("TowerSE", 30, -30), sq_tower("TowerNW", -30, 30)]
TOWER_R = round_tower("TowerNE_Round", 30, 30, 4.6, TH, M_ROUNDT)
# arrow slits on the tower faces that look along the walls (the projecting parts)
_sb = bmesh.new()
for sx_, sy_ in [(-1, -1), (1, -1), (-1, 1)]:
    for zz in (4.5, 9.0):
        add_box(_sb, sx_ * 32.8 - 0.11, sx_ * 32.8 + 0.11, sy_ * 26 - 0.05, sy_ * 26 + 0.05, zz, zz + 1.5)        # faces along the x walls
        add_box(_sb, sx_ * 26 - 0.05, sx_ * 26 + 0.05, sy_ * 32.8 - 0.11, sy_ * 32.8 + 0.11, zz, zz + 1.5)
        add_box(_sb, sx_ * 34.03 - 0.05, sx_ * 34.03 + 0.05, sy_ * 30 - 0.11, sy_ * 30 + 0.11, zz, zz + 1.5)
        add_box(_sb, sx_ * 30 - 0.11, sx_ * 30 + 0.11, sy_ * 34.03 - 0.05, sy_ * 34.03 + 0.05, zz, zz + 1.5)
for a_ in (math.radians(-80), math.radians(-10), math.radians(45)):
    for zz in (4.5, 9.0):
        for v in add_box(_sb, -0.11, 0.11, 4.6 - 0.04, 4.6 + 0.08, zz, zz + 1.5, 0, None, a_ - math.pi / 2, (0, 0, 0)): v.co.x += 30; v.co.y += 30
SLITS = mesh_obj("ArrowSlits", _sb, M_DARK)

# ---------- gatehouse (south), passage x -2..2, y -37..-25 ----------
GZ = 13.0; PH = 6.0                          # gatehouse top, passage height
GROOVE_Y = -35.0
CUT_GL = box("GrooveCutL", -2.28, -1.9, GROOVE_Y - 0.2, GROOVE_Y + 0.2, -1, GZ - 1.0, None)
CUT_GR = box("GrooveCutR", 1.9, 2.28, GROOVE_Y - 0.2, GROOVE_Y + 0.2, -1, GZ - 1.0, None)
for cobj in (CUT_GL, CUT_GR): cobj.hide_render = True; cobj.display_type = "WIRE"
def gate_tower(name, x0, x1, cutter):
    bm = bmesh.new(); gi = -2.0 if x1 < 0 else 2.0; gd = -2.28 if x1 < 0 else 2.28          # inner face, groove depth
    add_box(bm, x0, x1, -37, GROOVE_Y - 0.2, -3.0, GZ); add_box(bm, x0, x1, GROOVE_Y + 0.2, -25, -3.0, GZ)
    add_box(bm, x0 if x1 < 0 else gd, gd if x1 < 0 else x1, GROOVE_Y - 0.2, GROOVE_Y + 0.2, -3.0, GZ)
    add_box(bm, x0 - 0.3, x1 + 0.3, -37.3, -25, -3.0, 0.7)
    battlements(bm, "x", -37, x0, x1, -1, GZ); battlements(bm, "y", x0 if x0 < 0 else x1, -37, -31.5, -1 if x0 < -3 else 1, GZ)
    o = mesh_obj(name, bm, M_SKIN); bevel_mod(o, 0.04); return o
GATE_L = gate_tower("GateTowerL", -8, -2, CUT_GL)
GATE_R = gate_tower("GateTowerR", 2, 8, CUT_GR)
# roof block over the passage with the portcullis slot, murder holes and the chamber above them (full + half for the section)
HOLES_Y = [-32.0, -30.0, -28.0]
def roof_block(name, x0, x1):
    bm = bmesh.new(); add_box(bm, x0, x1, -37, -25, PH, GZ)
    o = mesh_obj(name, bm, M_SKIN)
    if x1 > 1:
        bb = bmesh.new(); battlements(bb, "x", -37, x0, x1, -1, GZ); pb = mesh_obj(name + "_Merlons", bb, M_SKIN); pb.parent = o; pb.matrix_parent_inverse = Matrix.Identity(4)
    cuts = [box(f"{name}_SlotCut", -2.4, 2.4, GROOVE_Y - 0.22, GROOVE_Y + 0.22, PH - 0.1, GZ - 1.2, None),
            box(f"{name}_ChamberCut", -1.8, 1.8, -33.0, -26.2, PH + 1.1, GZ - 2.6, None)]
    for k, hy in enumerate(HOLES_Y): cuts.append(cyl(f"{name}_HoleCut{k}", 0.36, 1.6, (0, hy, PH + 0.6), None, seg=20, smooth=False))
    for k_, cobj in enumerate(cuts):
        cobj.hide_render = True; cobj.display_type = "WIRE"
        md = o.modifiers.new(f"cut{k_}", "BOOLEAN"); md.operation = "DIFFERENCE"; md.object = cobj; md.solver = "EXACT"
    return o
ROOF_F = roof_block("GateRoofFull", -2.01, 2.01)
ROOF_H = roof_block("GateRoofHalf", -2.01, 0.0)
SEC9 = [(B9, B10)]
NONSEC9 = [(0, B9), (B10, DUR)]
for o_ in (GATE_R, ROOF_F, WALLS[1]): windows(o_, NONSEC9)
windows(ROOF_H, SEC9)
# glowing rims under the holes (gold on "holes", red on "murder")
HOLE_RIMS = []
_hb = bmesh.new()
for hy in HOLES_Y: add_cyl(_hb, 0.5, 0.05, (0, hy, PH - 0.03), seg=24); add_cyl(_hb, 0.37, 1.2, (-0.02, hy, PH + 0.6), seg=24)
HOLE_RIM = mesh_obj("HoleRims", _hb, M_HOLEGLOW); no_shadow(HOLE_RIM)
# chamber contents (rock pile + cauldron), seen in the section
for k in range(9):
    sphere(f"ChamberRock{k}", 0.22, M_ROCK, (-1.2 + 0.28 * (k % 3), -26.9 - 0.3 * (k // 3), PH + 1.32 + 0.12 * (k % 2)), sub=1, lump=0.3, seed=k)
cyl("Cauldron", 0.45, 0.6, (-0.9, -32.2, PH + 1.4), M_IRON, seg=20, r2=0.35)
# passage floor (stone flags) with collision for the dropped rocks, inner gate (planks)
PFLOOR = box("PassageFloor", -2.0, 2.0, -37.2, -25.0, -0.3, 0.1, M_SKIN)
DOOR_L = box("InnerGateL", -1.98, 0.0, -25.35, -25.1, 0.02, 5.6, M_PLANK, bevel=0.02)
DOOR_R = box("InnerGateR", 0.0, 1.98, -25.35, -25.1, 0.02, 5.6, M_PLANK, bevel=0.02)
windows(DOOR_R, NONSEC9)
for zz in (1.2, 4.2):
    box(f"GateStrapL{zz}", -1.9, -0.05, -25.42, -25.35, zz, zz + 0.15, M_IRON)
# portcullis: oak grid with iron straps and spikes, in the grooves (x -2.15..2.15), raised bottom at PH, drops on "drops"
PORT = empty("Portcullis", (0, GROOVE_Y, 0))
_pb = bmesh.new(); PW_, PHH = 2.15, 5.95
for k in range(9):
    x_ = -PW_ + 0.1 + k * (2 * PW_ - 0.2) / 8
    add_box(_pb, x_ - 0.08, x_ + 0.08, -0.09, 0.09, 0.0, PHH, 0)
    add_cyl(_pb, 0.002, 0.35, (x_, 0, -0.17), seg=4, mi=1, r2=0.1)
for k in range(8):
    z_ = 0.45 + k * (PHH - 0.7) / 7
    add_box(_pb, -PW_, PW_, -0.07, 0.07, z_, z_ + 0.14, 0)
    add_box(_pb, -PW_, PW_, -0.11, -0.07, z_ + 0.03, z_ + 0.11, 1)
PORT_M = mesh_obj("PortcullisGrid", _pb, [M_OAK, M_IRON]); PORT_M.parent = PORT; PORT_M.matrix_parent_inverse = Matrix.Identity(4)
bake_loc(PORT, lambda t: (0, GROOVE_Y, (PH + 0.2) - fall(t, T_DROP, PH + 0.2 - 0.17, 0.42)))

# ---------- bridge, hall, inner details ----------
_bb = bmesh.new()
add_box(_bb, -2.2, 2.2, -54.5, -37.3, 0.05, 0.35)
for yy in (-50.0, -45.5, -41.0):
    for xx in (-1.9, 1.9): add_box(_bb, xx - 0.18, xx + 0.18, yy - 0.18, yy + 0.18, -4.5, 0.05)
for xx in (-2.1, 2.1):
    add_box(_bb, xx - 0.08, xx + 0.08, -54.3, -37.5, 1.05, 1.18)
    for yy in [(-54 + 2.2 * k) for k in range(8)]: add_box(_bb, xx - 0.07, xx + 0.07, yy - 0.07, yy + 0.07, 0.35, 1.1)
BRIDGE = mesh_obj("Bridge", _bb, M_PLANK)
HALL = box("Hall", -16, 2, 8, 17, -0.5, 6.5, M_SKIN, bevel=0.04)
prism_yz("HallRoof", [(7.4, 6.5), (17.6, 6.5), (12.5, 10.5)], -16.4, 2.4, M_ROOF)
for k in range(5): box(f"HallWin{k}", -14 + 3.4 * k, -13.2 + 3.4 * k, 7.96, 8.0, 2.5, 4.4, M_DARK)
box("HallDoor", -6.4, -4.6, 7.96, 8.0, 0, 2.8, M_PLANK)
cyl("Well", 1.1, 1.0, (10, -6, 0.5), M_SKIN, seg=24)
# courtyard stair to the wall-walk (west wall) and the wall-walk stones (inner face)
for k in range(10): box(f"Stair{k}", -28.5, -26.6, 16 - k * 0.9, 16.9 - k * 0.9, -0.5, 1.0 + k * 1.0, M_SKIN)

# ---------- outlines that flash on "every part" (beat 2) ----------
def loop_sq(h, z): return [(-h, -h, z), (h, -h, z), (h, h, z), (-h, h, z)]
OUTL = []
OUTL.append(curve_obj("OutlineWall", loop_sq(31.8, WH + 2.6), 0.22, emat("FlashWall", CYAN, 0.0)[0], closed=True))
_tm = emat("FlashTowers", CYAN, 0.0)[0]
_tl = [curve_obj(f"OutlineTower{k}", [(cx - 4.3, cy - 4.3, TH + 2.7), (cx + 4.3, cy - 4.3, TH + 2.7), (cx + 4.3, cy + 4.3, TH + 2.7), (cx - 4.3, cy + 4.3, TH + 2.7)], 0.22, _tm, closed=True)
       for k, (cx, cy) in enumerate([(-30, -30), (30, -30), (-30, 30)])]
_tl.append(curve_obj("OutlineTowerR", [(30 + 5.0 * math.cos(a), 30 + 5.0 * math.sin(a), TH + 2.7) for a in [2 * math.pi * k / 40 for k in range(40)]], 0.22, _tm, closed=True))
OUTL.append(_tl)
OUTL.append(curve_obj("OutlineGate", [(-8.3, -37.2, 0), (8.3, -37.2, 0), (8.3, -37.2, GZ + 2.6), (-8.3, -37.2, GZ + 2.6)], 0.22, emat("FlashGate", CYAN, 0.0)[0], closed=True))
OUTL.append(curve_obj("OutlineMoat", loop_sq(46, WL + 0.15), 0.3, emat("FlashMoat", CYAN, 0.0)[0], closed=True))
for k, grp in enumerate(OUTL):
    grp = grp if isinstance(grp, list) else [grp]
    bs = bsdf_of(grp[0].data.materials[0]); t_ = T_FLASH[k]
    ramp_keys(bs.inputs["Emission Strength"], [(0, 0.0), (t_ - 0.03, 0.0), (t_ + 0.08, 12.0), (t_ + 0.35, 5.0), (B3 - 0.15, 4.0), (B3 - 0.05, 0.0)])
    for o_ in grp: windows(o_, [(t_ - 0.04, B3)]); no_shadow(o_)

# ---------- "?" silhouette morph (beat 3) on the SW tower ----------
QPOS = Vector((-36.5, -36.5, 9.0))
_qdir = Vector((-48, -54, 11)) - QPOS
QROT = Euler((math.radians(90), 0, math.atan2(_qdir.y, _qdir.x) + math.pi / 2))
SQO = curve_obj("SquareOutline", [(-3.2, 0, -5.2), (3.2, 0, -5.2), (3.2, 0, 5.2), (-3.2, 0, 5.2)], 0.12, M_CYAN, closed=True)
SQO.location = QPOS; SQO.rotation_euler = (0, 0, QROT.z)
no_shadow(SQO)
qc = bpy.data.curves.new("QMark", "FONT"); qc.body = "?"; qc.size = 9.0; qc.extrude = 0.25; qc.align_x = "CENTER"; qc.align_y = "CENTER"
try: qc.bevel_depth = 0.04
except Exception: pass
QM = bpy.data.objects.new("QMark", qc); CL.objects.link(QM); qc.materials.append(M_CYAN); QM.location = QPOS; QM.rotation_euler = QROT; no_shadow(QM)
windows(SQO, [(B3 + 0.15, T_QM + 0.35)])
bake_scale(SQO, lambda t: (lambda s: (max(0.01, s * (1 - ease((t - T_QM) / 0.35))), 1, max(0.01, s)))(max(0.01, pop(t, B3 + 0.15, 0.3))))
pop_in(QM, T_QM + 0.1, B4, 0.3)

# ---------- battlements: arrows out through the crenels (beat 6) ----------
ARROWS = []
for k, t_ in enumerate(T_ARROWS):
    x_ = [17.1, 19.0, 20.9, 15.2][k]
    p0 = Vector((x_ + 0.45, -26.5, 11.7)); p1 = Vector((x_ + 0.45 + random.uniform(-2, 2), -58, 8.0 + random.uniform(-1, 1)))
    o = cyl(f"ArrowStreak{k}", 0.1, 3.2, (0, 0, 0), M_CYAN, seg=8, axis="Z")
    o.rotation_euler = (p1 - p0).to_track_quat("Z", "Y").to_euler(); no_shadow(o)
    windows(o, [(t_, t_ + 0.95)])
    bake_loc(o, lambda t, p0=p0, p1=p1, t_=t_: tuple(p0.lerp(p1, clamp01((t - t_) / 0.9))))
    ARROWS.append(o)
# ---------- flanking fire lines + ghost ladder + foot zone (beat 7), east wall ----------
FL = []
for k, (pts, tdel) in enumerate([([(32.9, -26.0, 5.2), (32.9, 25.2, 5.2)], 0.0), ([(33.5, 25.4, 9.7), (33.5, -26.0, 9.7)], 0.18),
                                  ([(32.5, -26.0, 9.7), (32.5, 25.2, 9.7)], 0.36), ([(33.9, 25.4, 5.2), (33.9, -26.0, 5.2)], 0.54)]):
    o = curve_obj(f"FireLine{k}", pts, 0.12, M_CYAN); no_shadow(o)
    windows(o, [(T_SHOOT2 + tdel - 0.02, B8)]); grow_curve(o, T_SHOOT2 + tdel, 0.6); FL.append(o)
_lb = bmesh.new()
for yy in (-0.55, 0.55): add_seg(_lb, (34.3, yy, 0.0), (31.7, yy, 8.8), 0.07, seg=6)
for k in range(1, 12):
    p = k / 12; add_seg(_lb, (34.3 - 2.6 * p, -0.55, 8.8 * p), (34.3 - 2.6 * p, 0.55, 8.8 * p), 0.045, seg=6)
LADDER = mesh_obj("GhostLadder", _lb, M_LADDER); no_shadow(LADDER)
windows(LADDER, [(B7 + 0.3, T_NOBODY + 0.4)])
ZONE = box("FootZone", 31.6, 35.6, -25.6, 25.6, 0.06, 0.1, M_ZONE); no_shadow(ZONE)
windows(ZONE, [(B7 + 0.6, B8)])

# ---------- murder hole drops (beat 9): rocks, scalding water, hot sand (particles) ----------
ROCK_DOT = sphere("DropRock", 0.5, M_ROCK, (0, 0, -20000), sub=2, lump=0.35, seed=5)
WATER_DOT = sphere("DropWater", 0.5, M_DROPW, (0, 0, -20000), sub=1); WATER_DOT.scale = (1, 1, 2.2)
SAND_DOT = sphere("DropSand", 0.5, M_SAND, (0, 0, -20000), sub=1)
coll = PFLOOR.modifiers.new("collide", "COLLISION")
try:
    PFLOOR.collision.damping_factor = 0.7; PFLOOR.collision.friction_factor = 0.6; PFLOOR.collision.damping_random = 0.2
except Exception: pass
for k, (t_, inst, cnt, size, life, vel, hy) in enumerate([(T_ROCKS, ROCK_DOT, 16, 0.32, 120, 0.4, HOLES_Y[0]), (T_WATER, WATER_DOT, 260, 0.12, 26, 1.2, HOLES_Y[1]),
                                                           (T_SAND, SAND_DOT, 500, 0.07, 28, 0.8, HOLES_Y[2])]):
    e = emitter(f"MurderHoleEm{k}", (0, hy, PH + 0.02), 0.5, 0.5, rot=(math.pi, 0, 0))
    tune(fx.particles(e, "mud", F(t_ - 0.05), F(t_ + (0.5 if k == 0 else 1.1)), count=cnt), size=size, vel=vel, grav=1.0, life=life, rnd=0.35, inst=inst, srand=0.5)
    e.show_instancer_for_render = False

# ---------- siege engines (beat 10): wheeled ram + siege tower, no crew ----------
def wheel(bm, cx, cy, cz, r, mi):
    add_cyl(bm, r, 0.22, (cx, cy, cz), seg=16, mi=mi, axis="X")
    add_cyl(bm, r * 0.28, 0.3, (cx, cy, cz), seg=10, mi=1, axis="X")
RAM = empty("Ram", (0, 0, 0))
_rb = bmesh.new()
add_box(_rb, -1.2, 1.2, -3.2, 3.2, 0.75, 1.05)                                       # chassis
for sx_ in (-1, 1):
    for sy_ in (-1, 1): add_seg(_rb, (sx_ * 1.15, sy_ * 3.0, 1.05), (sx_ * 0.1, sy_ * 3.0, 3.2), 0.12, sq=True)   # A-frame posts
add_box(_rb, -0.12, 0.12, -3.3, 3.3, 3.1, 3.35)                                      # ridge beam
for sx_ in (-1, 1):
    for k in range(13):
        y_ = -3.2 + k * 0.53
        add_seg(_rb, (sx_ * 1.35, y_, 1.0), (sx_ * 0.05, y_, 3.35), 0.15, sq=True)  # roof planks (sloped)
RAM_BODY = mesh_obj("RamShed", _rb, [M_PLANK, M_IRON]); RAM_BODY.parent = RAM; RAM_BODY.matrix_parent_inverse = Matrix.Identity(4)
_rl = bmesh.new(); add_cyl(_rl, 0.28, 7.6, (0, 0.6, 2.0), seg=14, axis="Y")
_rlo = mesh_obj("RamLog", _rl, M_WOOD); _rlo.parent = RAM; _rlo.matrix_parent_inverse = Matrix.Identity(4)
_rh = bmesh.new(); add_cyl(_rh, 0.36, 0.7, (0, 4.6, 2.0), seg=14, axis="Y", r2=0.2)
_rho = mesh_obj("RamHead", _rh, M_IRON); _rho.parent = RAM; _rho.matrix_parent_inverse = Matrix.Identity(4)
RAM_WHEELS = []
for sx_ in (-1, 1):
    for sy_ in (-1, 1):
        wo = empty(f"RamWheelP{sx_}{sy_}", (sx_ * 1.35, sy_ * 2.4, 0.62)); wo.parent = RAM; wo.matrix_parent_inverse = Matrix.Identity(4)
        _wb = bmesh.new(); wheel(_wb, 0, 0, 0, 0.62, 0); wm = mesh_obj(f"RamWheel{sx_}{sy_}", _wb, [M_WOOD, M_IRON]); wm.parent = wo
        wm.matrix_parent_inverse = Matrix.Identity(4); RAM_WHEELS.append(wo)
STOWER = empty("SiegeTower", (0, 0, 0))
_tb = bmesh.new()
add_box(_tb, -2.2, 2.2, -2.2, 2.2, 0.8, 1.1)
for sx_ in (-1, 1):
    for sy_ in (-1, 1): add_box(_tb, sx_ * 2.0 - 0.18, sx_ * 2.0 + 0.18, sy_ * 2.0 - 0.18, sy_ * 2.0 + 0.18, 1.1, 12.5)
for z_ in (4.0, 7.5, 11.0): add_box(_tb, -2.2, 2.2, -2.2, 2.2, z_, z_ + 0.2)
for k in range(15):                                                                   # cladding planks on three sides
    z_ = 1.2 + k * 0.75
    add_box(_tb, -2.22, 2.22, -2.26, -2.14, z_, z_ + 0.68); add_box(_tb, -2.26, -2.14, -2.2, 2.2, z_, z_ + 0.68); add_box(_tb, 2.14, 2.26, -2.2, 2.2, z_, z_ + 0.68)
for k in range(4):
    z_ = 1.2 + k * 0.75; add_box(_tb, -2.22, 2.22, 2.14, 2.26, z_, z_ + 0.68)
add_box(_tb, -2.0, 2.0, 2.15, 2.4, 8.0, 12.2)                                          # raised drawbridge flap (front, toward the castle)
STW_BODY = mesh_obj("SiegeTowerBody", _tb, M_PLANK); STW_BODY.parent = STOWER; STW_BODY.matrix_parent_inverse = Matrix.Identity(4)
_ib = bmesh.new()
for z_ in (2.0, 6.0, 10.0):
    add_box(_ib, -2.3, 2.3, -2.3, -2.22, z_, z_ + 0.12); add_box(_ib, -2.3, -2.22, -2.3, 2.3, z_, z_ + 0.12); add_box(_ib, 2.22, 2.3, -2.3, 2.3, z_, z_ + 0.12)
STW_IRON = mesh_obj("SiegeTowerStraps", _ib, M_IRON); STW_IRON.parent = STOWER; STW_IRON.matrix_parent_inverse = Matrix.Identity(4)
STW_WHEELS = []
for sx_ in (-1, 1):
    for sy_ in (-1.4, 0, 1.4):
        wo = empty(f"STWheelP{sx_}{sy_}", (sx_ * 2.35, sy_, 0.72)); wo.parent = STOWER; wo.matrix_parent_inverse = Matrix.Identity(4)
        _wb = bmesh.new(); wheel(_wb, 0, 0, 0, 0.72, 0); wm = mesh_obj(f"STWheel{sx_}{sy_}", _wb, [M_WOOD, M_IRON]); wm.parent = wo
        wm.matrix_parent_inverse = Matrix.Identity(4); STW_WHEELS.append(wo)
RAM_X, STW_X = -11.0, 6.5
RAM_Y = pw([(0, -88.0), (T_ROLL0, -88.0), (T_STOP, -58.4)]); STW_Y = pw([(0, -92.0), (T_ROLL0 + 0.2, -92.0), (T_STOP + 0.15, -57.8)])
bake_loc(RAM, lambda t: (RAM_X, RAM_Y(t), HA(RAM_X, RAM_Y(t)) + 0.02))
bake_loc(STOWER, lambda t: (STW_X, STW_Y(t), HA(STW_X, STW_Y(t)) + 0.02))
for wo in RAM_WHEELS: bake_rot(wo, lambda t: (-(RAM_Y(t) + 88.0) / 0.62, 0, 0))
for wo in STW_WHEELS: bake_rot(wo, lambda t: (-(STW_Y(t) + 92.0) / 0.72, 0, 0))
for o_ in (RAM, STOWER): windows(o_, [(B10, B12)])

# ---------- scatter: trees far out, rocks + grass tufts everywhere (Geometry Nodes) ----------
def tree_obj():
    bm = bmesh.new(); add_cyl(bm, 0.28, 4.0, (0, 0, 2.0), seg=8, mi=0, r2=0.18)
    for (dx, dy, dz, r) in [(0, 0, 5.6, 2.6), (0.9, 0.4, 4.6, 1.9), (-0.8, -0.5, 4.8, 2.0), (0.1, -0.2, 7.2, 1.7)]:
        res = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r)
        for v in res["verts"]:
            v.co = v.co * (1 + 0.18 * MN.noise(v.co * 0.9 + Vector((dx, dy, dz)))) + Vector((dx, dy, dz))
            for f in v.link_faces: f.material_index = 1
    o = mesh_obj("TreeInst", bm, [M_BARK, M_LEAF])
    for p_ in o.data.polygons: p_.use_smooth = True
    return o
TREE = tree_obj(); far(TREE)
TUFT = (lambda bm: (([add_seg(bm, (0, 0, 0), (0.12 * math.cos(a), 0.12 * math.sin(a), 0.32 + 0.08 * (k % 3)), 0.018, seg=3) for k, a in enumerate([2 * math.pi * j / 7 for j in range(7)])]), mesh_obj("TuftInst", bm, M_TUFT))[1])(bmesh.new())
far(TUFT)
STONE = sphere("FieldStoneInst", 0.35, M_ROCK, sub=2, lump=0.4, seed=8); STONE.scale = (1.2, 0.9, 0.55); far(STONE)
for o_ in OUTER: fx.scatter(o_, TREE, density=0.0022, scale_min=0.7, scale_max=1.4, seed=hash(o_.name) % 97)
for o_ in TER + [TERR_D]:
    fx.scatter(o_, TUFT, density=0.35, scale_min=0.7, scale_max=1.6, seed=3)
    fx.scatter(o_, STONE, density=0.006, scale_min=0.5, scale_max=1.6, seed=7)

# =====================================================================================================
# great tower builder (Set H hook copy + Set B main)
# =====================================================================================================
KW, KH, TT, TTH = 10.0, 30.0, 2.5, 34.0         # keep half-width, wall height, turret half-width, turret height
def keep_static(tag, O, m_=M_KEEP):
    """the great tower without its SE corner (x > 2 on the south wall, y < -2 on the east wall, SE turret)"""
    bm = bmesh.new(); W = 3.5
    parts = [(-KW + TT, 2.0, -KW, -KW + W), (KW - W, KW, -2.0, KW - TT), (-KW + TT, KW - TT, KW - W, KW), (-KW, -KW + W, -KW + TT, KW - TT)]
    for x0, x1, y0, y1 in parts: add_box(bm, x0, x1, y0, y1, -1.0, KH)
    for cx, cy in [(-KW, -KW), (KW, KW), (-KW, KW)]: add_box(bm, cx - TT, cx + TT, cy - TT, cy + TT, -1.0, TTH)
    add_box(bm, -KW + W, KW - W, -KW + W, KW - W, KH - 2.0, KH - 1.6)                                  # roof
    # parapets + merlons on the walls; turret merlons
    battlements(bm, "x", KW, -KW + TT, KW - TT, 1, KH); battlements(bm, "y", -KW, -KW + TT, KW - TT, -1, KH)
    battlements(bm, "x", -KW, -KW + TT, 2.0, -1, KH); battlements(bm, "y", KW, -2.0, KW - TT, 1, KH)
    for cx, cy in [(-KW, -KW), (KW, KW), (-KW, KW)]:
        for (axis, fixed, a0, a1, out) in [("x", cy - TT, cx - TT, cx + TT, -1), ("x", cy + TT, cx - TT, cx + TT, 1), ("y", cx - TT, cy - TT, cy + TT, -1), ("y", cx + TT, cy - TT, cy + TT, 1)]:
            battlements(bm, axis, fixed, a0, a1, out, TTH, mw=0.9, cw=0.7)
    # pilaster buttresses mid-face
    for (x0, x1, y0, y1) in [(-0.8, 0.8, -KW - 0.6, -KW), (-0.8, 0.8, KW, KW + 0.6), (-KW - 0.6, -KW, -0.8, 0.8), (KW, KW + 0.6, -0.8, 0.8)]:
        add_box(bm, x0, x1, y0, y1, -1.0, KH)
    add_box(bm, -KW - 0.5, 2.0, -KW - 0.5, KW + 0.5, -1.0, 1.2); add_box(bm, 2.0, KW + 0.5, -2.0, KW + 0.5, -1.0, 1.2)   # plinth (not under the SE corner)
    for v in bm.verts: v.co += O
    o = mesh_obj(f"Keep{tag}", bm, m_); bevel_mod(o, 0.05)
    # windows (dark recesses) on the visible faces
    wb = bmesh.new()
    for z_ in (8.0, 15.5, 23.0):
        for x_ in (-5.0, -1.8):
            add_box(wb, x_ - 0.45, x_ + 0.45, -KW - 0.03, -KW + 0.01, z_, z_ + 2.4)
        for y_ in (2.5, 5.0): add_box(wb, KW - 0.01, KW + 0.03, y_ - 0.45, y_ + 0.45, z_, z_ + 2.4)
    for v in wb.verts: v.co += O
    mesh_obj(f"KeepWindows{tag}", wb, M_DARK)
    return o
def corner_boxes():
    """(x0,x1,y0,y1,z0,z1) boxes of the SE corner, split into rigid chunks"""
    out = []
    def split(x0, x1, y0, y1, z0, z1, nx, ny, dz):
        nz = max(1, int(round((z1 - z0) / dz)))
        for i in range(nx):
            for j in range(ny):
                for k in range(nz):
                    out.append((x0 + (x1 - x0) * i / nx, x0 + (x1 - x0) * (i + 1) / nx, y0 + (y1 - y0) * j / ny, y0 + (y1 - y0) * (j + 1) / ny,
                                z0 + (z1 - z0) * k / nz, z0 + (z1 - z0) * (k + 1) / nz))
    split(2.0, KW - TT, -KW, -KW + 3.5, 0.0, KH, 2, 1, 3.0)           # south wall end (x 2..7.5, y -10..-6.5)
    split(KW - 3.5, KW, -KW + 3.5, -2.0, 0.0, KH, 1, 2, 3.0)          # east wall end (x 6.5..10, y -6.5..-2)
    split(KW - TT, KW, -KW + TT, -KW + 3.5, 0.0, KH, 1, 1, 3.0)       # filler (x 7.5..10, y -7.5..-6.5)
    split(KW - TT, KW + TT, -KW - TT, -KW + TT, 0.0, TTH, 2, 2, 3.1)  # SE turret
    return out
def corner_whole(tag, O, m_=M_KEEP, turret=True):
    bm = bmesh.new()
    add_box(bm, 2.0, KW - TT, -KW, -KW + 3.5, -1.0, KH); add_box(bm, KW - 3.5, KW, -KW + 3.5, -2.0, -1.0, KH); add_box(bm, KW - TT, KW, -KW + TT, -KW + 3.5, -1.0, KH)
    battlements(bm, "x", -KW, 2.0, KW - TT, -1, KH); battlements(bm, "y", KW, -KW + TT, -2.0, 1, KH)
    if turret:
        add_box(bm, KW - TT, KW + TT, -KW - TT, -KW + TT, -1.0, TTH)
        for (axis, fixed, a0, a1, out) in [("x", -KW - TT, KW - TT, KW + TT, -1), ("y", KW + TT, -KW - TT, -KW + TT, 1)]:
            battlements(bm, axis, fixed, a0, a1, out, TTH, mw=0.9, cw=0.7)
    for v in bm.verts: v.co += O
    o = mesh_obj(f"Corner{tag}", bm, m_); bevel_mod(o, 0.05); return o
LEAN_AX = Vector((1, 1, 0)).normalized()
def make_chunks(tag, O, t_rel, lean_deg=2.2, lean_d=0.35, spread=0.035):
    """rigid chunks of the SE corner; kinematic (held) until t_rel, with an accelerating outward lean in the last lean_d seconds"""
    out = []
    piv = O + Vector((KW + TT, -KW - TT, 0.0))           # outer toe of the SE turret: every other point rises, nothing digs into the ground
    for k, (x0, x1, y0, y1, z0, z1) in enumerate(corner_boxes()):
        g = 0.025
        bm = bmesh.new(); cx, cy, cz = (x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2
        add_box(bm, x0 - cx + g, x1 - cx - g, y0 - cy + g, y1 - cy - g, z0 - cz + g, z1 - cz - g)
        o = mesh_obj(f"Chunk{tag}{k:03d}", bm, M_KEEP); rest = O + Vector((cx, cy, cz)); o.location = rest
        f0, f1 = F(t_rel - lean_d), F(t_rel)
        key(o, "location", 1, rest, "LINEAR"); key(o, "rotation_euler", 1, (0, 0, 0), "LINEAR")
        key(o, "location", f0, rest, "LINEAR"); key(o, "rotation_euler", f0, (0, 0, 0), "LINEAR")
        rj = random.Random(k * 31 + len(tag))
        hz = cz / TTH                                                           # 0 at the foot, 1 at the top
        # break-up: a horizontal expansion about the corner's vertical axis (distances only grow, so blocks never overlap)
        # plus a tiny spin about z; the solver turns this last-frames motion into each block's own velocity
        rel = Vector((cx - 8.0, cy + 8.0, 0.0))
        jit = rel * (spread * (0.4 + 0.6 * hz))
        jr = Vector((0, 0, rj.uniform(-1, 1) * math.radians(1.2)))
        for fr in range(f0 + 1, f1 + 2):
            p = clamp01((fr - f0) / max(1, f1 - f0)); ang = math.radians(lean_deg) * p * p
            R = Matrix.Rotation(ang, 3, LEAN_AX)
            q = clamp01((fr - (f1 - 5)) / 5.0) ** 2                            # last 5 frames: each block starts to break loose its own way
            Rj = Euler(tuple(jr * q)).to_matrix()
            key(o, "location", fr, piv + R @ (rest + jit * q - piv), "LINEAR"); key(o, "rotation_euler", fr, (R @ Rj).to_euler(), "LINEAR")
        out.append(o)
    return out

# =====================================================================================================
# SET H: hook copy (dusk, fire glow at the base, the corner slumps on "brought down")
# =====================================================================================================
def HB(x, y):          # local gentle ground around a keep (flat near it)
    d = math.hypot(x, y)
    return (0.6 * MN.noise(Vector((x / 40.0, y / 40.0, 5.5))) + 3.0 * MN.noise(Vector((x / 120.0, y / 120.0, 9.1)))) * clamp01((d - 30) / 60)
def ground_patches(tag, O, hole, size=320, step=2.0):
    """grass ground around O with a rectangular hole (x0, x1, y0, y1) in local coords"""
    x0, x1, y0, y1 = hole; obs = []
    for nm, r_ in [("S", (-size, size, -size, y0)), ("N", (-size, size, y1, size)), ("W", (-size, x0, y0, y1)), ("E", (x1, size, y0, y1))]:
        st = step if (r_[1] - r_[0]) < 100 and (r_[3] - r_[2]) < 100 else 8.0
        o = grid_hf(f"Ground{tag}{nm}", *r_, st, HB, M_GRASS); o.location = O; obs.append(o)
    return obs
PIT = (1.0, 14.0, -14.0, -1.0)
GH = ground_patches("H", SH, PIT, 240, 1.0)
for o_ in GH:
    if o_.name.endswith("S") or o_.name.endswith("N"):
        pass
KEEP_H = keep_static("H", SH)
CORNER_H = corner_whole("H", SH)
CHUNKS_H = make_chunks("H", SH, T_REL_H, lean_deg=2.5, lean_d=0.35)
windows(CORNER_H, [(0, T_REL_H)])
for o_ in CHUNKS_H: windows_r(o_, [(T_REL_H, B2)])
# the pit lid (grass + soil) under the corner: animated passive, drops on the slump
_pc = Vector(((PIT[0] + PIT[1]) / 2, (PIT[2] + PIT[3]) / 2, -1.3))
PIT_H = box("PitLidH", PIT[0] - _pc.x, PIT[1] - _pc.x, PIT[2] - _pc.y, PIT[3] - _pc.y, -1.3, 1.3, M_SOIL, top=M_GRASS); PIT_H.location = SH + _pc
key(PIT_H, "location", 1, SH + _pc, "LINEAR"); key(PIT_H, "location", F(T_REL_H), SH + _pc, "LINEAR")
key(PIT_H, "location", F(T_REL_H + 0.5), SH + _pc + Vector((0.3, -0.3, -2.4)), "LINEAR"); key(PIT_H, "rotation_euler", F(T_REL_H), (0, 0, 0), "LINEAR")
key(PIT_H, "rotation_euler", F(T_REL_H + 0.5), (math.radians(6), math.radians(5), 0), "LINEAR")
PIT_H_WALLS = box("PitBoxH", PIT[0] - 0.5, PIT[1] + 0.5, PIT[2] - 0.5, PIT[3] + 0.5, -6.0, -5.0, M_SOIL); PIT_H_WALLS.location = SH
_pw = []
for (x0, x1, y0, y1) in [(PIT[0] - 0.5, PIT[0], PIT[2], PIT[3]), (PIT[1], PIT[1] + 0.5, PIT[2], PIT[3]), (PIT[0] - 0.5, PIT[1] + 0.5, PIT[2] - 0.5, PIT[2]), (PIT[0] - 0.5, PIT[1] + 0.5, PIT[3], PIT[3] + 0.5)]:
    o = box(f"PitWallH{len(_pw)}", x0, x1, y0, y1, -6.0, -0.02, M_SOIL); o.location = SH; _pw.append(o)
# crack (hook): a jagged dark-orange line up the turret face, grows on "brought"
_cp = [Vector((KW + TT + 0.06, -KW - 0.8 + 0.9 * math.sin(k * 1.7), 0.5 + k * 2.4)) for k in range(14)]
CRACK = curve_obj("CrackH", [tuple(SH + p) for p in _cp], 0.09, emat("CrackGlow", (1.0, 0.35, 0.06), 6.0)[0]); no_shadow(CRACK)
grow_curve(CRACK, T_CRACK_H, 0.3); windows(CRACK, [(T_CRACK_H - 0.02, T_REL_H + 0.05)])
_cp2 = [Vector((KW + 0.8 + 0.7 * math.sin(k * 2.1), -KW - TT - 0.06, 0.5 + k * 2.4)) for k in range(14)]
CRACK2 = curve_obj("CrackH2", [tuple(SH + p) for p in _cp2], 0.09, bpy.data.materials["CrackGlow"]); no_shadow(CRACK2)
grow_curve(CRACK2, T_CRACK_H + 0.06, 0.3); windows(CRACK2, [(T_CRACK_H + 0.04, T_REL_H + 0.05)])

# =====================================================================================================
# SET B: the great tower with the mine section (y = -13 face), fire, collapse, rebuilt round
# =====================================================================================================
KEEP_B = keep_static("B", SB)
CORNER_B = corner_whole("B", SB)
CHUNKS_B = make_chunks("B", SB, T_REL, lean_deg=4.0, lean_d=0.4)
windows(CORNER_B, [(0, T_REL)])
for o_ in CHUNKS_B: windows_r(o_, [(T_REL, T_REBUILT - 0.05)])
YS = -13.0                                     # section plane
TZ0, TZ1 = -5.0, -2.5                          # tunnel floor / roof
def sbox(name, x0, x1, y0, y1, z0, z1, m_=None, top=None):
    o = box(name, x0, x1, y0, y1, z0, z1, m_ or M_SECB, top=top); o.location = SB; return o
SEC_B = [sbox("SecLeft", -40, 1, YS, 40, -14, 0, top=M_GRASS), sbox("SecBelow", 1, 50, YS, 40, -14, TZ0),
         sbox("SecBehindTunnel", 13, 50, -9, 40, TZ0, 0, top=M_GRASS), sbox("SecAboveTunnel", 13, 50, YS, -9, TZ1, 0, top=M_GRASS),
         sbox("SecBehindChamber", 1, 13, -1, 40, TZ0, 0, top=M_GRASS)]
_cc = Vector((7.0, (YS - 1) / 2, (TZ1 + 0) / 2))
CAVE = box("CaveRoof", 1 - _cc.x, 13 - _cc.x, YS - _cc.y, -1 - _cc.y, TZ1 - _cc.z, -_cc.z, M_SECB, top=M_GRASS); CAVE.location = SB + _cc
key(CAVE, "location", 1, SB + _cc, "LINEAR"); key(CAVE, "location", F(T_CAVE), SB + _cc, "LINEAR")
key(CAVE, "location", F(T_CAVE + 0.35), SB + _cc + Vector((0.2, -0.2, -(TZ1 - TZ0) + 0.35)), "LINEAR")
key(CAVE, "rotation_euler", F(T_CAVE), (0, 0, 0), "LINEAR"); key(CAVE, "rotation_euler", F(T_CAVE + 0.35), (math.radians(4), math.radians(4), 0), "LINEAR")
# tunnel lining: floor + back wall (scanned forest ground), the plug that shrinks as the miners dig
TFLOOR = sbox("TunnelFloor", 1, 50, YS, -1, TZ0 - 0.02, TZ0 + 0.04, M_TUN)
def dig_x(t): return 46.0 - (46.0 - 13.0) * ease((t - T_TUN0) / (T_TUN1 - T_TUN0))
PLUG = sbox("TunnelPlug", 0, 1, YS - 0.002, -9, TZ0 + 0.04, TZ1 + 0.002)
PLUG.location = SB
bake_loc(PLUG, lambda t: tuple(SB + Vector((dig_x(t), 0, 0))))
bake_scale(PLUG, lambda t: (max(0.01, 50.0 - dig_x(t)), 1, 1))
CPLUG = sbox("ChamberPlug", 1, 13, YS - 0.002, -1, TZ0 + 0.04, TZ1 + 0.002)
windows(CPLUG, [(0, T_PROP0 - 0.1)])
TRENCH = sbox("TrenchFloor", -40, 50, -40, YS, -15, -14, M_TUN)
FRONT_GROUND = [sbox("FrontG", -320, 320, -320, -40, -14, 0, M_SECB, top=M_GRASS), sbox("SideGL", -320, -40, -40, 40, -14, 0, M_SECB, top=M_GRASS),
                sbox("SideGR", 50, 320, -40, 40, -14, 0, M_SECB, top=M_GRASS), sbox("BackG", -320, 320, 40, 320, -14, 0, M_SECB, top=M_GRASS)]
TRENCH_FILL = sbox("TrenchFill", -40, 50, -40, YS, -14, 0, M_SECB, top=M_GRASS)
PIT_FILL = sbox("PitFill", 1, 13, YS, -1, TZ1, 0, M_SECB, top=M_GRASS)
windows(TRENCH_FILL, [(B17, DUR)]); windows(PIT_FILL, [(T_REBUILT - 0.05, DUR)])
windows_r(CAVE, [(0, T_REBUILT - 0.05)])
# timber props (tunnel + chamber), pop in one by one on "propped ... timber"
PROPS = []
_pp = [(x_, -11.2) for x_ in (40.0, 35.0, 30.0, 25.0, 20.0, 16.0)] + [(x_, y_) for x_ in (11.5, 8.5, 5.5, 2.5) for y_ in (-11.6, -7.0, -2.6)]
_pp.sort(key=lambda p: -p[0])
for k, (x_, y_) in enumerate(_pp):
    bm = bmesh.new(); add_box(bm, -0.16, 0.16, -0.16, 0.16, TZ0 + 0.04, TZ1 - 0.25)
    add_box(bm, -0.22, 0.22, -1.3 if y_ < -9 else -1.6, 1.3 if y_ < -9 else 1.6, TZ1 - 0.25, TZ1 - 0.01)
    o = mesh_obj(f"Prop{k:02d}", bm, M_PROP); o.location = SB + Vector((x_, y_ if y_ > -11.5 else -10.9, 0))
    t_ = T_PROP0 + (T_PROP1 - T_PROP0) * k / (len(_pp) - 1)
    in_chamber = x_ < 13
    windows(o, [(t_, T_CAVE + 0.05 if in_chamber else T_REBUILT - 0.05)])
    bake_scale(o, lambda t, t_=t_: (1, 1, max(0.01, pop(t, t_, 0.18))))
    PROPS.append(o)
# pig fat lumps packed between the props (pale, waxy), pop in on "packed ... pig fat"
FATS = []
rf = random.Random(4)
for k in range(22):
    x_ = rf.uniform(1.6, 12.4) if k < 16 else rf.uniform(14.0, 24.0); y_ = rf.uniform(-12.3, -2.0) if k < 16 else rf.uniform(-12.4, -9.6)
    r_ = rf.uniform(0.32, 0.55)
    o = sphere(f"Fat{k:02d}", r_, M_FAT, SB + Vector((x_, y_, TZ0 + r_ * 0.7)), sub=2, lump=0.3, seed=k); o.scale = (1.3, 1.0, 0.75)
    t_ = T_PACK + (T_FAT + 0.35 - T_PACK) * k / 21
    windows(o, [(t_, T_CAVE + 0.05)]); bake_scale(o, lambda t, t_=t_: (lambda s: (1.3 * s, s, 0.75 * s))(max(0.01, pop(t, t_, 0.2))))
    FATS.append(o)
ramp_keys(B_FAT.inputs["Emission Strength"], [(0, 0.0), (T_FIRE, 0.0), (T_FIRE + 0.8, 0.5), (T_CAVE, 1.2)])
insert_mix(M_FAT, (0.35, 0.18, 0.06), [(0, 0.0), (T_FIRE, 0.0), (T_CAVE, 0.6)])
# flames: emissive tongues flickering in the chamber and the tunnel mouth (+ the hook's base fire)
FLAME_SH = []
def flame_mesh(name, h, m_):
    bm = bmesh.new(); res = bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=0.35, radius2=0.0, depth=h, matrix=Matrix.Translation((0, 0, h / 2)))
    for v in bm.verts:
        z = v.co.z / h; v.co.x *= (1 + 0.6 * math.sin(z * math.pi)); v.co.y *= (1 + 0.6 * math.sin(z * math.pi))
    o = mesh_obj(name, bm, m_)
    for p_ in o.data.polygons: p_.use_smooth = True
    return no_shadow(o)
FLAMES = []
rfl = random.Random(9)
def add_flames(tag, base, pts, t_on, t_off, hmax=1.6, kmax=None):
    out = []
    for k, (x_, y_) in enumerate(pts):
        h = rfl.uniform(0.7, 1.0) * hmax
        o = flame_mesh(f"Flame{tag}{k}", h, M_FLAME if k % 3 else M_FLAME2); o.location = base + Vector((x_, y_, 0))
        ph = rfl.uniform(0, 6.28); t1 = t_on + 0.06 * k
        windows(o, [(t1, t_off)])
        bake_scale(o, lambda t, ph=ph, t1=t1: (lambda g: (g * (0.8 + 0.2 * math.sin(23 * t + ph)), g * (0.8 + 0.2 * math.cos(19 * t + ph)),
                                                          max(0.01, g * (0.75 + 0.3 * math.sin(31 * t + 2 * ph) + 0.15 * MN.noise(Vector((t * 4, ph, 0)))))))(ease((t - t1) / 0.4)))
        out.append(o)
    return out
FLAMES += add_flames("B", SB + Vector((0, 0, TZ0 + 0.05)), [(rfl.uniform(2, 12.5), rfl.uniform(-12.5, -2.2)) for _ in range(14)] + [(rfl.uniform(14, 24), rfl.uniform(-12.5, -9.8)) for _ in range(6)],
                     T_FIRE - 0.05, T_CAVE + 0.1, hmax=1.9)
FLAMES += add_flames("B2", SB + Vector((0, 0, TZ0 + 0.05)), [(rfl.uniform(14, 30), rfl.uniform(-12.5, -9.8)) for _ in range(6)], T_CAVE, B15, hmax=1.2)
FLAMES += add_flames("H", SH + Vector((0, 0, 0.0)), [(15.6 + rfl.uniform(-1.0, 1.0), -15.6 + rfl.uniform(-1.0, 1.0)) for _ in range(7)], 0.0, B2, hmax=1.4)
# rebuilt corner: L walls (newer stone) + round turret stacked course by course on "rebuilt"
REB = corner_whole("Rebuilt", SB, M_KEEPNEW, turret=False)
windows(REB, [(T_REBUILT - 0.05, DUR)])
bake_scale(REB, lambda t: (1, 1, max(0.01, ease((t - T_REBUILT + 0.05) / 0.9))))
REB.location = SB; [setattr(v, "co", v.co - SB) for v in REB.data.vertices]
NCOURSE = 14
RINGS = []
for k in range(NCOURSE):
    z0 = -1.0 + (TTH + 1.0) * k / NCOURSE; z1 = -1.0 + (TTH + 1.0) * (k + 1) / NCOURSE
    bm = bmesh.new(); add_cyl(bm, 3.3, z1 - z0 - 0.02, (KW, -KW, (z0 + z1) / 2), seg=40)
    if k == NCOURSE - 1:
        n = 11
        for j in range(n):
            a = 2 * math.pi * j / n
            for v in add_box(bm, -0.5, 0.5, 2.6, 3.3, z1, z1 + 1.3, 0, None, a - math.pi / 2, (0, 0, 0)): v.co.x += KW; v.co.y += -KW
    o = mesh_obj(f"RoundCourse{k:02d}", bm, M_KEEPNEW); o.location = SB
    for p_ in o.data.polygons: p_.use_smooth = abs(p_.normal.z) < 0.5
    t_ = T_REBUILT + 0.05 + (T_STILL - 0.35 - T_REBUILT) * k / (NCOURSE - 1)
    windows(o, [(t_, DUR)])
    zc = (z0 + z1) / 2
    bake_loc(o, lambda t, t_=t_: tuple(SB + Vector((0, 0, 3.0 * (1 - ease((t - t_) / 0.22))))))
    RINGS.append(o)

# =====================================================================================================
# SET C: studio compare (square vs round) + top-down fire lines
# =====================================================================================================
box("StudioFloor", -200, 200, -200, 200, -0.5, 0.0, M_STUDIO).location = SC
box("StudioBack", -200, 200, 60, 61, 0, 160, M_BACKDROP).location = SC
SQX, RDX = -7.0, 7.0
def studio_sq(name, cx, m_):
    bm = bmesh.new(); h = 3.2; add_box(bm, cx - h, cx + h, -h, h, 0, 14)
    for (axis, fixed, a0, a1, out) in [("x", -h, cx - h, cx + h, -1), ("x", h, cx - h, cx + h, 1), ("y", cx - h, -h, h, -1), ("y", cx + h, -h, h, 1)]:
        battlements(bm, axis, fixed, a0, a1, out, 14, mw=0.9, cw=0.7)
    for v in bm.verts: v.co += SC
    o = mesh_obj(name, bm, m_); bevel_mod(o, 0.05); return o
SQ_T = studio_sq("CompareSquare", SQX, M_SQT)
RD_T = round_tower("CompareRound", 0, 0, 3.4, 14, M_RDT, z0=0.0); RD_T.location = SC + Vector((RDX, 0, 0))
# top-down rays (beat 16): square faces shoot straight out (3 rays per face) and leave a blind wedge at each corner;
# the round tower's rays go all the way round
RAYS_SQ, RAYS_RD = [], []
def ray(name, start, ang, L, m_, t_):
    bm = bmesh.new(); add_box(bm, 0, 1, -0.11, 0.11, 0, 0.06)
    o = mesh_obj(name, bm, m_); o.location = SC + Vector(start); o.rotation_euler = (0, 0, ang); no_shadow(o)
    windows(o, [(t_ - 0.02, BEND)]); bake_scale(o, lambda t: (max(0.01, L * ease((t - t_) / 0.45)), 1, 1)); return o
k = 0
for ang in (0, math.pi / 2, math.pi, -math.pi / 2):
    for off in (-1.9, 0.0, 1.9):
        d = Vector((math.cos(ang), math.sin(ang), 0)); s = Vector((-d.y, d.x, 0))
        p = Vector((SQX, 0, 0.05)) + d * 3.25 + s * off
        RAYS_SQ.append(ray(f"RaySq{k}", tuple(p), ang, 8.0, M_CYAN, B16 + 0.25 + 0.03 * k)); k += 1
for j in range(20):
    ang = 2 * math.pi * j / 20; d = Vector((math.cos(ang), math.sin(ang), 0))
    RAYS_RD.append(ray(f"RayRd{j}", tuple(Vector((RDX, 0, 0.05)) + d * 3.45), ang, 8.0, M_CYAN, T_NOBLIND - 0.1 + 0.025 * j))
# blind wedge at the dig corner (+x, -y of the square) + red dig arrow
_wb2 = bmesh.new()
_wv = [_wb2.verts.new(SC + Vector(p)) for p in [(SQX + 3.3, -3.3, 0.04), (SQX + 3.3 + 8.0, -3.3, 0.04), (SQX + 3.3 + 8.0, -3.3 - 8.0, 0.04), (SQX + 3.3, -3.3 - 8.0, 0.04)]]
_wb2.faces.new(_wv); WEDGE = mesh_obj("BlindWedge", _wb2, M_WEDGE); no_shadow(WEDGE)
windows(WEDGE, [(T_NOCORNER - 0.05, B17)])
ramp_keys(B_WEDGE.inputs["Emission Strength"], [(0, 0.0), (T_NOCORNER - 0.05, 0.0), (T_NOCORNER + 0.3, 3.5), (T_NOCORNER + 0.9, 2.2)])
_db = bmesh.new(); add_seg(_db, (0, 0, 0), (5.2, 0, 0), 0.22, seg=10); add_cyl(_db, 0.6, 1.3, (5.85, 0, 0), seg=16, r2=0.0, axis="X")
DIGARR = mesh_obj("DigArrow", _db, M_RED); no_shadow(DIGARR)
DIGARR.location = SC + Vector((SQX + 11.5, -11.5, 0.5)); DIGARR.rotation_euler = (0, 0, math.radians(135))
windows(DIGARR, [(T_NOCORNER + 0.2, B17)])
bake_scale(DIGARR, lambda t: (max(0.01, ease((t - T_NOCORNER - 0.2) / 0.35)), 1, 1))
# base outlines (cyan) on "so" for the compare
_sqo = curve_obj("SqBaseOutline", [tuple(SC + Vector(p)) for p in [(SQX - 3.45, -3.45, 0.06), (SQX + 3.45, -3.45, 0.06), (SQX + 3.45, 3.45, 0.06), (SQX - 3.45, 3.45, 0.06)]], 0.09, M_CYAN, closed=True)
_rdo = curve_obj("RdBaseOutline", [tuple(SC + Vector((RDX + 4.0 * math.cos(a), 4.0 * math.sin(a), 0.06))) for a in [2 * math.pi * k / 48 for k in range(48)]], 0.09, M_CYAN, closed=True)
for o_ in (_sqo, _rdo): windows(o_, [(B15 + 0.3, B17)]); no_shadow(o_)

# =====================================================================================================
# particles: dust on both collapses, embers/sparks from the fires, digging debris, dust on the soil drop
# =====================================================================================================
DUST_DOT = sphere("DustPuff", 1.0, M_DUST, (0, 0, -20000), sub=2)
EMB_DOT = sphere("EmberDot", 1.0, M_EMBER, (0, 0, -20000), sub=1)
SOIL_DOT = sphere("SoilDot", 1.0, bpy.data.materials["Rock"], (0, 0, -20000), sub=1, lump=0.3, seed=2)
for tag, O, t_ in (("H", SH, T_REL_H), ("B", SB, T_REL)):
    e = emitter(f"CollapseDust{tag}", tuple(O + Vector((8.0, -8.0, 0.6))), 14.0, 14.0)
    tune(fx.particles(e, "dust", F(t_ + 0.15), F(t_ + 1.6), count=700), size=0.9, vel=2.2, grav=-0.02, life=110, rnd=1.0, brown=0.6, inst=DUST_DOT, srand=0.7, drag=0.3)
    e.show_instancer_for_render = False
    e2 = emitter(f"CollapseDustHi{tag}", tuple(O + Vector((9.0, -9.0, 14.0))), 6.0, 6.0)
    tune(fx.particles(e2, "dust", F(t_ + 0.4), F(t_ + 1.4), count=260), size=0.8, vel=1.0, grav=0.05, life=80, rnd=1.0, brown=0.8, inst=DUST_DOT, srand=0.7, drag=0.4)
    e2.show_instancer_for_render = False
for tag, loc, t_a, t_b, cnt in (("B", SB + Vector((7.0, -7.0, TZ0 + 0.3)), T_FIRE, T_CAVE + 1.5, 500), ("H", SH + Vector((15.6, -15.6, 0.3)), 0.0, B2, 300)):
    e = emitter(f"Embers{tag}", tuple(loc), 10.0 if tag == "B" else 3.0, 9.0 if tag == "B" else 3.0)
    tune(fx.particles(e, "sparks", F(t_a) if t_a > 0 else 1, F(t_b), count=cnt), size=0.05, vel=2.5, grav=-0.15, life=40, rnd=0.8, brown=1.2, inst=EMB_DOT, srand=0.6)
    e.show_instancer_for_render = False
DIGE = emitter("DigDebris", tuple(SB + Vector((46, -11.0, TZ0 + 1.2))), 0.2, 2.6, rot=(0, math.radians(-90), 0))
bake_loc(DIGE, lambda t: tuple(SB + Vector((dig_x(t) - 0.1, -11.0, TZ0 + 1.2))))
tune(fx.particles(DIGE, "mud", F(T_TUN0), F(T_TUN1), count=260), size=0.09, vel=1.6, grav=1.0, life=30, rnd=0.6, inst=SOIL_DOT, srand=0.6)
DIGE.show_instancer_for_render = False
# point lights for the fires (orange flicker) and the murder-hole glow
def plight(name, loc, rgb, radius=0.5):
    d_ = bpy.data.lights.new(name, "POINT"); d_.color = rgb; d_.shadow_soft_size = radius
    o = bpy.data.objects.new(name, d_); scene.collection.objects.link(o); o.location = loc; return o, d_
_, FL_B1 = plight("FireLightB1", SB + Vector((7, -9, TZ0 + 1.2)), (1.0, 0.45, 0.12), 1.0)
_, FL_B2 = plight("FireLightB2", SB + Vector((20, -11, TZ0 + 1.0)), (1.0, 0.45, 0.12), 1.0)
_, FL_H = plight("FireLightH", SH + Vector((16.2, -16.8, 1.4)), (1.0, 0.45, 0.12), 0.6)
def flick(t, base, t_on, t_off, seed):
    if not (t_on <= t < t_off): return 0.0
    return base * ease((t - t_on) / 0.4) * (0.75 + 0.25 * math.sin(17 * t + seed) * math.sin(5.3 * t + 2 * seed))
bake_scalar(FL_B1, "energy", [flick(t, 9000.0, T_FIRE, T_CAVE + 0.3, 1.0) for t in TS])
bake_scalar(FL_B2, "energy", [flick(t, 5000.0, T_FIRE + 0.2, B15, 2.0) for t in TS])
bake_scalar(FL_H, "energy", [flick(t, 6000.0, -1.0, B2, 3.0) for t in TS])
_, PL_LAMP = plight("TunnelLamp", SB + Vector((30, -9.5, TZ1 - 0.4)), (1.0, 0.75, 0.45), 0.3)
bake_scalar(PL_LAMP, "energy", [600.0 if B12 <= t < T_CAVE else 0.0 for t in TS])

# =====================================================================================================
# rigid bodies: both corner collapses (hook + beat 14), baked
# =====================================================================================================
PASSIVE = GH + [PIT_H, PIT_H_WALLS] + _pw + [KEEP_H, KEEP_B] + SEC_B + [CAVE, TFLOOR]
for o_ in CHUNKS_H + CHUNKS_B + PASSIVE: o_.hide_viewport = False; o_.hide_set(False)
fx.rigid(CHUNKS_H + CHUNKS_B, passive=PASSIVE, mass=40.0, friction=0.5, bounce=0.08)
for o_ in CHUNKS_H + CHUNKS_B:
    if o_.rigid_body:
        o_.rigid_body.collision_shape = "BOX"; o_.rigid_body.use_margin = True; o_.rigid_body.collision_margin = 0.01
        o_.rigid_body.linear_damping = 0.08; o_.rigid_body.angular_damping = 0.15
for o_ in PASSIVE:
    if o_.rigid_body: o_.rigid_body.use_margin = True; o_.rigid_body.collision_margin = 0.01
for o_ in (PIT_H, CAVE):
    if o_.rigid_body: o_.rigid_body.kinematic = True
def hold_until(o, t_):
    if not o.rigid_body: return
    o.rigid_body.kinematic = True; o.keyframe_insert("rigid_body.kinematic", frame=1); o.keyframe_insert("rigid_body.kinematic", frame=F(t_))
    o.rigid_body.kinematic = False; o.keyframe_insert("rigid_body.kinematic", frame=F(t_) + 1)
for o_ in CHUNKS_H: hold_until(o_, T_REL_H)
for o_ in CHUNKS_B: hold_until(o_, T_REL)
try:
    rw = scene.rigidbody_world; rw.substeps_per_frame = 8; rw.solver_iterations = 12
except Exception as e: print("[fx] rigid world tune skipped", e)

# =====================================================================================================
# world (two Poly Haven HDRIs mixed per set) + sun + fills
# =====================================================================================================
fx.hdri("kloofendal_48d_partly_cloudy_puresky", strength=1.0)
WN = scene.world.node_tree
_env1 = next(n for n in WN.nodes if n.type == "TEX_ENVIRONMENT"); _bg1 = next(n for n in WN.nodes if n.type == "BACKGROUND")
_map = next(n for n in WN.nodes if n.type == "MAPPING"); _out = next(n for n in WN.nodes if n.type == "OUTPUT_WORLD")
_hp2 = os.path.join(HERE, "..", "..", "pipeline3d", "assets", "polyhaven", "belfast_sunset_puresky", "belfast_sunset_puresky.hdr")
MIXW = None
if os.path.isfile(_hp2) and _bg1.outputs["Background"].links:
    _map2 = WN.nodes.new("ShaderNodeMapping"); _tc = next(n for n in WN.nodes if n.type == "TEX_COORD"); WN.links.new(_tc.outputs["Generated"], _map2.inputs["Vector"])
    _env2 = WN.nodes.new("ShaderNodeTexEnvironment"); _env2.image = bpy.data.images.load(_hp2, check_existing=True)
    WN.links.new(_map2.outputs["Vector"], _env2.inputs["Vector"])
    _bg2 = WN.nodes.new("ShaderNodeBackground"); WN.links.new(_env2.outputs["Color"], _bg2.inputs["Color"])
    MIXW = WN.nodes.new("ShaderNodeMixShader"); WN.links.new(_bg1.outputs["Background"], MIXW.inputs[1]); WN.links.new(_bg2.outputs["Background"], MIXW.inputs[2])
    WN.links.new(MIXW.outputs["Shader"], _out.inputs["Surface"])
    print("[fx] hdri belfast_sunset_puresky (mixed per set)")
else:
    print("[fx] hdri belfast_sunset skipped: missing, day sky only")
# HDRI sun azimuths (measured from the files): kloofendal -34.3 deg (elev 48), belfast -37.7 deg (elev 2). Rotate each per set so the sun
# comes from where the shot needs it (azimuth = atan2(y, x) of the direction toward the sun).
HDRI_AZ1, HDRI_AZ2 = -34.3, -37.7
SUN_AZ = {"A": -150.0, "A11": -35.0, "H": -40.0, "B": -60.0, "C": -120.0, "END": -105.0}
def world_state(t):
    s = set_at(t)
    if s == "A" and t >= B18: return ("END", 0.88, 0.7, 0.6)              # golden hour pull-out
    if s == "A" and B11 <= t < B12: return ("A11", 0.0, 1.0, 1.0)         # soil section: sun from the south-east
    if s == "A": return ("A", 0.0, 1.0, 1.0)
    if s == "C": return ("C", 0.0, 0.25, 0.25)
    return (s, 1.0, 1.0, 0.32)                                             # H, B: dusk
WS_ = [world_state(t) for t in TS]
bake_socket(WN, _map.inputs["Rotation"], [math.radians(HDRI_AZ1 - SUN_AZ[s[0]]) for s in WS_], index=2)
bake_socket(WN, _bg1.inputs["Strength"], [s[2] for s in WS_])
if MIXW:
    bake_socket(WN, MIXW.inputs["Fac"], [s[1] for s in WS_])
    bake_socket(WN, _map2.inputs["Rotation"], [math.radians(HDRI_AZ2 - SUN_AZ[s[0]]) for s in WS_], index=2)
    bake_socket(WN, _bg2.inputs["Strength"], [s[3] for s in WS_])
# warm low sun lamp for the dusk sets (the sunset HDRI's own sun sits on the horizon and is weak) + golden end
sun_d = bpy.data.lights.new("Sun", "SUN"); sun_d.angle = math.radians(1.2)
SUN = bpy.data.objects.new("Sun", sun_d); scene.collection.objects.link(SUN)
def sun_state(t):
    s = world_state(t)[0]
    if s in ("H", "B"): return (math.radians(82.0), SUN_AZ[s], 4.2, (1.0, 0.55, 0.28))
    if s == "END": return (math.radians(78.0), SUN_AZ["END"], 3.4, (1.0, 0.68, 0.38))
    if s == "C": return (math.radians(50.0), SUN_AZ["C"], 1.4, (1.0, 0.95, 0.9))
    return (math.radians(55.0), SUN_AZ["A"], 0.0, (1.0, 0.95, 0.88))
SS_ = [sun_state(t) for t in TS]
# a SUN lamp shines along its local -Z: rotate X by the zenith angle, then Z so it comes from azimuth az
bake(SUN, "rotation_euler", 0, [s[0] for s in SS_]); bake(SUN, "rotation_euler", 1, [0.0] * FRAMES)
bake(SUN, "rotation_euler", 2, [math.radians(s[1] + 90.0) for s in SS_])
bake_scalar(sun_d, "energy", [s[2] for s in SS_])
for ax in range(3): bake(sun_d, "color", ax, [s[3][ax] for s in SS_])
# studio key + rim (Set C)
def area(name, loc, size, energy, rgb=(1, 1, 1), target=None):
    d_ = bpy.data.lights.new(name, "AREA"); d_.size = size; d_.energy = energy; d_.color = rgb
    o = bpy.data.objects.new(name, d_); scene.collection.objects.link(o); o.location = loc
    if target: o.rotation_euler = (Vector(target) - o.location).to_track_quat("-Z", "Y").to_euler()
    return o, d_
area("StudioKey", SC + Vector((-25, -30, 30)), 18, 2.2e4, (1.0, 0.95, 0.88), SC + Vector((0, 0, 6)))
area("StudioRim", SC + Vector((20, 35, 25)), 14, 1.6e4, (0.75, 0.85, 1.0), SC + Vector((0, 0, 8)))
area("StudioTop", SC + Vector((0, -5, 45)), 25, 1.2e4, (1.0, 1.0, 1.0), SC)
# section fill lights (so the cut faces are not black at dusk)
_, FILL_B = area("SectionFillB", SB + Vector((16, -30, -1.0)), 24, 0.0, (1.0, 0.85, 0.7), SB + Vector((16, -13, -3.5)))
bake_scalar(FILL_B, "energy", [1.3e4 if (B12 <= t < B15) else 0.0 for t in TS])
_, FILL_G = area("GateSectionFill", (14, -36, 9), 8, 0.0, (1.0, 0.92, 0.82), (0, -31, 4))
bake_scalar(FILL_G, "energy", [5.0e3 if (B9 <= t < B10) else 0.0 for t in TS])
_, FILL_H = area("HookFill", SH + Vector((40, -30, 10)), 20, 0.0, (1.0, 0.7, 0.5), SH + Vector((10, -10, 12)))
bake_scalar(FILL_H, "energy", [1.2e4 if t < B2 else 0.0 for t in TS])
fx.glare(threshold=1.0, strength=0.5, size=7)
for o_ in scene.objects:
    if o_.type == "LIGHT" and o_.data.type != "SUN":
        try: o_.visible_camera = False; o_.visible_glossy = False
        except Exception: pass

# =====================================================================================================
# camera (shots: (t, loc, target, lens[, "cut"])); rotation baked (no constraint) so the label projection is exact
# =====================================================================================================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
cam_d.clip_start = 0.2; cam_d.clip_end = 3000; cam_d.sensor_fit = "AUTO"; cam_d.sensor_width = 36.0
def orbit(center, r, h, a_deg):
    a = math.radians(a_deg); return (center[0] + r * math.cos(a), center[1] + r * math.sin(a), center[2] + h)
Hh = lambda x, y, z: tuple(SH + Vector((x, y, z)))
Bb = lambda x, y, z: tuple(SB + Vector((x, y, z)))
Cc = lambda x, y, z: tuple(SC + Vector((x, y, z)))
SHOTS = [
    (0.0, Hh(52, -58, 2.2), Hh(9, -11, 13), 30),                                        # hook: low push-in on the corner at dusk, fire at its base
    (B2 - 0.02, Hh(40, -46, 3.2), Hh(8, -9, 12), 30),
    (B2, orbit((0, 0, 0), 125, 62, -118), (0, -4, 2), 24, "cut"),                       # wide drone orbit of the castle
    (B3 - 0.02, orbit((0, 0, 0), 118, 56, -72), (0, -2, 2), 24),
    (B3, (-50, -60, 12), (-33, -33, 9.5), 42, "cut"),                                  # tight on the SW tower corner, "?" morph
    (B4 - 0.02, (-47, -56, 11.5), (-33, -33, 9.0), 45),
    (B4, (-55, -22, 5.5), (-31.5, -6, 5.5), 30, "cut"),                                # outside face of the west wall, slow slide
    (B5 - 0.02, (-55, -14, 6.0), (-31.5, 0, 5.5), 30),
    (B5, (-35.5, -15.5, 8.5), (-30.2, 0, 4.4), 28, "cut"),                             # the wall splits: section (skins + rubble core)
    (B6 - 0.02, (-34.0, -13.0, 7.5), (-30.0, 0, 4.4), 30),
    (B6, (10.0, -25.5, 15.0), (20.0, -33.0, 10.8), 24, "cut"),                         # up on the wall-walk: merlons + crenels, arrows out
    (B7 - 0.02, (11.0, -25.8, 14.6), (20.5, -33.0, 10.8), 25),
    (B7, (37, -24, 92), (32, 0, 0), 36, "cut"),                                        # top-down on the east wall + towers
    (B8 - 0.02, (37, -22, 86), (32, 0, 0), 36),
    (B8, (4.0, -66, 3.0), (0.0, -36, 6.0), 26, "cut"),                                 # front of the gatehouse: portcullis drops
    (B9 - 0.02, (3.0, -60, 2.8), (0.0, -36, 5.4), 26),
    (B9, (12.5, -33.5, 4.0), (0.0, -30.5, 4.6), 22, "cut"),                            # gate passage section: murder holes
    (B10 - 0.02, (11.8, -32.8, 3.9), (0.0, -30.5, 4.5), 23),
    (B10, (-32, -92, 9.0), (-3, -52, 1.5), 26, "cut"),                                 # wide low over the moat: ram + siege tower stop
    (B11 - 0.02, (-29, -88, 8.5), (-3, -52, 1.8), 27),
    (B11, (46, -76, 7.0), (12, -46, -4.0), 24, "cut"),                                 # the ground drops away: soil section under the moat
    (B12 - 0.02, (44, -73, 6.0), (12, -46, -4.5), 25),
    (B12, Bb(42, -36, -3.0), Bb(18, -12, 1.5), 22, "cut"),                             # Set B: great tower + mine tunnel advancing
    (B13 - 0.02, Bb(38, -34, -3.5), Bb(16, -12, 1.0), 23),
    (B13, Bb(13, -27, -2.6), Bb(10, -11, -3.7), 24, "cut"),                            # props + fat + fire in the chamber
    (B14 - 0.02, Bb(12, -24.5, -2.8), Bb(9.5, -11, -3.7), 26),
    (B14, Bb(30, -50, 4), Bb(8, -8, 9.0), 24, "cut"),                                  # collapse: props snap, the corner falls
    (B15 - 0.02, Bb(33, -55, 5), Bb(8, -8, 8.0), 24),
    (B15, Cc(0, -46, 8.5), Cc(0, 0, 7.0), 34, "cut"),                                  # studio compare: square vs round
    (B16 - 0.02, Cc(0, -43, 8.0), Cc(0, 0, 7.0), 35),
    (B16, Cc(3.0, -0.5, 52), Cc(0, -0.5, 0), 30, "cut"),                               # top-down: blind wedge vs full cover
    (B17 - 0.02, Cc(2.8, -0.5, 49), Cc(0, -0.5, 0), 30),
    (B17, Bb(44, -52, 10), Bb(6, -6, 15), 26, "cut"),                                  # Set B dusk: rebuilt round, slow orbit
    (B18 - 0.02, Bb(54, -30, 13), Bb(6, -6, 16), 26),
    (B18, (75, -68, 26), (12, 8, 6), 26, "cut"),                                       # CTA pull-out over the whole castle, golden
    (DUR, (118, -118, 55), (6, 6, 5), 26),
]
SHOTS.sort(key=lambda s: s[0])
cam_loc, cam_tgt, cam_lens = [], [], []
for t in TS:
    k = max(i for i, s in enumerate(SHOTS) if s[0] <= t + 1e-6)
    l0, g0, n0 = Vector(SHOTS[k][1]), Vector(SHOTS[k][2]), SHOTS[k][3]
    if k + 1 < len(SHOTS) and not (len(SHOTS[k + 1]) > 4 and SHOTS[k + 1][4] == "cut"):
        t0_, t1 = SHOTS[k][0], SHOTS[k + 1][0]
        u = ease((t - t0_) / (t1 - t0_)) if t1 > t0_ else 1.0
        if k == 0: u = clamp01((t - t0_) / (t1 - t0_)) ** 0.85          # hook moves from frame 1
        if SHOTS[k][0] == B2:                                              # drone orbit: arc, not chord
            a = -118 + (-72 + 118) * u; l0 = Vector(orbit((0, 0, 0), 125 - 7 * u, 62 - 6 * u, a))
        else: l0 = l0.lerp(Vector(SHOTS[k + 1][1]), u)
        g0, n0 = g0.lerp(Vector(SHOTS[k + 1][2]), u), n0 + (SHOTS[k + 1][3] - n0) * u
    cam_loc.append(l0); cam_tgt.append(g0); cam_lens.append(n0)
def look_at(l, g, t):
    f = (g - l).normalized()
    up = Vector((0, 0, 1))
    if abs(f.z) > 0.9: up = Vector((-1, 0, 0)) if set_at(t) == "C" else Vector((0, 1, 0))
    x = f.cross(up).normalized(); y = x.cross(f).normalized()
    M = Matrix((x, y, -f)).transposed()
    return M.to_euler()
cam_rot = [look_at(l, g, t) for l, g, t in zip(cam_loc, cam_tgt, TS)]
for ax in range(3):
    bake(cam, "location", ax, [v[ax] for v in cam_loc]); bake(cam, "rotation_euler", ax, [r_[ax] for r_ in cam_rot])
bake_scalar(cam_d, "lens", cam_lens)
cam_d.dof.use_dof = True
bake_scalar(cam_d, "dof.focus_distance", [(g - l).length for l, g in zip(cam_loc, cam_tgt)])
bake_scalar(cam_d, "dof.aperture_fstop", [max(5.6, min(22.0, 0.25 * (g - l).length)) for l, g in zip(cam_loc, cam_tgt)])

# ================= render settings =================
fx.engine("cycles")
r = scene.render
use_gpu = False
if "--cpu" not in ARGS:
    cp = bpy.context.preferences.addons["cycles"].preferences
    for dev in ("OPTIX", "CUDA"):
        try:
            cp.compute_device_type = dev; cp.get_devices()
            if any(d.type == dev for d in cp.devices): use_gpu = True; break
        except Exception: continue
    if use_gpu:
        for d in cp.devices: d.use = d.type == cp.compute_device_type
scene.cycles.device = "GPU" if use_gpu else "CPU"
if not use_gpu:
    try: r.compositor_device = "CPU"
    except Exception: pass
print("Cycles device:", scene.cycles.device)
scene.cycles.samples = int(arg("--samples", "24")); scene.cycles.use_adaptive_sampling = True; scene.cycles.adaptive_threshold = 0.03
scene.cycles.use_denoising = True
try: scene.cycles.denoiser = "OPTIX" if use_gpu else "OPENIMAGEDENOISE"
except Exception: pass
scene.cycles.max_bounces = 8; scene.cycles.transmission_bounces = 6; scene.cycles.transparent_max_bounces = 16; scene.cycles.volume_bounces = 0
scene.cycles.glossy_bounces = 4; scene.cycles.diffuse_bounces = 3
scene.cycles.caustics_reflective = False; scene.cycles.caustics_refractive = False
try: scene.cycles.sample_clamp_indirect = 8.0
except Exception: pass
r.use_persistent_data = True
r.resolution_x, r.resolution_y, r.resolution_percentage = 1080, 1920, 100
r.fps = FPS; scene.frame_start, scene.frame_end = 1, FRAMES
r.use_motion_blur = False
r.image_settings.file_format = "PNG"
scene.view_settings.view_transform = "AgX"
try: scene.view_settings.look = "AgX - Medium High Contrast"
except Exception: pass
scene.view_settings.exposure = float(arg("--exposure", "0.0"))
prefs.keyframe_new_interpolation_type = "BEZIER"
for o_ in scene.objects:
    if o_.name.startswith("fx_") and o_.name.endswith("_dot"): o_.hide_render = True; o_.location = (0, 0, -20000)
linearize_all()
print("[build] scene built in", round(time.time() - T0, 1), "s")

# ================= simulations =================
print("[fx] Mantaflow not used: the moat is an animated water plane (no shot needs a fluid sim)")
if "--no-rigid-bake" in ARGS: print("[fx] bake_rigid deferred")
else:
    _t0 = time.time(); fx.bake_rigid(max(1, F(T_REL_H) - 3), min(FRAMES, F(B15) + 20)); print("[fx] bake_rigid", round(time.time() - _t0, 1), "s")

# ---------- export cues (hero_from_scene.py stops here) ----------
# ================= export =================
AP = {"x_rubble": (-30.0, -0.05, 3.6), "x_mortar": (-29.55, -0.05, 7.4), "x_skin": (-31.15, -0.05, 1.6), "x_walk": (17.0, -29.4, WH + 0.05),
      "x_groove": (-2.05, GROOVE_Y, 3.4), "x_rocks": (0, HOLES_Y[0], 1.8), "x_water": (0, HOLES_Y[1], 2.6), "x_sand": (0, HOLES_Y[2], 4.2),
      "x_holes": (0, HOLES_Y[1], PH), "x_tunnel": Bb(21, YS, (TZ0 + TZ1) / 2), "x_props": Bb(8.5, -11.6, TZ1 - 0.9), "x_fat": Bb(7, YS, TZ0 + 0.4),
      "x_corner": Bb(KW, -KW - TT, 18), "x_round": (30, 30, 8), "x_moat": (-20, -46, WL), "x_portcullis": (0, GROOVE_Y, 3.0)}
def project(p, fr):
    """exact pinhole projection with the baked camera (sensor fit AUTO = 36 mm across the 1920 px height)"""
    l, rot, f = cam_loc[fr], cam_rot[fr], cam_lens[fr]
    q = rot.to_matrix().transposed() @ (Vector(p) - l)
    if q.z >= -1e-3: return [-9999, -9999]
    k = f / 36.0 * 1920.0
    return [round(540 + k * q.x / -q.z, 1), round(960 - k * q.y / -q.z, 1)]
anchors = {k: [project(p_, fr) for fr in range(FRAMES)] for k, p_ in AP.items()}
# check against Blender's own projection on a few frames
try:
    from bpy_extras.object_utils import world_to_camera_view
    for fr in (10, F(B5) + 20, F(B13) + 10):
        scene.frame_set(fr); p = world_to_camera_view(scene, cam, Vector(AP["x_rubble"]))
        print("PROJ check", fr, anchors["x_rubble"][fr - 1], [round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)])
    scene.frame_set(1)
except Exception as e: print("proj check skipped", e)
RR = lambda a, b: [round(a, 3), round(b, 3)]
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4]}
for i, b in enumerate(B[:18]): events[f"b{i + 1}"] = round(b, 3)
events.update({"crack_h": round(T_CRACK_H, 3), "slump_h": round(T_REL_H, 3), "flash": [round(x, 3) for x in T_FLASH], "qmark": round(T_QM + 0.1, 3),
               "split": round(T_SPLIT, 3), "arrow_grow": round(T_TEN, 3), "arrows": [round(x, 3) for x in T_ARROWS], "fire_lines": round(T_SHOOT2, 3),
               "ladder_hit": round(T_HIT, 3), "zone_cyan": round(T_NOBODY, 3), "portcullis_drop": round(T_DROP, 3), "portcullis_slam": round(T_DROP + 0.42, 3),
               "holes_glow": round(T_HOLES, 3), "rocks": round(T_ROCKS, 3), "water": round(T_WATER, 3), "sand": round(T_SAND, 3),
               "roll": RR(T_ROLL0, T_STOP), "stop": round(T_STOP, 3), "soil_drop": round(T_DROPD, 3), "dig": RR(T_TUN0, T_TUN1),
               "props": [round(T_PROP0 + (T_PROP1 - T_PROP0) * k / (len(_pp) - 1), 3) for k in range(len(_pp))],
               "fat": RR(T_PACK, T_FAT + 0.35), "fire": round(T_FIRE, 3), "burn": round(T_BURN, 3), "cave": round(T_CAVE, 3), "collapse": round(T_REL, 3),
               "fell": round(T_FELL, 3), "round": round(T_ROUND, 3), "rays_sq": round(B16 + 0.25, 3), "wedge": round(T_NOCORNER, 3), "rays_rd": round(T_NOBLIND - 0.1, 3),
               "rebuilt": RR(T_REBUILT, T_STILL - 0.35), "cta": round(B18, 3)})
json.dump({"fps": FPS, "frames": FRAMES, "duration": DUR, "vo_offset": VO, "cues": C, "events": events, "anchors": anchors},
          open(os.path.join(HERE, "timeline.json"), "w"))
print("EVENTS", events, "DUR", DUR, "FRAMES", FRAMES)
save = arg("--save")
if save: bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(save))
out = arg("--out", os.path.join(HERE, "checks"))
if not os.path.isabs(out): out = os.path.join(HERE, out)
fx.upgrade(os.path.join(HERE, "upgrade.json"))   # shake windows (hook slump + beat-14 collapse only)
if "--stills" in ARGS:
    os.makedirs(out, exist_ok=True)
    r.resolution_percentage = int(arg("--pct", "25"))
    for fr in [int(x) for x in arg("--stills").split(",")]:
        scene.frame_set(fr); r.filepath = os.path.join(out, f"still_{fr:04d}.png")
        t0 = time.time(); bpy.ops.render.render(write_still=True); print("STILL", fr, round(time.time() - t0, 1))
if "--anim" in ARGS:
    if "--range" in ARGS: scene.frame_start, scene.frame_end = [int(x) for x in arg("--range").split(",")]
    r.filepath = os.path.join(out, "f_"); bpy.ops.render.render(animation=True)
