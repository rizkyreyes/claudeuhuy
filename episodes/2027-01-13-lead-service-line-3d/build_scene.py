# Lead service line (3d-137): "Millions of American homes still get their water through a lead pipe."
# 1 unit = 1 m. Three sets, far apart so no shot ever sees another set:
#   Set A (origin)            older two-story US house on a lawn, sidewalk, curb, asphalt street, neighbours along the street. The ground is
#                             cut on the plane y = 0 along the pipe route (camera on the -y side): cast-iron water main under the street (its
#                             end pokes out of the cut face), corporation stop + gooseneck, the service line (dull grey lead, slightly wavy)
#                             under the parkway to the curb stop + valve box, under the lawn through the block foundation into the basement,
#                             shutoff + meter. Dashed gold property line on the lawn. Across the street a newer house gets a copper line (1986).
#                             The utility half is swapped for copper on beat 15 (dig dust, shake).
#   Set B (0, 0, -6000)       macro of the lead pipe cut lengthwise (axis vertical, flow downward): grey lead wall, mineral crust (scale) with
#                             a cyan glow, scatter deposits growing (orthophosphate), lead specks behind it, flow + orthophosphate particles,
#                             crust cracks into rigid flakes, red specks escape into the flow.
#   Set C (0, 0, -3000)       basement corner under a kitchen: block wall, the lead pipe through the wall to the shutoff valve + meter, the
#                             kitchen above (counter, glass of water) for the x-ray hook push-in; a floating key scratches a silver streak,
#                             a floating magnet touches the pipe, slides off and falls (rigid).
# No people, no hands (the key and the magnet float on their own), no logos, no utility names, no numerals in 3D. Mantaflow: none.
# Cues: every PLAN.md beat cue is a word, resolved as the next occurrence after the previous beat's cue (nearest the plan time when the
#   word repeats). All words are also exported as cues "word", "word2", ... (n-th occurrence) in timeline.json.
# Run from the episode folder:
#   blender -b -y -P build_scene.py -- --save scene.blend [--stills f1,f2 --pct 25 --samples 8 --out checks] [--anim --out frames] [--cpu]
#   [--no-rigid-bake] (the rigid cache lives in the .blend / memory; nothing is written to the episode folder)
import bpy, bmesh, json, math, os, random, sys, time
from mathutils import Vector, Matrix, Euler, noise as MN

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
arg = lambda n, d=None: ARGS[ARGS.index(n) + 1] if n in ARGS else d
HERE = os.path.dirname(os.path.abspath(__file__))
WORDS = json.load(open(os.path.join(HERE, "assets", "vo", "audio_meta.json"), encoding="utf-8"))["scenes"][0]["words"]
FPS, VO = 30, 0.25
DUR = round(WORDS[-1]["end"] + VO + 1.1, 2)      # spoken FOLLOW line, then ~1.1 s fade (VO 72.82 s -> video ~74.25 s)
FRAMES = int(round(DUR * FPS))
F = lambda t: max(1, int(round(t * FPS)) + 1)
random.seed(137)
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
PLAN = [("millions", 0.0), ("and", 3.8), ("stick", 8.5), ("heres", 11.4), ("a", 14.2), ("thats", 20.0), ("for", 21.6), ("in", 24.2),
        ("so", 29.4), ("most", 31.3), ("the", 37.6), ("but", 39.8), ("in", 43.0), ("and", 49.4), ("you", 54.4), ("so", 58.6),
        ("find", 60.2), ("shiny", 65.6), ("then", 69.0), ("follow", 71.0)]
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
(B1, B2, B3, B4, B5, B6, B7, B8, B9, B10, B11, B12, B13, B14, B15, B16, B17, B18, B19, B20, BEND) = B
SC = Vector((0, 0, -3000)); SB = Vector((0, 0, -6000))
T_LEADRED = c("lead"); T_XRAY0, T_XRAY1 = 0.9, 1.5
T_CRUSTGLOW = c("thin")
T_KEY0, T_KEY1 = B3 + 0.1, B4 - 0.2
T_MAIN = c("main"); T_BRANCH = c("branches"); T_VALVE = c("valve"); T_HOUSE = c("house")
T_GOLD = B6 + 0.1; T_GREY0, T_GREY1 = B7 + 0.3, c("lead3")
T_1986 = c("1986"); T_BANNED = c("banned"); T_NEW = c("new"); T_OLD = c("old")
T_ORTHO = c("orthophosphate"); T_GROW0 = c("add"); T_GROW1 = c("wall")
T_STAYS = c("stays"); T_WARM = c("change"); T_CRACK = c("crust2"); T_BREAK = c("break"); T_REL = c("down") + 0.05
T_FLINT = c("2014"); T_CORR = c("corrosion"); T_LEACH = c("leached")
T_SPLIT = c("split"); T_UTIL = c("utility"); T_PROP = c("property"); T_YOU = c("you2")                     # "You own the rest" (the 1st "you" is in "a quick test you can do")
T_FIX = c("fixing"); T_SWAP1 = c("half") + 0.45; T_LAWN = c("lead7")
T_METER = c("meter"); T_SHUT = c("shutoff2"); T_SCRATCH = c("scratch"); T_KEYC = c("key2")
T_SHINY = c("shiny"); T_MAG = c("magnet"); T_WONT = c("wont"); T_MREL = c("stick2") - 0.02; T_COULD = c("could")
T_CALL = c("call")
T_KEYIN0 = T_SHUT - 0.1                                  # key floats in while the valve is named
T_SCR0, T_SCR1 = T_SCRATCH + 0.1, T_KEYC + 0.05          # the scratch stroke
T_MAGIN = T_SHINY + 0.2
print("T", dict(red=T_LEADRED, crack=T_CRACK, rel=T_REL, fix=T_FIX, scratch=T_SCRATCH, mag=T_MAG, mrel=T_MREL))

def set_at(t):
    if t < B2: return "C"
    if t < B3: return "B"
    if t < B4: return "C"
    if t < B9: return "A"
    if t < B14: return "B"
    if t < B16: return "A"
    if t < B19: return "C"
    return "A"

# =====================================================================================================
# materials
# =====================================================================================================
M_INVIS, _ = mat("Invisible", (0, 0, 0), 1.0, alpha=0.0)
def metal(m_, met=0.8, rough=None):
    b_ = bsdf_of(m_); b_.inputs["Metallic"].default_value = met
    if rough is not None:
        for l_ in list(b_.inputs["Roughness"].links): m_.node_tree.links.remove(l_)
        b_.inputs["Roughness"].default_value = rough
    return m_
M_ASPH = pbr("asphalt_02", 0.35, 0.3, "Asphalt")
M_WALK = pbr("brushed_concrete", 0.5, 0.35, "Sidewalk")
M_CURB = pbr("concrete_floor_worn_001", 0.6, 0.3, "Curb")
M_BLOCK = pbr("concrete_block_wall", 0.45, 0.3, "FoundationBlock")
M_SLAB = pbr("concrete_floor_worn_001", 0.45, 0.35, "BasementSlab")
M_GRASS = pbr("leafy_grass", 0.35, 0.2, "Lawn"); grade(M_GRASS, 1.5, 0.95, (0.66, 0.95, 0.45))
M_FARGRASS = pbr("leafy_grass", 0.08, 0.2, "FarLawn"); grade(M_FARGRASS, 1.5, 0.9, (0.62, 0.95, 0.42))
M_BASE = pbr("brown_mud_dry", 0.8, 0.3, "RoadBase"); grade(M_BASE, 0.35, 0.95)
M_SIDING = pbr("weathered_plank_siding", 0.45, 0.25, "Siding"); grade(M_SIDING, 0.35, 1.25, (0.86, 0.9, 0.96))
M_SIDING2 = pbr("weathered_plank_siding", 0.45, 0.2, "SidingYellow"); grade(M_SIDING2, 0.6, 1.2, (1.0, 0.9, 0.66))
M_SIDING3 = pbr("weathered_plank_siding", 0.45, 0.2, "SidingSage"); grade(M_SIDING3, 0.5, 1.1, (0.75, 0.88, 0.76))
M_BRICK = pbr("red_brick_03", 0.7, 0.3, "Brick")
M_ROOF = pbr("roof_tiles_14", 0.45, 0.3, "Roof"); grade(M_ROOF, 0.6, 0.7)
M_WOOD = pbr("rough_wood", 0.9, 0.3, "Joists", bright=1.1)
M_MAIN = metal(pbr("rusty_metal_02", 0.9, 0.4, "WaterMainIron"), 0.6); grade(M_MAIN, 0.45, 0.42)
B_MAIN = bsdf_of(M_MAIN); B_MAIN.inputs["Emission Color"].default_value = (*CYAN, 1)
ramp_keys(B_MAIN.inputs["Emission Strength"], [(0, 0.0), (T_MAIN - 0.1, 0.0), (T_MAIN + 0.3, 2.2), (B6 - 0.2, 1.4), (B6, 0.0)])
M_IRON = metal(pbr("rusty_metal_02", 1.6, 0.4, "CastIron", bright=0.6), 0.6); grade(M_IRON, 0.45, 0.6)
def lead_mat(name, rep=2.0):
    m_ = metal(pbr("metal_plate_02", rep, 0.3, name), 0.45); grade(m_, 0.1, 1.25, (0.86, 0.9, 0.97))
    b_ = bsdf_of(m_); b_.inputs["Emission Color"].default_value = (*GOLD, 1); return m_, b_
M_LEADU, B_LEADU = lead_mat("LeadUtility")
M_LEADP, B_LEADP = lead_mat("LeadPrivate")
for b_, col14 in ((B_LEADU, CYAN), (B_LEADP, GOLD)):
    ecol_keys(b_, [(0, GOLD), (B14 - 0.1, GOLD), (B14, col14)])
ramp_keys(B_LEADU.inputs["Emission Strength"], [(0, 0.0), (T_GOLD - 0.05, 0.0), (T_GOLD + 0.25, 2.2), (T_GREY0, 2.2), (T_GREY1, 0.0),
                                                 (T_UTIL - 0.05, 0.0), (T_UTIL + 0.3, 1.8)])
ramp_keys(B_LEADP.inputs["Emission Strength"], [(0, 0.0), (T_GOLD - 0.05, 0.0), (T_GOLD + 0.25, 2.2), (T_GREY0, 2.2), (T_GREY1, 0.0),
                                                 (T_YOU - 0.1, 0.0), (T_YOU + 0.2, 2.0), (T_FIX, 1.8), (T_FIX + 0.5, 0.5), (T_LAWN - 0.1, 0.5),
                                                 (T_LAWN + 0.15, 4.0), (T_LAWN + 0.6, 1.8), (B16, 2.0), (B19 + 0.2, 0.8), (B19 + 0.7, 2.6), (B20 + 1.0, 2.2)])
ecol_keys(B_LEADP, [(T_FIX + 0.4, GOLD), (T_FIX + 0.8, RED)])
M_LEADC, B_LEADC = lead_mat("LeadBasement", 0.9)                     # Set C: the pipe that lights red in the hook
B_LEADC.inputs["Emission Color"].default_value = (*RED, 1)
ramp_keys(B_LEADC.inputs["Emission Strength"], [(0, 0.0), (T_LEADRED - 0.05, 0.0), (T_LEADRED + 0.2, 6.0), (B2 - 0.3, 3.0), (B2, 0.0),
                                                 (T_COULD - 0.05, 0.0), (T_COULD + 0.25, 4.5), (B19, 3.0)])
def copper_mat(name, keys):
    m_, b_ = mat(name, (0.42, 0.13, 0.035), 0.38, metallic=0.6, emit_rgb=(1.0, 0.36, 0.05))
    noise_bump(m_, 40.0, 0.08); ramp_keys(b_.inputs["Emission Strength"], keys); return m_
M_COPN = copper_mat("CopperNeighbour", [(0, 0.0), (T_NEW - 0.05, 0.0), (T_NEW + 0.2, 0.8), (B9 - 0.4, 0.5), (B9, 0.1)])
M_COPU = copper_mat("CopperUtility", [(0, 0.0), (T_FIX - 0.05, 0.0), (T_FIX + 0.2, 0.45), (T_SWAP1 + 0.3, 0.15), (B16, 0.12), (B20 + 1.0, 0.3)])
M_COPH = copper_mat("CopperHouse", [(0, 0.0)])
M_BRASS, _ = mat("Brass", (0.78, 0.56, 0.24), 0.32, metallic=1.0); noise_bump(M_BRASS, 30.0, 0.1)
M_REDWHEEL, _ = mat("ValveWheel", (0.07, 0.075, 0.08), 0.45, metallic=0.6)
M_METERLID, _ = mat("MeterLid", (0.12, 0.2, 0.3), 0.4, metallic=0.4)
M_GLASS, _ = mat("Glass", (0.95, 0.98, 1.0), 0.02)
bsdf_of(M_GLASS).inputs["Transmission Weight"].default_value = 1.0; bsdf_of(M_GLASS).inputs["IOR"].default_value = 1.5
M_DRINK, B_DRINK = mat("GlassWater", (0.85, 0.95, 1.0), 0.02, emit_rgb=CYAN)
B_DRINK.inputs["Transmission Weight"].default_value = 1.0; B_DRINK.inputs["IOR"].default_value = 1.33
M_WINGLASS, _ = mat("WindowGlass", (0.06, 0.08, 0.1), 0.05, metallic=0.2)
M_TRIM, _ = mat("WhiteTrim", (0.86, 0.85, 0.82), 0.45); noise_bump(M_TRIM, 8.0, 0.05)
M_DOOR, _ = mat("FrontDoor", (0.35, 0.06, 0.05), 0.4)
M_PAINT, _ = mat("KitchenPaint", (0.55, 0.5, 0.42), 0.75); noise_bump(M_PAINT, 25.0, 0.04)
M_COUNTER, _ = mat("Countertop", (0.22, 0.22, 0.24), 0.25); noise_bump(M_COUNTER, 60.0, 0.05, ((0.16, 0.16, 0.17), (0.34, 0.33, 0.33)))
M_LEAF, _ = mat("Leaves", (0.07, 0.15, 0.04), 0.8); noise_bump(M_LEAF, 2.0, 0.6, ((0.04, 0.1, 0.025), (0.13, 0.22, 0.06)))
M_BARK, _ = mat("Bark", (0.12, 0.085, 0.06), 0.9); noise_bump(M_BARK, 9.0, 0.4)
M_ROOT, _ = mat("Root", (0.2, 0.13, 0.08), 0.85); noise_bump(M_ROOT, 14.0, 0.3)
M_TUFT, _ = mat("GrassTuft", (0.12, 0.22, 0.05), 0.7)
M_ROCK, _ = mat("Pebble", (0.2, 0.18, 0.15), 0.85); noise_bump(M_ROCK, 6.0, 0.5, ((0.09, 0.08, 0.07), (0.25, 0.22, 0.18)))
M_PIT, _ = mat("PitFloor", (0.03, 0.026, 0.022), 0.95)
M_LINEY, _ = mat("LaneYellow", (0.85, 0.62, 0.12), 0.6)
M_GOLDL, B_GOLDL = emat("PropertyLine", GOLD, 0.0)
ramp_keys(B_GOLDL.inputs["Emission Strength"], [(0, 0.0), (T_SPLIT - 0.05, 0.0), (T_SPLIT + 0.25, 9.0), (T_SPLIT + 0.8, 5.0)])
M_CYAN, B_CYAN = emat("CyanFlow", CYAN, 7.0)
M_WATERDISC, _ = emat("MainWaterEnd", (0.3, 0.8, 1.0), 2.5)
M_BULB, _ = emat("Bulb", (1.0, 0.82, 0.55), 25.0)
M_WINLIGHT, _ = emat("KitchenWindowLight", (0.9, 0.95, 1.0), 2.2)
M_BACKDROP, _ = mat("Backdrop", (0.01, 0.011, 0.014), 0.9)
M_DUST, _ = mat("DigDust", (0.3, 0.22, 0.14), 1.0)
M_SILVER, B_SILVER = mat("ScratchSilver", (0.97, 0.97, 1.0), 0.08, metallic=1.0, emit_rgb=(0.92, 0.96, 1.0))
B_SILVER.inputs["Emission Strength"].default_value = 1.6
M_KEY, _ = mat("KeyBrass", (0.8, 0.55, 0.2), 0.3, metallic=1.0); noise_bump(M_KEY, 200.0, 0.05)
M_MAGNET, _ = mat("MagnetRed", (0.62, 0.04, 0.03), 0.3, metallic=0.3)
M_MAGTIP, _ = mat("MagnetTip", (0.8, 0.8, 0.82), 0.22, metallic=1.0)
# x-ray: the kitchen floor/cabinets go see-through during the hook push-in
def xray(m_, keys):
    b_ = bsdf_of(m_); b_.inputs["Emission Color"].default_value = (*CYAN, 1)
    ramp_keys(b_.inputs["Alpha"], keys)
    ramp_keys(b_.inputs["Emission Strength"], [(t_, 0.0 if v > 0.9 else 0.25) for t_, v in keys])
XR = [(0, 1.0), (T_XRAY0, 1.0), (T_XRAY1, 0.07), (B2 - 0.05, 0.07), (B2, 1.0)]
M_XWOOD = pbr("rough_wood", 0.9, 0.3, "XrayFloor", bright=1.1); xray(M_XWOOD, XR)
M_XCAB, _ = mat("XrayCabinet", (0.32, 0.4, 0.36), 0.45); xray(M_XCAB, XR)
M_XCOUNTER, _ = mat("XrayCountertop", (0.22, 0.22, 0.24), 0.25); xray(M_XCOUNTER, XR)
# soil section: bands (topsoil, clay, sandy subsoil) overlaid on the scanned soil
def soil_section_mat(name):
    m_ = pbr("excavated_soil_wall", 0.45, 0.3, name)
    nt = m_.node_tree; N = nt.nodes; b = bsdf_of(m_)
    geo = N.new("ShaderNodeNewGeometry"); sp = N.new("ShaderNodeSeparateXYZ"); nt.links.new(geo.outputs["Position"], sp.inputs["Vector"])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.5; tc = N.new("ShaderNodeTexCoord"); nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    a2 = N.new("ShaderNodeMath"); a2.operation = "MULTIPLY_ADD"; a2.inputs[1].default_value = 0.5
    nt.links.new(nz.outputs["Fac"], a2.inputs[0]); nt.links.new(sp.outputs["Z"], a2.inputs[2])
    cr = N.new("ShaderNodeValToRGB"); E = cr.color_ramp.elements
    E[0].position = 0.0; E[0].color = (0.55, 0.42, 0.28, 1)      # sandy subsoil at depth
    E[1].position = 1.0; E[1].color = (0.13, 0.085, 0.055, 1)    # dark topsoil
    e2 = E.new(0.55); e2.color = (0.5, 0.3, 0.17, 1)             # clay
    e3 = E.new(0.86); e3.color = (0.24, 0.15, 0.09, 1)
    mrng = N.new("ShaderNodeMapRange"); mrng.inputs["From Min"].default_value = -9.0; mrng.inputs["From Max"].default_value = 0.2
    nt.links.new(a2.outputs[0], mrng.inputs["Value"]); nt.links.new(mrng.outputs["Result"], cr.inputs["Fac"])
    lk = b.inputs["Base Color"].links
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "OVERLAY"; mx.inputs["Factor"].default_value = 0.85
    if lk: nt.links.new(lk[0].from_socket, mx.inputs["A"])
    nt.links.new(cr.outputs["Color"], mx.inputs["B"])
    br = N.new("ShaderNodeHueSaturation"); br.inputs["Value"].default_value = 1.2; br.inputs["Saturation"].default_value = 0.9; nt.links.new(mx.outputs["Result"], br.inputs["Color"])
    nt.links.new(br.outputs["Color"], b.inputs["Base Color"])
    return m_
M_SOIL = soil_section_mat("SoilSection")

# =====================================================================================================
# SET A: street, yard, house, ground section along the pipe route (cut plane y = 0, camera on -y)
# =====================================================================================================
XS0, XS1 = -17.15, -3.85            # street block (curb to curb, outer faces)
XH0, XH1, YH1 = 11.7, 22.3, 10.3    # house footprint (foundation outer faces)
ZB = -2.6                           # basement floor bottom
XPL = -0.9                          # property line
XMAIN, ZMAIN, RMAIN = -10.5, -1.8, 0.18
XCS = -3.3                          # curb stop / valve box
YEND = 60.0
# soil block
box("SoilAcross", -120, XS0, 0, YEND, -30, -0.05, M_SOIL)
box("SoilStreet", XS0, XS1, 0, YEND, -30, -0.45, M_SOIL)
box("SoilYard", XS1, XH0, 0, YEND, -30, -0.05, M_SOIL)
box("SoilUnderBasement", XH0, XH1, 0, YEND, -30, ZB, M_SOIL)
box("SoilBehindHouse", XH0, XH1, YH1, YEND, ZB, -0.05, M_SOIL)
box("SoilBackyard", XH1, 120, 0, YEND, -30, -0.05, M_SOIL)
# turf (grass top, soil sides) and hard surfaces
for nm, r_ in [("TurfAcross", (-120, XS0, 0, YEND)), ("TurfParkway", (XS1, -2.6, 0, YEND)), ("TurfLawn", (-1.2, XH0, 0, YEND)),
               ("TurfSide", (XH0, XH1, YH1, YEND)), ("TurfBack", (XH1, 120, 0, YEND))]:
    box(nm, *r_, -0.05, 0.1, M_SOIL, top=M_GRASS)
box("Sidewalk", -2.6, -1.2, 0, YEND, -0.2, 0.11, M_WALK, bevel=0.01)
for k in range(int(YEND / 1.5)):
    box(f"WalkJoint{k}", -2.6, -1.2, 1.5 * k - 0.006, 1.5 * k + 0.006, 0.105, 0.112, M_PIT)
box("RoadBase", XS0, XS1, 0, YEND, -0.45, -0.12, M_BASE)
box("Asphalt", -17.0, -4.0, 0, YEND, -0.12, 0.0, M_ASPH)
box("CurbEast", -4.0, XS1, 0, YEND, -0.45, 0.15, M_CURB, bevel=0.02)
box("CurbWest", XS0, -17.0, 0, YEND, -0.45, 0.15, M_CURB, bevel=0.02)
for k in range(int(YEND / 6)):
    box(f"LaneDash{k}", XMAIN - 0.06, XMAIN + 0.06, 6 * k + 1.0, 6 * k + 4.0, 0.0, 0.006, M_LINEY)
# far ground, pit floor in front of the cut
grid_hf("FarGround", -500, 500, YEND, 500, 25.0, lambda x, y: 0.1 + 0.8 * MN.noise(Vector((x / 90, y / 90, 0.3))) * clamp01((y - YEND) / 80), M_FARGRASS)
box("FarSideW", -500, -120, 0, YEND, -30, 0.1, M_FARGRASS)
box("FarSideE", 120, 500, 0, YEND, -30, 0.1, M_FARGRASS)
box("PitFloor", -500, 500, -500, 0, -30.4, -30.0, M_PIT)
# ---------- the house (older two-story, side gable to the street) ----------
box("FoundFront", XH0, XH0 + 0.3, 0, YH1, ZB, 0.4, M_BLOCK)
box("FoundBack", XH1 - 0.3, XH1, 0, YH1, ZB, 0.4, M_BLOCK)
box("FoundRear", XH0, XH1, YH1 - 0.3, YH1, ZB, 0.4, M_BLOCK)
box("BasementSlab", XH0 + 0.3, XH1 - 0.3, 0, YH1 - 0.3, ZB, ZB + 0.1, M_SLAB)
box("SillJoists", XH0 + 0.3, XH1 - 0.3, 0, YH1 - 0.3, 0.12, 0.4, M_WOOD)
HOUSE = box("HouseWalls", XH0, XH1, 0, YH1, 0.4, 6.2, M_SIDING)
prism_xz("HouseGable", [(XH0, 6.2), (XH1, 6.2), ((XH0 + XH1) / 2, 8.9)], 0, YH1, M_SIDING)
prism_xz("HouseRoof", [(XH0 - 0.45, 5.95), (XH0 - 0.45, 6.1), ((XH0 + XH1) / 2, 9.15), (XH1 + 0.45, 6.1), (XH1 + 0.45, 5.95), ((XH0 + XH1) / 2, 8.95)],
         -0.35, YH1 + 0.35, M_ROOF)
box("Chimney", 19.6, 20.5, 6.0, 6.9, 6.0, 9.9, M_BRICK, bevel=0.02)
box("ChimneyCap", 19.5, 20.6, 5.9, 7.0, 9.9, 10.0, M_CURB)
def window(name, face, a0, a1, z0, z1):
    """window on the y = 0 face (face 'y') or the x = XH0 face (face 'x'): white trim, dark glass, sill"""
    if face == "y":
        box(name + "Trim", a0 - 0.1, a1 + 0.1, -0.06, 0.01, z0 - 0.1, z1 + 0.1, M_TRIM)
        box(name + "Glass", a0, a1, -0.075, -0.05, z0, z1, M_WINGLASS)
        box(name + "Bar", (a0 + a1) / 2 - 0.025, (a0 + a1) / 2 + 0.025, -0.09, -0.06, z0, z1, M_TRIM)
        box(name + "Rail", a0, a1, -0.09, -0.06, (z0 + z1) / 2 - 0.025, (z0 + z1) / 2 + 0.025, M_TRIM)
        box(name + "Sill", a0 - 0.15, a1 + 0.15, -0.12, 0.01, z0 - 0.16, z0 - 0.1, M_TRIM)
    else:
        box(name + "Trim", XH0 - 0.06, XH0 + 0.01, a0 - 0.1, a1 + 0.1, z0 - 0.1, z1 + 0.1, M_TRIM)
        box(name + "Glass", XH0 - 0.075, XH0 - 0.05, a0, a1, z0, z1, M_WINGLASS)
        box(name + "Bar", XH0 - 0.09, XH0 - 0.06, (a0 + a1) / 2 - 0.025, (a0 + a1) / 2 + 0.025, z0, z1, M_TRIM)
        box(name + "Sill", XH0 - 0.12, XH0 + 0.01, a0 - 0.15, a1 + 0.15, z0 - 0.16, z0 - 0.1, M_TRIM)
for i, (a0, a1) in enumerate([(13.3, 14.6), (19.4, 20.7)]):
    window(f"WinSideL{i}", "y", a0, a1, 1.3, 2.8); window(f"WinSideU{i}", "y", a0, a1, 3.9, 5.3)
window("WinAttic", "y", 16.5, 17.5, 6.6, 7.6)
for i, (a0, a1) in enumerate([(1.2, 2.5), (6.6, 7.9)]):
    window(f"WinFrontL{i}", "x", a0, a1, 1.3, 2.8)
for i, (a0, a1) in enumerate([(1.2, 2.5), (4.4, 5.7), (7.6, 8.9)]):
    window(f"WinFrontU{i}", "x", a0, a1, 3.9, 5.3)
for z_ in (0.4, 3.35, 6.2):
    box(f"CornerBoard{z_}", XH0 - 0.05, XH0 + 0.12, -0.05, 0.12, 0.4, 6.2, M_TRIM)
box("FrontDoor", XH0 - 0.06, XH0 + 0.01, 4.0, 5.0, 0.4, 2.55, M_DOOR)
box("DoorTrim", XH0 - 0.05, XH0 + 0.01, 3.88, 5.12, 0.4, 2.67, M_TRIM)
box("Porch", 9.9, XH0, 2.9, 6.1, -0.05, 0.38, M_CURB, bevel=0.02)
for k in range(2): box(f"Step{k}", 9.5 - 0.35 * k, 9.9, 3.6, 5.4, -0.05, 0.26 - 0.13 * k, M_CURB, bevel=0.01)
for yy in (3.0, 6.0): box(f"PorchPost{yy}", 10.0, 10.15, yy - 0.075, yy + 0.075, 0.38, 3.0, M_TRIM)
prism_yz("PorchRoof", [(2.7, 2.98), (6.3, 2.98), (6.3, 3.06), (2.7, 3.06)], 9.8, XH0, M_ROOF)
# basement: hanging bulb + a few things so the section is not empty
cyl("WaterHeater", 0.3, 1.5, (20.6, 8.6, ZB + 0.85), M_TRIM, seg=24)
box("Furnace", 17.0, 18.2, 8.6, 9.6, ZB + 0.1, ZB + 1.7, M_IRON)
box("BasementStair", 15.0, 16.0, 6.4, 9.5, ZB + 0.1, ZB + 0.5, M_WOOD)
for k in range(6): box(f"Stair{k}", 15.0, 16.0, 6.4 + 0.45 * k, 6.85 + 0.45 * k, ZB + 0.1, ZB + 0.5 + 0.43 * k, M_WOOD)
sphere("BasementBulb", 0.06, M_BULB, (16.8, 3.0, -0.05), sub=2)
# neighbours (no basement shown; the one across the street is the "new" house that gets copper)
def house_simple(tag, x0, x1, y0, y1, h, msid, ridge="y"):
    box(tag + "Slab", x0, x1, y0, y1, -0.05, 0.35, M_CURB)
    box(tag + "Walls", x0 + 0.05, x1 - 0.05, y0 + 0.05, y1 - 0.05, 0.35, h, msid)
    if ridge == "y":
        prism_xz(tag + "Gable", [(x0 + 0.05, h), (x1 - 0.05, h), ((x0 + x1) / 2, h + 2.3)], y0 + 0.05, y1 - 0.05, msid)
        prism_xz(tag + "Roof", [(x0 - 0.4, h - 0.2), (x0 - 0.4, h - 0.05), ((x0 + x1) / 2, h + 2.55), (x1 + 0.4, h - 0.05), (x1 + 0.4, h - 0.2), ((x0 + x1) / 2, h + 2.35)],
                 y0 - 0.35, y1 + 0.35, M_ROOF)
    else:
        prism_yz(tag + "Gable", [(y0 + 0.05, h), (y1 - 0.05, h), ((y0 + y1) / 2, h + 2.3)], x0 + 0.05, x1 - 0.05, msid)
        prism_yz(tag + "Roof", [(y0 - 0.4, h - 0.2), (y0 - 0.4, h - 0.05), ((y0 + y1) / 2, h + 2.55), (y1 + 0.4, h - 0.05), (y1 + 0.4, h - 0.2), ((y0 + y1) / 2, h + 2.35)],
                 x0 - 0.35, x1 + 0.35, M_ROOF)
    face_x = x1 if x1 < 0 else x0
    sgn = 1 if x1 < 0 else -1
    for k, yy in enumerate([y0 + 1.5, (y0 + y1) / 2, y1 - 2.5]):
        box(f"{tag}Win{k}", min(face_x, face_x + sgn * 0.06), max(face_x, face_x + sgn * 0.06), yy, yy + 1.1, 1.2, 2.6, M_WINGLASS)
house_simple("NewHouse", -31.0, -21.0, 0.0, 10.0, 3.3, M_SIDING2, ridge="y")
for k in range(3):
    box(f"NewHouseSideWin{k}", -29.5 + 3.2 * k, -28.4 + 3.2 * k, -0.04, 0.01, 1.2, 2.5, M_WINGLASS)
house_simple("NbrA", -31.0, -21.0, 18.0, 28.0, 5.6, M_SIDING3, ridge="x")
house_simple("NbrB", -30.0, -21.5, 36.0, 45.0, 3.4, M_SIDING, ridge="y")
house_simple("NbrC", 12.0, 22.0, 20.0, 30.0, 5.8, M_SIDING2, ridge="x")
house_simple("NbrD", 12.5, 21.0, 38.0, 47.0, 3.4, M_SIDING3, ridge="y")
# trees, bushes, street lamp, mailbox
def tree(tag, x, y, h=6.0, r=2.4):
    cyl(tag + "Trunk", 0.18, h * 0.55, (x, y, h * 0.27), M_BARK, seg=12, r2=0.12)
    for k in range(5):
        a = 2 * math.pi * k / 5
        sphere(f"{tag}Crown{k}", r * (0.75 + 0.15 * (k % 2)), M_LEAF, (x + 0.9 * math.cos(a), y + 0.9 * math.sin(a), h * 0.62 + 0.4 * (k % 3)), sub=2, lump=0.25, seed=k + int(x))
tree("YardTree", 4.5, 4.0, 7.0, 2.3)
tree("StreetTreeA", -3.2, 14.0, 6.5, 2.0); tree("StreetTreeB", -3.2, 32.0, 6.5, 2.1); tree("StreetTreeC", -17.9, 24.0, 6.0, 2.0)
for k, yy in enumerate([1.0, 2.2, 7.6, 8.8]):
    sphere(f"Bush{k}", 0.55, M_LEAF, (XH0 - 0.6, yy, 0.45), sub=2, lump=0.3, seed=40 + k)
cyl("LampPole", 0.07, 5.5, (-3.5, 22.0, 2.85), M_IRON, seg=10)
box("MailPost", -1.05, -0.95, 6.5, 6.6, 0.1, 1.15, M_WOOD)
box("MailBox", -1.2, -0.8, 6.38, 6.72, 1.1, 1.38, M_IRON)
# roots of the yard tree reaching the cut face (they stay above the pipe)
for k, pts in enumerate([[(4.5, 1.0, -0.05), (3.6, 0.05, -0.35), (2.4, 0.0, -0.6), (1.6, 0.0, -0.72)],
                         [(4.6, 1.0, -0.05), (5.4, 0.05, -0.4), (6.6, 0.0, -0.55), (7.4, 0.0, -0.8)],
                         [(4.5, 0.8, -0.1), (4.3, 0.02, -0.5), (4.0, 0.0, -0.85)]]):
    curve_obj(f"Root{k}", pts, 0.05 - 0.008 * k, M_ROOT)
# ---------- pipes ----------
MAIN = cyl("WaterMain", RMAIN, YEND + 4.0, (XMAIN, (YEND - 4.0) / 2, ZMAIN), M_MAIN, seg=40, axis="Y")
cyl("WaterMainBore", RMAIN - 0.03, 0.02, (XMAIN, -4.01, ZMAIN), M_WATERDISC, seg=32, axis="Y")
for k, yy in enumerate([-2.2, 4.0]):
    cyl(f"MainBell{k}", RMAIN + 0.035, 0.25, (XMAIN, yy, ZMAIN), M_MAIN, seg=40, axis="Y")
cyl("CorpStop", 0.045, 0.16, (XMAIN, 0, ZMAIN + RMAIN + 0.05), M_BRASS, seg=16)
def lead_path():
    pts = [(XMAIN, 0, ZMAIN + RMAIN + 0.12), (XMAIN + 0.03, 0, -1.42), (XMAIN + 0.25, 0, -1.28), (XMAIN + 0.6, 0, -1.22), (XMAIN + 1.0, 0, -1.27),
           (XMAIN + 1.35, 0, -1.24)]
    x = XMAIN + 1.8
    while x < XH0 - 0.2:
        pts.append((x, 0, -1.22 + 0.05 * math.sin(1.15 * x) + 0.022 * math.sin(3.3 * x + 1.0))); x += 0.45
    pts += [(XH0, 0, -1.22), (XH0 + 0.3, 0, -1.22), (XH0 + 0.5, 0, -1.2), (XH0 + 0.6, 0, -1.1), (XH0 + 0.62, 0, -0.82)]
    return pts
LP = lead_path()
iPL = next(i for i, p in enumerate(LP) if p[0] >= XPL)
P_PL = (XPL, 0, LP[iPL - 1][2] + (LP[iPL][2] - LP[iPL - 1][2]) * (XPL - LP[iPL - 1][0]) / (LP[iPL][0] - LP[iPL - 1][0]))
LP_U = LP[:iPL] + [P_PL]
LP_P = [P_PL] + LP[iPL:]
RLEAD = 0.05
LEAD_U = curve_obj("LeadUtility", LP_U, RLEAD, M_LEADU)
LEAD_P = curve_obj("LeadPrivate", LP_P, RLEAD, M_LEADP)
for o_ in (LEAD_U, LEAD_P):
    o_.data.bevel_resolution = 4
    try: o_.data.bevel_factor_mapping_start = "SPLINE"; o_.data.bevel_factor_mapping_end = "SPLINE"
    except Exception: pass
# basement end: shutoff (brass), meter, house copper
XV = XH0 + 0.62
cyl("SetAShutoff", 0.075, 0.16, (XV, 0, -0.74), M_BRASS, seg=16)
cyl("SetAShutoffWheel", 0.09, 0.03, (XV + 0.12, 0, -0.74), M_REDWHEEL, seg=16, axis="X")
cyl("SetANipple", 0.045, 0.2, (XV, 0, -0.58), M_BRASS, seg=12)
cyl("SetAMeter", 0.1, 0.38, (XV + 0.24, 0, -0.45), M_BRASS, seg=24, axis="X")
cyl("SetAMeterLid", 0.09, 0.06, (XV + 0.24, 0, -0.33), M_METERLID, seg=24)
curve_obj("SetAHouseCopper", [(XV, 0, -0.5), (XV + 0.05, 0, -0.45), (XV + 0.45, 0, -0.45), (XV + 1.4, 0, -0.45), (XV + 1.5, 0, -0.35), (XV + 1.5, 0, 0.1)], 0.035, M_COPH)
# curb stop + valve box
cyl("CurbStop", 0.075, 0.26, (XCS, 0, -1.22), M_BRASS, seg=16, axis="X")
cyl("CurbStopStem", 0.025, 0.2, (XCS, 0, -1.08), M_BRASS, seg=10)
VBOX = cyl("ValveBox", 0.085, 1.12, (XCS, 0, -0.43), M_IRON, seg=24)
cyl("ValveBoxLid", 0.12, 0.03, (XCS, 0, 0.115), M_IRON, seg=24)
# copper lines: the new house across the street (1986) and the utility half swap (beat 15)
_cn = [(XMAIN, 0, ZMAIN + RMAIN + 0.12), (XMAIN - 0.03, 0, -1.42), (XMAIN - 0.25, 0, -1.28), (XMAIN - 0.6, 0, -1.22)]
_cn += [(x, 0, -1.22) for x in [XMAIN - 1.5 - 1.0 * k for k in range(10)]] + [(-21.6, 0, -1.22), (-21.75, 0, -1.1), (-21.8, 0, -0.08)]
COPN = curve_obj("CopperNew", _cn, 0.045, M_COPN)
_cu = [(XMAIN, 0, ZMAIN + RMAIN + 0.12), (XMAIN + 0.03, 0, -1.42), (XMAIN + 0.25, 0, -1.28), (XMAIN + 0.6, 0, -1.22)]
_cu += [(x, 0, -1.22) for x in [XMAIN + 1.5 + 1.0 * k for k in range(int(XPL - XMAIN - 1.5) + 1)] if x < XPL - 0.05] + [(XPL, 0, P_PL[2])]
COPU = curve_obj("CopperUtility", _cu, 0.058, M_COPU)
for o_ in (COPN, COPU):
    try: o_.data.bevel_factor_mapping_end = "SPLINE"
    except Exception: pass
grow_curve(COPN, T_NEW, 1.3); windows(COPN, [(T_NEW - 0.02, DUR)])
grow_curve(COPU, T_FIX + 0.05, T_SWAP1 - T_FIX - 0.05); windows(COPU, [(T_FIX, DUR)])
bake_scalar(LEAD_U.data, "bevel_factor_start", [min(0.999, ease((t - T_FIX - 0.05) / (T_SWAP1 - T_FIX - 0.05))) for t in TS])
windows(LEAD_U, [(0, T_SWAP1 + 0.05)])
_cp = cyl("CouplingPL", 0.065, 0.14, P_PL, M_BRASS, seg=16, axis="X"); windows(_cp, [(T_SWAP1 - 0.1, DUR)])
# property line: dashes on the lawn + down the cut face (beat 14 on)
_db = bmesh.new()
for k in range(30): add_box(_db, XPL - 0.05, XPL + 0.05, 0.15 + 0.85 * k, 0.6 + 0.85 * k, 0.1, 0.125)
z_ = 0.05
while z_ > -1.75:
    add_box(_db, XPL - 0.04, XPL + 0.04, -0.03, -0.005, z_ - 0.22, z_, 0); z_ -= 0.36
PLINE = mesh_obj("PropertyLine", _db, M_GOLDL); no_shadow(PLINE)
windows(PLINE, [(T_SPLIT - 0.05, B16), (B19, DUR)])
# flow: cyan arrows riding the main (beat 4), cyan trail + arrow head along the service line (beat 5)
def arrow_mesh(name, L=0.32, r=0.09):
    bm = bmesh.new(); add_cyl(bm, r, L, (0, 0, 0), seg=16, r2=0.0, axis="Z"); o = mesh_obj(name, bm, M_CYAN); no_shadow(o); return o
for k in range(4):
    a = arrow_mesh(f"MainArrow{k}"); a.rotation_euler = (-math.pi / 2, 0, 0)           # cone tip along +y
    ph = k / 4.0
    bake_loc(a, lambda t, ph=ph: (XMAIN, -4.0 + 4.6 * ((t * 0.45 + ph) % 1.0), ZMAIN + RMAIN + 0.12))
    windows(a, [(T_MAIN - 0.05, B5 + 0.6)])
TRAIL = curve_obj("FlowTrail", [(p[0], -0.07, p[2]) for p in LP], 0.03, M_CYAN); no_shadow(TRAIL)
try: TRAIL.data.bevel_factor_mapping_end = "SPLINE"
except Exception: pass
grow_curve(TRAIL, T_BRANCH, T_HOUSE + 0.2 - T_BRANCH); windows(TRAIL, [(T_BRANCH - 0.05, B6 + 0.15)])
_seg = [Vector(p) for p in LP]; _cum = [0.0]
for a_, b_ in zip(_seg[:-1], _seg[1:]): _cum.append(_cum[-1] + (b_ - a_).length)
def along(u):
    s = clamp01(u) * _cum[-1]
    for i in range(len(_cum) - 1):
        if s <= _cum[i + 1]:
            f_ = (s - _cum[i]) / max(1e-6, _cum[i + 1] - _cum[i]); return _seg[i].lerp(_seg[i + 1], f_), (_seg[i + 1] - _seg[i]).normalized()
    return _seg[-1], (_seg[-1] - _seg[-2]).normalized()
HEAD = arrow_mesh("FlowHead", 0.3, 0.1)
def head_state(t):
    p, d = along(ease((t - T_BRANCH) / (T_HOUSE + 0.2 - T_BRANCH)))
    return p + Vector((0, -0.07, 0)), d.to_track_quat("Z", "Y").to_euler()
bake_loc(HEAD, lambda t: tuple(head_state(t)[0])); bake_rot(HEAD, lambda t: tuple(head_state(t)[1]))
windows(HEAD, [(T_BRANCH - 0.05, B6)])
# scatter: grass tufts on the lawns, pebbles in the soil face, trees far out
_tb = bmesh.new()
for k in range(5):
    a = 2 * math.pi * k / 5; add_seg(_tb, (0, 0, 0), (0.05 * math.cos(a), 0.05 * math.sin(a), 0.14 + 0.03 * (k % 2)), 0.012, seg=4)
TUFT = mesh_obj("Tuft", _tb, M_TUFT)
def card(name, x0, x1, y0, y1, z):
    bm2 = bmesh.new(); v = [bm2.verts.new(p_) for p_ in [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]]; bm2.faces.new(v)
    return mesh_obj(name, bm2, M_INVIS)
for nm, r_ in [("LawnCard", (-1.1, XH0 - 0.1, 0.1, 30)), ("ParkCard", (XS1 + 0.05, -2.65, 0.1, 30)), ("AcrossCard", (-40, XS0 - 0.05, 0.1, 30)),
               ("BackCard", (XH1 + 0.1, 40, 0.1, 30))]:
    fx.scatter(card(nm, *r_, 0.1), TUFT, density=5.0, scale_min=0.6, scale_max=1.5, seed=len(nm))
PEB = sphere("PebbleSrc", 0.05, M_ROCK, sub=2, lump=0.35, seed=7); PEB.scale = (1.3, 0.8, 0.9)
_fb = bmesh.new(); _v = [_fb.verts.new(p_) for p_ in [(-40, -0.01, -24.0), (40, -0.01, -24.0), (40, -0.01, -0.3), (-40, -0.01, -0.3)]]; _fb.faces.new(_v)
FACECARD = mesh_obj("SoilFaceCard", _fb, M_INVIS)
fx.scatter(FACECARD, PEB, density=0.8, scale_min=0.5, scale_max=1.6, seed=11)
_trb = bmesh.new(); add_cyl(_trb, 0.2, 3.0, (0, 0, 1.5), seg=8, mi=0, r2=0.12)
for k in range(4):
    bmesh.ops.create_icosphere(_trb, subdivisions=2, radius=1.6 - 0.2 * k, matrix=Matrix.Translation((0.5 * math.cos(k * 1.7), 0.5 * math.sin(k * 1.7), 3.6 + 0.7 * k)))
for f_ in _trb.faces: f_.material_index = 0 if f_.calc_center_median().z < 2.4 else 1
TREE = mesh_obj("TreeSrc", _trb, [M_BARK, M_LEAF])
for p_ in TREE.data.polygons: p_.use_smooth = True
FARCARD = card("FarTreeCard", -400, 400, YEND + 4, 400, 0.15)
fx.scatter(FARCARD, TREE, density=0.0025, scale_min=0.8, scale_max=1.5, seed=5)
# dig dust (beat 15) + dirt for the 1986 copper line
DUST_DOT = sphere("DustDot", 0.5, M_DUST, (0, 0, -20000), sub=1)
for k, (x_, z_) in enumerate([(XCS, 0.16), (-7.0, 0.02), (XMAIN + 0.6, 0.02)]):
    e = emitter(f"DigDustEm{k}", (x_, -0.4, z_), 1.2, 0.6)
    tune(fx.particles(e, "dust", F(T_FIX + 0.05 + 0.1 * k), F(T_FIX + 0.9), count=110), size=0.07, vel=0.8, grav=0.05, life=40, rnd=1.0, brown=0.5,
         inst=DUST_DOT, srand=0.7, drag=0.3)
    e.show_instancer_for_render = False
SOIL_DOT = sphere("SoilDot", 0.5, M_ROOT, (0, 0, -20000), sub=1, lump=0.3)
e = emitter("CopperDirtEm", (-17.5, -0.3, 0.12), 1.5, 0.6)
tune(fx.particles(e, "mud", F(T_NEW), F(T_NEW + 0.8), count=90), size=0.06, vel=2.0, grav=1.0, life=30, rnd=0.6, inst=SOIL_DOT, srand=0.6)
e.show_instancer_for_render = False

# =====================================================================================================
# SET C: basement corner under the kitchen (local x = 0 is the inside face of the front wall, pipe at y = 0.9)
# =====================================================================================================
def cb(name, x0, x1, y0, y1, z0, z1, m_, bevel=0.0):
    return box(name, SC.x + x0, SC.x + x1, SC.y + y0, SC.y + y1, SC.z + z0, SC.z + z1, m_, bevel=bevel)
Cc = lambda x, y, z: (SC.x + x, SC.y + y, SC.z + z)
cb("CFloor", -0.3, 5, -1.5, 5, -0.15, 0, M_SLAB)
cb("CFrontWall", -0.3, 0, -1.5, 5, 0, 2.3, M_BLOCK)
cb("CSideWall", -0.3, 5, -1.5, -1.2, 0, 2.3, M_BLOCK)
cb("CSill", -0.3, 0.12, -1.5, 5, 2.06, 2.3, M_WOOD)
for k in range(13): cb(f"CJoist{k}", 0.12, 5, -1.2 + 0.4 * k, -1.15 + 0.4 * k, 2.06, 2.3, M_XWOOD)
cb("CSubfloor", -0.3, 5, -1.5, 5, 2.3, 2.37, M_XWOOD)
cb("CKitchenWall", -0.3, 0, -1.5, 5, 2.37, 5.0, M_PAINT)
cb("CKitchenSide", -0.3, 5, -1.5, -1.2, 2.37, 5.0, M_PAINT)
cb("CKitchenCeiling", -0.3, 5, -1.5, 5, 4.9, 5.0, M_PAINT)
cb("CCabinets", 0, 0.6, -1.2, 3.0, 2.37, 3.25, M_XCAB, bevel=0.01)
for k in range(5): cb(f"CCabGap{k}", 0.598, 0.606, -1.2 + 0.84 * k - 0.004, -1.2 + 0.84 * k + 0.004, 2.45, 3.2, M_XCOUNTER)
cb("CCountertop", 0, 0.64, -1.2, 3.0, 3.25, 3.29, M_XCOUNTER, bevel=0.005)
cb("CWindowLight", -0.02, -0.005, 0.35, 1.45, 3.55, 4.45, M_WINLIGHT)
cb("CWindowFrameB", -0.02, 0.05, 0.3, 1.5, 3.5, 3.55, M_TRIM); cb("CWindowFrameT", -0.02, 0.05, 0.3, 1.5, 4.45, 4.5, M_TRIM)
cb("CWindowFrameL", -0.02, 0.05, 0.3, 0.35, 3.5, 4.5, M_TRIM); cb("CWindowFrameR", -0.02, 0.05, 1.45, 1.5, 3.5, 4.5, M_TRIM)
cb("CWindowBar", -0.02, 0.03, 0.88, 0.92, 3.55, 4.45, M_TRIM)
cb("CUpperCab", 0, 0.35, 1.7, 3.0, 3.8, 4.6, M_TRIM, bevel=0.01)
# glass of water on the counter
GLASS = cyl("CGlass", 0.036, 0.12, Cc(0.36, 0.9, 3.35), M_GLASS, seg=32, r2=0.04)
cyl("CGlassWater", 0.032, 0.085, Cc(0.36, 0.9, 3.335), M_DRINK, seg=32, r2=0.035)
# the pipe: through the wall low, up to the shutoff, elbow, meter, house copper
PX, PY, PR = 0.13, 0.9, 0.02
_pb = bmesh.new()
add_seg(_pb, Cc(-0.32, PY, 0.28), Cc(0.07, PY, 0.28), PR, seg=20)
for k in range(7):
    a = math.pi / 2 * k / 6; p0 = Vector(Cc(0.07 + 0.06 * math.sin(a), PY, 0.34 - 0.06 * math.cos(a)))
    a2 = math.pi / 2 * (k + 1) / 6; p1 = Vector(Cc(0.07 + 0.06 * math.sin(a2), PY, 0.34 - 0.06 * math.cos(a2)))
    if k < 6: add_seg(_pb, p0, p1, PR, seg=20)
add_seg(_pb, Cc(PX, PY, 0.34), Cc(PX, PY, 0.67), PR, seg=20)
PIPEC = mesh_obj("CLeadPipe", _pb, M_LEADC)
for p_ in PIPEC.data.polygons: p_.use_smooth = True
PIPEC.hide_render = True                                            # segment mesh = rigid collider only; the visible pipe is a smooth curve
_pp = [Cc(-0.32, PY, 0.28), Cc(0.07, PY, 0.28)] + [Cc(0.07 + 0.06 * math.sin(a), PY, 0.34 - 0.06 * math.cos(a)) for a in [math.pi / 2 * k / 8 for k in range(1, 8)]]
PIPEVIS = curve_obj("CLeadPipeVis", _pp + [Cc(PX, PY, 0.34), Cc(PX, PY, 0.67)], PR, M_LEADC); PIPEVIS.data.bevel_resolution = 5
JOINT = sphere("CWipedJoint", 0.032, M_LEADC, Cc(PX, PY, 0.68), sub=3); JOINT.scale = (1, 1, 1.5)
cyl("CWallCollar", 0.04, 0.02, Cc(0.005, PY, 0.28), M_SLAB, seg=20, axis="X")
cyl("CValveBody", 0.03, 0.14, Cc(PX, PY, 0.78), M_BRASS, seg=20)
cyl("CValveStem", 0.01, 0.07, Cc(PX + 0.05, PY, 0.79), M_BRASS, seg=10, axis="X")
_wb = bmesh.new()
bmesh.ops.create_cone(_wb, cap_ends=True, segments=24, radius1=0.036, radius2=0.036, depth=0.012, matrix=Matrix.Translation(Cc(PX + 0.09, PY, 0.79)) @ Matrix.Rotation(math.pi / 2, 4, "Y"))
for k in range(4): add_seg(_wb, Cc(PX + 0.09, PY, 0.79), Cc(PX + 0.09, PY + 0.036 * math.cos(k * math.pi / 2 + 0.4), 0.79 + 0.036 * math.sin(k * math.pi / 2 + 0.4)), 0.005, seg=6)
mesh_obj("CValveWheel", _wb, M_REDWHEEL)
cyl("CNipple", 0.022, 0.12, Cc(PX, PY, 0.9), M_BRASS, seg=16)
sphere("CElbow", 0.028, M_BRASS, Cc(PX, PY, 0.96), sub=2)
cyl("CMeterInlet", 0.024, 0.12, Cc(PX, PY + 0.07, 0.96), M_BRASS, seg=16, axis="Y")
cyl("CMeterBody", 0.06, 0.24, Cc(PX, PY + 0.25, 0.96), M_BRASS, seg=32, axis="Y")
cyl("CMeterRegister", 0.055, 0.05, Cc(PX, PY + 0.25, 1.03), M_BRASS, seg=32)
cyl("CMeterLid", 0.058, 0.012, Cc(PX, PY + 0.25, 1.06), M_METERLID, seg=32)
cyl("CMeterOutlet", 0.024, 0.12, Cc(PX, PY + 0.43, 0.96), M_BRASS, seg=16, axis="Y")
curve_obj("CHouseCopper", [Cc(PX, PY + 0.48, 0.96), Cc(PX, PY + 1.3, 0.96), Cc(PX, PY + 1.4, 1.02), Cc(PX, PY + 1.4, 2.06)], 0.018, M_COPH)
cb("CStrap", -0.005, 0.02, PY + 1.36, PY + 1.44, 1.5, 1.53, M_IRON)
# basement life: water heater, shelf, bulb
cyl("CWaterHeater", 0.28, 1.45, Cc(1.1, 3.4, 0.725), M_TRIM, seg=32)
cb("CShelf", 0.0, 0.4, -1.15, -0.2, 0.9, 0.93, M_WOOD); cb("CShelf2", 0.0, 0.4, -1.15, -0.2, 1.5, 1.53, M_WOOD)
for k in range(3): cb(f"CBox{k}", 0.05, 0.35, -1.1 + 0.32 * k, -0.84 + 0.32 * k, 0.93, 1.13 + 0.05 * k, M_WOOD)
sphere("CBulb", 0.03, M_BULB, Cc(1.5, 1.0, 1.93), sub=2)
cyl("CBulbSocket", 0.018, 0.1, Cc(1.5, 1.0, 2.01), M_IRON, seg=12)
# the floating key (tip at the origin, blade along local +x, flat in local XZ)
def make_key():
    bm = bmesh.new()
    prof = [(0.0, -0.002), (0.003, -0.0035), (0.034, -0.0035), (0.036, -0.0045), (0.04, -0.0045), (0.04, 0.0045)]
    teeth = [(0.036, 0.0045), (0.032, 0.0025), (0.028, 0.0045), (0.024, 0.0018), (0.019, 0.0045), (0.015, 0.0028), (0.011, 0.0045), (0.006, 0.0032), (0.002, 0.0028)]
    poly = prof + teeth
    A = [bm.verts.new((x, -0.0012, z)) for x, z in poly]; Bv = [bm.verts.new((x, 0.0012, z)) for x, z in poly]
    bm.faces.new(A[::-1]); bm.faces.new(Bv); n = len(poly)
    for i in range(n): bm.faces.new([A[i], A[(i + 1) % n], Bv[(i + 1) % n], Bv[i]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    # bow: a ring (torus-like, 16 segments)
    nu, nv, RT, rt = 40, 12, 0.0115, 0.0045
    TV = [[bm.verts.new((0.053 + (RT + rt * math.cos(2 * math.pi * j / nv)) * math.cos(2 * math.pi * i / nu), rt * math.sin(2 * math.pi * j / nv),
                         (RT + rt * math.cos(2 * math.pi * j / nv)) * math.sin(2 * math.pi * i / nu))) for j in range(nv)] for i in range(nu)]
    for i in range(nu):
        for j in range(nv): bm.faces.new([TV[i][j], TV[(i + 1) % nu][j], TV[(i + 1) % nu][(j + 1) % nv], TV[i][(j + 1) % nv]])
    add_box(bm, 0.039, 0.044, -0.0016, 0.0016, -0.006, 0.006)
    o = mesh_obj("FloatingKey", bm, M_KEY)
    for p_ in o.data.polygons: p_.use_smooth = (p_.center - Vector((0.053, 0, 0))).length < 0.018
    bevel_mod(o, 0.0004)
    return o
KEY = make_key()
def frame_rot(xdir, ydir):
    X = Vector(xdir).normalized(); Y = (Vector(ydir) - Vector(ydir).dot(X) * X).normalized(); Z = X.cross(Y)
    return Matrix((X, Y, Z)).transposed().to_euler()
H_DIR = Vector((0.75, -0.66, 0.0)).normalized()             # the side of the pipe that faces the camera (scratch side)
P_TOP = Vector(Cc(PX, PY, 0.6)) + H_DIR * (PR + 0.0005)       # scratch from here ...
P_BOT = Vector(Cc(PX, PY, 0.42)) + H_DIR * (PR + 0.0005)      # ... down to here
V_SCR = Vector((0.33, -0.36, 0.10)).normalized()               # toward the beat-17 camera
KEYAX = Vector((1.11, 0.35, 0.3)).normalized()                  # blade axis: tip on the pipe, bow out to the right (across the view)
KEYFLAT = V_SCR                                                 # flat side of the key faces the camera
KC3 = Vector(Cc(0.47, 0.78, 0.6))                               # beat 3: key centre, in front of the pipe
def key_state(t):
    if t < B4:                                   # beat 3: floats + spins in front of the pipe
        s = max(0.01, pop(t, T_KEY0, 0.3)) * (1 - ease((t - (T_KEY1 - 0.2)) / 0.2))
        ang = 1.6 * (t - T_KEY0)
        Rm = Matrix.Rotation(ang, 3, "Z") @ Matrix.Rotation(math.radians(-25), 3, "Y") @ Matrix.Rotation(math.radians(-60), 3, "Z")
        sc_ = max(0.01, s) * 2.2
        return KC3 + Vector((0, 0, 0.008 * math.sin(3 * t))) - Rm @ Vector((0.033 * sc_, 0, 0)), Rm.to_euler(), sc_
    rot = frame_rot(KEYAX, KEYFLAT)
    if t < T_SCR0:                               # floats in from up-right
        u = ease((t - T_KEYIN0) / (T_SCR0 - T_KEYIN0 - 0.05))
        start = P_TOP + Vector((0.2, 0.12, 0.16))
        return start.lerp(P_TOP, u) + Vector((0, 0, 0.004 * math.sin(4 * t))), rot, 1.0
    if t < T_SCR1:                               # the scratch stroke (down the pipe, small wobble)
        u = ease((t - T_SCR0) / (T_SCR1 - T_SCR0))
        return P_TOP.lerp(P_BOT, u) + H_DIR * 0.0004 * math.sin(40 * t), rot, 1.0
    u = ease((t - T_SCR1 - 0.1) / 0.7)           # lifts away
    return P_BOT + Vector((0.16, 0.1, 0.2)) * u, rot, 1.0
bake_loc(KEY, lambda t: tuple(key_state(t)[0])); bake_rot(KEY, lambda t: tuple(key_state(t)[1]))
bake_scale(KEY, lambda t: (key_state(t)[2],) * 3)
windows(KEY, [(T_KEY0, T_KEY1), (T_KEYIN0, T_SCR1 + 0.85)])
STREAK = curve_obj("ScratchStreak", [tuple(P_TOP), tuple(P_BOT)], 0.0032, M_SILVER); no_shadow(STREAK)
STREAK.data.bevel_resolution = 2
grow_curve(STREAK, T_SCR0, T_SCR1 - T_SCR0); windows(STREAK, [(T_SCR0, B19)])
_sp = emitter("ScratchSparkEm", tuple(P_TOP), 0.006, 0.006); _sp.rotation_euler = H_DIR.to_track_quat("Z", "Y").to_euler()
SPARK_DOT = sphere("SparkDot", 0.5, M_SILVER, (0, 0, -20000), sub=1)
tune(fx.particles(_sp, "sparks", F(T_SCR0), F(T_SCR0 + 0.5), count=40), size=0.0015, vel=0.25, grav=0.3, life=10, rnd=0.8, inst=SPARK_DOT, srand=0.5)
_sp.show_instancer_for_render = False
# the magnet (horseshoe, red with steel pole tips); origin between the tips, U toward local +x, legs split along local Y
def make_magnet():
    bm = bmesh.new(); r_, th, L_ = 0.022, 0.0095, 0.04
    for k in range(14):
        a0, a1 = -math.pi / 2 + math.pi * k / 14, -math.pi / 2 + math.pi * (k + 1) / 14
        add_seg(bm, (L_ + r_ * math.cos(a0), r_ * math.sin(a0), 0), (L_ + r_ * math.cos(a1), r_ * math.sin(a1), 0), th, seg=14)
    for s in (-1, 1): add_seg(bm, (0.011, s * r_, 0), (L_, s * r_, 0), th, seg=14)
    o = mesh_obj("Magnet", bm, M_MAGNET)
    bm2 = bmesh.new()
    for s in (-1, 1): add_seg(bm2, (0.0, s * r_, 0), (0.012, s * r_, 0), th * 1.02, seg=14)
    tips = mesh_obj("MagnetTips", bm2, M_MAGTIP); tips.parent = o; tips.matrix_parent_inverse = Matrix.Identity(4)
    for p_ in list(o.data.polygons) + list(tips.data.polygons): p_.use_smooth = True
    return o, tips
MAG, MAGTIPS = make_magnet()
M_DIR = Vector((0.6, 0.8, 0.0)).normalized()
M_TOUCH = Vector(Cc(PX, PY, 0.5)) + M_DIR * (PR + 0.0012)
MROT = frame_rot(M_DIR, (0, 0, 1))
def mag_state(t):
    if t < T_MAG:
        u = ease((t - T_MAGIN) / (T_MAG - T_MAGIN))
        return M_TOUCH + Vector((0.12, 0.16, 0.14)) * (1 - u) + Vector((0, 0, 0.003 * math.sin(5 * t))) * (1 - u)
    if t < T_WONT: return M_TOUCH
    u = ease((t - T_WONT) / max(0.1, T_MREL - T_WONT))
    return M_TOUCH + Vector((0, 0, -0.035)) * u + M_DIR * 0.004 * u
bake_loc(MAG, lambda t: tuple(mag_state(t))); MAG.rotation_euler = MROT

# =====================================================================================================
# SET B: macro of the lead pipe cut lengthwise (axis = z, back half y >= 0, flow downward)
# =====================================================================================================
Bb = lambda x, y, z: (SB.x + x, SB.y + y, SB.z + z)
def half_shell(name, r0, r1, z0, z1, m_, nphi=48, nz=36, phi0=0.0, phi1=math.pi, skip=None, strips=True, origin=None, outer=True):
    """back-half tube between radii r0..r1 (inner surface faces the axis); skip(phi, z) leaves a hole in the inner+outer surfaces"""
    bm = bmesh.new(); O = Vector(origin or SB)
    def P(r, ph, z): return bm.verts.new((O.x + r * math.cos(ph), O.y + r * math.sin(ph), O.z + z))
    I = [[P(r0, phi0 + (phi1 - phi0) * i / nphi, z0 + (z1 - z0) * j / nz) for j in range(nz + 1)] for i in range(nphi + 1)]
    Ov = [[P(r1, phi0 + (phi1 - phi0) * i / nphi, z0 + (z1 - z0) * j / nz) for j in range(nz + 1)] for i in range(nphi + 1)]
    for i in range(nphi):
        for j in range(nz):
            ph = phi0 + (phi1 - phi0) * (i + 0.5) / nphi; z = z0 + (z1 - z0) * (j + 0.5) / nz
            if skip and skip(ph, z): continue
            bm.faces.new([I[i][j], I[i][j + 1], I[i + 1][j + 1], I[i + 1][j]])          # normal toward the axis
            if outer: bm.faces.new([Ov[i][j], Ov[i + 1][j], Ov[i + 1][j + 1], Ov[i][j + 1]])
    if strips:
        for i in (0, nphi):
            for j in range(nz): bm.faces.new([I[i][j], Ov[i][j], Ov[i][j + 1], I[i][j + 1]] if i == 0 else [I[i][j], I[i][j + 1], Ov[i][j + 1], Ov[i][j]])
        for j in (0, nz):
            for i in range(nphi): bm.faces.new([I[i][j], I[i + 1][j], Ov[i + 1][j], Ov[i][j]] if j == 0 else [I[i][j], Ov[i][j], Ov[i + 1][j], I[i + 1][j]])
    o = mesh_obj(name, bm, m_)
    for p_ in o.data.polygons: p_.use_smooth = True
    return o
RL0, RL1, RC0 = 1.0, 1.32, 0.9
ZL0, ZL1 = -9.0, 9.0
M_LEADB = metal(pbr("metal_plate_02", 1.0, 0.3, "LeadMacro"), 0.45); grade(M_LEADB, 0.1, 1.45, (0.84, 0.88, 0.95))
noise_bump(M_LEADB, 3.0, 0.15)
LEADW = half_shell("MacroLeadWall", RL0, RL1, ZL0, ZL1, M_LEADB)
def crust_mat(name):
    m_, b_ = mat(name, (0.45, 0.38, 0.27), 0.85, emit_rgb=CYAN)
    noise_bump(m_, 14.0, 0.9, ((0.24, 0.16, 0.08), (0.66, 0.54, 0.34)), detail=12)
    ramp_keys(b_.inputs["Emission Strength"], [(0, 0.0), (T_CRUSTGLOW - 0.1, 0.0), (T_CRUSTGLOW + 0.3, 0.06), (B3 - 0.1, 0.05), (B3, 0.0),
                                                (T_GROW0, 0.0), (T_GROW1, 0.04), (T_STAYS, 0.05), (T_WARM, 0.05), (T_CRACK, 0.0)])
    return m_, b_
M_CRUST, B_CRUST = crust_mat("Crust")
PATCH = (math.radians(62.5), math.radians(117.5), -2.0 / 3.0, 4.0 / 3.0)           # the patch that flakes off (centre of the back wall)
in_patch = lambda ph, z: PATCH[0] <= ph <= PATCH[1] and PATCH[2] <= z <= PATCH[3]
GROW = empty("CrustGrow", tuple(SB))
def crust_s(t):
    if t < B9: return 1.0
    return 1.11 - 0.11 * ease((t - T_GROW0) / (T_GROW1 - T_GROW0))
bake_scale(GROW, lambda t: (crust_s(t), crust_s(t), 1.0))
CRUST = half_shell("MacroCrust", RC0, RL0 - 0.002, ZL0, ZL1, M_CRUST, nphi=72, nz=54, skip=in_patch, origin=(0, 0, 0))
CRUST.parent = GROW; CRUST.matrix_parent_inverse = Matrix.Identity(4)
CRUST_W = half_shell("MacroCrustWhole", RC0, RL0 - 0.002, ZL0, ZL1, M_CRUST, nphi=72, nz=54, origin=(0, 0, 0))
CRUST_W.parent = GROW; CRUST_W.matrix_parent_inverse = Matrix.Identity(4)
# flakes: the patch is split into irregular Voronoi shards (random seeds, varied size and thickness). Shards touching the patch border
# stay on the wall (so the hole left behind is ragged, not a rectangle); the inner shards are rigid and fall, staggered, slowed like in water.
RS = random.Random(1371)
U0, U1 = PATCH[0] * 0.95, PATCH[1] * 0.95                      # work in (arc length at r 0.95, z) so distances are metric
V0, V1 = PATCH[2], PATCH[3]
SEEDS = []
while len(SEEDS) < 34:
    p_ = (RS.uniform(U0, U1), RS.uniform(V0, V1))
    if all((p_[0] - q[0]) ** 2 + (p_[1] - q[1]) ** 2 > (0.07 + 0.05 * RS.random()) ** 2 for q in SEEDS): SEEDS.append(p_)
def clip(poly, a, b):
    """keep the side of the bisector of seeds a, b that is nearer a"""
    mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2; nx, ny = b[0] - a[0], b[1] - a[1]
    f = lambda p: (p[0] - mx) * nx + (p[1] - my) * ny
    out = []
    for i in range(len(poly)):
        P, Q = poly[i], poly[(i + 1) % len(poly)]; fp, fq = f(P), f(Q)
        if fp <= 0: out.append(P)
        if fp * fq < 0:
            t = fp / (fp - fq); out.append((P[0] + t * (Q[0] - P[0]), P[1] + t * (Q[1] - P[1])))
    return out
CELLS = []
for i, a_ in enumerate(SEEDS):
    poly = [(U0, V0), (U1, V0), (U1, V1), (U0, V1)]
    for j, b_ in enumerate(SEEDS):
        if i != j and poly: poly = clip(poly, a_, b_)
    if len(poly) >= 3:
        rim = any(abs(p[0] - U0) < 1e-6 or abs(p[0] - U1) < 1e-6 or abs(p[1] - V0) < 1e-6 or abs(p[1] - V1) < 1e-6 for p in poly)
        CELLS.append((poly, rim))
def shard(name, poly, origin, gap=0.007, rim=False):
    """curved shard: inner face (crust surface, thickness varies) + outer face on the lead + side walls; fan from the centre"""
    cx = sum(p[0] for p in poly) / len(poly); cy = sum(p[1] for p in poly) / len(poly)
    pts = []
    for p in poly:                                              # pull in toward the centre (the crack gap) + jitter
        d = math.hypot(p[0] - cx, p[1] - cy) or 1.0
        border = min(abs(p[0] - U0), abs(p[0] - U1), abs(p[1] - V0), abs(p[1] - V1)) < 1e-6
        k = 1.0 if (rim and border) else max(0.0, (d - gap - RS.uniform(0, 0.004)) / d)       # rim shards stay flush with the crust
        pts.append((cx + (p[0] - cx) * k, cy + (p[1] - cy) * k))
    rin = RC0 if rim else RC0 - RS.uniform(-0.012, 0.022)         # thickness varies shard to shard (rim flush with the crust)
    bm = bmesh.new(); O = Vector(origin)
    def P(r, u, z): ph = u / 0.95; return bm.verts.new((O.x + r * math.cos(ph), O.y + r * math.sin(ph), O.z + z))
    I = [P(rin + (0.0 if rim else RS.uniform(-0.006, 0.006)), u, z) for u, z in pts]; Ov = [P(RL0 - 0.004, u, z) for u, z in pts]
    ci, co = P(rin - 0.006, cx, cy), P(RL0 - 0.004, cx, cy); n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([ci, I[i], I[j]]); bm.faces.new([co, Ov[j], Ov[i]]); bm.faces.new([I[i], Ov[i], Ov[j], I[j]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = mesh_obj(name, bm, M_CRUST)
    return o, (cx, cy)
T_SWAPF = T_CRACK - 0.03
windows(CRUST_W, [(0, T_SWAPF)]); windows(CRUST, [(T_SWAPF, DUR)])
CRACK0 = ((U0 + U1) / 2 + 0.12, V0 + 0.72 * (V1 - V0))          # where the crack starts
T_CR0, T_CR1 = T_CRACK, T_REL - 0.05                             # the crack network spreads over this window
FLAKES_S, FLAKES, FLAKE_REL = [], [], []
dmax = max(math.hypot(sum(p[0] for p in c) / len(c) - CRACK0[0], sum(p[1] for p in c) / len(c) - CRACK0[1]) for c, _ in CELLS)
for k, (poly, rim) in enumerate(CELLS):
    if rim:
        o_, _ = shard(f"FlakeRim{k}", poly, (0, 0, 0), rim=True); windows(o_, [(T_SWAPF, DUR)]); o_.location = tuple(SB); FLAKES_S.append(o_); continue
    cx = sum(p[0] for p in poly) / len(poly); cy = sum(p[1] for p in poly) / len(poly); ph = cx / 0.95
    ctr = Vector(Bb(0.95 * math.cos(ph), 0.95 * math.sin(ph), cy))
    r_, _ = shard(f"Flake{k}", poly, tuple(Vector(SB) - ctr)); r_.location = ctr
    inward = Vector((-math.cos(ph), -math.sin(ph), 0))
    dist = math.hypot(cx - CRACK0[0], cy - CRACK0[1]) / dmax
    t_rel = T_REL + 0.85 * dist + RS.uniform(0, 0.15)            # shards near the crack origin go first
    tilt = (RS.uniform(-0.12, 0.12), RS.uniform(-0.12, 0.12), RS.uniform(-0.15, 0.15))
    bake_loc(r_, lambda t, c0=ctr, d=inward, tr=t_rel: tuple(c0 + d * (0.035 * ease((t - tr + 0.35) / 0.3)) + Vector((0, 0, -0.012 * ease((t - tr + 0.35) / 0.3)))))
    bake_rot(r_, lambda t, tl=tilt, tr=t_rel: tuple(v * ease((t - tr + 0.35) / 0.3) for v in tl))
    windows_r(r_, [(T_SWAPF, B14)]); FLAKES.append(r_); FLAKE_REL.append(t_rel)
print("[build] crust shards", len(FLAKES), "falling,", len(FLAKES_S), "rim")
ecol_keys(B_CRUST, [(0, CYAN), (T_CRACK - 0.05, CYAN), (T_CRACK + 0.05, RED)])
ramp_keys(B_CRUST.inputs["Emission Strength"], [(T_CRACK + 0.02, 0.0), (T_CRACK + 0.12, 0.15), (T_REL + 0.3, 0.04), (B14, 0.03)])
# crack network: jagged red lines along the shard edges, spreading out from CRACK0 (bands of splines grow one after another)
M_CRACK, B_CRACKL = emat("CrackRed", RED, 0.0)
ramp_keys(B_CRACKL.inputs["Emission Strength"], [(0, 0.0), (T_CRACK - 0.03, 0.0), (T_CRACK + 0.1, 7.0), (T_REL + 0.6, 5.0), (T_REL + 1.6, 1.5)])
_seen, _bands = set(), [[] for _ in range(6)]
for poly, rim in CELLS:
    for i in range(len(poly)):
        P, Q = poly[i], poly[(i + 1) % len(poly)]
        key_ = tuple(sorted([(round(P[0], 3), round(P[1], 3)), (round(Q[0], 3), round(Q[1], 3))]))
        if key_ in _seen: continue
        _seen.add(key_)
        on_border = (abs(P[0] - Q[0]) < 1e-6 and abs(P[0] - U0) < 1e-6 or abs(P[0] - U1) < 1e-6) or (abs(P[1] - Q[1]) < 1e-6 and (abs(P[1] - V0) < 1e-6 or abs(P[1] - V1) < 1e-6))
        if on_border: continue
        if math.hypot(P[0] - CRACK0[0], P[1] - CRACK0[1]) > math.hypot(Q[0] - CRACK0[0], Q[1] - CRACK0[1]): P, Q = Q, P     # grow away from the origin
        L_ = math.hypot(Q[0] - P[0], Q[1] - P[1]); nx, ny = -(Q[1] - P[1]) / max(L_, 1e-6), (Q[0] - P[0]) / max(L_, 1e-6)
        pts = []
        for s_ in range(6):
            f_ = s_ / 5; j_ = 0.0 if s_ in (0, 5) else RS.uniform(-0.012, 0.012)
            u, z = P[0] + f_ * (Q[0] - P[0]) + nx * j_, P[1] + f_ * (Q[1] - P[1]) + ny * j_
            pts.append(Bb(0.893 * math.cos(u / 0.95), 0.893 * math.sin(u / 0.95), z))
        dm = math.hypot((P[0] + Q[0]) / 2 - CRACK0[0], (P[1] + Q[1]) / 2 - CRACK0[1]) / dmax
        _bands[min(5, int(dm * 6))].append(pts)
CRACKS = []
for bi, band in enumerate(_bands):
    if not band: continue
    cu = bpy.data.curves.new(f"Cracks{bi}", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = 0.0045; cu.bevel_resolution = 1
    for pts in band:
        sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1)
        for p_, q in zip(sp.points, pts): p_.co = (*q, 1)
    o = bpy.data.objects.new(f"Cracks{bi}", cu); CL.objects.link(o); cu.materials.append(M_CRACK); no_shadow(o)
    t0_ = T_CR0 + (T_CR1 - T_CR0) * bi / 6
    grow_curve(o, t0_, (T_CR1 - T_CR0) / 6 + 0.05); windows(o, [(t0_ - 0.02, B14)]); CRACKS.append(o)
# lead specks: dark dots at the lead surface, behind the crust (some on the cut strips)
SPECK = sphere("SpeckSrc", 0.03, None, (0, 0, -20000), sub=2, lump=0.3, seed=3)
M_SPECK, B_SPECK = mat("LeadSpeck", (0.05, 0.05, 0.055), 0.6, metallic=0.4, emit_rgb=RED)
ramp_keys(B_SPECK.inputs["Emission Strength"], [(0, 0.0), (T_CRACK, 0.0), (T_REL + 0.3, 2.5)])
SPECK.data.materials.append(M_SPECK)
SPECKS_P = []
_sb = bmesh.new()
rs = random.Random(9)
for k in range(340):
    ph = rs.uniform(0.02, math.pi - 0.02) if k < 220 else rs.choice([rs.uniform(0.0, 0.03), rs.uniform(math.pi - 0.03, math.pi)])
    z = rs.uniform(-7.5, 7.5) if k < 220 else rs.uniform(-3.0, 3.0)
    if in_patch(ph, z): continue
    r = rs.uniform(0.975, 1.0) if k < 220 else rs.uniform(1.0, 1.12)
    if k >= 220: ph = 0.0005 if ph < 1 else math.pi - 0.0005
    bmesh.ops.create_icosphere(_sb, subdivisions=1, radius=rs.uniform(0.018, 0.034), matrix=Matrix.Translation(Bb(r * math.cos(ph), r * math.sin(ph) - (0.004 if k >= 220 else 0), z)))
SPECKS = mesh_obj("LeadSpecks", _sb, M_SPECK)
for k in range(26):
    ph = rs.uniform(PATCH[0] + 0.02, PATCH[1] - 0.02); z = rs.uniform(PATCH[2] + 0.05, PATCH[3] - 0.05)
    s_ = sphere(f"PatchSpeck{k}", rs.uniform(0.02, 0.034), M_SPECK, Bb(0.985 * math.cos(ph), 0.985 * math.sin(ph), z), sub=1, lump=0.3, seed=k)
    windows(s_, [(T_SWAPF, T_REL + 0.25 + 0.02 * k)]); SPECKS_P.append(s_)
# deposits (orthophosphate builds the scale): Geometry Nodes scatter on the crust surface, density grows on beat 10
DEPO = sphere("DepositSrc", 0.028, None, (0, 0, -20000), sub=2, lump=0.45, seed=4); DEPO.scale = (1.0, 1.0, 0.6)
M_DEPO, B_DEPO = mat("Deposit", (0.62, 0.6, 0.52), 0.8, emit_rgb=CYAN); DEPO.data.materials.append(M_DEPO)
ramp_keys(B_DEPO.inputs["Emission Strength"], [(0, 0.0), (T_CRUSTGLOW, 0.0), (T_CRUSTGLOW + 0.3, 1.6), (B3 - 0.2, 1.2), (B3, 0.0), (T_ORTHO, 0.2), (T_GROW1, 0.6),
                                               (T_STAYS + 0.5, 0.35), (T_CRACK, 0.0)])
DCARD = half_shell("DepositCard", RC0 + 0.005, RC0 + 0.006, ZL0 + 0.5, ZL1 - 0.5, M_INVIS, nphi=48, nz=40, skip=in_patch, strips=False, origin=(0, 0, 0), outer=False)
DCARD.parent = GROW; DCARD.matrix_parent_inverse = Matrix.Identity(4)
_dm = fx.scatter(DCARD, DEPO, density=0.0, scale_min=0.5, scale_max=1.6, seed=3)
if _dm:
    _dn = next(n for n in _dm.node_group.nodes if n.bl_idname == "GeometryNodeDistributePointsOnFaces")
    def depo_density(t):
        if B2 <= t < B3: return 16.0
        if t < B9: return 0.0
        return 1.0 + 17.0 * ease((t - T_ORTHO + 0.6) / (T_GROW1 - T_ORTHO + 0.6))
    bake_socket(_dm.node_group, _dn.inputs["Density"], [depo_density(t) for t in TS])
# water in the bore (faint, cools to a clear cyan; warms/clouds on "change")
M_WATERB, B_WATERB = mat("BoreWater", (0.55, 0.85, 1.0), 0.1, emit_rgb=(0.3, 0.75, 0.95), alpha=0.06)
B_WATERB.inputs["Emission Strength"].default_value = 0.0
_wm = insert_mix(M_WATERB, (0.85, 0.6, 0.3), [(0, 0.0), (T_WARM - 0.05, 0.0), (T_WARM + 0.8, 1.0)])
ramp_keys(B_WATERB.inputs["Alpha"], [(0, 0.0), (T_WARM - 0.05, 0.0), (T_WARM + 0.8, 0.16)])
ecol_keys(B_WATERB, [(0, (0.3, 0.75, 0.95)), (T_WARM - 0.05, (0.3, 0.75, 0.95)), (T_WARM + 0.8, (0.9, 0.55, 0.25))])
windows(half_shell("BoreWater", 0.02, RC0 - 0.005, ZL0, ZL1, M_WATERB, nphi=32, nz=6, strips=True), [(T_WARM - 0.05, B14)])
# backdrop + particles (flow specks, orthophosphate, escaping red specks)
box("MacroBackdrop", SB.x - 30, SB.x + 30, SB.y + 6, SB.y + 6.5, SB.z - 30, SB.z + 30, M_BACKDROP)
FLOW_DOT = sphere("FlowDot", 0.5, None, (0, 0, -20000), sub=1); M_FLOWD, _ = emat("FlowSpeck", (0.75, 0.92, 1.0), 1.5); FLOW_DOT.data.materials.append(M_FLOWD)
ORTHO_DOT = sphere("OrthoDot", 0.5, None, (0, 0, -20000), sub=1); M_ORTHD, _ = emat("OrthoGlow", CYAN, 9.0); ORTHO_DOT.data.materials.append(M_ORTHD)
RED_DOT = sphere("RedSpeckDot", 0.5, None, (0, 0, -20000), sub=1, lump=0.3); M_REDD, _ = emat("RedSpeck", RED, 7.0); RED_DOT.data.materials.append(M_REDD)
def disc_em(name, z, y0=0.05, y1=0.6):
    e = emitter(name, Bb(0, (y0 + y1) / 2, z), 1.0, y1 - y0, rot=(math.pi, 0, 0)); return e
_e = disc_em("FlowEm", 8.5)
tune(fx.particles(_e, "dust", max(1, F(B2) - 200), F(B14), count=2600), size=0.012, vel=2.2, grav=0.0, life=260, rnd=0.15, brown=0.05, inst=FLOW_DOT, srand=0.5)
_e.show_instancer_for_render = False
_e = disc_em("OrthoEm", 8.5, 0.1, 0.65)
tune(fx.particles(_e, "sparks", F(T_ORTHO - 1.2), F(T_STAYS), count=700), size=0.02, vel=1.6, grav=0.0, life=200, rnd=0.3, brown=0.5, inst=ORTHO_DOT, srand=0.6)
_e.show_instancer_for_render = False
_e = disc_em("OrthoPreviewEm", 8.5, 0.1, 0.65)
tune(fx.particles(_e, "sparks", max(1, F(B2) - 120), F(B3), count=200), size=0.018, vel=1.8, grav=0.0, life=200, rnd=0.3, brown=0.4, inst=ORTHO_DOT, srand=0.6)
_e.show_instancer_for_render = False
_pe = half_shell("PatchEm", 0.975, 0.976, PATCH[2], PATCH[3], M_INVIS, nphi=6, nz=6, phi0=PATCH[0], phi1=PATCH[1], strips=False, outer=False)
tune(fx.particles(_pe, "sparks", F(T_REL + 0.1), F(B14), count=420), size=0.028, vel=0.5, grav=0.35, life=110, rnd=0.6, brown=0.5, inst=RED_DOT, srand=0.5)
_pe.show_instancer_for_render = False
_we = half_shell("FlintEm", 0.975, 0.976, -6.0, 7.5, M_INVIS, nphi=24, nz=24, strips=False, outer=False)
tune(fx.particles(_we, "sparks", F(T_FLINT), F(B14), count=1500), size=0.024, vel=0.35, grav=0.3, life=120, rnd=0.6, brown=0.5, inst=RED_DOT, srand=0.5)
_we.show_instancer_for_render = False
for o_ in bpy.data.objects:
    ps_ = [m for m in o_.modifiers if m.type == "PARTICLE_SYSTEM"]
    for m in ps_:
        try: m.particle_system.settings.use_rotations = True
        except Exception: pass

# =====================================================================================================
# rigid bodies: crust flakes (Set B) + the magnet (Set C), one baked cache
# =====================================================================================================
C_FLOOR_COL = cb("CFloorCollider", -0.3, 5, -1.5, 5, -0.15, 0.0, M_INVIS); C_FLOOR_COL.hide_render = True
PASSIVE = [LEADW, C_FLOOR_COL, PIPEC]
for o_ in FLAKES + [MAG] + PASSIVE: o_.hide_viewport = False; o_.hide_set(False)
fx.rigid(FLAKES, passive=PASSIVE, mass=0.3, friction=0.4, bounce=0.05)
fx.rigid([MAG], passive=[], mass=0.05, friction=0.5, bounce=0.25)
for o_ in FLAKES:
    if o_.rigid_body:
        o_.rigid_body.use_margin = True; o_.rigid_body.collision_margin = 0.003
        o_.rigid_body.linear_damping = 0.999; o_.rigid_body.angular_damping = 0.7      # sink slowly, as in water (~1.3 m/s)
if MAG.rigid_body:
    MAG.rigid_body.collision_shape = "CONVEX_HULL"; MAG.rigid_body.use_margin = True; MAG.rigid_body.collision_margin = 0.0008
for o_ in PASSIVE:
    if o_.rigid_body: o_.rigid_body.use_margin = True; o_.rigid_body.collision_margin = 0.001
if C_FLOOR_COL.rigid_body: C_FLOOR_COL.rigid_body.collision_shape = "BOX"
def hold_until(o, t_):
    if not o.rigid_body: return
    o.rigid_body.kinematic = True; o.keyframe_insert("rigid_body.kinematic", frame=1); o.keyframe_insert("rigid_body.kinematic", frame=F(t_))
    o.rigid_body.kinematic = False; o.keyframe_insert("rigid_body.kinematic", frame=F(t_) + 1)
for o_, tr_ in zip(FLAKES, FLAKE_REL): hold_until(o_, tr_)
hold_until(MAG, T_MREL)
windows_r(MAG, [(T_MAGIN, B19)])
try:
    rw = scene.rigidbody_world; rw.substeps_per_frame = 10; rw.solver_iterations = 14
except Exception as e: print("[fx] rigid world tune skipped", e)

# =====================================================================================================
# world (three Poly Haven HDRIs mixed per set) + sun + lights
# =====================================================================================================
fx.hdri("kloofendal_48d_partly_cloudy_puresky", strength=1.0)
WN = scene.world.node_tree
_bg1 = next(n for n in WN.nodes if n.type == "BACKGROUND"); _map = next(n for n in WN.nodes if n.type == "MAPPING")
_out = next(n for n in WN.nodes if n.type == "OUTPUT_WORLD"); _tc = next(n for n in WN.nodes if n.type == "TEX_COORD")
def env_bg(hid):
    p = os.path.join(HERE, "..", "..", "pipeline3d", "assets", "polyhaven", hid, hid + ".hdr")
    if not os.path.isfile(p): print(f"[fx] hdri {hid} skipped: missing"); return None, None
    mp = WN.nodes.new("ShaderNodeMapping"); WN.links.new(_tc.outputs["Generated"], mp.inputs["Vector"])
    en = WN.nodes.new("ShaderNodeTexEnvironment"); en.image = bpy.data.images.load(p, check_existing=True); WN.links.new(mp.outputs["Vector"], en.inputs["Vector"])
    bg = WN.nodes.new("ShaderNodeBackground"); WN.links.new(en.outputs["Color"], bg.inputs["Color"]); print(f"[fx] hdri {hid} (mixed per set)")
    return mp, bg
_map2, _bg2 = env_bg("belfast_sunset_puresky")
_map3, _bg3 = env_bg("industrial_pipe_and_valve_01")
MIX12 = MIX3 = None
if _bg2 and _bg1.outputs["Background"].links:
    MIX12 = WN.nodes.new("ShaderNodeMixShader"); WN.links.new(_bg1.outputs["Background"], MIX12.inputs[1]); WN.links.new(_bg2.outputs["Background"], MIX12.inputs[2])
    last = MIX12.outputs["Shader"]
    if _bg3:
        MIX3 = WN.nodes.new("ShaderNodeMixShader"); WN.links.new(last, MIX3.inputs[1]); WN.links.new(_bg3.outputs["Background"], MIX3.inputs[2]); last = MIX3.outputs["Shader"]
    WN.links.new(last, _out.inputs["Surface"])
HDRI_AZ1, HDRI_AZ2 = -34.3, -37.7
SUN_AZ = {"A": -118.0, "DUSK": -104.0}
def world_state(t):
    """(dusk mix, interior mix, day strength, dusk strength, interior strength)"""
    s = set_at(t)
    if s == "A":
        d = ease((t - B19 - 0.6) / 2.6) if t >= B19 else 0.0
        return (d, 0.0, 1.0, 1.1, 0.0)
    if s == "B": return (0.0, 0.0, 0.04, 0.0, 0.0)
    return (0.0, 1.0, 0.0, 0.0, 0.1 if t < B2 else 0.55)
WS_ = [world_state(t) for t in TS]
bake_socket(WN, _map.inputs["Rotation"], [math.radians(HDRI_AZ1 - SUN_AZ["A"])] * FRAMES, index=2)
bake_socket(WN, _bg1.inputs["Strength"], [s[2] for s in WS_])
if MIX12:
    bake_socket(WN, MIX12.inputs["Fac"], [s[0] for s in WS_])
    bake_socket(WN, _map2.inputs["Rotation"], [math.radians(HDRI_AZ2 - SUN_AZ["DUSK"])] * FRAMES, index=2)
    bake_socket(WN, _bg2.inputs["Strength"], [s[3] for s in WS_])
if MIX3:
    bake_socket(WN, MIX3.inputs["Fac"], [s[1] for s in WS_])
    bake_socket(WN, _bg3.inputs["Strength"], [s[4] for s in WS_])
sun_d = bpy.data.lights.new("Sun", "SUN"); sun_d.angle = math.radians(1.5)
SUN = bpy.data.objects.new("Sun", sun_d); scene.collection.objects.link(SUN)
SUN.rotation_euler = (math.radians(80.0), 0, math.radians(SUN_AZ["DUSK"] + 90.0))
bake_scalar(sun_d, "energy", [4.5 * s[0] if set_at(t) == "A" else 0.0 for s, t in zip(WS_, TS)])
sun_d.color = (1.0, 0.62, 0.34)
def area(name, loc, size, energy, rgb=(1, 1, 1), target=None):
    d_ = bpy.data.lights.new(name, "AREA"); d_.size = size; d_.energy = energy; d_.color = rgb
    o = bpy.data.objects.new(name, d_); scene.collection.objects.link(o); o.location = loc
    if target: o.rotation_euler = (Vector(target) - o.location).to_track_quat("-Z", "Y").to_euler()
    return o, d_
def plight(name, loc, energy, rgb, radius=0.05):
    d_ = bpy.data.lights.new(name, "POINT"); d_.energy = energy; d_.color = rgb; d_.shadow_soft_size = radius
    o = bpy.data.objects.new(name, d_); scene.collection.objects.link(o); o.location = loc; return o, d_
_, FILL_A = area("SectionFill", (0, -26, 4), 30, 0.0, (1.0, 0.95, 0.9), (0, 0, -2))
bake_scalar(FILL_A, "energy", [9000.0 * (1 - 0.6 * ws[0]) if set_at(t) == "A" else 0.0 for t, ws in zip(TS, WS_)])
plight("BasementBulbA", (16.8, 3.0, -0.15), 400.0, (1.0, 0.8, 0.55), 0.06)
area("BasementFillA", (17, -3, -1.2), 4, 600.0, (1.0, 0.9, 0.8), (17, 4, -1.8))
area("MacroKey", Bb(-2.6, -4.0, 2.8), 3.0, 300.0, (1.0, 0.96, 0.9), Bb(0, 0.9, 0.2))
area("MacroRim", Bb(2.8, -1.0, -2.5), 2.0, 110.0, (0.6, 0.85, 1.0), Bb(0, 0.8, 0))
area("MacroTop", Bb(0, -0.5, 5.5), 2.5, 150.0, (1.0, 1.0, 1.0), Bb(0, 0.6, 0))
plight("CBulbLight", Cc(1.5, 1.0, 1.9), 60.0, (1.0, 0.78, 0.5), 0.03)
area("CFill", Cc(1.6, 0.6, 0.9), 0.6, 45.0, (1.0, 0.92, 0.82), Cc(0.13, 0.9, 0.5))
area("CKey", Cc(2.4, -0.8, 1.5), 1.2, 380.0, (1.0, 0.95, 0.9), Cc(0.1, 0.9, 0.6))
area("CRim", Cc(1.2, 3.2, 1.2), 0.8, 60.0, (0.8, 0.88, 1.0), Cc(0.1, 0.9, 0.6))
area("CKitchenWindow", Cc(0.9, 0.9, 4.3), 1.0, 9.0, (0.92, 0.96, 1.0), Cc(0.35, 0.9, 3.3))
fx.glare(threshold=1.0, strength=0.45, size=7)
for o_ in scene.objects:
    if o_.type == "LIGHT" and o_.data.type != "SUN":
        try: o_.visible_camera = False; o_.visible_glossy = False
        except Exception: pass

# =====================================================================================================
# camera (shots: (t, loc, target, lens[, "cut"])); rotation baked so the label projection is exact
# =====================================================================================================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
cam_d.clip_start = 0.02; cam_d.clip_end = 3000; cam_d.sensor_fit = "AUTO"; cam_d.sensor_width = 36.0
SHOTS = [
    (B2, Bb(1.5, -2.9, 0.7), Bb(0.15, 0.9, 0.25), 24, "cut"),                          # 2 preview: inside the pipe, the crust glows
    (B3 - 0.02, Bb(1.35, -2.6, 0.4), Bb(0.15, 0.9, 0.2), 25),
    (B3, Cc(0.98, 0.52, 0.68), Cc(0.47, 0.78, 0.6), 40, "cut"),                          # 3 the key floats + spins by the pipe
    (B4 - 0.02, Cc(0.9, 0.56, 0.66), Cc(0.47, 0.78, 0.6), 43),
    (B4, (-4.2, -7.4, 0.4), (-10.3, -1.6, -1.7), 24, "cut"),                             # 4 under the street: the main (side-on)
    (B5 - 0.02, (-4.6, -6.6, 0.1), (-10.3, -1.4, -1.7), 25),
    (B5, (-8.4, -6.2, 0.2), (-9.6, 0, -1.4), 26, "cut"),                                 # 5 track the branch to the curb ...
    (T_VALVE + 0.1, (-2.4, -6.0, 0.3), (-3.3, 0, -0.85), 26),
    (c("curb") + 0.5, (-2.3, -6.0, 0.3), (-3.2, 0, -0.85), 26),                         #    hold on the valve box
    (B6 - 0.02, (9.2, -7.6, 0.9), (11.9, 0, -1.0), 26),                                  # ... under the yard into the house
    (B6, (-19.0, -15.0, 3.0), (-1.0, 3.0, -0.4), 20, "cut"),                             # 6 the whole line glows gold (3/4 view)
    (B7 - 0.02, (-18.5, -15.6, 2.9), (-1.0, 3.0, -0.4), 20),
    (B7, (1.8, -8.6, 0.4), (1.6, 0, -1.2), 24, "cut"),                                   # 7 dull grey lead, wavy
    (B8 - 0.02, (4.6, -8.3, 0.4), (4.2, 0, -1.2), 24),
    (B8, (2.0, -12.0, 1.2), (-14.0, 2.0, -0.9), 22, "cut"),                              # 8 1986: copper to the new house, ours stays grey
    (B9 - 0.02, (1.4, -12.6, 1.15), (-14.0, 2.0, -0.9), 22),
    (B9, Bb(0.0, -0.3, 7.8), Bb(0.0, 0.55, -4.0), 22, "cut"),                            # 9 down the inside of the pipe
    (B10, Bb(0.85, -3.2, 1.0), Bb(-0.1, 0.95, 0.3), 25),                                 # 10 settle: crust grows
    (B11 - 0.02, Bb(0.75, -2.9, 0.6), Bb(-0.1, 0.95, 0.35), 26),
    (B11, Bb(1.95, -1.25, 0.75), Bb(0.95, 0.12, 0.35), 30, "cut"),                       # 11 the lead stays behind (the cut edge)
    (B12 - 0.02, Bb(1.85, -1.1, 0.65), Bb(0.95, 0.12, 0.35), 32),
    (B12, Bb(0.5, -2.8, 0.7), Bb(0.0, 0.95, 0.25), 26, "cut"),                           # 12 crust cracks + flakes
    (B13 - 0.02, Bb(0.45, -3.0, 0.2), Bb(0.0, 0.95, -0.2), 26),
    (B13, Bb(0.9, -3.4, -0.8), Bb(-0.1, 0.9, -1.8), 24, "cut"),                          # 13 Flint: specks multiply downstream
    (B14 - 0.02, Bb(0.8, -3.3, -1.8), Bb(-0.1, 0.9, -2.8), 24),
    (B14, (-14.0, -17.0, 5.5), (0.0, 3.0, -1.2), 20, "cut"),                             # 14 split in two: property line
    (B15 - 0.02, (-13.0, -17.5, 5.0), (0.0, 3.0, -1.2), 20),
    (B15, (-3.2, -15.0, 2.4), (-3.2, 0.0, -0.5), 20, "cut"),                             # 15 the utility half becomes copper
    (B16 - 0.02, (-3.0, -15.6, 2.4), (-3.0, 0.0, -0.5), 20),
    (B16, Cc(2.6, 0.2, 1.5), Cc(0.1, 0.95, 0.55), 28, "cut"),                            # 16 basement: push in to the pipe
    (B17 - 0.02, Cc(1.1, 0.45, 1.0), Cc(0.1, 1.05, 0.74), 28),
    (B17, Cc(1.08, 0.45, 1.0), Cc(0.1, 1.05, 0.74), 28),                                 # 17 shutoff + meter, key floats in, scratch
    (T_SCRATCH - 0.25, Cc(1.02, 0.47, 0.98), Cc(0.1, 1.05, 0.74), 28),
    (T_SCRATCH + 0.35, Cc(0.5, 0.5, 0.64), Cc(0.14, 0.88, 0.53), 38),
    (B18 - 0.02, Cc(0.46, 0.53, 0.61), Cc(0.14, 0.88, 0.51), 42),
    (B18, Cc(0.62, 0.36, 0.6), Cc(0.16, 0.96, 0.38), 34, "cut"),                         # 18 the magnet falls
    (B19 - 0.02, Cc(0.64, 0.34, 0.6), Cc(0.16, 0.96, 0.36), 34),
    (B19, (-19.0, -15.0, 3.0), (-1.0, 3.0, -0.4), 20, "cut"),                            # 19 pull back: the whole line
    (B20, (-23.0, -20.0, 4.8), (0.0, 4.0, 0.2), 20),                                     # 20 dusk pull-out
    (DUR, (-27.0, -26.0, 7.5), (1.0, 5.0, 0.8), 20),
]
SHOTS.sort(key=lambda s: s[0])
HOOK = [(0.0, Cc(1.0, 0.74, 3.64), Cc(0.36, 0.9, 3.38), 40), (1.0, Cc(0.66, 0.83, 3.5), Cc(0.36, 0.9, 3.36), 40),        # push in on the glass
        (2.3, Cc(0.95, 0.8, 1.95), Cc(0.22, 0.9, 1.0), 34), (B2 - 0.05, Cc(0.62, 0.8, 0.76), Cc(0.13, 0.9, 0.42), 32)]  # down through the floor
def hook_cam(t):
    k = max(i for i, h in enumerate(HOOK) if h[0] <= t + 1e-6) if t < HOOK[-1][0] else len(HOOK) - 2
    k = min(k, len(HOOK) - 2); a, b = HOOK[k], HOOK[k + 1]; p = clamp01((t - a[0]) / (b[0] - a[0]))
    u = p if k == 0 else (p * p * (3 - 2 * p) if k == 2 else p)          # moves from frame 1; settles at the end
    return Vector(a[1]).lerp(Vector(b[1]), u), Vector(a[2]).lerp(Vector(b[2]), u), a[3] + (b[3] - a[3]) * u
cam_loc, cam_tgt, cam_lens = [], [], []
for t in TS:
    if t < B2:
        l0, g0, n0 = hook_cam(t); cam_loc.append(l0); cam_tgt.append(g0); cam_lens.append(n0); continue
    k = max(i for i, s in enumerate(SHOTS) if s[0] <= t + 1e-6)
    l0, g0, n0 = Vector(SHOTS[k][1]), Vector(SHOTS[k][2]), SHOTS[k][3]
    if k + 1 < len(SHOTS) and not (len(SHOTS[k + 1]) > 4 and SHOTS[k + 1][4] == "cut"):
        t0_, t1 = SHOTS[k][0], SHOTS[k + 1][0]
        u = ease((t - t0_) / (t1 - t0_)) if t1 > t0_ else 1.0
        l0 = l0.lerp(Vector(SHOTS[k + 1][1]), u); g0 = g0.lerp(Vector(SHOTS[k + 1][2]), u); n0 = n0 + (SHOTS[k + 1][3] - n0) * u
    cam_loc.append(l0); cam_tgt.append(g0); cam_lens.append(n0)
def look_at(l, g, t):
    f = (g - l).normalized(); up = Vector((0, 0, 1))
    if abs(f.z) > 0.97: up = Vector((0, 1, 0))
    x = f.cross(up).normalized(); y = x.cross(f).normalized()
    return Matrix((x, y, -f)).transposed().to_euler()
cam_rot = [look_at(l, g, t) for l, g, t in zip(cam_loc, cam_tgt, TS)]
for ax in range(3):
    bake(cam, "location", ax, [v[ax] for v in cam_loc]); bake(cam, "rotation_euler", ax, [r_[ax] for r_ in cam_rot])
bake_scalar(cam_d, "lens", cam_lens)
cam_d.dof.use_dof = True
bake_scalar(cam_d, "dof.focus_distance", [(g - l).length for l, g in zip(cam_loc, cam_tgt)])
bake_scalar(cam_d, "dof.aperture_fstop", [max(4.0, min(22.0, 0.25 * (g - l).length)) if set_at(t) == "A" else (8.0 if set_at(t) == "C" else 11.0)
                                          for l, g, t in zip(cam_loc, cam_tgt, TS)])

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
scene.cycles.max_bounces = 8; scene.cycles.transmission_bounces = 8; scene.cycles.transparent_max_bounces = 24; scene.cycles.volume_bounces = 0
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
print("[fx] Mantaflow not used (PLAN: no free water shot); water = particles + a faint bore volume")
R0, R1 = max(1, F(T_REL) - 4), min(FRAMES, F(T_MREL + 2.0))
if "--no-rigid-bake" in ARGS: print("[fx] bake_rigid deferred")
else:
    _t0 = time.time(); fx.bake_rigid(R0, R1); print("[fx] bake_rigid", R0, R1, round(time.time() - _t0, 1), "s")

# ================= export =================
AP = {"x_main": (XMAIN, -2.6, ZMAIN + 0.1), "x_curbstop": (XCS, -0.05, -0.5), "x_scale": Bb(-0.69, 0.58, 0.9),
      "x_utility": (-6.0, -0.05, -1.2), "x_you": (2.0, -0.05, -1.2), "x_shutoff": Cc(PX + 0.09, PY, 0.79),
      "x_meter": Cc(PX, PY + 0.25, 1.06), "x_scratch": tuple(P_TOP.lerp(P_BOT, 0.45)), "x_houseline": (11.0, -0.05, -1.22)}
def project(p, fr):
    """exact pinhole projection with the baked camera (sensor fit AUTO = 36 mm across the 1920 px height)"""
    l, rot, f = cam_loc[fr], cam_rot[fr], cam_lens[fr]
    q = rot.to_matrix().transposed() @ (Vector(p) - l)
    if q.z >= -1e-3: return [-9999, -9999]
    k = f / 36.0 * 1920.0
    return [round(540 + k * q.x / -q.z, 1), round(960 - k * q.y / -q.z, 1)]
anchors = {k: [project(p_, fr) for fr in range(FRAMES)] for k, p_ in AP.items()}
try:
    from bpy_extras.object_utils import world_to_camera_view
    for nm, fr in (("x_curbstop", F(T_VALVE) + 5), ("x_meter", F(B17) + 10)):
        scene.frame_set(fr); p = world_to_camera_view(scene, cam, Vector(AP[nm]))
        print("PROJ check", nm, fr, anchors[nm][fr - 1], [round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)])
    scene.frame_set(1)
except Exception as e: print("proj check skipped", e)
RR = lambda a, b: [round(a, 3), round(b, 3)]
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4]}
for i, b in enumerate(B[:20]): events[f"b{i + 1}"] = round(b, 3)
events.update({"hook_red": round(T_LEADRED, 3), "xray": RR(T_XRAY0, T_XRAY1), "crust_glow": round(T_CRUSTGLOW, 3), "key_pop": RR(T_KEY0, T_KEY1),
               "main_glow": round(T_MAIN, 3), "flow": RR(T_BRANCH, T_HOUSE + 0.2), "valve": round(T_VALVE, 3), "gold": round(T_GOLD, 3),
               "grey": RR(T_GREY0, T_GREY1), "copper_new": RR(T_NEW, T_NEW + 1.3), "ortho": round(T_ORTHO, 3), "grow": RR(T_GROW0, T_GROW1),
               "warm": round(T_WARM, 3), "crack": round(T_CRACK, 3), "flakes_off": round(T_REL, 3), "flint": round(T_FLINT, 3),
               "split": round(T_SPLIT, 3), "util_cyan": round(T_UTIL, 3), "you_gold": round(T_YOU, 3), "dig": round(T_FIX, 3),
               "copper_swap": RR(T_FIX, T_SWAP1), "red_pulse": round(T_LAWN, 3), "key_in": RR(T_KEYIN0, T_SCR0), "scratch": RR(T_SCR0, T_SCR1),
               "key_away": round(T_SCR1 + 0.1, 3), "magnet_in": RR(T_MAGIN, T_MAG), "magnet_touch": round(T_MAG, 3), "magnet_slide": round(T_WONT, 3),
               "magnet_release": round(T_MREL, 3), "magnet_land": round(T_MREL + 0.31, 3), "could_red": round(T_COULD, 3),
               "call_glow": round(B19 + 0.2, 3), "dusk": RR(B19 + 0.6, B19 + 3.2), "cta": round(B20, 3)})
json.dump({"fps": FPS, "frames": FRAMES, "duration": DUR, "vo_offset": VO, "cues": C, "events": events, "anchors": anchors},
          open(os.path.join(HERE, "timeline.json"), "w"))
print("EVENTS", events, "DUR", DUR, "FRAMES", FRAMES)
save = arg("--save")
if save: bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(save))
out = arg("--out", os.path.join(HERE, "checks"))
if not os.path.isabs(out): out = os.path.join(HERE, out)
fx.upgrade(os.path.join(HERE, "upgrade.json"))   # shake window (beat-15 dig burst only)
if "--stills" in ARGS:
    os.makedirs(out, exist_ok=True)
    r.resolution_percentage = int(arg("--pct", "25"))
    for fr in [int(x) for x in arg("--stills").split(",")]:
        scene.frame_set(fr); r.filepath = os.path.join(out, f"still_{fr:04d}.png")
        t0 = time.time(); bpy.ops.render.render(write_still=True); print("STILL", fr, round(time.time() - t0, 1))
if "--anim" in ARGS:
    if "--range" in ARGS: scene.frame_start, scene.frame_end = [int(x) for x in arg("--range").split(",")]
    r.filepath = os.path.join(out, "f_"); bpy.ops.render.render(animation=True)
