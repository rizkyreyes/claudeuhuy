# Inside your chimney (3d-62): "Your chimney isn't just a hollow brick tube. It's a stack of hidden parts, and if one fails, fire can reach
# your walls." Top to bottom: cap (hood + mesh screen: rain, animals, sparks), crown (concrete slab, cracks -> water -> bricks break apart),
# clay flue liner (keeps heat and gases away from the wood framing), creosote (smoke cools, sticks as tar, burns: chimney fire ~2,000 F,
# cracked liner lets heat reach the wood), damper (open for a fire, closed otherwise), smoke shelf (catches rain and debris), failure to
# clean = leading cause of home heating fires, inspect every year (NFPA 211).
# Illustrative, 1 unit = 1 cm. ONE set: side section of an exterior masonry chimney on a house wall, cut at y = 0 (camera at -y).
# The fireplace opening faces -x (into the room), the house is at x < 0, the chimney masonry spans x 0..65, z 0..830.
# Generic parts, no brand, no text, no people, no animals.
# Run from the episode folder:
#   blender -b -y -P build_scene.py -- --save scene.blend [--stills f1,f2 --pct 25 --samples 8 --out checks] [--anim --out frames] [--cpu] [--no-rigid-bake] [--bake-fluid]
import bpy, bmesh, json, math, os, random, sys
from mathutils import Vector, Matrix, Euler
from bpy_extras.object_utils import world_to_camera_view


ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
arg = lambda n, d=None: ARGS[ARGS.index(n) + 1] if n in ARGS else d
HERE = os.path.dirname(os.path.abspath(__file__))
WORDS = json.load(open(os.path.join(HERE, "assets", "vo", "audio_meta.json"), encoding="utf-8"))["scenes"][0]["words"]
FPS, VO = 30, 0.30
DUR = round(WORDS[-1]["end"] + VO + 1.0, 2)   # CTA ending (19-20 Nov): question + "Tell me in the comments.", then ~1 s fade
FRAMES = int(round(DUR * FPS))
F = lambda t: max(1, int(round(t * FPS)) + 1)
random.seed(42)

# ---------- word cues, chained: next occurrence after the previous cue ----------
norm = lambda s: "".join(ch for ch in s.lower() if ch.isalnum())
_last = [-1.0]
def TA(word):
    for w in WORDS:
        t = round(VO + w["start"], 3)
        if t > _last[0] + 0.01 and norm(w["text"]) == norm(word):
            _last[0] = t; return t
    raise ValueError(f'cue "{word}" after {_last[0]} not found')
CUES = [("your","Your"),("chimney","chimney"),("hollow","hollow"),("tube","tube."),("stack","stack"),("hidden","hidden"),("parts","parts,"),
  ("fails","fails,"),("fire","fire"),("walls","walls."),("up","Up"),("cap","cap,"),("metal","metal"),("mesh","mesh"),("keeps","keeps"),("rain","rain"),
  ("animals","animals,"),("stops","stops"),("sparks","sparks"),("roof","roof."),("under","Under"),("crown","crown,"),("concrete","concrete"),
  ("sheds","sheds"),("water","water"),("bricks","bricks."),("when","When"),("cracks","cracks,"),("water2","water"),("soaks","soaks"),("break","break"),
  ("apart","apart."),("smoke","smoke"),("never","never"),("touches","touches"),("clay","clay"),("liner","liner"),("runs","runs"),("down","down,"),
  ("keeping","keeping"),("heat","heat"),("away","away"),("wood","wood"),("framing","framing"),("heres","Here's"),("hidden2","hidden"),("danger","danger."),
  ("smoke2","Smoke"),("cools","cools"),("climbs","climbs,"),("part","part"),("sticks","sticks"),("liner2","liner"),("tar","tar"),("creosote","creosote."),
  ("creosote2","creosote"),("burns","burns."),("enough","enough"),("builds","builds"),("chimney2","chimney"),("catch","catch"),("fire2","fire,"),
  ("two","two"),("thousand","thousand"),("degrees","degrees."),("people","People"),("roars","roars"),("freight","freight"),("train","train."),
  ("crack","crack"),("liner3","liner"),("heat2","heat"),("reach","reach"),("wood2","wood."),("lower","Lower"),("damper","damper,"),("metal2","metal"),
  ("flap","flap."),("open","Open"),("fire3","fire,"),("close","close"),("none","none,"),("or","or"),("warm","warm"),("air","air"),("escapes","escapes."),
  ("behind","Behind"),("smoke3","smoke"),("shelf","shelf,"),("ledge","ledge"),("catches","catches"),("rain2","rain"),("debris","debris."),
  ("failure","Failure"),("clean","clean,"),("mostly","mostly"),("creosote3","creosote,"),("leading","leading"),("cause","cause"),("home","home"),
  ("heating","heating"),("fires","fires."),("so","So"),("fire4","fire"),("standard","standard"),("inspect","inspect"),("every","every"),("year","year."),
  ("when2","When"),("chimney3","chimney"),("last","last"),("inspected","inspected?"),("tell","Tell"),("comments","comments.")]
C = {}
for name, word in CUES: C[name] = TA(word)
C["end"] = DUR
C["end"] = DUR
bpy.ops.wm.read_factory_settings(use_empty=True)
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
def fcurve(owner, path, index):
    owner.keyframe_insert(path, index=index, frame=1)
    ad = owner.animation_data; act = ad.action
    try: fcs = act.fcurves
    except AttributeError:
        from bpy_extras import anim_utils
        fcs = anim_utils.action_get_channelbag_for_slot(act, ad.action_slot).fcurves
    return fcs.find(path, index=index)
def bake(owner, path, index, values):
    """values[f-1] for every frame, linear (fast path: foreach_set instead of keyframe_insert)."""
    fc = fcurve(owner, path, index)
    fc.keyframe_points.clear(); fc.keyframe_points.add(len(values))
    co = []
    for i, v in enumerate(values): co += [i + 1, v]
    fc.keyframe_points.foreach_set("co", co)
    fc.keyframe_points.foreach_set("interpolation", [1] * len(values))      # LINEAR
    fc.update(); return fc
TS = [(fr - 1) / FPS for fr in range(1, FRAMES + 1)]
def bake_fn(owner, path, index, fn): return bake(owner, path, index, [fn(t) for t in TS])
def coll(name):
    c = bpy.data.collections.new(name); scene.collection.children.link(c); return c
CL = coll("Chimney")
scene.gravity = (0.0, 0.0, -981.0)               # 1 unit = 1 cm: real gravity in cm/s^2 (rigid body + particles)
# ---------- easing ----------
def ease(p): p = max(0.0, min(1.0, p)); return p * p * (3 - 2 * p)
def lin(p): return max(0.0, min(1.0, p))
def PW(keys):
    """Piecewise eased curve through (t, value) keys."""
    def f(t):
        if t <= keys[0][0]: return keys[0][1]
        for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
            if t <= t1: return v0 + (v1 - v0) * ease((t - t0) / (t1 - t0)) if t1 > t0 else v1
        return keys[-1][1]
    return f
def drop(t, t0, h=8.0, d=0.55):
    """Vertical offset of a piece dropped in at t0 (starts h above, lands with a tiny bounce)."""
    p = (t - t0) / d
    if p <= 0: return h
    if p >= 1: return 0.0 if t > t0 + d + 0.25 else 0.10 * math.sin(math.pi * (t - t0 - d) / 0.25)
    pp = lin(p); return h * (1 - pp * pp)
def pop(t, t0, d=0.25):
    """0 -> 1.12 -> 1 scale pop."""
    p = (t - t0) / d
    if p <= 0: return 0.0
    if p >= 1.6: return 1.0
    if p <= 1: return 1.12 * ease(p)
    return 1.12 - 0.12 * ease((p - 1) / 0.6)

# ---------- materials ----------
def new_mat(name):
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    return m, m.node_tree, b
def mat(name, rgb, rough=0.4, metallic=0.0, emit_rgb=(1.0, 0.74, 0.27), noise=0.0, alpha=1.0):
    m, nt, b = new_mat(name)
    b.inputs["Base Color"].default_value = (*rgb, 1); b.inputs["Metallic"].default_value = metallic
    b.inputs["Roughness"].default_value = rough
    if noise:
        tc = nt.nodes.new("ShaderNodeTexCoord"); n = nt.nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = noise; nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
        mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs[3].default_value = rough * 0.7; mr.inputs[4].default_value = rough * 1.4
        nt.links.new(n.outputs["Fac"], mr.inputs[0]); nt.links.new(mr.outputs[0], b.inputs["Roughness"])
    b.inputs["Emission Color"].default_value = (*emit_rgb, 1); b.inputs["Emission Strength"].default_value = 0.0
    if alpha < 1.0: b.inputs["Alpha"].default_value = alpha
    return m, b
def glow(bsdf, keys):
    """Emission strength keys [(t, value), ...]."""
    inp = bsdf.inputs["Emission Strength"]
    for t, v in keys:
        inp.default_value = v; inp.keyframe_insert("default_value", frame=F(t))
def pulse(t0, peak, base=0.0, up=0.15, hold=0.5, down=0.6): return [(t0 - 0.01, base), (t0 + up, peak), (t0 + up + hold, peak), (t0 + up + hold + down, base)]
# ---------- geometry helpers ----------
def mesh_obj(name, bm, mats, parent=None, link=True):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for m_ in (mats if isinstance(mats, (list, tuple)) else [mats]):
        if m_: me.materials.append(m_)
    o = bpy.data.objects.new(name, me)
    if link: CL.objects.link(o)
    if parent: o.parent = parent; o.matrix_parent_inverse = Matrix.Identity(4)
    return o
def add_box(bm, x0, x1, y0, y1, z0, z1, mi=0):
    (x0, x1), (y0, y1), (z0, z1) = sorted((x0, x1)), sorted((y0, y1)), sorted((z0, z1))
    r = bmesh.ops.create_cube(bm, size=1.0); vs = r["verts"]
    bmesh.ops.scale(bm, verts=vs, vec=(x1 - x0, y1 - y0, z1 - z0))
    bmesh.ops.translate(bm, verts=vs, vec=((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
    for f in {f for v in vs for f in v.link_faces}: f.material_index = mi
    return vs
def box(name, x0, x1, y0, y1, z0, z1, m_, parent=None):
    bm = bmesh.new(); add_box(bm, x0, x1, y0, y1, z0, z1); return mesh_obj(name, bm, m_, parent)
def add_cyl(bm, r, depth, axis, center, seg=24, mi=0, r2=None):
    res = bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=depth); vs = res["verts"]
    if axis == "X": bmesh.ops.rotate(bm, verts=vs, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(90), 3, "Y"))
    if axis == "Y": bmesh.ops.rotate(bm, verts=vs, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(90), 3, "X"))
    bmesh.ops.translate(bm, verts=vs, vec=center)
    for f in {f for v in vs for f in v.link_faces}: f.material_index = mi
    return vs
def cyl(name, r, depth, axis, center, m_, parent=None, seg=24):
    bm = bmesh.new(); add_cyl(bm, r, depth, axis, center, seg); return mesh_obj(name, bm, m_, parent)
def cut_front(bm, y_cut, fill=True):
    """Keep only the part with y >= y_cut (the cutaway plane), cap the cut."""
    geom = list(bm.verts) + list(bm.edges) + list(bm.faces)
    res = bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, y_cut, 0), plane_no=(0, 1, 0), clear_inner=True)
    if fill:
        open_edges = [e for e in bm.edges if len(e.link_faces) < 2]      # the cut opening (geom_cut misses edges that already lay on the plane)
        if open_edges: bmesh.ops.edgeloop_fill(bm, edges=open_edges)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
def half_cyl(name, r, x, y_center, y_cut, z0, z1, m_, parent=None, seg=32):
    """Vertical cylinder cut at the cutaway plane (origin at the cylinder axis, z0 local bottom)."""
    bm = bmesh.new(); add_cyl(bm, r, z1 - z0, "Z", (0, 0, (z0 + z1) / 2), seg)
    cut_front(bm, y_cut - y_center)
    o = mesh_obj(name, bm, m_, parent); o.location = (x, y_center, 0); return o
def add_bar(bm, p0, p1, w, mi=0):
    """Square bar between two points."""
    p0, p1 = Vector(p0), Vector(p1); d = p1 - p0; L = d.length
    r = bmesh.ops.create_cube(bm, size=1.0); vs = r["verts"]
    M = Matrix.Translation((p0 + p1) / 2) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Diagonal((w, w, L, 1))
    bmesh.ops.transform(bm, matrix=M, verts=vs)
    for f in {f for v in vs for f in v.link_faces}: f.material_index = mi
def empty(name, loc=(0, 0, 0), parent=None):
    o = bpy.data.objects.new(name, None); CL.objects.link(o); o.location = loc
    if parent: o.parent = parent; o.matrix_parent_inverse = Matrix.Identity(4)
    return o
def add_arrow(bm, base, direction, length, width, y=0.0, mi=0):
    """Flat arrow in the XZ plane (facing -Y) from base along a 2D direction (dx, dz)."""
    d = Vector((direction[0], 0, direction[1])).normalized(); n = Vector((-d.z, 0, d.x))
    b0 = Vector((base[0], y, base[1])); hl = min(length * 0.45, width * 1.8)
    tip = b0 + d * length; neck = b0 + d * (length - hl)
    th = 0.12 * width
    pts = [b0 + n * width * 0.28, neck + n * width * 0.28, neck + n * width * 0.7, tip, neck - n * width * 0.7, neck - n * width * 0.28, b0 - n * width * 0.28]
    front = [bm.verts.new(p + Vector((0, -th, 0))) for p in pts]; back = [bm.verts.new(p + Vector((0, th, 0))) for p in pts]
    # shaft quad + head triangle on both sides, then side walls
    for vs in (front, back):
        f1 = bm.faces.new([vs[0], vs[1], vs[5], vs[6]]); f2 = bm.faces.new([vs[2], vs[3], vs[4]])
        f1.material_index = f2.material_index = mi
    for i in range(len(pts)):
        j = (i + 1) % len(pts)
        if (i, j) in ((1, 2), (4, 5)): continue
        try: bm.faces.new([front[i], front[j], back[j], back[i]]).material_index = mi
        except ValueError: pass


def tiles(name, rgb1, rgb2, scale, plane="XZ"):
    m, nt, b = new_mat(name); N, L = nt.nodes, nt.links
    tc = N.new("ShaderNodeTexCoord"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], sep.inputs[0])
    cmb = N.new("ShaderNodeCombineXYZ")
    a, c = (("X", "Z") if plane == "XZ" else ("X", "Y"))
    L.new(sep.outputs[a], cmb.inputs[0]); L.new(sep.outputs[c], cmb.inputs[1])
    br = N.new("ShaderNodeTexBrick"); L.new(cmb.outputs[0], br.inputs["Vector"])
    br.inputs["Scale"].default_value = scale; br.inputs["Mortar Size"].default_value = 0.02; br.inputs["Brick Width"].default_value = 1.0
    br.inputs["Row Height"].default_value = 1.0; br.offset = 0.0
    br.inputs["Color1"].default_value = (*rgb1, 1); br.inputs["Color2"].default_value = (*rgb2, 1); br.inputs["Mortar"].default_value = (0.25, 0.25, 0.26, 1)
    L.new(br.outputs["Color"], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.35
    return m

def keyval(node_socket, keys):
    for t, v in keys:
        node_socket.default_value = v; node_socket.keyframe_insert("default_value", frame=F(t))

def mask_nodes(nt, scale, thr_keys, name):
    """noise > threshold (keyed) -> 0/1 mask; lower threshold = more spots."""
    N, L = nt.nodes, nt.links
    tc = N.new("ShaderNodeTexCoord"); nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = scale
    nz.inputs["Detail"].default_value = 6.0
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    thr = N.new("ShaderNodeValue"); thr.name = name; keyval(thr.outputs[0], thr_keys)
    gt = N.new("ShaderNodeMath"); gt.operation = "GREATER_THAN"; L.new(nz.outputs["Fac"], gt.inputs[0]); L.new(thr.outputs[0], gt.inputs[1])
    return gt.outputs[0]
def mix_rgb(nt, fac, a, b):
    m = nt.nodes.new("ShaderNodeMix"); m.data_type = "RGBA"
    nt.links.new(fac, m.inputs[0])
    if isinstance(a, tuple): m.inputs[6].default_value = (*a, 1)
    else: nt.links.new(a, m.inputs[6])
    if isinstance(b, tuple): m.inputs[7].default_value = (*b, 1)
    else: nt.links.new(b, m.inputs[7])
    return m.outputs[2]


def lathe(name, prof, m_, a0=0.0, ang=math.pi, seg=48, loc=(0, 0, 0), smooth=True, link=True):
    bm = bmesh.new()
    vs = [bm.verts.new((r * math.cos(a0), r * math.sin(a0), z)) for r, z in prof]
    f = bm.faces.new(vs)
    bmesh.ops.spin(bm, geom=vs + list(f.edges) + [f], cent=(0, 0, 0), axis=(0, 0, 1), angle=ang, steps=seg, use_duplicate=False)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = mesh_obj(name, bm, m_, link=link); o.location = loc
    if smooth:
        try: o.data.shade_smooth(); o.data.set_sharp_from_angle(angle=math.radians(40))
        except Exception: pass
    return o
def tube_prof(r0, r1, z0, z1): return [(r0, z0), (r1, z0), (r1, z1), (r0, z1)]
def full_cyl(name, r, x, y, z0, z1, m_, seg=32):
    return cyl(name, r, z1 - z0, "Z", (x, y, (z0 + z1) / 2), m_, seg=seg)

def water_sec(name, glow_rgb=(0.30, 0.92, 1.0), vol_rgb=(0.16, 0.46, 0.62), dens=0.035):
    """Section water: clear tinted transmission (IOR 1.0) + a blue volume, emission keyable for glows."""
    m, nt, b = new_mat(name)
    b.inputs["Base Color"].default_value = (0.55, 0.85, 0.95, 1); b.inputs["Roughness"].default_value = 0.02
    b.inputs["IOR"].default_value = 1.0; b.inputs["Transmission Weight"].default_value = 1.0
    b.inputs["Emission Color"].default_value = (*glow_rgb, 1); b.inputs["Emission Strength"].default_value = 0.0
    out = next(x for x in nt.nodes if x.type == "OUTPUT_MATERIAL")
    va = nt.nodes.new("ShaderNodeVolumeAbsorption"); va.inputs["Color"].default_value = (*vol_rgb, 1); va.inputs["Density"].default_value = dens
    vs = nt.nodes.new("ShaderNodeVolumeScatter"); vs.inputs["Color"].default_value = (0.25, 0.62, 0.78, 1); vs.inputs["Density"].default_value = dens * 0.35
    ad = nt.nodes.new("ShaderNodeAddShader"); nt.links.new(va.outputs[0], ad.inputs[0]); nt.links.new(vs.outputs[0], ad.inputs[1])
    nt.links.new(ad.outputs[0], out.inputs["Volume"])
    lp = nt.nodes.new("ShaderNodeLightPath"); tr = nt.nodes.new("ShaderNodeBsdfTransparent"); tr.inputs["Color"].default_value = (0.85, 0.95, 1.0, 1)
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mx.inputs[0]); nt.links.new(b.outputs[0], mx.inputs[1]); nt.links.new(tr.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs["Surface"])
    return m, b, va
def ghost(name, rgb):
    """Invisible until its 'Fac' value is keyed up: transparent -> glowing tint (for 'air' and 'displaced water')."""
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    nt = m.node_tree; N, L = nt.nodes, nt.links
    for n in list(N):
        if n.type != "OUTPUT_MATERIAL": N.remove(n)
    out = next(n for n in N if n.type == "OUTPUT_MATERIAL")
    tr = N.new("ShaderNodeBsdfTransparent"); em = N.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (*rgb, 1); em.inputs["Strength"].default_value = 1.4
    ad = N.new("ShaderNodeAddShader"); L.new(tr.outputs[0], ad.inputs[0]); L.new(em.outputs[0], ad.inputs[1])
    tr2 = N.new("ShaderNodeBsdfTransparent")
    mx = N.new("ShaderNodeMixShader"); mx.inputs[0].default_value = 0.0
    L.new(tr2.outputs[0], mx.inputs[1]); L.new(ad.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], out.inputs["Surface"])
    tr.inputs["Color"].default_value = (0.75, 0.75, 0.75, 1)
    return m, mx.inputs[0]

def bake_scalar(owner, path, values):
    owner.keyframe_insert(path, frame=1)
    ad = owner.animation_data; act = ad.action
    try: fcs = act.fcurves
    except AttributeError:
        from bpy_extras import anim_utils
        fcs = anim_utils.action_get_channelbag_for_slot(act, ad.action_slot).fcurves
    fc = fcs.find(path) or fcs.find(path, index=0)
    fc.keyframe_points.clear(); fc.keyframe_points.add(len(values)); co = []
    for i, v in enumerate(values): co += [i + 1, v]
    fc.keyframe_points.foreach_set("co", co); fc.keyframe_points.foreach_set("interpolation", [1] * len(values)); fc.update()
def par(o, p):
    o.parent = p; o.matrix_parent_inverse = Matrix.Identity(4); return o
def bake_loc(o, fn):
    vals = [fn(t) for t in TS]
    for ax in range(3): bake(o, "location", ax, [v[ax] for v in vals])
def bake_scale(o, fn):
    vals = [fn(t) for t in TS]
    for ax in range(3): bake(o, "scale", ax, [v[ax] for v in vals])
def bsdf_of(m): return next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")

# ================= fx power-ups (pipeline3d/fx.py, Rizky 15 Nov 2026) =================
sys.path.insert(0, os.path.join(HERE, "..", "..", "pipeline3d"))
import fx
NODE = lambda nt, kind: nt.nodes.new(kind)
def MATH(nt, op, a, b=None, clamp=False):
    n = nt.nodes.new("ShaderNodeMath"); n.operation = op; n.use_clamp = clamp
    for i, v in enumerate((a, b)):
        if v is None: continue
        if isinstance(v, (int, float)): n.inputs[i].default_value = v
        else: nt.links.new(v, n.inputs[i])
    return n.outputs[0]
def VALUE(nt, name, keys):
    v = nt.nodes.new("ShaderNodeValue"); v.name = name; keyval(v.outputs[0], keys); return v.outputs[0]



# ================= extra helpers =================
FLUID_BAKE = "--bake-fluid" in ARGS
def add_seg(bm, p0, p1, r, seg=8, mi=0):
    """Round tube segment between two points."""
    p0, p1 = Vector(p0), Vector(p1); d = p1 - p0; L = d.length
    if L < 1e-6: return
    res = bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r, depth=L); vs = res["verts"]
    M = Matrix.Translation((p0 + p1) / 2) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=M, verts=vs)
    for f in {f for v in vs for f in v.link_faces}: f.material_index = mi
def add_poly(bm, pts, r, seg=8, mi=0):
    for a, b in zip(pts, pts[1:]): add_seg(bm, a, b, r, seg, mi)
def sag_pts(a, b, sag, n=14):
    a, b = Vector(a), Vector(b)
    return [a.lerp(b, i / n) - Vector((0, 0, 4 * sag * (i / n) * (1 - i / n))) for i in range(n + 1)]
def poly_obj(name, pts, r, m_, seg=8):
    bm = bmesh.new(); add_poly(bm, pts, r, seg); return mesh_obj(name, bm, m_)
class Path:
    def __init__(self, pts):
        self.p = [Vector(x) for x in pts]; self.s = [0.0]
        for a, b in zip(self.p, self.p[1:]): self.s.append(self.s[-1] + (b - a).length)
        self.L = self.s[-1]
    def at(self, s):
        import bisect
        s = max(0.0, min(self.L, s)); i = min(len(self.p) - 2, max(0, bisect.bisect_right(self.s, s) - 1))
        seg = self.s[i + 1] - self.s[i]
        return self.p[i].lerp(self.p[i + 1], (s - self.s[i]) / seg if seg > 0 else 0)
def sphere_mesh(name, r, sub=2):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    try: me.shade_smooth()
    except Exception: pass
    return me
def obj_from(name, me, m_=None, loc=(0, 0, 0)):
    o = bpy.data.objects.new(name, me); CL.objects.link(o); o.location = loc
    if m_ and not me.materials: me.materials.append(m_)
    return o
def beads(name, path, n, r, m_, wins, speed, scale_fn=None, loop_period=None):
    """n glowing beads running along a Path, visible only inside wins. loop_period makes t=0 and t=DUR identical."""
    me = sphere_mesh(name, r); me.materials.append(m_); out = []
    gap = path.L / n
    for i in range(n):
        o = obj_from(f"{name}{i}", me)
        def fn(t, i=i):
            if loop_period: u = (t % loop_period) / loop_period; s = (u + i / n) % 1.0 * path.L
            else: s = (i * gap + speed * t) % path.L
            return tuple(path.at(s))
        bake_loc(o, fn)
        if scale_fn: bake_scale(o, lambda t, i=i: (scale_fn(t, i),) * 3)
        windows(o, wins); out.append(o)
    return out
def emit_mat(name, rgb, strength):
    m, b = mat(name, (0.02, 0.02, 0.02), rough=0.5, emit_rgb=rgb); b.inputs["Emission Strength"].default_value = strength; return m, b


# ================= sweep tubes (one watertight mesh per pipe, for booleans) =================
def chaikin(pts, it=3):
    p = [Vector(x) for x in pts]
    for _ in range(it):
        q = [p[0]]
        for a, b in zip(p, p[1:]): q += [a.lerp(b, 0.25), a.lerp(b, 0.75)]
        q.append(p[-1]); p = q
    return p
def sweep_bm(pts, radii, seg=28, cap=True):
    bm = bmesh.new(); rings = []
    n = len(pts); t_prev = None; nrm = None
    for i, p in enumerate(pts):
        t = (pts[min(n - 1, i + 1)] - pts[max(0, i - 1)]).normalized()
        if nrm is None:
            a = Vector((0, 1, 0)) if abs(t.y) < 0.9 else Vector((1, 0, 0)); nrm = (a - t * a.dot(t)).normalized()
        else:
            nrm = (nrm - t * nrm.dot(t)).normalized()
        b = t.cross(nrm); r = radii[i]
        rings.append([bm.verts.new(p + r * (math.cos(2 * math.pi * k / seg) * nrm + math.sin(2 * math.pi * k / seg) * b)) for k in range(seg)])
    for r0, r1 in zip(rings, rings[1:]):
        for k in range(seg):
            bm.faces.new([r0[k], r0[(k + 1) % seg], r1[(k + 1) % seg], r1[k]])
    if cap:
        bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm
def interp_r(pts, keys):
    """radius per point from (fraction of length, r) keys."""
    s = [0.0]
    for a, b in zip(pts, pts[1:]): s.append(s[-1] + (b - a).length)
    out = []
    for si in s:
        u = si / s[-1]
        for (u0, r0), (u1, r1) in zip(keys, keys[1:]):
            if u <= u1: out.append(r0 + (r1 - r0) * ((u - u0) / (u1 - u0) if u1 > u0 else 1)); break
        else: out.append(keys[-1][1])
    return out
def half_pipe(name, pts, radii, m_, seg=32):
    bm = sweep_bm(pts, radii, seg, cap=False); cut_front(bm, 0.0, fill=False)
    o = mesh_obj(name, bm, m_)
    try: o.data.shade_smooth()
    except Exception: pass
    return o
def cutter(name, pts, radii, seg=28):
    o = mesh_obj(name, sweep_bm(pts, radii, seg, cap=True), None); o.hide_render = True; o.display_type = "WIRE"; return o
def boolean(target, cut, name="Cut"):
    md = target.modifiers.new(name, "BOOLEAN"); md.operation = "DIFFERENCE"; md.object = cut
    try: md.solver = "EXACT"
    except Exception: pass
    return md



def windows_r(obj, wins):
    """render-only visibility (rigid bodies must stay in the sim)"""
    def kr(o, fr, h): key(o, "hide_render", fr, h, "CONSTANT")
    kr(obj, 1, True)
    for t0, t1 in wins:
        kr(obj, 1 if t0 <= 0 else F(t0), False)
        if t1 < DUR: kr(obj, F(t1), True)

# ================= helpers for this episode =================
def rbox_bm(x0, x1, y0, y1, z0, z1, r, seg=4):
    bm = bmesh.new(); add_box(bm, x0, x1, y0, y1, z0, z1)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=r, segments=seg, profile=0.5, affect="EDGES")
    return bm
def rbox(name, x0, x1, y0, y1, z0, z1, r, m_, seg=4):
    o = mesh_obj(name, rbox_bm(x0, x1, y0, y1, z0, z1, r, seg), m_)
    try: o.data.shade_smooth(); o.data.set_sharp_from_angle(angle=math.radians(35))
    except Exception: pass
    return o
def cut_back(bm, y_cut, fill=True):
    """Keep only y <= y_cut (the removable front half)."""
    geom = list(bm.verts) + list(bm.edges) + list(bm.faces)
    bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, y_cut, 0), plane_no=(0, 1, 0), clear_outer=True)
    if fill:
        oe = [e for e in bm.edges if len(e.link_faces) < 2]
        if oe: bmesh.ops.edgeloop_fill(bm, edges=oe)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
def solidify(o, th):
    md = o.modifiers.new("Solid", "SOLIDIFY"); md.thickness = th; md.offset = -1.0; md.use_even_offset = True; return md
def torus(name, R, r, m_, loc, segU=40, segV=16):
    prof = [(R + r * math.cos(2 * math.pi * k / segV), r * math.sin(2 * math.pi * k / segV)) for k in range(segV)]
    bm = bmesh.new()
    rings = [[bm.verts.new(((rr) * math.cos(2 * math.pi * i / segU), (rr) * math.sin(2 * math.pi * i / segU), zz)) for rr, zz in prof] for i in range(segU)]
    for i in range(segU):
        a, b = rings[i], rings[(i + 1) % segU]
        for k in range(segV): bm.faces.new([a[k], a[(k + 1) % segV], b[(k + 1) % segV], b[k]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = mesh_obj(name, bm, m_); o.location = loc
    try: o.data.shade_smooth()
    except Exception: pass
    return o
def tube(name, pts, r, m_, seg=14, half=False):
    pts = chaikin([Vector(p) for p in pts], 3)
    bm = sweep_bm(pts, [r] * len(pts), seg, cap=not half)
    if half: cut_front(bm, 0.0, fill=False)
    o = mesh_obj(name, bm, m_)
    try: o.data.shade_smooth()
    except Exception: pass
    return o, pts
def bake_rot(o, fn):
    vals = [fn(t) for t in TS]
    for ax in range(3): bake(o, "rotation_euler", ax, [v[ax] for v in vals])
def winding_mat(name, rgb, scale, emit_rgb):
    m, nt, b = new_mat(name); N, L = nt.nodes, nt.links
    tc = N.new("ShaderNodeTexCoord"); wv = N.new("ShaderNodeTexWave"); wv.wave_type = "RINGS" if False else "BANDS"
    wv.bands_direction = "X"; wv.inputs["Scale"].default_value = scale; L.new(tc.outputs["Object"], wv.inputs["Vector"])
    mr = N.new("ShaderNodeMapRange"); mr.inputs[3].default_value = 0.55; mr.inputs[4].default_value = 1.0
    L.new(wv.outputs["Fac"], mr.inputs[0])
    mx = mix_rgb(nt, mr.outputs[0], tuple(c * 0.45 for c in rgb), rgb); L.new(mx, b.inputs["Base Color"])
    b.inputs["Metallic"].default_value = 1.0; b.inputs["Roughness"].default_value = 0.3
    b.inputs["Emission Color"].default_value = (*emit_rgb, 1); b.inputs["Emission Strength"].default_value = 0.0
    return m, b










# ================= this episode =================
GOLD = (0.98, 0.74, 0.27)
CYAN = (0.30, 0.92, 1.0)
RED = (1.0, 0.30, 0.24)
GREEN = (0.35, 1.0, 0.45)
ORANGE = (1.0, 0.45, 0.12)
scene.gravity = (0.0, 0.0, -981.0)
M_SEC, B_SEC = mat("CutSteel", (0.95, 0.95, 0.97), rough=0.3, emit_rgb=(1.0, 1.0, 1.0)); B_SEC.inputs["Emission Strength"].default_value = 0.5
HALF = math.pi
def glowc(bsdf, keys):
    s_in, c_in = bsdf.inputs["Emission Strength"], bsdf.inputs["Emission Color"]
    for t, s, rgb in keys:
        s_in.default_value = s; s_in.keyframe_insert("default_value", frame=F(t))
        c_in.default_value = (*rgb, 1); c_in.keyframe_insert("default_value", frame=F(t))
# ---------- revolve (full = closed surface; half (y >= 0) adds the two section faces, material 1) ----------
def revolve(name, prof, m_, ang=2 * math.pi, seg=72, loc=(0, 0, 0), closed=True, sec_mat=None):
    full = abs(ang - 2 * math.pi) < 1e-6
    bm = bmesh.new(); n = len(prof); steps = seg if full else seg // 2
    rings = []
    for i in range(steps + (0 if full else 1)):
        a = ang * i / steps
        rings.append([bm.verts.new((r * math.cos(a), r * math.sin(a), z)) for r, z in prof])
    for i in range(len(rings) - (0 if full else 1)):
        A, B_ = rings[i], rings[(i + 1) % len(rings)]
        for k in range(n if closed else n - 1):
            k2 = (k + 1) % n
            try: bm.faces.new([A[k], A[k2], B_[k2], B_[k]])
            except ValueError: pass
    if not full and closed:
        for R_ in (rings[0], rings[-1]):
            try: bm.faces.new(R_).material_index = 1
            except ValueError: pass
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = mesh_obj(name, bm, [m_, sec_mat or M_SEC]); o.location = loc
    try: o.data.shade_smooth(); o.data.set_sharp_from_angle(angle=math.radians(50))
    except Exception: pass
    return o
HALF = math.pi

# ---------- materials ----------
# ---------- helpers ----------
def open_box(name, x0, x1, y0, y1, z0, z1, th, m_, open_=("front",)):
    bm = bmesh.new()
    if "front" not in open_: add_box(bm, x0, x1, y0, y0 + th, z0, z1)
    if "back" not in open_: add_box(bm, x0, x1, y1 - th, y1, z0, z1)
    if "left" not in open_: add_box(bm, x0, x0 + th, y0, y1, z0, z1)
    if "right" not in open_: add_box(bm, x1 - th, x1, y0, y1, z0, z1)
    if "bottom" not in open_: add_box(bm, x0, x1, y0, y1, z0, z0 + th)
    if "top" not in open_: add_box(bm, x0, x1, y0, y1, z1 - th, z1)
    return mesh_obj(name, bm, m_)
def prism(name, pts, y0, y1, m_):
    """Polygon in XZ extruded along Y."""
    bm = bmesh.new(); a = [bm.verts.new((x, y0, z)) for x, z in pts]; b = [bm.verts.new((x, y1, z)) for x, z in pts]
    bm.faces.new(a); bm.faces.new(list(reversed(b)))
    for i in range(len(pts)):
        j = (i + 1) % len(pts); bm.faces.new([a[i], a[j], b[j], b[i]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_obj(name, bm, m_)
def integ(vfn):
    out, s = [], 0.0
    for t in TS: out.append(s); s += vfn(t) / FPS
    return out
def beads2(name, pts, n, r, m_, wins, dist, smooth=True):
    path = Path(chaikin([Vector(p) for p in pts], 2) if smooth else pts)
    me = sphere_mesh(name, r); me.materials.append(m_); out = []
    gap = path.L / n
    for i in range(n):
        o = obj_from(f"{name}{i}", me)
        bake_loc(o, lambda t, i=i: tuple(path.at((i * gap + dist[min(FRAMES - 1, int(round(t * FPS)))]) % path.L)))
        windows(o, wins); out.append(o)
    return out
def area(name, loc, size, energy, rgb=(1, 1, 1), target=None):
    d_ = bpy.data.lights.new(name, "AREA"); d_.size = size; d_.energy = energy; d_.color = rgb
    o = bpy.data.objects.new(name, d_); scene.collection.objects.link(o); o.location = loc
    if target: aim(o, target)
    return o, d_
def point(name, loc, energy, rgb=(1, 1, 1), radius=2.0):
    d_ = bpy.data.lights.new(name, "POINT"); d_.energy = energy; d_.color = rgb; d_.shadow_soft_size = radius
    o = bpy.data.objects.new(name, d_); scene.collection.objects.link(o); o.location = loc; return o, d_
def aim(o, target):
    d = Vector(target) - o.location; o.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
def light_keys(d_, keys):
    for t, v in keys: d_.energy = v; d_.keyframe_insert("energy", frame=F(t))
def studio(name, x, ztab=0.0, w=260):
    box(name + "Top", x - w / 2, x + w / 2, -w / 2, w / 2, ztab - 3, ztab, M_TABLE)
    box(name + "Back", x - 200, x + 200, 140, 144, ztab - 3, ztab + 400, M_BACK)
def emitter_off(*objs):
    for o in objs:
        o.show_instancer_for_render = False; o.show_instancer_for_viewport = False
def particle_mat(pm, m_, size, vel, life, grav):
    if not pm: return
    ps = pm.particle_system.settings; ps.particle_size = size; ps.normal_factor = vel; ps.lifetime = life; ps.effector_weights.gravity = grav
    ps.instance_object.data.materials[0] = m_

# ================= this episode =================
GOLD = (0.98, 0.74, 0.27)
CYAN = (0.30, 0.92, 1.0)
RED = (1.0, 0.30, 0.24)
GREEN = (0.35, 1.0, 0.45)
ORANGE = (1.0, 0.45, 0.12)
WHITE = (1.0, 1.0, 1.0)
M_SEC, B_SEC = mat("CutFace", (0.95, 0.95, 0.97), rough=0.3, emit_rgb=(1.0, 1.0, 1.0)); B_SEC.inputs["Emission Strength"].default_value = 0.35
def glowc(bsdf, keys):
    s_in, c_in = bsdf.inputs["Emission Strength"], bsdf.inputs["Emission Color"]
    for t, s, rgb in keys:
        s_in.default_value = s; s_in.keyframe_insert("default_value", frame=F(t))
        c_in.default_value = (*rgb, 1); c_in.keyframe_insert("default_value", frame=F(t))
def ghost_mat(name, rgb, alpha=0.12):
    m, nt, b = new_mat(name); N, L = nt.nodes, nt.links
    out = next(n for n in N if n.type == "OUTPUT_MATERIAL")
    em = N.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (*rgb, 1); em.inputs["Strength"].default_value = 1.0
    tr = N.new("ShaderNodeBsdfTransparent")
    mx = N.new("ShaderNodeMixShader"); mx.inputs[0].default_value = alpha
    L.new(tr.outputs[0], mx.inputs[1]); L.new(em.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], out.inputs["Surface"])
    try: m.blend_method = "BLEND"
    except Exception: pass
    return m, em, mx
def ghost_keys(em, mx, keys):
    """keys (t, alpha, rgb)"""
    for t, a, rgb in keys:
        mx.inputs[0].default_value = a; mx.inputs[0].keyframe_insert("default_value", frame=F(t))
        em.inputs["Color"].default_value = (*rgb, 1); em.inputs["Color"].keyframe_insert("default_value", frame=F(t))
def step_keys(intervals, on, off, t_end):
    """emission keys that switch on inside intervals (hard switch, 2 frames)."""
    k = [(0, off)]
    for t0, t1 in intervals:
        k += [(max(0, t0 - 0.04), off), (t0 + 0.03, on), (max(t0 + 0.05, t1 - 0.04), on), (t1 + 0.03, off)]
    return k

# ================= materials (this episode) =================
ORANGE = (1.0, 0.45, 0.12)
def brick_mat(name, rgb1, rgb2, emit_rgb=GOLD):
    m, nt, b = new_mat(name); N, L = nt.nodes, nt.links
    tc = N.new("ShaderNodeTexCoord"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], sep.inputs[0])
    cmb = N.new("ShaderNodeCombineXYZ"); L.new(sep.outputs["X"], cmb.inputs[0]); L.new(sep.outputs["Z"], cmb.inputs[1])
    br = N.new("ShaderNodeTexBrick"); L.new(cmb.outputs[0], br.inputs["Vector"])
    br.inputs["Scale"].default_value = 0.025; br.inputs["Mortar Size"].default_value = 0.025; br.inputs["Brick Width"].default_value = 0.5
    br.inputs["Row Height"].default_value = 0.17; br.offset = 0.5
    br.inputs["Color1"].default_value = (*rgb1, 1); br.inputs["Color2"].default_value = (*rgb2, 1); br.inputs["Mortar"].default_value = (0.42, 0.40, 0.37, 1)
    L.new(br.outputs["Color"], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.8
    b.inputs["Emission Color"].default_value = (*emit_rgb, 1); b.inputs["Emission Strength"].default_value = 0.0
    return m, b
M_BRICK, B_BRICK = brick_mat("Brick", (0.40, 0.13, 0.08), (0.30, 0.10, 0.06), RED)
M_BRICK2, B_BRICK2 = brick_mat("BrickShell", (0.42, 0.14, 0.09), (0.32, 0.11, 0.07))
M_FIREBRICK, _ = brick_mat("FireBrick", (0.55, 0.42, 0.30), (0.48, 0.36, 0.25))
M_LINER, B_LINER = mat("ClayLiner", (0.62, 0.34, 0.20), rough=0.6, noise=6, emit_rgb=CYAN)
M_CROWN, B_CROWN = mat("CrownConcrete", (0.50, 0.50, 0.49), rough=0.85, noise=5, emit_rgb=CYAN)
M_CAPM, B_CAPM = mat("CapSteel", (0.30, 0.31, 0.33), rough=0.4, metallic=1.0, emit_rgb=CYAN)
M_MESH, B_MESH = mat("CapMesh", (0.35, 0.36, 0.38), rough=0.35, metallic=1.0, emit_rgb=CYAN)
M_CREO, B_CREO = mat("Creosote", (0.018, 0.013, 0.008), rough=0.22, emit_rgb=ORANGE)
M_DAMP, B_DAMP = mat("DamperPlate", (0.10, 0.10, 0.11), rough=0.45, metallic=0.8, emit_rgb=GOLD)
M_SHELF, B_SHELF = mat("SmokeShelfTop", (0.30, 0.10, 0.06), rough=0.8, emit_rgb=GOLD)
M_STUD, _ = mat("Stud", (0.78, 0.62, 0.40), rough=0.7, noise=10)
M_STUDN, B_STUDN = mat("StudNear", (0.78, 0.62, 0.40), rough=0.7, noise=10, emit_rgb=RED)
M_DRYW, _ = mat("Drywall", (0.80, 0.78, 0.74), rough=0.8)
M_PAINT, _ = mat("RoomPaint", (0.55, 0.50, 0.44), rough=0.75, noise=3)
M_FLOOR = tiles("WoodFloor", (0.42, 0.27, 0.15), (0.36, 0.22, 0.12), 0.06, plane="XY")
M_HEARTH, _ = mat("HearthStone", (0.30, 0.30, 0.31), rough=0.6, noise=4)
M_ROOF, _ = mat("Shingles", (0.12, 0.12, 0.13), rough=0.85, noise=12)
M_SNOW, _ = mat("Snow", (0.88, 0.92, 0.98), rough=0.6, noise=3)
M_LOG, _ = mat("Log", (0.25, 0.15, 0.08), rough=0.85, noise=9)
M_EMBER, B_EMBER = mat("Ember", (0.05, 0.03, 0.02), rough=0.6, emit_rgb=ORANGE)
M_FLAME, B_FLAME = emit_mat("Flame", (1.0, 0.48, 0.12), 0.0)
M_FLUEFIRE, B_FLUEFIRE = emit_mat("FlueFire", (1.0, 0.42, 0.10), 0.0)
M_HOT, _ = emit_mat("HotSmoke", (1.0, 0.45, 0.12), 2.5)
M_SMOKE, _ = emit_mat("CoolSmoke", (0.45, 0.45, 0.47), 0.6)
M_WATERB, _ = emit_mat("WaterBead", (0.35, 0.80, 1.0), 2.5)
M_WARMB, _ = emit_mat("WarmAir", GOLD, 3.0)
M_HEATB, _ = emit_mat("HeatRed", RED, 5.0)
M_CRACK, B_CRACK = emit_mat("CrackGlow", RED, 0.0)
M_SCAN, B_SCAN = emit_mat("ScanRing", CYAN, 0.0)
M_SPARKB, _ = emit_mat("SparkBead", (1.0, 0.62, 0.2), 8.0)
M_DEBRIS, _ = mat("Debris", (0.28, 0.20, 0.10), rough=0.9, noise=8)
M_BACK, _ = emit_mat("NightSky", (0.012, 0.02, 0.045), 1.0)
M_GROUND, _ = mat("Ground", (0.80, 0.84, 0.90), rough=0.7, noise=2)
M_WATER, _ = mat("CrownWater", (0.75, 0.9, 1.0), rough=0.05)
EMITTERS = []

# ================= the chimney (side section, y >= 0 kept; y < 0 = the front shell seen in the hook) =================
ZTOP = 830.0                     # top of the masonry
YD = 40.0                        # half depth of the chimney (y 0..40)
# front wall (room side, x 0..22 above the lintel) and back wall (x 44..65) as XZ polygons extruded y 0..YD
FRONT = prism("FrontWall", [(0, 95), (15, 95), (15, 105), (22, 165), (22, ZTOP), (0, ZTOP)], 0, YD, M_BRICK)
BACKW = prism("BackWall", [(45, 0), (65, 0), (65, ZTOP), (44, ZTOP), (44, 165), (50, 106), (30, 106), (30, 96), (45, 45)], 0, YD, M_BRICK)
box("Lintel", 0, 15, 0, YD, 75, 95, M_FIREBRICK)
box("FireboxFloor", 0, 45, 0, YD, -2, 0, M_FIREBRICK)
box("FireboxFar", 0, 45, 30, YD, 0, 96, M_FIREBRICK)             # far side wall of the firebox
box("ChamberFar", 15, 50, 28, YD, 95, 166, M_BRICK)              # far wall of the smoke chamber
box("FlueFill", 22, 44, 13, YD, 165, ZTOP, M_BRICK)              # brick behind the liner
SHELFTOP = box("ShelfTop", 30, 50, 0, 28, 106, 107.2, M_SHELF)    # the smoke shelf ledge (highlight + rigid-body floor)
# clay flue liner: 2 cm tiles, 60 cm sections with mortar joints, from the smoke chamber to 8 cm above the crown
LZ0, LZ1 = 165.0, 853.0
bm = bmesh.new(); z = LZ0
while z < LZ1 - 1:
    z1 = min(LZ1, z + 60.0)
    add_box(bm, 22, 24, 0, 13, z, z1 - 0.8); add_box(bm, 42, 44, 0, 13, z, z1 - 0.8); add_box(bm, 22, 44, 11, 13, z, z1 - 0.8)
    z = z1
LINER = mesh_obj("FlueLiner", bm, M_LINER)
# creosote: thin black layers on the inside of the liner, one piece per liner section so the inspection can clear it top-down
def creo_th(t):
    th = 0.0
    th += 1.0 * ease((t - C["sticks"]) / 1.8)
    th += 0.8 * ease((t - C["builds"]) / 0.7)
    return th
CREO = []
z = LZ0
while z < LZ1 - 9:
    z1 = min(LZ1 - 8, z + 60.0); zc = (z + z1) / 2
    for side, (lx, sx) in enumerate(((24.0, 1), (42.0, -1))):
        bm = bmesh.new(); add_box(bm, 0, sx, 0, 11, z - zc + 0.5, z1 - zc - 0.5); o = mesh_obj(f"CreoSide{side}_{int(z)}", bm, M_CREO); o.location = (lx, 0, zc)
        CREO.append((o, "x", zc))
    bm = bmesh.new(); add_box(bm, 24, 42, -1, 0, z - zc + 0.5, z1 - zc - 0.5); o = mesh_obj(f"CreoBack_{int(z)}", bm, M_CREO); o.location = (0, 11, zc)
    CREO.append((o, "y", zc))
    z = z1
T_SCAN0, T_SCAN1 = C["inspect"], C["when2"] - 0.1
def scan_z(t): return LZ1 + 5 - (LZ1 - LZ0 + 10) * ease((t - T_SCAN0) / (T_SCAN1 - T_SCAN0))
for o, ax, zc in CREO:
    def sc(t, zc=zc, ax=ax):
        th = creo_th(t) * (0.0 if (t > T_SCAN0 and scan_z(t) < zc) else 1.0)
        th = max(0.001, th * 1.6)
        return (th, 1, 1) if ax == "x" else (1, th, 1)
    bake_scale(o, sc); windows(o, [(C["sticks"] - 0.05, DUR)])
glowc(B_CREO, [(0, 0.0, ORANGE), (C["creosote2"], 0.0, ORANGE), (C["burns"] - 0.1, 6.0, ORANGE), (C["burns"] + 0.6, 1.0, ORANGE), (C["enough"], 0.0, ORANGE),
    (C["catch"] - 0.2, 0.0, ORANGE), (C["catch"] + 0.3, 14.0, ORANGE), (C["train"] + 0.4, 14.0, ORANGE), (C["crack"] + 0.4, 2.0, RED), (C["lower"], 0.0, RED),
    (C["failure"], 0.0, RED), (C["clean"], 5.0, RED), (C["fires"], 5.0, RED), (C["so"] + 0.3, 0.0, RED)])
glowc(B_LINER, [(0, 0.0, CYAN), (C["hidden"] + 0.3, 0.0, CYAN), (C["hidden"] + 0.5, 0.12, CYAN), (C["hidden"] + 1.0, 0.0, CYAN),
    (C["clay"] - 0.1, 0.0, CYAN), (C["liner"], 0.022, CYAN), (C["down"] + 0.4, 0.022, CYAN), (C["away"], 0.015, CYAN), (C["heres"], 0.0, CYAN)])
# crack in the liner (back face, near the front corner) at z ~ 420
bm = bmesh.new(); pts = [(24.5, 396), (27, 410), (25.5, 424), (28.5, 438), (26, 452), (29, 466)]
for a, b_ in zip(pts, pts[1:]): add_seg(bm, (a[0], 10.85, a[1]), (b_[0], 10.85, b_[1]), 0.45, seg=6)
CRACK = mesh_obj("LinerCrack", bm, M_CRACK); windows(CRACK, [(C["crack"], DUR)])
glowc(B_CRACK, [(0, 0.0, RED), (C["crack"], 0.0, RED), (C["crack"] + 0.3, 12.0, RED), (C["lower"], 6.0, RED), (DUR, 6.0, RED)])

# ---------- the cap (hood + mesh screen on 4 legs) and the crown ----------
CROWN = prism("Crown", [(-7, ZTOP), (72, ZTOP), (72, 837), (44, 845), (22, 845), (-7, 837)], -47, 47, M_CROWN)
glowc(B_CROWN, [(0, 0.0, CYAN), (C["hidden"] + 0.15, 0.0, CYAN), (C["hidden"] + 0.35, 0.288, CYAN), (C["hidden"] + 0.8, 0.0, CYAN),
    (C["crown"] - 0.1, 0.0, CYAN), (C["crown"] + 0.2, 0.162, CYAN), (C["when"], 0.054, CYAN), (C["cracks"], 0.0, CYAN)])
LINERTOP = prism("LinerTopFull", [(22, 845), (44, 845), (44, LZ1), (42, LZ1), (42, 846), (24, 846), (24, LZ1), (22, LZ1)], -13, 13, M_LINER)
CAP = empty("Cap", (0, 0, 0))
bm = bmesh.new()
for x in (13, 53):
    for y in (-20, 20): add_box(bm, x - 0.6, x + 0.6, y - 0.6, y + 0.6, 845, 875)
CAPLEGS = mesh_obj("CapLegs", bm, M_CAPM, parent=CAP)
bm = bmesh.new()
n = 0
for k in range(17):  # bars along x (front + back rows)
    x = 13 + 40 * k / 16
    for y in (-20, 20): add_box(bm, x - 0.18, x + 0.18, y - 0.18, y + 0.18, 846, 874)
for k in range(17):
    y = -20 + 40 * k / 16
    for x in (13, 53): add_box(bm, x - 0.18, x + 0.18, y - 0.18, y + 0.18, 846, 874)
for zz in (853, 860, 867):
    add_box(bm, 13, 53, -20.2, -19.8, zz - 0.18, zz + 0.18); add_box(bm, 13, 53, 19.8, 20.2, zz - 0.18, zz + 0.18)
    add_box(bm, 12.8, 13.2, -20, 20, zz - 0.18, zz + 0.18); add_box(bm, 52.8, 53.2, -20, 20, zz - 0.18, zz + 0.18)
CAPMESH = mesh_obj("CapMesh", bm, M_MESH, parent=CAP)
HOOD = prism("CapHood", [(9, 874), (57, 874), (57, 877), (33, 888), (9, 877)], -24, 24, M_CAPM); par(HOOD, CAP)
bake_loc(CAP, lambda t: (0, 0, drop(t, C["cap"] - 0.35, h=60.0, d=0.45) if C["up"] < t < C["cap"] + 1.0 else 0.0))
glowc(B_CAPM, [(0, 0.0, CYAN), (C["hidden"], 0.0, CYAN), (C["hidden"] + 0.2, 0.12, CYAN), (C["hidden"] + 0.6, 0.0, CYAN),
    (C["cap"], 0.0, CYAN), (C["cap"] + 0.2, 0.05, CYAN), (C["under"], 0.0, CYAN)])
glowc(B_MESH, [(0, 0.0, CYAN), (C["mesh"] - 0.1, 0.0, CYAN), (C["mesh"] + 0.2, 0.125, CYAN), (C["keeps"] + 0.3, 0.03, CYAN), (C["sparks"] + 0.3, 0.15, CYAN), (C["under"], 0.0, CYAN)])
# rain deflected by the hood (beads) + sparks stopped by the mesh
RAIN_PATHS = [Path([(8 + dx, -6 + dy, 960), (8 + dx, -6 + dy, 892), (4 + dx * 0.3, -6 + dy, 878), (-4, -6 + dy, 850), (-10, -6 + dy, 780)]) for dx, dy in ((0, 0), (10, 8), (20, -10))] + \
             [Path([(58 - dx, -6 + dy, 960), (58 - dx, -6 + dy, 890), (62, -6 + dy, 878), (70, -6 + dy, 850), (76, -6 + dy, 780)]) for dx, dy in ((0, 4), (10, -8))]
RAINB = []
for k, rp in enumerate(RAIN_PATHS): RAINB += beads(f"RainBead{k}", rp, 8, 0.7, M_WATERB, [(C["keeps"] - 0.2, C["stops"])], speed=260.0)
SPARK_PATHS = [Path([(33 + dx, -3, 835), (33 + dx * 1.6, -3, 852), (33 + dx * 2.2, -3, 865), (33 + dx * 2.4, -3, 869)]) for dx in (-8, -3, 3, 8)]
SPARKB = []
for k, sp in enumerate(SPARK_PATHS): SPARKB += beads(f"SparkBead{k}", sp, 4, 0.6, M_SPARKB, [(C["stops"] - 0.1, C["under"])], speed=55.0)

# crown crack + water soaking in + bricks breaking off (rigid body) + Mantaflow trickle
bm = bmesh.new(); pts = [(2, 845.2), (6, 841), (4, 837), (8, 833), (5, 829), (9, 822)]
for a, b_ in zip(pts, pts[1:]): add_seg(bm, (a[0], -47.3, a[1]), (b_[0], -47.3, b_[1]), 0.35, seg=6)
for a, b_ in zip([(2, 845), (10, 843), (18, 846)], [(10, 843), (18, 846), (26, 845)]): add_seg(bm, (a[0], -30 + a[0], a[1] + 0.3), (b_[0], -30 + b_[0], b_[1] + 0.3), 0.3, seg=6)
CCRACK = mesh_obj("CrownCrack", bm, M_CRACK); windows(CCRACK, [(C["cracks"], C["smoke"])])
SHED = [Path([(30 + dx, -30 + dy, 847.5), (5, -30 + dy, 838.5), (-8, -30 + dy, 836), (-9, -30 + dy, 800)]) for dx, dy in ((0, 0), (6, 14), (-4, 28))]
SHEDB = []
for k, sp in enumerate(SHED): SHEDB += beads(f"ShedBead{k}", sp, 5, 0.7, M_WATERB, [(C["sheds"] - 0.1, C["when"])], speed=60.0)
SOAK = [Path([(14 + dx, -40, 847), (6, -45, 841), (5, -47.5, 836), (7, -47.5, 829), (8, -47.5, 815)]) for dx in (0, 5, 10)]
SOAKB = []
for k, sp in enumerate(SOAK): SOAKB += beads(f"SoakBead{k}", sp, 5, 0.6, M_WATERB, [(C["water2"] - 0.1, C["smoke"])], speed=22.0)
FL_DOM = box("CrownWaterDomain", -8, 24, -48, -28, 836, 856, None)
FL_IN = obj_from("CrownWaterInflow", sphere_mesh("CrownWaterInMe", 1.5, 2), None, (14, -38, 851)); FL_IN.display_type = "WIRE"; FL_IN.hide_render = True
fx.fluid_domain(FL_DOM, FL_IN, eff=[CROWN], res=48, start=F(C["water2"] - 0.3), end=F(C["smoke"]), cache_dir=os.path.join(HERE, "cache_fluid"))
FL_DOM.data.materials.append(M_WATER)
if FLUID_BAKE: windows(FL_DOM, [(C["water2"] - 0.3, C["smoke"])])
else: FL_DOM.hide_render = True
# the y < 0 half (front shell): full chimney in the hook, slides away on "stack"
SHELL = box("FrontShell", 0, 65, -YD, 0, 0, ZTOP, M_BRICK2)
bake_loc(SHELL, lambda t: (420 * ease((t - C["stack"]) / 0.8), 0, 0))
windows(SHELL, [(0, C["stack"] + 0.85), (C["when2"] - 0.1, DUR)])
bake_loc(SHELL, lambda t: (420 * ease((t - C["stack"]) / 0.8) * (1 - ease((t - C["when2"] + 0.1) / 0.9)), 0, 0))
# chunks of the top course break off at "break apart"
CHUNKS = []
random.seed(5)
for k in range(6):
    cw = random.uniform(4, 7)
    bm = rbox_bm(0, cw, 0, random.uniform(4, 5.5), 0, random.uniform(3, 5), 0.4, 2)
    o = mesh_obj(f"BrickChunk{k}", bm, M_BRICK2); o.location = (-1.2 - cw, 3 + k * 6, 812 + random.uniform(0, 12))
    o.rotation_euler = (random.uniform(-0.2, 0.2), random.uniform(-0.2, 0.2), 0)
    windows_r(o, [(C["break"] - 0.3, C["smoke"])]); CHUNKS.append(o)
T_CHUNK = C["break"]

# ---------- firebox: logs, flames, embers ----------
bm = bmesh.new()
add_cyl(bm, 4.5, 34, "Y", (16, 14, 5)); add_cyl(bm, 4.5, 34, "Y", (28, 14, 5)); add_cyl(bm, 4.0, 34, "Y", (22, 14, 12))
LOGS = mesh_obj("Logs", bm, M_LOG)
EMB = box("EmberBed", 8, 38, 2, 28, 0, 1.5, M_EMBER)
def FIRE(t):
    a = 1.0 - ease((t - C["lower"] + 0.3) / 0.4)
    b_ = ease((t - C["fire3"] + 0.3) / 0.3) * (1.0 - ease((t - C["none"]) / 0.3))
    return max(a, b_)
FLAMES = []
random.seed(11)
for k in range(9):
    bm = bmesh.new(); add_cyl(bm, random.uniform(2.5, 4.0), random.uniform(16, 28), "Z", (0, 0, 0), seg=12, r2=0.2)
    o = mesh_obj(f"Flame{k}", bm, M_FLAME); bx, by = 12 + 22 * random.random(), 4 + 22 * random.random(); o.location = (bx, by, 18)
    s0 = random.random() * 6
    bake_scale(o, lambda t, s0=s0: ((max(0.001, FIRE(t)),) * 2 + (max(0.001, FIRE(t) * (0.8 + 0.25 * math.sin(2 * math.pi * 2.7 * t + s0))),)))
    FLAMES.append(o)
glowc(B_FLAME, [(0, 9.0, (1.0, 0.48, 0.12))])
glowc(B_EMBER, [(0, 3.0, ORANGE), (C["lower"] - 0.3, 3.0, ORANGE), (C["lower"] + 0.2, 0.3, ORANGE), (C["fire3"] - 0.3, 0.3, ORANGE), (C["fire3"], 3.0, ORANGE),
    (C["none"], 3.0, ORANGE), (C["none"] + 0.4, 0.2, ORANGE)])
# damper: plate hinged at the back of the throat (x 30, z 100); closed = flat, open = ~80 deg up
DPIV = empty("DamperPivot", (30, 0, 100))
bm = bmesh.new(); add_box(bm, -15.5, 0, 0.5, 27, -0.5, 0.5); add_box(bm, -15.5, -14.5, 0.5, 27, -0.5, 2.5)
DAMPER = mesh_obj("Damper", bm, M_DAMP, parent=DPIV)
def damper_open(t):
    o = 1.0
    o = o * (1 - ease((t - C["lower"] + 0.2) / 0.5))                    # closes when the fire is out (shot of the damper)
    o = max(o, ease((t - C["open"]) / 0.5) * (1 - ease((t - C["close"]) / 0.45)))
    o = max(o, ease((t - C["or"]) / 0.35) * (1 - ease((t - C["behind"] - 0.1) / 0.45)))
    return o
bake_rot(DPIV, lambda t: (0, math.radians(80) * damper_open(t), 0))
glowc(B_DAMP, [(0, 0.0, GOLD), (C["hidden"] + 0.5, 0.0, GOLD), (C["hidden"] + 0.7, 0.175, GOLD), (C["hidden"] + 1.1, 0.0, GOLD), (C["damper"] - 0.1, 0.0, GOLD),
    (C["damper"] + 0.2, 0.125, GOLD), (C["behind"], 0.05, GOLD), (C["smoke3"], 0.0, GOLD)])
glowc(B_SHELF, [(0, 0.0, GOLD), (C["hidden"] + 0.7, 0.0, GOLD), (C["hidden"] + 0.9, 0.225, GOLD), (C["hidden"] + 1.3, 0.0, GOLD), (C["smoke3"] - 0.1, 0.0, GOLD),
    (C["shelf"], 0.225, GOLD), (C["failure"], 0.05, GOLD), (C["failure"] + 0.4, 0.0, GOLD)])
# smoke path: firebox -> throat -> smoke chamber -> flue -> out under the hood
SMOKE_HOT = Path(chaikin([Vector(p) for p in [(24, 6, 25), (26, 6, 70), (22, 6, 100), (26, 6, 130), (33, 6, 175), (33, 6, 330)]], 2))
SMOKE_COOL = Path(chaikin([Vector(p) for p in [(33, 6, 330), (33, 6, 600), (33, 6, 850), (33, 6, 872), (20, 6, 872), (0, 6, 878)]], 2))
HOTB = beads("HotSmoke", SMOKE_HOT, 14, 1.3, M_HOT, [(0, C["lower"] - 0.2), (C["fire3"], C["none"])], speed=80.0)
COOLB = beads("CoolSmoke", SMOKE_COOL, 26, 1.6, M_SMOKE, [(0, C["lower"] - 0.2)], speed=80.0)
# room air escaping through the open damper (no fire)
WARM_PATH = Path(chaikin([Vector(p) for p in [(-60, 5, 60), (-10, 5, 55), (20, 5, 60), (24, 5, 100), (30, 5, 140), (33, 5, 260), (33, 5, 420)]], 2))
WARMB = beads("WarmEscape", WARM_PATH, 18, 1.4, M_WARMB, [(C["or"] + 0.1, C["behind"] + 0.1)], speed=130.0)
# chimney fire: flames racing up the flue
FFLAMES = []
random.seed(21)
for k in range(26):
    z0 = LZ0 + 20 + k * 25.5
    bm = bmesh.new(); add_cyl(bm, random.uniform(4.5, 7.0), random.uniform(30, 46), "Z", (0, 0, 0), seg=12, r2=0.5)
    o = mesh_obj(f"FlueFlame{k}", bm, M_FLUEFIRE); o.location = (33 + random.uniform(-3, 3), 5.5, z0)
    s0 = random.random() * 6; tk = C["catch"] - 0.2 + 0.03 * k
    bake_scale(o, lambda t, s0=s0, tk=tk: ((max(0.001, ease((t - tk) / 0.3) * (1 - ease((t - C["crack"] - 0.2) / 0.8))),) * 2 +
        (max(0.001, ease((t - tk) / 0.3) * (1 - ease((t - C["crack"] - 0.2) / 0.8)) * (0.75 + 0.35 * math.sin(2 * math.pi * 3.3 * t + s0))),)))
    windows(o, [(tk, C["lower"])]); FFLAMES.append(o)
glowc(B_FLUEFIRE, [(0, 12.0, (1.0, 0.42, 0.10))])
# heat through the cracked liner into the framing
HEAT_PATHS = [Path([(26, -0.8, 410 + dz), (12, -0.8, 412 + dz), (0, -0.8, 414 + dz), (-6, -0.8, 415 + dz)]) for dz in (-12, 0, 14, 28)]
HEATB = []
for k, hp in enumerate(HEAT_PATHS): HEATB += beads(f"HeatBead{k}", hp, 6, 1.0, M_HEATB, [(C["heat2"] - 0.1, C["lower"])], speed=40.0)
# inspection scan ring sweeping down the flue
bm = bmesh.new()
add_box(bm, 23, 43, -0.5, 0.5, -0.6, 0.6); add_box(bm, 23, 43, 10.5, 11.5, -0.6, 0.6); add_box(bm, 23.5, 24.5, -0.5, 11.5, -0.6, 0.6); add_box(bm, 41.5, 42.5, -0.5, 11.5, -0.6, 0.6)
SCAN = mesh_obj("ScanRing", bm, M_SCAN)
bake_loc(SCAN, lambda t: (0, 0, scan_z(t))); windows(SCAN, [(T_SCAN0 - 0.05, T_SCAN1 + 0.1)])
glowc(B_SCAN, [(0, 12.0, CYAN)])
# debris and rain falling onto the smoke shelf (rigid body)
DEBRIS = []
random.seed(13)
for k in range(8):
    if k % 2: bm = rbox_bm(0, random.uniform(2, 3.5), 0, random.uniform(2, 3.5), 0, random.uniform(0.4, 0.8), 0.15, 1)
    else:
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=random.uniform(0.9, 1.6))
    o = mesh_obj(f"Debris{k}", bm, M_DEBRIS); o.location = (33 + random.uniform(0, 8), random.uniform(1, 9), 240 + k * 22)
    o.rotation_euler = (random.uniform(0, 3), random.uniform(0, 3), random.uniform(0, 3))
    windows_r(o, [(C["catches"] - 0.2, C["inspect"])]); DEBRIS.append(o)
T_DEB = C["catches"] - 0.1
RAIN2 = [Path([(36 + dx, 5, 420), (36 + dx, 5, 112), (36 + dx + 2, 5, 108)]) for dx in (-2, 3, 8)]
RAIN2B = []
for k, rp in enumerate(RAIN2): RAIN2B += beads(f"FlueRain{k}", rp, 6, 0.7, M_WATERB, [(C["rain2"] - 0.2, C["failure"])], speed=260.0)
fx.rigid(CHUNKS + DEBRIS, passive=[SHELFTOP, BACKW, FRONT, DAMPER], mass=0.05, friction=0.8, bounce=0.1)

# ================= the house: stud wall next to the chimney, floors, roof, room =================
XW0, XW1 = -14.0, -5.0                # stud wall (5 cm = 2 in clearance to the chimney at x 0)
YB = 260.0                           # back wall of the house section
ROOFZ = lambda x: 640 + (-2 - x) * (190 / 398)
box("HouseFloor", -440, 0, 0, YB, -3, 0, M_FLOOR)
box("Hearth", -60, 0, 0, YB * 0.0 + 40, 0, 2.5, M_HEARTH)
box("Ground", -900, 900, -300, 2000, -40, -3, M_GROUND)
STUDS = []
bm = bmesh.new()
add_box(bm, XW0, XW1, 0, YB, 95, 110)                              # header over the fireplace opening
add_box(bm, XW0, XW1, 0, YB, 270, 295)                             # rim at the 2nd floor
for zz in (110, 295):
    top = 270 if zz == 110 else 560
    for yy in (2, 42, 82, 122, 162, 202, 242): add_box(bm, XW0, XW1, yy, yy + 3.8, zz, top)
add_box(bm, XW0, XW1, 0, YB, 560, 575)
STUDN = mesh_obj("StudWall", bm, M_STUDN)
glowc(B_STUDN, [(0, 0.0, RED), (C["fails"] - 0.1, 0.0, RED), (C["fire"], 0.56, RED), (C["walls"] + 0.5, 0.56, RED), (C["up"], 0.0, RED),
    (C["wood"] - 0.1, 0.0, GOLD), (C["wood"] + 0.2, 0.28, GOLD), (C["heres"], 0.0, GOLD), (C["reach"] - 0.2, 0.0, RED), (C["wood2"], 0.77, RED), (C["lower"], 0.0, RED)])
box("Drywall", XW0 - 1.5, XW0, 0, YB, 110, 560, M_DRYW)
box("Joists2F", -440, XW1, 0, YB, 272, 293, M_STUD)
box("Floor2F", -440, XW0, 0, YB, 293, 296, M_FLOOR)
box("CeilJoists", -440, XW1, 0, YB, 560, 575, M_STUD)
box("BackWallRoom", -440, XW0, YB, YB + 4, 0, 560, M_PAINT)
ROOF = prism("Roof", [(-440, ROOFZ(-440)), (-2, ROOFZ(-2)), (-2, ROOFZ(-2) + 22), (-440, ROOFZ(-440) + 22)], 0, YB + 40, M_ROOF)
ROOFSNOW = prism("RoofSnow", [(-440, ROOFZ(-440) + 22), (-2, ROOFZ(-2) + 22), (-2, ROOFZ(-2) + 25), (-440, ROOFZ(-440) + 25)], 0, YB + 40, M_SNOW)
SNOWLUMP = obj_from("SnowLump", sphere_mesh("SnowLumpMe", 2.0, 1), M_SNOW); SNOWLUMP.location = (0, 0, -3000)
fx.scatter(ROOFSNOW, SNOWLUMP, density=0.004, scale_min=0.5, scale_max=1.6, seed=3)
GSNOW = box("GroundSnowBand", 65, 900, -300, 400, -3, -1, M_SNOW)
SNOWLUMP2 = obj_from("SnowLump2", sphere_mesh("SnowLump2Me", 4.0, 1), M_SNOW); SNOWLUMP2.location = (0, 0, -3000)
fx.scatter(GSNOW, SNOWLUMP2, density=0.0006, scale_min=0.4, scale_max=1.5, seed=8)
fx.rigid([], passive=[ROOF])
box("NightBack", -2000, 2000, 2500, 2510, -500, 3000, M_BACK)
box("Mantel", -14, -2, 0, 40, 110, 116, M_STUD)

# ---------- particles: smoke wisps over the cap, rain on the cap, sparks during the chimney fire ----------
WISP = obj_from("WispEmit", sphere_mesh("WispMe", 6.0, 1), None, (33, 0, 880)); WISP.hide_render = False
pm = fx.particles(WISP, "dust", 1, F(C["smoke"]), count=300); particle_mat(pm, emit_mat("Wisp", (0.6, 0.6, 0.65), 0.25)[0], 0.9, 12.0, 70, -0.05) if pm else None; EMITTERS.append(WISP)
RAINE = box("RainEmit", -30, 100, -50, 50, 1000, 1001, None); RAINE.hide_render = False
pm = fx.particles(RAINE, "rain", F(C["keeps"] - 0.4), F(C["stops"]), count=1500); particle_mat(pm, emit_mat("RainDrop", (0.6, 0.8, 1.0), 1.5)[0], 0.35, -350.0, 30, 1.0) if pm else None; EMITTERS.append(RAINE)
SPKE = obj_from("SparkEmit", sphere_mesh("SparkMe", 8.0, 1), None, (33, 5, 840)); SPKE.hide_render = False
pm = fx.particles(SPKE, "sparks", F(C["catch"]), F(C["crack"]), count=500); particle_mat(pm, M_SPARKB, 0.6, 260.0, 30, 0.15) if pm else None; EMITTERS.append(SPKE)

# rigid bodies: kinematic until their release time
try:
    for grp, trel in ((CHUNKS, T_CHUNK), (DEBRIS, T_DEB)):
        for o in grp:
            o.rigid_body.kinematic = True; o.rigid_body.keyframe_insert("kinematic", frame=F(trel))
            o.rigid_body.kinematic = False; o.rigid_body.keyframe_insert("kinematic", frame=F(trel) + 1)
    DAMPER.rigid_body.kinematic = True
    scene.rigidbody_world.substeps_per_frame = 20
except Exception as e: print("kinematic keys skipped", e)

# ================= lights + world =================
fx.hdri("night", strength=0.4, rotation_deg=40.0, show_background=False)
fx.glare(threshold=1.0, strength=0.45, size=7)
LS = float(arg("--light", "1.0"))
area("Key", (-300, -700, 900), 400, 2.4e5 * LS, (0.85, 0.9, 1.0), (30, 20, 450))
area("Fill", (400, -500, 300), 300, 8e4 * LS, (0.8, 0.85, 1.0), (30, 20, 400))
area("Rim", (300, 500, 1000), 300, 6e4 * LS, (0.6, 0.75, 1.0), (30, 0, 600))
area("TopKey", (30, -200, 1050), 120, 5e3 * LS, (0.9, 0.93, 1.0), (33, 0, 860))
area("RoomFill", (-200, -150, 250), 200, 3e4 * LS, (1.0, 0.82, 0.6), (-100, 150, 150))
area("FlueFillLight", (33, -160, 470), 60, 6000 * LS, (1.0, 0.92, 0.82), (33, 8, 470))
area("FireboxFill", (-40, -120, 120), 80, 1.2e4 * LS, (1.0, 0.85, 0.7), (25, 15, 90))
_, FL = point("FireLight", (22, 10, 25), 6000 * LS, (1.0, 0.55, 0.2), radius=6)
light_keys(FL, [(0, 6000 * LS), (C["lower"] - 0.3, 6000 * LS), (C["lower"] + 0.2, 300 * LS), (C["fire3"] - 0.3, 300 * LS), (C["fire3"], 6000 * LS), (C["none"], 6000 * LS), (C["none"] + 0.4, 200 * LS)])
for k, zz in enumerate((250, 450, 650)):
    _, d_ = point(f"FlueFireLight{k}", (33, 5, zz), 0.0, (1.0, 0.45, 0.12), radius=8)
    light_keys(d_, [(0, 0.0), (C["catch"] - 0.2, 0.0), (C["catch"] + 0.4, 9000 * LS), (C["crack"] + 0.2, 9000 * LS), (C["lower"] - 0.2, 0.0)])

# ================= camera =================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
TGT = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(TGT)
tc = cam.constraints.new("TRACK_TO"); tc.target = TGT; tc.track_axis = "TRACK_NEGATIVE_Z"; tc.up_axis = "UP_Y"
cam_d.clip_start = 0.5; cam_d.clip_end = 9000
WIDE = ((-20, -1250, 470), (0, 0, 455), 30)
SHOTS = [  # (t, cam loc, target, lens[, "cut"])
    (0.0, (300, -600, 660), (30, 0, 540), 30),                                   # hook: 3/4 view of the whole brick chimney beside the house
    (C["stack"], (260, -720, 600), (25, 0, 500), 30),
    (C["fails"] + 0.3, (-30, -1180, 470), (0, 0, 455), 30),
    (C["up"], (70, -190, 905), (33, 0, 868), 34, "cut"),                         # the cap
    (C["mesh"], (55, -140, 880), (33, 0, 864), 40),
    (C["stops"], (48, -120, 875), (33, 0, 862), 44),
    (C["under"], (-60, -210, 880), (15, -10, 840), 36, "cut"),                   # the crown
    (C["when"], (-40, -170, 862), (8, -30, 836), 42),
    (C["break"], (-80, -230, 860), (0, -20, 820), 34),
    (C["smoke"], (55, -150, 140), (30, 10, 140), 30, "cut"),                     # the smoke never touches the bricks
    (C["clay"], (60, -330, 330), (33, 10, 330), 30),
    (C["down"], (40, -900, 470), (20, 0, 470), 30),
    (C["keeping"] + 0.3, (-15, -170, 430), (-2, 10, 430), 32, "cut"),            # gap between the chimney and the framing
    (C["heres"] - 0.05, (-25, -200, 440), (0, 10, 440), 30),
    (C["heres"], (35, -95, 470), (33, 8, 470), 34, "cut"),                       # inside the flue: creosote
    (C["sticks"], (32, -70, 460), (33, 9, 460), 40),
    (C["enough"], (36, -110, 480), (33, 8, 480), 32),
    (C["catch"], (260, -640, 560), (30, 5, 520), 30, "cut"),                     # chimney fire, whole flue (3/4)
    (C["roars"], (200, -560, 540), (30, 5, 500), 31),
    (C["crack"], (-5, -160, 425), (12, 6, 425), 34, "cut"),                      # cracked liner, heat into the wood
    (C["wood2"] + 0.2, (-10, -185, 425), (8, 6, 425), 32),
    (C["lower"], (-70, -220, 120), (25, 10, 105), 32, "cut"),                    # damper
    (C["damper"], (-30, -150, 110), (26, 10, 102), 38),
    (C["or"], (-60, -230, 160), (20, 10, 140), 30),
    (C["behind"], (60, -130, 125), (38, 12, 110), 36, "cut"),                    # smoke shelf
    (C["catches"], (62, -140, 140), (38, 12, 120), 34),
    (C["failure"], (300, -700, 600), (30, 5, 500), 30, "cut"),                   # leading cause of home heating fires (3/4)
    (C["inspect"] - 0.05, (240, -640, 560), (30, 5, 480), 30),
    (C["inspect"], lambda t: (48, -230, scan_z(t) + 30), lambda t: (33, 8, scan_z(t) - 10), 30, "cut"),   # inspect it every year: follow the scan
    (C["when2"] - 0.15, lambda t: (48, -230, scan_z(t) + 30), lambda t: (33, 8, scan_z(t) - 10), 30),
    (C["when2"], (380, -880, 680), (0, 0, 520), 30, "cut"),                      # CTA: pull back, house + chimney (3/4)
    (DUR, (440, -1050, 700), (-10, 0, 500), 30),
]
SHOTS.sort(key=lambda s: s[0])
def ev(p, t): return Vector(p(t)) if callable(p) else Vector(p)
cam_loc, cam_tgt, cam_lens = [], [], []
for t in TS:
    k = max(i for i, s in enumerate(SHOTS) if s[0] <= t + 1e-6)
    l0, g0, n0 = ev(SHOTS[k][1], t), ev(SHOTS[k][2], t), SHOTS[k][3]
    if k + 1 < len(SHOTS) and not (len(SHOTS[k + 1]) > 4 and SHOTS[k + 1][4] == "cut"):
        t0_, t1 = SHOTS[k][0], SHOTS[k + 1][0]
        u = ease((t - t0_) / (t1 - t0_)) if t1 > t0_ else 1.0
        l0, g0, n0 = l0.lerp(ev(SHOTS[k + 1][1], t), u), g0.lerp(ev(SHOTS[k + 1][2], t), u), n0 + (SHOTS[k + 1][3] - n0) * u
    if C["roars"] <= t <= C["train"] + 0.3:                                        # "roars like a freight train": small rumble
        a = 2.2 * math.sin(math.pi * (t - C["roars"]) / (C["train"] + 0.3 - C["roars"]))
        l0 = l0 + Vector((a * math.sin(t * 61.0), 0, a * math.sin(t * 47.0 + 1.3)))
    cam_loc.append(l0); cam_tgt.append(g0); cam_lens.append(n0)
for ax in range(3):
    bake(cam, "location", ax, [v[ax] for v in cam_loc]); bake(TGT, "location", ax, [v[ax] for v in cam_tgt])
bake_scalar(cam_d, "lens", cam_lens)
cam_d.dof.use_dof = True; cam_d.dof.focus_object = TGT
bake_scalar(cam_d, "dof.aperture_fstop", [max(8.0, min(22.0, 0.12 * (cl - ct).length)) for cl, ct in zip(cam_loc, cam_tgt)])
for o_ in scene.objects:
    if o_.type == "LIGHT":
        try: o_.visible_camera = False
        except Exception: pass
emitter_off(*EMITTERS)
for o_ in scene.objects:          # glowing beads cast no dark dots
    if o_.type == "MESH" and o_.data.materials and o_.data.materials[0] and o_.data.materials[0].name in ("HotSmoke", "CoolSmoke", "WaterBead", "WarmAir", "HeatRed", "SparkBead", "ScanRing", "Flame", "FlueFire", "CrackGlow"):
        try: o_.visible_shadow = False
        except Exception: pass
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
    try: r.compositor_device = "CPU"           # cloud CPU stills: the GPU compositor needs an EGL context
    except Exception: pass
print("Cycles device:", scene.cycles.device)
scene.cycles.samples = int(arg("--samples", "24")); scene.cycles.use_adaptive_sampling = True; scene.cycles.adaptive_threshold = 0.03
scene.cycles.use_denoising = True
try: scene.cycles.denoiser = "OPTIX" if use_gpu else "OPENIMAGEDENOISE"
except Exception: pass
scene.cycles.max_bounces = 8; scene.cycles.transmission_bounces = 8; scene.cycles.transparent_max_bounces = 16; scene.cycles.volume_bounces = 0
scene.cycles.caustics_reflective = False; scene.cycles.caustics_refractive = False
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

# ================= simulations =================
T_REL = min(T_CHUNK, T_DEB)
if "--no-rigid-bake" in ARGS: print("[fx] bake_rigid deferred: cloud stills step the sim frame by frame (no GPU context for the bake operator)")
else: fx.bake_rigid(max(1, F(T_REL) - 10), FRAMES)
if FLUID_BAKE: fx.bake_fluid(FL_DOM)

# ================= export cues, events and projected anchors for the typography =================
def W(o, p=(0, 0, 0)): return ("obj", o, p)
AP = {
    "cap": W(CAP, (55, -24, 880)), "mesh": (13, -20, 862), "crown": (-7, -47, 836), "crownCrack": (6, -47.5, 835), "liner": (23, 0, 600),
    "linerLow": (23, 0, 300), "creosote": (25.5, 0, 480), "framing": (XW0, 0, 430), "gap": (-2.5, 0, 430), "crack": (27, 10.8, 440),
    "damper": W(DPIV, (-8, 0, 0)), "shelf": (40, 0, 107), "firebox": (22, 0, 30), "fluetop": (33, 0, 850), "chimneyMid": (65, 0, 470),
    "roof": (-150, 0, ROOFZ(-150) + 25), "throat": (22, 0, 100),
}
anchors = {k: [] for k in AP}
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr)
    for k, p_ in AP.items():
        p_v = p_[1].matrix_world @ Vector(p_[2]) if isinstance(p_[0], str) else Vector(p_)
        p = world_to_camera_view(scene, cam, p_v)
        anchors[k].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
RR = lambda a, b: [round(a, 3), round(b, 3)]
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4], "shell_off": round(C["stack"], 3), "shell_back": round(C["when2"] - 0.1, 3),
          "cap_land": round(C["cap"] + 0.1, 3), "rain": RR(C["keeps"] - 0.2, C["stops"]), "sparks_mesh": RR(C["stops"] - 0.1, C["under"]),
          "crown_crack": round(C["cracks"], 3), "soak": RR(C["water2"] - 0.1, C["smoke"]), "chunks": round(T_CHUNK, 3), "chunks_land": round(T_CHUNK + 0.6, 3),
          "creosote_grow": RR(C["sticks"], C["sticks"] + 1.8), "creosote_flash": round(C["burns"] - 0.1, 3), "flue_fire": RR(C["catch"] - 0.2, C["crack"] + 1.0),
          "liner_crack": round(C["crack"], 3), "heat_wood": RR(C["heat2"] - 0.1, C["lower"]), "fire_out": round(C["lower"] - 0.3, 3),
          "damper_close1": round(C["lower"] - 0.2, 3), "damper_open": round(C["open"], 3), "damper_close2": round(C["close"], 3),
          "damper_open2": round(C["or"], 3), "damper_close3": round(C["behind"] + 0.1, 3), "fire_on": round(C["fire3"] - 0.3, 3), "fire_off": round(C["none"], 3),
          "debris": round(T_DEB, 3), "debris_land": round(T_DEB + 0.5, 3), "scan": RR(T_SCAN0, T_SCAN1)}
json.dump({"fps": FPS, "frames": FRAMES, "duration": DUR, "vo_offset": VO, "cues": C, "events": events, "anchors": anchors},
          open(os.path.join(HERE, "timeline.json"), "w"))
print("EVENTS", events, "DUR", DUR, "FRAMES", FRAMES)
save = arg("--save")
if save: bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(save))
out = arg("--out", os.path.join(HERE, "checks"))
if not os.path.isabs(out): out = os.path.join(HERE, out)
if "--stills" in ARGS:
    os.makedirs(out, exist_ok=True)
    r.resolution_percentage = int(arg("--pct", "25"))
    import time
    for fr in [int(x) for x in arg("--stills").split(",")]:
        scene.frame_set(fr); r.filepath = os.path.join(out, f"still_{fr:04d}.png")
        t0 = time.time(); bpy.ops.render.render(write_still=True); print("STILL", fr, round(time.time() - t0, 1))
if "--anim" in ARGS:
    if "--range" in ARGS: scene.frame_start, scene.frame_end = [int(x) for x in arg("--range").split(",")]
    r.filepath = os.path.join(out, f"f_"); bpy.ops.render.render(animation=True)
