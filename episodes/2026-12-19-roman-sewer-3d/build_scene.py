# How ancient Rome got rid of its sewage (3d-119 roman-sewer-3d): "Rome has a sewer about two and a half thousand years old, and parts of it still carry water today."
# Five small sets (1 unit = 1 cm, illustrative, no people, no animals, no brands, no text in 3D):
#   TUN (x = 0)       the great drain: vaulted stone tunnel along +Y, cut open at y = 0, glowing water; fill soil, street and buildings on top.
#                     Before the vault cue it shows the open channel with two footbridges; voussoirs drop in, the city lands on top.
#   VAL (x = 40000)   the Forum valley between two hills; streams pool in it; a channel is cut to the Tiber.
#   LAT (x = 80000)   aqueduct arches -> fountain basin -> overflow pipe -> water channel under a public latrine bench (8 keyhole seats, no dividers)
#                     -> drop shaft into a small sewer; front gutter + sponge on a stick.
#   INS (x = 120000)  apartment block cut open beside a street, sewer under the street, NOT connected; a chamber pot tips at the top window.
#   OUT (x = 160000)  outlet tunnel into the Tiber + street drain grate; the river rises and pushes back up into the street.
# Run from the episode folder:
#   blender -b -y -P build_scene.py -- --save scene.blend [--stills f1,f2 --pct 25 --samples 8 --out checks] [--anim --out frames] [--cpu] [--no-rigid-bake]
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
CUES = [("rome","Rome"),("sewer","sewer"),("half","half"),("thousand","thousand"),("old","old"),("still","still"),("water","water"),("today","today"),
  ("its","It's"),("cloaca","Cloaca"),("maxima","Maxima"),("greatest","greatest"),("drain","drain"),("without","without"),("heart","heart"),
  ("waterw","water"),("waste","waste"),("forum","Forum"),("low","low"),("valley","valley"),("hills","hills"),("streams","streams"),("hills2","hills"),
  ("ran","ran"),("so","So"),("sixth","sixth"),("century","century"),("bc","BC"),("romans","Romans"),("dug","dug"),("channel","channel"),("water3","water"),
  ("river","river"),("tiber","Tiber"),("at","At"),("first","first"),("open","open"),("crossed","crossed"),("little","little"),("bridges","bridges"),
  ("later","Later"),("covered","covered"),("stone","stone"),("vault","vault"),("built","built"),("city","city"),("top","top"),("ancient","Ancient"),
  ("big","big"),("wagon","wagon"),("loaded","loaded"),("hay","hay"),("then","Then"),("aqueducts","aqueducts"),("fresh","fresh"),("never","never"),
  ("stopped","stopped"),("flowing","flowing"),("their2","Their"),("overflow","overflow"),("public","public"),("toilets","toilets"),("long","long"),
  ("stone2","stone"),("benches","benches"),("holes","holes"),("people","people"),("side","side"),("side2","side"),("no","no"),("walls","walls"),
  ("under","Under"),("seats","seats"),("stream","stream"),("running","running"),("water4","water"),("everything","everything"),("down","down"),
  ("sewer2","sewer"),("at2","At"),("feet","feet"),("shallow","shallow"),("gutter","gutter"),("rinsing","rinsing"),("sponge","sponge"),("stick","stick"),
  ("but","But"),("most","most"),("homes","homes"),("connected","connected"),("upstairs","Upstairs"),("people2","people"),("emptied","emptied"),
  ("chamber","chamber"),("pots","pots"),("window","window"),("street","street"),("andf","And"),("tiber2","Tiber"),("flooded","flooded"),
  ("river2","river"),("pushed","pushed"),("back","back"),("drains","drains"),("city2","city"),("one","One"),("agrippa","Agrippa"),("rode","rode"),
  ("sewers","sewers"),("boat","boat"),("clean","clean"),("would","Would"),("toilet","toilet"),("walls2","walls"),("tell","Tell"),("comments","comments")]
C = {}
for name, word in CUES: C[name] = TA(word)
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
CL = coll("RomanSewer")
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
def concrete_mat(name, rgb, scale=0.08):
    m, nt, b = new_mat(name); N, L = nt.nodes, nt.links
    tc = N.new("ShaderNodeTexCoord"); nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = scale; nz.inputs["Detail"].default_value = 10.0
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    L.new(mix_rgb(nt, nz.outputs["Fac"], tuple(c * 0.8 for c in rgb), rgb), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.7; b.inputs["Emission Color"].default_value = (*GOLD, 1)
    return m, b
def hard(keys):
    out = []
    for t, v in keys:
        if out and abs(t - out[-1][0]) < 1.0 / FPS: t = out[-1][0] + 1.0 / FPS
        out.append((t, v))
    return out
def step(t, a, b): return [(t - 1.0 / FPS, a), (t, b)]
def elbow_pts(corners, rad=4.0):
    P = [Vector(c) for c in corners]; out = [P[0]]
    for a, b, c in zip(P, P[1:], P[2:]):
        out += [b + (a - b).normalized() * rad, b + (c - b).normalized() * rad]
    out.append(P[-1]); return chaikin(out, 3)

# ================= materials (this episode) =================
def mask_x_mat(name, rgb, emit_rgb, x_min, val_name, rough=0.6, tex=None):
    """emission keyed by VALUE val_name, only where world X > x_min (e.g. the roof deck over the warm attic)."""
    m, nt, b = new_mat(name); N, L = nt.nodes, nt.links
    if tex: L.new(tex(nt), b.inputs["Base Color"])
    else: b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    geo = N.new("ShaderNodeNewGeometry"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Position"], sep.inputs[0])
    msk = MATH(nt, "GREATER_THAN", sep.outputs["X"], x_min); v = VALUE(nt, val_name, [(0, 0.0)])
    b.inputs["Emission Color"].default_value = (*emit_rgb, 1); L.new(MATH(nt, "MULTIPLY", msk, v), b.inputs["Emission Strength"])
    return m, v
def shingle_tex(nt):
    N, L = nt.nodes, nt.links
    tc = N.new("ShaderNodeTexCoord"); br = N.new("ShaderNodeTexBrick"); L.new(tc.outputs["Object"], br.inputs["Vector"])
    br.inputs["Scale"].default_value = 0.06; br.inputs["Mortar Size"].default_value = 0.03
    br.inputs["Color1"].default_value = (0.16, 0.15, 0.15, 1); br.inputs["Color2"].default_value = (0.22, 0.20, 0.19, 1); br.inputs["Mortar"].default_value = (0.05, 0.05, 0.05, 1)
    return br.outputs["Color"]
def stain_mat(name, base, cx, cz, val_name):
    m, nt, b = new_mat(name); N, L = nt.nodes, nt.links
    b.inputs["Roughness"].default_value = 0.8
    geo = N.new("ShaderNodeNewGeometry"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Position"], sep.inputs[0])
    tc = N.new("ShaderNodeTexCoord"); nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.05; L.new(tc.outputs["Object"], nz.inputs["Vector"])
    dx = MATH(nt, "SUBTRACT", sep.outputs["X"], cx); dz = MATH(nt, "SUBTRACT", sep.outputs["Z"], cz)
    r = MATH(nt, "ADD", MATH(nt, "SQRT", MATH(nt, "ADD", MATH(nt, "MULTIPLY", dx, dx), MATH(nt, "MULTIPLY", dz, dz))), MATH(nt, "MULTIPLY", nz.outputs["Fac"], 18.0))
    sr = VALUE(nt, val_name, [(0, 0.0)])
    fac = MATH(nt, "MULTIPLY", MATH(nt, "MULTIPLY", MATH(nt, "SUBTRACT", MATH(nt, "ADD", sr, 9.0), r), 0.1, clamp=True), MATH(nt, "GREATER_THAN", sr, 0.5))
    L.new(mix_rgb(nt, fac, base, (0.38, 0.33, 0.26)), b.inputs["Base Color"])
    return m, sr


# =====================================================================================================
# ================= roman-sewer-3d =================
# =====================================================================================================
EXT = fx.extensions()
def cue(name):
    if name not in C: raise KeyError(f"cue {name} missing")
    return C[name]
random.seed(19)
WHITE = (1.0, 1.0, 1.0)
BROWN = (0.36, 0.22, 0.10)
EMITTERS = []
VX, LX, IX, OX = 40000.0, 80000.0, 120000.0, 160000.0

# ---------- generic helpers (this episode) ----------
def noise_mat(name, c1, c2, scale, rough=0.8, bump=0.0, detail=8.0):
    m, nt, b = new_mat(name); N, L = nt.nodes, nt.links
    tc = N.new("ShaderNodeTexCoord"); nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = scale; nz.inputs["Detail"].default_value = detail
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    L.new(mix_rgb(nt, nz.outputs["Fac"], c1, c2), b.inputs["Base Color"]); b.inputs["Roughness"].default_value = rough
    if bump:
        bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump; L.new(nz.outputs["Fac"], bp.inputs["Height"]); L.new(bp.outputs[0], b.inputs["Normal"])
    b.inputs["Emission Color"].default_value = (*GOLD, 1); b.inputs["Emission Strength"].default_value = 0.0
    return m, b
def flow_water(name, deep, glow_rgb, strength, axis="Y", speed=60.0, sign=1.0, keys=None):
    """dark glossy water with bright streaks that drift along an axis (Mapping location keyed linear over the whole video)."""
    m, nt, b = new_mat(name); N, L = nt.nodes, nt.links
    b.inputs["Base Color"].default_value = (*deep, 1); b.inputs["Roughness"].default_value = 0.04
    tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); L.new(tc.outputs["Object"], mp.inputs["Vector"])
    mp.inputs["Scale"].default_value = (0.012, 0.004, 0.012) if axis == "Y" else (0.004, 0.012, 0.012)
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 7.0; nz.inputs["Detail"].default_value = 8.0; L.new(mp.outputs[0], nz.inputs["Vector"])
    try: nz.inputs["Distortion"].default_value = 1.5
    except Exception: pass
    cr = N.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].position = 0.60; cr.color_ramp.elements[1].position = 0.70; L.new(nz.outputs["Fac"], cr.inputs[0])
    b.inputs["Emission Color"].default_value = (*glow_rgb, 1)
    sv = N.new("ShaderNodeValue"); sv.outputs[0].default_value = strength
    if keys: keyval(sv.outputs[0], keys)
    L.new(MATH(nt, "MULTIPLY", cr.outputs[0], sv.outputs[0]), b.inputs["Emission Strength"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.25; L.new(nz.outputs["Fac"], bp.inputs["Height"]); L.new(bp.outputs[0], b.inputs["Normal"])
    loc = mp.inputs["Location"]; i = 1 if axis == "Y" else 0
    prefs.keyframe_new_interpolation_type = "LINEAR"
    for fr, v in ((1, 0.0), (FRAMES, -sign * speed * DUR * (0.004))):
        loc.default_value[i] = v; loc.keyframe_insert("default_value", index=i, frame=fr)
    prefs.keyframe_new_interpolation_type = "BEZIER"
    return m, sv
def ghost(name, rgb, alpha=0.18, strength=2.5):
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    nt = m.node_tree; N, L = nt.nodes, nt.links
    for n in list(N):
        if n.type != "OUTPUT_MATERIAL": N.remove(n)
    out = next(n for n in N if n.type == "OUTPUT_MATERIAL")
    em = N.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (*rgb, 1); em.inputs["Strength"].default_value = strength
    tr = N.new("ShaderNodeBsdfTransparent"); mx = N.new("ShaderNodeMixShader"); mx.inputs[0].default_value = alpha
    L.new(tr.outputs[0], mx.inputs[1]); L.new(em.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], out.inputs["Surface"])
    try: m.blend_method = "BLEND"
    except Exception: pass
    return m, mx
def prism_xz(name, pts, y0, y1, m_):
    """extrude a 2D polygon given in (x, z) along Y from y0 to y1."""
    bm = bmesh.new()
    f0 = [bm.verts.new((x, y0, z)) for x, z in pts]; f1 = [bm.verts.new((x, y1, z)) for x, z in pts]
    n = len(pts)
    bm.faces.new(f0[::-1]); bm.faces.new(f1)
    for i in range(n):
        j = (i + 1) % n; bm.faces.new((f0[i], f0[j], f1[j], f1[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_obj(name, bm, m_)
def prism_yz(name, pts, x0, x1, m_):
    bm = bmesh.new()
    f0 = [bm.verts.new((x0, y, z)) for y, z in pts]; f1 = [bm.verts.new((x1, y, z)) for y, z in pts]
    n = len(pts); bm.faces.new(f0[::-1]); bm.faces.new(f1)
    for i in range(n):
        j = (i + 1) % n; bm.faces.new((f0[i], f0[j], f1[j], f1[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_obj(name, bm, m_)
def add_sector(bm, cx, cz, r0, r1, a0, a1, y0, y1, seg=3, axis="Y", mi=0):
    """annular sector (voussoir / arch ring) in the XZ plane (axis Y) or YZ plane (axis X), extruded along the axis."""
    ring_in, ring_out = [], []
    for k in range(seg + 1):
        a = a0 + (a1 - a0) * k / seg
        ring_in.append((cx + r0 * math.cos(a), cz + r0 * math.sin(a))); ring_out.append((cx + r1 * math.cos(a), cz + r1 * math.sin(a)))
    pts = ring_out + ring_in[::-1]
    def V(u, w, d): return bm.verts.new((u, d, w) if axis == "Y" else (d, u, w))
    f0 = [V(u, w, y0) for u, w in pts]; f1 = [V(u, w, y1) for u, w in pts]
    n = len(pts); fs = [bm.faces.new(f0[::-1]), bm.faces.new(f1)]
    for i in range(n):
        j = (i + 1) % n; fs.append(bm.faces.new((f0[i], f0[j], f1[j], f1[i])))
    for f in fs: f.material_index = mi
def gable_roof(name, x0, x1, y0, y1, z0, h, m_, over=30):
    pts = [(x0 - over, z0), (x1 + over, z0), ((x0 + x1) / 2, z0 + h)]
    return prism_xz(name, pts, y0 - over, y1 + over, m_)
def house(name, x0, x1, y0, y1, z0, z1, m_wall, m_roof, m_dark, door=True, win_rows=1):
    w = box(name, x0, x1, y0, y1, z0, z1, m_wall)
    gable_roof(name + "Roof", x0, x1, y0, y1, z1, min(160.0, 0.35 * (x1 - x0)), m_roof)
    if door: box(name + "Door", (x0 + x1) / 2 - 45, (x0 + x1) / 2 + 45, y0 - 2, y0, z0, z0 + 210, m_dark)
    for r_ in range(win_rows):
        zw = z0 + 300 + 260 * r_
        if zw + 90 > z1: break
        for xw in (x0 + 0.22 * (x1 - x0), x1 - 0.22 * (x1 - x0)):
            box(name + f"Win{r_}_{int(xw)}", xw - 30, xw + 30, y0 - 2, y0, zw, zw + 90, m_dark)
    return w
def plane(name, x0, x1, y0, y1, z, m_=None):
    bm = bmesh.new(); vs = [bm.verts.new(p) for p in ((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z))]; bm.faces.new(vs)
    return mesh_obj(name, bm, m_)
def appear(o, t0, t1=None):
    windows(o, [(t0, t1 if t1 is not None else DUR + 1)])

# ---------- materials ----------
M_STONE, B_STONE = noise_mat("Ashlar", (0.46, 0.42, 0.36), (0.58, 0.53, 0.45), 0.02, rough=0.85, bump=0.3)
M_VOUS, B_VOUS = noise_mat("Voussoir", (0.50, 0.45, 0.38), (0.62, 0.56, 0.47), 0.03, rough=0.85, bump=0.3)
M_FLOOR, _ = noise_mat("DrainFloor", (0.28, 0.26, 0.22), (0.36, 0.33, 0.28), 0.03, rough=0.9)
M_SOIL, _ = noise_mat("SoilSection", (0.30, 0.22, 0.15), (0.40, 0.31, 0.21), 0.01, rough=0.95, bump=0.2)
M_PAVE, _ = noise_mat("Basalt", (0.16, 0.16, 0.16), (0.24, 0.23, 0.22), 0.05, rough=0.75, bump=0.3)
M_PLASTER, _ = noise_mat("Plaster", (0.80, 0.62, 0.42), (0.86, 0.70, 0.50), 0.01, rough=0.9)
M_PLASTER2, _ = noise_mat("PlasterRed", (0.62, 0.30, 0.20), (0.70, 0.38, 0.26), 0.01, rough=0.9)
M_ROOF, _ = noise_mat("RoofTiles", (0.55, 0.24, 0.13), (0.66, 0.31, 0.17), 0.04, rough=0.8)
M_DARK, _ = mat("OpeningDark", (0.03, 0.025, 0.02), rough=0.9)
M_MARBLE, B_MARBLE = noise_mat("MarbleBench", (0.86, 0.84, 0.80), (0.95, 0.94, 0.91), 0.02, rough=0.35)
M_GROUND, _ = noise_mat("DryGround", (0.36, 0.30, 0.20), (0.30, 0.34, 0.18), 0.0012, rough=0.95, bump=0.2)
M_GRASS, _ = noise_mat("HillGrass", (0.22, 0.28, 0.12), (0.30, 0.34, 0.16), 0.002, rough=0.95)
M_WOOD, _ = noise_mat("RoughWood", (0.30, 0.19, 0.10), (0.40, 0.27, 0.15), 0.05, rough=0.8)
M_LEAD, _ = mat("LeadPipe", (0.42, 0.43, 0.45), rough=0.45, metallic=0.8)
M_CERAMIC, _ = noise_mat("Terracotta", (0.62, 0.32, 0.18), (0.70, 0.40, 0.24), 0.08, rough=0.6)
M_SPONGE, _ = noise_mat("Sponge", (0.72, 0.58, 0.32), (0.58, 0.44, 0.22), 0.6, rough=0.95, bump=0.8)
M_CYP, _ = noise_mat("Cypress", (0.06, 0.13, 0.06), (0.10, 0.18, 0.08), 0.05, rough=0.9)
M_ROCK, _ = noise_mat("Rock", (0.42, 0.40, 0.36), (0.52, 0.50, 0.45), 0.05, rough=0.9, bump=0.4)
M_WATER, SV_WATER = flow_water("WaterFlow", (0.035, 0.13, 0.14), CYAN, 1.6, "Y", speed=80.0)
M_WATERX, SV_WATERX = flow_water("WaterFlowX", (0.035, 0.13, 0.14), CYAN, 1.6, "X", speed=80.0)
M_RIVER, SV_RIVER = flow_water("RiverWater", (0.04, 0.10, 0.09), (0.40, 0.85, 0.80), 1.2, "Y", speed=40.0)
M_BEAD, B_BEAD = emit_mat("WaterBead", CYAN, 6.0)
M_WASTE, B_WASTE = emit_mat("WasteBead", (0.55, 0.30, 0.10), 2.5)
M_WASTE_S, _ = mat("WasteSplat", (0.20, 0.12, 0.05), rough=0.3)
M_GOLDG, MX_GOLDG = ghost("GhostGold", GOLD, 0.22, 3.0)
M_REDG, MX_REDG = ghost("GhostRed", RED, 0.5, 2.2)
M_RED, B_RED = emit_mat("RedLine", RED, 8.0)
M_GOLDE, B_GOLDE = emit_mat("GoldGlow", GOLD, 6.0)
M_LAMP, _ = emit_mat("LanternFlame", (1.0, 0.62, 0.25), 25.0)

# =====================================================================================================
# TUN: the great drain (x = 0), axis +Y, cut at y = 0
# =====================================================================================================
LEN = 7000.0
R_IN, R_OUT, SPR = 160.0, 225.0, 200.0        # vault inner / outer radius, springline height
ZW = 32.0                                      # water surface
Z_ST = 600.0                                   # street level
T_AT, T_COV, T_VAULT = cue("at"), cue("covered"), cue("vault")
T_BUILT, T_CITY, T_TOP = cue("built"), cue("city"), cue("top")
FIN_WIN = [(0, T_AT - 0.02)]                   # finished drain shows in the hook / name beat
# floor + walls (ashlar courses, one mesh per side)
box("DrainFloor", -R_OUT, R_OUT, 0, LEN, -45, 0, M_FLOOR)
for s in (-1, 1):
    bm = bmesh.new(); ci = 0
    for zc in range(0, int(SPR), 50):
        off = 45.0 if ci % 2 else 0.0; ci += 1; y = -off
        while y < LEN:
            yl = max(0.0, y); yr = min(LEN, y + 90.0)
            if yr - yl > 5:
                inset = random.uniform(0, 1.6)
                x0, x1 = (R_IN - inset, R_OUT) if s > 0 else (-R_OUT, -R_IN + inset)
                add_box(bm, x0, x1, yl + 0.8, yr - 0.8, zc + 0.8, zc + 49.2)
            y += 90.0
    mesh_obj(f"DrainWall{'R' if s > 0 else 'L'}", bm, M_STONE)
# vault: front 10 rings as single voussoirs (they drop in), the rest one mesh
NV, RING = 15, 60.0
VOUS = []
for ring in range(10):
    for k in range(NV):
        a0 = math.pi * k / NV + 0.004; a1 = math.pi * (k + 1) / NV - 0.004
        bm = bmesh.new(); add_sector(bm, 0, SPR, R_IN - random.uniform(0, 1.5), R_OUT, a0, a1, ring * RING + 0.8, (ring + 1) * RING - 0.8, seg=2)
        o = mesh_obj(f"Vous{ring}_{k}", bm, M_VOUS)
        side = min(k, NV - 1 - k)                      # 0 = springing, 7 = keystone
        td = T_COV + 0.10 + 0.13 * side + 0.035 * ring
        VOUS.append((o, td))
bm = bmesh.new()
for ring in range(10, int(LEN / RING)):
    for k in range(NV):
        a0 = math.pi * k / NV + 0.004; a1 = math.pi * (k + 1) / NV - 0.004
        add_sector(bm, 0, SPR, R_IN - random.uniform(0, 1.5), R_OUT, a0, a1, ring * RING + 0.8, (ring + 1) * RING - 0.8, seg=2)
VAULT_FAR = mesh_obj("VaultFar", bm, M_VOUS)
T_VDONE = max(td for _, td in VOUS) + 0.6
windows(VAULT_FAR, FIN_WIN + [(T_VDONE - 0.3, DUR + 1)])
for o, td in VOUS:
    windows(o, FIN_WIN + [(td - 0.02, DUR + 1)])
    bake_fn(o, "location", 2, lambda t, td=td: 0.0 if t < T_AT else drop(t, td, h=420.0, d=0.5))
# water
WATER = plane("DrainWater", -R_IN + 2, R_IN - 2, 0, LEN, ZW, M_WATER)
box("ChannelBed", -R_IN, R_IN, 0, LEN, 0, 4, M_FLOOR)
# fill above the vault: side blocks + arch-shaped top block (drops on at "built")
SOIL_W = 1100.0
arch_out = [(R_OUT * math.cos(a), SPR + R_OUT * math.sin(a)) for a in [math.pi * k / 24 for k in range(25)]]
# arch_out goes from angle 0 (x = +R) to pi (x = -R): after (R, SPR) walk the arch to (-R, SPR)
TOP_PTS = [(-R_OUT, SPR), (-R_OUT, Z_ST), (R_OUT, Z_ST), (R_OUT, SPR)] + arch_out[1:-1]
SOIL_TOP = prism_xz("SoilTop", TOP_PTS, 0, LEN, M_SOIL)
SOIL_L = box("SoilL", -SOIL_W, -R_OUT, 0, LEN, -45, Z_ST, M_SOIL)
SOIL_R = box("SoilR", R_OUT, SOIL_W, 0, LEN, -45, Z_ST, M_SOIL)
box("SoilBelow", -SOIL_W, SOIL_W, 0, LEN, -2500, -45, M_SOIL)
box("SoilFar", -20000, 20000, LEN, 90000, -2500, SPR - 2, M_SOIL)
OPEN_L = box("OpenGroundL", -SOIL_W, -R_OUT, 0, LEN, -45, SPR, M_SOIL)
OPEN_R = box("OpenGroundR", R_OUT, SOIL_W, 0, LEN, -45, SPR, M_SOIL)
FARG = plane("OpenGrassFar", -20000, 20000, LEN, 90000, SPR + 2, M_GRASS); windows(FARG, [(T_AT - 0.02, T_BUILT + 0.5)])
FARS = box("CityFarGround", -20000, 20000, LEN, 90000, SPR, Z_ST + 18, M_PAVE); windows(FARS, FIN_WIN + [(T_CITY - 0.02, DUR + 1)])
bake_fn(FARS, "location", 2, lambda t: 0.0 if t < T_AT else drop(t, T_CITY, h=300.0, d=0.35))
for o in (OPEN_L, OPEN_R): windows(o, [(T_AT - 0.02, T_BUILT + 0.5)])
for o in (SOIL_L, SOIL_R, SOIL_TOP):
    windows(o, FIN_WIN + [(T_BUILT - 0.02, DUR + 1)])
for o in (SOIL_L, SOIL_R):
    bake_fn(o, "location", 2, lambda t: 0.0 if t < T_AT else -(Z_ST - SPR) * (1 - ease((t - T_BUILT) / 0.5)))
bake_fn(SOIL_TOP, "location", 2, lambda t: 0.0 if t < T_AT else drop(t, T_BUILT + 0.05, h=500.0, d=0.45))
# open-channel grass edge + two little footbridges
GRASS_EDGE = []
for s in (-1, 1):
    g = box(f"OpenGrass{s}", s * R_OUT, s * 20000, 0, LEN, SPR, SPR + 4, M_GRASS); windows(g, [(T_AT - 0.02, T_BUILT + 0.5)]); GRASS_EDGE.append(g)
BRIDGES = []
for k, (yb, tb) in enumerate(((420.0, cue("crossed")), (1500.0, cue("bridges")))):
    bm = bmesh.new()
    add_box(bm, -R_OUT - 60, R_OUT + 60, -70, 70, 4, 24)
    add_box(bm, -R_OUT - 60, -R_OUT + 10, -70, 70, -10, 4); add_box(bm, R_OUT - 10, R_OUT + 60, -70, 70, -10, 4)
    for s in (-1, 1): add_box(bm, s * R_OUT - 6, s * R_OUT + 6, -66, 66, 24, 60)
    o = mesh_obj(f"FootBridge{k}", bm, M_STONE); o.location = (0, yb + 70, SPR)
    windows(o, [(tb - 0.02, T_COV + 0.2)])
    bake_scale(o, lambda t, tb=tb: (max(0.001, pop(t, tb, 0.3) * (1 - ease((t - T_COV) / 0.2))),) * 3)
    BRIDGES.append(o)
# street + buildings (land at "city" / "top")
STREET = box("StreetPaving", -SOIL_W, SOIL_W, 0, LEN, Z_ST, Z_ST + 18, M_PAVE)
windows(STREET, FIN_WIN + [(T_CITY - 0.02, DUR + 1)])
bake_fn(STREET, "location", 2, lambda t: 0.0 if t < T_AT else drop(t, T_CITY, h=300.0, d=0.35))
HOUSES = []
for k, (x0, x1, y0, y1, h, mw) in enumerate(((-1050, -380, 250, 1250, 760, M_PLASTER), (380, 1050, 150, 1000, 620, M_PLASTER2),
                                             (-1050, -400, 1500, 2500, 880, M_PLASTER2), (420, 1050, 1250, 2300, 820, M_PLASTER))):
    o = house(f"House{k}", x0, x1, y0, y1, Z_ST + 18, Z_ST + 18 + h, mw, M_ROOF, M_DARK, door=True, win_rows=2)
    tk = (T_CITY + 0.25 if k < 2 else T_TOP + 0.05) + 0.1 * (k % 2)
    grp = [o] + [c for c in bpy.data.objects if c.name.startswith(f"House{k}") and c is not o]
    for g in grp:
        windows(g, FIN_WIN + [(tk - 0.02, DUR + 1)])
        bake_fn(g, "location", 2, lambda t, tk=tk: 0.0 if t < T_AT else drop(t, tk, h=600.0, d=0.4))
    HOUSES.append(o)
# waste beads joining the flow (name beat) + cyan water beads (hook)
BY_ = lambda x: Path([(x, 0, ZW + 3), (x, LEN, ZW + 3)])
WASTE_B = []
for k, x in enumerate((-90, -30, 40, 100)):
    WASTE_B += beads(f"WasteDrain{k}", BY_(x), 14, 6.0, M_WASTE, [(cue("waste") - 0.35, cue("forum"))], 120.0)
HOOK_B = []
# hay wagon ghost (size proof): bed, 4 wheels, hay mound; slides toward the cut face
WAG = empty("WagonGhost", (0, 0, 0))
bm = bmesh.new()
add_box(bm, -95, 95, -160, 160, 70, 92)
for sx in (-1, 1):
    add_box(bm, sx * 95 - 4, sx * 95 + 4, -160, 160, 92, 130)
    for sy in (-1, 1): add_cyl(bm, 55, 10, "X", (sx * 100, sy * 110, 55), 24)
wag_body = mesh_obj("WagonBody", bm, M_GOLDG, parent=WAG)
me = sphere_mesh("HayMesh", 1.0, 3); hay = obj_from("WagonHay", me, M_GOLDG, (0, 0, 175)); hay.scale = (100, 175, 95); hay.parent = WAG
T_WAG = cue("big") - 0.15
bake_loc(WAG, lambda t: (0.0, 160.0 + 1600.0 * (1 - ease((t - T_WAG) / 1.0)), 0.0))
for o in (wag_body, hay): windows(o, [(T_WAG - 0.02, cue("then"))])
keyval(MX_GOLDG.inputs[0], [(cue("hay") - 0.2, 0.22), (cue("hay") + 0.05, 0.6), (cue("hay") + 0.5, 0.25)])
# the boat (no person): flat hull, lantern on a pole
BOAT = empty("Boat", (0, 0, 0))
bm = bmesh.new()
hull = [(-50, -120), (50, -120), (55, 90), (0, 140), (-55, 90)]
f0 = [bm.verts.new((x, y, ZW - 8)) for x, y in hull]; f1 = [bm.verts.new((x * 1.08, y * 1.04, ZW + 22)) for x, y in hull]
bm.faces.new(f0[::-1])
for i in range(len(hull)):
    j = (i + 1) % len(hull); bm.faces.new((f0[i], f0[j], f1[j], f1[i]))
mesh_obj("BoatHull", bm, M_WOOD, parent=BOAT)
box("BoatSeat", -50, 50, -10, 20, ZW + 8, ZW + 18, M_WOOD, parent=BOAT)
cyl("LanternPole", 2.0, 120, "Z", (0, -95, ZW + 70), M_WOOD, parent=BOAT)
cyl("LanternBox", 9, 22, "Z", (0, -95, ZW + 140), M_LEAD, parent=BOAT, seg=8)
lf = obj_from("LanternFlame", sphere_mesh("FlameM", 5.5, 2), M_LAMP, (0, -95, ZW + 140)); lf.parent = BOAT
lamp_o, lamp_d = point("LanternLight", (0, -95, ZW + 150), 0.0, (1.0, 0.65, 0.32), 6.0); lamp_o.parent = BOAT
T_BOAT = cue("one") - 0.05
bake_loc(BOAT, lambda t: (0.0, 2700.0 + 230.0 * max(0.0, t - T_BOAT), 3.0 * math.sin(2.1 * t)))
bake_rot(BOAT, lambda t: (0.012 * math.sin(1.7 * t), 0.02 * math.sin(2.3 * t), 0.0))
for o in [BOAT] + list(BOAT.children_recursive): windows(o, [(T_BOAT - 0.02, cue("would"))])
light_keys(lamp_d, [(0, 0.0), (T_BOAT - 0.04, 0.0), (T_BOAT, 2.0e6), (cue("would") - 0.04, 2.0e6), (cue("would"), 0.0)])
# tunnel light: soft warm strips along the springline + cyan glow off the water
for k in range(7):
    yk = 600.0 + 950.0 * k
    point(f"TunWarm{k}", (0, yk, 250), 2.2e6, (1.0, 0.78, 0.55), 40.0)
for k in range(5):
    point(f"TunCyan{k}", (0, 900 + 1300 * k, ZW + 25), 1.5e5, (0.35, 0.9, 1.0), 60.0)

# =====================================================================================================
# VAL: the Forum valley (x = 40000)
# =====================================================================================================
def hval(x, y):
    h = 1500.0 * math.exp(-((x + 2300) ** 2 + (y - 700) ** 2) / (2 * 1150.0 ** 2))
    h += 1250.0 * math.exp(-((x - 900) ** 2 + (y - 3900) ** 2) / (2 * 1250.0 ** 2))
    h += 700.0 * math.exp(-((x + 1500) ** 2 + (y - 4500) ** 2) / (2 * 1500.0 ** 2))
    h -= 160.0 * math.exp(-((x - 4700) ** 2) / (2 * 330.0 ** 2))
    return h + 18.0 * math.sin(x * 0.0021) * math.cos(y * 0.0017)
NXg, NYg, X0g, X1g, Y0g, Y1g = 120, 110, -7000.0, 7500.0, -6000.0, 8000.0
bm = bmesh.new(); grid = []
for j in range(NYg + 1):
    row = []
    for i in range(NXg + 1):
        x = X0g + (X1g - X0g) * i / NXg; y = Y0g + (Y1g - Y0g) * j / NYg
        row.append(bm.verts.new((VX + x, y, hval(x, y))))
    grid.append(row)
for j in range(NYg):
    for i in range(NXg): bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
TERRAIN = mesh_obj("ValleyGround", bm, M_GROUND)
plane("ValleyFar", VX - 30000, VX + 30000, Y1g - 50, 120000, -30, M_GRASS)
M_HILL, _ = noise_mat("DistantHills", (0.30, 0.30, 0.20), (0.22, 0.26, 0.15), 0.0003, rough=0.9)
for k in range(8):
    hb = bmesh.new(); bmesh.ops.create_icosphere(hb, subdivisions=3, radius=1.0)
    for v in hb.verts: v.co = Vector((v.co.x * random.uniform(9000, 16000), v.co.y * 5000, max(-0.2, v.co.z) * random.uniform(2000, 4200)))
    o = mesh_obj(f"DistHill{k}", hb, M_HILL); o.location = (VX - 28000 + k * 8000 + random.uniform(-2000, 2000), 40000 + random.uniform(-5000, 5000), 0)
try: TERRAIN.data.shade_smooth()
except Exception: pass
# pond in the valley floor (the lowest point between the hills)
best = min(((hval(x, y), x, y) for x in range(-800, 2600, 100) for y in range(-200, 2600, 100)))
PZ, PX, PY = best
POND = obj_from("ValleyPond", sphere_mesh("PondM", 1.0, 3), M_RIVER, (VX + PX, PY, PZ + 6))
T_POOL0, T_POOL1 = cue("streams"), cue("so")
T_DRAIN0, T_DRAIN1 = cue("water3"), cue("tiber") + 0.6
bake_scale(POND, lambda t: (max(0.01, 650 * ease((t - T_POOL0) / 1.6) * (1 - 0.85 * ease((t - T_DRAIN0) / (T_DRAIN1 - T_DRAIN0)))),) * 2 + (8.0,))
windows(POND, [(cue("forum") - 0.02, cue("at"))])
# Forum buildings in the valley
for k, (dx, dy, w, d, h) in enumerate(((-300, 200, 260, 160, 180), (250, 650, 200, 300, 150), (-150, 1000, 300, 180, 210), (520, 120, 160, 160, 120))):
    zx = hval(PX + dx, PY + dy) - 10
    dx, dy, w, d, h = 2.2 * dx, 2.2 * dy, 2.5 * w, 2.5 * d, 2.5 * h
    house(f"Forum{k}", VX + PX + dx - w / 2, VX + PX + dx + w / 2, PY + dy - d / 2, PY + dy + d / 2, zx, zx + h + 20, M_MARBLE, M_ROOF, M_DARK, door=False, win_rows=0)
# streams down both hills (cyan beads)
STREAMS = []
for k, (sx, sy) in enumerate(((-2300, 700), (-1900, 1200), (900, 3900), (600, 3300), (-1500, 4300))):
    pts = []
    for u in range(13):
        q = u / 12.0; x = sx + (PX - sx) * q + 140 * math.sin(q * 7 + k); y = sy + (PY - sy) * q + 120 * math.cos(q * 5 + k)
        pts.append((VX + x, y, hval(x, y) + 14))
    STREAMS += beads(f"Stream{k}", Path(chaikin([Vector(p) for p in pts], 2)), 22, 50.0, M_BEAD, [(cue("streams") - 0.3, cue("at"))], 650.0)
# the channel to the Tiber: dark trench strip revealed from the pond outwards, stone edges, water beads
RX = 4500.0
ch_pts = [(PX, PY), (PX + 1200, PY - 250), (PX + 2400, PY - 150), (RX, PY - 300)]
pts3 = chaikin([Vector((x, y, 0)) for x, y in ch_pts], 3)
seg_objs = []
T_DIG0, T_DIG1 = cue("dug"), cue("channel") + 0.5
cum = [0.0]
for a, b in zip(pts3, pts3[1:]): cum.append(cum[-1] + (b - a).length)
for i, (a, b) in enumerate(zip(pts3, pts3[1:])):
    d = (b - a); n = Vector((-d.y, d.x, 0)).normalized() * 220.0
    bmx = bmesh.new()
    za, zb = hval(a.x, a.y), hval(b.x, b.y)
    vs = [bmx.verts.new((VX + p.x, p.y, z + 4)) for p, z in ((a - n, za), (b - n, zb), (b + n, zb), (a + n, za))]
    bmx.faces.new(vs)
    o = mesh_obj(f"ChannelSeg{i}", bmx, M_DARK)
    ts = T_DIG0 + (T_DIG1 - T_DIG0) * cum[i] / cum[-1]
    appear(o, ts, cue("at")); seg_objs.append(o)
    for s in (-1, 1):
        e = poly_obj(f"ChannelEdge{i}_{s}", [Vector((VX, 0, 0)) + p + n * s * 1.1 + Vector((0, 0, z + 30)) for p, z in ((a, za), (b, zb))], 40.0, M_STONE, seg=6)
        appear(e, ts, cue("at"))
ch_bead_path = Path([Vector((VX + p.x, p.y, hval(p.x, p.y) + 18)) for p in pts3])
CH_B = beads("ChannelBead", ch_bead_path, 40, 50.0, M_BEAD, [(cue("water3") - 0.1, cue("at"))], 900.0)
DUST_E = obj_from("DustChannel", sphere_mesh("DustChM", 60.0, 1), None, (VX + (PX + RX) / 2, PY - 200, hval((PX + RX) / 2, PY - 200) + 20))
pm = fx.particles(DUST_E, "dust", F(T_DIG0), F(T_DIG1), count=500)
EMITTERS.append(DUST_E)
# Tiber
RIVER_V = box("TiberValley", VX + RX - 250, VX + RX + 700, -1500, 8000, -200, hval(RX, 0) + 25, M_RIVER)
# cypress + rocks on the hills (Geometry Nodes scatter)
cbm = bmesh.new(); bmesh.ops.create_cone(cbm, cap_ends=True, segments=10, radius1=55, radius2=4, depth=520)
for v in cbm.verts: v.co.z += 260
CYP = mesh_obj("CypressI", cbm, M_CYP); CYP.location = (VX, -40000, 0)
rbm = bmesh.new(); bmesh.ops.create_icosphere(rbm, subdivisions=2, radius=40)
for v in rbm.verts: v.co *= random.uniform(0.7, 1.25); v.co.z *= 0.6
ROCKI = mesh_obj("RockI", rbm, M_ROCK); ROCKI.location = (VX, -40000, 0)
bm = bmesh.new(); gv = []
for j in range(NYg // 3 + 1):
    row = []
    for i in range(NXg // 3 + 1):
        x = X0g + (X1g - X0g) * i / (NXg // 3); y = 1200 + (Y1g - 1200) * j / (NYg // 3)
        row.append(bm.verts.new((VX + x, y, hval(x, y) - 2)))
    gv.append(row)
for j in range(NYg // 3):
    for i in range(NXg // 3):
        xc = X0g + (X1g - X0g) * (i + 0.5) / (NXg // 3)
        if xc < PX - 900 or xc > PX + 2200 or True:
            bm.faces.new((gv[j][i], gv[j][i + 1], gv[j + 1][i + 1], gv[j + 1][i]))
bm.free()
for k in range(60):                                 # cypress placed by hand on the slopes (scatter instances lost their material)
    while True:
        x = random.uniform(-5500, 3500); y = random.uniform(1500, 7500)
        if hval(x, y) > 250: break
    c_ = bpy.data.objects.new(f"Cypress{k}", CYP.data); CL.objects.link(c_); c_.location = (VX + x, y, hval(x, y) - 10)
    c_.scale = (random.uniform(0.7, 1.2),) * 2 + (random.uniform(0.8, 1.5),)
fx.scatter(TERRAIN, ROCKI, density=0.0000008, scale_min=0.4, scale_max=1.5, seed=9)

# =====================================================================================================
# LAT: aqueduct -> basin -> latrine (x = 80000), front cut at y = 0
# =====================================================================================================
R_X0, R_X1, R_Y0, R_Y1 = LX - 100, LX + 1150, 0, 560
ZA = 760.0                                     # aqueduct channel floor
AQ_Y0, AQ_Y1 = 900.0, 1040.0
bm = bmesh.new()
for k in range(9):
    xp = LX - 3600 + 340 * k
    add_box(bm, xp - 45, xp + 45, AQ_Y0, AQ_Y1, 0, ZA - 230)
    if k < 8: add_sector(bm, xp + 170, ZA - 230, 125, 190, 0.0, math.pi, AQ_Y0, AQ_Y1, seg=12)
add_box(bm, LX - 3650, LX - 560, AQ_Y0, AQ_Y1, ZA - 40, ZA - 10)
for s_ in (AQ_Y0, AQ_Y1 - 25): add_box(bm, LX - 3650, LX - 560, s_, s_ + 25, ZA - 10, ZA + 60)
AQ = mesh_obj("Aqueduct", bm, M_STONE)
AQW = box("AqueductWater", LX - 3650, LX - 560, AQ_Y0 + 25, AQ_Y1 - 25, ZA - 10, ZA + 30, M_WATERX)
# spill down a stone chute into the fountain basin
BAS_X0, BAS_X1, BAS_Y0, BAS_Y1 = LX - 700, LX - 300, 700, 1000
bm = bmesh.new()
add_box(bm, BAS_X0, BAS_X1, BAS_Y0, BAS_Y0 + 20, 0, 95); add_box(bm, BAS_X0, BAS_X1, BAS_Y1 - 20, BAS_Y1, 0, 95)
add_box(bm, BAS_X0, BAS_X0 + 20, BAS_Y0, BAS_Y1, 0, 95); add_box(bm, BAS_X1 - 20, BAS_X1, BAS_Y0, BAS_Y1, 0, 95)
add_box(bm, BAS_X0, BAS_X1, BAS_Y0, BAS_Y1, 0, 10)
add_box(bm, LX - 600, LX - 540, AQ_Y0 + 10, AQ_Y1 - 10, 95, ZA - 10)
BASIN = mesh_obj("FountainBasin", bm, M_MARBLE)
BW = box("BasinWater", BAS_X0 + 20, BAS_X1 - 20, BAS_Y0 + 20, BAS_Y1 - 20, 10, 12, M_WATER)
T_AQ = cue("then")
bake_scale(BW, lambda t: (1.0, 1.0, 1.0 + 7.6 * ease((t - T_AQ - 0.6) / 2.4)))
FALL_B = beads("AqueductBead", Path([(LX - 3600, (AQ_Y0 + AQ_Y1) / 2, ZA + 34), (LX - 575, (AQ_Y0 + AQ_Y1) / 2, ZA + 34), (LX - 575, 860, 100), (LX - 480, 860, 85)]), 46, 8.0, M_BEAD, [(T_AQ - 0.1, DUR + 1)], 520.0)
OVER_B = beads("BasinOverflow", Path([(BAS_X1 - 10, 850, 96), (BAS_X1 + 20, 850, 70), (BAS_X1 + 30, 850, 20)]), 6, 6.0, M_BEAD, [(cue("never"), DUR + 1)], 120.0)
# overflow pipe from the basin to the latrine channel (runs under the floor)
PIPE = poly_obj("OverflowPipe", [(BAS_X1 + 30, 850, 20), (BAS_X1 + 30, 420, 2), (LX - 160, 420, 2), (LX - 160, 420, -45), (R_X0 + 30, 400, -70)], 9.0, M_LEAD, seg=12)
# latrine room
R_X0, R_X1, R_Y0, R_Y1 = LX - 100, LX + 1150, 0, 560
M_MOSAIC, _ = mat("Mosaic", (0.8, 0.78, 0.72), rough=0.5)
_mt = M_MOSAIC.node_tree; _ck = _mt.nodes.new("ShaderNodeTexChecker"); _tc = _mt.nodes.new("ShaderNodeTexCoord")
_ck.inputs["Scale"].default_value = 0.08; _ck.inputs["Color1"].default_value = (0.66, 0.58, 0.46, 1); _ck.inputs["Color2"].default_value = (0.50, 0.30, 0.19, 1)
_mt.links.new(_tc.outputs["Object"], _ck.inputs["Vector"]); _mt.links.new(_ck.outputs["Color"], bsdf_of(M_MOSAIC).inputs["Base Color"])
box("LatFloor", R_X0, R_X1, R_Y0, 200, -12, 0, M_MOSAIC)
box("LatFloorMid", R_X0, R_X1, 240, 330, -12, 0, M_MOSAIC)
box("LatDado", R_X0, R_X1, R_Y1 - 3, R_Y1, 0, 130, M_PLASTER2)
for k in range(3):
    xn = LX + 150 + 400 * k
    box(f"LatNiche{k}", xn - 45, xn + 45, R_Y1 - 4, R_Y1, 200, 330, M_DARK)
box("GutterBase", R_X0, R_X1, 200, 240, -12, -10, M_STONE)
box("LatFloorBack", R_X0, R_X1, 470, R_Y1, -12, 0, M_PAVE)
box("LatWallBack", R_X0, R_X1, R_Y1, R_Y1 + 40, -12, 420, M_PLASTER)
box("LatWallL", R_X0 - 40, R_X0, R_Y0, R_Y1 + 40, -12, 420, M_PLASTER)
box("LatWallR", R_X1, R_X1 + 40, R_Y0, R_Y1 + 40, -12, 420, M_PLASTER)
box("LatSoilBack", R_X0 - 40, R_X1 + 40, 470, R_Y1 + 40, -900, -12, M_SOIL)
box("LatSoilBelow", R_X0 - 40, LX + 990, 330, 470, -900, -95, M_SOIL)
box("LatSoilR", LX + 1130, R_X1 + 40, 330, 470, -300, -12, M_SOIL)
box("LatSoilDeep", LX + 990, R_X1 + 40, 330, 470, -900, -520, M_SOIL)
box("LatDeep", LX - 4200, LX + 2400, 0, 60000, -2500, -900, M_SOIL)
# channel under the seats (trench y 330..470, floor z -95)
box("TrenchWater", R_X0, LX + 1020, 335, 465, -92, -60, M_WATERX)
# bench: marble slab with 8 keyhole seats (boolean), stone brackets, open front
SL_Y0, SL_Y1, SL_Z0, SL_Z1 = 300.0, 520.0, 42.0, 52.0
SLAB = box("BenchSlab", R_X0, R_X1, SL_Y0, SL_Y1, SL_Z0, SL_Z1, M_MARBLE)
SEATS_X = [LX + 60 + 125 * k for k in range(8)]
cbm = bmesh.new()
for xs in SEATS_X:
    add_cyl(cbm, 13.0, 30, "Z", (xs, 410, 47), 24)
    add_box(cbm, xs - 5.5, xs + 5.5, SL_Y0 - 5, 405, SL_Z0 - 5, SL_Z1 + 5)
CUT = mesh_obj("SeatCutter", cbm, None); CUT.hide_render = True; CUT.display_type = "WIRE"
md = boolean(SLAB, CUT, "Holes")
for xs in SEATS_X:                                  # dark hole read (the boolean alone is too subtle at render size)
    cyl(f"SeatHole{SEATS_X.index(xs)}", 12.6, 1.0, "Z", (xs, 410, SL_Z1 + 0.2), M_DARK, seg=28)
try: md.use_self = True; md.use_hole_tolerant = True
except Exception as e: print("bool opts", e)
for k in range(5):
    xb = R_X0 + 30 + (R_X1 - R_X0 - 60) * k / 4
    box(f"Bracket{k}", xb - 12, xb + 12, 470, SL_Y1, -12, SL_Z0, M_STONE)
    box(f"BracketF{k}", xb - 10, xb + 10, SL_Y0 + 10, 330, -12, SL_Z0, M_STONE) if k in (0, 4) else None
# seat glows (pop in a row at "people side by side")
SEAT_G = []
T_S0, T_S1 = cue("people"), cue("side2") + 0.2
for k, xs in enumerate(SEATS_X):
    o = torus(f"SeatRing{k}", 18.0, 1.6, M_GOLDE, (xs, 410, SL_Z1 + 1.2))
    tk = T_S0 + (T_S1 - T_S0) * k / 7
    windows(o, [(tk - 0.02, cue("under"))]); bake_scale(o, lambda t, tk=tk: (max(0.001, pop(t, tk, 0.22)),) * 3)
    SEAT_G.append(o)
# ghost dividers -> struck red, then they fall (rigid)
DIVS = []
T_NO, T_WALLS = cue("no"), cue("walls")
for k in range(7):
    xd = (SEATS_X[k] + SEATS_X[k + 1]) / 2
    hy, hz = (SL_Y1 - SL_Y0 - 20) / 2, 80.0
    o = box(f"Divider{k}", -4, 4, -hy, hy, -hz, hz, M_REDG)
    o.location = (xd, (SL_Y0 + SL_Y1) / 2, SL_Z1 + 0.8 + hz)
    o.rotation_euler = (math.radians(-6.0), math.radians(5.0 * (1 if k % 2 else -1)), 0.0)
    windows_r(o, [(T_NO - 0.25, cue("under") - 0.02)]); DIVS.append(o)
keyval(MX_REDG.inputs[0], [(T_NO - 0.25, 0.45), (T_WALLS, 0.85), (T_WALLS + 0.6, 0.6)])
def cbox(name, x0, x1, y0, y1, z0, z1):            # collider with its origin at its centre (Bullet BOX shapes sit on the origin)
    o = box(name, -(x1 - x0) / 2, (x1 - x0) / 2, -(y1 - y0) / 2, (y1 - y0) / 2, -(z1 - z0) / 2, (z1 - z0) / 2, None)
    o.location = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2); o.hide_render = True; o.display_type = "WIRE"; return o
COLL = cbox("BenchCollider", R_X0, R_X1, SL_Y0, SL_Y1, SL_Z0, SL_Z1)
COLF = cbox("FloorCollider", R_X0 - 400, R_X1 + 400, -600, R_Y1, -40, 0)
fx.rigid(DIVS, [COLL, COLF], mass=2.0, friction=0.6, bounce=0.1)
for o in (COLL, COLF):
    try: o.rigid_body.collision_shape = "BOX"
    except Exception: pass
# water under the seats -> drop shaft -> small sewer below (beads)
SHX = LX + 1060
box("ShaftWallL", SHX - 70, SHX - 50, 330, 470, -470, -60, M_STONE)
box("ShaftWallR", SHX + 50, SHX + 70, 330, 470, -470, -60, M_STONE)
box("SmallSewerFloor", SHX - 70, SHX + 600, 330, 470, -520, -470, M_STONE)
box("SmallSewerTop", SHX + 70, SHX + 600, 330, 470, -330, -300, M_STONE)
box("SmallSewerWater", SHX - 50, SHX + 600, 335, 465, -470, -445, M_WATERX)
UNDER_B = beads("UnderSeatBead", Path([(R_X0 + 10, 400, -58), (SHX - 20, 400, -58), (SHX, 400, -120), (SHX, 400, -430), (SHX + 40, 400, -446), (SHX + 600, 400, -446)]),
                60, 6.0, M_BEAD, [(cue("their2") - 0.02, cue("but"))], 330.0)
WASTE_L = beads("UnderSeatWaste", Path([(SEATS_X[2], 410, 40), (SEATS_X[2], 410, -60), (SHX - 20, 405, -60), (SHX, 405, -430), (SHX + 600, 405, -446)]),
                10, 7.0, M_WASTE, [(cue("everything") - 0.1, cue("at2"))], 300.0)
# front gutter + sponge on a stick
GW = box("GutterWater", R_X0, R_X1, 203, 237, -8, -3.5, M_WATERX)
SPG = empty("SpongeStick", (LX + 430, 220, -2))
cyl("Stick", 1.4, 75, "Z", (0, 0, 37), M_WOOD, parent=SPG, seg=10)
spo = obj_from("Sponge", sphere_mesh("SpongeM", 1.0, 3), M_SPONGE, (0, 0, 2)); spo.scale = (7.5, 6.0, 5.0); spo.parent = SPG
T_RIN = cue("rinsing")
bake_rot(SPG, lambda t: (math.radians(-28 + 14 * math.sin(max(0.0, t - T_RIN) * 9.0) * (1 - ease((t - T_RIN - 1.2) / 0.5))), 0.0, 0.0))
GUT_B = beads("GutterBead", Path([(R_X0 + 5, 220, -2), (R_X1 - 5, 220, -2)]), 26, 2.6, M_BEAD, [(cue("at2") - 0.02, cue("but"))], 160.0)
for k in range(4):
    point(f"LatWarm{k}", (LX + 100 + 300 * k, 250, 330), 1.2e5, (1.0, 0.80, 0.58), 30.0)
point("LatUnder", (LX + 500, 280, -50), 1.5e5, (0.5, 0.9, 1.0), 30.0)
point("ShaftLight", (SHX + 150, 250, -380), 3.0e4, (0.4, 0.9, 1.0), 30.0)
# ground outside the latrine, a few cypress
box("LatGroundL", LX - 4200, R_X0 - 40, 0, 3000, -900, -12, M_SOIL)
box("LatGroundR", R_X1 + 40, LX + 2400, 0, 3000, -900, -12, M_SOIL)
box("LatGroundB", R_X0 - 40, R_X1 + 40, R_Y1 + 40, 3000, -900, -12, M_SOIL)
plane("LatGrass", LX - 4200, LX + 2400, 560, 3000, -11, M_GRASS)
plane("LatGrassFar", LX - 20000, LX + 20000, 3000, 90000, -11, M_GRASS)

# =====================================================================================================
# INS: apartment block + street + sewer, NOT connected (x = 120000)
# =====================================================================================================
B_X0, B_X1 = IX - 950, IX - 100
FLOORS = [0.0, 330.0, 660.0, 990.0]
box("InsWallBack", B_X0, B_X1, 760, 800, 0, 1000, M_PLASTER2)
box("InsWallL", B_X0 - 40, B_X0, 0, 800, 0, 1000, M_PLASTER2)
bm = bmesh.new()
for z0 in (0.0, 330.0, 660.0):
    add_box(bm, B_X1, B_X1 + 40, 0, 800, z0, z0 + (330 if z0 < 660 else 340))
INS_R = mesh_obj("InsWallStreet", bm, M_PLASTER2)
WIN_Z0, WIN_Z1 = 760.0, 900.0
cbm = bmesh.new(); add_box(cbm, B_X1 - 10, B_X1 + 60, 300, 440, WIN_Z0, WIN_Z1)
wc = mesh_obj("WindowCut", cbm, None); wc.hide_render = True; wc.display_type = "WIRE"; boolean(INS_R, wc, "Window")
for k, z in enumerate(FLOORS[1:]):
    box(f"InsFloor{k}", B_X0, B_X1, 0, 760, z - 20, z, M_WOOD)
box("InsRoofBase", B_X0 - 60, B_X1 + 80, -20, 840, 990, 1010, M_ROOF)
gable_roof("InsRoof", B_X0 - 40, B_X1 + 60, 0, 800, 1010, 180, M_ROOF, over=20)
box("InsShop", B_X0, B_X1, 0, 760, 0, 4, M_PAVE)
# simple furniture so the rooms read as homes
for k, z in enumerate(FLOORS[:3]):
    box(f"Bed{k}", B_X0 + 60, B_X0 + 260, 520, 740, z + 2, z + 50, M_WOOD)
    box(f"Table{k}", B_X0 + 420, B_X0 + 560, 380, 520, z + 70, z + 78, M_WOOD)
    box(f"TableLeg{k}", B_X0 + 485, B_X0 + 495, 445, 455, z, z + 70, M_WOOD)
box("InsStreet", B_X1 + 40, IX + 900, 0, 1500, -20, 0, M_PAVE)
box("InsSoil", B_X0 - 400, IX + 900, 0, 1500, -2500, -20, M_SOIL)
# sewer under the street (section through its vault at the cut)
SW_X = IX + 380
bm = bmesh.new()
add_box(bm, SW_X - 175, SW_X - 120, 0, 1500, -560, -330); add_box(bm, SW_X + 120, SW_X + 175, 0, 1500, -560, -330)
add_sector(bm, SW_X, -330, 120, 175, 0.0, math.pi, 0, 1500, seg=16)
add_box(bm, SW_X - 175, SW_X + 175, 0, 1500, -600, -560)
INS_SEWER = mesh_obj("InsSewer", bm, M_VOUS)
cbm = bmesh.new(); add_box(cbm, SW_X - 120, SW_X + 120, -5, 1505, -560, -330); add_sector(cbm, SW_X, -330, 0, 121, 0.0, math.pi, -5, 1505, seg=16)
sc_ = mesh_obj("InsSewerCut", cbm, None); sc_.hide_render = True; sc_.display_type = "WIRE"
INS_SOIL = bpy.data.objects["InsSoil"]; boolean(INS_SOIL, sc_, "SewerHole")
box("InsSewerWater", SW_X - 118, SW_X + 118, 0, 1500, -560, -510, M_WATER)
# red dashed "not connected" line + X
T_NC = cue("connected")
DASH = []
p0, p1 = Vector((B_X1 - 60, -6, -40)), Vector((SW_X - 130, -6, -380))
for k in range(9):
    a = p0.lerp(p1, k / 9.0); b = p0.lerp(p1, (k + 0.55) / 9.0)
    o = poly_obj(f"NCDash{k}", [a, b], 4.0, M_RED, seg=6); appear(o, T_NC - 0.35 + 0.03 * k, cue("upstairs") + 0.4); DASH.append(o)
mid = p0.lerp(p1, 0.5)
XM = empty("NCX", tuple(mid))
for s in (-1, 1):
    o = poly_obj(f"NCX{s}", [Vector((-45, 0, -45 * s)), Vector((45, 0, 45 * s))], 7.0, M_RED, seg=6); o.parent = XM
    appear(o, T_NC + 0.05, cue("upstairs") + 0.4)
bake_scale(XM, lambda t: (max(0.001, pop(t, T_NC + 0.05, 0.25)),) * 3)
glow(B_RED, [(0, 8.0)])
# chamber pot tips out of the top window, waste falls to the street
POT = empty("ChamberPot", (B_X1 + 30, 370, WIN_Z0 + 10))
prof = [(0, 0), (14, 0), (19, 8), (20, 20), (17, 30), (19, 34), (16, 36)]
pot_o = lathe("PotBody", prof, M_CERAMIC, a0=0.0, ang=2 * math.pi, seg=32)
pot_o.parent = POT; pot_o.matrix_parent_inverse = Matrix.Identity(4); pot_o.scale = (1.7, 1.7, 1.7)
T_EMP = cue("emptied")
bake_rot(POT, lambda t: (0.0, math.radians(-115.0 * ease((t - T_EMP) / 0.6)), 0.0))
bake_loc(POT, lambda t: (B_X1 + 30 + 25 * ease((t - T_EMP + 0.4) / 0.4), 370, WIN_Z0 + 10))
for o in (POT, pot_o): windows(o, [(cue("but") - 0.02, cue("andf"))])
FALL = []
for k in range(14):
    me = sphere_mesh(f"FallM{k}", random.uniform(4.0, 8.0), 1)
    o = obj_from(f"WasteFall{k}", me, M_WASTE)
    t0k = T_EMP + 0.45 + 0.05 * k; vx = random.uniform(70, 160); vy = random.uniform(-20, 20)
    def fl(t, t0k=t0k, vx=vx, vy=vy):
        dt = max(0.0, t - t0k); z = WIN_Z0 + 30 - 0.5 * 981.0 * dt * dt
        return (B_X1 + 70 + vx * dt, 370 + vy * dt, max(2.0, z))
    bake_loc(o, fl); windows(o, [(t0k, cue("andf"))]); FALL.append(o)
SPLAT = obj_from("WasteSplat", sphere_mesh("SplatM", 1.0, 2), M_WASTE_S, (B_X1 + 160, 370, 0.5))
T_SPL = T_EMP + 0.45 + 1.25
bake_scale(SPLAT, lambda t: (max(0.01, 95 * ease((t - T_SPL) / 0.5)), max(0.01, 70 * ease((t - T_SPL) / 0.5)), 1.2))
windows(SPLAT, [(T_SPL - 0.02, cue("andf"))])
for k in range(3):
    point(f"InsWarm{k}", (B_X0 + 400, 300, FLOORS[k] + 240), 6.0e4, (1.0, 0.78, 0.55), 30.0)
point("InsSewerGlow", (SW_X, 120, -470), 2.5e4, (0.4, 0.9, 1.0), 30.0)
# neighbour blocks behind
for k in range(4):
    house(f"Neighbour{k}", IX - 2400 + 1200 * k, IX - 1500 + 1200 * k, 1700, 2400, 0, 900 + 150 * (k % 2), M_PLASTER if k % 2 else M_PLASTER2, M_ROOF, M_DARK, door=True, win_rows=3)
plane("InsGroundFar", IX - 20000, IX + 20000, 1500, 90000, -1, M_PAVE)

# =====================================================================================================
# OUT: outlet + flood backflow (x = 160000), longitudinal section at y = 0
# =====================================================================================================
EMB = OX + 400.0                               # river bank wall face
Z_STO = 60.0
T_FL0, T_FL1 = cue("flooded") - 0.4, cue("pushed") + 0.6
box("OutTunFloor", OX - 1500, EMB + 60, 0, 300, -520, -480, M_STONE)
box("OutTunBack", OX - 1500, EMB + 60, 300, 340, -520, -200, M_STONE)
box("OutTunCeil", OX - 1500, EMB + 60, 0, 340, -260, -200, M_VOUS)
box("OutSoilBelow", OX - 1500, EMB + 60, 0, 340, -2500, -520, M_SOIL)
box("OutFarGround", OX - 20000, EMB + 60, 1200, 90000, -2500, Z_STO, M_PAVE)
box("OutBankFar", EMB + 3000, OX + 20000, -1500, 90000, -2500, Z_STO, M_GRASS)
GR_X = OX - 700
box("OutSoilA", OX - 1500, GR_X - 50, 0, 340, -200, Z_STO - 20, M_SOIL)
box("OutSoilB", GR_X + 50, EMB, 0, 340, -200, Z_STO - 20, M_SOIL)
box("OutShaftL", GR_X - 50, GR_X - 35, 0, 340, -200, Z_STO - 20, M_STONE)
box("OutShaftR", GR_X + 35, GR_X + 50, 0, 340, -200, Z_STO - 20, M_STONE)
box("OutStreet", OX - 1500, EMB + 60, 0, 1200, Z_STO - 20, Z_STO, M_PAVE)
cbm = bmesh.new(); add_box(cbm, GR_X - 35, GR_X + 35, -5, 345, Z_STO - 25, Z_STO + 5)
gc = mesh_obj("GrateCut", cbm, None); gc.hide_render = True; gc.display_type = "WIRE"; boolean(bpy.data.objects["OutStreet"], gc, "Grate")
bm = bmesh.new()
for k in range(6): add_box(bm, GR_X - 33 + 13 * k, GR_X - 28 + 13 * k, 0, 340, Z_STO - 6, Z_STO - 1)
mesh_obj("OutGrate", bm, M_LEAD)
# embankment wall (with the outlet arch opening) + river
box("EmbWallLow", EMB, EMB + 60, 0, 1500, -2500, -520, M_STONE)
box("EmbWallHigh", EMB, EMB + 60, 0, 1500, -200, Z_STO, M_STONE)
box("EmbWallSide", EMB, EMB + 60, 340, 1500, -520, -200, M_STONE)
RIV_TOP = lambda t: -420.0 + 330.0 * ease((t - T_FL0) / (T_FL1 - T_FL0))
RIVER_O = box("RiverOut", EMB + 60, EMB + 3000, -1500, 2000, -800, -419.0, M_RIVER)
bake_scale(RIVER_O, lambda t: (1.0, 1.0, (RIV_TOP(t) + 800.0) / 381.0))
RIVER_O.location = (0, 0, 0)
# scale about z = -800: move origin
me = RIVER_O.data
for v in me.vertices: v.co.z += 800.0
RIVER_O.location = (0, 0, -800.0)
TUN_W = box("OutTunWater", OX - 1500, EMB + 60, 0, 300, 0, 40, M_WATERX); TUN_W.location = (0, 0, -480.0)
bake_scale(TUN_W, lambda t: (1.0, 1.0, max(0.5, min(5.5, 1.0 + 4.5 * ease((t - T_FL0 - 0.3) / 1.4)))))
SH_W = box("ShaftWater", GR_X - 35, GR_X + 35, 2, 338, 0, 1, M_WATER); SH_W.location = (0, 0, -260.0)
bake_scale(SH_W, lambda t: (1.0, 1.0, max(0.01, 300.0 * ease((t - cue("back")) / 0.9))))
ST_W = box("StreetFlood", GR_X - 40, GR_X + 40, 0, 1200, Z_STO, Z_STO + 5, M_WATERX)
bake_scale(ST_W, lambda t: (max(0.01, 1.0 + 14.0 * ease((t - cue("drains")) / 1.3)), 1.0, 1.0))
appear(ST_W, cue("drains") - 0.05, cue("one"))
NORMAL_B = beads("OutFlowBead", Path([(OX - 1500, 150, -462), (EMB + 400, 150, -462), (EMB + 700, 150, -440)]), 30, 6.0, M_BEAD, [(cue("andf") - 0.02, T_FL0 + 0.6)], 380.0)
BACK_B = beads("OutBackBead", Path([(EMB + 500, 150, -380), (GR_X, 150, -380), (GR_X, 150, Z_STO + 6), (GR_X - 500, 150, Z_STO + 8)]), 34, 7.0, M_BEAD, [(cue("pushed") - 0.1, cue("one"))], 520.0)
point("OutTunGlow", (OX - 500, 120, -380), 4.0e4, (0.4, 0.9, 1.0), 40.0)
for k in range(3):
    house(f"OutHouse{k}", OX - 1500 + 650 * k, OX - 1000 + 650 * k, 700, 1300, Z_STO, Z_STO + 700 + 100 * k, M_PLASTER if k != 1 else M_PLASTER2, M_ROOF, M_DARK, door=True, win_rows=2)
SPRAY = obj_from("FloodSpray", sphere_mesh("SprayM", 30.0, 1), None, (GR_X, 150, Z_STO + 10))
pm2 = fx.particles(SPRAY, "rain", F(cue("drains")), F(cue("city2") + 0.4), count=600)
if pm2:
    ps = pm2.particle_system.settings; ps.normal_factor = 260.0; ps.effector_weights.gravity = 1.0; ps.lifetime = 20; ps.particle_size = 2.2
    try: ps.instance_object.data.materials[0] = M_BEAD
    except Exception: pass
EMITTERS.append(SPRAY)
print("[fx] fluid_domain not used: thin water reads better as beads + animated planes than a sim (PLAN.md)")

# ================= lights + world =================
fx.hdri("sunset", strength=1.6, rotation_deg=160.0, show_background=False)
def sky_mat(name):
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    nt = m.node_tree; N, L = nt.nodes, nt.links
    for n in list(N):
        if n.type != "OUTPUT_MATERIAL": N.remove(n)
    out = next(n for n in N if n.type == "OUTPUT_MATERIAL")
    geo = N.new("ShaderNodeNewGeometry"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Position"], sep.inputs[0])
    u = MATH(nt, "MULTIPLY", sep.outputs["Z"], 1.0 / 40000.0, clamp=True)
    ramp = N.new("ShaderNodeValToRGB"); L.new(u, ramp.inputs[0])
    ramp.color_ramp.elements[0].color = (1.0, 0.62, 0.32, 1); ramp.color_ramp.elements[1].color = (0.20, 0.36, 0.70, 1)
    e = ramp.color_ramp.elements.new(0.12); e.color = (1.0, 0.80, 0.55, 1)
    e = ramp.color_ramp.elements.new(0.45); e.color = (0.50, 0.62, 0.85, 1)
    em = N.new("ShaderNodeEmission"); L.new(ramp.outputs[0], em.inputs["Color"]); em.inputs["Strength"].default_value = 1.0
    L.new(em.outputs[0], out.inputs["Surface"]); return m
SKY = box("SkyBackdrop", -200000, 400000, 120000, 120010, -3000, 120000, sky_mat("GoldenSky"))
try: SKY.visible_shadow = False; SKY.visible_diffuse = False; SKY.visible_glossy = False
except Exception: pass
fx.glare(threshold=1.2, strength=0.35, size=6)
LS = float(arg("--light", "1.0"))
sun_d = bpy.data.lights.new("GoldenSun", "SUN"); sun_d.energy = 2.8 * LS; sun_d.color = (1.0, 0.82, 0.62); sun_d.angle = math.radians(1.5)
SUN = bpy.data.objects.new("GoldenSun", sun_d); scene.collection.objects.link(SUN); SUN.rotation_euler = (math.radians(62), 0, math.radians(-35))
area("TunFrontFill", (0, -1400, 500), 1200, 6.0e5 * LS, (1.0, 0.92, 0.82), (0, 0, 250))
area("LatFill", (LX + 500, -1200, 500), 1200, 6.0e5 * LS, (1.0, 0.92, 0.82), (LX + 500, 300, 50))
area("LatUnderFill", (LX + 500, -500, -150), 700, 1.2e5 * LS, (0.9, 0.95, 1.0), (LX + 500, 400, -70))
area("InsFill", (IX - 200, -1600, 600), 1400, 6.0e5 * LS, (1.0, 0.92, 0.82), (IX - 200, 300, 200))
area("OutFill", (OX - 300, -1600, 0), 1400, 6.0e5 * LS, (1.0, 0.92, 0.82), (OX - 300, 200, -250))

# ================= camera =================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
TGT = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(TGT)
tc = cam.constraints.new("TRACK_TO"); tc.target = TGT; tc.track_axis = "TRACK_NEGATIVE_Z"; tc.up_axis = "UP_Y"
cam_d.clip_start = 1.0; cam_d.clip_end = 500000
SHOTS = [  # (t, cam loc, target, lens[, "cut"])
    (0.0, (45, 1900, 105), (0, 4300, 175), 20),                                                  # hook: inside the drain, dolly back
    (cue("its") - 0.01, (30, 1150, 120), (0, 3600, 175), 20),
    (cue("its"), (0, -650, 270), (0, 0, 230), 24, "cut"),                                        # cut face: vault + water
    (cue("maxima") + 0.2, (0, -2300, 900), (0, 0, 560), 24),                                     # rise: soil, street, buildings
    (cue("waste") - 0.55, (70, -260, 290), (0, 1000, 35), 22, "cut"),                            # waste beads join the flow
    (cue("forum") - 0.01, (50, -150, 250), (0, 1100, 35), 22),
    (cue("forum"), (VX - 300, -6800, 6200), (VX - 100, 2000, 100), 24, "cut"),                   # valley between the hills
    (cue("so") - 0.01, (VX + 100, -6000, 5600), (VX + 200, 1800, 50), 24),
    (cue("so"), (VX + 2300, -5600, 5200), (VX + 2400, 1000, -50), 24, "cut"),                    # channel to the Tiber
    (cue("at") - 0.01, (VX + 2500, -5000, 4700), (VX + 2500, 900, -50), 24),
    (cue("at"), (-300, -1000, 480), (0, 600, 160), 24, "cut"),                                   # open channel + bridges
    (cue("later") - 0.01, (-200, -900, 500), (0, 600, 170), 24),
    (cue("later"), (0, -1400, 560), (0, 0, 300), 24, "cut"),                                     # vault drops in
    (cue("built"), (0, -1500, 620), (0, 0, 330), 24),
    (cue("ancient") - 0.01, (0, -2700, 1050), (0, 300, 600), 24),                                # city on top
    (cue("ancient"), (0, -560, 185), (0, 500, 170), 22, "cut"),                                  # hay wagon ghost
    (cue("then") - 0.01, (0, -640, 200), (0, 500, 170), 22),
    (cue("then"), (LX - 1900, -1900, 760), (LX - 1500, 900, 420), 24, "cut"),                    # aqueduct + basin
    (cue("their2") - 0.01, (LX - 1300, -1700, 600), (LX - 800, 800, 200), 24),
    (cue("their2"), (LX - 200, -560, 520), (LX + 600, 420, 40), 24, "cut"),                      # latrine room, 3/4 along the bench, from above
    (cue("no") - 0.01, (LX - 60, -460, 470), (LX + 620, 420, 40), 24),
    (cue("under"), (LX + 150, -300, -25), (LX + 650, 420, -80), 22, "cut"),                      # under the floor: the channel below the seats
    (cue("down"), (LX + 760, -520, -170), (LX + 1070, 420, -280), 22),
    (cue("at2") - 0.01, (LX + 820, -560, -220), (LX + 1090, 420, -340), 22),
    (cue("at2"), (LX + 330, -60, 130), (LX + 430, 240, -5), 30, "cut"),                          # gutter + sponge, looking down
    (cue("but") - 0.01, (LX + 370, -45, 120), (LX + 440, 240, -5), 30),
    (cue("but"), (IX + 100, -2900, 600), (IX - 50, 300, 150), 24, "cut"),                        # apartment block + sewer
    (cue("upstairs"), (IX - 150, -1700, 950), (IX - 60, 350, 760), 26),
    (cue("window") + 0.3, (IX + 50, -2000, 650), (IX, 350, 300), 26),
    (cue("andf") - 0.01, (IX + 80, -2100, 600), (IX, 350, 280), 26),
    (cue("andf"), (OX + 60, -1500, -140), (OX + 60, 300, -210), 18, "cut"),                      # outlet + flood
    (cue("one") - 0.01, (OX + 20, -1380, -110), (OX + 20, 300, -200), 18),
    (cue("one"), (-115, 2350, 150), (0, 3400, 70), 24, "cut"),                                   # boat
    (cue("would") - 0.01, (-100, 3250, 150), (0, 4300, 70), 24),
    (cue("would"), (LX - 150, -380, 380), (LX + 620, 420, 40), 24, "cut"),                       # CTA: along the seat row
    (DUR, (LX - 250, -780, 560), (LX + 620, 420, 60), 24),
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
    cam_loc.append(l0); cam_tgt.append(g0); cam_lens.append(n0)
for ax in range(3):
    bake(cam, "location", ax, [v[ax] for v in cam_loc]); bake(TGT, "location", ax, [v[ax] for v in cam_tgt])
bake_scalar(cam_d, "lens", cam_lens)
cam_d.dof.use_dof = True; cam_d.dof.focus_object = TGT
bake_scalar(cam_d, "dof.aperture_fstop", [max(8.0, min(22.0, 0.03 * (cl - ct).length)) for cl, ct in zip(cam_loc, cam_tgt)])
for o_ in scene.objects:
    if o_.type == "LIGHT":
        try: o_.visible_camera = False
        except Exception: pass
        if o_.data.type == "POINT":
            try: o_.visible_glossy = False          # no light blobs mirrored in the glossy water
            except Exception: pass
emitter_off(*EMITTERS)
for o_ in scene.objects:
    if o_.type == "MESH" and o_.data.materials and o_.data.materials[0] and o_.data.materials[0].name in ("WaterBead", "WasteBead", "GhostGold", "GhostRed", "RedLine", "GoldGlow", "LanternFlame"):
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
    try: r.compositor_device = "CPU"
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
if "--no-rigid-bake" in ARGS: print("[fx] bake_rigid deferred (--no-rigid-bake)")
else: fx.bake_rigid(F(T_WALLS), min(FRAMES, F(cue("under")) + 5))

# ================= export cues, events and projected anchors for the typography =================
AP = {"vault": (-R_OUT + 20, 0, SPR + 150), "water": (0, 300, ZW), "street": (-600, 0, Z_ST + 10), "drain": (0, 0, SPR + 60),
      "forum": (VX + PX, PY, PZ + 260), "hillA": (VX - 2300, 700, hval(-2300, 700) + 80), "tiber": (VX + RX + 200, 600, hval(RX, 600) + 40),
      "channel": (VX + (PX + RX) / 2, PY - 220, hval((PX + RX) / 2, PY - 220) + 40), "bridge": (R_OUT + 40, 420, SPR + 40),
      "aqueduct": (LX - 2200, AQ_Y0, ZA + 60), "basin": (LX - 500, BAS_Y0, 100), "bench": (LX + 500, SL_Y0, SL_Z1),
      "seat": (SEATS_X[3], 410, SL_Z1 + 5), "runwater": (LX + 820, 400, -60), "shaft": (SHX, 400, -260), "gutter": (LX + 470, 220, -2),
      "sponge": (LX + 430, 210, 10), "insula": (B_X0 + 300, 0, 900), "sewerI": (SW_X, 0, -420), "nc": tuple(mid), "pot": (B_X1 + 40, 370, WIN_Z0 + 20),
      "streetI": (B_X1 + 160, 370, 0), "outlet": (EMB, 150, -380), "river": (EMB + 600, 0, -150), "grate": (GR_X, 150, Z_STO + 10),
      "boat": (0, 2950, ZW + 40), "seatrow": (LX + 500, 410, SL_Z1)}
anchors = {k: [] for k in AP}
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr)
    for k, p_ in AP.items():
        p = world_to_camera_view(scene, cam, Vector(p_))
        anchors[k].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
RR = lambda a, b: [round(a, 3), round(b, 3)]
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4], "waste_join": round(cue("waste") - 0.35, 3),
          "streams": RR(cue("streams") - 0.3, cue("so")), "dig": RR(T_DIG0, T_DIG1), "drain_to_river": RR(T_DRAIN0, T_DRAIN1),
          "bridges": [round(cue("crossed"), 3), round(cue("bridges"), 3)], "bridges_out": round(T_COV, 3),
          "voussoirs": sorted(set(round(td + 0.5, 2) for _, td in VOUS))[::2], "keystone": round(max(td for _, td in VOUS) + 0.5, 3),
          "fill_drop": round(T_BUILT + 0.5, 3), "street_drop": round(T_CITY + 0.35, 3), "houses": [round(T_CITY + 0.65, 3), round(T_TOP + 0.45, 3)],
          "wagon_in": RR(T_WAG, T_WAG + 1.0), "aqueduct_flow": round(T_AQ, 3), "basin_overflow": round(cue("never"), 3),
          "seats": [round(T_S0 + (T_S1 - T_S0) * k / 7, 3) for k in range(8)], "dividers_on": round(T_NO - 0.25, 3), "dividers_fall": round(T_WALLS, 3),
          "flush": RR(cue("under"), cue("sewer2")), "drop_shaft": round(cue("down"), 3), "sponge_rinse": round(T_RIN, 3),
          "not_connected": round(T_NC, 3), "pot_tip": round(T_EMP, 3), "splat": round(T_SPL, 3),
          "river_rise": RR(T_FL0, T_FL1), "backflow": round(cue("pushed"), 3), "street_flood": round(cue("drains"), 3),
          "boat": RR(T_BOAT, cue("would")), "cta": round(cue("would"), 3)}
json.dump({"fps": FPS, "frames": FRAMES, "duration": DUR, "vo_offset": VO, "cues": C, "events": events, "anchors": anchors},
          open(os.path.join(HERE, "timeline.json"), "w"))
print("EVENTS", events, "DUR", DUR, "FRAMES", FRAMES)
fx.upgrade(os.path.join(HERE, "upgrade.json"))   # Rizky 5 Dec 2026: PBR textures, sun, shake windows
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
